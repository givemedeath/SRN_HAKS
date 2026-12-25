"""The gangers' pilot (2026-12-22): motifs, a T-shirt's print and chains, fingerless gloves, knee shells, the gear
belt and the street jacket's cut and paint."""
import copy
import unittest
from unittest import mock

import numpy as np

from tools.armorkit import export
from tools.tailorkit import design, gear, jacket, motif, tailor
from tools.tailorkit.test_bag import trunk
from tools.tailorkit.test_uniform import MARKS, NECK, TrousersTest, _chest, _shirt

L = export.LAYERS


def _frame(x, y, z):
    frame = np.eye(4)
    frame[:3, 3] = (x, y, z)
    return frame


def _tube(x, radius, low, high):
    vertices, faces = trunk(radius=radius, low=low, high=high)
    return vertices + np.array([x, 0.0, 0.0]), faces


class MotifTest(unittest.TestCase):
    def test_a_sun_sign_is_a_ring_and_four_sides_of_rays(self):
        size = 0.1
        self.assertFalse(motif.sun_sign(0.0, 0.0, size))
        self.assertTrue(motif.sun_sign(0.025, 0.0, size) and motif.sun_sign(0.0, -0.025, size))  # its ring
        for u, v in ((0.0065, 0.09), (0.09, 0.0065), (-0.0065, -0.09), (-0.09, -0.0065)):  # a long ray to each side
            self.assertTrue(motif.sun_sign(u, v, size))
        self.assertTrue(motif.sun_sign(0.0195, 0.07, size) and not motif.sun_sign(0.0195, 0.09, size))  # the outer rays are the shorter
        self.assertFalse(motif.sun_sign(0.07, 0.07, size))  # nothing between its sides
        self.assertFalse(motif.sun_sign(0.0065, 0.11, size))  # nor past its size

    def test_a_print_is_one_the_kit_draws(self):
        self.assertEqual(design.CHOICES['shirt', 'print'][:-1], motif.PRINTS)
        self.assertTrue(motif.printed('sun sign', 0.025, 0.0, 0.1))

    def test_a_woven_band_has_its_borders_and_repeats_down_its_length(self):
        wide = 0.048
        thread = wide / motif.THREADS
        along, across = np.meshgrid((np.arange(48) + 0.5) * thread, (np.arange(motif.THREADS) + 0.5) * thread, indexing='ij')  # each thread's middle
        picked = motif.woven(along, across, wide)
        self.assertEqual(set(np.unique(picked)), {0, 1, 2, 3})
        self.assertTrue((picked[:, 0] == 2).all() and (picked[:, -1] == 2).all())  # a line along either edge
        again = motif.woven(along + motif.REPEAT * thread, across, wide)
        np.testing.assert_array_equal(picked, again)
        self.assertFalse((picked == motif.woven(along + 3 * thread, across, wide)).all())


    def test_every_band_is_stepped_to_its_threads_and_comes_round_again(self):
        for band in motif.BANDS:
            total, period = motif.threads(band), motif.repeat(band)
            along, across = np.meshgrid(np.arange(2 * period) + 0.5, np.arange(total) + 0.5, indexing='ij')
            picked = motif.woven(along, across, float(total), band)
            self.assertTrue(((picked >= 0) & (picked < motif.CODES)).all(), band)
            np.testing.assert_array_equal(picked[:period], picked[period:], band)
            self.assertGreaterEqual(len(np.unique(picked)), 3, band)
        self.assertEqual(set(np.unique(motif.woven(*np.meshgrid(np.arange(60) + 0.5, np.arange(41) + 0.5, indexing='ij'), 41.0, 'border'))), set(range(motif.CODES)) - {3})

    def test_worn_thread_is_uneven_faded_and_worn_through_in_places(self):
        rng = np.random.default_rng(3)
        points = rng.uniform(0.0, 0.3, (20000, 3))
        picked = np.tile([0, 1, 2, 1], 5000)
        shades = [40.0, 128.0, 192.0]
        new, tint = motif.worn(points, picked, shades, 0.0, 5)
        np.testing.assert_array_equal(new, picked)  # unworn: nothing through, only the yarns' own unevenness
        self.assertTrue((tint[picked == 0] == 40.0).all())
        self.assertLess(np.abs(tint[picked == 1] - 128.0).max(), motif.WORN[0] / 2 + 1e-9)
        worn, faded = motif.worn(points, picked, shades, 0.8, 5)
        through = (worn == 0) & (picked > 0)
        self.assertTrue(0.01 < through.mean() < 0.25)
        self.assertLess(faded[(picked == 2) & ~through].mean(), tint[picked == 2].mean() - 5)  # drawn towards the ground


class TeeTest(unittest.TestCase):
    def test_a_print_is_on_the_chests_front_in_the_second_cloth(self):
        plain = _shirt('tee', stripe=None, patch=None)
        points, layer, _ = _chest({**plain, 'print': 'sun sign'})
        inked = layer == L['cloth2']
        self.assertTrue(inked.any())
        middle = NECK - tailor.PRINT[0] * MARKS['tall']
        self.assertLess(np.hypot(points[inked, 0], points[inked, 2] - middle).max(), tailor.PRINT[1] + 0.005)
        self.assertFalse((_chest({**plain, 'print': 'sun sign'}, front=False)[1] == L['cloth2']).any())
        self.assertFalse((_chest(plain)[1] == L['cloth2']).any())

    def test_chains_hang_from_the_neck_in_metal(self):
        plain = _shirt('tee', stripe=None, patch=None)
        points, layer, _ = _chest({**plain, 'necklace': True}, step=0.001)
        links = layer == L['metal1']
        self.assertTrue(links.any())
        self.assertLess(NECK - points[links, 2].min(), tailor.NECKLACE[1][1] + 0.005)
        self.assertLess(np.abs(points[links, 0]).max(), tailor.NECKLACE[1][0] + 1e-6)
        self.assertFalse((_chest(plain, step=0.001)[1] == L['metal1']).any())

    def test_a_dark_shirt_is_drawn_low_for_the_neutral_row(self):
        plain = _shirt('tee', stripe=None, patch=None)
        usual, dark = _chest(plain), _chest({**plain, 'dark': True})
        cloth = usual[1] == L['cloth1']
        self.assertGreater(usual[2][cloth].mean(), 140)
        self.assertLess(abs(dark[2][cloth].mean() - tailor.DARK_SHADE), 12)
        np.testing.assert_array_equal(usual[1], dark[1])

    def test_a_dark_cut_off_has_its_hide_drawn_low_and_nothing_else(self):
        plain = _shirt('tee', stripe=None, patch=None, vest='cut-off')
        usual, dark = _chest(plain), _chest({**plain, 'dark_vest': True})
        hide = usual[1] == L['cloth2']
        self.assertGreater(usual[2][hide].mean(), 140)
        self.assertLess(abs(dark[2][hide].mean() - tailor.DARK_VEST), 14)
        np.testing.assert_array_equal(usual[1], dark[1])
        np.testing.assert_array_equal(usual[2][~hide], dark[2][~hide])  # its studs, its patch and the shirt under it as they were

    def test_a_dark_shirts_forearm_sleeves_are_drawn_as_low_as_its_chest(self):
        turn, z = np.meshgrid(np.linspace(-np.pi, np.pi, 120, endpoint=False), np.arange(0.952, 1.199, 0.004), indexing='ij')
        ring = np.stack([np.cos(turn.ravel()), np.sin(turn.ravel()), 0 * turn.ravel()], axis=1)
        points = np.array([0.3, 0.0, 0.0]) + 0.04 * ring + np.outer(z.ravel(), [0.0, 0.0, 1.0])
        line = (np.array([0.3, 0.0, 1.20]), np.array([0.3, 0.0, 0.95]))
        sleeves = {'kind': 'shirt sleeves', **design.DEFAULTS['forearms']['shirt sleeves'], 'cuff': 'elastic'}
        drawn = {}
        for dark in (False, True):
            marks = {'shirt': _shirt('hoodie', dark=dark), 'forearms': sleeves}
            drawn[dark] = tailor.paint_sleeve('forer', points, np.full(len(points), tailor.ROLES.index('shell')), ring, line, marks, wear=0.0)
        cloth = drawn[False][1] == L['cloth1']
        self.assertGreater(drawn[False][0][cloth].mean(), 140)
        self.assertLess(abs(drawn[True][0][cloth].mean() - tailor.DARK_SHADE), 12)
        np.testing.assert_array_equal(drawn[False][1], drawn[True][1])

    def test_a_print_shows_between_a_cut_offs_fronts_in_its_own_channel(self):
        designed = copy.deepcopy(design.load('gang-koshari'))
        self.assertEqual(tailor.unbuilt_settings(designed), [])
        designed['garments']['shirt']['vest'] = 'cut-off'
        self.assertEqual(tailor.unbuilt_settings(designed), [])
        designed['garments']['shirt']['vest'] = 'hi-vis'
        self.assertTrue(any('print under a high-visibility vest' in reason for reason in tailor.unbuilt_settings(designed)))
        plain = _shirt('tee', stripe=None, patch=None)
        points, layer, shade = _chest({**plain, 'print': 'skull', 'vest': 'cut-off'})
        inked = layer == L['leather2']
        self.assertTrue(inked.any())
        self.assertLess(np.abs(points[inked, 0]).max(), tailor.PRINT_INK[2] + 1e-6)  # between the fronts, which hang open over it
        self.assertTrue((layer == L['cloth2']).any())  # the vest itself
        self.assertFalse((_chest({**plain, 'vest': 'cut-off'})[1] == L['leather2']).any())
        self.assertGreater(shade[inked].mean(), 170)
        self.assertLess(_chest({**plain, 'print': 'skull', 'vest': 'cut-off', 'ink': 'dark'})[2][inked].mean(), 60)

    def test_each_print_is_drawn_within_its_reach(self):
        u, v = np.meshgrid(np.linspace(-0.3, 0.3, 301), np.linspace(-0.3, 0.3, 301))
        for name in motif.PRINTS:
            drawn = motif.printed(name, u, v, 0.1)
            self.assertTrue(0.004 < drawn.mean() < 0.25, name)
            self.assertLess(np.hypot(u, v)[drawn].max(), 0.1 * motif.SPAN[name] * 1.2, name)
            np.testing.assert_array_equal(drawn, motif.printed(name, 2 * u, 2 * v, 0.2), name)  # by size alone


