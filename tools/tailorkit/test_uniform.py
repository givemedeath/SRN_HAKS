"""Uniform shirts, tees and hoodies, long sleeves, uniform and street trousers, sneakers and glow (2026-12-22)."""
import copy
import tempfile
import unittest
from pathlib import Path

import numpy as np

from tools.armorkit import export
from tools.tailorkit import boot, design, tailor

L = export.LAYERS
SHELL = tailor.ROLES.index('shell')
NECK, WAIST = 1.00 + tailor.BUILD[1], 1.00  # the Human male's build: the details at their measures
MARKS = {'neck': np.array([0.0, 0.0, NECK]), 'waist': np.array([0.0, 0.0, WAIST]), 'x': 0.0, 'y': 0.0, 'tall': NECK - WAIST,
         'centre': np.array([0.0, 0.0, 1.2]), 'arms': [np.array([-tailor.BUILD[0], 0.0, 1.40]), np.array([tailor.BUILD[0], 0.0, 1.40])]}


def _shirt(kind, **settings):
    return {'kind': kind, **copy.deepcopy(design.DEFAULTS['shirt'][kind]), **settings}


def _chest(cut, front=True, step=0.004, marks=None):
    """(points, layer, shade) of a chest's front or back painted flat: a sheet 12 cm before or behind the body's middle."""
    x, z = np.meshgrid(np.arange(-0.17, 0.1701, step), np.arange(WAIST + 0.002, NECK - 0.002, step), indexing='ij')
    side = 1.0 if front else -1.0
    points = np.stack([x.ravel(), np.full(x.size, 0.12 * side), z.ravel()], axis=1)
    normals = np.tile([0.0, side, 0.0], (len(points), 1))
    shade, layer, _ = tailor.paint('chest', points, np.full(len(points), SHELL), normals, {**(marks or MARKS), 'shirt': cut}, wear=0.0)
    return points, layer, shade


def _at(points, layer, x, below):
    return int(layer[np.argmin(np.hypot(points[:, 0] - x, points[:, 2] - (NECK - below)))])


