import json
import struct
import tempfile
import unittest
from pathlib import Path

import numpy as np

import head_normalize as hn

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

    def test_same_bytes_every_time(self):
        self.assertEqual(hn.normalize(self.data, NAME, turned(3)), hn.normalize(self.data, NAME, turned(3)))

    def test_apply_refuses_other_sources(self):
        with tempfile.TemporaryDirectory() as folder:
            plan = Path(folder) / 'plan.json'; row = {'head': NAME, 'fromSHA256': '0' * 64, 'sha256': '0' * 64, **IDENTITY}
            plan.write_text(json.dumps({'schemaVersion': 1, 'kind': 'SRN-head-normalization', 'heads': [row]}))
            with self.assertRaises(ValueError): hn.main(['apply', '--plan', str(plan), '--output', str(Path(folder) / 'out')])


class Published(unittest.TestCase):
    def test_library_matches_the_plan(self):
        if not PLAN.is_file(): self.skipTest('plan not present')
        rows = hn.rows(PLAN); self.assertEqual(len(rows), 118)
        wrong = [r['head'] for r in rows if hn.sha256((ROOT / 'srn_head' / f"{r['head']}.mdl").read_bytes()) != r['sha256']]
        self.assertEqual(wrong, [])


if __name__ == '__main__':
    unittest.main()
