"""The client check of a bake: a fixture spec made from the bake's folder, one actor per pose, the camera round each."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from . import client, poses, registry
from .test_tables import STOCK


def baked(folder, models=('chest', 'bicepl', 'bicepr'), compiled=True):
    """A bake's output folder: its record, and a resource per model."""
    folder = Path(folder)
    (folder / 'resources').mkdir(parents=True)
    names = {token: f'pmh0_{token}332' for token in models}
    for name in names.values():
        (folder / 'resources' / (name + '.mdl')).write_bytes(b'model')
    record = {'model': 'test', 'body': 'pmh0', 'tier': 2, 'number': 332, 'models': names}
    if compiled:
        record['compiled'] = len(names)
    (folder / 'bake.json').write_text(json.dumps(record), encoding='utf-8')
    return folder


def stock(folder):
    folder = Path(folder)
    folder.mkdir(parents=True)
    for table, text in STOCK.items():
        (folder / (table + '.2da')).write_bytes(text.encode('cp1252'))
    return folder


class PosesTests(unittest.TestCase):
    def test_a_part_token_belongs_to_one_slot(self):
        self.assertEqual([poses.slot_of(token) for token in ('chest', 'bicepr', 'shol', 'legl')], ['chest', 'bicep', 'shoulder', 'thigh'])
        with self.assertRaises(ValueError):
            poses.slot_of('wing')

    def test_a_low_pose_brings_the_body_presets_upper_views_down_and_leaves_the_feet(self):
        body = poses.PRESETS['body']
        self.assertAlmostEqual(poses.shot_height(body, 'crouching', 1.15), 0.65)
        self.assertEqual(poses.shot_height(body, 'crouching', 0.2), 0.2)
        self.assertEqual(poses.shot_height(body, 'standing', 1.15), 1.15)
        self.assertEqual(poses.shot_height(poses.PRESETS['waist'], 'crouching', None), 0.55)

    def test_the_spec_wears_the_outfit_in_every_pose_with_the_camera_round_each(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            document, layout = poses.spec(baked(root / 'bake', ('chest', 'bicepl', 'bicepr', 'shol', 'shor')), root / 'check', stock(root / 'stock'),
                                          [root / 'srn_body.hak'], preset='shoulders', without=['shoulder'])
            # the bake's resources and the parts tables with its entries, in the check's own folder
            made = sorted(path.name for path in (root / 'check' / 'resources').iterdir())
            self.assertIn('pmh0_chest332.mdl', made)
            self.assertIn('parts_chest.2da', made)
            self.assertIn('parts_shoulder.2da', made)
            self.assertEqual(document['resources'], str(root / 'check' / 'resources'))
            # one actor per pose, and beside each one without its shoulder pads
            self.assertEqual(len(document['actors']), 2 * len(poses.CAST))
            first, second = document['actors'][:2]
            self.assertEqual(first['parts'], {'bicep': 332, 'chest': 332, 'shoulder': 332})
            self.assertEqual(second['parts'], {'bicep': 332, 'chest': 332})
            self.assertEqual([actor['vars']['ANIM'] for actor in document['actors'][::2]], [animation for _, animation in poses.CAST])
            # four shots each, at the height of that pose's shoulders, labelled for the sheet
            views = poses.PRESETS['shoulders']['views']
            self.assertEqual(len(document['shots']), len(document['actors']) * len(views))
            self.assertEqual(layout['columns'], len(views))
            self.assertEqual(len(layout['labels']), len(document['shots']))
            crouching = [shot for shot in document['shots'] if document['actors'][shot['actor']]['label'].startswith('crouching')]
            self.assertTrue(crouching and all(shot['height'] == poses.PRESETS['shoulders']['heights']['crouching'] for shot in crouching))
            self.assertEqual(layout['labels'][len(views)], 'standing, without shoulder, shoulders front')
            self.assertNotIn('tlk', document)
            # every actor wears the six channels in six colours, each a colour of the game's palettes
            for actor in document['actors']:
                self.assertEqual(actor['colours'], poses.COLOURS)
            self.assertEqual((set(poses.COLOURS), len(set(poses.COLOURS.values()))), (set(poses.CHANNELS), 6))
            self.assertTrue(all(type(value) is int and 0 <= value <= 175 for value in poses.COLOURS.values()))
            self.assertEqual(poses.worn_colours({'cloth1': 100})['cloth1'], 100)
            for same in ({'cloth2': poses.COLOURS['cloth1']}, {'metal1': 5, 'metal2': 5}, {'silk': 3}):
                with self.assertRaises(ValueError):  # two channels in one colour, or a channel there is none of
                    poses.worn_colours(same)
            with self.assertRaisesRegex(ValueError, 'not silk'):  # and each of the two is told by its own name
                poses.worn_colours({'silk': 3})
            with self.assertRaisesRegex(ValueError, 'six different colours'):
                poses.worn_colours({'metal1': 5, 'metal2': 5})
            # a robe's realistic colours take the place of its contrasting ones, still six apart
            robe_worn = poses.worn_colours({'cloth1': 45, 'cloth2': 102}, poses.ROBE_COLOURS)
            self.assertEqual(robe_worn, {**poses.ROBE_COLOURS, 'cloth1': 45, 'cloth2': 102})
            with self.assertRaisesRegex(ValueError, 'six different colours'):
                poses.worn_colours({'cloth1': poses.ROBE_COLOURS['metal1']}, poses.ROBE_COLOURS)

    def test_each_slot_may_wear_its_own_colours_over_the_outfits(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            document, _ = poses.spec(baked(root / 'bake'), root / 'check', stock(root / 'stock'), [root / 'srn_body.hak'],
                                     part_colours={'bicep': {'cloth2': 103}, 'neck': {'cloth1': 4}})
            for actor in document['actors']:  # only a slot the actor wears; the rest of its channels the outfit's
                self.assertEqual(actor['partColours'], {'bicep': {'cloth2': 103}})
                self.assertEqual(actor['colours'], poses.COLOURS)
            with self.assertRaisesRegex(ValueError, 'Part colours'):
                poses.spec(baked(root / 'bake2'), root / 'check2', stock(root / 'stock2'), [root / 'srn_body.hak'], part_colours={'chest': {'silk': 3}})

    def test_a_look_dresses_every_actor_in_its_blueprint_alone(self):
        from . import blueprint
        look = blueprint.load(Path(__file__).resolve().parents[2] / 'docs' / 'armorkit' / 'looks' / 'street-vendor.json')
        models = ('chest', 'bicepl', 'bicepr', 'neck', 'belt')
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            bake = baked(root / 'bake', models)
            record = json.loads((bake / 'bake.json').read_text(encoding='utf-8'))
            record.update({'number': 4020, 'models': {token: f'pmh0_{token}4020' for token in models}, 'tier': {'default': 1, 'ankle': 2},
                           'variants': {'dirty apron': {'slot': 'belt', 'number': 4021, 'model': 'pmh0_belt4021'}}})
            (bake / 'bake.json').write_text(json.dumps(record), encoding='utf-8')
            document, _ = poses.spec(bake, root / 'check', stock(root / 'stock'), [root / 'srn_body.hak'], look=look, wearing='srn_vendor4021')
            self.assertEqual(set(document['blueprints']), {'srn_vendor4021'})
            for actor in document['actors']:
                self.assertEqual((actor['item'], actor['parts']), ('srn_vendor4021', {}))
                self.assertNotIn('colours', actor)
            belt = (root / 'check' / 'resources' / 'parts_belt.2da').read_text(encoding='cp1252')
            self.assertTrue(any(line.split()[:1] == ['4021'] for line in belt.splitlines()))  # the variant's row too
            with self.assertRaisesRegex(ValueError, 'no colours'):
                poses.spec(bake, root / 'check2', stock(root / 'stock2'), [root / 'srn_body.hak'], look=look, colours={'cloth1': 4})

    def test_a_short_run_takes_only_the_poses_and_views_named(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            document, layout = poses.spec(baked(root / 'bake'), root / 'check', stock(root / 'stock'), [root / 'srn_body.hak'],
                                          cast=['standing', 'talking'], views=['front', 'head side', 'waist side'])
            self.assertEqual([actor['label'] for actor in document['actors']], ['standing', 'talking'])
            self.assertEqual(layout['columns'], 3)
            self.assertEqual(layout['labels'][:3], ['standing, front', 'standing, head side', 'standing, waist side'])
            self.assertEqual(document['shots'][1]['height'], poses.PRESETS['head']['heights']['standing'])
            with self.assertRaisesRegex(ValueError, 'Views are'):
                poses.spec(baked(root / 'bake2'), root / 'check2', stock(root / 'stock2'), [root / 'srn_body.hak'], views=['nowhere'])

    def test_a_bake_that_cannot_be_worn_is_refused_before_anything_is_written(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            table = stock(root / 'stock')
            cases = [(baked(root / 'raw', compiled=False), {}),  # not compiled
                     (baked(root / 'one', ('chest', 'bicepl')), {}),  # one upper arm only
                     (baked(root / 'ok'), {'without': ['shoulder']}),  # no pads to leave off
                     (root / 'ok', {'preset': 'feet'})]
            for number, (bake_output, options) in enumerate(cases):
                with self.assertRaises(ValueError):
                    poses.spec(bake_output, root / f'check{number}', table, [], **options)
                self.assertFalse((root / f'check{number}').exists())
            partial = root / 'partial'  # a stock table missing: refused before the folder is made
            partial.mkdir()
            (partial / 'parts_chest.2da').write_bytes((table / 'parts_chest.2da').read_bytes())
            with self.assertRaises(OSError):
                poses.spec(root / 'ok', root / 'check-partial', partial, [])
            self.assertFalse((root / 'check-partial').exists())
            (root / 'used').mkdir()
            with self.assertRaises(ValueError):  # a fresh folder only
                poses.spec(root / 'ok', root / 'used', table, [])

    def test_the_entries_are_valid_registry_parts(self):
        checked = poses.entries(['chest', 'bicep'], 332, 2)
        self.assertEqual(sorted((part['slot'], part['number'], part['genderedCut']) for part in checked), [('bicep', 332, False), ('chest', 332, True)])
        self.assertTrue(all(set(part['tiers']) == set(registry.SLOT_JOINTS[part['slot']]) for part in checked))
        # A bake at its registry number, the one a publication takes, is checked as its family's: 6020 is security's.
        family = poses.entries(['chest', 'bicep'], 6020, 2)
        self.assertTrue(all(part['families'] == ['security'] and part['set'] == part['group'] == 'ak-poses' for part in family))
        self.assertTrue(all('set' not in part and part['families'] == ['accessory'] for part in poses.entries(['chest'], 1200, 2) + checked))

    @mock.patch.dict(os.environ, {'SRN_CLIENT_LIMIT': '1'})
    def test_waiting_for_the_client_needs_it_closed_twice_running(self):
        seen = iter([[7], [], [8], [], []])
        with mock.patch.object(client, 'running', lambda: next(seen)), mock.patch.object(client.time, 'sleep', lambda seconds: None):
            client.wait_free(100.0)
        self.assertEqual(list(seen), [])
        slept = []
        with mock.patch.object(client, 'running', lambda: []), mock.patch.object(client.time, 'sleep', slept.append):
            client.wait_free(3.0)  # a wait shorter than a poll: no client, so it is free once checked twice
        self.assertTrue(len(slept) == 1 and slept[0] <= 3.0)
        clock = iter(range(0, 1000, 5))
        with mock.patch.object(client, 'running', lambda: [7]), mock.patch.object(client.time, 'sleep', lambda seconds: None), \
                mock.patch.object(client.time, 'monotonic', lambda: float(next(clock))):
            with self.assertRaises(ValueError):  # another session's client is never closed
                client.wait_free(30.0)


if __name__ == '__main__':
    unittest.main()
