"""Tests of the texture coordinates given to meshes that have none (tools/pbr/uv_fill.py)."""
import unittest

import numpy as np
from PIL import Image

from tools.pbr import uv_fill

MODEL = """node dummy root
endnode
node trimesh plain
  parent root
  bitmap jr_tube
  verts 4
    0 0 0
    2 0 0
    2 0 1
    0 0 1
  faces 2
    0 1 2  4  0 0 0  0
    2 3 0  4  0 0 0  0
endnode
node trimesh mapped
  parent root
  bitmap jr_tube
  verts 3
    0 0 0
    1 0 0
    1 1 0
  faces 1
    0 1 2  1  0 1 2  0
  tverts 3
    0 0 0
    1 0 0
    1 1 0
endnode
node trimesh other
  parent root
  bitmap wood
  verts 3
    0 0 0
    1 0 0
    1 1 0
  faces 1
    0 1 2  1  0 0 0  0
  tverts 0
endnode
"""

CUBE = """node trimesh cube
  bitmap jr_steel
  verts 8
    0 0 0
    1 0 0
    1 1 0
    0 1 0
    0 0 1
    1 0 1
    1 1 1
    0 1 1
  faces 6
    1 2 6  1  0 0 0  0
    0 7 3  1  0 0 0  0
    3 7 6  1  0 0 0  0
    0 1 5  1  0 0 0  0
    4 5 6  1  0 0 0  0
    0 2 1  1  0 0 0  0
endnode
"""


def tvert_rows(text, count):
    return [tuple(map(float, line.split()[:2])) for line in text.split(f'tverts {count}')[1].strip().split('\n')[:count]]


