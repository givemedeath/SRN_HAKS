"""Cloth draping (user, 2026-12-05: the clothes looked too procedural): a garment part's shell let fall in Blender's
cloth simulation over the body, so its folds are cloth's own, not drawn by rule.

Each part is draped on its own, standing as the body stands at rest, with gravity: held at its ends (`pins`: fully
within `HOLD` of each joint plane on its side and less and less over `EASE` beyond, so what the seam contract made of
its ends is kept), grown by `GROW` (`shrink_min` below zero), so the cloth has more than the body to lie on and
buckles as worn cloth does, and kept off the body and what is worn under it by `GAP`. The part's points keep their
order; points a texture seam repeats are draped as one (`split.WELD`).

The simulation runs in Blender (`drape_blender.py`), given by path (`--blender`): an installed runtime, its path never
in a portable lock (AGENTS.md). What it gives back is kept (`CACHE`, ignored), keyed by everything it was given and the
script's own text, so a rebuild that changes nothing draped skips Blender (user 2026-12-05: speed up the round trip)."""

import hashlib
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from tools.robes import mesh_ops

from tools.armorkit import registry, seams, split
from tools.armorkit.registry import require

HOLD, EASE = 0.02, 0.06  # metres from a joint plane a part is held fully, and over which the hold eases off
ACROSS = ('chest', 'pelvis')  # the trunk's parts, which other joints' planes run across; a limb's planes cross only its own ends
REACHES = {'neck': 0.09, 'shoulder': 0.10, 'elbow': 0.07, 'wrist': 0.06, 'waist': 0.30, 'hip': 0.16, 'knee': 0.10, 'ankle': 0.09}  # metres round
# each joint its plane holds a part (easing off over `EASE` past it): a plane runs on past its joint, a shoulder's across the chest
GROW = 0.05  # the share a part is grown by as it falls: the cloth it has more than the body
GAP = 0.005  # metres the cloth is kept off what it falls on
CACHE = Path(__file__).resolve().parents[2] / '.tmp' / 'tailorkit-drape'  # Blender's results by their inputs' hash
FRAMES = 60
SMOOTH = 6  # rounds of `smoothed` after the fall
SETTINGS = {'quality': 10, 'mass': 0.25, 'air_damping': 2.0, 'tension_stiffness': 20.0, 'compression_stiffness': 20.0,
            'shear_stiffness': 8.0, 'bending_stiffness': 10.0, 'pin_stiffness': 2.0}  # a medium cotton twill
SCRIPT = Path(__file__).with_name('drape_blender.py')


def pins(points, bones, slot, side):
    """Per point of a part of `slot` (on `side`), how firmly it is held: 1 at and past its joint planes, easing to 0
    `HOLD` + `EASE` in from them."""
    points = np.asarray(points, float)
    hold = np.zeros(len(points))
    for joint in registry.SLOT_JOINTS[slot]:
        for letter in seams.sides(joint):
            if side is not None and letter not in (side, 'c'):
                continue
            point, normal = seams.plane(bones, joint, 'l' if letter == 'c' else letter)
            normal = seams.unit(normal)
            inward = -normal if seams.JOINTS[joint]['over'] == slot else normal  # the plane's normal runs from over to under
            depth = (points - point) @ inward
            rel = points - point
            radius = np.linalg.norm(rel - np.outer(rel @ normal, normal), axis=1)
            reach = REACHES[joint]
            t = np.clip((depth - HOLD) / EASE, 0.0, 1.0)
            near = 1.0 - np.clip((radius - reach) / EASE, 0.0, 1.0) if slot in ACROSS else 1.0
            hold = np.maximum(hold, (1.0 - t * t * (3 - 2 * t)) * near)
    return hold


def _key(arrays, blender=None):
    """The hash of a drape's inputs: every array's name, type, shape and bytes, the Blender script's text and which
    Blender runs it (its path, size and time), so another Blender's cloth is not taken for this one's."""
    digest = hashlib.sha256(SCRIPT.read_bytes())
    if blender is not None and Path(blender).is_file():
        found = Path(blender).stat()
        digest.update(f'{Path(blender).resolve()}|{found.st_size}|{found.st_mtime_ns}|'.encode())
    for name in sorted(arrays):
        a = np.ascontiguousarray(arrays[name])
        digest.update(f'{name}|{a.dtype.str}|{a.shape}|'.encode())
        digest.update(a.tobytes())
    return digest.hexdigest()


