"""Verify the coat reference bytes, or rebuild them in a fresh folder, one job at a time."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[2]
LOCK = ROOT / 'docs/tailorkit/coat-baseline-v1.json'  # the reference the nine staged coats were built over (`coat_production` pins its hash): never rewritten
# v2: both outfits and their coats as republished on 2026-12-24. v3: both outfits as published on all twenty bodies,
# gathered from their publication builds; it pins no plain coat (`coat_production` pins the detailed ones over them)
LOCKS = {'v1': LOCK, 'v2': ROOT / 'docs/tailorkit/coat-baseline-v2.json', 'v3': ROOT / 'docs/tailorkit/coat-baseline-v3.json'}
BODIES = ('pmh0', 'pfh0', 'pmg0')  # the bodies the fits were made on: a reference's, unless it names its own (`bodies_of`)
# What the kit no longer builds of a reference it still verifies: since v3 a puffer is drawn in to the body on every body
# but the Fit Human man and woman (`jacket.fit_room`), so the Troll man's are no longer v2's bytes. A build leaves them
# out and says so (`left_out`): found at the end of a run, the mismatch cost forty minutes (review of PR 329, 2026-12-30).
UNBUILT = {'v2': (('pmg0', 'coat4020'), ('pmg0', 'coat4021'))}
OUTFITS = {'vendor': 'street-vendor', 'office': 'office'}
OVER = {'coat4020': 'vendor', 'coat4021': 'vendor', 'coat5010': 'office'}
JOBS = (*OUTFITS, *OVER)
DONOR = 'donor/ascii/pmh0_robe221.mdl'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def bodies_of(lock):
    """The bodies a reference covers, in its order."""
    return tuple(lock.get('bodies', BODIES))


def jobs_of(lock):
    """The builds a reference pins on each of its bodies."""
    return tuple(job for job in JOBS if job in lock.get('builds', JOBS))


def left_out(reference, bodies, jobs):
    """(body, job) of what the kit no longer builds of `reference` among these bodies' jobs."""
    return [(body, job) for body, job in UNBUILT.get(reference, ()) if body in bodies and job in jobs]


def check_files(folder, expected, *, exact=False):
    """Compare by relative name as well as content. Duplicate maps are separate resources."""
    issues = []
    if exact:
        for name in sorted({p.name for p in folder.iterdir()} - expected.keys()):
            issues.append(f'unexpected {folder / name}')
    for name, digest in expected.items():
        path = folder / name
        if not path.is_file():
            issues.append(f'missing {path}')
        elif hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            issues.append(f'SHA-256 differs for {path}')
    if issues:
        raise ValueError('\n'.join(issues))


def verify(folder, body, job, lock):
    expected = lock['resources'][body][job]
    bake = read(folder / 'bake.json')
    if bake['body'] != body or bake['gates']['passed'] is not True or bake['gates']['failures']:
        raise ValueError(f'{folder}: wrong body or failed gates')
    if job in OVER:
        robe = read(folder / 'robe.json')
        if robe['donor']['sha256'] != lock['inputs'][DONOR] or robe['number'] != int(job[4:]):
            raise ValueError(f'{folder}: wrong donor or robe number')
    else:
        options = bake['build']['options']
        if not options['draped'] or not options['compiled'] or options['design'] != lock['designs'][OUTFITS[job]]:
            raise ValueError(f'{folder}: expected a draped and compiled {job} outfit')
    check_files(folder / 'resources', expected, exact=True)
    return len(expected)


def check_inputs(args, bodies, lock):
    """Check the actual runtime files before calling the kit. Keep local paths out of the lock."""
    check_files(args.blender.parent, {args.blender.name: lock['blender']['sha256']})
    check_files(args.xatlas, lock['xatlas'])
    check_files(args.inputs, lock['inputs'])
    check_files(ROOT / 'srn_body', lock['bodyPack'])
    from tools.tailorkit import design
    for name, expected in lock['designs'].items():
        if design.digest(design.load(name)) != expected:
            raise ValueError(f'Design changed: {name}')
    if args.reuse_outfits:
        for body in bodies:
            for job in dict.fromkeys(OVER[j] for j in (args.job or OVER)):
                verify(args.reuse_outfits / body / job, body, job, lock)


