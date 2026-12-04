"""The checks a family's materials pass before they ship (docs/pbr/plan.md, Checks per family).

For every material file (`.mtr`) of the packs checked:
- each texture it names is a picture some pack holds (or the base game, given `--stock`);
- its maps (`_n` relief, `_s` shine, `_r` roughness, `_i` glow) are standard DDS with their mip chain (at most two levels short of one pixel), within the
  size rule of the tool that made them: the plan's (half their colour picture's size, 64 at least, 1K a side) for PBR
  work, envkit's own approved one (half, 256 at least, a 4096 relief whole) for a material a model envkit made draws (the
  additions catalog says which). A texture named `--full` (a review asked for full resolution) is not held to it, and a
  material on the exception list (docs/pbr/check-exceptions.json, each with why and when it is fixed) is noted instead;
- its relief map holds unit vectors that lean nowhere as a whole; a roughness map that is mostly a mirror is noted for
  review (glass, chrome and polished floors are meant to be);
- every uncompiled model (or tile source) whose rendered mesh with faces draws it has texture coordinates on that mesh. A compiled model
  with no source is counted and left: compiled placeables take materials as they are (plan, Compiled placeables), and
  compiled tiles are pinned to the materials they were compiled with by `tilekit.compiled.check`.

And for every companion pack (`hakbuilder.json` `Overlays`, plan section Packs): each picture, material or TXI it holds under
a name its base pack also holds was made from the base's file as it is now. The game draws the companion's DDS over the
base's TGA (plan, Packs), so a base picture edited after its companion was built would be hidden. `record_bases` writes what
each companion picture was made from into `sources/<companion>/bases.json` when the companion is built.

    python -m tools.pbr.check [--repo .] [--pack P ...] [--only NAME ...] [--full NAME ...] [--stock DIR] [--json OUT]

prints each problem and exits 1 when there is one."""
import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

import numpy as np

MAPS = ('_n', '_s', '_r', '_i')
# What a material's slots hold (docs/pbr/plan.md, Map standard): a map's kind comes from its slot, not its name, so a
# halo's glow named `_h` or a height map is held to the rules too (user, 2026-11-29).
SLOTS = {1: '_n', 2: '_s', 3: '_r', 4: '_h', 5: '_i'}
MAP_SIDE = 1024
OUT_OF_SCOPE = ('srn_body_tex', 'srn_parts', 'srn_robe', 'srn_skybox')  # bodies, outfits and skies keep their own materials (plan, Scope)
PICTURES = ('.dds', '.tga', '.plt')
OVERLAID = PICTURES + ('.mtr', '.txi')  # what a companion may hold over its base (Test-Repository's overlay kinds)
TEXTURE = re.compile(r'(?im)^[ \t]*texture([0-9])[ \t]+(\S+)')
NORMAL_SPILL = 0.01    # share of relief texels allowed to be longer than unit (1.05) after compression
NORMAL_LEAN = 0.15     # mean x or y a relief map may lean as a whole
MIRROR = 0.05          # roughness below which a surface is a mirror
MIRROR_SHARE = 0.5     # share of a roughness map allowed below MIRROR (glass and chrome are given --full or reviewed)
SIZE = 'size: '        # marks a size problem inside `material_problems`, which the exception list can excuse
NOTE = 'note: '        # a finding a reviewer looks at, which does not fail the check
CATALOG = 'docs/additions/catalog.json'  # which models envkit made (`envkit_materials`); one literal, so the test selector sees it
EXCEPTIONS = 'docs/pbr/check-exceptions.json'  # materials whose map sizes are known to break their rule, each with why and when it is fixed
EXCEPTIONS_KIND = 'pbr-check-exceptions'
BASES = 'bases.json'
BASES_KIND = 'pbr-companion-bases'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def material_textures(text):
    """{slot: texture name} of a material file, lower case, `null` left out."""
    return {int(slot): name.lower() for slot, name in TEXTURE.findall(text) if name.lower() != 'null'}


def dds_header(path):
    """(width, height, levels, four-character code) of a standard DDS; None for anything else (a BioWare DDS)."""
    with Path(path).open('rb') as file:
        head = file.read(128)
    if len(head) < 128 or head[:4] != b'DDS ':
        return None
    height, width = struct.unpack_from('<II', head, 12)
    return width, height, max(struct.unpack_from('<I', head, 28)[0], 1), head[84:88].decode('latin-1')


