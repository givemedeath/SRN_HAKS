import unittest

import numpy as np

from . import chain_motion as cm

IDENTITY = {'times': np.array([0.]), 'values': np.array([[0., 0., 0., 1.]])}


def body():
    still = lambda parent, place: {'parent': parent, 'controls': {8: {'times': np.array([0.]), 'values': np.array([place], float)}, 20: IDENTITY}}
    return {'rootdummy': still(None, (0, 0, 1.)), 'rhand': still('rootdummy', (.4, 0, 0))}


def clip(length, swing=0.):
    keys = {8: {'times': np.array([0., length / 2, length]), 'values': np.array([(.4, 0, 0), (.4, swing, 0), (.4, 0, 0)], float)}}
    return {'length': length, 'transition': .25, 'nodes': {'rhand': {'parent': 'rootdummy', 'controls': keys}}}


class ChainMotionTests(unittest.TestCase):
    def setUp(self):
        self.chain = cm.Chain([.1, .1, .3], [.05, .05, .2], (0, .2, 0))

    def test_a_held_chain_hangs_straight_down(self):
        _, directions, _ = cm.clip_directions(self.chain, body(), clip(1.), clip(1.), '1hreadyr')
        np.testing.assert_allclose(directions, np.broadcast_to((0, 0, -1.), directions.shape), atol=1e-3)

    def test_a_moving_hand_swings_it_and_a_loop_ends_where_it_began(self):
        _, directions, hands = cm.clip_directions(self.chain, body(), clip(1., .5), clip(1.), 'run')
        self.assertGreater(np.abs(directions[:, -1, 1]).max(), .2)
        np.testing.assert_allclose(directions[0], directions[-1], atol=1e-6)
        turns = cm.local_turns(None, directions, hands, self.chain.rest, True)
        np.testing.assert_allclose(turns[0], turns[-1], atol=1e-6)

    def test_written_turns_give_back_the_simulated_directions(self):
        _, directions, hands = cm.clip_directions(self.chain, body(), clip(1., .5), clip(1.), '1hslashl')
        for turns, hand, row in zip(cm.local_turns(None, directions, hands, self.chain.rest, False), hands, directions):
            frame = hand[:3, :3]
            for turn, direction in zip(turns, row):
                frame = frame @ turn
                np.testing.assert_allclose(frame @ self.chain.rest, direction, atol=1e-6)

    def test_links_keep_their_length_and_stay_above_the_floor(self):
        long = cm.Chain([.2] * 8, [.1] * 8, (0, 0, 0))
        cm.clip_directions(long, body(), clip(1., .6), clip(1.), '1hslashl')
        self.assertGreaterEqual(long.p[1:, 2].min(), cm.FLOOR - 1e-9)
        np.testing.assert_allclose(np.linalg.norm(np.diff(long.p, axis=0), axis=1), long.lengths, rtol=.1)

    def test_turns_survive_the_axis_angle_they_are_written_in(self):
        for angle in (0, .3, 2.9, np.pi):
            m = cm.about(cm.unit(np.array([1., 2., -1.])), angle)
            written = cm.axis_angle(m)
            np.testing.assert_allclose(cm.about(written[:3], written[3]) if written[3] else np.eye(3), m, atol=1e-6)

    def test_a_knockdown_hold_repeats(self):
        self.assertTrue(cm.loops('kdbckps') and cm.loops('kdfntps'))
        self.assertFalse(cm.loops('kdbck') or cm.loops('1hslashl'))

    def test_a_clip_a_hair_shorter_than_its_steps_ends_in_its_own_last_pose(self):
        reached = []
        self.chain.hang(np.eye(4))
        self.chain.step = lambda hand, *_: reached.append(hand[1, 3])
        track = {'length': 1 / 3 - 3e-7, 'hand': np.array([np.eye(4), np.eye(4)]), 'body': np.zeros((2, 0, 2, 3)), 'radius': np.array([])}
        track['hand'][1, 1, 3] = 1.
        cm.play(self.chain, track, track['length'])
        self.assertAlmostEqual(reached[-1], 1.)

    def test_a_ground_clip_starts_where_the_clip_before_it_left_the_chain(self):
        low = [{**clip(1.), 'nodes': {'rhand': {'parent': 'rootdummy', 'controls': {8: {'times': np.array([0.]), 'values': np.array([(0, 2., -.9)])}}}}} for _ in range(3)]
        clips = dict(zip(('kdbck', 'kdbckps', 'kdbckdmg'), low))
        self.assertEqual(cm.before('kdbckdmg', clips), ['kdbck', 'kdbckps'])
        self.assertEqual((cm.before('1hslashl', clips), cm.before('gutokdb', clips)), ([], []))
        hold = cm.clip_directions(self.chain, body(), low[1], clip(1.), 'kdbckps', clips)[1]
        hit = cm.clip_directions(self.chain, body(), low[2], clip(1.), 'kdbckdmg', clips)[1]
        np.testing.assert_allclose(hit[0], hold[-1], atol=.05)

    def test_the_floor_grips_a_chain_in_ground_clips_only(self):
        slid = []
        for grip in (0., cm.GRIP):
            chain = cm.Chain([.1] * 3, [.1] * 3, (0, 0, 0))
            hand = np.eye(4)
            hand[2, 3] = cm.FLOOR
            chain.p = np.array([(0, .1 * i, cm.FLOOR) for i in range(4)])
            chain.q = chain.p - (.002, 0, 0)
            chain.grip = grip
            for _ in range(40):
                chain.step(hand, np.zeros((0, 2, 3)), np.array([]))
            slid.append(chain.p[-1, 0])
        self.assertGreater(slid[0], 2 * slid[1])
        clips = {name: clip(1., .5) for name in ('kdbck', 'kdbckps', '1hslashl')}
        for name, grip in (('kdbckps', cm.GRIP), ('1hslashl', 0.), ('kdbck', 0.)):
            cm.clip_directions(self.chain, body(), clips[name], clip(1.), name, clips)
            self.assertEqual(self.chain.grip, grip)

    def test_clip_text_names_every_bone(self):
        text = cm.clips_text('w', [(self.chain, ['a', 'b', 'stick'])], body(), {'1hstab': clip(.5, .3)}, clip(1.))
        self.assertEqual(text.count('orientationkey 16'), 3)
        self.assertIn('node dummy stick\n    parent b', text)
        self.assertTrue(text.endswith('doneanim 1hstab w\n'))


if __name__ == '__main__':
    unittest.main()
