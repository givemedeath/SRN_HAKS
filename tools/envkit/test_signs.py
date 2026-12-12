import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from tools.envkit import convert, glow, local, signs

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
        armed = signs.mesh(SPECS['arm'])[0]; self.assertTrue(np.allclose(armed.min(0)[:2], -armed.max(0)[:2]))  # centred by its bounds, the wall plate's reach taken in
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
        self.assertNotIn('gain', signs.lit({**WALL, 'lit': 'screen'})[0])  # a screen glows at full strength; a lit panel is dimmed
        face = signs.lit({**WALL, 'lit': 'face'})
        self.assertEqual(len(face), 1); low, high = face[0]['box']
        self.assertAlmostEqual(low[1], 0.06 - signs.HAIR); self.assertGreater(high[1], 0.06)  # on the face alone: the plain edges and back are outside it
        self.assertNotIn('saturation', face[0]); self.assertEqual(face[0]['gain'], signs.FACE['gain'])
        lamped = {**SPECS['posts'], 'lit': 'neon', 'lamp': True}; both = signs.lit(lamped)
        back = -0.06 - float(signs.origin(lamped)[1]); self.assertLess(back, -0.06)  # the lamp bar reaches forward, and the model's middle with it
        self.assertEqual([part['part'] for part in both], ['both faces', 'lamp bar, the light under it'])  # one box through the panel for the two faces of one picture
        self.assertAlmostEqual(both[0]['box'][0][1], back - signs.SKIN); self.assertAlmostEqual(both[0]['box'][1][1], back + 0.12 + signs.SKIN)
        self.assertEqual(both[0]['saturation'], signs.NEON['saturation'])
        self.assertEqual((both[0]['box'][0][2], both[0]['box'][1][2]), (1.0 + signs.EDGE, 2.0 - signs.EDGE))  # short of the face's foot and top, where a plinth, a cap or a lamp bar meets it
        self.assertEqual((both[0]['box'][0][0], both[0]['box'][1][0]), (-1.5 + signs.EDGE, 1.5 - signs.EDGE))  # and of its ends: the plain edges lie on those bounds
        pylon = signs.lit({**SPECS['ground'], 'lit': 'face'}); self.assertGreater(pylon[0]['box'][0][2], 0.2)  # the plinth's top, at 0.2, is outside
        lamp = both[1]['box']; self.assertAlmostEqual(lamp[0][2], 2.0 - signs.SKIN)
        self.assertGreater(lamp[0][1], back + 0.12); self.assertLess(lamp[1][2], 2.0 + 0.01)  # in front of the face, and no higher than the bar's underside
        # What each box holds of the mesh: a face's box only corners on that face's plane, the lamp's no corner at all.
        vertices, normals, uvs, faces = signs.mesh({**SPECS['posts'], 'lamp': True}); rows = signs.bands()
        held = lambda box: (vertices >= np.asarray(box[0]) - 1e-9).all(1) & (vertices <= np.asarray(box[1]) + 1e-9).all(1)
        self.assertEqual(int(held(both[0]['box']).sum()), 0)  # no corner of anything: it lies within the faces
        self.assertEqual(int(held(lamp).sum()), 0)  # its corners are outside the box, which lies within the underside
        vertices, normals, uvs, faces = signs.mesh({**WALL, 'lamp': True}); rows = signs.bands()
        lamp = uvs[:, 1] * signs.SIZE >= rows['lamp'][0]
        self.assertEqual(int(lamp.sum()), 4); self.assertTrue((normals[lamp, 2] < -0.5).all())  # the light is the bar's underside

    def test_a_conversion_leaves_the_model_under_its_lit_boxes(self):
        """`convert.stand` centres a model on its bounds. A sign built on its panel's middle moved under its boxes where
        a lamp bar or an arm reached out to one side, and `envkit game` refused the lamp's: 'holds none of the model'."""
        for mount, spec in SPECS.items():
            for more in ({}, {'lamp': True}):
                spec = {**spec, **more, 'lit': 'face'}; vertices, normals, uvs, faces = signs.mesh(spec); rows = signs.bands()
                stood, scale = convert.stand(vertices, float(vertices[:, 2].max()))
                self.assertTrue(np.allclose(stood, vertices) and abs(scale - 1) < 1e-9, mount)  # where the builder put it
                # As a conversion reads the boxes: each holds texels (`glow.held` refuses one that holds none), and only
                # the picture's or the lamp's. Two faces share the picture's texels, and each texel is one face's.
                where, covered, _ = glow.position_map(vertices, uvs, faces, 256, facing=True); parts = signs.lit(spec)
                self.assertEqual([part['part'] for part in parts], ['both faces' if signs.double(spec) else 'face', *(['lamp bar, the light under it'] if more else [])])
                for part in parts:
                    row = np.nonzero(glow.held(where, covered, part, 'lit'))[0] / 256 * signs.SIZE; band = rows['lamp' if part['part'].startswith('lamp') else 'front']
                    self.assertTrue((row >= band[0] - 8).all() and (row <= band[1] + 8).all(), f'{mount}: {part["part"]} lights rows {row.min():.0f}-{row.max():.0f}')
                    self.assertGreater(len(row), 0.5 * (band[1] - band[0]) / signs.SIZE * 256 * (64 if part['part'].startswith('lamp') else 240), f'{mount}: {part["part"]}')  # most of it

    def test_maps_paint_the_face_from_the_picture(self):
        found = signs.maps(WALL, picture()); rows = signs.bands()
        self.assertEqual(set(found), set(local.MAPS))
        top, bottom = rows['front']; face = found['base_color'][top:bottom]
        self.assertTrue((face[..., 2].mean() > 0.5) and face[10:-10, 10:200, 0].mean() > 0.6)  # blue, the red mark at its left
        top, bottom = rows['steel']; self.assertTrue((found['metallic'][top:bottom] > 0.5).all()); self.assertTrue((found['metallic'][:top] == 0).all())
        self.assertTrue(np.allclose(found['base_color'][rows['lamp'][0] + 2], np.asarray(signs.LAMP) / 255, atol=0.01))
        self.assertEqual(rows['lamp'][1], signs.SIZE); self.assertTrue(np.allclose(found['base_color'][-1], np.asarray(signs.LAMP) / 255, atol=0.01))  # no row left black
        top, bottom = rows['foot']; self.assertTrue(np.allclose(found['base_color'][top:bottom], face[-1]))  # an unused band repeats the face's last row
        gutter = signs.GUTTER; self.assertTrue(np.allclose(face[:gutter], face[gutter]) and np.allclose(face[-gutter:], face[-gutter - 1]))  # a band's gutters repeat its edge rows
        self.assertTrue(np.allclose(face[:, :gutter], face[:, gutter:gutter + 1]) and np.allclose(face[:, -gutter:], face[:, -gutter - 1:-gutter]))  # and a picture's its edge columns
        pictured = signs.mesh(WALL)[2]; shown = pictured[pictured[:, 1] * signs.SIZE < rows['front'][1]]
        self.assertTrue(np.allclose([shown[:, 0].min(), shown[:, 0].max()], [gutter / signs.SIZE, 1 - gutter / signs.SIZE]))  # the face is drawn from between them
        vertices, normals, uvs, faces = signs.mesh({**SPECS['posts'], 'lamp': True}); rows_of = np.asarray(list(rows.values()), float)
        near = np.abs(uvs[:, 1][:, None, None] * signs.SIZE - rows_of[None]).min(axis=(1, 2))
        self.assertGreaterEqual(float(near.min()), gutter - 1e-6)  # nothing is drawn from within a gutter of a band's edge

    def test_a_backing_shows_where_the_picture_has_none_of_the_sign(self):
        """Panels apart on one plate, or a shaped panel: the face takes in some of the picture's background, which is
        refused without `backing` and painted the plate's steel with it. A face that mostly misses the sign is refused
        all the same."""
        gapped = Image.new('RGB', (400, 200), (255, 255, 255)); draw = ImageDraw.Draw(gapped)
        draw.rectangle([36, 46, 364, 90], fill=(40, 40, 200)); draw.rectangle([36, 110, 364, 154], fill=(40, 40, 200))  # two boards, a gap between
        with self.assertRaisesRegex(ValueError, 'or state backing'):
            signs.maps(WALL, gapped)
        plated = {**WALL, 'backing': True, 'steel': [200, 20, 20]}; signs.check('plated', plated)
        top, bottom = signs.bands()['front']; face = signs.maps(plated, gapped)['base_color'][top:bottom]; middle = face[len(face) // 2, signs.SIZE // 2]
        self.assertTrue(np.allclose(middle, [200 / 255, 20 / 255, 20 / 255], atol=0.02))  # the gap is the plate
        self.assertGreater(face[len(face) // 4, signs.SIZE // 2, 2], 0.7)  # and the boards are the picture's
        with self.assertRaisesRegex(ValueError, "mostly the picture's background"):
            signs.maps({**plated, 'front': [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]]}, picture())
        with self.assertRaisesRegex(ValueError, 'backing and slant are true or false'):
            signs.check('plated', {**WALL, 'backing': 'yes'})

    def test_a_face_whose_lines_lean_is_refused(self):
        """Most references are drawn at an angle. Corners that are not the true corners of the flat face leave its
        lettering sloping on the sign in the game; such a face is refused, unless the set says the design slants."""
        def lined(rise):  # a dark board with four pale lines across it, each rising `rise` pixels from left to right
            image = Image.new('RGB', (400, 200), (255, 255, 255)); draw = ImageDraw.Draw(image); draw.rectangle([36, 46, 364, 154], fill=(30, 34, 48))
            for row in (70, 90, 110, 130):
                draw.line([(60, row + rise / 2), (340, row - rise / 2)], fill=(235, 235, 240), width=5)
            return image
        level = signs.maps(WALL, lined(0))['base_color']; top, bottom = signs.bands()['front']
        degrees, gain = signs.lean(level[top:bottom]); self.assertEqual(degrees, 0.0)
        with self.assertRaisesRegex(ValueError, 'the lines of its face lean'):
            signs.maps(WALL, lined(10))  # the same corners on a picture whose lines rise two degrees
        signs.maps({**WALL, 'slant': True}, lined(10))
        signs.maps({**WALL, 'front': [[0.1, 0.3086], [0.9, 0.2514], [0.9, 0.6914], [0.1, 0.7486]]}, lined(10))  # corners that follow the lines
        self.assertEqual(signs.lean(signs.maps(WALL, picture())['base_color'][top:bottom]), (0.0, 1.0))  # a plain board leans nothing
        with self.assertRaisesRegex(ValueError, 'slant are true or false'):
            signs.check('sign', {**WALL, 'slant': 'yes'})
        # The lean is that on the sign, not in the band the maps hold every face in: the same picture is a wide sign's
        # face, where its lines lean a third as far, and a tall sign's, where they lean three times as far.
        square = np.asarray(lined(3).crop((40, 50, 360, 150)).resize((300, 300)), float) / 255
        self.assertLess(abs(signs.lean(square, 3.0)[0]), abs(signs.lean(square, 1 / 3)[0]))
        self.assertLess(abs(signs.lean(square, 3.0)[0]), signs.LEAN); self.assertGreaterEqual(abs(signs.lean(square, 1 / 3)[0]), signs.LEAN)
        # A picture drawn at an angle and cut as a rectangle rises at its top and falls at its foot: the halves are read too.
        keystone = Image.new('RGB', (400, 400), (30, 34, 48)); draw = ImageDraw.Draw(keystone)
        for row, rise in ((80, 14), (130, 14), (270, -14), (320, -14)):
            draw.line([(20, row + rise / 2), (380, row - rise / 2)], fill=(235, 235, 240), width=6)
        self.assertGreaterEqual(abs(signs.lean(np.asarray(keystone, float) / 255)[0]), signs.LEAN)
        self.assertEqual(signs.lean(np.ones((4, 400, 3)), 100.0), (0.0, 1.0))  # too thin to read
        # A steep lean is found (the search stopped at five degrees, where an eight-degree lean sharpened too little), and
        # a wide face is read by its short side with nothing brought in from outside it by the shear.
        steep = Image.new('RGB', (600, 300), (30, 34, 48)); draw = ImageDraw.Draw(steep)
        for row in (90, 150, 210):
            draw.line([(30, row + 40), (570, row - 40)], fill=(235, 235, 240), width=6)  # 8.4 degrees
        self.assertGreater(abs(signs.lean(np.asarray(steep, float) / 255)[0]), 7.0)
        wide = Image.new('RGB', (1160, 200), (30, 34, 48)); draw = ImageDraw.Draw(wide)
        for row in (70, 130):
            draw.line([(40, row + 40), (1120, row - 40)], fill=(235, 235, 240), width=8)  # 4.2 degrees on a 5.8:1 face
        self.assertGreaterEqual(abs(signs.lean(np.asarray(wide, float) / 255)[0]), 3.5)
        self.assertGreaterEqual(abs(signs.lean(np.asarray(wide.resize((1500, 100)), float) / 255)[0]), signs.LEAN)  # 15:1, still read

    def test_a_neon_sign_with_no_bright_tubes_is_refused(self):
        """A sign lit as neon glows only where its face is bright and coloured. One with pale lettering alone stood
        dark in the game by night; it is refused when built, and lit as a face instead."""
        pale = Image.new('RGB', (400, 200), (255, 255, 255)); draw = ImageDraw.Draw(pale)
        draw.rectangle([36, 46, 364, 154], fill=(30, 34, 48)); draw.rectangle([60, 70, 200, 130], fill=(235, 235, 240))  # white letters on a dark board
        with self.assertRaisesRegex(ValueError, 'would stand dark by night'):
            signs.maps({**WALL, 'lit': 'neon'}, pale)
        signs.maps({**WALL, 'lit': 'face'}, pale); signs.maps({**WALL, 'lit': 'neon'}, picture())  # the blue board with its red mark is vivid

    def test_a_plinth_shows_the_part_of_the_picture_the_set_states(self):
        image = picture(); ImageDraw.Draw(image).rectangle([36, 155, 364, 180], fill=(230, 200, 30))  # a yellow plinth under the board
        spec = {**SPECS['ground'], 'foot': [[0.1, 0.8], [0.9, 0.8], [0.9, 0.88], [0.1, 0.88]]}
        signs.check('pylon', spec); found = signs.maps(spec, image); rows = signs.bands(); top, bottom = rows['foot']
        self.assertTrue((found['base_color'][top:bottom, :, 0] > 0.8).all() and (found['base_color'][top:bottom, :, 2] < 0.2).all())
        vertices, normals, uvs, faces = signs.mesh(spec); band = (uvs[:, 1] * signs.SIZE >= top) & (uvs[:, 1] * signs.SIZE <= bottom)
        self.assertEqual(int(band.sum()), 8); self.assertTrue((abs(normals[band, 1]) > 0.5).all()); self.assertTrue((vertices[band, 2] <= 0.2 + 1e-9).all())  # its front and back
        self.assertTrue(np.allclose(sorted(set(uvs[band, 0].round(6))), [signs.GUTTER / signs.SIZE, 1 - signs.GUTTER / signs.SIZE], atol=1e-5))  # the picture whole across it, within its side gutters
        self.assertEqual(int(((uvs[:, 1] * signs.SIZE >= top) & (uvs[:, 1] * signs.SIZE <= bottom)).sum()), 8)
        plain = signs.mesh(SPECS['ground']); self.assertFalse(((plain[2][:, 1] * signs.SIZE >= top) & (plain[2][:, 1] * signs.SIZE < bottom)).any())  # steel where no foot is stated
        with self.assertRaisesRegex(ValueError, 'background'):
            signs.maps({**spec, 'foot': [[0.1, 0.8], [0.9, 0.8], [0.9, 0.98], [0.1, 0.98]]}, image)
        with self.assertRaisesRegex(ValueError, 'needs a base'):
            signs.check('pylon', {**WALL, 'mount': 'ground', 'foot': spec['foot']})
        with self.assertRaisesRegex(ValueError, 'background'):
            signs.maps({**WALL, 'front': [[0.02, 0.1], [0.98, 0.1], [0.98, 0.9], [0.02, 0.9]]}, picture())

    def test_check_refuses_what_a_sign_is_not(self):
        signs.check('sign', {**SPECS['arm'], 'post': 0.1})
        with self.assertRaisesRegex(ValueError, "unknown keys for a sign on arm: \\['clear'\\]"):
            signs.check('sign', {**SPECS['arm'], 'clear': 2.5})  # the game set lifts it, as it lifts a wall sign
        for change in ({'mount': 'ceiling'}, {'size': [3.0, 0.12]}, {'double': True}, {'lit': 'yes'}, {'clear': 1.0}, {'base': [4, 1, 0.2]}, {'steel': [1, 2]}, {'colour': 1},
                       {'front': FRONT[:3]}, {'front': [[0.1, 0.25], [0.9, 0.25], [0.9, 0.75], [0.1]]}, {'front': [[0.1, 0.25], [1.2, 0.25], [0.9, 0.75], [0.1, 0.75]]}, {'front': 'all'}):
            with self.assertRaises(ValueError, msg=str(change)):
                signs.check('sign', {**WALL, **change})
        with self.assertRaises(ValueError):
            signs.check('sign', {**SPECS['ground'], 'base': [0.5, 0.5, 0.2]})  # a plinth narrower than its panel
        with self.assertRaises(ValueError):
            signs.check('sign', {key: value for key, value in WALL.items() if key != 'front'})
        signs.check('sign', {**WALL, 'of': 'yard/sign'})
        for of in ('sign', 'yard/', 'a/b/c', ['yard', 'sign']):
            with self.assertRaisesRegex(ValueError, 'of is the'):
                signs.check('sign', {**WALL, 'of': of})
        for spec, message in (({**SPECS['pole'], 'clear': 0}, 'a pole is clear'), ({**SPECS['feet'], 'post': 0.5, 'size': [3.0, 0.12, 1.0]}, 'feet is clear'),
                              ({**SPECS['arm'], 'lamp': True}, 'an arm has no lamp bar')):  # refused by name, before anything is built
            with self.assertRaisesRegex(ValueError, 'sign: a sign on ' + message):
                signs.check('sign', spec)

    def test_build_writes_a_folder_a_game_set_reads(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch); picture().save(root / 'sign.png')
            record = signs.build('sign', {**SPECS['feet'], 'lit': 'face'}, root, root / 'out' / 'sign')
            folder = root / 'out' / 'sign'
            self.assertEqual({path.name for path in folder.iterdir()}, {'model.glb', 'built.json', *(f'texture_0_{kind}.png' for kind in local.MAPS)})
            self.assertEqual(json.loads((folder / 'built.json').read_text(encoding='utf-8')), record)
            self.assertEqual(record['height'], round(signs.layout(SPECS['feet'])['height'], 4)); self.assertEqual(record['lit'][0]['part'], 'both faces')
            self.assertEqual(record['litAs'], 'face')  # the set's own word, which the boxes would otherwise write over
            with self.assertRaises(ValueError):
                signs.build('sign', SPECS['feet'], root, folder)  # a folder that is there is kept


    def test_the_game_set_of_the_signs_states_what_their_built_set_builds(self):
        """The game set copies each sign's height and lit boxes from what the built set builds, the boxes raised by
        its lift. A sign changed in one and not the other would glow the wrong texels, or be refused when converted."""
        sets = Path(local.__file__).with_name('sets')
        props = json.loads((sets / 'signs-built.json').read_text(encoding='utf-8'))['props']
        models = json.loads((sets / 'signs-game.json').read_text(encoding='utf-8'))['models']
        self.assertEqual(sorted(model['source'] for model in models.values()), sorted('built/' + name for name in props))  # each sign once
        for name, model in models.items():
            spec = props[model['source'].split('/', 1)[1]]; lift = model.get('lift', 0)
            self.assertEqual(model['height'], round(float(signs.mesh(spec)[0][:, 2].max()), 4), name)
            raised = [{**part, 'box': [[corner[0], corner[1], round(corner[2] + lift, 4)] for corner in part['box']]} for part in signs.lit(spec)]
            self.assertEqual(model.get('lit', []), raised, name)
            self.assertEqual(lift > 0, spec['mount'] in ('wall', 'arm'), name)  # these two alone are lifted to where they hang
            self.assertEqual(model['placeable'].get('light') is not None, spec.get('lamp', False), name)  # a lamp bar casts a light; a lit face only glows


if __name__ == '__main__':
    unittest.main()
