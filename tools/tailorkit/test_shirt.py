import unittest
from unittest import mock

import numpy as np

from tools.armorkit import measure
from tools.tailorkit import boot, tailor, utility

SHELL, DOME, CAP = (tailor.ROLES.index(name) for name in ('shell', 'dome', 'cap'))


def _ball(radius=1.0, centre=(0.0, 0.0, 0.0), rows=14, turns=28, out=True):
    """(points, faces) of a closed ball, its faces turned out, or in."""
    tilt = np.linspace(0, np.pi, rows + 1)[1:-1]
    turn = np.linspace(0, 2 * np.pi, turns, endpoint=False)
    ring = np.stack([np.sin(tilt)[:, None] * np.cos(turn), np.sin(tilt)[:, None] * np.sin(turn), np.cos(tilt)[:, None] + 0 * turn], axis=-1)
    points = np.concatenate([ring.reshape(-1, 3), [[0, 0, 1], [0, 0, -1]]]) * radius + np.asarray(centre, float)
    k = np.arange(turns)
    j = (k + 1) % turns
    at = lambda row, col: row * turns + col
    faces = [np.column_stack([at(row, k), at(row + 1, k), at(row + 1, j)]) for row in range(rows - 2)]
    faces += [np.column_stack([at(row, k), at(row + 1, j), at(row, j)]) for row in range(rows - 2)]
    top, bottom = len(points) - 2, len(points) - 1
    faces += [np.column_stack([np.full(turns, top), at(0, k), at(0, j)]), np.column_stack([np.full(turns, bottom), at(rows - 2, j), at(rows - 2, k)])]
    faces = np.concatenate(faces)
    return points, faces if out else faces[:, ::-1]


def _sheet(n=10):
    """(points, faces) of a flat sheet of n by n squares facing up, two faces a square, a square's two one after the other."""
    x, y = np.meshgrid(np.arange(n + 1, dtype=float), np.arange(n + 1, dtype=float), indexing='ij')
    points = np.stack([x.ravel(), y.ravel(), 0 * x.ravel()], axis=1)
    k = np.arange((n + 1) * (n + 1)).reshape(n + 1, n + 1)
    a, b, c, d = k[:-1, :-1].ravel(), k[1:, :-1].ravel(), k[1:, 1:].ravel(), k[:-1, 1:].ravel()
    return points, np.stack([np.column_stack([a, b, c]), np.column_stack([a, c, d])], axis=1).reshape(-1, 3)


