"""A base-game tileset copied into a pack of its own under a new name (srx02 release D, user 2026-11-27: the caverns
from Beholder Caves `tib01`, the sewers from Steamworks `tsw01`).

A pack that shipped the base tiles under their own names would restyle the base set in every module that loads it, so
every model the set and its edge table name (`tib01_a01_01`) is copied as the new set's (`sxc01_a01_01`): the model,
its walkmesh, the set file, the palette and the edge table. Models other tilesets share (`tall_*`) keep their names
and stay the game's, as do the textures (the area-map pictures are copied under names of their own, `minimaps`): a copy's textures get names of their own when they are restyled
(`retexture`), as base-game textures are never changed in place.

The models come out of the game compiled (tib01) or as ASCII (tsw01, NWmax's); the compiled ones are decompiled by NeverBlender (`neverblender_mdl.decompile_files`)
and written as ASCII into the pack, for `compile --adopt` to keep as sources and compile."""
import re
import subprocess
import tempfile
from pathlib import Path

from . import TILE_MODEL, inventory, require

RESREF = 16
TOKEN = re.compile(r'[A-Za-z0-9_]+')


def names(set_text, edge_text, old, new):
    """{old model, lower case: its copy's name} of every model the set and its edge table name that is the set's own
    (begins with `old_`). The copy's name is `new` in place of `old`."""
    tiles = {tile['model'].lower() for tile in inventory.read_set(set_text)['tiles']}; found = set(tiles)
    rows = [line.split() for line in edge_text.replace('\r', '').split('\n')[3:] if line.strip()]
    found |= {row[-1].lower() for row in rows if len(row) > 1}
    prefix = old.lower() + '_'
    mapped = {name: new.lower() + name[len(old):] for name in sorted(found) if name.startswith(prefix)}
    long = [new for name, new in mapped.items() if len(new) > (TILE_MODEL if name in tiles else RESREF)]  # an edge model is no tile of an area
    require(not long, f'Copies named past 16 characters, or tile models past {TILE_MODEL} (tilekit.TILE_MODEL): ' + ', '.join(long))
    return mapped


def renamed(text, mapped):
    """The text with every word that is, or begins with, a model of `mapped` (any case) named for its copy: the model
    and its nodes, among them the main and source lights the engine finds by the model's name (`<model>ml1`).
    Textures are other words and are left."""
    keys = sorted(mapped, key=len, reverse=True)

    def one(word):
        low = word.group(0).lower()
        for key in keys:
            if low.startswith(key):
                return mapped[key] + word.group(0)[len(key):]
        return word.group(0)
    return TOKEN.sub(one, text)


def set_file(text, mapped, old, new):
    """The set file of the copy: its models renamed, its Name the new one, every line ending CRLF (the client falls
    over on bare LF, 2026-11-27)."""
    lines = []
    for line in text.replace('\r\n', '\n').split('\n'):
        key, equals, value = line.partition('=')
        if equals and key.strip().lower() == 'model':
            line = f'{key}={mapped.get(value.strip().lower(), value.strip())}'
        elif equals and key.strip().lower() == 'name' and value.strip().lower() == old.lower():
            line = f'{key}={new.upper()}'
        lines.append(line)
    return '\r\n'.join(lines)


def palette(document, mapped):
    """The palette (nwn_gff JSON) with each RESREF that names a copied model renamed."""
    def walk(value):
        if isinstance(value, dict):
            for key, inner in value.items():
                if key == 'RESREF' and isinstance(inner, dict) and isinstance(inner.get('value'), str):
                    inner['value'] = mapped.get(inner['value'].lower(), inner['value'])
                else:
                    walk(inner)
        elif isinstance(value, list):
            for inner in value:
                walk(inner)
    walk(document)
    return document


def _run(tool, arguments, **more):
    from tools.phenotypes import tool_runtime
    result = subprocess.run([str(tool_runtime.tool(tool)), *map(str, arguments)], capture_output=True, **more)
    require(result.returncode == 0, f'{tool} failed: ' + result.stderr.decode(errors='replace')[-600:])
    return result.stdout


def extract(game, names_wanted, folder, *, optional=()):
    """Write each resource `names_wanted` (file names) out of the game install into `folder`; one of `optional` the
    game lacks (an edge model's walkmesh) is left out."""
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    for name in names_wanted:
        try:
            (folder / name).write_bytes(_run('nwn_resman_cat', ['--root', game, '--no-ovr', name]))
        except ValueError:
            if name not in optional:
                raise
    return folder


def minimap_names(set_text, old, new):
    """{old area-map picture, lower case: the copy's own} of every ImageMap2D the set names: what follows the old set's
    name in it, after `mi_<new>` (tib01's `miib01_a02` is `mi_sxc01_a02`, tsw01's `MI_tsw01_a01_01` is
    `mi_sxs01_a01_01`). Pictures of shared tiles keep their names."""
    found = {value.strip().lower() for name, keys in inventory.sections(set_text) for key, value in keys.items() if key.lower() == 'imagemap2d' and value.strip()}
    mapped = {}
    for picture in sorted(found):
        at = picture.rfind(old.lower()[1:])
        if at < 0:  # a shared tile's picture (`MI_tall_a01_01`) stays the game's, as the tile does
            continue
        mapped[picture] = f'mi_{new.lower()}{picture[at + len(old) - 1:]}'
    long = [one for one in mapped.values() if len(one) > RESREF]
    require(not long, 'Area-map pictures named past 16 characters: ' + ', '.join(long))
    twice = sorted({one for one in mapped.values() if list(mapped.values()).count(one) > 1})
    require(not twice, "Area-map pictures that would share a copy's name: " + ', '.join(twice))
    return mapped