def drape(blender, parts, *, frames=FRAMES, grow=GROW, gap=GAP, settings=None, timeout=1800, cache=CACHE):
    """{name: points}: each of `parts` ({name: {'v', 'f', 'pins', 'colliders'}}) draped in Blender over its own
    `colliders` ([(v, f)]) alone: a part's ends run inside the body's neighbouring parts, which would throw it off. A
    part's `grow` stands for `grow`'s; its `rest` (rounds of `smoothed`) gives the cloth a rest shape smoother than its
    start: Blender's cloth keeps the bends it starts in, and a shell stood off the body starts in every muscle's."""
    require(Path(blender).is_file(), f'No Blender at {blender}')
    settings = {**SETTINGS, **(settings or {})}
    arrays, welds = {}, {}
    for name, part in parts.items():
        v, f = np.asarray(part['v'], float), np.asarray(part['f'], int)
        place = mesh_ops.weld_ids(v, split.WELD)
        first = np.zeros(int(place.max()) + 1, int)
        first[place[::-1]] = np.arange(len(place))[::-1]
        welded_f = place[f]
        welded_f = welded_f[(welded_f[:, 0] != welded_f[:, 1]) & (welded_f[:, 1] != welded_f[:, 2]) & (welded_f[:, 0] != welded_f[:, 2])]
        pin = np.zeros(len(first))
        np.maximum.at(pin, place, np.asarray(part['pins'], float))
        pin[np.setdiff1d(np.arange(len(first)), welded_f)] = 1.0  # a point no face uses has no cloth to hold it: it stays
        arrays.update({f'{name}_v': v[first], f'{name}_f': welded_f, f'{name}_pin': pin, f'{name}_grow': np.array(part.get('grow', grow))})
        if part.get('rest'):  # the shape the cloth wants to lie in: the part smoothed, so it bridges the body's hollows
            arrays[f'{name}_rest'] = smoothed(v[first], welded_f, pin, rounds=int(part['rest']))
        welds[name] = place
        body_v, body_f, start = [], [], 0
        for cv, cf in part['colliders']:
            body_v.append(np.asarray(cv, float))
            body_f.append(np.asarray(cf, int) + start)
            start += len(body_v[-1])
        arrays.update({f'{name}_body_v': np.concatenate(body_v), f'{name}_body_f': np.concatenate(body_f)})
    arrays.update({'names': np.array(list(parts)),
                   'frames': np.array(frames), 'grow': np.array(grow), 'gap': np.array(gap),
                   'settings_keys': np.array(list(settings)), 'settings_values': np.array([float(x) for x in settings.values()])})
    kept = None if cache is None else Path(cache) / (_key(arrays, blender) + '.npz')
    if kept is not None and kept.is_file():
        with np.load(kept) as out:
            draped = {name: out[name] for name in parts}
    else:
        with tempfile.TemporaryDirectory(prefix='tailorkit-drape-') as folder:
            source, result = Path(folder) / 'in.npz', Path(folder) / 'out.npz'
            np.savez(source, **arrays)
            environment = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONHOME')}  # Blender's own Python, not ours
            run = subprocess.run([str(blender), '-b', '--factory-startup', '--python', str(SCRIPT), '--', str(source), str(result)],
                                 capture_output=True, timeout=timeout, env=environment, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            require(run.returncode == 0 and result.is_file(), 'Blender drape failed: ' + (run.stdout + run.stderr).decode(errors='replace')[-3000:])
            with np.load(result) as out:
                draped = {name: out[name] for name in parts}
        if kept is not None:
            kept.parent.mkdir(parents=True, exist_ok=True)
            partial = kept.with_suffix('.part.npz')
            np.savez(partial, **draped)
            os.replace(partial, kept)
    out = {}
    for name in parts:
        points = smoothed(draped[name], arrays[f'{name}_f'], arrays[f'{name}_pin'], rounds=int(parts[name].get('smooth', SMOOTH)))
        loose = np.setdiff1d(np.arange(len(points)), arrays[f'{name}_f'])
        points[loose] = arrays[f'{name}_v'][loose]
        out[name] = points[welds[name]]
    return out


def smoothed(points, faces, pins, rounds=SMOOTH):
    """`points` with the crinkle a coarse mesh's cloth leaves, a triangle or two wide, taken out and its folds kept
    (Taubin's smoothing, which does not shrink), the held points (`pins`) moving less and less."""
    points = np.array(points, float)
    pairs = np.asarray(faces, int)[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    pairs = np.unique(np.sort(pairs, axis=1), axis=0)
    degree = np.maximum(np.bincount(pairs.ravel(), minlength=len(points)), 1).astype(float)
    free = (1.0 - np.clip(np.asarray(pins, float), 0.0, 1.0))[:, None]
    for _ in range(rounds):
        for step in (0.5, -0.53):
            total = np.zeros_like(points)
            np.add.at(total, pairs[:, 0], points[pairs[:, 1]])
            np.add.at(total, pairs[:, 1], points[pairs[:, 0]])
            points += step * free * (total / degree[:, None] - points)
    return points
