"""Build code-drawn guns from their side pictures to compiled game models, in one command.

    python -m tools.itemkit.gun_build OUT GUN... --blender BLENDER40 --compiler BLENDER52 --addon NEVERBLENDER
                                      --old OLD_ASSETS [--pictures DIR] [--jobs 2] [--until trace|mesh|model|compile]

GUN is a name of `traced_pistols.GUNS`, `hammerli`, or `colt-gunmetal` (the Colt L36's second finish). Each gun's picture
and mask are `sources/srn_weapon/firearm-pictures/GUN.png` and `GUN-mask.png`. OLD_ASSETS is the folder of SR_NWN's old
combat assets that `procgun model` reads its flash and casing emitters from; NEVERBLENDER is the NeverBlender add-on folder
with its bundled cleanmodels.

    trace   the picture cut into parts, and the texture      OUT/GUN/trace.json, diffuse.png
    mesh    the parts as solids, three studio pictures       OUT/GUN/parts.npz, design.json, gun.blend, *.png
    model   the gun, its case and chrome as ASCII, the icon  OUT/converted/ascii, OUT/converted/resources
    compile the binaries beside their pictures               OUT/converted/resources, OUT/ready/GUN

OUT/converted/resources then holds all the guns, for one film of them with `moving_gun_fixture`; OUT/ready/GUN holds one
gun's files alone, as `procgun package` wants them. OUT must be new, and wrong tools are refused before the first step. If a gun fails, the
step's other guns still finish, every failure is named, and no later step runs.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import contextlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np

from . import procgun, traced_pistols

REPO = Path(__file__).resolve().parents[2]
PICTURES = REPO / 'sources/srn_weapon/firearm-pictures'
STEPS = ('trace', 'mesh', 'model', 'compile')
SHOTS = ('quick', 'rest:right', 'open:right', 'open:three-quarter')      # the icon is made from the first
HAMMERLI = {'item': 'sr4-hammerli-620s-bc108e405c', 'part': 53}      # the first gun: its outlines are in the Blender worker
FINISHES = {'colt-gunmetal': ('colt', 52, (.77, .825, .85))}      # another gun's model under a part of its own, its picture times (red, green, blue)


def known(): return sorted([*traced_pistols.GUNS, 'hammerli', *FINISHES])


def plan(gun):
    """(gun whose picture and mesh it is, catalogue item, part, colour gains or None)"""
    base, part, gain = FINISHES.get(gun, (gun, None, None)); d = HAMMERLI if base == 'hammerli' else traced_pistols.GUNS[base]
    return base, d['item'], part or d['part'], gain


def pictures(gun, folder=PICTURES):
    base = plan(gun)[0]; folder = Path(folder).resolve(); pair = folder / f'{base}.png', folder / f'{base}-mask.png'
    lost = [str(p) for p in pair if not p.is_file()]
    if lost: raise FileNotFoundError(f'{gun}: no picture {", ".join(lost)}')
    return pair


def ran(command, log, env=None):
    """None, or the last lines of a command that failed."""
    done = subprocess.run([str(c) for c in command], cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    log.write_text(done.stdout, encoding='utf-8'); return None if done.returncode == 0 else '\n'.join(done.stdout.splitlines()[-5:]) or f'exit {done.returncode}'


def trace(base, out, folder=PICTURES):
    picture, mask = pictures(base, folder); out.mkdir(parents=True)
    tool = ('traced_pistols', base) if base != 'hammerli' else ('procgun', 'skin')
    return ran([sys.executable, '-B', '-m', f'tools.itemkit.{tool[0]}', tool[1], picture, mask, out], out / 'trace.log')


def mesh(out, blender):
    clean = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONHOME')}      # Blender has a Python of its own
    return ran([blender, '-b', '-t', '4', '--python-exit-code', '1', '--python', REPO / 'tools/itemkit/procgun_traced.py', '--', out, *SHOTS], out / 'blender.log', clean)


def tinted(path, gain):
    from PIL import Image
    image = Image.open(path); x = np.asarray(image).astype(float); x[..., :3] *= gain; Image.fromarray(x.round().clip(0, 255).astype(np.uint8), image.mode).save(path)


def write(gun, baked, converted, old):
    """One gun's ASCII model, texture, icon, case and chrome."""
    _, item, part, gain = plan(gun); name = procgun.names(item, part)['texture']; ascii_dir, resources = converted / 'ascii', converted / 'resources'; resources.mkdir(parents=True, exist_ok=True)

    with contextlib.redirect_stdout(io.StringIO()): procgun.main(['model', str(baked), str(ascii_dir), '--part', str(part), '--name', name, '--design', str(baked / 'design.json'), '--old', str(old)])
    procgun.icon(baked / 'rest-right.png', resources, part)
    for picture in ascii_dir.glob('*.tga'): shutil.move(picture, resources / picture.name)
    if gain:
        for one in (f'{name}.tga', f'i{procgun.resref(part)}.tga'): tinted(resources / one, gain)


