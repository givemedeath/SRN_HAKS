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
                (self.matrix if version in ('v1', 'v2') else self.published)(baseline.read(path))

    def published(self, lock):
        """v3: both outfits as published on every body, and no plain coat."""
        from tools.armorkit import registry
        from tools.tailorkit import design
        self.assertEqual(baseline.bodies_of(lock), tuple(registry.BODIES))
        self.assertEqual(baseline.jobs_of(lock), tuple(baseline.OUTFITS))
        self.assertEqual(list(lock['resources']), list(registry.BODIES))
        self.assertEqual(lock['designs'], {name: design.digest(design.load(name)) for name in baseline.OUTFITS.values()})
        self.assertEqual(lock['inputs'], baseline.read(baseline.LOCKS['v2'])['inputs'])
        self.assertLessEqual({body + '.mdl' for body in registry.BODIES}, set(lock['bodyPack']))
        for body, jobs in lock['resources'].items():
            self.assertEqual({job: len(files) for job, files in jobs.items()}, {'vendor': 95, 'office': 68})
            for job, files in jobs.items():
                shared = {name for name in files if not name.startswith(body + '_')}
                self.assertEqual(shared, {'srn_logo.mtr', 'srn_logos.tga', 'srn_vslogo.shd'} if job == 'office' else set())
        for body in baseline.BODIES:  # the three earlier references covered wear the same outfits
            self.assertEqual(lock['resources'][body], {job: baseline.read(baseline.LOCKS['v2'])['resources'][body][job] for job in baseline.OUTFITS})

    def test_a_reference_names_its_own_bodies_and_builds(self):
        self.assertEqual(baseline.bodies_of({}), baseline.BODIES)
        self.assertEqual(baseline.jobs_of({}), baseline.JOBS)
        self.assertEqual(baseline.bodies_of({'bodies': ['pmd2']}), ('pmd2',))
        self.assertEqual(baseline.jobs_of({'builds': {'office': {}, 'vendor': {}}}), ('vendor', 'office'))
        for version in ('v1', 'v2'):
            lock = baseline.read(baseline.LOCKS[version])
            self.assertEqual((baseline.bodies_of(lock), baseline.jobs_of(lock)), (baseline.BODIES, baseline.JOBS))

    def test_outfits_gathered_from_their_publication_are_verified_and_not_built(self):
        import contextlib, io
        for argv in (['out', '--reference', 'v3', '--build', '--inputs', 'i', '--blender', 'b', '--xatlas', 'x', '--nwn-root', 'n'],
                     ['out', '--reference', 'v3', '--job', 'coat4020'], ['out', '--reference', 'v2', '--body', 'pmh2']):
            with self.subTest(argv), contextlib.redirect_stderr(io.StringIO()) as said, self.assertRaises(SystemExit):
                baseline.main(argv)
            self.assertIn('pins', said.getvalue())

    def test_a_coat_the_kit_no_longer_builds_is_left_out_of_a_build_and_refused_alone(self):
        import contextlib, io
        runtime = ['out', '--build', '--inputs', 'i', '--blender', 'b', '--xatlas', 'x']
        self.assertEqual(baseline.UNBUILT, {'v2': (('pmg0', 'coat4020'), ('pmg0', 'coat4021'))})
        puffers = [('pmg0', 'coat4020'), ('pmg0', 'coat4021')]
        self.assertEqual(baseline.left_out('v2', baseline.BODIES, baseline.JOBS), puffers)  # his outfits and his blazer are built
        self.assertEqual(baseline.left_out('v2', ('pmg0',), ('coat4021', 'coat5010')), puffers[1:])
        self.assertEqual((baseline.left_out('v2', ('pmh0', 'pfh0'), baseline.JOBS), baseline.left_out('v3', baseline.BODIES, baseline.JOBS)), ([], []))
        for more, said in ((['--reuse-outfits', 'o', '--body', 'pmg0', '--job', 'coat4021'], 'no longer builds pmg0/coat4021 of reference v2'),
                           (['--reuse-outfits', 'o', '--body', 'pmg0', '--job', 'coat4020', '--job', 'coat4021'], 'no longer builds pmg0/coat4020, pmg0/coat4021'),
                           # a run with anything else in it goes on to the next check, the output folder
                           (['--nwn-root', 'n'], 'new folder under .tmp'), (['--nwn-root', 'n', '--body', 'pmg0'], 'new folder under .tmp'),
                           (['--reuse-outfits', 'o', '--body', 'pmg0'], 'new folder under .tmp'),
                           (['--reuse-outfits', 'o', '--body', 'pmg0', '--job', 'coat5010'], 'new folder under .tmp')):
            with self.subTest(more), contextlib.redirect_stderr(io.StringIO()) as heard, self.assertRaises(SystemExit):
                baseline.main(runtime + more)
            self.assertIn(said, heard.getvalue())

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