BLOCK_BYTES = {'DXT1': 8, 'ATI1': 8, 'BC4U': 8, 'DXT3': 16, 'DXT5': 16, 'ATI2': 16, 'BC5U': 16}


def payload_shortfall(path, width, height, levels, code):
    """How many bytes a block-compressed DDS lacks for the levels its header declares (0 when whole, and for a format
    this check does not size): a header whose mip count is right says nothing of the levels being there (review of
    PR 211)."""
    size = BLOCK_BYTES.get(code)
    if size is None:
        return 0
    needed = sum(max(1, -(-max(width >> level, 1) // 4)) * max(1, -(-max(height >> level, 1) // 4)) * size for level in range(levels))
    return max(0, needed - (Path(path).stat().st_size - 128))


def _bc4(blocks):
    from tools.tilekit import pictures
    return pictures._alphas(blocks)


def decode_level(path):
    """The largest level of an ATI1 (BC4) or ATI2 (BC5) DDS as float channels 0-1: (height, width, channels)."""
    width, height, _, code = dds_header(path)
    require(code in ('ATI1', 'ATI2'), f'{Path(path).name}: not an ATI1 or ATI2 map ({code})')
    channels = 2 if code == 'ATI2' else 1; across, down = -(-width // 4), -(-height // 4)
    data = Path(path).read_bytes()[128:]
    require(len(data) >= across * down * 8 * channels, f'{Path(path).name} is shorter than its size says')
    blocks = np.frombuffer(data, np.uint8, across * down * 8 * channels).reshape(across * down, channels, 8)
    planes = [_bc4(blocks[:, one]).reshape(down, across, 4, 4).transpose(0, 2, 1, 3).reshape(down * 4, across * 4)[:height, :width] for one in range(channels)]
    return np.dstack(planes).astype(np.float64) / 255.0


def normal_problems(path):
    """What is wrong with a relief map: vectors longer than unit, or the whole map leaning one way."""
    values = decode_level(path) * 2 - 1
    if values.shape[2] < 2:
        return [f'{Path(path).name}: a relief map holds x and y (ATI2), not one channel']
    x, y = values[..., 0], values[..., 1]; told = []
    spill = float(np.mean(x * x + y * y > 1.05 ** 2))
    if spill > NORMAL_SPILL:
        told.append(f'{Path(path).name}: {spill:.0%} of its relief vectors are longer than unit')
    lean = max(abs(float(x.mean())), abs(float(y.mean())))
    if lean > NORMAL_LEAN:
        told.append(f'{Path(path).name}: its relief leans as a whole ({lean:.2f}); the surface would look tilted')
    return told


def roughness_problems(path):
    values = decode_level(path)[..., 0]
    share = float(np.mean(values < MIRROR))
    return [f'{NOTE}{Path(path).name}: {share:.0%} of it is a mirror (roughness under {MIRROR}); right for glass, chrome or polished floors only'] if share > MIRROR_SHARE else []


def picture_index(repo, stock=None):
    """{texture name: [picture paths]} of every pack's pictures, and of `stock` (a folder of the base game's)."""
    told = {}
    folders = [path for path in sorted(Path(repo).glob('srn_*')) if path.is_dir()] + ([Path(stock)] if stock else [])
    for folder in folders:
        for path in folder.iterdir():
            if path.suffix.lower() in PICTURES:
                told.setdefault(path.stem.lower(), []).append(path)
    return told


def _drawn_first(pack, above=None):
    """Sort key of a texture's copies, the one the game draws for a material of `pack` first: a DDS before a TGA
    whatever pack holds it (plan, Packs); among them the companion listed over `pack` (`above`: {base: companion}),
    then `pack` itself, then any other."""
    companion = (above or {}).get(pack)
    return lambda one: (one.suffix.lower() != '.dds', 0 if companion and one.parent.name == companion else 1 if one.parent.name == pack else 2)


def _size(paths, pack, above=None):
    """(width, height) of the copy the game draws for a material of `pack` (`_drawn_first`)."""
    from tools.pbr.inventory import picture_size
    for path in sorted(paths, key=_drawn_first(pack, above)):
        size = picture_size(path)
        if size:
            return tuple(int(side) for side in size)
    return None


def envkit_limit(suffix, colour):
    """(width, height) envkit makes a map at (`envkit.convert.relief_size`, user-approved): half its colour picture, 256 at
    least, and a 4096 picture's relief at 4096 ("full 4K normals", 2026-11-17)."""
    return tuple(side if suffix == '_n' and side >= 4096 else max(side // 2, 256) for side in colour)


def plan_limit(colour):
    """(width, height) the PBR plan makes a map at: half its colour picture, 64 at least, 1K at most."""
    return tuple(min(max(side // 2, 64), MAP_SIDE) for side in colour)


def envkit_materials(repo, names):
    """The materials of `names` that a model envkit made draws: every model the additions catalog
    (docs/additions/catalog.json) says envkit made, placeables and tile groups, read for the names it draws. A name
    prefix alone is not trusted (user, 2026-11-29)."""
    from tools.pbr.inventory import model_textures
    repo = Path(repo); names = set(names); found = set(); listed = repo / CATALOG
    if not listed.is_file():
        return found
    catalog = json.loads(listed.read_text(encoding='utf-8-sig'))
    entries = [(one['pack'], [one['model']]) for one in catalog.get('placeables', []) if one.get('madeBy') == 'envkit']
    entries += [(one['pack'], one['models']) for one in catalog.get('tileGroups', []) if one.get('madeBy') == 'envkit']
    for pack, models in entries:
        for model in models:
            path = repo / pack / f'{model.lower()}.mdl'
            if path.is_file():
                found |= set(model_textures(repo, path, names)[0]) & names
    return found


def exceptions(repo):
    """{material: why} of the size exception list (docs/pbr/check-exceptions.json); {} without one."""
    path = Path(repo) / EXCEPTIONS
    if not path.is_file():
        return {}
    told = json.loads(path.read_text(encoding='utf-8-sig'))
    require(told.get('kind') == EXCEPTIONS_KIND and isinstance(told.get('sizes'), dict), f'{EXCEPTIONS} is not a {EXCEPTIONS_KIND} record')
    return {name.lower(): why for name, why in told['sizes'].items()}


def material_problems(path, index, full=(), envkit=False, sized=None, above=None):
    """What is wrong with one material file and the maps it names. envkit: the material is envkit's, whose maps are
    judged by envkit's own approved sizes (`envkit_limit`) instead of the plan's (`plan_limit`). sized: a set the
    material's name is added to when one of its maps was held to a size rule (the exception list's staleness needs it).
    above: {base: companion} of the overlays, whose copies the game draws over their base's (`_drawn_first`)."""
    path = Path(path); name = path.stem.lower(); told = []
    named = material_textures(path.read_text(encoding='latin-1'))
    if 0 not in named:
        return [f'{path.parent.name}/{path.name}: names no colour picture (texture0)']
    colour = _size(index.get(named[0], []), path.parent.name, above)
    for slot, texture in sorted(named.items()):
        copies = index.get(texture)
        if not copies:
            told.append(f'{path.parent.name}/{path.name}: texture{slot} {texture} is a picture no pack holds')
            continue
        suffix = SLOTS.get(slot)
        if suffix is None:
            continue
        mapped = sorted(copies, key=_drawn_first(path.parent.name, above))[0]  # the copy the game draws
        header = dds_header(mapped) if mapped.suffix.lower() == '.dds' else None
        if header is None:
            told.append(f'{mapped.parent.name}/{mapped.name}: not a standard DDS (a map needs one, with its mip chain)'); continue
        width, height, levels, code = header
        from tools.tilekit import pictures
        if levels < pictures.whole_chain(width, height) - 2:
            told.append(f'{mapped.parent.name}/{mapped.name}: {levels} mip levels of {pictures.whole_chain(width, height)}; a map without its chain draws black')
        short = payload_shortfall(mapped, width, height, levels, code)
        if short:
            told.append(f'{mapped.parent.name}/{mapped.name}: {short} bytes shorter than its {levels} levels of {code} need; a map cut short draws black')
            continue
        # A halo's glow is its own colour picture (envkit, docs/envkit/lights.md): the same picture, so no size of its own.
        if name not in full and texture not in full and texture[:-2] not in full and texture != named[0]:
            if sized is not None:
                sized.add(name)
            if envkit:
                limit, rule = (envkit_limit(suffix, colour) if colour else (4096, 4096)), "envkit's: half its colour, 256 at least, a 4096 relief whole"
            else:
                limit, rule = (plan_limit(colour) if colour else (MAP_SIDE, MAP_SIDE)), 'half its colour, 64 at least, 1K at most'
            if width > limit[0] or height > limit[1]:
                told.append(f'{SIZE}{mapped.parent.name}/{mapped.name}: {width}x{height}, above its {limit[0]}x{limit[1]} ({rule})')
        try:  # a map cut short is one problem of this material, not the end of the whole check
            if suffix == '_n':
                told += [f'{mapped.parent.name}/{one}' for one in normal_problems(mapped)] if code == 'ATI2' else [f'{mapped.parent.name}/{mapped.name}: a relief map is ATI2 ({code})']
            elif suffix == '_r' and code == 'ATI1':
                told += [one.replace(NOTE, f'{NOTE}{mapped.parent.name}/', 1) for one in roughness_problems(mapped)]
        except ValueError as error:
            told.append(f'{mapped.parent.name}/{error}')
    return told


def _mapped(lines):
    """Whether some face of a mesh (inventory's word lists) has an area in the picture, by uv_fill's rule: coordinates
    all on one point or one line give the client no tangents, as none do (review of PR 220). A line that cannot be
    read counts as unmapped, so the mesh is named rather than the check stopping."""
    from tools.pbr import uv_fill
    body = [' '.join(words) for words in lines]
    keys = {words[0].lower(): k for k, words in enumerate(lines)}
    try:
        return uv_fill._mapped(body, keys)
    except (ValueError, IndexError):
        return False


def model_problems(repo, packs, drawn):
    """({model: [problems]}, compiled count): meshes of the packs' uncompiled models (tile sources for compiled tiles)
    that draw a texture of `drawn` with no texture coordinates. `run` gives every in-scope pack: a model draws a material
    whichever pack holds it (a srx01 tile draws srn_t_common's), so a pack with no material of its own is read too."""
    from tools.tilekit import compiled, inventory
    told, left = {}, 0
    for pack in packs:
        for path in sorted((Path(repo) / pack).glob('*.mdl')):
            data = compiled.source(repo, path).read_bytes()
            if inventory.compiled(data):
                left += 1; continue
            for kind, node, lines in inventory._nodes(data.decode('cp1252', errors='replace')):  # a byte cp1252 lacks (in a comment) stops no check
                if kind not in inventory.MESHES:
                    continue
                words = {line[0].lower(): line[1:] for line in lines if line}
                # A mesh's material is looked up by any of these (compiled.NAMED); `bitmap null` beside a texture0 still draws it.
                named = {words[key][0].lower() for key in ('bitmap', 'texture0', 'materialname') if words.get(key)} & drawn
                drawn_faces = words.get('faces') and int(words['faces'][0]) > 0 and (words.get('render') or ['1'])[0] != '0'
                if not (named and drawn_faces):
                    continue
                if not (words.get('tverts') and int(words['tverts'][0]) > 0):
                    told.setdefault(f'{pack}/{path.name}', []).append(f'{node} draws {sorted(named)[0]} with no texture coordinates')
                elif not _mapped(lines):
                    told.setdefault(f'{pack}/{path.name}', []).append(
                        f'{node} draws {sorted(named)[0]} with its texture coordinates all on one point or line')
    return told, left


def overlays(repo):
    """[(companion, base)] that hakbuilder.json declares."""
    configuration = json.loads((Path(repo) / 'hakbuilder.json').read_text(encoding='utf-8-sig'))
    found = [one for one in configuration.get('Overlays', []) or [] if one is not None]
    require(all(isinstance(one, dict) and isinstance(one.get('Pack'), str) and isinstance(one.get('Over'), str) for one in found),
            'hakbuilder.json: every Overlays entry names its Pack and Over')
    return [(one['Pack'], one['Over']) for one in found]


def record_bases(repo, companion, base, names):
    """Note in sources/<companion>/bases.json the base picture each named companion picture was made from, by hash.
    Called by the companion's build for every picture it writes over one of the base's."""
    repo = Path(repo)
    require((repo / companion).is_dir() and (repo / base).is_dir(), f'{companion} and {base} are both packs of {repo}')
    folder = repo / 'sources' / companion; folder.mkdir(parents=True, exist_ok=True); record = folder / BASES
    told = json.loads(record.read_text(encoding='utf-8-sig')) if record.is_file() else {'schemaVersion': 1, 'kind': BASES_KIND, 'base': base, 'pictures': {}}
    require(told.get('kind') == BASES_KIND and told.get('base') == base, f'{record} is not the bases record of {companion} over {base}')
    for name in names:
        made = [path for path in (repo / companion).iterdir() if path.stem.lower() == name.lower() and path.suffix.lower() in OVERLAID]
        under = [path for path in (repo / base).iterdir() if path.stem.lower() == name.lower() and path.suffix.lower() in OVERLAID]
        require(made and under, f'{name}: {companion} and {base} each hold a picture of that name before it is recorded')
        told['pictures'][name.lower()] = {'base': sorted(f'{base}/{path.name}' for path in under), 'sha256': {path.name: _sha(path) for path in sorted(under)},
                                          'made': {path.name: _sha(path) for path in sorted(made)}}
    record.write_text(json.dumps(told, indent=1, sort_keys=True) + '\n', encoding='utf-8', newline='\n')
    return record


def companion_problems(repo, companion, base):
    """Files of a companion pack (pictures, materials, TXI) that shadow a base file they were not made from, as it is now."""
    repo = Path(repo); record = repo / 'sources' / companion / BASES; told = []
    held = {}
    for pack in (companion, base):
        for path in (repo / pack).iterdir() if (repo / pack).is_dir() else ():
            if path.suffix.lower() in OVERLAID:
                held.setdefault(pack, {}).setdefault(path.stem.lower(), []).append(path)
    shared = sorted(set(held.get(companion, {})) & set(held.get(base, {})))
    pictures = json.loads(record.read_text(encoding='utf-8-sig'))['pictures'] if record.is_file() else {}
    for name in shared:
        row = pictures.get(name)
        now = {path.name: _sha(path) for path in held[base][name]}
        made = {path.name: _sha(path) for path in held[companion][name]}
        if row is None:
            told.append(f'{companion}: {name} shadows {base}\'s file of that name and {companion}/{BASES} does not say what it was made from')
        elif row['sha256'] != now:
            told.append(f'{companion}: {name} was made from {base}\'s file as it was; that file changed since, so rebuild it')
        elif row['made'] != made:
            told.append(f'{companion}: {name} changed since its build recorded it')
    told += [f'{companion}/{BASES}: {name} has a row and no file of the companion shadows a base one now: take the row away' for name in sorted(set(pictures) - set(shared))]
    return told


def in_scope(repo):
    """Every pack folder of `repo` outside the plan's scope exclusions."""
    return [path.name for path in sorted(Path(repo).glob('srn_*')) if path.is_dir() and path.name not in OUT_OF_SCOPE]


def default_packs(repo):
    return [name for name in in_scope(repo) if any((Path(repo) / name).glob('*.mtr'))]


def run(repo, packs=None, only=None, full=(), stock=None, models=True):
    repo = Path(repo); packs = list(packs or default_packs(repo)); only = {name.lower() for name in only} if only else None
    missing = [pack for pack in packs if not (repo / pack).is_dir()]
    require(not missing, 'No such pack: ' + ', '.join(missing))  # a misspelt --pack would check nothing and pass
    full = {name.lower() for name in full}; index = picture_index(repo, stock); problems = []; materials = 0; drawn = set()
    pairs = overlays(repo); above = {under: top for top, under in pairs}
    # A base material its companion holds a material of the same name over is never drawn: the companion's is checked.
    hidden = {(under, path.stem.lower()) for top, under in pairs if (repo / top).is_dir() for path in (repo / top).glob('*.mtr')}
    chosen = [path for pack in packs for path in sorted((repo / pack).glob('*.mtr'))
              if (only is None or path.stem.lower() in only) and (pack, path.stem.lower()) not in hidden]
    # A base checked alone is checked as the game draws it: the companion's material in place of each it hides
    # (review of PR 211), so `--pack srn_placeable` does not pass on materials that are never drawn.
    chosen += [repo / top / f'{name}.mtr' for top, under in pairs if under in packs and top not in packs
               for pack, name in sorted(hidden) if pack == under and (only is None or name in only)]
    # Every pack's materials, not only those chosen: a lights-out or halo variant checked alone (`--only`) is still
    # envkit's when the material whose maps it names is.
    every = {path.stem.lower() for pack in in_scope(repo) for path in (repo / pack).glob('*.mtr')} | {path.stem.lower() for path in chosen}
    theirs = envkit_materials(repo, every); excused = exceptions(repo); used = set(); notes = []; sized = set()
    for path in chosen:
        materials += 1; drawn.add(path.stem.lower())
        # A lights-out or halo material (`<name>_o`, `<name>_h`) is swapped in by script and drawn by no model: it is
        # envkit's when the maps it names are those of a material envkit's models draw.
        stems = {path.stem.lower()} | {next((texture[:-2] for one in MAPS if texture.endswith(one)), texture)
                                       for texture in material_textures(path.read_text(encoding='latin-1')).values()}
        for one in material_problems(path, index, full, envkit=bool(stems & theirs), sized=sized, above=above):
            if one.startswith(SIZE) and path.stem.lower() in excused:
                used.add(path.stem.lower())
            elif one.startswith(NOTE):
                notes.append(one[len(NOTE):])
            else:
                problems.append(one[len(SIZE):] if one.startswith(SIZE) else one)
    checked = {path.stem.lower() for path in chosen}
    # Stale only where a size rule was applied and passed: a map given --full, or one that is no standard DDS, was not sized.
    problems += [f'{EXCEPTIONS}: {name} keeps its maps within their rule now; take it off the list' for name in sorted((set(excused) & checked & sized) - used)]
    if used:
        notes.append(f'{len(used)} materials keep oversized maps on the exception list ({EXCEPTIONS})')
    left = 0
    if models:
        found, left = model_problems(repo, in_scope(repo), drawn)
        problems += [f'{model}: {one}' for model, lines in sorted(found.items()) for one in lines]
    for top, under in pairs:
        if top in packs or under in packs:  # a base picture edited after its companion was built is the base's change
            problems += companion_problems(repo, top, under)
    problems = list(dict.fromkeys(problems)); notes = list(dict.fromkeys(notes))  # a map several materials name is told once
    return {'packs': packs, 'materials': materials, 'envkitMaterials': len(theirs & checked), 'compiledModelsLeft': left, 'problems': problems, 'notes': notes}


def main(argv=None):
    parser = argparse.ArgumentParser(prog='python -m tools.pbr.check', description=__doc__.split('\n\n')[0])
    parser.add_argument('--repo', default='.')
    parser.add_argument('--pack', action='append', help='a pack to check (repeat); every in-scope pack with materials by default')
    parser.add_argument('--only', action='append', help='a material to check (repeat), by its name')
    parser.add_argument('--full', action='append', default=[], help='a texture a review gave full-resolution maps (repeat)')
    parser.add_argument('--stock', help='a folder of the base game\'s pictures, for materials that name one')
    parser.add_argument('--no-models', action='store_true', help='leave the models\' texture coordinates unchecked')
    parser.add_argument('--json', help='write the result here as well')
    args = parser.parse_args(argv)
    told = run(args.repo, args.pack, args.only, args.full, args.stock, not args.no_models)
    for one in told['problems']:
        print(one)
    for one in told['notes']:
        print(NOTE + one)
    print(f"{told['materials']} materials in {len(told['packs'])} packs, {len(told['problems'])} problems, {len(told['notes'])} notes; "
          f"{told['compiledModelsLeft']} compiled models without a source not read")
    if args.json:
        Path(args.json).write_text(json.dumps(told, indent=1) + '\n', encoding='utf-8', newline='\n')
    return 1 if told['problems'] else 0


if __name__ == '__main__':
    sys.exit(main())
