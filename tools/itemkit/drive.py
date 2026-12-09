"""The item driver: every wave step as one command, with machine paths from the item workspace (workspace.py).

    python -m tools.itemkit.drive [--workspace FILE] COMMAND ...

Generation (one GPU job at a time, through the shared ledger; ComfyUI only when this driver started it):
    comfy start|stop|status          image DESIGN colour|clay        condition DESIGN ID [--notes "user's words" --keyed D,C]
    gen ID STAGE --manifest SUFFIX [--attempt aN]                      calibrated ID FOV [--source SUFFIX]
    colour-geometry ID SRC DST --notes "user's words"   (geometry from the colour detail image, not the clay)
    approve-geometry ID ATTEMPT SRC DST --notes "user's words"
    textured ID ATTEMPT SRC --notes ... [--straight DIR] [--field-range LO HI]
Processing (CPU, through the verified launcher):
    fit ID SRC DST WORKING DONOR [--overrides JSON] [--measure-only] [--donor-review "user's words"] [--authority "user's words"]
    opening-probes ID SUFFIX [--write NEW_SUFFIX]   (measured probes for the reviewed openings, from the fitted shell)
    preview ID SUFFIX                 stage ID SUFFIX STAGE           review ID SUFFIX STAGE approved|rejected NOTES
    chain ID SUFFIX STAGE...          batch ID:SUFFIX... --stages S,S,... [--jobs N]
Fixtures and in-game capture:
    fixture-inputs ID SUFFIX NAME     refixture ID SUFFIX NAME [--capture]       capture FIXTURE_DIR OUTPUT
Families:
    contract FAMILY ID --wave NAME [--visible N] [--base FOLDER] [--replace-stock]   views GLB OUTPUT [--textured]   decimate IN OUT [--faces N]
    retire-contracts FOLDER --reason TEXT [--contract FAMILY_FILE]...   (an abandoned or test contract folder, or only
                                            its named contracts, gives its appearance slots back)
Publication (tools/itemkit/publish.py; docs/items/approved-weapons-release.md):
    publish ID:SUFFIX... --statement "user's words"... --review TEXT [--date YYYY-MM-DD] [--dry-run]
Bake misses and shell recovery (CPU; docs/items/early-checks-and-recovery.md):
    screen ID SUFFIX DONOR [--distance M --alignment A]     patch-measure ID SUFFIX DONOR REPORT
    patch-add ID SUFFIX NEW_SUFFIX --faces F,F,... --distance M --notes "review" [--user-approval "user's words"]
    shell-from-donor IN OUT [--voxel M|auto --flush --faces N --dilate N --erode N --sigma S --taubin N]
    plug-donor ID SUFFIX OUT_DIR --faces F,F,... [--mode shell|target --radius M --arrays A --fit R]   (donor_plug)
    drop-specks IN OUT        repair-shell IN OUT [--rings N]        remesh-shell IN OUT EDGE [--taubin N]

Nothing here approves a design: every approval a command records quotes words the user gave (`--notes`,
`--donor-review`, `--statement`), and automatic chain approvals say they are numerical passes only.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.itemkit.workspace import REPO, Workspace

PROCESSING = ('fit', 'reduce', 'unwrap', 'finish', 'bake', 'shadow', 'render', 'export', 'native', 'fixture')
CHAIN_NOTES = ('Automated chain {date}: this stage passed every numerical gate of the pipeline on this manifest. Numerical pass only; '
               'visible quality is reviewed at the render and in-hand stages before any acceptance.')
MAX_JOBS = 3          # independent per-item processing runs at once (user, 2026-10-07); each Blender renders on 4 threads
DECODER_RANGE = (-.05, 1.065)   # the appearance decoder's colour-field range; a wider one is reviewed (donor_manifest)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 22), b''): h.update(block)
    return h.hexdigest()


def read(path): return json.loads(Path(path).read_text(encoding='utf-8'))


def copy_checked(source, target, expected):
    """Copy `source` to `target` unless an exact copy is there; True when `target` then has the `expected` hash.

    The copy lands beside the target and is moved into place, so an interrupted copy never leaves a truncated file
    that a later call would accept by its name; a target with another hash is such a broken copy and is replaced."""
    target = Path(target); target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and sha(target) == expected: return True
    partial = target.with_name(target.name+'.partial'); shutil.copyfile(source, partial)
    if sha(partial) != expected: partial.unlink(); return False
    partial.replace(target); return True


def write_new(path, data):
    path = Path(path)
    if path.exists(): raise SystemExit(f'{path.name} exists: choose a new suffix (manifests are immutable)')
    path.write_text(json.dumps(data, indent=2), encoding='utf-8'); return path


DATA_INPUTS = ('.png', '.jpg', '.jpeg', '.webp', '.glb', '.npz', '.npy', '.latent')     # a request's reference, clay and shape pins


def workflow_key(request):
    """What decides a generation job's output: its workflow with the per-job token and output namespace taken out, and
    the content of the images and shapes it uploads (the workflow names them by the token alone)."""
    text = json.dumps(request['prompt'], sort_keys=True)
    for value in (request['token'], str(request['outputNamespace'])): text = text.replace(value, '')
    data = sorted({row['sha256'] for row in request.get('inputs', ()) if isinstance(row, dict) and str(row.get('path', '')).lower().endswith(DATA_INPUTS)})
    return hashlib.sha256((text + json.dumps(data)).encode('utf-8')).hexdigest()


class Driver:
    def __init__(self, workspace):
        self.ws = workspace

    # -- plumbing -------------------------------------------------------------------------------------------------
    def manifest(self, design, suffix): return self.ws.handoff/f'{design}.{suffix}.asset.json'

    def run_dir(self, design, suffix): return self.ws.items/design/f'run-{suffix}'

    def python(self, *args, log=None, check=True, env=None):
        command = [str(self.ws.python), '-B', *map(str, args)]
        out = open(log, 'w', encoding='utf-8') if log else None
        try:
            done = subprocess.run(command, cwd=REPO, env=env or self.ws.environment(), stdout=out or subprocess.PIPE,
                                  stderr=subprocess.STDOUT if out else subprocess.PIPE, text=True)
        finally:
            if out: out.close()
        if check and done.returncode:
            detail = Path(log).read_text(encoding='utf-8', errors='replace')[-1500:] if log else (done.stderr or '')[-1500:]
            raise SystemExit(f'{" ".join(map(str, args[:3]))} failed (exit {done.returncode}):\n{detail}')
        return done

    def launch(self, design, run, name, inputs_args, command, *, kind='processing'):
        """List the consumed inputs, then run one run_itemkit command through the verified shared-tool launcher."""
        run = Path(run); run.mkdir(parents=True, exist_ok=True); rt = self.ws.runtime
        bindings = self.ws.bindings(kind); n = 1
        # A launch that failed early may leave its input listing without a launch folder: skip both.
        while (run/f'launch-{name}-{n}').exists() or (run/f'inputs-{name}-{n}.json').exists(): n += 1
        listing = run/f'inputs-{name}-{n}.json'
        self.python('tools/itemkit/run_itemkit.py', 'inputs', '--bindings', bindings, *inputs_args, '--output', listing)
        out = run/f'launch-{name}-{n}'
        done = self.python('tools/phenotypes/launch_shared_tool.py', '--toolchain', rt/'toolchain.json',
                           '--migration-receipt', rt/'migration.json', '--tool', 'python', '--output', out,
                           '--input-path-list', listing, '--', 'tools/itemkit/run_itemkit.py', *command[:1], '--bindings', bindings,
                           *command[1:], check=False)
        stdout = (out/'stdout.log').read_text(encoding='utf-8', errors='replace') if (out/'stdout.log').exists() else ''
        stderr = (out/'stderr.log').read_text(encoding='utf-8', errors='replace') if (out/'stderr.log').exists() else ''
        if done.returncode:
            # The launcher may fail before it writes its logs (stale migration, bad toolchain): then its own output says why.
            detail = stderr or f'{done.stdout or ""}{done.stderr or ""}'
            raise SystemExit(f'{design}: {command[0]} failed (exit {done.returncode}); {out}\n{detail[-1500:]}')
        return stdout, stderr, out

    # -- generation -----------------------------------------------------------------------------------------------
    def comfy(self, action):
        import urllib.request
        url = self.ws.data['comfy']['url']; pidfile = self.ws.runtime/'comfy.pid'
        def up():
            try: urllib.request.urlopen(url+'/system_stats', timeout=3); return True
            except OSError: return False
        def gpu():
            # One line per GPU; the busiest one decides.
            rows = [line.split(',') for line in subprocess.run(['nvidia-smi', '--query-gpu=memory.used,utilization.gpu', '--format=csv,noheader,nounits'],
                                                                 capture_output=True, text=True).stdout.splitlines() if line.strip()]
            return max(int(r[0]) for r in rows), max(int(r[1]) for r in rows)
        if action == 'status': return {'comfy': 'up' if up() else 'down', 'gpuMiB_util': gpu()}
        if self.ws.data['comfy'].get('shared'):
            # A shared ComfyUI (Comfy Desktop, attested): other sessions and the user queue into it, so this driver
            # never starts or stops it. Every request checks its identity against the bound approved snapshot.
            if action == 'start':
                if not up(): raise SystemExit('The shared ComfyUI is not running: start Comfy Desktop')
                return {'comfy': 'shared', 'url': url}
            if action == 'stop': return {'comfy': 'shared: left running for the other sessions and the user'}
        if action == 'start':
            if up(): raise SystemExit('ComfyUI already answers: not starting a second one')
            used, util = gpu()
            if not os.environ.get('ALLOW_BUSY') and (used >= 5000 or util >= 40): raise SystemExit(f'GPU busy ({used} MiB, {util}%): not starting')
            c = self.ws.data['comfy']; n = 1
            while (self.ws.runtime/f'comfy-run-{n}.log').exists() or (self.ws.runtime/f'comfy-run-{n}.json').exists(): n += 1
            log = self.ws.runtime/f'comfy-run-{n}.log'
            with open(log, 'w') as handle:     # the child keeps its own copy of the handle
                process = subprocess.Popen([str(self.ws.path(c['python'])), '-I', '-B', str(self.ws.path(c['startup'])), '--config',
                                            str(self.ws.path(c['config'])), '--receipt', str(self.ws.runtime/f'comfy-run-{n}.json')],
                                           stdout=handle, stderr=subprocess.STDOUT, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            pidfile.write_text(str(process.pid))
            for _ in range(90):
                if up(): return {'comfy': 'up', 'pid': process.pid, 'run': n}
                if process.poll() is not None: break
                time.sleep(5)
            # Stop what this call started and forget its PID: a stale PID file could later name an unrelated process.
            if process.poll() is None: subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'], capture_output=True)
            pidfile.unlink(missing_ok=True)
            raise SystemExit(f'ComfyUI did not come up; see {log}')
        if action == 'stop':
            if not pidfile.exists(): return {'comfy': 'no PID file: nothing this driver started'}
            pid = int(pidfile.read_text())
            # A PID outlives its process: kill it only while it is still the startup script this driver launched.
            startup = Path(self.ws.path(self.ws.data['comfy']['startup'])).name.lower()
            query = subprocess.run(['powershell', '-NoProfile', '-Command', f'(Get-CimInstance Win32_Process -Filter "ProcessId={pid}").CommandLine'],
                                   capture_output=True, text=True)
            # A failed query says nothing about the process: keep the PID file rather than forget a running ComfyUI.
            if query.returncode: raise SystemExit(f'Could not read the command line of PID {pid}: {query.stderr.strip()[-300:]}')
            if startup not in query.stdout.strip().lower():
                if up(): raise SystemExit(f'PID {pid} is not the ComfyUI this driver started, yet ComfyUI answers: stop it yourself')
                pidfile.unlink(); return {'comfy': f'PID {pid} is no longer the ComfyUI this driver started: nothing stopped, stale PID file removed'}
            subprocess.run(['taskkill', '/PID', str(pid), '/T', '/F'], capture_output=True); pidfile.unlink()
            time.sleep(3)
            if up(): raise SystemExit('ComfyUI still answering after stopping the process this driver started')
            return {'comfy': 'stopped', 'pid': pid}
        raise SystemExit('comfy start|stop|status')

    def gen(self, design, stage, suffix, attempt='a1'):
        """request -> submit -> collect for one generation stage; geometry also gets a shape check and clay views."""
        manifest = self.manifest(design, suffix); run = self.ws.items/design/f'{stage}-{attempt}'
        if (run/'job/submission.json').exists(): raise SystemExit(f'{design} {stage}-{attempt} already submitted: reconcile it instead')
        flags = {'appearance': ['--appearance-donor'], 'export': ['--working-shell']}.get(stage, [])
        common = ['--manifest', manifest, '--stage', stage]
        self.launch(design, run, 'request', common, ['request', '--manifest', manifest, '--stage', stage, '--output', run/'request', *flags], kind='generation')
        if stage in ('geometry', 'appearance'):
            # The same workflow and seeds return the same result byte for byte (Defiance T-250 a2, 2026-11-17: an attempt
            # spent for nothing). Refused after the free request and before the submit that the ledger counts.
            new = workflow_key(read(run/'request'))
            def repeats(earlier):
                try: return workflow_key(read(earlier)) == new
                except (KeyError, OSError, ValueError): return False       # an unreadable earlier request proves no repeat
            same = [p.parent.name for p in sorted((self.ws.items/design).glob(f'{stage}-*/request'))
                    if p.parent != run and (p.parent/'job/submission.json').exists() and repeats(p)]
            if same: raise SystemExit(f'{design} {stage}-{attempt} repeats the workflow and seeds of {", ".join(same)} and would return the same result: '
                                      "set geometrySeedOffset in a new manifest or change the reference (geometry); use textured --appearance-seed (appearance)")
        # submit waits in headkit.shared_comfy.slot for the GPU lease and an idle queue, before any ledger record.
        out, _, _ = self.launch(design, run, 'submit', [*common, '--extra', run/'request'],
                                ['submit', '--request', run/'request', '--output', run/'job'], kind='generation')
        token = re.search(r'"token": "([0-9a-f]+)"', out); token = token and token.group(1)
        if not token: raise SystemExit(f'{design}: no token from submit\n{out[-800:]}')
        self.launch(design, run, 'collect', [*common, '--extra', run/'job/submission-intent.json'],
                    ['collect', '--token', token, '--output', run/'job', '--wait'], kind='generation')
        collection = read(run/'job/collection.json'); result = {'design': design, 'stage': stage, 'token': token, 'state': collection['state']}
        if stage == 'geometry':
            glb = next(o['path'] for o in collection['outputs'] if o['path'].endswith('.glb')); family = read(self.ws.handoff/read(manifest)['familyProfile']['path'])['family']
            check = self.ws.items/design/f'geometry-{attempt}-shape-check.json'
            self.python('-m', 'tools.itemkit.straightness', 'check', glb, '--family', family, '--output', check, check=False)
            result['views'] = self.views(glb, self.ws.items/design/f'geometry-{attempt}-views')
            if check.exists(): result['shape'] = read(check)['metrics']
        return result

    def colour_geometry(self, design, src, dst, notes):
        """A manifest whose geometry comes from the detailed colour image itself (detailed-v1) instead of the clay.

        The clay pair stays pinned and reviewed; only the geometry branch changes. Its background review already binds
        the colour image and its mask. A long design also gets the side-view waiver, which quotes the user's words."""
        from tools.itemkit.straightness import LONG_FAMILIES
        if not notes.strip(): raise SystemExit("--notes must quote the user's direction to mesh from the colour image")
        m = read(self.manifest(design, src)); inputs = m['inputs']
        if m.get('conditioning') != 'clay-detail-v1': raise SystemExit(f'{design}.{src} is not a clay/detail manifest')
        m['conditioning'] = 'detailed-v1'; inputs['geometry'] = inputs['detail']; inputs['mask'] = inputs['foregroundMask']
        # Every family keeps the user's words for the changed geometry source, not only those needing the waiver.
        m['approval']['colourGeometry'] = {'decision': 'approved', 'geometrySha256': inputs['detail']['sha256'], 'notes': notes}
        if read(self.ws.handoff/m['familyProfile']['path'])['family'] in LONG_FAMILIES:
            m['approval']['referenceView'] = {'view': 'side', 'decision': 'approved', 'sideViewWaiver': True, 'notes': notes}
        return str(write_new(self.manifest(design, dst), m))

    def calibrated(self, design, fov, source='wave1-v2-contract'):
        if not 25 <= fov <= 70: raise SystemExit('A reviewed geometry FOV is between 25 and 70 degrees')
        m = read(self.manifest(design, source))
        if m['camera'] != {'reviewed': False, 'fovDegrees': None}: raise SystemExit('Source manifest already has a camera')
        m['camera'] = {'reviewed': True, 'fovDegrees': float(fov)}
        return str(write_new(self.manifest(design, 'calibrated-v2'), m))

    def approve_geometry(self, design, attempt, src, dst, notes):
        """Bind the collected clay to a manifest with the user's approval words."""
        if not notes.strip(): raise SystemExit("--notes must quote the user's clay approval")
        c = read(self.ws.items/design/f'geometry-{attempt}/job/collection.json')
        if c['state'] != 'complete': raise SystemExit('Geometry job not complete')
        (glb,), (npz,) = [o for o in c['outputs'] if o['path'].endswith('.glb')], [o for o in c['outputs'] if o['path'].endswith('.npz')]
        m = read(self.manifest(design, src))
        for role, o, name in (('geometryRaw', glb, 'geometry-raw.glb'), ('shape', npz, 'shape.npz')):
            target = self.ws.handoff/'generated'/design/f'geometry-{attempt}'/name
            if not copy_checked(o['path'], target, o['sha256']): raise SystemExit(f'{role} copy differs from the collected output')
            m['inputs'][role] = {'path': target.relative_to(self.ws.handoff).as_posix(), 'sha256': o['sha256']}
        m['approval']['generatedGeometry'] = {'decision': 'approved', 'geometryRawSha256': glb['sha256'], 'shapeSha256': npz['sha256'], 'notes': notes}
        return str(write_new(self.manifest(design, dst), m))

    def donor_manifest(self, design, src, dst, notes, attempt='a1', field_range=None):
        """The donor manifest: the appearance job's 200K donor and colour field, with the field's reviewed value range.

        The decoder range is -0.05..1.065. A field that overshoots it slightly (decoder overshoot the bake clamps; the
        wave-3 Vibro Knife's -0.216..1.121, 433 of 1.58M samples, 2026-11-13) is refused with its measured range; a rerun
        with `field_range` (LO, HI) that contains it binds that range to the field's hash, within donor.py's limits.
        The textured views still need the user's look."""
        import numpy as np
        from tools.itemkit.donor import field_policy
        c = read(self.ws.items/design/f'appearance-{attempt}/job/collection.json')
        if c['state'] != 'complete': raise SystemExit('Appearance job not complete')
        by = {Path(o['path']).name: o for o in c['outputs']}; m = read(self.manifest(design, src))
        if by['node-961_00001.glb']['sha256'] != m['inputs']['geometryRaw']['sha256']: raise SystemExit('Appearance ran on another shape')
        for role, node, name in (('geometryDonor', 'node-922_00001.glb', 'donor-200k-768.glb'), ('field', 'node-962_00001.npz', 'appearance-field.npz')):
            o = by[node]; target = self.ws.handoff/'generated'/design/f'appearance-{attempt}'/name
            if not copy_checked(o['path'], target, o['sha256']): raise SystemExit(role+' copy differs')
            m['inputs'][role] = {'path': target.relative_to(self.ws.handoff).as_posix(), 'sha256': o['sha256']}
        with np.load(self.ws.handoff/m['inputs']['field']['path']) as z:
            attrs = z['attrs']; lo, hi = float(attrs.min()), float(attrs.max())
            outside = int(((attrs < DECODER_RANGE[0]) | (attrs > DECODER_RANGE[1])).any(1).sum()); total = len(attrs)
        field_sha = m['inputs']['field']['sha256']
        policy_for = lambda a, b: {'allowDecoderOvershoot': True, 'fieldSha256': field_sha, 'minimum': a, 'maximum': b}
        low, high = DECODER_RANGE if field_range is None else (float(field_range[0]), float(field_range[1]))
        if not (low <= lo and hi <= high):
            # Rounded out to the hundredth after removing float noise (1.12 * 100 is 112.00000000000001), then a step
            # further where that lands inside the measured value (float32 -0.2 is -0.20000000298), so the rerun passes.
            s_lo = np.floor(round(lo * 100, 6)) / 100; s_lo -= .01 * (s_lo > lo)
            s_hi = np.ceil(round(hi * 100, 6)) / 100; s_hi += .01 * (s_hi < hi)
            s_lo, s_hi = round(float(min(DECODER_RANGE[0], s_lo)), 2), round(float(max(DECODER_RANGE[1], s_hi)), 2); suggest = f'{s_lo:g} {s_hi:g}'
            try: field_policy(policy_for(s_lo, s_hi), field_sha)
            except ValueError as error:                     # no reviewed range can take it: the bake would refuse any
                raise SystemExit(f'Appearance field {lo:.4f}..{hi:.4f} overshoots past what a reviewed range may allow '
                                 f'({outside} of {total} samples outside the decoder range; {error}): regenerate the appearance')
            raise SystemExit(f'Appearance field {lo:.4f}..{hi:.4f} lies outside {low:g}..{high:g} ({outside} of {total} samples outside '
                             f'the decoder range): review the textured result and rerun with --field-range {suggest}')
        if field_range is not None and (low, high) != DECODER_RANGE and DECODER_RANGE[0] <= lo and hi <= DECODER_RANGE[1]:
            raise SystemExit(f'Appearance field {lo:.4f}..{hi:.4f} fits the decoder range: no reviewed --field-range is needed')
        policy = policy_for(low, high)
        try: field_policy(policy, field_sha)
        except ValueError as error: raise SystemExit(f'--field-range {low:g} {high:g}: {error}')
        measured = f' Field value range measured {lo:.4f}..{hi:.4f}.'
        if (low, high) != DECODER_RANGE:
            measured += (f' {outside} of {total} samples ({100 * outside / total:.3f}%) lie outside the decoder range '
                         f'{DECODER_RANGE[0]}..{DECODER_RANGE[1]}; the reviewed range {low:g}..{high:g} lets the bake clamp them.')
        m['approval']['sourceDonor'] = {'decision': 'approved', 'geometryDonorSha256': m['inputs']['geometryDonor']['sha256'],
                                        'fieldSha256': field_sha, 'notes': notes + measured}
        m['processing']['sourceDonorTopologyPolicy'] = 'sampling-surface-v1'
        m['processing']['sourceFieldPolicy'] = policy
        return str(write_new(self.manifest(design, dst), m))

    def textured(self, design, attempt, src, notes, straight=None, field_range=None, appearance_seed=0):
        """Approved clay -> appearance (with the 200K donor) -> donor manifest -> CPU colour bake -> textured views.

        `field_range` (LO, HI): the colour field's reviewed value range when it overshoots the decoder (donor_manifest).
        `appearance_seed` N > 0 colours the same approved clay again with the texture noise seed moved by N (the same
        seed returns the same colours): job appearance-sN, manifests geometry-approved-seedN-v1 and donor-seedN-v1."""
        if not notes.strip(): raise SystemExit("--notes must quote the user's clay approval")
        collection = self.ws.items/design/f'geometry-{attempt}/job/collection.json'
        if not collection.exists(): raise SystemExit(f'{design}: geometry {attempt} was never collected')
        if not self.manifest(design, 'geometry-approved-v1').exists(): self.approve_geometry(design, attempt, src, 'geometry-approved-v1', notes)
        collected = read(collection)
        glb = next(o['sha256'] for o in collected['outputs'] if o['path'].endswith('.glb'))
        if read(self.manifest(design, 'geometry-approved-v1'))['approval']['generatedGeometry']['geometryRawSha256'] != glb:
            raise SystemExit(f'geometry-approved-v1 binds another attempt than {attempt}: this chain continues only one approved clay')
        coloured, job, donor_suffix = 'geometry-approved-v1', 'a1', 'donor-v1'
        if appearance_seed:
            coloured, job, donor_suffix = f'geometry-approved-seed{appearance_seed}-v1', f's{appearance_seed}', f'donor-seed{appearance_seed}-v1'
            if not self.manifest(design, coloured).exists():
                write_new(self.manifest(design, coloured), {**read(self.manifest(design, 'geometry-approved-v1')), 'appearanceSeedOffset': appearance_seed})
        if not (self.ws.items/design/f'appearance-{job}/job/collection.json').exists():
            self.comfy('start')
            try: self.gen(design, 'appearance', coloured, job)
            finally: self.comfy('stop')
        if self.manifest(design, donor_suffix).exists():
            policy = read(self.manifest(design, donor_suffix))['processing']['sourceFieldPolicy']
            if field_range is not None and [policy['minimum'], policy['maximum']] != [float(x) for x in field_range]:
                raise SystemExit(f"{donor_suffix} exists with the field range {policy['minimum']:g}..{policy['maximum']:g}: "
                                 '--field-range binds only a new donor manifest (manifests are immutable)')
        else:
            self.donor_manifest(design, coloured, donor_suffix, 'Automated chain: 200K/768 UDF donor and colour field from the appearance job '
                                'on the approved clay (raw mesh hash checked identical). Visual review of the textured result is still required.',
                                attempt=job, field_range=field_range)
        run = self.run_dir(design, donor_suffix)
        # The donor of the attempt the run's state records: attempt folders are not ordered, and an older or failed
        # attempt may hold a textured-donor.glb too.
        recorded = lambda: (read(run/'state.json')['stages'].get('donor') if (run/'state.json').exists() else None)
        # A failed attempt is recorded too (the wave-4 Nodachi's UV coverage refusal); the runner retries it on a
        # corrected snapshot, so only a complete receipt is reused.
        def complete():
            entry = recorded()
            if entry is None: return False
            receipt = Path(entry['path'])
            if not receipt.is_file(): raise SystemExit(f'{design}: {run/"state.json"} records a donor receipt that is missing: {receipt}')
            return read(receipt).get('state') == 'complete'
        if not complete(): self.stage(design, donor_suffix, 'donor')
        if not complete(): raise SystemExit(f'{design}: the donor stage did not complete; see {run}')
        donor = next(Path(recorded()['path']).parent.rglob('textured-donor.glb'))
        family = read(self.ws.handoff/read(self.manifest(design, donor_suffix))['familyProfile']['path'])['family']
        # Each map applies to the previous result, so the maps in --straight must have been measured in this same order:
        # with more than one map, each one's measuring report must show it was measured on the previous one's output.
        kinds = (('straighten', 'straightened'), ('thin', 'thinned'), ('level', 'levelled'))
        present = [kind for kind, _ in kinds if straight and (Path(straight)/f'{kind}-map.npz').exists()]
        for before, after in zip(present, present[1:]):
            reports = [Path(straight)/f'{k}.json' for k in (before, after)]
            missing = [str(r) for r in reports if not r.is_file()]
            if missing: raise SystemExit(f'{straight} holds several maps: their measuring reports must sit beside them ({", ".join(missing)})')
            if read(reports[1])['source']['sha256'] != read(reports[0])['output']['sha256']:
                raise SystemExit(f'{straight}: the {after} map was not measured on the {before} output, so it cannot follow it')
        for kind, name in kinds:
            mapping = Path(straight)/f'{kind}-map.npz' if straight else None
            if mapping and mapping.exists():
                out = self.ws.items/design/f'{donor_suffix}-{name}'
                if out.exists() and not (out/f'{name}.glb').exists():
                    raise SystemExit(f'{out} holds an unfinished {kind} run: move it aside first')
                if not out.exists():
                    self.python('-m', 'tools.itemkit.straightness', kind, donor, out, '--map', mapping, *(('--family', family) if kind == 'straighten' else ()))
                donor = out/f'{name}.glb'
        return {'texturedDonor': str(donor), 'views': self.views(donor, donor.parent/'textured-views', textured=True)}

    def image(self, design, kind):
        """One Codex built-in image generation call from the references' PROMPTS.md."""
        refs = self.ws.setting('references'); codex = self.ws.setting('codex')
        if not refs or not codex: raise SystemExit('Workspace needs references and codex')
        source, target = {'colour': ('current-side-view.png', 'detail-original.png'), 'clay': ('detail-original.png', 'clay-original.png')}[kind]
        folder = refs/design
        if not (folder/source).exists(): raise SystemExit(f'missing {design}/{source}')
        if (folder/target).exists(): raise SystemExit(f'{design}/{target} exists; move it aside first')
        sections = {h.strip().lower(): body for h, body in re.findall(r'^## (.+?)\n(.*?)(?=^## |\Z)', (refs/'PROMPTS.md').read_text(encoding='utf-8'), re.S | re.M)}
        blocks = re.findall(r'```\n(.*?)```', sections[design.lower()], re.S)
        if len(blocks) != 2: raise SystemExit('PROMPTS.md needs one colour and one clay prompt per design')
        prompt = (f'Use your built-in image generation tool exactly once, with the attached image as the input reference image, a square output, '
                  f'and the image prompt below used verbatim.\nThen copy the generated PNG into the current directory as {target}. Do not create, edit '
                  f'or delete any other file, do not post-process the image, and do not make a second image. Reply with the saved path only.\n\n'
                  f'IMAGE PROMPT:\n{blocks[["colour", "clay"].index(kind)]}')
        n = 1
        while (folder/f'run-{kind}-{n}').exists(): n += 1
        run = folder/f'run-{kind}-{n}'; run.mkdir()
        (run/'prompt.txt').write_text(prompt, encoding='utf-8')
        with open(run/'prompt.txt', encoding='utf-8') as stdin, open(run/'codex.log', 'w', encoding='utf-8') as log:
            done = subprocess.run([str(codex), 'exec', '--skip-git-repo-check', '-s', 'workspace-write', '-C', str(folder), '-i', str(folder/source),
                                   '-o', str(run/'last-message.txt'), '-'], stdin=stdin, stdout=log, stderr=subprocess.STDOUT)
        if done.returncode or not (folder/target).exists(): raise SystemExit(f'Codex image failed; see {run/"codex.log"}')
        return {'image': str(folder/target), 'run': str(run)}

    def condition(self, design, did, source='wave1-v2-contract', notes=None, keyed=None):
        """Without --notes: key and measure the pair, then stop for review. With the user's words and the keyed hashes: condition."""
        from tools.itemkit.oblique import condition
        return condition(self.ws.setting('references')/design, self.ws.handoff, did, source, notes=notes,
                         keyed_sha256=keyed.split(',') if keyed else None)

    # -- processing -----------------------------------------------------------------------------------------------
    def stage(self, design, suffix, stage):
        m = self.manifest(design, suffix); run = self.run_dir(design, suffix)
        out, err, _ = self.launch(design, run, stage, ['--manifest', m, '--run', run, '--stage', stage],
                                  ['run', '--manifest', m, '--run', run, '--stage', stage])
        return {'design': design, 'stage': stage, 'stdout': out[-1500:]}

    def review(self, design, suffix, stage, decision, notes):
        m = self.manifest(design, suffix); run = self.run_dir(design, suffix)
        out, _, _ = self.launch(design, run, f'review-{stage}', ['--manifest', m, '--run', run, '--stage', stage],
                                ['review', '--manifest', m, '--run', run, '--stage', stage, '--decision', decision, '--notes', notes])
        return json.loads(out[out.index('{'):]) if '{' in out else out

    def chain(self, design, suffix, stages, notes=None, screen=True):
        """One verified launch of consecutive stages. A chain that unwraps and then bakes stops between the two for the
        donor screen (about 10 s): faces the bake preflight would refuse are reported before Cycles spends minutes on them."""
        stages = list(stages); cut = stages.index('bake') if 'bake' in stages else 0
        if screen and 'unwrap' in stages[:cut]:
            first = self.chain(design, suffix, stages[:cut], notes, screen=False)
            found = self.screen_before_bake(design, suffix)
            if found.get('failedCount'):
                faces = ','.join(map(str, found['failedFaces']))
                return {**first, 'screen': found, 'failed': f"donor screen before the bake: {found['failedCount']} visible faces have no facing donor "
                        f"surface in reach ({faces}). Measure them (patch-measure {design} {suffix} DONOR --faces {faces}), add the reviewed "
                        f"patch (patch-add {design} {suffix} NEW_SUFFIX ...; it adopts this run's stages) and chain NEW_SUFFIX."}
            # The stages before the bake are reused from the launch above; the last of them is approved here on its gates.
            # A failure from the bake on keeps what the first launch measured: its stage timings and the screen.
            try: rest = self.chain(design, suffix, stages, notes, screen=False)
            except (SystemExit, Exception) as error: return {**first, 'screen': found, 'failed': str(error)[-800:]}
            return {**rest, 'seconds': first['seconds']+rest['seconds'], 'screen': found,
                    'stages': first['stages']+[row for row in rest['stages'] if row.get('stage') in stages[cut:]]}
        m = self.manifest(design, suffix); run = self.run_dir(design, suffix); started = time.monotonic()
        notes = notes or CHAIN_NOTES.format(date=time.strftime('%Y-%m-%d'))
        _, err, out = self.launch(design, run, 'chain', ['--manifest', m, '--run', run, '--stages', *stages],
                                  ['chain', '--manifest', m, '--run', run, '--stages', *stages, '--notes', notes])
        rows = [json.loads(line) for line in err.splitlines() if line.startswith('{"stage"')]
        return {'design': design, 'suffix': suffix, 'seconds': round(time.monotonic() - started), 'stages': rows, 'launch': str(out)}

    def screen_before_bake(self, design, suffix):
        """The donor screen in its own process (it needs the mesh libraries). An early warning only: a screen that cannot
        run, for want of a donor or a single attempt to read, is reported and never stops the chain."""
        try:
            donor = self.ws.handoff/read(self.manifest(design, suffix))['inputs']['texturedDonor']['path']
            done = self.python('-m', 'tools.itemkit.drive', 'screen', design, suffix, donor, check=False)
            if done.returncode: return {'skipped': (done.stderr or done.stdout or '')[-300:]}
            return json.loads(done.stdout[done.stdout.index('{'):])
        except (KeyError, OSError, ValueError) as error: return {'skipped': str(error)[-300:]}

    def adopt(self, design, suffix, source_suffix):
        """Name SOURCE's approved stages before the bake in SUFFIX's run when the manifests differ only in the
        miss-correction policy, so a patched manifest starts again at its bake."""
        done = self.python('tools/itemkit/run_itemkit.py', 'adopt', '--bindings', self.ws.bindings('processing'), '--manifest',
                           self.manifest(design, suffix), '--run', self.run_dir(design, suffix), '--source', self.run_dir(design, source_suffix))
        return json.loads(done.stdout[done.stdout.index('{'):])

    def batch(self, items, stages, jobs=2):
        """Chains for several designs at once (at most MAX_JOBS); each item's log stays in its own run folder."""
        if not 1 <= jobs <= MAX_JOBS: raise SystemExit(f'--jobs is 1..{MAX_JOBS}')
        pairs = [item.split(':') for item in items]
        bad = [item for item, pair in zip(items, pairs) if len(pair) != 2 or not all(pair)]
        if bad: raise SystemExit(f'batch items are ID:SUFFIX, not {bad}')
        def one(pair):
            design, suffix = pair
            try: return self.chain(design, suffix, stages)
            except (SystemExit, Exception) as error: return {'design': design, 'suffix': suffix, 'failed': str(error)[-800:]}
        started = time.monotonic()
        with ThreadPoolExecutor(max_workers=jobs) as pool: results = list(pool.map(one, pairs))
        return {'jobs': jobs, 'seconds': round(time.monotonic() - started), 'items': results}

    def fit(self, design, src, dst, working, donor, overrides=None, *, measure_only=False, donor_review=None, authority=None):
        """Measure the fit; when the grip departs, learn the fit worker's digest by its measure-only pass and bind it."""
        from tools.headkit.gltf import mesh
        from tools.itemkit import fit_manifest
        overrides = read(overrides) if isinstance(overrides, (str, Path)) else dict(overrides or {})
        m = read(self.manifest(design, src)); family = read(self.ws.handoff/m['familyProfile']['path'])
        data = fit_manifest.measure(m, family, mesh(working), overrides)
        summary = {k: data[k] for k in ('method', 'landmarks', 'ends', 'scale', 'nativeLength', 'stockLength', 'joinY', 'sizingAuthority',
                                        'departurePending', 'bladeAtLowEnd', 'headAtLowEnd') if k in data}
        summary['probeThickness'] = [round(p['measuredThickness'], 4) for p in data['thicknessProbes']]
        if measure_only: return summary
        words = authority or overrides.get('uniformAuthority')
        if data['departurePending'] and not overrides.get('departureDigest'):
            measurement = self._measured_candidate(design, dst+'-measure', working, donor, overrides)
            if measurement is None:
                candidate, _ = fit_manifest.write(self.ws.handoff, design, src, dst+'-measure', working, donor, overrides,
                                                  notes_authority=authority, measured=data)     # same shell and overrides
                self._approve_donor(candidate, donor_review)
                measurement = self.preview(design, dst+'-measure')
            overrides['departureDigest'] = measurement['measurementDigest']; summary['measure'] = measurement
        if overrides.get('departureDigest') and not words:
            # The grip departure is an approval: it is bound only with the user's own words (--authority).
            summary['departureNeedsAuthority'] = True; return summary
        out, data = fit_manifest.write(self.ws.handoff, design, src, dst, working, donor, overrides, notes_authority=authority)
        self._approve_donor(out, donor_review)
        summary.update(manifest=str(out), departureDigest=overrides.get('departureDigest'))
        return summary

    def opening_probes(self, design, suffix, new=None):
        """The fitted shell's through-holes against the manifest's reviewed openings; with `new`, a manifest with the
        matched probes in processing.openingProbes (tools.itemkit.opening_probes)."""
        from tools.itemkit import opening_probes as op
        if new and self.manifest(design, new).exists(): raise SystemExit(f'{self.manifest(design, new).name} exists: choose a new suffix')
        m = read(self.manifest(design, suffix))
        if 'path' not in (m.get('familyProfile') or {}): raise SystemExit(f'{design}.{suffix} pins no family contract: probe a fit manifest')
        family = read(self.ws.handoff/m['familyProfile']['path'])
        data = op.measure(m, family, self.ws.handoff)
        result = {'nativeLength': data['nativeLength'], 'references': data['references'],
                  'holes': [{k: hole[k] for k in ('axis', 'area', 'clearance', 'fraction', 'span', 'hits')} for hole in data['holes']]}
        if new:
            probes = op.match(data['references'], data['holes'])
            m.setdefault('processing', {})['openingProbes'] = probes
            result.update(manifest=str(write_new(self.manifest(design, new), m)), probes=len(probes))
        return result

    def _approve_donor(self, path, words):
        """Bind the user's review of the exact textured donor and working shell, when they gave one."""
        if not words: return
        m = read(path)
        for role in ('texturedDonor', 'workingMesh'):
            m['approval'][role] = {'decision': 'approved', 'sha256': m['inputs'][role]['sha256'], 'notes': words}
        Path(path).write_text(json.dumps(m, indent=2), encoding='utf-8')

    def _measured_candidate(self, design, suffix, working, donor, overrides):
        """The worker measurement of an existing `<DST>-measure` candidate made from these same inputs, else None.

        A fit that stopped for the user's departure authority is re-run with --authority; it reuses the candidate
        (and its newest measurement) instead of failing on the existing manifest."""
        if not self.manifest(design, suffix).exists(): return None
        record = read(self.ws.handoff/'generated'/design/suffix/'fit-data.json')
        if (record['working'], record['donor'], record['overrides']) != (sha(working), sha(donor), json.loads(json.dumps(overrides))):
            raise SystemExit(f'{design}.{suffix} was measured from other inputs: choose a new DST')
        done = sorted(self.run_dir(design, suffix).glob('measure-*/worker/measurement.json'), key=lambda p: int(p.parts[-3].split('-')[1]))
        return self._measurement(done[-1]) if done else self.preview(design, suffix)

    def _measurement(self, path):
        result = read(path)
        return {'measurementDigest': result['measurementDigest'], 'departure': result['departure'], 'nativeLength': round(result['nativeLength'], 4),
                'gripLength': round(result['gripLength'], 4), 'preview': {k: v['path'] for k, v in result['preview'].items()}}

    def preview(self, design, suffix):
        """The fit worker's measure-only pass on a manifest: grip digest, native length and two preview images."""
        m = self.manifest(design, suffix); run = self.run_dir(design, suffix); n = 1
        while (run/f'measure-{n}').exists(): n += 1
        self.launch(design, run, 'measure-fit', ['--manifest', m, '--run', run, '--stage', 'fit'],
                    ['measure-fit', '--manifest', m, '--run', run, '--output', run/f'measure-{n}'])
        return self._measurement(run/f'measure-{n}/worker/measurement.json')

    # -- fixtures -------------------------------------------------------------------------------------------------
    def fixture_inputs(self, design, suffix, name):
        """The fixture's own inputs (template module, both Human reviewers, nwscript, comparisons) and the fixture HAK pins
        as a fixture-inputs document beside the manifests. The processing bindings are never modified."""
        fx = self.ws.data.get('fixture', {}); erf = self.ws.setting('erf')
        if not erf: raise SystemExit('Workspace needs erf')
        doc_path = self.ws.handoff/f'{design}.{name}.fixture-inputs.json'
        if doc_path.exists(): raise SystemExit(f'{doc_path.name} exists: choose a new name (fixture inputs are immutable)')
        # The review HAKs are built once and shared (the bindings pin them); everything a document pins of its own lives in
        # its own folder, so a later document never rewrites bytes an earlier one pinned.
        shared = self.ws.handoff/'fixture-v3'; shared.mkdir(exist_ok=True)
        # No document pins this folder yet (doc_path does not exist), so a failed earlier attempt's files may be replaced.
        own = f'fixture-inputs/{design}.{name}'; folder = self.ws.handoff/own; folder.mkdir(parents=True, exist_ok=True)
        tests = self.ws.path(fx.get('testModules', REPO/'test-modules/weapon-waves')); packs = self.ws.path(fx.get('packs', REPO/'output'))
        haks = {}
        for hak in ('sw_reviewenv', 'sw_f7motion'):
            target = shared/f'{hak}.hak'
            if not target.exists():
                # Built beside the target and moved into place: an interrupted build never leaves a HAK later documents pin.
                partial = target.with_suffix('.partial.hak'); partial.unlink(missing_ok=True)
                subprocess.run([str(erf), '-c', '-e', 'HAK', '-f', str(partial), str(tests/'haks'/hak)], check=True); partial.replace(target)
            haks[hak] = {'path': str(target), 'sha256': sha(target)}
        for hak in ('srn_weapon', 'srn_body_tex', 'srn_body', 'srn_2da'): haks[hak] = {'path': str(packs/f'{hak}.hak'), 'sha256': sha(packs/f'{hak}.hak')}
        profile = self.ws.handoff/read(self.manifest(design, suffix))['familyProfile']['path']; contract = profile.parent
        stack = read(contract/read(profile)['native']['stack']['path']); (layer,) = [l for l in stack['layers'] if l.get('name') == 'private-floor-template']
        with tempfile.TemporaryDirectory(prefix='fixture-template-') as tmp:
            for row in layer['resources']: shutil.copyfile(contract/row['file']['path'], Path(tmp)/row['resource'])
            template = folder/'fixture-template.mod'; template.unlink(missing_ok=True)
            subprocess.run([str(erf), '-c', '-e', 'MOD', '-f', str(template), tmp], check=True)
        copies = [(tests/'module/sr_it_male.utc', 'sr_it_male.utc'), (tests/'module/sr_it_female.utc', 'sr_it_female.utc'),
                  (contract/'stock/nwscript.nss', 'nwscript.nss')]
        comparisons = fx.get('comparisons', ['../../srn_weapon/sr_cfs.uti', '../../srn_weapon/sr_cougar.uti'])
        # Indexed names: two comparisons may share a file name (the fixture takes each one's resref from its own tag).
        copies += [(self.ws.path(c), f'comparison{i}-{Path(c).name}') for i, c in enumerate(comparisons)]
        for source, target in copies: shutil.copyfile(source, folder/target)
        rel = lambda n: {'path': f'{own}/{n}', 'sha256': sha(folder/n)}
        inputs = {'fixtureTemplate': rel('fixture-template.mod'), 'maleCreature': rel('sr_it_male.utc'), 'femaleCreature': rel('sr_it_female.utc'),
                  'nwscript': rel('nwscript.nss')}
        for i, c in enumerate(comparisons): inputs['comparisonBlueprint'+(str(i) if i else '')] = rel(f'comparison{i}-{Path(c).name}')
        # The HAK pins travel in the document, not the bindings: every processing receipt pins the bindings file, so
        # editing it would make the native chain a rebuild starts from stale.
        doc = write_new(doc_path, {'kind': 'fixture-inputs', 'inputs': inputs, 'fixtureHaks': haks})
        return {'fixtureInputs': str(doc), 'haks': {k: v['sha256'][:10] for k, v in haks.items()}}

    def refixture(self, design, suffix, name, capture=False):
        """A new fixture from the run's reviewed native package, then (optionally) the unattended in-game capture."""
        m = self.manifest(design, suffix); run = self.run_dir(design, suffix); doc = self.ws.handoff/f'{design}.{name}.fixture-inputs.json'
        if not doc.exists(): self.fixture_inputs(design, suffix, name)
        n = 1
        while (run/f'refixture-{n}').exists(): n += 1
        self.launch(design, run, 'refixture', ['--manifest', m, '--run', run, '--stage', 'fixture', '--extra', doc],
                    ['refixture', '--manifest', m, '--run', run, '--fixture-inputs', doc, '--output', run/f'refixture-{n}'])
        result = {'fixture': str(run/f'refixture-{n}/fixture')}
        if capture:
            k = 1
            while (run/f'refixture-{n}/captures-{k}').exists(): k += 1
            result['capture'] = self.capture(run/f'refixture-{n}/fixture', run/f'refixture-{n}/captures-{k}')
        return result

    def capture(self, fixture, output):
        nwn = self.ws.setting('nwnRoot')
        if not nwn: raise SystemExit('Workspace needs nwnRoot')
        done = self.python('-m', 'tools.itemkit.client_capture', fixture, output, '--nwn-root', nwn, check=False)
        if done.returncode: raise SystemExit(f'Capture failed:\n{(done.stdout or "")[-800:]}{(done.stderr or "")[-800:]}')
        result = json.loads(done.stdout[done.stdout.index('{'):])      # the capture run already made the contact sheets
        return {'result': result, 'sheets': result['sheets']}

    # -- families and helpers -------------------------------------------------------------------------------------
    def contract(self, family, design, wave, visible=None, base=None, replace_stock=False):
        from tools.itemkit.family_contract import BASE, build
        return build(self.ws, family, design, wave, visible=visible, base=base or BASE, replace_stock=replace_stock)

    def retire_contracts(self, folder, reason, today=None, contracts=None):
        """Retire an abandoned or test contract folder (under the handoff), or only its named `contracts`, so their slots are
        free (family_contract.retire).

        Refused while a design's current work (its newest manifest) still builds past its contract manifest on one of
        the folder's contracts: freeing a slot an unpublished design still holds would let the next contract take it.
        A design re-contracted in another folder, whose newest manifest is on that contract, has moved on (manifests are
        immutable, so its old ones stay) and does not hold the retirement up."""
        import datetime
        from tools.itemkit.family_contract import retire
        target = (self.ws.handoff/folder).resolve(); own = f'.{target.name}-contract.asset.json'; pins = {}
        if target.parent != (self.ws.handoff/'contracts').resolve():      # sibling_models scans only contracts/<wave>/
            raise SystemExit(f'{folder} is not a contract folder (contracts/<wave> under the handoff)')
        for path in self.ws.handoff.glob('*.asset.json'):
            try: profile = read(path).get('familyProfile', {}).get('path')
            except (OSError, ValueError, AttributeError): continue
            if profile: pins.setdefault(path.name.split('.')[0], []).append((path.stat().st_mtime, path.name, (self.ws.handoff/profile).resolve()))
        def moved_on(design, rows):
            newest = max(rows)[2].parent
            return newest != target and (self.ws.handoff/f'{design}.{newest.name}-contract.asset.json').exists()
        chosen = None if contracts is None else {(target/name).resolve() for name in contracts}
        live = sorted(name for design, rows in pins.items() if not moved_on(design, rows)
                      for _, name, profile in rows if profile.parent == target and not name.endswith(own)
                      and (chosen is None or profile in chosen))
        if live: raise SystemExit(f'{folder} still holds contracts that {len(live)} current manifest(s) build on, e.g. {live[0]}: not retired')
        return retire(target, reason, today or datetime.date.today().isoformat(), contracts)

    def views(self, glb, output, textured=False):
        """Eight orthographic Blender views and a contact sheet (clay, or the textured donor's colour)."""
        # Absolute paths: Blender resolves a relative render path against its own drive root, not this folder.
        glb = Path(glb).resolve(); output = Path(output).resolve()
        # Blender's own Python: a workspace PYTHONPATH would load the bank's numpy into it and break the glTF importer.
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONHOME')}
        done = subprocess.run([str(self.ws.blender), '-b', '--factory-startup', '--python-exit-code', '1', '-P',
                               str(REPO/'tools/itemkit/preview_views.py'), '--', str(glb), str(output), 'textured' if textured else 'clay'],
                              capture_output=True, text=True, env=env)
        if done.returncode: raise SystemExit('View render failed:\n'+(done.stdout + done.stderr)[-1500:])
        from tools.itemkit.preview_views import sheet
        bounds = next((line for line in done.stdout.splitlines() if line.startswith('bounds')), '')
        return {'sheet': str(sheet(output)), 'bounds': bounds}

    def decimate(self, source, target, faces=None):
        from tools.headkit.gltf import mesh, write_mesh
        from tools.itemkit.autofit import WORKING_SHELL_TRIANGLES, thin_shell
        import pymeshlab, igl, numpy as np
        if Path(target).exists(): raise SystemExit(f'{target} exists: choose a new output (a working shell may be pinned)')
        faces = faces or WORKING_SHELL_TRIANGLES
        m = mesh(source); v, f, report = thin_shell(m['positions'], m['faces'], pymeshlab, faces,
                                                    distances=lambda points, vv, ff: np.sqrt(igl.point_mesh_squared_distance(points, vv, ff)[0]))
        write_mesh(target, v, f); return {**report, 'output': str(target), 'sha256': sha(target)}

    def publish(self, items, statements, review, today=None, dry_run=False):
        """Publish client-reviewed packages into srn_weapon and the comparison module (tools.itemkit.publish)."""
        from tools.itemkit import publish
        nwn = self.ws.setting('nwnRoot')
        if not (nwn or dry_run): raise SystemExit('Workspace needs nwnRoot')
        runs = []
        for entry in items:
            design, _, suffix = entry.partition(':')
            if not suffix: raise SystemExit(f'{entry}: expected ID:SUFFIX')
            runs.append((design, self.run_dir(design, suffix)))
        return publish.publish(REPO, runs, statements, review, nwn, today=today, dry_run=dry_run)

    # -- bake misses and shell recovery (tools.itemkit.miss_patch, tools.itemkit.shell_repair) ---------------------
    def screen(self, design, suffix, donor, distance=None, alignment=None, arrays=None, fit=None):
        """The bake preflight's donor test on the run's reduced target, before unwrap finishes or Cycles runs, with the
        manifest's miss-correction bounds and reviewed patch unless --distance/--alignment override them."""
        from tools.itemkit import miss_patch
        manifest = self.manifest(design, suffix)
        policy = read(manifest)['processing'].get('missCorrection', {}) if manifest.exists() else {}
        distance = distance if distance is not None else policy.get('maximumDistance', .003)
        alignment = alignment if alignment is not None else policy.get('minimumNormalAlignment', .5)
        run = self.run_dir(design, suffix); target = miss_patch.run_target(run, arrays); dv, df = miss_patch.fitted_donor(run, donor, fit)
        result = miss_patch.screen(target['corners'], target['hiddenCaps'], dv, df, distance=distance, alignment=alignment,
                                   patch=policy.get('unorientedSourcePatch'))
        return {**result, 'failedCount': len(result['failedFaces']), 'target': target['source'], 'donor': str(donor), 'donorSha256': sha(donor)}

    def patch_measure(self, design, suffix, donor, report=None, arrays=None, fit=None, faces=None):
        from tools.itemkit import miss_patch
        return miss_patch.measure_run(self.run_dir(design, suffix), donor, report, arrays, fit, faces)

    def patch_add(self, design, suffix, new_suffix, faces, distance, notes, user_approval=None, arrays=None, replace=False):
        """A new manifest with a reviewed colour patch for exactly these faces of the run's target (see miss_patch)."""
        from tools.itemkit import miss_patch
        target = miss_patch.run_target(self.run_dir(design, suffix), arrays)
        manifest = miss_patch.add_patch(read(self.manifest(design, suffix)), target['corners'], faces, distance, notes, user_approval,
                                        replace=replace)
        path = write_new(self.manifest(design, new_suffix), manifest)
        patch = manifest['processing']['missCorrection']['unorientedSourcePatch']
        try: adopted = self.adopt(design, new_suffix, suffix)['adopted']
        except (SystemExit, ValueError, OSError) as error: adopted = f'none: {str(error)[-200:]}'
        return {'manifest': str(path), 'sha256': sha(path), 'target': target['source'], 'patch': patch, 'adopted': adopted,
                'maximumUnorientedDistance': manifest['processing']['missCorrection'].get('maximumUnorientedDistance')}

    def plug_donor(self, design, suffix, output, faces, mode='shell', radius=.012, arrays=None, fit=None):
        """A plugged copy of the run's textured donor for the faces its bake could not reach (see donor_plug); the copy
        is a new donor for the user's review, bound by a new manifest."""
        from tools.itemkit import donor_plug
        return donor_plug.plug_run(self.run_dir(design, suffix), self.manifest(design, suffix), faces, output,
                                   mode=mode, radius=radius, arrays=arrays, fit=fit)

    def shell(self, operation, source, target, *arguments, **settings):
        """One shell_repair operation from a GLB to a new GLB; a failed check writes nothing."""
        from tools.headkit.gltf import mesh, write_mesh
        from tools.itemkit import shell_repair
        if Path(target).exists(): raise SystemExit(f'{target} exists: choose a new output (a working shell may be pinned)')
        m = mesh(source)
        try: v, f, report = getattr(shell_repair, operation)(m['positions'], m['faces'], *arguments, **settings)
        except ValueError as error: raise SystemExit(f'{operation}: {error}')
        write_mesh(target, v, f)
        return {**report, 'source': str(source), 'sourceSha256': sha(source), 'output': str(target), 'sha256': sha(target)}


