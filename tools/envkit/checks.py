"""Checks of a sheet's work in the game client, each in a throwaway module and user folder (`prop_fixture`).

`props` stands converted props in a row and looks at each from the front, the back and the side, by day or by night,
with a figure beside it for scale and one behind it to be seen through anything see-through; its `walk` mode
(`prop_walk`) stands one prop alone and sends a walker to each place named inside it, judged from the log of where
it went. `lights` stands the lit
props of a game set as the pack holds them, by night, and puts their lights out and on again by script. `group` lays
a built tile group in an area of one of its tilesets and looks at it from the front, at its door, and along and over
its sides; its `near` mode frees the player with the client hiding upper storeys near the character, its `night` mode
puts the group's lights out for everyone and on again, and its `walk` mode sends walkers across the area to the door,
round the building and into any yard with few ways in, and refuses the group if one stops short. `doors` takes a
module saved by the Toolset with tile groups painted in it (`toolset`), gives each door the Toolset made an area
transition to a waypoint in front of the next, and logs where the player is while someone clicks the doors.

Every check waits while another game client runs and never closes it. These were one-off scripts for the Ares Depot
(2026-11-11, 2026-11-12); the layouts are worked out from each model's size, so they serve any sheet."""
import functools
import json
import math
import re
import shutil
import subprocess
import time
from pathlib import Path

from tools.armorkit import client
from tools.armorkit.client_fixture import field, gff_float, ready_script
from tools.replace_archive import replacing

from . import PROP_PACKS, convert, prop_fixture as fixture, require, tile

FILL = {'dgt04': 0, 'udp1': 58}  # the plain tile each tileset's check area is laid with
TILE = 10.0
GAP = 6.0  # metres between props in a row
ROW = 5  # lit props to a row at most
ROW_END = 52.0  # how far along x a row of lit props may reach and still be held by its view, metres
STEP = 3.5  # how far in front of a door the player is put, metres
MAPS = ('.mtr', '.pwk', '.dds', '.txi')
REACHED = 1.0  # metres from its target a walker may stop and still have arrived
WALK_START = 5.0  # metres in from the check area's corners that walkers set out from
WALK_STAGES = 6  # shots after the one that sends the walkers, each logging where they are
WALK_HOLD = 8.0  # seconds a walk shot is held: six of them take a walker some 90 metres
AREA, MARGIN = 9, 3  # tiles across a check area at least, and of plain ground round the group on every side
DOOR_OUT = 1.2  # metres out of its door a walker is sent to


def wait_for_clients(limit=1500.0, *, running=client.busy, sleep=time.sleep):
    """Wait while no client may start: another session's runs, and it is never closed (`client.busy`)."""
    deadline = time.monotonic() + limit
    while running():
        require(time.monotonic() < deadline, f'Another game client is still running after {int(limit / 60)} minutes')
        sleep(10)


def stage(built, model, resources):
    """Copy a converted model (`game`'s folder for it) into a fixture's resources. Returns its size in metres."""
    built, resources = Path(built) / model, Path(resources); resources.mkdir(parents=True, exist_ok=True)
    require((built / 'report.json').is_file(), 'No converted model at ' + str(built))
    shutil.copyfile(built / 'compiled' / f'{model}.mdl', resources / f'{model}.mdl')
    for path in (built / 'source').iterdir():
        if path.suffix in MAPS:
            shutil.copyfile(path, resources / path.name)
    _named(resources, model, lambda stem: built.parent.glob(f'*/source/{stem}.dds'))
    return json.loads((built / 'report.json').read_text(encoding='utf-8'))['size']


def _named(resources, model, find):
    """Copy into a fixture's resources the pictures a model's materials name that are another model's (a game set's
    `skin`): `find(stem)` gives the files of that name. Without them the model is drawn in its 16-pixel stand-in."""
    for material in sorted(Path(resources).glob(model + '*.mtr')):
        for stem in re.findall(r'(?im)^\s*texture\d\s+(\S+)', material.read_text(encoding='cp1252')):
            if stem.lower() != 'null' and not (Path(resources) / f'{stem}.dds').is_file():
                found = sorted(find(stem))
                require(found, f'{material.name} names {stem}, and no picture of that name was found: a model that shows another\'s pictures (skin) '
                        'is checked from a folder or a pack that holds the other too')
                shutil.copyfile(found[0], Path(resources) / found[0].name)


def from_pack(pack, model, resources):
    """Copy a model as the pack holds it into a fixture's resources, with the pictures of another model its materials name
    and the shaders they name, which may be another pack's beside it (`_shaders`)."""
    found = [path for path in Path(pack).glob(model + '*') if path.suffix in ('.mdl', *MAPS)]
    require(any(path.name == model + '.mdl' for path in found), f'{model} is not in {Path(pack).name}')
    Path(resources).mkdir(parents=True, exist_ok=True)
    for path in found:
        shutil.copyfile(path, Path(resources) / path.name)
    _named(resources, model, lambda stem: Path(pack).glob(stem + '.dds'))
    _shaders(resources, model, Path(pack).parent)


def _shaders(resources, model, packs):
    """Copy into a fixture's resources the shaders its materials name (those of `model`, or all of them for '') and the
    files those include, from whichever pack (`srn_*`) under `packs` holds them: a moving screen's material (`tilekit
    motion`) names a shader of `srn_placeable`, and without it the client draws the whole model magenta. One the packs do
    not hold is the game's own, unless its name is ours (`srn_`), which is refused; so are copies that differ between packs."""
    resources = Path(resources)
    wanted = [(name, material.name) for material in sorted(resources.glob(model + '*.mtr'))
              for name in re.findall(r'(?im)^\s*customshader[A-Z]{2}\s+(\S+)', material.read_text(encoding='cp1252', errors='replace'))]
    seen = set()
    while wanted:
        name, by = wanted.pop(); name = name.lower(); staged = resources / f'{name}.shd'
        if name in seen:
            continue
        seen.add(name)
        if not staged.is_file():
            found = sorted(Path(packs).glob(f'srn_*/{name}.shd'))
            require(found or not name.startswith('srn_'), f'{by} names the shader {name}, and no pack holds {name}.shd')
            if not found:
                continue
            require(all(one.read_bytes() == found[0].read_bytes() for one in found[1:]),
                    f'{by} names the shader {name}, and the packs hold copies that differ: ' + ', '.join(one.parent.name for one in found))
            shutil.copyfile(found[0], staged)
        # One staged already (a build's own) is read for what it includes too.
        wanted += [(include, staged.name) for include in re.findall(r'(?m)^\s*#include\s+"([^"]+)"', staged.read_text(encoding='cp1252', errors='replace'))]


