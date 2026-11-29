import json
import re
import tempfile
import unittest
from pathlib import Path

from tools.tilekit import retexture

REPO = Path(__file__).resolve().parents[2]
MODEL = """newmodel t_a01\r
beginmodelgeom t_a01\r
node dummy t_a01\r
  parent NULL\r
endnode\r
node trimesh floor\r
  parent t_a01\r
  ambient 1.0 1.0 1.0 \r
  diffuse 1.0 1.0 1.0\r
  selfillumcolor 0.0 0.0 0.0\r
  bitmap D_Ground03\r
endnode\r
node trimesh edge\r
  parent t_a01\r
  bitmap d_ground03b\r
endnode\r
node trimesh lamp\r
  parent t_a01\r
  ambient 1.0 0.02 0.02 \r
  Diffuse 0.7 0.0 0.0\r
  selfillumcolor 1.0 0.0 0.0 \r
  bitmap sign\r
endnode\r
node trimesh post\r
  parent t_a01\r
  ambient 0.5 0.4 0.1\r
  diffuse 0.5 0.4 0.1\r
  selfillumcolor 0.0 0.0 0.0\r
  bitmap sign\r
endnode\r
node aabb walk\r
  parent t_a01\r
  bitmap d_ground03\r
  verts 1\r
    0 0 0\r
endnode\r
endmodelgeom t_a01\r
newanim animloop01 t_a01\r
  node trimesh lamp\r
    parent t_a01\r
    selfillumcolor 1.0 0.0 0.0\r
  endnode\r
doneanim animloop01 t_a01\r
donemodel t_a01\r
"""
SET = "[GENERAL]\nName=t\n[TILES]\nCount=1\n[TILE0]\nModel=t_a01\n"


