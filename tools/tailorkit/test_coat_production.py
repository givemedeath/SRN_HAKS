"""The production references: what each pins, and that a stage is read by its own reference's bodies."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.armorkit import publish, registry
from tools.tailorkit import coat_baseline as baseline, coat_production as production


class CoatProductionTest(unittest.TestCase):
    def test_each_reference_stands_on_its_baseline_and_pins_its_bodies_coats(self):
        for version, (path, under) in production.LOCKS.items():
            with self.subTest(version):
                lock, reference = baseline.read(path), baseline.read(under)
                self.assertEqual(lock['schemaVersion'], 1)
                self.assertEqual(lock['baselineSha256'], publish.sha(under))
                bodies = baseline.bodies_of(reference)
                self.assertEqual(list(lock['resources']), list(bodies))
                self.assertEqual(list(lock['overlays']), [f'tk_lap1_{body}.mdl' for body in bodies])
                for body, jobs in lock['resources'].items():
                    self.assertEqual(list(jobs), list(baseline.OVER))
                    for job, files in jobs.items():
                        self.assertEqual(set(files), {body + '_robe' + job[4:] + ext for ext in ('.mdl', '.plt', '.mtr', 'n.tga', 'r.tga')})
                for digest in (*lock['parents'].values(), *lock['overlays'].values()):
                    self.assertRegex(digest, r'^[0-9a-f]{64}$')
                self.assertTrue(all(name.endswith('_coat.mdl') for name in lock['parents']))

    def test_v3_is_sixty_coats_and_keeps_the_two_bodies_approved_as_they_hang(self):
        v2, v3 = (baseline.read(production.LOCKS[version][0]) for version in ('v2', 'v3'))
        reference = baseline.read(production.LOCKS['v3'][1])
        self.assertEqual(production.jobs_of(baseline.read(production.LOCKS['v2'][1])), production.JOBS)
        self.assertEqual(len(production.jobs_of(reference)), 3 * len(registry.BODIES))
        self.assertEqual(production.jobs_of(reference)[:4], (('pmh0', 'coat4020'), ('pmh0', 'coat4021'), ('pmh0', 'coat5010'), ('pmh2', 'coat4020')))
        self.assertLessEqual(set(v2['parents'].items()), set(v3['parents'].items()))
        self.assertLessEqual(set(v2['overlays'].items()), set(v3['overlays'].items()))
        for body in ('pmh0', 'pfh0'):
            self.assertEqual(v3['resources'][body], v2['resources'][body])
        # the Troll man's puffers are drawn in to the body (`jacket.fit_room`); his blazer hangs as approved
        self.assertEqual(v3['resources']['pmg0']['coat5010'], v2['resources']['pmg0']['coat5010'])
        for job in ('coat4020', 'coat4021'):
            self.assertNotEqual(v3['resources']['pmg0'][job]['pmg0_robe' + job[4:] + '.mdl'], v2['resources']['pmg0'][job]['pmg0_robe' + job[4:] + '.mdl'])

    def test_a_stage_the_kit_no_longer_builds_whole_is_refused_before_it_starts(self):
        import argparse
        with self.assertRaisesRegex(ValueError, 'no longer builds pmg0/coat4020, pmg0/coat4021 of reference v2'):
            production.run(argparse.Namespace(root=Path('unused'), build=True, reference='v2'))
        self.assertEqual(baseline.left_out('v3', baseline.bodies_of(baseline.read(production.LOCKS['v3'][1])), baseline.OVER), [])

    def test_receipts_are_of_the_coats_asked_for(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(publish, 'sha', side_effect=lambda path: Path(path).name):
            root = Path(tmp)
            named = production.receipts(root, (('pfd2', 'coat4021'),))
            self.assertEqual(sorted(named), ['body-overlays.json', 'office.ledger.json', 'pfd2/coat4021/bake.json', 'pfd2/coat4021/robe.json',
                                             'pfd2/coat4021/robe.npz', 'street-vendor.ledger.json'])
            self.assertEqual(len(production.receipts(root)), 3 + 3 * len(production.JOBS))


if __name__ == '__main__':
    unittest.main()