class GloveTest(unittest.TestCase):
    LINE = (np.array([0.3, 0.0, 1.2]), np.array([0.3, 0.0, 0.95]))

    def _hand(self, **how):
        turn, z = np.meshgrid(np.linspace(-np.pi, np.pi, 90, endpoint=False), np.arange(0.80, 0.97, 0.002), indexing='ij')
        ring = np.stack([np.cos(turn.ravel()), np.sin(turn.ravel()), 0 * turn.ravel()], axis=1)
        points = np.array([0.3, 0.0, 0.0]) + 0.03 * ring + np.outer(z.ravel(), [0.0, 0.0, 1.0])
        _, layer, _ = tailor.paint_arm('handr', points, np.full(len(points), tailor.ROLES.index('shell')), ring, self.LINE, wear=0.0, **how)
        return 0.95 - points[:, 2], layer  # metres past the wrist

    def test_a_fingerless_gloves_fingers_are_skin_past_the_cut(self):
        past, layer = self._hand(fingerless=0.15)
        cut = tailor.FINGERLESS[0] * 0.15
        self.assertTrue((layer[past > cut + 0.001] == L['skin']).all())
        self.assertFalse((layer[(past > 0.004) & (past < cut - 0.001)] == L['skin']).any())
        self.assertTrue((layer == L['metal1']).any())  # its strap's snap

    def test_a_gloves_cuff_inside_a_bare_wrist_is_drawn_as_skin(self):
        past, layer = self._hand(bare_wrist=True)
        self.assertTrue((layer[past < 0.0] == L['skin']).all())
        self.assertFalse((layer[past > 0.004] == L['skin']).any())

    def test_a_whole_glove_has_no_skin(self):
        self.assertFalse((self._hand()[1] == L['skin']).any())

    def test_fingerless_gloves_are_gloves(self):
        designed = copy.deepcopy(design.load('gang-koshari'))
        self.assertEqual(designed['garments']['hands']['kind'], 'fingerless gloves')
        self.assertIn('fingerless gloves', tailor.GLOVED)
        designed['garments']['forearms'] = {'kind': 'knit sleeves', 'from': 0.16, 'marks': True}
        self.assertTrue(any('fingerless gloves' in reason for reason in tailor.unbuilt_settings(designed)))


class KneeShellTest(unittest.TestCase):
    def _parts(self):
        parts = {}
        for side, out in (('l', -1.0), ('r', 1.0)):
            for token, low, high in (('shin', 0.10, 0.52), ('leg', 0.52, 0.95)):
                v, f = _tube(out * 0.1, 0.06, low, high)
                parts[token + side] = {'v': v, 'f': f, 'role': np.zeros(len(f), int)}
        return parts

    def test_a_shell_stands_on_each_shins_front_over_the_knee(self):
        parts = self._parts()
        before = {token: len(part['f']) for token, part in parts.items()}
        open_before = tailor.gaping(parts)
        added = tailor.knee_shells(parts, TrousersTest.LEGS)
        self.assertEqual(tailor.gaping(parts), open_before)  # a shell has no back: that is no opening of the shin
        self.assertNotEqual(tailor.gaping({token: {'v': part['v'], 'f': part['f']} for token, part in parts.items()}), open_before)
        half_w, half_h, drop, rim, crown = tailor.KNEE_SHELL[:5]
        for side, out in (('l', -1.0), ('r', 1.0)):
            shin = parts['shin' + side]
            self.assertEqual(len(shin['f']), before['shin' + side] + added[side])
            self.assertEqual(len(parts['leg' + side]['f']), before['leg' + side])  # the thigh is left as it was
            mine = shin['role'] == tailor.ROLES.index('pad')
            self.assertEqual(int(mine.sum()), added[side])
            points = shin['v'][np.unique(shin['f'][mine])]
            self.assertLess(np.abs(points[:, 0] - out * 0.1).max(), half_w + 1e-6)
            self.assertLess(np.abs(points[:, 2] - (0.52 - drop)).max(), half_h + 1e-6)
            self.assertAlmostEqual(points[:, 1].max(), 0.06 + crown, delta=0.003)  # its crown off the cloth
            corners = shin['v'][shin['f'][mine]]
            normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
            self.assertGreater(normals[:, 1].sum(), 0.0)  # it faces forward
        flagged = tailor.worn_parts(parts)
        self.assertTrue(flagged['shinl']['pad'].any() and 'pad' not in flagged['legl'])  # the seam gate's pad over a joint

    def test_a_shell_is_painted_hard_with_a_rivet_at_each_corner(self):
        parts = self._parts()
        tailor.knee_shells(parts, TrousersTest.LEGS)
        shin = parts['shinr']
        mine = shin['role'] == tailor.ROLES.index('pad')
        spots = np.stack(np.meshgrid(np.linspace(-0.9, 0.9, 61), np.linspace(-0.9, 0.9, 61), indexing='ij'), axis=-1).reshape(-1, 2)
        points = np.column_stack([0.1 + tailor.KNEE_SHELL[0] * spots[:, 0], np.full(len(spots), 0.08), 0.52 - tailor.KNEE_SHELL[2] + tailor.KNEE_SHELL[1] * spots[:, 1]])
        marks = {**MARKS, 'trousers': {'kind': 'street trousers', **design.DEFAULTS['trousers']['street trousers'], 'knee_pads': True, 'knee_shells': True}}
        _, layer, _ = tailor.paint_trousers('shinr', points, np.full(len(points), tailor.ROLES.index('pad')), np.tile([0.0, 1.0, 0.0], (len(points), 1)),
                                            marks, TrousersTest.LEGS, wear=0.0)
        self.assertEqual(set(np.unique(layer)), {L['leather2'], L['metal1']})
        rivets = points[layer == L['metal1']]
        self.assertEqual(len({(bool(x > 0.1), bool(z > 0.52 - tailor.KNEE_SHELL[2])) for x, _, z in rivets}), 4)
        self.assertTrue(mine.any())

    def test_shells_are_held_by_their_pads_straps(self):
        designed = copy.deepcopy(design.load('gang-koshari'))
        designed['garments']['trousers']['knee_pads'] = False
        self.assertTrue(any('knee shells without' in reason for reason in tailor.unbuilt_settings(designed)))


class TautTest(unittest.TestCase):
    def test_a_leg_is_drawn_taut_over_a_ridge_and_nowhere_in(self):
        vertices, _ = trunk(radius=0.09, low=0.5, high=1.0, around=72, rings=41)
        vertices = vertices[:-2] + np.array([0.1, 0.0, 0.0])
        vertices[:, :2] = np.array([0.1, 0.0]) + (vertices[:, :2] - np.array([0.1, 0.0])) * (0.7 + 0.6 * (vertices[:, 2:3] - 0.5))  # tapered to the knee
        rel = vertices[:, :2] - np.array([0.1, 0.0])
        before = np.linalg.norm(rel, axis=1)
        turn = np.arctan2(rel[:, 0], rel[:, 1])
        ridged = vertices.copy()
        ridged[np.abs(turn) < np.radians(6), :2] += rel[np.abs(turn) < np.radians(6)] / before[np.abs(turn) < np.radians(6), None] * 0.010
        drawn = tailor.taut_leg(ridged, np.array([0.1, 0.0, 1.0]), np.array([0.1, 0.0, 0.5]))
        np.testing.assert_allclose(drawn[:, 2], ridged[:, 2], atol=1e-9)
        after = np.linalg.norm(drawn[:, :2] - np.array([0.1, 0.0]), axis=1)
        given = np.linalg.norm(ridged[:, :2] - np.array([0.1, 0.0]), axis=1)
        self.assertGreater((after - given).min(), -1e-9)  # nothing drawn in
        self.assertLess((after - given).max(), tailor.TAUT[1] + 1e-9)
        beside = (np.abs(turn) > np.radians(8)) & (np.abs(turn) < np.radians(14))
        self.assertGreater((after - before)[beside].min(), 0.004)  # the hollow beside the ridge is bridged
        self.assertLess(np.abs(after - before)[np.abs(turn) > np.radians(60)].max(), 0.0015)  # the leg's round is left, taper and all

    def test_only_the_new_kinds_of_trousers_are_drawn_taut(self):
        self.assertEqual(set(tailor.TAUT[2]) & {'work trousers', 'dress trousers'}, set())
        self.assertIsNone(tailor.outline(np.array([[1.0, 0.0], [2.0, 0.0], [2.0, 1.0], [1.0, 1.0]]), np.array([[1.0, 0.0]])))  # round nothing: no outline