class Fill(unittest.TestCase):
    def test_box_maps_only_the_texture_s_meshes_without_coordinates(self):
        text, changed = uv_fill.fill(MODEL, 'jr_tube', 'box')
        self.assertEqual(changed, ['plain'])
        plain = text.split('node trimesh plain')[1].split('endnode')[0]
        self.assertIn('0 1 2  4  0 1 2  0', plain); self.assertIn('2 3 0  4  3 4 5  0', plain)
        # the face lies in the x-z plane: u along x, v along z, at the sibling's one texture unit a metre on both
        self.assertEqual(tvert_rows(plain, 6)[:3], [(0, 0), (2, 0), (2, 1)])
        self.assertEqual(text.split('node trimesh mapped')[1], MODEL.split('node trimesh mapped')[1])

    def test_without_siblings_the_picture_spans_the_longest_side_once_at_one_scale(self):
        alone = MODEL.split('node trimesh mapped')[0]
        text, _ = uv_fill.fill(alone, 'jr_tube', 'box')
        self.assertEqual(tvert_rows(text, 6)[:3], [(0, 0), (1, 0), (1, 0.5)])

    def test_no_side_of_a_box_is_mirrored(self):
        text, _ = uv_fill.fill(CUBE, 'jr_steel', 'box')
        verts = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
        lines = text.split('faces 6')[1].strip().split('\n')[:6]
        tverts = np.array(tvert_rows(text, 18))
        for line in lines:
            words = list(map(int, line.split()[:7]))
            ta, tb, tc = tverts[words[4]], tverts[words[5]], tverts[words[6]]
            # seen from outside, the picture winds as the corners do (positive area): not mirrored
            self.assertGreater(float((tb - ta)[0] * (tc - ta)[1] - (tb - ta)[1] * (tc - ta)[0]), 0, line)

    def test_pin_gives_every_face_its_own_small_triangle_and_replaces_tverts_zero(self):
        text, changed = uv_fill.fill(MODEL, 'wood', 'pin', (0.25, 0.75, 0.01, 0.02))
        self.assertEqual(changed, ['other'])
        other = text.split('node trimesh other')[1]
        self.assertEqual(tvert_rows(other, 3), [(0.25, 0.75), (0.26, 0.75), (0.25, 0.77)]); self.assertNotIn('tverts 0', other)
        self.assertIn('0 1 2  1  0 1 2  0', other)  # an area in the picture: the client's tangents need one

    def test_pinned_faces_share_no_texture_coordinates(self):
        text, _ = uv_fill.fill(MODEL, 'jr_tube', 'pin', (0.25, 0.75, 0.01, 0.02))
        plain = text.split('node trimesh plain')[1].split('endnode')[0]
        self.assertIn('0 1 2  4  0 1 2  0', plain); self.assertIn('2 3 0  4  3 4 5  0', plain)
        self.assertEqual(tvert_rows(plain, 6)[3:], [(0.25, 0.75), (0.26, 0.75), (0.25, 0.77)])

    def test_a_mesh_without_area_takes_one_coordinate_and_materialname_counts(self):
        flat = """node trimesh dot
  bitmap null
  materialname wood
  verts 3
    0 0 3
    0 0 3
    0 0 3
  faces 1
    0 1 2  1  0 0 0  0
endnode
"""
        text, changed = uv_fill.fill(flat, 'wood', 'box')
        self.assertEqual(changed, ['dot']); self.assertEqual(tvert_rows(text, 1), [(0, 0)])

    def test_an_animmesh_without_coordinates_is_refused(self):
        anim = MODEL.replace('node trimesh plain', 'node animmesh plain').split('node trimesh mapped')[0]
        with self.assertRaisesRegex(ValueError, 'Animmesh plain draws jr_tube'):
            uv_fill.fill(anim, 'jr_tube', 'box')

    def test_a_walkmesh_is_left_alone(self):
        walk = MODEL.replace('node trimesh plain', 'node aabb plain').split('node trimesh mapped')[0]
        text, changed = uv_fill.fill(walk, 'jr_tube', 'box')
        self.assertEqual((text, changed), (walk, []))

    def test_coordinates_all_on_one_point_count_as_none(self):
        one = MODEL.split('node trimesh mapped')[0].replace('    2 3 0  4  0 0 0  0\n', '    2 3 0  4  0 0 0  0\n  tverts 1\n    0.5 0.5 0\n')
        text, changed = uv_fill.fill(one, 'jr_tube', 'box')
        self.assertEqual(changed, ['plain']); self.assertNotIn('tverts 1', text)
        # the author's point stays, each face a tiny triangle there: same colour, an area for tangents
        self.assertEqual(tvert_rows(text, 6)[3:], [(0.5, 0.5), (0.5001, 0.5), (0.5, 0.5001)])
        self.assertEqual(uv_fill.fill(text, 'jr_tube', 'box'), (text, []))

    def test_coordinates_on_a_line_keep_their_colours(self):
        line = MODEL.split('node trimesh mapped')[0].replace('    0 1 2  4  0 0 0  0\n    2 3 0  4  0 0 0  0\n',
            '    0 1 2  4  0 1 1  0\n    2 3 0  4  1 0 0  0\n  tverts 2\n    0.1 0.5 0\n    0.9 0.5 0\n')
        text, changed = uv_fill.fill(line, 'jr_tube', 'box')
        self.assertEqual(changed, ['plain'])
        # every corner keeps its own coordinate along the line; one per face moves a hair off it for an area
        expected = [(0.1, 0.5), (0.9, 0.5), (0.9, 0.5001), (0.9, 0.5), (0.1, 0.5), (0.1, 0.4999)]
        for got, want in zip(tvert_rows(text, 6), expected):
            self.assertAlmostEqual(got[0], want[0]); self.assertAlmostEqual(got[1], want[1])
        self.assertEqual(uv_fill.fill(text, 'jr_tube', 'box'), (text, []))

    def test_nudged_faces_wind_positively_whichever_corner_moves(self):
        def winding(corners):
            (a, b, c) = (np.array(one) for one in corners)
            return float((b - a)[0] * (c - a)[1] - (b - a)[1] * (c - a)[0])
        for corners in ([(0.1, 0.5), (0.9, 0.5), (0.9, 0.5)], [(0.1, 0.5), (0.1, 0.5), (0.9, 0.5)], [(0.3, 0.3)] * 3):
            self.assertGreater(winding(uv_fill._nudged(corners)), 0, corners)

    def test_a_nudge_survives_on_large_coordinates(self):
        one = MODEL.split('node trimesh mapped')[0].replace('    2 3 0  4  0 0 0  0\n', '    2 3 0  4  0 0 0  0\n  tverts 1\n    150.25 0.5 0\n')
        text, _ = uv_fill.fill(one, 'jr_tube', 'box')
        self.assertEqual(tvert_rows(text, 6)[1], (150.2501, 0.5))

    def test_a_nudge_survives_as_a_32_bit_float(self):
        for point in [(3000.5, 0.5)] * 3, [(700.25, 0.5), (900.25, 0.5), (900.25, 0.5)]:
            a, b, c = (np.array(corner, dtype=np.float32) for corner in uv_fill._nudged(point))
            self.assertGreater(float((b - a)[0] * (c - a)[1] - (b - a)[1] * (c - a)[0]), 0, point)

    def test_a_face_line_with_extra_words_is_refused(self):
        extra = MODEL.split('node trimesh mapped')[0].replace('    0 1 2  4  0 0 0  0\n', '    0 1 2  4  0 0 0  0  9\n')
        with self.assertRaisesRegex(ValueError, 'A face line holds'):
            uv_fill.fill(extra, 'jr_tube', 'box')

    def test_a_second_channel_read_through_the_faces_is_refused(self):
        lit = MODEL.split('node trimesh mapped')[0].replace('    2 3 0  4  0 0 0  0\n', '    2 3 0  4  0 0 0  0\n  tverts1 1\n    0.2 0.2 0\n')
        with self.assertRaisesRegex(ValueError, 'Mesh plain has tverts1'):
            uv_fill.fill(lit, 'jr_tube', 'box')
        own = lit.replace('  tverts1 1\n', '  texindices1 2\n    0 0 0\n    0 0 0\n  tverts1 1\n')
        self.assertEqual(uv_fill.fill(own, 'jr_tube', 'box')[1], ['plain'])

    def test_the_texture_is_matched_whatever_its_case(self):
        self.assertEqual(uv_fill.fill(MODEL, 'JR_Tube', 'box')[1], uv_fill.fill(MODEL, 'jr_tube', 'box')[1])

    def test_a_mesh_the_client_does_not_render_is_left_alone(self):
        hidden = MODEL.split('node trimesh mapped')[0].replace('  bitmap jr_tube\n', '  bitmap jr_tube\n  render 0\n')
        self.assertEqual(uv_fill.fill(hidden, 'jr_tube', 'box'), (hidden, []))

    def test_a_mesh_without_faces_keeps_a_tverts_line(self):
        empty = 'node trimesh e\n  bitmap wood\n  verts 1\n    0 0 0\n  faces 0\n  tverts 0\nendnode\n'
        text, changed = uv_fill.fill(empty, 'wood', 'box')
        self.assertEqual(changed, ['e']); self.assertIn('tverts 1', text)

    def test_a_mesh_without_endnode_is_named(self):
        with self.assertRaisesRegex(ValueError, 'x has no endnode'):
            uv_fill.fill('node trimesh x\n  bitmap wood\n  verts 0\n', 'wood', 'box')

    def test_pin_point_is_a_quiet_texel_of_the_median_colour(self):
        picture = Image.new('RGB', (8, 8), (200, 10, 10))
        for x in range(4, 8):
            for y in range(8):
                picture.putpixel((x, y), (20, 20, 200))
        for y in range(8):
            picture.putpixel((0, y), (20, 20, 200))  # median is blue: more than half the texels
        u, v, du, dv = uv_fill.pin_point(picture)
        self.assertGreaterEqual(u, 0.5); self.assertEqual((du, dv), (0.25 / 8, 0.25 / 8))

    def test_pin_point_keeps_off_see_through_texels(self):
        picture = Image.new('RGBA', (16, 16), (0, 0, 0, 0))  # mostly see-through: its median colour is there
        for x in range(10, 16):
            for y in range(16):
                picture.putpixel((x, y), (200, 10, 10, 255))
        u, v, _, _ = uv_fill.pin_point(picture)
        self.assertGreaterEqual(u, 12 / 16)  # an opaque texel with an opaque 5x5 neighbourhood


if __name__ == '__main__':
    unittest.main()
