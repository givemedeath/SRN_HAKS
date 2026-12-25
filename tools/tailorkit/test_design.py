"""An outfit's design document (`design`): read, checked and filled with its kinds' defaults."""
import copy
import json
import tempfile
import unittest
import unittest.mock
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
                       lambda d: d['garments']['belt'].update(kind='leather belt', pieces=['reader']),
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
                       lambda d: d.update(look='docs/armorkit/looks/nobody.json'),
                       lambda d: d.update(look=5),
                       lambda d: d.update(look=str(design.REPO / d['look'])),
                       lambda d: d['garments']['shirt']['sleeve'].update(to=0.2),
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

    def test_the_inside_of_the_collar_behind_an_open_neck_is_not_bared(self):
        marks = {'x': 0.0, 'y': 0.0, 'neck': np.array([0, -0.02, 1.5]), 'waist': np.array([0, 0, 1.0]), 'tall': 0.5, 'centre': np.array([0, 0, 1.25]),
                 'arms': [np.array([-0.2, 0, 1.4]), np.array([0.2, 0, 1.4])], 'shirt': {**design.DEFAULTS['shirt']['work shirt'], 'neck': 'open'}}
        points = np.stack([np.linspace(0.0, 0.06, 13), np.full(13, -0.08), np.linspace(1.47, 1.52, 13)], axis=1)
        _, layer, _ = tailor.paint('chest', points, np.full(13, tailor.ROLES.index('collar')), np.tile([0.0, 1.0, 0.0], (13, 1)), marks)
        self.assertEqual(set(layer.tolist()), {export.LAYERS['leather1']})

    def test_an_open_necks_lapels_are_not_drawn_on_a_hood(self):
        marks = {'x': 0.0, 'y': 0.0, 'neck': np.array([0, 0, 1.5]), 'waist': np.array([0, 0, 1.0]), 'tall': 0.5, 'centre': np.array([0, 0, 1.25]),
                 'arms': [np.array([-0.2, 0, 1.4]), np.array([0.2, 0, 1.4])]}
        points = np.stack([np.linspace(0.0, 0.08, 17), np.full(17, 0.1), np.full(17, 1.48)], axis=1)
        roles, normals = np.full(17, tailor.ROLES.index('hood')), np.tile([0.0, 1.0, 0.0], (17, 1))
        shades = [tailor.paint('chest', points, roles, normals, {**marks, 'shirt': {**design.DEFAULTS['shirt']['work shirt'], 'neck': neck}})[0]
                  for neck in ('buttoned', 'open')]
        self.assertEqual(shades[0].tolist(), shades[1].tolist())

    def test_skin_in_an_open_neck_takes_the_bodys_own_shade_under_it(self):
        grid = np.array([[x, y, 0.0] for y in np.linspace(0, 1, 4) for x in np.linspace(0, 1, 4)])
        faces = np.array([tri for r in range(3) for c in range(3) for k in [r * 4 + c] for tri in ((k, k + 1, k + 5), (k, k + 5, k + 4))])
        tint = np.zeros((4, 4, 2), np.uint8)
        tint[..., 0] = np.arange(16).reshape(4, 4) * 10
        points = np.array([[0.1, 0.9, 0.02], [0.9, 0.1, 0.02], [0.1, 0.9, 0.02], [0.1, 0.9, 0.02]])
        skin, cloth = export.LAYERS['skin'], export.LAYERS['cloth1']
        shades = tailor.skin_shades(points, np.full(4, 7), np.array([skin, skin, cloth, skin]), np.array([True, True, True, False]),
                                    {'v': grid, 'f': faces, 'uv': grid[:, :2], 'tint': tint})
        self.assertEqual(shades.tolist(), [120, 30, 7, 7])  # the last row's first texel, the first row's last; cloth and uncovered as they were

    def test_unread_vertices_are_shaded_as_what_is_beside_them(self):
        points = np.array([[0, 0, 0.0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, 0]])  # the last at the first's place, a seam's
        eased = tailor.eased_in(np.array([0.4, 0.4, 1.0, 1.0, 1.0]), np.array([[0, 1, 2], [1, 3, 2]]), np.array([2, 3, 4]), points)
        np.testing.assert_allclose(eased, 0.4, atol=1e-3)

    def test_a_sleeve_cut_at_a_point_of_the_body_is_moved_to_a_clean_loop(self):
        turn = np.arange(6) * np.pi / 3
        ring = lambda z: [[np.cos(a), np.sin(a), z] for a in turn]
        tube = np.array(ring(0.0) + ring(0.1) + ring(0.2) + [[0, 0, 0], [0, 0, 0.2]])
        tube[6, 2] += 0.0000001  # one point a hair past the plane: the cut's points round it fall together
        faces = np.array([tri for r in (0, 6) for k in range(6) for j in [(k + 1) % 6] for tri in ((r + k, r + j, r + j + 6), (r + k, r + j + 6, r + k + 6))]
                         + [tri for k in range(6) for j in [(k + 1) % 6] for tri in ((18, j, k), (19, 12 + k, 12 + j))])
        columns, at, up = np.zeros((20, 1)), np.array([0, 0, 0.1]), np.array([0, 0, 1.0])
        v, _, near, _ = tailor.clipped(tube, faces, columns, at, up)
        with self.assertRaises(ValueError):
            tailor.loops(v, near)
        for kept in ('near', 'far'):
            v, _, near, far, rim = tailor.cut_round(tube, faces, columns, at, up, kept, 'a tube')
            self.assertGreaterEqual(len(rim), 6)
            self.assertLess(np.ptp(v[rim][:, 2]), 0.0031)
        with self.assertRaisesRegex(ValueError, 'one clean loop'):
            tailor.cut_round(tube, faces, columns, np.array([0, 0, 5.0]), up, 'far', 'a tube')

    def test_an_outfit_is_not_built_at_one_of_its_variants_numbers(self):
        with self.assertRaisesRegex(ValueError, '4021'):
            tailor.run('unused', 'unused', 'unused', 4021, 'unused', designed=design.load('street-vendor'))

    def test_the_digest_changes_with_the_design(self):
        document = vendor()
        before = design.digest(design.validate(document))
        self.assertEqual(before, design.digest(design.load('street-vendor')))
        document['garments']['apron']['dirt'] = 0.5
        self.assertNotEqual(design.digest(design.validate(document)), before)

    def test_the_office_workers_design_is_read_and_built_whole(self):
        loaded = design.load('office')
        garments = loaded['garments']
        self.assertEqual((loaded['number'], loaded['wear'], garments['shirt']['kind'], garments['shirt']['tie'], garments['trousers'], garments['feet']['kind']),
                         (5010, 0.3, 'dress shirt', 'loose', {'kind': 'dress trousers', 'crease': True}, 'derby shoes'))
        self.assertIsNone(garments['apron'])
        self.assertEqual(garments['belt'], {'kind': 'leather belt', 'pieces': []})
        self.assertEqual(tailor.unbuilt_settings(loaded), [])

    def test_only_a_plain_leather_belt_is_worn_without_an_apron_and_no_tie_under_one(self):
        document = json.loads((design.DESIGNS / 'office.json').read_text(encoding='utf-8'))
        document['garments']['belt'] = {'kind': 'leather belt', 'pieces': ['towel']}
        self.assertTrue(any('no apron under it' in reason for reason in tailor.unbuilt_settings(design.validate(document))))
        document['garments']['belt'] = None  # no belt part at all
        document['variants'] = []  # nor its shoulder bag, which is worn with the belt
        self.assertEqual(tailor.unbuilt_settings(design.validate(document)), [])
        document['garments'].update(apron={'kind': 'bib apron'}, belt=None)
        unbuilt = tailor.unbuilt_settings(design.validate(document))
        for said in ('an apron without its belt', 'a tie under an apron'):
            self.assertTrue(any(said in reason for reason in unbuilt), (said, unbuilt))

    def test_a_dress_shirt_takes_a_tie_or_none_and_no_work_shirts_trim(self):
        document = json.loads((design.DESIGNS / 'office.json').read_text(encoding='utf-8'))
        document['garments']['shirt']['tie'] = None
        self.assertIsNone(design.validate(document)['garments']['shirt']['tie'])
        for change in ({'tie': 'bow'}, {'hood': True}, {'stripe': None}):
            broken = copy.deepcopy(document)
            broken['garments']['shirt'].update(change)
            with self.assertRaises(ValueError, msg=change):
                design.validate(broken)
        with self.assertRaises(ValueError):  # a work shirt has no tie
            worn = vendor()
            worn['garments']['shirt']['tie'] = 'neat'
            design.validate(worn)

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

    def test_a_kept_design_is_of_the_model_its_file_is_named_for(self):
        document = vendor()
        with tempfile.TemporaryDirectory() as work, unittest.mock.patch.object(design, 'DESIGNS', Path(work).resolve()):
            (Path(work) / 'barista.json').write_text(json.dumps(document), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'street-vendor, not barista'):
                design.load('barista')

    def test_the_office_worker_has_a_blazer_and_its_belt_with_a_shoulder_bag(self):
        loaded = design.load('office')
        self.assertEqual(loaded['garments']['robe'], [{'number': 5010, 'kind': 'blazer', 'open': True}])
        self.assertEqual([(v['name'], v['number'], v['bag'], v['belt']) for v in loaded['variants']], [('shoulder bag', 5011, True, True)])
        self.assertFalse(any(v['bag'] for v in design.load('street-vendor')['variants']))
        self.assertEqual(tailor.unbuilt_settings(loaded), [])

    def test_a_shoulder_bag_is_worn_with_the_belt_and_never_over_an_apron(self):
        document = json.loads((design.DESIGNS / 'office.json').read_text(encoding='utf-8'))
        for change in (lambda d: d['variants'][0].update(dirt=0.5), lambda d: d['variants'][0].update(belt=False), lambda d: d['variants'][0].update(coated=True),
                       lambda d: d['garments'].update(belt=None), lambda d: d['variants'][0].update(bag=False), lambda d: d['variants'][0].update(bag='yes')):
            broken = copy.deepcopy(document)
            change(broken)
            with self.assertRaises(ValueError):
                design.validate(broken)
        aproned = vendor()
        aproned['variants'][0]['bag'] = True
        with self.assertRaises(ValueError):
            design.validate(aproned)