class GearMotionTest(unittest.TestCase):
    def test_a_belt_parts_skin_is_read_with_its_weights(self):
        import tempfile
        from pathlib import Path
        from tools.tailorkit import gear_motion
        text = ('newmodel m\nbeginmodelgeom m\nnode dummy m\n  parent NULL\nendnode\nnode skin s\n  parent m\n  verts 3\n    0 0 0\n    1 0 0\n    0 1 0\n'
                '  faces 1\n    0 1 2 1 0 1 2 0\n  weights 3\n    pelvis_g 1.0\n    pelvis_g 0.5 lthigh_g 0.5\n    lthigh_g 1.0\nendnode\nendmodelgeom m\ndonemodel m\n')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'm.mdl'
            path.write_text(text, encoding='cp1252')
            v, f, weights = gear_motion.skin(path)
            self.assertEqual((v.shape, f.tolist()), ((3, 3), [[0, 1, 2]]))
            np.testing.assert_allclose(weights['pelvis_g'], [1.0, 0.5, 0.0])
            np.testing.assert_allclose(weights['lthigh_g'], [0.0, 0.5, 1.0])
            path.write_text(text.replace('node skin s', 'node trimesh s'), encoding='cp1252')
            with self.assertRaises(ValueError):
                gear_motion.skin(path)

    def test_only_a_belt_with_a_hip_cloth_is_read(self):
        import json, tempfile
        from pathlib import Path
        from tools.tailorkit import gear_motion
        with tempfile.TemporaryDirectory() as folder:
            for model, cloth in (('gang-koshari', True), ('gang-angels', False), ('office', False)):
                (Path(folder) / 'bake.json').write_text(json.dumps({'model': model}), encoding='utf-8')
                self.assertEqual(gear_motion.hung(folder), cloth)
            self.assertEqual(gear_motion.main([folder, '--body', 'pmh0', '--number', '5010', '--animations', folder]), 0)  # left unread


