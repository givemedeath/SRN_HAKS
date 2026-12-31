"""A shipped placeable's cast light moved from its row of the placeables table into its model, as a light node.

A light named in a row (`LightColor`, `LightOffsetX`, `Y`, `Z`) is drawn with a star-shaped flare and, once the prop is
placed static, stays where its offset says however the prop is turned (client, 2026-12-16; docs/envkit/lights.md). A
light node turns with the prop and has no flare. `envkit game` writes one for a model converted now
(`convert.light_lines`); this brings the models already in the pack to the same, without their sources: each compiled
model is decompiled with the pinned cleanmodels, given the node and the animations that switch it (`convert.relit`),
compiled again (`convert.compile_placeable`) and read back, and every mesh must come out with the triangles, the
picture and the settings it had (`differences`). The tool orders a mesh's vertices its own way, so the bytes of a
model differ; its triangles do not.

`envkit relight` runs it for the light-casting models of game sets, clears their rows' lights and writes the node's
name into the additions catalog (`cast`).
"""
import collections
import re
import subprocess
from pathlib import Path

from . import require

LISTS = ('verts', 'faces', 'tverts', 'tverts1', 'tverts2', 'tverts3', 'normals', 'tangents', 'colors', 'weights', 'constraints')
PLACES = 4  # decimals a corner is held to: a model is read back from the text it was compiled from


def meshes(text):
    """{node: {'kind', 'said': {key: value} of its one-line settings, 'triangles': Counter of its faces}} of a model's
    geometry (ASCII, the converter's or cleanmodels'). A triangle is its three corners, each (position, normal, uv)
    rounded to PLACES, turned so its least corner is first: the same whatever order the mesh lists vertices in."""
    geometry = text.partition('endmodelgeom')[0].splitlines(); found, index = {}, 0
    while index < len(geometry):
        words = geometry[index].split(); index += 1
        if len(words) < 3 or words[0] != 'node':
            continue
        kind, name = words[1], words[2]; said, lists = {}, {}
        while index < len(geometry):
            words = geometry[index].split(); index += 1
            if not words or words[0].startswith('#'):
                continue
            if words[0] == 'endnode':
                break
            if words[0] in LISTS and len(words) == 2 and words[1].isdigit():
                count = int(words[1]); lists[words[0]] = [geometry[index + row].split() for row in range(count)]; index += count
            else:
                said[words[0]] = ' '.join(words[1:])
        require(name not in found, f'A node is named twice: {name}')
        spot = lambda values: tuple(round(float(value) + 0.0, PLACES) + 0.0 for value in values)
        verts, normals, tverts = ([spot(row[:size]) for row in lists.get(key, [])] for key, size in (('verts', 3), ('normals', 3), ('tverts', 2)))
        triangles = collections.Counter()
        for row in lists.get('faces', []):
            corners = [(verts[int(row[at])], normals[int(row[at])] if normals else None, tverts[int(row[4 + at])] if tverts else None) for at in range(3)]
            # the least of its three turns: by its least corner alone, a sliver with two corners alike has two (review of PR 275)
            triangles[min((tuple(corners[at:] + corners[:at]) for at in range(3)), key=repr)] += 1
        found[name] = {'kind': kind, 'said': said, 'triangles': triangles}
    return found


OPEN_FACE = 0.1  # metres a face may stand out of its model's stated blocks between its corners: nobody gets far enough in to be seen


def open_faces(text, name, stated):
    """[x0, y0, x1, y1] round what of a converted placeable (its ASCII) stands between the knee and head height more
    than OPEN_FACE outside the `blocks` its set states, or None. The conversion holds its corners to them, and a face
    between two corners that lie in blocks may still stand open: the box beside the Coffin Hotel's shop had both its
    ends blocked and its front, a metre wide, was walked into (review of PR 337, 2026-12-31). Told and not refused: a
    curtain and a bar's raised flap are walked through. The panes, embers and halos of a model are not looked at."""
    import numpy as np
    from . import convert
    low, high = convert.UNDERFOOT_MOST, convert.OVERHEAD
    faces = [[corner[0] for corner in triangle] for node, mesh in meshes(text).items() if re.fullmatch(re.escape(name) + r'_m\d+', node) for triangle in mesh['triangles']]
    faces = np.array([face for face in faces if min(at[2] for at in face) < high and max(at[2] for at in face) > low], float).reshape(-1, 3, 3)
    if not len(faces):
        return None
    along = convert.scatter(faces.reshape(-1, 3), np.arange(len(faces) * 3).reshape(-1, 3))
    free = convert.outside(along[(along[:, 2] > low) & (along[:, 2] < high)], [convert.hull(one) for one in stated], OPEN_FACE)
    return [round(float(value), 2) for value in (*free.min(0), *free.max(0))] if len(free) else None


