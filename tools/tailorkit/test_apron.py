"""The apron's pieces as `bib` builds them: a band swept round a loop is closed, a small box is cheap; a sleeve's bare end is the body's."""
import unittest

import numpy as np

from tools.tailorkit import bib, tailor


def edges_shared_twice(faces):
    edges = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    return bool((counts == 2).all())


class ApronPiecesTest(unittest.TestCase):
    def test_a_band_swept_round_a_loop_closes_on_itself(self):
        turn = np.linspace(0.0, 2 * np.pi, 40, endpoint=False)
        loop = np.stack([0.15 * np.sin(turn), 0.12 * np.cos(turn), np.full(40, 1.0)], axis=1)
        build = tailor.Builder(bib.ROLES)
        bib._swept(build, loop, np.array([0.0, 0.0, 1.0]), 'band', bib.WAISTBAND[0], bib.WAISTBAND[1], closed=True)
        v, f, role = build.mesh()
        self.assertEqual(len(f), 40 * 8)  # four sides, no end caps
        self.assertTrue(edges_shared_twice(f))
        self.assertTrue((role == bib.ROLES.index('band')).all())

    def test_a_small_box_rounded_in_one_step_is_closed_and_a_third_the_triangles(self):
        frame = (np.zeros(3), np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), np.array([0, 1.0, 0]))
        one = tailor.rounded_box(*frame, bib.RING, 0.004, middle=False, steps=1)
        two = tailor.rounded_box(*frame, bib.RING, 0.004, middle=False)
        self.assertTrue(edges_shared_twice(one[1]))
        self.assertLess(len(one[1]), len(two[1]) / 2)

    def test_a_strap_lying_clear_of_what_is_worn_is_not_pushed_off_it(self):
        wall = (np.array([[-1.0, 0, -1], [1, 0, -1], [1, 0, 1], [-1, 0, 1]]), np.array([[0, 1, 2], [0, 2, 3]]))
        path = np.stack([np.zeros(10), np.full(10, bib.STRAP[2]), np.linspace(-0.3, 0.3, 10)], axis=1)
        outward = np.tile([0.0, 0.87, 0.0], (10, 1))  # as averaging leaves them, shorter than one
        np.testing.assert_allclose(bib._cleared(path, outward, wall), path, atol=1e-9)
        sunk = path - np.array([0.0, 0.02, 0.0])
        np.testing.assert_allclose(bib._cleared(sunk, outward, wall)[1:], path[1:], atol=1e-9)


class SkinEndTest(unittest.TestCase):
    def test_an_end_of_the_bodys_own_skin_is_not_held_to_the_contract(self):
        v = np.array([[0, 0, 0.0], [1, 0, 0.0], [0, 1, 0.0], [0, 0, 0.5], [1, 0, 0.5], [0, 1, 0.5]])
        part = {'v': v, 'f': np.array([[0, 1, 2], [3, 4, 5]]), 'role': np.array([tailor.ROLES.index('skin'), tailor.ROLES.index('shell')]),
                'skin_uv': np.zeros((6, 2))}
        self.assertTrue(tailor.skin_end(part, np.zeros(3), np.array([0, 0, 1.0])))  # the skin lies at this plane
        self.assertFalse(tailor.skin_end(part, np.array([0, 0, 0.5]), np.array([0, 0, 1.0])))  # the cloth at this one
        self.assertFalse(tailor.skin_end({k: part[k] for k in ('v', 'f', 'role')}, np.zeros(3), np.array([0, 0, 1.0])))


if __name__ == '__main__':
    unittest.main()
