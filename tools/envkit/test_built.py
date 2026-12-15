import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from tools.envkit import blocks, built, local, signs, track

SLAB = {'shape': 'slab', 'size': [2.0, 1.0, 0.2], 'round': 0.05, 'reference': 'slab.png',
        'top': [[0.2, 0.2], [0.8, 0.2], [0.9, 0.5], [0.1, 0.5]], 'front': [[0.1, 0.5], [0.9, 0.5], [0.9, 0.8], [0.1, 0.8]]}
PANEL = {'shape': 'panel', 'size': [4.0, 0.1, 1.0], 'reference': 'slab.png', 'front': [[0.1, 0.5], [0.9, 0.5], [0.9, 0.8], [0.1, 0.8]]}


def picture():
    """A slab drawn on white: a red top (a trapezium) over a blue front, with a green mark on the front's left end."""
    image = Image.new('RGB', (400, 200), (255, 255, 255)); draw = ImageDraw.Draw(image)
    draw.polygon([(72, 36), (328, 36), (368, 100), (32, 100)], fill=(200, 40, 40))
    draw.rectangle([32, 100, 368, 168], fill=(40, 40, 200)); draw.rectangle([40, 110, 80, 150], fill=(40, 200, 40))
    return image


class BuiltTest(unittest.TestCase):
    def test_slab_is_its_size_and_closed_but_for_its_floor(self):
        vertices, normals, uvs, faces = built.mesh(SLAB)
        self.assertTrue(np.allclose(vertices.min(0), [-1.0, -0.5, 0.0]) and np.allclose(vertices.max(0), [1.0, 0.5, 0.2]))
        corners = vertices[faces]; facing = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        self.assertTrue((np.einsum('ij,ij->i', facing, normals[faces[:, 0]]) > 0).all())  # every face wound to its normal
        middle = corners.mean(1) - [0.0, 0.0, 0.1]
        self.assertTrue((np.einsum('ij,ij->i', facing, middle) > 0).all())  # and its normal outward
        self.assertFalse((normals[:, 2] < -0.5).any())  # no floor
        self.assertTrue((uvs >= 0).all() and (uvs <= 1).all())
        area = np.linalg.norm(facing, axis=1).sum() / 2
        arc = np.pi * 0.05 / 2; end = 1.0 * 0.2 - 0.05 ** 2 + 0.05 ** 2 * np.sin(np.pi / 2 / built.ARC) * built.ARC / 2
        self.assertAlmostEqual(area, 2.0 * (0.15 + 0.95 + 0.2) + 2.0 * built.ARC * 2 * 0.05 * np.sin(np.pi / 4 / built.ARC) + 2 * end, places=6)
        self.assertLess(abs(2.0 * built.ARC * 2 * 0.05 * np.sin(np.pi / 4 / built.ARC) - 2.0 * arc), 0.01)

    def test_panel_stands_upright_with_its_picture_on_its_front(self):
        vertices, normals, uvs, faces = built.mesh(PANEL)
        self.assertTrue(np.allclose(vertices.min(0), [-2.0, -0.05, 0.0]) and np.allclose(vertices.max(0), [2.0, 0.05, 1.0]))
        rows = built.bands(PANEL); front = normals[:, 1] > 0.5  # the kit's front is +y
        self.assertTrue((uvs[front, 1] * built.SIZE >= rows['front'][0]).all() and (uvs[front, 1] * built.SIZE <= rows['front'][1]).all())
        self.assertTrue((uvs[~front, 1] * built.SIZE >= rows['plain'][0]).all())
        self.assertEqual(len(faces), 10)
        left = vertices[front][np.argmin(uvs[front, 0])]
        self.assertGreater(left[0], 0)  # the picture's left is on the left of someone facing the front, who looks towards -y

    def test_bands_share_the_maps_by_width(self):
        rows = built.bands(SLAB)
        self.assertEqual(list(rows), ['top', 'front', 'plain'])
        self.assertEqual(rows['top'][0], 0); self.assertLessEqual(rows['plain'][1], built.SIZE)
        self.assertGreater(rows['top'][1] - rows['top'][0], 4 * (rows['plain'][1] - rows['plain'][0]))

    def test_rectify_pulls_a_face_square(self):
        found = built.rectify(picture(), SLAB['top'], 64, 32)
        self.assertEqual(found.shape, (32, 64, 3))
        self.assertTrue((found[2:-2, 2:-2, 0] > 0.7).all() and (found[2:-2, 2:-2, 2] < 0.3).all())  # red to every corner: no white
        for quad in ([[0.1, 0.5], [0.9, 0.5], [0.9, 0.8]], [[0.1, 0.5], [0.9, 0.5], [0.1, 0.8], [0.9, 0.8]], [[0.1, 0.8], [0.9, 0.8], [0.9, 0.5], [0.1, 0.5]],
                     [[0.1, 0.5], [1.2, 0.5], [0.9, 0.8], [0.1, 0.8]]):
            with self.assertRaises(ValueError):
                built.rectify(picture(), quad, 64, 32)

    def test_maps_paint_shown_faces_from_the_picture_and_hidden_ones_plain(self):
        maps = built.maps(SLAB, picture()); rows = built.bands(SLAB); colour = maps['base_color']
        self.assertEqual(set(maps), set(local.MAPS))
        top = colour[rows['top'][0] + 8:rows['top'][1] - 8]; front = colour[rows['front'][0] + 8:rows['front'][1] - 8]
        self.assertGreater(top[..., 0].mean(), 0.7); self.assertGreater(front[:, 600:, 2].mean(), 0.7)
        self.assertGreater(front[80:200, 60:200, 1].mean(), 0.7)  # the mark, where it is on the front
        plain = colour[rows['plain'][0]:rows['plain'][1]]
        self.assertLess(float(np.abs(plain[:, 60:200].mean((0, 1)) - plain[:, 1000:1140].mean((0, 1))).max()), 0.08)  # and nowhere on a hidden face
        self.assertTrue((maps['metallic'] == 0).all() and np.allclose(maps['roughness'], 0.9))
        self.assertTrue(np.allclose(np.linalg.norm(maps['normal'] * 2 - 1, axis=-1), 1, atol=1e-6))

    def test_a_face_past_the_prop_is_refused(self):
        wide = dict(SLAB, front=[[0.1, 0.5], [0.9, 0.5], [0.9, 0.9], [0.1, 0.9]])
        with self.assertRaisesRegex(ValueError, 'kerb: the front face reaches past the prop'):
            built.maps(wide, picture(), 'kerb')

    def test_check_refuses_what_it_cannot_build(self):
        built.check('ok', SLAB); built.check('ok', PANEL)
        for change in ({'shape': 'ball'}, {'size': [2.0, 1.0]}, {'size': [2.0, 1.0, 0.0]}, {'round': 0.2}, {'reference': 'a/b.png'}, {'roughness': 2}, {'roughness': '0.9'}, {'relief': None}, {'extra': 1}):
            with self.assertRaises(ValueError, msg=str(change)):
                built.check('bad', dict(SLAB, **change))
        with self.assertRaises(ValueError):
            built.check('bad', {key: value for key, value in SLAB.items() if key != 'top'})
        with self.assertRaises(ValueError):
            built.check('bad', dict(PANEL, round=0.01))

    def test_build_writes_a_model_folder_and_its_record(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp); picture().save(temp / 'slab.png')
            record = built.build('kerb', SLAB, temp, temp / 'out' / 'kerb'); folder = temp / 'out' / 'kerb'
            self.assertEqual(sorted(path.name for path in folder.iterdir()), ['built.json', 'model.glb'] + [f'texture_0_{kind}.png' for kind in sorted(local.MAPS)])
            self.assertEqual(json.loads((folder / 'built.json').read_text(encoding='utf-8')), record)
            self.assertEqual((record['kind'], record['prop'], record['size']), ('envkit-built', 'kerb', [2.0, 1.0, 0.2]))
            with Image.open(folder / 'texture_0_base_color.png') as colour:
                self.assertEqual(colour.size, (built.SIZE, built.SIZE))
            self.assertEqual((folder / 'model.glb').read_bytes()[:4], b'glTF')
            with self.assertRaises(ValueError):
                built.build('kerb', SLAB, temp, folder)  # never over one already there
            with self.assertRaises(ValueError):
                built.build('gone', dict(SLAB, reference='gone.png'), temp, temp / 'out' / 'gone')
            self.assertFalse((temp / 'out' / 'gone').exists())

    def test_a_built_prop_may_say_which_prop_of_a_sheet_it_makes(self):
        built.check('kerb', {**SLAB, 'of': 'yard/kerb'})
        for of in ('kerb', 'yard/', ['yard', 'kerb']):
            with self.assertRaisesRegex(ValueError, 'of is the'):
                built.check('kerb', {**SLAB, 'of': of})

    def test_a_prop_whose_name_is_no_safe_folder_name_is_refused(self):
        from argparse import Namespace
        from tools.envkit import __main__ as command
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp); (temp / 'set.json').write_text(json.dumps({'props': {'kerb': SLAB, '../kerb': SLAB}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'safe IDs: ../kerb'):
                command.command_built(Namespace(set=str(temp / 'set.json'), references=str(temp), output=str(temp / 'out'), prop=['kerb']))
            self.assertFalse((temp / 'out').exists())  # before anything is built

    def test_the_shipped_built_sets_are_buildable(self):
        for path in sorted(Path(local.__file__).with_name('sets').glob('*-built.json')):
            for name, spec in json.loads(path.read_text(encoding='utf-8'))['props'].items():
                maker = signs if spec.get('shape') == 'sign' else blocks if spec.get('shape') == 'blocks' else built  # a sign and a prop of boxes are built by their own modules (`envkit built` tells them apart the same way)
                maker.check(name, spec); maker.mesh(spec)
        self.assertTrue(hasattr(track, 'write_glb'))


if __name__ == '__main__':
    unittest.main()