class UniformShirtTest(unittest.TestCase):
    def test_a_zip_has_teeth_down_the_middle_and_no_buttons(self):
        points, layer, _ = _chest(_shirt('uniform shirt', zip=True, pocket=None, stripe=None))
        middle = np.abs(points[:, 0]) < 0.002
        self.assertGreater((layer[middle] == L['metal1']).mean(), 0.3)
        self.assertFalse((layer[np.abs(points[:, 0]) > 0.006] == L['metal1']).any())  # no button's rim beside the teeth

    def test_buttons_without_a_zip_are_as_a_work_shirts(self):
        ours = _chest(_shirt('uniform shirt', pocket='left', stripe=None, patch=None))
        theirs = _chest(_shirt('work shirt', stripe=None, patch=None))
        np.testing.assert_array_equal(ours[1], theirs[1])
        np.testing.assert_array_equal(ours[2], theirs[2])

    def test_a_pocket_on_both_sides_mirrors_the_left_one(self):
        points, layer, shade = _chest(_shirt('uniform shirt', pocket='both', stripe=None))
        left, right = points[:, 0] < -0.03, points[:, 0] > 0.03
        self.assertEqual(int((layer[left] == L['leather1']).sum()), int((layer[right] == L['leather1']).sum()))
        one = _chest(_shirt('uniform shirt', pocket='left', stripe=None))[1]
        self.assertFalse((one[right] == L['leather1']).any())

    def test_a_name_tape_is_in_the_stripes_channel_over_the_right_pocket(self):
        cut = _shirt('uniform shirt', name=True, stripe=None)
        points, layer, _ = _chest(cut)
        low = tailor.POCKET['top'] * MARKS['tall'] - tailor.NAME[2]
        self.assertEqual(_at(points, layer, -tailor.POCKET['x'], low - tailor.NAME[1] / 2), L['cloth2'])
        self.assertNotEqual(_at(points, layer, tailor.POCKET['x'], low - tailor.NAME[1] / 2), L['cloth2'])

    def test_a_badge_is_metal_over_the_left_pocket(self):
        points, layer, _ = _chest(_shirt('uniform shirt', badge=True, stripe=None))
        self.assertEqual(_at(points, layer, tailor.POCKET['x'], tailor.POCKET['top'] * MARKS['tall'] - tailor.SHIELD[2]), L['metal1'])

    def test_a_high_visibility_vest_leaves_the_shirt_at_the_neck_the_shoulders_and_the_waist(self):
        points, layer, shade = _chest(_shirt('uniform shirt', vest='hi-vis', stripe=None, pocket=None))
        made = tailor.VESTS['hi-vis']
        self.assertEqual(_at(points, layer, 0.03, 0.22), L['leather2'])  # the vest
        self.assertEqual(_at(points, layer, made['bands'][0], 0.22), L['cloth2'])  # a band over the shoulder
        self.assertEqual(_at(points, layer, 0.03, made['bands'][1] * MARKS['tall']), L['cloth2'])  # the band round the chest
        self.assertEqual(_at(points, layer, 0.03, 0.06), L['cloth1'])  # in the V
        self.assertEqual(_at(points, layer, 0.12, MARKS['tall'] - 0.01), L['cloth1'])  # over the waist
        near = np.linalg.norm(points - MARKS['arms'][1], axis=1) < made['armhole'] - 0.01
        self.assertFalse(np.isin(layer[near], [L['leather2'], L['cloth2']]).any())
        self.assertFalse((layer == L['metal2']).any())  # its bands are no metal: the client drew a metal channel near black
        self.assertGreater(shade[layer == L['leather2']].mean(), 190)  # bright whatever the shirt under it

    def test_a_cut_off_hangs_open_and_carries_its_patch_behind(self):
        cut = _shirt('tee', vest='cut-off', stripe=None, patch=None)
        points, layer, _ = _chest(cut)
        made = tailor.VESTS['cut-off']
        self.assertEqual(_at(points, layer, 0.0, 0.40), L['cloth1'])  # the shirt between its fronts
        self.assertEqual(_at(points, layer, made['open'] + 0.04, 0.38), L['cloth2'])
        self.assertTrue((layer == L['metal1']).any())  # studs
        self.assertFalse((layer == L['metal2']).any())  # nothing of the patch before
        behind, back, _ = _chest(cut, front=False)
        mid = tailor.PATCH_BACK[0] * MARKS['tall']
        self.assertEqual(_at(behind, back, 0.0, mid), L['metal2'])  # the diamond's middle
        self.assertEqual(_at(behind, back, 0.0, mid - (tailor.PATCH_BACK[3] + tailor.PATCH_BACK[4] / 2) / 0.9), L['metal2'])  # a rocker
        self.assertEqual(_at(behind, back, 0.0, mid + 0.5 * tailor.PATCH_BACK[2]), L['cloth2'])  # between its rings

    def test_a_tee_has_no_strip_and_a_hoodie_a_pouch(self):
        points, layer, shade = _chest(_shirt('tee', stripe=None, patch=None))
        self.assertTrue((layer == L['cloth1']).all())
        plain = _chest(_shirt('hoodie', stripe=None, patch=None, pouch=False))
        pouched = _chest(_shirt('hoodie', stripe=None, patch=None, pouch=True))
        changed = plain[2] != pouched[2]
        below = NECK - plain[0][:, 2]
        self.assertTrue((below[changed] > tailor.POUCH[0] * MARKS['tall']).any())  # the pouch
        self.assertTrue((pouched[1][changed & (below < tailor.CORD[1])] == L['leather1']).all())  # and its drawstrings, in the trim