def row_of_props(models, sizes, wanted, *, x=12.0, y=40.0):
    """(props, shots, people) for props stood in a row along x: each seen from the front, the back and the side, from
    far enough to hold it, with a figure at its front corner and one behind it, and one in the middle of a prop laid
    underfoot. sizes: {model: [x, y, z] metres}."""
    props, shots, people = [], [], []
    for model in wanted:
        require(model in models, 'No such model in the game set: ' + model)
        size = sizes[model]; x += size[0] / 2
        props.append({'model': model, 'position': [x, y], 'static': not convert.scripted(models[model])})  # its light is a node of its model, not of the fixture's table; a lit prop is reached by script
        lift = models[model].get('lift', 0.0); distance = max(3.5, max(size[0], size[2] + lift) * 1.5)
        # Aimed at the prop's middle: at a man's waist, a flagpole's flag and a wall sign's top stood out of every picture (2026-12-24).
        view = {'distance': distance, 'height': round(max(1.0, lift + size[2] / 2), 2)}
        shots += [{'label': model + '-front', 'stand': [x, y - size[1] / 2 - 1.2], 'pitch': 76, **view},
                  {'label': model + '-back', 'stand': [x, y + size[1] / 2 + 1.2], 'facing': 270, 'pitch': 76, **view},
                  {'label': model + '-side', 'stand': [x + size[0] / 2 + 1.2, y], 'facing': 180, 'pitch': 70, **view}]
        people += [{'position': [x + size[0] / 2 + 0.8, y - size[1] / 2 - 0.3], 'facing': 270.0}, {'position': [x - 0.5, y + size[1] / 2 + 1.0], 'facing': 270.0}]
        if models[model].get('underfoot'):  # what is walked across does not raise the ground: a figure on it shows how deep its feet stand in it
            people.append({'position': [x, y], 'facing': 270.0})
        x += size[0] / 2 + GAP
    require(x - GAP <= 78.0, 'These props do not fit one row of the check area: look at fewer at a time')
    return props, shots, people


def _fresh(base, name):
    """The resources folder of a new check `name` under `base`: a name used before is refused before anything is copied."""
    folder, resources = base / 'fixtures' / name, base / 'fixtures' / f'{name}-resources'
    require(not folder.exists() and not resources.exists(), f'A check is built into fresh folders: {name} was used before under {base / "fixtures"}; give it a new --name')
    resources.mkdir(parents=True)
    return resources


def _frees_its_name(check):
    """A check refused before its fixture is built gives its name back: the resources folder this call made is taken
    away again, so the next try may use the same name. A model mistyped, a row too wide for the area or a target in a
    wall used the name up, and names are eleven characters (review, 2026-12-17). Once `fixtures/<name>` is there the
    name is spent: what it holds is the check's evidence."""
    @functools.wraps(check)
    def checked(game, repo, base, name, *args, **kwargs):
        fixtures = Path(base).resolve() / 'fixtures'; resources = fixtures / f'{name}-resources'; there = resources.exists()
        try:
            return check(game, repo, base, name, *args, **kwargs)
        except Exception:
            if not there and resources.is_dir() and not (fixtures / name).exists():
                shutil.rmtree(resources)
            raise
    return checked


def _run(game, record, folder, **more):
    wait_for_clients(); captures = Path(folder) / 'captures'
    result = fixture.run(game, record, captures, **more)
    (captures / 'run.json').write_text(json.dumps(result, indent=1), encoding='utf-8')
    return {'captures': result['captures'], 'lines': len(result['lines']), **({'late': result['late']} if more.get('late_ok') else {})}


@_frees_its_name
def props(game, repo, base, name, models_path, built, wanted, *, night=False):
    """Converted props from `built` (the folder `game` converted into) in the client. The fixture and its captures go to
    `base/fixtures/<name>`."""
    repo, base = Path(repo).resolve(), Path(base).resolve(); models = convert.load_models(models_path)
    resources = _fresh(base, name)
    sizes = {model: stage(built, model, resources) for model in wanted}
    placed, shots, people = row_of_props(models, sizes, wanted)
    record = fixture.build(name, resources, placed, shots, base / 'fixtures' / name, game, repo / 'srn_2da/placeables.2da', people=people, night=night)
    return _run(game, record, base / 'fixtures' / name)


PROP_REACHED = 0.5  # metres from its target a walker sent into a prop may stop and still have arrived
PROP_OUT = 3.0  # metres before a prop's front that its walkers set out from
PROP_STEP, PROP_STEPS = 0.25, 72  # seconds between the places a prop's walker is logged at, and how many: eighteen seconds' walk


def _within(shape, point):
    """Whether a point lies in a convex polygon [[x, y], ...], wound either way."""
    turns = [(bx - ax) * (point[1] - ay) - (by - ay) * (point[0] - ax) for (ax, ay), (bx, by) in zip(shape, [*shape[1:], shape[0]])]
    return all(turn >= 0 for turn in turns) or all(turn <= 0 for turn in turns)


def barred(shapes, a, b, step=0.02):
    """Whether the straight line from a to b passes through one of the convex polygons."""
    count = max(math.ceil(math.dist(a, b) / step), 1)
    return any(_within(shape, (a[0] + (b[0] - a[0]) * index / count, a[1] + (b[1] - a[1]) * index / count)) for index in range(count + 1) for shape in shapes)


def prop_walkers(place, size, shapes, targets):
    """(walkers, laid) of a prop's walk check. The prop stands at `place` in the check area, turned as `row_of_props`
    stands it (its front to the south), `size` its [x, y, z] metres, `shapes` what blocks a walker (the game set's
    `blocks`, about its middle as the model lies). `targets`: {label: (x, y)} metres from its middle as one stands
    before its front, x to the right and y away. Each gets a walker [{label, start, target}] that sets out PROP_OUT
    before the left end of its front; `laid` is the shapes in the check area. A target in something that blocks is
    refused: nobody could arrive there."""
    x, y = place; laid = [[[round(x - px, 3), round(y - py, 3)] for px, py in shape] for shape in shapes]
    require(targets, 'A walk check of a prop needs a place to send a walker: --target label=x,y, in metres from its middle as one stands before its front, x to the right and y away')
    walkers = []
    for index, (label, (right, away)) in enumerate(targets.items()):
        target = [round(x + right, 3), round(y + away, 3)]
        require(not any(_within(shape, target) for shape in laid), f'The target {label} ({right}, {away}) lies in what blocks a walker: nobody could arrive there')
        walkers.append({'label': label, 'start': [round(x - size[0] / 2 + 0.8 * index, 3), round(y - size[1] / 2 - PROP_OUT, 3)], 'target': target})
    return walkers, laid


TRAIL = ('void Trail(string tag,int walker,int step) { vector at=GetPosition(GetObjectByTag(tag)); '
         'WriteTimestampedLogEntry("%s walker="+IntToString(walker)+" stage="+IntToString(step)+" x="+FloatToString(at.x,7,3)+" y="+FloatToString(at.y,7,3)); '
         'if(step<%d) DelayCommand(%.2f,Trail(tag,walker,step+1)); }' % (fixture.LOG_PREFIX, PROP_STEPS, PROP_STEP))


