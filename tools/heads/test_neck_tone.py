"""Neck skin follows the chest's shade, so new heads do not take over a darker neck."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import neck_tone as nt


class Retone(unittest.TestCase):
    def test_median_moves_and_padding_and_slit_are_filled(self):
        shades = np.full((64, 64), 120, np.uint8); shades[:6] = 76; shades[40:60, 30] = 80; shades[50:, :20] = 144
        out = nt.retone(shades, 145)
        self.assertEqual(int(np.median(out)), 145)
        self.assertEqual((int(out[0, 0]), int(out[45, 30])), (145, 145))
        self.assertLessEqual(int(out.max())-int(out.min()), 2*nt.SPREAD)

    def test_a_texture_that_is_mostly_dark_refuses(self):
        shades = np.full((64, 64), 120, np.uint8); shades[:31] = 10
        with self.assertRaisesRegex(ValueError, 'must be skin'):
            nt.retone(shades, 145)


class Lift(unittest.TestCase):
    def test_only_the_skin_moves_and_a_second_lift_changes_nothing(self):
        shades = np.linspace(20, 120, 64*64).reshape(64, 64).astype(np.uint8); layers = np.zeros((64, 64), np.uint8); layers[30:] = 7
        out = nt.lift(shades, layers, 145)
        self.assertEqual(int(np.median(out[:30])), 145)
        self.assertLessEqual(int(np.ptp(out[:30])), 2*nt.SPREAD)
        np.testing.assert_array_equal(out[30:], shades[30:])
        np.testing.assert_array_equal(nt.lift(out, layers, 145), out)


class Published(unittest.TestCase):
    def test_every_garment_neck_matches_the_body_neck(self):
        if not (nt.ROOT/'srn_armor').is_dir() or not (nt.ROOT/'srn_body/pmh0_neck001.plt').is_file(): self.skipTest('packs not present')
        wrong = {name: v for name, v in nt.compare_garments(nt.ROOT).items() if v[0] is None or abs(v[0]-v[1]) > nt.LIMIT}
        self.assertEqual(wrong, {}, 'run: python tools/heads/neck_tone.py garments')

    def test_every_neck_matches_its_chest(self):
        if not (nt.ROOT/'srn_body/pmh0_neck001.plt').is_file(): self.skipTest('body pack not present')
        wrong = {b: v for b, v in nt.compare(nt.ROOT/'srn_body').items() if abs(v[0]-v[1]) > nt.LIMIT}
        self.assertEqual(wrong, {})


if __name__ == '__main__':
    unittest.main()
