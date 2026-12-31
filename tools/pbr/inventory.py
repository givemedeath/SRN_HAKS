"""The PBR upfit's scope as textures: which textures the in-scope models draw, where each lives, which already have a
material, and how many bytes their maps would add to each pack.

Scope (docs/pbr/plan.md): the tile models the srx01 and srx02 sets draw, wherever they live; the placeables listed in
srn_2da/placeables.2da (srn_placeable and srn_envprop); every door and weapon model. A model is read as tilekit reads
it: from its ASCII source where the pack ships it compiled, with the rendered surface of each texture measured; a
compiled model with no source gives its texture names (whole words of its bytes that a pack holds as a picture) and
no surface.

    python -m tools.pbr.inventory OUTPUT [--repo .]

writes OUTPUT/inventory.json, OUTPUT/textures.csv and OUTPUT/summary.md.
"""
import argparse
import csv
import io
import json
import re
import struct
import sys
from pathlib import Path

TILESETS = ('srx01', 'srx02')
PLACEABLE_PACKS = ('srn_placeable', 'srn_envprop', 'srn_envbuild')
WHOLE_PACKS = {'doors': 'srn_door', 'weapons': 'srn_weapon'}
PICTURES = ('tga', 'dds', 'plt')
LIMIT = 1900 * 2 ** 20  # build margin under the 2 GiB a pack can hold (docs/pbr/plan.md, Packs)
MAP_SIDE = 1024          # maps at half the colour size, capped at 1K
MIPS = 4 / 3
WORD = re.compile(rb'[A-Za-z0-9_\-]{3,16}')
# Where each scope's new maps go: tiles stay in their own packs (their models are compiled again with tangents),
# placeables go to the companion pack, doors and weapons to their own.
DESTINATION = {'placeables': 'srn_plc_pbr', 'envprops': 'srn_envprop', 'doors': 'srn_door', 'weapons': 'srn_weapon'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def picture_size(path):
    """(width, height) of a TGA, DDS (standard or BioWare) or PLT, from its header; None when unreadable."""
    path = Path(path)
    with path.open('rb') as file:
        head = file.read(24)
    kind = path.suffix.lower()
    if kind == '.plt' and len(head) >= 24 and head[:4] == b'PLT ':
        return struct.unpack_from('<II', head, 16)
    from tools.tilekit.inventory import picture_size as tile_size
    return tile_size(path)


def picture_alpha(path):
    """Whether a picture's header says it holds alpha (a 32-bit TGA, a DXT3/DXT5 DDS, a 4-byte BioWare DDS), so its
    de-lit colour map is DXT5. A header can claim alpha it never uses: the budget errs high, not low."""
    path = Path(path)
    with path.open('rb') as file:
        head = file.read(88)
    kind = path.suffix.lower()
    if kind == '.tga' and len(head) >= 18:
        return head[16] == 32
    if kind == '.dds' and head[:4] == b'DDS ' and len(head) >= 88:
        return head[84:88] in (b'DXT3', b'DXT5')
    if kind == '.dds' and len(head) >= 12:
        return struct.unpack_from('<I', head, 8)[0] == 4
    return False


CELL = re.compile(r'"[^"]*"|\S+')  # a 2DA cell: double quotes only; an apostrophe or backslash in a label is text


def cells_of(line):
    """The cells of a 2DA row, its double-quoted ones unquoted."""
    return [cell[1:-1] if cell.startswith('"') and cell.endswith('"') and len(cell) > 1 else cell for cell in CELL.findall(line)]


def listed_placeables(repo):
    """Lower-case model names srn_2da/placeables.2da lists."""
    lines = (Path(repo) / 'srn_2da' / 'placeables.2da').read_text(encoding='latin-1').splitlines()
    column = lines[2].split().index('ModelName') + 1
    found = set()
    for line in lines[3:]:
        cells = cells_of(line)
        if len(cells) > column and cells[column] != '****':
            found.add(cells[column].lower())
    return found


def pictures(repo):
    """{texture: [{pack, type, width, height, bytes}]} of every picture in every pack, and {texture: [pack]} of materials."""
    copies, materials = {}, {}
    for pack in sorted(Path(repo).glob('srn_*')):
        if not pack.is_dir():
            continue
        for path in pack.iterdir():
            kind = path.suffix.lower().lstrip('.')
            name = path.stem.lower()
            if kind in PICTURES:
                size = picture_size(path)
                copies.setdefault(name, []).append({'pack': pack.name, 'type': kind, 'bytes': path.stat().st_size, 'alpha': picture_alpha(path),
                                                    **({'width': int(size[0]), 'height': int(size[1])} if size else {})})
            elif kind == 'mtr':
                materials.setdefault(name, []).append(pack.name)
    return copies, materials


def model_textures(repo, path, known):
    """({texture: square metres or None}, form) of one pack model: measured from its ASCII (or its source), else the
    names a compiled model holds that a pack has a picture of."""
    from tools.tilekit import compiled, inventory
    data = compiled.source(repo, path).read_bytes()
    if not inventory.compiled(data):
        return inventory.surfaces(data.decode('cp1252', errors='replace')), 'uncompiled'
    names = {word.decode('ascii').lower() for word in WORD.findall(data)} & known
    return {name: None for name in names}, 'compiled'


def map_bytes(width, height, alpha=False, colour=True):
    """Bytes the new files of one texture add: normal (DXN, 1 B/px), shine and roughness (DXT5A, 0.5 B/px each) at half
    size capped at 1K, and a de-lit colour map (DXT1 0.5 B/px, DXT5 1 B/px with alpha) at full size; mips included."""
    half_w, half_h = min(max(width // 2, 64), MAP_SIDE), min(max(height // 2, 64), MAP_SIDE)
    # A PLT keeps its channels and gets no de-lit colour map (plan, Map standard): only its maps are added.
    return int((half_w * half_h * 2.0 + (width * height * (1.0 if alpha else 0.5) if colour else 0.0)) * MIPS)


def scope_models(repo):
    """{scope: {model: pack file path}} of every in-scope model, in the first pack (sorted) that holds it."""
    from tools.tilekit import inventory
    repo = Path(repo)
    held = {}
    for pack in sorted(repo.glob('srn_*')):
        if pack.is_dir():
            for path in pack.glob('*.mdl'):
                held.setdefault(path.stem.lower(), path)
    scopes = {'tiles': {}, 'placeables': {}, 'envprops': {}, 'doors': {}, 'weapons': {}}
    for tileset in TILESETS:
        for model in inventory.drawn_models(repo, tileset):
            if model in held:
                scopes['tiles'][model] = held[model]
    listed = listed_placeables(repo)
    for scope, pack in (('placeables', 'srn_placeable'), ('envprops', 'srn_envprop'), ('envprops', 'srn_envbuild')):
        for path in (repo / pack).glob('*.mdl'):
            if path.stem.lower() in listed:
                scopes[scope][path.stem.lower()] = path
    for scope, pack in WHOLE_PACKS.items():
        for path in (repo / pack).glob('*.mdl'):
            scopes[scope][path.stem.lower()] = path
    return scopes


def build(repo):
    repo = Path(repo)
    copies, materials = pictures(repo)
    known = set(copies)
    scopes = scope_models(repo)
    textures, forms = {}, {}
    for scope, models in scopes.items():
        for model, path in sorted(models.items()):
            found, form = model_textures(repo, path, known)
            forms[(scope, form)] = forms.get((scope, form), 0) + 1
            for name, area in found.items():
                if name in ('null', ''):
                    continue
                entry = textures.setdefault(name, {'name': name, 'scopes': set(), 'models': set(), 'surface': 0.0})
                entry['scopes'].add(scope); entry['models'].add(model)
                if area:
                    entry['surface'] += area
    rows = []
    for name, entry in textures.items():
        held = copies.get(name, [])
        largest = max(held, key=lambda one: one.get('width', 0) * one.get('height', 0), default=None)
        status = 'done' if name in materials else ('stock' if not held else 'todo')
        width, height = (largest.get('width'), largest.get('height')) if largest else (None, None)
        scope = sorted(entry['scopes'])[0] if len(entry['scopes']) == 1 else 'shared'
        if 'tiles' in entry['scopes']:
            destination = (largest['pack'] if largest['pack'] != 'srn_placeable' else 'srn_plc_pbr') if largest else None
        else:
            destination = DESTINATION.get(sorted(entry['scopes'] - {'tiles'})[0]) if entry['scopes'] - {'tiles'} else None
        added = map_bytes(width, height, alpha=bool(largest.get('alpha')), colour=not any(one['type'] == 'plt' for one in held)) if status == 'todo' and width and height else 0
        rows.append({'name': name, 'status': status, 'scope': scope, 'scopes': sorted(entry['scopes']), 'models': len(entry['models']),
                     'surface': round(entry['surface'], 2), 'width': width, 'height': height,
                     'plt': any(one['type'] == 'plt' for one in held), 'copies': sorted({one['pack'] for one in held}),
                     'material': materials.get(name, []), 'destination': destination, 'addedBytes': added})
    rows.sort(key=lambda row: (row['status'] != 'todo', -row['surface'], row['name']))
    packs = {}
    for pack in sorted(repo.glob('srn_*')):
        if pack.is_dir():
            packs[pack.name] = sum(path.stat().st_size for path in pack.iterdir() if path.is_file())
    budget = {}
    for row in rows:
        if row['addedBytes'] and row['destination']:
            one = budget.setdefault(row['destination'], {'now': packs.get(row['destination'], 0), 'added': 0, 'textures': 0})
            one['added'] += row['addedBytes']; one['textures'] += 1
    for one in budget.values():
        one['after'] = one['now'] + one['added']; one['fits'] = one['after'] <= LIMIT
    return {'schemaVersion': 1, 'models': {scope: len(models) for scope, models in scopes.items()},
            'forms': {f'{scope}:{form}': count for (scope, form), count in sorted(forms.items())},
            'textures': rows, 'budget': dict(sorted(budget.items())),
            'counts': {status: sum(1 for row in rows if row['status'] == status) for status in ('todo', 'done', 'stock')}}


def table(told):
    out = io.StringIO(); writer = csv.writer(out, lineterminator='\n')
    writer.writerow(['texture', 'status', 'scope', 'models', 'surface_m2', 'width', 'height', 'plt', 'copies', 'material', 'destination', 'added_bytes'])
    for row in told['textures']:
        writer.writerow([row['name'], row['status'], row['scope'], row['models'], row['surface'], row['width'] or '', row['height'] or '',
                         int(row['plt']), ' '.join(row['copies']), ' '.join(row['material']), row['destination'] or '', row['addedBytes']])
    return out.getvalue()


def summary(told):
    mib = lambda value: f'{value / 2 ** 20:,.0f}'
    lines = ['# PBR inventory', '', '| Scope | Models |', '| --- | --- |']
    lines += [f'| {scope} | {count:,} |' for scope, count in told['models'].items()]
    lines += ['', 'Model forms: ' + ', '.join(f'{key} {value:,}' for key, value in told['forms'].items()), '',
              '| Status | Textures |', '| --- | --- |'] + [f'| {status} | {count:,} |' for status, count in told['counts'].items()]
    lines += ['', '| Pack | Now (MiB) | Added (MiB) | After (MiB) | Textures | Fits 1,900 MiB |', '| --- | --- | --- | --- | --- | --- |']
    lines += [f'| {pack} | {mib(one["now"])} | {mib(one["added"])} | {mib(one["after"])} | {one["textures"]:,} | {"yes" if one["fits"] else "no"} |'
              for pack, one in told['budget'].items()]
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('output')
    parser.add_argument('--repo', default=str(Path(__file__).resolve().parents[2]))
    args = parser.parse_args(argv)
    told = build(args.repo)
    output = Path(args.output); output.mkdir(parents=True, exist_ok=True)
    (output / 'inventory.json').write_text(json.dumps(told, indent=2) + '\n', encoding='utf-8', newline='\n')
    (output / 'textures.csv').write_text(table(told), encoding='utf-8', newline='\n')
    (output / 'summary.md').write_text(summary(told), encoding='utf-8', newline='\n')
    print(summary(told))
    return 0


if __name__ == '__main__':
    sys.exit(main())
