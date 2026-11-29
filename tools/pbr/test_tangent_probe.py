"""Tests of the tangent probe's material copying (docs/pbr/plan.md, Compiled placeables)."""
import tempfile
import unittest
from pathlib import Path

from tools.pbr import tangent_probe


class MaterialFiles(unittest.TestCase):
    def test_maps_under_another_stem_come_along(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            (folder / 'plc_longname01.mtr').write_text('texture0 plc_longname01\ntexture1 plc_long01_n\ntexture2 null\n', encoding='latin-1')
            for name in ('plc_longname01.dds', 'plc_long01_n.dds', 'plc_other_n.dds'):
                (folder / name).write_bytes(b'DDS ')
            self.assertEqual(tangent_probe.material_files(folder, 'plc_longname01'),
                             ['plc_longname01.mtr', 'plc_long01_n.dds', 'plc_longname01.dds'])

    def test_a_named_map_the_folder_lacks_is_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            (folder / 'plc_a.mtr').write_text('texture0 plc_a\ntexture1 plc_a_n\n', encoding='latin-1')
            with self.assertRaises(ValueError):
                tangent_probe.material_files(folder, 'plc_a')


if __name__ == '__main__':
    unittest.main()
