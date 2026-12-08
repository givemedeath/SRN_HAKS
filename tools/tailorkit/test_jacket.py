import unittest

import numpy as np

from tools.tailorkit import jacket


def tube(rings=8, around=12, radius=0.15, height=0.6):
    """An open tube standing on z = 0: (vertices, faces), wound out."""
    angle = np.linspace(0, 2 * np.pi, around, endpoint=False)
    vertices = np.array([[radius * np.cos(a), radius * np.sin(a), height * k / (rings - 1)] for k in range(rings) for a in angle])
    faces = []
    for k in range(rings - 1):
        for i in range(around):
            a, b, c, d = k * around + i, k * around + (i + 1) % around, (k + 1) * around + i, (k + 1) * around + (i + 1) % around
            faces += [(a, b, d), (a, d, c)]
    return vertices, np.array(faces)


class JacketTest(unittest.TestCase):
    def test_a_subdivided_triangle_is_four_sharing_their_middles(self):
        points, faces = jacket.subdivided(np.eye(3), np.array([[0, 1, 2]]))
        self.assertEqual((len(points), len(faces)), (6, 4))
        twice = jacket.subdivided(*tube())
        self.assertEqual(len(twice[1]), 4 * len(tube()[1]))

    def test_evening_holds_the_open_rims(self):
        vertices, faces = tube()
        noisy = vertices + np.random.default_rng(1).normal(0, 0.01, vertices.shape)
        evened = jacket.evened(noisy, faces, 5, 0.5)
        rims = (vertices[:, 2] == 0) | (vertices[:, 2] == vertices[:, 2].max())
        np.testing.assert_array_equal(evened[rims], noisy[rims])
        self.assertFalse(np.allclose(evened[~rims], noisy[~rims]))

    def test_an_arm_turns_out_about_its_shoulder_by_its_weights(self):
        joints = {'lbicep_g': np.array([-0.2, 0, 1.4]), 'rbicep_g': np.array([0.2, 0, 1.4])}
        points = np.array([[-0.2, 0, 1.0], [0.2, 0, 1.0], [0, 0, 1.0]])
        weights = [{'lforearm_g': 1.0}, {'rbicep_g': 0.5, 'torso_g': 0.5}, {'torso_g': 1.0}]
        posed = jacket.a_posed(points, weights, joints, 90)
        np.testing.assert_allclose(posed[0], [-0.6, 0, 1.4], atol=1e-9)  # the left hand out to the left (-x), level
        np.testing.assert_allclose(posed[1], [0.4, 0, 1.2], atol=1e-9)  # half on the arm: halfway between
        np.testing.assert_allclose(posed[2], points[2])

    def test_baffles_rise_between_stitch_lines(self):
        self.assertAlmostEqual(float(jacket._rows(np.array([2.0]))[0]), 0.0)
        self.assertAlmostEqual(float(jacket._rows(np.array([2.5]))[0]), 1.0)

    def test_the_puff_stands_out_and_is_held_at_the_collar_and_hem(self):
        vertices, faces = jacket.subdivided(*tube())
        z = vertices[:, 2]
        marks = {'arm': np.zeros(len(z)), 'body': (z - z.min()) / jacket.BAFFLE[0], 'sleeve': np.zeros(len(z)),
                 'collar': z.max() - z, 'hem': z - z.min(), 'cuff': np.full(len(z), np.inf)}
        out = jacket.puffed(vertices, faces, marks)
        rise = np.hypot(out[:, 0], out[:, 1]) - np.hypot(vertices[:, 0], vertices[:, 1])
        self.assertTrue((rise > 0).all())
        middle = (z > 0.2) & (z < 0.4)
        self.assertLess(rise[z == z.max()].max(), 0.5 * rise[middle].max())
        self.assertLess(rise[z == 0].max(), 0.5 * rise[middle].max())
        self.assertLessEqual(rise.max(), sum(jacket.PUFF) + 1e-9)

    def test_a_front_cut_open_leaves_straight_edges_and_a_lining_joined_to_them(self):
        vertices, faces = jacket.subdivided(*jacket.subdivided(*tube(rings=10, around=24, radius=0.15, height=0.7)))
        torso = np.array([0.0, 0.0, 0.35])
        on_arm = np.zeros(len(vertices))
        opened, cut, kept = jacket.opened_front(vertices, faces, torso, on_arm)
        self.assertLess(len(cut), len(faces))
        edge = jacket._front_rim(opened, cut, torso)
        share = (opened[:, 2].max() - opened[edge, 2]) / np.ptp(opened[:, 2])
        np.testing.assert_allclose(np.abs(opened[edge, 0]), jacket.OPEN[0] + (jacket.OPEN[1] - jacket.OPEN[0]) * share, atol=1e-9)
        lined, lined_faces, lining, source = jacket.lined_front(opened, cut, torso, np.zeros(len(opened)))
        self.assertEqual(len(lined), len(source))
        self.assertTrue(lining[len(opened):].all() and not lining[:len(opened)].any())
        fronts = jacket.rims(cut)
        fronts = fronts[np.isin(fronts, edge).all(axis=1)]
        still = {tuple(sorted(e)) for e in jacket.rims(lined_faces).tolist()}
        self.assertFalse(any(tuple(sorted(e)) in still for e in fronts.tolist()))  # each front's edge is joined to its lining


if __name__ == '__main__':
    unittest.main()
