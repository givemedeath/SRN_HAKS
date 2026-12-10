"""An outfit's design document (`design`): read, checked and filled with its kinds' defaults."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from tools.armorkit import export
from tools.tailorkit import design, tailor


def vendor():
    return json.loads((design.DESIGNS / 'street-vendor.json').read_text(encoding='utf-8'))


class DesignTest(unittest.TestCase):
    def test_the_street_vendors_design_is_its_kinds_defaults(self):
        # the defaults are the street vendor as it was built before designs: its design repeats them
        loaded = design.load('street-vendor')
        for name, garment in loaded['garments'].items():
            if garment is None or name == 'robe':
                continue
            self.assertEqual({key: value for key, value in garment.items() if key != 'kind'}, design.DEFAULTS[name][garment['kind']], name)
        self.assertEqual([(v['name'], v['number'], v['belt'], v['coated'], v['dirt']) for v in loaded['variants']],
                         [('dirty apron', 4021, True, False, 1.0), ('apron', 4022, False, False, 0.45), ('splash apron', 4023, False, True, 0.0)])

    def test_what_a_garment_leaves_out_takes_its_kinds_default(self):
        document = vendor()
        document['garments']['shirt'] = {'kind': 'work shirt', 'sleeve': {'to': 0.9}, 'stripe': None}
        shirt = design.validate(document)['garments']['shirt']
        self.assertEqual(shirt['sleeve'], {'to': 0.9, 'end': 'cuff'})
        self.assertIsNone(shirt['stripe'])
        self.assertEqual(shirt['pocket'], 'left')

    def test_an_unknown_kind_setting_or_garment_is_refused(self):
        for change in (lambda d: d['garments'].update(shirt={'kind': 'tunic'}),
                       lambda d: d['garments']['shirt'].update(cufflinks=True),
                       lambda d: d['garments']['shirt']['sleeve'].update(roll=2),
                       lambda d: d['garments']['shirt']['sleeve'].update(end='frayed'),
                       lambda d: d['garments']['apron'].update(pockets=['hip', 'hip']),
                       lambda d: d['garments']['belt'].update(pieces=['sword']),
                       lambda d: d['garments'].update(cape={'kind': 'cape'}),
                       lambda d: d['garments'].pop('trousers'),
                       lambda d: d['garments'].update(trousers=None),
                       lambda d: d['variants'].append({'name': 'twin', 'number': 4021}),
                       lambda d: d['garments']['belt'].update(pieces='towel'),
                       lambda d: d['garments']['apron'].update(material=['leather']),
                       lambda d: d['garments']['apron'].update(bow='no'),
                       lambda d: d['garments']['shirt'].update(sleeve=None),
                       lambda d: d['garments']['shirt']['sleeve'].update(to='long'),
                       lambda d: d['garments']['shirt']['sleeve'].update(to=True),
                       lambda d: d['variants'].append({'name': 'apron', 'number': 4024}),
                       lambda d: d['variants'].append({'name': 'low', 'number': 12}),
                       lambda d: d['variants'][0].update(belt='no'),
                       lambda d: d['garments']['shirt']['sleeve'].update(to=0),
                       lambda d: d['garments']['shirt']['stripe'].update(width=-0.1),
                       lambda d: d['garments']['forearms'].update({'from': 1.5}),
                       lambda d: d['garments']['apron'].update(dirt=5),
                       lambda d: d['variants'][0].update(dirt=5),
                       lambda d: d['garments']['robe'][0].update(number=3),
                       lambda d: d.update(wear=True),
                       lambda d: d.update(variants=None),
                       lambda d: d.update(number=12)):
            document = vendor()
            change(document)
            with self.assertRaises(ValueError):
                design.validate(document)

    def test_the_bartenders_design_is_read(self):
        loaded = design.load('bartender')
        self.assertEqual((loaded['number'], loaded['garments']['apron']['straps'], loaded['garments']['forearms']['kind']), (4010, 'crossback', 'bare'))

    def test_what_tailorkit_does_not_build_yet_is_named(self):
        self.assertEqual(tailor.unbuilt_settings(design.load('street-vendor')), [])
        self.assertEqual(tailor.unbuilt_settings(design.load('bartender')), [])
        document = json.loads((design.DESIGNS / 'bartender.json').read_text(encoding='utf-8'))
        document['garments']['apron']['badge'] = True
        document['garments']['belt'] = {'kind': 'utility belt', 'pieces': ['reader', 'holder', 'bottles', 'towel', 'opener']}
        document['variants'] = [{'name': 'apron', 'number': 4011, 'belt': False}, {'name': 'splash', 'number': 4012, 'coated': True}]
        unbuilt = tailor.unbuilt_settings(design.validate(document))
        for said in ('sauce bottles', 'badge', 'without its bow', 'bottle opener', 'through the holder', 'coated leather'):
            self.assertTrue(any(said in reason for reason in unbuilt), (said, unbuilt))

    def test_an_open_neck_bares_the_chest_but_not_a_hood_over_it(self):
        cut = {**design.DEFAULTS['shirt']['work shirt'], 'neck': 'open'}
        marks = {'x': 0.0, 'y': 0.0, 'neck': np.array([0, 0, 1.5]), 'waist': np.array([0, 0, 1.0]), 'tall': 0.5, 'centre': np.array([0, 0, 1.25]),
                 'arms': [np.array([-0.2, 0, 1.4]), np.array([0.2, 0, 1.4])], 'shirt': cut}
        points, normals = np.tile([0.0, 0.1, 1.42], (2, 1)), np.tile([0.0, 1.0, 0.0], (2, 1))
        _, layer, _ = tailor.paint('chest', points, np.array([tailor.ROLES.index(r) for r in ('shell', 'hood')]), normals, marks)
        self.assertEqual(layer.tolist(), [export.LAYERS['skin'], export.LAYERS['leather2']])

    def test_an_outfit_is_not_built_at_one_of_its_variants_numbers(self):
        with self.assertRaisesRegex(ValueError, '4021'):
            tailor.run('unused', 'unused', 'unused', 4021, 'unused', designed=design.load('street-vendor'))

    def test_the_digest_changes_with_the_design(self):
        document = vendor()
        before = design.digest(design.validate(document))
        self.assertEqual(before, design.digest(design.load('street-vendor')))
        document['garments']['apron']['dirt'] = 0.5
        self.assertNotEqual(design.digest(design.validate(document)), before)

    def test_an_outfit_may_go_without_an_apron_belt_cap_or_robe(self):
        document = vendor()
        document['garments'].update(apron=None, belt=None, neck=None, robe=[])
        document['variants'] = []
        loaded = design.validate(document)
        self.assertIsNone(loaded['garments']['apron'])
        self.assertEqual(loaded['garments']['robe'], [])

    def test_a_design_is_read_by_its_path_or_its_models_name(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / 'other.json'
            document = copy.deepcopy(vendor())
            document['model'] = 'other'
            path.write_text(json.dumps(document), encoding='utf-8')
            self.assertEqual(design.load(path)['model'], 'other')
        self.assertEqual(design.load('street-vendor')['model'], 'street-vendor')


if __name__ == '__main__':
    unittest.main()
