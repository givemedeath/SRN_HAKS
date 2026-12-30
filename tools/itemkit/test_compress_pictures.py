import json
from pathlib import Path
import struct
import tempfile
import unittest

from tools.itemkit import compress_pictures as C, publish as P


def tga(width, height, colour=lambda x, y: (x * 3 % 256, y * 3 % 256, 90)):
    body = b''.join(bytes(reversed(colour(x, height - 1 - y))) for y in range(height) for x in range(width))
    return struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, width, height, 24, 0) + body


def dds(width, height, block=bytes(8)):
    body, x, y = b'', width, height
    while True:
        body += block * (max(1, (x + 3)//4) * max(1, (y + 3)//4))
        if (x, y) == (1, 1): break
        x, y = max(1, x//2), max(1, y//2)
    return struct.pack('<4If', width, height, 3, ((width + 3)//4) * ((height + 3)//4) * 8, 0) + body


class PictureTests(unittest.TestCase):
    def test_a_real_conversion_stays_close_and_one_the_wrong_way_up_is_refused(self):
        from tools.itemkit.native import dds_converter
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'sr1_005.tga'; path.write_bytes(tga(64, 64)); other = Path(folder)/'sr2_005.tga'; other.write_bytes(tga(64, 64, lambda x, y: (x * 3, 189 - y * 3, 90)))
            try: crunch = dds_converter([path, other])
            except Exception as error: self.skipTest(f'no NWN Crunch here: {error}')
            work = Path(folder)/'work'; work.mkdir(); body, step = C.convert(path, crunch, work)
            self.assertLess(step, C.MEAN_STEP); self.assertEqual(P.compressed_pictures({'resources': []}), {})
            self.assertGreater(C.mean_step(other.read_bytes(), body), 20)

    def test_the_record_keeps_the_original(self):
        old = {'item': 'gun', 'sourceResource': 'sr1_005.tga', 'approvedSourceSha256': 'a', 'path': 'srn_weapon/sr1_005.tga', 'sha256': 'a', 'bytes': 9, 'resourceType': 3}
        row = C.compressed_row(old, b'12345', (64, 32), '2026-12-29')
        self.assertEqual((row['path'], row['bytes'], row['resourceType'], row['approvedSourceSha256'], row['sourceResource']), ('srn_weapon/sr1_005.dds', 5, 2033, 'a', 'sr1_005.tga'))
        self.assertEqual(row['compressedFrom'], {'path': 'srn_weapon/sr1_005.tga', 'sha256': 'a', 'bytes': 9, 'size': [64, 32], 'date': '2026-12-29'})
        self.assertEqual(old['path'], 'srn_weapon/sr1_005.tga'); self.assertEqual(P.compressed_pictures({'resources': [row, old]}), {'sr1_005.dds': (64, 32)})

    def test_originals_go_to_a_new_folder_only(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'sr1_005.tga'; path.write_bytes(b'picture'); out = Path(folder)/'kept'; C.archive(out, [path])
            self.assertEqual((out/'pictures/sr1_005.tga').read_bytes(), b'picture')
            self.assertEqual(json.loads((out/'archive-manifest.json').read_text())['files'], [{'path': 'pictures/sr1_005.tga', 'sha256': P.sha(b'picture'), 'bytes': 7}])
            with self.assertRaisesRegex(P.PublishError, 'exists'): C.archive(out, [path])


class PackCheckTests(unittest.TestCase):
    def test_a_compressed_picture_ships_alone_at_its_recorded_size(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); (root/'sr1_005.dds').write_bytes(dds(64, 64)); (root/'sr2_005.dds').write_bytes(dds(32, 32)); (root/'sr3_005.dds').write_bytes(dds(64, 64)); (root/'sr3_005.tga').write_bytes(tga(64, 64))
            recorded = {f'sr{n}_005.dds': (64, 64) for n in (1, 2, 3, 4)}; names, bad = P.folder_dds_problems(root, recorded)
            self.assertEqual(names, ['sr1_005.dds', 'sr2_005.dds', 'sr3_005.dds'])
            self.assertEqual(bad, {'sr2_005.dds': '32x32 differs from its original 64x64', 'sr3_005.dds': 'a compressed picture with a TGA beside it', 'sr4_005.dds': 'recorded as a compressed picture and not in the folder'})
            self.assertEqual(P.folder_dds_problems(root)[1]['sr1_005.dds'], 'no TGA beside it')

    def test_the_size_limit_is_the_repository_checks(self):
        self.assertIn(f'$packLimit = {P.PACK_LIMIT // 2**20}MB', (P.REPO/'tools/Test-Repository.ps1').read_text(encoding='utf-8'))

    def test_every_code_built_gun_ships_its_picture_compressed(self):
        pub, _ = P.load_exact(P.REPO/P.PUBLICATION); self.assertEqual([r['path'] for r in C.gun_pictures(P.REPO, pub)], [])
        held = P.compressed_pictures(pub); self.assertGreater(len(held), 100); self.assertEqual(P.folder_dds_problems(P.REPO/P.WEAPONS, held)[1], {})


if __name__ == '__main__':
    unittest.main()
