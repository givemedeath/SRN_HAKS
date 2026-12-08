"""The machine-readable catalog of a merged tileset's ramp tiles (docs/tilesets/<set>/ramp-catalog.json), for tools
that lay graded areas (SRN_SPRAWLER's surface elevation export) and for people.

`ramps` is keyed by the base (donor) tile's number, then by the corner height mask written as four digits in BL, BR,
TL, TR order ("0011": the top two corners one step up, mask 12). Each entry names the ramp's tile number, its model,
walkmesh and minimap, the turns it may be laid at with the mask each shows (`ramps.turned`), its corners (terrain and
height) and crossers as the set declares them, the groups it is laid in, and the hashes of its files. Mask 0000 is the
base tile itself and 1111 the base tile one step up (`level`). `unsupported` says what has no ramp and why.

Made from the merged set, the ramps spec and the files in the repository, after `tilekit ramps`, `compile` and
`merge`: a second run writes the same bytes, and `stale` says whether the catalog still matches them."""
import hashlib
import json
import re
from pathlib import Path

from . import inventory, ramps, require

SIDES = ('Top', 'Right', 'Bottom', 'Left')
SHORT = {'BottomLeft': 'BL', 'BottomRight': 'BR', 'TopLeft': 'TL', 'TopRight': 'TR'}


def key(mask):
    """The catalog key of a mask: its corners' heights in BL, BR, TL, TR order."""
    return ''.join(str((mask >> bit) & 1) for bit in range(4))


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _tiles(set_text):
    found = {}
    for section, keys in inventory.sections(set_text):
        if section.startswith('TILE') and section[4:].isdigit():
            found[int(section[4:])] = dict(keys)
    return found


def _groups(set_text):
    found = []
    for section, keys in inventory.sections(set_text):
        if re.fullmatch(r'GROUP\d+', section):
            keys = dict(keys); count = int(keys['Rows']) * int(keys['Columns'])
            found.append({'number': int(section[5:]), 'name': keys['Name'], 'rows': int(keys['Rows']), 'columns': int(keys['Columns']),
                          'tiles': [int(keys[f'Tile{index}']) for index in range(count)]})
    return found


def inputs(repo, spec):
    repo = Path(repo)
    return {'set': repo / f'srn_t_{spec["set"]}' / f'{spec["set"]}.set', 'numbers': repo / 'docs' / 'tilesets' / spec['set'] / 'numbers.json'}


