import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from tools.envkit import local, signs

FRONT = [[0.1, 0.25], [0.9, 0.25], [0.9, 0.75], [0.1, 0.75]]
WALL = {'shape': 'sign', 'mount': 'wall', 'size': [3.0, 0.12, 1.0], 'reference': 'sign.png', 'front': FRONT}
SPECS = {'wall': WALL, 'ground': {**WALL, 'mount': 'ground', 'size': [1.0, 0.3, 3.0], 'base': [1.2, 0.5, 0.2]},
         'posts': {**WALL, 'mount': 'posts', 'clear': 1.0}, 'pole': {**WALL, 'mount': 'pole', 'size': [1.0, 0.2, 1.0]},
         'feet': {**WALL, 'mount': 'feet'}, 'arm': {**WALL, 'mount': 'arm', 'size': [1.0, 0.1, 1.0]}}


def picture():
    """A sign drawn on white: a blue board with a red mark at its left end."""
    image = Image.new('RGB', (400, 200), (255, 255, 255)); draw = ImageDraw.Draw(image)
    draw.rectangle([36, 46, 364, 154], fill=(40, 40, 200)); draw.rectangle([44, 60, 100, 140], fill=(220, 30, 30))
    return image


class SignsTest(unittest.TestCase):
    def test_every_mount_is_closed_outward_and_stands_on_the_ground(self):
        for mount, spec in SPECS.items():
            signs.check(mount, spec); vertices, normals, uvs, faces = signs.mesh(spec)
            corners = vertices[faces]; facing = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
            self.assertTrue((np.einsum('ij,ij->i', facing, normals[faces[:, 0]]) > 0).all(), mount)  # every face wound to its normal
            self.assertAlmostEqual(float(vertices[:, 2].min()), 0.0, msg=mount)
            self.assertTrue((uvs >= 0).all() and (uvs <= 1).all(), mount)
            self.assertLessEqual(len(faces), 200, mount)
            self.assertAlmostEqual(float(vertices[:, 2].max()), signs.layout(spec)['height'], places=6, msg=mount)

    def test_the_panel_is_its_size_and_shows_the_picture_the_right_way_round(self):
        vertices, normals, uvs, faces = signs.mesh(WALL); rows = signs.bands()
        self.assertTrue(np.allclose(vertices.min(0), [-1.5, -0.06, 0.0]) and np.allclose(vertices.max(0), [1.5, 0.06, 1.0]))
        self.assertEqual(len(faces), 12)  # a box, its underside too: a wall sign hangs overhead
        front = normals[:, 1] > 0.5; band = lambda picked, name: ((uvs[picked, 1] * signs.SIZE >= rows[name][0]) & (uvs[picked, 1] * signs.SIZE <= rows[name][1])).all()
        self.assertTrue(band(front, 'front')); self.assertTrue(band(~front, 'plain'))  # one face: its back is plain
        self.assertGreater(vertices[front][np.argmin(uvs[front, 0])][0], 0)  # the picture's left on the left of someone facing the front
        top = vertices[front][np.argmin(uvs[front, 1])]; self.assertAlmostEqual(float(top[2]), 1.0)  # the picture's top at the panel's top

    def test_a_second_face_reads_the_right_way_round_from_behind(self):
        vertices, normals, uvs, faces = signs.mesh(SPECS['posts']); rows = signs.bands()
        back = (normals[:, 1] < -0.5) & (uvs[:, 1] * signs.SIZE < rows['front'][1])
        self.assertEqual(int(back.sum()), 4)
        self.assertLess(vertices[back][np.argmin(uvs[back, 0])][0], 0)  # someone behind it looks towards +y: their left is -x

    def test_mounts_hold_the_panel_where_the_set_says(self):
        posts = signs.layout(SPECS['posts']); self.assertEqual(posts['panel'][0][2], 1.0); self.assertEqual((len(posts['tubes']), len(posts['boxes'])), (2, 2))
        self.assertAlmostEqual(posts['height'], 2.0 + signs.POST / 2)
        ground = signs.layout(SPECS['ground']); self.assertEqual(ground['panel'][0][2], 0.2); self.assertAlmostEqual(ground['height'], 3.2)
        pole = signs.layout(SPECS['pole']); self.assertEqual(pole['panel'][0][2], signs.CLEAR['pole'])
        arm = signs.layout(SPECS['arm']); plate = min(box[0][0] for box in arm['boxes'])
        self.assertAlmostEqual(plate, -0.5 - signs.REACH)  # the wall plate, at -x
        self.assertGreater(arm['height'], 1.0 + signs.HANG)

    def test_lit_boxes_are_the_face_and_the_lamp(self):
        self.assertEqual(signs.lit(WALL), [])
        face = signs.lit({**WALL, 'lit': 'face'})
        self.assertEqual(len(face), 1); low, high = face[0]['box']
        self.assertEqual(low[1], 0.0); self.assertGreater(high[1], 0.06)  # one face: the box stops short of the plain back
        self.assertNotIn('saturation', face[0])
        both = signs.lit({**SPECS['posts'], 'lit': 'neon', 'lamp': True})
        self.assertLess(both[0]['box'][0][1], -0.06); self.assertEqual(both[0]['saturation'], signs.NEON['saturation'])
        self.assertEqual(both[0]['box'][0][2], 1.0); self.assertAlmostEqual(both[1]['box'][0][2], 2.0 - 0.02)
        vertices, normals, uvs, faces = signs.mesh({**WALL, 'lamp': True}); rows = signs.bands()
        lamp = uvs[:, 1] * signs.SIZE >= rows['lamp'][0]
        self.assertEqual(int(lamp.sum()), 4); self.assertTrue((normals[lamp, 2] < -0.5).all())  # the light is the bar's underside

    def test_maps_paint_the_face_from_the_picture(self):
        found = signs.maps(WALL, picture()); rows = signs.bands()
        self.assertEqual(set(found), set(local.MAPS))
        top, bottom = rows['front']; face = found['base_color'][top:bottom]
        self.assertTrue((face[..., 2].mean() > 0.5) and face[10:-10, 10:200, 0].mean() > 0.6)  # blue, the red mark at its left
        top, bottom = rows['steel']; self.assertTrue((found['metallic'][top:bottom] > 0.5).all()); self.assertTrue((found['metallic'][:top] == 0).all())
        self.assertTrue(np.allclose(found['base_color'][rows['lamp'][0] + 2], np.asarray(signs.LAMP) / 255, atol=0.01))
        with self.assertRaisesRegex(ValueError, 'background'):
            signs.maps({**WALL, 'front': [[0.02, 0.1], [0.98, 0.1], [0.98, 0.9], [0.02, 0.9]]}, picture())

    def test_check_refuses_what_a_sign_is_not(self):
        for change in ({'mount': 'ceiling'}, {'size': [3.0, 0.12]}, {'double': True}, {'lit': 'yes'}, {'clear': 1.0}, {'base': [4, 1, 0.2]}, {'steel': [1, 2]}, {'colour': 1}):
            with self.assertRaises(ValueError, msg=str(change)):
                signs.check('sign', {**WALL, **change})
        with self.assertRaises(ValueError):
            signs.check('sign', {**SPECS['ground'], 'base': [0.5, 0.5, 0.2]})  # a plinth narrower than its panel
        with self.assertRaises(ValueError):
            signs.check('sign', {key: value for key, value in WALL.items() if key != 'front'})

    def test_build_writes_a_folder_a_game_set_reads(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch); picture().save(root / 'sign.png')
            record = signs.build('sign', {**SPECS['feet'], 'lit': 'face'}, root, root / 'out' / 'sign')
            folder = root / 'out' / 'sign'
            self.assertEqual({path.name for path in folder.iterdir()}, {'model.glb', 'built.json', *(f'texture_0_{kind}.png' for kind in local.MAPS)})
            self.assertEqual(json.loads((folder / 'built.json').read_text(encoding='utf-8')), record)
            self.assertEqual(record['height'], round(signs.layout(SPECS['feet'])['height'], 4)); self.assertEqual(record['lit'][0]['part'], 'face')
            with self.assertRaises(ValueError):
                signs.build('sign', SPECS['feet'], root, folder)  # a folder that is there is kept


if __name__ == '__main__':
    unittest.main()
