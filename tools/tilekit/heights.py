"""Saved areas of a tileset whose height step shrank (srx01, 2026-12-07: from 15 m to 1 m, so ramp tiles rise 10%,
and its raises from 15 m to 3 m, the most the Toolset's raise tool lifts at a 1 m step).

An area lays a tile `Tile_Height` steps up: the engine and the Toolset place it at Tile_Height x Transition metres.
srx01's raised tiles (cliffs, stairs, raised streets and the fences and walls along them) are rebuilt 3 m high
(`raises`), and the merged set's corners, rules and edges say 3 steps where they said one. So a saved area keeps its
shape when every Tile_Height is multiplied by `scale` (3): ground one legacy step up stands 3 m up now, on 3 m cliffs.
Flat ground at Tile_Height 0 is where it was. The area's objects stand at their own metres in the .git, .ifo and .are
and are not moved: on ground that was raised they stand (15 - 3) m higher per legacy step than the ground now is, so
an area that lays raised ground needs them moved by hand (`manual`). The retired tiles (`RETIRED`: too tall for a 3 m
raise) keep their 15 m corners and no longer match their neighbours: an area laying one needs it replaced.

An area is legacy (migrated) or current (left alone): current when it lays a tile the legacy set did not have (a ramp,
number `legacy` or above) or a tile `scale` steps up or more; legacy otherwise. (A legacy area raised three legacy
steps reads as current: migrate it by hand.) Only areas of `tileset` are touched. The originals are never changed:
migrated copies go to a folder of their own, with a report of every area: its heights before and after, the legacy
raised tiles it lays, and anything that needs a person (`review`, `manual`)."""
import json
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from . import require

LEGACY_TILES = 1626  # srx01's tiles before the ramps: 0..1625
# Legacy raised tiles retired from srx01 (docs/tilesets/srx01/raises.json): too tall for a 3 m raise.
RETIRED = {
    267: 'dgt04_f23_01 Overpass end: retired, a 3 m raise leaves no room under the deck; replace it',
    268: 'dgt04_f25_01 Overpass end: retired, a 3 m raise leaves no room under the deck; replace it',
    277: 'dgt04_d18_01 Transit tunnel entrance: retired, too low for a train at 3 m; replace it',
    278: 'dgt04_d18_02 Transit tunnel entrance: retired, too low for a train at 3 m; replace it',
    429: 'srt04_a02_01 Arcology edge: retired, a 10 m building on a 15 m raise; replace it',
    430: 'srt04_a02_02 Arcology edge with window: retired, a 10 m building on a 15 m raise (door hook at Z 2.0); replace it',
    431: 'srt04_a04_01 Arcology corner: retired, a 10 m building on a 15 m raise; replace it',
    432: 'srt04_a05_01 Arcology gate: retired, a 10 m building on a 15 m raise (door hook at Z 0); replace it',
    433: 'srt04_a05_02 Arcology gate: retired, a 10 m building on a 15 m raise (door hook at Z 0); replace it',
}
REVIEW = RETIRED  # the name earlier reports used
MOVE = ('this area lays raised ground: the raise is 3 m now, not 15 m, so creatures, placeables, doors, triggers, '
        'waypoints and transitions placed on raised ground stand 12 m too high per legacy step and must be moved down')