BIRTHRATE = 88      # the controller of an emitter's birthrate in a binary model
TIMED = {BIRTHRATE: 'birthrate', 128: 'fps', 144: 'lifeexp', 192: 'velocity'}      # what an emitter's clip may change over time


def birthrates(text, name='birthrate'):
    """{(clip, emitter): [(time, particles a second), ...]} of the birthrate keys in an ASCII model, or of another key in `TIMED`."""
    found = {}
    for clip, body in re.findall(r'(?ims)^\s*newanim\s+(\S+)(.*?)^\s*doneanim\b', text):
        for node, inner in re.findall(r'(?ims)^\s*node\s+emitter\s+(\S+)(.*?)^\s*endnode\b', body):
            keys = re.search(rf'(?im)^\s*{name}key\b.*\n((?:\s*[-+.\d][^\n]*\n)+)', inner)
            if keys: found[clip.lower(), node.lower()] = [tuple(float(v) for v in row.split()) for row in keys[1].strip().splitlines()]
    return found


def wrong(binary, source):
    """What a compiled gun has otherwise than its ASCII source. The compiler's own audit cannot read an emitter's keys (the
    timed smoke, flash and late cases, a thrown knife's trail) and fails every clip that has them; here they are compared."""
    from tools.phenomorpher.phenomorpher.engine.rig_native import compare, load_model
    told = compare(binary, source); limit = told['tolerances']; out = [f'{k}: {a} != {b}' for k, (a, b) in told['headerDifferences'].items()] + list(told['staticRig']['differences'])
    for clip in told['failures']:
        row = told['clips'][clip]
        if not (row.get('notComparedControllers') and set(row['notComparedControllers']) <= {f'controller{k}' for k in TIMED} and row['structure'] and row['metadata'] and not any(row['invalidControllers'].values()) and row['positionMetres'] <= limit['positionMetres']
                and row['rotationDegrees'] <= limit['rotationDegrees'] and row['otherMax'] <= limit['otherControllers']): out.append(clip)
    clips = load_model(binary)['clips']; text = Path(source).read_text(encoding='cp1252')
    for number, name in TIMED.items():
        made = {(clip.lower(), node.lower()): np.column_stack((c['times'], np.reshape(c['values'], (len(c['times']), -1)))) for clip, moves in clips.items() for node, row in moves['nodes'].items() if (c := row['controls'].get(number))}
        meant = birthrates(text, name)
        for key in sorted(set(made) | set(meant)):
            a, b = made.get(key), np.asarray(meant.get(key, ()), float)
            if a is None or a.shape != b.shape or not np.allclose(a, b, rtol=1e-5, atol=1e-4): out.append(f'{key[0]}: {name} of {key[1]}')
    return out


def compiled(converted, compiler, addon):
    """Every ASCII model of the folder compiled in one Blender; the binaries go to `resources` only when all of them hold."""
    from tools.phenomorpher.phenomorpher.engine import neverblender_mdl as nvb
    source, resources = converted / 'ascii', converted / 'resources'; models = sorted(source.glob('*.mdl'))
    with tempfile.TemporaryDirectory(dir=converted, prefix='.compile-') as made:
        report = nvb.run(nvb.toolchain(compiler, addon), [{'op': 'compile', 'input': p, 'output': Path(made) / p.name, 'dirs': [source, resources]} for p in models], timeout=60 + 10 * len(models))
        lost = nvb.unresolved_supermodels({p.name: row for p, row in zip(models, report['results'])}); failed = {p.name: why for p in models if (why := wrong(Path(made) / p.name, p))}
        if lost: raise RuntimeError(f'No supermodel found for {", ".join(lost)}')
        if failed: raise RuntimeError('Compiled otherwise than written:\n' + '\n'.join(f'{name}: {"; ".join(why[:4])}' for name, why in failed.items()))
        for p in models: os.replace(Path(made) / p.name, resources / p.name)