class GearTest(unittest.TestCase):
    BONES = {'belt_g': _frame(0, 0, 1.2), 'lthigh_g': _frame(-0.1, 0, 1.0), 'lshin_g': _frame(-0.1, 0, 0.54), 'rthigh_g': _frame(0.1, 0, 1.0),
             'neck_g': _frame(0, 0, 1.55), 'lbicep_g': _frame(-0.19, 0, 1.5)}
    LEGS = {'r': {'hip': np.array([0.1, 0.0, 1.0]), 'knee': np.array([0.1, 0.0, 0.54])}, 'l': {'hip': np.array([-0.1, 0.0, 1.0]), 'knee': np.array([-0.1, 0.0, 0.54])}}

    def _made(self, pieces=gear.PIECES):
        with mock.patch.object(gear, 'landmarks', return_value={'tall': gear.TALL}):
            return gear.made(self.BONES, trunk(radius=0.15, low=0.4, high=1.6, rings=49), _tube(0.1, 0.08, 0.5, 1.05), self.LEGS, pieces, left=_tube(-0.1, 0.08, 0.5, 1.05))

    def _of(self, made, *names):
        v, f, roles, _ = made
        return np.unique(f[np.isin(roles, [gear.ROLES.index(name) for name in names])])

    def test_every_piece_lies_outside_what_is_worn(self):
        made = self._made()
        v = made[0]
        self.assertEqual({gear.ROLES[k] for k in np.unique(made[2])}, set(gear.ROLES))
        for names in (('strap', 'pouch', 'flap'), ('cloth',), ('sash',), ('holster', 'pistol')):
            mine = v[self._of(made, *names)]
            self.assertGreater(np.hypot(mine[:, 0], mine[:, 1]).min(), 0.15 - 0.002, names)
        pouches = v[self._of(made, 'pouch')]
        self.assertGreater(pouches[:, 1].min(), 0.1)  # before the belly
        self.assertGreater(pouches[:, 2].min(), 1.2)  # over the waist
        cloth, sash = v[self._of(made, 'cloth')], v[self._of(made, 'sash')]
        self.assertLess(cloth[:, 0].max(), 0.0)  # on the wearer's left
        self.assertLess(cloth[:, 2].max(), 1.2)
        self.assertAlmostEqual(cloth[:, 2].min(), 1.0 - gear.CLOTH[2] * 0.46, delta=0.01)
        self.assertLess(sash[:, 2].min(), cloth[:, 2].min())  # the sash hangs on past the cloth's foot, to the knee
        self.assertAlmostEqual(sash[:, 2].min(), 0.54 + gear.SASH[2], delta=0.005)
        holster = v[self._of(made, 'holster')]
        self.assertGreater(holster[:, 0].min(), 0.1)  # on the right thigh's outside
        self.assertLess(holster[:, 2].max(), 1.0)
        sling = v[self._of(made, 'sling')]  # slung from the left shoulder to the right hip, clear of what is worn all the way
        self.assertGreater(np.hypot(sling[:, 0], sling[:, 1])[sling[:, 2] < 1.55].min(), 0.15 - 0.002)
        self.assertGreaterEqual(sling[:, 2].max(), 1.6)  # over the shoulder's top
        self.assertLess(sling[sling[:, 2] > 1.58, 0].max(), -0.05)  # the left one
        low = sling[sling[:, 2] < 1.26]
        self.assertGreater(low[:, 0].min(), 0.0)  # both ends on the right hip, one before and one behind
        self.assertTrue(low[:, 1].max() > 0.05 and low[:, 1].min() < -0.05)
        self.assertAlmostEqual(sling[:, 2].min(), 1.2 - gear.utility.DRESS_DROP, delta=gear.SLING[0] / 2)  # on the belt, which they are fixed to (they lay 42 mm over it and met nothing)

    def test_each_piece_rides_its_own_bones(self):
        made = self._made()
        v, weights = made[0], made[3]['weights']
        np.testing.assert_allclose(weights.sum(axis=1), 1.0, atol=1e-9)
        torso, pelvis, left, right = (gear.BONES.index(name) for name in ('torso_g', 'pelvis_g', 'lthigh_g', 'rthigh_g'))
        self.assertTrue((weights[self._of(made, 'strap', 'pouch', 'flap', 'sling'), torso] == 1.0).all())
        self.assertTrue((weights[self._of(made, 'holster', 'pistol', 'band'), right] == 1.0).all())
        self.assertTrue((weights[self._of(made, 'bullets', 'vial', 'tusk'), pelvis] == 1.0).all())  # hung from the belt
        cloth = self._of(made, 'cloth')
        high, low = cloth[v[cloth, 2] > 1.15], cloth[v[cloth, 2] < 0.75]
        self.assertTrue((weights[cloth[v[cloth, 2] > 1.0 + gear.HANG[0] * 0.46], pelvis] == 1.0).all())  # at the belt, the hips alone
        self.assertTrue((weights[cloth[v[cloth, 2] < 1.0 - gear.HANG[1] * 0.46], left] == 1.0).all())  # under the joint, the thigh alone
        self.assertTrue((weights[low, left] == 1.0).all())
        self.assertTrue((weights[cloth][:, [torso, right]] == 0.0).all())
        drop = self._of(made, 'webbing')
        self.assertGreater(weights[drop[np.argmax(v[drop, 2])], pelvis], 0.9)
        self.assertGreater(weights[drop[np.argmin(v[drop, 2])], right], 0.9)

    def test_a_thigh_strap_lies_taut_over_a_ridge_down_the_leg(self):
        vertices, faces = trunk(radius=0.08, low=0.5, high=1.05, around=96, rings=45)
        vertices = vertices + np.array([0.1, 0.0, 0.0])
        rel = vertices[:, :2] - np.array([0.1, 0.0])
        front = np.abs(np.arctan2(rel[:, 0], rel[:, 1])) < np.radians(8)  # a ridge a centimetre proud down the leg's front
        ridged = vertices.copy()
        ridged[front, :2] += rel[front] / np.maximum(np.linalg.norm(rel[front], axis=1, keepdims=True), 1e-9) * 0.010
        with mock.patch.object(gear, 'landmarks', return_value={'tall': gear.TALL}):
            v, f, roles, marks = gear.made(self.BONES, trunk(radius=0.15, low=0.4, high=1.6, rings=49), (ridged, faces), self.LEGS, ('holster',))
        band = v[np.unique(f[roles == gear.ROLES.index('band')])]
        around = band[:, :2] - np.array([0.1, 0.0])
        reach, turn = np.linalg.norm(around, axis=1), np.arctan2(around[:, 0], around[:, 1])
        self.assertGreater(reach[np.abs(turn) < np.radians(8)].min(), 0.090)  # outside the ridge
        beside = (np.abs(turn) > np.radians(12)) & (np.abs(turn) < np.radians(25))
        self.assertGreater(reach[beside].min(), 0.084)  # and not back in the hollow beside it: taut from the ridge to the leg's round
        self.assertLess(reach[np.abs(turn) > np.radians(90)].max(), 0.08 + gear.BANDS[2] + gear.BANDS[3] + 0.001)  # behind, on the leg

    @staticmethod
    def _hang(found):
        rows, columns = found.shape
        angle = np.linspace(-0.2, -1.8, columns)
        ways = np.stack([np.sin(angle), np.cos(angle), np.zeros(columns)], axis=1)
        grid = 0.05 * ways[None] + np.linspace(1.2, 0.8, rows)[:, None, None] * np.array([0.0, 0.0, 1.0])
        with mock.patch.object(gear.utility, '_round', return_value=found.reshape(-1)):
            hung = gear._hung(grid, np.zeros(3), None, 0.003, 0.012)
        return np.linalg.norm(hung[..., :2], axis=-1), abs(float(grid[1, 0, 2] - grid[0, 0, 2]))

    def test_no_point_of_a_hung_cloth_is_left_in_a_notch(self):
        found = np.full((9, 15), 0.2)
        found[3, 7] = np.nan  # nothing worn found on one point's way out
        found[5, 4] = 0.15  # and a dent under another
        radius, _ = self._hang(found)
        self.assertGreater(radius[3, 7], 0.215 - 1e-9)  # hung as the point over it
        self.assertGreater(radius[5, 4], 0.215 - gear.NOTCH - 1e-9)  # brought out to its neighbours
        self.assertGreater(radius.min(), 0.215 - gear.NOTCH - 1e-9)

    def test_a_hung_cloth_comes_in_to_the_leg_under_a_bulge_in_one_slope(self):
        found = np.full((17, 15), 0.20)
        found[5:] = 0.14  # the hips stand 6 cm before the thigh under them
        radius, step = self._hang(found)
        self.assertTrue((radius >= found + 0.015 - 1e-9).all())  # never inside what is worn and its clearance
        np.testing.assert_allclose(radius[-1], 0.155, atol=1e-6)  # on the leg at its foot, not hung plumb from the hips
        self.assertLess((radius[:-1] - radius[1:]).max(), gear.DRAW * step + 1e-9)  # no step in: a slope
        self.assertGreater(radius[6].min(), 0.155 + 0.02)  # still coming in just under the bulge

    def test_a_design_chooses_its_pieces(self):
        made = self._made(('holster',))
        self.assertEqual({gear.ROLES[k] for k in np.unique(made[2])}, {'holster', 'pistol', 'band', 'webbing'})
        with self.assertRaises(ValueError):
            self._made(())
        self.assertEqual(design.PIECES['gear belt'], gear.PIECES)
        for kind, piece in (('leather belt', 'pouches'), ('utility belt', 'holster'), ('gear belt', 'towel')):
            with self.assertRaises(ValueError):
                design._garment('belt', {'kind': kind, 'pieces': [piece]}, 'test.belt')
        self.assertEqual(design._garment('belt', {'kind': 'gear belt'}, 'test.belt')['pieces'], ['pouches', 'hip cloth', 'holster'])

    def test_each_piece_is_painted_in_its_own_channels(self):
        v, f, roles, marks = self._made()
        corners = v[f]
        points = corners.mean(axis=1)
        normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
        shade, layer, height, rough = gear.paint(points, roles, normals, marks, wear=0.0)
        of = lambda name: layer[roles == gear.ROLES.index(name)]
        self.assertTrue((of('pistol') == L['metal2']).all())
        self.assertTrue(np.isin(of('strap'), [L['leather1']]).all())
        self.assertTrue(np.isin(of('band'), [L['cloth1'], L['metal1']]).all() and (of('webbing') == L['cloth1']).all())  # black webbing, buckled
        self.assertTrue(np.isin(of('pouch'), [L['leather1'], L['metal1']]).all())
        self.assertTrue(np.isin(of('holster'), [L['cloth1'], L['metal1']]).all())
        self.assertTrue({L['cloth1'], L['cloth2']} <= set(of('sash')))  # woven all down
        self.assertTrue(set(of('cloth')) <= {L['cloth1'], L['cloth2'], L['leather1'], L['leather2']})
        self.assertLess(shade[(roles == gear.ROLES.index('cloth')) & (layer == L['cloth1'])].mean(), 90)  # black, on the neutral row
        self.assertNotIn(L['metal2'], set(gear.BELT_CHANNELS.values()))  # the belt's buckle is no pistol
        self.assertTrue({L['leather1'], L['metal1']} <= set(of('bullets')) and set(of('bullets')) <= {L['leather1'], L['metal1']})  # brass in leather loops
        self.assertTrue({L['cloth2'], L['leather2'], L['metal1']} <= set(of('vial')))  # two liquids, capped
        self.assertTrue({L['leather2']} <= set(of('tusk')) and set(of('tusk')) <= {L['leather2'], L['leather1']})  # bone on a thong
        self.assertGreater(shade[(roles == gear.ROLES.index('tusk')) & (layer == L['leather2'])].mean(), 150)
        self.assertTrue({L['leather1'], L['metal1']} <= set(of('sling')) and set(of('sling')) <= {L['leather1'], L['metal1']})  # hide, studded and buckled
        self.assertLess((of('sling') == L['metal1']).mean(), 0.2)

    def test_a_leg_pouch_is_strapped_to_the_left_thigh(self):
        made = self._made(('leg pouch',))
        v, weights = made[0], made[3]['weights']
        self.assertEqual({gear.ROLES[k] for k in np.unique(made[2])}, {'legpouch', 'legflap', 'legband'})
        mine = self._of(made, 'legpouch', 'legflap', 'legband')
        self.assertTrue((weights[mine, gear.BONES.index('lthigh_g')] == 1.0).all())
        pouch = v[self._of(made, 'legpouch')]
        self.assertLess(pouch[:, 0].max(), -0.1)  # outside the left leg's middle
        self.assertGreater(np.hypot(pouch[:, 0] + 0.1, pouch[:, 1]).min(), 0.08 - 0.002)  # off the trouser leg
        self.assertLess(pouch[:, 2].max(), 1.0)  # under the hip's joint
        bands = v[self._of(made, 'legband')]
        self.assertGreater(np.hypot(bands[:, 0] + 0.1, bands[:, 1]).min(), 0.08 - 1e-6)
        self.assertEqual(len(made[3]['bands']), 2)
        points = v[made[1]].mean(axis=1)
        normal = gear.normals_of(v, made[1], made[2])
        shade, layer, _, _ = gear.paint(points, made[2], normal[made[1]].mean(axis=1), made[3], wear=0.0)
        self.assertTrue((layer[made[2] == gear.ROLES.index('legpouch')] == L['leather1']).any())
        self.assertTrue((layer[made[2] == gear.ROLES.index('legband')] == L['cloth1']).any())
        with mock.patch.object(gear, 'landmarks', return_value={'tall': gear.TALL}), self.assertRaises(ValueError):
            gear.made(self.BONES, trunk(radius=0.15, low=0.4, high=1.6, rings=49), _tube(0.1, 0.08, 0.5, 1.05), self.LEGS, ('leg pouch',))
        both = copy.deepcopy(design.load('gang-koshari'))
        both['garments']['belt']['pieces'].append('leg pouch')
        self.assertTrue(any('leg pouch' in reason for reason in tailor.unbuilt_settings(both)))

    def test_the_hung_pieces_hang_from_the_belt(self):
        made = self._made(('bullets', 'vials', 'tusks'))
        v = made[0]
        self.assertEqual({gear.ROLES[k] for k in np.unique(made[2])}, {'bullets', 'vial', 'tusk'})
        for name in ('bullets', 'vial', 'tusk'):
            mine = v[self._of(made, name)]
            self.assertGreater(np.hypot(mine[:, 0], mine[:, 1]).min(), 0.15 - 0.002, name)
            self.assertLess(mine[:, 2].max(), 1.2, name)  # under the belt's middle
        bullets, vials, tusks = (v[self._of(made, name)] for name in ('bullets', 'vial', 'tusk'))
        self.assertAlmostEqual(bullets[:, 2].mean(), 1.2 - gear.utility.DRESS_DROP - gear.BULLETS[2], delta=0.004)
        self.assertLess(vials[:, 0].max(), 0.0)  # before the left hip
        self.assertGreater(vials[:, 1].min(), 0.0)
        self.assertAlmostEqual(tusks[:, 2].max() - tusks[:, 2].min(), max(long for _, long, _ in gear.TUSKS), delta=0.02)