def prop_walk_shots(place, size, walkers, name):
    """The shots of a prop's walk check: one from before its front that sends every walker (the fixture's people,
    `name`_h<index>) walking to its target and starts the log of where each is, every PROP_STEP seconds (`TRAIL`); as
    many more of the same view as the walk lasts; and each target seen level from the right and from the left."""
    x, y = place; front = {'stand': [x, y], 'facing': 90, 'distance': round(max(9.0, size[0] * 2.2), 1), 'pitch': 48, 'height': 1.0}
    # Walkers are ghosts to one another, as a group's are (`walk_shots`): one that bumps another gives up.
    go = ''.join(f'ApplyEffectToObject(DURATION_TYPE_PERMANENT,EffectCutsceneGhost(),GetObjectByTag("{name}_h{index}"));'
                 f'AssignCommand(GetObjectByTag("{name}_h{index}"),ActionMoveToLocation(Location(GetArea(pc),Vector({one["target"][0]:.3f},{one["target"][1]:.3f},0.0),0.0),FALSE));'
                 f'Trail("{name}_h{index}",{index},0);' for index, one in enumerate(walkers))
    waits = math.ceil(PROP_STEP * PROP_STEPS / fixture.HOLD)
    return [{**front, 'label': 'go', 'run': go}, *({**front, 'label': f'w{stage}'} for stage in range(1, waits + 1)),
            *({'label': f'at-{one["label"]}-{side}', 'stand': one['target'], 'facing': facing, 'distance': 6.0, 'pitch': 80, 'height': 1.0}
              for one in walkers for side, facing in (('right', 180), ('left', 0)))]


def trails(lines, count):
    """Where each walker of a prop's walk check was logged, in order: [[(x, y), ...], ...]."""
    found = [{} for _ in range(count)]
    for values in map(client.parse_line, lines):
        if 'walker' in values and 'stage' in values and int(values['walker']) < count:
            found[int(values['walker'])][int(values['stage'])] = (float(values['x']), float(values['y']))
    return [[one[stage] for stage in sorted(one)] for one in found]


def prop_walked(walkers, found, laid):
    """(walks, problems) of a prop's walk check: each walker with where it ended (`at`), how far short of its target
    (`short`), the metres it walked (`walked`) and whether the straight way from its start was barred (`round`: it had
    to go round something). A walker has not arrived that the log never placed, that stopped more than PROP_REACHED
    short or with something that blocks between it and its target; and one whose logged places lie in what blocks, or
    with it between two of them, walked through it: the prop does not block as its game set says."""
    walks, problems = [], []
    for one, trail in zip(walkers, found):
        require(trail, f'The log never placed walker {one["label"]}: did the walk shots run?')
        at = trail[-1]; short = round(math.dist(at, one['target']), 2)
        walks.append({**one, 'at': [round(at[0], 3), round(at[1], 3)], 'short': short, 'walked': round(sum(math.dist(a, b) for a, b in zip(trail, trail[1:])), 2),
                      'round': barred(laid, one['start'], one['target']), 'trail': [[round(x, 3), round(y, 3)] for x, y in trail]})
        if short > PROP_REACHED or barred(laid, at, one['target']):
            problems.append(f'{one["label"]} stopped {short} m short of {one["target"]}' + (' with something in the way between' if barred(laid, at, one['target']) else ''))
        if any(barred(laid, a, b) for a, b in zip(trail, trail[1:])):
            problems.append(f'{one["label"]} walked through what the game set says blocks')
    return walks, problems


@_frees_its_name
def prop_walk(game, repo, base, name, models_path, built, model, targets):
    """One converted prop in the client with walkers sent into it (`prop_walkers`), to show that a place meant to be
    entered (an alcove behind its counter, by the slot in its end wall) is reached on foot, round what blocks. The
    walk is judged from the log (`prop_walked`) and written to the captures' walks.json; a view that came late is
    named in `late`, not refused, as the walk is what is checked."""
    repo, base = Path(repo).resolve(), Path(base).resolve(); models = convert.load_models(models_path)
    require(model in models, 'No such model in the game set: ' + model)
    require(models[model].get('blocks'), f'{model} states no blocks in its game set: a walk check goes round what a prop says blocks')
    # The targets are looked at before the check's folders are made: one refused after them took the check's name with it.
    report = Path(built) / model / 'report.json'
    require(report.is_file(), 'No converted model at ' + str(report.parent))
    size = json.loads(report.read_text(encoding='utf-8'))['size']
    placed, _, _ = row_of_props(models, {model: size}, [model], x=40.0 - size[0] / 2)
    place = placed[0]['position']; walkers, laid = prop_walkers(place, size, models[model]['blocks'], targets)
    shots = prop_walk_shots(place, size, walkers, name)
    resources = _fresh(base, name); stage(built, model, resources)
    record = fixture.build(name, resources, placed, shots, base / 'fixtures' / name, game, repo / 'srn_2da/placeables.2da',
                           people=[{'position': one['start'], 'facing': 90.0} for one in walkers], functions=TRAIL)
    result = _run(game, record, base / 'fixtures' / name, late_ok=True); captures = base / 'fixtures' / name / 'captures'
    walks, problems = prop_walked(walkers, trails(json.loads((captures / 'run.json').read_text(encoding='utf-8'))['lines'], len(walkers)), laid)
    (captures / 'walks.json').write_text(json.dumps({'blocks': laid, 'walkers': walks}, indent=1), encoding='utf-8')
    require(not problems, 'Walkers did not arrive: ' + '; '.join(problems) + f'. See {captures}')
    return {**result, 'walkers': [{key: value for key, value in one.items() if key != 'trail'} for one in walks]}


def lit_props(models):
    """The lit props of a game set, in the order the lights check stands and tags them: those with lit parts, and those
    with a fire or a cast light, which a script puts out as it does a lamp (`convert.scripted`)."""
    return [model for model, stated in models.items() if convert.scripted(stated) and stated.get('placeable')]


def rows_of_lights(models, sizes, tags, halos, pages=None):
    """(props, shots, people) for the lit props of a game set in rows, by night: every row with its lights on, then
    put out by script, then on again. A row holds `ROW` props at most and ends where its view does (`ROW_END`), so
    wide props stand fewer to a row. tags: {model: script expression for the placed object}; halos: the models that
    have a halo sheet; pages: {model: its other lit materials (`convert.paged`)}."""
    lit = lit_props(models)
    require(lit, 'The game set has no lit props'); rows, x = [[]], 10.0
    for model in lit:
        if rows[-1] and (len(rows[-1]) == ROW or x + sizes[model][0] > ROW_END):
            rows.append([]); x = 10.0
        rows[-1].append(model); x += sizes[model][0] + 3.5
    require(len(rows) <= 4, 'More lit props than one check area holds: four rows at most')
    props, people = [], []
    for index, row in enumerate(rows):
        y = 62.0 - 16.0 * index; x = 10.0
        for model in row:
            size = sizes[model]; x += size[0] / 2
            props.append({'model': model, 'position': [x, y], 'static': False})  # its cast light is a node of its model
            people.append({'position': [x + size[0] / 2 + 0.8, y - size[1] / 2 - 0.3], 'facing': 270.0})
            x += size[0] / 2 + 3.5
    swap = lambda on: ''.join(convert.lights_script(model, tags[model], on, halo=model in halos, light=bool(models[model].get('placeable', {}).get('light')),
                                                     fire=bool(models[model].get('fire')), glow=bool(models[model].get('lit')), pages=(pages or {}).get(model, ())) for model in lit)
    view = lambda index: {'stand': [28.0, 62.0 - 16.0 * index - 9.0], 'distance': 24.0, 'pitch': 62, 'height': 1.0}
    shots = []
    for stage_name, run in (('lit', None), ('out', swap(False)), ('on-again', swap(True))):
        for index in range(len(rows)):
            shots.append({'label': f'row{index}-{stage_name}', **view(index), **({'run': run} if run and index == 0 else {})})
    return props, shots, people