def voxel_value(text):
    """shell-from-donor's --voxel: metres, or auto (None)."""
    return None if text == 'auto' else float(text)


def shell_settings(a):
    """shell-from-donor's dilate, erode and sigma: --flush's values, the defaults (1, 0, 0.8), or the ones given."""
    from tools.itemkit.shell_repair import FLUSH
    base = dict(FLUSH) if a.flush else {'dilate': 1, 'erode': 0, 'sigma': .8}
    return {k: base[k] if getattr(a, k) is None else getattr(a, k) for k in base}


def stage_list(text):
    stages = [s for s in text.split(',') if s]
    unknown = [s for s in stages if s not in PROCESSING]
    if not stages or unknown: raise argparse.ArgumentTypeError(f'stages are a comma-separated subset of {",".join(PROCESSING)}')
    return stages


def parser():
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    p.add_argument('--workspace'); c = p.add_subparsers(dest='command', required=True)
    s = c.add_parser('comfy'); s.add_argument('action', choices=['start', 'stop', 'status'])
    s = c.add_parser('image'); s.add_argument('design'); s.add_argument('kind', choices=['colour', 'clay'])
    s = c.add_parser('condition'); s.add_argument('design'); s.add_argument('id'); s.add_argument('--source', default='wave1-v2-contract')
    s.add_argument('--notes', help="the user's review of the keyed pair"); s.add_argument('--keyed', help='DETAIL_SHA,CLAY_SHA from the first call')
    s = c.add_parser('gen'); s.add_argument('id'); s.add_argument('stage', choices=['calibrate', 'geometry', 'appearance', 'export'])
    s.add_argument('--manifest', required=True, help='manifest suffix'); s.add_argument('--attempt', default='a1')
    s = c.add_parser('colour-geometry'); [s.add_argument(k) for k in ('id', 'src', 'dst')]; s.add_argument('--notes', required=True)
    s = c.add_parser('calibrated'); s.add_argument('id'); s.add_argument('fov', type=float); s.add_argument('--source', default='wave1-v2-contract')
    s = c.add_parser('approve-geometry'); [s.add_argument(k) for k in ('id', 'attempt', 'src', 'dst')]; s.add_argument('--notes', required=True)
    s = c.add_parser('textured'); [s.add_argument(k) for k in ('id', 'attempt', 'src')]; s.add_argument('--notes', required=True); s.add_argument('--straight')
    # Two numbers, not "LO,HI": argparse takes "-0.22,1.13" for an option, while a lone "-0.22" reads as a number.
    s.add_argument('--field-range', nargs=2, type=float, metavar=('LO', 'HI'),
                   help="the colour field's reviewed range when it overshoots the decoder (the refusal suggests one)")
    s.add_argument('--appearance-seed', type=int, default=0, help='colour the approved clay again with the texture seed moved by N')
    s = c.add_parser('fit'); [s.add_argument(k) for k in ('id', 'src', 'dst', 'working', 'donor')]
    s.add_argument('--overrides'); s.add_argument('--measure-only', action='store_true'); s.add_argument('--donor-review'); s.add_argument('--authority')
    s = c.add_parser('opening-probes'); s.add_argument('id'); s.add_argument('suffix'); s.add_argument('--write', help='new manifest suffix')
    s = c.add_parser('preview'); s.add_argument('id'); s.add_argument('suffix')
    s = c.add_parser('stage'); s.add_argument('id'); s.add_argument('suffix'); s.add_argument('stage')
    s = c.add_parser('review'); [s.add_argument(k) for k in ('id', 'suffix', 'stage')]; s.add_argument('decision', choices=['approved', 'rejected']); s.add_argument('notes')
    s = c.add_parser('chain'); s.add_argument('id'); s.add_argument('suffix'); s.add_argument('stages', nargs='+', choices=PROCESSING)
    s = c.add_parser('batch'); s.add_argument('items', nargs='+', help='ID:SUFFIX')
    s.add_argument('--stages', type=stage_list, required=True, help='comma-separated, e.g. fit,reduce,unwrap')
    s.add_argument('--jobs', type=int, default=2)
    s = c.add_parser('adopt', help="reuse SOURCE's approved stages before the bake in SUFFIX's run (patch-add does this itself)")
    [s.add_argument(k) for k in ('id', 'suffix', 'source')]
    s = c.add_parser('fixture-inputs'); s.add_argument('id'); s.add_argument('suffix', help='a manifest of the design (its family contract)'); s.add_argument('name')
    s = c.add_parser('refixture'); [s.add_argument(k) for k in ('id', 'suffix', 'name')]; s.add_argument('--capture', action='store_true')
    s = c.add_parser('capture'); s.add_argument('fixture'); s.add_argument('output')
    s = c.add_parser('contract'); s.add_argument('family'); s.add_argument('id'); s.add_argument('--wave', required=True); s.add_argument('--visible', type=int)
    s.add_argument('--base', help='the measured contract folder to start from, e.g. contracts/wave1-v2 (its reviewed hand contacts carry over)')
    s.add_argument('--replace-stock', action='store_true',
                   help='when slots 1..25 are all taken, take a base-game appearance slot (highest first) and record the stock names it overrides')
    s = c.add_parser('retire-contracts'); s.add_argument('folder', help='under the handoff, e.g. contracts/melee-wave2-v1')
    s.add_argument('--reason', required=True)
    s.add_argument('--contract', action='append', help='retire only this family file of the folder (repeat for several)')
    s = c.add_parser('views'); s.add_argument('glb'); s.add_argument('output'); s.add_argument('--textured', action='store_true')
    s = c.add_parser('decimate'); s.add_argument('source'); s.add_argument('target'); s.add_argument('--faces', type=int, help='default: the 40,000-triangle working shell')
    s = c.add_parser('publish'); s.add_argument('items', nargs='+', help='ID:SUFFIX of each client-reviewed run')
    s.add_argument('--statement', action='append', default=[], help="the user's approval, verbatim (repeat for several)")
    s.add_argument('--review', required=True); s.add_argument('--date'); s.add_argument('--dry-run', action='store_true')
    s = c.add_parser('screen'); [s.add_argument(k) for k in ('id', 'suffix', 'donor')]
    s.add_argument('--distance', type=float, help="default: the manifest's maximumDistance (0.003)")
    s.add_argument('--alignment', type=float, help="default: the manifest's minimumNormalAlignment (0.5)")
    s.add_argument('--arrays', help='unwrap arrays when the run has several attempts'); s.add_argument('--fit', help='fit result.json, likewise')
    face_list = lambda t: [int(x) for x in t.split(',') if x]
    s = c.add_parser('patch-measure'); [s.add_argument(k) for k in ('id', 'suffix', 'donor')]
    s.add_argument('report', nargs='?', help='a bake preflight.json or donor-miss-diagnostic.json')
    s.add_argument('--faces', type=face_list, help='instead of a report, e.g. the failedFaces of screen')
    s.add_argument('--arrays'); s.add_argument('--fit')
    s = c.add_parser('patch-add'); [s.add_argument(k) for k in ('id', 'suffix', 'new_suffix')]; s.add_argument('--arrays')
    s.add_argument('--replace', action='store_true', help="replace the manifest's existing reviewed patch")
    s.add_argument('--faces', required=True, type=face_list)
    s.add_argument('--distance', type=float, required=True, help='metres, from patch-measure'); s.add_argument('--notes', required=True)
    s.add_argument('--user-approval', help="the user's own words approving the extended 3.25 mm / 0.05%% scope")
    s = c.add_parser('plug-donor'); [s.add_argument(k) for k in ('id', 'suffix', 'output')]
    s.add_argument('--faces', required=True, type=face_list, help="the bake's failed faces (preflight or screen)")
    s.add_argument('--mode', choices=('shell', 'target'), default='shell'); s.add_argument('--radius', type=float, default=.012)
    s.add_argument('--arrays'); s.add_argument('--fit')
    s = c.add_parser('shell-from-donor'); s.add_argument('source'); s.add_argument('target')
    s.add_argument('--voxel', type=voxel_value, default=.001,
                   help="metres, or auto: the finest voxel whose grid fits the limit (guns overrun 0.001)")
    s.add_argument('--flush', action='store_true', help='--dilate 0 --erode 0 --sigma 0.5: the flush shell for detailed guns')
    s.add_argument('--faces', type=int, default=200000)
    s.add_argument('--dilate', type=int); s.add_argument('--erode', type=int); s.add_argument('--sigma', type=float)
    s.add_argument('--taubin', type=int, default=5)
    s = c.add_parser('drop-specks'); s.add_argument('source'); s.add_argument('target'); s.add_argument('--fraction', type=float, default=1e-6)
    s = c.add_parser('repair-shell'); s.add_argument('source'); s.add_argument('target'); s.add_argument('--rings', type=int, default=2)
    s = c.add_parser('remesh-shell'); s.add_argument('source'); s.add_argument('target'); s.add_argument('edge', type=float)
    s.add_argument('--taubin', type=int, default=0)
    return p


