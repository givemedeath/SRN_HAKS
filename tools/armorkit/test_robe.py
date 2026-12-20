import unittest

import numpy as np
import scipy.sparse
import scipy.sparse.csgraph

from tools.armorkit import repose, robe


def frame(position, rotation=None):
    matrix = np.eye(4)
    matrix[:3, 3] = position
    if rotation is not None:
        matrix[:3, :3] = rotation
    return matrix


def turned(axis, angle):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    skew = np.array([[0.0, -axis[2], axis[1]], [axis[2], 0.0, -axis[0]], [-axis[1], axis[0], 0.0]])
    return np.eye(3) + np.sin(angle) * skew + (1 - np.cos(angle)) * skew @ skew


def arms():
    """A body's skeleton cut down to its root, torso and two hanging arms."""
    nodes = {'pmh0': {'parent': None}, 'rootdummy': {'parent': 'pmh0'}, 'torso_g': {'parent': 'rootdummy'}}
    bind = {'pmh0': np.eye(4), 'rootdummy': frame([0.0, 0.0, 1.0]), 'torso_g': frame([0.0, 0.0, 1.2])}
    for side, sign in (('l', -1), ('r', 1)):
        for bone, parent, at in (('bicep_g', 'torso_g', [0.2 * sign, 0.0, 1.55]), ('forearm_g', 'bicep_g', [0.24 * sign, 0.0, 1.25]),
                                 ('hand_g', 'forearm_g', [0.27 * sign, 0.0, 0.96])):
            nodes[side + bone] = {'parent': parent if parent == 'torso_g' else side + parent}
            bind[side + bone] = frame(at)
    return nodes, bind


class UnpinchedTest(unittest.TestCase):
    def test_two_walls_joined_at_an_edge_are_parted_there_and_a_repeated_face_goes(self):
        # two sheets crossing along the edge 0-1: four faces share it
        vertices = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.5, 1.0, 0.0], [0.5, -1.0, 0.0], [0.5, 0.0, 1.0], [0.5, 0.0, -1.0]])
        faces = np.array([[0, 1, 2], [1, 0, 3], [0, 1, 4], [1, 0, 5], [0, 1, 2]])
        out, parted, source = robe.unpinched(vertices, faces)
        self.assertEqual(len(parted), 4)
        edges = np.sort(np.concatenate([parted[:, [0, 1]], parted[:, [1, 2]], parted[:, [2, 0]]]), axis=1)
        self.assertLessEqual(np.unique(edges, axis=0, return_counts=True)[1].max(), 2)
        np.testing.assert_allclose(out, vertices[source])
        self.assertEqual(len(out), 4 + 4)  # 2-5 are one each; 0 and 1 one per wall: each face is joined to the next round the edge

    def test_a_crumb_apart_from_the_rest_goes(self):
        vertices = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [5.0, 0.0, 0.0], [5.001, 0.0, 0.0], [5.0, 0.001, 0.0]])
        kept, crumbs = robe.pieces(vertices, np.array([[0, 1, 2], [3, 4, 5]]))
        np.testing.assert_array_equal(kept, [[0, 1, 2]])
        self.assertEqual(crumbs, 1)


class ShellSeamsTest(unittest.TestCase):
    def test_a_seam_cut_by_the_walls_split_is_joined_again(self):
        # two squares side by side, their middle edge's vertices copies (4, 5 of 1, 3): open down the middle
        faces = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5]])
        source = np.array([0, 1, 2, 3, 1, 3, 6, 7])
        joined = robe._zipped(faces, source)
        edges = np.sort(np.concatenate([joined[:, [0, 1]], joined[:, [1, 2]], joined[:, [2, 0]]]), axis=1)
        unique, uses = np.unique(edges, axis=0, return_counts=True)
        self.assertEqual(int((uses == 2).sum()), 3)  # each square's diagonal and the seam
        self.assertEqual(set(np.unique(joined).tolist()), {0, 1, 2, 3, 6, 7})

    def test_a_join_that_leaves_an_edge_three_faces_have_is_not_made(self):
        # a fin: a third face on the seam's copies, which joined would put three faces on one edge
        faces = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [5, 4, 8]])
        source = np.array([0, 1, 2, 3, 1, 3, 6, 7, 8])
        joined = robe._zipped(faces, source)
        edges = np.sort(np.concatenate([joined[:, [0, 1]], joined[:, [1, 2]], joined[:, [2, 0]]]), axis=1)
        self.assertLessEqual(int(np.unique(edges, axis=0, return_counts=True)[1].max()), 2)

    def test_a_vertex_two_fans_meet_at_is_parted(self):
        vertices = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0.0]])
        out_v, out_f = robe._parted_forks(vertices, np.array([[0, 1, 2], [0, 3, 4]]))
        self.assertEqual(len(out_v), 6)
        self.assertFalse(set(out_f[0].tolist()) & set(out_f[1].tolist()))
        np.testing.assert_allclose(out_v[out_f], vertices[np.array([[0, 1, 2], [0, 3, 4]])])


class SleevesTest(unittest.TestCase):
    def test_a_short_run_beside_the_body_below_the_sleeve_is_passed_over(self):
        # sections of 1 m: a torso curve across the middle at every level; on the left a pocket at levels 1-2,
        # then a sleeve from level 5 to 14; the right sleeve over the same levels
        def curve(x, perimeter, half=0.05):
            return {'centre': np.array([x, 0.0]), 'perimeter': perimeter, 'lo': np.array([x - half, -half]),
                    'hi': np.array([x + half, half]), 'points': np.array([[x - half, 0.0], [x + half, 0.0]])}
        rows = []
        for level in range(robe.LEVELS):
            row = [curve(0.0, 2.0, 0.2)]
            if level in (1, 2):
                row.append(curve(-0.12 - 0.001 * level, 0.5, 0.04))
            if 5 <= level < 15:
                row += [curve(-0.5 + 0.004 * level, 0.5), curve(0.5 - 0.004 * level, 0.5)]
            rows.append(row)
        vertices = np.array([[-0.6, 0.0, 0.0], [0.6, 0.0, 0.0], [0.0, 0.0, 1.0]])
        slices, repose.slices = repose.slices, lambda vertices, faces, levels: rows
        try:
            found, middle = robe.sleeves(vertices, np.array([[0, 1, 2]]))
        finally:
            repose.slices = slices
        self.assertEqual(found['l']['sections'], 10)
        self.assertLess(found['l']['cuff'][0], -0.4)
        self.assertAlmostEqual(middle, 0.0, places=6)