class JacketCutTest(unittest.TestCase):
    def _args(self, **given):
        import argparse
        return argparse.Namespace(**{'kind': None, 'open': False, 'model': None, 'over_number': None, 'trim': None, 'sign': None, 'design': None, 'number': 4020, 'wear': None, **given})

    def test_a_jacket_is_worn_as_its_design_is(self):
        from tools.tailorkit.__main__ import jacket_wear
        for model in ('gang-koshari', 'gang-angels'):
            designed = design.load(model)
            self.assertNotEqual(designed['wear'], 0.5)
            self.assertEqual(jacket_wear(self._args(design=model, number=designed['garments']['robe'][0]['number'])), designed['wear'])  # as `build` and `pads` take it
            self.assertEqual(jacket_wear(self._args(design=model, number=designed['garments']['robe'][0]['number'], wear=0.2)), 0.2)
        self.assertEqual(jacket_wear(self._args()), 0.5)  # without a design, as it has always been: the published coats' recipes
        self.assertEqual(jacket_wear(self._args(kind='blazer', model='office', number=5010)), 0.5)
        self.assertEqual(design.load('office')['wear'], 0.3)
        self.assertEqual(jacket_wear(self._args(design='office', number=5010)), 0.5)  # the published blazer stays as it was published
        self.assertEqual(jacket_wear(self._args(design='street-vendor', number=4020)), design.load('street-vendor')['wear'])

    def test_a_jacket_is_built_as_its_designs_robe_says(self):
        from tools.tailorkit.__main__ import jacket_cut
        angels = design.load('gang-angels')
        robe = angels['garments']['robe'][0]
        self.assertEqual((robe['trim'], robe['sign']), ('piping', 'winged a'))  # not the Koshari's, which the flags' defaults build
        self.assertEqual(jacket_cut(self._args(design='gang-angels', number=robe['number'])),
                         ('street jacket', robe['open'], {'trim': 'piping', 'sign': 'winged a'}, 'gang-angels', angels['number']))
        same = self._args(design='gang-angels', number=robe['number'], kind='street jacket', trim='piping', sign='winged a', open=robe['open'], model='gang-angels')
        self.assertEqual(jacket_cut(same)[2], {'trim': 'piping', 'sign': 'winged a'})
        for flag, value in (('trim', 'woven'), ('sign', 'sun sign'), ('kind', 'blazer'), ('model', 'gang-koshari'), ('over_number', 4020)):
            with self.assertRaisesRegex(ValueError, 'not built as its design says'):
                jacket_cut(self._args(design='gang-angels', number=robe['number'], **{flag: value}))
        with self.assertRaisesRegex(ValueError, 'no robe 9999'):
            jacket_cut(self._args(design='gang-angels', number=9999))
        office = design.load('office')
        self.assertEqual(jacket_cut(self._args(design='office', number=office['garments']['robe'][0]['number'])),
                         ('blazer', office['garments']['robe'][0]['open'], {}, 'office', office['number']))

    def test_without_a_design_the_flags_say_it_as_they_did(self):
        from tools.tailorkit.__main__ import jacket_cut
        self.assertEqual(jacket_cut(self._args()), ('puffer jacket', False, {}, 'street-vendor', 4020))
        self.assertEqual(jacket_cut(self._args(open=True, number=4021)), ('puffer jacket', True, {}, 'street-vendor', 4020))
        self.assertEqual(jacket_cut(self._args(kind='blazer', model='office', open=True, number=5010, over_number=5010)), ('blazer', True, {}, 'office', 5010))
        self.assertEqual(jacket_cut(self._args(kind='street jacket', model='gang-koshari', trim='piping')), ('street jacket', False, {'trim': 'piping'}, 'gang-koshari', None))


if __name__ == '__main__':
    unittest.main()
