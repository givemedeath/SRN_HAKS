"""Saved areas of a tileset whose height step shrank (srx01, 2026-12-07: 15 m to 1 m, so ramp tiles rise 10%).

An area lays a tile `Tile_Height` steps up: the engine and the Toolset place it at Tile_Height x Transition metres.
With the step `scale` times smaller, a tile laid before keeps its place when its Tile_Height is `scale` times larger:
a tile raised one 15 m step is raised fifteen 1 m steps, 15 m either way. Nothing else in an area names a tile's
height: creatures, placeables, doors, triggers, waypoints, sounds and the start point stand at their own metres in the
.git, .ifo and .are, and a tile's door hooks and walkmesh are in the tile's own frame, so all of them stay where they
were once the tile is. The tile models and their walkmeshes are unchanged; the merged set's corner, rule and edge
heights are multiplied by the same scale (`merge.scaled`).

An area is legacy (migrated) or current (left alone): current when it lays a tile the legacy set did not have (a ramp,
number `legacy` or above) or a tile at `scale` steps or more (no legacy area stands 15 x 15 m up); legacy otherwise.
Only areas of `tileset` are touched. The originals are never changed: migrated copies go to a folder of their own,
with a report of every area: its heights before and after, the legacy raised tiles it lays, and anything that needs a
person (`REVIEW`)."""
import json
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from . import require

LEGACY_TILES = 1626  # srx01's tiles before the ramps: 0..1625
# Legacy raised tiles whose geometry does not reach the set's 15 m raise: a person checks what stands beside them.
REVIEW = {
    429: 'srt04_a02_01 Arcology edge: raised corners declared one 15 m step, geometry and walkmesh reach 10 m',
    430: 'srt04_a02_02 Arcology edge with window: raised corners declared one 15 m step, geometry reaches 10 m; door hook at Z 2.0 in the tile',
    431: 'srt04_a04_01 Arcology corner: raised corner declared one 15 m step, geometry reaches 10 m',
    432: 'srt04_a05_01 Arcology gate: raised corners declared one 15 m step, geometry reaches 10 m, walkmesh 3 m; door hook at Z 0',
    433: 'srt04_a05_02 Arcology gate: raised corners declared one 15 m step, geometry reaches 10 m; door hook at Z 0',
}
# What holds for every legacy raised tile under the 1 m step (Toolset, 2026-12-07; docs/tilesets/srx01/ramp-validation.md).
REPAINT = ('legacy raised tiles load, save and walk as before once migrated, but cannot be painted again in the Toolset: '
           'it answers a 15 m raise with 1 m ramps and never places the tile. Moving or re-laying one is manual work '
           "(the area's Tile_ID and Tile_Height) until a raised set is made for the 1 m step")
LIMITATIONS = [REPAINT, 'no tile spans 1 m to 15 m: a legacy cliff or stair stands only on ground at a multiple of 15 m',
               "ramps on the area's outer ring show a wedge of sky under the border: keep them one tile in"]


def _tool(name):
    from tools.phenotypes import tool_runtime
    return str(tool_runtime.tool(name))


