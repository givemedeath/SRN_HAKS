"""A bar counter's pieces are one cross-section: they meet at their joints, and their maps repeat a panel at a time."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from . import bar, convert, local


def _outline(piece, joint):
    """The corners of a piece that lie on the cut at `joint`, as (across the counter, height), rounded to a millimetre."""
    x, y, heading = joint; vertices = bar.mesh(piece)[0]; along = np.radians(heading)
    out = (vertices[:, 0] - x) * np.cos(along) + (vertices[:, 1] - y) * np.sin(along)
    across = -(vertices[:, 0] - x) * np.sin(along) + (vertices[:, 1] - y) * np.cos(along)
    return {(round(abs(float(a)), 3), round(float(z), 3)) for a, z in zip(across[np.abs(out) < 1e-6], vertices[np.abs(out) < 1e-6, 2])}


class BarTest(unittest.TestCase):
    def test_every_piece_is_the_counters_height_and_depth_and_stands_over_its_middle(self):
        for piece in bar.PIECES:
            vertices, normals, uvs, faces = bar.mesh(piece); low, high = vertices.min(0), vertices.max(0)
            self.assertAlmostEqual(float(high[2]), bar.HEIGHT, msg=piece); self.assertAlmostEqual(float(low[2]), 0.0, msg=piece)
            np.testing.assert_allclose(low[:2] + high[:2], 0.0, atol=1e-9, err_msg=piece)  # where a conversion stands it: its joints hold
            self.assertTrue(0.0 <= uvs.min() and uvs.max() <= 1.0, piece)  # no face runs past the maps' edge: the game does not repeat them
            np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1.0, atol=1e-9, err_msg=piece)
        self.assertEqual(float(np.ptp(bar.mesh('straight3')[0][:, 0])), 3 * bar.MODULE)
        self.assertAlmostEqual(float(np.ptp(bar.mesh('straight1')[0][:, 1])), 2 * bar.REACH)
        with self.assertRaisesRegex(ValueError, 'A piece of bar is one of'):
            bar.mesh('zigzag')

    def test_pieces_meet_in_one_outline_at_every_joint(self):
        """What a generated set of pieces never did: each cut shows the same section, whichever piece it is cut from."""
        wanted = _outline('straight1', bar.joints('straight1')[0])
        self.assertIn((bar.REACH, bar.HEIGHT), wanted); self.assertIn((bar.FOOT, 0.0), wanted)
        for piece in bar.PIECES:
            for joint in bar.joints(piece):
                self.assertTrue(wanted <= _outline(piece, joint) or piece == 'end', (piece, joint))
        # An end rounds off both sides of the run it closes: its outline at the joint is the front half's, either side.
        self.assertEqual({point for point in _outline('end', bar.joints('end')[0]) if point[0] > 0.01}, {point for point in wanted if point[0] > 0.01})
        self.assertEqual(bar.joints('cornerOut'), [(-0.7, 0.35, 180.0), (0.35, -0.7, -90.0)])  # a quarter turn, to a round measure
        self.assertEqual(bar.joints('cornerIn'), [(-0.7, -0.35, 180.0), (0.35, 0.7, 90.0)])

    def test_every_face_is_wound_to_be_seen_from_outside(self):
        for piece in bar.PIECES:
            vertices, normals, _, faces = bar.mesh(piece)
            across = np.cross(vertices[faces[:, 1]] - vertices[faces[:, 0]], vertices[faces[:, 2]] - vertices[faces[:, 0]])
            self.assertTrue((np.einsum('ij,ij->i', across, normals[faces].sum(1)) > 0).all(), piece)

    def test_a_corners_customers_stand_outside_or_inside_its_curve(self):
        for piece, outside in (('cornerOut', True), ('cornerIn', False)):
            vertices, normals, uvs, faces = bar.mesh(piece); top, bottom = bar.BANDS['panel']
            panelled = np.unique(faces[((uvs[faces][:, :, 1] * bar.SIZE > top) & (uvs[faces][:, :, 1] * bar.SIZE < bottom)).all(1)])
            joints = bar.joints(piece); middle = np.array([joints[0][0], joints[1][1]])  # the curve's own middle
            reach = np.linalg.norm(vertices[panelled][:, :2] - middle, axis=1)
            self.assertEqual(bool(np.median(reach) > bar.RADIUS), outside, piece)

    def test_its_maps_repeat_a_module_at_a_time_and_a_style_is_only_its_materials(self):
        for style in bar.STYLES:
            colour = bar.maps(style, 1)['base_color'] * 255
            for band in ('top', 'panel', 'back', 'plinth', 'lip'):
                top, bottom = bar.BANDS[band]; part = colour[top:bottom]
                # From the last column to the first little more than from one to the next there, at the post's middle, or anywhere.
                seam = np.abs(part[:, 0] - part[:, -1]).mean(); step = max(np.abs(np.diff(part, axis=1)).mean(), np.abs(part[:, 1] - part[:, 0]).mean())
                self.assertLess(seam, 2.5 * step + 2, (style, band))
        with self.assertRaisesRegex(ValueError, 'A style of bar is one of'):
            bar.maps('tiki')
        self.assertEqual(bar.lit('straight2', 'scrap'), [])  # no strip, nothing lit
        box, = bar.lit('cornerOut', 'club')
        self.assertEqual([one['part'] for one in bar.lit('end', 'neon')], ['light strip under the top', 'lines of light in the panels', "light in the top's edge"])
        self.assertEqual((box['box'][0][2], box['box'][1][2]), (round(bar.HEIGHT - bar.TOP - bar.STRIP - 0.005, 3), round(bar.HEIGHT - bar.TOP + 0.005, 3)))

    def test_a_piece_is_written_as_a_model_folder_and_converts_as_it_was_built(self):
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch) / 'piece'; record = bar.build(folder, 'cornerOut', 'club', 2)
            self.assertEqual(sorted(record['files']), ['model.glb', *sorted(f'texture_0_{kind}.png' for kind in local.MAPS)])
            self.assertEqual(json.loads((folder / 'bar.json').read_text(encoding='utf-8')), record)
            with Image.open(folder / 'texture_0_base_color.png') as picture:
                self.assertEqual(picture.size, (bar.SIZE, bar.SIZE))
            with self.assertRaisesRegex(ValueError, 'fresh folder'):
                bar.build(folder, 'cornerOut', 'club', 2)
            maps = {kind: folder / f'texture_0_{kind}.png' for kind in local.MAPS}
            # Stood square, a quarter round is turned 45 degrees to its smaller box and joins nothing: the set says not to.
            self.assertNotEqual(convert.shape(folder / 'model.glb', maps, height=bar.HEIGHT)['angles'], (0.0, 0.0, 0.0))
            made = convert.shape(folder / 'model.glb', maps, height=bar.HEIGHT, square=False)
            self.assertAlmostEqual(made['scale'], 1.0, places=6); self.assertEqual(made['angles'], (0.0, 0.0, 0.0))
            np.testing.assert_allclose(made['vertices'], bar.mesh('cornerOut')[0], atol=1e-5)

    def test_a_back_bar_is_a_shelf_unit_of_bottles_lit_from_behind(self):
        for piece, wide in (('backbar1', 1.0), ('backbar2', 2.0)):
            vertices, normals, uvs, faces = bar.shelf_mesh(piece, 4); low, high = vertices.min(0), vertices.max(0)
            np.testing.assert_allclose(high - low, [wide, bar.SHELF_DEPTH, bar.SHELF_HEIGHT], atol=1e-9)
            np.testing.assert_allclose(low[:2] + high[:2], 0.0, atol=1e-9); self.assertTrue(0.0 <= uvs.min() and uvs.max() <= 1.0, piece)
            across = np.cross(vertices[faces[:, 1]] - vertices[faces[:, 0]], vertices[faces[:, 2]] - vertices[faces[:, 0]])
            self.assertTrue((np.einsum('ij,ij->i', across, normals[faces].sum(1)) > 0).all(), piece)  # seen from outside
            self.assertLess(len(faces), 5000 * wide / 2 + 1, piece)  # a room's budget gives a prop up to 10,000
            np.testing.assert_array_equal(bar.shelf_mesh(piece, 4)[0], vertices)  # its bottles stand where its seed puts them
            top, bottom = bar.SHELF_BANDS['bottles']
            bottles = vertices[np.unique(faces[(uvs[faces][:, :, 1] * bar.SIZE > top).all(1)])]
            self.assertTrue((np.abs(bottles[:, 0]) < wide / 2 - bar.SHELF_SIDE).all() and (np.abs(bottles[:, 1]) < bar.SHELF_DEPTH / 2).all(), piece)  # inside the unit
        self.assertEqual(bar.shelf_lit('backbar2', 'scrap'), [])
        box, *counters = bar.shelf_lit('backbar2', 'neon')  # the back alone, of what is behind the bottles: a bottle before it does not glow
        self.assertLess(box['box'][1][1], -bar.SHELF_DEPTH / 2 + 0.05)
        # Its lower half is lit as the counter is, but for the top's edge: the shelves and the cornice are painted from the
        # same rows, and a texel glows by the one place it is read at, so one box takes in every edge of that material.
        self.assertEqual([one['part'] for one in counters[:2]], [one['part'] for one in bar.lit('straight2', 'neon')[:2]])
        edges = counters[2]['box']; self.assertEqual(counters[2]['part'], 'light in the edges of the top and the shelves')
        self.assertLess(edges[0][2], bar.HEIGHT - bar.TOP); self.assertGreater(edges[1][2], bar.SHELF_HEIGHT)
        self.assertGreater(edges[0][1], -bar.SHELF_DEPTH / 2 + 0.05)  # clear of the lit back, and of the bottles before it
        # Its lower half is the counter: the same section to the front, and the counter's own paint, row for row.
        vertices = bar.shelf_mesh('backbar1')[0]; front = vertices[:, 1].max()
        for reach, z in ((bar.REACH, bar.HEIGHT), (bar.BODY, bar.PLINTH), (bar.FOOT, 0.0)):
            self.assertTrue((np.abs(vertices[:, 1] - (front - bar.REACH + reach)) + np.abs(vertices[:, 2] - z) < 1e-9).any(), (reach, z))
        counter, unit = bar.maps('club', 1), bar.shelf_maps('club', 1)
        for band in ('panel', 'plinth', 'lip', 'strip'):
            (top, bottom), (from_top, from_bottom) = bar.SHELF_BANDS[band], bar.BANDS[band]
            np.testing.assert_array_equal(unit['base_color'][top:bottom], counter['base_color'][from_top:from_bottom], band)
        with tempfile.TemporaryDirectory() as scratch:
            record = bar.build(Path(scratch) / 'unit', 'backbar1', 'lounge', 1)
            self.assertEqual((record['height'], record['depth'], record['joints']), (bar.SHELF_HEIGHT, bar.SHELF_DEPTH, []))


if __name__ == '__main__':
    unittest.main()
