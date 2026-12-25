"""Shoulder pads (2026-12-23): a design's `shoulders`, each pad's pieces over what is worn, and their paint."""
import functools
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from tools.armorkit import export, lanyard
from tools.tailorkit import design, pads
from tools.tailorkit.tailor import joined
from tools.tailorkit.test_bag import trunk

L = export.LAYERS
REPO = Path(__file__).resolve().parents[2]


def _frame(x, y, z):
    frame = np.eye(4)
    frame[:3, 3] = (x, y, z)
    return frame


def _tube(x, radius, low, high, around=32, rings=17):
    vertices, faces = trunk(radius=radius, low=low, high=high, around=around, rings=rings)
    return vertices + np.array([x, 0.0, 0.0]), faces


BONES = {'lbicep_g': _frame(-0.20, 0.0, 1.50), 'rbicep_g': _frame(0.20, 0.0, 1.50), 'lforearm_g': _frame(-0.20, 0.0, 1.20), 'rforearm_g': _frame(0.20, 0.0, 1.20)}
ARMS = {'l': _tube(-0.24, 0.055, 1.15, 1.56), 'r': _tube(0.24, 0.055, 1.15, 1.56)}  # an arm stands out past its joint, as a sleeve does
TORSO = _tube(0.0, 0.19, 1.0, 1.54)
WORN = {side: joined([TORSO, ARMS[side]]) for side in 'lr'}


@functools.lru_cache(maxsize=None)
def _made(style, side='l', strap=True):
    return pads.made(BONES, WORN[side], side, style, ARMS[side], strap=strap)


def _of(f, roles, *names):
    return f[np.isin(roles, [pads.ROLES.index(name) for name in names])]


class DesignTest(unittest.TestCase):
    def test_a_design_names_its_shoulder_pads_style_or_leaves_them_out(self):
        godz = design.load('gang-godz')
        self.assertEqual(godz['garments']['shoulders'], {'kind': 'pads', 'style': 'spiked'})
        self.assertEqual({design.load(name)['garments']['shoulders']['style'] for name in ('gang-angels', 'gang-ghost-riders')}, {'piped', 'fringed'})
        self.assertEqual(set(design.CHOICES['shoulders', 'style']), set(pads.STYLES))
        document = json.loads((design.DESIGNS / 'gang-godz.json').read_text(encoding='utf-8'))
        document['garments']['shoulders'] = {'kind': 'pads', 'style': 'feathered'}
        with self.assertRaisesRegex(ValueError, 'feathered'):
            design.validate(document)
        document['garments']['shoulders'] = None  # none: the same as leaving them out
        self.assertNotIn('shoulders', design.validate(document)['garments'])

    def test_a_design_written_before_shoulders_reads_and_hashes_as_it_did(self):
        pinned = json.loads((REPO / 'docs' / 'tailorkit' / 'coat-baseline-v1.json').read_text(encoding='utf-8'))['designs']
        for name in pinned:
            self.assertNotIn('shoulders', design.load(name)['garments'], name)
        self.assertEqual(design.digest(design.load('office')), pinned['office'])  # as pinned before shoulders existed

    def test_the_pads_command_refuses_a_design_without_shoulders(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, 'no shoulders'):
                pads.run(folder, 'unused', 'unused', 'unused', design.load('street-vendor'))


