"""The detail pass of the uniforms and street clothes (user, 2026-12-24: "Detail pass"): a worker's gear on the belt,
stencilled words, soiling, and the seat gathered at the hips."""
import copy
import unittest
from unittest import mock

import numpy as np

from tools.armorkit import export, seams
from tools.tailorkit import design, gear, motif, tailor
from tools.tailorkit.test_bag import trunk
from tools.tailorkit.test_gear import _frame, _tube
from tools.tailorkit.test_uniform import MARKS, NECK, SHELL, _chest, _shirt

L = export.LAYERS
WORK = ('belt pouches', 'tools', 'radio', 'rag')


class WorkGearTest(unittest.TestCase):
    BONES = {'belt_g': _frame(0, 0, 1.2), 'lthigh_g': _frame(-0.1, 0, 1.0), 'lshin_g': _frame(-0.1, 0, 0.54), 'rthigh_g': _frame(0.1, 0, 1.0),
             'neck_g': _frame(0, 0, 1.55), 'lbicep_g': _frame(-0.19, 0, 1.5)}
    LEGS = {'r': {'hip': np.array([0.1, 0.0, 1.0]), 'knee': np.array([0.1, 0.0, 0.54])}, 'l': {'hip': np.array([-0.1, 0.0, 1.0]), 'knee': np.array([-0.1, 0.0, 0.54])}}

    def _made(self, pieces=WORK):
        with mock.patch.object(gear, 'landmarks', return_value={'tall': gear.TALL}):
            return gear.made(self.BONES, trunk(radius=0.15, low=0.4, high=1.6, rings=49), _tube(0.1, 0.08, 0.5, 1.05), self.LEGS, pieces, left=_tube(-0.1, 0.08, 0.5, 1.05))

    def _of(self, made, *names):
        return np.unique(made[1][np.isin(made[2], [gear.ROLES.index(name) for name in names])])

    def test_a_workers_pieces_hang_on_the_belt_at_the_hips(self):
        made = self._made()
        v, weights = made[0], made[3]['weights']
        self.assertEqual({gear.ROLES[k] for k in np.unique(made[2])}, {'hippouch', 'hipflap', 'toolpouch', 'tool', 'radio', 'rag'})
        np.testing.assert_allclose(weights.sum(axis=1), 1.0, atol=1e-9)
        belt = 1.2 - gear.utility.DRESS_DROP
        for names in (('hippouch', 'hipflap'), ('toolpouch',), ('radio',), ('rag',)):
            mine = v[self._of(made, *names)]
            self.assertGreater(np.hypot(mine[:, 0], mine[:, 1]).min(), 0.15 - 0.002, names)  # outside what is worn
        rigid = self._of(made, 'hippouch', 'hipflap', 'toolpouch', 'tool', 'radio')
        self.assertTrue((weights[rigid, gear.BONES.index('pelvis_g')] == 1.0).all())  # they ride the hips
        pouches = v[self._of(made, 'hippouch')]
        self.assertTrue(pouches[:, 0].min() < -0.08 and pouches[:, 0].max() > 0.08)  # one at either hip
        self.assertGreater(pouches[:, 1].min(), 0.0)  # before the hips
        self.assertTrue(pouches[:, 2].max() > belt and pouches[:, 2].min() < belt - 0.04)  # over the belt, hanging under it
        holder, tools = v[self._of(made, 'toolpouch')], v[self._of(made, 'tool')]
        self.assertGreater(holder[:, 0].min(), 0.1)  # on the right hip
        self.assertGreater(tools[:, 2].max(), holder[:, 2].max() + 0.03)  # the tools stand out of its mouth
        self.assertGreater(tools[:, 2].min(), holder[:, 2].min())  # and not through its foot
        radio = v[self._of(made, 'radio')]
        self.assertTrue(radio[:, 0].max() < 0.0 and radio[:, 1].min() > 0.0)  # before the left hip
        self.assertGreater(radio[:, 2].max(), belt + gear.RADIO[2] + gear.RADIO[4][1] - 0.01)  # its aerial over it
        rag = self._of(made, 'rag')
        self.assertLess(v[rag, 0].max(), 0.0)  # on the left hip
        self.assertLess(v[rag, 2].max(), belt)  # pulled through the belt: it hangs under it
        self.assertAlmostEqual(v[rag, 2].max() - v[rag, 2].min(), gear.RAG[2], delta=0.01)
        top, foot = rag[v[rag, 2] > v[rag, 2].max() - 0.01], rag[v[rag, 2] < v[rag, 2].min() + 0.01]
        self.assertLess(np.ptp(v[top] @ np.array([np.cos(gear.RAG[0]), -np.sin(gear.RAG[0]), 0.0])), 0.75 * gear.RAG[1])  # gathered under the belt
        self.assertTrue((weights[top, gear.BONES.index('pelvis_g')] > 0.9).all())
        self.assertTrue((weights[foot, gear.BONES.index('lthigh_g')] > 0.9).all())  # and passed to the thigh it hangs down

    def test_a_workers_pieces_are_painted_in_their_own_channels(self):
        v, f, roles, marks = self._made()
        corners = v[f]
        points = corners.mean(axis=1)
        normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
        shade, layer, _, _ = gear.paint(points, roles, normals, marks, wear=0.0)
        of = lambda name: layer[roles == gear.ROLES.index(name)]
        self.assertTrue(set(of('hippouch')) <= {L['leather1'], L['metal1']} and set(of('toolpouch')) <= {L['leather1'], L['metal1']})  # hide, buckled or riveted
        self.assertTrue({L['metal2']} <= set(of('tool')) and set(of('tool')) <= {L['metal2'], L['cloth2']})  # steel, a driver's grip
        self.assertTrue({L['cloth1']} <= set(of('radio')) and set(of('radio')) <= {L['cloth1'], L['leather2'], L['metal1']})  # a black case, its window, its dial
        self.assertLess(shade[(roles == gear.ROLES.index('radio')) & (layer == L['cloth1'])].mean(), 90)
        self.assertTrue((of('rag') == L['cloth2']).all())
        clean = shade[roles == gear.ROLES.index('rag')].mean()
        worn = gear.paint(points, roles, normals, marks, wear=1.0)[0]
        self.assertLess(worn[roles == gear.ROLES.index('rag')].mean(), clean - 8)  # a rag is what the grease is wiped on

    def test_pieces_that_would_share_a_hip_are_refused(self):
        for pieces, said in ((['rag', 'hip cloth'], 'rag with hip cloth'), (['tools', 'holster'], 'tools with holster'), (['vials', 'radio'], 'vials with radio'),
                             (['vials', 'belt pouches'], 'vials with belt pouches')):
            one = copy.deepcopy(design.load('gang-koshari'))
            one['garments']['belt']['pieces'] = pieces
            self.assertTrue(any(said in reason for reason in tailor.unbuilt_settings(one)), pieces)
        fine = copy.deepcopy(design.load('gang-koshari'))
        fine['garments']['belt']['pieces'] = list(WORK)
        self.assertEqual(tailor.unbuilt_settings(fine), [])
        self.assertEqual(design._garment('belt', {'kind': 'gear belt', 'pieces': list(WORK)}, 'test.belt')['pieces'], list(WORK))
        with self.assertRaises(ValueError):
            design._garment('belt', {'kind': 'leather belt', 'pieces': ['tools']}, 'test.belt')


