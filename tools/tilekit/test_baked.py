import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from . import baked, material


def leaning(width=128, height=128, tilt=0.3):
    """A normal map of a surface leaning to the right with small bumps on it."""
    x = np.arange(width)[None, :].repeat(height, axis=0)
    bump = 0.15 * np.sin(x / 3.0)
    vector = np.dstack([np.full((height, width), tilt) + bump, np.zeros((height, width)), np.ones((height, width))])
    vector /= np.linalg.norm(vector, axis=2, keepdims=True)
    return np.uint8(np.clip(vector * 0.5 + 0.5, 0, 1) * 255 + 0.5)


class BakedTests(unittest.TestCase):
    def test_graph_renders_opengl_normals_from_the_installed_model(self):
        built = baked.graph('srn/x/reference-0.png', 'srn/x/out')
        self.assertEqual(built['7']['inputs']['model_name'], baked.MODEL)
        self.assertEqual(built['10']['inputs']['output'], 'normal_opengl')
        self.assertEqual(built['9']['inputs']['filename_prefix'], 'srn/x/out')
        self.assertEqual(built['8']['inputs']['image'], ['100', 0])

    def test_flattened_takes_out_the_lean_and_keeps_the_bumps(self):
        flat = baked.flattened(leaning()).astype(np.float64) / 127.5 - 1
        self.assertLess(abs(flat[..., 0].mean()), 0.03)          # no lean left
        self.assertGreater(flat[..., 0].std(), 0.05)             # bumps kept
        self.assertTrue(np.allclose(np.linalg.norm(flat, axis=2), 1.0, atol=0.02))

    def test_normal_of_refuses_one_baked_from_another_picture(self):
        old = np.full((64, 64, 3), 100, np.uint8)
        with tempfile.TemporaryDirectory() as folder:
            Image.fromarray(leaning(64, 64)).save(Path(folder) / 'x.png')
            (Path(folder) / 'x.json').write_text(json.dumps({'source': baked._source(old, {})[1], 'model': baked.MODEL}))
            self.assertEqual(baked.normal_of(folder, 'x', old, {}).shape, (64, 64, 3))
            with self.assertRaises(ValueError):
                baked.normal_of(folder, 'x', old + 1, {})
            with self.assertRaises(ValueError):                     # de-lit differently is another picture
                baked.normal_of(folder, 'x', np.dstack([np.tile(np.arange(64, dtype=np.uint8)[None, :], (64, 1))] * 3), {'delight': 1.0})

    def test_normal_of_needs_its_record_and_the_same_broad_blur(self):
        old = np.full((64, 64, 3), 100, np.uint8)
        with tempfile.TemporaryDirectory() as folder:
            Image.fromarray(leaning(64, 64)).save(Path(folder) / 'x.png')
            with self.assertRaisesRegex(ValueError, 'no record'):
                baked.normal_of(folder, 'x', old, {})
            (Path(folder) / 'x.json').write_text(json.dumps({'source': baked._source(old, {})[1], 'model': baked.MODEL}))
            with self.assertRaises(ValueError):                     # flattened with another blur than the spec asks
                baked.normal_of(folder, 'x', old, {'bakedBroad': 64})

    def test_a_picture_made_elsewhere_is_not_baked(self):
        for how in ({'redrawn': True}, {'doubled': 2}, {'wrap': 'rows'}, {'route': 'master'}):
            with self.assertRaisesRegex(ValueError, 'another picture than its colour'):
                baked.supported('x', {'baked': True, **how})

    def test_a_picture_is_kept_whole_or_not_at_all(self):
        with tempfile.TemporaryDirectory() as folder:
            target = material.kept_last(Image.fromarray(leaning(8, 8)), Path(folder) / 'x.png')
            self.assertEqual(sorted(path.name for path in Path(folder).iterdir()), ['x.png'])   # no partial file left
            self.assertEqual(np.asarray(Image.open(target)).shape, (8, 8, 3))

    def test_make_takes_the_baked_relief(self):
        old = np.full((64, 64, 3), 120, np.uint8)
        made = material.make(old, {'route': 'upscale', 'size': [64, 64]}, baked=leaning(64, 64))
        self.assertGreater(made['normal'][..., 0].astype(np.float64).std(), 5)   # a flat picture guesses no relief; the baked one has some


if __name__ == '__main__':
    unittest.main()
