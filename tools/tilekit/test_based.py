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
        # a tile model of a full 16 is lost by the Toolset on saving its area (the Motorpool Garage, 2026-12-02); an edge model may be 16
        with self.assertRaisesRegex(ValueError, 'tile models past 15.*: sxcrypt01_a01_01$'):
            based.names(SET, EDGE, 'tib01', 'sxcrypt01')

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

    def test_two_pictures_never_share_a_copy_s_name(self):  # review: one would overwrite the other
        with self.assertRaisesRegex(ValueError, 'share'):
            based.minimap_names('[TILE0]\r\nImageMap2D=miib01_a02\r\n[TILE1]\r\nImageMap2D=mi_tib01_a02\r\n', 'tib01', 'sxc01')

    def test_a_set_read_with_bare_line_ends_is_pointed_at_its_pictures_and_written_crlf(self):  # review: it was left as it was
        import tempfile
        from pathlib import Path
        from unittest import mock
        with tempfile.TemporaryDirectory() as folder:
            pack = Path(folder) / 'srn_t_sxc01'; pack.mkdir(); (pack / 'sxc01.set').write_bytes(b'[TILE0]\nImageMap2D=miib01_a02\n')

            def extract(game, wanted, work, **more):
                for name in wanted:
                    (Path(work) / name).write_bytes(b'tga')
            with mock.patch.object(based, 'extract', extract):
                self.assertEqual(based.minimaps(folder, 'game', 'tib01', 'sxc01'), {'miib01_a02': 'mi_sxc01_a02'})
            self.assertEqual((pack / 'sxc01.set').read_bytes(), b'[TILE0]\r\nImageMap2D=mi_sxc01_a02\r\n')
            self.assertTrue((pack / 'mi_sxc01_a02.tga').is_file())

    def test_a_copy_without_an_edge_table_is_made_and_one_that_fails_leaves_nothing(self):  # review
        import tempfile
        from pathlib import Path
        from unittest import mock
        game = {'tst01.set': b'[GENERAL]\r\nName=TST01\r\n[TILES]\r\nCount=1\r\n[TILE0]\r\nModel=tst01_a01_01\r\nImageMap2D=mi_tst01_a01_01\r\n',
                'tst01palstd.itp': b'itp', 'tst01_a01_01.mdl': b'newmodel tst01_a01_01\r\nbeginmodelgeom tst01_a01_01\r\nendmodelgeom tst01_a01_01\r\ndonemodel tst01_a01_01\r\n',
                'tst01_a01_01.wok': b'node aabb tst01_a01_01\r\nendnode\r\n', 'mi_tst01_a01_01.tga': b'tga'}

        def extract(_, wanted, work, *, optional=()):
            Path(work).mkdir(parents=True, exist_ok=True)
            for name in wanted:
                if name in game:
                    (Path(work) / name).write_bytes(game[name])
                elif name not in optional:
                    raise ValueError(f'{name} is not in the game')

        def run(tool, arguments, **more):
            arguments = [str(one) for one in arguments]
            if '-k' in arguments:
                return b'{}'
            Path(arguments[arguments.index('-o') + 1]).write_bytes(b'itp')
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(based, 'extract', extract), mock.patch.object(based, '_run', run):
            (Path(folder) / 'srn_2da').mkdir()
            told = based.copy(folder, 'game', 'tst01', 'xyz01', None, None)  # all ASCII: no Blender asked for
            self.assertEqual((told['models'], told['minimaps'], told['edge']), (1, 1, None))
            pack = Path(folder) / 'srn_t_xyz01'
            self.assertEqual(sorted(path.name for path in pack.iterdir()), ['mi_xyz01_a01_01.tga', 'xyz01.set', 'xyz01_a01_01.mdl', 'xyz01_a01_01.wok', 'xyz01palstd.itp'])
            self.assertFalse((Path(folder) / 'srn_2da' / 'xyz01_edge.2da').exists())
            del game['mi_tst01_a01_01.tga']  # a picture the game lacks: the copy fails, and leaves no pack to block a retry
            with self.assertRaisesRegex(ValueError, 'not in the game'):
                based.copy(folder, 'game', 'tst01', 'abc01', 'blender', 'addon')
            self.assertFalse((Path(folder) / 'srn_t_abc01').exists())

    def test_the_palette_names_the_copies(self):
        document = {'MAIN': {'value': [{'LIST': {'value': [{'RESREF': {'type': 'resref', 'value': 'TIB01_A01_01'}}, {'RESREF': {'type': 'resref', 'value': 'tall_a01_01'}}]}}]}}
        made = based.palette(document, {'tib01_a01_01': 'sxc01_a01_01'})
        self.assertEqual([one['RESREF']['value'] for one in made['MAIN']['value'][0]['LIST']['value']], ['sxc01_a01_01', 'tall_a01_01'])


if __name__ == '__main__':
    unittest.main()