class DetailTest(unittest.TestCase):
    """The pieces added for the gangs' panels (user, 2026-12-22: "Still so much detail missing")."""
    STREET = {'kind': 'street trousers', **design.DEFAULTS['trousers']['street trousers']}
    LINE = (np.array([0.3, 0.0, 1.20]), np.array([0.3, 0.0, 0.95]))

    def _tube(self, x, low, high, radius, turns=240, step=0.003):
        turn, z = np.meshgrid(np.linspace(-np.pi, np.pi, turns, endpoint=False), np.arange(low, high, step), indexing='ij')
        ring = np.stack([np.cos(turn.ravel()), np.sin(turn.ravel()), 0 * turn.ravel()], axis=1)
        return np.array([x, 0.0, 0.0]) + radius * ring + np.outer(z.ravel(), [0.0, 0.0, 1.0]), ring

    def _leg(self, token, **cut):
        leg = TrousersTest.LEGS[token[-1]]
        low, high = (0.524, 0.946) if token.startswith('leg') else (0.104, 0.516)
        points, ring = self._tube(leg['hip'][0], low, high, 0.07)
        shell = np.full(len(points), tailor.ROLES.index('shell'))
        shade, layer, _ = tailor.paint_trousers(token, points, shell, ring, {**MARKS, 'trousers': {**self.STREET, **cut}}, TrousersTest.LEGS, wear=0.0)
        return points, ring, layer, shade

    def test_a_word_is_painted_under_a_print_and_read_from_before_the_wearer(self):
        plain = _shirt('tee', stripe=None, patch=None)
        points, layer, _ = _chest({**plain, 'print': 'skull', 'lettering': 'GODZ'}, step=0.002)
        alone = _chest({**plain, 'print': 'skull'}, step=0.002)[1]
        word = (layer == L['cloth2']) & (alone != L['cloth2'])
        self.assertTrue(word.any())
        self.assertGreater((NECK - points[word, 2]).min(), tailor.PRINT[0] * MARKS['tall'])  # under the print's middle
        self.assertLess(np.abs(points[word, 0]).max(), tailor.LETTERING[1] / 2 + 0.01)  # between a cut-off's fronts
        self.assertFalse((_chest({**plain, 'lettering': 'GODZ'}, front=False)[1] == L['cloth2']).any())
        # an L's foot runs to the reader's right, which is the wearer's left: -x
        one = _chest({**plain, 'lettering': 'L'}, step=0.001)
        mine = one[1] == L['cloth2']
        low = mine & (one[0][:, 2] < one[0][mine, 2].min() + 0.004)
        self.assertLess(one[0][low, 0].mean(), one[0][mine, 0].mean() - 0.002)
        refused = copy.deepcopy(design.load('gang-godz'))
        refused['garments']['shirt']['lettering'] = 'GODZ 4 EVER'
        self.assertTrue(any('lettering' in reason for reason in tailor.unbuilt_settings(refused)))
        with self.assertRaises(ValueError):
            motif.lettered('A1', np.zeros(3), np.zeros(3), 0.03)

    def test_a_cut_off_made_as_a_jacket_has_its_patch_badge_and_pins(self):
        plain = _shirt('tee', stripe=None, patch=None, vest='cut-off')
        bare, detailed = _chest(plain, step=0.002), _chest({**plain, 'vest_detail': True}, step=0.002)
        points = detailed[0]
        patch = detailed[1] == L['leather1']
        self.assertFalse((bare[1][points[:, 0] < -0.09] == L['leather1']).any())
        self.assertTrue(patch.any() and (points[patch, 0] < -0.09).all())  # the sewn patch on the wearer's left
        badge = (detailed[1] == L['metal2']) & (bare[1] != L['metal2'])
        self.assertTrue(badge.any() and (points[badge, 0] > 0.09).all())  # the round badge on the right, in the back patch's channel
        self.assertGreater((detailed[1] == L['metal1']).sum(), (bare[1] == L['metal1']).sum() * 1.3)  # a zip's teeth, pocket snaps, pins
        unworn = copy.deepcopy(design.load('gang-godz'))
        unworn['garments']['shirt']['vest'] = 'none'
        self.assertTrue(any('cut-off' in reason for reason in tailor.unbuilt_settings(unworn)))

    def test_forearm_guards_shield_the_outside_wraps_wind_and_straps_leave_inked_skin(self):
        points, ring = self._tube(0.3, 0.952, 1.199, 0.04)
        shell = np.full(len(points), tailor.ROLES.index('shell'))
        paint = lambda gear: tailor.paint_arm('forer', points, shell, ring, self.LINE, wear=0.0, sleeve_from=0.12, marked=False, gear=gear)[1]
        middle = np.abs(points[:, 2] - 1.07) < 0.03
        outside, inside = middle & (ring[:, 0] > 0.8), middle & (ring[:, 0] < -0.8)
        guards = paint('guards')
        self.assertTrue((guards[outside] == L['leather2']).all())
        self.assertFalse((guards[inside & (np.abs(points[:, 2] - 1.07) < 0.008)] == L['leather2']).all())  # only its straps cross the inside
        self.assertTrue((guards == L['metal1']).any())  # rivets and buckles
        wraps = paint('wraps')
        for side in (outside, inside):
            self.assertTrue({L['cloth1'], L['cloth2'], L['leather2']} <= set(wraps[side].tolist()))
        self.assertFalse(np.isin(paint(None), [L['leather2'], L['metal1']]).any())
        with self.assertRaises(ValueError):
            paint('spikes')
        # straps: leather buckled round the bare arm, ink on the skin between them in the wearer's own tattoo colours (user,
        # 2026-12-23: "leather straps with tattoo colors showing on the skin in between. Instead they look like candycanes")
        shade, straps = tailor.paint_arm('forer', points, shell, ring, self.LINE, wear=0.0, sleeve_from=0.10, marked=False, gear='straps')[:2]
        ink = np.isin(straps, list(export.BODY_LAYERS.values()))
        self.assertEqual(set(straps.tolist()), {L['skin'], L['leather2'], L['metal1'], export.BODY_LAYERS['tattoo1'], export.BODY_LAYERS['tattoo2']})
        self.assertGreater((straps == L['skin']).mean(), 0.35)  # mostly the bare arm
        self.assertTrue(0.15 < (straps == L['leather2']).mean() < 0.5)
        self.assertTrue(0.03 < ink.mean() < 0.3)
        for level in np.unique(points[:, 2]):  # a strap goes all the way round: no level of the arm mixes hide and ink
            at = points[:, 2] == level
            if (straps[at] == L['leather2']).mean() > 0.9:
                self.assertFalse(ink[at].any())
        self.assertGreaterEqual(sum((straps[points[:, 2] == level] == L['leather2']).mean() > 0.9 for level in np.unique(points[:, 2])), 4 * 3)  # four of them
        bare = straps == L['skin']
        self.assertEqual(float(np.median(shade[bare])), tailor.ARM_STRAPS[3])
        self.assertLess(shade[bare].min(), tailor.ARM_STRAPS[3] - 20)  # a strap's shade on the skin beside it
        export.tint(np.full((2, 2), 150.0), np.array([[0, 8], [9, 7]]))  # a part's texture holds the wearer's tattoo layers
        with self.assertRaises(ValueError):
            export.tint(np.full((2, 2), 150.0), np.array([[0, 8], [9, 10]]))
        sleeves = {'kind': 'shirt sleeves', **design.DEFAULTS['forearms']['shirt sleeves'], 'cuff': 'elastic'}
        over = tailor.paint_sleeve('forer', points, shell, ring, self.LINE, {'shirt': _shirt('hoodie', forearm_gear='guards'), 'forearms': sleeves}, wear=0.0)[1]
        self.assertTrue((over[outside] == L['leather2']).all())  # strapped over a hoodie's own sleeve
        for kind in ('arm guards', 'arm straps'):
            worn = copy.deepcopy(design.load('gang-godz'))
            worn['garments']['forearms'] = {'kind': kind, **design.DEFAULTS['forearms'][kind]}
            self.assertEqual(tailor.unbuilt_settings(worn), [])

    def test_a_boots_shaft_is_laced_up_the_shin_from_the_ankle(self):
        points, ring, layer, _ = self._leg('shinr', boot_tops=True)
        up = points[:, 2] - (TrousersTest.LEGS['r']['ankle'][2] - tailor.HEM_UNDER)
        shaft = up < tailor.BOOT_TOP[0] - 0.004
        self.assertTrue(np.isin(layer[shaft], [L['leather2'], L['metal1']]).all())
        self.assertTrue((layer[shaft] == L['metal1']).any())  # eyelets
        self.assertFalse(np.isin(layer[up > tailor.BOOT_TOP[0] + 0.004], [L['leather2'], L['metal1']]).any())
        self.assertFalse(np.isin(self._leg('shinr')[2], [L['leather2']]).any())

    def test_a_shin_guard_is_strapped_to_the_shins_front_with_the_gangs_mark(self):
        points, ring, layer, _ = self._leg('shinr', knee_pads=True, shin_guards=True)
        leg = TrousersTest.LEGS['r']
        high = leg['knee'][2] - tailor.SHIN_GUARD[0]
        low = leg['ankle'][2] - tailor.HEM_UNDER + tailor.SHIN_GUARD[1]
        middle = (points[:, 2] > low + 0.02) & (points[:, 2] < high - 0.02)
        front = middle & (ring[:, 1] > 0.92)
        self.assertTrue(np.isin(layer[front], [L['leather2'], L['leather1'], L['metal1']]).all())
        self.assertTrue((layer[front] == L['leather1']).any())  # its diamond, in the gang's colour
        self.assertFalse((layer[middle & (ring[:, 1] < -0.5)] == L['leather1']).any())
        behind = middle & (ring[:, 1] < -0.9)
        self.assertTrue((layer[behind] == L['leather2']).any() and (layer[behind] == L['cloth2']).any())  # two straps round the calf, cloth between
        booted = self._leg('shinr', knee_pads=True, shin_guards=True, boot_tops=True)[2]
        self.assertFalse((booted[points[:, 2] < leg['ankle'][2] - tailor.HEM_UNDER + tailor.BOOT_TOP[0] - 0.004] == L['leather1']).any())  # the guard ends over the boot

    def test_marks_are_daubed_on_the_legs_and_a_word_across_the_right_thigh(self):
        points, ring, layer, _ = self._leg('legl', marks=True)
        self.assertTrue((layer == L['leather1']).any())
        self.assertLess((layer == L['leather1']).mean(), 0.12)  # marks, not a coat of paint
        self.assertFalse((self._leg('legl')[2] == L['leather1']).any())
        points, ring, layer, _ = self._leg('legr', lettering='THRILL')
        word = layer == L['leather2']
        self.assertTrue(word.any() and (ring[word, 1] > 0.0).all())  # on its front; in the pads' channel, which a leg without pads has free
        at = points[word, 2] - TrousersTest.LEGS['r']['knee'][2]
        self.assertLess(np.abs(at - tailor.LEG_WORD[0]).max(), 0.05)
        self.assertFalse((self._leg('legl', lettering='THRILL')[2] == L['leather2']).any())
        padded = self._leg('legr', lettering='THRILL', knee_pads=True)
        self.assertTrue((padded[2][np.abs(padded[0][:, 2] - 0.52 - tailor.LEG_WORD[0]) < 0.01] == L['leather1']).any())  # with pads, in the gang's colour


