"""The client check of srx01's ramps and its 1 m height step (2026-12-07): one area, walked in the game.

Rows 0 to 9 are in 1 m steps: every column climbs a ramp at row 3 (mask 12, the north side up), runs a level metre up
over rows 4 and 5, and comes down a ramp at row 6 (mask 3) to the ground again. The columns are Concrete ground, the
two lanes of the arterial (Road, Straight 2, its rows alternating as the group lays them), the Asphalt street (local and
collector) and the Plaza_Light walkway. A one-step hill of corner ramps stands at rows 7 and 8.

Rows 10 to 16 are a raise laid in the area file, as a tool such as SRN_SPRAWLER lays one (the Toolset cannot paint a
tile that rises three steps inside itself): a plateau 3 m up (Tile_Height 3, the most the raise tool lifts), its cliff
edges, the Stairway group up its west face and the Subway entrance (a door hook, type 58) on top, all rebuilt 3 m high
(`raises`). The doors are placed where the Toolset puts a door on its hook, in metres.

A Human walks each ramp column, the hill, the stair and the plateau; a Troll the arterial's west lane and the stair
(`WALKS`). Each logs where it is, and the check reads their heights from the log (`verdict`)."""
import math
import re

from . import inventory

RAISE = 3  # steps: the rebuilt raises stand 3 m up
STEP = 1.0
WIDTH, HEIGHT = 8, 17
TAG = 'rmp'


def numbers(set_text):
    return {tile['model'].lower(): tile['number'] for tile in reversed(inventory.read_set(set_text)['tiles'])}


def layout(set_text):
    """(laid {(column, row): (number, turn, Tile_Height)} in 1 m steps, doors [{appearance, position, bearing}],
    None)."""
    number = numbers(set_text); laid = {}
    ramp = lambda tile, mask: number[f'srx01_r{tile:04d}{mask:x}']
    columns = {0: 0, 1: 0, 2: 0, 5: 0, 6: 633, 7: 1373}
    for row in range(10):
        for column in range(WIDTH):
            arterial = column in (3, 4); base = (67, 68) if row % 2 == 0 else (69, 70)
            tile = base[column - 3] if arterial else columns[column]
            if row == 3:
                laid[(column, row)] = (ramp(tile, 12), 0, 0)
            elif row in (4, 5):
                laid[(column, row)] = (tile, 0, 1)
            elif row == 6:
                laid[(column, row)] = (ramp(tile, 3), 0, 0)
            else:
                laid[(column, row)] = (tile, 0, 0)
    for (column, row), mask in (((0, 7), 8), ((1, 7), 4), ((0, 8), 2), ((1, 8), 1)):  # the vertex at (10, 80) one step up
        laid[(column, row)] = (ramp(0, mask), 0, 0)
    # the raise: Tile_Height 3 is the plateau
    legacy = {}
    for row in range(10, HEIGHT):
        for column in range(WIDTH):
            legacy[(column, row)] = (0, 0, RAISE if column >= 4 and row >= 11 else 0)
    legacy[(3, 10)] = (number['srx01_h0004'], 3, 0)  # outer corner: its top right up
    for column in range(4, WIDTH):
        legacy[(column, 10)] = (number['srx01_h0002'], 1, 0)  # the south face: its north side up
    for row, model in ((11, 'srx01_h0002'), (12, 'srx01_h0050'), (13, 'srx01_h0291'), (14, 'srx01_h0292'), (15, 'srx01_h0002'), (16, 'srx01_h0002')):
        legacy[(3, row)] = (number[model], 0, 0)  # the west face: the Stairway group's three tiles in rows 12 to 14
    legacy[(6, 13)] = (number['dgt05_g06_01'], 0, RAISE)  # the Subway entrance on top
    laid.update(legacy); entry = None
    doors = []
    for (column, row), (tile, turn, _) in legacy.items():  # each hook's door where the Toolset lays it, in metres
        for hook in hooks(set_text, tile):
            x, y = hook['x'], hook['y']
            for _ in range(turn):
                x, y = -y, x
            doors.append({'tile': tile, 'appearance': hook['type'], 'position': (column * 10 + 5 + x, row * 10 + 5 + y, legacy[(column, row)][2] * STEP + hook['z']),
                          'bearing': hook['orientation'] + 90 * turn})
    return laid, doors, entry


