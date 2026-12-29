"""The reference must cover every job, reject partial or stale output and use the new drapes."""
import hashlib
from pathlib import Path
import tempfile
import json
import unittest
from argparse import Namespace
from unittest.mock import patch

from tools.tailorkit import coat_baseline as baseline


class CoatBaselineTest(unittest.TestCase):
    def test_reference_matrix(self):
        for version, path in baseline.LOCKS.items():
            with self.subTest(version):
                self.matrix(baseline.read(path))

    def test_the_current_reference_is_of_the_designs_as_they_are_and_v1_is_kept(self):
        from tools.tailorkit import design
        current = baseline.read(baseline.LOCKS['v2'])
        self.assertEqual(current['designs'], {name: design.digest(design.load(name)) for name in baseline.OUTFITS.values()})
        self.assertEqual(set(current['builds']), set(baseline.JOBS))
        self.assertEqual(baseline.LOCK, baseline.LOCKS['v1'])  # what `coat_production` pins by hash
        self.assertNotEqual(baseline.read(baseline.LOCK)['resources'], current['resources'])

    def matrix(self, lock):
        self.assertEqual(lock['blender']['version'], '5.2.1 LTS')
        self.assertEqual(set(lock['resources']), {'pmh0', 'pfh0', 'pmg0'})
        self.assertEqual(len(lock['inputs']), 8)
        self.assertIn(baseline.DONOR, lock['inputs'])
        for body, jobs in lock['resources'].items():
            self.assertEqual({job: len(files) for job, files in jobs.items()},
                             {'vendor': 95, 'office': 68, 'coat4020': 5, 'coat4021': 5, 'coat5010': 5})
            for job, files in jobs.items():
                shared = {name for name in files if not name.startswith(body + '_')}
                self.assertEqual(shared, {'srn_logo.mtr', 'srn_logos.tga', 'srn_vslogo.shd'} if job == 'office' else set())
                for digest in files.values():
                    self.assertRegex(digest, r'^[0-9a-f]{64}$')
                if job in baseline.OVER:
                    self.assertEqual(set(files), {body + '_robe' + job[4:] + ext
                                                  for ext in ('.mdl', '.plt', '.mtr', 'n.tga', 'r.tga')})

    def test_exact_bytes_names_donor_and_gates(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            resources = folder / 'resources'
            resources.mkdir()
            model = resources / 'coat.mdl'
            model.write_bytes(b'good')
            lock = {'inputs': {baseline.DONOR: 'abc'},
                    'resources': {'pmh0': {'coat4020': {model.name: hashlib.sha256(b'good').hexdigest()}}}}

            def verify(donor='abc', passed=True):
                (folder / 'bake.json').write_text(json.dumps({'body': 'pmh0', 'gates': {'passed': passed, 'failures': []}}))
                (folder / 'robe.json').write_text(json.dumps({'donor': {'sha256': donor}, 'number': 4020}))
                return baseline.verify(folder, 'pmh0', 'coat4020', lock)

            self.assertEqual(verify(), 1)
            with self.assertRaisesRegex(ValueError, 'donor'):
                verify(donor='xyz')
            with self.assertRaisesRegex(ValueError, 'gates'):
                verify(passed=False)
            model.write_bytes(b'bad!')
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                verify()
            model.rename(resources / 'stray.mdl')
            with self.assertRaisesRegex(ValueError, 'unexpected.*\nmissing'):
                verify()

    def test_outfit_and_coat_commands(self):
        args = Namespace(root=Path('out'), blender=Path('pinned'), nwn_root='game', inputs=Path('inputs'),
                         xatlas='atlas', reuse_outfits=None)
        for job in baseline.JOBS:
            cmd = baseline.command(args, args.root / 'pmh0' / job, 'pmh0', job)
            if job in ('vendor', 'office'):
                self.assertEqual(cmd[cmd.index('--blender') + 1], str(args.blender.resolve()))
                self.assertEqual(cmd[cmd.index('--design') + 1], 'office' if job == 'office' else 'street-vendor')
            else:
                outfit = 'office' if job == 'coat5010' else 'vendor'
                self.assertEqual(Path(cmd[cmd.index('--over') + 1]), args.root / 'pmh0' / outfit / 'resources')
                self.assertEqual('--open' in cmd, job in ('coat4021', 'coat5010'))
                self.assertEqual('blazer' in cmd, job == 'coat5010')
                self.assertEqual(cmd[cmd.index('--number') + 1], job[4:])

    def test_wrong_blender_stops_before_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / 'blender.exe'
            exe.write_bytes(b'different')
            with self.assertRaisesRegex(ValueError, 'blender.exe'):
                baseline.check_inputs(Namespace(blender=exe), ('pmh0',), baseline.read(baseline.LOCK))

    def test_coat_only_run_checks_reused_outfits_and_stops_on_first_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            args = [str(root / '.tmp' / 'out'), '--build', '--body', 'pmh0', '--profile',
                    '--reuse-outfits', 'ref', '--inputs', tmp, '--xatlas', tmp, '--blender', 'blender.exe']
            with (patch.object(baseline, 'ROOT', root), patch.object(Path, 'cwd', return_value=root),
                  patch.object(baseline, 'check_files'), patch.object(baseline, 'subprocess') as process,
                  patch.object(baseline, 'verify', side_effect=[95, 68, ValueError('wrong bytes')]) as verify):
                with self.assertRaisesRegex(ValueError, 'wrong bytes'):
                    baseline.main(args)
            self.assertEqual([call.args[2] for call in verify.call_args_list], ['vendor', 'office', 'coat4020'])
            process.run.assert_called_once()
            cmd = process.run.call_args.args[0]
            self.assertIn('cProfile', cmd)
            self.assertEqual(Path(cmd[cmd.index('--over') + 1]), Path('ref/pmh0/vendor/resources'))