@_frees_its_name
def lights(game, repo, base, name, models_path, built, *, packs=PROP_PACKS):
    """The lit props of a game set as the first of `packs` that has them holds them, by night: lit, put out by script, and on again. `built` (the
    folders `game` converted into, the first that holds a model serving) is read for their sizes only."""
    repo, base = Path(repo).resolve(), Path(base).resolve(); models = convert.load_models(models_path)
    lit = lit_props(models)
    resources = _fresh(base, name)
    for path in (repo / PROP_PACKS[0]).glob('ek_off*'):  # the dark halo the lights-out set swaps in
        shutil.copyfile(path, resources / path.name)
    sizes, home = {}, {}
    for model in lit:
        home[model] = next((repo / pack for pack in packs if (repo / pack / f'{model}.mdl').is_file()), repo / packs[0]); from_pack(home[model], model, resources)
        reports = [Path(folder) / model / 'report.json' for folder in built if (Path(folder) / model / 'report.json').is_file()]
        require(reports, f'No converted {model} in ' + ', '.join(map(str, built)))
        sizes[model] = json.loads(reports[0].read_text(encoding='utf-8'))['size']
    _shaders(resources, '', repo)  # the dark halo's material is the pack's too
    tags = {model: f'GetObjectByTag("{name}_p{index}")' for index, model in enumerate(lit)}  # as `prop_fixture.build` tags them
    placed, shots, people = rows_of_lights(models, sizes, tags, {model for model in lit if (home[model] / f'{model}_h.mtr').is_file()},
                                           {model: sorted(path.stem[:-2] for path in home[model].glob(f'{model}q*_o.mtr')) for model in lit})
    record = fixture.build(name, resources, placed, shots, base / 'fixtures' / name, game, repo / 'srn_2da/placeables.2da', people=people, night=True)
    return _run(game, record, base / 'fixtures' / name)


def laid_door(made):
    """The middle of the foot of a built group's door from the group's middle, (x, y), or None: from the tiles' own door
    records (`tiles`' report), each on its tile's middle. Not the game set's place of it on the model: the tiles are cut
    about what the group holds, and that need not be centred on the model's origin. The Saeder-Krupp yard's fence
    stands far out in front, and its door lay 7 metres from where the model put it (2026-11-12)."""
    found = [(one['column'], one['row'], door) for one in made['tiles'] for door in one.get('doors', [])]
    if not found:
        return None
    column, row, door = found[0]
    return [(column + 0.5 - made['columns'] / 2) * TILE + door['x'], (row + 0.5 - made['rows'] / 2) * TILE + door['y']]


def area_size(columns, rows):
    """Tiles across the square check area of a group of `columns` by `rows`: AREA, or as many as hold the group with
    MARGIN tiles of ground on every side. The rail freight depot is 8 by 8 (2026-11-13), and the area of 9 that held
    the Saeder-Krupp yard's 3 by 3 refused it."""
    return max(AREA, max(columns, rows) + 2 * MARGIN)


def walk_hold(size):
    """Seconds each walk shot is held in an area `size` tiles across: WALK_HOLD, and longer in a larger area, whose far
    corners lie further from the targets (the rail freight depot's area is 14 tiles, 2026-11-13)."""
    return WALK_HOLD * max(1.0, size / AREA)


def group_shots(columns, rows, door, mode, *, column0=3, row0=3, facing=90.0):
    """The views of a tile group laid with its south-west tile at (column0, row0): {label, stand, facing, distance,
    pitch, height}. `door` is the middle of its door's foot from the group's middle (`laid_door`), or None; `facing`
    the way out of it, in degrees. By `day` and `night` the group is seen from the front, at its door, slantwise along
    each side from just inside its edge, at two corners and from above; `near` frees the player (the first shot's `run`)
    at the door, off it, far from it and behind it."""
    hx, hy = columns * TILE / 2, rows * TILE / 2; cx, cy = column0 * TILE + hx, row0 * TILE + hy; reach = max(hx, hy)
    view = lambda label, x, y, facing, distance, pitch, height=2.2: {'label': label, 'stand': [cx + x, cy + y], 'facing': facing, 'distance': distance, 'pitch': pitch, 'height': height}
    front = view('front', 0.0, hy, 270, 2.5 * reach, 62, 1.5)
    out = math.radians(facing); step = [round(2.2 * math.cos(out), 6), round(2.2 * math.sin(out), 6)]
    at_door = [view('door', door[0] + step[0], door[1] + step[1], (facing + 180.0) % 360.0, 12.0, 66, 1.5)] if door is not None else []
    if mode == 'near':
        free = 'SetCutsceneMode(pc,FALSE); ExploreAreaForPlayer(GetArea(pc),pc,TRUE);'
        shots = [*at_door, {**front, 'label': 'near-front'}, view('near-side', hx - 2.0, 0.0, 180, 2.0 * reach, 60, 1.5),
                 view('far', 0.0, hy + 2.5 * TILE, 270, 2.0 * reach, 70, 1.5), view('behind', 0.0, hy, 90, 2.1 * reach, 55, 1.5),
                 view('behind-side', hx - 2.0, 0.0, 0, 2.1 * reach, 55, 1.5)]
        shots[0] = {**shots[0], 'label': 'near-door' if at_door else shots[0]['label'], 'run': free}
        return shots
    edge_x, edge_y = hx - 2.5, hy - 5.0
    return [view('east-slant', edge_x, 2.0, 240, 9.0, 80), view('east-square', edge_x, 0.0, 180, 7.0, 82), view('east-far-slant', edge_x + 0.5, -0.4 * hy, 120, 14.0, 76),
            view('nw-corner', -edge_x, edge_y, 315, 9.0, 75), view('west-slant', -edge_x, -2.0, 60, 9.0, 80), view('south-run', -0.5 * hx, -edge_y, 80, 8.0, 78),
            view('north-run', 0.6 * hx, edge_y, 225, 7.0, 78), view('se-corner', edge_x, -edge_y, 135, 9.0, 75), front, *at_door,
            view('east-above', hx - 1.0, 0.0, 180, 1.5 * reach, 45, 1.5)]


def blackout_shots(columns, rows, lit, *, column0=3, row0=3):
    """Shots that put a group's lights out for everyone and bring them back (`convert.blackout_script`): out, seen from
    the south; still out, seen from the north; and on again there. lit: [(texture, halo)], the lit models of the group
    (`convert.lights`). The Saeder-Krupp yard's lamps and screens were put out so, 2026-11-12."""
    if not lit:
        return []
    hx, hy = columns * TILE / 2, rows * TILE / 2; cx, cy = column0 * TILE + hx, row0 * TILE + hy; reach = max(hx, hy)
    script = lambda on: ''.join(convert.blackout_script(texture, 'pc', on, halo) for texture, halo in lit)
    south = {'stand': [cx, cy - 0.5 * hy], 'facing': 90, 'distance': 2.5 * reach, 'pitch': 62, 'height': 1.5}
    north = {**south, 'stand': [cx, cy + 0.7 * hy], 'facing': 270}
    return [{**south, 'label': 'out', 'run': script(False)}, {**north, 'label': 'out-behind'}, {**north, 'label': 'lit-again', 'run': script(True)}]


