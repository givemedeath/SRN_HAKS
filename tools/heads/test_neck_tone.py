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


class Published(unittest.TestCase):
    def test_every_neck_matches_its_chest(self):
        if not (nt.ROOT/'srn_body/pmh0_neck001.plt').is_file(): self.skipTest('body pack not present')
        wrong = {b: v for b, v in nt.compare(nt.ROOT/'srn_body').items() if abs(v[0]-v[1]) > nt.LIMIT}
        self.assertEqual(wrong, {})


if __name__ == '__main__':
    unittest.main()
