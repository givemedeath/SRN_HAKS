"""The shoulder bag (`bag`): the bag on the hip, its strap's path over the shoulder, its weights and its painting."""
import unittest
from unittest import mock

import numpy as np

from tools.armorkit import export
from tools.tailorkit import bag


def trunk(radius=0.15, low=0.8, high=1.6, around=32, rings=17):
    """A closed standing cylinder, wound out: what is worn, as (vertices, faces)."""
    angle = np.linspace(0, 2 * np.pi, around, endpoint=False)
    levels = np.linspace(low, high, rings)
    vertices = [[radius * np.cos(a), radius * np.sin(a), z] for z in levels for a in angle] + [[0.0, 0.0, high], [0.0, 0.0, low]]
    faces = []
    for k in range(rings - 1):
        for i in range(around):
            a, b, c, d = k * around + i, k * around + (i + 1) % around, (k + 1) * around + i, (k + 1) * around + (i + 1) % around
            faces += [(a, b, d), (a, d, c)]
    top, bottom, last = len(vertices) - 2, len(vertices) - 1, (rings - 1) * around
    faces += [(top, last + i, last + (i + 1) % around) for i in range(around)] + [(bottom, (i + 1) % around, i) for i in range(around)]
    return np.array(vertices), np.array(faces)


def bones():
    def at(x, y, z):
        frame = np.eye(4)
        frame[:3, 3] = (x, y, z)
        return frame
    return {'belt_g': at(0, 0, 1.2), 'rthigh_g': at(0.1, 0, 1.0), 'rshin_g': at(0.1, 0, 0.54), 'neck_g': at(0, 0, 1.65), 'rbicep_g': at(0.18, 0, 1.55)}