class LongSleeveTest(unittest.TestCase):
    LINE = (np.array([0.3, 0.0, 1.20]), np.array([0.3, 0.0, 0.95]))

    def _forearm(self, **sleeves):
        turn, z = np.meshgrid(np.linspace(-np.pi, np.pi, 240, endpoint=False), np.arange(0.952, 1.199, 0.003), indexing='ij')
        ring = np.stack([np.cos(turn.ravel()), np.sin(turn.ravel()), 0 * turn.ravel()], axis=1)
        points = np.array([0.3, 0.0, 0.0]) + 0.04 * ring + np.outer(z.ravel(), [0.0, 0.0, 1.0])
        marks = {'shirt': _shirt('uniform shirt'), 'forearms': {'kind': 'shirt sleeves', **design.DEFAULTS['forearms']['shirt sleeves'], **sleeves}}
        shade, layer, _ = tailor.paint_sleeve('forer', points, np.full(len(points), SHELL), ring, self.LINE, marks, wear=0.0)
        return points, layer

    def test_a_knit_shirts_forearm_is_of_its_own_cloth(self):
        turn, z = np.meshgrid(np.linspace(-np.pi, np.pi, 240, endpoint=False), np.arange(1.03, 1.17, 0.003), indexing='ij')  # between the elbow's creases and the cuff's
        ring = np.stack([np.cos(turn.ravel()), np.sin(turn.ravel()), 0 * turn.ravel()], axis=1)
        points = np.array([0.3, 0.0, 0.0]) + 0.04 * ring + np.outer(z.ravel(), [0.0, 0.0, 1.0])
        sleeves = {'kind': 'shirt sleeves', **design.DEFAULTS['forearms']['shirt sleeves'], 'cuff': 'elastic'}
        relief = lambda kind: tailor.paint_sleeve('forer', points, np.full(len(points), SHELL), ring, self.LINE, {'shirt': _shirt(kind), 'forearms': sleeves}, wear=0.0)[2]
        weave = lambda kind: float(np.std(relief(kind) - relief('dress shirt')))  # what is left of it over a poplin's
        self.assertLess(weave('hoodie'), 0.5 * weave('uniform shirt'))  # a fleece, as its chest and upper sleeve are drawn: not a work shirt's twill
        self.assertEqual(weave('hoodie'), weave('tee'))

    def test_a_buttoned_cuff_is_trim_closed_by_one_button(self):
        points, layer = self._forearm()
        to_wrist = points[:, 2] - 0.95
        self.assertTrue((layer[to_wrist < tailor.LONG_CUFF['buttoned'] - 0.004][layer[to_wrist < tailor.LONG_CUFF['buttoned'] - 0.004] != L['metal1']] == L['leather1']).all())
        self.assertTrue((layer[to_wrist > tailor.LONG_CUFF['buttoned'] + 0.004] == L['cloth1']).all())
        button = points[layer == L['metal1']]
        self.assertTrue(len(button) and np.ptp(button, axis=0).max() < 3 * tailor.BUTTON)

    def test_an_elastic_cuff_has_no_button_and_a_band_is_in_the_second_cloth(self):
        points, layer = self._forearm(cuff='elastic', band=True)
        self.assertFalse((layer == L['metal1']).any())
        down = 1.20 - points[:, 2]
        banded = (down > tailor.LONG_BAND[0] * 0.25 + 0.004) & (down < tailor.LONG_BAND[0] * 0.25 + tailor.LONG_BAND[1] - 0.004)
        self.assertTrue((layer[banded] == L['cloth2']).all())
        self.assertFalse((self._forearm(cuff='elastic')[1] == L['cloth2']).any())

    def test_a_long_sleeve_is_asked_for_in_all_three_places(self):
        made = design.load('executive')
        self.assertEqual(tailor.unbuilt_settings(made), [])
        for change in (lambda g: g['shirt']['sleeve'].update(to=0.9), lambda g: g['shirt']['sleeve'].update(end='rolled'),
                       lambda g: g.update(forearms={'kind': 'bare'})):
            other = copy.deepcopy(made)
            change(other['garments'])
            self.assertTrue(any('long sleeve' in reason for reason in tailor.unbuilt_settings(other)))

    def test_gloves_go_on_bare_arms_and_on_long_sleeves(self):
        made = design.load('executive')
        for forearms, hands in (({'kind': 'bare'}, 'gloves'), (made['garments']['forearms'], 'gloves')):
            other = copy.deepcopy(made)
            other['garments'].update(forearms=forearms, hands={'kind': hands})
            if forearms['kind'] == 'bare':
                other['garments']['shirt']['sleeve'] = {'to': 0.45, 'end': 'cuff'}
            self.assertEqual(tailor.unbuilt_settings(other), [])


