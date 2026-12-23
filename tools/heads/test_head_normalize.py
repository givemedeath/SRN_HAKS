import json
import struct
import tempfile
import unittest
from pathlib import Path

import numpy as np

import head_normalize as hn
from plt_repair import read_plt

ROOT = Path(__file__).resolve().parents[2]
NAME = 'pfo0_head014'
PLAN = ROOT / 'docs/heads/library-review-v1/normalization.json'
IDENTITY = {'rotation': np.eye(3).tolist(), 'scale': 1, 'translation': [0, 0, 0]}


def turned(degrees, **extra):
    a = np.radians(degrees); c, s = np.cos(a), np.sin(a)
    return {'rotation': [[c, -s, 0], [s, c, 0], [0, 0, 1]], 'scale': 1.1, 'translation': [.01, -.02, .005], **extra}


def flare(**extra):
    """A ring 10 cm wide at z 0 and 20 cm wide at z -10 cm, with an inner wall."""
    turn = np.linspace(0, 2 * np.pi, 72, endpoint=False); points, normal = [], []
    for z in np.linspace(-.1, .1, 21):
        for radius, side in ((.1 - min(z, 0), 1), (.09 - min(z, 0), -1)):
            points.append(np.c_[radius * np.sin(turn), radius * np.cos(turn), np.full(72, z)])
            normal.append(side * np.c_[np.sin(turn), np.cos(turn), np.zeros(72)])
    spec = {'centre': [0, 0], 'depth': .1, 'inner': .05, 'rim': [-.1] * 24, 'factor': [.6] * 24, **extra}
    return np.concatenate(points), np.concatenate(normal), spec