def minimaps(repo, game, old, new, pack=None):
    """Give the copy `new` area-map pictures of its own: each one its set names, out of the game under its new name into
    the pack (`srn_t_<new>/`, or `pack`), and the set pointed at them. {picture: copy}."""
    pack = Path(pack) if pack else Path(repo) / f'srn_t_{new}'; path = pack / f'{new}.set'; text = path.read_bytes().decode('cp1252')
    mapped = minimap_names(text, old, new)
    lines, pointed = [], set()
    for line in text.replace('\r\n', '\n').split('\n'):  # written CRLF whatever it was read with: the client falls over on bare LF
        key, equals, value = line.partition('=')
        if equals and key.strip().lower() == 'imagemap2d' and value.strip().lower() in mapped:
            pointed.add(value.strip().lower()); line = f'{key}={mapped[value.strip().lower()]}'
        lines.append(line)
    require(pointed == set(mapped), 'Pictures the set was not pointed at: ' + ', '.join(sorted(set(mapped) - pointed)))
    with tempfile.TemporaryDirectory() as work:  # every picture out of the game before any goes into the pack
        extract(game, [f'{name}.tga' for name in mapped], work)
        for name, copy_name in mapped.items():
            (pack / f'{copy_name}.tga').write_bytes((Path(work) / f'{name}.tga').read_bytes())
    path.write_bytes('\r\n'.join(lines).encode('cp1252'))
    return mapped


def copy(repo, game, old, new, blender, addon):
    """Write the copy of base tileset `old` as `new`: `srn_t_<new>/` (ASCII models, walkmeshes, set, palette) and
    `srn_2da/<new>_edge.2da` (where the base set has an edge table). Everything is made in a work folder first and moved
    in only when all of it is made, so a copy that fails leaves nothing behind. {models, set, edge, palette}."""
    import json
    import shutil
    from tools.phenomorpher.phenomorpher.engine import neverblender_mdl
    repo = Path(repo); pack = repo / f'srn_t_{new}'
    require(not pack.exists(), f'{pack.name} is there already: a copy is made once, then changed in its pack')
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        extract(game, [f'{old}.set', f'{old}_edge.2da', f'{old}palstd.itp'], work, optional={f'{old}_edge.2da'})
        edge = work / f'{old}_edge.2da'
        set_text = (work / f'{old}.set').read_bytes().decode('cp1252'); edge_text = edge.read_bytes().decode('cp1252') if edge.is_file() else ''
        mapped = names(set_text, edge_text, old, new)
        extract(game, [f'{name}.{kind}' for name in mapped for kind in ('mdl', 'wok')], work / 'base', optional={f'{name}.wok' for name in mapped})
        out = work / 'ascii'; out.mkdir()
        binary = [name for name in mapped if inventory.compiled((work / 'base' / f'{name}.mdl').read_bytes())]
        for name in set(mapped) - set(binary):  # a base set may ship ASCII (Steamworks' are NWmax's)
            (out / f'{name}.mdl').write_bytes((work / 'base' / f'{name}.mdl').read_bytes())
        if binary:
            require(blender and addon, f'{len(binary)} of the models are compiled: a copy needs --blender and --addon (NeverBlender decompiles them)')
            neverblender_mdl.decompile_files(blender, addon, [(work / 'base' / f'{name}.mdl', out / f'{name}.mdl') for name in binary])
        made = work / 'pack'; made.mkdir()
        for name, copy_name in mapped.items():
            model = out / f'{name}.mdl'
            require(model.is_file(), f'{name}.mdl did not decompile')
            (made / f'{copy_name}.mdl').write_bytes(renamed(model.read_bytes().decode('cp1252'), mapped).encode('cp1252'))
            walk = work / 'base' / f'{name}.wok'
            if walk.is_file() and walk.stat().st_size:
                (made / f'{copy_name}.wok').write_bytes(renamed(walk.read_bytes().decode('cp1252'), mapped).encode('cp1252'))
        (made / f'{new}.set').write_bytes(set_file(set_text, mapped, old, new).encode('cp1252'))
        document = json.loads(_run('nwn_gff', ['-i', work / f'{old}palstd.itp', '-k', 'json']))
        (work / 'palette.json').write_text(json.dumps(palette(document, mapped)), encoding='utf-8')
        _run('nwn_gff', ['-i', work / 'palette.json', '-o', made / f'{new}palstd.itp'])
        pictures = minimaps(repo, game, old, new, pack=made)
        table = repo / 'srn_2da' / f'{new}_edge.2da'
        require(not edge_text or not table.exists(), f'{table.name} is there already')
        shutil.copytree(made, pack)
        if edge_text:
            table.write_bytes(renamed(edge_text, mapped).encode('cp1252'))
    return {'models': len(mapped), 'minimaps': len(pictures), 'set': f'{pack.name}/{new}.set', 'edge': f'srn_2da/{new}_edge.2da' if edge_text else None,
            'palette': f'{pack.name}/{new}palstd.itp'}