def own_targets(roomy, targets, chosen):
    """Refuse a target of a walk check's own (`group`'s targets) that is not on ground with room to stand on in the
    group's walk picture (`tile.read_walk`): a walker sent into a wall or off the group would fail as if the game could
    not find its way. Nor may one take a label of the walk picture's (`chosen`, `tile.walk_targets`), the door's, or
    `pocket`'s, which brings a second walker of its own (`walk_plan`) even where the picture finds no pocket."""
    clash = sorted(set(targets) & {*chosen, 'door', 'pocket', 'pocket-near'})
    require(not clash, 'A target of your own takes a label of its own: ' + ', '.join(clash))
    step = tile.SIZE / tile.CELLS
    for label, (x, y) in targets.items():
        row, column = math.floor(y / step), math.floor(x / step)
        require(0 <= row < roomy.shape[0] and 0 <= column < roomy.shape[1] and bool(roomy[row, column]),
                f'The target {label} ({x}, {y}) is not on ground with room to stand on in {tile.WALK_PICTURE}: a walker could not arrive there')


def walk_plan(columns, rows, door, facing, targets, *, column0=3, row0=3, size=9):
    """The walkers of a group's walk check, [{label, start: [x, y], target: [x, y]}] in the check area. `targets` are
    `tile.walk_targets` (from the group's south-west corner), and DOOR_OUT in front of the door is one more (`door` from
    the group's middle, as `laid_door` gives it; `facing` the way out of it, degrees). Each gets a walker from the
    corner of the area furthest from it, four tiles away and more; walkers that share a corner stand apart along it.
    Ground a walk must go round to reach (`pocket`) gets a second walker from the middle of the next tile out, nearest
    it: a short walk into a yard has failed where long ones arrived (`tile`'s docstring)."""
    west, south = column0 * TILE, row0 * TILE; wide, high = columns * TILE, rows * TILE; goals = {}
    if door is not None:
        out = math.radians(facing)
        goals['door'] = (west + wide / 2 + door[0] + DOOR_OUT * math.cos(out), south + high / 2 + door[1] + DOOR_OUT * math.sin(out))
    goals.update({label: (west + x, south + y) for label, (x, y) in targets.items()})
    far = size * TILE - WALK_START; corners = [(WALK_START, WALK_START), (far, WALK_START), (far, far), (WALK_START, far)]
    used, walkers = {}, []

    def place(label, start, goal):
        walkers.append({'label': label, 'start': [round(start[0], 3), round(start[1], 3)], 'target': [round(goal[0], 3), round(goal[1], 3)]})
    for label, goal in goals.items():
        corner = max(corners, key=lambda one: math.dist(one, goal)); count = used.get(corner, 0); used[corner] = count + 1
        place(label, (corner[0] + 1.5 * count * (1 if corner[0] < far else -1), corner[1]), goal)
    if 'pocket' in targets:
        x, y = targets['pocket']
        side = min((x, 'west'), (wide - x, 'east'), (y, 'south'), (high - y, 'north'))[1]
        start = {'west': (-TILE / 2, y), 'east': (wide + TILE / 2, y), 'south': (x, -TILE / 2), 'north': (x, high + TILE / 2)}[side]
        place('pocket-near', (west + start[0], south + start[1]), goals['pocket'])
    return walkers


def walk_shots(columns, rows, walkers, name, *, column0=3, row0=3, size=9):
    """The shots of a walk check: one from above that sends every walker (the fixture's people, `name`_h<index>, stood at
    their starts) running to its target and logs where each is, WALK_STAGES more that log them again as they go, and
    one at each target. The Saeder-Krupp yard's four walkers were sent so, 2026-11-12. The walkers are ghosts to one
    another: the yard's first walk check sent two from one corner side by side, and the one that bumped the other gave
    up after three metres, in both tilesets (2026-11-12). A ghost still keeps to the walkmesh."""
    hx, hy = columns * TILE / 2, rows * TILE / 2
    above = {'stand': [column0 * TILE + hx, row0 * TILE + hy], 'facing': 90, 'distance': round(0.65 * size * TILE, 1), 'pitch': 25, 'height': 1.0}

    def log(stage):
        return ''.join(f'{{ vector at=GetPosition(GetObjectByTag("{name}_h{index}")); WriteTimestampedLogEntry("{fixture.LOG_PREFIX} walker={index} stage={stage} '
                       f'x="+FloatToString(at.x,7,3)+" y="+FloatToString(at.y,7,3)); }}' for index in range(len(walkers)))
    go = ''.join(f'ApplyEffectToObject(DURATION_TYPE_PERMANENT,EffectCutsceneGhost(),GetObjectByTag("{name}_h{index}"));'
                 f'AssignCommand(GetObjectByTag("{name}_h{index}"),ActionMoveToLocation(Location(GetArea(pc),Vector({one["target"][0]:.3f},{one["target"][1]:.3f},0.0),0.0),TRUE));'
                 for index, one in enumerate(walkers))
    return [{**above, 'label': 'go', 'run': go + log(0)}, *({**above, 'label': f'w{stage}', 'run': log(stage)} for stage in range(1, WALK_STAGES + 1)),
            *({'label': 'at-' + one['label'], 'stand': one['target'], 'facing': 90, 'distance': 12.0, 'pitch': 62, 'height': 1.5} for one in walkers)]


def walks(lines, walkers):
    """Where each walker of a walk check ended, read off its log: [{label, start, target, stage, at, short}], `short`
    the metres it stopped from its target. A walker the log never placed is refused: no line is no result."""
    last = {}
    for values in map(client.parse_line, lines):
        if 'walker' in values and 'stage' in values:  # FloatToString pads with spaces, which float() takes
            last[int(values['walker'])] = (int(values['stage']), float(values['x']), float(values['y']))
    found = []
    for index, one in enumerate(walkers):
        require(index in last, f'The log never placed walker {one["label"]}: did the walk shots run?')
        stage, x, y = last[index]
        found.append({**one, 'stage': stage, 'at': [x, y], 'short': round(math.dist((x, y), one['target']), 2)})
    return found


def walled(blocked, at, target, corner):
    """Whether something in the way (`tile.read_blocked`, [row, column] from the group's south-west corner) lies on the
    straight line between where a walker stopped and its target, both (x, y) in the check area, `corner` the group's
    south-west corner there. A walker that stops near its target with a fence between has not arrived: the rail
    freight depot's walker from the next tile into the service bay's fenced yard stopped against the fence, half a
    metre from a target just inside it, and passed the check while only the distance counted (client, 2026-11-13)."""
    step = tile.SIZE / tile.CELLS; (x0, y0), (x1, y1) = at, target; length = math.dist(at, target); count = max(math.ceil(length / (step / 4)), 1)
    for index in range(count + 1):
        if min(index, count - index) * length / count < step / 2:
            continue  # half a cell round the walker and its target: one stopped at the edge of the walk faces rounds into the closed rim
        row = math.floor((y0 + (y1 - y0) * index / count - corner[1]) / step); column = math.floor((x0 + (x1 - x0) * index / count - corner[0]) / step)
        if 0 <= row < blocked.shape[0] and 0 <= column < blocked.shape[1] and blocked[row, column]:
            return True
    return False