def hooks(set_text, tile):
    found = []
    for section, keys in inventory.sections(set_text):
        if re.fullmatch(rf'TILE{tile}DOOR\d+', section):
            keys = dict(keys)
            found.append({'type': int(keys['Type']), 'x': float(keys['X']), 'y': float(keys['Y']), 'z': float(keys['Z']), 'orientation': float(keys['Orientation'])})
    return found


WALKS = [  # (tag, appearance, [x, y, z] points): to the first, across to the second, then back
    ('concrete', 6, [(25, 12), (25, 95)]),
    ('art-w', 6, [(36, 12), (36, 95)]), ('art-w', 15104, [(36.8, 12), (36.8, 95)]),
    ('art-e', 6, [(44, 12), (44, 95)]),
    ('asphalt', 6, [(65, 12), (65, 95)]),
    ('plaza', 6, [(75, 12), (75, 95)]),
    ('hill', 6, [(3, 72), (17, 88)]),
    ('stair', 6, [(32, 112), (38, 148, RAISE * STEP)]), ('stair', 15104, [(33, 112), (37, 148, RAISE * STEP)]),
    ('plateau', 6, [(45, 125, RAISE * STEP), (75, 155, RAISE * STEP)]),
]


WAIT = {'stair.troll': 60.0}  # seconds: the Troll sets off up the stair once the Human is back down (its walk takes about
# 45 s). Sent up together, the two met in the stair's one lane and the Troll gave up at its foot (2026-12-08); sent alone it
# climbed to 3.2 m and back. The west lane's walkers go side by side: held back, its Troll would meet its Human head-on


def walkers():
    made = []
    for index, (tag, appearance, points) in enumerate(WALKS):
        at = lambda point: [*point[:2], point[2] if len(point) > 2 else 0.0]
        legs = [[0, 'to', at(points[0])], [0, 'ab', at(points[1])], [0, 'ba', at(points[0])]]
        name = f'{tag}.{"troll" if appearance != 6 else "human"}'
        made.append({'tag': name, 'appearance': appearance, 'legs': legs, **({'wait': WAIT[name]} if name in WAIT else {})})
    return made


def door_documents(tag, doors):
    """The area's doors as review.door makes them, each with its hook's doortypes.2da row as its appearance."""
    from tools.armorkit.client_fixture import field
    from .review import door
    made = []
    for index, one in enumerate(doors):
        document = door(f'{tag}_d{index}', 0, one['position'], one['bearing'])
        document['Appearance'] = field('dword', one['appearance']); made.append(document)
    return made


def expected(x, y, tag=''):
    """The ground's height at (x, y) in rows 0 to 9: 0, a 10% climb over row 3, 1 over rows 4 and 5, a 10% fall over row 6;
    on the plateau (a `plateau` walker), the raise's height."""
    if tag.startswith('plateau'):
        return RAISE * STEP
    if y < 30 or y >= 70:
        return 0.0
    if y < 40:
        return (y - 30) / 10 * STEP
    if y < 60:
        return STEP
    return (70 - y) / 10 * STEP


def verdict(lines, walkers_):
    """{walker: {reached, legs, highest, worst (the most a traced height strayed from `expected`, ramp columns), grade
    (the steepest rise over a metre of route)}}."""
    from tools.armorkit import client
    from .walk import PREFIX, _point
    told = {}
    for walker in walkers_:
        tag = walker['tag']; trace, legs = [], []
        for line in lines:
            values = client.parse_line(line)
            if values.get('walk', '').strip() != tag:
                continue
            if 'trace' in values:
                trace.append(_point(values['trace']))
            elif 'leg' in values:
                legs.append({'leg': int(values['leg']), 'at': _point(values['at'])})
        goal = walker['legs'][1][2]; back = walker['legs'][2][2]
        reached = [math.dist(one['at'][:2], (goal if one['leg'] == 1 else back if one['leg'] == 2 else walker['legs'][0][2])[:2]) for one in legs]
        entry = {'legs': len(legs), 'off': [round(one, 3) for one in reached], 'highest': round(max((point[2] for point in trace), default=0.0), 2)}
        if not tag.startswith(('stair', 'hill')) and trace:
            entry['worst'] = round(max(abs(point[2] - expected(point[0], point[1], tag)) for point in trace), 3)
            steep, start = [], 0  # over at least a metre of route: the trace is logged more often than that
            for at, point in enumerate(trace):
                run = math.dist(trace[start][:2], point[:2])
                if run >= 1.0:
                    steep.append(abs(point[2] - trace[start][2]) / run); start = at
            entry['grade'] = round(max(steep, default=0.0), 3)
        told[tag] = entry
    return told