def header(text):
    """What a model says before its geometry, comments aside: its classification, its supermodel, its animation scale."""
    return [' '.join(line.split()) for line in text.partition('beginmodelgeom')[0].splitlines() if line.strip() and not line.strip().startswith('#')]


def animations(text, leave=()):
    """{animation: {node: its lines}} of a model's animations, each animation's own settings under '' and the nodes
    `leave` left out: what puts a fire out, which `meshes` does not read."""
    found, anim, node = {}, None, ''
    for line in text.partition('endmodelgeom')[2].splitlines():
        words = line.split()
        if not words or words[0].startswith('#'):
            continue
        if words[0] == 'newanim' and len(words) > 1:
            require(words[1] not in found, f'An animation is named twice: {words[1]}'); anim, node = found.setdefault(words[1], {'': []}), ''
        elif words[0] == 'doneanim':
            anim = None
        elif anim is not None:
            if words[0] == 'node' and len(words) > 2:
                node = words[2]
            if node not in leave:
                anim.setdefault(node, []).append(' '.join(words))
            if words[0] == 'endnode':
                node = ''
    return found


def differences(before, after, added=()):
    """[what differs] between two models' geometry (`meshes` of each), leaving out the nodes `added` to the second."""
    wrong = []
    for name in sorted(set(before) | (set(after) - set(added))):
        a, b = before.get(name), after.get(name)
        if a is None or b is None:
            wrong.append(f'{name} is {"gone" if b is None else "new"}'); continue
        if a['kind'] != b['kind']:
            wrong.append(f'{name} is a {b["kind"]}, not a {a["kind"]}')
        changed = sorted(key for key in set(a['said']) | set(b['said']) if a['said'].get(key) != b['said'].get(key))
        if changed:
            wrong.append(f'{name} says otherwise of ' + ', '.join(changed))
        if a['triangles'] != b['triangles']:
            lost = sum((a['triangles'] - b['triangles']).values()); gained = sum((b['triangles'] - a['triangles']).values())
            wrong.append(f'{name} has {lost} triangles it lost and {gained} it gained, of {sum(a["triangles"].values())}')
    return wrong


def _tool():
    from tools.armorkit import toolchain
    return toolchain.cleanmodels()['path']