def hipped(waist=0.15, hips=0.185, bloused=0.158, belt=1.2 - gear.utility.DRESS_DROP, around=48):
    """What is worn, as a standing surface round the belt's axis: a waist the belt lies on, hips widening under it over
    9 cm, and a shirt bloused out over the belt's top. On a cylinder every piece hangs plumb on the belt whatever it is
    stood off; a wearer has hips."""
    levels = np.concatenate([np.linspace(0.4, belt - 0.11, 10), np.linspace(belt - 0.105, belt - 0.016, 12), [belt - 0.0155, belt + 0.0155, belt + 0.0165], np.linspace(belt + 0.03, 1.6, 10)])
    radius = np.where(levels > belt + 0.016, bloused, np.where(levels > belt - 0.0158, waist, np.interp(belt - levels, [0.016, 0.105], [waist, hips])))
    angle = np.linspace(0, 2 * np.pi, around, endpoint=False)
    vertices = [[r * np.cos(a), r * np.sin(a), z] for r, z in zip(radius, levels) for a in angle] + [[0.0, 0.0, levels[-1]], [0.0, 0.0, levels[0]]]
    faces, rings = [], len(levels)
    for k in range(rings - 1):
        for i in range(around):
            a, b, c, d = k * around + i, k * around + (i + 1) % around, (k + 1) * around + i, (k + 1) * around + (i + 1) % around
            faces += [(a, b, d), (a, d, c)]
    top, bottom, last = len(vertices) - 2, len(vertices) - 1, (rings - 1) * around
    faces += [(top, last + i, last + (i + 1) % around) for i in range(around)] + [(bottom, (i + 1) % around, i) for i in range(around)]
    return np.array(vertices), np.array(faces)


