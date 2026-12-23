"""Neck skin follows the chest's shade, so new heads do not take over a darker neck."""
from pathlib import Path
import json
import sys
import tempfile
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


class Garments(unittest.TestCase):
    def setUp(self):
        held = tempfile.TemporaryDirectory(); self.addCleanup(held.cleanup); self.root = Path(held.name)
        for folder in ('srn_armor', 'srn_body', 'staged', 'stock', Path(nt.ARMOUR).parent): (self.root/folder).mkdir(parents=True)
        (self.root/nt.ARMOUR).write_text('{"resources": []}')
        self.plt(self.root/'srn_body/pmh0_neck001.plt', 145); self.plt(self.root/'staged/pmh0_neck001.plt', 160)
        for name in nt.GARMENTS: self.plt(self.root/f'stock/{name}.plt', 88, collar=7)

    def plt(self, path, shade, collar=0):
        shades = np.full((8, 8), shade, np.uint8); layers = np.zeros((8, 8), np.uint8); layers[4:] = collar
        path.write_bytes(nt.write_plt(b'PLT V1  '+bytes(8)+np.array([8, 8], '<u4').tobytes(), shades, layers))

    def rows(self):
        return json.loads((self.root/nt.ARMOUR).read_text()).get('textures', [])

    def test_a_texture_without_its_row_is_made_anew_and_recorded(self):
        nt.lift_garments(self.root, self.root/'stock'); rows = self.rows()
        self.assertEqual(([row['source'][:-4] for row in rows], nt.unrecorded(self.root)), (nt.GARMENTS, []))
        (self.root/nt.ARMOUR).write_text('{"resources": []}')
        self.assertEqual(nt.unrecorded(self.root), nt.GARMENTS)
        with self.assertRaisesRegex(ValueError, 'give --stock'): nt.lift_garments(self.root)
        nt.lift_garments(self.root, self.root/'stock')
        self.assertEqual(self.rows(), rows)

    def test_a_missing_source_writes_nothing(self):
        (self.root/f'stock/{nt.GARMENTS[-1]}.plt').unlink()
        with self.assertRaises(FileNotFoundError): nt.lift_garments(self.root, self.root/'stock')
        self.assertEqual((list((self.root/'srn_armor').iterdir()), self.rows()), ([], []))

    def test_a_staged_body_pack_is_the_one_compared_and_matched(self):
        nt.lift_garments(self.root, self.root/'stock'); source = [row['sourceSHA256'] for row in self.rows()]
        self.assertEqual(set(nt.compare_garments(self.root, self.root/'staged').values()), {(145, 160)})
        nt.lift_garments(self.root, bodies=self.root/'staged')
        self.assertEqual(set(nt.compare_garments(self.root, self.root/'staged').values()), {(160, 160)})
        self.assertEqual(([row['sourceSHA256'] for row in self.rows()], nt.unrecorded(self.root)), (source, []))


class Published(unittest.TestCase):
    def test_the_armour_contract_lists_the_textures_in_the_pack(self):
        if not (nt.ROOT/'srn_armor').is_dir(): self.skipTest('armour pack not present')
        rows = json.loads((nt.ROOT/nt.ARMOUR).read_text(encoding='utf-8'))['textures']
        self.assertEqual({row['path'] for row in rows}, {f'srn_armor/{path.name}' for path in (nt.ROOT/'srn_armor').glob('*.plt')})
        self.assertEqual(nt.unrecorded(nt.ROOT), [], 'run: python tools/heads/neck_tone.py garments --stock FOLDER')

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