class MadeTest(unittest.TestCase):
    def test_a_pad_is_a_cap_its_plates_and_a_strap_each_closed_and_wound_out(self):
        v, f, roles, fields, marks = _made('piped')
        self.assertEqual(marks['lames'], 2)
        self.assertEqual({pads.ROLES[k] for k in np.unique(roles)}, {'cap', 'lame', 'strap'})
        self.assertTrue(all(len(values) == len(v) for values in fields.values()))
        edges = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
        _, counts = np.unique(edges, axis=0, return_counts=True)
        self.assertTrue((counts == 2).all())  # every piece a closed surface
        a, b, c = (v[f[:, k]] for k in range(3))
        self.assertGreater(np.einsum('ij,ij->i', a, np.cross(b, c)).sum(), 0)  # wound out: the whole encloses a volume
        cap = v[np.unique(_of(f, roles, 'cap'))]
        self.assertLess(cap[:, 0].max(), -0.17)  # on the left shoulder, clear of the neck
        self.assertGreater(cap[:, 2].max(), 1.56)  # over the shoulder's top
        lames = v[np.unique(_of(f, roles, 'lame'))]
        self.assertLess(lames[:, 2].min(), cap[:, 2].min() - 0.03)  # the plates run on down the arm under it
        self.assertLess(lames[:, 0].min(), -0.24 - 0.055)  # outside the sleeve

    def test_nothing_worn_stands_through_a_pads_plates(self):
        for style in pads.STYLES:
            for side in 'lr':
                v, f, roles, _, marks = _made(style, side)
                self.assertLessEqual(pads.through(v, f, roles, WORN[side], marks['joint'], marks['near']), pads.INSIDE, (style, side))
                plates = _of(f, roles, 'cap', 'lame')
                self.assertFalse((lanyard.through(v[np.unique(plates)], [ARMS[side], TORSO]) > 1e-4).any(), (style, side))  # nor a plate in what is worn

    def test_a_fold_between_two_of_a_plates_points_does_not_stand_through_it(self):
        bump = _tube(-0.24 - 0.055, 0.012, 1.445, 1.455, around=12, rings=3)  # a small knot on the sleeve under the plates
        worn = joined([WORN['l'], bump])
        v, f, roles, _, marks = pads.made(BONES, worn, 'l', 'piped', ARMS['l'])
        self.assertLessEqual(pads.through(v, f, roles, worn, marks['joint'], marks['near']), pads.INSIDE)

    def test_what_lies_beside_the_shoulder_does_not_lift_the_cap(self):
        collar = _tube(0.0, 0.10, 1.54, 1.70)  # a hood's roll round the neck, beside the pad
        v, f, roles, _, marks = pads.made(BONES, joined([WORN['l'], collar]), 'l', 'piped', ARMS['l'])
        plain = _made('piped')
        self.assertLess(abs(v[:, 2].max() - plain[0][:, 2].max()), 0.012)
        self.assertLess(marks['reach'], pads.MOST * pads.CORNER[1])

    def test_the_styles_differ_in_spikes_plates_and_fringe(self):
        spiked, piped, fringed = (_made(style) for style in ('spiked', 'piped', 'fringed'))
        spikes = _of(spiked[1], spiked[2], 'spike')
        self.assertEqual(len(spikes), (len(pads.SPIKES[0]) + len(pads.STUDS[0])) * (2 * pads.SPIKES[3] - 2))
        tips = spiked[0][np.unique(spikes)][spiked[3]['tip'][np.unique(spikes)] == 1.0]
        self.assertEqual(len(tips), len(pads.SPIKES[0]) + len(pads.STUDS[0]))
        plates = spiked[0][np.unique(_of(spiked[1], spiked[2], 'cap', 'lame'))]
        self.assertGreater(np.linalg.norm(tips[:, None] - plates[None], axis=2).min(), 0.012)  # each standing off the plates
        self.assertFalse(len(_of(piped[1], piped[2], 'spike', 'fringe')))
        self.assertEqual(fringed[4]['lames'], 1)
        strands = np.unique(np.round(fringed[3]['strand'][np.unique(_of(fringed[1], fringed[2], 'fringe'))]))
        self.assertEqual(strands.tolist(), list(range(1, pads.FRINGE[0] + 1)))
        hung = fringed[0][np.unique(_of(fringed[1], fringed[2], 'fringe'))]
        plate = fringed[0][np.unique(_of(fringed[1], fringed[2], 'lame'))]
        self.assertLess(hung[:, 2].min(), plate[:, 2].min() - pads.FRINGE[2][0] * 0.8)  # hung below the plate's edge
        for made in (spiked, piped, fringed):
            self.assertLess(len(made[1]), pads.ACCESSORY_BUDGET)

    def test_a_pad_over_a_jacket_has_no_strap_and_the_two_sides_mirror(self):
        v, f, roles, _, _ = _made('piped', strap=False)
        self.assertFalse(len(_of(f, roles, 'strap')))
        left, right = _made('piped', 'l'), _made('piped', 'r')
        self.assertEqual(len(left[0]), len(right[0]))
        np.testing.assert_allclose(np.sort(left[0][:, 2]), np.sort(right[0][:, 2]), atol=2e-3)
        np.testing.assert_allclose(left[0][:, 0].min(), -right[0][:, 0].max(), atol=2e-3)

    def test_a_smaller_wearers_cap_is_smaller(self):
        narrow = {**BONES, 'lbicep_g': _frame(-0.14, 0.0, 1.50), 'rbicep_g': _frame(0.14, 0.0, 1.50), 'lforearm_g': _frame(-0.14, 0.0, 1.20), 'rforearm_g': _frame(0.14, 0.0, 1.20)}
        arm = _tube(-0.17, 0.04, 1.15, 1.55)
        worn = joined([_tube(0.0, 0.13, 1.0, 1.53), arm])
        small = pads.made(narrow, worn, 'l', 'piped', arm)
        big = _made('piped')
        span = lambda made: np.ptp(made[0][np.unique(_of(made[1], made[2], 'cap'))], axis=0)
        self.assertLess(span(small)[1], span(big)[1] * 0.85)  # fore and aft
        self.assertRaisesRegex(ValueError, 'style', pads.made, BONES, WORN['l'], 'l', 'feathered', ARMS['l'])