class OnTheBeltTest(unittest.TestCase):
    """User, 2026-12-24, of a game picture of the custodian: "looks like some belt parts are disconnected from the belts". Every
    belt pouch of the twelve drafts that wear them stood 19 to 22 mm off its strap, the tool pouch 28 to 29 mm, the radio
    18 to 26 mm; the gangs' vials and tusks up to 40 mm, their hip cloths up to 29 mm (measured on the builds of both Human
    bodies): each was stood clear of the widest of what is worn behind all of it, the hips under the belt and the shirt
    over it, and not hung on the belt."""
    BONES = WorkGearTest.BONES
    LEGS = WorkGearTest.LEGS
    def _worn(self):
        worn = hipped()
        v, f, roles, _ = gear.utility.made(self.BONES, worn, (), dress=True)
        return worn, (v, f[roles == gear.utility.ROLES.index('strap')])

    def _made(self, worn, pieces, **given):
        with mock.patch.object(gear, 'landmarks', return_value={'tall': gear.TALL}):
            return gear.made(self.BONES, worn, _tube(0.1, 0.08, 0.5, 1.05), self.LEGS, pieces, left=_tube(-0.1, 0.08, 0.5, 1.05), **given)

    def test_every_piece_that_hangs_on_the_belt_touches_its_strap(self):
        worn, strap = self._worn()
        for pieces in (WORK, ('vials',), ('tusks',), ('hip cloth',), ('sling',)):
            for given in ({}, {'strap': strap}):  # where the belt is laid, and on the belt it is given
                made = self._made(worn, pieces, **given)
                self.assertEqual({gear.ROLES[k] for k in np.unique(made[2])} >= {name for piece in pieces for name in gear.HUNG[piece]}, True, pieces)
                self.assertEqual(gear.afloat(*made[:3], strap), {}, (pieces, sorted(given)))  # mm off its strap, of each piece that is

    def test_the_moving_belts_check_reads_a_hip_cloth_up_to_its_tucked_top(self):
        from tools.tailorkit import gear_motion
        worn, _ = self._worn()
        belt_v, belt_f, belt_roles, _ = gear.utility.made(self.BONES, worn, (), dress=True)
        v, f, roles, marks = self._made(worn, ('hip cloth', 'holster', 'pouches'), strap=(belt_v, belt_f[belt_roles == gear.utility.ROLES.index('strap')]))
        skin_v, skin_f = np.concatenate([belt_v, v]), np.concatenate([belt_f, f + len(belt_v)])  # one skin, the belt first (`bag.write`)
        weight = np.zeros((len(skin_v), len(gear.BONES)))
        weight[:len(belt_v), gear.BONES.index('pelvis_g')] = 1.0
        weight[len(belt_v):] = marks['weights']
        centre = np.array([0.0, 0.0, 1.2])
        top = 1.2 - gear.utility.DRESS_DROP - gear.STRAP[0] / 2 - 0.001
        found = gear_motion.hip_cloth(skin_v, skin_f, {bone: weight[:, k] for k, bone in enumerate(gear.BONES)}, centre, top)
        hung = f[np.isin(roles, [gear.ROLES.index(name) for name in ('cloth', 'sash')])] + len(belt_v)
        hung = hung[(skin_v[hung][..., 2] < top + 0.002).any(axis=1)]  # all of them but the rim round their top, which lies level behind the belt
        gear_found = found[(found >= len(belt_v)).all(axis=1)]
        self.assertEqual(sorted(map(tuple, gear_found)), sorted(map(tuple, hung)))  # the cloth and the sash, and nothing of the holster or the pouches
        tucked = (skin_v[gear_found][..., 2] > top + 0.002).any(axis=1)
        self.assertGreater(tucked.sum(), 40)  # the faces down from the row behind the belt: read by the edge alone they were left out
        self.assertLess(skin_v[np.unique(found[(found < len(belt_v)).all(axis=1)]), 2].max(), top + 0.002)  # of the belt only its underside, which no hip lies behind

    def test_a_piece_stood_off_the_belt_is_found(self):
        worn, strap = self._worn()
        v, f, roles, _ = self._made(worn, WORK)
        out = v * np.array([1.0, 1.0, 0.0])
        holder = np.zeros(len(v), bool)
        holder[np.unique(f[np.isin(roles, [gear.ROLES.index(name) for name in ('toolpouch', 'tool')])])] = True
        moved = v + 0.012 * holder[:, None] * out / np.maximum(np.linalg.norm(out, axis=1), 1e-9)[:, None]
        found = gear.afloat(moved, f, roles, strap)
        self.assertEqual(list(found), ['tools'])
        self.assertAlmostEqual(found['tools'], 12.0 + 1000 * gear.ON_BELT, delta=2.5)
        self.assertEqual(gear.afloat(moved, f, roles, strap, pieces=('radio', 'rag')), {})  # only the pieces asked after
        aerial = np.unique(f[np.isin(roles, gear.ROLES.index('radio'))])
        self.assertGreater(v[aerial, 2].max(), strap[0][:, 2].max() + 0.03)  # the aerial stands on its handset, well over the belt: on it with the handset

    def test_a_hanging_piece_lies_on_the_hip_and_the_tools_stand_plumb(self):
        worn, strap = self._worn()
        v, f, roles, marks = self._made(worn, WORK, strap=strap)
        belt = 1.2 - gear.utility.DRESS_DROP
        hips = lambda z: np.interp(belt - z, [0.016, 0.105], [0.15, 0.185])
        of = lambda *names: v[np.unique(f[np.isin(roles, [gear.ROLES.index(name) for name in names])])]
        for name, deep in (('hippouch', gear.BELT_POUCH[0][2]), ('toolpouch', gear.TOOLS[1][2])):
            mine = of(name)
            foot = mine[mine[:, 2] < mine[:, 2].min() + 0.012]
            reach = np.hypot(foot[:, 0], foot[:, 1])
            self.assertGreater(reach.max(), hips(foot[:, 2].mean()) + 0.7 * deep, name)  # not sunk in the hip it hangs before
            self.assertLess(reach.max(), hips(foot[:, 2].mean()) + deep + 0.012, name)  # nor held off it: it lies on it
        frame = marks['tools'][0]
        self.assertGreater(float(frame['out'][2]), 0.15)  # the holder leans out with the hip
        np.testing.assert_allclose(marks['tools plumb'], [0.0, 0.0, 1.0], atol=1e-9)
        tools = of('tool')
        over = tools[tools[:, 2] > belt + 0.03]
        self.assertGreater(np.hypot(over[:, 0], over[:, 1]).min(), 0.158 + 0.002)  # and its tools stand clear of the shirt over the belt
        self.assertLess(np.ptp(tools @ gear.bag.frame_at(gear.TOOLS[0])['out']), 0.008 + 0.002)  # plumb: from foot to head no thicker than a tool is


