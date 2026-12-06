import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from tools.tailorkit import boot, drape


def _foot():
    """A rough bare foot: the upper half of an ellipsoid 0.26 m long, its sole flat on z 0."""
    turn, tilt = np.meshgrid(np.linspace(0, 2 * np.pi, 48, endpoint=False), np.linspace(0.05, np.pi / 2, 16))
    points = np.stack([0.045 * np.cos(turn) * np.cos(tilt), 0.13 * np.sin(turn) * np.cos(tilt), 0.075 * np.sin(tilt)], axis=-1).reshape(-1, 3)
    return points + np.array([0.0, 0.03, 0.0])


class BootTest(unittest.TestCase):
    def setUp(self):
        self.foot = _foot()
        self.last = boot.Last(self.foot, -0.003)

    def test_the_last_holds_the_foot(self):
        self.assertTrue((self.last.value(self.foot) < 1.0).mean() > 0.97)

    def test_pushed_points_lie_on_the_last_and_outside_points_stay(self):
        pushed = self.last.pushed(self.foot)
        on = np.abs(self.last.value(pushed) - 1.0) < 0.05
        self.assertTrue(on.mean() > 0.95)
        far = np.array([[0.0, 0.0, 0.5]])
        np.testing.assert_allclose(self.last.pushed(far), far)

    def test_the_toe_box_keeps_its_height(self):
        pushed = self.last.pushed(self.foot)
        a, _, z = self.last._local(pushed)
        t = self.last._t(a)
        ball, toe = z[(t > 0.55) & (t < 0.65)].max(), z[(t > 0.80) & (t < 0.88)].max()
        self.assertGreater(toe, 0.75 * ball)
        self.assertGreater(ball, boot.LEAST_TALL[1][2] * 0.9)

    def test_the_sole_is_closed_turned_out_and_round_the_last(self):
        v, f = boot.slab(self.last)
        edges = np.sort(f[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1)
        _, counts = np.unique(edges, axis=0, return_counts=True)
        self.assertTrue((counts == 2).all())
        a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
        self.assertGreater(np.einsum('ij,ij->i', a, np.cross(b, c)).sum(), 0)
        self.assertAlmostEqual(v[:, 2].max(), self.last.ground + boot.SLAB, places=6)


class DrapeTest(unittest.TestCase):
    def test_smoothing_takes_out_crinkle_and_keeps_held_points(self):
        n = 30
        x, y = np.meshgrid(np.arange(n, dtype=float), np.arange(n, dtype=float))
        points = np.stack([x.ravel(), y.ravel(), 0.3 * ((x + y) % 2).ravel()], axis=1)
        k = np.arange(n * n).reshape(n, n)
        faces = np.concatenate([np.stack([k[:-1, :-1].ravel(), k[1:, :-1].ravel(), k[1:, 1:].ravel()], 1),
                                np.stack([k[:-1, :-1].ravel(), k[1:, 1:].ravel(), k[:-1, 1:].ravel()], 1)])
        pins = np.zeros(n * n)
        pins[0] = 1.0
        out = drape.smoothed(points, faces, pins)
        self.assertLess(np.std(out[:, 2]), 0.5 * np.std(points[:, 2]))
        np.testing.assert_allclose(out[0], points[0])

    def test_a_drape_given_the_same_again_comes_from_the_cache(self):
        v = np.array([[0.0, 0.0, 0.0], [0.1, 0.0, 0.0], [0.0, 0.0, -0.1]])
        f = np.array([[0, 1, 2]])
        part = {'v': v, 'f': f, 'pins': np.array([1.0, 1.0, 0.0]), 'colliders': [(v + [0, 0.05, 0], f)]}
        calls = []

        def blender(command, **_):
            calls.append(command)
            with np.load(command[-2]) as given:
                np.savez(command[-1], cloth=given['cloth_v'] + [0.0, 0.0, -0.01])
            return mock.Mock(returncode=0, stdout=b'', stderr=b'')
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(drape.subprocess, 'run', blender):
            fake = Path(folder) / 'blender.exe'
            fake.write_bytes(b'')
            first = drape.drape(fake, {'cloth': part}, cache=Path(folder) / 'cache')
            again = drape.drape(fake, {'cloth': part}, cache=Path(folder) / 'cache')
            np.testing.assert_allclose(first['cloth'], again['cloth'])
            self.assertEqual(len(calls), 1)
            drape.drape(fake, {'cloth': {**part, 'grow': 0.02}}, cache=Path(folder) / 'cache')
            self.assertEqual(len(calls), 2)

    def test_a_missing_blender_is_refused(self):
        with self.assertRaises(Exception):
            drape.drape('Z:/no/blender.exe', {})


if __name__ == '__main__':
    unittest.main()