class Retexture(unittest.TestCase):
    def test_a_mesh_draws_the_copy_and_a_texture_of_a_longer_name_is_left(self):
        text, used = retexture.renamed(MODEL, {'d_ground03': 'fcx_ground03'})
        self.assertEqual(used, {'d_ground03': 'fcx_ground03'})
        self.assertEqual(len(re.findall(r'bitmap fcx_ground03\r', text)), 1)  # the floor
        self.assertIn('node aabb walk\r\n  parent t_a01\r\n  bitmap d_ground03\r', text)  # the walkmesh is left
        self.assertIn('bitmap d_ground03b\r', text)
        self.assertEqual(retexture.renamed(text, {'d_ground03': 'fcx_ground03'}), (text, {}))

    def test_a_coloured_mesh_turns_white_and_glows_white_only_where_it_glowed(self):
        text, meshes = retexture.whitened(MODEL, ['SIGN'])
        self.assertEqual(meshes, ['lamp', 'post'])
        lamp = text[text.index('node trimesh lamp'):text.index('node trimesh post')]; post = text[text.index('node trimesh post'):text.index('node aabb')]
        self.assertEqual(re.findall(r'(?i)(?:ambient|diffuse|selfillumcolor) ([^\r]*)\r', lamp), ['1.0 1.0 1.0 ', '1.0 1.0 1.0', '1.0 1.0 1.0 '])
        self.assertEqual(re.findall(r'(?i)(?:ambient|diffuse|selfillumcolor) ([^\r]*)\r', post), ['1.0 1.0 1.0', '1.0 1.0 1.0', '0.0 0.0 0.0'])
        self.assertIn('    selfillumcolor 1.0 0.0 0.0\r', text)  # an animation is left as it is
        self.assertIn('  ambient 1.0 1.0 1.0 \r\n  diffuse 1.0 1.0 1.0\r\n  selfillumcolor 0.0 0.0 0.0\r\n  bitmap D_Ground03', text)  # another texture's mesh too
        self.assertEqual(retexture.whitened(text, ['sign']), (text, []))
        with self.assertRaisesRegex(ValueError, 'lamp'):  # a glow that is no colour is refused by its mesh's name
            retexture.whitened(MODEL.replace('selfillumcolor 1.0 0.0 0.0 \r', 'selfillumcolor 1.0 red 0.0 \r'), ['sign'])

    def test_a_mesh_that_glowed_goes_dark_and_one_that_did_not_is_left(self):  # the caverns' lava drawn as rock
        text, meshes = retexture.darkened(MODEL, ['SIGN'])
        self.assertEqual(meshes, ['lamp'])
        lamp = text[text.index('node trimesh lamp'):text.index('node trimesh post')]
        self.assertEqual(re.findall(r'(?i)(?:ambient|diffuse|selfillumcolor) ([^\r]*)\r', lamp), ['1.0 0.02 0.02 ', '0.7 0.0 0.0', '0.0 0.0 0.0 '])
        self.assertIn('    selfillumcolor 1.0 0.0 0.0\r', text)  # an animation is left as it is
        self.assertEqual(retexture.darkened(text, ['sign']), (text, []))
        with self.assertRaisesRegex(ValueError, 'white or dark'):
            retexture.checked({'white': ['sign'], 'dark': ['Sign']})

    def test_a_dark_mesh_s_animated_glow_goes_dark_too(self):  # review: a glow key would light it again
        keyed = MODEL.replace('    selfillumcolor 1.0 0.0 0.0\r\n', '    selfillumcolorkey 2\r\n      0.0 1.0 0.5 0.0\r\n      1.5 0.9 0.4 0.0\r\n', 1)
        text, meshes = retexture.darkened(keyed, ['SIGN'])
        self.assertEqual(meshes, ['lamp'])
        self.assertIn('    selfillumcolorkey 2\r\n      0.0 0.0 0.0 0.0\r\n      1.5 0.0 0.0 0.0\r\n', text)

    def test_a_dark_mesh_glowing_only_by_its_animation_goes_dark(self):  # review: pulsing lava with no glow set
        unlit = MODEL.replace('  selfillumcolor 1.0 0.0 0.0 \r', '  selfillumcolor 0.0 0.0 0.0 \r', 1)
        self.assertNotEqual(unlit, MODEL)
        keyed = unlit.replace('    selfillumcolor 1.0 0.0 0.0\r\n', '    selfillumcolorbezierkey 1\r\n      0.0 1.0 0.5 0.0 0.2 0.1 0.0 0.2 0.1 0.0\r\n', 1)
        text, meshes = retexture.darkened(keyed, ['SIGN'])
        self.assertEqual(meshes, ['lamp'])
        self.assertIn('      0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0 0.0\r\n', text)  # the tangents too
        self.assertEqual(retexture.darkened(text, ['SIGN']), (text, []))

    def test_an_emitter_colour_of_too_few_numbers_and_a_bad_name_are_refused(self):  # review
        smoke = MODEL.replace('endmodelgeom', 'node emitter puff\r\n  parent t_a01\r\n  colorStart 0.53 0.33 0.26\r\n  colorEnd\r\n  texture fxpa_smoke01\r\nendnode\r\nendmodelgeom', 1)
        with self.assertRaisesRegex(ValueError, 'puff: its colorEnd is not three numbers'):
            retexture.smoked(smoke, {'fxpa_smoke01': '0.3 0.31 0.33'})
        with self.assertRaisesRegex(ValueError, 'at most 16'):
            retexture.emitter_colours({'emitters': {'fxpa smoke01': '0.3 0.3 0.3'}})

    def test_a_mesh_named_in_other_case_by_its_animation_is_listed_once(self):  # review
        keyed = MODEL.replace('  node trimesh lamp\r\n', '  node trimesh LAMP\r\n', 1).replace('    selfillumcolor 1.0 0.0 0.0\r\n', '    selfillumcolorkey 1\r\n      0.0 1.0 0.5 0.0\r\n', 1)
        self.assertEqual(retexture.darkened(keyed, ['sign'])[1], ['lamp'])

    def test_an_emitter_turning_warm_as_it_rises_is_refused(self):  # review: only its start colour is set
        smoke = MODEL.replace('endmodelgeom', 'node emitter puff\r\n  parent t_a01\r\n  colorStart 0.53 0.33 0.26\r\n  colorMid 0.5 0.3 0.2\r\n  texture fxpa_smoke01\r\nendnode\r\nendmodelgeom', 1)
        with self.assertRaisesRegex(ValueError, 'colorMid 0.5 0.3 0.2 is not grey'):
            retexture.smoked(smoke, {'fxpa_smoke01': '0.3 0.31 0.33'})

    def test_an_emitter_of_a_texture_starts_in_its_new_colour(self):  # the caverns' smoke rose lava-orange
        smoke = MODEL.replace('endmodelgeom', 'node emitter puff\r\n  parent t_a01\r\n  colorStart 0.53 0.33 0.26\r\n  colorEnd 0 0 0\r\n  texture FXPA_Smoke01\r\nendnode\r\nnode emitter spark\r\n  parent t_a01\r\n  colorStart 1 1 0\r\n  texture fxpa_spark\r\nendnode\r\nendmodelgeom', 1)
        colours = retexture.emitter_colours({'emitters': {'fxpa_smoke01': '0.3 0.31 0.33'}})
        text, emitters = retexture.smoked(smoke, colours)
        self.assertEqual(emitters, ['puff'])
        self.assertIn('  colorStart 0.3 0.31 0.33\r\n  colorEnd 0 0 0\r\n', text); self.assertIn('  colorStart 1 1 0\r\n', text)
        self.assertEqual(retexture.smoked(text, colours), (text, []))  # the same colour again changes nothing
        self.assertEqual(text.replace('0.3 0.31 0.33', '0.53 0.33 0.26'), smoke)
        with self.assertRaisesRegex(ValueError, 'three numbers'):
            retexture.emitter_colours({'emitters': {'fxpa_smoke01': 'grey'}})

    def test_a_list_names_textures_a_model_can_carry(self):
        with self.assertRaises(ValueError):
            retexture.checked({'copies': {'d_ground03': 'a_name_longer_than_a_resref'}})
        with self.assertRaises(ValueError):
            retexture.checked({'copies': {'a': 'c', 'b': 'C'}})
        with self.assertRaises(ValueError):
            retexture.checked({})

    def test_write_changes_the_set_s_own_tiles_and_leaves_shared_ones(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            for pack, name in (('srn_t_t', 't'), ('srn_t_u', 'u')):
                (repo / pack).mkdir(); (repo / pack / f'{name}.set').write_text(SET, encoding='cp1252')
            (repo / 'srn_t_common').mkdir(); (repo / 'srn_t_common' / 't_a01.mdl').write_bytes(MODEL.encode('cp1252'))
            spec = {'copies': {'d_ground03': 'fcx_ground03'}, 'white': ['sign']}
            self.assertEqual(retexture.write(repo, 't', spec, repo / 'out'), {'t_a01': 'shared with u'})
            self.assertFalse((repo / 'out' / 't_a01.mdl').exists())
            told = retexture.write(repo, 't', spec, repo / 'out', shared=['U'])
            self.assertEqual(told, {'t_a01': {'copies': {'d_ground03': 'fcx_ground03'}, 'white': ['lamp', 'post']}})
            self.assertIn(b'bitmap fcx_ground03\r', (repo / 'out' / 't_a01.mdl').read_bytes())
            self.assertEqual(retexture.write(repo, 't', spec, repo / 'out', shared=['u']), {})  # the copy in the folder is the one read
            with self.assertRaisesRegex(ValueError, "u's, not t's"):  # another tileset's list
                retexture.write(repo, 't', {**spec, 'tileset': 'u'}, repo / 'other', shared=['u'])
            both = {'tileset': 'T', 'copies': {'sign': 'fcx_sign'}, 'white': ['sign']}  # copied and whitened: found under its copy's name
            self.assertEqual(retexture.write(repo, 't', both, repo / 'both', shared=['u']), {'t_a01': {'copies': {'sign': 'fcx_sign'}, 'white': ['lamp', 'post']}})
            lava = {'copies': {'sign': 'sxc_sign'}, 'dark': ['sign']}  # darkened under its copy's name too
            self.assertEqual(retexture.write(repo, 't', lava, repo / 'lava', shared=['u']), {'t_a01': {'copies': {'sign': 'sxc_sign'}, 'dark': ['lamp']}})

    def test_the_caverns_and_sewers_draw_copies_their_material_spec_makes(self):  # srx02 release D: no base-game texture changed in place
        materials = {name: how for tileset in ('sxc01', 'sxs01') for name, how in json.loads((REPO / 'docs' / 'tilesets' / tileset / 'materials.json').read_text(encoding='utf-8'))['textures'].items()}
        made = {name: how['copy'] for name, how in materials.items()}
        listed = {}
        for tileset in ('sxc01', 'sxs01'):
            copies, white, dark = retexture.checked(json.loads((REPO / 'docs' / 'tilesets' / tileset / 'retexture.json').read_text(encoding='utf-8')))
            self.assertTrue(all(new.startswith(tileset + '_') for new in copies.values()), tileset)
            self.assertEqual(white, []); listed.update({new: old for old, new in copies.items()})
            self.assertEqual(set(dark) - set(copies), set())
        self.assertEqual(listed, made)

    def test_the_futuristic_city_s_list_fits_its_materials_and_tiles(self):
        spec = json.loads((REPO / 'docs' / 'tilesets' / 'fcx01' / 'retexture.json').read_text(encoding='utf-8'))
        copies, white, _ = retexture.checked(spec)
        materials = json.loads((REPO / 'docs' / 'tilesets' / 'fcx01' / 'materials.json').read_text(encoding='utf-8'))['textures']
        for old, new in copies.items():  # a copy is made by the material spec, from the texture it stands in for
            self.assertEqual(materials.get(new, {}).get('copy'), old, new)
            self.assertNotIn(old, materials, f'{old} would be restyled for every tileset that draws it')
        drawn = set()
        for pack in ('srn_t_fcx01', 'sources/srn_t_fcx01'):
            for model in (REPO / pack).glob('*.mdl'):
                data = model.read_bytes()
                if not data.startswith(b'\0'):
                    drawn |= {one.lower() for one in re.findall(r'(?im)^[ \t]*(?:bitmap|texture0)[ \t]+(\S+)', data.decode('cp1252'))}
        # before the list is applied the tiles draw the shared textures, afterwards their copies
        self.assertEqual(spec['tileset'], 'fcx01')
        for old, new in copies.items():
            self.assertTrue(old.lower() in drawn or new.lower() in drawn, old)
            if new.lower() in drawn:  # applied: no tile of the set is left on the shared texture, among the others on the copy
                self.assertNotIn(old.lower(), drawn, f'a Futuristic City tile still draws {old}')
        self.assertEqual(sorted(one for one in white if one.lower() not in drawn), [])


if __name__ == '__main__':
    unittest.main()