class SleevePartsTest(unittest.TestCase):
    def setUp(self):
        # a strip of four squares in x 0-2, z 0-2: the column x = 2 the right sleeve, the rest above the armpits, the
        # torso's side at the armpit x = 0.49, so the seam stands at x = 0.5
        self.grid = np.array([[x, 0.0, z] for z in (0.0, 1.0, 2.0) for x in (0.0, 1.0, 2.0)])
        self.faces = np.array([[0, 1, 4], [0, 4, 3], [1, 2, 5], [1, 5, 4], [3, 4, 7], [3, 7, 6], [4, 5, 8], [4, 8, 7]])
        body = np.array([[-0.49, 0.0], [0.49, 0.0]])
        # the highest section's body curve runs on round the sleeve: the median of the sections is the torso's side
        round_it = np.array([[-2.0, 0.0], [2.0, 0.0]])
        self.lines = {side: {'rings': [(0.0, np.zeros((1, 2)), body, 0.0), (0.5, np.zeros((1, 2)), body, 0.0),
                                       (1.0, np.zeros((1, 2)), round_it, 0.0)]} for side in 'lr'}
        self.saved = robe.regions, robe.CAP_SIDE
        robe.regions = lambda vertices, faces, lines: np.where(np.asarray(vertices)[:, 0] > 1.5, robe.SLEEVE['r'], robe.HIGH)
        robe.CAP_SIDE = 0.01

    def tearDown(self):
        robe.regions, robe.CAP_SIDE = self.saved

    def test_cut_before_the_reduction_the_seam_stays_a_straight_line_and_each_face_on_its_piece(self):
        from . import reduce
        n = 31
        grid = np.array([[x, 0.0, z] for z in np.linspace(0, 2, n) for x in np.linspace(0, 2, n)])
        at = lambda i, j: j * n + i
        faces = np.array([face for j in range(n - 1) for i in range(n - 1)
                          for face in ((at(i, j), at(i + 1, j), at(i + 1, j + 1)), (at(i, j), at(i + 1, j + 1), at(i, j + 1)))])
        vertices, faces, part = robe.sleeve_parts(grid, faces, self.lines)
        seam = robe.seam_bits(faces, part, len(vertices))
        self.assertTrue(np.allclose(vertices[seam > 0][:, 0], 0.5))
        kept, out, which = reduce.reduce(vertices, faces, 200, None, robe._rims(faces, len(vertices)) | seam)
        vertices, part, seam = vertices[kept], part[which], seam[kept]
        self.assertLess(len(out), 400)
        self.assertGreaterEqual(int((seam > 0).sum()), 2)
        np.testing.assert_allclose(vertices[seam > 0][:, 0], 0.5, atol=1e-6)  # the seam kept, on its plane
        middle = vertices[out].mean(axis=1)[:, 0]
        self.assertTrue((middle[part == -1] < 0.5).all() and (middle[part == robe.SLEEVE['r']] > 0.5).all())

    def test_a_face_across_a_plane_is_cut_along_it_and_one_on_it_at_a_corner_once(self):
        vertices = np.array([[-1.0, 0, 0], [1.0, 0, 0], [0.0, 1, 0], [0.0, -1, 0]])
        faces = np.array([[0, 1, 2], [0, 3, 1]])
        out_v, out_f = robe.sliced(vertices, faces, vertices[:, 0], np.ones(4, bool), np.array([1.0, 0, 0]))
        self.assertEqual(len(out_v), 5)  # the edge 0-1 cut once, at its middle, for both faces
        np.testing.assert_allclose(out_v[4], [0.0, 0.0, 0.0])
        self.assertEqual(len(out_f), 4)  # each face had a corner on the plane: two pieces each
        normal = lambda f: np.cross(out_v[f[:, 1]] - out_v[f[:, 0]], out_v[f[:, 2]] - out_v[f[:, 0]])[:, 2]
        self.assertTrue((np.sign(normal(out_f)) == np.sign(normal(faces[[0, 0, 1, 1]]))).all())

    def test_a_piece_on_an_arm_follows_it_alone_and_the_body_gives_its_arm_share_to_the_helper(self):
        vertices = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [5, 0, 0], [6, 0, 0], [5, 1, 0.0]])
        faces = np.array([[0, 1, 2], [3, 4, 5]])
        bones = ['torso_g', 'lbicep_g', 'lforearm_g', 'srn_lshoulder']
        matrix = np.array([[1.0, 0, 0, 0], [0.7, 0.3, 0, 0], [1.0, 0, 0, 0], [0.2, 0.8, 0, 0], [0, 0.5, 0.5, 0], [0, 0.6, 0, 0.4]])
        out = robe.parted_weights(vertices, faces, bones, matrix)
        np.testing.assert_allclose(out[1], [0.7, 0.0, 0.0, 0.3])  # the body's armhole edge on the helper
        np.testing.assert_allclose(out[3:], [[0, 1.0, 0, 0], [0, 0.5, 0.5, 0], [0, 1.0, 0, 0]])  # the sleeve on the arm


class SeenTest(unittest.TestCase):
    def test_a_piece_shut_inside_a_box_is_hidden_and_the_box_shows(self):
        def box(size, at=0.0):
            corners = np.array([[x, y, z] for x in (-size, size) for y in (-size, size) for z in (-size, size)]) + at
            quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
            return corners, np.array([t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))])
        outer, outer_faces = box(0.2)
        inner, inner_faces = box(0.02)
        vertices = np.concatenate([outer, inner])
        faces = np.concatenate([outer_faces, inner_faces + len(outer)])
        shown = robe.seen(vertices, faces)
        self.assertTrue(shown[:12].all())
        self.assertFalse(shown[12:].any())
        kept, record = robe.trimmed(vertices, faces)
        self.assertEqual(len(kept), 12)
        self.assertEqual(record['hiddenPieces'], 1)


class NarrowedTest(unittest.TestCase):
    def test_a_blend_over_the_shoulder_narrows_and_one_under_the_arm_stays(self):
        there = {'shoulderl': np.array([-0.2, 0.0, 1.55]), 'elbowl': np.array([-0.3, 0.0, 1.27]), 'wristl': np.array([-0.4, 0.0, 1.0]),
                 'shoulderr': np.array([0.2, 0.0, 1.55]), 'elbowr': np.array([0.3, 0.0, 1.27]), 'wristr': np.array([0.4, 0.0, 1.0])}
        names = [name for name, _, _ in repose.BONES]
        weight = np.zeros((len(names), 2))
        weight[names.index('torso')] = 0.4
        weight[names.index('upperl')] = 0.6
        axis = repose.seams.unit(there['wristl'] - there['shoulderl'])
        down = repose.seams.unit(np.array([0.0, 0.0, -1.0]) + axis[2] * axis)  # under the arm, square to it
        over = there['shoulderl'] + 0.02 * axis - 0.06 * down  # the top of the shoulder
        under = there['shoulderl'] + 0.02 * axis + 0.06 * down  # the armpit
        out = robe.narrowed(weight, np.stack([over, under]), there)
        self.assertGreater(out[names.index('upperl'), 0], 0.8)
        self.assertAlmostEqual(out[names.index('upperl'), 1], 0.6, places=6)
        np.testing.assert_allclose(out.sum(axis=0), 1.0)


class PushedOutTest(unittest.TestCase):
    def test_a_vertex_inside_a_part_is_set_outside_past_its_nearest_side_and_one_outside_stays(self):
        corners = np.array([[x, y, z] for x in (-0.1, 0.1) for y in (-0.1, 0.1) for z in (-0.1, 0.1)])
        quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        faces = np.array([t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))])
        vertices = np.array([[0.09, 0.0, 0.0], [0.3, 0.0, 0.0]])
        out, count = robe.pushed_out(vertices, {'chest': (corners, faces)}, ['chest'], 0.01, samples=20000)
        self.assertEqual(count, 1)
        self.assertAlmostEqual(out[0, 0], 0.11, delta=0.004)
        np.testing.assert_allclose(out[1], vertices[1])
        # with a stand-off, one outside but nearer than it is set out to it, and one inside goes out to it too
        near = np.array([[0.11, 0.0, 0.0], [0.09, 0.0, 0.0], [0.3, 0.0, 0.0]])
        out, count = robe.pushed_out(near, {'pelvis': (corners, faces)}, ['pelvis'], 0.01, standoff={'pelvis': 0.03}, samples=20000)
        self.assertEqual(count, 2)
        self.assertAlmostEqual(out[0, 0], 0.13, delta=0.004)
        self.assertAlmostEqual(out[1, 0], 0.13, delta=0.004)
        np.testing.assert_allclose(out[2], near[2])


