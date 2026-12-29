import unittest
from unittest import mock
from pathlib import Path

import numpy as np
import scipy.spatial

from tools.armorkit import export, robe
from tools.tailorkit import __main__ as cli, design, jacket


def tube(rings=8, around=12, radius=0.15, height=0.6):
    """An open tube standing on z = 0: (vertices, faces), wound out."""
    angle = np.linspace(0, 2 * np.pi, around, endpoint=False)
    vertices = np.array([[radius * np.cos(a), radius * np.sin(a), height * k / (rings - 1)] for k in range(rings) for a in angle])
    faces = []
    for k in range(rings - 1):
        for i in range(around):
            a, b, c, d = k * around + i, k * around + (i + 1) % around, (k + 1) * around + i, (k + 1) * around + (i + 1) % around
            faces += [(a, b, d), (a, d, c)]
    return vertices, np.array(faces)


class FitRoom(unittest.TestCase):
    def test_coats_are_drawn_in_on_every_body_but_the_two_approved_as_they_hang(self):
        frames = {'rootdummy': np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 1.4 * robe.WAIST_HEIGHT], [0.0, 0.0, 0.0, 1.0]])}
        for kind, room in jacket.ALL_ROUND.items():
            for body in ('pmh0', 'pfh0'):
                self.assertIsNone(jacket.fit_room(kind, body, frames), (kind, body))
            for body in ('pmh2', 'pfh2', 'pmd0', 'pfo2', 'pfe2'):
                np.testing.assert_allclose(jacket.fit_room(kind, body, frames), [1.4 * value for value in room], err_msg=f'{kind} {body}')
        np.testing.assert_allclose(jacket.fit_room('puffer jacket', 'pmg0', frames), [1.4 * value for value in jacket.ALL_ROUND['puffer jacket']])
        for body in ('pmg0', 'pfg2'):  # as approved: not by the body's size
            self.assertEqual(jacket.fit_room('blazer', body, frames), jacket.FITTED['g'])
            self.assertEqual(jacket.fit_room('street jacket', body, frames), jacket.FITTED['g'])
        self.assertIsNone(jacket.fit_room('street jacket', 'pfo2', frames))