class WordTest(unittest.TestCase):
    PLAIN = dict(stripe=None, patch=None, pocket=None)

    def test_a_word_is_stencilled_across_the_back_and_read_from_behind(self):
        cut = _shirt('uniform shirt', **self.PLAIN)
        points, layer, shade = _chest({**cut, 'back': 'METRO'}, front=False, step=0.002)
        word = layer == L['cloth2']
        self.assertTrue(word.any())
        self.assertFalse((_chest(cut, front=False, step=0.002)[1] == L['cloth2']).any())
        self.assertFalse((_chest({**cut, 'back': 'METRO'}, step=0.002)[1] == L['cloth2']).any())  # none on the front
        self.assertLess(np.abs(points[word, 0]).max(), tailor.BACK_WORD[1] / 2 + 0.01)
        self.assertAlmostEqual(float(NECK - points[word, 2].mean()), tailor.BACK_WORD[2] * MARKS['tall'], delta=0.012)  # across the shoulder blades
        self.assertGreater(shade[word].mean(), 180)
        self.assertLess(_chest({**cut, 'back': 'METRO', 'ink': 'dark'}, front=False, step=0.002)[2][word].mean(), 70)
        # an L's foot runs to the reader's right: behind the wearer, that is the wearer's right, +x
        one = _chest({**cut, 'back': 'L'}, front=False, step=0.001)
        mine = one[1] == L['cloth2']
        low = mine & (one[0][:, 2] < one[0][mine, 2].min() + 0.004)
        self.assertGreater(one[0][low, 0].mean(), one[0][mine, 0].mean() + 0.002)
        two = _chest({**cut, 'back': 'DENVER/UTILITY'}, front=False, step=0.002)
        rows = two[0][two[1] == L['cloth2'], 2]
        self.assertGreater(np.ptp(rows), 1.5 * np.ptp(points[word, 2]))  # the second line under the first
        for kind in ('tee', 'hoodie'):
            self.assertTrue((_chest({**_shirt(kind, **self.PLAIN), 'back': 'STAFF'}, front=False, step=0.002)[1] == L['cloth2']).any(), kind)
        at = lambda cut: float(NECK - _chest({**cut, 'back': 'METRO'}, front=False, step=0.002)[0][_chest({**cut, 'back': 'METRO'}, front=False, step=0.002)[1] == L['cloth2'], 2].mean())
        hooded, bare = at(_shirt('hoodie', **self.PLAIN)), at(_shirt('hoodie', **self.PLAIN, hood=False))
        self.assertAlmostEqual(bare, tailor.BACK_WORD[2] * MARKS['tall'], delta=0.012)
        self.assertAlmostEqual(hooded, tailor.PATCH_BACK[0] * MARKS['tall'], delta=0.012)  # under the hood's bag, not half hidden by it
        self.assertGreater(hooded - 0.03, tailor.HOOD_ROLL[1][1] + 2 * tailor.HOOD_BAG[1])  # its letters' tops clear of the roll and the bag under it

    def test_a_word_on_a_vests_back_is_in_its_bands_channel(self):
        cut = _shirt('uniform shirt', vest='hi-vis', **self.PLAIN)
        plain = _chest(cut, front=False, step=0.002)[1]
        points, layer, _ = _chest({**cut, 'back': 'AZTECH'}, front=False, step=0.002)
        word = (layer == L['cloth2']) & (plain != L['cloth2'])
        self.assertTrue(word.any())
        self.assertTrue((plain[word] == L['leather2']).all())  # on the vest's mesh

    def test_a_word_over_the_breast_is_on_the_wearers_left(self):
        cut = _shirt('uniform shirt', **self.PLAIN)
        points, layer, _ = _chest({**cut, 'breast': 'AUTO'}, step=0.001)
        word = layer == L['cloth2']
        self.assertTrue(word.any())
        self.assertAlmostEqual(float(points[word, 0].mean()), tailor.POCKET['x'], delta=0.008)  # the wearer's left is -x
        self.assertLess(np.ptp(points[word, 0]), tailor.BACK_WORD[5] + 0.004)
        self.assertLess(np.ptp(points[word, 2]), tailor.BACK_WORD[4] + 0.004)
        # read from before the wearer: an L's foot runs to the reader's right, the wearer's left
        one = _chest({**cut, 'breast': 'L'}, step=0.0005)
        mine = one[1] == L['cloth2']
        low = mine & (one[0][:, 2] < one[0][mine, 2].min() + 0.002)
        self.assertLess(one[0][low, 0].mean(), one[0][mine, 0].mean() - 0.0005)

    def test_words_the_kit_cannot_draw_are_refused(self):
        for setting, word, said in (('back', 'ONE/TWO/THREE', 'back'), ('back', 'ELEVENLETTERS', 'back'), ('back', 'A1', 'back'), ('breast', 'TOO LONG WORD', 'breast'), ('breast', 'NINELETTR', 'breast')):
            one = copy.deepcopy(design.load('security'))
            one['garments']['shirt'][setting] = word
            self.assertTrue(any(said in reason for reason in tailor.unbuilt_settings(one)), word)
        one = copy.deepcopy(design.load('security'))
        one['garments']['shirt'].update(breast='GUARD', badge=True)
        self.assertTrue(any('badge' in reason for reason in tailor.unbuilt_settings(one)))
        one = copy.deepcopy(design.load('gang-zombies'))
        one['garments']['shirt']['back'] = 'THRILL'
        self.assertTrue(any('cut-off' in reason for reason in tailor.unbuilt_settings(one)))

    def test_stencilled_letters_stand_on_their_line_and_every_capital_has_its_strokes(self):
        self.assertEqual(set(motif.LETTERS), set('ABCDEFGHIJKLMNOPQRSTUVWXYZ'))
        u, v = np.meshgrid(np.linspace(-0.2, 0.2, 801), np.linspace(-0.05, 0.05, 201), indexing='ij')
        neat, hand = motif.lettered('HHHH', u, v, 0.03, neat=True), motif.lettered('HHHH', u, v, 0.03)
        self.assertTrue(neat.any() and (neat != hand).any())
        np.testing.assert_array_equal(neat, neat[::-1])  # four upright letters about the word's middle
        self.assertFalse((hand == hand[::-1]).all())
        self.assertAlmostEqual(float(v[neat].max()), 0.015, delta=0.004)
        self.assertAlmostEqual(float(v[neat].min()), -0.015, delta=0.004)


