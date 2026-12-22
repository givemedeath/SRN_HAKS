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

    def test_a_print_is_not_drawn_under_a_vest(self):
        designed = copy.deepcopy(design.load('gang-koshari'))
        self.assertEqual(tailor.unbuilt_settings(designed), [])
        designed['garments']['shirt']['vest'] = 'cut-off'
        self.assertTrue(any('print under a vest' in reason for reason in tailor.unbuilt_settings(designed)))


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
        added = tailor.knee_shells(parts, TrousersTest.LEGS)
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


class GearTest(unittest.TestCase):
    BONES = {'belt_g': _frame(0, 0, 1.2), 'lthigh_g': _frame(-0.1, 0, 1.0), 'lshin_g': _frame(-0.1, 0, 0.54), 'rthigh_g': _frame(0.1, 0, 1.0)}
    LEGS = {'r': {'hip': np.array([0.1, 0.0, 1.0]), 'knee': np.array([0.1, 0.0, 0.54])}}

    def _made(self, pieces=gear.PIECES):
        with mock.patch.object(gear, 'landmarks', return_value={'tall': gear.TALL}):
            return gear.made(self.BONES, trunk(radius=0.15, low=0.4, high=1.6, rings=49), _tube(0.1, 0.08, 0.5, 1.05), self.LEGS, pieces)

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

    def test_each_piece_rides_its_own_bones(self):
        made = self._made()
        v, weights = made[0], made[3]['weights']
        np.testing.assert_allclose(weights.sum(axis=1), 1.0, atol=1e-9)
        torso, pelvis, left, right = (gear.BONES.index(name) for name in ('torso_g', 'pelvis_g', 'lthigh_g', 'rthigh_g'))
        self.assertTrue((weights[self._of(made, 'strap', 'pouch', 'flap'), torso] == 1.0).all())
        self.assertTrue((weights[self._of(made, 'holster', 'pistol', 'band'), right] == 1.0).all())
        cloth = self._of(made, 'cloth')
        high, low = cloth[v[cloth, 2] > 1.15], cloth[v[cloth, 2] < 0.75]
        self.assertGreater(weights[high, pelvis].min(), 0.5)
        self.assertGreater(weights[low, left].min(), 0.5)
        drop = self._of(made, 'webbing')
        self.assertGreater(weights[drop[np.argmax(v[drop, 2])], pelvis], 0.9)
        self.assertGreater(weights[drop[np.argmin(v[drop, 2])], right], 0.9)

    def test_a_design_chooses_its_pieces(self):
        made = self._made(('holster',))
        self.assertEqual({gear.ROLES[k] for k in np.unique(made[2])}, {'holster', 'pistol', 'band', 'webbing'})
        with self.assertRaises(ValueError):
            self._made(())
        self.assertEqual(design.PIECES['gear belt'], gear.PIECES)
        for kind, piece in (('leather belt', 'pouches'), ('utility belt', 'holster'), ('gear belt', 'towel')):
            with self.assertRaises(ValueError):
                design._garment('belt', {'kind': kind, 'pieces': [piece]}, 'test.belt')
        self.assertEqual(design._garment('belt', {'kind': 'gear belt'}, 'test.belt')['pieces'], list(gear.PIECES))

    def test_each_piece_is_painted_in_its_own_channels(self):
        v, f, roles, marks = self._made()
        corners = v[f]
        points = corners.mean(axis=1)
        normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
        shade, layer, height, rough = gear.paint(points, roles, normals, marks, wear=0.0)
        of = lambda name: layer[roles == gear.ROLES.index(name)]
        self.assertTrue((of('pistol') == L['metal2']).all())
        self.assertTrue(np.isin(of('strap'), [L['leather1']]).all() and np.isin(of('band'), [L['leather1']]).all())
        self.assertTrue(np.isin(of('pouch'), [L['leather1'], L['metal1']]).all())
        self.assertTrue(np.isin(of('holster'), [L['cloth1'], L['metal1']]).all())
        self.assertTrue({L['cloth1'], L['cloth2']} <= set(of('sash')))  # woven all down
        self.assertTrue(set(of('cloth')) <= {L['cloth1'], L['cloth2'], L['leather1'], L['leather2']})
        self.assertLess(shade[(roles == gear.ROLES.index('cloth')) & (layer == L['cloth1'])].mean(), 90)  # black, on the neutral row
        self.assertNotIn(L['metal2'], set(gear.BELT_CHANNELS.values()))  # the belt's buckle is no pistol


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

    def _front(self, wear=0.0):
        x, z = np.meshgrid(np.arange(-0.2, 0.2001, 0.001), np.arange(1.02, 1.50, 0.001), indexing='ij')
        points = np.stack([x.ravel(), np.full(x.size, 0.12), z.ravel()], axis=1)
        marks = {'arm': np.zeros(len(points)), 'torso': np.array([0.0, 0.0, 1.0]), 'open': True, 'edge': np.abs(points[:, 0]) - 0.07,
                 'collar': 1.50 - points[:, 2], 'hem': points[:, 2] - 1.02, 'cuff': np.full(len(points), np.inf), 'lining': np.zeros(len(points))}
        keep = marks['edge'] > 0  # the open front's gap is no cloth
        marks = {key: value[keep] if isinstance(value, np.ndarray) and value.shape == keep.shape else value for key, value in marks.items()}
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

    def test_its_knit_hem_and_collar_carry_two_lines(self):
        points, marks, shade, layer = self._front()
        for knit in (marks['hem'] < jacket.STREET['hem'] - 0.001, marks['collar'] < jacket.STREET['collar'] - 0.001):
            self.assertEqual(set(np.unique(layer[knit])), {L['cloth1'], L['cloth2']})


if __name__ == '__main__':
    unittest.main()