def _tile_field(set_text, number, field):
    """The value of one field of a tile's section of a set file, or None: whatever its line endings."""
    parts = set_text.split(f'[TILE{number}]', 1)
    for line in parts[1].split('[', 1)[0].splitlines() if len(parts) == 2 else ():
        key, _, value = line.partition('=')
        if key.strip() == field:
            return value.strip()
    return None


def _ground(repo, tileset, resources):
    """Stage the tileset's set file, palette and plain tile with its textures, and the shared tile pack's envkit files."""
    pack, common = repo / f'srn_t_{tileset}', repo / 'srn_t_common'; fill = FILL[tileset]
    for path in common.glob('ek_*'):
        shutil.copyfile(path, resources / path.name)
    for path in (repo / 'srn_envprop').glob('ek_off*'):
        shutil.copyfile(path, resources / path.name)
    for path in (pack / f'{tileset}.set', pack / f'{tileset}palstd.itp'):
        shutil.copyfile(path, resources / path.name)
    text = (pack / f'{tileset}.set').read_bytes().decode('cp1252')
    plain, picture = _tile_field(text, fill, 'Model'), _tile_field(text, fill, 'ImageMap2D')
    found = [folder / f'{plain}.mdl' for folder in (pack, common) if plain and (folder / f'{plain}.mdl').is_file()]
    require(found and picture, f'{tileset} has no plain tile {fill} with a model in its pack to lay the check area with')
    source, picture = found[0], picture.lower()
    from tools.tilekit.compiled import source as ascii_source  # a compiled tile's bitmaps are read from its ASCII source
    bitmaps = {line.split()[1].lower() for line in ascii_source(repo, source).read_text(encoding='cp1252').splitlines()
               if line.strip().startswith('bitmap') and len(line.split()) > 1 and line.split()[1].lower() != 'null'}
    for folder in (pack, common):
        for one in (plain, picture, 'pavement', *bitmaps):
            for path in folder.glob(one + '.*'):
                shutil.copyfile(path, resources / path.name.lower())
    # A restyled texture is a material naming maps of other names (pavement.mtr: pavement_n, _s, _r): those go too.
    for material in sorted(resources.glob('*.mtr')):
        for stem in re.findall(r'(?im)^\s*texture\d\s+(\S+)', material.read_text(encoding='cp1252')):
            for folder in (pack, common) if stem.lower() != 'null' else ():
                for path in folder.glob(stem + '.*'):
                    if not (resources / path.name.lower()).exists():
                        shutil.copyfile(path, resources / path.name.lower())
    return text


def laid_tiles(set_text, tileset, model, tiles, column0, row0):
    """{(column, row): tile number} for a built group laid with its south-west tile at (column0, row0), from the
    tileset's set file. The numbers are the pack's, so the pack must hold this very build: the tiles `tiles` (the
    built report's) in the same order from the group's first. A group built again with another split and not installed
    again would be laid with the old tiles, some of them not its own."""
    require(f'Model={model}_t00' in set_text, f'{tileset} does not hold {model} yet: install the group first')
    first = int(set_text[:set_text.index(f'Model={model}_t00')].rsplit('[TILE', 1)[1].split(']')[0]); laid = {}
    for index, one in enumerate(tiles):
        held = _tile_field(set_text, first + index, 'Model')
        require(held == one['model'], f'{tileset} holds another build of {model}: its tile {first + index} is {held}, not {one["model"]}; install the group again')
        laid[(column0 + one['column'], row0 + one['row'])] = first + index
    return laid


def retake_name(name):
    """The fixture a check's late views are taken again in: another resref of at most 11 characters."""
    return name + 'r' if len(name) < 11 else name[:10] + ('s' if name[10] == 'r' else 'r')


def retaken(views, late, tail=()):
    """The views to take again of `views` (shots) when those labelled `late` came after their shot had passed: each of
    them, in order, and all of `tail` if any of it was late, since its shots change the scene one after another (a
    group's lights put out, seen from behind, and on again)."""
    late = set(late); again = [shot for shot in views if shot['label'] in late]
    return again + (list(tail) if any(shot['label'] in late for shot in tail) else [])