class SoiledTest(unittest.TestCase):
    def _shade(self, cut, wear):
        x, z = np.meshgrid(np.arange(-0.17, 0.1701, 0.004), np.arange(1.002, NECK - 0.002, 0.004), indexing='ij')
        points = np.stack([x.ravel(), np.full(x.size, 0.12), z.ravel()], axis=1)
        normals = np.tile([0.0, 1.0, 0.0], (len(points), 1))
        return tailor.paint('chest', points, np.full(len(points), SHELL), normals, {**MARKS, 'shirt': cut}, wear=wear)[0].astype(float)

    def test_a_soiled_shirt_is_darker_in_patches_as_its_wear_has_it(self):
        cut = _shirt('uniform shirt', stripe=None, patch=None, pocket=None)
        clean, soiled = self._shade(cut, 1.0), self._shade({**cut, 'soiled': True}, 1.0)
        self.assertTrue((soiled <= clean).all())
        self.assertLess(soiled.mean(), clean.mean() - 4)
        self.assertGreater((soiled == clean).mean(), 0.2)  # in patches: some of it is as it was
        np.testing.assert_array_equal(self._shade(cut, 0.0), self._shade({**cut, 'soiled': True}, 0.0))  # unworn, it is clean
        self.assertLess(soiled.mean(), self._shade({**cut, 'soiled': True}, 0.5).mean())

    def test_soiled_trousers_are_wiped_on_the_thighs(self):
        cut = {'kind': 'uniform trousers', **design.DEFAULTS['trousers']['uniform trousers'], 'cargo': False}
        from tools.tailorkit.test_uniform import TrousersTest
        turn, z = np.meshgrid(np.linspace(-np.pi, np.pi, 180, endpoint=False), np.arange(0.56, 0.94, 0.004), indexing='ij')
        ring = np.stack([np.cos(turn.ravel()), np.sin(turn.ravel()), 0 * turn.ravel()], axis=1)
        points = np.array([TrousersTest.LEGS['l']['hip'][0], 0.0, 0.0]) + 0.07 * ring + np.outer(z.ravel(), [0.0, 0.0, 1.0])
        paint = lambda cut, wear: tailor.paint_trousers('legl', points, np.full(len(points), SHELL), ring, {**MARKS, 'trousers': cut}, TrousersTest.LEGS, wear=wear)[0].astype(float)
        clean, soiled = paint(cut, 1.0), paint({**cut, 'soiled': True}, 1.0)
        self.assertTrue((soiled <= clean).all())
        front = ring[:, 1] > 0.3
        self.assertLess(soiled[front].mean(), clean[front].mean() - 5)
        self.assertGreater((clean - soiled)[front].mean(), (clean - soiled)[ring[:, 1] < -0.3].mean())  # more on the front, where hands are wiped
        np.testing.assert_array_equal(paint(cut, 0.0), paint({**cut, 'soiled': True}, 0.0))
        self.assertIn('soiled', design.DEFAULTS['trousers']['street trousers'])
        for kind in ('work trousers', 'dress trousers'):  # the published kinds' settings are as they were
            self.assertNotIn('soiled', design.DEFAULTS['trousers'][kind])
        for kind in ('work shirt', 'dress shirt'):
            self.assertFalse({'soiled', 'back', 'breast'} & set(design.DEFAULTS['shirt'][kind]))