def _run(arguments, cwd=None):
    result = subprocess.run(arguments, capture_output=True, timeout=600, cwd=cwd, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    require(result.returncode == 0, f'{Path(arguments[0]).name} failed: ' + result.stderr.decode(errors='replace')[-2000:])
    return result.stdout


def raised_tiles(set_text, legacy=LEGACY_TILES):
    """{tile number: its corner heights (BL, BR, TL, TR)} of the legacy tiles with a raised corner, from the set."""
    from . import inventory
    found = {}
    for section, keys in inventory.sections(set_text):
        if section.startswith('TILE') and section[4:].isdigit() and int(section[4:]) < legacy:
            keys = dict(keys); heights = tuple(int(keys[f'{corner}Height']) for corner in ('BottomLeft', 'BottomRight', 'TopLeft', 'TopRight'))
            if any(heights):
                found[int(section[4:])] = heights
    return found


def migrate_area(are, tileset='srx01', scale=15, legacy=LEGACY_TILES, raised=None):
    """(the area again, or None when it is left as it is, its report entry) from an area's JSON (nwn_gff's)."""
    said = are.get('Tileset', {}).get('value', '')
    entry = {'tileset': said, 'width': are['Width']['value'], 'height': are['Height']['value']}
    if said.lower() != tileset.lower():
        return None, {**entry, 'state': 'other tileset'}
    tiles = are['Tile_List']['value']; ids = [one['Tile_ID']['value'] for one in tiles]; heights = [one['Tile_Height']['value'] for one in tiles]
    entry.update({'tiles': len(tiles), 'heightsBefore': dict(sorted(Counter(heights).items()))})
    used = sorted({tile for tile in ids if raised and tile in raised})
    entry['legacyRaisedTiles'] = {str(tile): ids.count(tile) for tile in used}
    if any(tile >= legacy for tile in ids) or max(heights, default=0) >= scale:
        return None, {**entry, 'state': 'current', 'why': 'lays a ramp or a tile 15 or more steps up: already in 1 m steps'}
    require(min(heights, default=0) >= 0, 'A tile is below the ground')
    for one in tiles:
        one['Tile_Height']['value'] *= scale
    entry.update({'state': 'migrated', 'heightsAfter': dict(sorted(Counter(one['Tile_Height']['value'] for one in tiles).items()))})
    entry['review'] = [f'{REVIEW[tile]} (laid {ids.count(tile)} times)' for tile in used if tile in REVIEW]
    if used:
        entry['manual'] = REPAINT
    return are, entry


def _area_files(paths):
    for path in paths:
        path = Path(path)
        if path.is_dir():
            yield from sorted(found for found in path.rglob('*') if found.suffix.lower() in ('.are', '.mod'))
        else:
            yield path


def _migrate_are(path, out, tileset, scale, raised, dry, gff):
    are = json.loads(_run([gff, '-i', str(path), '-k', 'json']).decode('utf-8'))
    changed, entry = migrate_area(are, tileset, scale, raised=raised)
    if changed is not None and not dry:
        with tempfile.TemporaryDirectory() as folder:
            staged = Path(folder) / (path.stem + '.are.json'); staged.write_text(json.dumps(changed), encoding='utf-8')
            _run([gff, '-i', str(staged), '-o', str(out)])
    return entry


def migrate_paths(paths, out, tileset='srx01', scale=15, repo=None, *, dry=False):
    """Migrate every .are and .mod of `paths` into `out` (a .mod's copy has each of its areas migrated), and write
    `out`/migration-report.json. Returns the report."""
    repo = Path(repo) if repo else Path(__file__).resolve().parents[2]; out = Path(out); out.mkdir(parents=True, exist_ok=True)
    raised = raised_tiles((repo / f'srn_t_{tileset}' / f'{tileset}.set').read_bytes().decode('cp1252'))
    gff, erf = _tool('nwn_gff'), _tool('nwn_erf'); report = {'schemaVersion': 1, 'kind': 'tilekit-height-migration', 'tileset': tileset, 'scale': scale,
                                                           'rule': 'Tile_Height x scale; objects keep their metres', 'limitations': LIMITATIONS, 'files': []}
    for path in _area_files(paths):
        if path.suffix.lower() == '.are':
            entry = _migrate_are(path, out / path.name, tileset, scale, raised, dry, gff)
            report['files'].append({'file': str(path), 'areas': {path.stem: entry}})
            continue
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder); _run([erf, '-x', '-f', str(path.resolve())], cwd=folder); areas = {}
            for are in sorted(folder.glob('*.are')):
                areas[are.stem] = _migrate_are(are, are, tileset, scale, raised, dry, gff)
            if not dry and any(entry['state'] == 'migrated' for entry in areas.values()):
                _run([erf, '-c', '-f', str((out / path.name).resolve()), '-e', 'MOD', *sorted(one.name for one in folder.iterdir())], cwd=folder)
            elif not dry:
                shutil.copyfile(path, out / path.name)
            report['files'].append({'file': str(path), 'areas': areas})
    (out / 'migration-report.json').write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8', newline='\n')
    return {'files': len(report['files']), 'migrated': sum(entry['state'] == 'migrated' for one in report['files'] for entry in one['areas'].values()),
            'review': sorted({line for one in report['files'] for entry in one['areas'].values() for line in entry.get('review', ())}),
            'manual': sum('manual' in entry for one in report['files'] for entry in one['areas'].values())}
