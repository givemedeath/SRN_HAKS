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

    def test_a_band_drawn_tight_bridges_a_hollow_and_touches_what_stands_out(self):
        turns = np.arange(72) * 2 * np.pi / 72
        np.testing.assert_allclose(tailor.taut(np.full(72, 0.2)), 0.2, rtol=2e-3)
        hollow = 0.2 - 0.05 * np.exp(-((turns - np.pi) / 0.25) ** 2)
        tight = tailor.taut(hollow)
        self.assertTrue((tight >= hollow - 1e-9).all())
        self.assertGreater(tight[36], hollow[36] + 0.02)
        np.testing.assert_allclose(tight[:20], hollow[:20], atol=5e-4)

    def test_a_crossback_aprons_band_lies_on_a_flat_back_and_a_neck_strapped_ones_as_it_did(self):
        turns = np.arange(40) * 2 * np.pi / 40
        old = lambda r: np.convolve(np.pad(np.maximum.reduce([np.roll(r, k) for k in (-1, 0, 1)]), 2, mode='wrap'), np.ones(5) / 5, 'valid')
        # a waist wide at its sides and flat behind, as the Large Orc male's: 23 cm out at the sides, 15 behind
        flat = np.minimum(0.23, 0.15 / np.maximum(-np.cos(turns), 1e-6))
        flat[np.cos(turns) >= 0] = 0.23
        self.assertGreater((old(flat) - flat)[15:26].max(), 0.012)
        np.testing.assert_allclose(bib.banded(flat, True)[18:23], flat[18:23], atol=0.001)
        np.testing.assert_allclose(bib.banded(flat, False), old(flat), atol=1e-12)

    def test_a_crossback_strap_goes_behind_the_waistband(self):
        # a back at y = 0, and a strap down it 1 cm off, from a bib in front up over a shoulder
        from tools.armorkit.test_lanyard import box
        worn = box((-0.3, 0.0, 0.5), (0.3, 0.2, 1.6))
        z = np.concatenate([np.linspace(1.3, 1.7, 8), np.linspace(1.6, 0.996, 30)])
        path = np.column_stack([np.zeros(38), np.r_[np.full(8, 0.21), np.full(30, -0.010)], z])
        outward = np.column_stack([np.zeros(38), np.r_[np.ones(8), -np.ones(30)], np.zeros(38)])
        now = bib._under_band(path, outward, worn, 1.0)
        np.testing.assert_allclose(now[path[:, 2] > 1.06], path[path[:, 2] > 1.06])  # up the back as it lay
        np.testing.assert_allclose(now[(path[:, 2] < 1.0 + bib.WAISTBAND[0] / 2) & (path[:, 1] < 0), 1], -bib.UNDER_BAND[0], atol=1e-6)
        self.assertTrue((np.diff(now[8:, 1]) >= -1e-9).all())  # eased in, no step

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

    def test_the_skirt_is_held_alike_on_both_sides_and_by_the_pelvis_at_the_waist(self):
        bones = {name: np.eye(4) for name in ('belt_g', 'lthigh_g', 'rthigh_g', 'lshin_g')}
        for name, at in (('belt_g', (0, 0, 1.0)), ('lthigh_g', (-0.1, 0, 0.9)), ('rthigh_g', (0.1, 0, 0.9)), ('lshin_g', (-0.1, 0, 0.5))):
            bones[name][:3, 3] = at
        turn = np.linspace(-np.pi, np.pi, 41)
        for z in (1.2, 0.98, 0.85, 0.6, 0.3):
            v = np.stack([0.2 * np.sin(turn), 0.2 * np.cos(turn), np.full(41, z)], axis=1)
            w = bib.weights(v, bones)
            np.testing.assert_allclose(w.sum(axis=1), 1.0)
            np.testing.assert_allclose(w, bib.weights(v * [-1, 1, 1], bones)[:, [0, 1, 3, 2]], atol=1e-9)
        np.testing.assert_allclose(bib.weights(np.array([[0.0, 0.2, 1.2]]), bones), [[1, 0, 0, 0]])
        self.assertGreater(bib.weights(np.array([[0.1, 0.2, 0.98]]), bones)[0, 1], 0.75)
        self.assertGreater(bib.weights(np.array([[0.15, 0.15, 0.6]]), bones)[0, 3], 0.8)

    def test_every_belt_part_face_is_written_once_and_a_skinned_belt_keeps_its_knot(self):
        from tools.tailorkit import utility
        knot, skirt = bib.ROLES.index('knot'), bib.ROLES.index('skirt')
        towel, strap = bib.BELT_ROLES + utility.ROLES.index('towel'), bib.BELT_ROLES + utility.ROLES.index('strap')
        roles = np.array([skirt, skirt, knot, strap, strap, towel])
        for skinned in (False, True):
            rigid, skin, dangly, hidden = bib.belt_meshes(roles, skinned)
            for chosen in (rigid, skin, dangly):  # masks, not indices: `laid[chosen]` picks faces by them
                self.assertEqual(chosen.dtype, bool)
            if hidden:  # the stand-in rigid face is a copy of one of the belt's
                np.testing.assert_array_equal(skin.astype(int) + dangly, np.ones(len(roles)))
            else:
                np.testing.assert_array_equal(rigid.astype(int) + skin + dangly, np.ones(len(roles)))
            self.assertEqual(hidden, skinned)
        self.assertTrue(bib.belt_meshes(roles, True)[1][2])  # the knot in the skin
        self.assertTrue(bib.belt_meshes(roles, False)[0][2])  # or rigid on the belt bone
        np.testing.assert_array_equal(bib.belt_meshes(roles, False)[2], roles == towel)  # the towel alone swings
        alone = roles[[0, 1, 2]]  # the apron alone: its knot rigid, skinned or not
        for skinned in (False, True):
            rigid, skin, dangly, hidden = bib.belt_meshes(alone, skinned)
            self.assertFalse(hidden)
            np.testing.assert_array_equal(rigid, [False, False, True])


if __name__ == '__main__':
    unittest.main()