def usable(last, blender, compiler, old, addon):
    """The Blender to call, once everything the steps up to `last` start or read is there: a wrong path found at the last step would cost all the work before it."""
    if last >= 1:      # the steps run in the repository's folder, not the caller's
        found = blender if Path(blender).is_file() else shutil.which(blender)
        if not found: raise FileNotFoundError(f'--blender: no program {blender}')
        blender = Path(found).resolve()
    if last >= 2:
        from . import firearm_fx_pilot as fx
        lost = [str(Path(old) / name) for name, _ in (fx.OLD_FLASH, fx.OLD_CASING) if not (Path(old) / name).is_file()]
        if lost: raise FileNotFoundError(f'--old: no {", ".join(lost)}')
    if last >= 3:
        from tools.phenomorpher.phenomorpher.engine import neverblender_mdl as nvb
        if not Path(compiler).is_file(): raise FileNotFoundError(f'--compiler: no program {compiler}')
        nvb.toolchain(compiler, addon)
    return blender


def handed(out, gun):
    """OUT/ready/GUN: copies of the gun's own files out of the folder all guns share."""
    _, item, part, _ = plan(gun); shared, ready = out / 'converted/resources', out / 'ready' / gun; ready.mkdir(parents=True)
    for name in procgun.own_files(shared, part, procgun.names(item, part)['texture']): shutil.copyfile(shared / name, ready / name)


def build(out, guns, blender=None, compiler=None, old=None, addon=None, folder=PICTURES, jobs=2, until='compile'):
    last = STEPS.index(until); needed = {'mesh': {'blender': blender}, 'model': {'old': old}, 'compile': {'compiler': compiler, 'addon': addon}}
    lost = [f'--{name}' for step in STEPS[1:last + 1] for name, value in needed[step].items() if not value]
    if lost: raise ValueError(f'{", ".join(lost)} must be given to go on to `{until}`')
    out = Path(out).resolve(); guns = list(dict.fromkeys(guns)); parts = {}
    if out.exists() and any(out.iterdir()): raise FileExistsError(f'{out} is not empty: give a new folder')
    for gun in guns: pictures(gun, folder); parts.setdefault(procgun.resref(plan(gun)[2]), []).append(gun)
    twice = [names for names in parts.values() if len(names) > 1]
    if twice: raise ValueError(f'These guns share a part and cannot be built together: {twice}')
    blender = usable(last, blender, compiler, old, addon)
    bases = list(dict.fromkeys(plan(gun)[0] for gun in guns)); steps = [('trace', lambda base: trace(base, out / base, folder)), ('mesh', lambda base: mesh(out / base, blender))]
    for step, work in steps[:last + 1]:
        with ThreadPoolExecutor(max(1, jobs)) as pool: failed = {base: why for base, why in zip(bases, pool.map(work, bases)) if why}
        if failed: raise RuntimeError(f'{step} failed:\n' + '\n'.join(f'{base}: {why}' for base, why in failed.items()))
    if last >= 2:
        for gun in guns: write(gun, out / plan(gun)[0], out / 'converted', old)
    if last >= 3:
        compiled(out / 'converted', compiler, addon)
        for gun in guns: handed(out, gun)
    return {gun: procgun.resref(plan(gun)[2]) for gun in guns}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('out', type=Path); p.add_argument('guns', nargs='+', choices=known(), metavar='GUN')
    p.add_argument('--blender', type=Path); p.add_argument('--compiler', type=Path); p.add_argument('--old', type=Path); p.add_argument('--addon', type=Path)
    p.add_argument('--pictures', type=Path, default=PICTURES); p.add_argument('--jobs', type=int, default=2); p.add_argument('--until', choices=STEPS, default='compile'); a = p.parse_args(argv)
    print(json.dumps(build(a.out, a.guns, a.blender, a.compiler, a.old, a.addon, a.pictures, a.jobs, a.until), indent=1)); return 0


if __name__ == '__main__': sys.exit(main())
