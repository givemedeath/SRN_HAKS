import struct
import tempfile
import unittest
from pathlib import Path

from tools.pbr import inventory


class InventoryTests(unittest.TestCase):
    def test_map_bytes_half_size_capped(self):
        # 512x512 colour: maps 256x256 at 2 B/px, colour DXT1 at 0.5 B/px, mips 4/3
        self.assertEqual(inventory.map_bytes(512, 512), int((256 * 256 * 2 + 512 * 512 * 0.5) * 4 / 3))
        # 4096 colour: maps capped at 1024
        self.assertEqual(inventory.map_bytes(4096, 4096), int((1024 * 1024 * 2 + 4096 * 4096 * 0.5) * 4 / 3))
        # alpha doubles the colour map's bytes
        self.assertGreater(inventory.map_bytes(256, 256, alpha=True), inventory.map_bytes(256, 256))

    def test_plt_size_from_header(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'x.plt'
            path.write_bytes(b'PLT V1  ' + b'\0' * 8 + struct.pack('<II', 128, 256) + b'\0' * 10)
            self.assertEqual(inventory.picture_size(path), (128, 256))

    def test_alpha_from_the_header(self):
        with tempfile.TemporaryDirectory() as folder:
            for depth in (24, 32):
                head = bytearray(18); head[2] = 2; struct.pack_into('<HH', head, 12, 4, 4); head[16] = depth
                (Path(folder) / f'x{depth}.tga').write_bytes(bytes(head) + b'\0' * (16 * depth // 8))
            self.assertEqual([inventory.picture_alpha(Path(folder) / f'x{depth}.tga') for depth in (24, 32)], [False, True])

    def test_listed_placeables_reads_quoted_labels(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'srn_2da').mkdir()
            (Path(folder) / 'srn_2da' / 'placeables.2da').write_text(
                '2DA V2.0\n\n    Label StrRef ModelName\n0   "Big Box" 1 PLC_A01\n1   Gone **** ****\n2   Crate 3 shp_crate1\n',
                encoding='latin-1')
            self.assertEqual(inventory.listed_placeables(folder), {'plc_a01', 'shp_crate1'})

    def test_compiled_model_names_only_known_pictures(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'm.mdl'
            path.write_bytes(b'\0\0\0\0' + b'crate_tex\0' + b'notapicture\0' + b'zz\0')
            found, form = inventory.model_textures(folder, path, {'crate_tex'})
            self.assertEqual((found, form), ({'crate_tex': None}, 'compiled'))


if __name__ == '__main__':
    unittest.main()
