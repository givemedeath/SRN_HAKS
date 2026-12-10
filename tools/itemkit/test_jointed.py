import re
import unittest
from pathlib import Path

import numpy as np

from tools.phenomorpher.phenomorpher.engine.anim_library import load_model

from . import jointed as jt

REPO = Path(__file__).resolve().parents[2]

RECT = (0, 0, 100, 100)
STOCK = '''endmodelgeom whip
newanim 1hslashl whip
  length 1
  transtime 0.15
  animroot whip
  node dummy whip
    parent NULL
  endnode
  node dummy bone0
    parent whip
    orientationkey 2
      0 1 0 0 0.5
      1 1 0 0 0.5
  endnode
  node dummy bone1
    parent bone0
    orientationkey 2
      0 0 0 1 0.3
      1 0 0 1 0.3
  endnode
doneanim 1hslashl whip
newanim walk whip
  length 1
  transtime 0.15
  animroot whip
doneanim walk whip
donemodel whip
'''


def volume(P):
    return float(np.einsum('ij,ij->i', P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() / 6)


class JointedTests(unittest.TestCase):
    def test_code_built_pieces_face_outward(self):
        for P, _ in (jt.lathe([(0, 0), (0, .1), (1, .1), (1, 0)], 24, RECT), jt.torus(.04, .02, .003, RECT), jt.torus(.03, .03, .003, RECT)):
            self.assertGreater(volume(P), 0)

    def test_a_mesh_node_welds_shared_corners(self):
        P, U = jt.lathe([(0, 0), (0, .1), (1, .1), (1, 0)], 8, RECT)
        text = jt.mesh('m', 'root', P, U, jt.corner_normals(P, 30), 'tex')
        self.assertLess(int(re.search(r'verts (\d+)', text)[1]), 3 * len(P))
        self.assertEqual(int(re.search(r'faces (\d+)', text)[1]), len(P))

    def test_a_hooked_piece_is_shadowed_in_cells_that_leave_its_hollow_open(self):
        arm, _ = jt.lathe([(0, 0), (0, .01), (.3, .01), (.3, 0)], 8, RECT)
        arm = np.concatenate([arm * (1, .2, 1) + (0, .06 * i, 0) for i in range(5)])
        hook = np.concatenate([arm, arm[:, :, [0, 2, 1]] * (1, 1, -1) + (0, .28, 0)])
        cells = list(jt.shadow_cells(hook))
        self.assertGreater(len(cells), 4)
        self.assertGreater(sum(map(len, cells)), .9 * len(hook))
        self.assertFalse(any((q.min((0, 1))[1:] < (.14, -.14)).all() and (q.max((0, 1))[1:] > (.14, -.14)).all() for q in cells))

    def test_line_weights_sum_to_one_and_follow_the_bones(self):
        W = jt.weights(np.linspace(-1, 4, 50), [0, 1, 2])
        np.testing.assert_allclose(W.sum(1), 1)
        self.assertEqual((W[0].argmax(), W[-1].argmax()), (0, 2))

    def test_smoothed_weights_keep_four_bones_and_the_lines_two_ends(self):
        b = np.arange(0, 2.1, .25); y = np.linspace(-.05, 2.15, 60)
        W, hard = jt.smooth_weights(y, b), jt.weights(y, b)
        np.testing.assert_allclose(W.sum(1), 1)
        self.assertLessEqual((W > 0).sum(1).max(), 4)
        ends = (y < 0) | (y > 2)
        np.testing.assert_allclose(W[ends], hard[ends])

    def test_glow_ribbons_show_from_both_sides_and_fade_to_black_at_the_edges(self):
        P, U, N = jt.ribbons(np.array([0., .5, 1.]), .02)
        facing = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        self.assertTrue((np.einsum('ij,ij->i', facing, N[:, 0]) > 0).all())
        self.assertAlmostEqual(float(abs(facing.sum(0)).max()), 0)
        self.assertEqual((U.min(), U.max()), (0, jt.SIZE))
        image = jt.glow_image((255, 190, 25))
        self.assertEqual(int(image[[0, -1]].max()) + int(image[:, [0, -1]].max()), 0)
        self.assertGreater(int(image.max()), 200)

    def test_the_line_is_out_only_during_a_blow(self):
        text = jt.retract(STOCK, 'whip', [('bone0', .2), ('bone1', .5)], {'walk': 1., 'dance': 2.}, (.01, .02), [-.04, .1], lambda n: 'slash' in n)
        reach = {}
        for name, clip in re.findall(r'(?ms)^newanim (\S+)(.*?)^doneanim', text):
            for bone, keys in re.findall(r'node dummy (bone\d)\n.*?positionkey \d+\n(.*?)    orientationkey', clip, re.S):
                reach[name, bone] = [float(line.split()[2]) for line in keys.splitlines()]
        self.assertEqual({name for name, _ in reach}, {'1hslashl', 'walk', 'dance'})
        for (name, bone), y in reach.items():
            back, full = {'bone0': (-.04, .2), 'bone1': (.1, .3)}[bone]
            self.assertAlmostEqual(y[0], back)
            self.assertAlmostEqual(y[-1], back)
            self.assertAlmostEqual(max(y), full if 'slash' in name else back)
        self.assertTrue(text.rstrip().endswith('donemodel whip'))

    def test_a_bone_without_turns_does_not_take_the_next_bones(self):
        bare = STOCK.replace('    orientationkey 2\n      0 1 0 0 0.5\n      1 1 0 0 0.5\n', '')
        self.assertNotEqual(bare, STOCK)
        text = jt.retract(bare, 'whip', [('bone0', .2), ('bone1', .5)], {}, (0, 0), [0, 0], lambda n: 'slash' in n)
        clip = re.search(r'(?ms)^newanim 1hslashl.*?^doneanim', text)[0]
        peak = {b: max(float(l.split()[4]) for l in k.splitlines())
                for b, k in re.findall(r'(?ms)node dummy (bone\d)\n.*?orientationkey \d+\n(.*?)^  endnode', clip)}
        self.assertEqual(peak['bone0'], 0)
        self.assertAlmostEqual(peak['bone1'], .3, places=5)

    def test_a_blow_first_keyed_after_its_start_is_held_until_then(self):
        late = STOCK.replace('      0 1 0 0 0.5', '      0.4 1 0 0 0.5')
        self.assertNotEqual(late, STOCK)
        text = jt.retract(late, 'whip', [('bone0', .2), ('bone1', .5)], {}, (0, 0), [0, 0], lambda n: 'slash' in n)
        self.assertNotIn('nan', text)

    def test_the_packed_whip_carries_every_body_clip(self):
        models = sorted([*(REPO/'srn_body').glob('a_*.mdl'), *(REPO/'srn_body').glob('srn_*.mdl')])
        self.assertGreater(len(models), 20)     # the shared libraries and each race's
        whip = set(load_model(REPO/'srn_weapon/wwhip_m_031.mdl')['clips'])
        for path in models:
            with self.subTest(model=path.name):
                self.assertEqual(set(load_model(path)['clips']) - whip, set())


if __name__ == '__main__':
    unittest.main()