class Rows(unittest.TestCase):
    def test_refusals(self):
        for change in ({'scale': 3}, {'translation': [0, 0, 1]}, {'translation': [0, 0]}, {'rotation': (np.eye(3) * 2).tolist()},
                       {'rotation': np.diag([1, 1, -1]).tolist()}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                hn.similarity({**IDENTITY, **change})

    def test_plan_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'plan.json'
            path.write_text(json.dumps({'schemaVersion': 1, 'kind': 'SRN-head-normalization', 'heads': [{'head': 'a'}, {'head': 'a'}]}))
            with self.assertRaises(ValueError): hn.rows(path)
            path.write_text(json.dumps({'schemaVersion': 1, 'kind': 'other', 'heads': []}))
            with self.assertRaises(ValueError): hn.rows(path)


class Collar(unittest.TestCase):
    def test_tapers_without_a_shelf_and_keeps_the_walls_apart(self):
        points, normal, spec = flare(); out = hn.collar(points, normal, spec)
        radius = np.linalg.norm(out[:, :2], axis=1).reshape(21, 2, 72)
        self.assertTrue(np.allclose(out[:, 2], points[:, 2])); self.assertTrue(np.allclose(radius[0, 0], .2 * .6))
        self.assertTrue(np.allclose(out[points[:, 2] > .031], points[points[:, 2] > .031]), 'the head above stays')
        self.assertTrue((radius[:, 0] > radius[:, 1]).all(), 'the inner wall stays inside')
        step = np.abs(np.diff(radius[:, 0, 0])); self.assertLess(step.max(), .012, 'no shelf: every centimetre moves about a centimetre or less')

    def test_refuses_bad_tables(self):
        points, normal, spec = flare()
        for change in ({'factor': [.6] * 23}, {'factor': [.3] * 24}, {'depth': .5}, {'factor': [1.2] * 24}):
            with self.subTest(change=change), self.assertRaises(ValueError): hn.collar(points, normal, {**spec, **change})


def neck(**extra):
    """A body neck 6 cm in radius from z -10 to 0 cm, and a rim standing 1.5 cm outside it below z -4 cm."""
    table = {'centre': [0, 0], 'z': -.1, 'step': .01, 'radius': [[.06] * 24] * 11}
    return table, {'over': [.015] * 24, 'top': [-.04] * 24, 'fade': .02, 'inside': .004, **extra}


class Tuck(unittest.TestCase):
    def shell(self, radius):
        turn = np.linspace(0, 2 * np.pi, 72, endpoint=False)
        return np.concatenate([np.c_[radius * np.sin(turn), radius * np.cos(turn), np.full(72, z)] for z in np.linspace(-.1, .05, 31)])

    def test_draws_the_stub_inside_and_keeps_the_rest(self):
        table, spec = neck(); points = self.shell(.074); out = hn.tuck(points, spec, table)
        radius = np.linalg.norm(out[:, :2], axis=1); low, high = points[:, 2] < -.041, points[:, 2] > -.019
        self.assertLess(radius[low].max(), .06); self.assertTrue(np.array_equal(out[high], points[high]))
        self.assertTrue(np.array_equal(out[:, 2], points[:, 2]))

    def test_far_points_stay_and_order_from_the_axis_is_kept(self):
        table, spec = neck(); far = self.shell(.1); self.assertTrue(np.allclose(hn.tuck(far, spec, table), far))
        rows = [np.linalg.norm(hn.tuck(self.shell(r), spec, table)[:72, :2], axis=1).mean() for r in np.linspace(.03, .1, 40)]
        self.assertTrue((np.diff(rows) > 0).all(), 'a point further out stays further out')

    def test_nothing_happens_where_over_is_zero(self):
        table, spec = neck(over=[0.] * 24); points = self.shell(.063)
        self.assertTrue(np.allclose(hn.tuck(points, spec, table), points))

    def test_refuses_bad_tables(self):
        table, spec = neck(); points = self.shell(.07)
        for change in ({'over': [.015] * 23}, {'over': [.06] * 24}, {'fade': .001}, {'inside': .02}):
            with self.subTest(change=change), self.assertRaises(ValueError): hn.tuck(points, {**spec, **change}, table)
        with self.assertRaises(ValueError): hn.tuck(points, spec, {**table, 'radius': [[0.] * 24] * 11})


class Relight(unittest.TestCase):
    def test_turns_only_the_normals_that_point_inward(self):
        points = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [9, 9, 9]], float); faces = np.array([[0, 1, 2], [1, 3, 2]])
        slanted = np.array([.6, 0, .8]); normal = np.array([slanted, [0, 0, -1], slanted, [0, 0, 1], [0, 0, -1]], float)
        out = hn.relight(points, normal, faces)
        self.assertTrue(np.allclose(out[1], [0, 0, 1]), 'a backward normal follows the triangles')
        self.assertTrue(np.array_equal(out[[0, 2, 3, 4]], normal[[0, 2, 3, 4]]), 'the others, and unused vertices, stay')

    def test_back_to_back_sheets_use_their_own_side(self):
        sheet = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], float); points = np.concatenate([sheet, sheet]); faces = np.array([[0, 1, 2], [3, 5, 4]])
        out = hn.relight(points, np.concatenate([np.tile([0, 0, -1.], (3, 1)), np.tile([0, 0, 1.], (3, 1))]), faces)
        self.assertTrue(np.allclose(out[:3], [0, 0, 1])); self.assertTrue(np.allclose(out[3:], [0, 0, -1]))