@_frees_its_name
def group(game, repo, base, name, models_path, built, model, tileset, mode='day', *, second_storey='0', size=None, scale_prop='ek_ss_vending', targets=None):
    """A built tile group (`tiles`' folder) laid in an area of `tileset`, which must hold it already (`install`): the
    tile numbers are the pack's, the models and walkmeshes the built ones. mode: day, night (with its lights put out
    and on again), near or walk (`walk_plan`; it also takes the day's views, once the walkers have arrived, so one run of the client checks both; refused if a walker stops more than REACHED metres short or with something in the way between (`walled`), after its
    captures and `walks.json` are written). targets: {label: (x, y)} more places a walk sends walkers to, in metres from
    the group's south-west corner as `walk.png` shows them (the Saeder-Krupp yard's bay, which no automatic target
    reaches). size: tiles across the area, by default as many as hold the group (`area_size`).

    A view captured after its shot had passed is taken again, once, in a second short run of the same area
    (`retaken`), and kept as `retake-<label>.png`; the check is refused only if it is late again. A walk's own shots
    log where the walkers are and are judged by the log, not by their pictures, so a late one refuses nothing. The
    power station's day check was refused three times running by two to seven late views of eleven while the machine
    was busy, and a walk check by one late picture of a walker (2026-11-17)."""
    require(tileset in FILL, 'A check area is laid in ' + ' or '.join(FILL)); require(mode in ('day', 'night', 'near', 'walk'), 'mode is day, night, near or walk')
    require(not targets or mode == 'walk', 'Targets are where a walk check sends walkers: give them with --mode walk')
    repo, base = Path(repo).resolve(), Path(base).resolve(); second = retake_name(name)
    # Before the client is run: found only when a view came late, a taken folder threw the whole first run away.
    require(mode == 'near' or not (base / 'fixtures' / second).exists(), f'A view that comes late is taken again in {base / "fixtures" / second}, which is there already: give the check another --name')
    models = convert.load_models(models_path)
    require(model in models and models[model].get('tiles'), model + ' is not a tile group of the game set')
    resources = _fresh(base, name)
    folder = Path(built) / model; made = json.loads((folder / 'report.json').read_text(encoding='utf-8'))
    walk_picture = folder / 'source' / tile.WALK_PICTURE
    require(mode != 'walk' or walk_picture.is_file(), f'{folder} has no {tile.WALK_PICTURE}, which picks where walkers go: build the group again')
    text = _ground(repo, tileset, resources)
    column0 = row0 = MARGIN; laid = laid_tiles(text, tileset, model, made['tiles'], column0, row0); size = size or area_size(made['columns'], made['rows'])
    require(max(made['columns'], made['rows']) + column0 + 1 <= size, 'The group does not fit the check area')
    for one in made['tiles']:
        shutil.copyfile(folder / 'compiled' / f'{one["model"]}.mdl', resources / f'{one["model"]}.mdl')
        shutil.copyfile(folder / 'source' / f'{one["model"]}.wok', resources / f'{one["model"]}.wok')
    for path in [*(folder / 'shared').iterdir(), *(folder / 'source').glob('*.tga')]:
        shutil.copyfile(path, resources / path.name)
    from_pack(repo / 'srn_envprop', scale_prop, resources)  # something of a known size in the corner of the area
    _shaders(resources, '', repo)  # the ground's and the shared tile pack's materials are the packs' too
    door, night = laid_door(made), mode == 'night'; facing = float((models[model]['tiles'].get('door') or {}).get('facing', 90.0)); people, walkers = [], []
    if mode == 'walk':
        roomy = tile.read_walk(walk_picture); chosen = tile.walk_targets(roomy, tile.read_walk(walk_picture, planned=True))
        own_targets(roomy, targets or {}, chosen); chosen.update(targets or {})
        walkers = walk_plan(made['columns'], made['rows'], door, facing, chosen, column0=column0, row0=row0, size=size)
        views = group_shots(made['columns'], made['rows'], door, 'day', column0=column0, row0=row0, facing=facing)
        shots = walk_shots(made['columns'], made['rows'], walkers, name, column0=column0, row0=row0, size=size) + views
        people = [{'position': one['start'], 'facing': 0.0} for one in walkers]
    else:
        shots = views = group_shots(made['columns'], made['rows'], door, mode, column0=column0, row0=row0, facing=facing)
    tail = []
    if night:
        lit = [(texture, 'halo' in found) for texture in convert.shown_textures(model, made) if (found := convert.lights(texture, folder / 'shared'))]
        tail = blackout_shots(made['columns'], made['rows'], lit, column0=column0, row0=row0); shots = shots + tail
    extra = f'[graphics.second-story-tiles]\nmode = {second_storey}\n' if mode == 'near' else ''

    def run(name, shots, people, hold):
        record = fixture.build(name, resources, [{'model': scale_prop, 'position': [3.0, 3.0], 'bearing': 0.0, 'static': True}], shots, base / 'fixtures' / name, game,
                               repo / 'srn_2da/placeables.2da', people=people, night=night, size=size, hold=hold,
                               ground={'tileset': tileset, 'fill': FILL[tileset], 'tiles': laid, 'lights': {spot: [11, 0] for spot in laid} if night else {}})
        return _run(game, record, base / 'fixtures' / name, extra_settings=extra, late_ok=True)
    result = run(name, shots, people, walk_hold(size) if walkers else 6.0); again = retaken(views, result['late'], tail)
    # The walk first: its log is written and judged whatever becomes of the views.
    if walkers:
        captures = base / 'fixtures' / name / 'captures'
        result['walkers'] = walks(json.loads((captures / 'run.json').read_text(encoding='utf-8'))['lines'], walkers)
        blocked = tile.read_blocked(walk_picture)
        for one in result['walkers']:
            one['walled'] = walled(blocked, one['at'], one['target'], (column0 * TILE, row0 * TILE))
        (captures / 'walks.json').write_text(json.dumps(result['walkers'], indent=1), encoding='utf-8')
        short = [f'{one["label"]} stopped {one["short"]} m short of {one["target"]}' + (' with something in the way between' if one['walled'] else '')
                 for one in result['walkers'] if one['short'] > REACHED or one['walled']]
        require(not short, 'Walkers did not arrive: ' + '; '.join(short) + f'. See {captures}')
    if again and mode != 'near':  # `near` frees the player in its first shot: its views are not taken out of their order
        more = run(second, again, [], 6.0); kept = base / 'fixtures' / name / 'captures'
        require(not more['late'], 'Captures came after their shot had passed, twice over: ' + ', '.join(more['late']) + f'. The client stalled; see {base / "fixtures" / second / "captures"}. Run the check again')
        for path in map(Path, more['captures']):
            copy = kept / ('retake-' + path.name.split('-', 2)[2]); shutil.copyfile(path, copy); result['captures'].append(str(copy))
        result['retaken'] = [shot['label'] for shot in again]
    else:
        require(not again, 'Captures came after their shot had passed: ' + ', '.join(shot['label'] for shot in again) + '. The client stalled. Run the check again')
    return result


def chained(doors, *, step=STEP):
    """Give each door an area transition to a waypoint in front of the next one, the last to the first, changing
    nothing else of it. doors: [(area, door struct of that area's .git, as JSON)], in the order they are to be walked.
    Returns {area: [waypoint structs]}. A door's front is the way it looks out, a quarter turn back from its bearing
    (checked for doors that look north, 2026-11-12)."""
    require(len(doors) >= 2, 'A walk through doors needs two at least'); waypoints = {}
    for index, (area, door) in enumerate(doors):
        out = door['Bearing']['value'] - math.pi / 2; x, y = door['X']['value'] + step * math.cos(out), door['Y']['value'] + step * math.sin(out)
        waypoints.setdefault(area, []).append({
            '__struct_id': 5, 'Appearance': field('byte', 1), 'Description': field('cexolocstring', {}), 'HasMapNote': field('byte', 0),
            'LinkedTo': field('cexostring', ''), 'LocalizedName': field('cexolocstring', {'0': f'ek_w{index + 1}'}), 'MapNote': field('cexolocstring', {}),
            'MapNoteEnabled': field('byte', 0), 'Tag': field('cexostring', f'ek_w{index + 1}'), 'TemplateResRef': field('resref', 'nw_waypoint001'),
            'XOrientation': gff_float(-math.cos(out)), 'YOrientation': gff_float(-math.sin(out)),  # facing the door
            'XPosition': gff_float(x), 'YPosition': gff_float(y), 'ZPosition': gff_float(0.0)})
        door['Tag']['value'] = f'ek_d{index + 1}'; door['LinkedTo']['value'] = f'ek_w{(index + 1) % len(doors) + 1}'
        door['LinkedToFlags']['value'] = 2  # to a waypoint: the Area Transition tab, and no more
    return waypoints


def watch_script(count, facing, ticks, begin):
    """The module's entry script: the player stood free at the first door's waypoint, in whichever area that is (the
    module's entry area need not be one with a door), each door probed, and their place logged every two seconds for
    `ticks` ticks. `begin`: seconds from when the entry area is loaded until they are stood there."""
    probes = ' '.join(f'Probe("ek_d{index + 1}");' for index in range(count))
    ready = '\n'.join(ready_script(fixture.LOG_PREFIX, [f'  DelayCommand({begin:.1f},Place(pc));']))
    return f'''void Watch(object pc,int n) {{
  object a=GetArea(pc); vector at=GetPosition(pc);
  WriteTimestampedLogEntry("{fixture.LOG_PREFIX} watch="+IntToString(n)+" area="+GetTag(a)+" x="+FloatToString(at.x,7,3)+" y="+FloatToString(at.y,7,3)+" z="+FloatToString(at.z,7,3));
  if(n>={ticks}) {{ WriteTimestampedLogEntry("{fixture.LOG_PREFIX} done"); return; }}
  DelayCommand(2.0,Watch(pc,n+1));
}}
void Probe(string tag) {{
  object d=GetObjectByTag(tag); object t=GetTransitionTarget(d); vector at=GetPosition(d);
  WriteTimestampedLogEntry("{fixture.LOG_PREFIX} probe="+tag+" valid="+IntToString(GetIsObjectValid(d))+" doorarea="+GetTag(GetArea(d))+" target="+GetTag(t)+" targetarea="+GetTag(GetArea(t))+" z="+FloatToString(at.z,6,3));
}}
void Place(object pc) {{
  AssignCommand(pc,ClearAllActions()); AssignCommand(pc,JumpToLocation(GetLocation(GetWaypointByTag("ek_w1"))));
  SetCameraHeight(pc,1.5); AssignCommand(pc,SetCameraFacing({facing + 30.0:.1f},9.0,68.0,CAMERA_TRANSITION_TYPE_SNAP));
  {probes}
  DelayCommand(2.0,Watch(pc,0));
}}
{ready}
void main() {{
  object pc=GetEnteringObject(); if(!GetIsPC(pc)) return;
  if(GetLocalInt(pc,"ekdr")) return; SetLocalInt(pc,"ekdr",1);
  SetCameraLimits(pc,1.0,89.0,0.5,60.0);
  WriteTimestampedLogEntry("{fixture.LOG_PREFIX} enter");
  Ready(pc);
}}
'''


