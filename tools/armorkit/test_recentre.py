"""A chest off the body's midline is found, and moved back onto it everywhere but where it meets the other parts."""
import unittest
from unittest import mock

import numpy as np

from . import bake, recentre
from .test_repose import body
from .test_split import tube

OFF = -0.025  # the chest below lies this far toward the body's left


def chest(off=OFF, radius=0.18):
    """A chest round the stick body's torso (waist 1.2, neck 1.6), its middle `off` across."""
    vertices, faces, _ = tube((off, 0.0, 1.15), (off, 0.0, 1.68), radius, around=48, along=53)
    return vertices, faces


def shift(bones, parts):
    with mock.patch.object(recentre.seams, 'envelope', return_value=[0.06] * 16):
        return recentre.Shift(bones, parts, 'stick', 2, contract={})


class RecentreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fewer = mock.patch.object(recentre, 'SAMPLES', 30000)  # a smooth tube needs fewer points than a chest
        cls.fewer.start()
        cls.bones, cls.parts = body()
        cls.vertices, cls.faces = chest()

    @classmethod
    def tearDownClass(cls):
        cls.fewer.stop()

    def test_a_chest_off_the_midline_is_measured_off_it_and_a_centred_one_on_it(self):
        off, halves = recentre.off_middle(self.vertices, self.faces, self.bones, self.parts['chest'])
        self.assertAlmostEqual(off, OFF, delta=0.002)
        self.assertEqual(sorted(halves), [0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65])
        self.assertAlmostEqual(recentre.off_middle(*chest(0.0), self.bones, self.parts['chest'])[0], 0.0, delta=0.002)

    def test_the_move_is_held_at_the_waist_and_round_the_shoulders_and_whole_between(self):
        moved = shift(self.bones, self.parts)
        points = np.array([[0.0, 0.18, 1.2], [0.0, 0.18, 1.15], [0.0, 0.18, 1.4], [-0.2, 0.0, 1.52], [0.0, 0.18, 1.6]])
        weight = moved.weight(points)
        self.assertEqual(weight[0], 0.0)  # on the waist plane
        self.assertEqual(weight[1], 0.0)  # below it, the end that closes over the pelvis
        self.assertEqual(weight[2], 1.0)  # the vest's middle
        self.assertEqual(weight[3], 0.0)  # at a shoulder's end
        self.assertEqual(weight[4], 1.0)  # the collar moves with the rest

    def test_the_chest_is_moved_onto_the_midline_held_at_its_ends_and_passes_the_gates(self):
        moved = shift(self.bones, self.parts)
        report = moved.fit(self.vertices, self.faces)
        for half in ('front', 'back'):  # alike, and the same all the way up, on a round chest
            self.assertAlmostEqual(report['amount'][half][0], -OFF * 100, delta=0.2)
            self.assertAlmostEqual(report['amount'][half][1], 0.0, delta=1.0)
        after = moved(self.vertices)
        self.assertTrue(np.allclose(after[:, 1:], self.vertices[:, 1:]))  # along x only
        held = moved.weight(self.vertices) == 0
        self.assertTrue(held.any() and np.array_equal(after[held], self.vertices[held]))
        found, failures = recentre.gates(moved, self.vertices, after, self.faces, self.parts)
        self.assertEqual(failures, [])
        self.assertLessEqual(found['symmetric'], recentre.SYMMETRIC)
        self.assertLessEqual(found['strain'], recentre.STRAIN)

    def test_a_move_that_steps_or_leaves_a_band_off_fails(self):
        moved = shift(self.bones, self.parts)
        moved.fit(self.vertices, self.faces)
        moved.report['after']['0.40'] = [0.9, 0.0]  # a band still 9 mm off
        stepped = self.vertices.copy()
        stepped[self.vertices[:, 2] > 1.4, 0] += 0.05  # a shelf: the upper half moved as one, the lower not
        failures = recentre.gates(moved, self.vertices, stepped, self.faces, self.parts)[1]
        self.assertTrue(any('0.9 cm off the bone' in failure for failure in failures), failures)
        self.assertTrue(any('fold the surface' in failure for failure in failures), failures)

    def test_only_the_chests_own_vertices_are_rewritten_in_its_model_text(self):
        moved = shift(self.bones, self.parts)
        moved.amount = np.array([[0.02, 0.0], [0.02, 0.0]])
        lines = ['newmodel c', 'beginmodelgeom c', '  node trimesh cg', '    parent c', '    verts 2', '      0.000000 0.180000 0.200000',
                 '      0.000000 0.180000 0.000000', '    normals 2', '      0 1 0', '      0 1 0', '  endnode', '  node trimesh cp',
                 '    verts 1', '      0.000000 0.200000 0.200000', '  endnode', 'endmodelgeom c']
        text = recentre.shifted_text('\n'.join(lines), 'c', moved, self.bones['torso_g'])
        out = text.split('\n')
        self.assertEqual([float(x) for x in out[5].split()], [0.02, 0.18, 0.2])  # 1.4 m up: moved in full
        self.assertEqual(out[6], lines[6].replace('      ', '            '))  # on the waist plane: held
        self.assertEqual(out[8:], lines[8:])  # normals and the badge node as they were

    def test_normals_and_tangents_turn_with_the_surface_the_move_shears(self):
        moved = shift(self.bones, self.parts)
        moved.amount = np.array([[0.02, 0.08], [0.03, 0.08]])  # leaning with height, and front and back apart
        d = 0.0005
        for point in ([-0.18, 0.0, 1.3], [-0.18, 0.05, 1.45], [0.18, -0.03, 1.25]):  # on a side, by the front, in the waist's fade
            point = np.array(point)
            normal = np.array([np.sign(point[0]), 0.0, 0.0])
            across = np.array([0.0, 1.0, 0.0])
            a, b, c = moved(np.array([point, point + across * d, point + [0.0, 0.0, d]]))
            face = np.cross(b - a, c - a) * np.sign(np.cross(across, [0.0, 0.0, 1.0]) @ normal)
            face /= np.linalg.norm(face)
            normals, tangents = moved.turned(point[None], normal[None], np.array([[0.0, 0.0, 1.0]]))
            self.assertLess(float(normal @ face), np.cos(np.radians(3.0)))  # the move did turn the surface here
            self.assertGreater(float(normals[0] @ face), np.cos(np.radians(0.5)))
            up = (c - a) / np.linalg.norm(c - a)
            self.assertGreater(float(tangents[0] @ up), np.cos(np.radians(0.5)))
            self.assertAlmostEqual(float(tangents[0] @ normals[0]), 0.0, places=9)
        held = np.array([[0.0, 0.18, 1.2]])
        self.assertTrue(np.array_equal(moved.turned(held, np.array([[0.0, 1.0, 0.0]]))[0], [[0.0, 1.0, 0.0]]))

    def test_a_vertex_the_move_leans_has_its_normal_and_tangent_turned_in_its_model_text(self):
        moved = shift(self.bones, self.parts)
        moved.amount = np.array([[0.02, 0.08], [0.02, 0.08]])  # leaning with height
        lines = ['newmodel c', 'beginmodelgeom c', '  node trimesh cg', '    verts 1', '      -0.180000 0.000000 0.200000',
                 '    normals 1', '      -1.000000 0.000000 0.000000', '    tangents 1', '      0.0 0.0 1.0 -1', '  endnode', 'endmodelgeom c']
        out = recentre.shifted_text('\n'.join(lines), 'c', moved, self.bones['torso_g']).split('\n')
        bone = np.asarray(self.bones['torso_g'], float)
        at = np.array([[-0.18, 0.0, 0.2]]) @ bone[:3, :3].T + bone[:3, 3]
        normal, tangent = (d[0] @ bone[:3, :3] for d in moved.turned(at, np.array([[-1.0, 0.0, 0.0]]) @ bone[:3, :3].T,
                                                                       np.array([[0.0, 0.0, 1.0]]) @ bone[:3, :3].T))
        self.assertTrue(np.allclose([float(x) for x in out[6].split()], normal, atol=1e-6))
        self.assertTrue(np.allclose([float(x) for x in out[8].split()[:3]], tangent, atol=1e-6))
        self.assertEqual(out[8].split()[3], '-1')  # the tangent's handedness as it was
        self.assertGreater(np.degrees(np.arccos(abs(normal[0]))), 3.0)  # and the turn is no rounding

    def test_a_compiled_chest_is_matched_to_the_published_one_moved_whatever_its_order(self):
        moved = shift(self.bones, self.parts)
        moved.amount = np.array([[0.02, 0.0], [0.02, 0.0]])
        rows = np.hstack([self.vertices[self.faces].reshape(-1, 9) - [0, 0, 1.2] * 3, np.zeros((len(self.faces), 6)),
                          np.tile([0, 1.0, 0], (len(self.faces), 3))])
        rows[:, 9:15] = 0.5  # every triangle on one texel: the order cannot come from the texture coordinates
        compiled = rows.copy()
        compiled[:, :9] = recentre.shifted(moved, rows[:, :9].reshape(-1, 3), self.bones['torso_g']).reshape(-1, 9)
        compiled = compiled[np.random.default_rng(3).permutation(len(compiled))]
        self.assertLess(recentre.kept(rows, compiled, moved, self.bones['torso_g']), 1e-9)
        compiled[0, 0] += 0.001
        self.assertGreater(recentre.kept(rows, compiled, moved, self.bones['torso_g']), recentre.KEPT)
        self.assertEqual(recentre.kept(rows, compiled[1:], moved, self.bones['torso_g']), float('inf'))
        # leaning with height, the move turns the sides' normals: the compiled chest carries them turned
        moved.amount = np.array([[0.02, 0.08], [0.03, 0.08]])
        corners = rows[:, :9].reshape(-1, 3)
        radial = corners * [1.0, 1.0, 0.0] - [OFF, 0.0, 0.0]
        rows[:, 15:24] = (radial / np.linalg.norm(radial, axis=1, keepdims=True)).reshape(-1, 9)
        compiled = rows.copy()
        compiled[:, :9] = recentre.shifted(moved, corners, self.bones['torso_g']).reshape(-1, 9)
        stale = compiled.copy()
        compiled[:, 15:24] = recentre.turned(moved, corners, self.bones['torso_g'], rows[:, 15:24].reshape(-1, 3))[0].reshape(-1, 9)
        self.assertLess(recentre.kept(rows, compiled, moved, self.bones['torso_g']), 1e-9)
        self.assertGreater(recentre.kept(rows, stale, moved, self.bones['torso_g']), recentre.KEPT)

    def test_the_bake_fails_a_chest_off_the_midline_and_passes_one_on_it(self):
        report, failures = bake.centred({'chest': {'v': self.vertices, 'f': self.faces}}, self.bones, self.parts)
        self.assertAlmostEqual(report['off'], OFF, delta=0.002)
        self.assertTrue(failures and 'off the midline' in failures[0])
        v, f = chest(0.0)
        self.assertEqual(bake.centred({'chest': {'v': v, 'f': f}}, self.bones, self.parts)[1], [])
        self.assertIsNone(bake.centred({'pelvis': {'v': v, 'f': f}}, self.bones, self.parts))


if __name__ == '__main__':
    unittest.main()
