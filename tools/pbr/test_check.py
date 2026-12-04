import json
import struct
import tempfile
import unittest
from pathlib import Path

from tools.pbr import check


def bc4_block(value):
    """One BC4 block holding `value` (0-255) in all sixteen texels: both ends the value, every index 0."""
    return bytes([value, value]) + b'\0' * 6


def dds(path, width, height, code, blocks, levels=None):
    """A standard DDS with a header and every level it declares from `blocks` (bytes of one block, repeated)."""
    from tools.tilekit import pictures
    levels = pictures.whole_chain(width, height) if levels is None else levels
    head = bytearray(128); head[:4] = b'DDS '; struct.pack_into('<IIIII', head, 4, 124, 0x1007, height, width, 0)
    struct.pack_into('<I', head, 28, levels); head[84:88] = code.encode('latin-1')
    chain = sum(max(1, -(-max(width >> level, 1) // 4)) * max(1, -(-max(height >> level, 1) // 4)) for level in range(levels))
    Path(path).write_bytes(bytes(head) + blocks * chain)


def tga(path, width, height, value=100):
    head = bytearray(18); head[2] = 2; struct.pack_into('<HH', head, 12, width, height); head[16] = 24
    Path(path).write_bytes(bytes(head) + bytes([value]) * (width * height * 3))


def material(folder, name, glow=False):
    Path(folder, f'{name}.mtr').write_text('renderhint NormalAndSpecMapped\n\n' + '\n'.join(
        [f'texture0 {name}', f'texture1 {name}_n', f'texture2 {name}_s', f'texture3 {name}_r', 'texture4 null',
         f'texture5 {name}_i' if glow else 'texture5 null']) + '\n', encoding='ascii')


def maps(folder, name, side, normal=(128, 128), rough=180, levels=None):
    dds(Path(folder, f'{name}_n.dds'), side, side, 'ATI2', bc4_block(normal[0]) + bc4_block(normal[1]), levels)
    dds(Path(folder, f'{name}_s.dds'), side, side, 'ATI1', bc4_block(10), levels)
    dds(Path(folder, f'{name}_r.dds'), side, side, 'ATI1', bc4_block(rough), levels)


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.repo = Path(tempfile.mkdtemp()); self.pack = self.repo / 'srn_placeable'; self.pack.mkdir()
        (self.repo / 'hakbuilder.json').write_text(json.dumps({'HakList': []}), encoding='utf-8')

    def problems(self, **options):
        return check.run(self.repo, ['srn_placeable'], **options)['problems']

    def test_a_good_material_passes(self):
        tga(self.pack / 'crate.tga', 128, 128); material(self.pack, 'crate'); maps(self.pack, 'crate', 64)
        self.assertEqual(self.problems(), [])

    def test_a_missing_map_and_a_short_mip_chain_are_found(self):
        tga(self.pack / 'crate.tga', 128, 128); material(self.pack, 'crate', glow=True); maps(self.pack, 'crate', 64, levels=1)
        found = '\n'.join(self.problems())
        self.assertIn('crate_i is a picture no pack holds', found)
        self.assertIn('mip levels', found)

    def test_maps_above_half_size_need_a_review(self):
        tga(self.pack / 'crate.tga', 128, 128); material(self.pack, 'crate'); maps(self.pack, 'crate', 128)
        self.assertTrue(any('above its 64x64' in one for one in self.problems()))
        self.assertEqual(self.problems(full=['crate']), [])

    def test_bad_relief_and_mirrors_are_found(self):
        tga(self.pack / 'crate.tga', 128, 128); material(self.pack, 'crate'); maps(self.pack, 'crate', 64, normal=(255, 255), rough=0)
        told = check.run(self.repo, ['srn_placeable'])
        found = '\n'.join(told['problems'])
        self.assertIn('longer than unit', found)
        self.assertIn('leans as a whole', found)
        self.assertTrue(any('is a mirror' in one for one in told['notes']))   # glass is meant to be: noted, not failed

    def test_a_mesh_drawing_a_material_needs_texture_coordinates(self):
        tga(self.pack / 'crate.tga', 128, 128); material(self.pack, 'crate'); maps(self.pack, 'crate', 64)
        face = '  verts 3\n    0 0 0\n    1 0 0\n    0 1 0\n  faces 1\n    0 1 2 1 0 0 0 0\n'
        (self.pack / 'box.mdl').write_text('newmodel box\nnode trimesh lid\n  bitmap crate\n' + face + 'endnode\n'
                                           'node trimesh empty\n  bitmap crate\n  verts 0\n  faces 0\nendnode\n'
                                           'node trimesh hidden\n  render 0\n  bitmap crate\n' + face + 'endnode\n'
                                           'node trimesh side\n  bitmap crate\n' + face + '  tverts 1\n    0 0 0\nendnode\n'
                                           'node trimesh top\n  bitmap crate\n' + face.replace('0 0 0 0\n', '0 1 2 0\n')
                                           + '  tverts 3\n    0 0 0\n    1 0 0\n    0 1 0\nendnode\ndonemodel box\n', encoding='ascii')
        # coordinates all on one point (side) give no tangents, as none (lid) do: uv_fill's rule
        self.assertEqual(self.problems(), ['srn_placeable/box.mdl: lid draws crate with no texture coordinates',
                                           'srn_placeable/box.mdl: side draws crate with its texture coordinates all on one point or line'])

    def test_a_mesh_naming_its_material_by_texture0_is_checked_too(self):
        tga(self.pack / 'crate.tga', 128, 128); material(self.pack, 'crate'); maps(self.pack, 'crate', 64)
        (self.pack / 'box.mdl').write_text('newmodel box\nnode trimesh lid\n  bitmap NULL\n  texture0 crate\n  verts 3\n    0 0 0\n    1 0 0\n    0 1 0\n'
                                           '  faces 1\n    0 1 2 1 0 0 0 0\nendnode\ndonemodel box\n', encoding='ascii')
        self.assertEqual(self.problems(), ['srn_placeable/box.mdl: lid draws crate with no texture coordinates'])

    def test_the_dds_copy_is_the_one_measured(self):
        other = self.repo / 'srn_door'; other.mkdir()
        tga(self.pack / 'crate.tga', 128, 128); material(self.pack, 'crate'); maps(self.pack, 'crate', 64)
        (self.pack / 'crate_n.dds').rename(other / 'crate_n.dds'); tga(self.pack / 'crate_n.tga', 64, 64)
        self.assertEqual(self.problems(), [])                         # the game draws srn_door's DDS, not this pack's TGA

    def test_a_misspelt_pack_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'No such pack: srn_placable'):
            check.run(self.repo, ['srn_placable'])

    def test_a_map_cut_short_is_a_problem_not_a_crash(self):
        tga(self.pack / 'crate.tga', 128, 128); material(self.pack, 'crate'); maps(self.pack, 'crate', 64)
        path = self.pack / 'crate_n.dds'; path.write_bytes(path.read_bytes()[:200])
        self.assertTrue(any('bytes shorter' in one for one in self.problems()))

    def test_a_malformed_overlay_is_refused(self):
        (self.repo / 'hakbuilder.json').write_text(json.dumps({'Overlays': [{'Pack': 'srn_plc_pbr'}]}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'names its Pack and Over'):
            check.overlays(self.repo)

    def test_envkit_materials_keep_envkits_sizes(self):
        tga(self.pack / 'ek_box.tga', 256, 256); material(self.pack, 'ek_box'); maps(self.pack, 'ek_box', 256)
        (self.pack / 'ek_box.mdl').write_text('newmodel ek_box\nnode trimesh lid\n  bitmap ek_box\n  verts 3\n    0 0 0\n    1 0 0\n    0 1 0\n'
                                                '  faces 1\n    0 1 2 1 0 1 2 0\n  tverts 3\n    0 0 0\n    1 0 0\n    0 1 0\nendnode\ndonemodel ek_box\n', encoding='ascii')
        self.assertTrue(any('above its 128x128' in one for one in self.problems()))      # the plan's rule: half, so 128
        catalog = self.repo / 'docs' / 'additions'; catalog.mkdir(parents=True)
        (catalog / 'catalog.json').write_text(json.dumps({'placeables': [{'model': 'ek_box', 'pack': 'srn_placeable', 'madeBy': 'envkit'}], 'tileGroups': []}), encoding='utf-8')
        self.assertEqual(self.problems(), [])                                              # envkit's: 256 at least
        self.assertEqual(check.envkit_limit('_n', (4096, 4096)), (4096, 4096))
        self.assertEqual(check.envkit_limit('_s', (4096, 4096)), (2048, 2048))

    def test_a_maps_kind_comes_from_its_slot(self):
        tga(self.pack / 'lamp.tga', 128, 128); maps(self.pack, 'lamp', 64)
        dds(self.pack / 'lampglow.dds', 128, 128, 'DXT1', b'\0' * 8)                    # a glow with no `_i` in its name
        Path(self.pack, 'lamp.mtr').write_text('texture0 lamp\ntexture1 lamp_n\ntexture2 lamp_s\ntexture3 lamp_r\ntexture5 lampglow\n', encoding='ascii')
        self.assertTrue(any('lampglow.dds: 128x128, above its 64x64' in one for one in self.problems()))
        Path(self.pack, 'lamp_h.mtr').write_text('texture0 lampglow\ntexture5 lampglow\n', encoding='ascii')  # a halo: its glow is its own picture
        self.assertFalse(any('lamp_h' in one for one in self.problems()))

    def test_the_exception_list_excuses_sizes_and_must_stay_current(self):
        tga(self.pack / 'crate.tga', 128, 128); material(self.pack, 'crate'); maps(self.pack, 'crate', 128)
        listed = self.repo / 'docs' / 'pbr'; listed.mkdir(parents=True)
        (listed / 'check-exceptions.json').write_text(json.dumps({'kind': check.EXCEPTIONS_KIND, 'sizes': {'crate': 'test'}}), encoding='utf-8')
        told = check.run(self.repo, ['srn_placeable'])
        self.assertEqual(told['problems'], [])
        self.assertTrue(any('exception list' in one for one in told['notes']))
        maps(self.pack, 'crate', 64)                                                       # shrunk: the entry has to go
        self.assertIn('take it off the list', self.problems()[0])
        self.assertEqual(self.problems(full=['crate']), [])                                # not sized under --full: not stale

    def test_a_model_in_a_pack_without_materials_is_checked(self):
        tga(self.pack / 'crate.tga', 128, 128); material(self.pack, 'crate'); maps(self.pack, 'crate', 64)
        tiles = self.repo / 'srn_t_srx01'; tiles.mkdir()
        (tiles / 'box.mdl').write_text('newmodel box\nnode trimesh lid\n  bitmap crate\n  verts 3\n    0 0 0\n    1 0 0\n    0 1 0\n'
                                       '  faces 1\n    0 1 2 1 0 0 0 0\nendnode\ndonemodel box\n', encoding='ascii')
        self.assertEqual(self.problems(), ['srn_t_srx01/box.mdl: lid draws crate with no texture coordinates'])

    def test_a_companion_material_and_maps_are_the_ones_checked(self):
        top = self.repo / 'srn_plc_pbr'; top.mkdir()
        (self.repo / 'hakbuilder.json').write_text(json.dumps({'HakList': [], 'Overlays': [{'Pack': 'srn_plc_pbr', 'Over': 'srn_placeable'}]}), encoding='utf-8')
        tga(self.pack / 'crate.tga', 128, 128); material(self.pack, 'crate'); maps(self.pack, 'crate', 128)   # the old maps, oversized
        material(top, 'crate'); maps(top, 'crate', 64)                                                       # the companion's, drawn over them
        for name in ('crate', 'crate_n', 'crate_s', 'crate_r'):
            check.record_bases(self.repo, 'srn_plc_pbr', 'srn_placeable', [name])
        self.assertEqual(check.run(self.repo, ['srn_placeable', 'srn_plc_pbr'], models=False)['problems'], [])
        (top / 'crate.mtr').unlink()                                                                         # the base material is drawn again,
        told = check.run(self.repo, ['srn_placeable', 'srn_plc_pbr'], models=False)['problems']        # with the companion's maps:
        self.assertEqual([one for one in told if 'take the row away' not in one], [])                        # no size problem, and
        self.assertEqual(len(told), 1)                                                                       # the material's row is stale

    def test_a_companion_picture_must_be_made_from_the_base_as_it_is(self):
        top = self.repo / 'srn_plc_pbr'; top.mkdir()
        (self.repo / 'hakbuilder.json').write_text(json.dumps({'HakList': [], 'Overlays': [{'Pack': 'srn_plc_pbr', 'Over': 'srn_placeable'}]}), encoding='utf-8')
        tga(self.pack / 'crate.tga', 64, 64); dds(top / 'crate.dds', 64, 64, 'DXT1', b'\0' * 8)
        run = lambda: check.run(self.repo, ['srn_plc_pbr'], models=False)['problems']
        self.assertIn('does not say what it was made from', run()[0])
        check.record_bases(self.repo, 'srn_plc_pbr', 'srn_placeable', ['crate'])
        self.assertEqual(run(), [])
        tga(self.pack / 'crate.tga', 64, 64, value=101)  # the base picture is repaired after the companion was built
        self.assertIn('rebuild it', run()[0])

    def test_a_map_shorter_than_its_levels_is_found(self):
        tga(self.pack / 'crate.tga', 128, 128); material(self.pack, 'crate'); maps(self.pack, 'crate', 64)
        path = self.pack / 'crate_s.dds'; path.write_bytes(path.read_bytes()[:128])          # its header alone, mip count intact
        self.assertTrue(any('crate_s.dds' in one and 'bytes shorter' in one for one in self.problems()))

    def test_a_base_checked_alone_is_checked_with_its_companions_materials(self):
        top = self.repo / 'srn_plc_pbr'; top.mkdir()
        (self.repo / 'hakbuilder.json').write_text(json.dumps({'HakList': [], 'Overlays': [{'Pack': 'srn_plc_pbr', 'Over': 'srn_placeable'}]}), encoding='utf-8')
        tga(self.pack / 'crate.tga', 128, 128); material(self.pack, 'crate'); maps(self.pack, 'crate', 64)
        material(top, 'crate', glow=True)                                                   # the drawn material names a glow no pack holds
        told = check.run(self.repo, ['srn_placeable'], models=False)
        self.assertEqual(told['materials'], 1)
        self.assertTrue(any('srn_plc_pbr/crate.mtr' in one and 'crate_i' in one for one in told['problems']))

    def test_a_companion_txi_is_held_to_its_base_too(self):
        top = self.repo / 'srn_plc_pbr'; top.mkdir()
        (self.repo / 'hakbuilder.json').write_text(json.dumps({'HakList': [], 'Overlays': [{'Pack': 'srn_plc_pbr', 'Over': 'srn_placeable'}]}), encoding='utf-8')
        (self.pack / 'glass.txi').write_text('envmaptexture a\n', encoding='ascii'); (top / 'glass.txi').write_text('envmaptexture a\n', encoding='ascii')
        run = lambda: check.run(self.repo, ['srn_plc_pbr'], models=False)['problems']
        self.assertIn('does not say what it was made from', run()[0])
        check.record_bases(self.repo, 'srn_plc_pbr', 'srn_placeable', ['glass'])
        self.assertEqual(run(), [])
        (self.pack / 'glass.txi').write_text('envmaptexture b\n', encoding='ascii')
        self.assertIn('rebuild it', run()[0])


class KeptPictures(unittest.TestCase):
    def test_pictures_the_user_kept_are_unchanged(self):
        import hashlib
        repo = Path(__file__).resolve().parents[2]
        kept = json.loads((repo / 'docs' / 'pbr' / 'kept-pictures.json').read_text(encoding='utf-8'))['pictures']
        changed = [path for path, one in kept.items() if hashlib.sha256((repo / path).read_bytes()).hexdigest() != one['sha256']]
        self.assertEqual(changed, [], 'a kept picture was replaced: see docs/pbr/kept-pictures.json')


class PackLists(unittest.TestCase):
    """Every module pack list that loads srn_placeable loads its companion right above it (plan, Packs): reviews built
    without it showed placeables without their materials (follow-up to PRs 212-217)."""

    def test_the_companion_sits_above_srn_placeable_wherever_it_is_listed(self):
        import ast
        repo = Path(__file__).resolve().parents[2]

        def haks_of(path):  # read from the source, not imported: the pbr suite stays clear of the client modules
            for node in ast.walk(ast.parse((repo / path).read_text(encoding='utf-8'))):
                if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'HAKS' for target in node.targets):
                    return list(ast.literal_eval(node.value))
            raise AssertionError(f'{path} has no HAKS')
        lists = {f'{path} HAKS': haks_of(path) for path in ('tools/envkit/toolset.py', 'tools/tilekit/review.py')}
        for path in sorted(list((repo / 'docs').rglob('*.json')) + list((repo / 'test-modules').rglob('fixture.json'))):
            try:
                data = json.loads(path.read_text(encoding='utf-8-sig'))
            except (ValueError, UnicodeDecodeError):
                continue
            if isinstance(data, dict) and isinstance(data.get('haks'), list) and all(isinstance(one, str) for one in data['haks']):
                lists[path.relative_to(repo).as_posix()] = data['haks']
        wrong = [name for name, haks in lists.items() if 'srn_placeable' in haks
                 and haks.index('srn_placeable') - 1 != (haks.index('srn_plc_pbr') if 'srn_plc_pbr' in haks else -2)]
        self.assertEqual(wrong, [])


if __name__ == '__main__':
    unittest.main()
