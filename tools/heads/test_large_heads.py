"""A Large body must show the published head, not another model that happens to have its number."""
import json
import struct
import tempfile
import unittest
from pathlib import Path

import numpy as np

import large_heads as lh

FIT = 'pfh0_head028'


class LargeHeadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(lh.RECORD.read_text(encoding='utf-8'))
        cls.source = (lh.ROOT / 'srn_head' / f'{FIT}.mdl').read_bytes()

    def pack(self, folder, body=()):
        root = Path(folder)
        for name in ('srn_head', 'srn_body'):
            (root / name).mkdir()
        (root / 'srn_head' / f'{FIT}.mdl').write_bytes(self.source)
        for name in body:
            (root / 'srn_body' / f'{name}.mdl').write_bytes(b'body')
        return root

    def test_every_published_head_shows_on_the_large_body(self):
        self.assertEqual(lh.problems(lh.ROOT, self.record), [], 'Run: python tools/heads/large_heads.py write')
        self.assertTrue(lh.needed(lh.ROOT, self.record))

    def test_copy_changes_three_names_and_keeps_the_published_texture(self):
        copy = lh.large_copy(self.source, FIT)
        changed = np.flatnonzero(np.frombuffer(self.source, 'u1') != np.frombuffer(copy, 'u1'))
        self.assertEqual((len(copy), len(changed)), (len(self.source), 3))
        self.assertEqual({(self.source[i], copy[i]) for i in changed}, {(ord('0'), ord('2'))})
        self.assertEqual(lh.mesh_node(copy, 'pfh2_head028')[1]['textures'][0], FIT)

    def test_missing_stale_and_unneeded_copies_are_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.pack(folder); record = {'baseGameLargeHeads': ['pfh2_head028']}
            self.assertIn('is missing', lh.problems(root, record)[0])
            copy = root / 'srn_head/pfh2_head028.mdl'
            copy.write_bytes(lh.large_copy(self.source, FIT))
            self.assertEqual(lh.problems(root, record), [])
            self.assertIn('no published head needs', lh.problems(root, {'baseGameLargeHeads': []})[0])
            copy.write_bytes(copy.read_bytes()[:-1] + b'\x01')
            self.assertIn('differs from', lh.problems(root, record)[0])

    def test_a_large_head_of_the_body_pack_counts_too(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.pack(folder, body=['pfh2_head028'])
            self.assertEqual(lh.needed(root, {'baseGameLargeHeads': []}), {FIT: 'srn_body'})

    def test_a_large_texture_of_the_body_pack_needs_a_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.pack(folder, body=['pfh2_head028']); record = {'baseGameLargeHeads': []}
            (root / 'srn_head/pfh2_head028.mdl').write_bytes(lh.large_copy(self.source, FIT))
            self.assertEqual(lh.problems(root, record), [])
            held, copy = root / f'srn_head/{FIT}.plt', root / 'srn_head/pfh2_head028.plt'
            held.write_bytes(b'published'); copy.write_bytes(b'published')
            self.assertIn('no published head needs', lh.problems(root, record)[0])
            (root / 'srn_body/pfh2_head028.plt').write_bytes(b'body')
            self.assertEqual(lh.problems(root, record), [])
            copy.write_bytes(b'older')
            self.assertIn('differs from', lh.problems(root, record)[0])
            copy.unlink()
            self.assertIn('is missing', lh.problems(root, record)[0])

    def test_the_head_pack_is_mounted_above_the_body_pack(self):
        """A release mounts the packs in this order and the first one wins (docs/RELEASING.md)."""
        packs = [p['Name'] for p in json.loads((lh.ROOT / 'hakbuilder.json').read_text(encoding='utf-8-sig'))['HakList']]
        self.assertLess(packs.index('srn_head'), packs.index('srn_body'))

    def test_stock_names_come_from_the_key_files(self):
        rows = [(b'pmg2_head003', lh.MDL), (b'PFH2_HEAD028', lh.MDL), (b'pmg0_head003', lh.MDL), (b'pmg2_head004', 6)]
        with tempfile.TemporaryDirectory() as folder:
            key = b'KEY V1  ' + struct.pack('<4I', 0, len(rows), 64, 64) + bytes(40)
            key += b''.join(struct.pack('<16sHI', name, kind, 0) for name, kind in rows)
            (Path(folder) / 'game.key').write_bytes(key)
            self.assertEqual(lh.stock_large_heads(folder), ['pfh2_head028', 'pmg2_head003'])


if __name__ == '__main__':
    unittest.main()