LIMITATIONS = ["a raise is 3 m: the Toolset lifts ground at most three 1 m steps, and srx01's cliffs, stairs and raised streets are rebuilt 3 m high",
               MOVE.replace('this area lays', 'an area that lays'),
               'the overpass ends, transit tunnel entrance and arcology edges and gates are retired (RETIRED): an area laying them needs them replaced',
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


def migrate_area(are, tileset='srx01', scale=3, legacy=LEGACY_TILES, raised=None):
    """(the area again, or None when it is left as it is, its report entry) from an area's JSON (nwn_gff's)."""
    said = are.get('Tileset', {}).get('value', '')
    entry = {'tileset': said, 'width': are['Width']['value'], 'height': are['Height']['value']}
    if said.lower() != tileset.lower():
        return None, {**entry, 'state': 'other tileset'}
    tiles = are['Tile_List']['value']; ids = [one['Tile_ID']['value'] for one in tiles]; heights = [one['Tile_Height']['value'] for one in tiles]
    entry.update({'tiles': len(tiles), 'heightsBefore': dict(sorted(Counter(heights).items()))})
    used = sorted({tile for tile in ids if raised and tile in raised})
    entry['legacyRaisedTiles'] = {str(tile): ids.count(tile) for tile in used}
    review = [f'{RETIRED[tile]} (laid {ids.count(tile)} times)' for tile in used if tile in RETIRED]  # a tool may still lay one in a current area
    if any(tile >= legacy for tile in ids) or max(heights, default=0) >= scale:
        return None, {**entry, 'state': 'current', 'why': f'lays a ramp or a tile {scale} or more steps up: already in 1 m steps', **({'review': review} if review else {})}
    require(min(heights, default=0) >= 0, 'A tile is below the ground')
    for one in tiles:
        one['Tile_Height']['value'] *= scale
    entry.update({'state': 'migrated', 'heightsAfter': dict(sorted(Counter(one['Tile_Height']['value'] for one in tiles).items()))})
    entry['review'] = review
    if used or any(heights):
        entry['manual'] = MOVE
    return are, entry


def _area_files(paths, out=None):
    """Each .are and .mod of `paths`, once, none from an `out` folder inside a scanned one (an earlier run's copies); two
    of one file name are refused, since their copies would overwrite each other in `out`."""
    out = Path(out).resolve() if out else None; seen, given = {}, set()
    for path in paths:
        path = Path(path); inside = path.is_dir() and out is not None and path.resolve() in out.parents  # an out folder inside a scanned one
        require(path.is_dir() or (path.is_file() and path.suffix.lower() in ('.are', '.mod')), f'{path} is no .are, .mod or folder of them')
        found = sorted(one for one in path.rglob('*') if one.suffix.lower() in ('.are', '.mod')) if path.is_dir() else [path]
        for one in found:
            if inside and out in one.resolve().parents:
                continue
            require(seen.setdefault(one.name.lower(), one.resolve()) == one.resolve(), f'Two areas are named {one.name} ({seen.get(one.name.lower())} and {one}): migrate them apart')
            if one.resolve() not in given:  # one area named twice (its folder and itself) is migrated once
                given.add(one.resolve()); yield one


def _migrate_are(path, out, tileset, scale, raised, dry, gff):
    are = json.loads(_run([gff, '-i', str(path), '-k', 'json']).decode('utf-8'))
    changed, entry = migrate_area(are, tileset, scale, raised=raised)
    if changed is not None and not dry:
        with tempfile.TemporaryDirectory() as folder:
            staged = Path(folder) / (path.stem + '.are.json'); staged.write_text(json.dumps(changed), encoding='utf-8')
            _run([gff, '-i', str(staged), '-o', str(out)])
    elif not dry and Path(out).resolve() != Path(path).resolve():  # left as it is: copied, so `out` holds every area given
        shutil.copyfile(path, out)
    return entry


def migrate_paths(paths, out, tileset='srx01', scale=3, repo=None, *, dry=False):
    """Migrate every .are and .mod of `paths` into `out` (a .mod's copy has each of its areas migrated), and write
    `out`/migration-report.json. Returns the report."""
    repo = Path(repo) if repo else Path(__file__).resolve().parents[2]; out = Path(out)
    found = list(_area_files(paths, out))  # every input, checked before anything is written
    clash = [str(path) for path in found if (out / path.name).resolve() == path.resolve()]
    require(not clash, f'--out would overwrite the originals {clash}: give a folder of its own')
    out.mkdir(parents=True, exist_ok=True)
    raised = raised_tiles((repo / f'srn_t_{tileset}' / f'{tileset}.set').read_bytes().decode('cp1252'))
    gff, erf = _tool('nwn_gff'), _tool('nwn_erf'); report = {'schemaVersion': 1, 'kind': 'tilekit-height-migration', 'tileset': tileset, 'scale': scale,
                                                           'rule': 'Tile_Height x scale; objects keep their metres', 'limitations': LIMITATIONS, 'files': []}
    for path in found:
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