class BagTest(unittest.TestCase):
    def test_a_plane_cuts_a_surface_where_its_edges_cross_it(self):
        worn = trunk()
        cut = bag.section(worn, np.array([0.05, 0.0, 1.0]), np.array([1.0, 0.0, 0.0]))
        self.assertGreater(len(cut), 20)
        np.testing.assert_allclose(cut[:, 0], 0.05, atol=1e-9)
        side = cut[(cut[:, 2] > 0.81) & (cut[:, 2] < 1.59)]
        self.assertLess(np.abs(np.hypot(side[:, 0], side[:, 1]) - 0.15).max(), 0.002)  # on the cylinder, between its rings' corners

    def test_the_strap_runs_taut_from_the_bag_over_the_shoulder_and_back_outside_what_is_worn(self):
        worn = trunk()
        front, rear, top = np.array([0.2, 0.1, 1.05]), np.array([0.2, -0.1, 1.05]), np.array([0.1, 0.0, 1.6])
        path, outward, across = bag.strap_path(worn, front, rear, top)
        np.testing.assert_allclose(path[0], front, atol=1e-9)
        np.testing.assert_allclose(path[-1], rear, atol=1e-9)
        self.assertGreater(path[:, 2].max(), 1.6)  # over the shoulder's top
        self.assertLess(path[:, 2].max(), 1.6 + 0.02)
        self.assertGreaterEqual(path[:, 2].max(), 1.6 + bag.STRAP[2] - 1e-6)  # and clear of it
        self.assertTrue((path[1:-1, 1][:len(path) // 3] > 0).all() and (path[1:-1, 1][-len(path) // 3:] < 0).all())  # up the front, down the back
        beside = (path[:, 2] > 1.1) & (path[:, 2] < 1.58)
        self.assertGreater(np.hypot(path[beside, 0], path[beside, 1]).min(), 0.15 - 1e-6)  # never inside the trunk
        np.testing.assert_allclose(np.linalg.norm(outward, axis=1), 1.0, atol=1e-9)
        np.testing.assert_allclose(np.einsum('ij,ij->i', outward, across), 0.0, atol=1e-9)  # a flat band: its width square to its way out
        np.testing.assert_allclose(np.linalg.norm(across, axis=1), 1.0, atol=1e-9)
        steps = np.linalg.norm(np.diff(path, axis=0), axis=1)
        self.assertLess(steps.max(), 2 * bag.STEP)

    def test_the_strap_lies_flat_on_a_shoulder_that_slopes(self):
        vertices, faces = trunk()
        vertices = vertices.copy()
        vertices[:, 2] -= np.where(vertices[:, 2] > 1.59, 0.5 * vertices[:, 0], 0.0)  # its top falls away to the wearer's right
        slope = np.array([0.5, 0.0, 1.0]) / np.hypot(0.5, 1.0)
        front, rear, top = np.array([0.2, 0.1, 1.05]), np.array([0.2, -0.1, 1.05]), np.array([0.08, 0.0, 1.56])
        path, outward, across = bag.strap_path((vertices, faces), front, rear, top)
        crest = int(np.argmax(path[:, 2]))
        self.assertGreater(float(outward[crest] @ slope), 0.97)  # its way out is the shoulder's, not straight up its own plane
        for edge in (-0.5, 0.5):  # and neither edge is in it or far off it
            point = path[crest] + edge * bag.STRAP[0] * across[crest]
            over = (point[2] - (1.6 - 0.5 * point[0])) * slope[2]
            self.assertGreater(over, bag.STRAP[2] - 0.002)
            self.assertLess(over, bag.STRAP[2] + 0.006)

    def test_the_strap_bends_round_an_edge_and_does_not_fold_at_it(self):
        # a post with a pitched top: the strap rises straight from the bag and turns 37 degrees onto its slope at an edge
        outline = [(0.15, 0.8), (0.15, 1.3), (0.0, 1.5), (-0.15, 1.3), (-0.15, 0.8)]
        count = len(outline)
        vertices = np.array([[x, y, z] for x in (-0.2, 0.2) for y, z in outline])
        faces = np.array([(i, (i + 1) % count, count + i) for i in range(count)] + [((i + 1) % count, count + (i + 1) % count, count + i) for i in range(count)])
        front, rear, top = np.array([0.0, 0.16, 0.9]), np.array([0.0, -0.16, 0.9]), np.array([0.0, 0.0, 1.5])

        def sharpest(path):
            way = np.diff(path, axis=0)
            way /= np.linalg.norm(way, axis=1)[:, None]
            turn = np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i', way[:-1], way[1:]), -1.0, 1.0)))
            at = path[1:-1]
            return turn[(at[:, 2] > 1.2) & (at[:, 2] < 1.4) & (at[:, 1] > 0)].max()

        path, _, _ = bag.strap_path((vertices, faces), front, rear, top)
        with mock.patch.object(bag, 'BEND', (9.0, *bag.BEND[1:])):  # no run long enough to round
            folded, _, _ = bag.strap_path((vertices, faces), front, rear, top)
        self.assertGreater(sharpest(folded), 25.0)
        self.assertLess(sharpest(path), 13.0)
        low = (path[:, 2] > 1.0) & (path[:, 2] < 1.3)
        self.assertGreater(np.abs(path[low, 1]).min(), 0.15)  # and nowhere in the post
        self.assertLess(np.abs(path[low, 1]).max(), 0.15 + bag.STRAP[2] + bag.BEND[2] + 0.004)  # nor far off it

    def test_the_strap_lies_over_a_sleeve_given_and_not_through_it(self):
        worn = trunk()
        around = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        rings = [np.column_stack([0.22 + 0.08 * np.cos(around), 0.08 * np.sin(around), np.full(16, z)]) for z in np.linspace(1.25, 1.63, 8)]
        v = np.concatenate(rings + [[[0.22, 0.0, 1.66]]])  # the right upper arm, its head a cap
        f = [(k * 16 + i, k * 16 + (i + 1) % 16, (k + 1) * 16 + i) for k in range(7) for i in range(16)]
        f += [(k * 16 + (i + 1) % 16, (k + 1) * 16 + (i + 1) % 16, (k + 1) * 16 + i) for k in range(7) for i in range(16)]
        f += [(7 * 16 + i, 7 * 16 + (i + 1) % 16, 8 * 16) for i in range(16)]
        sleeve = (v, np.array(f))
        bare = bag.made(bones(), worn)[3]['path']
        over = bag.made(bones(), worn, sleeve=sleeve)[3]['path']
        def inside(path):
            high = (path[:, 2] > 1.25) & (path[:, 2] < 1.63)
            return int((np.hypot(path[high, 0] - 0.22, path[high, 1]) < 0.08 * np.cos(np.pi / 16) - 1e-6).sum())
        self.assertGreater(inside(bare), 0)  # the shirt alone: the strap hangs through where the arm is
        self.assertEqual(inside(over), 0)

    def test_no_strap_without_something_worn_under_it(self):
        worn = trunk(high=1.0)  # nothing over the bag's top
        with self.assertRaises(ValueError):
            bag.strap_path(worn, np.array([0.2, 0.1, 1.05]), np.array([0.2, -0.1, 1.05]), np.array([0.1, 0.0, 1.6]))

    def test_the_bag_hangs_on_the_right_hip_off_what_is_worn_and_follows_the_hips(self):
        worn = trunk()
        v, f, roles, marks = bag.made(bones(), worn)
        self.assertEqual(sorted(set(roles.tolist())), list(range(len(bag.ROLES))))
        canvas = np.unique(f[roles == bag.ROLES.index('canvas')])
        self.assertGreater(v[canvas, 0].min(), 0.1)  # on the wearer's right
        self.assertGreaterEqual(np.hypot(v[canvas, 0], v[canvas, 1]).min(), 0.15 + bag.OFF - 0.004)  # its back off the trunk (a flat back on a round hip)
        self.assertAlmostEqual(v[canvas, 2].max(), marks['top'], places=6)
        self.assertAlmostEqual(np.ptp(v[canvas, 2]), bag.SIZE[1], places=6)
        weight = marks['weights']
        np.testing.assert_allclose(weight.sum(axis=1), 1.0)
        pelvis, torso = bag.BONES.index('pelvis_g'), bag.BONES.index('torso_g')
        strap = np.zeros(len(v), bool)
        strap[np.unique(f[roles == bag.ROLES.index('webbing')])] = True
        np.testing.assert_allclose(weight[~strap, pelvis], 1.0)  # the bag, its flap and its fittings
        np.testing.assert_allclose(weight[strap & (v[:, 2] > 1.2 + 0.10), torso], 1.0)  # the strap on the chest
        np.testing.assert_allclose(weight[strap & (v[:, 2] < marks['top'] + 0.03), pelvis], 1.0)  # and on the bag
        between = strap & (v[:, 2] > marks['top'] + 0.05) & (v[:, 2] < 1.2 + 0.08)
        self.assertTrue(((weight[between, torso] > 0) & (weight[between, torso] < 1)).all() and between.any())
        self.assertEqual(weight[:, 2:].max(), 0.0)  # never a thigh's: a leg swung forward would carry it off

    def test_a_short_leg_carries_the_bag_higher_on_the_hip(self):
        short = bones()
        short['rshin_g'] = short['rshin_g'].copy()
        short['rshin_g'][2, 3] = 0.75
        tall_top = bag.made(bones(), trunk())[3]['top']
        short_top = bag.made(short, trunk())[3]['top']
        self.assertAlmostEqual(tall_top, 1.0 + bag.TOP)
        self.assertGreater(short_top, tall_top)
        self.assertGreater(short_top - bag.SIZE[1], 0.75)  # its foot still over the knee
        self.assertLessEqual(short_top, 1.2 - bag.BELOW_WAIST + 1e-9)  # and its top under the belt

    def test_its_canvas_webbing_and_fittings_are_painted_in_their_own_channels(self):
        v, f, roles, marks = bag.made(bones(), trunk())
        middles, normals = v[f].mean(axis=1), np.tile([1.0, 0.0, 0.0], (len(f), 1))
        shade, layer, height, rough = bag.paint(middles, roles, normals, marks, wear=0.3)
        role = lambda name: roles == bag.ROLES.index(name)
        self.assertTrue((layer[role('webbing')] == export.LAYERS['leather2']).all())
        self.assertTrue(np.isin(layer[role('fitting')], [export.LAYERS['metal2'], export.LAYERS['leather2']]).all())
        self.assertTrue((layer[role('fitting')] == export.LAYERS['metal2']).any())
        self.assertTrue(np.isin(layer[role('canvas') | role('flap')], [export.LAYERS['cloth1'], export.LAYERS['leather2']]).all())  # canvas, and the flap's straps
        self.assertGreater((layer[role('canvas')] == export.LAYERS['cloth1']).mean(), 0.8)
        self.assertLess(rough[role('fitting')].max(), rough[role('canvas')].min())  # only the brass shines


if __name__ == '__main__':
    unittest.main()