class TrousersTest(unittest.TestCase):
    LEGS = {side: {'hip': np.array([out * 0.1, 0.0, 0.95]), 'knee': np.array([out * 0.1, 0.0, 0.52]), 'ankle': np.array([out * 0.1, 0.0, 0.10]), 'out': out,
                   'ground': 0.0, 'size': 1.0, 'rise': 1.0, 'slab': None, 'foot': np.array([out * 0.1, 0.05, 0.05])} for side, out in (('l', -1.0), ('r', 1.0))}

    def _leg(self, token, cut, radius=0.07):
        leg = self.LEGS[token[-1]]
        top, bottom = (leg['hip'], leg['knee']) if token.startswith('leg') else (leg['knee'], leg['ankle'])
        turn, z = np.meshgrid(np.linspace(-np.pi, np.pi, 300, endpoint=False), np.arange(bottom[2] + 0.004, top[2] - 0.004, 0.003), indexing='ij')
        ring = np.stack([np.cos(turn.ravel()), np.sin(turn.ravel()), 0 * turn.ravel()], axis=1)
        points = np.array([top[0], 0.0, 0.0]) + radius * ring + np.outer(z.ravel(), [0.0, 0.0, 1.0])
        marks = {**MARKS, 'trousers': {'kind': cut.pop('kind'), **cut}}
        shade, layer, _ = tailor.paint_trousers(token, points, np.full(len(points), SHELL), ring, marks, self.LEGS, wear=0.0)
        return points, ring, layer

    def test_reflective_bands_go_round_the_shin(self):
        points, _, layer = self._leg('shinr', {'kind': 'uniform trousers', 'cargo': True, 'bands': True, 'knee_pads': False, 'check': False})
        up = points[:, 2] - 0.10
        for low in tailor.BANDS[:2]:
            self.assertTrue((layer[(up > low + 0.004) & (up < low + tailor.BANDS[2] - 0.004)] == L['leather1']).all())
        self.assertFalse((layer[up > tailor.BANDS[1] + tailor.BANDS[2] + 0.004] == L['leather1']).any())
        self.assertFalse((layer == L['metal2']).any())
        self.assertFalse((self._leg('shinr', {'kind': 'uniform trousers', 'cargo': True, 'bands': False, 'knee_pads': False, 'check': False})[2] == L['leather1']).any())

    def test_a_knee_pad_is_on_the_knees_front_with_straps_behind(self):
        points, normals, layer = self._leg('legl', {'kind': 'uniform trousers', 'cargo': False, 'bands': False, 'knee_pads': True, 'check': False})
        pad = layer == L['leather2']
        self.assertTrue(pad[normals[:, 1] > 0.9].any() and pad[normals[:, 1] < -0.9].any())
        self.assertLess(points[pad][:, 2].max(), 0.52 + 0.12)

    def test_no_cargo_pocket_without_one(self):
        with_one = self._leg('legr', {'kind': 'uniform trousers', 'cargo': True, 'bands': False, 'knee_pads': False, 'check': False})[2]
        without = self._leg('legr', {'kind': 'uniform trousers', 'cargo': False, 'bands': False, 'knee_pads': False, 'check': False})[2]
        self.assertTrue((with_one == L['metal1']).any())  # its flap's snap
        self.assertFalse((without == L['metal1']).any())

    def test_a_gangers_stripe_runs_down_the_outside_and_its_bandana_round_the_right_thigh(self):
        street = {'kind': 'street trousers', 'cargo': False, 'knee_pads': False, 'stripe': True, 'bandana': True, 'chain': False}
        points, normals, layer = self._leg('legr', dict(street))
        striped = layer == L['leather1']
        self.assertTrue(striped.any() and (normals[striped][:, 0] > 0.9).all())
        up = points[:, 2] - 0.52
        tied = (up > tailor.BANDANA[0] + 0.004) & (up < tailor.BANDANA[0] + tailor.BANDANA[1] - 0.004) & ~striped
        self.assertTrue((layer[tied] == L['cloth1']).all())
        self.assertFalse((self._leg('legl', dict(street))[2] == L['cloth1']).any())  # the left thigh has none

    def test_flames_lick_up_a_leg_and_patches_are_sewn_on_its_front(self):
        street = {'kind': 'street trousers', 'cargo': False, 'knee_pads': False, 'stripe': False, 'bandana': False, 'chain': False}
        plain = self._leg('legr', dict(street))[2]
        points, normals, layer = self._leg('legr', {**street, 'flames': True})
        aflame = layer == L['leather1']
        up = points[:, 2] - 0.52
        self.assertTrue(aflame.any() and not (plain == L['leather1']).any())
        self.assertGreater(up[aflame].min(), tailor.FLAMES[0] - 1e-6)
        self.assertLess(up[aflame].max(), tailor.FLAMES[0] + tailor.FLAMES[1] + 1.45 * tailor.FLAMES[2])
        self.assertTrue(len(np.unique(np.round(np.arctan2(normals[aflame][:, 1], normals[aflame][:, 0]), 1))) > 20)  # all round the leg
        shin = self._leg('shinr', {**street, 'flames': True})
        self.assertLess((shin[0][shin[2] == L['leather1']][:, 2] - 0.10).min(), 0.03)  # from the hem
        for token in ('legl', 'legr', 'shinl', 'shinr'):
            points, normals, layer = self._leg(token, {**street, 'patches': True})
            patch = layer != self._leg(token, dict(street))[2]
            self.assertTrue(patch.any() and (normals[patch][:, 1] > 0.0).all(), token)
            self.assertEqual(len(set(layer[patch])), 1, token)
            self.assertIn(set(layer[patch]).pop(), (L['cloth1'], L['leather1']), token)
        torn, whole = self._leg('legl', {**street, 'torn': True})[2], self._leg('legl', dict(street))[2]
        seen = torn == L['skin']  # the wearer's leg in each rip; the rest is the cloth's own
        self.assertTrue(0.01 < seen.mean() < 0.2)
        np.testing.assert_array_equal(torn[~seen], whole[~seen])

    def test_work_trousers_are_painted_as_before(self):
        plain = self._leg('legr', {'kind': 'work trousers'})[2]
        uniform = self._leg('legr', {'kind': 'uniform trousers', 'cargo': True, 'bands': False, 'knee_pads': False, 'check': False})[2]
        np.testing.assert_array_equal(plain, uniform)


