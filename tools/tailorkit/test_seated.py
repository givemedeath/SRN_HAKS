import unittest

import numpy as np

from tools.armorkit import robe
from tools.phenomorpher.phenomorpher.engine import anim_library
from tools.tailorkit import seated


class SeatedTest(unittest.TestCase):
    def setUp(self):
        root = np.eye(4)
        root[2, 3] = robe.WAIST_HEIGHT
        self.frames = {k: root.copy() for k in ('rootdummy', 'torso_g', 'pelvis_g', 'lbicep_g')}
        self.bones = ['torso_g', 'pelvis_g', 'lbicep_g']
        self.points = root[:3, 3] + np.array([[0., .15, -.17], [0., .15, -.21], [0., .15, -.03],
                                             [0., -.20, -.2], [0., .18, .3], [0., .15, -.15]])
        self.weights = np.array([[1., 0., 0.], [1., 0., 0.], [.43789, .56211, 0.],
                                 [0., 1., 0.], [1., 0., 0.], [0., 0., 1.]])
        self.detail = {'scale': 1., 'pieces': {'slider': {'firstVertex': 0, 'vertices': 1},
                                               'pull': {'firstVertex': 1, 'vertices': 1}}}

    def test_parent_motion_preserved_without_a_seat_key(self):
        names, skin, rest = seated.binding(self.points, self.bones, self.weights, self.frames, self.detail)
        self.assertEqual(names, self.bones + list(seated.HELPERS))
        np.testing.assert_array_equal(skin[0], skin[1])
        np.testing.assert_array_equal(skin[3:, :3], self.weights[3:])
        self.assertFalse(skin[3:, 3:].any())
        self.assertTrue((skin[2] > 0).sum() == 4)
        np.testing.assert_allclose(skin.sum(1), 1.)
        moved = {k: f.copy() for k, f in self.frames.items()}
        moved['torso_g'][0, 3] += .09
        moved['pelvis_g'][:3, :3] = [[0., -1., 0.], [1., 0., 0.], [0., 0., 1.]]
        moved.update({k: moved[parent] for k, parent in seated.PARENTS.items()})
        np.testing.assert_allclose(robe.deform(self.points, names, skin, rest, moved),
                                   robe.deform(self.points, self.bones, self.weights, self.frames, moved), atol=1e-12)

    def test_no_silent_truncation_or_second_binding(self):
        with self.assertRaisesRegex(ValueError, 'already'):
            seated.binding(self.points, self.bones + list(seated.HELPERS), self.weights, self.frames, self.detail)
        weights = self.weights.copy()
        weights[2] = [.45, .45, .1]
        with self.assertRaisesRegex(ValueError, 'limits'):
            seated.binding(self.points, self.bones, weights, self.frames, self.detail)

    def test_layer_only_keys_seated_clips_and_round_trips_model_root(self):
        body, owner = 'pfh0', 'srn_fa_coat'
        nodes = {body: {'parent': None}, 'rootdummy': {'parent': body},
                 'torso_g': {'parent': 'rootdummy'}, 'pelvis_g': {'parent': 'rootdummy'}}
        clip = {'length': 1.2, 'animroot': owner, 'nodes': {}, 'events': [(0.1, 'snd_footstep')]}
        plays = {'supermodel': 'srn_fa_h0_coat', 'body': ({body: {'nodes': nodes}}, {}),
                 'clips': {key: (owner, clip) for key in ('sit', 'sitdown', 'walk')}}
        name, text = seated.overlay(body, plays, self.frames)
        parsed = anim_library.ascii_model(text)
        self.assertEqual(parsed['parent'], plays['supermodel'])
        self.assertEqual(set(parsed['clips']), {'sit', 'sitdown'})
        down, held = (parsed['clips'][k] for k in ('sitdown', 'sit'))
        self.assertEqual(down['animroot'], name)
        self.assertEqual(down['events'], [[.1, 'snd_footstep']])
        self.assertEqual(clip['nodes'], {})
        self.assertEqual(clip['animroot'], owner)
        for helper, parent in seated.PARENTS.items():
            self.assertEqual(parsed['nodes'][helper]['parent'], parent)
            track = down['nodes'][helper]['controls'][8]
            self.assertTrue((np.diff(track['times']) > 0).all())
            self.assertEqual(track['times'][-1], down['length'])
            np.testing.assert_array_equal(track['values'][0], np.zeros(3))
            self.assertGreater(track['values'][-1, 2], 0.)
            for row in held['nodes'][helper]['controls'][8]['values']:
                np.testing.assert_array_equal(row, track['values'][-1])