class PaintTest(unittest.TestCase):
    def _painted(self, style):
        v, f, roles, fields, marks = _made(style)
        face = np.arange(len(f))
        corners = v[f]
        points = corners.mean(axis=1)
        normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
        read = {name: values[f].mean(axis=1) for name, values in fields.items()}
        return roles[face], read, pads.paint(points, roles[face], normals, read, marks, wear=0.6)

    def test_plates_are_hide_or_steel_the_strap_and_fringe_the_second_leather_and_spikes_the_first_metal(self):
        roles, read, (shade, layer, height, rough) = self._painted('spiked')
        role = lambda *names: np.isin(roles, [pads.ROLES.index(name) for name in names])
        self.assertTrue((layer[role('spike')] == L['metal1']).all())
        self.assertTrue((layer[role('strap')] == L['leather2']).all())
        shown = role('cap', 'lame') & (read['face'] > 0.5)
        self.assertTrue(set(np.unique(layer[shown])) <= {L['metal2'], L['leather1'], L['cloth2'], L['metal1']})
        self.assertGreater((layer[shown] == L["metal2"]).mean(), 0.35)  # a spiked pad's plates are steel, bound in hide
        self.assertFalse((layer[shown & (read['rim'] < 0.004)] == L['metal2']).any())
        _, piped_read, (_, piped, _, _) = self._painted('piped')
        self.assertGreater((piped == L['metal2']).mean(), 0.2)  # a piped pad's are steel inside the cord
        self.assertFalse((piped[piped_read['rim'] < 0.004] == L['metal2']).any())
        fringed_roles, fringed_read, (_, fringed, _, _) = self._painted('fringed')
        self.assertGreater((fringed == L['metal2']).mean(), 0.15)  # a fringed pad's too, bound in hide
        self.assertFalse((fringed[np.isin(fringed_roles, [pads.ROLES.index('fringe'), pads.ROLES.index('strap')])] == L['metal2']).any())  # its fringe stays hide
        self.assertTrue(((shade >= 30) & (shade <= 240)).all())
        self.assertLess(rough[role('spike')].max(), rough[role('strap')].min())  # steel is the smoother
        inside = role('cap', 'lame') & (read['face'] < 0.5)
        self.assertTrue((layer[inside] == L['leather1']).all() and shade[inside].mean() < shade[role('cap') & (read['face'] > 0.5)].mean())
        roles, read, (shade, layer, _, _) = self._painted('fringed')
        fringe = np.isin(roles, [pads.ROLES.index('fringe')])
        self.assertTrue((layer[fringe] == L['leather2']).all())
        self.assertGreater(len(np.unique(shade[fringe])), 8)  # the strands are not one shade

    def test_a_piped_plates_edge_is_a_cord_in_the_second_cloth(self):
        v, f, roles, fields, marks = _made('piped')
        count = 4000
        rng = np.random.default_rng(5)
        rim = rng.uniform(0.0, 0.03, count)
        fields = {'rim': rim, 'run': rng.uniform(0.0, 0.2, count), 'face': np.ones(count), 'top': np.full(count, 0.03), 'tip': np.zeros(count), 'strand': np.zeros(count)}
        points = rng.uniform(-0.05, 0.05, (count, 3))
        normals = np.tile([0.0, 0.0, 1.0], (count, 1))
        shade, layer, height, _ = pads.paint(points, np.zeros(count, int), normals, fields, marks, wear=0.0)
        self.assertTrue((layer[rim < 0.005] == L['cloth2']).all())
        self.assertFalse((layer[rim > 0.006] == L['cloth2']).any())
        self.assertTrue((layer[rim > 0.02] == L['metal2']).all())  # steel inside the cord and its rivets
        self.assertTrue((layer == L['metal1']).any())  # its rivets
        self.assertGreater(height[rim < 0.005].mean(), height[rim > 0.02].mean())  # the cord stands proud
        other, daubed, _, _ = pads.paint(points, np.zeros(count, int), normals, fields, {**marks, 'style': 'spiked'}, wear=0.0)
        self.assertFalse((daubed[rim < 0.006] == L['cloth2']).any())  # a spiked plate's colour is daubed on its face, not along its edge


if __name__ == '__main__':
    unittest.main()