class SneakerTest(unittest.TestCase):
    def test_a_sneaker_is_lower_than_the_boot_on_a_thicker_sole_than_the_derby(self):
        style = lambda name, key: boot.STYLES[name].get(key, getattr(boot, key))
        self.assertLess(style('sneakers', 'TOP'), style('work boots', 'TOP'))
        self.assertGreater(style('sneakers', 'SLAB'), style('derby shoes', 'SLAB'))


class BuildTest(unittest.TestCase):
    NARROW = {**MARKS, 'arms': [np.array([-0.6 * tailor.BUILD[0], 0.0, 1.40]), np.array([0.6 * tailor.BUILD[0], 0.0, 1.40])]}

    def test_a_vests_bands_are_as_far_apart_as_the_shoulders_allow(self):
        cut = _shirt('uniform shirt', vest='hi-vis', stripe=None, pocket=None)
        at = tailor.VESTS['hi-vis']['bands'][0]
        wide, narrow = _chest(cut), _chest(cut, marks=self.NARROW)
        self.assertEqual(_at(wide[0], wide[1], at, 0.22), L['cloth2'])
        self.assertEqual(_at(narrow[0], narrow[1], at, 0.22), L['leather2'])  # the vest's own cloth: her band lies nearer the middle
        self.assertEqual(_at(narrow[0], narrow[1], 0.6 * at, 0.22), L['cloth2'])

    def test_a_published_kinds_pocket_stays_where_it_was(self):
        cut = _shirt('work shirt', stripe=None, patch=None)
        np.testing.assert_array_equal(_chest(cut)[1], _chest(cut, marks=self.NARROW)[1])


class ShouldersTest(unittest.TestCase):
    def test_every_kind_but_the_work_shirt_has_its_shoulders_carried_over_its_sleeves(self):
        self.assertEqual(set(design.DEFAULTS['shirt']) - set(tailor.YOKED), {'work shirt'})


class GlowTest(unittest.TestCase):
    def _design(self, glow):
        document = {key: value for key, value in design.load('executive').items()}
        return design.validate({**document, 'glow': glow})

    def test_a_design_lights_a_channel_of_a_part(self):
        self.assertEqual(self._design({'colour': [1.0, 0.2, 0.7], 'channels': {'chest': 'metal2'}})['glow']['channels'], {'chest': 'metal2'})
        for wrong in ({'colour': [1.0, 0.2], 'channels': {'chest': 'metal2'}}, {'colour': [1.0, 0.2, 2.0], 'channels': {'chest': 'metal2'}},
                      {'colour': [1.0, 0.2, 0.7], 'channels': {'belt': 'metal2'}}, {'colour': [1.0, 0.2, 0.7], 'channels': {'chest': 'skin'}},
                      {'colour': [1.0, 0.2, 0.7], 'channels': {}}):
            with self.assertRaises(ValueError):
                self._design(wrong)

    def test_a_lit_part_is_written_with_its_illumination_map_bound(self):
        side = 8
        laid = {'v': np.array([[0.0, 0, 0], [0.1, 0, 0], [0, 0.1, 0]]), 'f': np.array([[0, 1, 2]]), 'uv': np.array([[0.0, 0], [1, 0], [0, 1]]),
                'n': np.tile([0.0, 0, 1], (3, 1)), 'tint': (np.full((side, side), 128), np.full((side, side), L['cloth1'])),
                'relief': np.tile([0.5, 0.5, 1.0], (side, side, 1)), 'rough': np.full((side, side), 0.8)}
        with tempfile.TemporaryDirectory() as folder:
            for name, lit in (('plain', None), ('lit', np.tile([1.0, 0.0, 0.5], (side, side, 1)))):
                out = Path(folder) / name
                (out / 'ascii').mkdir(parents=True)
                (out / 'resources').mkdir()
                model = tailor.write_part(out / 'ascii', out / 'resources', 'pmh0', 'chest', 4321, {**laid, **({} if lit is None else {'glow': lit})}, {'torso_g': np.eye(4)})
                material = (out / 'resources' / (model + '.mtr')).read_text(encoding='ascii')
                self.assertEqual(f'texture5 {model}i' in material.splitlines(), lit is not None)
                self.assertEqual((out / 'resources' / (model + 'i.tga')).is_file(), lit is not None)


if __name__ == '__main__':
    unittest.main()