def command(args, folder, body, job):
    common = ['--body', body, '--body-pack', 'srn_body', '--xatlas', str(args.xatlas)]
    if job in OUTFITS:
        return ['build', str(folder), '--design', OUTFITS[job], '--body-textures', 'srn_body_tex',
                '--nwn-root', str(args.nwn_root), '--pack', 'srn_parts', '--pack', 'srn_robe',
                '--blender', str(args.blender.resolve()), *common]
    outfit = (args.reuse_outfits or args.root) / body / OVER[job]
    flags = ['--open'] if job != 'coat4020' else []
    if job == 'coat5010':
        flags.extend(['--kind', 'blazer', '--model', 'office', '--over-number', '5010'])
    return ['jacket', str(folder), '--number', job[4:], '--over', str(outfit / 'resources'),
            '--donor', str(args.inputs / DONOR), '--animations', str(args.inputs / 'animations'), *flags, *common]


def run_job(args, folder, body, job):
    profile = ['-m', 'cProfile', '-o', str(args.root / f'{body}-{job}.prof')] if args.profile else []
    cmd = [sys.executable, '-B', *profile, '-m', 'tools.tailorkit', *command(args, folder, body, job)]
    start = time.perf_counter()
    subprocess.run(cmd, check=True)
    print(f'{body}/{job} {time.perf_counter() - start:.1f} s', flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, help='body/build folders to verify, or a new output under .tmp')
    parser.add_argument('--body', help="default all the reference's")
    parser.add_argument('--job', choices=JOBS, action='append', help='select jobs to verify or coats to rebuild over reused outfits')
    parser.add_argument('--build', action='store_true', help='run the serial baseline before comparing')
    parser.add_argument('--profile', action='store_true', help='save cProfile data for each build')
    parser.add_argument('--reuse-outfits', type=Path, help='build only coats over verified outfits from this root')
    parser.add_argument('--reference', choices=tuple(LOCKS), default='v2', help="the pinned reference: v2 (default, as republished 2026-12-24; the Troll man's puffers verify, but the kit no longer builds them), v1 (what the first staged coats stand on; its saved builds verify, but the kit no longer builds them) or v3 (the published outfits of all twenty bodies: verified, not built here)")
    for flag in ('inputs', 'blender', 'xatlas', 'nwn-root'):
        parser.add_argument('--' + flag, type=Path)
    args = parser.parse_args(argv)
    lock = read(LOCKS[args.reference])
    known = jobs_of(lock)
    if args.body and args.body not in bodies_of(lock) or args.job and not set(args.job) <= set(known):
        parser.error(f'reference {args.reference} pins {", ".join(known)} on {", ".join(bodies_of(lock))}')
    bodies = (args.body,) if args.body else bodies_of(lock)
    jobs = tuple(dict.fromkeys(args.job)) if args.job else known
    skipped = []
    if args.build:
        if not set(OVER) <= set(known):
            parser.error(f'reference {args.reference} pins published outfits alone: verify them here, and build the coats over them with coat_production')
        if not (args.inputs and args.blender and args.xatlas and (args.nwn_root or args.reuse_outfits)):
            parser.error('--build needs --inputs, --blender, --xatlas and --nwn-root or --reuse-outfits')
        if args.job and (not args.reuse_outfits or not set(jobs).issubset(OVER)):
            parser.error('select individual builds with --reuse-outfits and --job coatNUMBER')
        asked = tuple(OVER) if args.reuse_outfits and not args.job else jobs
        skipped = left_out(args.reference, bodies, asked)
        if len(skipped) == len(bodies) * len(asked):  # nothing else was asked for
            parser.error(f'the kit no longer builds {", ".join("/".join(pair) for pair in skipped)} of reference {args.reference}: '
                         'a puffer is now drawn in to the body. Saved builds still verify')
        if Path.cwd() != ROOT or ROOT / '.tmp' not in args.root.resolve().parents or args.root.exists():
            parser.error('build from the repository root into a new folder under .tmp')
        from tools.tailorkit.tailor import source_digest
        source = source_digest()
        check_inputs(args, bodies, lock)
        if args.reuse_outfits and not args.job:
            jobs = tuple(OVER)
        args.root.mkdir(parents=True)
    elif args.profile or args.reuse_outfits or args.blender or args.xatlas or args.inputs or args.nwn_root:
        parser.error('runtime and input options require --build')
    count = 0
    for body in bodies:
        for job in jobs:
            if (body, job) in skipped:
                print(f'{body}/{job} left out: the kit no longer builds it of reference {args.reference}; a saved build still verifies', flush=True)
                continue
            folder = args.root / body / job
            if args.build:
                run_job(args, folder, body, job)
            count += verify(folder, body, job, lock)
    if args.build:
        check_inputs(args, bodies, lock)
        if source_digest() != source:
            raise ValueError('Kit source changed during the run')
    print(f'{count} resources match the Blender {lock["blender"]["version"]} reference' + (f'; {len(skipped)} builds left out' if skipped else ''))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