def main(argv=None):
    a = parser().parse_args(argv); d = Driver(Workspace.load(a.workspace))
    commands = {
        'comfy': lambda: d.comfy(a.action), 'image': lambda: d.image(a.design, a.kind), 'condition': lambda: d.condition(a.design, a.id, a.source, a.notes, a.keyed),
        'gen': lambda: d.gen(a.id, a.stage, a.manifest, a.attempt), 'calibrated': lambda: d.calibrated(a.id, a.fov, a.source),
        'colour-geometry': lambda: d.colour_geometry(a.id, a.src, a.dst, a.notes),
        'approve-geometry': lambda: d.approve_geometry(a.id, a.attempt, a.src, a.dst, a.notes),
        'textured': lambda: d.textured(a.id, a.attempt, a.src, a.notes, a.straight, a.field_range, a.appearance_seed),
        'fit': lambda: d.fit(a.id, a.src, a.dst, a.working, a.donor, a.overrides, measure_only=a.measure_only, donor_review=a.donor_review, authority=a.authority),
        'opening-probes': lambda: d.opening_probes(a.id, a.suffix, a.write),
        'preview': lambda: d.preview(a.id, a.suffix), 'stage': lambda: d.stage(a.id, a.suffix, a.stage),
        'review': lambda: d.review(a.id, a.suffix, a.stage, a.decision, a.notes), 'chain': lambda: d.chain(a.id, a.suffix, a.stages),
        'batch': lambda: d.batch(a.items, a.stages, a.jobs), 'adopt': lambda: d.adopt(a.id, a.suffix, a.source), 'fixture-inputs': lambda: d.fixture_inputs(a.id, a.suffix, a.name),
        'refixture': lambda: d.refixture(a.id, a.suffix, a.name, a.capture), 'capture': lambda: d.capture(a.fixture, a.output),
        'contract': lambda: d.contract(a.family, a.id, a.wave, a.visible, a.base, a.replace_stock), 'views': lambda: d.views(a.glb, a.output, a.textured),
        'retire-contracts': lambda: d.retire_contracts(a.folder, a.reason, contracts=a.contract),
        'decimate': lambda: d.decimate(a.source, a.target, a.faces),
        'publish': lambda: d.publish(a.items, a.statement, a.review, a.date, a.dry_run),
        'screen': lambda: d.screen(a.id, a.suffix, a.donor, a.distance, a.alignment, a.arrays, a.fit),
        'patch-measure': lambda: d.patch_measure(a.id, a.suffix, a.donor, a.report, a.arrays, a.fit, a.faces),
        'patch-add': lambda: d.patch_add(a.id, a.suffix, a.new_suffix, a.faces, a.distance, a.notes, a.user_approval, a.arrays, a.replace),
        'plug-donor': lambda: d.plug_donor(a.id, a.suffix, a.output, a.faces, a.mode, a.radius, a.arrays, a.fit),
        'shell-from-donor': lambda: d.shell('shell_from_donor', a.source, a.target, voxel=a.voxel, faces_target=a.faces,
                                            taubin=a.taubin, **shell_settings(a)),
        'drop-specks': lambda: d.shell('drop_specks', a.source, a.target, fraction=a.fraction),
        'repair-shell': lambda: d.shell('repair_nonmanifold', a.source, a.target, rings=a.rings),
        'remesh-shell': lambda: d.shell('remesh', a.source, a.target, a.edge, taubin=a.taubin),
    }
    try: result = commands[a.command]()
    except ValueError as error:                       # a refused publication, screen or patch is a message, not a traceback
        if a.command not in ('publish', 'screen', 'patch-measure', 'patch-add', 'plug-donor', 'opening-probes', 'retire-contracts'): raise
        raise SystemExit(f'{a.command}: {error}')
    print(json.dumps(result, indent=1, default=str))
    # A chain that stopped at its donor screen or failed after it reports that in its result: the exit code says so too.
    return 1 if a.command == 'chain' and isinstance(result, dict) and result.get('failed') else 0


if __name__ == '__main__':
    sys.exit(main())