class WornTest(unittest.TestCase):
    """Baggy and in tatters (user, 2026-12-22: "they aren't baggy or tattered enough")."""
    _leg = DetailTest._leg
    _tube = DetailTest._tube
    STREET = DetailTest.STREET

    def test_baggy_legs_have_their_ease_outside_and_hug_a_tall_boot(self):
        hip, knee, ankle = np.array([0.1, 0.0, 0.95]), np.array([0.1, 0.0, 0.52]), np.array([0.1, 0.0, 0.14])
        z = np.linspace(0.94, 0.53, 40)
        v = np.stack([np.full(40, 0.1), np.zeros(40), z], axis=1)
        outside, inside = np.tile([1.0, 0.0, 0.0], (40, 1)), np.tile([-1.0, 0.0, 0.0], (40, 1))
        thigh = tailor.baggy_ease(hip, knee, 1.0, tailor.BAGGY['thigh'][0], tailor.LEG['thigh'][0], from_share=tailor.BAGGY['thigh'][1])
        self.assertLess(thigh(v, outside)[0], tailor.LEG['thigh'][0] + 0.002)  # at the hip as it was cut: the pelvis is not baggy
        self.assertAlmostEqual(thigh(v, outside)[-1], tailor.BAGGY['thigh'][0])
        self.assertTrue((np.diff(thigh(v, outside)) >= -1e-12).all())  # eased out, no shelf
        self.assertLessEqual(thigh(v, inside).max(), tailor.BAGGY['inside'] + 1e-12)  # the other leg is there
        self.assertAlmostEqual(tailor.baggy_ease(hip, knee, -1.0, 0.036, 0.017)(v, inside)[-1], 0.036)  # the left leg's outside is -x
        z = np.linspace(0.51, 0.15, 40)
        v = np.stack([np.full(40, 0.1), np.zeros(40), z], axis=1)
        low, high, hugged = tailor.BAGGY['boot']
        shin = tailor.baggy_ease(knee, ankle, 1.0, tailor.BAGGY['shin'][0], tailor.LEG['shin'][0], boot=float(ankle[2]))(v, outside)
        self.assertTrue(np.allclose(shin[z < ankle[2] + low], hugged))
        self.assertTrue(np.allclose(shin[z > ankle[2] + high], tailor.BAGGY['shin'][0]))
        self.assertGreater(tailor.BOOT_TOP[0] - tailor.HEM_UNDER, low - 0.04)  # the blouse begins about where the boot's shaft ends
        wide = tailor.baggy_ease(knee, ankle, 1.0, tailor.BAGGY['shin'][0], tailor.LEG['shin'][0])(v, outside)
        self.assertTrue(np.allclose(wide, tailor.BAGGY['shin'][0]))  # with no tall boot, wide to the hem

    def test_baggy_legs_are_painted_with_deeper_folds(self):
        fitted, baggy = self._leg('legl'), self._leg('legl', baggy=True)
        self.assertGreater(baggy[3].std(), fitted[3].std() * 1.15)

    def test_rags_are_more_holes_and_hang_over_the_boot(self):
        torn, rags = self._leg('legr', torn=True), self._leg('legr', torn=True, rags=True)
        dark = lambda made: (made[2] == L['skin']).mean()  # the wearer's leg seen in each rip
        self.assertTrue(((torn[2] == L['cloth2']) & (torn[3] > 185)).any())  # threads left across a hole, and its frayed edge
        self.assertEqual(dark(self._leg('legr')), 0.0)
        self.assertGreater(dark(torn), 0.03)
        self.assertGreater(dark(rags), dark(torn) * 1.4)
        self.assertLess(dark(rags), 0.5)  # in rags, not gone
        self.assertTrue(any('rags' in reason for reason in tailor.unbuilt_settings(self._designed(trousers={'rags': True, 'torn': False}))))
        points, ring, layer, _ = self._leg('shinr', boot_tops=True, torn=True, rags=True)
        up = points[:, 2] - (TrousersTest.LEGS['r']['ankle'][2] - tailor.HEM_UNDER)
        top = (up < tailor.BOOT_TOP[0] - 0.002) & (up > tailor.BOOT_TOP[0] - tailor.TORN_HEAVY[4])
        boot = np.isin(layer[top], [L['leather2'], L['metal1']]).mean()
        self.assertTrue(0.3 < boot < 0.95, boot)  # rags hung over it, the boot seen between them
        self.assertTrue(np.isin(layer[up < tailor.BOOT_TOP[0] - tailor.TORN_HEAVY[4] - 0.004], [L['leather2'], L['metal1']]).all())

    def _designed(self, shirt=None, trousers=None):
        designed = copy.deepcopy(design.load('gang-zombies'))
        designed['garments']['shirt'].update(shirt or {})
        designed['garments']['trousers'].update(trousers or {})
        return designed

    def test_a_ragged_shirts_tails_hang_over_the_trousers(self):
        points, ring = self._tube(0.0, 0.90, 1.06, 0.16)
        shell = np.full(len(points), tailor.ROLES.index('shell'))
        paint = lambda **cut: tailor.paint_trousers('pelvis', points, shell, ring, {**MARKS, 'shirt': _shirt('tee'), 'trousers': {**self.STREET, **cut}}, TrousersTest.LEGS, wear=0.0)
        plain, tails = paint(), paint(shirt_tails=True)
        waist = MARKS['waist'][2]
        mine = (tails[1] == L['cloth1']) & (plain[1] != L['cloth1'])
        self.assertTrue(mine.any())
        down = waist - points[mine, 2]
        self.assertGreater(down.min(), 0.0)
        self.assertLess(down.max(), tailor.SHIRT_TAILS[0] + tailor.SHIRT_TAILS[1] + 0.03)
        just_under = (waist - points[:, 2] > 0.004) & (waist - points[:, 2] < tailor.SHIRT_TAILS[0] * 0.5)
        self.assertGreater((tails[1][just_under] == L['cloth1']).mean(), 0.6)  # all round under the waist, but for its holes
        low = np.abs(waist - points[:, 2] - tailor.SHIRT_TAILS[0] - tailor.SHIRT_TAILS[1] * 0.6) < 0.01
        self.assertTrue(0.02 < (tails[1][low] == L['cloth1']).mean() < 0.8)  # ragged: some strips reach there, some do not

    def test_rags_hang_off_the_legs_and_a_shirts_tails_off_the_hips(self):
        tube = lambda x, low, high, radius: dict(zip(('v', 'f'), trunk(radius=radius, low=low, high=high, rings=25))) | {}
        parts = {}
        for side, x in (('l', -0.1), ('r', 0.1)):
            for token, low, high in (('leg', 0.52, 0.95), ('shin', 0.14, 0.52)):
                v, f = trunk(radius=0.07, low=low, high=high, rings=25)
                parts[token + side] = {'v': v + np.array([x, 0.0, 0.0]), 'f': f, 'role': np.full(len(f), tailor.ROLES.index('shell'))}
        v, f = trunk(radius=0.16, low=0.90, high=1.06, rings=13)
        parts['pelvis'] = {'v': v, 'f': f, 'role': np.full(len(f), tailor.ROLES.index('shell'))}
        before = {token: (len(part['v']), len(part['f'])) for token, part in parts.items()}
        legs = copy.deepcopy(TrousersTest.LEGS)
        hung = tailor.ragged(parts, legs, MARKS, {'rags': True, 'shirt_tails': True})
        self.assertEqual(hung, {'legl': 3, 'shinl': 4, 'legr': 3, 'shinr': 4, 'pelvis': 6})
        rag = tailor.ROLES.index('rag')
        for token, part in parts.items():
            mine = part['role'] == rag
            self.assertEqual(int(mine.sum()), len(part['f']) - before[token][1])
            self.assertLess(len(part['f']) - before[token][1], tailor.ROOM + 150, token)  # within what a part cut from the body keeps free, and the hips' 250 more
            added = part['v'][before[token][0]:]
            x = 0.0 if token == 'pelvis' else -0.1 if token[-1] == 'l' else 0.1
            radius = 0.16 if token == 'pelvis' else 0.07
            away = np.hypot(added[:, 0] - x, added[:, 1])
            self.assertGreater(away.max(), radius + tailor.RAG_STRIPS['off'])  # hung clear of the cloth
            self.assertGreater(away.min(), radius - 0.012)  # only its top sunk into it
            if token != 'pelvis':  # a leg's are short of its end (a shirt's tails hang past the hips' own)
                self.assertGreater(added[:, 2].min(), part['v'][:before[token][0], 2].min() + 0.01, token)
            corners = part['v'][part['f'][mine]]
            volume = np.einsum('ij,ij->i', corners[:, 0], np.cross(corners[:, 1], corners[:, 2])).sum() / 6
            self.assertGreater(volume, 0.0, token)  # closed sheets, faced outward
        self.assertTrue(tailor.worn_parts(parts)['shinl']['pad'][parts['shinl']['role'] == rag].all())
        full = {'v': parts['pelvis']['v'][:before['pelvis'][0]], 'f': np.tile(parts['pelvis']['f'][:1], (tailor.bake.BUDGET['slot'] - 300, 1)), 'role': np.zeros(tailor.bake.BUDGET['slot'] - 300, int)}
        self.assertEqual(len(tailor.rag_strips(full, np.array([0.0, 0.0, 1.0]), np.array([0.0, 0.0, 0.7]), 1.0, tailor.RAG_STRIPS['pelvis'])), 4)  # a dense part takes what it has room for
        self.assertLessEqual(len(full['f']), tailor.bake.BUDGET['slot'])
        self.assertEqual(len(tailor.ragged(copy.deepcopy(parts), copy.deepcopy(TrousersTest.LEGS), MARKS, {'rags': True, 'shin_guards': True})), 4)
        guarded = {t: {'v': p['v'][:before[t][0]], 'f': p['f'][:before[t][1]], 'role': p['role'][:before[t][1]]} for t, p in parts.items()}
        self.assertEqual(tailor.ragged(guarded, copy.deepcopy(TrousersTest.LEGS), MARKS, {'rags': True, 'shin_guards': True})['shinl'], 3)  # none before a shin guard
        # painted: the legs' in the trousers' cloth, the hips' in the shirt's (the pocket bags' channel), pale at their torn ends
        part = parts['shinr']
        points = part['v'][part['f'][part['role'] == rag]].mean(axis=1)
        ring = np.tile([1.0, 0.0, 0.0], (len(points), 1))
        shade, layer, _ = tailor.paint_trousers('shinr', points, np.full(len(points), rag), ring, {**MARKS, 'trousers': {**self.STREET, 'torn': True, 'rags': True, 'boot_tops': True, 'marks': True}}, legs, wear=0.0)
        self.assertTrue((layer == L['cloth2']).all())
        part = parts['pelvis']
        points = part['v'][part['f'][part['role'] == rag]].mean(axis=1)
        _, layer, _ = tailor.paint_trousers('pelvis', points, np.full(len(points), rag), np.tile([0.0, 1.0, 0.0], (len(points), 1)), {**MARKS, 'shirt': _shirt('tee'), 'trousers': {**self.STREET, 'shirt_tails': True, 'chain': True}}, legs, wear=0.0)
        self.assertTrue((layer == L['cloth1']).all())

    def test_a_thigh_under_a_hip_cloth_stays_as_cut(self):
        """User, 2026-12-23: "The female's sash is also popping out over the thigh again": the cloth lies on the leg, the
        leg under it is not baggy (fix what stands out, do not move the piece)."""
        hip, knee = np.array([-0.1, 0.0, 0.95]), np.array([-0.1, 0.0, 0.52])
        v = np.array([[-0.1, 0.0, 0.54]])
        base, full = tailor.LEG['thigh'][0], tailor.BAGGY['thigh'][0]
        free = tailor.baggy_ease(hip, knee, -1.0, full, base, from_share=tailor.BAGGY['thigh'][1])
        under = tailor.baggy_ease(hip, knee, -1.0, full, base, from_share=tailor.BAGGY['thigh'][1], under=tailor.BAGGY['under a cloth'])
        way = lambda degrees: np.array([[-np.sin(np.radians(degrees)), np.cos(np.radians(degrees)), 0.0]])  # round from the front toward the left leg's outside
        for degrees in (0, 45, 90, 130):  # where the cloth hangs: as the leg was cut
            self.assertAlmostEqual(float(free(v, way(degrees))[0]), full, msg=degrees)
            self.assertAlmostEqual(float(under(v, way(degrees))[0]), base, msg=degrees)
        self.assertAlmostEqual(float(under(v, way(178))[0]), full)  # behind, baggy still
        around = np.concatenate([way(d) for d in range(-180, 180, 2)])
        eased = under(np.repeat(v, len(around), axis=0), around)
        self.assertLess(np.abs(np.diff(eased)).max(), 0.004)  # no step where the cloth's edge lies
        self.assertTrue((eased <= free(np.repeat(v, len(around), axis=0), around) + 1e-12).all())
        self.assertEqual(tailor.unbuilt_settings(design.load('gang-koshari')), [])  # baggy under its hip cloth

    def test_a_cut_offs_hem_hangs_in_tatters_or_a_fringe_over_the_hips(self):
        rag = tailor.ROLES.index('rag')
        made = {}
        for style in ('tatters', 'fringe'):
            parts = {}
            for token, radius, low, high in (('chest', 0.14, 1.00, 1.45), ('pelvis', 0.17, 0.86, 1.00)):  # hips wider than the waist
                v, f = trunk(radius=radius, low=low, high=high, rings=13)
                parts[token] = {'v': v, 'f': f, 'role': np.full(len(f), tailor.ROLES.index('shell'))}
            before = len(parts['chest']['v'])
            hung = tailor.ragged(parts, copy.deepcopy(TrousersTest.LEGS), MARKS, {}, {'vest_rags': style})
            self.assertEqual(set(hung), {'chest'})
            added = parts['chest']['v'][before:]
            self.assertLess(added[:, 2].min(), 1.00 - 0.06)  # hung past the hem
            under = added[added[:, 2] < 0.99]
            self.assertGreater(np.hypot(under[:, 0], under[:, 1]).min(), 0.17 * np.cos(np.pi / 32) + 0.004)  # clear of the hips under it
            self.assertFalse((np.abs(np.degrees(np.arctan2(added[:, 0], added[:, 1]))) < 12).any())  # none before, where it hangs open
            mine = parts['chest']['role'] == rag
            corners = parts['chest']['v'][parts['chest']['f'][mine]]
            self.assertGreater(np.einsum('ij,ij->i', corners[:, 0], np.cross(corners[:, 1], corners[:, 2])).sum(), 0.0)
            self.assertLessEqual(len(parts['chest']['f']), tailor.bake.BUDGET['chest'])
            made[style] = (hung['chest'], parts['chest'])
        self.assertEqual(made['tatters'][0], 8)
        self.assertGreater(made['fringe'][0], 18)  # many narrow strips
        part = made['tatters'][1]
        points = part['v'][part['f'][part['role'] == rag]].mean(axis=1)
        cut = _shirt('tee', vest='cut-off', dark_vest=True, vest_rags='tatters')
        _, layer, _ = tailor.paint('chest', points, np.full(len(points), rag), np.tile([0.0, 1.0, 0.0], (len(points), 1)), {**MARKS, 'shirt': cut}, wear=0.0)
        self.assertTrue((layer == L['cloth2']).all())  # the cut-off's own hide
        refused = self._designed(shirt={'vest': 'none', 'vest_rags': 'fringe', 'vest_detail': False, 'dark_vest': False})
        self.assertTrue(any('hem' in reason for reason in tailor.unbuilt_settings(refused)))

    def test_a_lit_print_shares_the_back_patchs_channel(self):
        plain = _shirt('tee', stripe=None, patch=None, print='skull', vest='cut-off')
        usual, lit = _chest(plain, step=0.002), _chest({**plain, 'lit_print': True}, step=0.002)
        inked = usual[1] == L['leather2']
        self.assertTrue(inked.any())
        self.assertTrue((lit[1][inked] == L['metal2']).all())
        self.assertTrue(np.array_equal(usual[1][~inked], lit[1][~inked]))
        self.assertEqual(design.load('gang-godz')['glow']['channels']['chest'], 'metal2')
        self.assertGreater(jacket.SIGN_SCALE['winged a'], 1.3)  # a narrow back sign drawn larger

    def test_a_torn_shirt_is_holed_but_its_print_is_whole(self):
        plain = _shirt('tee', stripe=None, patch=None, print='skull')
        sound, torn = _chest(plain, step=0.002), _chest({**plain, 'torn': True}, step=0.002)
        holed = torn[1] == L['skin']  # the wearer's skin in each hole
        self.assertTrue((torn[1][~holed] == sound[1][~holed]).all())
        self.assertFalse((sound[1] == L['skin']).any())
        self.assertTrue(0.01 < holed.mean() < 0.3)
        self.assertFalse(holed[sound[1] == L['cloth2']].any())