def decompiled(model, target, tool=None):
    """The ASCII text of a compiled model, written to `target` by the pinned cleanmodels."""
    target = Path(target); target.parent.mkdir(parents=True, exist_ok=True); target.unlink(missing_ok=True)
    result = subprocess.run([str(tool or _tool()), 'decompile', '--overwrite', str(model), str(target)], capture_output=True, text=True, timeout=600,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    require(result.returncode == 0 and target.is_file(), f'{Path(model).name} did not decompile: {(result.stdout + result.stderr)[-400:]}')
    return target.read_text(encoding='cp1252')


def relight(name, light, model, work, tool=None):
    """Compile `model` (a pack's compiled placeable) again with `light` as a node, in the folder `work`; returns the new
    compiled model's path and what was done: {'node', 'meshes', 'triangles', 'had'} (`had`: it had the node already,
    and was given it afresh). Refused when anything else of the model came out changed."""
    from . import convert
    work = Path(work); tool = tool or _tool(); text = decompiled(model, work / 'before' / f'{name}.mdl', tool); before = meshes(text)
    node = convert.light_node(name); had = node in before; before.pop(node, None)
    source = work / 'source' / f'{name}.mdl'; source.parent.mkdir(parents=True, exist_ok=True); source.write_text(convert.relit(text, name, light), encoding='cp1252', newline='\n')
    made = convert.compile_placeable(source, work / 'compiled')[0]; back = decompiled(made, work / 'after' / f'{name}.mdl', tool); after = meshes(back)
    # `differences` reads the geometry: what the model says of itself and the animations it had (a fire's, which put
    # it out) are held here, the light's own keys aside (review of PR 275, 2026-12-18).
    require(header(back) == header(text), f'{name} came out saying otherwise of itself before its geometry: ' + '; '.join(sorted(set(header(back)) ^ set(header(text)))[:6]))
    had_anims, kept = animations(text, leave=[node]), animations(back, leave=[node]); lost = sorted(anim for anim, said in had_anims.items() if kept.get(anim) != said)
    require(not lost, f'{name} came out with these animations changed by more than its light: ' + ', '.join(lost))
    require(after.get(node, {}).get('kind') == 'light', f'{name} compiled without its light node')
    # The node is left out of the comparison below, so what it says is held to what was written here: a light that
    # came back at the model's origin or without its colour would otherwise pass (review of PR 275, 2026-12-17).
    (red, green, blue), multiplier, radius = convert.light_cast(light)
    wanted = {'position': [float(value) for value in light['at']], 'color': [red, green, blue], 'radius': [radius], 'multiplier': [multiplier]}
    numbers = lambda said: [float(word) for word in said.split()] if re.fullmatch(r'[-+0-9.eE \t]+', said) else []
    off = [key for key, values in wanted.items() if len(got := numbers(after[node]['said'].get(key, ''))) != len(values) or any(abs(a - b) > 2e-3 for a, b in zip(got, values))]
    require(not off, f'{name} compiled with a light of another ' + ', '.join(off) + ' than it was given')
    wrong = differences(before, after, added=[node]); require(not wrong, f'{name} came out changed by more than its light: ' + '; '.join(wrong[:6]))
    return made, {'node': node, 'meshes': sum(1 for one in after.values() if one['triangles']), 'triangles': sum(sum(one['triangles'].values()) for one in after.values()), 'had': had}


def command(args):
    """Give the light-casting models of game sets, as the pack holds them, their light as a node; clear their rows'
    lights and note the node in the catalog. Nothing is written until every model has come out sound."""
    import json
    import shutil
    from . import catalog, convert, game_bytes, placeables
    repo = Path(args.repo); pack, table, record = repo / args.pack, repo / args.table, repo / args.catalog; work = Path(args.work)
    require(pack.is_dir() and table.is_file() and record.is_file(), 'The pack, the table or the additions catalog is missing')
    require(not work.exists() or not any(work.iterdir()), f'{work} holds files already: the work is done in a fresh folder')
    sets = [Path(path) for path in args.models] or sorted(Path(__file__).with_name('sets').glob('*-game.json'))
    lights, split = {}, set()
    for path in sets:
        for name, model in convert.load_models(path).items():
            if (model.get('placeable') or {}).get('light'):
                split |= {name} if lights.setdefault(name, model['placeable']['light']) != model['placeable']['light'] else set()
    require(not split, 'Two game sets state different lights for these: ' + ', '.join(sorted(split)))
    unknown = sorted(set(args.model) - set(lights)); require(not unknown, 'These cast no light in the game sets given: ' + ', '.join(unknown))
    chosen = {name: light for name, light in lights.items() if not args.model or name in args.model}; require(chosen, 'No model that casts a light')
    data = catalog.load(record); entries = {entry['model']: entry for entry in data['placeables']}; text = table.read_bytes().decode('cp1252'); rows = placeables.rows(text)
    missing = sorted(name for name in chosen if not (pack / f'{name}.mdl').is_file() or name not in rows or name not in entries or entries[name].get('pack', args.pack) != args.pack)
    require(not missing, f'Not models of {args.pack} with a row and a catalog entry: ' + ', '.join(missing))
    tool = _tool(); made, told = {}, {}
    for name, light in chosen.items():
        made[name], told[name] = relight(name, light, pack / f'{name}.mdl', work / name, tool)
        print(json.dumps({'model': name, **told[name]}), flush=True)
    written = game_bytes(placeables.lights(text, {name: None for name in chosen}), table.name)
    for name in chosen:
        entries[name]['cast'] = told[name]['node']
    catalog.checked(data)
    for name, path in made.items():
        shutil.copyfile(path, pack / f'{name}.mdl')
    table.write_bytes(written); catalog.save(record, data)
    print(json.dumps({'models': len(chosen), 'triangles': sum(one['triangles'] for one in told.values()), 'hadNode': sorted(name for name, one in told.items() if one['had'])}), flush=True)
