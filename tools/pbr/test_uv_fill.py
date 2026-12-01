"""Tests of the texture coordinates given to meshes that have none (tools/pbr/uv_fill.py)."""
import unittest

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


class Fill(unittest.TestCase):
    def test_box_maps_only_the_texture_s_meshes_without_coordinates(self):
        text, changed = uv_fill.fill(MODEL, 'jr_tube', 'box')
        self.assertEqual(changed, ['plain'])
        plain = text.split('node trimesh plain')[1].split('endnode')[0]
        self.assertIn('tverts 6', plain)
        self.assertIn('0 1 2  4  0 1 2  0', plain); self.assertIn('2 3 0  4  3 4 5  0', plain)
        # the face lies in the x-z plane: u runs along x over the mesh's 2 m, v along z
        rows = [line.split() for line in plain.split('tverts 6')[1].strip().split('\n')]
        self.assertEqual([tuple(map(float, row[:2])) for row in rows[:3]], [(0, 0), (1, 0), (1, 1)])
        self.assertEqual(text.split('node trimesh mapped')[1], MODEL.split('node trimesh mapped')[1])

    def test_pin_gives_every_corner_one_point_and_replaces_tverts_zero(self):
        text, changed = uv_fill.fill(MODEL, 'wood', 'pin', (0.25, 0.75))
        self.assertEqual(changed, ['other'])
        other = text.split('node trimesh other')[1]
        self.assertIn('tverts 1\n    0.25 0.75 0', other); self.assertNotIn('tverts 0', other)
        self.assertIn('0 1 2  1  0 0 0  0', other)

    def test_pin_point_is_a_quiet_texel_of_the_median_colour(self):
        picture = Image.new('RGB', (8, 8), (200, 10, 10))
        for x in range(4, 8):
            for y in range(8):
                picture.putpixel((x, y), (20, 20, 200))
        for y in range(8):
            picture.putpixel((0, y), (20, 20, 200))  # median is blue: more than half the texels
        u, v = uv_fill.pin_point(picture)
        self.assertGreaterEqual(u, 0.5)

    def test_pin_point_keeps_off_see_through_texels(self):
        picture = Image.new('RGBA', (16, 16), (0, 0, 0, 0))  # mostly see-through: its median colour is there
        for x in range(10, 16):
            for y in range(16):
                picture.putpixel((x, y), (200, 10, 10, 255))
        u, v = uv_fill.pin_point(picture)
        self.assertGreaterEqual(u, 12 / 16)  # an opaque texel with an opaque 5x5 neighbourhood


if __name__ == '__main__':
    unittest.main()