def stages(lines):
    """Where the player was each time they were somewhere new, another area or more than a metre from the last place
    told: [(tick, area, x, y)] from the watch lines."""
    seen = []
    for line in lines:
        values = client.parse_line(line)
        if 'watch' in values and values.get('area'):
            area, x, y = values['area'], float(values['x']), float(values['y'])
            if not seen or seen[-1][1] != area or math.hypot(x - seen[-1][2], y - seen[-1][3]) > 1.0:
                seen.append((int(values['watch']), area, x, y))
    return seen


def walked(lines, count):
    """What a door walk's log says: {probes: [{door, target, area}], stages}. A walk that never began or never ended, a
    door that was not probed, and a door whose transition leads nowhere are refused: an empty answer is no result."""
    prefix = fixture.LOG_PREFIX
    require(f'{prefix} enter' in lines, 'The module never ran its entry script: are the packs there (a retired user folder has no hak), and did the client load it?')
    require(f'{prefix} done' in lines, 'The watch did not finish: the client was closed or the module stopped before its last tick')
    probes = [values for values in map(client.parse_line, lines) if 'probe' in values]
    require(len(probes) == count, f'{count} doors were to be probed and {len(probes)} were')
    for values in probes:
        require(values.get('valid') == '1' and values.get('target', '').strip(), f'The door {values["probe"]} leads nowhere: its transition has no target')
    return {'probes': [{'door': values['probe'], 'target': values['target'].strip(), 'area': values.get('targetarea', '').strip()} for values in probes], 'stages': stages(lines)}


def doors(game, user, captures, *, module='ektool', name='ekdoors', ticks=150):
    """Run the Toolset-saved module `user/modules/<module>.mod` with its doors chained (`chained`), the player free in
    front of the first. Somebody clicks each door while this logs where the player is and captures the window at every
    change of area and every ten seconds. The module's entry area's doors come first, each area's from west to east.
    Returns {doors, probes, stages, captures} (`walked`)."""
    from tools.phenotypes import tool_runtime
    game, user, captures = Path(game), Path(user).resolve(), Path(captures).resolve()
    require((user / 'modules' / f'{module}.mod').is_file(), f'No module the Toolset saved in {user}: {module}.mod')
    require((user / 'hak').is_dir(), f'{user} has no hak folder: the module cannot load its packs (a retired folder is prepared again)')
    require(not captures.exists(), 'The captures go to a fresh folder: ' + str(captures))
    work = user.parent / (name + '-work'); shutil.rmtree(work, ignore_errors=True); (work / 'module').mkdir(parents=True); captures.mkdir(parents=True)
    tool = lambda which: str(tool_runtime.tool(which))
    run = lambda arguments, **more: subprocess.run([str(value) for value in arguments], check=True, capture_output=True, **more)
    run([tool('nwn_erf'), '-x', '-f', user / 'modules' / f'{module}.mod'], cwd=work / 'module')
    read = lambda file: json.loads(run([tool('nwn_gff'), '-i', work / 'module' / file, '-k', 'json']).stdout)

    def write(file, document):
        path = work / (file + '.json'); path.write_text(json.dumps(document), encoding='utf-8')
        run([tool('nwn_gff'), '-i', path, '-l', 'json', '-o', work / 'module' / file, '-k', 'gff'])

    ifo = read('module.ifo'); entry = ifo['Mod_Entry_Area']['value']
    areas = sorted((row['Area_Name']['value'] for row in ifo['Mod_Area_list']['value']), key=lambda area: (area != entry, area))
    gits = {area: read(area + '.git') for area in areas}
    walk = [(area, door) for area in areas for door in sorted(gits[area]['Door List']['value'], key=lambda door: door['X']['value'])]
    waypoints = chained(walk)
    for area in areas:
        gits[area]['WaypointList']['value'] = gits[area]['WaypointList']['value'] + waypoints.get(area, []); write(area + '.git', gits[area])
    first = waypoints[walk[0][0]][0]
    facing = math.degrees(math.atan2(first['YOrientation']['value'], first['XOrientation']['value'])) % 360
    script = work / 'module' / (name + '_en.nss'); script.write_text(watch_script(len(walk), facing, ticks, fixture.START), encoding='ascii', newline='\n')
    run([tool('nwn_script_comp'), '--root', game, '--userdirectory', user, '--no-ovr', script])
    require(script.with_suffix('.ncs').is_file(), 'The entry script did not compile'); script.unlink()
    ifo['Mod_OnClientEntr'] = field('resref', name + '_en'); write('module.ifo', ifo)
    with replacing(user / 'modules' / f'{name}.mod') as built:  # an earlier check's module may be a hard link to an archive
        run([tool('nwn_erf'), '-c', '-f', built, '-e', 'MOD', work / 'module']); run([tool('nwn_erf'), '-t', '-f', built])
    wait_for_clients(3000)
    (user / 'settings.tml').write_text(client.SETTINGS.format(width=1600, height=900), encoding='utf-8')
    process = client.start(game, user, name, width=1600, height=900)
    print(json.dumps({'started': process.pid, 'doors': [[area, door['Tag']['value'], door['X']['value'], door['Y']['value']] for area, door in walk]}), flush=True)
    taken, seen, state = [], 0, None
    try:
        limit = time.monotonic() + fixture.START + ticks * 2.0 + 240
        while time.monotonic() < limit:
            time.sleep(client.POLL)
            require(process.poll() is None, 'The client exited before the watch ended')
            lines = client.log_lines(user, fixture.LOG_PREFIX)
            for line in lines[seen:]:
                values = client.parse_line(line)
                if 'watch' in values and (values.get('area') != state or int(values['watch']) % 5 == 0):
                    state = values.get('area'); time.sleep(0.5)
                    taken.append(str(fixture.capture(process.pid, captures / f'watch-{int(values["watch"]):03d}.png')))
            seen = len(lines)
            if f'{fixture.LOG_PREFIX} done' in lines:
                break
        lines = client.log_lines(user, fixture.LOG_PREFIX)
    finally:
        client.stop(process)
    (captures / 'run.json').write_text(json.dumps({'lines': lines, 'captures': taken}, indent=1), encoding='utf-8')
    return {'doors': len(walk), **walked(lines, len(walk)), 'captures': len(taken)}  # after the log is kept: a walk that is refused can still be read
