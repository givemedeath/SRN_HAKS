"""A jacket's shell kept apart from its lining, its holes closed, and a lining made from it."""
import unittest

import numpy as np

from . import shell
from .test_split import open_edges, tube


def walls():
    """A sleeve-like double wall: a tube along z (radius 0.1) round another (0.097) wound inward, the inner
    tube's faces after the outer's."""
    outer_v, outer_f, _ = tube((0, 0, 0), (0, 0, 0.4), 0.1, around=32, along=20)
    inner_v, inner_f, _ = tube((0, 0, 0), (0, 0, 0.4), 0.097, around=32, along=20)
    return np.concatenate([outer_v, inner_v]), np.concatenate([outer_f, inner_f[:, ::-1] + len(outer_v)]), len(outer_f)


class ShellTest(unittest.TestCase):
    def test_the_outer_wall_is_kept_and_the_inner_dropped(self):
        v, f, outer = walls()
        middle = v[f].mean(axis=1)
        ways = middle * [1.0, 1.0, 0.0]  # out from the tube's line
        normal = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        self.assertGreater(float(((normal * ways).sum(axis=1)[:outer] > 0).mean()), 0.99)  # the tubes turn as said
        keep = shell.outer_wall(v, f, ways)
        self.assertTrue(keep[:outer].all())
        self.assertFalse(keep[outer:].any())

    def test_a_small_piece_turned_the_other_way_goes_with_its_wall(self):
        v, f, outer = walls()
        middle = v[f].mean(axis=1)
        ways = middle * [1.0, 1.0, 0.0]
        wrong = (np.abs(middle[:, 2] - 0.2) < 0.03) & (middle[:, 0] > 0.09)  # a patch of both walls told inward
        ways[wrong] *= -1
        keep = shell.outer_wall(v, f, ways)
        self.assertTrue(keep[:outer].all())
        self.assertFalse(keep[outer:].any())

    def test_a_small_hole_is_closed_and_a_large_one_left(self):
        xs = np.linspace(0, 0.5, 26)
        v = np.array([(x, y, 0.0) for y in xs for x in xs])
        index = lambda i, j: j * len(xs) + i
        cells = [(i, j) for j in range(len(xs) - 1) for i in range(len(xs) - 1)
                 if not (i, j) in ((5, 5), (5, 6)) and not (14 <= i < 20 and 14 <= j < 20)]  # 2 cm by 4, and 12 cm square
        f = np.array([face for i, j in cells for face in ((index(i, j), index(i + 1, j), index(i + 1, j + 1)),
                                                           (index(i, j), index(i + 1, j + 1), index(i, j + 1)))])
        before = len(open_edges(f))
        out_v, out_f, count = shell.filled(v, f, most=0.2)
        self.assertEqual(count, 1)
        self.assertEqual(len(out_v), len(v) + 1)
        self.assertEqual(len(open_edges(out_f)), before - 6)  # the small hole's six edges are inside now
        normal = np.cross(out_v[out_f[:, 1]] - out_v[out_f[:, 0]], out_v[out_f[:, 2]] - out_v[out_f[:, 0]])
        self.assertTrue((normal[len(f):, 2] > 0).all())  # wound as the sheet

    def test_a_large_hole_the_surface_runs_across_is_closed_and_one_it_does_not_left(self):
        xs = np.linspace(0, 0.5, 26)
        v = np.array([(x, y, 0.0) for y in xs for x in xs])
        index = lambda i, j: j * len(xs) + i
        cells = [(i, j) for j in range(len(xs) - 1) for i in range(len(xs) - 1)
                 if not (3 <= i < 9 and 3 <= j < 9) and not (14 <= i < 20 and 14 <= j < 20)]  # two holes 12 cm square
        f = np.array([face for i, j in cells for face in ((index(i, j), index(i + 1, j), index(i + 1, j + 1)),
                                                           (index(i, j), index(i + 1, j + 1), index(i, j + 1)))])
        # the generated surface runs across the first hole only, 5 mm under the sheet
        spanned = lambda points: (np.asarray(points)[:, 0] < 0.25, np.asarray(points) - [0.0, 0.0, 0.005])
        out_v, out_f, count = shell.filled(v, f, most=0.1, spanned=spanned)
        self.assertEqual(count, 1)
        np.testing.assert_allclose(out_v[-1], [0.12, 0.12, -0.005])  # its middle set on the surface
        self.assertEqual(len(shell.filled(v, f, most=0.1)[1]), len(f))  # without the surface, neither is closed

    def test_the_lining_lies_inside_and_turns_in(self):
        v, f, _ = tube((0, 0, 0), (0, 0, 0.4), 0.1, around=32, along=20)
        both_v, both_f = shell.lined(v, f, gap=0.004)
        self.assertEqual(len(both_v), 2 * len(v))
        middle = (both_v[both_f[len(f):]]).mean(axis=1)
        radius = np.linalg.norm(both_v[len(v):, :2], axis=1)
        inner = (radius < 0.1 - 0.003) & (radius > 0.1 - 0.005)
        self.assertGreater(float(inner.mean()), 0.85)  # the ends' normals lean along the tube
        normal = np.cross(both_v[both_f[len(f):, 1]] - both_v[both_f[len(f):, 0]], both_v[both_f[len(f):, 2]] - both_v[both_f[len(f):, 0]])
        self.assertGreater(float(((normal * (middle * [1, 1, 0])).sum(axis=1) < 0).mean()), 0.99)

    def test_lines_move_with_the_surface(self):
        lines = {'l': {'point': np.array([0.1, 0, 0]), 'axis': np.array([0, 0, -1.0]), 'cuff': np.array([0.1, 0, -0.5]), 'armpit': 0.2,
                       'rings': [(0.1, np.array([[0.1, 0.0]]), np.zeros((0, 2)), 0.1)]}}
        moved, middle = shell.moved_lines(lines, 0.0, 2.0, [1.0, 2.0, 3.0])
        np.testing.assert_allclose(moved['l']['point'], [1.2, 2, 3])
        np.testing.assert_allclose(moved['l']['axis'], [0, 0, -1])
        self.assertAlmostEqual(moved['l']['armpit'], 3.4)
        z, sleeve, others, centre = moved['l']['rings'][0]
        self.assertAlmostEqual(z, 3.2)
        np.testing.assert_allclose(sleeve, [[1.2, 2.0]])
        self.assertAlmostEqual(centre, 1.2)
        self.assertAlmostEqual(middle, 1.0)
        # girth and length scaled apart (`robe.place`): across by 2, up by 1; the axis turned with them, still a unit
        lines['l']['axis'] = np.array([0.6, 0.0, -0.8])
        moved, middle = shell.moved_lines(lines, 0.0, [2.0, 2.0, 1.0], [1.0, 2.0, 3.0])
        np.testing.assert_allclose(moved['l']['point'], [1.2, 2, 3])
        np.testing.assert_allclose(moved['l']['cuff'], [1.2, 2, 2.5])
        np.testing.assert_allclose(moved['l']['axis'], np.array([1.2, 0.0, -0.8]) / np.hypot(1.2, 0.8))
        self.assertAlmostEqual(moved['l']['armpit'], 3.2)
        z, sleeve, others, centre = moved['l']['rings'][0]
        self.assertAlmostEqual(z, 3.1)
        np.testing.assert_allclose(sleeve, [[1.2, 2.0]])
        self.assertAlmostEqual(centre, 1.2)
        self.assertAlmostEqual(middle, 1.0)


if __name__ == '__main__':
    unittest.main()