class LinedPartTest(unittest.TestCase):
    """A body part with a lining inside it turned inside out (the Human female's pelvis)."""

    def setUp(self):
        skin, lining = _ball(1.0), _ball(0.5, out=False)
        self.v = np.concatenate([skin[0], lining[0]])
        self.f = np.concatenate([skin[1], lining[1] + len(skin[0])])
        self.skin_faces = len(skin[1])

    def test_inside_the_lining_is_inside_the_part(self):
        points = np.array([[0.0, 0.0, 0.0], [0.75, 0.0, 0.0], [1.5, 0.0, 0.0]])
        plain = measure.winding(points, self.v, self.f)
        self.assertLess(plain[0], 0.5)  # the skin and its lining cancel
        np.testing.assert_array_equal(tailor.wound(points, self.v, self.f) > 0.5, [True, True, False])

    def test_a_part_of_one_piece_reads_as_its_winding_number(self):
        v, f = _ball(1.0)
        points = np.array([[0.2, 0.1, 0.0], [0.0, 1.4, 0.0]])
        np.testing.assert_allclose(tailor.wound(points, v, f), measure.winding(points, v, f))

    def test_the_lining_is_not_of_the_skin(self):
        skin = tailor.unlined(self.v, self.f)
        self.assertTrue(skin[:self.skin_faces].all())
        self.assertFalse(skin[self.skin_faces:].any())

    def test_a_part_with_nothing_turned_out_is_kept_whole(self):
        v, f = _ball(1.0, out=False)
        self.assertTrue(tailor.unlined(v, f).all())

    def test_a_cap_outside_the_part_over_it_is_drawn_in_under_it(self):
        over = _ball(1.0)
        v, f = _ball(0.3, centre=(0.9, 0.0, 0.0))
        part = {'v': v.copy(), 'f': f, 'role': np.full(len(f), CAP)}
        was_in = tailor.wound(v, *over) > 0.5
        drawn = tailor.drawn_under(part, over, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
        self.assertEqual(drawn, int((~was_in).sum()))
        self.assertGreater(drawn, 0)
        self.assertTrue((tailor.wound(part['v'], *over) > 0.5).all())
        np.testing.assert_allclose(part['v'][was_in], v[was_in])

    def test_a_part_with_no_cap_is_left(self):
        v, f = _ball(0.3, centre=(0.9, 0.0, 0.0))
        part = {'v': v.copy(), 'f': f, 'role': np.full(len(f), SHELL)}
        self.assertEqual(tailor.drawn_under(part, _ball(1.0), (0.0, 0.0, 0.0), (0.0, 0.0, 1.0)), 0)
        np.testing.assert_array_equal(part['v'], v)


class HolesTest(unittest.TestCase):
    def test_two_holes_that_touch_are_each_closed_alone(self):
        v = np.array([[0.0, 0, 0], [1, 0, 0], [1, 1, 0], [-1, 0, 0], [-1, -1, 0]])
        f = np.array([[0, 1, 2], [0, 3, 4]])  # two faces that meet in a point: its open edge passes there twice
        with self.assertRaises(ValueError):
            tailor.loops(v, f)
        found = tailor.loops(v, f, touching=True)
        self.assertEqual(sorted(sorted(loop.tolist()) for loop in found), [[0, 1, 2], [0, 3, 4]])

    def test_a_single_sheets_edge_is_one_loop_either_way(self):
        v, f = _sheet(3)
        for touching in (False, True):
            found = tailor.loops(v, f, touching=touching)
            self.assertEqual([len(loop) for loop in found], [12])


class HemLineTest(unittest.TestCase):
    def setUp(self):
        self.v, self.f = _sheet(10)
        self.role = np.where(self.v[self.f].mean(axis=1)[:, 0] < 5, SHELL, DOME)

    def test_a_stray_patch_is_given_to_the_kind_round_it(self):
        role = self.role.copy()
        stray = np.flatnonzero(role == SHELL)[[44, 45]]  # the two faces of one square, in the shell's middle
        role[stray] = DOME
        other = np.flatnonzero(self.role == DOME)[[60, 61]]
        role[other] = SHELL
        np.testing.assert_array_equal(tailor.one_line(self.f, role), self.role)

    def test_a_tooth_of_the_line_is_taken_out(self):
        role = self.role.copy()
        line = np.flatnonzero((self.role == DOME) & (self.v[self.f].min(axis=1)[:, 0] == 5))
        role[line[5]] = SHELL  # one face across the line
        after = tailor.one_line(self.f, role)
        across = lambda r: sum(1 for a in range(len(r)) for b in range(a) if r[a] != r[b] and len(set(self.f[a]) & set(self.f[b])) == 2)
        self.assertLessEqual(across(after), across(self.role))

    def test_other_roles_are_left(self):
        role = self.role.copy()
        role[:6] = CAP
        self.assertTrue((tailor.one_line(self.f, role)[:6] == CAP).all())


class SlimTest(unittest.TestCase):
    """A Troll's sleeves are cut slimmer than his arms (`tailor.sleeves_slimmed`)."""

    def sleeve(self):
        # an upper arm 0.5 m long hanging from the origin: a barrel 13 cm round at the shoulder, 14 in the middle,
        # 8 at its hem at 0.9 of the way down, with 5 cm of bare arm below it; its head runs 5 cm up into the chest
        rows, around = np.linspace(0.05, -0.5, 23), 16
        angle = np.arange(around) * 2 * np.pi / around
        way = np.clip(-rows / 0.5, 0.0, 1.0)
        radius = np.interp(way, [0.0, 0.4, 0.9, 1.0], [0.13, 0.14, 0.08, 0.07])
        vertices = np.array([[0.3 + r * np.cos(a), r * np.sin(a), z] for z, r in zip(rows, radius) for a in angle])
        faces = np.array([[i * around + j, i * around + (j + 1) % around, (i + 1) * around + j] for i in range(len(rows) - 1) for j in range(around)]
                         + [[i * around + (j + 1) % around, (i + 1) * around + (j + 1) % around, (i + 1) * around + j] for i in range(len(rows) - 1) for j in range(around)])
        low = vertices[faces].mean(axis=1)[:, 2] < -0.45
        role = np.where(low, tailor.ROLES.index('skin'), tailor.ROLES.index('shell'))
        frame = lambda z: np.array([[1.0, 0, 0, 0.3], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1]])
        return {'v': vertices, 'f': faces, 'role': role}, {'rbicep_g': frame(0.0), 'rforearm_g': frame(-0.5)}, rows, radius

    def test_a_trolls_sleeve_is_a_tube_from_a_capped_top_down_to_where_the_arm_is_narrower(self):
        part, bones, rows, radius = self.sleeve()
        before = part['v'].copy()
        kept = tailor.sleeves_slimmed({'bicepr': part}, bones, 'pmg2', 'dress shirt')
        after = np.hypot(part['v'][:, 0] - 0.3, part['v'][:, 1]).reshape(len(rows), -1).mean(axis=1)
        way = -rows / 0.5
        top = tailor.SLIM['dress shirt']['g'][0] * 0.5  # 10.75 cm, under the arm's own 13
        self.assertAlmostEqual(after[np.argmin(np.abs(way))], top, delta=0.004)
        middle = np.argmin(np.abs(way - 0.4))
        self.assertAlmostEqual(after[middle], top, delta=0.004)  # no wider than its top: no barrel
        self.assertLess(after[middle], 0.8 * radius[middle])
        low = np.argmin(np.abs(way - 0.8))
        self.assertAlmostEqual(after[low], radius[low], delta=0.002)  # where the arm is narrower the sleeve lies on it as before
        self.assertTrue((np.diff(after[(way >= 0) & (way <= 0.9)]) < 2e-3).all())  # and it only narrows downward, to 2 mm: no shelf
        np.testing.assert_allclose(part['v'][way.repeat(16) >= 0.9], before[way.repeat(16) >= 0.9], atol=1e-9)  # the hem and the bare arm stay
        np.testing.assert_allclose(part['v'][:, 2], before[:, 2], atol=1e-9)  # drawn in level, not along the arm
        self.assertLess(kept['r'], 0.8)

    def test_the_other_bodies_sleeves_are_left(self):
        for body in ('pmh0', 'pfh2', 'pmd2', 'pmo2', 'pfe0'):
            part, bones, _, _ = self.sleeve()
            before = part['v'].copy()
            self.assertEqual(tailor.sleeves_slimmed({'bicepr': part}, bones, body, 'dress shirt'), {})
            np.testing.assert_array_equal(part['v'], before)

    def test_another_kind_of_shirt_is_left_on_a_troll(self):
        # the street vendor's and the bartender's work shirts are published as built: a rebuild leaves their sleeves
        for body in ('pmg0', 'pmg2', 'pfg0', 'pfg2'):
            part, bones, _, _ = self.sleeve()
            before = part['v'].copy()
            self.assertEqual(tailor.sleeves_slimmed({'bicepr': part}, bones, body, 'work shirt'), {})
            np.testing.assert_array_equal(part['v'], before)
        self.assertEqual(sorted(tailor.SLIM), ['dress shirt'])


