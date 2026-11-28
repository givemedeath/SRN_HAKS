"""A base-game tileset is copied under a new name: its own models renamed everywhere, shared models and textures left."""
import unittest

from tools.tilekit import based

SET = ('[GENERAL]\r\nName=TIB01\r\nInterior=1\r\n\r\n[TERRAIN0]\r\nName=Wall\r\n\r\n[TILES]\r\nCount=2\r\n\r\n'
       '[TILE0]\r\nModel=TIB01_A01_01\r\nTopLeft=Wall\r\n\r\n[TILE1]\r\nModel=tall_a01_01\r\nTopLeft=Wall\r\n')
EDGE = '2DA V2.0\r\n\r\n       Corner1  Edge  Corner2  Height  Model\r\n0      wall     ****  wall     0       TIB01_Z02_01\r\n'


class Copy(unittest.TestCase):
    def test_the_set_s_own_models_and_edge_models_are_named_anew_and_shared_ones_kept(self):
        mapped = based.names(SET, EDGE, 'tib01', 'sxc01')
        self.assertEqual(mapped, {'tib01_a01_01': 'sxc01_a01_01', 'tib01_z02_01': 'sxc01_z02_01'})
        with self.assertRaisesRegex(ValueError, '16 characters'):
            based.names(SET, EDGE, 'tib01', 'a_long_new_name')

    def test_a_model_and_its_nodes_are_named_anew_and_textures_left(self):  # the main lights are found by the model's name
        mapped = {'tib01_a01_01': 'sxc01_a01_01'}
        text = 'newmodel tib01_a01_01\nnode light TIB01_A01_01ml1\n  parent TIB01_A01_01\n  bitmap tib01_lava\n'
        self.assertEqual(based.renamed(text, mapped), 'newmodel sxc01_a01_01\nnode light sxc01_a01_01ml1\n  parent sxc01_a01_01\n  bitmap tib01_lava\n')

    def test_the_set_file_names_the_copy_and_ends_its_lines_crlf(self):
        made = based.set_file(SET.replace('\r\n', '\n'), based.names(SET, EDGE, 'tib01', 'sxc01'), 'tib01', 'sxc01')
        self.assertIn('Model=sxc01_a01_01\r\n', made); self.assertIn('Model=tall_a01_01\r\n', made)
        self.assertIn('Name=SXC01\r\n', made); self.assertIn('Name=Wall\r\n', made)
        self.assertNotIn('\n', made.replace('\r\n', ''))

    def test_area_map_pictures_take_names_of_their_own(self):
        tib = SET.replace('TopLeft=Wall\r\n\r\n[TILE1]', 'TopLeft=Wall\r\nImageMap2D=miib01_a02\r\n\r\n[TILE1]').replace('Model=tall_a01_01\r\n', 'Model=tall_a01_01\r\nImageMap2D=MI_tall_a01\r\n')
        self.assertEqual(based.minimap_names(tib, 'tib01', 'sxc01'), {'miib01_a02': 'mi_sxc01_a02'})  # the shared tile's stays the game's
        self.assertEqual(based.minimap_names(tib.replace('MI_tall_a01', 'miib01_a05'), 'tib01', 'sxc01'), {'miib01_a02': 'mi_sxc01_a02', 'miib01_a05': 'mi_sxc01_a05'})
        self.assertEqual(based.minimap_names('[TILE0]\r\nImageMap2D=MI_tsw01_a01_01\r\n', 'tsw01', 'sxs01'), {'mi_tsw01_a01_01': 'mi_sxs01_a01_01'})

    def test_the_palette_names_the_copies(self):
        document = {'MAIN': {'value': [{'LIST': {'value': [{'RESREF': {'type': 'resref', 'value': 'TIB01_A01_01'}}, {'RESREF': {'type': 'resref', 'value': 'tall_a01_01'}}]}}]}}
        made = based.palette(document, {'tib01_a01_01': 'sxc01_a01_01'})
        self.assertEqual([one['RESREF']['value'] for one in made['MAIN']['value'][0]['LIST']['value']], ['sxc01_a01_01', 'tall_a01_01'])


if __name__ == '__main__':
    unittest.main()