class StreetJacketTest(unittest.TestCase):
    def test_it_is_cut_off_at_the_waist_and_the_other_kinds_are_not(self):
        self.assertIn('crop', jacket.KINDS['street jacket'])
        self.assertTrue(all('crop' not in jacket.KINDS[kind] for kind in ('puffer jacket', 'blazer')))
        self.assertIs(jacket.PAINTERS['street jacket'], jacket.paint_street)
        vertices, faces = trunk(radius=0.2, low=0.85, high=1.5, rings=27)
        vertices, faces = vertices[:-2], faces[(faces < len(vertices) - 2).all(axis=1)]  # open at the neck and the hem
        torso, crop = np.array([0.0, 0.0, 1.0]), jacket.KINDS['street jacket']['crop']
        cut = jacket.cropped(vertices, faces, torso, np.zeros(len(vertices)), crop)
        self.assertAlmostEqual(cut[:, 2].min(), 1.0 + crop[0], delta=0.004)
        kept = vertices[:, 2] > 1.0 + crop[1] + 0.03
        np.testing.assert_allclose(cut[kept], vertices[kept], atol=1e-9)
        np.testing.assert_allclose(np.hypot(cut[:, 0], cut[:, 1]), 0.2, atol=0.003)  # drawn up, not in
        sleeves = np.where(vertices[:, 0] > 0.15, 1.0, 0.0)  # what is an arm's is left hanging
        left = jacket.cropped(vertices, faces, torso, sleeves, crop)
        np.testing.assert_allclose(left[sleeves > 0.5], vertices[sleeves > 0.5], atol=1e-9)

    def test_its_trunk_is_drawn_in_to_the_hem_in_one_slope(self):
        vertices, faces = trunk(radius=0.2, low=0.97, high=1.5, rings=54)
        vertices, faces = vertices[:-2], faces[(faces < len(vertices) - 2).all(axis=1)]
        crop = jacket.KINDS['street jacket']['crop']
        frames = {'torso_g': np.eye(4)}
        frames['torso_g'][2, 3] = 1.0
        worn = np.full((361, 200), 0.12)  # what is worn: 12 cm out all round, from 0.6 m up
        with mock.patch.object(jacket.robe, 'round_outside', return_value=(worn, 0.6)):
            drawn = jacket.tapered(vertices, faces, frames, {'chest': None}, np.zeros(len(vertices)), crop)
            left = jacket.tapered(vertices, faces, frames, {'chest': None}, np.ones(len(vertices)), crop)
        np.testing.assert_allclose(left, vertices, atol=1e-12)  # a sleeve is no trunk
        radius, z = np.hypot(drawn[:, 0], drawn[:, 1]), vertices[:, 2]
        np.testing.assert_allclose(drawn[:, 2], z, atol=1e-12)
        self.assertAlmostEqual(radius[z < 0.971].mean(), 0.12 + jacket.CROP_ROOM, delta=0.002)  # at the hem, on what is worn
        np.testing.assert_allclose(radius[(z > 1.0 + crop[1] + 0.02) & (vertices[:, 1] > 0.0)], 0.2, atol=1e-6)  # the chest as it was
        room, full, low, high = jacket.BACK_ROOM
        behind = vertices[:, 1] < -full - 0.03
        held = behind & (z > 1.0 + crop[1]) & (z < 1.47 - low - 0.03)
        self.assertLess(radius[held].max(), 0.12 + room + 0.003)  # its back is kept by the shirt's, not bowed off it
        self.assertGreater(radius[held].min(), 0.12 + jacket.CROP_ROOM)
        np.testing.assert_allclose(radius[behind & (z > 1.47 - high + 0.02)], 0.2, atol=0.002)  # the shoulders and collar are left
        rows = np.array([radius[np.abs(z - level) < 1e-6].mean() for level in np.unique(np.round(z, 6))])
        self.assertTrue((np.diff(rows) > -1e-6).all())  # never out again on the way down
        self.assertLess(np.abs(np.diff(rows)).max(), 0.012)  # and no step: a centimetre a row at the most

    def _front(self, wear=0.0, style=None):
        x, z = np.meshgrid(np.arange(-0.2, 0.2001, 0.001), np.arange(1.02, 1.50, 0.001), indexing='ij')
        points = np.stack([x.ravel(), np.full(x.size, 0.12), z.ravel()], axis=1)
        marks = {'arm': np.zeros(len(points)), 'torso': np.array([0.0, 0.0, 1.0]), 'open': True, 'edge': np.abs(points[:, 0]) - 0.07,
                 'collar': 1.50 - points[:, 2], 'hem': points[:, 2] - 1.02, 'cuff': np.full(len(points), np.inf), 'lining': np.zeros(len(points))}
        keep = marks['edge'] > 0  # the open front's gap is no cloth
        marks = {key: value[keep] if isinstance(value, np.ndarray) and value.shape == keep.shape else value for key, value in marks.items()}
        marks.update({'style': style} if style else {})
        shade, layer, height, rough = jacket.paint_street(points[keep], np.tile([0.0, 1.0, 0.0], (int(keep.sum()), 1)), marks, wear)
        return points[keep], marks, shade, layer

    def test_a_woven_band_runs_down_each_front_inside_its_edge(self):
        points, marks, shade, layer = self._front()
        inset, wide = jacket.STREET['band']
        woven = np.isin(layer, [L['cloth2'], L['leather1'], L['leather2']])
        body = (marks['collar'] > jacket.STREET['collar'] + 0.002) & (marks['hem'] > jacket.STREET['hem'] + 0.002)
        self.assertTrue(woven[body & (marks['edge'] > inset + 0.001) & (marks['edge'] < inset + wide - 0.001)].any())
        self.assertFalse(woven[body & (marks['edge'] > inset + wide + 0.001)].any())
        self.assertTrue((woven[body] & (points[body, 0] > 0)).any() and (woven[body] & (points[body, 0] < 0)).any())
        self.assertTrue((layer == L['metal1']).any())  # its snaps
        self.assertLess(shade[layer == L['cloth1']].mean(), 90)  # black, on the neutral row

    def test_a_piped_jacket_has_plain_lines_where_the_bands_edges_were(self):
        points, marks, shade, layer = self._front(style={'trim': 'piping'})
        inset, wide = jacket.STREET['band']
        body = (marks['collar'] > jacket.STREET['collar'] + 0.002) & (marks['hem'] > jacket.STREET['hem'] + 0.002)
        along = marks['edge'] - inset
        lines = body & ((along > 0.001) & (along < jacket.PIPING - 0.001) | (along > wide - jacket.PIPING + 0.001) & (along < wide - 0.001))
        between = body & (along > jacket.PIPING + 0.001) & (along < wide - jacket.PIPING - 0.001)
        self.assertTrue((layer[lines] == L['cloth2']).mean() > 0.9)  # the first colour alone
        self.assertFalse(np.isin(layer[between], [L['cloth2'], L['leather1'], L['leather2']]).any())
        with self.assertRaises(ValueError):
            jacket.write(None, None, None, 'pmh0', 1, None, kind='blazer', style={'trim': 'piping'})
        with self.assertRaises(ValueError):
            jacket.write(None, None, None, 'pmh0', 1, None, kind='street jacket', style={'trim': 'tartan'})

    def test_a_shoulder_strap_is_buttoned_by_the_collar(self):
        x, y = np.meshgrid(np.arange(-0.24, 0.2401, 0.001), np.arange(-0.05, 0.0501, 0.001), indexing='ij')
        points = np.stack([x.ravel(), y.ravel(), np.full(x.size, 1.46)], axis=1)
        count = len(points)
        marks = {'arm': np.zeros(count), 'torso': np.array([0.0, 0.0, 1.0]), 'open': True, 'edge': np.full(count, 0.2), 'collar': np.abs(points[:, 0]) - 0.03,
                 'hem': np.full(count, 0.4), 'cuff': np.full(count, np.inf), 'lining': np.zeros(count),
                 'upper': {'l': (np.array([-0.2, 0.0, 1.45]), np.array([-0.3, 0.0, 1.2])), 'r': (np.array([0.2, 0.0, 1.45]), np.array([0.3, 0.0, 1.2]))}}
        shade, layer, height, rough = jacket.paint_street(points, np.tile([0.0, 0.0, 1.0], (count, 1)), marks, 0.0)
        reach, inside, half = jacket.STREET['epaulette']
        raised = height > 0.001
        for side in (-1.0, 1.0):
            on = raised & (points[:, 0] * side > 0)
            self.assertTrue(on.any())
            self.assertGreater((points[on, 0] * side).min(), reach - 1e-9)
            self.assertLess((points[on, 0] * side).max(), 0.2 - inside + 1e-9)
            self.assertLess(np.abs(points[on, 1]).max(), half + 1e-9)
            stud = (layer == L['metal1']) & (points[:, 0] * side > 0)
            self.assertTrue(stud.any() and np.abs(points[stud, 0] * side - reach - 0.013).max() < 0.006)

    def test_a_worn_jacket_is_faded_and_creased(self):
        new, worn = self._front(0.0), self._front(0.8)
        cloth = (new[3] == L['cloth1']) & (worn[3] == L['cloth1'])
        self.assertGreater(worn[2][cloth].std(), new[2][cloth].std() + 3)
        self.assertGreater(worn[2][cloth].mean(), new[2][cloth].mean())  # black cloth wears paler

    def test_its_knit_hem_and_collar_carry_two_lines(self):
        points, marks, shade, layer = self._front()
        for knit in (marks['hem'] < jacket.STREET['hem'] - 0.001, marks['collar'] < jacket.STREET['collar'] - 0.001):
            self.assertEqual(set(np.unique(layer[knit])), {L['cloth1'], L['cloth2']})


if __name__ == '__main__':
    unittest.main()