class Native(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / 'srn_head' / f'{NAME}.mdl'
        if not path.is_file(): raise unittest.SkipTest('published head not present')
        cls.data = path.read_bytes(); cls.node, cls.mesh = hn.mesh_node(cls.data, NAME)

    def test_identity_keeps_positions_and_layout(self):
        out = hn.normalize(self.data, NAME, IDENTITY); mesh = hn.mesh_node(out, NAME)[1]
        self.assertTrue(np.array_equal(mesh['position'], self.mesh['position']))
        bounds = lambda data: np.array(struct.unpack_from('<7f', data, hn.HEAD + hn.MODEL_BOUNDS))
        np.testing.assert_allclose(bounds(out), bounds(self.data), atol=2e-3)

    def test_similarity_moves_positions_normals_planes_and_bounds_only(self):
        row = turned(7); out = hn.normalize(self.data, NAME, row); mesh = hn.mesh_node(out, NAME)[1]
        want = 1.1 * self.mesh['position'].astype(float) @ np.array(row['rotation']).T + row['translation']
        np.testing.assert_allclose(mesh['position'], want, atol=1e-6)
        np.testing.assert_allclose(np.linalg.norm(mesh['normal'], axis=1), np.linalg.norm(self.mesh['normal'], axis=1), atol=1e-5)
        self.assertTrue(np.array_equal(mesh['uv'], self.mesh['uv']) and np.array_equal(mesh['faces'], self.mesh['faces']))
        bounds = struct.unpack_from('<6f', out, self.node + hn.MESH_BOUNDS)
        np.testing.assert_allclose(bounds, [*want.min(0), *want.max(0)], atol=1e-6)
        start = hn.HEAD + struct.unpack_from('<I', out, self.node + 0x78)[0]
        planes = np.ndarray((len(mesh['faces']), 4), '<f4', out, start, (32, 4)); corner = want[mesh['faces'].astype(int)]
        off = np.abs(np.einsum('ij,ikj->ik', planes[:, :3], corner) + planes[:, 3:])
        self.assertLess(np.quantile(off, .999), 1e-4)

    def test_material_changes_one_string_only(self):
        out = hn.normalize(self.data, NAME, {**IDENTITY, 'material': 'oldf_head'}); plain = hn.normalize(self.data, NAME, IDENTITY)
        self.assertEqual(hn.mesh_node(out, NAME)[1]['textures'][3], 'oldf_head')
        spot = range(self.node + hn.MATERIAL, self.node + hn.MATERIAL + 64)
        self.assertTrue(all(i in spot for i in np.flatnonzero(np.frombuffer(out, 'u1') != np.frombuffer(plain, 'u1'))))
        with self.assertRaises(ValueError): hn.normalize(self.data, NAME, {**IDENTITY, 'material': 'oldm_head'})

    def test_same_bytes_every_time(self):
        self.assertEqual(hn.normalize(self.data, NAME, turned(3)), hn.normalize(self.data, NAME, turned(3)))

    def cover(self):
        faces = self.mesh['faces'].astype(int); vertices = [int(v) for v in faces[100]]
        touched = np.flatnonzero(np.isin(faces, vertices).any(1)).tolist()
        return {'vertices': vertices, 'faces': touched, 'corners': [[0, 1, 2]] * len(touched),
                'position': [[0, 0, .2], [.01, 0, .2], [0, .01, .2]], 'uv': [[.1, .1], [.2, .1], [.1, .2]]}

    def test_patch_moves_only_its_own_triangles(self):
        cover = self.cover(); out = hn.normalize(self.data, NAME, {**IDENTITY, 'patches': [cover]}); mesh = hn.mesh_node(out, NAME)[1]
        self.assertTrue((mesh['faces'][cover['faces']] == cover['vertices']).all())
        rest = np.setdiff1d(np.arange(len(mesh['faces'])), cover['faces'])
        self.assertTrue(np.array_equal(mesh['faces'][rest], self.mesh['faces'][rest]))
        np.testing.assert_allclose(mesh['position'][cover['vertices']], cover['position'], atol=1e-7)
        np.testing.assert_allclose(mesh['uv'][cover['vertices']], cover['uv'], atol=1e-6)
        np.testing.assert_allclose(mesh['normal'][cover['vertices']], [[0, 0, 1]] * 3, atol=1e-6)
        others = np.setdiff1d(np.arange(len(mesh['position'])), cover['vertices'])
        self.assertTrue(np.array_equal(mesh['position'][others], self.mesh['position'][others]))
        counts, offsets = (struct.unpack_from('<I', out, self.node + f)[0] for f in (0x204, 0x210))
        raw = struct.unpack_from('<I', out, 4)[0]; place = hn.HEAD + raw + struct.unpack_from('<I', out, hn.HEAD + offsets)[0]
        drawn = np.frombuffer(out, '<u2', struct.unpack_from('<I', out, hn.HEAD + counts)[0], place).reshape(-1, 3)
        self.assertTrue(np.array_equal(drawn, mesh['faces']), 'the game draws from the index list')

    def test_patch_refuses_triangles_in_use(self):
        cover = self.cover()
        for bad in ({**cover, 'faces': cover['faces'][1:], 'corners': cover['corners'][1:]}, {**cover, 'uv': [[1.2, 0], [0, 0], [0, 1]]},
                    {**cover, 'corners': [[0, 1, 3]] * len(cover['faces'])}):
            with self.assertRaises(ValueError): hn.normalize(self.data, NAME, {**IDENTITY, 'patches': [bad]})
        with self.assertRaises(ValueError): hn.normalize(self.data, NAME, {**IDENTITY, 'patches': [cover, cover]})

    def test_two_patches_cannot_share_a_vertex(self):
        faces = self.mesh['faces'].astype(int); first = self.cover(); mine = set(first['vertices'])
        beside = next(f for f in faces.tolist() if len(set(f) & mine) == 1)
        touched = [int(i) for i in np.flatnonzero(np.isin(faces, beside).any(1)) if i not in first['faces']]
        second = {**first, 'vertices': beside, 'faces': touched, 'corners': [[0, 1, 2]] * len(touched)}
        with self.assertRaisesRegex(ValueError, 'two patches use one vertex'):
            hn.normalize(self.data, NAME, {**IDENTITY, 'patches': [first, second]})

    def test_check_leaves_out_rows_without_a_result_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            plan = Path(folder) / 'plan.json'; row = {'head': NAME, 'fromSHA256': hn.sha256(self.data), **IDENTITY}
            write = lambda *rows: plan.write_text(json.dumps({'schemaVersion': 1, 'kind': 'SRN-head-normalization', 'heads': list(rows)}))
            write(row); self.assertEqual(hn.main(['check', '--plan', str(plan)]), 0)
            write({**row, 'sha256': '0' * 64}); self.assertEqual(hn.main(['check', '--plan', str(plan)]), 1)

    def test_apply_refuses_other_sources(self):
        with tempfile.TemporaryDirectory() as folder:
            plan = Path(folder) / 'plan.json'; row = {'head': NAME, 'fromSHA256': '0' * 64, 'sha256': '0' * 64, **IDENTITY}
            plan.write_text(json.dumps({'schemaVersion': 1, 'kind': 'SRN-head-normalization', 'heads': [row]}))
            with self.assertRaises(ValueError): hn.main(['apply', '--plan', str(plan), '--output', str(Path(folder) / 'out')])


class Published(unittest.TestCase):
    def test_library_matches_the_plan(self):
        if not PLAN.is_file(): self.skipTest('plan not present')
        rows = hn.rows(PLAN)[0]; self.assertEqual(len(rows), 118)
        wrong = [r['head'] for r in rows if hn.sha256((ROOT / 'srn_head' / f"{r['head']}.mdl").read_bytes()) != r['sha256']]
        self.assertEqual(wrong, [])

    def test_library_draws_no_dark_patches_in_the_client(self):
        """Shades 254 and 255 and heads without the stock head material draw as dark reflections (client, 2026-12-23)."""
        heads = sorted((ROOT / 'srn_head').glob('p??0_head*.mdl'))
        if not heads: self.skipTest('published heads not present')
        bright = [p.stem for p in heads if read_plt(p.with_suffix('.plt').read_bytes())[1].max() > 253]
        shiny = [p.stem for p in heads if hn.mesh_node(p.read_bytes(), p.stem)[1]['textures'][3] not in ('oldm_head', 'oldf_head')]
        self.assertEqual((bright, shiny), ([], []))


if __name__ == '__main__':
    unittest.main()