class FollowTest(unittest.TestCase):
    def test_a_sleeve_follows_its_arm_alone_the_body_beside_the_hand_no_arm_and_the_hem_the_pelvis_by_its_share(self):
        there = {'waist': np.array([0.0, 0.0, 1.1]), 'hips': np.array([0.0, 0.0, 0.95]), 'neck': np.array([0.0, 0.0, 1.6]),
                 'top': np.array([0.0, 0.0, 1.66])}
        for side, sign in (('l', -1), ('r', 1)):
            there.update({'hip' + side: np.array([0.1 * sign, 0.0, 0.95]), 'knee' + side: np.array([0.1 * sign, 0.0, 0.5]),
                          'ankle' + side: np.array([0.1 * sign, 0.0, 0.08]), 'toe' + side: np.array([0.1 * sign, 0.15, 0.0]),
                          'shoulder' + side: np.array([0.2 * sign, 0.0, 1.5]), 'elbow' + side: np.array([0.3 * sign, 0.0, 1.25]),
                          'wrist' + side: np.array([0.38 * sign, 0.0, 1.0]), 'tip' + side: np.array([0.42 * sign, 0.0, 0.85])})
        # the left forearm's sleeve, the body's side beside the left hand, the hem, the chest and the left shoulder
        vertices = np.array([[-0.34, 0.0, 1.12], [-0.33, 0.04, 1.06], [-0.2, -0.2, 0.95], [-0.15, 0.1, 0.9], [-0.15, 0.1, 1.55],
                             [-0.25, 0.0, 1.55]])
        faces = np.array([[0, 1, 5], [2, 3, 4], [3, 4, 5]])
        region = np.array([robe.SLEEVE['l'], robe.SLEEVE['l'], robe.LOW, robe.LOW, robe.HIGH, robe.HIGH])
        weight = robe.follow(vertices, faces, there, 1.7, region)
        names = [name for name, _, _ in repose.BONES]
        arm_l = [names.index('upperl'), names.index('forel')]
        arms = arm_l + [names.index('upperr'), names.index('forer')]
        pelvis = names.index('pelvis')
        np.testing.assert_allclose(weight.sum(axis=0), 1.0)
        np.testing.assert_allclose(weight[arm_l, :2].sum(axis=0), 1.0)
        self.assertEqual(weight[arms][:, 2:4].sum(), 0.0)
        # the front of the hem: its thigh's share, the pelvis's of the rest; the back of the hem no thigh, the pelvis's share
        self.assertAlmostEqual(weight[names.index('thighl'), 3], robe.THIGH_HEM)
        self.assertAlmostEqual(weight[pelvis, 3], max(robe.HEM_PELVIS, robe.PELVIS_FRONT) * (1 - robe.THIGH_HEM))
        self.assertEqual(weight[names.index('thighl'), 2], 0.0)
        self.assertGreater(weight[pelvis, 2], 0.0)
        self.assertEqual(weight[pelvis, 4:].sum(), 0.0)  # above the waist
        self.assertGreater(weight[arm_l, 5].sum(), 0.0)  # the shoulder outboard of its joint blends
        self.assertEqual(weight[arm_l, 4].sum(), 0.0)  # the chest inboard of it follows no arm


class RestTest(unittest.TestCase):
    def test_each_arm_is_turned_about_its_shoulder_onto_the_sleeve_keeping_its_lengths(self):
        nodes, bind = arms()
        axes = {'l': repose.seams.unit(np.array([-0.5, 0.0, -1.0])), 'r': repose.seams.unit(np.array([0.5, 0.1, -1.0]))}
        frames = robe.rest(nodes, bind, axes)
        for side in 'lr':
            shoulder = frames[side + 'bicep_g'][:3, 3]
            np.testing.assert_allclose(shoulder, bind[side + 'bicep_g'][:3, 3])
            np.testing.assert_allclose(repose.seams.unit(frames[side + 'hand_g'][:3, 3] - shoulder), axes[side], atol=1e-12)
            for bone in ('forearm_g', 'hand_g'):
                self.assertAlmostEqual(np.linalg.norm(frames[side + bone][:3, 3] - shoulder), np.linalg.norm(bind[side + bone][:3, 3] - shoulder))
        np.testing.assert_allclose(frames['torso_g'], bind['torso_g'])


class WeightsTest(unittest.TestCase):
    def test_a_vertex_keeps_its_four_largest_bones_summing_to_one_and_the_neck_goes_to_the_torso(self):
        names = [name for name, _, _ in repose.BONES]
        weight = np.zeros((len(names), 2))
        for name, share in (('torso', 0.3), ('neck', 0.25), ('upperl', 0.2), ('forel', 0.15), ('pelvis', 0.06), ('thighl', 0.04)):
            weight[names.index(name), 0] = share
        weight[names.index('pelvis'), 1] = 1.0
        bones, matrix = robe.weights(weight)
        self.assertNotIn('neck_g', bones)
        row = dict(zip(bones, matrix[0]))
        self.assertEqual(sum(value > 0 for value in row.values()), 4)
        self.assertEqual(row.get('lthigh_g', 0.0), 0.0)
        self.assertAlmostEqual(row['torso_g'], 0.55 / 0.96, places=3)
        np.testing.assert_allclose(matrix.sum(axis=1), 1.0, atol=1e-9)

    def test_a_vertex_on_no_bone_keeps_no_weight_and_the_others_keep_their_bones(self):
        names = [name for name, _, _ in repose.BONES]
        weight = np.zeros((len(names), 2))
        weight[names.index('pelvis'), 0] = 1.0  # the second vertex follows nothing
        bones, matrix = robe.weights(weight)
        self.assertEqual(bones, ['pelvis_g'])
        np.testing.assert_allclose(matrix, [[1.0], [0.0]])
        self.assertIn('1 vertices follow no bone', robe.gates(np.zeros((2, 3)), [[0, 1, 1]], bones, matrix, {'pelvis_g': {}}))