class YokeTest(unittest.TestCase):
    def test_metres_to_a_hull_along_a_normal(self):
        planes = np.array([[1.0, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]])
        offsets = np.full(6, 0.5)
        points = np.array([[0.0, 0, 0], [0.2, 0, 0], [0.9, 0, 0]])
        normals = np.array([[1.0, 0, 0], [0, 0, 1], [1, 0, 0]])
        np.testing.assert_allclose(tailor._short_of(points, normals, planes, offsets), [0.5, 0.5, 0.0])

    def test_a_face_turned_over_is_eased_back(self):
        v, f = _sheet(8)
        place = np.arange(len(v))
        at = v.copy()
        middle = 4 * 9 + 4
        at[middle] += [1.6, 1.3, 0.0]  # past its neighbours: the faces round it fold over
        up = lambda p: np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])[:, 2]
        self.assertTrue((up(at) < 0).any())
        self.assertEqual(tailor._unturned(v, f, place, at, np.ones(len(v), bool)), 0)
        self.assertTrue((up(at) > 0).all())
        rim = (v[:, 0] % 8 == 0) | (v[:, 1] % 8 == 0)
        np.testing.assert_array_equal(at[rim], v[rim])

    def test_points_not_free_stay(self):
        v, f = _sheet(8)
        at = v.copy()
        at[4 * 9 + 4] += [1.6, 1.3, 0.0]
        before = at.copy()
        tailor._unturned(v, f, np.arange(len(v)), at, np.zeros(len(v), bool))
        np.testing.assert_array_equal(at, before)

    def test_a_shell_is_carried_along_its_normals_and_the_rest_stays(self):
        v, f = _ball(1.0)
        part = {'v': v, 'f': f, 'role': np.full(len(f), SHELL)}
        top = lambda points, shell, normals: [(shell[points[shell][:, 2] > 0.8], np.full(int((points[shell][:, 2] > 0.8).sum()), 0.1))]
        before, _, _, place, first, at, on = tailor._carried(part, top, 2)
        far = np.linalg.norm(at, axis=1)
        self.assertTrue((far[on] > 1.02).all() and (far[on] < 1.1 + 1e-9).all())
        np.testing.assert_allclose(at[~on], before[first][~on])
        np.testing.assert_array_equal(on[place], v[:, 2] > 0.8)

    def test_the_chest_is_carried_out_over_the_sleeves_head(self):
        pivot = np.array([0.20, 0.0, 0.05])
        chest_v, chest_f = _ball(0.2, rows=24, turns=48)
        arm_v, arm_f = _ball(0.07, centre=(0.25, 0.0, 0.03))
        chest = {'v': chest_v.copy(), 'f': chest_f, 'role': np.full(len(chest_f), SHELL)}
        sleeve = {'v': arm_v.copy(), 'f': arm_f, 'role': np.full(len(arm_f), SHELL)}
        with mock.patch.object(tailor.seams, 'plane', return_value=(pivot, np.array([1.0, 0.0, 0.0]))):
            notes = tailor.yoked(chest, {'l': sleeve}, {})
        chest_count, chest_most, arm_count, arm_most = notes['l']
        self.assertGreater(chest_count, 0)
        self.assertLessEqual(chest_most, tailor.YOKE[3])
        self.assertLessEqual(arm_most, tailor.YOKE[3])
        went = np.linalg.norm(chest['v'], axis=1) - np.linalg.norm(chest_v, axis=1)
        self.assertGreater(went.max(), 0.005)
        self.assertGreater(went.min(), -0.004)  # nothing is drawn in but by the evening
        far = np.linalg.norm(chest_v - pivot, axis=1) > tailor.YOKE[2] + 0.03
        np.testing.assert_allclose(chest['v'][far], chest_v[far])
        low = arm_v[:, 2] < pivot[2] - tailor.YOKE_ARM[0] - 0.02
        np.testing.assert_allclose(sleeve['v'][low], arm_v[low])  # the underarm stays the arm's
        self.assertEqual(notes['turned'], 0)

    def test_a_chest_with_no_shoulder_near_is_left(self):
        chest_v, chest_f = _ball(0.2)
        arm_v, arm_f = _ball(0.07, centre=(0.25, 0.0, 0.03))
        chest = {'v': chest_v.copy(), 'f': chest_f, 'role': np.full(len(chest_f), SHELL)}
        sleeve = {'v': arm_v.copy(), 'f': arm_f, 'role': np.full(len(arm_f), SHELL)}
        with mock.patch.object(tailor.seams, 'plane', return_value=(np.array([2.0, 0.0, 0.0]), np.array([1.0, 0.0, 0.0]))):
            notes = tailor.yoked(chest, {'l': sleeve}, {})
        self.assertEqual(notes, {'turned': 0})
        np.testing.assert_allclose(chest['v'], chest_v)
        np.testing.assert_array_equal(sleeve['v'], arm_v)