def catalog(repo, spec, spec_path):
    repo = Path(repo); paths = inputs(repo, spec); set_text = paths['set'].read_bytes().decode('cp1252'); tiles = _tiles(set_text); groups = _groups(set_text)
    general = dict(next(keys for section, keys in inventory.sections(set_text) if section == 'GENERAL'))
    require(float(general['Transition']) == spec['step'], f'{spec["set"]}.set has Transition {general["Transition"]}, not the ramps\' step {spec["step"]}: merge again')
    number = {keys['Model'].lower(): at for at, keys in sorted(tiles.items(), reverse=True)}
    shown = {}  # group name: display, from the ramps spec
    shown.update({group['name']: group['display'] for group in spec.get('groups', ())})
    built, by_donor = ramps.tiles(spec), {}
    member = {}
    for group in groups:
        for slot, tile in enumerate(group['tiles']):
            member.setdefault(tile, []).append({'group': group['name'], 'number': group['number'], 'slot': slot, 'row': slot // group['columns'], 'column': slot % group['columns']})
    for one in built:
        require(one['model'] in number, f'The ramp {one["model"]} is not in {spec["set"]}.set: merge again')
        at = number[one['model']]; keys = tiles[at]
        files = {'source': repo / 'sources' / spec['pack'] / f'{one["model"]}.mdl', 'model': repo / spec['pack'] / f'{one["model"]}.mdl',
                 'walkmesh': repo / spec['pack'] / f'{one["model"]}.wok', 'minimap': repo / spec['pack'] / f'{one["minimap"]}.tga'}
        require(all(path.is_file() for path in files.values()), f'A file of the ramp {one["model"]} is missing: build, compile and merge first')
        require(files['model'].read_bytes()[:1] == b'\0', f'{one["model"]}.mdl in {spec["pack"]} is not compiled')
        corners = {SHORT[corner]: {'terrain': keys[corner], 'height': int(keys[corner + 'Height'])} for corner in ramps.CORNERS}
        require([corners[SHORT[corner]]['height'] for corner in ramps.CORNERS] == [int(digit) for digit in key(one['mask'])], f'Tile {at} does not have the corner heights of its mask')
        donor = spec_donor(spec, one['donor']); entry = {
            'tile': at, 'mask': one['mask'], 'model': one['model'], 'walkmesh': one['model'], 'minimap': one['minimap'], 'role': one['role'],
            'rotations': [{'turn': turn, 'worldMask': ramps.turned(one['mask'], turn), 'worldKey': key(ramps.turned(one['mask'], turn))} for turn in range(4)],
            'corners': corners, 'terrainSignature': '/'.join(corners[name]['terrain'] + str(corners[name]['height']) for name in ('BL', 'BR', 'TL', 'TR')),
            'crossers': {side: keys.get(side, '') for side in SIDES}, 'crosserSignature': '/'.join(keys.get(side, '') or '-' for side in SIDES),
            'street': one['mask'] in (spec['roles'][donor['role']].get('streetMasks') or ()),
            'groups': member.get(at, []), 'hashes': {name: _sha(path) for name, path in files.items()}}
        by_donor.setdefault(str(one['donor']), {'base': one['donor'], 'baseModel': one['donorModel'], 'role': one['role'], 'masks': {}})['masks'][key(one['mask'])] = entry
    for donor in spec['donors']:  # what a mask of no ramp is laid as
        entry = by_donor[str(donor['tile'])]
        entry['level'] = {'0000': {'tile': donor['tile'], 'heightOffset': 0}, '1111': {'tile': donor['tile'], 'heightOffset': 1}}
    ramp_groups = [{**group, 'display': shown.get(group['name'], ''), 'atomic': True} for group in groups if group['name'] in shown]
    return {'schemaVersion': 1, 'kind': 'tilekit-ramp-catalog', 'tileset': spec['set'], 'pack': spec['pack'], 'hak': f'{spec["pack"]}.hak',
            'step': spec['step'], 'transition': float(general['Transition']), 'legacyScale': spec['legacyScale'], 'grade': spec['step'] / 10.0,
            'maskOrder': ['BL', 'BR', 'TL', 'TR'],
            'conventions': {
                'key': 'corner heights, one digit each, in BL, BR, TL, TR order, in the tile\'s own frame; mask = BL + 2 BR + 4 TL + 8 TR',
                'turn': 'Tile_Orientation, quarter turns counter-clockwise; a tile laid at turn r shows worldMask',
                'height': 'a ramp is laid at the Tile_Height of its low corners; its raised corners stand one step (1 m) higher',
                'street': 'true where the mask runs along the role\'s street (streetMasks); a street ramp is straight, intersections and turns stay level',
                'groups': 'atomic: the arterial ramps are laid as a whole row of both lanes, never one lane alone'},
            'inputs': {name: _sha(path) for name, path in {**paths, 'spec': spec_path}.items()},
            'roles': spec['roles'], 'groups': ramp_groups, 'ramps': by_donor,
            'unsupported': unsupported(spec, tiles, groups)}


def spec_donor(spec, tile):
    return next(donor for donor in spec['donors'] if donor['tile'] == tile)


def unsupported(spec, tiles, groups):
    """What has no ramp, and why."""
    donors = {donor['tile']: donor for donor in spec['donors']}; legacy = [at for at in tiles if at < min((number for number in tiles if tiles[number]['Model'].lower().startswith(spec['prefix'])), default=len(tiles))]
    found = []
    for donor in spec['donors']:
        missing = [mask for mask in ramps.ALL if mask not in ramps.masks_of(donor)]
        if missing:
            found.append({'base': donor['tile'], 'masks': [key(mask) for mask in missing],
                          'reason': 'tilts the arterial across its lanes: an arterial ramps only along the road, both lanes together' if donor['role'] == 'arterial' else 'not built'})
    found.append({'masks': 'two or more steps within one tile', 'reason': 'a tile spans one step (1 m) at most: a steeper rise is a run of ramps'})
    found.append({'placement': "the area's outer ring of tiles", 'reason': "the border's edge pieces are laid level at the tile's height: beside a ramp's raised side a wedge of sky "
                  'shows under the edge (NWN:EE, 2026-12-07). Keep ramps one tile in from the border'})
    intersections = sorted({tile for group in groups if group['name'] in ('Street_Corner', 'Street_Tee', 'Street_Fourway', 'Street_Driveway', 'Street_Straight1') for tile in group['tiles']})
    found.append({'tiles': intersections, 'reason': 'intersections, turns, driveways and the one-lane road stay level (Street_Corner, Street_Tee, Street_Fourway, Street_Driveway, Street_Straight1)'})
    crossed = sorted(at for at in legacy if at not in donors and any(tiles[at].get(side) for side in SIDES))
    found.append({'tiles': crossed, 'reason': 'a tile a crosser runs over (streets, sidewalks, alleys, fences, walls, rails): its crosser joins only at one height'})
    raised = sorted(at for at in legacy if any(int(tiles[at][corner + 'Height']) for corner in ramps.CORNERS))
    tall = [at for at in raised if max(int(tiles[at][corner + 'Height']) for corner in ramps.CORNERS) > spec['legacyScale']]
    found.append({'tiles': [at for at in raised if at not in tall], 'reason': f'raised tiles (cliffs, stairs, raised streets, fences and walls on a raise): one {spec["legacyScale"] * spec["step"]:g} m raise, no ramp of their own. The Toolset cannot paint them (it places only tiles that rise one step inside themselves) and their groups are off the palette; the game shows and walks them, so tools that write the area lay them'})
    found.append({'tiles': tall, 'reason': 'retired raised tiles (overpass ends, transit tunnel entrance, arcology edges and gates): too tall for a 3 m raise, off the palette'})
    doors = sorted(at for at in legacy if at not in donors and int(tiles[at].get('Doors', 0)))
    found.append({'tiles': doors, 'reason': 'a tile with a door hook stays level: its doors stand on its floor'})
    rest = sorted(set(legacy) - set(donors) - set(intersections) - set(crossed) - set(raised) - set(doors))
    found.append({'tiles': rest, 'reason': 'buildings, water, building and arcology terrains and every other legacy tile: level only'})
    return found


def write(repo, spec_path, out):
    spec = json.loads(Path(spec_path).read_text(encoding='utf-8')); made = catalog(repo, spec, spec_path)
    Path(out).write_text(json.dumps(made, indent=1) + '\n', encoding='utf-8', newline='\n')
    return {'ramps': sum(len(one['masks']) for one in made['ramps'].values()), 'bases': len(made['ramps']), 'groups': len(made['groups']), 'catalog': str(out)}


def stale(repo, spec_path, out):
    """[] when the catalog is what `write` would write now; ['catalog'] otherwise."""
    if not Path(out).is_file():
        return ['catalog']
    spec = json.loads(Path(spec_path).read_text(encoding='utf-8'))
    return [] if Path(out).read_text(encoding='utf-8') == json.dumps(catalog(repo, spec, spec_path), indent=1) + '\n' else ['catalog']
