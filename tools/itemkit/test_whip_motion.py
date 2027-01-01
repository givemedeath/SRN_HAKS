"""The Whip's own motion: in no blow may the stretched thong stand up at the sky or go through the floor (user, 2026-12-31)."""
import json
import re
import unittest

import numpy as np

from tools.itemkit import whip_motion as W


class WhipMotion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = W.RIG.read_text(encoding='ascii')
        cls.hands = json.loads(W.HANDS.read_text(encoding='ascii'))

    def test_no_blow_stands_up_or_goes_through_the_floor(self):
        self.assertEqual(set(self.hands), set(W.BLOWS))
        for late in W.LATE:         # the game plays the weapon's clip a little behind the body's
            for name, v in W.follow(self.text, self.hands, late).items():
                with self.subTest(name, late=late):
                    self.assertLess(v['high'], 2.4)         # a raised fist is at 2.1 m
                    self.assertGreater(v['low'], -.06)
                    self.assertGreater(v['reach'], 1.6)

    def test_a_thong_that_stands_up_is_found(self):
        """The same hand with a thong held straight along the handle: what the old motion did at the top of the blow."""
        block = W.clip(self.text, '1hcloseh')
        still = W.write(block, np.array([0., 1.]), [[np.eye(3)] * 9] * 2, 1)
        found = W.follow(self.text.replace(block, still), {'1hcloseh': self.hands['1hcloseh']})['1hcloseh']
        self.assertGreater(found['high'], 3)

    def test_every_blow_starts_and_ends_coiled(self):
        coil = W.frames(W.clip(self.text, '1hreadyr'), 0)
        for name, hand in self.hands.items():
            block = W.clip(self.text, name)
            for time in (0, hand['length']):
                for a, b in zip(W.frames(block, time), coil): np.testing.assert_allclose(a, b, atol=2e-3, err_msg=f'{name} {time}')

    def test_keys_move_evenly(self):
        """No joint jumps between two keys, and the times only go up."""
        for name in W.BLOWS:
            for bone, (times, rows) in W.turns(W.clip(self.text, name)).items():
                self.assertTrue((np.diff(times) > 0).all(), (name, bone))
                turn = [W.cm.about(r[:3], r[3]) if r[3] else np.eye(3) for r in rows]
                step = max(W.cm.axis_angle(a.T @ b)[3] for a, b in zip(turn, turn[1:]))
                self.assertLess(step, np.pi * .8, (name, bone))

    def test_the_other_clips_are_untouched(self):
        self.assertEqual(len(re.findall(r'(?m)^newanim ', self.text)), 65)
        self.assertEqual(len(re.findall(r'(?m)^doneanim ', self.text)), 65)


if __name__ == '__main__':
    unittest.main()
