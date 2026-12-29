"""Rebuild or verify the nine staged jackets against a pinned reference. Stage bakes, ledgers and body overlays only."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

from tools.armorkit import publish
from tools.armorkit.registry import require
from . import coat_baseline as base, register, tailor


LOCK = base.ROOT / 'docs/tailorkit/coat-production-v1.json'  # the nine as reviewed in the client, over baseline v1's outfits: never rewritten
# each reference with the baseline it stands on. v2: the nine staged again over the republished outfits (2026-12-29), not reviewed in the client
LOCKS = {'v1': (LOCK, base.LOCKS['v1']), 'v2': (base.ROOT / 'docs/tailorkit/coat-production-v2.json', base.LOCKS['v2'])}
JOBS = tuple((body, job) for body in base.BODIES for job in base.OVER)
BODY_PACK = base.ROOT / 'srn_body'


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8', newline='\n')


def snapshot(args, reference, lock, pinned=None):
    """Verify the actual donor, drapes, rigs and stock clips on both sides of a serial run."""
    base.check_inputs(args, base.BODIES, reference)
    base.check_files(BODY_PACK, lock['parents'])
    files = [*(pinned or LOCKS['v1']), *(register.OUTFITS / f'{name}.parts.json' for name in base.OUTFITS.values())]
    kit = tailor.built(BODY_PACK, base.BODIES[0], {})
    return {'kit': {key: kit[key] for key in ('commit', 'changed', 'source')},
            'inputs': {path.relative_to(base.ROOT).as_posix(): publish.sha(path) for path in files}}


def check_bake(folder, body, job, reference, lock, kit):
    """Require an actual publishable robe bake with a separate, byte-pinned overlay."""
    base.verify(folder, body, job, {'resources': lock['resources'], 'inputs': reference['inputs']})
    surveyed = publish.survey(folder)
    bake = surveyed['record']
    build = bake['build']
    options = build['options']
    report = base.read(folder / 'robe.json')
    model = base.OUTFITS[base.OVER[job]]
    number = int(job[4:])
    name = body + '_robe' + job[4:]
    layer = 'tk_lap1_' + body
    filename = layer + '.mdl'
    require(not surveyed['wrong'] and set(surveyed['files']) == lock['resources'][body][job].keys()
            and surveyed['supermodels'] == {name: layer}, f'{folder}: incomplete robe or wrong supermodel')
    require(bake['model'] == report['model'] == model and report['body'] == body and bake['number'] == number
            and report['gates'] == bake['gates'] and report['models'] == bake['models']
            and report['triangles'] <= 30000 and all(build[k] == value for k, value in kit.items())
            and build['bodyModel'] == reference['bodyPack'][body + '.mdl'] and build['donor'] == report['donor']
            and all(options.get(k) is True for k in ('detail', 'shoulders', 'seated'))
            and options['open'] == report['open'] == (number != 4020)
            and options['over']['number'] == (5010 if number == 5010 else 4020)
            and options.get('kind', 'puffer jacket') == ('blazer' if number == 5010 else 'puffer jacket')
            and options['wear'] == 0.5, f'{folder}: wrong build recipe or provenance')
    require(build['overlay'] == report['fit']['overlay'] and build['overlay']['name'] == layer
            and build['overlay']['sha256'] == lock['overlays'][filename], f'{folder}: wrong overlay record')
    base.check_files(folder / 'overlays', {filename: lock['overlays'][filename]}, exact=True)
    base.check_files(folder / 'ascii', {k: v for k, v in lock['resources'][body][job].items()
                                        if k.endswith(('.mdl', '.plt'))}, exact=True)
    return surveyed


def check_stage(root, lock, bakes):
    stage = root / 'body-overlays'
    base.check_files(stage, {**lock['parents'], **lock['overlays']}, exact=True)
    for bake in bakes:
        failures = publish.overlay_failures(bake, stage)
        require(not failures, str(failures))


def receipts(root):
    paths = [root / 'body-overlays.json', *(root / f'{model}.ledger.json' for model in base.OUTFITS.values())]
    for body, job in JOBS:
        paths.extend(root / body / job / name for name in ('bake.json', 'robe.json', 'robe.npz'))
    return {path.relative_to(root).as_posix(): publish.sha(path) for path in paths}


def run(args):
    root = args.root
    pinned = LOCKS[args.reference]
    lock, reference = (base.read(path) for path in pinned)
    require(lock['schemaVersion'] == 1 and publish.sha(pinned[1]) == lock['baselineSha256'],
            'Wrong production or Blender baseline lock')
    if args.build:
        require(Path.cwd() == base.ROOT and base.ROOT / '.tmp' in root.resolve().parents and not root.exists(),
                'Build from the repository root into a new folder under .tmp')
        frozen = snapshot(args, reference, lock, pinned)
        root.mkdir(parents=True)
        save(root / 'inputs.json', frozen)
        times = {}
        for body, job in JOBS:
            folder = root / body / job
            cmd = base.command(args, folder, body, job) + ['--detail', '--shoulders', '--seated']
            start = time.perf_counter()
            subprocess.run([sys.executable, '-B', '-m', 'tools.tailorkit', *cmd], check=True)
            seconds = round(time.perf_counter() - start, 2)
            times[f'{body}/{job}'] = seconds
            check_bake(folder, body, job, reference, lock, frozen['kit'])
            print(f'{body}/{job} verified in {seconds} s', flush=True)
        require(frozen == snapshot(args, reference, lock, pinned), 'Kit or inputs changed during the run')
    else:
        result = base.read(root / 'production.json')
        frozen = base.read(root / 'inputs.json')
        # a stage records the reference it was built against; the default is v2, and a saved v1 stage names only v1's
        key = pinned[0].relative_to(base.ROOT).as_posix()
        built = [name for name, (path, _) in LOCKS.items() if path.relative_to(base.ROOT).as_posix() in frozen['inputs']]
        require(key in frozen['inputs'], f'{root} was built against {" and ".join(built) or "no known reference"}, not {args.reference}'
                + ''.join(f': verify it with --reference {name}' for name in built[:1]))
        require(frozen == result['snapshot'] and frozen['inputs'][key] == publish.sha(pinned[0])
                and receipts(root) == result['receipts'], 'Changed build records or reference')

    bakes = [check_bake(root / body / job, body, job, reference, lock, frozen['kit']) for body, job in JOBS]
    if args.build:
        stage = root / 'body-overlays'
        stage.mkdir()
        for name in lock['parents']:
            shutil.copyfile(BODY_PACK / name, stage / name)
        # Each cut was checked independently against the same per-body digest above.
        for body in base.BODIES:
            name = f'tk_lap1_{body}.mdl'
            shutil.copyfile(root / body / 'coat4020' / 'overlays' / name, stage / name)
    check_stage(root, lock, bakes)
    if args.build:
        save(root / 'body-overlays.json', {'schemaVersion': 1, 'pack': 'srn_body', 'add': lock['overlays'],
                                           'requires': lock['parents']})
        for model in base.OUTFITS.values():
            folders = [b['folder'] for b in bakes if b['record']['model'] == model]
            tailor.ledger(root / f'{model}.ledger.json', folders, model=model)
        save(root / 'production.json', {'snapshot': frozen, 'seconds': times, 'receipts': receipts(root)})
    print(f'{len(bakes)} bakes and {len(lock["overlays"])} shared overlays match the {args.reference} reference')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--reference', choices=tuple(LOCKS), default='v2', help="the pinned reference: v2 (default, over the outfits as republished) or v1 (as reviewed in the client; the kit no longer builds its outfits, so its saved stages are verified only)")
    for flag in ('inputs', 'blender', 'xatlas', 'reuse-outfits'):
        parser.add_argument('--' + flag, type=Path)
    args = parser.parse_args()
    runtime = (args.inputs, args.blender, args.xatlas, args.reuse_outfits)
    if args.build and not all(runtime) or not args.build and any(runtime):
        parser.error('supply --inputs, --blender, --xatlas and --reuse-outfits only and always with --build')
    args.job = None  # Verify both outfits on every body.
    run(args)


if __name__ == '__main__':
    main()