class ModelTest(unittest.TestCase):
    def test_the_skin_model_lists_the_skeleton_to_its_bones_and_a_weight_row_per_vertex(self):
        nodes, bind = arms()
        frames = robe.rest(nodes, bind, {'l': np.array([-0.4, 0.0, -0.9165]), 'r': np.array([0.4, 0.0, -0.9165])})
        vertices = np.array([[0.0, 0.0, 1.3], [0.1, 0.0, 1.3], [0.0, 0.1, 1.3], [-0.25, 0.0, 1.4]])
        faces = np.array([[0, 1, 2], [0, 2, 3]])
        uvs = np.array([[[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]], [[0.0, 0.0], [0.0, 1.0], [0.5, 0.5]]])
        matrix = np.array([[1.0, 0.0], [1.0, 0.0], [1.0, 0.0], [0.4, 0.6]])
        text = robe.model_text('pmh0_robe3010', 'pmh0', nodes, 'pmh0', frames, vertices, faces, uvs, ['torso_g', 'lbicep_g'], matrix)
        self.assertIn('setsupermodel pmh0_robe3010 pmh0', text)
        self.assertNotIn('rbicep_g', text)
        self.assertNotIn('lforearm_g', text)
        self.assertIn('node dummy rootdummy\n  parent pmh0_robe3010', text)
        self.assertIn('  tverts 4', text)
        self.assertIn('    lbicep_g 0.6000  torso_g 0.4000', text)
        self.assertEqual(robe.gates(vertices, faces, ['torso_g', 'lbicep_g'], matrix, nodes), [])

    def test_faces_over_a_skin_nodes_limit_go_to_more_nodes_each_with_its_own_vertices_and_weights(self):
        nodes, bind = arms()
        frames = robe.rest(nodes, bind, {'l': np.array([-0.4, 0.0, -0.9165]), 'r': np.array([0.4, 0.0, -0.9165])})
        vertices = np.array([[0.0, 0.0, 1.3], [0.1, 0.0, 1.3], [0.0, 0.1, 1.3], [0.5, 0.0, 1.0], [0.6, 0.0, 1.0], [0.5, 0.1, 1.0]])
        faces = np.array([[0, 1, 2], [3, 4, 5]])
        uvs = np.array([[[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]], [[0.5, 0.5], [0.6, 0.5], [0.5, 0.6]]])
        matrix = np.array([[1.0, 0.0]] * 3 + [[0.0, 1.0]] * 3)
        most, robe.SKIN_FACES = robe.SKIN_FACES, 1
        try:
            self.assertEqual(robe.skin_pieces(2), [(0, 1), (1, 2)])
            text = robe.model_text('pmh0_robe3010', 'pmh0', nodes, 'pmh0', frames, vertices, faces, uvs, ['torso_g', 'lbicep_g'], matrix)
        finally:
            robe.SKIN_FACES = most
        self.assertEqual(robe.skin_pieces(30000), [(0, 15000), (15000, 30000)])
        self.assertIn('node skin pmh0_robe3010g\n', text)
        second = text[text.index('node skin pmh0_robe3010g2\n'):]
        self.assertIn('  verts 3\n    0.500000 0.000000 1.000000', second)
        self.assertIn('  faces 1\n    0 1 2 1 0 2 1 0', second)
        self.assertIn('  weights 3\n    lbicep_g 1.0000', second)
        self.assertEqual(text.count('endnode'), text.count('\nnode '))

    def test_the_model_tools_warnings_and_errors_fail_the_build_and_its_notes_do_not(self):
        report = {'checks': [{'check': 'triangle_limit', 'node': 'a_g', 'severity': 'warning', 'message': 'C:/x/a.mdl: node has 30000 faces'},
                             {'check': 'skin_summary', 'node': 'a_g', 'severity': 'info', 'message': 'skin'}]}
        calls = []

        def run(command):
            calls.append(command)
            return type('Done', (), {'stdout': 'C:/x/a.mdl\n' + __import__('json').dumps(report), 'stderr': ''})()
        failures = robe.model_failures(__import__('pathlib').PurePosixPath('C:/x/a.mdl'), tool={'path': 'cleanmodels'}, run=run)
        self.assertEqual(failures, ['triangle_limit (a_g): a.mdl: node has 30000 faces'])
        self.assertEqual(calls[0][:4], ['cleanmodels', 'check', '--json', '--supermodel-dir'])

    def test_a_rest_frame_round_trips_through_its_axis_and_angle(self):
        rotation = turned([0.3, -0.5, 0.8], 1.1)
        axis = robe.axis_angle(rotation)
        np.testing.assert_allclose(turned(axis[:3], axis[3]), rotation, atol=1e-12)
        np.testing.assert_allclose(robe.axis_angle(np.eye(3)), 0.0)

    def test_gates_name_a_neck_bone_too_many_bones_and_unbound_vertices(self):
        nodes, _ = arms()
        nodes['neck_g'] = {'parent': 'torso_g'}
        matrix = np.array([[0.2, 0.2, 0.2, 0.2, 0.2], [0.0, 0.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0, 0.0]])
        failures = robe.gates(np.zeros((3, 3)), np.array([[0, 1, 2]]), ['torso_g', 'neck_g', 'lbicep_g', 'rbicep_g', 'tail'], matrix, nodes)
        self.assertTrue(any('more than 4' in text for text in failures))
        self.assertTrue(any('follow no bone' in text for text in failures))
        self.assertTrue(any(text.startswith('tail:') for text in failures))
        self.assertTrue(any(text.startswith('neck_g: a robe') for text in failures))


class DeformTest(unittest.TestCase):
    def test_at_rest_the_skin_stays_and_a_turned_bone_carries_what_follows_it(self):
        nodes, bind = arms()
        frames = robe.rest(nodes, bind, {'l': np.array([-0.4, 0.0, -0.9165]), 'r': np.array([0.4, 0.0, -0.9165])})
        vertices = np.array([[-0.3, 0.0, 1.3], [0.0, 0.0, 1.3]])
        matrix = np.array([[1.0, 0.0], [0.0, 1.0]])
        bones = ['lbicep_g', 'torso_g']
        np.testing.assert_allclose(robe.deform(vertices, bones, matrix, frames, frames), vertices)
        posed = dict(frames)
        shoulder = frames['lbicep_g'][:3, 3]
        lift = frame(shoulder, turned([0.0, 1.0, 0.0], 0.5)) @ frame(-shoulder)
        posed['lbicep_g'] = lift @ frames['lbicep_g']
        out = robe.deform(vertices, bones, matrix, frames, posed)
        np.testing.assert_allclose(out[0], (lift @ np.r_[vertices[0], 1.0])[:3])
        np.testing.assert_allclose(out[1], vertices[1])

    def test_the_robe_nodes_rebuild_the_rest_frames_where_no_clip_keys_them(self):
        from tools.phenomorpher.phenomorpher.engine import native_motion
        nodes, bind = arms()
        frames = robe.rest(nodes, bind, {'l': np.array([-0.4, 0.0, -0.9165]), 'r': np.array([0.4, 0.0, -0.9165])})
        sampled = native_motion.sample(robe.robe_nodes(nodes, frames, 'pmh0'))
        for name in nodes:
            np.testing.assert_allclose(sampled[name], frames[name], atol=1e-9)


