"""Every tile of every shipped set file has a whole-number Orientation. The NWN:EE client logs `Error loading
Orientation for tile N` on every area of a set that lacks one (srx01 317, from dgt04 317, fixed 2026-12-11)."""
import re
import subprocess
import unittest
from pathlib import Path

from tools.tilekit import inventory

REPO = Path(__file__).resolve().parents[2]
PACKS = ('srn_t_dgt04', 'srn_t_fcx01', 'srn_t_fifi', 'srn_t_flow_pa', 'srn_t_nac01', 'srn_t_net01', 'srn_t_shp02', 'srn_t_sjm01', 'srn_t_srx01',
         'srn_t_srx02', 'srn_t_sxc01', 'srn_t_sxs01', 'srn_t_tbx78', 'srn_t_tfb01', 'srn_t_tjsb0', 'srn_t_udp1', 'srn_t_udp2', 'srn_t_vac01',
         'srn_t_vmp01', 'srn_t_vmr01', 'srn_t_zsf01')  # the packs with a set file: named so the test selector runs this when one changes


class Orientation(unittest.TestCase):
    def test_every_pack_with_a_set_file_is_named(self):
        on_disk = {path.parent.name for path in REPO.glob('srn_t_*/*.set')}
        committed = set()  # a CI leg checks out only the packs its tests name: an unnamed one is seen in the commit
        if (REPO / '.git').exists():
            result = subprocess.run(['git', '-C', str(REPO), 'ls-tree', '-r', '--name-only', 'HEAD'], capture_output=True, text=True)
            if not result.returncode:
                committed = {found.group(1) for line in result.stdout.splitlines() if (found := re.fullmatch(r'(srn_t_[^/]+)/[^/]+\.set', line))}
        self.assertEqual(on_disk | committed, set(PACKS))

    def test_every_tile_has_a_whole_number_orientation(self):
        for pack in PACKS:
            for path in sorted((REPO / pack).glob('*.set')):
                with self.subTest(set=path.name):
                    lacking = [name for name, keys in inventory.sections(path.read_bytes().decode('cp1252'))
                               if re.fullmatch(r'TILE\d+', name) and not re.fullmatch(r'-?\d+', keys.get('Orientation', '').strip())]
                    self.assertEqual(lacking, [])


if __name__ == '__main__':
    unittest.main()