class SeatTest(unittest.TestCase):
    POINT, NORMAL = np.array([0.1, 0.0, 1.0]), np.array([0.0, 0.0, -1.0])
    RING = np.full(16, 0.10)

    def _seat(self, radius=0.14):
        """A seat round the right hip's axis, `radius` out, from 12 cm over the joint's plane to it."""
        turn, up = np.meshgrid(np.linspace(-np.pi, np.pi, 72, endpoint=False), np.linspace(0.0, 0.12, 25), indexing='ij')
        return self.POINT + radius * np.stack([np.cos(turn.ravel()), np.sin(turn.ravel()), 0 * turn.ravel()], axis=1) + np.outer(up.ravel(), [0.0, 0.0, 1.0])

    def test_the_seat_is_drawn_in_to_the_leg_in_one_slope(self):
        seat = self._seat()
        drawn = tailor.seat_gathered(seat, self.POINT, self.NORMAL, self.RING, 1.0)
        radius = np.hypot(*(drawn - self.POINT)[:, :2].T)
        up, way = seat[:, 2] - 1.0, (seat - self.POINT)[:, 0] / 0.14
        outer = way > 0.2  # the leg's outside, its front and its back
        np.testing.assert_allclose(drawn[:, 2], seat[:, 2])  # no point rises or falls
        np.testing.assert_allclose(radius[outer & (up < tailor.PLATEAU)], 0.10 + tailor.HIP_GATHER[1], atol=1e-6)  # at the join, just outside the envelope
        np.testing.assert_allclose(radius[up > tailor.HIP_GATHER[0] + tailor.PLATEAU], 0.14, atol=1e-9)  # over the gather, as it was
        self.assertTrue((radius <= 0.14 + 1e-9).all() and (radius >= 0.10 + tailor.HIP_GATHER[1] - 1e-9).all())
        for turn in np.unique(np.round(np.arctan2((seat - self.POINT)[:, 1], (seat - self.POINT)[:, 0]), 6)):  # down each line, ever nearer: a slope, no shelf
            line = np.isclose(np.arctan2((seat - self.POINT)[:, 1], (seat - self.POINT)[:, 0]), turn, atol=1e-5)
            order = np.argsort(up[line])
            self.assertTrue((np.diff(radius[line][order]) >= -1e-9).all())
            self.assertLess(np.abs(np.diff(radius[line][order])).max(), 0.006)  # 5 mm rows: no step of a centimetre
        np.testing.assert_allclose(radius[way < -tailor.HIP_GATHER[3]], 0.14, atol=1e-9)  # toward the crotch, as it was

    def test_the_other_legs_side_and_what_lies_inside_the_envelope_are_left(self):
        seat = self._seat() - np.array([0.2, 0.0, 0.0])  # round the left hip's axis: across the body's middle from the right one
        drawn = tailor.seat_gathered(seat, self.POINT, self.NORMAL, self.RING, 1.0)
        np.testing.assert_allclose(drawn[seat[:, 0] <= 0.0], seat[seat[:, 0] <= 0.0], atol=1e-12)
        self.assertLess(np.abs(drawn - seat).max(), 0.004)  # and just over the middle it only begins
        slim = self._seat(radius=0.105)
        np.testing.assert_allclose(tailor.seat_gathered(slim, self.POINT, self.NORMAL, self.RING, 1.0), slim, atol=1e-12)  # drawn in, never out

    def test_only_the_new_kinds_trousers_are_gathered_and_baggy_ones_are_not(self):
        import inspect
        self.assertFalse(inspect.signature(tailor.trousers_and_shoes).parameters['gathered'].default)
        self.assertFalse(inspect.signature(tailor.fitted).parameters['gathered'].default)
        self.assertEqual(tailor.TAUT[2], ('uniform trousers', 'street trousers'))
        self.assertTrue(np.isfinite(seams.around(self.RING, np.array([0.3]))).all())


if __name__ == '__main__':
    unittest.main()