class JacketTest(unittest.TestCase):
    def test_marks_share_one_raster_without_changing_their_interpolation(self):
        vertices = np.eye(3)
        faces = np.array([[0, 1, 2]])
        uvs = np.array([[0., 0.], [1., 0.], [0., 1.]])
        fields = {'edge': jacket.finite([0., np.inf, 0.25]), 'hidden': [False, True, True]}
        with mock.patch.object(jacket.texture, 'raster', wraps=jacket.texture.raster) as raster:
            covered, points, owner, samples = jacket.texels(vertices, faces, uvs, 8, fields)
            raster.assert_called_once()
        self.assertTrue(covered.any() and not covered.all())
        for name, field in fields.items():
            expected = jacket.texels(vertices, faces, uvs, 8, field)
            for got, want in zip((covered, points, owner, samples[name]), expected):
                self.assertEqual(got.tobytes(), want.tobytes())

    def test_optional_sheet_reviews_the_built_outfit_only_after_passing(self):
        command = ['jacket', 'out', '--body-pack', 'bodies', '--body', 'pmg0', '--number', '5010',
                   '--kind', 'blazer', '--model', 'office', '--open', '--over', 'office-parts',
                   '--over-number', '5010', '--donor', 'robe.mdl', '--xatlas', 'atlas', '--animations', 'stock']
        record = {'models': {}, 'triangles': 1000, 'gates': {'passed': True}}
        with (mock.patch.object(cli, 'layout_library'), mock.patch.object(jacket, 'write', return_value=record),
              mock.patch.object(robe, 'review', return_value={'inside': {}}) as review, mock.patch('builtins.print')):
            cli.main(command)
            review.assert_not_called()
            self.assertFalse(jacket.write.call_args.kwargs['detail'])
            self.assertFalse(jacket.write.call_args.kwargs['shoulders'])
            self.assertFalse(jacket.write.call_args.kwargs['seated'])
            cli.main(command + ['--sheet', '--detail', '--shoulders', '--seated'])
            self.assertTrue(jacket.write.call_args.kwargs['seated'])
            self.assertTrue(jacket.write.call_args.kwargs['detail'])
            self.assertTrue(jacket.write.call_args.kwargs['shoulders'])
            review.assert_called_once_with('out', 'bodies', ['stock'], body='pmg0', sheet=Path('out/review.png'),
                                           sheet_only=True, outfit=('office-parts', 5010))
            record['gates']['passed'] = False
            with self.assertRaises(SystemExit):
                cli.main(command + ['--sheet'])
            review.assert_called_once()

    def test_a_subdivided_triangle_is_four_sharing_their_middles(self):
        points, faces = jacket.subdivided(np.eye(3), np.array([[0, 1, 2]]))
        self.assertEqual((len(points), len(faces)), (6, 4))
        twice = jacket.subdivided(*tube())
        self.assertEqual(len(twice[1]), 4 * len(tube()[1]))

    def test_evening_holds_the_open_rims(self):
        vertices, faces = tube()
        noisy = vertices + np.random.default_rng(1).normal(0, 0.01, vertices.shape)
        evened = jacket.evened(noisy, faces, 5, 0.5)
        rims = (vertices[:, 2] == 0) | (vertices[:, 2] == vertices[:, 2].max())
        np.testing.assert_array_equal(evened[rims], noisy[rims])
        self.assertFalse(np.allclose(evened[~rims], noisy[~rims]))

    def test_a_sleeve_past_the_wrist_is_drawn_up_to_it(self):
        frame = lambda x, z: np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1]], float)
        frames = {'lforearm_g': frame(-0.2, 1.0), 'lhand_g': frame(-0.2, 0.7), 'rforearm_g': frame(0.2, 1.0), 'rhand_g': frame(0.2, 0.7)}
        vertices = np.array([[-0.2, 0.05, 0.95], [-0.2, 0.05, 0.6], [-0.2, 0.05, 0.53], [0.0, 0.0, 0.5]])
        arms = {'l': np.array([1.0, 1.0, 1.0, 0.0]), 'r': np.zeros(4)}
        out = jacket.cuffed(vertices, frames, arms, from_wrist=0.15, end=0.0)
        np.testing.assert_allclose(out[[0, 3]], vertices[[0, 3]])  # above the squeeze and off the sleeve: unmoved
        self.assertAlmostEqual(out[2, 2], 0.7)  # the cuff's end at the wrist
        self.assertTrue(out[2, 2] < out[1, 2] < 0.85)  # in order, within the squeeze
        np.testing.assert_allclose(out[:, :2], vertices[:, :2])  # drawn along the forearm only

    def test_a_sleeve_short_of_the_wrist_is_drawn_down_to_it_along_the_forearm(self):
        frame = lambda x, z: np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1]], float)
        frames = {'lforearm_g': frame(-0.2, 1.0), 'lhand_g': frame(-0.2, 0.7), 'rforearm_g': frame(0.2, 1.0), 'rhand_g': frame(0.2, 0.7)}
        vertices = np.array([[-0.2, 0.05, 1.1], [-0.2, 0.05, 0.95], [-0.2, 0.05, 0.76]])  # ends 6 cm up the forearm
        arms = {'l': np.ones(3), 'r': np.zeros(3)}
        out = jacket.cuffed(vertices, frames, arms, from_wrist=0.15, end=0.0)
        np.testing.assert_allclose(out[0], vertices[0])  # above the elbow: unmoved
        self.assertAlmostEqual(out[2, 2], 0.7)  # the cuff's end at the wrist
        self.assertAlmostEqual(out[1, 2], 0.9375)  # the forearm's sleeve drawn down evenly, by 0.3 / 0.24

    def test_weights_are_evened_over_neighbours_and_still_sum_to_one(self):
        faces = np.array([[0, 1, 2], [1, 3, 2]])
        out = jacket.blended(np.array([[1.0, 0.0], [1.0, 0.0], [0.0, 1.0], [0.0, 1.0]]), faces, 2)
        np.testing.assert_allclose(out.sum(axis=1), 1.0)
        self.assertTrue(((out > 0) & (out < 1)).all())

    def test_points_together_share_their_weights(self):
        vertices = np.array([[0.0, 0.0, 0.0], [0.0009, 0.0, 0.0], [0.5, 0.0, 0.0]])
        matrix = np.array([[0.85, 0.15], [0.23, 0.77], [1.0, 0.0]])
        out, count = jacket.together(vertices, matrix)
        self.assertEqual(count, 2)
        np.testing.assert_allclose(out[0], out[1])
        np.testing.assert_allclose(out[0], [0.54, 0.46])
        np.testing.assert_allclose(out[2], [1.0, 0.0])  # apart: its own

    def test_a_level_cut_leaves_its_line_as_edges_and_no_cracks(self):
        vertices, faces = tube(rings=3, height=0.4)
        data = np.column_stack([vertices, vertices[:, 2]])
        data, out = jacket.cut(data, faces, 3, np.ones(len(faces), bool), 0.1)
        on = np.isclose(data[:, 3], 0.1)
        self.assertEqual(on.sum(), 24)  # a ring of new points round the tube, on its sides and diagonals
        edges = np.sort(np.concatenate([out[:, [0, 1]], out[:, [1, 2]], out[:, [2, 0]]]), axis=1)
        pairs, counts = np.unique(edges, axis=0, return_counts=True)
        self.assertEqual((counts == 1).sum(), 24)  # only the tube's two rims are open: no point sits in an edge
        self.assertEqual((on[pairs].all(axis=1) & (counts == 2)).sum(), 24)  # the level runs along edges
        self.assertFalse(((data[out, 3] - 0.1).min(axis=1) < -1e-9).__and__((data[out, 3] - 0.1).max(axis=1) > 1e-9).any())

    def test_the_trunks_sides_are_drawn_in_below_the_armpits_and_front_and_back_left(self):
        frame = lambda x, z: np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1]], float)
        frames = {'torso_g': frame(0.0, 0.3), 'lbicep_g': frame(-0.2, 0.75), 'rbicep_g': frame(0.2, 0.75)}
        vertices, faces = tube(rings=13, around=24, radius=0.4, height=0.6)
        chest = tube(rings=13, around=48, radius=0.15, height=0.6)
        out = jacket.sides_in(vertices, faces, frames, {'chest': chest}, np.zeros(len(vertices)), room=(0.03, 0.08, 0.6))
        radius = np.hypot(out[:, 0], out[:, 1])
        angle = np.arctan2(vertices[:, 1], vertices[:, 0])
        side = (np.abs(np.cos(angle)) > 0.99) & (vertices[:, 2] < 0.55) & (vertices[:, 2] > 0.0)
        np.testing.assert_allclose(radius[side], 0.18, atol=0.02)  # out to the shirt and the room, no farther
        front = np.abs(np.cos(angle)) < 0.5
        np.testing.assert_allclose(out[front], vertices[front])  # front and back hang as they were

    def test_a_trolls_smooth_cut_is_closed_in_all_round_and_hangs_plumb_below_what_holds_it_out(self):
        frame = lambda x, z: np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1]], float)
        frames = {'torso_g': frame(0.0, 0.3), 'neck_g': frame(0.0, 0.8)}
        vertices, faces = tube(rings=25, around=24, radius=0.4, height=0.6)
        # under it a chest 0.15 m round that stands out to 0.25 m from 0.4 m up (the shoulder blades, all round), to
        # 0.2 m from 0.1 to 0.2 m up (the seat), and ends thin
        cv, cf = tube(rings=25, around=48, radius=0.15, height=0.6)
        cv[cv[:, 2] >= 0.4, :2] *= 0.25 / 0.15
        cv[(cv[:, 2] >= 0.1) & (cv[:, 2] <= 0.2), :2] *= 0.2 / 0.15
        on_arm = np.zeros(len(vertices))
        on_arm[np.arctan2(vertices[:, 1], vertices[:, 0]) > 3.0] = 1.0  # a strip of it is a sleeve's
        out = jacket.closed_in(vertices, faces, frames, {'chest': (cv, cf)}, on_arm, (0.03, 0.10))
        radius = np.hypot(out[:, 0], out[:, 1])
        trunk = (on_arm < 0.3) & (np.abs(np.arctan2(vertices[:, 1], vertices[:, 0])) < 2.5)
        upper = trunk & (vertices[:, 2] > 0.42) & (vertices[:, 2] < 0.55)
        np.testing.assert_allclose(radius[upper], 0.28, atol=0.015)  # front, back and sides alike: the chest and the room
        below = trunk & (vertices[:, 2] < 0.35)
        np.testing.assert_allclose(radius[below], 0.28, atol=0.015)  # plumb past the waist, the seat and the hem: laid into none
        np.testing.assert_allclose(out[on_arm > 0.5], vertices[on_arm > 0.5])  # the sleeve is left
        inside = jacket.closed_in(0.5 * vertices * [1, 1, 2], faces, frames, {'chest': (cv, cf)}, on_arm, (0.03, 0.10))
        np.testing.assert_allclose(inside, 0.5 * vertices * [1, 1, 2])  # nearer than that already, it is not set out

    def test_what_stands_out_at_the_foot_of_what_is_worn_does_not_hold_the_trunk_out_from_the_top(self):
        # the map of what is worn is round in its angle, not in its height: its lowest rows read into its top ones,
        # the trunk fell plumb from the seat's reach at the neck (PR 276's review, 2026-12-18)
        frame = lambda x, z: np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1]], float)
        frames = {'torso_g': frame(0.0, 0.3), 'neck_g': frame(0.0, 0.8)}
        vertices, faces = tube(rings=25, around=24, radius=0.4, height=0.6)
        cv, cf = tube(rings=61, around=48, radius=0.15, height=0.6)
        cv[cv[:, 2] <= 0.011, :2] *= 0.3 / 0.15  # its foot alone stands out to 0.3 m
        out = jacket.closed_in(vertices, faces, frames, {'chest': (cv, cf)}, np.zeros(len(vertices)), (0.03, 0.10))
        radius = np.hypot(out[:, 0], out[:, 1])
        above = (vertices[:, 2] > 0.1) & (vertices[:, 2] < 0.55)
        np.testing.assert_allclose(radius[above], 0.18, atol=0.015)  # the chest and the room, not the foot's 0.33

    def test_only_the_trolls_have_a_room_of_their_own(self):  # the other bodies are drawn in by their size (`fit_room`)
        self.assertEqual(sorted(jacket.KINDS['blazer']['fit']), ['g'])
        self.assertIsNone(jacket.KINDS['puffer jacket']['fit'])

    def test_a_point_weighted_to_an_arm_far_off_it_takes_the_trunks_weights(self):
        frame = lambda x, z: np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1]], float)
        frames = {'lbicep_g': frame(-0.2, 1.0), 'lforearm_g': frame(-0.2, 0.7), 'lhand_g': frame(-0.2, 0.45),
                  'rbicep_g': frame(0.2, 1.0), 'rforearm_g': frame(0.2, 0.7), 'rhand_g': frame(0.2, 0.45)}
        bones = ['torso_g', 'lbicep_g', 'lforearm_g', 'rbicep_g', 'rforearm_g']
        # a trunk point, a sleeve point, one on the forearm far off its line, one mostly trunk but partly forearm by the cuff
        # one in the sleeve past the elbow weighted to the trunk, and a sleeve end past the hand weighted to the trunk
        vertices = np.array([[0.0, 0.0, 0.8], [-0.22, 0.0, 0.8], [0.15, 0.0, 0.5], [0.0, 0.0, 0.55], [-0.2, 0.05, 0.6],
                             [-0.2, 0.0, 0.2]])
        matrix = np.array([[1, 0, 0, 0, 0], [0, 1, 0, 0, 0], [0, 0, 1, 0, 0], [0.7, 0, 0.3, 0, 0], [1, 0, 0, 0, 0],
                           [1, 0, 0, 0, 0]], float)
        out, count = jacket.unstrayed(vertices, frames, bones, matrix)
        self.assertEqual(count, 4)
        np.testing.assert_allclose(out, [[1, 0, 0, 0, 0], [0, 1, 0, 0, 0], [1, 0, 0, 0, 0], [1, 0, 0, 0, 0], [0, 1, 0, 0, 0],
                                         [0, 1, 0, 0, 0]])

    def test_the_trunk_stands_no_wider_than_its_hanging_sleeve(self):
        frame = lambda x, z: np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1]], float)
        frames = {'torso_g': frame(0, 1.0), 'lbicep_g': frame(-0.2, 1.4), 'lforearm_g': frame(-0.2, 1.1),
                  'rbicep_g': frame(0.2, 1.4), 'rforearm_g': frame(0.2, 1.1)}
        bones = ['torso_g', 'lbicep_g', 'lforearm_g', 'rbicep_g', 'rforearm_g']
        # a sleeve point each side, a trunk corner wider than the left sleeve, one inside it and one half on the arm
        vertices = np.array([[-0.3, 0, 1.2], [0.3, 0, 1.2], [-0.4, -0.2, 1.35], [-0.25, -0.2, 1.35], [-0.38, 0, 1.38]])
        matrix = np.array([[0, 1, 0, 0, 0], [0, 0, 0, 1, 0], [1, 0, 0, 0, 0], [1, 0, 0, 0, 0], [0.75, 0.25, 0, 0, 0]], float)
        out = jacket.shoulders_in(vertices, frames, bones, matrix, frames)
        np.testing.assert_allclose(out[2], [-0.3, -0.2, 1.35])  # drawn in across only
        np.testing.assert_allclose(out[[0, 1, 3]], vertices[[0, 1, 3]])
        self.assertAlmostEqual(out[4, 0], -0.38 + 0.08 * 0.5)  # half on the arm: half the way

    def test_the_trunk_is_set_out_past_an_apron_strap_and_left_alone_elsewhere(self):
        vertices, faces = tube(rings=8, around=24, radius=0.15, height=0.6)
        frames = {name: np.eye(4) for name in ('torso_g', 'lbicep_g', 'rbicep_g')}
        frames['lbicep_g'][:3, 3], frames['rbicep_g'][:3, 3] = (-0.15, 0.0, 0.5), (0.15, 0.0, 0.5)
        matrix = np.zeros((len(vertices), 3))
        matrix[:, 0] = 1.0
        strap = np.array([[0.0, 0.17, z] for z in np.linspace(0.1, 0.4, 60)])  # in front, 2 cm outside the jacket
        out, count = jacket.apron_clear(vertices, faces, frames, list(frames), matrix, frames, strap)
        self.assertGreater(count, 0)
        before = np.linalg.norm(vertices[:, :2], axis=1)
        after = np.linalg.norm(out[:, :2], axis=1)
        close = (np.abs(vertices[:, 0]) < 0.01) & (vertices[:, 1] > 0) & (vertices[:, 2] > 0.1) & (vertices[:, 2] < 0.4)
        self.assertTrue(close.any())
        self.assertTrue((after[close] > 0.17).all())
        np.testing.assert_allclose(after[vertices[:, 1] < -0.1], before[vertices[:, 1] < -0.1])

    def test_a_sleeve_far_past_its_wrist_is_drawn_up_along_the_arm_and_its_stray_end_closed_up(self):
        frame = lambda x: np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, 1.0], [0, 0, 0, 1]], float)
        frames = {'lbicep_g': frame(-0.2), 'lhand_g': frame(-0.6), 'rbicep_g': frame(0.2), 'rhand_g': frame(0.6)}
        along = np.concatenate([np.arange(0.0, 0.5, 0.02), [0.9, 0.92]])  # from the shoulder: 8 cm past the wrist, then strays
        vertices = np.column_stack([-0.2 - along, np.zeros(len(along)), np.full(len(along), 1.03)])
        out = jacket.sleeved(vertices, frames, {'l': np.ones(len(along)), 'r': np.zeros(len(along))})
        self.assertAlmostEqual(out[:, 0].min(), -0.6)  # its end at the wrist
        self.assertTrue((np.diff(out[:, 0]) <= 1e-9).all())  # in order
        np.testing.assert_allclose(out[:5], vertices[:5])  # its shoulder left as it is
        np.testing.assert_allclose(out[:, 1:], vertices[:, 1:])

    def test_a_sleeve_beside_its_wrist_and_short_of_it_is_set_round_the_hand(self):
        frame = lambda x, z: np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1]], float)
        frames = {side + name: frame(x, z) for side, x in (('l', -0.2), ('r', 0.2)) for name, z in (('forearm_g', 1.0), ('hand_g', 0.7))}
        ring = lambda x, z, wide, deep: np.array([[x + wide * np.cos(a), deep * np.sin(a), z] for a in np.linspace(0, 2 * np.pi, 24, endpoint=False)])
        # a sleeve 3 cm outboard, flattened, its inner side ending 8 cm short of the wrist
        sleeve = lambda x, out: np.concatenate([ring(x + out, z, 0.02, 0.05) for z in np.linspace(0.98, 0.7, 12)])
        points = np.concatenate([sleeve(-0.2, -0.03), sleeve(0.2, 0.03)])
        inner, side = np.abs(points[:, 0]) < 0.22, points[:, 0] < 0
        points[inner, 2] = 1.0 - (1.0 - points[inner, 2]) * 0.22 / 0.3
        arms = {'l': side.astype(float), 'r': (~side).astype(float)}
        hands = {s: np.concatenate([ring(x, z, 0.025, 0.025) for z in (0.71, 0.65)]) for s, x in (('l', -0.2), ('r', 0.2))}
        self.assertGreater(jacket.hand_gap(points, frames, arms, hands), 0.02)  # apart
        out = jacket.wristed(points, frames, arms, hands)
        self.assertLess(jacket.hand_gap(out, frames, arms, hands), 0.0)
        cuff = out[(out[:, 2] < 0.72) & side]
        np.testing.assert_allclose((cuff[:, :2].max(axis=0) + cuff[:, :2].min(axis=0)) / 2, [-0.2, 0.0], atol=0.004)  # round the wrist
        self.assertGreater(np.hypot(cuff[:, 0] + 0.2, cuff[:, 1]).min(), 0.03)  # and out of it
        np.testing.assert_allclose(out[points[:, 2] > 0.92], points[points[:, 2] > 0.92])  # its elbow as it was

    def test_an_arms_weight_turns_to_the_forearm_about_the_elbow_and_none_is_lost(self):
        frame = lambda x: np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, 1.0], [0, 0, 0, 1]], float)
        frames = {'lbicep_g': frame(-0.2), 'lforearm_g': frame(-0.5), 'lhand_g': frame(-0.8),
                  'rbicep_g': frame(0.2), 'rforearm_g': frame(0.5), 'rhand_g': frame(0.8)}
        bones = ['torso_g', 'lbicep_g', 'lforearm_g', 'rbicep_g', 'rforearm_g']
        vertices = np.array([[-0.25, 0, 1.0], [-0.5, 0, 1.0], [-0.75, 0, 1.0], [-0.21, 0, 1.0]])
        matrix = np.array([[0, 0, 1, 0, 0], [0, 1, 0, 0, 0], [0, 1, 0, 0, 0], [0.5, 0.5, 0, 0, 0]], float)
        out = jacket.elbowed(vertices, frames, bones, matrix)
        np.testing.assert_allclose(out, [[0, 1, 0, 0, 0], [0, 0.5, 0.5, 0, 0], [0, 0, 1, 0, 0], [0.5, 0.5, 0, 0, 0]], atol=1e-6)

    def test_the_collar_is_read_round_the_neck_and_not_on_a_shoulder_as_high(self):
        ring, _ = tube(rings=2, around=24, radius=0.08, height=0.1)
        shoulder = np.array([[0.3, 0.0, 0.1]])
        mark = jacket.collar_mark(np.concatenate([ring, shoulder]), np.r_[np.ones(len(ring), bool), False])
        np.testing.assert_allclose(mark[24:48], 0.0, atol=1e-9)
        np.testing.assert_allclose(mark[:24], 0.1)
        self.assertAlmostEqual(mark[-1], 0.22)

    def test_a_shape_carried_back_from_a_pose_skins_into_it_again(self):
        rng = np.random.default_rng(5)
        points = rng.normal(size=(40, 3)) * 0.2
        share = rng.uniform(size=(40, 1))
        matrix = np.hstack([share, 1.0 - share])
        turn = np.array([[0.8, -0.6, 0.0, 0.1], [0.6, 0.8, 0.0, -0.2], [0.0, 0.0, 1.0, 0.3], [0.0, 0.0, 0.0, 1.0]])
        frames = {'a': np.eye(4), 'b': np.array([[1.0, 0, 0, 0.2], [0, 1.0, 0, 0], [0, 0, 1.0, 1.0], [0, 0, 0, 1.0]])}
        posed = {'a': frames['a'], 'b': turn @ frames['b']}
        back = jacket.unposed(points, ['a', 'b'], matrix, frames, posed)
        np.testing.assert_allclose(robe.deform(back, ['a', 'b'], matrix, frames, posed), points, atol=1e-9)
        self.assertGreater(np.abs(back - points).max(), 0.05)  # and it was moved

    def test_an_open_jackets_zip_is_measured_from_its_front_edges_alone(self):
        # a front panel, its edge at x = 0, and its lining joined along that edge: the zip runs down the edge only, not
        # along the hem, the far side or the lining's join (a triangle with all three corners on the edge was teeth all over)
        vertices = np.array([[0, 0, 0], [0, 0, 1.0], [1.0, 0, 0], [1.0, 0, 1.0], [0.2, -0.01, 0], [0.2, -0.01, 1.0]])
        faces = np.array([[0, 2, 3], [0, 3, 1], [0, 1, 5], [0, 5, 4]])
        marks = {'lining': np.array([0, 0, 0, 0, 1, 1], bool), 'edge': np.array([0.0, 0.0, 1.0, 1.0, 0.0, 0.0])}
        line = jacket.zip_line(vertices, faces, marks)
        np.testing.assert_allclose(line[:, :2], 0.0, atol=1e-12)
        self.assertAlmostEqual(float(line[:, 2].min()), 0.0)
        self.assertAlmostEqual(float(line[:, 2].max()), 1.0)
        self.assertLessEqual(float(np.diff(np.sort(line[:, 2])).max()), 0.002 + 1e-9)

    def test_a_jacket_with_no_hand_found_below_its_sleeves_has_no_gap_to_pass(self):
        frame = lambda x, z: np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1]], float)
        frames = {'lforearm_g': frame(-0.3, 1.3), 'lhand_g': frame(-0.3, 1.0), 'rforearm_g': frame(0.3, 1.3), 'rhand_g': frame(0.3, 1.0)}
        sleeve = np.array([[-0.3 + 0.04 * np.cos(a), 0.04 * np.sin(a), 1.05] for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)])
        arms = {'l': np.ones(len(sleeve)), 'r': np.zeros(len(sleeve))}
        self.assertEqual(jacket.hand_gap(sleeve, frames, arms, {'l': np.zeros((0, 3)), 'r': np.zeros((0, 3))}), -np.inf)
        self.assertEqual(len(jacket.hand_failures(None)), 1)  # nothing measured is no pass
        self.assertEqual(len(jacket.hand_failures(0.012)), 1)
        self.assertEqual(jacket.hand_failures(-0.02), [])
        self.assertEqual(jacket.hand_failures(0.0), [])

    def test_an_open_jackets_zip_does_not_follow_its_hem_turned_in(self):
        # a front's wall down to the hem and its floor in from there, the front's edge down the side x = 0.1 and on in
        # along the floor's cut end: the floor is turned in, and the zip stops at the hem (it ran 2 to 6 cm on along the
        # underside at each front's corner, its edge read before the hem was turned in, 2026-12-16)
        xs = np.linspace(0.1, 0.2, 3)
        rows = [(0.2, 0.3), (0.2, 0.2), (0.2, 0.1), (0.2, 0.0), (0.14, 0.0), (0.06, 0.0)]  # (y, z) down the wall, then in along the floor
        vertices = np.array([(x, y, z) for y, z in rows for x in xs])
        faces = []
        for r in range(len(rows) - 1):
            for c in range(2):
                a, b, d, e = 3 * r + c, 3 * r + c + 1, 3 * r + c + 3, 3 * r + c + 4
                faces += [(a, d, b), (b, d, e)]
        faces = np.array(faces)
        normal = np.cross(vertices[faces[:, 1]] - vertices[faces[:, 0]], vertices[faces[:, 2]] - vertices[faces[:, 0]])
        if normal[-1, 2] > 0:
            faces = faces[:, ::-1]
        edge = (np.arange(len(vertices)) % 3 == 0).astype(float)
        stale = scipy.spatial.cKDTree(vertices[edge > 0]).query(vertices)[0]  # as read before the hem is turned in
        matrix = np.ones((len(vertices), 1))
        marks = {'edge': stale, 'lining': np.zeros(len(vertices), bool), 'open': True}
        out, out_faces, weights, out_marks = jacket.front_finished(vertices, faces, np.zeros(3), np.zeros(len(vertices)), matrix, edge, marks)
        self.assertEqual((len(weights), len(out_marks['edge']), len(out_marks['lining'])), (len(out),) * 3)
        line = jacket.zip_line(out, out_faces, out_marks)
        np.testing.assert_allclose(line[:, :2], np.tile([0.1, 0.2], (len(line), 1)), atol=1e-9)  # down the wall's edge alone
        self.assertAlmostEqual(float(line[:, 2].min()), 0.0)
        self.assertAlmostEqual(float(line[:, 2].max()), 0.3)

    def test_strays_past_a_sleeve_that_ends_short_of_its_wrist_are_closed_up_and_the_sleeve_left(self):
        frame = lambda x: np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, 1.0], [0, 0, 0, 1]], float)
        frames = {'lbicep_g': frame(-0.2), 'lhand_g': frame(-0.6), 'rbicep_g': frame(0.2), 'rhand_g': frame(0.6)}
        along = np.concatenate([np.arange(0.0, 0.38, 0.02), [0.7, 0.72]])  # from the shoulder: 4 cm short of the wrist, then strays
        vertices = np.column_stack([-0.2 - along, np.zeros(len(along)), np.full(len(along), 1.03)])
        out = jacket.sleeved(vertices, frames, {'l': np.ones(len(along)), 'r': np.zeros(len(along))})
        np.testing.assert_allclose(out[:-2], vertices[:-2])  # the sleeve itself is not drawn up to its strays
        self.assertLess(np.abs(out[-2:, 0] - vertices[-3, 0]).max(), 0.03)  # which lie at its end

    def test_rims_that_meet_at_a_point_are_each_a_whole_loop(self):
        # two squares that touch at one corner, point 2: a rim round each, the corner in both
        faces = np.array([[0, 1, 2], [0, 2, 3], [2, 4, 5], [2, 5, 6]])
        found = jacket.loops(faces)
        self.assertEqual(sorted(len(loop) for loop in found), [4, 4])
        self.assertEqual(sorted(sorted(loop) for loop in found), [[0, 1, 2, 3], [2, 4, 5, 6]])
        held = {tuple(edge) for edge in jacket.rims(faces).tolist()}
        for loop in found:
            self.assertTrue(all((a, b) in held for a, b in zip(loop, loop[1:] + loop[:1])))
        # and a rim alone comes out as before, from its first edge's first point
        alone = jacket.loops(faces[:2])
        self.assertEqual(len(alone), 1)
        self.assertEqual(alone[0][0], int(jacket.rims(faces[:2])[0][0]))

    def test_no_arm_moves_the_chest(self):
        frame = lambda x: np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, 1.0], [0, 0, 0, 1]], float)
        frames = {'torso_g': frame(0), 'lbicep_g': frame(-0.2), 'rbicep_g': frame(0.2)}
        out = jacket.chested(np.array([[-0.05, 0, 1.0], [-0.2, 0, 1.0]]), frames, ['torso_g', 'lbicep_g', 'rbicep_g'], np.array([[0.6, 0.4, 0]] * 2))
        np.testing.assert_allclose(out, [[1, 0, 0], [0.6, 0.4, 0]])

    def test_a_jackets_texture_reads_every_baffle_of_a_tall_body(self):
        marks = {'body': np.array([8.5, 9.5, 10.5]), 'cuff': np.array([0.1, np.inf, np.inf])}
        np.testing.assert_allclose(jacket.finite(marks['body']), marks['body'])  # held at 9 m, all above were one stitch line
        np.testing.assert_allclose(jacket.finite(marks['cuff']), [0.1, jacket.FAR, jacket.FAR])

    def test_an_open_jacket_is_set_out_of_the_shirt_in_it(self):
        shirt = tube(rings=13, around=48, radius=0.15, height=0.6)
        vertices, faces = tube(rings=13, around=24, radius=0.145, height=0.6)
        frames = {name: np.eye(4) for name in ('torso_g', 'lbicep_g', 'rbicep_g')}
        frames['lbicep_g'][:3, 3], frames['rbicep_g'][:3, 3] = (-0.15, 0.0, 0.5), (0.15, 0.0, 0.5)
        matrix = np.zeros((len(vertices), 3))
        matrix[:, 0] = 1.0
        out = jacket.shirt_clear(vertices, faces, frames, list(frames), matrix, frames, {'chest': shirt})
        low = vertices[:, 2] < 0.5  # below its collar
        self.assertTrue((np.hypot(out[low, 0], out[low, 1]) > 0.15).all())

    def test_a_jacket_is_never_set_in_off_a_shirts_end_turned_in_at_the_waist(self):
        # a tucked shirt: its side, and under it an end rising in toward the middle, which faces down and in
        side, side_faces = tube(rings=6, around=24, radius=0.15, height=0.5)
        side = side + np.array([0.0, 0.0, 0.3])
        around = 48
        angle = np.linspace(0, 2 * np.pi, around, endpoint=False)
        rings = [np.column_stack([r * np.cos(angle), r * np.sin(angle), np.full(around, 0.3 + (0.15 - r) * 0.7)]) for r in (0.15, 0.13, 0.11, 0.09)]
        end = np.concatenate(rings)
        end_faces = []
        for k in range(len(rings) - 1):
            for i in range(around):
                a, b, c, d = k * around + i, k * around + (i + 1) % around, (k + 1) * around + i, (k + 1) * around + (i + 1) % around
                end_faces += [(a, d, b), (a, c, d)]  # wound to face down and in
        shirt = (np.concatenate([side, end]), np.concatenate([side_faces, np.array(end_faces) + len(side)]))
        vertices, faces = tube(rings=13, around=24, radius=0.18, height=0.6)
        vertices = vertices + np.array([0.0, 0.0, 0.2])
        frames = {name: np.eye(4) for name in ('torso_g', 'lbicep_g', 'rbicep_g')}
        frames['torso_g'][:3, 3] = (0.0, 0.0, 0.3)
        frames['lbicep_g'][:3, 3], frames['rbicep_g'][:3, 3] = (-0.15, 0.0, 0.75), (0.15, 0.0, 0.75)
        matrix = np.zeros((len(vertices), 3))
        matrix[:, 0] = 1.0
        out = vertices
        for _ in range(4):
            out = jacket.shirt_clear(out, faces, frames, list(frames), matrix, frames, {'chest': shirt})
        self.assertGreater((np.hypot(out[:, 0], out[:, 1]) - 0.18).min(), -1e-6)  # the jacket stood 3 cm off it: nowhere drawn in

    def test_points_are_laid_on_the_nearest_surface(self):
        square = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float)
        faces = np.array([[0, 1, 2], [0, 2, 3]])
        points = np.array([[0.3, 0.6, 0.2], [0.8, 0.1, -0.1], [1.5, 0.5, 0.3]])
        np.testing.assert_allclose(jacket.on_surface(points, square, faces), [[0.3, 0.6, 0], [0.8, 0.1, 0], [1, 0.5, 0]], atol=1e-12)

    def test_a_dip_in_the_hem_is_levelled_straight_round(self):
        vertices, faces = jacket.subdivided(*tube(rings=12, around=48, radius=0.15, height=0.6))
        front = (vertices[:, 1] > 0.148) & (vertices[:, 2] < 0.06)
        vertices[front, 2] -= 0.05  # a narrow point at the front
        level = jacket.levelled(vertices, faces, np.array([0.0, 0.0, 0.3]), np.zeros(len(vertices)))
        self.assertGreater(level[front, 2].min(), vertices[front, 2].min() + 0.04)
        self.assertAlmostEqual(level[:, 2].min(), 0.0, places=6)  # straight at the hem's own height
        np.testing.assert_allclose(level[vertices[:, 2] > 0.3], vertices[vertices[:, 2] > 0.3])  # above the ease untouched

    def test_an_arm_turns_out_about_its_shoulder_by_its_weights(self):
        joints = {'lbicep_g': np.array([-0.2, 0, 1.4]), 'rbicep_g': np.array([0.2, 0, 1.4])}
        points = np.array([[-0.2, 0, 1.0], [0.2, 0, 1.0], [0, 0, 1.0]])
        weights = [{'lforearm_g': 1.0}, {'rbicep_g': 0.5, 'torso_g': 0.5}, {'torso_g': 1.0}]
        posed = jacket.a_posed(points, weights, joints, 90)
        np.testing.assert_allclose(posed[0], [-0.6, 0, 1.4], atol=1e-9)  # the left hand out to the left (-x), level
        np.testing.assert_allclose(posed[1], [0.4, 0, 1.2], atol=1e-9)  # half on the arm: halfway between
        np.testing.assert_allclose(posed[2], points[2])

    def test_baffles_rise_between_stitch_lines(self):
        self.assertAlmostEqual(float(jacket._rows(np.array([2.0]))[0]), 0.0)
        self.assertAlmostEqual(float(jacket._rows(np.array([2.5]))[0]), 1.0)

    def test_the_puff_stands_out_and_is_held_at_the_collar_and_hem(self):
        vertices, faces = jacket.subdivided(*tube())
        z = vertices[:, 2]
        marks = {'arm': np.zeros(len(z)), 'body': (z - z.min()) / jacket.BAFFLE[0], 'sleeve': np.zeros(len(z)),
                 'collar': z.max() - z, 'hem': z - z.min(), 'cuff': np.full(len(z), np.inf)}
        out = jacket.puffed(vertices, faces, marks)
        rise = np.hypot(out[:, 0], out[:, 1]) - np.hypot(vertices[:, 0], vertices[:, 1])
        self.assertTrue((rise > 0).all())
        middle = (z > 0.2) & (z < 0.4)
        self.assertLess(rise[z == z.max()].max(), 0.5 * rise[middle].max())
        self.assertLess(rise[z == 0].max(), 0.5 * rise[middle].max())
        self.assertLessEqual(rise.max(), sum(jacket.PUFF) + 1e-9)

    def test_a_front_cut_open_leaves_straight_edges_and_a_lining_joined_to_them(self):
        vertices, faces = jacket.subdivided(*jacket.subdivided(*tube(rings=10, around=24, radius=0.15, height=0.7)))
        torso = np.array([0.0, 0.0, 0.35])
        on_arm = np.zeros(len(vertices))
        opened, cut, kept, flag = jacket.opened_front(vertices, faces, torso, on_arm)
        self.assertLess(len(cut), len(faces))
        edge = jacket._front_rim(cut, flag)
        self.assertGreater(len(edge), 0)
        self.assertFalse(np.isin(edge, np.unique(jacket.rims(cut))[np.abs(opened[np.unique(jacket.rims(cut)), 2] - 0.35) > 0.34]).all())
        share = (opened[:, 2].max() - opened[edge, 2]) / np.ptp(opened[:, 2])
        np.testing.assert_allclose(np.abs(opened[edge, 0]), jacket.OPEN[0] + (jacket.OPEN[1] - jacket.OPEN[0]) * share, atol=1e-9)
        lined, lined_faces, lining, source = jacket.lined_front(opened, cut, torso, np.zeros(len(opened)), flag)
        self.assertEqual(len(lined), len(source))
        self.assertTrue(lining[len(opened):].all() and not lining[:len(opened)].any())
        fronts = jacket.rims(cut)
        fronts = fronts[np.isin(fronts, edge).all(axis=1)]
        still = {tuple(sorted(e)) for e in jacket.rims(lined_faces).tolist()}
        self.assertFalse(any(tuple(sorted(e)) in still for e in fronts.tolist()))  # each front's edge is joined to its lining
        away = scipy.spatial.cKDTree(opened[edge]).query(opened)[0]
        line = jacket.zip_line(lined, lined_faces, {'lining': lining, 'edge': away[source]})
        share = (opened[:, 2].max() - line[:, 2]) / np.ptp(opened[:, 2])
        np.testing.assert_allclose(np.abs(line[:, 0]), jacket.OPEN[0] + (jacket.OPEN[1] - jacket.OPEN[0]) * share, atol=1e-9)  # down the edges alone
        self.assertLess(scipy.spatial.cKDTree(line).query(opened[edge])[0].max(), 1e-9)

    def test_an_open_jackets_hem_is_turned_in_no_deeper_than_its_edge(self):
        xs = np.linspace(0.1, 0.2, 3)
        rows = [(0.2, 0.2), (0.2, 0.1), (0.2, 0.0), (0.14, 0.0), (0.06, 0.0)]  # (y, z) down the wall, then in along the floor
        vertices = np.array([(x, y, z) for y, z in rows for x in xs])
        faces = []
        for r in range(len(rows) - 1):
            for c in range(2):
                a, b, d, e = 3 * r + c, 3 * r + c + 1, 3 * r + c + 3, 3 * r + c + 4
                faces += [(a, d, b), (b, d, e)]
        faces = np.array(faces)
        normal = np.cross(vertices[faces[:, 1]] - vertices[faces[:, 0]], vertices[faces[:, 2]] - vertices[faces[:, 0]])
        if normal[-1, 2] > 0:
            faces = faces[:, ::-1]
        matrix = np.zeros((len(vertices), 2))
        matrix[:, 0] = 1.0
        matrix[9:] = (0.0, 1.0)
        turned, kept, weights, edge = jacket.hem_turned(vertices, faces, np.zeros(3), np.zeros(len(vertices)), matrix, np.zeros(len(vertices)))
        np.testing.assert_allclose(turned[:9], vertices[:9])
        self.assertGreater(turned[9:12, 1].min(), 0.2 - jacket.HEM_TURNED[0] - jacket.HEM_TURNED[1])
        self.assertLess(len(kept), len(faces))
        self.assertGreaterEqual(len(kept), 8)
        np.testing.assert_allclose(weights[9:12], matrix[:3])
        self.assertFalse(edge.any())

    def test_a_jacket_parted_at_its_armholes_follows_its_trunk_or_an_arm_alone_and_stays_closed(self):
        def along_x(mesh, start):  # a `tube` laid along x from `start`
            vertices, faces = mesh
            return np.column_stack([vertices[:, 2] + start, vertices[:, 0], vertices[:, 1]]), faces
        step = jacket.BAFFLE[1] / jacket.ROWS  # rings on the rows' levels, a seam on one at each side
        seam = 3 * step
        vertices, faces = along_x(tube(rings=25, around=12, radius=0.05, height=24 * step), -12 * step)
        chest = along_x(tube(rings=5, around=12, radius=0.03, height=2 * seam), -seam)
        bones = ['torso_g', 'lbicep_g', 'lforearm_g', 'rbicep_g', 'rforearm_g']
        frames = {name: np.eye(4) for name in bones}
        for name, x in (('lbicep_g', seam), ('lforearm_g', 0.3), ('rbicep_g', -seam), ('rforearm_g', -0.3)):
            frames[name][0, 3] = x
        x = vertices[:, 0]
        matrix = np.zeros((len(vertices), len(bones)))
        matrix[:, 0] = np.where(np.abs(x) < seam - 1e-9, 1.0, np.where(np.abs(x) < seam + 1e-9, 0.5, 0.0))
        matrix[:, 1] = np.where(x > seam - 1e-9, 1.0 - matrix[:, 0], 0.0)
        matrix[:, 3] = np.where(x < -seam + 1e-9, 1.0 - matrix[:, 0], 0.0)
        marks = {'arm': (np.abs(x) > seam + 1e-9).astype(float), 'seam': np.abs(np.abs(x) - seam) < 1e-9, 'torso': np.zeros(3)}
        parted, parted_faces, parted_bones, weights, parted_marks = jacket.apart(vertices, faces, frames, bones, matrix, marks, {'chest': chest}, frames, lined=(0.0, 0.003))
        edges = np.sort(np.concatenate([parted_faces[:, [0, 1]], parted_faces[:, [1, 2]], parted_faces[:, [2, 0]]]), axis=1)
        self.assertLessEqual(np.unique(edges, axis=0, return_counts=True)[1].max(), 2)
        self.assertEqual(len(jacket.loops(parted_faces)), 2)  # its two ends alone: the armholes and the sleeves' tops closed
        self.assertEqual(parted_bones, bones + ['srn_lshoulder', 'srn_rshoulder'])
        rows = weights[parted_faces]
        trunk, arm = rows[:, :, [0, 5, 6]].sum(axis=(1, 2)), rows[:, :, 1:5].sum(axis=(1, 2))
        self.assertTrue(((trunk < 1e-9) | (arm < 1e-9)).all())  # no face follows both the trunk and an arm
        self.assertTrue((rows[:, :, 0].sum(axis=1)[arm > 1e-9] < 1e-9).all())  # nor any sleeve the torso
        on_arms = weights[:, 1:5].sum(axis=1) > 1e-9
        np.testing.assert_allclose(weights[on_arms][:, 1:5].sum(axis=1), 1.0)  # a sleeve's points on its arm alone, its tube's too
        at_seam = (np.abs(np.abs(parted[:, 0]) - seam) < 1e-9) & (weights[:, 1:5].sum(axis=1) < 1e-9) & ~parted_marks['hidden']
        self.assertEqual(at_seam.sum(), 2 * 12)
        np.testing.assert_allclose(weights[at_seam][:, 0], 1.0)  # the armhole on the torso alone
        self.assertFalse(weights[:, 5:].any())  # nothing on the shoulders' helpers
        np.testing.assert_allclose(weights[np.abs(parted[:, 0]) < step - 1e-9, 0][:24], 1.0)  # the middle on the torso
        self.assertTrue(parted_marks['hidden'].any())
        self.assertEqual(len(parted_marks['hidden']), len(parted))
        # each sleeve kept from the ring past its seam and a whole tube from there on into the shoulder, as wide
        on_left = weights[:, 1] > 0.5
        self.assertLess(parted[(weights[:, 1] > 0.5) & parted_marks['hidden'], 0].min(), seam - jacket.TUBE[1] + 1e-6)
        tube_points = on_left & parted_marks['hidden'] & (parted[:, 0] > seam + 1e-6)
        np.testing.assert_allclose(np.hypot(parted[tube_points, 1], parted[tube_points, 2]), 0.05, atol=0.003)  # on its faceted surface
        # each sleeve ends in a ball centred on its shoulder joint: past the joint its points lie on it, so they stay
        # where they are however the arm turns
        radius = parted_marks['ball']['l']
        self.assertAlmostEqual(radius, 0.05, delta=0.002)  # as wide as the sleeve
        past = on_left & parted_marks['hidden'] & (parted[:, 0] < seam - 1e-6)
        self.assertGreater(past.sum(), 12)
        np.testing.assert_allclose(np.linalg.norm(parted[past] - [seam, 0.0, 0.0], axis=1), radius, atol=1e-4)
        self.assertEqual(parted_marks['ball'].keys(), {'l', 'r'})
        lined, lined_faces, _, _, lined_marks = jacket.apart(vertices, faces, frames, bones, matrix, marks, {'chest': chest}, frames, lined=(1.5 * step, 0.003))
        self.assertEqual(len(lined_faces) - len(parted_faces), 2 * 2 * 12)  # a ring of faces on the trunk's side of each seam, inside
        self.assertEqual(len(lined) - len(parted), 2 * 2 * 12)
        inside = lined[len(parted):]
        self.assertTrue((np.hypot(inside[:, 1], inside[:, 2]) < 0.05 - 0.002).all())

    def test_shoulders_unfold_a_reversed_sector_even_across_the_first_ring_vertex(self):
        axis = np.array([0., 0., 1.])
        phase = np.arange(16) * np.pi / 8
        ring = np.column_stack((np.cos(phase), np.sin(phase), np.zeros(16)))
        np.testing.assert_array_equal(jacket.cap_directions(ring, axis), ring)
        folded = ring.copy()
        folded[[0, -1]] = folded[[-1, 0]]
        fixed = jacket.cap_directions(folded, axis)
        np.testing.assert_allclose(np.linalg.norm(fixed, axis=1), 1.)
        np.testing.assert_allclose(fixed @ axis, 0.)
        np.testing.assert_allclose(fixed[1:-1], ring[1:-1], atol=1e-12)
        self.assertTrue((np.cross(fixed, np.roll(fixed, -1, axis=0)) @ axis > 0).all())
        np.testing.assert_allclose(jacket.cap_directions(folded[::-1], axis), fixed[::-1], atol=1e-12)
        np.testing.assert_allclose(jacket.cap_directions(np.roll(folded, 4, axis=0), axis),
                                   np.roll(fixed, 4, axis=0), atol=1e-12)

    def test_fitted_shoulders_back_each_face_once_and_leave_the_sleeve_and_opening_alone(self):
        # The last row closes the armhole. The first triangle has an original
        # lining, a rim strip and even a strip on the back of that lining.
        shell = np.array([[x, y, z] for z in (0., 0.02, 0.04)
                          for x, y in ((-0.02, 0.), (0., 0.012), (0.02, 0.))])
        faces = np.array([[i, i + 3, i + 4] for i in (0, 1, 3, 4)] +
                         [[i, i + 4, i + 1] for i in (0, 1, 3, 4)])
        copies = shell[faces[0]] + [0., 0.008, 0.]
        points = np.vstack([shell, copies, copies, copies, copies, shell[:3]])
        triangles = np.vstack([faces, [11, 10, 9], [14, 13, 12], [15, 16, 17], [18, 19, 20], [21, 22, 23]])
        ids = np.arange(len(points))
        parent = np.r_[ids[:9], faces[0], faces[0], [9, 10, 11], [0, 1, -1], ids[21:]]
        marks = dict(backing=parent, edge=np.where(ids == 1, 0., np.inf), torso=np.zeros(3),
                     hidden=np.isin(ids, [6, 7, 8, 12, 13, 14, 15, 16, 17]),
                     lining=np.isin(ids, [9, 10, 11, 15, 16, 17, 18, 19, 20]))
        marks['edge'][0] = 0.03  # the shell is held here but its lining must still move inside
        frames = {s + bone: np.eye(4) for s in 'lr' for bone in ('bicep_g', 'forearm_g')}
        for side in 'lr':
            frames[side + 'forearm_g'][2, 3] = -0.32
        weights = np.eye(2)[(ids >= 21).astype(int)]
        out, tris, skin, tags, report = jacket.fitted_shoulders(points, triangles, weights, ['torso_g', 'lbicep_g'], frames, marks)
        self.assertEqual(report['removedFaces'], 3)
        self.assertLessEqual(report['maxShift'], 0.01200001)
        self.assertNotIn('backing', tags)
        self.assertEqual(len(out), 15)
        np.testing.assert_array_equal(np.unique(tris), np.arange(len(out)))
        np.testing.assert_array_equal(out[-3:], points[-3:])
        np.testing.assert_array_equal(out[:2], points[:2])
        np.testing.assert_array_equal(skin, weights[np.r_[ids[:12], ids[21:]]])
        self.assertLess(out[4, 1], points[4, 1])
        normals = export.vertex_normals(out, tris[:len(faces)])
        np.testing.assert_allclose(out[tags['lining']], (out - jacket.shell.GAP * normals)[faces[0]])

    def test_pieces_held_by_one_point_are_apart_when_joined_by_edges_alone(self):
        faces = [[0, 1, 2], [1, 3, 2], [2, 4, 5]]  # two sharing an edge, a third on one point of theirs
        self.assertEqual(len(set(jacket._pieces(faces, 6))), 1)
        edged = jacket._pieces(faces, 6, edged=True)
        self.assertEqual(edged[0], edged[1])
        self.assertNotEqual(edged[0], edged[2])

    def test_a_sleeves_top_bends_on_with_a_rim_inside_the_elbows_bend(self):
        def along_x(mesh, start):  # a `tube` laid along x from `start`
            vertices, faces = mesh
            return np.column_stack([vertices[:, 2] + start, vertices[:, 0], vertices[:, 1]]), faces
        step = jacket.BAFFLE[1] / jacket.ROWS
        seam, upper, lower = 3 * step, 0.03, 0.2  # the elbow 3 cm from the shoulder: the kept rim, a ring on, is past it
        vertices, faces = along_x(tube(rings=25, around=12, radius=0.05, height=24 * step), -12 * step)
        chest = along_x(tube(rings=5, around=12, radius=0.03, height=2 * seam), -seam)
        bones = ['torso_g', 'lbicep_g', 'lforearm_g', 'rbicep_g', 'rforearm_g']
        frames = {name: np.eye(4) for name in bones + ['lhand_g', 'rhand_g']}
        for side, sign in (('l', 1.0), ('r', -1.0)):
            for name, x in (('bicep_g', seam), ('forearm_g', seam + upper), ('hand_g', seam + upper + lower)):
                frames[side + name][0, 3] = sign * x
        x = vertices[:, 0]
        on_torso = np.where(np.abs(x) < seam - 1e-9, 1.0, np.where(np.abs(x) < seam + 1e-9, 0.5, 0.0))
        fore = np.clip((np.abs(x) - seam - 0.01) / 0.05, 0.0, 1.0)  # 0.48 on the forearm at the kept rim
        matrix = np.zeros((len(vertices), len(bones)))
        matrix[:, 0] = on_torso
        for upper_column, sign in ((1, 1.0), (3, -1.0)):
            mine = x * sign > seam - 1e-9
            matrix[mine, upper_column], matrix[mine, upper_column + 1] = ((1.0 - on_torso) * (1.0 - fore))[mine], ((1.0 - on_torso) * fore)[mine]
        marks = {'arm': (np.abs(x) > seam + 1e-9).astype(float), 'seam': np.abs(np.abs(x) - seam) < 1e-9, 'torso': np.zeros(3)}
        parted, _, _, weights, parted_marks = jacket.apart(vertices, faces, frames, bones, matrix, marks, {'chest': chest}, frames, lined=(0.0, 0.003))
        np.testing.assert_allclose(weights.sum(axis=1), 1.0)
        left, hidden = weights[:, 1] + weights[:, 2] > 0.5, parted_marks['hidden']
        rim = left & ~hidden & (np.abs(parted[:, 0] - seam - step) < 1e-6)
        self.assertEqual(rim.sum(), 12)
        np.testing.assert_allclose(weights[rim, 2], 0.48, atol=1e-6)
        # three rings from the rim to the joint: the bend ends `ELBOW` of the upper arm above the elbow, 1.75 cm above
        # the rim, and the first ring, a third of the way up, keeps the rim's forearm share eased by how far it is there
        above = jacket.ELBOW * upper - upper + step
        first = left & hidden & (np.abs(parted[:, 0] - seam - step * 2 / 3) < 1e-6)
        self.assertEqual(first.sum(), 12)
        np.testing.assert_allclose(weights[first, 2], 0.48 * (1.0 - jacket._smooth(0.0, 1.0, (step / 3) / above)), atol=1e-4)  # weights are kept to four places
        self.assertTrue(((weights[first, 2] > 0.05) & (weights[first, 2] < 0.43)).all())
        past = left & hidden & (parted[:, 0] < seam + step / 2)  # the rings past the bend's end, and the ball
        self.assertGreater(past.sum(), 24)
        np.testing.assert_allclose(weights[past, 1], 1.0)

    def test_a_sleeve_off_its_arms_line_and_oval_is_set_round_its_bones_down_to_the_forearm(self):
        shoulder, elbow, wrist = np.array([0.0, 0.0, 0.6]), np.array([0.0, 0.0, 0.3]), np.zeros(3)
        sleeve = tube(rings=41, around=16, radius=0.07, height=0.6)[0] * [1.3, 0.8, 1.0] + [0.05, 0.0, 0.0]
        centred = jacket.sleeve_centred(sleeve, shoulder, elbow, wrist)
        np.testing.assert_allclose(centred[:, 2], sleeve[:, 2], atol=1e-9)
        wide = np.hypot(centred[:, 0], centred[:, 1])[centred[:, 2] > 0.3]
        self.assertLess(wide.max() - wide.min(), 0.01)  # round, about the arm's line
        self.assertTrue(0.065 < wide.mean() < 0.08)  # and as wide as it was in the mean
        cuff = sleeve[:, 2] < 0.3 * (1.0 - jacket.CENTRED[4][1]) - 1e-9
        np.testing.assert_allclose(centred[cuff], sleeve[cuff], atol=1e-9)  # past the forearm's middle it is left
        self.assertTrue(cuff.any())

    def test_a_sleeve_set_round_its_arm_stands_off_the_arm_under_it(self):
        shoulder, elbow, wrist = np.array([0.0, 0.0, 0.6]), np.array([0.0, 0.0, 0.3]), np.zeros(3)
        sleeve = tube(rings=41, around=16, radius=0.07, height=0.6)[0]
        arm = tube(rings=3, around=24, radius=0.09, height=0.3)
        arm = arm[0] + [0.0, 0.0, 0.3], arm[1]  # a thick upper arm
        centred = jacket.sleeve_centred(sleeve, shoulder, elbow, wrist, [arm], room=0.005)
        wide = np.hypot(centred[:, 0], centred[:, 1])
        upper = (sleeve[:, 2] > 0.32) & (sleeve[:, 2] < 0.58)
        self.assertGreater(wide[upper].min(), 0.09 * np.cos(np.pi / 24) + 0.005 - 1e-6)
        np.testing.assert_allclose(wide[sleeve[:, 2] < 0.1], 0.07, atol=1e-9)

    def test_a_ruff_round_a_sleeve_is_evened_to_a_baffles_rise(self):
        shoulder, elbow, wrist = np.array([0.0, 0.0, 0.6]), np.array([0.0, 0.0, 0.3]), np.zeros(3)
        sleeve = tube(rings=61, around=16, radius=0.07, height=0.6)[0]
        ruff = np.abs(sleeve[:, 2] - 0.4) < 1e-9
        sleeve[ruff, :2] *= 0.1 / 0.07  # one ring stood 3 cm out of its sleeve
        centred = jacket.sleeve_centred(sleeve, shoulder, elbow, wrist)
        wide = np.hypot(centred[:, 0], centred[:, 1])
        self.assertLess(wide[ruff].max(), 0.07 + jacket.CENTRED[6] + 0.006)  # its own share of its place's mean with it
        self.assertGreater(wide[sleeve[:, 2] > 0.3].min(), 0.07 - 0.002)

    def test_a_blazers_stand_collar_is_laid_down_and_its_shoulders_left(self):
        shoulders, faces = tube(rings=3, around=24, radius=0.2, height=0.1)  # the trunk's top, wide
        stand, _ = tube(rings=5, around=24, radius=0.07, height=0.06)  # the collar standing on it, round the neck
        stand = stand + np.array([0.0, 0.0, 0.1])
        vertices = np.concatenate([shoulders, stand])
        trunk = np.ones(len(vertices), bool)
        laid, down = jacket.collar_flat(vertices, trunk)
        np.testing.assert_allclose(laid[:len(shoulders)], shoulders)  # out past the collar's reach nothing moves
        np.testing.assert_allclose(laid[:, :2], vertices[:, :2])  # and nothing sideways
        self.assertAlmostEqual(down, 0.06 * (1 - jacket.COLLAR_FLAT[1]), places=6)
        np.testing.assert_allclose(laid[len(shoulders):, 2] - 0.1, (stand[:, 2] - 0.1) * jacket.COLLAR_FLAT[1], atol=1e-9)
        sleeve = np.r_[np.zeros(len(shoulders), bool), np.ones(len(stand), bool)]  # what is not the trunk's is left
        np.testing.assert_allclose(jacket.collar_flat(vertices, ~sleeve)[0][len(shoulders):], stand)

    def test_a_blazer_stands_off_evenly_without_baffles(self):
        vertices, faces = jacket.subdivided(*tube())
        z = vertices[:, 2]
        marks = {'arm': np.zeros(len(z)), 'body': (z - z.min()) / jacket.BAFFLE[0], 'sleeve': np.zeros(len(z)),
                 'collar': z.max() - z, 'hem': z - z.min(), 'cuff': np.full(len(z), np.inf)}
        by = jacket.KINDS['blazer']['puff']
        out = jacket.puffed(vertices, faces, marks, by)
        rise = np.hypot(out[:, 0], out[:, 1]) - np.hypot(vertices[:, 0], vertices[:, 1])
        middle = (z > 0.2) & (z < 0.4)
        self.assertLessEqual(rise.max(), by[0] + 1e-9)
        puffer = np.hypot(*jacket.puffed(vertices, faces, marks)[:, :2].T) - np.hypot(vertices[:, 0], vertices[:, 1])
        self.assertLess(np.ptp(rise[middle]), 0.3 * np.ptp(puffer[middle]))  # no rows of baffles: the puffer's rise 16 mm between their stitch lines

    def test_a_smooth_cut_is_pressed_flat_without_shrinking(self):
        vertices, faces = tube(rings=13, around=24, radius=0.2, height=0.6)
        rough = vertices.copy()
        bump = 0.006 * np.where((np.arange(len(vertices)) * 7) % 3 == 0, 1.0, -1.0)
        rough[:, :2] *= (1.0 + bump / 0.2)[:, None]
        out = jacket.pressed(rough, faces, np.zeros(len(vertices), bool))
        inner = (vertices[:, 2] > 0.1) & (vertices[:, 2] < 0.5)
        radius = np.hypot(out[inner, 0], out[inner, 1])
        self.assertLess(radius.std(), 0.25 * np.hypot(rough[inner, 0], rough[inner, 1]).std())  # the facets gone
        self.assertAlmostEqual(radius.mean(), np.hypot(rough[inner, 0], rough[inner, 1]).mean(), delta=0.002)  # its size kept
        held = jacket.pressed(rough, faces, vertices[:, 0] > 0)
        np.testing.assert_allclose(held[vertices[:, 0] > 0], rough[vertices[:, 0] > 0])

    def test_the_trunk_is_pressed_with_what_is_closed_in_and_its_lining_goes_with_it(self):
        vertices, faces = tube(rings=13, around=24, radius=0.2, height=0.6)
        rough = vertices.copy()
        bump = 0.006 * np.where((np.arange(len(vertices)) * 7) % 3 == 0, 1.0, -1.0)
        rough[:, :2] *= (1.0 + bump / 0.2)[:, None]
        count = len(rough)
        inner = rough * [0.97, 0.97, 1.0]  # a lining just inside it, and a sleeve's point off to one side
        points = np.concatenate([rough, inner, [[0.5, 0.0, 0.3]]])
        both = np.concatenate([faces, faces + count])
        trunk = np.arange(len(points)) < 2 * count
        marks = {'lining': np.concatenate([np.zeros(count), np.ones(count), [0.0]]), 'hidden': np.zeros(len(points), bool)}
        closed = (vertices[:, 2] > 0.2) & (vertices[:, 2] < 0.4) & (vertices[:, 0] > 0)  # what is closed in at an armhole
        marks['hidden'][:count] = closed
        marks['seam'] = np.zeros(len(points), bool)
        marks['seam'][:count] = np.isclose(vertices[:, 2], 0.0)  # an armhole's own rim; the tube's other rim is a hem
        out = jacket.trunk_pressed(points, both, trunk, marks)
        np.testing.assert_allclose(out[-1], points[-1])  # the sleeve as it was
        middle = (vertices[:, 2] > 0.1) & (vertices[:, 2] < 0.5)
        radius = np.hypot(*out[:count][:, :2].T)
        self.assertLess(radius[middle].std(), 0.25 * np.hypot(*rough[middle, :2].T).std())
        self.assertLess(radius[closed].std(), 0.25 * np.hypot(*rough[closed, :2].T).std())  # pressed along, not held: no comb beside it
        rim, hem = np.isclose(vertices[:, 2], 0.0), np.isclose(vertices[:, 2], 0.6)
        self.assertLess(radius[rim].std(), 0.5 * np.hypot(*rough[rim, :2].T).std())  # nor the armhole's rim: no saw-teeth as the arm moves
        np.testing.assert_allclose(out[:count][hem], rough[hem])  # the hem as fitted
        gap = radius[middle] - np.hypot(*out[count:2 * count][middle, :2].T)
        self.assertGreater(gap.min(), 0.003)  # the lining still inside the wool everywhere

    def test_a_smooth_cuts_hem_follows_the_hips_and_its_sleeves_their_arms(self):
        vertices = np.array([[0.0, 0.1, z] for z in (1.5, 1.24, 1.2, 1.1, 1.0)] + [[0.4, 0.0, 1.0]])
        frames = {'torso_g': np.eye(4)}
        frames['torso_g'][:3, 3] = (0.0, 0.0, 1.2)
        matrix = np.array([[1.0, 0.0]] * 5 + [[0.0, 1.0]])  # the trunk on the chest, a cuff on its forearm
        bones, out = jacket.skirted(vertices, ['torso_g', 'rforearm_g'], matrix, frames)
        chest, hips, arm = (out[:, bones.index(name)] for name in ('torso_g', 'pelvis_g', 'rforearm_g'))
        np.testing.assert_allclose(out.sum(axis=1), 1.0)
        np.testing.assert_allclose(chest[[0, 1]], 1.0)  # above the waist: the chest alone
        self.assertTrue(0.0 < hips[2] < 1.0)  # at it: shared
        np.testing.assert_allclose(hips[[3, 4]], 1.0)  # below: the hips alone
        self.assertEqual((arm[5], hips[5]), (1.0, 0.0))  # hanging by the hip, the cuff is still its arm's
        self.assertIsNone(jacket.KINDS['puffer jacket']['skirt'])  # the puffer as it was published: on the chest alone
        self.assertIsNone(jacket.KINDS['puffer jacket']['press'])

    def test_a_blazers_fronts_hang_apart_by_its_own_measure(self):
        vertices, faces = jacket.subdivided(*jacket.subdivided(*tube(rings=10, around=24, radius=0.15, height=0.7)))
        opening = jacket.KINDS['blazer']['open']
        opened, cut, kept, flag = jacket.opened_front(vertices, faces, np.array([0.0, 0.0, 0.35]), np.zeros(len(vertices)), opening)
        edge = jacket._front_rim(cut, flag)
        share = (opened[:, 2].max() - opened[edge, 2]) / np.ptp(opened[:, 2])
        np.testing.assert_allclose(np.abs(opened[edge, 0]), opening[0] + (opening[1] - opening[0]) * share, atol=1e-9)
        self.assertNotEqual(opening, jacket.OPEN)

    def test_a_blazer_is_painted_with_lapels_buttons_and_a_lining_behind_its_fronts_alone(self):
        torso = np.array([0.0, 0.0, 1.2])
        top = 1.7
        low = torso[2] + jacket.LAPEL[2]
        # (x, y, z, edge, lining): the collar's top behind; on a lapel; the plain front; the top button, right and left;
        # the lining behind a front; the lining of the yoke behind
        rows = [(0.0, -0.1, top, 0.3, 0), (0.1, 0.1, 1.5, 0.02, 0), (0.2, 0.1, 1.5, 0.15, 0), (0.1, 0.1, low, jacket.BUTTONS[0], 0),
                (-0.1, 0.1, low, jacket.BUTTONS[0], 0), (0.1, 0.1, 1.4, 0.05, 1), (0.0, -0.1, 1.6, 0.3, 1)]
        points = np.array([row[:3] for row in rows], float)
        normals = np.tile([0.0, 1.0, 0.0], (len(rows), 1))
        normals[5] = [0.0, -1.0, 0.0]  # a front's lining faces the body
        marks = {'arm': np.zeros(len(rows)), 'torso': torso, 'open': True, 'edge': np.array([row[3] for row in rows]),
                 'collar': top - points[:, 2], 'hem': points[:, 2] - 0.98, 'cuff': np.full(len(rows), 9.0),
                 'lining': np.array([float(row[4]) for row in rows])}
        shade, layer, height, rough = jacket.paint_blazer(points, normals, marks, wear=0.0)
        cloth1, cloth2, leather1 = (export.LAYERS[name] for name in ('cloth1', 'cloth2', 'leather1'))
        self.assertEqual(layer.tolist(), [cloth1, cloth1, cloth1, leather1, cloth1, cloth2, cloth1])
        self.assertGreater(height[1], height[2] + 0.001)  # a lapel is raised off the front
        self.assertLess(abs(int(shade[2]) - jacket.BLAZER_SHADE[0]), 8)  # the wool as the dress trousers are drawn
        self.assertLess(shade[3], shade[2])  # a dark button
        self.assertLess(shade[4], shade[2] + 1)  # its hole on the other front: no lighter than the wool
        self.assertGreater(shade[5], shade[2])  # the lining lighter
        self.assertLess(rough[3], rough[2])

        # With real trim, even a point at the old painted button is plain cloth.
        marks.update(trim=np.array([1., 1., 2., 0., 0., 0., 0.]), border=np.zeros(len(points)), scale=1., top=top)
        _, layer, height, rough = jacket.paint_blazer(points, normals, marks, wear=0.0)
        self.assertEqual(layer.tolist(), [cloth1, cloth1, leather1, cloth1, cloth1, cloth2, cloth1])
        self.assertLess(abs(height[1]), 0.0001)
        self.assertLess(abs(height[3]), 0.0001)
        self.assertLess(rough[2], rough[3])

    def test_blazer_detail_requires_an_open_front(self):
        with self.assertRaisesRegex(ValueError, '--detail requires'):
            jacket.write(None, 'nowhere', 'srn_body', 'pmh0', 5010, 'none.mdl', kind='blazer', detail=True)

    def _check_closed_pieces(self, points, faces, pieces):
        for part in pieces.values():
            start = part['firstVertex']
            end = start + part['vertices']
            tris = faces[(faces[:, 0] >= start) & (faces[:, 0] < end)]
            self.assertEqual(len(tris), part['triangles'])
            self.assertTrue(((tris >= start) & (tris < end)).all())
            edges = np.stack((tris, np.roll(tris, -1, axis=1)), axis=-1).reshape(-1, 2)
            directed = set(map(tuple, edges))
            self.assertEqual(len(directed), len(edges))
            self.assertEqual(directed, {(b, a) for a, b in directed})
            a, b, c = points[tris].transpose(1, 0, 2)
            normals = np.cross(b - a, c - a)
            self.assertTrue((np.linalg.norm(normals, axis=1) > 1e-10).all())
            self.assertGreater(np.sum(normals * a), 0.)

    def test_puffer_detail_follows_the_front_and_binds_both_halves_of_the_pull(self):
        from . import puffer
        v, f = tube(rings=14, around=48, radius=0.26, height=0.71)
        v[:, 2] -= 0.22
        weights = np.column_stack((0.5 - v[:, 2], 0.5 + v[:, 2]))
        for opened in (False, True):
            shell = f[~(f % 48 == 12).any(axis=1)] if opened else f
            edge = np.full(len(v), np.inf)
            if opened:
                edge[np.isin(np.arange(len(v)) % 48, [11, 13])] = 0.
            marks = dict(torso=np.zeros(3), arm=np.zeros(len(v)), edge=edge, open=opened,
                         lining=np.zeros(len(v), bool), hidden=np.zeros(len(v), bool))
            points, faces, skin, extended, detail = puffer.attach(v, shell, weights, marks)
            pieces = detail['pieces']
            tapes = {'leftTape', 'rightTape'} if opened else {'zip'}
            self.assertEqual(set(pieces), tapes | {'leftPocket', 'rightPocket', 'slider', 'pull'})
            for before, after in [(v, points), (shell, faces), (weights, skin), (edge, extended['edge'])]:
                np.testing.assert_array_equal(after[:len(before)], before)
            self.assertLessEqual(len(faces) - len(shell), 15000 - 11558)
            np.testing.assert_allclose(skin.sum(axis=1), 1.)
            self.assertTrue((skin >= 0).all())
            self._check_closed_pieces(points, faces, pieces)
            for name, part in pieces.items():
                lo = part['firstVertex']
                hi = lo + part['vertices']
                if name in ('slider', 'pull'):
                    self.assertTrue((skin[lo:hi] == skin[pieces['slider']['firstVertex']]).all())
                    self.assertEqual(points[lo:hi, 2].mean() < 0, opened)
                if name in tapes:
                    self.assertAlmostEqual(points[lo:hi, 2].max(), 0.484)
                    self.assertAlmostEqual(points[lo:hi, 2].min(), -0.215)
                    x = points[lo:hi, 0]
                    if opened:
                        self.assertTrue((x < 0).all() if name == 'leftTape' else (x > 0).all())
                    else:
                        self.assertAlmostEqual(x.max(), -x.min())

    def test_closed_puffer_uses_the_outermost_crossing_of_a_folded_hem(self):
        from . import trim
        v = np.array([[x, y, z] for y in [0.13, 0.19] for z in [-0.22, 0.49] for x in [-0.1, 0.1]])
        f = np.array([[0, 2, 1], [1, 2, 3], [4, 6, 5], [5, 6, 7]])
        marks = dict(torso=np.zeros(3), arm=np.zeros(8), edge=np.full(8, np.inf), open=False,
                     lining=np.zeros(8, bool), hidden=np.zeros(8, bool))
        front = trim.Front(v, f, np.repeat(np.eye(2), 4, axis=0), marks)
        section, weights = front.row(-1, 0., [0., 0.004, 0.015])
        np.testing.assert_allclose(section[:, 0], [0., -0.004, -0.015], atol=1e-12)
        np.testing.assert_allclose(section[:, 1], 0.19)
        np.testing.assert_allclose(weights[:, 1], 1.)

    def test_puffer_metal_moves_from_the_shell_to_the_zip_and_pull(self):
        from . import puffer
        points = np.tile([0., 0.2, 0.23], (5, 1))
        marks = {key: np.ones(5) for key in ('hem', 'collar', 'cuff', 'body', 'sleeve')}
        marks.update(torso=np.zeros(3), open=False, arm=np.zeros(5), lining=np.zeros(5), scale=1.,
                     trim=np.array([0., puffer.TAPE, puffer.TAPE, puffer.WELT, puffer.HARDWARE]),
                     border=np.array([0., -0.002, 0.012, 0., 0.]))
        _, layer, _, rough = jacket.paint(points, np.zeros_like(points), marks, wear=0.)
        cloth, metal = export.LAYERS['cloth1'], export.LAYERS['metal1']
        self.assertEqual(layer.tolist(), [cloth, metal, cloth, cloth, metal])
        self.assertLess(rough[-1], rough[0])

    def test_collar_bridges_overlapping_front_and_nape_without_reversing(self):
        from . import blazer
        # Each front climbs to row eight. The first radial section dips behind it.
        path = np.r_[np.arange(9), 6, 8, 10, 12, 13, 14, 15].astype(float)
        rows = np.repeat(np.r_[path, path[::-1]][:, None, None], 6, axis=1)
        blazer.join_collar(rows, 9)
        for side in (rows, rows[::-1]):
            np.testing.assert_array_equal(side[:7, 0, 0], path[:7])
            self.assertTrue((np.diff(side[:16], axis=0) > 0).all())
            np.testing.assert_array_equal(side[13:16, 0, 0], path[13:])

    def test_detail_preserves_the_fitted_robe_and_adds_closed_weighted_pieces(self):
        from . import blazer
        v, f = tube(height=0.69)
        v[:, 2] -= 0.2
        f = f[~(f % 12 == 3).any(axis=1)]  # open the front between columns two and four
        edge = np.where(np.isin(np.arange(len(v)) % 12, [2, 4]), 0., np.inf)
        marks = dict(torso=np.zeros(3), arm=np.zeros(len(v)), edge=edge, open=True,
                     lining=np.zeros(len(v), bool), hidden=np.zeros(len(v), bool))
        weights = np.column_stack((0.5 - v[:, 2], 0.5 + v[:, 2]))
        points, faces, skin, extended, detail = blazer.attach(
            v, f, weights, marks, {'neck_g': np.eye(4)}, jacket.LAPEL, jacket.BUTTONS, jacket.FLAP)
        for before, after in [(v, points), (f, faces), (weights, skin), (edge, extended['edge'])]:
            np.testing.assert_array_equal(after[:len(before)], before)
        np.testing.assert_array_equal(jacket.zip_line(v, f, marks), jacket.zip_line(points, faces, extended))
        np.testing.assert_allclose(skin.sum(axis=1), 1.)
        self.assertTrue((skin >= 0).all())
        self.assertEqual(set(detail['pieces']), {'leftLapel', 'rightLapel', 'leftFlap', 'rightFlap', 'collar', 'button1', 'button2'})
        self.assertLess(len(faces) - len(f), 3680)  # room left by pmh0's fitted robe
        self._check_closed_pieces(points, faces, detail['pieces'])
        for name, part in detail['pieces'].items():
            start = part['firstVertex']
            end = start + part['vertices']
            if name.startswith('button'):
                self.assertEqual(len(np.unique(skin[start:end], axis=0)), 1)

    def test_a_jacket_is_of_a_kind_the_kit_builds(self):
        self.assertEqual(set(jacket.KINDS), set(design.DEFAULTS['robe']))
        with self.assertRaises(ValueError):
            jacket.write(None, 'nowhere', 'srn_body', 'pmh0', 5010, 'none.mdl', folders=('stock',), kind='duster')


if __name__ == '__main__':
    unittest.main()
