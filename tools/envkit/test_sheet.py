"""A sheet's plan sends each model through Meshy once, under the cap, and collects what finished."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

from . import meshy, sheet
from .test_meshy import FakeMeshy

SHEET = {'file': 'sheet.png', 'sha256': '0' * 64, 'size': [100, 100]}
ASSETS = {'building-hero': {'kind': 'building', 'subject': 'warehouse', 'box': [0, 0, 50, 50]},
          'building-rear': {'kind': 'building', 'subject': 'rear of a warehouse', 'box': [50, 0, 100, 50]},
          'desk': {'kind': 'prop', 'type': 'console-desk', 'subject': 'office desk', 'box': [0, 50, 30, 100]},
          'gate': {'kind': 'prop', 'type': 'vehicle-gate', 'subject': 'yard gate', 'box': [30, 50, 60, 100]},
          'unit': {'kind': 'prop', 'type': 'rooftop-unit', 'same': 'other/rooftop-unit', 'subject': 'rooftop unit', 'box': [60, 50, 100, 100]}}
PLAN = {'set': 'yard', 'prefix': 'yd', 'props': {'desk': {'triangles': 9000}, 'gate': {'triangles': 8000, 'key': 'yd-gate-a2'}},
        'building': {'views': ['building-hero', 'building-rear'], 'triangles': 200000}}


class SheetTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(); self.addCleanup(self.folder.cleanup); self.root = Path(self.folder.name)
        self.sets = self.root / 'sets'; self.sets.mkdir(); (self.sets / 'yard.json').write_text(json.dumps({'sheet': SHEET, 'assets': ASSETS}), encoding='utf-8')
        self.selected = self.root / 'selected'; self.selected.mkdir()
        for name in ('desk', 'gate', 'building-hero', 'building-rear'):
            Image.new('L', (2048, 4)).save(self.selected / f'{name}-s101-b0.png')  # at Meshy's size
        self.work, self.models, self.masters = (self.root / part for part in ('work', 'models', 'masters'))
        self.said = []; self.say = lambda text, **_: self.said.append(json.loads(text))

    def plan(self, **changes):
        path = self.sets / 'yard-meshy.json'; path.write_text(json.dumps({**PLAN, **changes}), encoding='utf-8')
        return sheet.load_plan(path)

    def test_a_plan_says_which_sets_are_reskins_of_its_building(self):
        """Review, 2026-12-11: a reskin was a skip with a line of text, and nothing said what else hung on a made building."""
        ledger = meshy.Ledger.create(self.root / 'ledger.json', 100); self.assertEqual((self.plan()['reskins'], sheet.status(ledger, self.plan())['reskins']), ([], []))
        view = {**ASSETS['building-hero'], 'skip': 'Reskin of the made yard building.', 'reskin': 'yard'}
        for name, held in (('post', view), ('depot', {**view, 'reskin': 'wharf'}), ('booth', ASSETS['building-hero'])):
            (self.sets / f'{name}.json').write_text(json.dumps({'sheet': SHEET, 'assets': {'building-hero': held}}), encoding='utf-8')
        (self.sets / 'post-game.json').write_text(json.dumps({'models': {}}), encoding='utf-8'); (self.sets / 'broken.json').write_text('{', encoding='utf-8')
        self.assertEqual(self.plan()['reskins'], ['post']); self.assertEqual(sheet.status(ledger, self.plan())['reskins'], ['post'])

    def test_a_plan_names_every_call_and_is_checked_against_its_set(self):
        plan = self.plan()
        self.assertEqual(plan['props'], {'desk': {'triangles': 9000, 'key': 'yd-desk-a1'}, 'gate': {'triangles': 8000, 'key': 'yd-gate-a2'}})  # a refused call goes again under a new key
        self.assertEqual((plan['building']['key'], plan['building']['remesh']), ('yd-building-a1', 'yd-building-a1-remesh'))
        self.assertIsNone(self.plan(building=None)['building'])  # a sheet of props alone
        # What the set holds and the plan makes nothing of is told: a prop forgotten in the plan is never made otherwise.
        self.assertEqual(plan['unplanned'], []); self.assertEqual(self.plan(props={'desk': {'triangles': 9000}})['unplanned'], ['gate'])  # the rooftop unit is another sheet's
        self.assertEqual(self.plan(building=None)['unplanned'], ['building-hero', 'building-rear'])
        skipped = {**ASSETS, 'gate': {**ASSETS['gate'], 'skip': 'Stock placeable.'}, 'building-rear': {**ASSETS['building-rear'], 'skip': 'Not wanted.'}}
        (self.sets / 'yard.json').write_text(json.dumps({'sheet': SHEET, 'assets': skipped}), encoding='utf-8')  # what the set skips is neither planned nor missed
        for changes, said in (({}, 'gate is not made, the set says: Stock placeable.'), ({'props': {'desk': {'triangles': 9000}}}, 'building-rear is not made, the set says: Not wanted.')):
            with self.assertRaisesRegex(ValueError, said):
                self.plan(**changes)
        self.assertEqual(self.plan(props={'desk': {'triangles': 9000}}, building=None)['unplanned'], ['building-hero'])
        (self.sets / 'yard.json').write_text(json.dumps({'sheet': SHEET, 'assets': ASSETS}), encoding='utf-8')
        for changes, said in (({'props': {'unit': {'triangles': 9000}}}, 'that one serves'), ({'props': {'building-hero': {'triangles': 9000}}}, 'not a prop'),
                              ({'props': {'desk': {'triangles': 90000}}}, 'triangle target'), ({'props': {'desk': {'triangles': 9000, 'key': 'yd-gate-a2'}, 'gate': PLAN['props']['gate']}}, 'its own ledger key'),
                              ({'building': {'views': ['desk'], 'triangles': 100000}}, 'not a building view'),
                              ({'building': {'views': ['building-hero', 'building-hero'], 'triangles': 100000}}, 'each once'), ({'building': {'views': [['building-hero']], 'triangles': 100000}}, 'each once'),
                              ({'building': {'views': ['building-hero'], 'triangles': 300000}}, 'at most 200000'),
                              ({'prefix': 'Yard Works'}, 'prefix')):
            with self.assertRaisesRegex(ValueError, said):
                self.plan(**changes)

    def test_submit_sends_each_call_once_and_nothing_when_the_sheet_cannot_be_finished(self):
        plan = self.plan(); fake = FakeMeshy(); ledger = meshy.Ledger.create(self.root / 'ledger.json', 100)
        self.assertEqual(sheet.cost(ledger, plan), 15 + 15 + 30 + 5)
        self.assertEqual(sheet.submit(ledger, plan, self.selected, self.work, run=fake, say=self.say), ['yd-desk-a1', 'yd-gate-a2', 'yd-building-a1'])
        building = next(call for call in fake.calls if call[0] == 'multi-image-to-3d')
        self.assertEqual(len(building[building.index('--image-urls') + 1].split(',')), 2)  # both views, in the plan's order
        self.assertEqual(sheet.submit(ledger, plan, self.selected, self.work, run=fake, say=self.say), []); self.assertEqual(len(fake.calls), 3)
        self.assertEqual(sheet.status(ledger, plan)['calls'], {'yd-desk-a1': 'submitted', 'yd-gate-a2': 'submitted', 'yd-building-a1': 'submitted', 'yd-building-a1-remesh': None})
        self.assertEqual(sheet.cost(ledger, plan), 5)  # the remesh is still to come
        # Every reference is found and the whole of what is unsent fits under the cap before anything is sent.
        short = meshy.Ledger.create(self.root / 'short.json', 40); fake = FakeMeshy()
        with self.assertRaisesRegex(ValueError, 'needs 65 more credits and the ledger has 40 left'):
            sheet.submit(short, plan, self.selected, self.work, run=fake, say=self.say)
        (self.selected / 'gate-s101-b0.png').unlink(); fresh = meshy.Ledger.create(self.root / 'fresh.json', 100)
        with self.assertRaisesRegex(ValueError, 'One selected reference is needed for gate'):
            sheet.submit(fresh, plan, self.selected, self.work, run=fake, say=self.say)
        (self.selected / 'desk-shelf-s101-b0.png').write_bytes(b'png')  # another asset's image, whose name begins as this one's does
        self.assertEqual(sheet.image(self.selected, 'desk').name, 'desk-s101-b0.png')
        (self.selected / 'desk-s102-b0.png').write_bytes(b'png')
        with self.assertRaisesRegex(ValueError, 'needed for desk; found 2'):
            sheet.image(self.selected, 'desk')
        self.assertEqual(fake.calls, []); self.assertEqual(short.committed() + fresh.committed(), 0)

    def test_collect_downloads_what_finished_keeps_a_master_and_remeshes_the_building(self):
        plan = self.plan(); fake = FakeMeshy(); ledger = meshy.Ledger.create(self.root / 'ledger.json', 100)
        sheet.submit(ledger, plan, self.selected, self.work, run=fake, say=self.say)
        told = sheet.collect(ledger, plan, self.work, self.models, self.masters, run=fake, say=self.say)
        self.assertEqual(told, {'failed': [], 'downloaded': ['yd-desk-a1', 'yd-gate-a2', 'yd-building-a1', 'yd-building-a1-remesh'], 'unsent': []})
        self.assertTrue((self.models / 'yd-desk-a1' / 'model.glb').is_file()); self.assertTrue((self.masters / 'yd-building-a1' / 'model.glb').is_file())
        self.assertTrue((self.models / 'yd-building-a1-remesh' / 'model.glb').is_file()); self.assertFalse((self.models / 'yd-building-a1').exists())  # the full generation is never the game model
        remesh = next(call for call in fake.calls if call[0] == 'remesh' and call[1] == 'create')
        self.assertEqual(remesh[remesh.index('--target-polycount') + 1], str(int(200000 * meshy.REMESH_HEADROOM)))
        self.assertEqual(set(sheet.status(ledger, plan)['calls'].values()), {'succeeded'}); self.assertEqual(sheet.cost(ledger, plan), 0)
        calls = len(fake.calls); again = sheet.collect(ledger, plan, self.work, self.models, self.masters, run=fake, say=self.say)
        self.assertEqual((again, len(fake.calls)), ({'failed': [], 'downloaded': [], 'unsent': []}, calls))  # run again, it finds nothing to do

    def test_a_building_in_pieces_sends_each_piece_and_remeshes_each_within_the_budget(self):
        """User, 2026-11-12: a building too large for one 4K texture is made in pieces, each a generation of its own."""
        pieces = {'west': {'views': ['building-hero'], 'triangles': 80000}, 'east': {'views': ['building-rear'], 'triangles': 120000}}
        plan = self.plan(building=None, pieces=pieces)
        self.assertEqual([(row['name'], row['key'], row['remesh']) for row in sheet.buildings(plan)],
                         [('building-west', 'yd-building-west-a1', 'yd-building-west-a1-remesh'), ('building-east', 'yd-building-east-a1', 'yd-building-east-a1-remesh')])
        self.assertEqual(plan['unplanned'], [])  # each view is made into a piece
        self.assertEqual(self.plan(building=None, pieces={'west': pieces['west']})['unplanned'], ['building-rear'])
        for changes, said in (({'pieces': {**pieces, 'east': {'views': ['building-rear'], 'triangles': 230000}}}, 'at most 200000'),
                              ({'pieces': {'West Wing': pieces['west']}}, 'safe ID'), ({'pieces': {'west': {'views': ['desk'], 'triangles': 9000}}}, 'not a building view'),
                              ({'pieces': {'west': {**pieces['west'], 'key': 'yd-desk-a1'}}}, 'its own ledger key')):
            with self.assertRaisesRegex(ValueError, said):
                self.plan(building=None, **changes)
        fake = FakeMeshy(); ledger = meshy.Ledger.create(self.root / 'ledger.json', 200)
        self.assertEqual(sheet.cost(ledger, plan), 15 + 15 + 2 * (30 + 5))
        self.assertEqual(sheet.submit(ledger, plan, self.selected, self.work, run=fake, say=self.say), ['yd-desk-a1', 'yd-gate-a2', 'yd-building-west-a1', 'yd-building-east-a1'])
        told = sheet.collect(ledger, plan, self.work, self.models, self.masters, run=fake, say=self.say)
        self.assertEqual(told['failed'], []); self.assertTrue((self.masters / 'yd-building-east-a1' / 'model.glb').is_file())
        self.assertTrue((self.models / 'yd-building-west-a1-remesh' / 'model.glb').is_file())
        targets = [call[call.index('--target-polycount') + 1] for call in fake.calls if call[0] == 'remesh' and call[1] == 'create']
        self.assertEqual(sorted(targets), sorted(str(int(count * meshy.REMESH_HEADROOM)) for count in (80000, 120000)))
        self.assertEqual({row['asset'] for row in ledger.data['entries'] if row['key'].startswith('yd-building')}, {'building-west', 'building-east'})

    def test_one_failed_model_does_not_stop_the_rest(self):
        plan = self.plan(building=None); ledger = meshy.Ledger.create(self.root / 'ledger.json', 100)
        sheet.submit(ledger, plan, self.selected, self.work, run=FakeMeshy(), say=self.say)

        class OneFails(FakeMeshy):
            def __call__(self, arguments, folder):
                self.status = 'FAILED' if arguments[1] == 'wait' and arguments[2] == 'task-yd-desk-a1' else 'SUCCEEDED'
                return super().__call__(arguments, folder)

        told = sheet.collect(ledger, plan, self.work, self.models, self.masters, run=OneFails(), say=self.say)
        self.assertEqual(told, {'failed': ['yd-desk-a1'], 'downloaded': ['yd-gate-a2'], 'unsent': []})
        self.assertIn('FAILED', next(row['error'] for row in self.said if row.get('error')))
        # Run again, the model that failed is still told: a sheet with a model missing never reads as complete.
        again = sheet.collect(ledger, plan, self.work, self.models, self.masters, run=FakeMeshy(), say=self.say)
        self.assertEqual(again, {'failed': ['yd-desk-a1'], 'downloaded': [], 'unsent': []}); self.assertEqual(self.said[-1], {'key': 'yd-desk-a1', 'error': 'yd-desk-a1 is failed'})
        # A model that came back over its ceiling is left where it landed, and is not taken for collected because it is there.
        ledger.update('yd-gate-a2', accepted=False)
        over = sheet.collect(ledger, plan, self.work, self.models, self.masters, run=FakeMeshy(), say=self.say)
        self.assertEqual(over['failed'], ['yd-desk-a1', 'yd-gate-a2']); self.assertIn('over its triangle ceiling', self.said[-1]['error'])

    def test_a_target_changed_in_the_plan_is_not_taken_for_the_one_that_was_sent(self):
        """The building budget went from 100,000 to 200,000 after the Ares Depot's remesh: the key that had succeeded
        was the smaller model, and a new key sent the larger (2026-11-11)."""
        plan = self.plan(); fake = FakeMeshy(); ledger = meshy.Ledger.create(self.root / 'ledger.json', 200)
        sheet.submit(ledger, plan, self.selected, self.work, run=fake, say=self.say)
        sheet.collect(ledger, plan, self.work, self.models, self.masters, run=fake, say=self.say)
        changed = self.plan(props={**PLAN['props'], 'desk': {'triangles': 12000}}, building={**PLAN['building'], 'triangles': 100000})
        calls = len(fake.calls); told = sheet.collect(ledger, changed, self.work, self.models, self.masters, run=fake, say=self.say)
        self.assertEqual((told, len(fake.calls)), ({'failed': ['yd-desk-a1', 'yd-building-a1-remesh'], 'downloaded': [], 'unsent': []}, calls))
        self.assertEqual(self.said[-1]['error'], 'yd-building-a1-remesh was sent for 184000 triangles and the plan now asks 92000: give it a new key in the plan')
        again = self.plan(props={**PLAN['props'], 'desk': {'triangles': 12000, 'key': 'yd-desk-a2'}}, building={**PLAN['building'], 'triangles': 100000, 'remesh': 'yd-building-a1-remesh2'})
        self.assertEqual(sheet.submit(ledger, again, self.selected, self.work, run=fake, say=self.say), ['yd-desk-a2'])
        told = sheet.collect(ledger, again, self.work, self.models, self.masters, run=fake, say=self.say)
        self.assertEqual(told, {'failed': [], 'downloaded': ['yd-desk-a2', 'yd-building-a1-remesh2'], 'unsent': []})  # the generation is not paid for again
        self.assertEqual(set(sheet.status(ledger, again)), {'calls', 'unplanned', 'reskins', 'unsentCredits', 'cap', 'committed'})

    def test_a_reference_chosen_again_is_not_taken_for_the_one_that_was_sent(self):
        plan = self.plan(); fake = FakeMeshy(); ledger = meshy.Ledger.create(self.root / 'ledger.json', 200)
        sheet.submit(ledger, plan, self.selected, self.work, run=fake, say=self.say)
        (self.selected / 'desk-s101-b0.png').rename(self.selected / 'desk-s202-b0.png')  # the model was poor: another seed's image is chosen
        calls = len(fake.calls)
        with self.assertRaisesRegex(ValueError, 'yd-desk-a1 was sent with desk-s101-b0.png and desk-s202-b0.png is selected now: give it a new key'):
            sheet.submit(ledger, plan, self.selected, self.work, run=fake, say=self.say)
        self.assertEqual(len(fake.calls), calls)
        again = self.plan(props={**PLAN['props'], 'desk': {'triangles': 9000, 'key': 'yd-desk-a2'}})
        self.assertEqual(sheet.submit(ledger, again, self.selected, self.work, run=fake, say=self.say), ['yd-desk-a2'])
        (self.selected / 'building-rear-s101-b0.png').rename(self.selected / 'building-rear-s303-b0.png')  # a building's views are its references
        with self.assertRaisesRegex(ValueError, 'yd-building-a1 was sent with building-hero-s101-b0.png, building-rear-s101-b0.png and'):
            sheet.submit(ledger, again, self.selected, self.work, run=fake, say=self.say)

    def test_a_collect_with_calls_that_failed_does_not_end_as_a_good_one(self):
        from argparse import Namespace
        from . import __main__ as command
        plan = self.sets / 'yard-meshy.json'; self.plan(); ledger = meshy.Ledger.create(self.root / 'ledger.json', 100)
        asked = Namespace(action='collect', plan=str(plan), ledger=str(ledger.path), root=str(self.root))
        with mock.patch.object(sheet, 'collect', return_value={'failed': ['yd-gate-a2'], 'downloaded': [], 'unsent': []}), mock.patch('builtins.print'), \
                self.assertRaisesRegex(ValueError, 'no working model: yd-gate-a2'):
            command.command_sheet(asked)
        with mock.patch.object(sheet, 'collect', return_value={'failed': [], 'downloaded': [], 'unsent': ['yd-desk-a1']}), mock.patch('builtins.print') as said:
            command.command_sheet(asked)  # what is only unsent is no failure
        self.assertIn('unsentCredits', said.call_args_list[-1].args[0])
        self.assertEqual(json.loads(said.call_args_list[-1].args[0])['ledger'], str(ledger.path))  # which ledger it was, as none need be named

    def test_a_remesh_of_an_earlier_generation_is_not_kept_for_the_new_one(self):
        """A building generated again under a new key with its remesh key left as it was: the ledger's remesh is the
        old building's, at the polycount the plan asks (Codex on PR #124, 2026-11-12)."""
        first = {**PLAN['building'], 'remesh': 'yd-building-remesh'}; fake = FakeMeshy(); ledger = meshy.Ledger.create(self.root / 'ledger.json', 200)
        plan = self.plan(props={}, building=first)
        sheet.submit(ledger, plan, self.selected, self.work, run=fake, say=self.say); sheet.collect(ledger, plan, self.work, self.models, self.masters, run=fake, say=self.say)
        self.assertEqual(meshy.sent_source(ledger.entry('yd-building-remesh')), 'task-yd-building-a1'); self.assertIsNone(meshy.sent_source(ledger.entry('yd-building-a1')))
        again = self.plan(props={}, building={**first, 'key': 'yd-building-a2'})
        self.assertEqual(sheet.submit(ledger, again, self.selected, self.work, run=fake, say=self.say), ['yd-building-a2'])
        told = sheet.collect(ledger, again, self.work, self.models, self.masters, run=fake, say=self.say)
        self.assertEqual(told, {'failed': ['yd-building-remesh'], 'downloaded': ['yd-building-a2'], 'unsent': []})  # the new master is kept; the old working model is not passed for the new
        self.assertEqual(self.said[-1]['error'], 'yd-building-remesh was made from another generation (task task-yd-building-a1) than yd-building-a2 (task task-yd-building-a2): '
                         'give the remesh a new key in the plan')
        renamed = self.plan(props={}, building={**first, 'key': 'yd-building-a2', 'remesh': 'yd-building-remesh2'})
        told = sheet.collect(ledger, renamed, self.work, self.models, self.masters, run=fake, say=self.say)
        self.assertEqual(told, {'failed': [], 'downloaded': ['yd-building-remesh2'], 'unsent': []})
        self.assertEqual(meshy.sent_source(ledger.entry('yd-building-remesh2')), 'task-yd-building-a2')

    def test_the_remesh_does_not_wait_for_the_master_nor_fail_with_it(self):
        plan = self.plan(props={}); ledger = meshy.Ledger.create(self.root / 'ledger.json', 100)
        sheet.submit(ledger, plan, self.selected, self.work, run=FakeMeshy(), say=self.say)

        class MasterFails(FakeMeshy):
            def __call__(self, arguments, folder):
                if arguments[0] == 'download' and 'yd-building-a1-remesh' not in arguments[arguments.index('--output-dir') + 1]:
                    self.calls.append(arguments); return 1, {}
                return super().__call__(arguments, folder)

        fake = MasterFails(); told = sheet.collect(ledger, plan, self.work, self.models, self.masters, run=fake, say=self.say)
        self.assertEqual(told, {'failed': ['yd-building-a1'], 'downloaded': ['yd-building-a1-remesh'], 'unsent': []})  # the working model is there; the spare is told as missing
        order = [call[0] if call[0] == 'download' else f'{call[0]} {call[1]}' for call in fake.calls]
        self.assertLess(order.index('remesh create'), order.index('download'))  # the remesh runs while the master comes down
        again = sheet.collect(ledger, plan, self.work, self.models, self.masters, run=FakeMeshy(), say=self.say)
        self.assertEqual(again, {'failed': [], 'downloaded': ['yd-building-a1'], 'unsent': []})  # run again, the master alone is fetched

    def test_a_remesh_that_fails_is_told_under_its_own_key(self):
        plan = self.plan(props={}); ledger = meshy.Ledger.create(self.root / 'ledger.json', 100)
        sheet.submit(ledger, plan, self.selected, self.work, run=FakeMeshy(), say=self.say)

        class RemeshFails(FakeMeshy):
            def __call__(self, arguments, folder):
                self.status = 'FAILED' if arguments[1] == 'wait' and arguments[2] == 'task-yd-building-a1-remesh' else 'SUCCEEDED'
                return super().__call__(arguments, folder)

        told = sheet.collect(ledger, plan, self.work, self.models, self.masters, run=RemeshFails(), say=self.say)
        self.assertEqual(told, {'failed': ['yd-building-a1-remesh'], 'downloaded': ['yd-building-a1'], 'unsent': []})  # the generation is paid for and kept: a new remesh key is all it needs

    def test_no_more_is_sent_than_meshys_queue_holds(self):
        """The Ares Depot's eleventh call was refused for a full queue, and the CLI never sends a refused key again
        (2026-11-11)."""
        plan = self.plan(); fake = FakeMeshy(); ledger = meshy.Ledger.create(self.root / 'ledger.json', 100)
        with mock.patch.object(meshy, 'QUEUE', 2):
            self.assertEqual(sheet.submit(ledger, plan, self.selected, self.work, run=fake, say=self.say), ['yd-desk-a1', 'yd-gate-a2'])
            self.assertEqual(self.said[-1]['held'], ['yd-building-a1']); self.assertEqual(len(fake.calls), 2)
            self.assertEqual(sheet.submit(ledger, plan, self.selected, self.work, run=fake, say=self.say), [])  # the queue is still full
            told = sheet.collect(ledger, plan, self.work, self.models, self.masters, run=fake, say=self.say)
            self.assertEqual(told, {'failed': [], 'downloaded': ['yd-desk-a1', 'yd-gate-a2'], 'unsent': ['yd-building-a1']})
            self.assertEqual(sheet.submit(ledger, plan, self.selected, self.work, run=fake, say=self.say), ['yd-building-a1'])  # what finished has left the queue

    def test_the_plan_the_ares_depot_was_run_from_reads(self):
        plan = sheet.load_plan(Path(__file__).with_name('sets') / 'ares-depot-meshy.json')
        self.assertEqual(len(plan['props']), 15); self.assertEqual(plan['props']['turret']['key'], 'ares-turret-a2')  # its first call was refused: the queue was full
        self.assertEqual(plan['building']['remesh'], 'ares-building-a1-remesh2')  # remeshed again when the building budget went to 200k


    def test_a_reference_under_meshys_size_is_not_sent(self):
        """User, 2026-11-14: "a minimum of 2k input". Nothing of the sheet goes while one unsent reference is small."""
        ledger = meshy.Ledger.create(self.root / 'ledger.json', 500); plan = self.plan(); fake = FakeMeshy()
        Image.new('L', (1024, 1280)).save(self.selected / 'gate-s101-b0.png')
        with self.assertRaisesRegex(ValueError, r'2048 pixels or more on its longer side; run `envkit enlarge` for gate-s101-b0.png \(1024x1280\)'):
            sheet.submit(ledger, plan, self.selected, self.work, run=fake, say=self.say)
        self.assertEqual(fake.calls, [])
        Image.new('L', (4, 2048)).save(self.selected / 'gate-s101-b0.png')  # the longer side counts, whichever it is
        self.assertEqual(len(sheet.submit(ledger, plan, self.selected, self.work, run=fake, say=self.say)), 3)
        Image.new('L', (64, 64)).save(self.selected / 'gate-s101-b0.png')  # a call that has gone is not measured again
        self.assertEqual(sheet.submit(ledger, plan, self.selected, self.work, run=fake, say=self.say), [])

    def test_the_picture_sent_is_the_enlarged_one_of_the_reference_chosen_now(self):
        """Review, 2026-11-14: an asset chosen again with another seed left the seed enlarged before in the folder of
        sent pictures, and looking there for the asset's reference found two."""
        import shutil
        from . import reference
        ledger = meshy.Ledger.create(self.root / 'ledger.json', 500); plan = self.plan(); fake = FakeMeshy()
        enlarged = self.root / 'sent'; quiet = lambda *_, **__: None
        go = lambda: sheet.submit(ledger, plan, self.selected, self.work, sent=enlarged, run=fake, say=self.say)
        with self.assertRaisesRegex(ValueError, 'run `envkit enlarge`.*: building-hero-s101-b0.png, building-rear-s101-b0.png, desk-s101-b0.png, gate-s101-b0.png$'):
            go()  # nothing enlarged yet
        reference.enlarge(None, None, None, self.selected, enlarged, say=quiet)  # each is large enough and is copied
        Image.new('L', (4096, 8)).save(enlarged / 'gate-s100-b0.png')  # the seed chosen before, still lying there
        Image.new('L', (2048, 6)).save(self.selected / 'gate-s101-b0.png')  # and the gate chosen again under its name
        with self.assertRaisesRegex(ValueError, 'run `envkit enlarge`.*: gate-s101-b0.png$'):
            go()
        self.assertEqual(fake.calls, [])
        (enlarged / 'gate-s101-b0.png').unlink(); (enlarged / 'gate-s101.json').unlink(); reference.enlarge(None, None, None, self.selected, enlarged, say=quiet)
        self.assertEqual(len(go()), 3)
        said = ' '.join(str(word) for call in fake.calls for word in call)
        # The call names each picture by its resolved path, which a short temporary folder name (RUNNER~1 on the CI's Windows) is not.
        self.assertIn(str((enlarged / 'gate-s101-b0.png').resolve()), said); self.assertNotIn(str(self.selected.resolve()), said); self.assertNotIn('gate-s100', said)
        shutil.rmtree(enlarged); self.assertEqual(go(), [])  # what has gone needs no enlarged picture any more


if __name__ == '__main__':
    unittest.main()
