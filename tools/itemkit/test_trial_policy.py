"""An authorized budget increase cannot erase jobs, race dispatch or reset a trial."""
import tempfile
import copy
import unittest
from pathlib import Path
from tools.headkit.common import read, write, digest
from tools.itemkit.generation import initialize_trial, set_trial_limit
from tools.headkit.generation import apply_geometry_seed_offset


class TrialPolicyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.ledger = self.root/'ledger.json'
        self.evidence = self.root/'authorization.json'; self.output = self.root/'change'
        self.state = {'schemaVersion': 1, 'priorGenerationAttempts': 0,
                      'reconciliation': 'Original authorization',
                      'itemTrial': {'id': 'trial', 'maximumGeometryAttempts': 2},
                      'jobs': [{'token': 'old-1', 'stage': 'geometry', 'state': 'complete'},
                               {'token': 'old-2', 'stage': 'geometry', 'state': 'not-found'}]}
        write(self.ledger, self.state)
        write(self.evidence, {'scope': 'all-items', 'maximumGeometryAttempts': 5,
                              'authorization': 'Increase the attempt limit for this and future items to 5'})

    def change(self, **kwargs):
        return set_trial_limit(self.ledger, kwargs.get('trial', 'trial'), kwargs.get('maximum', 5),
                               self.evidence, self.output)

    def test_upgrade_retains_complete_history_and_snapshots(self):
        result = self.change(); current = read(self.ledger)
        self.assertEqual(read(self.output/'before.json'), self.state)
        self.assertEqual(read(self.output/'after.json'), current)
        self.assertEqual(current['jobs'], self.state['jobs'])
        self.assertEqual(current['reconciliation'], self.state['reconciliation'])
        self.assertEqual(current['itemTrial']['maximumGeometryAttempts'], 5)
        self.assertEqual(result['jobsUnchangedSha256'], digest(self.state['jobs']))
        self.assertEqual(len(current['itemTrial']['limitChanges']), 1)
        self.assertEqual(read(self.output/'receipt.json'), result)

    def test_pending_job_wrong_trial_and_unsupported_limit_leave_bytes_unchanged(self):
        for state in ('intent', 'submitted', 'timed-out'):
            with self.subTest(state=state):
                self.state['jobs'][0]['state'] = state; write(self.ledger, self.state)
                before = self.ledger.read_bytes()
                with self.assertRaisesRegex(ValueError, 'Reconcile'): self.change()
                self.assertEqual(self.ledger.read_bytes(), before)
                self.assertFalse(self.output.exists())
        self.state['jobs'][0]['state'] = 'complete'; write(self.ledger, self.state)
        for kwargs in ({'trial': 'other'}, {'maximum': 6}, {'maximum': True}):
            with self.subTest(kwargs=kwargs):
                before = self.ledger.read_bytes()
                with self.assertRaises(ValueError): self.change(**kwargs)
                self.assertEqual(self.ledger.read_bytes(), before)

    def test_missing_authorization_or_receipt_collision_cannot_modify_ledger(self):
        before = self.ledger.read_bytes()
        write(self.evidence, {'scope': 'all-items', 'maximumGeometryAttempts': 5, 'authorization': ''})
        with self.assertRaisesRegex(ValueError, 'authorization'): self.change()
        self.assertEqual(self.ledger.read_bytes(), before)
        write(self.evidence, {'scope': 'all-items', 'maximumGeometryAttempts': 5, 'authorization': 'Approved'})
        self.output.mkdir()
        with self.assertRaisesRegex(ValueError, 'fresh'): self.change()
        self.assertEqual(self.ledger.read_bytes(), before)

    def test_five_attempt_trial_upgrades_to_ten_with_history(self):
        self.change(); self.output = self.root/'second-change'
        write(self.evidence, {'scope': 'all-items', 'maximumGeometryAttempts': 10, 'authorization': 'Double the limits and continue'})
        jobs = read(self.ledger)['jobs']; result = self.change(maximum=10); current = read(self.ledger)
        self.assertEqual(current['itemTrial']['maximumGeometryAttempts'], 10)
        self.assertEqual(current['jobs'], jobs)
        self.assertEqual([c['previousMaximum'] for c in current['itemTrial']['limitChanges']], [2, 5])
        self.assertEqual(result['maximumGeometryAttemptsPerModel'], 10)

    def test_two_attempt_trial_cannot_jump_to_ten(self):
        write(self.evidence, {'scope': 'all-items', 'maximumGeometryAttempts': 10, 'authorization': 'Double the limits'})
        before = self.ledger.read_bytes()
        with self.assertRaisesRegex(ValueError, 'never reset'): self.change(maximum=10)
        self.assertEqual(self.ledger.read_bytes(), before)

    def test_upgrade_cannot_be_repeated_and_new_trials_default_to_ten(self):
        self.change(); after = self.ledger.read_bytes(); self.output = self.root/'second-change'
        with self.assertRaisesRegex(ValueError, 'never reset'): self.change()
        self.assertEqual(self.ledger.read_bytes(), after)
        new = self.root/'new.json'; initialize_trial(new, 'new', 'Ten attempts approved')
        self.assertEqual(read(new)['itemTrial']['maximumGeometryAttempts'], 10)
        with self.assertRaises(FileExistsError): initialize_trial(new, 'replacement', 'Cannot reset')

    def test_appearance_seed_offset_moves_the_one_texture_seed(self):
        from tools.headkit.generation import apply_appearance_seed_offset
        graph={'12':{'class_type':'KSampler','inputs':{'seed':43,'steps':12}},'9':{'class_type':'Other','inputs':{'seed':7}}}
        apply_appearance_seed_offset(graph,5)
        self.assertEqual((graph['12']['inputs'],graph['9']['inputs']),({'seed':48,'steps':12},{'seed':7}))
        for bad in (-1,True,1.5,2147483648):
            with self.assertRaises(ValueError):apply_appearance_seed_offset(copy.deepcopy(graph),bad)
        graph['13']=copy.deepcopy(graph['12'])
        with self.assertRaises(ValueError):apply_appearance_seed_offset(graph,1)

    def test_seed_offset_changes_only_three_noise_seeds(self):
        graph=read(Path(__file__).parents[1]/'headkit/templates/geometry.json')
        before=copy.deepcopy(graph);apply_geometry_seed_offset(graph,1009)
        changed=[]
        for key,node in graph.items():
            if node['class_type']=='KSampler':
                self.assertEqual(node['inputs']['seed'],before[key]['inputs']['seed']+1009)
                changed.append(key);node['inputs']['seed']-=1009
        self.assertEqual(len(changed),3);self.assertEqual(graph,before)
        self.assertEqual(apply_geometry_seed_offset(copy.deepcopy(before),0),before)
        for bad in (-1,True,1.5,2147483648):
            with self.assertRaises(ValueError):apply_geometry_seed_offset(copy.deepcopy(before),bad)
        incomplete=copy.deepcopy(before);del incomplete[changed[0]]
        with self.assertRaises(ValueError):apply_geometry_seed_offset(incomplete,1)


if __name__ == '__main__': unittest.main()