class DressTest(unittest.TestCase):
    def test_a_derby_shoe_stands_on_a_thinner_sole_than_the_work_boot(self):
        turn, tilt = np.meshgrid(np.linspace(0, 2 * np.pi, 48, endpoint=False), np.linspace(0.05, np.pi / 2, 16))
        foot = np.stack([0.045 * np.cos(turn) * np.cos(tilt), 0.13 * np.sin(turn) * np.cos(tilt), 0.075 * np.sin(tilt)], axis=-1).reshape(-1, 3) + [0.0, 0.03, 0.0]
        work, derby = boot.Last(foot, -0.003), boot.Last(foot, -0.003, style=boot.STYLES['derby shoes'])
        self.assertEqual(boot.STYLES['work boots'], {})
        self.assertLess(derby.slab, 0.6 * work.slab)
        v, f = boot.slab(derby)
        self.assertAlmostEqual(v[:, 2].max(), derby.ground + derby.slab, places=6)
        edges = np.sort(f[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1)
        self.assertTrue((np.unique(edges, axis=0, return_counts=True)[1] == 2).all())

    def test_a_dress_belt_has_a_frame_buckle_and_lies_on_the_waistband(self):
        turn = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        rings = [np.stack([0.15 * np.cos(turn), 0.11 * np.sin(turn), np.full(48, z)], axis=1) for z in np.linspace(0.7, 1.3, 13)]
        v = np.concatenate(rings + [[[0, 0, 0.7], [0, 0, 1.3]]])
        k = np.arange(48)
        j = (k + 1) % 48
        f = [np.column_stack([r * 48 + k, r * 48 + j, (r + 1) * 48 + j]) for r in range(12)] + [np.column_stack([r * 48 + k, (r + 1) * 48 + j, (r + 1) * 48 + k]) for r in range(12)]
        f += [np.column_stack([np.full(48, len(v) - 2), j, k]), np.column_stack([np.full(48, len(v) - 1), 12 * 48 + k, 12 * 48 + j])]
        worn = (v, np.concatenate(f))
        bones = {'belt_g': np.array([[1.0, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 1.0], [0, 0, 0, 1]])}
        plain = utility.made(bones, worn, pieces=())
        dress = utility.made(bones, worn, pieces=(), dress=True)
        buckle, strap = utility.ROLES.index('buckle'), utility.ROLES.index('strap')
        self.assertNotIn('buckle', plain[3])
        self.assertFalse((plain[2] == buckle).any())
        self.assertTrue((dress[2] == buckle).any())
        middle = lambda made: made[0][np.unique(made[1][made[2] == strap])][:, 2].mean()
        self.assertAlmostEqual(middle(plain) - middle(dress), utility.DRESS_DROP, places=3)
        frame, corner, size = dress[3]['buckle']
        np.testing.assert_allclose(size, utility.BUCKLE[:3])

    def test_a_dress_belts_loops_are_drawn_as_the_dress_trousers(self):
        self.assertEqual(utility.LOOP_SHADE, tailor.DRESS_SHADE)


if __name__ == '__main__':
    unittest.main()
