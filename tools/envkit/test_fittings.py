"""Fittings built in code: each piece's measures, its faces and its maps."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from . import convert, fittings

SIZES = {'booth1': (1.0, 0.62, 1.1), 'booth2': (2.0, 0.62, 1.1), 'boothCorner': (1.62, 1.62, 1.1), 'ventCeiling': (0.6, 0.6, 0.07), 'ventWall': (0.6, 0.07, 0.6),
         'cafeSquare': (0.7, 0.7, 0.75), 'cafeRound': (0.8, 0.8, 0.75), 'cocktail': (0.72, 0.72, 1.1), 'meetingTable': (2.4, 1.1, 0.75), 'arcade': (0.72, 0.75, 1.75), 'boothTable': (1.4, 0.75, 0.75)}

# The pack's name of each piece: nine generated Happenstance props' own, and three more (2026-12-08).
PUBLISHED = {'ek_hs_booth': 'booth2', 'ek_hs_booth1': 'booth1', 'ek_hs_boothcnr': 'boothCorner', 'ek_hs_vent': 'ventWall', 'ek_hs_ventc': 'ventCeiling', 'ek_hs_fan': 'fan',
             'ek_hs_meeting': 'meetingTable', 'ek_hs_cafesq': 'cafeSquare', 'ek_hs_caferd': 'cafeRound', 'ek_hs_cocktail': 'cocktail', 'ek_hs_arterm': 'arcade', 'ek_hs_boothtbl': 'boothTable'}


class FittingsTest(unittest.TestCase):
    def test_every_piece_stands_over_its_middle_at_its_size_and_is_light(self):
        for piece in fittings.PIECES:
            vertices, normals, uvs, faces = fittings.mesh(piece); low, high = vertices.min(0), vertices.max(0)
            self.assertAlmostEqual(float(low[2]), 0.0, msg=piece); np.testing.assert_allclose(low[:2], -high[:2], atol=1e-9, err_msg=piece)
            if piece in SIZES:
                np.testing.assert_allclose(high - low, SIZES[piece], atol=1e-6, err_msg=piece)
            self.assertLess(len(faces), 1000, piece)  # the generated ones had 12,000 to 40,000
            np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1.0, atol=1e-9, err_msg=piece)
            self.assertTrue(((uvs >= 0) & (uvs <= 1)).all(), piece)
            a, b, c = (vertices[faces[:, index]] for index in range(3)); across = np.cross(b - a, c - a)
            self.assertTrue((np.einsum('ij,ij->i', across, normals[faces].sum(1)) > 0).all(), piece)  # every face is seen from the side its normals point to

    def test_booth_pieces_share_a_section_and_their_pictures(self):
        """Seating that has to join: the generated bench and corner came out in two leathers on two bases."""
        one, two, corner = (fittings.mesh(piece)[0] for piece in fittings.BOOTHS)
        section = lambda points: sorted({(round(float(d), 4), round(float(z), 4)) for d, z in points})
        ends = section((one[np.isclose(one[:, 0], one[:, 0].max())][:, 1:] - [one[:, 1].min(), 0]))
        self.assertEqual(ends, section(two[np.isclose(two[:, 0], two[:, 0].max())][:, 1:] - [two[:, 1].min(), 0]))
        self.assertEqual(ends, section(corner[np.isclose(corner[:, 0], corner[:, 0].max())][:, 1:] - [corner[:, 1].min(), 0]))  # a corner's open end is a bench's
        self.assertEqual(fittings._made('booth1')[1].patches, fittings._made('boothCorner')[1].patches)
        stated = fittings.blocks('boothCorner'); polygons = [convert.hull(block) for block in stated]
        self.assertEqual(len(convert.outside(corner, polygons, convert.BLOCK_SLACK)), 0); self.assertEqual(len(convert.outside([[0.4, 0.4]], polygons)), 1)  # its crook is floor
        self.assertIsNone(fittings.blocks('booth2'))

    def test_maps_are_whole_and_what_gives_light_is_lit(self):
        maps = fittings.maps('cocktail', 0)
        for name, picture in maps.items():
            self.assertEqual(picture.shape[:2], (fittings.SIZE, fittings.SIZE), name); self.assertTrue(np.isfinite(picture).all() and picture.min() >= 0 and picture.max() <= 1, name)
        np.testing.assert_array_equal(maps['base_color'], fittings.maps('cocktail', 0)['base_color'])  # a seed gives the same pictures again
        self.assertEqual([piece for piece in fittings.PIECES if fittings.lit(piece)], ['cocktail', 'arcade'])
        x, y, columns, rows = fittings._made('cocktail')[1].patches['glow']; tube = maps['base_color'][y + rows // 2, x + columns // 2]
        self.assertGreater(float(tube.max()), 0.9)
        x, y, columns, rows = fittings._made('arcade')[1].patches['screen']; screen = fittings.maps('arcade', 0)['base_color'][y:y + rows, x:x + columns]
        self.assertGreater(float((screen.min(2) > 0.8).mean()), 0.01); self.assertLess(float((screen.max(2) > 0.5).mean()), 0.5)  # letters of light on a dark field

    def test_a_piece_is_written_as_a_model_folder(self):
        with tempfile.TemporaryDirectory() as root:
            record = fittings.build(Path(root) / 'fan-s0', 'fan'); folder = Path(root) / 'fan-s0'
            self.assertEqual(sorted(path.name for path in folder.iterdir()), ['fittings.json', 'model.glb', 'texture_0_base_color.png', 'texture_0_metallic.png', 'texture_0_normal.png', 'texture_0_roughness.png'])
            self.assertEqual(json.loads((folder / 'fittings.json').read_text(encoding='utf-8'))['piece'], 'fan'); self.assertEqual(record['kind'], 'envkit-fittings')
            with self.assertRaisesRegex(ValueError, 'A fitting is one of'):
                fittings.build(Path(root) / 'x', 'sofa')

    def test_the_published_props_are_the_builders_own(self):
        """The Happenstance set reads these pieces: its heights, lit boxes and blocks are of the pieces as they are built."""
        models = json.loads((Path(__file__).parent / 'sets' / 'happenstance-game.json').read_text(encoding='utf-8'))['models']
        self.assertEqual(sorted(PUBLISHED.values()), sorted(fittings.PIECES))
        for name, piece in PUBLISHED.items():
            entry = models[name]; height = round(float(fittings.mesh(piece)[0][:, 2].max()), 4)
            self.assertEqual(entry['source'], f'fittings/{piece.lower()}-s0', name); self.assertEqual(entry['height'], height, name)
            self.assertIs(entry['square'], False, name); self.assertEqual(entry['measuredAt'], {key: entry[key] for key in ('height', 'lift', 'square') if key in entry}, name)
            self.assertEqual(entry.get('lit', []), fittings.lit(piece), name); self.assertEqual(entry.get('blocks'), fittings.blocks(piece), name)
        for name, skin in (('ek_hs_booth1', 'ek_hs_booth'), ('ek_hs_boothcnr', 'ek_hs_booth'), ('ek_hs_ventc', 'ek_hs_vent')):  # one picture set for what is painted alike
            self.assertEqual(models[name]['skin'], skin); np.testing.assert_array_equal(fittings.maps(PUBLISHED[name], 0)['base_color'], fittings.maps(PUBLISHED[skin], 0)['base_color'])


if __name__ == '__main__':
    unittest.main()
