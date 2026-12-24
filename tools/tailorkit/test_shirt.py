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

    def test_every_copy_of_a_caps_point_is_drawn_in(self):
        over = _ball(1.0)
        v, f = _ball(0.3, centre=(0.9, 0.0, 0.0))
        role = np.where(v[f][:, :, 0].mean(axis=1) > 0.95, CAP, SHELL)
        f = f.copy()
        f[role == CAP] += len(v)  # the cap has its rim's points of its own, as at a texture seam
        v = np.concatenate([v, v])
        part = {'v': v.copy(), 'f': f, 'role': role}
        places = {'leg': tailor.mesh_ops.weld_ids(v, tailor.split.WELD)}
        self.assertGreater(tailor.drawn_under(part, over, (0.0, 0.0, 0.0), (0.0, 0.0, 1.0)), 0)
        self.assertEqual(tailor.torn({'leg': part}, places), {})

    def test_a_part_torn_while_it_was_cut_is_told_by_where_it_stands_open(self):
        v, f = _ball(0.3)
        f, cut = f.copy(), v[f].mean(axis=1)[:, 0] > 0.1
        f[cut] += len(v)  # in two maps, each with its own copies at the seam
        v = np.concatenate([v, v])
        seam = np.intersect1d(f[cut] - len(v) // 2, f[~cut])
        whole = {'v': v.copy(), 'f': f}
        self.assertEqual(tailor.gaping({'bicepl': whole}), {})
        open_top = {'v': v, 'f': f[v[f][:, :, 2].min(axis=1) < 0.25]}
        self.assertEqual(tailor.gaping({'chest': open_top}), {})  # the neck
        self.assertEqual(list(tailor.gaping({'bicepl': open_top})), ['bicepl'])
        one = seam[np.argmin(v[seam][:, 2])]
        for part in (whole, open_top):
            part['v'] = part['v'].copy()
            part['v'][one] += [0.0, 0.0, -0.01]  # one copy went before anyone read where the points were
        places = {'bicepl': tailor.mesh_ops.weld_ids(whole['v'], tailor.split.WELD)}
        self.assertEqual(tailor.torn({'bicepl': whole}, places), {})
        self.assertGreater(tailor.gaping({'bicepl': whole})['bicepl'], 0.009)
        self.assertIn('chest', tailor.gaping({'chest': open_top}))

    def test_a_hems_points_all_stand_out_with_the_cuff(self):
        points = np.array([[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.01, 0.0, 0.0], [0.0, 0.0, 0.02], [0.0, 0.0, 0.2], [0.0, 0.0, -0.05]])
        height = np.array([1e-17, -1e-17, 1.1e-16, -0.02, -0.2, 0.05])  # two copies on a seam and a third point on the hem; in the cuff; above it; the arm below
        share = tailor.cuff_share(points, height, np.array([0, 2]), tailor.CUFF)
        np.testing.assert_array_equal(share, [1.0, 1.0, 1.0, 1.0, 0.0, 0.0])
        np.testing.assert_array_equal(tailor.cuff_share(points, height, None, tailor.CUFF), [0.0, 1.0, 0.0, 1.0, 0.0, 0.0])  # no hem named: by its height alone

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


class SetInTest(unittest.TestCase):
    def test_the_points_at_a_texture_seam_are_eased_together(self):
        v, f = _sheet(8)
        seam = np.flatnonzero(v[:, 0] == 4)  # the sheet cut in two along its middle, each half with its own points there
        right = v[f].mean(axis=1)[:, 0] > 4
        split_f = f.copy()
        for k, point in enumerate(seam):
            split_f[right] = np.where(split_f[right] == point, len(v) + k, split_f[right])
        split_v = np.concatenate([v, v[seam]])
        mask = lambda p: p[:, 1] + 0.7 * p[:, 0] > 5  # not the same on the two sides of the seam
        whole, cut = tailor.mask_eased(v, f, mask(v)), tailor.mask_eased(split_v, split_f, mask(split_v))
        np.testing.assert_allclose(cut[len(v):], cut[seam])  # apart, they were drawn on by different amounts: a tear
        np.testing.assert_allclose(cut[:len(v)], whole)  # and the cut sheet is eased as the whole one is
        self.assertTrue((whole[~mask(v)] == 0).all())
        self.assertTrue(((whole > 0) & (whole < 1)).any())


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

    def test_what_a_shell_shares_with_a_collar_stays_on_it(self):
        v, f = _ball(1.0)
        high = v[f][:, :, 2].min(axis=1) > 0.9  # its top a collar, on points of its own as a crease has them
        role = np.where(high, tailor.ROLES.index('collar'), SHELL)
        used = np.unique(f[high])
        apart = f.copy()
        apart[high] = len(v) + np.searchsorted(used, f[high])
        part = {'v': np.concatenate([v, v[used]]), 'f': apart, 'role': role}
        lift = lambda points, shell, normals: [(shell[points[shell][:, 2] > 0.5], np.full(int((points[shell][:, 2] > 0.5).sum()), 0.1))]
        before, _, _, place, first, at, on = tailor._carried(part, lift, 2)
        shared = np.intersect1d(place[f[~high]], place[len(v):])
        self.assertTrue(len(shared))
        np.testing.assert_array_equal(at[shared], before[first][shared])
        self.assertTrue(on.any())

    def test_a_sleeves_cap_goes_with_its_head(self):
        self.closed_after_the_yoke('cap')

    def test_what_else_closes_a_sleeve_goes_with_its_head_too(self):
        self.closed_after_the_yoke('dome')  # left behind, it tore the Fit Human male's sleeves open by 5 mm (2026-12-23)

    def closed_after_the_yoke(self, closing):
        pivot = np.array([0.20, 0.0, 0.05])
        chest_v, chest_f = _ball(0.2, rows=24, turns=48)
        arm_v, arm_f = _ball(0.07, centre=(0.25, 0.0, 0.03))
        chest = {'v': chest_v.copy(), 'f': chest_f, 'role': np.full(len(chest_f), SHELL)}
        hidden = arm_v[arm_f].mean(axis=1)[:, 0] < 0.21
        used = np.unique(arm_f[hidden])  # the cap on points of its own, as a texture's seam leaves them
        apart = arm_f.copy()
        apart[hidden] = len(arm_v) + np.searchsorted(used, arm_f[hidden])
        v = np.concatenate([arm_v, arm_v[used]])
        sleeve = {'v': v.copy(), 'f': apart, 'role': np.where(hidden, tailor.ROLES.index(closing), SHELL)}
        with mock.patch.object(tailor.seams, 'plane', return_value=(pivot, np.array([1.0, 0.0, 0.0]))):
            tailor.yoked(chest, {'l': sleeve}, {})
        self.assertGreater(np.abs(sleeve['v'] - v).max(), 0.001)
        self.assertEqual(tailor.loops(sleeve['v'], sleeve['f']), [])  # closed as it was: no edge of it has opened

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


class BeltedTest(unittest.TestCase):
    """A shirt 15 cm round with a belly, that turns under 3 cm lower in front than behind, over trousers 14 cm round."""
    WAIST, TOP = np.array([0.0, 0.0, 1.0]), 0.99
    BONES = {'belt_g': np.array([[1, 0, 0, 0.0], [0, 1, 0, 0.0], [0, 0, 1, 1.0], [0, 0, 0, 1.0]])}

    def shirt(self, dip=0.03, around=48, rows=14, tip=0.93):
        turn = np.arange(around) * 2 * np.pi / around
        hem = 0.995 - dip * (1 + np.cos(turn)) / 2  # lowest in front
        v, f, role = [], [], []
        for share in np.linspace(1.0, 0.0, rows):  # the cloth, from 20 cm over the waist down to its line
            z = hem + share * (1.2 - hem)
            r = 0.15 + 0.03 * np.exp(-((z - 1.08) / 0.05) ** 2)
            v.append(np.column_stack([r * np.sin(turn), r * np.cos(turn), z]))
        for k, r in enumerate((0.12, 0.06), 1):  # and what is hidden under it, down to a point
            v.append(np.column_stack([r * np.sin(turn), r * np.cos(turn), hem - 0.008 * k]))
        for ring in range(len(v) - 1):
            for i in range(around):
                j = (i + 1) % around
                a, b, c, d = ring * around + i, ring * around + j, (ring + 1) * around + i, (ring + 1) * around + j
                f += [(a, b, c), (b, d, c)]
                role += [SHELL if ring < rows - 1 else tailor.ROLES.index('dome')] * 2
        last = (len(v) - 1) * around
        v = np.concatenate(v + [np.array([[0.0, 0.0, tip]])])
        f += [(last + i, last + (i + 1) % around, len(v) - 1) for i in range(around)]
        role += [tailor.ROLES.index('dome')] * around
        f = np.array(f)
        first = v[f[0]]
        outward = np.cross(first[1] - first[0], first[2] - first[0])[:2] @ first[0, :2] > 0
        return {'v': v, 'f': f if outward else f[:, ::-1], 'role': np.array(role)}

    def belted(self, shirt):
        from tools.armorkit.test_lanyard import cylinder
        with mock.patch.object(tailor.seams, 'plane', return_value=(self.WAIST, np.array([0.0, 0.0, 1.0]))):
            return tailor.belted(shirt, cylinder((0.0, 0.0), 0.14, 0.7, 1.05, around=96), self.BONES, self.TOP, np.full(16, 0.145))

    def line(self, shirt):
        return np.intersect1d(shirt['f'][shirt['role'] == SHELL], shirt['f'][shirt['role'] != SHELL])

    def test_the_shirt_ends_at_the_belts_top_and_its_belly_stands_as_it_stood(self):
        was, now = self.shirt(), self.shirt()
        self.assertLess(was['v'][self.line(was)][:, 2].min(), self.TOP - 0.02)
        self.assertGreater(self.belted(now), 0.02)
        line = now['v'][self.line(now)]
        self.assertGreater(line[:, 2].min(), self.TOP)
        self.assertLess(line[:, 2].max(), self.TOP + 0.01)
        cloth = np.unique(now['f'][now['role'] == SHELL])
        r, z = np.hypot(*now['v'][cloth, :2].T), now['v'][cloth, 2]
        high = z > 1.01
        np.testing.assert_allclose(r[high], (0.15 + 0.03 * np.exp(-((z - 1.08) / 0.05) ** 2))[high], atol=0.004)  # the same belly, no shelf
        self.assertGreater(r.min(), 0.145)  # and nowhere inside the waist's envelope

    def test_what_is_hidden_turns_in_behind_the_belt_and_reaches_as_deep(self):
        now = self.shirt()
        self.belted(now)
        hidden = np.setdiff1d(now['f'][now['role'] != SHELL], self.line(now))
        front = hidden[now['v'][hidden, 1] > 0.02]
        self.assertLess(np.hypot(*now['v'][front, :2].T).max(), 0.14)
        self.assertAlmostEqual(now['v'][hidden, 2].min(), 0.93, places=3)
        self.assertEqual([len(loop) for loop in tailor.loops(now['v'], now['f'])], [48])  # open at its top alone, as it was

    def test_a_tail_lies_inside_the_trousers_narrowest_side_within_the_turn(self):
        from tools.armorkit.test_lanyard import cylinder
        v, f = cylinder((0.0, 0.0), 0.14, 0.7, 1.05, around=96)
        turn = np.arctan2(v[:, 0], v[:, 1])
        v[:, :2] *= (1 + 0.08 * np.cos(4 * turn))[:, None]  # a waist of four corners
        now = self.shirt()
        with mock.patch.object(tailor.seams, 'plane', return_value=(self.WAIST, np.array([0.0, 0.0, 1.0]))):
            tailor.belted(now, (v, f), self.BONES, self.TOP, np.full(16, 0.13))
        hidden = np.setdiff1d(now['f'][now['role'] != SHELL], self.line(now))
        p = now['v'][hidden]
        p = p[(p[:, 2] < self.TOP - 0.002) & (p[:, 2] > self.TOP - 0.028)]
        self.assertGreater(len(p), 20)
        for turned in np.radians((-8, 0, 8)):
            at = np.arctan2(p[:, 0], p[:, 1]) + turned
            self.assertLess((np.hypot(p[:, 0], p[:, 1]) - 0.14 * (1 + 0.08 * np.cos(4 * at))).max(), 0.0)

    def test_a_proud_buckle_keeps_its_back_and_stands_further_out(self):
        from tools.armorkit.test_lanyard import cylinder
        trousers = cylinder((0.0, 0.0), 0.14, 0.7, 1.05, around=96)
        (_, was, size), (_, now, thicker) = (utility.made(self.BONES, trousers, (), dress=True, proud=proud)[3]['buckle'] for proud in (0.0, 0.003))
        np.testing.assert_allclose(now, was)
        np.testing.assert_allclose(thicker - size, [0.0, 0.0, 0.003])

    def test_a_fit_shirt_curves_in_behind_its_belts_strap_and_leaves_the_buckle_clear(self):
        from tools.armorkit.test_lanyard import cylinder
        from tools.tailorkit import waist
        trousers, now = cylinder((0.0, 0.0), 0.14, 0.7, 1.05, around=96), self.shirt()
        with mock.patch.object(tailor.seams, 'plane', return_value=(self.WAIST, np.array([0.0, 0.0, 1.0]))):
            tailor.belted(now, trousers, self.BONES, self.TOP, np.full(16, 0.152))  # held out to a waist wider than the buckle stands
        was = now['v'].copy()
        bones = {'belt_g': self.BONES['belt_g'] + np.array([[0] * 4, [0] * 4, [0, 0, 0, self.TOP - tailor.STRAP[0] / 2 + utility.DRESS_DROP - 1.0], [0] * 4])}
        buckle = utility.made(bones, trousers, (), dress=True)[3]['buckle']
        read = lambda: waist.buckled((now['v'], now['f']), buckle, self.WAIST)
        self.assertIn('standing straight', ' '.join(waist.covered(read())))
        with mock.patch.object(tailor.seams, 'plane', return_value=(self.WAIST, np.array([0.0, 0.0, 1.0]))):
            self.assertGreater(tailor.rounded_in(now, trousers, self.BONES, self.TOP), 0.004)
        self.assertEqual(waist.covered(read()), [])
        line = now['v'][self.line(now)]
        self.assertLess(np.hypot(*line[:, :2].T).max(), 0.14 + tailor.STRAP_OFF + tailor.STRAP[1])  # out from behind the strap's face, all round
        np.testing.assert_array_equal(now['v'][:, 2], was[:, 2])
        high = was[:, 2] > self.WAIST[2] + tailor.ROUNDED[0]
        np.testing.assert_array_equal(now['v'][high], was[high])  # the belly stands as it stood

    def test_a_fold_the_line_doubles_back_in_is_drawn_up_too(self):
        from tools.tailorkit import waist
        now = self.shirt()
        line = self.line(now)
        fold = line[np.argsort(np.abs(np.arctan2(now['v'][line, 0], now['v'][line, 1]) - 1.2))[:3]]
        now['v'][fold[1], :2] = now['v'][fold[0], :2] * 1.02  # two of its points in one direction, one 15 mm lower
        now['v'][fold[1], 2] -= 0.015
        read = lambda: waist.edge((now['v'], now['f']), now['role'] == SHELL, self.BONES, self.TOP, self.WAIST)
        self.assertIn('hangs', ' '.join(waist.failures({}, None, read())))
        self.belted(now)
        self.assertEqual(read()['under'], 0.0)
        self.assertEqual(waist.failures({}, None, read()), [])

    def test_a_crease_folded_inward_over_the_belt_is_laid_open(self):
        from tools.tailorkit import waist
        now = self.shirt()
        cloth, v = now['role'] == SHELL, now['v']
        turn = np.arctan2(v[:, 0], v[:, 1])
        k = np.flatnonzero((np.abs(v[:, 2] - 1.05) < 0.012) & (np.abs(turn - 2.0) < 0.07))[0]
        spun = turn[k] + 0.35  # one point pulled sideways past its neighbour
        v[k, :2] = np.hypot(*v[k, :2]) * np.array([np.sin(spun), np.cos(spun)])
        read = lambda at: waist.edge((at, now['f']), cloth, self.BONES, 0.9, self.WAIST)
        self.assertIn('look inward', ' '.join(waist.failures({}, None, read(v))))
        out = tailor.laid_open(v, now['f'], cloth, np.array([0.0, 0.0, 1.0]), self.WAIST)
        self.assertEqual(read(out)['overturned'], 0.0)
        self.assertLess((np.linalg.norm(out - v, axis=1) > 1e-9).sum(), 12)

    def test_a_shirt_held_out_to_its_waists_measure_stays_whole_along_its_texture_seams(self):
        now = self.shirt(dip=0.0, around=24, rows=4)
        v, f, role = now['v'], now['f'].copy(), now['role']
        first = np.arange(len(f)) % 48 < 12  # cut in two maps: each face's points of its own map's copy
        f[first] += len(v)
        f[role != SHELL] += 2 * len(v)  # and what is hidden in a third
        now = {'v': np.concatenate([v] * 4), 'f': f, 'role': role}
        places = {'chest': tailor.mesh_ops.weld_ids(now['v'], tailor.split.WELD)}
        with mock.patch.object(tailor.seams, 'plane', return_value=(self.WAIST, np.array([0.0, 0.0, -1.0]))), \
                mock.patch.object(tailor.seams, 'envelope', return_value=[0.18] * 16):
            moved = tailor.held_to_contract({'chest': now}, self.BONES, 'pmh0', tailor.seams.load_contract(), joints=('waist',))
        self.assertGreater(moved['chest waist'], 0.005)
        self.assertEqual(tailor.torn({'chest': now}, places), {})
        used = np.unique(f)
        now['v'][used[np.argmax(now['v'][used, 0])]] += 0.004  # one copy moved alone
        self.assertEqual(list(tailor.torn({'chest': now}, places)), ['chest'])

    def test_a_hole_over_the_belt_is_read_from_the_inside_that_shows_through_it(self):
        from tools.tailorkit import waist
        now = self.shirt()
        cloth, middle = now['role'] == SHELL, now['v'][now['f']].mean(axis=1)
        read = lambda keep: waist.edge((now['v'], now['f'][keep]), cloth[keep], self.BONES, 0.9, self.WAIST)
        whole = read(np.ones(len(cloth), bool))
        self.assertLess(whole['undrawn'], waist.UNDRAWN / 10)
        self.assertEqual(waist.failures({}, None, whole), [])
        turn = np.arctan2(middle[:, 0], middle[:, 1])
        flank = (np.abs(turn - 2.0) < 0.5) & cloth
        now['v'][:, :2] *= np.where(np.abs(np.arctan2(now['v'][:, 0], now['v'][:, 1]) - 2.0) < 0.07, 0.8, 1.0)[:, None]  # a deep fold
        gone = flank & (np.abs(middle[:, 2] - 1.06) < 0.015) & (turn > 2.0)
        self.assertGreater(gone.sum(), 1)
        self.assertGreater(read(~gone)['undrawn'], waist.UNDRAWN)
        self.assertIn('seen from behind', ' '.join(waist.failures({}, None, read(~gone))))

    def test_a_shirt_that_ends_over_the_belt_is_left(self):
        was, now = self.shirt(dip=0.0), self.shirt(dip=0.0)
        self.assertEqual(self.belted(now), 0.0)
        np.testing.assert_array_equal(now['v'], was['v'])

    def test_what_is_hidden_hangs_as_a_tail_and_leans_in(self):
        now = self.shirt()
        self.belted(now)
        hidden = np.setdiff1d(now['f'][now['role'] != SHELL], self.line(now))
        hung, r = self.TOP - now['v'][hidden, 2], np.hypot(*now['v'][hidden, :2].T)
        tail = (hung > 0) & (hung < 0.03)
        self.assertGreater(tail.sum(), 20)
        self.assertGreater(r[tail].min(), 0.12)  # not closing at once, as the body does
        self.assertLess(r[tail].max(), 0.14)

    def test_a_shallow_hidden_end_is_let_down_to_hang_as_deep_as_a_bend_lifts_it(self):
        was, now = self.shirt(dip=0.01, tip=0.972), self.shirt(dip=0.01, tip=0.972)  # 13 to 23 mm under its line, as a Fit body's
        self.assertGreater(self.belted(now), 0.0)
        hidden = np.setdiff1d(now['f'][now['role'] != SHELL], self.line(now))
        self.assertGreater(was['v'][hidden, 2].min(), self.TOP - 0.025)
        self.assertLess(now['v'][hidden, 2].min(), self.TOP + 0.002 - tailor.TAIL_DEEP + 0.004)
        hung, r = self.TOP - now['v'][hidden, 2], np.hypot(*now['v'][hidden, :2].T)
        self.assertLess(r[hung > 0.004].max(), 0.14)  # and inside the trousers all the way
        np.testing.assert_array_equal(now['v'][np.unique(now['f'][now['role'] == SHELL]), 2] >= self.TOP, True)

    def test_trousers_let_in_behind_the_belt_leave_the_shirt_to_be_seen_when_the_chest_leans(self):
        from tools.armorkit.test_lanyard import cylinder
        from tools.tailorkit import waist
        shirt, (v, f), belt = self.shirt(), cylinder((0.0, 0.0), 0.14, 0.7, 1.05, around=96), cylinder((0.0, 0.0), 0.146, 0.962, self.TOP, around=96)
        self.belted(shirt)
        steps = np.linspace(0.7, 1.05, 71)  # rings close enough to shape
        ring = np.unique(v[:, :2].round(9), axis=0)
        ring = ring[np.hypot(*ring.T) > 0.1]
        ring = ring[np.argsort(np.arctan2(*ring.T))]
        n = len(ring)
        v = np.concatenate([np.column_stack([ring, np.full(n, z)]) for z in steps])
        f = np.array([face for k in range(len(steps) - 1) for i in range(n) for j in [(i + 1) % n]
                      for face in ((k * n + i, (k + 1) * n + i, k * n + j), (k * n + j, (k + 1) * n + i, (k + 1) * n + j))])
        first = v[f[0]]
        if np.cross(first[1] - first[0], first[2] - first[0])[:2] @ first[0, :2] < 0:
            f = f[:, ::-1]
        trousers = {'v': v.copy(), 'f': f}
        full = waist.bared((shirt['v'], shirt['f']), (v, f), belt, self.BONES, self.TOP, self.WAIST)
        self.assertGreater(tailor.let_in(trousers, self.BONES, self.TOP), 0.03)
        now = waist.bared((shirt['v'], shirt['f']), (trousers['v'], f), belt, self.BONES, self.TOP, self.WAIST)
        self.assertTrue(waist.failures(full), full)  # told of standing full under the shirt
        self.assertEqual(waist.failures(now), [], now)
        flags = shirt['role'] == tailor.ROLES.index('dome')
        poked = waist.poked((shirt['v'], shirt['f']), flags, (trousers['v'], f), belt, self.BONES, self.TOP, self.WAIST)
        self.assertEqual(waist.failures(now, poked), [], poked)
        out = shirt['v'].copy()  # a tail that hangs out at one hip
        hip = np.setdiff1d(shirt['f'][flags], self.line(shirt))
        hip = hip[(out[hip, 0] > 0.05) & (out[hip, 2] > self.TOP - 0.04)]
        self.assertGreater(len(hip), 5)
        out[hip, :2] *= 0.155 / np.hypot(*out[hip, :2].T)[:, None]
        out[hip, 2] -= 0.02
        poked = waist.poked((out, shirt['f']), flags, (trousers['v'], f), belt, self.BONES, self.TOP, self.WAIST)
        self.assertIn("hidden end", waist.failures(now, poked)[0])
        below = v[:, 2] < self.TOP - tailor.LET_IN[0] - 1e-9
        np.testing.assert_array_equal(trousers['v'][below], v[below])
        np.testing.assert_array_equal(trousers['v'][:, 2], v[:, 2])  # as far up into the shirt as they ran


class NecklineTest(unittest.TestCase):
    def setUp(self):
        self.pivot = np.array([0.0, 0.0, 1.5])
        self.reach = lambda angle, height: np.full(np.shape(angle), 0.06)
        angle = np.arange(72) * 2 * np.pi / 72
        height = 1.5 + 0.01 * np.cos(angle)  # lower behind: its own slope, which stays
        self.even = height.copy()
        height[30:33] -= 0.007
        height[40] += 0.006
        self.rim = np.stack([0.071 * np.sin(angle), 0.071 * np.cos(angle), height], axis=1)

    def test_a_stepping_neckline_is_made_even_and_keeps_its_slope(self):
        points, line, off = tailor.levelled(self.rim, self.rim, self.reach, self.pivot)
        np.testing.assert_allclose(points, line, atol=1e-9)
        self.assertGreater(off, 0.004)
        self.assertLess(np.abs(line[:, 2] - self.even).max(), 0.0035)  # under half the dent, spread out
        self.assertLess(np.abs(np.diff(line[:, 2])).max(), 0.0015)
        np.testing.assert_allclose(np.hypot(line[:, 0], line[:, 1]), 0.071, atol=5e-4)

    def test_an_edge_that_doubles_back_runs_one_way_round(self):
        self.rim[[10, 11]] = self.rim[[11, 10]]
        for rim in (self.rim, self.rim[::-1]):
            _, line, _ = tailor.levelled(rim, rim, self.reach, self.pivot)
            step = np.diff(np.unwrap(np.arctan2(line[:, 0], line[:, 1])))
            self.assertTrue((np.sign(step) == np.sign(step.sum())).all())
            self.assertGreater(np.abs(step).min(), np.radians(0.9))

    def test_the_shirt_goes_with_its_edge_and_is_left_farther_down(self):
        near, far = self.rim + [0.0, 0.0, -0.004], self.rim + [0.0, 0.0, -0.05]
        points, line, _ = tailor.levelled(np.concatenate([near, far, self.rim[5:6]]), self.rim, self.reach, self.pivot)
        self.assertGreater(np.linalg.norm(points[:72] - near, axis=1).max(), 0.003)
        np.testing.assert_allclose(points[72:144], far)
        np.testing.assert_allclose(points[-1], line[5])  # a texture seam's second copy of an edge's point goes where it goes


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