class CoatTest(unittest.TestCase):
    def body(self):
        return {'rootdummy': frame([0.0, 0.02, 1.2072]), 'lthigh_g': frame([-0.1, 0.0, 1.02]), 'rthigh_g': frame([0.1, 0.0, 1.02])}

    def test_rest_frames_hang_the_flaps_from_the_waist_unturned_without_idle_keys(self):
        frames = robe.coat_rest(self.body(), {})
        self.assertTrue(np.allclose(frames['coat_root'], self.body()['rootdummy']))
        self.assertTrue(np.allclose(frames['coat_fl1'][:3, 3], [-0.15, 0.02 + 0.043, 1.2072]))
        self.assertTrue(np.allclose(frames['coat_br1'][:3, 3], [0.12, 0.02 - 0.104, 1.2072]))
        self.assertAlmostEqual(frames['coat_fl1a'][2, 3], 1.2072 - 0.2056)
        self.assertAlmostEqual(frames['coat_fl2'][2, 3], 1.2072 - 0.2056 - 0.39)
        self.assertEqual(set(robe.coat_nodes()), set(frames))

    def test_rest_frames_are_bound_as_the_idle_keys_turn_them(self):
        quarter = [0.0, 0.0, np.sin(np.pi / 8), np.cos(np.pi / 8)]  # a quarter turn about z
        frames = robe.coat_rest(self.body(), {'coat_root': quarter})
        self.assertTrue(np.allclose(frames['coat_root'][:3, :3], turned([0, 0, 1], np.pi / 4)))

    def test_below_the_waist_the_jacket_goes_to_its_corner_flap_and_sleeves_keep_their_arm(self):
        frames = {**self.body(), **robe.coat_rest(self.body(), {})}
        points = np.array([[-0.15, 0.1, 1.0], [0.15, -0.1, 0.9], [0.0, 0.0, 1.5], [-0.3, 0.0, 0.95]])
        bones = ['torso_g', 'pelvis_g', 'lforearm_g']
        matrix = np.array([[0.4, 0.6, 0.0], [0.5, 0.5, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
        names, out = robe.coat_weights(points, bones, matrix, frames)
        row = lambda i: {bone: w for bone, w in zip(names, out[i]) if w > 0}
        self.assertEqual(set(row(0)), {'coat_fl1', 'coat_fl1a'})  # front left, at its first knee
        self.assertEqual(row(1), {'coat_br1a': 1.0})  # back right, below its first knee: the back rides its flap too
        self.assertEqual(row(2), {'torso_g': 1.0})  # above the waist
        self.assertEqual(row(3), {'lforearm_g': 1.0})  # a cuff hanging by the hip
        self.assertEqual(row(0).get('pelvis_g', 0.0), 0.0)  # the front's pelvis share went to the torso
        self.assertTrue(np.allclose(out.sum(axis=1), 1.0))

    def test_above_its_flaps_the_back_hangs_from_the_pelvis_not_the_thighs(self):
        frames = {**self.body(), **robe.coat_rest(self.body(), {})}
        names, out = robe.coat_weights(np.array([[0.15, -0.1, 1.27]]), ['torso_g', 'lthigh_g'], np.array([[0.6, 0.4]]), frames)
        self.assertEqual({bone: w for bone, w in zip(names, out[0]) if w > 0}, {'torso_g': 0.6, 'pelvis_g': 0.4})

    def test_the_coat_animations_are_the_first_chain_model_with_a_coat_model(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'a_ba_coat.mdl').write_bytes(b'')
            self.assertEqual(robe.coat_model(['pfh0', 'srn_fa_h0', 'a_fa', 'a_ba'], [folder]), 'a_ba_coat')
            (Path(folder) / 'a_fa_coat.mdl').write_bytes(b'')
            self.assertEqual(robe.coat_model(['pfh0', 'srn_fa_h0', 'a_fa', 'a_ba'], [folder]), 'a_fa_coat')
            with self.assertRaises(ValueError):
                robe.coat_model(['pmd0', 'a_da'], [folder])
            # our own models' coats are our published overlays, never the base game's (srn_srn_an_df_coat, 2026-12-11)
            (Path(folder) / 'srn_an_df_coat.mdl').write_bytes(b'')
            self.assertEqual(robe.coat_model(['pfd0', 'srn_an_df', 'a_fa', 'a_ba'], [folder]), 'a_fa_coat')
            with self.assertRaises(ValueError):
                robe.coat_model(['pmd0', 'SRN_an_df', 'a_da'], [folder])

    def test_our_own_animation_models_each_get_a_coat_overlay_chained_onto_the_stock_coat(self):
        self.assertEqual(robe.coat_supermodels(['pmh0', 'a_ba', 'a_ba_casts'], 'a_ba_coat'),
                         ('srn_ba_coat', {'srn_ba_coat': ('a_ba', 'a_ba_coat')}))
        self.assertEqual(robe.coat_supermodels(['pfh0', 'srn_fa_h0', 'a_fa', 'a_ba'], 'a_fa_coat'),
                         ('srn_fa_h0_coat', {'srn_fa_h0_coat': ('srn_fa_h0', 'srn_fa_coat'), 'srn_fa_coat': ('a_fa', 'a_fa_coat')}))
        self.assertEqual(robe.coat_supermodels(['pmd0', 'srn_x', 'srn_an_dm', 'a_ba'], 'a_ba_coat'),
                         ('srn_x_coat', {'srn_x_coat': ('srn_x', 'srn_an_dm_coat'), 'srn_an_dm_coat': ('srn_an_dm', 'srn_ba_coat'),
                                         'srn_ba_coat': ('a_ba', 'a_ba_coat')}))
        with self.assertRaises(ValueError):
            robe.overlay_name('srn_a_long_model')

    def test_an_overlay_is_written_once_with_every_clip_any_body_plays_from_it(self):
        from unittest import mock
        text = lambda name, overlay: '\n'.join([f'newmodel {name}', 'skeleton'] + [f'newanim {clip} {name}\n  keys {keys}\ndoneanim {clip} {name}'
                                                                                  for clip, keys in sorted(overlay['clips'].items())] + [f'donemodel {name}']) + '\n'
        plays = {'human': {'srn_ba_coat': {'clips': {'walk': 1, 'run': 2, 'sit': 3}}},
                 'dwarf': {'srn_ba_coat': {'clips': {'walk': 1}}, 'srn_an_dm_coat': {'clips': {'run': 9}}}}
        with mock.patch.object(robe, 'animated', lambda body, *_: {'overlays': plays[body]}), mock.patch.object(robe, 'overlay_text', text):
            one = robe.overlays(None, (), ['human'])
            self.assertEqual(one, {'srn_ba_coat': text('srn_ba_coat', plays['human']['srn_ba_coat'])})  # one body: as written alone
            both = robe.overlays(None, (), ['dwarf', 'human'])
            self.assertEqual(both['srn_ba_coat'], one['srn_ba_coat'])  # the dwarf's fewer clips take nothing away
            self.assertEqual(both['srn_an_dm_coat'], text('srn_an_dm_coat', plays['dwarf']['srn_an_dm_coat']))
            plays['dwarf']['srn_ba_coat']['clips']['walk'] = 5  # a clip two bodies key differently is refused
            with self.assertRaisesRegex(ValueError, 'clip walk'):
                robe.overlays(None, (), ['dwarf', 'human'])

    def test_coat_bones_are_written_as_hidden_meshes_spelled_as_the_base_game_does(self):
        from tools.phenomorpher.phenomorpher.engine import anim_library
        self.assertEqual([robe.nwn_name(b) for b in ('coat_fl1a', 'coat_br2', 'coat_root', 'torso_g')],
                         ['coat_FL1a', 'coat_BR2', 'coat_root', 'torso_g'])
        nodes = {'pfh0': {'parent': None}, 'rootdummy': {'parent': 'pfh0'}, **robe.coat_nodes()}
        frames = {'pfh0': np.eye(4), 'rootdummy': frame([0, 0, 1.2]), **robe.coat_rest({'rootdummy': frame([0, 0, 1.2]),
                                                                                     'lthigh_g': frame([-0.1, 0, 1.0])}, {})}
        text = robe.model_text('pfh0_robe3010', 'srn_fa_h0_coat', nodes, 'pfh0', frames, np.array([[0, 0, 1.0], [1, 0, 1.0], [0, 1, 1.0]]),
                               np.array([[0, 1, 2]]), np.zeros((1, 3, 2)), ['coat_fl1a'], np.ones((3, 1)))
        self.assertIn('node trimesh coat_FL1a', text)
        self.assertIn('node trimesh coat_FL1\n  parent coat_root', text)
        self.assertIn('    coat_FL1a 1.0000', text)
        self.assertIn('  render 0', text)
        self.assertIn('coat_fl1a', anim_library.load_model(None, text.encode('cp1252'))['nodes'])

    def test_a_shoulder_blend_rides_the_helper_that_turns_half_the_arm(self):
        from scipy.spatial.transform import Rotation
        bones, matrix = robe.shoulder_weights(['torso_g', 'lbicep_g', 'lforearm_g'],
                                              np.array([[0.5, 0.5, 0.0], [0.75, 0.25, 0.0], [0.0, 0.6, 0.4], [1.0, 0.0, 0.0]]))
        row = lambda i: {bone: round(w, 6) for bone, w in zip(bones, matrix[i]) if w > 0}
        self.assertEqual(row(0), {'srn_lshoulder': 1.0})
        self.assertEqual(row(1), {'torso_g': 0.5, 'srn_lshoulder': 0.5})
        self.assertEqual(row(2), {'lbicep_g': 0.6, 'lforearm_g': 0.4})  # no torso: left alone
        self.assertEqual(row(3), {'torso_g': 1.0})
        self.assertNotIn('srn_rshoulder', bones)
        raised = Rotation.from_euler('y', 120 + robe.ARM_REST, degrees=True).as_quat()
        clip = {'nodes': {'lbicep_g': {'controls': {20: {'times': np.array([0.0]), 'values': np.array([raised])}}}}}
        rows = robe.helper_rows(clip)
        half = Rotation.from_quat(rows['srn_lshoulder']['controls'][20]['values'][0])
        self.assertAlmostEqual(np.degrees(half.magnitude()), 60.0)  # half the turn away from the jackets' arm rest
        held = Rotation.from_quat(rows['srn_rshoulder']['controls'][20]['values'][0])  # the right arm not keyed: at the body's rest
        self.assertAlmostEqual(held.as_euler('xyz', degrees=True)[1], robe.ARM_REST / 2)
        twisted = Rotation.from_rotvec(robe.arm_turn('l').apply([0.0, 0.0, -1.0]) * np.radians(80)) * robe.arm_turn('l')
        clip = {'nodes': {'lbicep_g': {'controls': {20: {'times': np.array([0.0]), 'values': np.array([twisted.as_quat()])}}}}}
        quiet = Rotation.from_quat(robe.helper_rows(clip)['srn_lshoulder']['controls'][20]['values'][0])
        self.assertLess(np.degrees(quiet.magnitude()), 1e-6)  # a twist along the arm leaves the shoulder be
        frames = robe.helper_rest({'torso_g': frame([0, 0, 1.2]), 'lbicep_g': frame([-0.15, 0, 1.5]), 'rbicep_g': frame([0.15, 0, 1.5])})
        np.testing.assert_allclose(frames['srn_lshoulder'][:3, 3], [-0.15, 0, 1.5])
        np.testing.assert_allclose(frames['srn_lshoulder'][:3, :3], np.eye(3))

    def test_a_hem_is_set_outside_open_trousers_all_round(self):
        # an open tube, radius 0.1 about x = 0.3, from z 0.5 to 0.9: a cargo leg with no ends
        turn = np.linspace(0, 2 * np.pi, 33)[:-1]
        ring = lambda z: np.stack([0.3 + 0.1 * np.cos(turn), 0.1 * np.sin(turn), np.full(32, z)], axis=1)
        tube = np.concatenate([ring(0.5), ring(0.9)])
        faces = np.array([f for i in range(32) for f in ([i, (i + 1) % 32, 32 + i], [(i + 1) % 32, 32 + (i + 1) % 32, 32 + i])])
        parts = {'legl': (tube, faces)}
        hem = np.array([[0.35, 0.0, 0.7], [0.45, 0.0, 0.7], [0.35, 0.0, 1.2], [-0.2, 0.0, 0.7], [0.39, 0.0, 0.7]])
        out, count = robe.pushed_round(hem, parts, ['legl'], 0.01, [0.0, 0.0, 1.0], [True, True, True, True, False])
        self.assertEqual(count, 1)
        self.assertAlmostEqual(out[0, 0], 0.41, delta=0.002)  # in the leg's reach: set out past it
        np.testing.assert_allclose(out[0, 1:], hem[0, 1:])  # outward only, at its height
        np.testing.assert_allclose(out[1:], hem[1:])  # outside, above it, round where it does not reach, or not chosen

    def test_a_texture_bake_s_reads_are_kept_for_the_next_build_of_the_same_sources(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            colours, raw = folder / 'colours.npz', folder / 'raw.glb'
            colours.write_bytes(b'colours'), raw.write_bytes(b'raw')
            vertices, faces = np.eye(3), np.array([[0, 1, 2]])
            calls = []

            def made(cache):
                baked = robe.Baked(cache, vertices, faces, colours, raw, 'xatlas', 2048)
                baked._source = lambda name: (lambda points: calls.append(name) or (np.full((len(points), 3), 0.5), np.zeros(len(points), bool)))
                baked.held.setdefault('mapping', np.arange(3))  # a layout, as `texture.laid_out` gives one
                return baked

            first = made(folder / 'cache')
            values, _ = first.reader('colour')(np.zeros((4, 3)))
            first.save()
            again = made(folder / 'cache')
            kept, missed = again.reader('colour')(np.zeros((4, 3)))
            self.assertEqual(calls, ['colour'])  # read once, kept for the second build
            np.testing.assert_allclose(kept, values)
            self.assertFalse(missed.any())
            with self.assertRaises(ValueError):
                again.reader('colour')(np.zeros((5, 3)))  # another layout's texels: not this bake's reads
            raw.write_bytes(b'raw changed')
            self.assertNotEqual(made(folder / 'cache').path, again.path)  # a source changed: another entry

    def test_a_back_is_set_past_an_open_seat_seen_from_behind(self):
        # an open plate 20 cm behind the hips: the trousers' seat, crouching
        plate = np.array([[-0.1, -0.2, 0.9], [0.1, -0.2, 0.9], [0.1, -0.2, 1.1], [-0.1, -0.2, 1.1]])
        parts = {'pelvis': (plate, np.array([[0, 1, 2], [0, 2, 3]]))}
        back = np.array([[0.0, -0.18, 1.0], [-0.05, -0.3, 1.0], [0.5, -0.15, 1.0], [0.05, -0.15, 0.95], [0.0, 0.2, 1.0],
                         [-0.05, -0.1, 1.0], [0.08, -0.05, 1.0]])
        out, count = robe.pushed_along(back, parts, ['pelvis'], 0.01, [0.0, -1.0, 0.0], [True, True, True, False, True, True, True])
        self.assertEqual(count, 2)
        np.testing.assert_allclose(out[0], [0.0, -0.21, 1.0], atol=1e-9)  # set out behind it, straight back
        np.testing.assert_allclose(out[6], [0.08, -0.05 - robe.ALONG_MOST, 1.0], atol=1e-9)  # by `ALONG_MOST` at most
        # already behind it, beside it, not chosen, or hidden behind the jacket's own cover there: leaning forward
        # crouching, the upper back lies ahead of the seat behind the lower back, not covering it
        np.testing.assert_allclose(out[1:6], back[1:6])

    def test_a_lining_behind_the_shell_does_not_hide_the_shell_in_the_seat(self):
        plate = np.array([[-0.1, -0.2, 0.9], [0.1, -0.2, 0.9], [0.1, -0.2, 1.1], [-0.1, -0.2, 1.1]])
        parts = {'pelvis': (plate, np.array([[0, 1, 2], [0, 2, 3]]))}
        corners = np.array([[-0.01, 0.0, 0.99], [0.01, 0.0, 0.99], [0.0, 0.0, 1.01]])
        shell, lining = corners + [0.0, -0.18, 0.0], corners + [0.0, -0.25, 0.0]
        vertices = np.concatenate([shell, lining])
        faces = np.array([[0, 1, 2], [3, 5, 4]])  # the shell looks out behind, the lining, past the seat, looks in
        out, count = robe.pushed_along(vertices, parts, ['pelvis'], 0.01, [0.0, -1.0, 0.0], np.ones(6, bool), faces)
        self.assertGreater(count, 0)
        np.testing.assert_allclose(out[:3, 1], -0.21, atol=1e-9)  # the shell, seen from behind, set past the seat
        np.testing.assert_allclose(out[3:], lining)  # the lining, never seen from behind, left

    def test_shoulder_weights_even_out_over_the_surface_near_the_joint_only(self):
        # a strip of vertices along x: torso, arm, torso, arm... near the left shoulder, then far away
        vertices = np.array([[-0.2 + 0.02 * i, 0.0, 1.4] for i in range(10)] + [[0.0, 0.0, 0.5], [0.02, 0.0, 0.5], [0.04, 0.0, 0.5]])
        faces = np.array([[i, i + 1, i + 1] for i in range(9)] + [[10, 11, 12]])
        bones = ['torso_g', 'lbicep_g', 'coat_fl1', 'pelvis_g', 'lthigh_g', 'rthigh_g']
        matrix = np.zeros((13, 6))
        matrix[:10:2, 0] = 1.0
        matrix[1:10:2, 1] = 1.0
        matrix[9, :2], matrix[9, 2] = 0.5, 0.0  # one vertex shares torso and arm half and half
        matrix[3] = [0.3, 0.3, 0.4, 0.0, 0.0, 0.0]  # and one rides a coat flap too
        matrix[10:, 3] = [1.0, 0.5, 0.25]
        matrix[11:, 4:] = [[0.25, 0.25], [0.25, 0.5]]
        frames = {'lbicep_g': np.eye(4), 'rbicep_g': np.eye(4)}
        frames['lbicep_g'][:3, 3], frames['rbicep_g'][:3, 3] = [-0.1, 0.0, 1.4], [5.0, 0.0, 1.4]
        out = robe.smooth_shoulders(vertices, faces, bones, matrix, frames)
        self.assertLess(np.ptp(out[2:8, 1]), np.ptp(matrix[2:8, 1]) / 4)  # evened along the strip
        self.assertAlmostEqual(out[3, 2], 0.4)  # the flap's share stays
        np.testing.assert_allclose(out[10:], matrix[10:])  # far from the shoulders, as it was
        np.testing.assert_allclose(out.sum(axis=1), 1.0)
        self.assertTrue(((out > 0).sum(axis=1) <= robe.INFLUENCES).all())

    def test_front_flaps_swing_with_their_thighs_and_back_flaps_only_spread(self):
        from scipy.spatial.transform import Rotation
        self.assertEqual(robe.stock_overlay_name('a_fa_coat'), 'srn_fa_coat')
        lift = Rotation.from_euler('x', [0, 60], degrees=True)  # the left thigh lifted forward
        spread = Rotation.from_euler('y', [0, 30], degrees=True)  # the right thigh out to its side
        twist = Rotation.from_rotvec([[0, 0, 0], [0, 0, np.radians(70)]])  # with a twist along the left one
        clip = {'nodes': {'lthigh_g': {'controls': {20: {'times': np.array([0.0, 1.0]), 'values': (lift * twist).as_quat()}}},
                          'rthigh_g': {'controls': {20: {'times': np.array([0.0, 1.0]), 'values': spread.as_quat()}}}}}
        rows = robe.thigh_rows(clip)
        turn = lambda bone: Rotation.from_quat(rows[bone]['controls'][20]['values'][-1])
        self.assertAlmostEqual(np.degrees(turn('coat_fl1').magnitude()), 60 * robe.FLAP_FRONT)  # its lift, not its twist
        self.assertLess(np.degrees(turn('coat_bl1').magnitude()), 1e-6)  # the back does not lift with it
        self.assertAlmostEqual(np.degrees(turn('coat_br1').magnitude()), 30 * robe.FLAP_BACK)  # but spreads
        self.assertAlmostEqual(np.degrees(turn('coat_fr1').magnitude()), 30 * robe.FLAP_FRONT)
        self.assertLess(turn('coat_fl1a').magnitude() + turn('coat_root').magnitude(), 1e-9)
        crouch = Rotation.from_euler('y', [0, 10], degrees=True) * Rotation.from_euler('x', [0, 88], degrees=True)
        clip['nodes']['rthigh_g']['controls'][20]['values'] = crouch.as_quat()  # thigh level, spread a little
        rows = robe.thigh_rows(clip)
        self.assertLess(np.degrees(turn('coat_br1').magnitude()), 10 * robe.FLAP_BACK + 1e-6)  # not toward 90
        trailing = Rotation.from_euler('x', [0, -40], degrees=True)  # the thigh swung back, running
        clip['nodes']['rthigh_g']['controls'][20]['values'] = trailing.as_quat()
        rows = robe.thigh_rows(clip)
        np.testing.assert_allclose(turn('coat_br1').as_rotvec(), [np.radians(-40 * robe.FLAP_BACK), 0, 0], atol=1e-9)

    def test_sheet_only_uses_shoulder_helpers_without_flaps_and_never_skips_a_pose(self):
        import tempfile
        from pathlib import Path
        from unittest import mock
        from tools.armorkit import view

        nodes = {name: {'parent': None if name == 'pmh0' else 'pmh0', 'controls': {}}
                 for name in ('pmh0', 'torso_g', 'lbicep_g', 'lforearm_g', 'lhand_g')}
        clips = {name: {'length': 1., 'nodes': {}} for name, _ in robe.REVIEW}
        models = {'pmh0': {'nodes': nodes, 'clips': clips}}
        plays = {'body': (models, {name: {'owner': 'pmh0'} for name in clips}),
                 'clips': {name: ('overlay', data) for name, data in clips.items()}}
        frames = {'frame__' + name: np.eye(4) for name in (*nodes, *robe.HELPERS)}
        with (tempfile.TemporaryDirectory() as tmp, mock.patch.object(robe, 'animated', return_value=plays),
              mock.patch.object(robe.measure, 'body', return_value=({}, {'bicepl': None, 'forer': None})),
              mock.patch.object(robe, 'stretch') as stretch,
              mock.patch.object(view, 'render', return_value=np.zeros((2, 2, 3), np.uint8)) as render,
              mock.patch.object(view, 'sheet') as sheet):
            np.savez(Path(tmp) / 'robe.npz', v=np.eye(3), f=[[0, 1, 2]], matrix=np.ones((3, 1)),
                     bones=['srn_lshoulder'], **frames)
            review = robe.review(tmp, 'body', [], sheet='poses.png', sheet_only=True)
            stretch.assert_not_called()
            self.assertEqual(len(review['inside']), 9)
            self.assertEqual(render.call_count, 18)
            self.assertEqual(set(render.call_args.args[0]), {'jacket'})
            sheet.assert_called_once()
            del plays['clips']['walk']
            with self.assertRaisesRegex(ValueError, 'walk'):
                robe.review(tmp, 'body', [], sheet='poses.png', sheet_only=True)
            sheet.assert_called_once()

    def test_an_overlay_plays_its_model_s_clip_with_the_flaps_and_helpers_and_reads_back(self):
        from tools.phenomorpher.phenomorpher.engine import anim_library
        quarter = [0.0, 0.0, np.sin(np.pi / 8), np.cos(np.pi / 8)]
        key = lambda *values: {'times': np.arange(len(values), dtype=float), 'values': np.array(values, float)}
        clip = {'length': 2.0, 'transition': 0.5, 'animroot': 'rootdummy', 'events': [[0.3, 'snd_footstep']], 'nodes': {
            'srn_an_dm': {'controls': {}}, 'rootdummy': {'controls': {8: key([0.0, 0.1, 0.8])}},
            'torso_g': {'controls': {20: key(quarter, [0.0, 0.0, 0.0, 1.0])}}}}
        played = robe.overlay_clip('srn_an_dm', clip)
        self.assertEqual(set(played['nodes']), {'srn_an_dm_coat', 'rootdummy', 'torso_g', 'srn_lshoulder', 'srn_rshoulder', *robe.coat_nodes()})
        self.assertIs(played['nodes']['torso_g'], clip['nodes']['torso_g'])  # the body's own keys
        rest = {'srn_an_dm': {'parent': None, 'controls': {}}, 'rootdummy': {'parent': 'srn_an_dm', 'controls': {8: key([0.0, 0.0, 0.8])}},
                'torso_g': {'parent': 'rootdummy', 'controls': {}}, 'cloak_g': {'parent': 'torso_g', 'controls': {}}}
        played['nodes']['cloak_g'] = {'controls': {20: key(quarter)}}  # a row the client must not be given
        text = robe.overlay_text('srn_an_dm_coat', {'parent': 'a_ba_coat', 'model': 'srn_an_dm', 'nodes': rest, 'clips': {'walk': played}})
        self.assertIn('0 0 0 1 0.785398', text)
        self.assertIn('  event 0.3 snd_footstep', text)
        read = anim_library.load_model(None, text.encode('cp1252'))
        self.assertEqual(read['parent'], 'a_ba_coat')
        walk = read['clips']['walk']
        self.assertEqual(walk['events'], [[0.3, 'snd_footstep']])
        self.assertTrue({'rootdummy', 'torso_g', 'coat_fl1', 'srn_lshoulder'} <= set(walk['nodes']))
        self.assertNotIn('cloak_g', walk['nodes'])  # with every row of the model the client played none of the clip
        self.assertIn('cloak_g', read['nodes'])  # though the model keeps its skeleton
        self.assertEqual(read['nodes']['coat_fl1']['parent'], 'coat_root')
        self.assertEqual(read['nodes']['rootdummy']['parent'], 'srn_an_dm_coat')


class CuffsAndSleevesTest(unittest.TestCase):
    def test_a_cuff_off_the_arm_is_set_on_its_line_past_the_wrist(self):
        from tools.armorkit.test_split import tube
        # the left sleeve a tube along x from the shoulder joint, its cuff 10 cm off the arm's line and 10 cm past the wrist
        v, f, _ = tube((0.0, 0.1, 0.0), (1.1, 0.1, 0.0), 0.05)
        region = np.full(len(v), robe.SLEEVE['l'])
        there = {'shoulderl': np.zeros(3), 'wristl': np.array([1.0, 0, 0]), 'shoulderr': np.zeros(3), 'wristr': np.array([-1.0, 0, 0])}
        out, moved = robe.centred_cuffs(v, f, region, there, np.stack([np.ones(len(v)), np.zeros(len(v))]))
        self.assertEqual(set(moved), {'l'})
        cuff = robe.cuff_rim(out, f, region == robe.SLEEVE['l'], there['wristl'])
        np.testing.assert_allclose(out[cuff].mean(axis=0), [1.0 + robe.CUFF_PAST, 0, 0], atol=1e-9)
        top = np.abs(v[:, 0]) < 1e-9
        np.testing.assert_allclose(out[top], v[top])  # nothing moves at the shoulder

    def test_the_sleeves_take_their_commonest_cloth_and_the_body_keeps_its_own(self):
        from tools.armorkit import export, texture
        uv = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
        faces = np.array([[0, 1, 2], [0, 2, 3]])  # a sleeve's face and the body's
        owner, _ = texture.raster(uv, faces, 16)
        cloth1, cloth2, metal = export.LAYERS['cloth1'], export.LAYERS['cloth2'], export.LAYERS['metal2']
        layers = np.where(owner == 0, cloth1, cloth2)
        band = (owner == 0) & (np.arange(16)[:, None] % 4 == 0)  # a band of the sleeve in the second cloth
        layers[band] = cloth2
        layers[(owner == 0) & (np.arange(16)[None, :] == 15)] = metal  # and a snap of metal, left alone
        shades = np.where(band, 60, 120)
        (out_shades, out_layers), count = robe.plain_sleeves((shades, layers), uv, faces, [True, False], 16)
        self.assertEqual(count, int((band & (layers == cloth2)).sum()))
        self.assertTrue((out_layers[owner == 0][layers[owner == 0] != metal] == cloth1).all())
        self.assertTrue((out_layers[owner == 1] == cloth2).all())
        self.assertTrue((out_layers[layers == metal] == metal).all())
        self.assertTrue((out_shades[band & (layers == cloth2)] == 120).all())  # moved to the sleeve's shade

    def test_a_band_running_on_from_a_sleeve_goes_with_it_and_a_patch_apart_stays(self):
        from tools.armorkit import export, texture
        # four faces, each in its own corner of the layout: a sleeve's, the band run on past it, the body's cloth, a flap
        corners = [(0.0, 0.0), (0.5, 0.0), (0.0, 0.5), (0.5, 0.5)]
        uv = np.array([(x + dx, y + dy) for x, y in corners for dx, dy in ((0.02, 0.02), (0.48, 0.02), (0.02, 0.48))])
        faces = np.arange(12).reshape(4, 3)
        welded = np.array([[0, 1, 2], [2, 1, 3], [2, 3, 4], [4, 3, 5]])  # in a row, each meeting the next
        owner, _ = texture.raster(uv, faces, 32)
        cloth1, cloth2 = export.LAYERS['cloth1'], export.LAYERS['cloth2']
        layers = np.where(np.isin(owner, [0, 2]), cloth1, cloth2)
        (_, out), _ = robe.plain_sleeves((np.full(owner.shape, 100), layers), uv, faces, [True, False, False, False], 32, welded)
        self.assertTrue((out[owner == 1] == cloth1).all())
        self.assertTrue((out[owner == 3] == cloth2).all())


class BridgedSleevesTest(unittest.TestCase):
    def setUp(self):
        # a tube along x from -2 to 2: beyond 1.5 either way a sleeve, the rest above the armpits; the torso's sides at
        # x = -0.49 and 0.49, so the seams stand at -0.5 and 0.5
        body = np.array([[-0.49, 0.0], [0.49, 0.0]])
        self.lines = {side: {'rings': [(0.0, np.zeros((1, 2)), body, 0.0)]} for side in 'lr'}
        self.saved = robe.regions, robe.CAP_SIDE
        robe.regions = lambda vertices, faces, lines: np.select(
            [np.asarray(vertices)[:, 0] > 1.5, np.asarray(vertices)[:, 0] < -1.5], [robe.SLEEVE['r'], robe.SLEEVE['l']], robe.HIGH)
        robe.CAP_SIDE = 0.01

    def tearDown(self):
        robe.regions, robe.CAP_SIDE = self.saved

    def test_a_band_of_plain_faces_joins_each_sleeve_to_the_body_where_the_surface_between_was_left_out(self):
        from .test_split import open_edges, tube
        v, f, _ = tube((-2, 0, 0), (2, 0, 0), 0.3, around=24, along=40)
        ends = len(open_edges(f))
        v, f, part = robe.sleeve_parts(v, f, self.lines, 0.25)
        kept = part != robe.BRIDGE_PART
        v, f = robe._compact(v, f[kept])
        part = part[kept]
        middle = v[f].mean(axis=1)[:, 0]
        self.assertTrue((np.abs(middle[part == -1]) < 0.5).all())
        self.assertTrue((middle[part == robe.SLEEVE['r']] > 0.75).all() and (middle[part == robe.SLEEVE['l']] < -0.75).all())
        band = robe.bridge(v, f, part, self.lines, 0.25)
        whole = np.concatenate([f, band])
        # closed again but at the tube's ends, each edge run once each way: wound as the tube
        self.assertEqual(len(open_edges(whole)), ends)
        directed = np.concatenate([whole[:, [0, 1]], whole[:, [1, 2]], whole[:, [2, 0]]])
        self.assertEqual(len(np.unique(directed, axis=0)), len(directed))
        corners = v[band]
        normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        out = corners.mean(axis=1) * [0.0, 1.0, 1.0]
        self.assertTrue(((normal * out).sum(axis=1) > 0).all())  # out from the tube's line
        np.testing.assert_allclose(np.sort(np.unique(np.round(np.abs(corners[:, :, 0]), 6))), [0.5, 0.75])


if __name__ == '__main__':
    unittest.main()
