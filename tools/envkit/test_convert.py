"""A generated model reaches the game upright, to scale, facing front, with unit normals and node-sized meshes."""
import json
import re
import struct
import tempfile
import unittest
from pathlib import Path

import numpy as np

from . import convert, prop_fixture as fixture


def glb(path, vertices, normals, uvs, faces, *, rotation=None):
    """A binary glTF holding one triangle mesh under one node."""
    blobs = [np.asarray(vertices, '<f4').tobytes(), np.asarray(normals, '<f4').tobytes(), np.asarray(uvs, '<f4').tobytes(),
             np.asarray(faces, '<u4').tobytes()]
    views, offset = [], 0
    for blob in blobs:
        views.append({'buffer': 0, 'byteOffset': offset, 'byteLength': len(blob)}); offset += len(blob)
    count = len(vertices)
    document = {'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, **({'rotation': rotation} if rotation else {})}],
                'meshes': [{'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2}, 'indices': 3}]}],
                'buffers': [{'byteLength': offset}], 'bufferViews': views,
                'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': count, 'type': 'VEC3'},
                              {'bufferView': 1, 'componentType': 5126, 'count': count, 'type': 'VEC3'},
                              {'bufferView': 2, 'componentType': 5126, 'count': count, 'type': 'VEC2'},
                              {'bufferView': 3, 'componentType': 5125, 'count': len(faces) * 3, 'type': 'SCALAR'}]}
    text = json.dumps(document).encode(); text += b' ' * (-len(text) % 4); binary = b''.join(blobs)
    Path(path).write_bytes(b'glTF' + struct.pack('<II', 2, 28 + len(text) + len(binary)) + struct.pack('<II', len(text), 0x4E4F534A) + text
                           + struct.pack('<II', len(binary), 0x004E4942) + binary)
    return Path(path)


# A wall in glTF space: 2 wide (X), 4 tall (Y), facing the viewer (+Z).
WALL = dict(vertices=[[-1, 0, 0], [1, 0, 0], [1, 4, 0], [-1, 4, 0]], normals=[[0, 0, 1]] * 4, uvs=[[0, 1], [1, 1], [1, 0], [0, 0]],
            faces=[[0, 1, 2], [0, 2, 3]])


class ConvertTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(); self.addCleanup(self.folder.cleanup); self.root = Path(self.folder.name)

    def test_a_model_stands_up_to_scale_and_faces_front(self):
        vertices, normals, uvs, faces = convert.read_glb(glb(self.root / 'wall.glb', **WALL))
        points, turned, texture, scale, angles = convert.fit(vertices, normals, uvs, 2.0)
        self.assertAlmostEqual(scale, 0.5); self.assertEqual(angles, (0.0, 0.0, 0.0))
        np.testing.assert_allclose(points.min(0), [-0.5, 0, 0], atol=1e-9); np.testing.assert_allclose(points.max(0), [0.5, 0, 2.0], atol=1e-9)
        np.testing.assert_allclose(turned, [[0, 1, 0]] * 4, atol=1e-9)  # glTF's front is the game's +Y
        np.testing.assert_allclose(texture, uvs)  # unchanged: flipping v scrambled every island in the client
        # Still a rotation, not a mirror: the triangles keep facing the way their normals point.
        self.assertGreater(np.cross(points[1] - points[0], points[2] - points[0]) @ turned[0], 0)

    def test_a_node_transform_in_the_file_is_applied(self):
        quarter = [0, 0.7071067811865476, 0, 0.7071067811865476]  # 90 degrees about glTF's up axis
        vertices, normals, _, _ = convert.read_glb(glb(self.root / 'turned.glb', **WALL, rotation=quarter))
        np.testing.assert_allclose(normals, [[1, 0, 0]] * 4, atol=1e-6); self.assertAlmostEqual(float(np.ptp(vertices[:, 0])), 0, places=5)

    def test_a_model_left_at_three_quarters_is_squared_but_a_shapeless_one_is_not(self):
        box = np.array([[x, y, z] for x in (-1, 1) for y in (-0.4, 0.4) for z in (0, 2)], float)
        angle = np.radians(30); turn = np.array([[np.cos(angle), -np.sin(angle), 0], [np.sin(angle), np.cos(angle), 0], [0, 0, 1]])
        self.assertAlmostEqual(convert.square_up(box @ turn.T), -30.0, delta=0.3)
        self.assertEqual(convert.square_up(box), 0.0)
        ring = np.array([[np.cos(a), np.sin(a), 0] for a in np.linspace(0, 2 * np.pi, 90, endpoint=False)])
        self.assertEqual(convert.square_up(ring), 0.0)

    def test_a_leaning_box_is_stood_upright_but_a_ball_is_left_alone(self):
        corners = np.array([[x, y, z] for x in (-1, 1) for y in (-0.4, 0.4) for z in (0, 2)], float)  # 2 wide, 0.8 deep, 2 tall
        faces = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
        leaning = corners @ convert._turn(20.0, 12.0, -7.0).T  # as a model drawn from above and to one side comes back
        angles = convert.upright(leaning, faces)
        self.assertNotEqual(angles, (0.0, 0.0, 0.0))
        stood = leaning @ convert._turn(*angles).T
        np.testing.assert_allclose(np.ptp(stood, axis=0), [2.0, 0.8, 2.0], rtol=0.015)  # the same box, the same way round
        self.assertEqual(convert.upright(corners, faces), (0.0, 0.0, 0.0))  # already square: nothing to do
        ball = np.random.default_rng(3).normal(size=(3000, 3)); ball /= np.linalg.norm(ball, axis=1)[:, None]  # no way up to find
        self.assertEqual(convert.upright(ball, np.arange(3000).reshape(-1, 3)), (0.0, 0.0, 0.0))
        # Through fit, the leaning box ends standing on the ground at its stated height.
        points, _, _, _, used = convert.fit(leaning @ convert.TO_GAME, np.tile([0, 0, 1.0], (8, 1)), np.zeros((8, 2)), 2.0, faces=faces)
        self.assertEqual(used, angles); np.testing.assert_allclose(np.ptp(points, axis=0), [2.0, 0.8, 2.0], rtol=0.015)

    def test_a_two_sided_sign_is_its_front_sheet_and_a_half_turned_copy(self):
        def slab(low, high):  # a box and its outward triangles
            corners = np.array([[x, y, z] for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])], float)
            return corners, np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
        front, faces = slab((-0.4, 0.2, 0.0), (0.4, 0.3, 1.0))  # upright, as the generator stood it
        rear = slab((-0.4, 0.1, 0.0), (0.4, 0.2, 1.1))[0]; rear[:, 1] -= 0.45 * (1 - rear[:, 2] / 1.1)  # slanting away behind it
        points = np.concatenate([front, rear]); both = np.concatenate([faces, faces + 8])
        normals = np.tile([0, 1.0, 0], (16, 1)); uvs = np.linspace(0, 1, 32).reshape(16, 2)
        sheet, out, texture, made = convert.two_sided(points, normals, uvs, both, 15.0)
        self.assertEqual((len(sheet), len(made)), (16, 24))  # the front slab twice; nothing of the invented rear
        np.testing.assert_allclose(texture[:8], uvs[:8]); np.testing.assert_allclose(texture[8:], uvs[:8])  # both sides show the front's picture
        np.testing.assert_allclose(out[0], [0, np.cos(np.radians(15)), np.sin(np.radians(15))], atol=1e-9)  # leaning back
        np.testing.assert_allclose(out[8], out[0] * [-1, -1, 1], atol=1e-9)
        # A half turn about an upright line: the same heights, the footprint the same either way round, no mirror.
        np.testing.assert_allclose(sheet[8:, 2], sheet[:8, 2]); middle = (sheet[:, 1].min() + sheet[:, 1].max()) / 2
        np.testing.assert_allclose(sorted(sheet[:8, 1] - middle), sorted(middle - sheet[8:, 1]), atol=1e-9)
        for a, b, c in made:  # every triangle of both slabs still faces out of its own slab
            self.assertGreater(np.cross(sheet[b] - sheet[a], sheet[c] - sheet[a]) @ (sheet[[a, b, c]].mean(0) - sheet[:8 if a < 8 else 16][-8:].mean(0)), 0)
        self.assertAlmostEqual(float(sheet[:8, 1].min()), float(sheet[8:, 1].max()), places=6)  # their backs meet along the top
        with self.assertRaisesRegex(ValueError, 'not a two-sided sign'):
            convert.two_sided(front, normals[:8], uvs[:8], faces, 15.0)

    def test_a_model_whose_front_came_back_facing_a_side_is_turned(self):
        from PIL import Image
        model = glb(self.root / 'wall.glb', **WALL); Image.new('RGB', (8, 8), (200, 100, 50)).save(self.root / 'colour.png')
        made = convert.shape(model, {'base_color': self.root / 'colour.png'}, height=2.0, turn=90)
        np.testing.assert_allclose(made['normals'], [[-1, 0, 0]] * 4, atol=1e-9)  # counter-clockwise seen from above: the front now faces -X
        np.testing.assert_allclose(made['vertices'].max(0) - made['vertices'].min(0), [0, 1.0, 2.0], atol=1e-9)
        np.testing.assert_allclose(made['vertices'].mean(0)[:2], [0, 0], atol=1e-9)  # still centred on its spot
        self.assertIsNone(made['colour']); self.assertIsNone(made['flat'])  # nothing retouched: the picture ships as generated

    def test_a_copied_wall_reaches_no_further_than_its_own_patch_of_the_picture(self):
        # The map of places is coarser than the picture. A texel at the edge of the wall's patch has its place blended
        # with the patch beside it in the picture, here one 50 metres away, and shows what lies off the wall (black).
        # Read as wall, such texels made it metres longer than it is, and a target longer than the wall took the
        # blotches that filled the added length (the Iron Sight Arms shop's back wall, 2026-11-14).
        where = np.zeros((32, 32, 3), np.float32); covered = np.zeros((32, 32), np.float32)
        across, up = np.meshgrid((np.arange(16) + 0.5) / 16, 1 - (np.arange(16) + 0.5) / 16); level = np.zeros_like(across)
        where[:16, :16] = np.dstack([across, level, up]); where[:16, 16:] = np.dstack([50 + across, level, up])  # the wall, a metre long, and its far neighbour
        where[16:, :16] = np.dstack([10 + 12 * across, level, up]); covered[:16] = 1; covered[16:, :16] = 1  # what it is copied over, twelve metres long
        colour = np.zeros((128, 128, 3), np.float32); colour[:64, :62] = (0.8, 0.0, 0.0); colour[64:, :64] = 0.4
        source = np.zeros((32, 32), bool); source[:16, :16] = True; target = np.zeros((32, 32), bool); target[16:, :16] = True
        made = convert._copied(colour.copy(), where, covered, target, source, {})
        np.testing.assert_allclose(made[64:, :64], np.broadcast_to(np.float32([0.8, 0.0, 0.0]), (64, 64, 3)), atol=1e-5)  # the wall again and again, none of the black

    def test_a_colour_picture_is_toned_painted_and_given_a_wire_mesh_by_place_on_the_model(self):
        from PIL import Image
        vertices, normals, uvs, faces = convert.read_glb(glb(self.root / 'wall.glb', **WALL))
        points, _, texture, _, _ = convert.fit(vertices, normals, uvs, 2.0)  # 1 wide (x -0.5 to 0.5), 2 tall, the picture across the whole of it
        picture = Image.new('RGB', (64, 64), (200, 100, 50))
        toned, flat, _ = convert.retouch(picture, points, texture, faces, tone=0.5)
        self.assertEqual(toned.mode, 'RGB'); self.assertIsNone(flat); self.assertEqual(toned.getpixel((5, 5)), (100, 50, 25))
        self.assertEqual(convert.retouch(picture, points, texture, faces, tone=[0.5, 1.0, 2.0])[0].getpixel((5, 5)), (100, 100, 100))  # a tone for each of red, green and blue
        painted, flat, _ = convert.retouch(picture, points, texture, faces, paint=[{'box': [[-0.6, -0.1, 1.0], [0.6, 0.1, 2.1]], 'colour': [1, 2, 3]}])
        self.assertIsNone(flat); self.assertEqual(painted.getpixel((32, 8)), (1, 2, 3)); self.assertEqual(painted.getpixel((32, 56)), (200, 100, 50))  # the top half only
        # With `facing`, only the faces that look that way are painted: a lamp's lens and not the housing round it.
        results = []
        for way in ([0, 1, 0], [0, -1, 0]):
            try:
                results.append(convert.retouch(picture, points, texture, faces, paint=[{'box': [[-0.6, -0.1, 1.0], [0.6, 0.1, 2.1]], 'colour': [1, 2, 3], 'facing': way}])[0].getpixel((32, 8)))
            except ValueError as refused:
                self.assertIn('faces the way', str(refused)); results.append(None)
        self.assertEqual(sorted(results, key=str), [(1, 2, 3), None])  # the wall looks one way along Y and is painted from that side alone
        # A wall is copied over what the generator left blank beside it, height for height: the left half of a wall that
        # is red below and blue above, laid over its plain right half.
        banded = np.zeros((64, 64, 3), np.uint8); banded[:, :32] = (0, 0, 255); banded[32:, :32] = (255, 0, 0); banded[:, 32:] = (90, 90, 90)
        whole = np.asarray(convert.retouch(Image.fromarray(banded), points, texture, faces, copy=[{'box': [[-0.6, -0.1, -0.1], [0.0, 0.1, 2.1]], 'from': [[0.0, -0.1, -0.1], [0.6, 0.1, 2.1]]}])[0])
        self.assertFalse((whole == 90).all(-1).any())  # nothing of the plain half is left
        self.assertTrue((whole[4:28] == (0, 0, 255)).all()); self.assertTrue((whole[36:60] == (255, 0, 0)).all())  # and each height has its own band, right across
        with self.assertRaisesRegex(ValueError, 'holds none of the model'):
            convert.retouch(picture, points, texture, faces, copy=[{'box': [[-0.6, -0.1, -0.1], [0.0, 0.1, 2.1]], 'from': [[5.0, 5.0, 0.0], [6.0, 6.0, 1.0]]}])
        # Mirrored, the half copied over takes the clean half from the middle outwards: a green edge strip and a red
        # inner strip on the left come out red beside the middle and green at the far edge on the right.
        halves = np.full((64, 64, 3), 90, np.uint8); halves[:, :16] = (0, 255, 0); halves[:, 16:32] = (255, 0, 0)
        both = {'box': [[-0.6, -0.1, -0.1], [0.0, 0.1, 2.1]], 'from': [[0.0, -0.1, -0.1], [0.6, 0.1, 2.1]]}  # the picture's left is the wall's +x
        mirrored = np.asarray(convert.retouch(Image.fromarray(halves), points, texture, faces, copy=[{**both, 'mirror': True}])[0])
        self.assertTrue((mirrored[:, 36:44] == (255, 0, 0)).all()); self.assertTrue((mirrored[:, 52:60] == (0, 255, 0)).all())
        moved = np.asarray(convert.retouch(Image.fromarray(halves), points, texture, faces, copy=[both])[0])  # copied plainly it is the same way round
        self.assertTrue((moved[:, 36:44] == (0, 255, 0)).all()); self.assertTrue((moved[:, 52:60] == (255, 0, 0)).all())
        # With a rise each height takes the wall that much higher: the blue upper half comes half a metre down the copy.
        risen = np.asarray(convert.retouch(Image.fromarray(banded), points, texture, faces, copy=[{'box': [[-0.6, -0.1, -0.1], [0.0, 0.1, 2.1]], 'from': [[0.0, -0.1, -0.1], [0.6, 0.1, 2.1]], 'rise': 0.5}])[0])
        self.assertTrue((risen[4:44, 36:60] == (0, 0, 255)).all()); self.assertTrue((risen[52:60, 36:60] == (255, 0, 0)).all())
        self.assertTrue((risen[4:28, 4:28] == (0, 0, 255)).all()); self.assertTrue((risen[36:60, 4:28] == (255, 0, 0)).all())  # the wall copied from is as it was
        meshed, flat, plain = convert.retouch(picture, points, texture, faces, mesh=[{'box': [[-0.6, -0.1, -0.1], [0.6, 0.1, 1.0]], 'pitch': 0.25, 'wire': 0.05}])
        self.assertEqual(meshed.mode, 'RGBA'); pixels = np.asarray(meshed); lower, upper = pixels[36:], pixels[:28]
        self.assertTrue((upper[..., 3] == 255).all()); np.testing.assert_array_equal(upper[0, 0, :3], [200, 100, 50])  # outside the panel nothing changes
        gaps = float((lower[..., 3] == 0).mean()); self.assertGreater(gaps, 0.4); self.assertLess(gaps, 0.8)  # wires a fifth of the pitch, crossing
        self.assertTrue((lower[..., :3] == convert.WIRE).all())  # the wire's colour under the gaps too, so a filtered edge has no fringe
        self.assertTrue(np.asarray(flat)[40:].all()); self.assertFalse(np.asarray(flat)[:28].any())  # the panel's relief is levelled
        # What a picture brings see-through of its own stays so through a retouch (a built prop's gaps between its bars;
        # user, 2026-12-17: "shouldn't in between the bars be transparent?"), and a solid alpha channel is no gap.
        cut = np.dstack([np.asarray(picture.convert('RGB')), np.full((64, 64), 255, np.uint8)]); cut[8:16, 8:16, 3] = 0
        self.assertIsNone(convert.open_texels(picture)); self.assertIsNone(convert.open_texels(Image.fromarray(np.dstack([cut[..., :3], np.full((64, 64), 255, np.uint8)]), 'RGBA')))
        self.assertEqual(int((~convert.open_texels(Image.fromarray(cut, 'RGBA'))).sum()), 64)
        kept = convert.retouch(Image.fromarray(cut, 'RGBA'), points, texture, faces, tone=0.5)[0]
        self.assertEqual(kept.mode, 'RGBA'); self.assertEqual((kept.getpixel((10, 10))[3], kept.getpixel((30, 30))), (0, (100, 50, 25, 255)))
        both_ = np.asarray(convert.retouch(Image.fromarray(cut, 'RGBA'), points, texture, faces, mesh=[{'box': [[-0.6, -0.1, -0.1], [0.6, 0.1, 1.0]], 'pitch': 0.25, 'wire': 0.05}])[0])
        self.assertTrue((both_[8:16, 8:16, 3] == 0).all()); self.assertGreater(float((both_[36:, :, 3] == 0).mean()), 0.4)  # its own gap and the mesh's
        self.assertIsNone(plain)  # a wire mesh smooths nothing: the other maps of its panel stay as they are
        row = np.asarray(meshed)[60, :, 3]; self.assertGreaterEqual(int((np.diff(row.astype(int)) != 0).sum()), 6)  # wires and gaps alternate along it
        with self.assertRaisesRegex(ValueError, 'thinner'):
            convert.retouch(picture, points, texture, faces, mesh=[{'box': [[-1, -1, 0], [1, 1, 1]], 'pitch': 0.1, 'wire': 0.2}])
        # The pattern is laid along the way the panel runs. Laid by x + y it was out of step on the two faces of a panel
        # by the panel's thickness, and a panel across the corner of a yard would have had level stripes for diamonds.
        from . import glow
        along = np.linspace(0, 2, 400); faces_apart = np.array([[x, y, 1.0] for x in along for y in (-0.02, 0.02)])
        np.testing.assert_array_equal(convert._run(faces_apart), [1.0, 0.0])  # along the axis exactly, whichever face a texel is on
        slant = np.array([[x, -x, 1.0] for x in along / np.sqrt(2)]); ahead = convert._run(slant)
        np.testing.assert_allclose(ahead, [np.sqrt(0.5), -np.sqrt(0.5)], atol=1e-9); up = np.linspace(0, 1, 400)
        diamonds = glow.wires((slant[:, :2] @ ahead)[:, None], up[None, :], 0.25, 0.05); straight = glow.wires(along[:, None], up[None, :], 0.25, 0.05)
        self.assertGreater(float((diamonds == straight).mean()), 0.99)  # the diagonal panel shows what a panel along X shows
        self.assertTrue(diamonds.any(1).all() and (~diamonds).any(1).all())  # wires and gaps along every line of it: no stripes
        corner = np.array([[x, 0.0, 1.0] for x in along] + [[0.0, y, 1.0] for y in along])
        with self.assertRaisesRegex(ValueError, 'one flat panel'):  # two panels round a corner are two parts
            convert._run(corner)

    def test_a_livery_is_one_paint_turned_into_another_and_a_picture_laid_on_a_wall(self):
        from unittest import mock
        from PIL import Image
        vertices, normals, uvs, faces = convert.read_glb(glb(self.root / 'wall.glb', **WALL))
        points, _, texture, _, _ = convert.fit(vertices, normals, uvs, 2.0)  # 1 wide, 2 tall, looking along +Y; the picture's left is the wall's +x
        # Red paint, worn darker in its lower half, on grey concrete: the red turns yellow and keeps its wear; the grey stays.
        worn = np.full((64, 64, 3), 120, np.uint8); worn[:32, :32] = (200, 20, 20); worn[32:, :32] = (100, 10, 10)
        yellow = np.asarray(convert.retouch(Image.fromarray(worn), points, texture, faces, recolour=[{'from': [200, 20, 20], 'to': [220, 180, 20]}])[0]).astype(int)
        self.assertTrue((np.abs(yellow[4:28, 4:28] - (220, 180, 20)) <= 2).all()); self.assertTrue((np.abs(yellow[36:60, 4:28] - (110, 90, 10)) <= 2).all())
        self.assertTrue((yellow[:, 32:] == 120).all())
        # Another hue is no part of it, and neither is the red outside a box that is stated.
        blue = worn.copy(); blue[:, :32] = (20, 20, 200)
        self.assertTrue((np.asarray(convert.retouch(Image.fromarray(blue), points, texture, faces, recolour=[{'from': [200, 20, 20], 'to': [220, 180, 20]}])[0]) == blue).all())
        upper = np.asarray(convert.retouch(Image.fromarray(worn), points, texture, faces, recolour=[{'from': [200, 20, 20], 'to': [220, 180, 20], 'box': [[-0.6, -0.1, 1.0], [0.6, 0.1, 2.1]]}])[0]).astype(int)
        self.assertTrue((np.abs(upper[4:28, 4:28] - (220, 180, 20)) <= 2).all()); self.assertTrue((upper[36:60, 4:28] == (100, 10, 10)).all())
        grey = np.asarray(convert.retouch(Image.fromarray(worn), points, texture, faces, recolour=[{'from': [200, 20, 20], 'to': [60, 60, 60]}])[0]).astype(int)
        self.assertLessEqual(int(np.ptp(grey[4:28, 4:28], axis=-1).max()), 1)  # a grey takes the colour out
        # A picture laid on the wall is seen the right way round by someone facing it: red on their left (the wall's +x),
        # green on their right, and see-through texels leave the wall.
        liveries = self.root / 'liveries'; liveries.mkdir()
        mark = np.zeros((20, 40, 4), np.uint8); mark[:, :20] = (255, 0, 0, 255); mark[:, 20:] = (0, 255, 0, 255); mark[:5] = 0
        Image.fromarray(mark, 'RGBA').save(liveries / 'mark.png')
        plain = Image.new('RGB', (64, 64), (90, 90, 90)); part = {'box': [[-0.6, -0.1, 0.0], [0.6, 0.1, 2.0]], 'facing': [0, 1, 0], 'image': 'mark.png'}
        with mock.patch.object(convert, 'LIVERIES', liveries):
            shown, flat, evened = convert.retouch(plain, points, texture, faces, decal=[{**part, 'fit': 'fill'}]); shown = np.asarray(shown).astype(int)
            self.assertEqual(len(evened), 1); self.assertTrue(evened[0][0][20:60].all()); self.assertFalse(evened[0][0][:12].any())  # the other maps are evened out under it
            self.assertTrue((shown[20:60, 4:28] == (255, 0, 0)).all()); self.assertTrue((shown[20:60, 36:60] == (0, 255, 0)).all())
            self.assertTrue((shown[:12] == 90).all())  # the picture's see-through top quarter
            self.assertTrue(np.asarray(flat)[20:60].all()); self.assertFalse(np.asarray(flat)[:12].any())  # the relief is levelled under what was laid
            # Held whole, the picture (twice as wide as high) lies in the middle of a face twice as high as wide and leaves the rest.
            held = np.asarray(convert.retouch(plain, points, texture, faces, decal=[{**part, 'box': [[-0.5, -0.1, 0.0], [0.5, 0.1, 2.0]]}])[0]).astype(int)
            self.assertTrue((held[:22] == 90).all()); self.assertTrue((held[42:] == 90).all()); self.assertTrue((held[30:38, 4:28] == (255, 0, 0)).all())
            with self.assertRaisesRegex(ValueError, 'faces the way'):
                convert.retouch(plain, points, texture, faces, decal=[{**part, 'facing': [0, -1, 0]}])
            with self.assertRaisesRegex(ValueError, 'No livery picture'):
                convert.retouch(plain, points, texture, faces, decal=[{**part, 'image': 'none.png'}])

    def test_lettering_modelled_on_a_board_is_pressed_flat_into_it(self):
        """The Ares Depot's reskins (user, 2026-12-11): the old name stood out of the sign board in the mesh and showed through the new picture."""
        # A board 4 by 2 looking along +Y at y = 0, a letter standing 5 cm out of it (its face and its four sides), and a frame 30 cm out.
        board = [[-2, 0, 0], [2, 0, 0], [2, 0, 2], [-2, 0, 2]]; letter = [[-0.5, 0.05, 0.5], [0.5, 0.05, 0.5], [0.5, 0.05, 1.5], [-0.5, 0.05, 1.5]]
        foot = [[-0.5, 0, 0.5], [0.5, 0, 0.5], [0.5, 0, 1.5], [-0.5, 0, 1.5]]; frame = [[-2, 0.3, 1.9], [2, 0.3, 1.9], [2, 0.3, 2.0], [-2, 0.3, 2.0]]
        vertices = np.array(board + letter + foot + frame, float); quad = lambda a, b, c, d: [[a, c, b], [a, d, c]]
        faces = np.array(quad(0, 1, 2, 3) + quad(4, 5, 6, 7) + [face for side in range(4) for face in quad(8 + side, 8 + (side + 1) % 4, 4 + (side + 1) % 4, 4 + side)] + quad(12, 13, 14, 15))
        normals = np.tile([0.0, 1.0, 0.0], (len(vertices), 1)); uvs = np.zeros((len(vertices), 2))
        part = {'box': [[-2.1, -0.5, -0.1], [2.1, 0.5, 2.1]], 'facing': [0, 1, 0]}
        points, turned, _, kept = convert.pressed(vertices, normals, uvs, faces, [part])
        self.assertEqual(len(kept), 6)  # the board, the letter's face and the frame; the letter's sides are pressed to nothing and gone
        self.assertEqual(sorted(set(np.round(points[:, 1], 6))), [0.0, 0.3])  # the letter lies in the board; the frame, deeper than the depth, stands
        np.testing.assert_allclose(turned, np.tile([0.0, 1.0, 0.0], (len(points), 1)), atol=1e-9)
        self.assertEqual(sorted(set(np.round(convert.pressed(vertices, normals, uvs, faces, [{**part, 'depth': 0.4}])[0][:, 1], 6))), [0.0])
        with self.assertRaisesRegex(ValueError, 'faces the way'):
            convert.pressed(vertices, normals, uvs, faces, [{**part, 'facing': [0, -1, 0]}])
        # The underside of a letter, looking back at the board, comes to lie in it turned over: the game would draw a hole
        # there, the old name's outline (user, 2026-12-11: "ares is still barely visible"). It is wound to look as the board does.
        under = np.vstack([faces, [[4, 5, 6]]]); points, _, _, kept = convert.pressed(vertices, normals, uvs, under, [part])
        corners = points[kept]; looks = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])[:, 1]
        self.assertEqual(len(kept), 7); self.assertTrue((looks > 0).all())
        # A face of no area outside the boxes is none of the press's to take away.
        self.assertEqual(len(convert.pressed(np.vstack([vertices, [[9, 9, 9]]]), np.vstack([normals, [[0, 1, 0]]]), np.vstack([uvs, [[0, 0]]]), np.vstack([faces, [[16, 16, 16]]]), [part])[3]), 7)
        # A wall is measured along its own normal: one that leans 14 degrees from the way stated lies wholly in its plane (review, 2026-12-11).
        lean = np.radians(14); tilt = np.array([[1, 0, 0], [0, np.cos(lean), np.sin(lean)], [0, -np.sin(lean), np.cos(lean)]])
        normal, level = convert.wall(points @ tilt.T, kept, {'box': [[-2.1, -1.0, -0.6], [2.1, 1.0, 2.1]], 'facing': [0, 1, 0]})
        np.testing.assert_allclose(normal, tilt @ [0, 1, 0], atol=1e-9); self.assertAlmostEqual(level, 0.0, places=9)
        self.assertIsNone(convert.wall(points, kept, {**part, 'facing': [0, -1, 0]}))
        # A decal is refused on a board whose lettering still stands in the mesh, and taken once it is pressed (or stated as meant).
        from unittest import mock
        from PIL import Image
        liveries = self.root / 'liveries'; liveries.mkdir(); Image.new('RGB', (8, 4), (9, 9, 9)).save(liveries / 'mark.png')
        self.assertAlmostEqual(convert.relief_under(vertices, faces, part), 1 / 9.4, places=3); self.assertEqual(convert.relief_under(points, kept, part), 0.0)
        spread = np.array([[0.5 + point[0] / 4.2, 0.5 - (point[2] - 1) / 2.2] for point in vertices]); picture = Image.new('RGB', (64, 64), (90, 90, 90))
        with mock.patch.object(convert, 'LIVERIES', liveries):
            with self.assertRaisesRegex(ValueError, 'stands out of its plane'):
                convert.retouch(picture, vertices, spread, faces, decal=[{**part, 'image': 'mark.png'}])
            convert.retouch(picture, vertices, spread, faces, decal=[{**part, 'image': 'mark.png', 'relief': True}])
            flat = convert.pressed(vertices, normals, spread, faces, [part]); convert.retouch(picture, flat[0], flat[2], flat[3], decal=[{**part, 'image': 'mark.png'}])
            # A see-through picture is laid once: its two passes (at the grain, then face by face) do not lay it on itself (review, 2026-12-11).
            Image.new('RGBA', (8, 4), (255, 255, 255, 128)).save(liveries / 'veil.png')
            veiled = np.asarray(convert.retouch(picture, flat[0], flat[2], flat[3], decal=[{**part, 'image': 'veil.png', 'fit': 'fill'}])[0].convert('RGB'))
            self.assertEqual(int(veiled.max()), 173)  # 90 under half of 255, not under three quarters of it (214)

    def test_a_sign_board_is_made_one_clean_panel_with_a_block_of_the_picture_to_itself(self):
        """The Ares Depot's reskins (user, 2026-12-11, "still barely visible"): the board's picture was cut into pieces along the old letters, and each piece's edge blends with its neighbour's at a distance."""
        # A board 4 by 2 looking along +Y, cut into four faces whose picture is the top left of a 1024 picture at 64 texels a metre; a face that reaches past the box is left.
        vertices = np.array([[-2, 0, 0], [0, 0, 0], [2, 0, 0], [-2, 0, 2], [0, 0, 2], [2, 0, 2], [3, 0, 0], [3, 0, 2]], float); quad = lambda a, b, c, d: [[a, c, b], [a, d, c]]
        faces = np.array(quad(0, 1, 4, 3) + quad(1, 2, 5, 4) + quad(2, 6, 7, 5)); normals = np.tile([0.0, 1.0, 0.0], (len(vertices), 1))
        uvs = np.array([[(2 - point[0]) / 16, (2 - point[2]) / 16] for point in vertices]); part = {'box': [[-2.0, -0.5, 0.0], [2.0, 0.5, 2.0]], 'facing': [0, 1, 0]}
        points, turned, spots, kept = convert.boarded(vertices, normals, uvs, faces, [part], 1024)
        self.assertEqual(len(kept), 4)  # the face past the box, and the panel in one piece
        panel = kept[(np.abs(points[kept][:, :, 1] - convert.BOARD_PROUD) < 1e-9).all(1)]; self.assertEqual(len(panel), 2)
        corners = points[panel]; self.assertTrue((np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])[:, 1] > 0).all())  # it looks as the board did
        np.testing.assert_allclose([points[panel][..., 0].min(), points[panel][..., 0].max(), points[panel][..., 2].min(), points[panel][..., 2].max()], [-2, 2, 0, 2], atol=1e-9)
        block = spots[panel].reshape(-1, 2) * 1024; low, high = block.min(0), block.max(0); np.testing.assert_allclose(high - low, [256, 128], atol=1e-6)  # 64 texels a metre
        rest = spots[np.setdiff1d(kept.reshape(-1), panel.reshape(-1))] * 1024  # what the face left shows: none of it within the block or the texels kept clear round it
        self.assertFalse(((rest > low - convert.BOARD_PAD + 1) & (rest < high + convert.BOARD_PAD - 1)).all(1).any())
        self.assertTrue((low >= convert.BOARD_PAD - 1e-6).all() and (high <= 1024 - convert.BOARD_PAD + 1e-6).all())
        with self.assertRaisesRegex(ValueError, 'faces the way'):
            convert.boarded(vertices, normals, uvs, faces, [{**part, 'facing': [0, -1, 0]}], 1024)
        # On a wall turned 10 degrees from the way stated the panel is still the box's rectangle as its decal is drawn, dropped on to the wall (review, 2026-12-11).
        yaw = np.radians(10); spin = np.array([[np.cos(yaw), -np.sin(yaw), 0], [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]])
        points, _, _, kept = convert.boarded(vertices @ spin.T, normals @ spin.T, uvs, faces, [{'box': [[-1.5, -1.0, 0.0], [1.5, 1.0, 2.0]], 'facing': [0, 1, 0]}], 1024)
        panel = points[kept[-2:]].reshape(-1, 3); np.testing.assert_allclose([panel[:, 0].min(), panel[:, 0].max()], [-1.5, 1.5], atol=1e-9)
        np.testing.assert_allclose(panel @ (spin @ [0, 1, 0]), convert.BOARD_PROUD, atol=1e-9)  # in the wall's plane, proud of it
        with self.assertRaisesRegex(ValueError, 'no room'):  # a picture all of which is shown already
            convert.boarded(vertices, normals, np.array([[(3 - point[0]) / 5, (2 - point[2]) / 2] for point in vertices]), faces, [part], 64)

    def test_a_pattern_is_smoothed_off_a_surface_and_its_tones_are_left(self):
        """The Ares Depot's wall came back with its fence's chain-link painted on it (seen in the client, 2026-11-11)."""
        from PIL import Image
        vertices, normals, uvs, faces = convert.read_glb(glb(self.root / 'wall.glb', **WALL))
        points, _, texture, _, _ = convert.fit(vertices, normals, uvs, 2.0)  # 1 wide, 2 tall: 64 texels to the metre across, 32 up
        stripes = np.zeros((64, 64, 3), np.uint8); stripes[:] = (200, 200, 200); stripes[:, ::4] = (40, 40, 40)  # a dark line every sixteenth of a metre
        smoothed, flat, plain = convert.retouch(Image.fromarray(stripes), points, texture, faces, smooth=[{'box': [[-0.6, -0.1, -0.1], [0.6, 0.1, 1.0]], 'radius': 0.1}])
        self.assertEqual(smoothed.mode, 'RGB'); pixels = np.asarray(smoothed).astype(int); lower, upper = pixels[40:, 8:56, 0], pixels[:28]
        np.testing.assert_array_equal(upper, stripes[:28])  # outside the box nothing changes
        self.assertLess(int(lower.max() - lower.min()), 12); self.assertLess(abs(float(lower.mean()) - 160), 8)  # the lines are gone, the tone is theirs and the wall's
        self.assertTrue(np.asarray(flat)[40:].all()); self.assertFalse(np.asarray(flat)[:28].any())  # and the relief that drew them is levelled
        # The generator drew the same lines into the roughness and the metal: they go from those maps over the same reach.
        (chosen, reach), = plain; self.assertTrue(chosen[40:].all()); self.assertFalse(chosen[:28].any()); self.assertGreaterEqual(reach, 1)
        lined = stripes[..., 0] / 255; level = convert._levelled(lined, plain)
        np.testing.assert_array_equal(level[:28], lined[:28]); self.assertLess(float(np.ptp(level[40:, 8:56])), 12 / 255); self.assertGreater(float(np.ptp(lined[40:, 8:56])), 0.5)
        toward, _, _ = convert.retouch(Image.fromarray(stripes), points, texture, faces, smooth=[{'box': [[-0.6, -0.1, -0.1], [0.6, 0.1, 1.0]], 'radius': 0.1, 'colour': [100, 110, 120]}])
        np.testing.assert_allclose(np.asarray(toward)[40:, 8:56].reshape(-1, 3).mean(0), [100, 110, 120], atol=3)
        # A roller door's slats, which a generator draws as a moiré, are drawn again: a darker joint every quarter metre up.
        slatted, _, _ = convert.retouch(Image.fromarray(stripes), points, texture, faces, smooth=[{'box': [[-0.6, -0.1, -0.1], [0.6, 0.1, 1.0]], 'radius': 0.1, 'slats': 0.25}])
        column = np.asarray(slatted)[33:, 32, 0].astype(int)  # rows from z 0.97 down to the foot, 32 texels a metre
        self.assertGreater(int(column.max() - column.min()), column.max() * convert.SLAT_SHADE / 2)  # a joint between texel centres shows part of its shade
        self.assertEqual(int(np.argmin(column[:16])) % 8, int(np.argmin(column[16:])) % 8)  # the same joint every eight texels
        np.testing.assert_array_equal(np.asarray(slatted)[:28], stripes[:28])
        # A door in two boxes that meet: a joint where they overlap is darkened once, as deep as the others.
        halves = [{'box': [[-0.6, -0.1, -0.1], [0.6, 0.1, 0.55]], 'radius': 0.1, 'slats': 0.25}, {'box': [[-0.6, -0.1, 0.45], [0.6, 0.1, 1.0]], 'radius': 0.1, 'slats': 0.25}]
        split, _, _ = convert.retouch(Image.fromarray(stripes), points, texture, faces, smooth=halves)
        deepest = [int(np.asarray(split)[row:row + 8, 32, 0].min()) for row in range(33, 57, 8)]
        self.assertLess(max(deepest) - min(deepest), max(deepest) * convert.SLAT_SHADE / 3)
        with self.assertRaisesRegex(ValueError, 'under four texels'):  # a joint every texel and a half would alias again
            convert.retouch(Image.fromarray(stripes), points, texture, faces, smooth=[{'box': [[-0.6, -0.1, -0.1], [0.6, 0.1, 1.0]], 'radius': 0.1, 'slats': 0.05}])
        # A box that holds none of the model is a mistake in the set, not a part to pass over.
        off = [[-0.6, -0.1, 5.0], [0.6, 0.1, 6.0]]
        for retouching in ({'paint': [{'box': off, 'colour': [1, 2, 3]}]}, {'smooth': [{'box': off, 'radius': 0.1}]}, {'mesh': [{'box': off, 'pitch': 0.09, 'wire': 0.016}]}):
            with self.assertRaisesRegex(ValueError, 'holds none of the model'):
                convert.retouch(Image.fromarray(stripes), points, texture, faces, **retouching)
        # One column of texels has no neighbour to measure a step by: the blur's reach stays within the picture.
        from unittest import mock
        with mock.patch.object(convert, '_blur', wraps=convert._blur) as blur:
            convert.retouch(Image.fromarray(stripes), points, texture, faces, smooth=[{'box': [[0.001, -0.1, -0.1], [0.0155, 0.1, 1.0]], 'radius': 0.1}])
        self.assertTrue(blur.call_args_list); self.assertTrue(all(call.args[1] <= 64 / 8 for call in blur.call_args_list))
        # Each part is smoothed among its own texels, in the colour and in the other maps alike: two parts side by side
        # with the same reach do not run into each other.
        halves = np.zeros((64, 64, 3), np.uint8); halves[:, :32] = (40, 40, 40); halves[:, 32:] = (200, 200, 200)
        sides = [{'box': [[-0.6, -0.1, -0.1], [0.0, 0.1, 2.1]], 'radius': 0.2}, {'box': [[0.0, -0.1, -0.1], [0.6, 0.1, 2.1]], 'radius': 0.2}]
        apart, _, parts = convert.retouch(Image.fromarray(halves), points, texture, faces, smooth=sides)
        self.assertEqual((len(parts), parts[0][1]), (2, parts[1][1])); np.testing.assert_array_equal(np.asarray(apart), halves)
        np.testing.assert_allclose(convert._levelled(halves[..., 0] / 255, parts), halves[..., 0] / 255, atol=1 / 255)
        # Only the texels the blur can reach are worked on, and the answer is the whole picture's.
        field = np.random.default_rng(0).random((96, 96)).astype(np.float32); patch = np.zeros((96, 96), bool); patch[40:50, 60:70] = True
        whole = convert._blur(field * patch, 2) / np.maximum(convert._blur(patch.astype(np.float32), 2), 1e-6)
        with mock.patch.object(convert, '_blur', wraps=convert._blur) as blur:
            box, soft, near = convert._soften(field, patch, 2)
        self.assertTrue(near[patch[box]].all()); np.testing.assert_allclose(soft[near], whole[box][near], atol=1e-5)
        self.assertTrue(all(max(call.args[0].shape[:2]) <= 10 + 2 * 7 for call in blur.call_args_list))  # ten texels and three reaches and one round them
        # A part's tones are carried past its own texels, so the picture enlarged has them at the part's edge: a dark
        # neighbour on the texture does not show through as a fringe.
        island = np.zeros((64, 64, 3), np.uint8); island[:, 32:] = (200, 200, 200)  # black to the left of the wall's right half
        edge, _, _ = convert.retouch(Image.fromarray(island).resize((128, 128), Image.NEAREST), points, texture, faces, size=64, smooth=[sides[1]])
        self.assertEqual(int(np.asarray(edge)[:, 64:].min()), 200); self.assertEqual(int(np.asarray(edge)[:, :64].max()), 0)

    def test_a_tinted_marking_is_taken_off_a_surface_and_its_grain_is_left(self):
        """The Ares fence section's concrete base came back with a smeared red marking on it; smoothing the whole face
        took the concrete's weathering off with it and left a plain panel beside weathered ones (seen in the client,
        2026-11-12)."""
        from PIL import Image
        vertices, normals, uvs, faces = convert.read_glb(glb(self.root / 'wall.glb', **WALL))
        points, _, texture, _, _ = convert.fit(vertices, normals, uvs, 2.0)  # 1 wide, 2 tall: 64 texels to the metre across, 32 up
        grain = np.random.default_rng(1).integers(150, 200, (64, 64), dtype=np.uint8); concrete = np.repeat(grain[..., None], 3, 2)
        smeared = concrete.copy(); smeared[44:54, 20:44] = (200, 40, 40); lower = [[-0.6, -0.1, -0.1], [0.6, 0.1, 1.0]]
        cleaned, flat, plain = convert.retouch(Image.fromarray(smeared), points, texture, faces, smooth=[{'box': lower, 'radius': 0.2, 'tint': 30}])
        pixels = np.asarray(cleaned).astype(int); about = np.ones((64, 64), bool); about[41:57, 17:47] = False  # the marking and the three texels round it
        np.testing.assert_array_equal(pixels[about], concrete[about])  # the surface keeps every texel of its grain, in the box and out of it
        patch = pixels[44:54, 20:44]; self.assertLess(int(np.abs(patch - patch.mean(-1, keepdims=True)).max()), 2)  # no tint is left where it was
        self.assertLess(abs(float(patch.mean()) - 175), 12)  # and what is there is the concrete about it
        self.assertTrue(np.asarray(flat)[44:54, 20:44].all()); self.assertFalse(np.asarray(flat)[about].any())
        (surface, reach, marked), = plain; self.assertTrue(marked[44:54, 20:44].all()); self.assertFalse(marked[about].any()); self.assertFalse((surface & marked).any())
        lined = grain / 255; lined[48] = 0.0; level = convert._levelled(lined, plain)  # the marking's line in the roughness goes with it, and no other
        self.assertGreater(float(level[48, 20:44].min()), 0.5); np.testing.assert_array_equal(level[about], lined[about])
        with self.assertRaisesRegex(ValueError, 'no tint'):  # a box with no marking in it is a mistake in the set
            convert.retouch(Image.fromarray(concrete), points, texture, faces, smooth=[{'box': lower, 'radius': 0.2, 'tint': 30}])
        with self.assertRaisesRegex(ValueError, 'further from any'):  # and a marking is filled from within its radius, or not at all
            convert.retouch(Image.fromarray(smeared), points, texture, faces, smooth=[{'box': lower, 'radius': 0.02, 'tint': 30}])
        # A box that is mostly marking has the marking's tint for its usual one: the concrete would be taken off and the
        # red spread over it.
        flooded = concrete.copy(); flooded[36:60, 8:56] = (200, 40, 40)
        with self.assertRaisesRegex(ValueError, 'most of the box is the marking'):
            convert.retouch(Image.fromarray(flooded), points, texture, faces, smooth=[{'box': lower, 'radius': 0.2, 'tint': 30}])
        # A marking on an island of its own, further from the surface than the blur works over, was cut out of the
        # check with the rest of the picture and passed for done with nothing changed (review of PR #124).
        picture = np.full((64, 64), 0.5, np.float32); surface = np.zeros((64, 64), bool); surface[2:10, 2:10] = True
        island = np.zeros((64, 64), bool); island[50:54, 50:54] = True; picture[island] = 1.0
        with self.assertRaisesRegex(ValueError, 'further from any'):
            convert._spread(picture, [(surface, 2.0, None, island)])
        beside = np.zeros((64, 64), bool); beside[10:12, 4:8] = True; picture[beside] = 1.0
        spread, done = convert._spread(picture, [(surface, 2.0, None, beside)])
        self.assertLess(float(np.abs(spread[beside] - 0.5).max()), 1e-5); np.testing.assert_array_equal(done, beside); self.assertEqual(float(spread[island].min()), 1.0)

    def test_a_hole_is_closed_between_the_models_own_vertices(self):
        """The Ares fence section came back with a wedge of its concrete base open to the ground behind it (seen in
        the client, 2026-11-12)."""
        from unittest import mock
        from PIL import Image
        vertices = np.array([[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1], [0, 0, 1]], float)  # a square wall with half of it missing
        normals = np.array([[0, -1, 0]] * 5, float); faces = np.array([[0, 1, 2]])
        uvs = np.array([[0, 0], [1, 0], [1, 1], [0, 1], [5, 5]], float)  # the last stands where the fourth does, on another island of the picture
        stated = [{'part': 'upper half', 'corners': [[0.0, 0.0, 0.005], [0.0, 0.0, 1.0], [1.0, 0.004, 1.0]]}]
        whole = convert.closed(vertices, normals, uvs, faces, stated)
        np.testing.assert_array_equal(whole, [[0, 1, 2], [0, 2, 3]])  # the model's own vertices, the picture round the hole, and the wall's facing
        np.testing.assert_array_equal(np.cross(vertices[2] - vertices[0], vertices[3] - vertices[0]) > 0, [False, False, False])
        with self.assertRaisesRegex(ValueError, 'none lies within'):  # a corner in the air is a mistake in the set
            convert.closed(vertices, normals, uvs, faces, [{'corners': [[0, 0, 0], [0, 0, 1], [1, 0.5, 1]]}])
        with self.assertRaisesRegex(ValueError, 'already has a face'):
            convert.closed(vertices, normals, uvs, faces, [{'corners': [[0, 0, 0], [1, 0, 0], [1, 0, 1]]}])
        with self.assertRaisesRegex(ValueError, 'apart from one another'):
            convert.closed(vertices, normals, uvs, faces, [{'corners': [[0, 0, 0], [0, 0, 1], [0, 0, 1]]}])
        with self.assertRaisesRegex(ValueError, 'already has a face'):  # stated twice, the second would lie over the first
            convert.closed(vertices, normals, uvs, faces, stated * 2)
        # At a seam of the picture each place has two vertices, and the face the model has there may use the others: a
        # second face over it would flicker against it.
        seam = np.vstack([vertices, vertices[:3]]); island = np.vstack([uvs, [[9.0, 9.0], [9.1, 9.0], [9.1, 9.1]]])
        with self.assertRaisesRegex(ValueError, 'already has a face'):
            convert.closed(seam, np.vstack([normals, normals[:3]]), island, faces, [{'corners': [[0, 0, 0], [1, 0, 0], [1, 0, 1]]}])
        # A model is closed as it is shaped, on the finished model: a face it has already is refused there too.
        model = glb(self.root / 'wall.glb', **WALL); Image.new('RGB', (64, 64), (128, 128, 128)).save(self.root / 'grey.png')
        shaped = convert.shape(model, {'base_color': self.root / 'grey.png'}, height=2.0)
        with mock.patch.object(convert, 'closed', wraps=convert.closed) as closing, self.assertRaisesRegex(ValueError, 'already has a face'):
            convert.shape(model, {'base_color': self.root / 'grey.png'}, height=2.0, close=[{'corners': shaped['vertices'][shaped['faces'][0]].tolist()}])
        closing.assert_called_once()

    def test_a_large_face_over_fine_detail_is_told_and_a_plain_wall_is_not(self):
        """The Pulse Tech shop's front window came back with two stray faces across its pane, drawn as a smear, and
        the window modelled behind them (user, 2026-11-15)."""
        def sheet(depth, facing=1, cells=10):  # a window's detail: a metre square of small faces at this depth, looking along -y (or +y)
            corners = np.array([[x, depth, z] for z in np.linspace(0, 1, cells + 1) for x in np.linspace(0, 1, cells + 1)], float)
            quads = [(row * (cells + 1) + column, row * (cells + 1) + column + 1, (row + 1) * (cells + 1) + column + 1, (row + 1) * (cells + 1) + column)
                     for row in range(cells) for column in range(cells)]
            wound = [face[::facing] for a, b, c, d in quads for face in ((a, b, c), (a, c, d))]
            return corners, np.array(wound)
        detail, small = sheet(0.0); stray = np.array([[0.0, -0.05, 0.0], [1.0, -0.05, 0.0], [1.0, -0.05, 1.0]])  # half a square metre, 5 cm in front
        vertices = np.concatenate([detail, stray]); faces = np.concatenate([small, [[len(detail), len(detail) + 1, len(detail) + 2]]])
        found = convert.veils(vertices, faces)
        self.assertEqual([(one['m2'], one['at']) for one in found], [(0.5, [0.67, -0.05, 0.33])])
        self.assertGreater(found[0]['covers'], 0.8)
        self.assertEqual(convert.veils(detail, small), [])  # the detail alone
        # Relief standing proud of a wall is no veil, and stays none when every face is given a back (`inside`).
        wall = np.array([[0.0, 0.05, 0.0], [1.0, 0.05, 0.0], [1.0, 0.05, 1.0]]); proud = np.concatenate([detail, wall]); relief = np.concatenate([small, [[len(detail), len(detail) + 1, len(detail) + 2]]])
        self.assertEqual(convert.veils(proud, relief), [])
        both = convert.backed(proud, np.zeros_like(proud), np.zeros((len(proud), 2)), relief)
        self.assertEqual(convert.veils(both[0], both[3]), [])
        twice = convert.backed(vertices, np.zeros_like(vertices), np.zeros((len(vertices), 2)), faces)  # and a veil is told once, not once more for its back
        self.assertEqual(convert.veils(twice[0], twice[3]), found)
        self.assertEqual(convert.veils(stray, np.array([[0, 1, 2]])), [])  # a plain wall, nothing behind it
        back, inward = sheet(0.0, facing=-1)  # the far side of a thin wall looks the other way: no window behind the face
        self.assertEqual(convert.veils(np.concatenate([back, stray]), np.concatenate([inward, [[len(back), len(back) + 1, len(back) + 2]]])), [])
        far, deep = sheet(1.0)  # detail a metre behind is another wall of the building
        self.assertEqual(convert.veils(np.concatenate([far, stray]), np.concatenate([deep, [[len(far), len(far) + 1, len(far) + 2]]])), [])

    def test_what_stands_in_a_cleared_box_is_taken_away_and_the_floor_stays(self):
        """The Saeder-Krupp yard's bay had a railed-off square under a metre from the vehicle beside it, too narrow a
        way into the back of the bay (user, 2026-11-12)."""
        from PIL import Image
        floor = [[0, 0, 0], [2, 0, 0], [2, 2, 0], [0, 2, 0]]; post = [[1, 1, 0], [1.1, 1, 0], [1.1, 1, 1], [1, 1, 1]]
        vertices = np.array(floor + post, float); normals = np.array([[0, 0, 1]] * 4 + [[0, -1, 0]] * 4, float)
        uvs = np.array([[0, 0], [1, 0], [1, 1], [0, 1]] * 2, float) / [1, 2]; faces = np.array([[0, 1, 2], [0, 2, 3], [4, 5, 6], [4, 6, 7]])
        stated = [{'part': 'post', 'box': [[0.5, 0.5, 0.05], [1.5, 1.5, 2.0]]}]
        kept_vertices, kept_normals, kept_uvs, kept_faces = convert.cleared(vertices, normals, uvs, faces, stated)
        np.testing.assert_array_equal(kept_faces, [[0, 1, 2], [0, 2, 3]])  # the floor, under the box, stays; the post, with its foot on it, goes
        np.testing.assert_array_equal(kept_vertices, floor); np.testing.assert_array_equal(kept_normals, normals[:4]); np.testing.assert_array_equal(kept_uvs, uvs[:4])
        with self.assertRaisesRegex(ValueError, 'takes no face'):  # a box in the air, or one stated twice, is a mistake in the set
            convert.cleared(vertices, normals, uvs, faces, [{'box': [[5, 5, 0], [6, 6, 1]]}])
        with self.assertRaisesRegex(ValueError, 'takes no face'):
            convert.cleared(vertices, normals, uvs, faces, stated * 2)
        # A model is cleared as it is shaped, on the finished model.
        model = glb(self.root / 'wall.glb', **WALL); Image.new('RGB', (64, 64), (128, 128, 128)).save(self.root / 'grey.png')
        whole = convert.shape(model, {'base_color': self.root / 'grey.png'}, height=2.0)
        middle = whole['vertices'][whole['faces'][0]].mean(0)
        less = convert.shape(model, {'base_color': self.root / 'grey.png'}, height=2.0, clear=[{'box': [(middle - 1e-4).tolist(), (middle + 1e-4).tolist()]}])
        self.assertEqual(len(less['faces']), len(whole['faces']) - 1)

    def test_the_glow_is_of_the_picture_as_it_ships_and_a_fence_ends_at_the_model(self):
        """Found in review, 2026-11-12: the glow map was made from the picture as generated, so what `paint` covered by
        day still shone by night; and a fence was checked for its heights only."""
        from PIL import Image
        from unittest import mock
        from . import glow
        model = glb(self.root / 'wall.glb', **WALL); Image.new('RGB', (512, 512), (250, 240, 230)).save(self.root / 'colour.png')
        maps = {'base_color': self.root / 'colour.png'}; whole = [{'box': [[-0.6, -0.1, -0.1], [0.6, 0.1, 2.1]]}]
        cover = [{'box': [[-0.6, -0.1, -0.1], [0.6, 0.1, 1.0]], 'colour': [0, 0, 0]}]  # an invented logo on the lower half, painted out
        with mock.patch.object(glow, 'position_map', wraps=glow.position_map) as placed:
            made = convert.shape(model, maps, height=2.0, lit=whole, paint=cover)
        shine = np.asarray(made['illumination']); self.assertEqual(shine.shape[:2], (512, 512))
        self.assertGreater(int(shine[:200].min()), 200); self.assertEqual(int(shine[300:].max()), 0)  # dark by night too
        self.assertEqual(placed.call_count, 1)  # the glow's map of places serves the retouching: both are 512 texels across
        # A lit part may go without a halo: it shines as before, and only the others have cards.
        low, high = [{'box': [[-0.6, -0.1, foot], [0.6, 0.1, head]]} for foot, head in ((-0.1, 0.8), (1.2, 2.1))]; spread = {'reach': 0.1, 'strength': 0.4}
        both = convert.shape(model, maps, height=2.0, lit=[low, high], halo=spread); one = convert.shape(model, maps, height=2.0, lit=[{**low, 'halo': False}, high], halo=spread)
        np.testing.assert_array_equal(np.asarray(both['illumination']), np.asarray(one['illumination']))
        feet = lambda made: sorted({round(min(place[2] for place, _ in card), 1) for card in made['card'].cards}); self.assertEqual(len(feet(both)), 2); self.assertEqual(feet(one), feet(both)[1:])
        self.assertIsNone(convert.shape(model, maps, height=2.0, lit=[{**low, 'halo': False}], halo=spread)['card'])
        sheet = {'from': [-0.5, 0.0], 'to': [0.5, 0.0], 'z': [0.5, 1.5], 'pitch': 0.09, 'wire': 0.016}
        self.assertGreater(len(convert.shape(model, maps, height=2.0, fence=[sheet])['wire']['faces']), 0)
        # A frame's steel is toned from the picture as it ships: a model toned down has its fence toned down with it.
        post = [{'tube': [[-0.5, 0.0, 0.0], [-0.5, 0.0, 1.6]], 'radius': 0.03, 'picture': [0.0, 0.0, 1.0]}]
        steel = lambda made: float(np.asarray(made['wire']['image'])[200:, 180:300, :3].mean())
        as_made, toned = (convert.shape(model, maps, height=2.0, fence=[sheet], frame=post, sight=False, **more) for more in ({}, {'tone': 0.5}))
        self.assertAlmostEqual(steel(toned) / steel(as_made), 0.5, delta=0.05)
        with self.assertRaisesRegex(ValueError, 'hangs between posts.*east side'):  # measured before a turn: it would hang beside the wall
            convert.shape(model, maps, height=2.0, fence=[{**sheet, 'part': 'east side', 'from': [1.5, -0.5], 'to': [1.5, 0.5]}])
        # A frame's own upright posts hold a fence up where the model has nothing: a rail along it holds up neither end.
        aside = {**sheet, 'part': 'east side', 'from': [1.5, -0.5], 'to': [1.5, 0.5]}; points, _, _, _, _ = convert.fit(*convert.read_glb(model)[:3], 2.0); corners = convert.read_glb(model)[3]
        post = lambda y: {'tube': [[1.5, y, 0.4], [1.5, y, 1.6]], 'radius': 0.04, 'picture': [0.0, 0.0, 1.0]}
        convert._hung(points, corners, [aside], [post(-0.5), post(0.5)])
        with self.assertRaisesRegex(ValueError, 'hangs between posts.*east side'):
            convert._hung(points, corners, [aside], [post(-0.5), {'tube': [[1.5, -0.5, 1.5], [1.5, 0.5, 1.5]], 'radius': 0.02, 'picture': [0.0, 0.0, 1.0]}])
        with mock.patch.object(glow, 'position_map', wraps=glow.position_map) as placed:  # and it is said before the long work on the pictures
            with self.assertRaisesRegex(ValueError, 'hangs between posts'):
                convert.shape(model, maps, height=2.0, lit=whole, paint=cover, fence=[{**sheet, 'from': [1.5, -0.5], 'to': [1.5, 0.5]}])
        self.assertEqual(placed.call_count, 0)

    def test_a_fence_is_hung_as_sheets_that_show_a_wire_picture_of_their_own(self):
        """The same fence's frames came back empty. A sheet is real faces, seen through between its wires. The wires are
        not drawn on the model's own colour picture: an alpha channel there doubled the depot's, to 22 MB (2026-11-12)."""
        fences = [{'from': [0.0, 0.0], 'to': [2.0, 0.0], 'z': [1.0, 2.0], 'pitch': 0.09, 'wire': 0.016}]
        wire = convert.sheets(fences); vertices, normals, uvs, faces, image = (wire[key] for key in ('vertices', 'normals', 'uvs', 'faces', 'image'))
        links = round(wire['period'] / (0.09 * np.sqrt(2))); self.assertGreaterEqual(links, 1); self.assertAlmostEqual(wire['period'], links * 0.09 * np.sqrt(2))
        self.assertGreaterEqual(0.016 / wire['period'] * image.width, convert.WIRE_TEXELS)  # a wire keeps its pixels
        across, up = int(np.ceil(2.0 / wire['period'])), int(np.ceil(1.0 / wire['period']))
        self.assertEqual((len(faces), len(vertices)), (across * up * 4, across * up * 8))  # two faces a square, each way
        np.testing.assert_allclose(vertices.min(0), [0.0, 0.0, 1.0]); np.testing.assert_allclose(vertices.max(0), [2.0, 0.0, 2.0])
        self.assertTrue(((uvs >= 0) & (uvs <= 1 + 1e-9)).all()); np.testing.assert_allclose(uvs[:4], [[0, 0], [1, 0], [1, 1], [0, 1]])  # a whole square shows the whole picture
        out = np.cross(vertices[faces[:, 1]] - vertices[faces[:, 0]], vertices[faces[:, 2]] - vertices[faces[:, 0]])[:, 1]
        self.assertEqual((int((out > 0).sum()), int((out < 0).sum())), (len(faces) // 2, len(faces) // 2))  # seen from both sides
        np.testing.assert_allclose(np.abs(normals[:, 1]), 1.0)
        pixels = np.asarray(image); self.assertEqual((image.mode, image.size), ('RGBA', (convert.WIRE_PICTURE, convert.WIRE_PICTURE)))
        self.assertTrue((pixels[..., :3] == convert.WIRE).all()); gaps = float((pixels[..., 3] == 0).mean()); self.assertGreater(gaps, 0.4); self.assertLess(gaps, 0.8)
        text = convert.model_text('ek_test', np.zeros((3, 3)), np.tile([0, 0, 1.0], (3, 1)), np.zeros((3, 2)), np.array([[0, 1, 2]]), wire=wire)
        self.assertIn('node trimesh ek_test_w0', text); self.assertIn('  bitmap ek_test_w\n', text); self.assertEqual(text.count('  bitmap ek_test\n'), 1)
        with self.assertRaisesRegex(ValueError, 'share one wire mesh'):
            convert.sheets(fences + [{**fences[0], 'wire': 0.02}])
        with self.assertRaisesRegex(ValueError, 'cannot be drawn'):
            convert.sheets([{**fences[0], 'wire': 0.001}])

    def test_zero_normals_are_rebuilt_from_the_faces(self):
        vertices = np.array(WALL['vertices'], float) @ convert.TO_GAME.T; normals = np.array([[0, 1, 0], [0, 0, 0], [0, 1, 0], [0, 0, 0]], float)
        fixed, count = convert.repair_normals(vertices, normals, np.array(WALL['faces']))
        self.assertEqual(count, 2); np.testing.assert_allclose(np.linalg.norm(fixed, axis=1), 1.0)
        np.testing.assert_allclose(fixed[1], [0, 1, 0], atol=1e-9)

    def test_a_normal_that_points_against_its_faces_is_turned_round(self):
        """The rail yard's boxcar (2026-11-13): a sixth of it carried normals against its winding and shaded dark."""
        vertices = np.array(WALL['vertices'], float) @ convert.TO_GAME.T; faces = np.array(WALL['faces'])
        right = convert.repair_normals(vertices, np.zeros((len(vertices), 3)), faces)[0]
        wrong = right.copy(); wrong[[0, 2]] *= -1
        fixed, turned = convert.turn_normals(vertices, wrong, faces)
        self.assertEqual(turned, 2); np.testing.assert_allclose(fixed, right, atol=1e-9)
        self.assertEqual(convert.turn_normals(vertices, right, faces)[1], 0)  # a model drawn right is left alone

    def test_a_model_named_like_a_file_of_another_is_refused(self):
        """The rail yard (2026-11-13): a copy of the office named ek_rf_admin_s would have written over its shine map."""
        group = {'ground': 'pavement', 'group': 'G', 'label': 'G', 'sets': {'dgt04': 'Concrete'}}
        for clash in ('ek_x_s', 'ek_x_n', 'ek_x_h', 'ek_x_t00', 'ek_xp1'):
            models = {'ek_x': {'source': 'meshy/x', 'height': 3.0, 'measuredAt': 3.0, 'tiles': {**group, 'parts': [{'model': 'ek_y', 'at': [5, 0, 0]}]}},
                      'ek_y': {'source': 'meshy/y', 'height': 1.0}, clash: {'source': 'meshy/x', 'height': 3.0}}
            path = self.root / 'set.json'; path.write_text(json.dumps({'models': models}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'named like a file of ek_x'):
                convert.load_models(path)
        models['ek_xs'] = models.pop(clash); path.write_text(json.dumps({'models': models}), encoding='utf-8')
        self.assertIn('ek_xs', convert.load_models(path))
        models['ek_x_tower'] = models.pop('ek_xs'); path.write_text(json.dumps({'models': models}), encoding='utf-8')
        self.assertIn('ek_x_tower', convert.load_models(path))  # only ek_x_t<row><column> is a tile's name (review, 2026-11-14)

    def test_a_reskin_is_another_models_entry_with_a_livery_of_its_own(self):
        """The Ares Depot (user, 2026-12-10): the block three sheets draw for other companies is made once and reskinned."""
        from unittest import mock
        from PIL import Image
        liveries = self.root / 'liveries'; liveries.mkdir(); Image.new('RGB', (8, 4)).save(liveries / 'mark.png')
        group = {'ground': 'pavement', 'group': 'Depot', 'label': 'Depot 3x3', 'sets': {'dgt04': 'Concrete'}, 'door': {'at': [0, 1, 0], 'facing': 90.0, 'type': 58, 'leaf': 2.1}}
        box = [[-1, -1, 0], [1, 1, 2]]
        made = {'source': 'meshy/x', 'height': 3.0, 'measuredAt': 3.0, 'colour': 2048, 'paint': [{'box': box, 'colour': [1, 2, 3]}],
                'copy': [{'box': box, 'from': [[1, -1, 0], [3, 1, 2]]}],
                'lit': [{'part': 'sign', 'box': box}], 'tiles': group}
        livery = {'reskin': 'ek_x', 'recolour': [{'from': [200, 40, 30], 'to': [220, 180, 20]}], 'paint': [{'box': box, 'colour': [9, 9, 9]}],
                  'decal': [{'box': box, 'facing': [0, 1, 0], 'image': 'mark.png'}], 'copy': [{'box': box, 'from': [[-3, -1, 0], [-1, 1, 2]], 'mirror': True}],
                  'tiles': {'group': 'Other', 'label': 'Other 3x3'}}
        path = self.root / 'set.json'; write = lambda models: path.write_text(json.dumps({'models': models}), encoding='utf-8')
        with mock.patch.object(convert, 'LIVERIES', liveries):
            write({'ek_x': made, 'ek_z': livery}); models = convert.load_models(path); other = models['ek_z']
            # The same source, height, boxes and door: the same mesh. Its paint comes after the model's own, and its group is its own.
            self.assertEqual({key: other[key] for key in ('source', 'height', 'measuredAt', 'colour', 'lit')}, {key: made[key] for key in ('source', 'height', 'measuredAt', 'colour', 'lit')})
            self.assertEqual(other['paint'], [*made['paint'], *livery['paint']]); self.assertEqual(other['decal'], livery['decal'])
            self.assertEqual(other['copy'], [*made['copy'], *livery['copy']])  # a mark copied over on the reskin alone (the Ares triangle on a barrier, 2026-12-12)
            self.assertEqual(other['tiles'], {**group, 'group': 'Other', 'label': 'Other 3x3'}); self.assertEqual(other['reskin'], 'ek_x')
            self.assertNotIn('recolour', models['ek_x']); self.assertNotEqual(convert.stated(other), convert.stated(models['ek_x']))
            for wrong, told in (({**livery, 'height': 4.0}, 'states its livery'), ({**livery, 'source': 'x', 'height': 4.0}, 'states its livery'), ({**livery, 'board': [{'box': box, 'facing': [0, 1, 0]}]}, 'a wall that a decal fills'), ({**livery, 'reskin': 'ek_none'}, 'names another model'), ({**livery, 'reskin': 'ek_z'}, 'names another model'),
                                ({'reskin': 'ek_x', 'tiles': livery['tiles']}, 'livery of its own'), ({key: value for key, value in livery.items() if key != 'tiles'}, 'states its own group and label'),
                                ({**livery, 'tiles': {**livery['tiles'], 'fade': 2.0}}, 'states its own group and label'), ({**livery, 'decal': [{**livery['decal'][0], 'image': 'none.png'}]}, 'no livery picture')):
                write({'ek_x': made, 'ek_z': wrong})
                with self.assertRaisesRegex(ValueError, told):
                    convert.load_models(path)
            write({'ek_x': made, 'ek_y': livery, 'ek_z': {**livery, 'reskin': 'ek_y', 'tiles': {'group': 'Third', 'label': 'Third 3x3'}}})
            with self.assertRaisesRegex(ValueError, 'names another model'):  # a reskin of a reskin: name the made model
                convert.load_models(path)
            with self.assertRaisesRegex(ValueError, 'A recoloured paint'):  # a grey has no hue to be found by
                write({'ek_x': made, 'ek_z': {**livery, 'recolour': [{'from': [90, 90, 90], 'to': [1, 2, 3]}]}}); convert.load_models(path)

    def test_a_model_laid_underfoot_is_a_part_and_never_a_group(self):
        """The rail freight depot (2026-11-13): its tracks are parts laid underfoot, walked across and run off its edges."""
        group = {'ground': 'pavement', 'group': 'G', 'label': 'G', 'sets': {'dgt04': 'Concrete'}}
        models = {'ek_x': {'source': 'meshy/x', 'height': 3.0, 'measuredAt': 3.0, 'tiles': {**group, 'parts': [{'model': 'ek_y', 'at': [5, 0, 0]}]}},
                  'ek_y': {'source': 'track/y', 'height': 0.3, 'underfoot': True}}
        path = self.root / 'set.json'; path.write_text(json.dumps({'models': models}), encoding='utf-8')
        self.assertIs(convert.load_models(path)['ek_y']['underfoot'], True)
        path.write_text(json.dumps({'models': {**models, 'ek_y': {**models['ek_y'], 'underfoot': False}}}), encoding='utf-8')
        self.assertIs(convert.load_models(path)['ek_y']['underfoot'], False)  # stated the other way: a low slab that is meant to block (2026-12-05)
        for change in ({'ek_y': {**models['ek_y'], 'underfoot': 'yes'}}, {'ek_x': {**models['ek_x'], 'underfoot': True}}, {'ek_x': {**models['ek_x'], 'underfoot': False}}):
            path.write_text(json.dumps({'models': {**models, **change}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'underfoot is true'):
                convert.load_models(path)

    def test_a_lit_prop_says_whether_it_casts_light(self):
        """The Chop Shop clinic's surgical lamp (2026-11-14) was converted with glowing lenses and no light: a lit
        prop's placeable names a light for what should be bright, or null for what only glows."""
        lamp = {'source': 'meshy/x', 'height': 2.0, 'measuredAt': 2.0, 'lit': [{'box': [[0, 0, 1], [1, 1, 2]]}]}; placed = {'label': 'Lamp', 'sound': 28}
        path = self.root / 'set.json'; given = lambda model: path.write_text(json.dumps({'models': {'ek_x': model}}), encoding='utf-8')
        given({**lamp, 'placeable': placed})
        with self.assertRaisesRegex(ValueError, 'says whether it lights what stands round it'):
            convert.load_models(path)
        for light in (None, {'colour': 3, 'at': [0.0, 0.5, 1.4]}):
            given({**lamp, 'placeable': {**placed, 'light': light}}); self.assertEqual(convert.load_models(path)['ek_x']['placeable']['light'], light)
        given({'source': 'meshy/x', 'height': 2.0, 'placeable': placed}); convert.load_models(path)  # a prop with nothing lit has nothing to say
        given({**lamp, 'tiles': {'ground': 'pavement', 'group': 'G', 'label': 'G', 'sets': {'dgt04': 'Concrete'}}}); convert.load_models(path)  # nor a building, lit by its tile

    def test_a_model_left_as_built_says_so_where_its_boxes_were_measured(self):
        """A bar's quarter round (2026-12-07): squared, it is turned 45 degrees and its boxes hold another part of it."""
        built = {'source': 'bar/x', 'height': 1.1, 'square': False}; lit = {'lit': [{'box': [[0, 0, 1], [1, 1, 1.1]]}]}
        path = self.root / 'set.json'; given = lambda model: path.write_text(json.dumps({'models': {'ek_x': model}}), encoding='utf-8')
        given(built); self.assertIs(convert.load_models(path)['ek_x']['square'], False)
        given({**built, 'square': True})
        with self.assertRaisesRegex(ValueError, 'square is false'):
            convert.load_models(path)
        given({**built, **lit, 'measuredAt': {'height': 1.1, 'square': False}}); convert.load_models(path)
        for stated in (1.1, {'height': 1.1}, {'height': 1.1, 'square': True}):  # measured on the model squared, or not said
            given({**built, **lit, 'measuredAt': stated})
            with self.assertRaisesRegex(ValueError, 'measured with the model at'):
                convert.load_models(path)
        given({'source': 'bar/x', 'height': 1.1, **lit, 'measuredAt': {'height': 1.1, 'square': False}})  # and a squared model's were not measured so
        with self.assertRaisesRegex(ValueError, 'measured with the model at'):
            convert.load_models(path)
        self.assertIn('square', convert.PLACING); self.assertIn('square', convert.RETOUCHING)

    def test_a_model_shows_the_pictures_of_another_of_its_set(self):
        """The built bar (2026-12-08): 32 pieces shipped 8 pictures 32 times, 38 MB of copies."""
        from PIL import Image
        one = {'source': 'bar/a', 'height': 1.1}; path = self.root / 'set.json'
        given = lambda models: path.write_text(json.dumps({'models': models}), encoding='utf-8')
        given({'ek_a': one, 'ek_b': {**one, 'skin': 'ek_a'}}); self.assertEqual(convert.load_models(path)['ek_b']['skin'], 'ek_a')
        for models in ({'ek_a': one, 'ek_b': {**one, 'skin': 'ek_c'}}, {'ek_b': {**one, 'skin': 'ek_b'}}, {'ek_a': one, 'ek_b': {**one, 'skin': 'ek_a'}, 'ek_c': {**one, 'skin': 'ek_b'}}):
            given(models)  # no model of the set, itself, and one that shows another's
            with self.assertRaisesRegex(ValueError, 'skin names another model of the set'):
                convert.load_models(path)
        given({'ek_a': {**one, 'colour': 2048}, 'ek_b': {**one, 'skin': 'ek_a'}})
        with self.assertRaisesRegex(ValueError, 'state the same colour'):
            convert.load_models(path)
        for models in ({'ek_a': {**one, 'tone': [0.9, 0.9, 0.9]}, 'ek_b': {**one, 'skin': 'ek_a'}}, {'ek_a': one, 'ek_b': {**one, 'skin': 'ek_a', 'tone': [0.9, 0.9, 0.9]}}):
            given(models)
            with self.assertRaisesRegex(ValueError, 'neither has its pictures retouched'):
                convert.load_models(path)
        self.assertNotEqual(convert.stated(one), convert.stated({**one, 'skin': 'ek_a'}))  # a model converted before it was given one is converted again
        self.assertNotIn('skin', convert.RETOUCHING)  # nothing of its shape
        maps = {}
        for folder, shade in (('a', 10), ('b', 10), ('c', 11)):
            (self.root / folder).mkdir(); maps[folder] = {key: self.root / folder / f'{key}.png' for key in ('base_color', 'normal')}
            for file in maps[folder].values():
                Image.new('RGB', (4, 4), (shade, 0, 0)).save(file)
        self.assertTrue(convert.same_pictures(maps['a'], maps['b'])); self.assertFalse(convert.same_pictures(maps['a'], maps['c']))
        made = {'illumination': Image.new('RGB', (8, 8)), 'card': None}; out = self.root / 'out'
        from unittest import mock
        with mock.patch.object(convert, 'textures', side_effect=AssertionError('its own maps are not written')), \
                mock.patch.object(convert, '_compress', side_effect=lambda image, file, kind, size, *more, **said: (file.write_bytes(b'%d' % size), file)[1]):
            files = convert.skin('ek_b', {}, out, None, made, shared='ek_a')
            self.assertEqual(sorted(file.name for file in files), ['ek_b.dds', 'ek_b_i.dds', 'ek_b_o.dds'])
            self.assertEqual((out / 'ek_b.dds').read_bytes(), b'16')  # a stand-in of its own name, as a lights-out material has
            for name, glow in (('ek_b', 'ek_b_i'), ('ek_b_o', 'null')):
                words = dict(line.split() for line in (out / f'{name}.mtr').read_text(encoding='cp1252').splitlines()[2:])
                self.assertEqual(words, {'texture0': 'ek_a', 'texture1': 'ek_a_n', 'texture2': 'ek_a_s', 'texture3': 'ek_a_r', 'texture4': 'null', 'texture5': glow})
            self.assertEqual(convert.lights('ek_b', out), {'lit': 'ek_b', 'out': 'ek_b_o', 'glow': 'ek_b_i'})  # what a script swaps is its own, as before
            with self.assertRaisesRegex(ValueError, 'none retouched'):
                convert.skin('ek_b', {}, out, None, {**made, 'colour': Image.new('RGB', (8, 8))}, shared='ek_a')

    def test_a_wall_is_cut_at_the_height_its_top_is_hidden_above(self):
        """Two triangles of a wall hid by their middles and left wedges standing (the T-Bird hangar, client, 2027-01-01)."""
        corners = np.array([[0, 0, 0], [10, 0, 0], [10, 0, 9], [0, 0, 9], [10, 4, 0], [10, 4, 9]], float); uvs = np.column_stack([corners[:, 0] / 10, corners[:, 2] / 9]); faces = np.array([[0, 1, 2], [0, 2, 3], [1, 4, 5], [1, 5, 2]])
        wall = {'vertices': corners, 'normals': np.tile([0.0, -1.0, 0.0], (6, 1)), 'uvs': uvs, 'faces': faces, 'card': None}; made = convert.level_cut(wall, 3.0); cut = made['vertices'][made['faces']]
        self.assertTrue(((cut[:, :, 2].max(1) <= 3.0) | (cut[:, :, 2].min(1) >= 3.0)).all()); self.assertIn('card', made)
        area = lambda faces: np.linalg.norm(np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0]), axis=1).sum() / 2
        self.assertAlmostEqual(area(cut), 126.0); self.assertAlmostEqual(area(cut[cut[:, :, 2].max(1) <= 3.0]), 42.0)
        np.testing.assert_allclose(made['uvs'][:, 1], made['vertices'][:, 2] / 9, atol=1e-5)
        edges = {}
        for face in cut.round(4).tolist():  # every edge but the sheet's own rim lies between two faces
            for one, other in zip(face, face[1:] + face[:1]):
                key = tuple(sorted((tuple(one), tuple(other)))); edges[key] = edges.get(key, 0) + 1
        self.assertTrue(all(count == 2 for (one, other), count in edges.items() if not (one[2] == other[2] in (0.0, 9.0) or (one[0], one[1]) == (other[0], other[1]) != (10.0, 0.0))))
        self.assertEqual(len(convert.level_cut(wall, 9.0)['faces']), 4)  # nothing crosses it
        tiled = convert.level_cut(wall, 3.0, [(0, 4.0)]); cut = tiled['vertices'][tiled['faces']]; high = cut[:, :, 2].min(1) >= 3.0  # and the top along a line between tiles
        self.assertTrue(((cut[high][:, :, 0].max(1) <= 4.0) | (cut[high][:, :, 0].min(1) >= 4.0)).all()); self.assertTrue(((cut[~high][:, :, 0].min(1) < 4.0) & (cut[~high][:, :, 0].max(1) > 4.0)).any())
        self.assertAlmostEqual(area(cut), 126.0); self.assertAlmostEqual(area(cut[high]), 84.0); self.assertAlmostEqual(area(cut[high & (cut[:, :, 0].max(1) <= 4.0)]), 24.0)

    def test_a_large_picture_ships_as_several_files(self):
        """Group 3's buildings (user, 2027-01-01: "we can use more than one texture file if needed"): a picture cut into pages, every face on one, the surface still closed."""
        from unittest import mock
        from PIL import Image
        vertices, normals, faces = [], [], []
        for axis in range(3):  # a closed box of 4 by 3 by 4 metres, each side with corners and a picture place of its own
            for end in (0, 1):
                one, two = [other for other in range(3) if other != axis]; start = len(vertices)
                for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    corner = np.zeros(3); corner[[axis, one, two]] = end, a, b; vertices.append(corner * [4, 3, 4]); normals.append(np.eye(3)[axis] * (2 * end - 1))
                faces += [[start, start + 1, start + 2], [start, start + 2, start + 3]]
        vertices, normals, faces = np.array(vertices), np.array(normals), np.array(faces); every = len(faces); area = lambda points, polygons: np.linalg.norm(np.cross(points[polygons[:, 1]] - points[polygons[:, 0]], points[polygons[:, 2]] - points[polygons[:, 0]]), axis=1).sum() / 2
        places = np.array([[0.02, 0.03], [0.97, 0.05], [0.95, 0.96], [0.04, 0.94]]); order = np.arange(len(vertices)) % 4; uvs = places[order]
        def rims(points, polygons):
            import collections
            return collections.Counter(frozenset(tuple(points[one].round(5) + 0.0) for one in (a, b)) for face in polygons for a, b in zip(face, np.roll(face, -1)))
        open_before = {edge for edge, count in rims(vertices, faces).items() if count != 2}
        for pages in (2, 3):
            points, ways, spots, polygons, page = convert.page_lines(vertices, normals, uvs, faces, pages)
            self.assertGreater(len(polygons), every); self.assertAlmostEqual(area(points, polygons), area(vertices, faces), places=6); self.assertTrue(np.allclose(np.linalg.norm(ways, axis=1), 1))
            low, high = (spots[polygons] * pages).min(1), (spots[polygons] * pages).max(1); cell = np.stack([page % pages, page // pages], 1)
            self.assertTrue((low >= cell - 1e-5).all() and (high <= cell + 1 + 1e-5).all()); self.assertEqual({edge for edge, count in rims(points, polygons).items() if count != 2}, open_before)
        # Small pages, each texel telling where it lies: what a face shows is what it showed, and past its line lies its neighbour's.
        with mock.patch.object(convert, 'PAGE', 64), mock.patch.object(convert, 'PAGE_EDGE', 8):
            across = convert.page_colour(64, 2); self.assertEqual(across, 96); ramp = np.arange(across); picture = np.zeros((across, across, 3), np.uint8); picture[..., 0], picture[..., 1] = ramp[None] * 2, ramp[:, None] * 2
            maps = {key: self.root / f'{key}.png' for key in ('base_color', 'normal', 'metallic', 'roughness')}
            for key, path in maps.items():
                Image.fromarray(picture if key in ('base_color', 'normal') else picture[..., 0]).save(path)
            lit = np.zeros((48, 48, 3), np.uint8); lit[40:44, 40:44] = 255
            made = {'vertices': vertices, 'normals': normals, 'uvs': uvs, 'faces': faces, 'illumination': Image.fromarray(lit), 'card': 'the halo', 'placed': 1}
            shown = convert.paged('ek_x', made, maps, 2); self.assertEqual([name for name, _, _ in shown], ['ek_x', 'ek_xq2', 'ek_xq3', 'ek_xq4'])
            self.assertEqual([(one['card'], one['illumination'] is not None) for _, one, _ in shown], [('the halo', True), (None, False), (None, False), (None, True)])  # the first always, for the halo's lights-out files
            for index, (_, one, own) in enumerate(shown):
                self.assertTrue(all(image.size == (64, 64) for image in own.values())); self.assertTrue((one['uvs'] >= 0.12).all() and (one['uvs'] <= 0.88).all()); row, column = divmod(index, 2)
                here = np.asarray(own['base_color'])[np.clip((one['uvs'][:, 1] * 64).astype(int), 0, 63), np.clip((one['uvs'][:, 0] * 64).astype(int), 0, 63)][:, :2] / 2 / 96
                self.assertLess(np.abs(here - (one['uvs'] * 64 - 8 + [column * 48, row * 48]) / 96).max(), 0.02)
            self.assertEqual(np.asarray(shown[0][2]['base_color'])[30, 56:, 0].tolist(), [2 * one for one in range(48, 56)])
            text = convert.model_text('ek_x', *[shown[0][1][key] for key in ('vertices', 'normals', 'uvs', 'faces')], pages=[(name, *[one[key] for key in ('vertices', 'normals', 'uvs', 'faces')]) for name, one, _ in shown[1:]])
            self.assertEqual(re.findall(r'bitmap (\S+)', text), ['ek_x', 'ek_xq2', 'ek_xq3', 'ek_xq4']); self.assertEqual(len(set(re.findall(r'node trimesh (\S+)', text))), 4)
        self.assertEqual(convert.lights_script('ek_x', 'oWall', on=False, halo=True, pages=('ek_xq4',)), ''.join(f'ReplaceObjectTexture(oWall,"{old}","{new}");' for old, new in (('ek_x', 'ek_x_o'), ('ek_xq4', 'ek_xq4_o'), ('ek_x_h', 'ek_off'))))
        model = {'source': 'blocks/x', 'height': 3.0, 'colour': 2048, 'pages': 2}; path = self.root / 'set.json'
        for more, others, message in (({}, {}, None), ({'pages': 5}, {}, 'pages cuts'), ({'pages': True}, {}, 'pages cuts'), ({'colour': 1024}, {}, 'pages cuts'), ({'tone': [1, 1, 1]}, {}, 'pages cuts'), ({}, {'ek_xq4': {'source': 'blocks/y', 'height': 1.0}}, 'named like a file of ek_x')):
            path.write_text(json.dumps({'models': {'ek_x': {**model, **more}, **others}}), encoding='utf-8')
            if message is None:
                self.assertEqual(convert.load_models(path)['ek_x']['pages'], 2); continue
            with self.assertRaisesRegex(ValueError, message):
                convert.load_models(path)

    def test_a_face_seen_from_behind_is_turned_round(self):
        """The rail yard (2026-11-13): faces wound inward were holes onto whatever stood behind them."""
        corners = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float)
        cube = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
        quick = {'cells': 32, 'views': 24}; front, back, whole = convert.seen(corners, cube, **quick)
        # drawn right all round: seen from the front, but for the few pixels where a near face's spots miss and the far side shows
        self.assertTrue((front > 0).all()); self.assertLess(back.sum(), 0.05 * front.sum()); self.assertEqual(convert.turn_faces(corners, cube, **quick)[1], 0)
        self.assertLess(abs(front.sum() / whole.sum() - 0.5), 0.1)  # of all it would show, half is in front of the rest
        inside_out = cube.copy(); inside_out[[2, 3, 10, 11]] = inside_out[[2, 3, 10, 11]][:, [0, 2, 1]]
        fixed, turned = convert.turn_faces(corners, inside_out, **quick)
        self.assertEqual(turned, 4); np.testing.assert_array_equal(fixed, cube)
        # A liner wound inward, a few centimetres inside the skin, is never seen and stays as it is: judged by the open
        # air on either side, the first attempt turned such liners outward.
        liner = np.vstack([corners, (corners - 0.5) * 0.97 + 0.5]); walls = np.vstack([cube, (cube + 8)[:, [0, 2, 1]]])
        self.assertEqual(convert.turn_faces(liner, walls, **quick)[1], 0)
        # A sheet seen from both sides is a sign or a fence: it is not the eye's to say which way it faces.
        sheet = np.array([[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]], float)
        for faces in ([[0, 1, 2], [0, 2, 3]], [[0, 2, 1], [0, 3, 2]]):
            self.assertEqual(convert.turn_faces(sheet, np.array(faces), **quick)[1], 0)
        # A side made of two faces back to back, one drawn outward and one inward on the same plane, stays so: the
        # inward one ties with the outward one from outside and was turned onto it (the rail yard's models, 2026-11-13).
        backed = np.vstack([cube, cube[:2][:, [0, 2, 1]]])
        self.assertEqual(convert.turn_faces(corners, backed, **quick)[1], 0)
        np.testing.assert_array_equal(convert.back_to_back(corners, backed, np.ones(len(backed), bool)), [True, True] + [False] * 10 + [True, True])
        # ... but not one a few centimetres inside, nor one wound inward with no face over it.
        inner = np.vstack([corners, corners + [0.03, 0.0, 0.0]])
        self.assertFalse(convert.back_to_back(inner, np.vstack([cube, (cube[:2] + 8)[:, [0, 2, 1]]]), np.ones(14, bool))[12:].any())
        self.assertFalse(convert.back_to_back(corners, inside_out, np.ones(12, bool)).any())
        # A box with its lid off is seen into from above: the patch of its floor seen from behind is told, with the way
        # it was looked at. A whole box shows none (the Chop Shop clinic's bin, dumpster and lamp, 2026-11-14).
        whole, open_top = [], []; convert.seen(corners, cube, holes=whole, **quick)
        lidless = cube[[index for index, face in enumerate(cube) if not (corners[face][:, 2] == 1).all()]]; convert.seen(corners, lidless, holes=open_top, **quick)
        self.assertEqual(max(whole)[0], 0.0); area, way = max(open_top)
        self.assertGreater(area, 0.5); self.assertLess(area, 1.1); self.assertGreater(way[2], 0.8)  # most of its square metre, from overhead

    def test_a_box_drawn_from_outside_only_is_given_backs(self):
        """The rail yard's dumpster (2026-11-13): through the gaps of its slatted lid the client showed what stood
        behind it, its far walls not drawn from inside."""
        corners = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float)
        cube = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
        normals = corners - 0.5; uvs = corners[:, :2]
        points, turned, places, faces = convert.backed(corners, normals, uvs, cube)
        self.assertEqual((len(points), len(faces)), (16, 24))
        np.testing.assert_array_equal(points[8:], corners); np.testing.assert_array_equal(turned[8:], -normals); np.testing.assert_array_equal(places[8:], uvs)
        # each back faces the other way from its face, on the same corners
        of = lambda f: np.cross(points[f[:, 1]] - points[f[:, 0]], points[f[:, 2]] - points[f[:, 0]])
        np.testing.assert_allclose(of(faces[12:]), -of(faces[:12]))
        self.assertTrue((np.einsum('ij,ij->i', of(faces[12:]), turned[faces[12:, 0]]) > 0).all())  # normals agree with the backs' winding
        # the game set says so with `inside: true`, and nothing else
        path = Path(tempfile.mkdtemp()) / 'set.json'
        for value, ok in ((True, True), (False, False), ('yes', False)):
            path.write_text(json.dumps({'models': {'ek_x': {'source': 'a', 'height': 1.0, 'inside': value}}}), encoding='utf-8')
            if ok:
                self.assertIs(convert.load_models(path)['ek_x']['inside'], True)
            else:
                with self.assertRaisesRegex(ValueError, 'inside is true'):
                    convert.load_models(path)

    def test_a_cars_trucks_are_drawn_in_to_the_track_and_the_body_is_left_as_it_was(self):
        """The rail yard's cars (2026-11-13): their wheels stood 0.15 to 0.2 m outside the rails."""
        points = np.array([[0.0, 0.85, 0.5], [0.0, -0.85, 0.5], [0.0, 1.5, 2.0], [0.0, 0.85, 1.075], [9.0, 0.85, 0.5], [3.075, 0.85, 0.5]])
        normals = np.tile([0.0, 0.6, 0.8], (len(points), 1))
        moved, turned = convert.gauged(points, normals, {'spans': [[-3.0, 3.0]], 'top': 1.0, 'back': 0.85})
        np.testing.assert_allclose(moved[:2, 1], [convert.WHEEL_BACK, -convert.WHEEL_BACK])  # the wheels' backs at gauge, either side
        np.testing.assert_allclose(moved[[2, 4], 1], [1.5, 0.85])  # the body above and what is beyond the trucks stay
        self.assertTrue(convert.WHEEL_BACK < moved[3, 1] < 0.85 and convert.WHEEL_BACK < moved[5, 1] < 0.85)  # eased back over the blend
        np.testing.assert_allclose(moved[:, [0, 2]], points[:, [0, 2]])
        np.testing.assert_allclose(np.linalg.norm(turned, axis=1), 1.0)
        self.assertGreater(turned[0, 1], 0.6)  # a surface drawn in across leans its normal further across
        path = Path(tempfile.mkdtemp()) / 'set.json'
        for wheels, ok in (({'spans': [[-3, 3]], 'top': 1.3, 'back': 0.85}, True), ({'spans': [[3, -3]], 'top': 1.3, 'back': 0.85}, False),
                           ({'spans': [[-3, 3]], 'top': 1.3, 'back': 2.0}, False), ({'spans': [[-3, 3]], 'top': 1.3}, False)):
            path.write_text(json.dumps({'models': {'ek_x': {'source': 'a', 'height': 4.0, 'wheels': wheels, 'measuredAt': 4.0}}}), encoding='utf-8')
            if ok:
                self.assertEqual(convert.load_models(path)['ek_x']['wheels'], wheels)
            else:
                with self.assertRaisesRegex(ValueError, 'wheels are'):
                    convert.load_models(path)
        path.write_text(json.dumps({'models': {'ek_x': {'source': 'a', 'height': 4.0, 'wheels': {'spans': [[-3, 3]], 'top': 1.3, 'back': 0.85}}}}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'measuredAt'):
            convert.load_models(path)  # spans and top are measured on the model as it stands

    def test_a_hole_is_filled_from_its_rim_and_faces_the_way_the_wall_does(self):
        """The rail yard's crane leg sills and warehouse wall (2026-11-13): holes of 12 to 16 corners."""
        turns = np.linspace(0, 2 * np.pi, 8, endpoint=False)  # an octagonal hole in a wall of radius 3 facing -y
        vertices = np.array([[r * np.cos(a), 0.0, r * np.sin(a) + 2] for r in (1, 3) for a in turns], float)
        normals = np.tile([0.0, -1.0, 0.0], (16, 1)); uvs = np.zeros((16, 2))
        faces = np.array([face for k in range(8) for face in ([k, (k + 1) % 8, 8 + k], [(k + 1) % 8, 8 + (k + 1) % 8, 8 + k])])
        before = len(faces)
        filled = convert.filled(vertices, normals, uvs, faces, [{'part': 'octagon', 'at': [1.0, 0.0, 2.0]}])
        self.assertEqual(len(filled[0]), 16)  # no vertex is added
        made = filled[3][before:]
        self.assertEqual(len(made), 6)  # an eight-cornered ring takes six faces between its own corners
        self.assertTrue(set(made.ravel()) <= set(range(8)))
        across = np.cross(vertices[made[:, 1]] - vertices[made[:, 0]], vertices[made[:, 2]] - vertices[made[:, 0]])
        self.assertTrue((across[:, 1] < 0).all())  # wound to face -y, as the wall's normals do
        with self.assertRaisesRegex(ValueError, 'No hole'):  # a point near no rim is a mistake in the set
            convert.filled(vertices, normals, uvs, faces, [{'at': [0.0, 0.0, 2.0]}])
        # The Chop Shop clinic's back wall (2026-11-14): a fill between corners drawn far apart on the picture showed a
        # streak of what lies between them. With `picture` it has corners of its own, all at that point's place.
        uvs = np.array([[k / 16, 0.5] for k in range(16)])
        points, facing, places, drawn = convert.filled(vertices, normals, uvs, faces, [{'at': [1.0, 0.0, 2.0], 'picture': [2.0, 0.0, 2.0]}])
        made = drawn[before:]
        self.assertEqual((len(points), len(made)), (24, 6)); self.assertTrue(set(made.ravel()) <= set(range(16, 24)))
        np.testing.assert_allclose(places[16:], np.tile(convert.picture_at(vertices, uvs, faces, [2.0, 0.0, 2.0]), (8, 1)))
        np.testing.assert_allclose(np.sort(points[16:], axis=0), np.sort(vertices[:8], axis=0)); np.testing.assert_allclose(facing[16:], normals[:8])
        across = np.cross(points[made[:, 1]] - points[made[:, 0]], points[made[:, 2]] - points[made[:, 0]])
        self.assertTrue((across[:, 1] < 0).all()); np.testing.assert_array_equal(drawn[:before], faces)

    def test_only_the_faces_in_a_box_are_given_backs(self):
        """The rail yard's crane sills (2026-11-13) had faces wound inward."""
        vertices = np.array([[0, 0, 0], [1, 0, 0], [0, 0, 1], [5, 0, 0], [6, 0, 0], [5, 0, 1]], float)
        normals = np.tile([0.0, -1.0, 0.0], (6, 1)); uvs = np.zeros((6, 2)); faces = np.array([[0, 1, 2], [3, 4, 5]])
        v, n, u, f = convert.backed(vertices, normals, uvs, faces, [{'box': [[4, -1, -1], [7, 1, 2]]}])
        self.assertEqual(len(f), 3); np.testing.assert_array_equal(v[f[2]], vertices[[3, 5, 4]])  # the far face again, wound the other way
        np.testing.assert_array_equal(n[f[2]], -normals[[3, 5, 4]])
        self.assertEqual(len(convert.backed(vertices, normals, uvs, faces)[3]), 4)  # without boxes every face is backed
        with self.assertRaisesRegex(ValueError, 'holds no face'):
            convert.backed(vertices, normals, uvs, faces, [{'box': [[10, -1, -1], [11, 1, 2]]}])

    def test_a_rod_clears_a_slanted_rail_and_leaves_the_treads_under_it(self):
        """The rail yard's stair tower (2026-11-13): wavy handrails along its flights."""
        rail = [[x, 0.0, 1.0 + x] for x in (0.0, 0.1, 2.0, 2.1)]; tread = [[1.0, -0.5, 0.0], [1.2, -0.5, 0.0], [1.2, 0.5, 0.0]]
        vertices = np.array(rail + tread, float); normals = np.tile([0.0, 0.0, 1.0], (7, 1)); uvs = np.zeros((7, 2))
        faces = np.array([[0, 1, 2], [1, 3, 2], [4, 5, 6]])
        _, _, _, kept = convert.cleared(vertices, normals, uvs, faces, [{'from': [0, 0, 1], 'to': [2, 0, 3], 'radius': 0.3}])
        self.assertEqual(len(kept), 1)  # only the tread is left
        with self.assertRaisesRegex(ValueError, 'takes no face'):
            convert.cleared(vertices, normals, uvs, faces, [{'from': [0, 3, 1], 'to': [2, 3, 3], 'radius': 0.3}])

    def test_a_moved_part_is_carried_whole_and_what_tied_it_on_is_taken_away(self):
        """The rail yard's walkway (2026-11-13): a leg 1.7 m in from its corner."""
        leg = [[0, 0, 0], [0.1, 0, 0], [0.1, 0, 1]]; deck = [[-1, -1, 2], [3, -1, 2], [3, 1, 2]]
        vertices = np.array(leg + deck, float); normals = np.tile([0.0, 0.0, 1.0], (6, 1)); uvs = np.arange(12, dtype=float).reshape(6, 2)
        faces = np.array([[0, 1, 2], [3, 4, 5], [2, 1, 3]])  # the leg, the deck and a brace from the leg's top to the deck
        v, n, u, f = convert.moved(vertices, normals, uvs, faces, [{'box': [[-0.1, -0.1, -0.1], [0.2, 0.1, 1.1]], 'by': [2, 0, 0]}])
        self.assertEqual(len(f), 2)  # the brace, torn between box and deck, goes
        shifted = [face for face in f if v[face][:, 0].min() >= 1.9 and v[face][:, 2].max() <= 1.0]
        self.assertEqual(len(shifted), 1); np.testing.assert_allclose(sorted(map(tuple, v[shifted[0]])), sorted(map(tuple, np.array(leg) + [2, 0, 0])))
        self.assertEqual(len(v), 6)  # the leg's old corners are let go
        with self.assertRaisesRegex(ValueError, 'holds no whole face'):
            convert.moved(vertices, normals, uvs, faces, [{'box': [[5, 5, 5], [6, 6, 6]], 'by': [1, 0, 0]}])

    def test_built_stairs_and_railings_are_straight_steel_coloured_from_the_model(self):
        """The rail yard's walkway had no stairs up to its deck, and its stair tower's rails were wavy (2026-11-13)."""
        members = convert.flight([0, -3, 0], [0, 0, 2.13], 0.9)
        treads = [m for m in members if m[3] == 'tread']; posts = [m for m in members if m[3] == 'post']
        rises = 2.13 / (len(treads) + 1)
        self.assertLessEqual(rises, convert.STEP_RISE); self.assertEqual(len(treads), int(np.ceil(2.13 / convert.STEP_RISE)) - 1)
        self.assertEqual(sum(m[3] == 'stringer' for m in members), 2)
        self.assertTrue(all(np.linalg.norm(np.subtract(m[1], m[0])[:2]) <= 1e-9 for m in posts))  # posts stand upright
        rails = convert.railing([[0, 0, 0], [2.5, 0, 0], [2.5, 1, 0]], height=1.0)
        self.assertEqual(sum(m[3] == 'rail' for m in rails), 4)  # a top and a mid rail on each leg
        spots = sorted({tuple(np.round(m[0][:2], 3)) for m in rails if m[3] == 'post'})
        self.assertIn((0.0, 0.0), spots); self.assertIn((2.5, 0.0), spots); self.assertIn((2.5, 1.0), spots)  # a post at every corner
        self.assertEqual(len(spots), len(set(spots)))
        points, normals, faces = convert._bar([0, 0, 0], [1, 0, 0], (0.1, 0.2))
        self.assertEqual((len(points), len(faces)), (24, 12)); np.testing.assert_allclose(np.ptp(points, axis=0), [1, 0.1, 0.2])
        across = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
        self.assertTrue(((across * normals[faces[:, 0]]).sum(1) > 0).all())  # every face wound outward
        # The colour is the model's picture where `picture` touches it.
        vertices = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [5, 0, 0], [6, 0, 0], [5, 1, 0]], float)
        uvs = np.array([[0.1, 0.1]] * 3 + [[0.9, 0.9]] * 3); base = np.array([[0, 1, 2], [3, 4, 5]])
        np.testing.assert_allclose(convert.picture_at(vertices, uvs, base, [5.2, 0.2, 0.3]), [0.9, 0.9])
        v, n, u, f = convert.with_built(vertices, np.tile([0.0, 0.0, 1.0], (6, 1)), uvs, base,
                                        [{'railing': [[0, 0, 0], [1, 0, 0]], 'height': 1.0, 'picture': [0.2, 0.2, 0]},
                                         {'stairs': {'foot': [0, -3, 0], 'top': [0, 0, 2.13], 'width': 0.9}, 'picture': [0.2, 0.2, 0], 'rails': [5.2, 0.2, 0]}])
        self.assertEqual(len(f), 2 + 12 * (len(convert.railing([[0, 0, 0], [1, 0, 0]], 1.0)) + len(members)))
        stair_uvs = u[len(u) - 24 * len(members):]; kinds = [m[3] for m in members for _ in range(24)]
        np.testing.assert_allclose(stair_uvs[[k for k, kind in enumerate(kinds) if kind in ('rail', 'post')]], 0.9)
        np.testing.assert_allclose(stair_uvs[[k for k, kind in enumerate(kinds) if kind == 'tread']], 0.1)

    def test_a_map_compressed_before_is_copied_not_compressed_again(self):
        """A group built again for its fence or its nodes compressed every map again (2026-11-17)."""
        from unittest import mock
        from PIL import Image
        folder = Path(tempfile.mkdtemp()); runs = []
        def run(command, **said):
            runs.append(command); Path(command[command.index('-out') + 1]).write_bytes(b'DDS ' + str(len(runs)).encode())
            return mock.Mock(returncode=0, stdout='', stderr='')
        picture = Image.new('RGB', (8, 8), (10, 20, 30))
        with mock.patch.object(convert, 'COMPRESSED', folder / 'kept'), mock.patch.object(convert.subprocess, 'run', side_effect=run), mock.patch.dict('os.environ', clear=False) as environment:
            environment.pop('ENVKIT_NO_CACHE', None)
            first = convert._compress(picture, folder / 'a.dds', '-DXT1', 8, 'crunch', data=False).read_bytes()
            again = convert._compress(picture, folder / 'b.dds', '-DXT1', 8, 'crunch', data=False).read_bytes()
            self.assertEqual((first, again, len(runs)), (b'DDS 1', b'DDS 1', 1))
            convert._compress(picture, folder / 'c.dds', '-DXT1', 8, 'crunch', data=True); self.assertEqual(len(runs), 2)  # another gamma is another map
            convert._compress(Image.new('RGB', (8, 8), (10, 20, 31)), folder / 'd.dds', '-DXT1', 8, 'crunch', data=False); self.assertEqual(len(runs), 3)
            environment['ENVKIT_NO_CACHE'] = '1'
            convert._compress(picture, folder / 'e.dds', '-DXT1', 8, 'crunch', data=False); self.assertEqual(len(runs), 4)
        self.assertFalse(list(folder.glob('*.png')))
        # All but the last used are taken away: every retouched colour map of a building is another 11 to 22 MB.
        with mock.patch.object(convert, 'COMPRESSED', folder / 'few'), mock.patch.object(convert, 'COMPRESSED_KEPT', 2), mock.patch.object(convert.subprocess, 'run', side_effect=run), \
                mock.patch.dict('os.environ', clear=False) as environment:
            environment.pop('ENVKIT_NO_CACHE', None)
            for shade in range(3):
                convert._compress(Image.new('RGB', (8, 8), (shade, 0, 0)), folder / f'f{shade}.dds', '-DXT1', 8, 'crunch', data=False)
        self.assertEqual(len(list((folder / 'few').iterdir())), 2)
        # Two workers that compress the same picture the same way each stage their copy in a file of their own: here
        # the second stages and keeps its copy while the first is about to rename its own.
        folder = Path(tempfile.mkdtemp()); runs.clear(); rename = Path.replace; nested = []
        def replace(part, kept):
            if not nested:
                nested.append('second.dds'); convert._compress(picture, folder / nested[0], '-DXT5A', 8, 'crunch', data=True)
            return rename(part, kept)
        with mock.patch.object(convert, 'COMPRESSED', folder / 'kept'), mock.patch.object(convert.subprocess, 'run', side_effect=run), \
                mock.patch.object(Path, 'replace', autospec=True, side_effect=replace), mock.patch.dict('os.environ', clear=False) as environment:
            environment.pop('ENVKIT_NO_CACHE', None)
            convert._compress(picture, folder / 'first.dds', '-DXT5A', 8, 'crunch', data=True)
        self.assertEqual((len(runs), len(nested), len(list((folder / 'kept').glob('*.dds')))), (2, 1, 1)); self.assertFalse(list((folder / 'kept').glob('*.part')))

    def test_a_perimeter_is_the_posts_rails_sheets_and_coils_of_its_fence(self):
        """The power station's fence was 46 built parts and 6 fences written by a script (2026-11-17)."""
        spec = {'box': [[-9.45, -7.0], [9.45, 7.0]], 'z': [0.31, 2.81], 'steel': [9.22, 0.64, 1.53], 'concrete': [0.0, 4.8, 0.31],
                'gateways': [{'side': 'north', 'from': -7.5, 'to': -2.5}, {'side': 'north', 'from': 3.5, 'to': 6.5}]}
        built, fence = convert.perimeter(spec)
        self.assertEqual([one['part'] for one in fence], ['north 1 fence', 'north 2 fence', 'north 3 fence', 'east fence', 'south fence', 'west fence'])
        self.assertEqual((fence[0]['from'], fence[0]['to'], fence[0]['z']), ([-9.45, 7.0], [-7.5, 7.0], [0.41, 2.81]))
        self.assertEqual((fence[3]['from'], fence[3]['to']), ([9.45, 7.0], [9.45, -7.0])); self.assertEqual((fence[0]['pitch'], fence[0]['wire']), (0.09, 0.016))
        posts = [one for one in built if one['part'].endswith('fence post')]; gate = [one for one in built if one['part'] == 'gateway post']
        self.assertEqual(len({tuple(one['tube'][0]) for one in posts}), len(posts))  # a corner has one post, not one for each side
        self.assertTrue(all(one['cap'] and one['radius'] in (convert.PERIMETER_POST, convert.PERIMETER_END) for one in posts))
        self.assertEqual({one['radius'] for one in posts if one['tube'][0][:2] in ([-9.45, 7.0], [9.45, -7.0])}, {convert.PERIMETER_END})  # stouter at a corner
        self.assertEqual(sorted(one['block'][0][0] for one in gate), [-7.5, -2.5, 3.5, 6.5]); self.assertTrue(all(one['picture'] == spec['concrete'] and one['size'] == 0.35 for one in gate))
        self.assertFalse(any(one['tube'][0][:2] == [-7.5, 7.0] for one in posts))  # a gateway's end is its concrete post
        finer = convert.perimeter({**spec, 'gateways': [{'side': 'north', 'from': -7.455, 'to': -2.5}]})  # and where its edge is stated finer than the fence is built
        self.assertFalse(any(one['tube'][0][:2] == [-7.46, 7.0] for one in finer[0] if 'tube' in one and one['part'].endswith('fence post')))
        self.assertEqual((finer[1][0]['to'], [one['block'][0][0] for one in finer[0] if 'block' in one]), ([-7.46, 7.0], [-7.46, -2.5]))
        self.assertEqual(sum('coil' in one for one in built), 6); self.assertEqual(sum(one['part'].endswith('rail') for one in built), 12)
        self.assertTrue(all(one['coil'][0][2] == 2.81 + 0.25 for one in built if 'coil' in one))
        spans = [np.hypot(*np.subtract(b['tube'][0][:2], a['tube'][0][:2])) for a, b in zip(posts, posts[1:]) if a['part'] == b['part']]
        self.assertLessEqual(max(spans), convert.PERIMETER_POSTS + 1e-6)
        self.assertEqual(sum('coil' in one for one in convert.perimeter({**spec, 'coil': False})[0]), 0)
        path = Path(tempfile.mkdtemp()) / 'set.json'
        path.write_text(json.dumps({'models': {'ek_x': {'source': 'a', 'height': 4.0, 'perimeter': spec, 'measuredAt': 4.0}}}), encoding='utf-8')
        loaded = convert.load_models(path)['ek_x']; self.assertEqual((loaded['frame'], loaded['fence']), (built, fence)); self.assertNotIn('built', loaded)
        mixed = {'source': 'a', 'height': 4.0, 'measuredAt': 4.0, 'fence': fence[:1], 'frame': [built[0], {**built[1], 'picture': [0.0, 0.0, 1.0]}]}  # `shape` tones all its steel from one point
        path.write_text(json.dumps({'models': {'ek_x': mixed}}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'toned from one point'):
            convert.load_models(path)
        for wrong in ({**spec, 'gateways': [{'side': 'north', 'from': -12.0, 'to': -8.0}]}, {**spec, 'gateways': [{'side': 'up', 'from': 0, 'to': 2}]},
                      {key: value for key, value in spec.items() if key != 'concrete'}, {**spec, 'z': [0.3, 0.5]}, {**spec, 'height': 2}):
            with self.assertRaises(ValueError):
                convert.perimeter(wrong)

    def test_a_building_ships_its_relief_at_full_size(self):
        """User, 2026-11-17: full 4K normals for buildings; props keep theirs at half."""
        self.assertEqual([convert.relief_size(one) for one in (512, 1024, 2048, 4096)], [256, 512, 1024, 4096])
        from unittest import mock
        from PIL import Image
        folder = Path(tempfile.mkdtemp()); sizes = {}; maps = {}
        for key in ('base_color', 'normal', 'metallic', 'roughness'):
            maps[key] = folder / f'{key}.png'; Image.new('RGB', (16, 16), (128, 128, 255)).save(maps[key])
        def packed(image, path, mode, size, crunch, *, data):
            sizes[Path(path).name] = size; return Path(path)
        with mock.patch.object(convert, '_compress', side_effect=packed):
            convert.textures('ek_x', maps, folder / 'out', 'crunch', colour=4096)
        self.assertEqual(sizes, {'ek_x.dds': 4096, 'ek_x_n.dds': 4096, 'ek_x_s.dds': 2048, 'ek_x_r.dds': 2048})
        notes = convert.oversize_notes({'ek_x.dds': 11184952, 'ek_x_n.dds': 22369776})  # and such a relief map is more than the repository takes unstated
        self.assertEqual(len(notes), 1); self.assertIn('ek_x_n.dds: 21.3 MiB', notes[0]); self.assertIn('srn-size-exception', notes[0])
        # Nor are the fences built on to a group part of its building's count: they are told where the tiles draw more than the budget with them.
        self.assertEqual((convert.fence_notes('ek_x', 181833, 16696, 200000), convert.fence_notes('ek_x', 201000, 0, 200000)), ([], []))
        self.assertIn('211696 triangles, 16696 of them fence', convert.fence_notes('ek_x', 195000, 16696, 200000)[0])

    def test_a_fences_frame_is_round_posts_and_capped_blocks_on_a_picture_of_steel_and_concrete(self):
        """The first perimeter's posts were square bars in one flat colour (user, 2026-11-17: "the posts for the fences
        needs to be better than a square pole and they don't even look like they have any texture applied")."""
        points, normals, uvs, faces = convert.tube([1.0, 2.0, 0.0], [1.0, 2.0, 2.5], 0.05, cap=True)
        middle = points.mean(0); out = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
        self.assertTrue((((points[faces].mean(1) - [1.0, 2.0, middle[2]]) * out).sum(1) > 0).all())  # every face looks outward
        self.assertTrue((np.linalg.norm(out, axis=1) > 0).all()); np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1.0)
        side = points[:, 2] <= 2.5 + 1e-9; np.testing.assert_allclose(np.hypot(points[side, 0] - 1.0, points[side, 1] - 2.0), 0.05)  # round
        self.assertGreater(points[:, 2].max(), 2.5); self.assertEqual(len(faces), convert.FRAME_SIDES * 5)  # its side, and a dome over it
        self.assertEqual((float(uvs.min()), float(uvs.max())), (0.0, 1.0)); self.assertEqual(len(convert.tube([0, 0, 1], [3, 0, 1], 0.02)[3]), convert.FRAME_SIDES * 2)
        points, normals, uvs, faces = convert.block([0.0, 0.0, 0.3], [0.0, 0.0, 2.9], 0.35)
        out = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
        self.assertTrue(((out * normals[faces[:, 0]]).sum(1) > 0).all()); self.assertAlmostEqual(float(np.abs(points[:, 0]).max()), 0.175 + convert.FRAME_CAP[0])
        self.assertAlmostEqual(float(points[:, 2].max()), 2.9 + convert.FRAME_CAP[1] + convert.FRAME_CAP[2])
        fences = [{'from': [0.0, 0.0], 'to': [2.0, 0.0], 'z': [0.0, 2.0], 'pitch': 0.09, 'wire': 0.016}]
        frame = [{'tube': [[0.0, 0.0, 0.0], [0.0, 0.0, 2.1]], 'radius': 0.05, 'cap': True, 'picture': [0, 0, 0]}, {'tube': [[0.0, 0.0, 2.0], [2.0, 0.0, 2.0]], 'radius': 0.02, 'picture': [0, 0, 0]},
                 {'coil': [[0.0, 0.0, 2.3], [2.0, 0.0, 2.3]], 'radius': 0.25, 'pitch': 0.5, 'picture': [0, 0, 0]}, {'block': [[2.0, 0.0, 0.0], [2.0, 0.0, 2.2]], 'size': 0.35, 'picture': [0, 0, 0]}]
        bare = convert.sheets(fences); wire = convert.sheets(fences, frame=frame, colours={'steel': (120, 124, 128)})
        image = np.asarray(wire['image']); size = convert.WIRE_PICTURE * convert.FRAME_SHEET; self.assertEqual(image.shape, (size, size, 4))
        np.testing.assert_array_equal(image[:convert.WIRE_PICTURE, :convert.WIRE_PICTURE], np.asarray(bare['image']))  # the wires in its first corner, as they were
        count = len(bare['vertices']); np.testing.assert_allclose(wire['uvs'][:count], bare['uvs'] / convert.FRAME_SHEET); np.testing.assert_allclose(wire['vertices'][:count], bare['vertices'])
        for kind, (u0, u1) in convert.FRAME_COLUMNS.items():
            column = image[:, int(u0 * size):int(u1 * size)]; self.assertTrue((column[..., 3] == 255).all())
            self.assertGreater(float(column[..., :3].astype(float).std(axis=(0, 1)).mean()), 4.0)  # a texture, not one flat colour
        steel = image[:, int(0.3125 * size):int(0.625 * size), :3].astype(float); foot, shaft = steel[:size // 16].mean((0, 1)), steel[size // 4:].mean((0, 1))
        self.assertGreater(foot[0] - foot[2], shaft[0] - shaft[2] + 15)  # rust at the foot of a post
        np.testing.assert_allclose(shaft, (120, 124, 128), atol=12)
        made = wire['uvs'][count:]; self.assertTrue(((made[:, 0] >= 0.3125) & (made[:, 0] <= 0.9375) & (made[:, 1] >= 0) & (made[:, 1] <= 1)).all())  # none of the frame shows the wires
        self.assertEqual(len(wire['vertices']), len(wire['normals'])); self.assertEqual(len(wire['vertices']), len(wire['uvs'])); self.assertLess(wire['faces'].max(), len(wire['vertices']))

    def test_a_face_whose_picture_is_drawn_out_is_drawn_with_the_sound_surface_beside_it(self):
        """The power station's slab showed a square metre of streaks at its gateway (user, 2026-11-17: "what is this smear?")."""
        side = np.arange(7.0); x, y = np.meshgrid(side, side); grid = np.stack([x.ravel(), y.ravel(), np.zeros(49)], 1); uvs = grid[:, :2] / 12  # a floor six metres square on half the picture
        cell = lambda i, j: [[j * 7 + i, j * 7 + i + 1, (j + 1) * 7 + i + 1], [j * 7 + i, (j + 1) * 7 + i + 1, (j + 1) * 7 + i]]
        faces = np.array([face for j in range(6) for i in range(6) for face in cell(i, j)]); normals = np.tile([0.0, 0.0, 1.0], (49, 1))
        same = convert.relaid(grid, normals, uvs, faces); self.assertEqual((same[4], same[5]), ([], [])); np.testing.assert_array_equal(same[3], faces)
        unread = lambda: self.fail('the picture of a model with no drawn-out face is not read')
        self.assertEqual(convert.relaid(grid, normals, uvs, faces, unread)[4:], ([], []))
        extra = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [1.0, 1.0, 0.0]]); sliver = np.array([[0.9, 0.9], [0.9, 0.9004], [0.9, 0.9008]])  # the first face, on a line of the picture
        vertices = np.vstack([grid, extra]); spots = np.vstack([uvs, sliver]); drawn = faces.copy(); drawn[0] = [49, 50, 51]
        made = convert.relaid(vertices, np.vstack([normals, normals[:3]]), spots, drawn); self.assertEqual((made[4], made[5]), ([{'m2': 0.5, 'at': [0.67, 0.33, 0.0], 'share': 1.0}], []))
        least, most, area, _ = convert.picture_grain(made[0], made[2], made[3]); np.testing.assert_allclose(least, 1 / 12); np.testing.assert_allclose(most, 1 / 12)  # drawn as the floor is
        self.assertAlmostEqual(float(area.sum()), 36.0); pieces = made[3][len(faces) - 1:]; self.assertEqual(len(pieces), 100)  # cut into pieces, where it was
        self.assertLessEqual(float(area[len(faces) - 1:].max()), convert.RELAY_PIECE ** 2 / 2 + 1e-9); self.assertAlmostEqual(float(area[len(faces) - 1:].sum()), 0.5)
        inside = made[0][pieces].reshape(-1, 3); self.assertTrue(((inside[:, 0] <= 1 + 1e-9) & (inside[:, 1] <= inside[:, 0] + 1e-9) & (inside[:, 1] >= -1e-9)).all())
        shift = made[2][pieces].reshape(-1, 2) - inside[:, :2] / 12; np.testing.assert_allclose(shift, np.tile(shift[0], (len(shift), 1)), atol=1e-9)  # one stretch of the floor, all together
        self.assertGreater(float(np.abs(shift[0]).max()), 0.02)  # another part of it
        self.assertTrue(((made[2] >= 0) & (made[2] <= 0.5 + 1e-9)).all()); self.assertEqual(len(made[0]), len(made[1]))
        picture = np.full((120, 120, 3), 200, np.uint8); picture[108:, 108:] = 30  # the face is dark where the floor is pale: it takes none of it
        dark = convert.relaid(vertices, np.vstack([normals, normals[:3]]), spots, drawn, picture); self.assertEqual((dark[4], [one['share'] for one in dark[5]]), ([], [0.0]))
        picture[108:, 108:] = 190; self.assertEqual(len(convert.relaid(vertices, np.vstack([normals, normals[:3]]), spots, drawn, picture)[4]), 1)
        alone = convert.relaid(extra, normals[:3], sliver, np.array([[0, 1, 2]])); self.assertEqual((alone[4], alone[5]), ([], []))  # nothing to tell it by
        wall = np.array([[0.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 1.0]])  # a face of another plane, where no sound surface is
        left = convert.relaid(np.vstack([grid, wall]), np.vstack([normals, np.tile([1.0, 0, 0], (3, 1))]), spots, np.vstack([faces, [[49, 50, 51]]]))
        self.assertEqual((left[4], [(one['m2'], one['share']) for one in left[5]]), ([], [(0.5, 0.0)]))

    def test_a_built_dish_is_a_closed_bowl_open_the_way_it_faces(self):
        facing = np.array([0.0, 3.0, 4.0]) / 5; points, normals, faces = convert.bowl([1, 2, 3], (facing * 2).tolist(), 1.5, 0.6)
        away = points - [1, 2, 3]; up = away @ facing; out = np.linalg.norm(away - up[:, None] * facing, axis=1)
        self.assertAlmostEqual(out.max(), 1.5); self.assertAlmostEqual(up.max(), 0.6); self.assertAlmostEqual(up.min(), -convert.DISH)
        self.assertLess(np.minimum(np.abs(up - 0.6 * (out / 1.5) ** 2), np.abs(up + convert.DISH - 0.6 * (out / 1.5) ** 2)).max(), 1e-9)  # a parabola, front and back
        flat = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
        self.assertTrue(((flat * normals[faces].sum(axis=1)).sum(axis=1) > 0).all())  # every face is wound the way its corners look
        spots = np.unique(np.round(points, 6), axis=0, return_inverse=True)[1].ravel()[faces]
        self.assertTrue((np.unique(np.sort(spots[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1), axis=0, return_counts=True)[1] == 2).all())  # no open edge
        path = Path(tempfile.mkdtemp()) / 'dish.json'; dish = {'dish': [0, 0, 1], 'facing': [0, 1, 0], 'radius': 1.0, 'depth': 0.3, 'picture': [0, 0, 1]}
        for changes, held in (({}, True), ({'facing': [0, 0, 0]}, False), ({'depth': 1.2}, False), ({'radius': 0}, False), ({'pitch': 1}, False)):
            path.write_text(json.dumps({'models': {'ek_dish': {'source': 'x', 'height': 2, 'measuredAt': 2, 'built': [{**dish, **changes}]}}}), encoding='utf-8')
            if held:
                convert.load_models(path)
            else:
                with self.assertRaisesRegex(ValueError, 'built dish'):
                    convert.load_models(path)

    def test_a_built_coil_of_barbed_wire_winds_round_its_axis(self):
        """A fence built after generation is topped with spiral barbed wire (user, 2026-11-17)."""
        points, normals, faces = convert.coil([0, 0, 3], [6, 0, 3], 0.25, 0.5)
        steps = 12 * convert.COIL_SIDES; self.assertEqual((len(points), len(faces)), (2 * 3 * (steps + 1), 2 * 6 * steps))  # two strands, three-sided
        away = np.hypot(points[:, 1], points[:, 2] - 3); self.assertLessEqual(np.abs(away - 0.25).max(), convert.COIL / 2 + 1e-9)  # on the coil's radius
        self.assertAlmostEqual(points[:, 0].min(), -convert.COIL / 2, places=2); self.assertAlmostEqual(points[:, 0].max(), 6 + convert.COIL / 2, places=2)
        across = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
        self.assertTrue(((across * normals[faces].sum(1)).sum(1) > 0).all())  # every face wound outward, both strands
        one, other = points[:len(points) // 2].reshape(-1, 3, 3).mean(1), points[len(points) // 2:].reshape(-1, 3, 3).mean(1)
        np.testing.assert_allclose(one[:, 1], other[:, 1], atol=1e-9); np.testing.assert_allclose(one[:, 2] - 3, 3 - other[:, 2], atol=1e-9)  # wound opposite ways
        back = convert.coil([6, 0, 3], [0, 0, 3], 0.25, 0.5); flipped = np.cross(back[0][back[2][:, 1]] - back[0][back[2][:, 0]], back[0][back[2][:, 2]] - back[0][back[2][:, 0]])
        self.assertTrue(((flipped * back[1][back[2]].sum(1)).sum(1) > 0).all())
        vertices = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], float); base = np.array([[0, 1, 2]])
        v, n, u, f = convert.with_built(vertices, np.tile([0.0, 0.0, 1.0], (3, 1)), np.full((3, 2), 0.3), base,
                                        [{'coil': [[0, 0, 3], [6, 0, 3]], 'radius': 0.25, 'pitch': 0.5, 'picture': [0.2, 0.2, 0]}])
        self.assertEqual(len(f), 1 + len(faces)); np.testing.assert_allclose(u, 0.3)
        path = Path(tempfile.mkdtemp()) / 'set.json'
        for part, held in (({'coil': [[0, 0, 3], [6, 0, 3]], 'radius': 0.25, 'pitch': 0.4, 'picture': [0, 0, 1]}, True),
                           ({'coil': [[0, 0, 3], [6, 0, 3]], 'radius': 0.25, 'picture': [0, 0, 1]}, False),  # no pitch
                           ({'coil': [[0, 0, 3], [0, 0, 3]], 'radius': 0.25, 'pitch': 0.4, 'picture': [0, 0, 1]}, False),  # no length
                           ({'coil': [[0, 0, 3], [6, 0, 3]], 'radius': 2.0, 'pitch': 0.4, 'picture': [0, 0, 1]}, False)):
            path.write_text(json.dumps({'models': {'ek_x': {'source': 'a', 'height': 4.0, 'built': [part], 'measuredAt': 4.0}}}), encoding='utf-8')
            if held:
                self.assertEqual(convert.load_models(path)['ek_x']['built'], [part])
            else:
                with self.assertRaises(ValueError):
                    convert.load_models(path)

    def test_a_cast_light_is_measured_from_the_model(self):
        """The Ares and Saeder-Krupp gates and the Iron Sight Arms booths (2026-11-14): a light set between their lamps
        hung its flare in the air."""
        vertices = np.array([[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]], float); faces = np.array([[0, 1, 2], [0, 2, 3]])
        self.assertLess(convert.light_gap(vertices, faces, [0.5, 0.0, 0.5]), 0.06)  # on the wall, to within its sampling
        self.assertAlmostEqual(convert.light_gap(vertices, faces, [0.5, -0.2, 0.5]), 0.2, delta=0.02)  # a little before it
        self.assertGreater(convert.light_gap(vertices, faces, [0.5, 0.0, 1.5]), convert.LIGHT_NEAR)  # over it, in the air
        # A prop is refused with its light in the air, and reports the light it was measured with: `envkit placeables`
        # writes a row no other (`additions.command_placeables`).
        from unittest import mock
        made = {'glass': None, 'vertices': vertices, 'normals': np.tile([0.0, -1.0, 0.0], (4, 1)), 'uvs': np.zeros((4, 2)), 'faces': faces, 'scale': 1.0,
                'angles': (0.0, 0.0, 0.0), 'repaired': 0, 'turned': 0, 'facesTurned': 0, 'illumination': None, 'card': None, 'colour': None, 'flat': None,
                'plain': None, 'turn': 0.0, 'wire': None, 'behind': None}
        with tempfile.TemporaryDirectory() as scratch, mock.patch.object(convert, 'shape', return_value=made), mock.patch.object(convert, 'skin', return_value=[]):
            convert_it = lambda light: convert.placeable('ek_x', 'model.glb', {}, Path(scratch), None, height=1.0, light=light)
            with self.assertRaisesRegex(ValueError, r'The light of ek_x stands 0\.5\d metres from the model'):
                convert_it({'colour': 3, 'at': [0.5, 0, 1.5]})
            told = convert_it({'colour': 3, 'at': [0.5, 0, 1]})  # at the wall's top edge
            self.assertEqual(told['lightAt'], [0.5, 0.0, 1.0]); self.assertLess(told['lightFromModel'], 0.06); self.assertEqual((told['lightNode'], told['lightColour']), ('ek_x_l0', 3))
            # The light is a node of the model at that place, in its row's colour of lightcolor.2da (BrightWhite: white at twice the strength),
            # and four animations switch it (user, 2026-12-17: the light-casting props move to light nodes).
            text = (Path(scratch) / 'ek_x.mdl').read_text(encoding='cp1252'); geometry, _, rest = text.partition('endmodelgeom')
            self.assertIn('node light ek_x_l0\n  parent ek_x\n  position 0.50000 0.00000 1.00000\n', geometry); self.assertIn('  color 1.000 1.000 1.000\n  radius 12\n  multiplier 2\n', geometry)
            self.assertEqual(re.findall(r'(?m)^newanim (\w+) ek_x$', rest), ['on', 'off2on', 'on2off', 'off'])
            self.assertEqual(re.findall(r'multiplierkey 2\n      0 (\S+)\n      \S+ (\S+)\n', rest), [('2', '2'), ('0', '2'), ('2', '0'), ('0', '0')])
            self.assertEqual(re.findall(r'radiuskey 2\n      0 (\S+)\n      \S+ (\S+)\n', rest), [('12', '12'), ('0', '12'), ('12', '0'), ('0', '0')])
            self.assertEqual(convert.light_cast({'colour': 31, 'at': [0, 0, 1]})[:2], ((1.0, 0.7 / 1.9, 0.0), 1.9))  # Orange
            self.assertFalse({'lightAt', 'lightFromModel', 'lightNode', 'lightColour'} & set(convert_it(None)))  # a prop that casts none says nothing of one
            bare = (Path(scratch) / 'ek_x.mdl').read_text(encoding='cp1252'); self.assertNotIn('node light', bare); self.assertNotIn('newanim', bare)
            # A model made before lights were nodes is given the same (`relit`), a decompiled one with its lines indented too, and twice is once.
            self.assertEqual(convert.relit(bare, 'ek_x', {'colour': 3, 'at': [0.5, 0, 1]}), text); self.assertEqual(convert.relit(text, 'ek_x', {'colour': 3, 'at': [0.5, 0, 1]}), text)
            indented = '\n'.join('    ' + line if line.startswith(('node', '  ', 'endnode')) else line for line in bare.splitlines()) + '\n'
            again = convert.relit(indented, 'ek_x', {'colour': 1, 'at': [0, 0, 1]}); self.assertEqual(again.count('node light ek_x_l0'), 5); self.assertEqual(again.count('newanim'), 4)
            self.assertLess(again.index('node light ek_x_l0'), again.index('endmodelgeom ek_x'))

    def test_a_round_case_has_one_tube_of_glass_seen_from_both_sides(self):
        """The Street Doc's cyberware tubes (user, 2026-12-22: "3d objects inside glass tube cases")."""
        tube, = convert.glazed([{'tube': [1.0, 2.0, 0.5, 1.5, 0.3]}]); points, drawn = tube['vertices'], tube['faces']; flats = convert.GLASS_ROUND
        self.assertEqual((len(points), len(drawn)), (4 * (flats + 1), 4 * flats))
        np.testing.assert_allclose(np.hypot(points[:, 0] - 1, points[:, 1] - 2), 0.3); np.testing.assert_allclose((points[:, 2].min(), points[:, 2].max()), (0.5, 1.5))
        across = np.cross(points[drawn[:, 1]] - points[drawn[:, 0]], points[drawn[:, 2]] - points[drawn[:, 0]]); middle = points[drawn].mean(1) - [1, 2, 0]; out = (across[:, :2] * middle[:, :2]).sum(1)
        self.assertTrue((out[:2 * flats] > 0).all() and (out[2 * flats:] < 0).all())  # the same flats once from outside and once from within
        self.assertTrue(((across * tube['normals'][drawn[:, 0]]).sum(1) > 0).all())
        path = Path(tempfile.mkdtemp()) / 'set.json'; model = {'source': 'a', 'height': 2.0, 'measuredAt': 2.0, 'placeable': {'label': 'Clinic, Tube', 'sound': 28}}
        for wrong in ({'tube': [0, 0, 1.5, 0.5, 0.3]}, {'tube': [0, 0, 0.5, 1.5]}, {'tube': [0, 0, 0.5, 1.5, 0.3], 'corners': [[0, 1, 0], [1, 1, 0], [1, 1, 1]]}, {'part': 'nothing'}):
            path.write_text(json.dumps({'models': {'ek_x': {**model, 'glass': [wrong]}}}), encoding='utf-8')
            with self.subTest(wrong), self.assertRaisesRegex(ValueError, 'A pane of glass is'):
                convert.load_models(path)
        path.write_text(json.dumps({'models': {'ek_x': {**model, 'glass': [{'tube': [0, 0, 0.5, 1.5, 0.3]}]}}}), encoding='utf-8'); convert.load_models(path)

    def test_a_pane_of_glass_is_a_node_of_its_own_seen_from_both_sides(self):
        """The Chop Shop clinic's cyberware case (2026-11-14) came back with the bars of its glass front and no glass."""
        vertices = np.array([[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]], float); uvs = np.array([[0.2, 0.2], [0.8, 0.2], [0.8, 0.8], [0.2, 0.8]])
        faces = np.array([[0, 1, 2], [0, 2, 3]]); square = [[0, 1, 0], [1, 1, 0], [1, 1, 1], [0, 1, 1]]
        pane, other = convert.glazed([{'corners': square}, {'corners': square[:3], 'colour': [200, 100, 40], 'strength': 0.5}])
        self.assertEqual((len(pane['vertices']), len(pane['faces'])), (8, 4)); self.assertEqual((len(other['vertices']), len(other['faces'])), (6, 2))
        self.assertEqual(pane['colour'], [round(value * convert.GLASS_STRENGTH) for value in convert.GLASS_COLOUR]); self.assertEqual(other['colour'], [100, 50, 20])
        np.testing.assert_allclose(pane['uvs'], np.tile([0.25, 0.5], (8, 1))); np.testing.assert_allclose(other['uvs'], np.tile([0.75, 0.5], (6, 1)))  # each its own patch
        picture = convert.glass_picture([pane, other]); wide = convert.GLASS_PICTURE
        self.assertEqual((picture.size, picture.getpixel((wide // 4, 5)), picture.getpixel((3 * wide // 4, 5))), ((wide, wide), tuple(pane['colour']), (100, 50, 20)))
        points, drawn = pane['vertices'], pane['faces']
        across = np.cross(points[drawn[:, 1]] - points[drawn[:, 0]], points[drawn[:, 2]] - points[drawn[:, 0]])
        np.testing.assert_allclose(np.sign(across[:, 1]), [-1, -1, 1, 1])  # two faces towards -y and the same two towards +y
        np.testing.assert_allclose(pane['normals'][drawn[:, 0]][:, 1], np.sign(across[:, 1]))  # each with normals its own way
        text = convert.model_text('ek_x', vertices, np.tile([0.0, -1.0, 0.0], (4, 1)), uvs, faces, glass=[pane, other])
        self.assertIn('node trimesh ek_x_g0', text); self.assertIn('node trimesh ek_x_g1', text); self.assertEqual(text.count('  bitmap ek_x_g\n'), 2)
        self.assertEqual(text.count('transparencyhint 1'), 2); self.assertNotIn('alpha', text)  # no controller the compiled model's reader does not know
        self.assertNotIn('ek_x_g', convert.model_text('ek_x', vertices, np.tile([0.0, -1.0, 0.0], (4, 1)), uvs, faces))
        with self.assertRaisesRegex(ValueError, 'flat'):
            convert.glazed([{'corners': [[0, 1, 0], [1, 1, 0], [1, 1.2, 1], [0, 1, 1]]}])
        with self.assertRaisesRegex(ValueError, 'convex'):
            convert.glazed([{'corners': [[0, 1, 0], [1, 1, 0], [0.2, 1, 0.2], [0, 1, 1]]}])
        path = Path(tempfile.mkdtemp()) / 'set.json'; glass = [{'part': 'front', 'corners': square, 'colour': [150, 170, 185], 'strength': 0.2}]
        placed = {'label': 'Yard, Case', 'sound': 28}
        path.write_text(json.dumps({'models': {'ek_x': {'source': 'a', 'height': 4.0, 'glass': glass, 'measuredAt': 4.0, 'placeable': placed}}}), encoding='utf-8')
        self.assertEqual(convert.load_models(path)['ek_x']['glass'], glass)
        for model, wrong in (({'glass': glass, 'placeable': placed}, 'measuredAt'), ({'glass': glass, 'measuredAt': 4.0}, 'placeable only'),
                             ({'glass': [{'corners': square[:2]}], 'measuredAt': 4.0, 'placeable': placed}, 'pane of glass'),
                             ({'glass': [{'corners': square, 'colour': [300, 0, 0]}], 'measuredAt': 4.0, 'placeable': placed}, 'pane of glass'),
                             ({'glass': [{'corners': square, 'strength': 0}], 'measuredAt': 4.0, 'placeable': placed}, 'pane of glass'),
                             ({'glass': [{'corners': square}] * 17, 'measuredAt': 4.0, 'placeable': placed}, 'at most 16 panes')):  # each a patch of four pixels at least
            path.write_text(json.dumps({'models': {'ek_x': {'source': 'a', 'height': 4.0, **model}}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, wrong):
                convert.load_models(path)
        path.write_text(json.dumps({'models': {'ek_x': {'source': 'a', 'height': 4.0}, 'ek_x_g': {'source': 'b', 'height': 1.0}}}), encoding='utf-8')
        with self.assertRaises(ValueError):
            convert.load_models(path)  # a model named as another's glass picture would write over it in the pack

    def test_a_game_set_states_fills_moves_backs_rods_and_built_parts_on_the_finished_model(self):
        path = Path(tempfile.mkdtemp()) / 'set.json'
        good = {'fill': [{'part': 'p', 'at': [0, 0, 1]}], 'move': [{'box': [[0, 0, 0], [1, 1, 1]], 'by': [1, 0, 0]}],
                'inside': [{'box': [[0, 0, 0], [1, 1, 1]]}], 'clear': [{'from': [0, 0, 1], 'to': [1, 0, 2], 'radius': 0.3}],
                'built': [{'railing': [[0, 0, 1], [1, 0, 1]], 'height': 1.0, 'picture': [0, 0, 1]},
                          {'stairs': {'foot': [0, -3, 0], 'top': [0, 0, 2], 'width': 0.9}, 'picture': [0, 0, 1]}]}
        for key, value in good.items():
            path.write_text(json.dumps({'models': {'ek_x': {'source': 'a', 'height': 4.0, key: value, 'measuredAt': 4.0}}}), encoding='utf-8')
            self.assertEqual(convert.load_models(path)['ek_x'][key], value)
            path.write_text(json.dumps({'models': {'ek_x': {'source': 'a', 'height': 4.0, key: value}}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'measuredAt'):
                convert.load_models(path)  # each is measured on the model as it stands
        for key, value in (('move', [{'box': [[0, 0, 0], [1, 1, 1]]}]), ('fill', [{'at': [0, 0]}]), ('fill', [{'at': [0, 0, 1], 'picture': [0, 0]}]),
                           ('inside', [{'box': [[0, 0, 5], [1, 1, 6]]}]), ('move', [{'box': [[0, 0, 5], [1, 1, 6]], 'by': [1, 0, 0]}]),  # above the model
                           ('built', [{'railing': [[0, 0, 1], [1, 0, 1]], 'height': 3.0, 'picture': [0, 0, 1]}]),
                           ('built', [{'stairs': {'foot': [0, -3, 0], 'top': [0, 0, 2]}, 'picture': [0, 0, 1]}]),  # a flight needs its width
                           ('built', [{'stairs': {'foot': [0, 0, 0], 'top': [0, 0, 2], 'width': 0.9}, 'picture': [0, 0, 1]}]),  # and a run, or it is a ladder
                           ('built', [{'stairs': {'foot': [0, 0, 0], 'top': [0, 0.25, 2.13], 'width': 0.9}, 'picture': [0, 0, 1]}])):  # nor too steep
            path.write_text(json.dumps({'models': {'ek_x': {'source': 'a', 'height': 4.0, key: value, 'measuredAt': 4.0}}}), encoding='utf-8')
            with self.assertRaises(ValueError):
                convert.load_models(path)

    def test_a_model_is_drawn_out_along_its_longer_side_to_a_length(self):
        """The rail yard's shipping containers (2026-11-13) came out a third to a half short at their true height."""
        box = np.array([[x, y, z] for x in (-1.75, 1.75) for y in (-1.2, 1.2) for z in (0, 2.6)], float)
        slant = np.tile(np.array([1.0, 0.0, 1.0]) / np.sqrt(2), (8, 1))
        points, normals = convert.stretched(box, slant, 6.06)
        np.testing.assert_allclose(np.ptp(points, axis=0), [6.06, 2.4, 2.6]); np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1.0)
        self.assertLess(normals[0, 0], normals[0, 2])  # a surface drawn out leans less along the stretch: its normal turns away from it
        points, _ = convert.stretched(box[:, [1, 0, 2]], slant, 6.06)  # the longer side along the other axis is the one drawn out
        np.testing.assert_allclose(np.ptp(points, axis=0), [2.4, 6.06, 2.6])
        with self.assertRaisesRegex(ValueError, 'A length or a depth is a number of metres'):
            convert.stretched(box, slant, 0)
        points, _ = convert.stretched(box, slant, 0.6, 1)  # a depth: the other side, drawn in (the Talismonger door's block of stone, 2026-12-15)
        np.testing.assert_allclose(np.ptp(points, axis=0), [3.5, 0.6, 2.6]); self.assertIn('depth', convert.PLACING); self.assertIn('depth', convert.RETOUCHING)

    def test_a_models_length_and_depth_are_its_two_sides_chosen_before_either_is_drawn(self):
        from PIL import Image
        Image.new('RGB', (8, 8), (200, 100, 50)).save(self.root / 'colour.png')
        slab = dict(vertices=[[x, y, z + depth] for depth in (0.0, 0.8) for x, y, z in WALL['vertices']], normals=WALL['normals'] * 2, uvs=WALL['uvs'] * 2,
                    faces=[*WALL['faces'], *[[a + 4, b + 4, c + 4] for a, b, c in WALL['faces']]])  # the wall twice, 0.8 apart: a footprint of two sides
        model = glb(self.root / 'slab.glb', **slab); maps = {'base_color': self.root / 'colour.png'}
        plain = np.ptp(convert.shape(model, maps, height=2.0)['vertices'], axis=0); longer = int(plain[:2].argmax())
        self.assertGreater(plain[:2].min(), 0)  # a slab: both sides of its footprint have a span
        drawn = np.ptp(convert.shape(model, maps, height=2.0, depth=0.3)['vertices'], axis=0)
        np.testing.assert_allclose([drawn[longer], drawn[1 - longer], drawn[2]], [plain[longer], 0.3, 2.0], atol=1e-9)  # the shorter side alone
        both = np.ptp(convert.shape(model, maps, height=2.0, length=0.2, depth=0.3)['vertices'], axis=0)  # a length that leaves its side the shorter of the two
        np.testing.assert_allclose([both[longer], both[1 - longer]], [0.2, 0.3], atol=1e-9)  # the depth still draws the other side, not the same one again

    def test_a_set_states_a_depth_and_a_lit_parts_hue_or_is_told_what_is_wrong(self):
        lit = {'part': 'runes', 'box': [[-1, -1, 0], [1, 1, 2]]}; placed = {'label': 'X', 'sound': 28, 'light': None}
        base = {'source': 'meshy/x', 'height': 2.0, 'measuredAt': 2.0, 'placeable': placed}; path = self.root / 'set.json'

        def load(**stated):
            model = {**base, **stated}
            if 'depth' in model:
                model['measuredAt'] = {'height': 2.0, 'depth': model['depth']}
            path.write_text(json.dumps({'models': {'ek_x': model}}), encoding='utf-8'); return convert.load_models(path)['ek_x']
        self.assertEqual(load(depth=0.6, lit=[{**lit, 'hue': [150, 70, 230], 'reach': 45}])['depth'], 0.6)
        self.assertEqual(load(lit=[{**lit, 'hue': [150, 70, 230]}])['lit'][0]['hue'], [150, 70, 230])  # the reach has a default
        for stated, told in (({'depth': 0}, 'A depth is 0 to 100 metres'), ({'depth': '0.6'}, 'A depth is 0 to 100 metres'),
                             ({'lit': [{**lit, 'hue': [120, 120, 120]}]}, 'A lit part of one hue'),  # a grey has no hue
                             ({'lit': [{**lit, 'hue': [150, 70]}]}, 'A lit part of one hue'), ({'lit': [{**lit, 'hue': [150.0, 70, 230]}]}, 'A lit part of one hue'),
                             ({'lit': [{**lit, 'reach': 45}]}, 'A lit part of one hue'), ({'lit': [{**lit, 'halo': 0.2}]}, 'A lit part has the halo of its model'),  # a reach of no hue
                             ({'lit': [{**lit, 'hue': [150, 70, 230], 'reach': 120}]}, 'A lit part of one hue')):
            with self.assertRaisesRegex(ValueError, told):
                load(**stated)

    def test_a_mesh_too_big_for_one_node_is_cut_into_nodes_that_keep_every_face(self):
        faces = np.arange(300).reshape(-1, 3)  # 100 triangles sharing no vertex
        parts = convert.split(faces, limit=90)
        self.assertGreater(len(parts), 1); self.assertTrue(all(len(used) <= 90 for used, _ in parts))
        self.assertEqual(sum(len(part) for _, part in parts), 100)
        np.testing.assert_array_equal(np.concatenate([used[part] for used, part in parts]), faces)
        vertices = np.zeros((300, 3)); text = convert.model_text('ek_test', vertices, np.tile([0, 0, 1.0], (300, 1)), np.zeros((300, 2)), faces)
        self.assertEqual(text.count('node trimesh'), 1)  # under the real limit it is one node
        self.assertIn('  bitmap ek_test', text); self.assertIn('  shadow 0', text); self.assertIn('faces 100', text)
        with self.assertRaisesRegex(ValueError, 'resref'):
            convert.model_text('ek_name_too_long', vertices, vertices, np.zeros((300, 2)), faces)

    def test_material_and_collision_follow_the_working_layout(self):
        material = convert.material_text('ek_test', illumination=True)
        self.assertIn('renderhint NormalAndSpecMapped', material)
        for line in ('texture0 ek_test', 'texture1 ek_test_n', 'texture2 ek_test_s', 'texture3 ek_test_r', 'texture5 ek_test_i'):
            self.assertIn(line, material)
        self.assertIn('texture5 null', convert.material_text('ek_test'))
        crate = np.array([[x, y, z] for x in (-1.0, 1.0) for y in (-0.5, 0.5) for z in (0.0, 2.0)])
        walk = convert.walk_text('ek_test', crate)
        self.assertIn('node trimesh ek_test_wg', walk); self.assertIn('parent ek_test_pwk', walk); self.assertEqual(walk.count(' 7\n'), 10)
        self.assertIn('ek_test_pwk_use01', walk); self.assertIn('  position 0 1.00000 0', walk)  # half a metre in front of it
        self.assertEqual(convert.outline(crate), [(1.0, 0.5), (-1.0, 0.5), (-1.0, -0.5), (1.0, -0.5)])  # a box keeps its four corners
        # A camera on an arm: a small housing far out along +y from a wall plate. The block follows it, not its bounding box.
        arm = np.array([[x, y, 0.0] for x, y in ((-0.5, 0.0), (0.5, 0.0), (-0.1, 1.0), (0.1, 1.0))])
        corners = np.array(convert.outline(arm)); x, y = corners[:, 0], corners[:, 1]
        area = abs(float(x @ np.roll(y, -1) - y @ np.roll(x, -1))) / 2
        self.assertLess(area, 0.9); self.assertGreaterEqual(area, 0.6 - 1e-9)  # between the shape itself (0.6) and its box (1.0): the corners are cut
        for index in range(len(corners)):  # and it holds every point: none lies outside any of its sides
            edge = corners[(index + 1) % len(corners)] - corners[index]; out = np.array([edge[1], -edge[0]])
            self.assertLessEqual(float(((arm[:, :2] - corners[index]) @ out).max()), 1e-9)
        hung = convert.walk_text('ek_test', crate + [0, 0, 2.6], overhead=True)
        self.assertNotIn('_wg', hung); self.assertIn('ek_test_pwk_use02', hung)  # walked under: nothing to walk into

    def test_specular_is_small_for_paint_and_the_surface_colour_for_metal(self):
        base = np.full((1, 2, 3), 0.8)
        np.testing.assert_allclose(convert.specular(base, np.array([[0.0, 1.0]])), [[0.04, 0.8]])


class FixtureTests(unittest.TestCase):
    def test_props_are_appended_to_the_table_and_placed_static(self):
        stock = ('2DA V2.0\r\n\r\n  Label StrRef ModelName LightColor LightOffsetX LightOffsetY LightOffsetZ SoundAppType ShadowSize BodyBag LowGore Reflection Static\r\n'
                 '0 Armoire 5645 PLC_A01 **** **** **** **** 13 1 0 **** **** 1\r\n7 Chest **** ek_a **** **** **** **** 27 1 0 **** **** 1\r\n')
        text, rows = fixture.table(stock, ['ek_a', 'ek_b'])  # ek_a is in the table already: the one under test still gets a row of its own
        self.assertEqual(rows, {'ek_a': 8, 'ek_b': 9}); self.assertTrue(text.startswith(stock))
        self.assertEqual(text.split('\r\n')[-2].split(), ['9', '"[envkit]ek_b"', '****', 'ek_b', '****', '****', '****', '****', '****', '1', '0', '****', '****', '1'])
        prop = fixture.placed('fx_p0', 8, [30.0, 40.0], 3.14)
        self.assertEqual((prop['__struct_id'], prop['Appearance']['value'], prop['Static']['value']), (9, 8, 1))
        self.assertEqual(fixture.placed('fx_p1', 8, [30.0, 40.0], 3.14, static=False)['Static']['value'], 0)  # one a script can reach
        with self.assertRaisesRegex(ValueError, 'Unexpected placeables table'):
            fixture.table('not a table\n\nx\n', ['ek_a'])

    def test_the_entry_script_steps_through_the_shots_and_says_when_it_is_done(self):
        script = fixture.enter_script([{'label': 'a', 'stand': [30, 38]}, {'label': 'b', 'stand': [34, 38], 'distance': 9}])
        self.assertIn('if(n>=2) { WriteTimestampedLogEntry("ENVKIT done"); return; }', script)
        self.assertIn('x=34.000; y=38.000; facing=90.000; distance=9.000;', script); self.assertIn('ENVKIT shot=', script)
        dark = fixture.enter_script([{'label': 'a', 'stand': [30, 38], 'run': 'ReplaceObjectTexture(GetObjectByTag("fx_p0"),"ek_a_i","ek_black");'}])
        self.assertIn('label="a"; ReplaceObjectTexture(GetObjectByTag("fx_p0"),"ek_a_i","ek_black"); }', dark)
        with self.assertRaisesRegex(ValueError, 'one line'):
            fixture.enter_script([{'label': 'a', 'stand': [30, 38], 'run': 'a;' + chr(10) + 'b;'}])
        for label in ('say "hi"', 'lights off', 'a/b'):  # it goes into the script, the log line and a file name
            with self.assertRaisesRegex(ValueError, 'shot label'):
                fixture.enter_script([{'label': label, 'stand': [30, 38]}])

    def test_the_first_shot_is_counted_from_the_loaded_area(self):
        script = fixture.enter_script([{'label': 'a', 'stand': [30, 38]}], start=9.0)
        ready, main = script.split('void Ready(')[1].split('void main()')
        self.assertLess(ready.index('if(!GetIsObjectValid(GetArea(pc))) { DelayCommand(0.5,Ready(pc)); return; }'), ready.index('DelayCommand(9.0,Shot(pc,0));'))
        self.assertIn('Ready(pc);', main); self.assertNotIn('Shot(', main)


class GhostRidersTests(unittest.TestCase):
    """What the Ghost Riders sheet added (2026-11-15): a fire the game draws, a wedge laid flat, a blank door found."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(); self.addCleanup(self.folder.cleanup); self.root = Path(self.folder.name)

    def test_a_fire_is_an_emitter_at_its_foot_sized_by_its_width(self):
        vertices = np.array([[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]], float); faces = np.array([[0, 1, 2], [0, 2, 3]])
        normals, uvs = np.tile([0.0, -1.0, 0.0], (4, 1)), np.zeros((4, 2))
        text = convert.model_text('ek_x', vertices, normals, uvs, faces, fire=[{'at': [0.5, 0, 1.0], 'width': 0.5}, {'part': 'second', 'at': [0, 0, 1], 'width': 1.0}])
        self.assertIn('node emitter ek_x_f0\n  parent ek_x\n  position 0.50000 0.00000 1.00000\n', text); self.assertIn('node emitter ek_x_f1', text)
        self.assertIn('  texture fxpa_flame00\n', text); self.assertIn('  blend Lighten\n', text); self.assertIn('  xgrid 4\n', text)
        self.assertIn('  sizeStart 1.0\n', text); self.assertIn('  sizeStart 2.0\n', text)  # each by its own width
        # After the geometry, the animations a script puts the fires out and lights them by, as the stock flame has them.
        anims = text.split('endmodelgeom ek_x\n')[1]; self.assertTrue(anims.endswith('doneanim off ek_x\ndonemodel ek_x\n'))
        self.assertEqual(re.findall(r'(?m)^newanim (\w+) ek_x$', anims), ['on', 'off2on', 'on2off', 'off'])
        self.assertIn('newanim on2off ek_x\n  length 0.0333333\n  transtime 0\n  animroot ek_x\n  node dummy ek_x\n    parent NULL\n  endnode\n'
                      '  node emitter ek_x_f0\n    parent ek_x\n    birthratekey 2\n      0 10\n      0.0333333 0\n    endlist\n  endnode\n  node emitter ek_x_f1\n', anims)
        self.assertEqual(len(re.findall(r'(?m)^node emitter ', text)), 2)  # the animations' nodes are indented: a fire is counted once
        self.assertTrue(convert.lights_script('ek_x', 'oFire', on=False, fire=True).endswith('AssignCommand(oFire,PlayAnimation(ANIMATION_PLACEABLE_DEACTIVATE));'))
        self.assertTrue(convert.lights_script('ek_x', 'oFire', on=True, fire=True).endswith('AssignCommand(oFire,PlayAnimation(ANIMATION_PLACEABLE_ACTIVATE));'))
        self.assertNotIn('PlayAnimation', convert.lights_script('ek_x', 'oFire', on=False))
        self.assertNotIn('emitter', convert.model_text('ek_x', vertices, normals, uvs, faces)); self.assertNotIn('newanim', convert.model_text('ek_x', vertices, normals, uvs, faces))
        for wrong in ({'at': [0, 0, 1]}, {'at': [0, 0], 'width': 0.5}, {'at': [0, 0, 1], 'width': 0.01}, {'at': [0, 0, 1], 'width': 9}, {'at': [0, 0, 1], 'width': 0.5, 'tall': 1}):
            with self.assertRaisesRegex(ValueError, 'A fire is'):
                convert.fire_values(wrong)

    def test_a_fire_is_stated_on_a_placeable_as_it_stands_and_burns_at_the_model(self):
        placed = {'label': 'X', 'sound': 28, 'light': None}
        good = {'source': 'meshy/x', 'height': 1.5, 'measuredAt': 1.5, 'fire': [{'at': [0, 0, 0.9], 'width': 0.45}], 'placeable': placed}
        path = self.root / 'set.json'; write = lambda model: path.write_text(json.dumps({'models': {'ek_x': model}}), encoding='utf-8')
        write(good); self.assertEqual(convert.load_models(path)['ek_x']['fire'][0]['width'], 0.45)
        group = {'ground': 'pavement', 'group': 'G', 'label': 'G', 'sets': {'dgt04': 'Concrete'}}
        for change, said in (({'placeable': None}, 'fire is a list'), ({'tiles': group}, 'fire is a list'), ({'fire': []}, 'fire is a list'),
                             ({'lit': [{'box': [[0, 0, 0.5], [1, 1, 1]]}], 'placeable': {**placed, 'light': None}}, 'A model with a fire has no lit parts'),
                             ({'fire': [{'at': [0, 0, 0.9]}]}, 'A fire is'), ({'measuredAt': None}, 'says how it stood'),
                             ({'placeable': {'label': 'X', 'sound': 28}}, 'says whether it lights what stands round it')):  # a fire is asked as a lamp is
            model = {key: value for key, value in {**good, **change}.items() if value is not None}
            write(model)
            with self.assertRaisesRegex(ValueError, said):
                convert.load_models(path)
        from unittest import mock
        vertices = np.array([[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]], float); faces = np.array([[0, 1, 2], [0, 2, 3]])
        made = {'glass': None, 'vertices': vertices, 'normals': np.tile([0.0, -1.0, 0.0], (4, 1)), 'uvs': np.zeros((4, 2)), 'faces': faces, 'scale': 1.0,
                'angles': (0.0, 0.0, 0.0), 'repaired': 0, 'turned': 0, 'facesTurned': 0, 'illumination': None, 'card': None, 'colour': None, 'flat': None,
                'plain': None, 'turn': 0.0, 'wire': None, 'behind': None}
        with tempfile.TemporaryDirectory() as scratch, mock.patch.object(convert, 'shape', return_value=made), mock.patch.object(convert, 'skin', return_value=[]):
            convert_it = lambda **said: convert.placeable('ek_x', 'model.glb', {}, Path(scratch), None, height=1.0, **said)
            with self.assertRaisesRegex(ValueError, r'A fire of ek_x burns 0\.5\d metres from the model, in the air'):
                convert_it(fire=[{'at': [0.5, 0, 1.5], 'width': 0.4}])
            with self.assertRaisesRegex(ValueError, r'A bed of embers of ek_x lies 1\.\d+ metres from the model, in the air'):  # as a fire is held to the model
                convert_it(embers=[{'at': [0.5, 0, 2.5], 'radius': 0.2}])
            told = convert_it(fire=[{'at': [0.5, 0, 1.0], 'width': 0.4}])
            self.assertEqual(told['fires'], 1); self.assertIn('node emitter ek_x_f0', (Path(scratch) / 'ek_x.mdl').read_text())
            self.assertIn('ek_x_wg', (Path(scratch) / 'ek_x.pwk').read_text())  # a thing stood on the ground is walked round
            with self.assertRaisesRegex(ValueError, 'laid underfoot and stands 1.00 metres high'):  # a thing walked across is under the knee
                convert_it(underfoot=True)
            self.assertNotIn('blocksLow', told)  # a thing a metre high is an obstacle and nobody doubts it
            made['vertices'] = vertices * [1.0, 1.0, 0.3]
            self.assertNotIn('blocksLow', convert_it())  # a crate: a metre wide, no depth to speak of, and no slab
            slab = np.array([[0, 0, 0], [2, 0, 0], [2, 2, 0.3], [0, 2, 0.3]], float); made['vertices'] = slab
            self.assertEqual(convert_it()['blocksLow'], 0.3)  # a slab on the ground left a block is told (the ritual circle, 2026-12-04)
            made['vertices'] = slab * [0.5, 1.0, 1.0]; self.assertNotIn('blocksLow', convert_it())  # a curb: a metre across is under four times its height
            made['vertices'] = slab
            self.assertNotIn('blocksLow', convert_it(underfoot=True))
            self.assertIs(convert_it(underfoot=True)['underfoot'], True); self.assertNotIn('underfoot', convert_it())  # what `envkit placeables` holds against the set
            made['vertices'] = slab + [0.0, 0.0, 1.0]
            self.assertNotIn('blocksLow', convert_it())  # a low thing hung on a wall lies on no ground
            made['vertices'] = vertices * [1.0, 1.0, 0.3]
            convert_it(underfoot=True)
            walk = (Path(scratch) / 'ek_x.pwk').read_text()  # one laid underfoot is walked across, and still used from beside it
            self.assertNotIn('ek_x_wg', walk); self.assertIn('ek_x_pwk_use01', walk)
            # Track with a buffer stop on it: walked across up to the stop, whose block holds all that stands above the knee (2026-12-24).
            made['vertices'] = np.vstack([slab, [[1.5, 0.5, 0.3], [1.8, 0.5, 1.2], [1.8, 1.5, 1.2]]]); stop = [[1.4, 0.4], [1.9, 0.4], [1.9, 1.6], [1.4, 1.6]]
            told = convert_it(underfoot=True, blocks=[stop]); walk = (Path(scratch) / 'ek_x.pwk').read_text()
            self.assertEqual((told['walkBlocks'], told['underfoot']), (1, True)); self.assertIn('ek_x_wg', walk); self.assertIn('  verts 8\n', walk); self.assertIn('1.40000 0.40000', walk)
            with self.assertRaisesRegex(ValueError, 'leave 2 of its corners under head height outside them'):
                convert_it(underfoot=True, blocks=[[[0, 0], [0.5, 0], [0.5, 0.5]]])
            # A plain post has no corner between the knee and head height, and stands there all the same (review of PR 318, 2026-12-24).
            post = np.array([[1.5, 0.5, 0.2], [1.5, 0.5, 5.0], [1.7, 0.5, 5.0]]); found = convert.standing_in(post, [[0, 1, 2]], convert.UNDERFOOT_MOST, convert.OVERHEAD)
            self.assertEqual(sorted(found[:, 2].round(6)), [convert.UNDERFOOT_MOST] * 2 + [convert.OVERHEAD] * 2); self.assertEqual(len(convert.outside(found, [stop])), 0)
            self.assertEqual(len(convert.standing_in(post, [[0, 1, 2]], 5.5, 6.0)), 0)
            corners, kept = np.asarray(made['vertices']), made['faces']; made['vertices'] = np.vstack([slab[:1], post]); made['faces'] = np.array([[1, 2, 3]])
            convert_it(underfoot=True, blocks=[stop])
            with self.assertRaisesRegex(ValueError, 'under head height outside them'):
                convert_it(underfoot=True, blocks=[[[0, 0], [0.5, 0], [0.5, 0.5]]])
            made['vertices'], made['faces'] = corners, kept
        # A group draws no fire: a model with one is no part of a group, where it would stand cold.
        yard = {'source': 'meshy/y', 'height': 5.0, 'measuredAt': 5.0, 'tiles': {**group, 'parts': [{'model': 'ek_x', 'at': [0, 0, 0]}]}}
        path.write_text(json.dumps({'models': {'ek_x': good, 'ek_y': yard}}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'A part of ek_y has a fire'):
            convert.load_models(path)

    def test_a_bed_of_embers_is_a_mound_with_a_picture_of_its_own_that_glows(self):
        beds = convert.ember_beds([{'at': [0, 0, 0.8], 'radius': 0.3}, {'part': 'second', 'at': [2, 0, 0.5], 'radius': 0.1}])
        points, faces = beds['vertices'], beds['faces']; each = 1 + convert.EMBER_SIDES * convert.EMBER_RINGS
        self.assertEqual(len(points), 2 * each); self.assertEqual(len(faces), 2 * convert.EMBER_SIDES * (2 * convert.EMBER_RINGS - 1))
        across = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
        self.assertTrue((across[:, 2] > 0).all())  # every face is seen from above
        first = points[:each]; rim = first[-convert.EMBER_SIDES:]
        np.testing.assert_allclose(np.linalg.norm(rim[:, :2], axis=1), 0.3); np.testing.assert_allclose(rim[:, 2], 0.8)  # the rim lies level where it was stated
        self.assertAlmostEqual(float(first[0, 2]), 0.8 + 0.3 * convert.EMBER_RISE); self.assertGreater(float(np.ptp(first[1:1 + convert.EMBER_SIDES, 2])), 0.005)  # a mound of lumps, no plate
        self.assertTrue((beds['uvs'] >= 0).all() and (beds['uvs'] <= 1).all())
        np.testing.assert_array_equal(convert.ember_beds([{'at': [0, 0, 0.8], 'radius': 0.3}])['vertices'], first)  # built again, the same bed
        # Its picture: mostly dark lumps, the fire between them, and no one colour over it all.
        picture = np.asarray(convert.ember_picture(64), float) / 255; bright = picture.max(-1)
        self.assertEqual(picture.shape, (64, 64, 3)); self.assertGreater(float((bright < 0.3).mean()), 0.25); self.assertGreater(float((bright > 0.8).mean()), 0.05)
        hot = picture[bright > 0.8]; self.assertTrue((hot[:, 0] > hot[:, 2] + 0.3).all())  # what is bright is fire, not ash
        np.testing.assert_array_equal(np.asarray(convert.ember_picture(64)), (picture * 255).round().astype(np.uint8))
        # In the model it is a node that takes no light and shows its own picture.
        vertices = np.array([[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]], float); normals, uvs, quad = np.tile([0.0, -1.0, 0.0], (4, 1)), np.zeros((4, 2)), np.array([[0, 1, 2], [0, 2, 3]])
        text = convert.model_text('ek_x', vertices, normals, uvs, quad, embers=beds)
        self.assertIn(f'node trimesh ek_x_e0\n  parent ek_x\n  ambient 0 0 0\n  diffuse 0 0 0\n  specular 0 0 0\n  shininess 1\n  bitmap ek_x_e\n  render 1\n  shadow 0\n  verts {2 * each}\n', text)
        self.assertNotIn('ek_x_e', convert.model_text('ek_x', vertices, normals, uvs, quad)); self.assertIn('_e', convert.MAP_SUFFIXES)
        # The files: the picture and a material that puts it in the glow slot.
        made = {'illumination': None, 'card': None, 'embers': beds}
        with tempfile.TemporaryDirectory() as scratch:
            from unittest import mock
            with mock.patch.object(convert, 'textures', return_value=[]), mock.patch.object(convert, '_compress', side_effect=lambda image, path, *more, **said: path) as packed:
                files = convert.skin('ek_x', {}, Path(scratch), None, made)
            self.assertEqual([path.name for path in files], ['ek_x_e.dds']); self.assertEqual(packed.call_args.args[0].size, (convert.EMBER_PICTURE,) * 2)
            self.assertEqual((Path(scratch) / 'ek_x_e.mtr').read_text().splitlines()[2:], ['texture0 ek_x_e', 'texture1 null', 'texture2 null', 'texture3 null', 'texture4 null', 'texture5 ek_x_e'])
        # Stated on a placeable, on the finished model; a group draws none.
        placed = {'label': 'X', 'sound': 28, 'light': None}; good = {'source': 'meshy/x', 'height': 1.0, 'measuredAt': 1.0, 'embers': [{'at': [0, 0, 0.8], 'radius': 0.3}], 'placeable': placed}
        path = self.root / 'set.json'; write = lambda models: path.write_text(json.dumps({'models': models}), encoding='utf-8')
        write({'ek_x': good}); self.assertEqual(convert.load_models(path)['ek_x']['embers'][0]['radius'], 0.3)
        self.assertIn('embers', convert.RETOUCHING); self.assertIn('embers', convert.MEASURED)
        # A prop a script reaches is placed not static, and its blueprint made so: one with lit parts, and one with a fire.
        self.assertEqual([convert.scripted(one) for one in (good, {**good, 'fire': [{'at': [0, 0, 0.9], 'width': 0.4}]}, {**good, 'lit': [{'box': [[0, 0, 0], [1, 1, 1]]}]})], [False, True, True])
        self.assertTrue(convert.scripted({**good, 'placeable': {'label': 'Lamp', 'light': {'colour': 3, 'at': [0, 0, 1]}}}))  # a cast light is put out by the model's animation, which reaches no static object (review of PR 275)
        self.assertFalse(convert.scripted({**good, 'placeable': {'label': 'Bin'}}))
        self.assertIsNone(convert.place({'vertices': np.zeros((3, 3)), 'normals': np.zeros((3, 3)), 'placed': object()}, [1, 2, 0])['placed'])  # a map of where it stood is not carried along
        group = {'ground': 'pavement', 'group': 'G', 'label': 'G', 'sets': {'dgt04': 'Concrete'}}
        for change, said in (({'embers': [{'at': [0, 0, 0.8]}]}, 'A bed of embers is'), ({'embers': [{'at': [0, 0, 0.8], 'radius': 0.7}]}, 'its lumps grow with it'),
                             ({'placeable': {'label': 'X', 'sound': 28}}, 'says whether it lights what stands round it'),
                             ({'placeable': None}, 'for a placeable only'), ({'measuredAt': None}, 'says how it stood')):
            write({'ek_x': {key: value for key, value in {**good, **change}.items() if value is not None}})
            with self.assertRaisesRegex(ValueError, said):
                convert.load_models(path)
        write({'ek_x': good, 'ek_y': {'source': 'meshy/y', 'height': 5.0, 'measuredAt': 5.0, 'tiles': {**group, 'parts': [{'model': 'ek_x', 'at': [0, 0, 0]}]}}})
        with self.assertRaisesRegex(ValueError, 'A part of ek_y has a bed of embers'):
            convert.load_models(path)
        # A fire barrel with no lit parts: the script swaps no picture of it.
        self.assertEqual(convert.lights_script('ek_x', 'oFire', on=False, light=True, fire=True, glow=False), 'AssignCommand(oFire,PlayAnimation(ANIMATION_PLACEABLE_DEACTIVATE));')
        # A cast light alone is switched the same way: it is a node of the model, which `SetPlaceableIllumination` does not reach (client, 2026-12-16).
        self.assertEqual(convert.lights_script('ek_x', 'oLamp', on=True, light=True, glow=False), 'AssignCommand(oLamp,PlayAnimation(ANIMATION_PLACEABLE_ACTIVATE));')
        self.assertNotIn('PlayAnimation', convert.lights_script('ek_x', 'oSign', on=False))

    def test_a_model_with_a_fire_is_compiled_whole_and_its_meshes_checked_without_it(self):
        from unittest import mock
        from tools.armorkit import export, toolchain
        plain = 'newmodel ek_x\nbeginmodelgeom ek_x\nnode trimesh ek_x_m\n  faces 2\n    0 1 2 1 0 1 2 1\n    0 2 3 1 0 2 3 1\nendnode\n'
        end = 'endmodelgeom ek_x\n' + '\n'.join(convert.fire_anim_lines('ek_x', 1)) + '\ndonemodel ek_x\n'; bare = 'endmodelgeom ek_x\ndonemodel ek_x\n'; fire = '\n'.join(convert.fire_lines('ek_x', 0, {'at': [0, 0, 1], 'width': 0.5})) + '\n'
        source = self.root / 'source' / 'ek_x.mdl'; source.parent.mkdir(); output = self.root / 'compiled'; twins, back = [], {}

        def run(said, **_):
            if said[1] == 'compile':
                Path(said[-1]).write_bytes(b'\0\0\0\0binary')
            else:
                Path(said[-1]).write_text(back['text'], encoding='cp1252')
            return mock.Mock(returncode=0, stdout='', stderr='')
        with mock.patch.object(export, 'compile_models', side_effect=lambda paths, folder: twins.append(Path(paths[0]).read_text(encoding='cp1252')) or ['checked']), \
                mock.patch.object(toolchain, 'cleanmodels', return_value={'path': 'cleanmodels'}), mock.patch.object(convert.subprocess, 'run', side_effect=run) as ran:
            source.write_text(plain + bare, encoding='cp1252', newline='\n')
            self.assertEqual(convert.compile_placeable(source, output), ['checked']); self.assertFalse(ran.called)  # no fire: the usual compile
            source.write_text(plain + fire + end, encoding='cp1252', newline='\n'); back['text'] = plain + fire + end
            self.assertEqual(convert.compile_placeable(source, output), [output / 'ek_x.mdl'])
            self.assertEqual(twins[-1], plain + bare)  # the twin that is read back has its meshes, no emitter and no animation of one
            back['text'] = plain + fire + bare  # a compile that lost the animations
            with self.assertRaisesRegex(ValueError, 'without all of the animations'):
                convert.compile_placeable(source, output)
            back['text'] = plain + end.replace('newanim', '  newanim')  # a compile that lost the fire (a decompiled model's lines are indented)
            with self.assertRaisesRegex(ValueError, 'a model of 0 fires, 0 lights and 2 faces, not its 1, 0 and 2'):
                convert.compile_placeable(source, output)
            back['text'] = plain + fire + re.sub(r'(?ms)^  node emitter .*?^  endnode\n', '', end, count=1)  # four animations still, one of which no longer keys the fire (review of PR 275)
            with self.assertRaisesRegex(ValueError, 'animations do not all key its fires'):
                convert.compile_placeable(source, output)
            back['text'] = plain.replace('faces 2', 'faces 1') + fire + end  # or a face
            with self.assertRaisesRegex(ValueError, 'a model of 1 fires, 0 lights and 1 faces, not its 1, 0 and 2'):
                convert.compile_placeable(source, output)
            # A cast light is a node the read-back does not know either: the twin goes without it, and the model must keep it and its keys.
            lamp = {'colour': 1, 'at': [0, 0, 1]}; lit = convert.relit(plain + bare, 'ek_x', lamp); source.write_text(lit, encoding='cp1252', newline='\n'); back['text'] = lit
            self.assertEqual(convert.compile_placeable(source, output), [output / 'ek_x.mdl']); self.assertEqual(twins[-1], plain + bare)
            back['text'] = plain + bare  # a compile that lost the light and its animations
            with self.assertRaisesRegex(ValueError, 'without all of the animations'):
                convert.compile_placeable(source, output)
            back['text'] = re.sub(r'(?ms)^node light .*?^endnode\n', '', lit, count=1)  # or the node alone
            with self.assertRaisesRegex(ValueError, 'a model of 0 fires, 0 lights and 2 faces, not its 0, 1 and 2'):
                convert.compile_placeable(source, output)
            back['text'] = re.sub(r'(?ms)^  node light .*?^  endnode\n', '', lit, count=1)  # or its keys in one animation
            with self.assertRaisesRegex(ValueError, 'do not all key its light'):
                convert.compile_placeable(source, output)
            both = convert.relit(plain + fire + end, 'ek_x', lamp); source.write_text(both, encoding='cp1252', newline='\n'); back['text'] = both  # a fire barrel: one set of animations keys both
            self.assertEqual(convert.compile_placeable(source, output), [output / 'ek_x.mdl']); self.assertEqual(both.count('newanim'), 4); self.assertEqual(twins[-1], plain + bare)
            self.assertEqual(both, plain + fire + '\n'.join(convert.light_lines('ek_x', lamp)) + '\nendmodelgeom ek_x\n' + '\n'.join(convert.fire_anim_lines('ek_x', 1, lamp)) + '\ndonemodel ek_x\n')

    def test_a_floor_marking_that_came_back_a_wedge_is_laid_flat(self):
        """The Ghost Riders parking pad: thick at its back, thin at its front, with wheel stops standing on it."""
        slope = lambda x, y: 0.35 + 0.25 * y  # the wedge's top, 0.1 at the front and 0.6 at the back
        top = [[x, y, slope(x, y)] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; under = [[x, y, 0.0] for x, y, _ in top]
        stop = [[x, y, slope(x, y) + 0.05] for x, y in ((-0.5, 0.7), (0.5, 0.7), (0.5, 0.9), (-0.5, 0.9))]
        points = np.array(top + under + stop, float)
        faces = np.array([[0, 1, 2], [0, 2, 3], [4, 6, 5], [4, 7, 6], [0, 4, 5], [0, 5, 1], [8, 9, 10], [8, 10, 11]])
        flat, normals = convert.levelled(points, faces, 0.03)
        np.testing.assert_allclose(flat[:4, 2], 0.03, atol=1e-6); np.testing.assert_allclose(flat[4:8, 2], 0.0, atol=1e-9)
        np.testing.assert_allclose(flat[8:, 2], 0.08, atol=1e-6)  # what stood proud of the top still does, by as much
        np.testing.assert_allclose(flat[:, :2], points[:, :2]); np.testing.assert_allclose(normals[8:], [[0, 0, 1]] * 4, atol=1e-6)
        np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1.0, atol=1e-6)
        for thickness in (0, -0.1, convert.LEVEL_MOST + 0.1):
            with self.assertRaisesRegex(ValueError, 'levelled floor marking'):
                convert.levelled(points, faces, thickness)
        with self.assertRaisesRegex(ValueError, 'no face looking up'):
            convert.levelled(points, faces[2:4], 0.03)
        path = self.root / 'set.json'; pad = {'source': 'meshy/x', 'height': 0.6, 'level': 0.03, 'underfoot': True, 'placeable': {'label': 'X', 'sound': 28}}
        path.write_text(json.dumps({'models': {'ek_x': pad}}), encoding='utf-8'); self.assertEqual(convert.load_models(path)['ek_x']['level'], 0.03)
        for change in ({'level': 0}, {'level': 1.0}, {'level': 0.03, 'lift': 1.0}):
            path.write_text(json.dumps({'models': {'ek_x': {**pad, **change}}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'level is the thickness'):
                convert.load_models(path)
        # Boxes are measured on the model as levelled: a set that states any says so.
        path.write_text(json.dumps({'models': {'ek_x': {**pad, 'measuredAt': 0.6, 'paint': [{'box': [[0, 0, 0], [1, 1, 0.1]], 'colour': [1, 2, 3]}]}}}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'measure them again'):
            convert.load_models(path)

    def test_a_door_sized_panel_drawn_in_one_flat_colour_is_found_with_its_repair(self):
        """The Ghost Riders garage's roller door came back a flat dark blue with its slats lost (user, 2026-11-15)."""
        from PIL import Image
        vertices = np.array([[-2, 0, 0], [2, 0, 0], [2, 0, 3], [-2, 0, 3]], float); faces = np.array([[0, 2, 1], [0, 3, 2]])  # a wall 4 by 3 metres facing front
        uvs = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float); size = 256
        wall = np.random.default_rng(0).uniform(0.3, 0.7, (size, size)); door = wall.copy()
        door[:int(size * 0.8), int(size * 0.2):int(size * 0.8)] = 0.2  # rows run up the wall: 2.4 metres wide and tall, from the ground
        picture = lambda values: Image.fromarray((np.repeat(values[..., None], 3, -1) * 255).round().astype(np.uint8))
        self.assertEqual(convert.blank_panels(vertices, uvs, faces, picture(wall), size=size), [])  # a weathered wall is no blank panel
        found = convert.blank_panels(vertices, uvs, faces, picture(door), size=size)
        self.assertEqual(len(found), 1); one = found[0]; self.assertEqual(one['side'], 0); self.assertEqual(one['colour'], [51, 51, 51])
        np.testing.assert_allclose(one['box'], [[-1.2, -0.05, 0.0], [1.2, 0.05, 2.4]], atol=0.21); self.assertAlmostEqual(one['m2'], 5.8, delta=1.0)
        self.assertEqual(one['repair'], {'part': 'roller door', 'box': one['box'], 'radius': convert.BLANK_RADIUS, 'slats': convert.BLANK_SLATS})
        note, = convert.blank_notes('ek_x', found); self.assertIn('"slats": 0.12', note); self.assertIn('ek_x: a panel of', note)
        hatch = wall.copy(); hatch[:int(size * 0.3), int(size * 0.4):int(size * 0.6)] = 0.2  # too small to be a door
        high = wall.copy(); high[int(size * 0.5):, int(size * 0.2):int(size * 0.8)] = 0.2  # a blank sign board up the wall, not a door
        self.assertEqual(convert.blank_panels(vertices, uvs, faces, picture(hatch), size=size), [])
        self.assertEqual(convert.blank_panels(vertices, uvs, faces, picture(high), size=size), [])
        # The repair is a `smooth` entry `retouch` takes as it is, and a door so mended is told no more.
        mended, _, _ = convert.retouch(picture(door), vertices, uvs, faces, smooth=[one['repair']], size=size)
        self.assertLess(np.asarray(mended, float)[:int(size * 0.8), int(size * 0.2):int(size * 0.8)].std(), 30)
        self.assertGreater(np.asarray(mended, float)[10:int(size * 0.7), int(size * 0.3):int(size * 0.7)].std(), 1.0)  # joints are drawn
        made = {'vertices': vertices, 'uvs': uvs, 'faces': faces, 'colour': picture(door)}
        self.assertEqual(len(convert.shipped_blank_panels(made, {})), 1)
        self.assertEqual(convert.shipped_blank_panels(made, {}, [one['repair']]), [])
        self.assertEqual(len(convert.shipped_blank_panels(made, {}, [{**one['repair'], 'box': [[5, 5, 0], [6, 6, 1]]}])), 1)  # a repair elsewhere mends nothing here
        self.assertEqual(convert.shipped_blank_panels({**made, 'colour': None}, {}), [])  # no picture to read
        # The map of places the lit parts were found by serves where it is the size read at, and is not made again.
        from unittest import mock
        from . import glow
        with mock.patch.object(convert, 'BLANK_SIZE', size):
            ready = glow.position_map(vertices, uvs, faces, size, facing=True); small = glow.position_map(vertices, uvs, faces, size // 2, facing=True)
            with mock.patch.object(glow, 'position_map', wraps=glow.position_map) as mapped:
                self.assertEqual(convert.shipped_blank_panels({**made, 'placed': ready}, {}), found); self.assertEqual(mapped.call_count, 0)
                self.assertEqual(convert.shipped_blank_panels({**made, 'placed': small}, {}), found); self.assertEqual(mapped.call_count, 1)  # a map of another size is not read by
                self.assertEqual(convert.shipped_blank_panels({**made, 'placed': None}, {}), found); self.assertEqual(mapped.call_count, 2)
                # A tile group's models are read one by one, those with a panel told, and each map let go when it is read by.
                door_model, wall_model = {**made, 'placed': ready}, {**made, 'colour': picture(wall), 'placed': ready}
                self.assertEqual(convert.blank_panels_of({'ek_a': (door_model, {}), 'ek_b': (wall_model, {}), 'ek_c': ({**made, 'placed': ready}, {})},
                                                         {'ek_a': {}, 'ek_b': {}, 'ek_c': {'smooth': [one['repair']]}}), {'ek_a': found})
                self.assertIsNone(door_model['placed']); self.assertIsNone(wall_model['placed']); self.assertEqual(mapped.call_count, 2)
        # A thin door drawn blank on both faces is one door, told once.
        slab = np.vstack([vertices, vertices[::-1] + [0.0, -0.1, 0.0]]); both = np.array([[0, 2, 1], [0, 3, 2], [4, 6, 5], [4, 7, 6]])
        halves = np.array([[0, 0], [0.5, 0], [0.5, 1], [0, 1], [0.5, 1], [1, 1], [1, 0], [0.5, 0]], float)
        found = convert.blank_panels(slab, halves, both, picture(np.concatenate([door[:, ::2], door[:, ::2]], axis=1)), size=size)
        self.assertEqual(len(found), 1)


class WalkUnderTests(unittest.TestCase):
    """A placeable on legs is walked under between them (user, 2026-11-15: the gantry crane shut the track it spans)."""

    @staticmethod
    def boxes(*spans):
        points, faces = [], []
        for (x0, y0, z0), (x1, y1, z1) in spans:
            first = len(points); points += [[x, y, z] for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            faces += [[first + a, first + b, first + c] for a, b, c in ((0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5),
                                                                     (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7))]
        return np.array(points, float), np.array(faces)

    def test_a_set_states_where_a_model_that_bends_blocks_the_ground(self):
        """A bar's quarter round (review, 2026-12-08): one block on its footprint shut the floor inside its curve."""
        wedge = [[0, 0], [1, 0], [1, 1], [0.5, 0.5], [0, 1]]; corners = convert.hull(wedge)
        self.assertEqual(corners.tolist(), [[0, 0], [1, 0], [1, 1], [0, 1]])  # counter-clockwise, the point inside it dropped
        ell = [[[0, 0], [3, 0], [3, 1], [0, 1]], [[0, 1], [1, 1], [1, 3], [0, 3]]]; polygons = [convert.hull(one) for one in ell]
        points = np.array([[0.5, 0.5, 0], [2.5, 0.5, 0], [0.5, 2.5, 0], [2.5, 2.5, 0], [1.02, 2.0, 0]])
        self.assertEqual(convert.outside(points, polygons).tolist(), [[2.5, 2.5], [1.02, 2.0]]); self.assertEqual(convert.outside(points, polygons, 0.03).tolist(), [[2.5, 2.5]])
        vertices = np.array([[0, 0, 0], [3, 0, 0], [3, 1, 0], [0, 3, 0], [1, 3, 2.0]], float)
        stated = convert.walk_text('ek_x', vertices, stated=polygons); one = convert.walk_text('ek_x', vertices)
        self.assertIn('  verts 16\n', stated); self.assertIn('  faces 20\n', stated); self.assertEqual(stated.count('node trimesh'), 1)  # a block each, as tall as the model
        self.assertNotEqual(stated, one); self.assertIn('    1.00000 3.00000 2.00000\n', stated)
        import tempfile
        placed = {'source': 'bar/x', 'height': 1.1, 'placeable': {'label': 'Bar', 'sound': 28}}; path = Path(tempfile.mkdtemp()) / 'set.json'
        given = lambda model: path.write_text(json.dumps({'models': {'ek_x': model}}), encoding='utf-8')
        given({**placed, 'blocks': ell, 'measuredAt': 1.1}); self.assertEqual(convert.load_models(path)['ek_x']['blocks'], ell)
        given({**placed, 'blocks': [[[0, 0], [1, 0], [2, 0], [2, 1], [0, 1]]], 'measuredAt': 1.1}); convert.load_models(path)  # a corner on a straight side is no dent
        self.assertTrue(convert.dented([[0, 0], [2, 0], [1, 0.5], [2, 2], [0, 2]])); self.assertFalse(convert.dented(ell[0]))
        given({**placed, 'blocks': ell})  # measured on the model: it says how it stood
        with self.assertRaisesRegex(ValueError, 'measuredAt'):
            convert.load_models(path)
        dented = [[0, 0], [3, 0], [3, 1], [1, 1], [1, 3], [0, 3]]  # the two as one polygon: its hull shuts the floor it bends round
        for wrong in ({**placed, 'blocks': []}, {**placed, 'blocks': [[[0, 0], [1, 0]]]}, {**placed, 'blocks': [[[0, 0], [1, 0], [2, 0]]]}, {**placed, 'blocks': [dented]},
                      {**placed, 'blocks': [[[0, 0], [1, 0], [1]]]}, {**placed, 'blocks': [[[0, 0], [1, 0], [1, 'a']]]}, {**placed, 'blocks': [[0, 0, 1]]}, {**placed, 'blocks': ell, 'walkUnder': True},
                      {'source': 'bar/x', 'height': 1.1, 'blocks': ell}):
            given({**wrong, 'measuredAt': 1.1})
            with self.assertRaisesRegex(ValueError, 'blocks are convex polygons|walkUnder is true|underfoot is true'):
                convert.load_models(path)
        self.assertIn('blocks', convert.MEASURED); self.assertNotIn('blocks', convert.RETOUCHING)
        group = {'source': 'meshy/g', 'height': 3.0, 'measuredAt': 3.0, 'tiles': {'ground': 'pavement', 'group': 'G', 'label': 'G', 'sets': {'dgt04': 'Concrete'}, 'parts': [{'model': 'ek_x', 'at': [0, 0, 0]}]}}
        path.write_text(json.dumps({'models': {'ek_x': {**placed, 'blocks': ell, 'measuredAt': 1.1}, 'ek_g': group}}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'A part of ek_g states blocks'):  # a group blocks what stands in it by its footprint
            convert.load_models(path)

    def test_each_part_that_stands_under_head_height_is_a_block_of_its_own(self):
        vertices, faces = self.boxes(((-5, -1, 0), (-4, 1, 6)), ((4, -1, 0), (5, 1, 6)), ((-5, -1, 5.5), (5, 1, 6)))  # two legs and the beam they carry
        parts = convert.standing(vertices, faces); self.assertEqual(len(parts), 2)
        self.assertEqual(sorted(round(float(part[:, 0].mean())) for part in parts), [-4, 4])  # a leg each: -4.5 and 4.5
        self.assertTrue(all(part[:, 2].max() < convert.OVERHEAD for part in parts))
        one = convert.walk_text('ek_x', vertices); two = convert.walk_text('ek_x', vertices, blocks=parts)
        self.assertIn('  verts 8\n', one); self.assertIn('  faces 10\n', one)  # one block on the whole footprint
        self.assertIn('  verts 16\n', two); self.assertIn('  faces 20\n', two); self.assertEqual(two.count('node trimesh'), 1)
        xs = [float(line.split()[0]) for line in two.split('  faces')[0].splitlines() if line.startswith('    ')]
        self.assertTrue(all(abs(x) >= 3.9 for x in xs))  # nothing stands between the legs
        self.assertEqual(one, convert.walk_text('ek_x', vertices, blocks=[vertices]))
        # Legs nearer than a character is wide are one block; a thing hung clear of the ground has no parts.
        self.assertEqual(len(convert.standing(*self.boxes(((-0.5, -1, 0), (-0.1, 1, 3)), ((0.1, -1, 0), (0.5, 1, 3))))), 1)
        # Ground the gap wide and more stays open wherever the model lies on the cells it is read by (found in review).
        for shift in (0.0, 0.07, 0.15, 0.31, 0.44, 0.59):
            posts = self.boxes(((-0.5 + shift, -1, 0), (-0.4 + shift, 1, 3)), ((0.4 + shift, -1 + shift, 0), (0.5 + shift, 1 + shift, 3)))  # 0.8 m apart
            self.assertEqual(len(convert.standing(*posts)), 2, shift)
            corner = self.boxes(((shift, shift, 0), (shift + 1, shift + 1, 3)), ((shift + 1.5, shift + 1.5, 0), (shift + 2.5, shift + 2.5, 3)))  # 0.71 m, corner to corner
            self.assertEqual(len(convert.standing(*corner)), 2, shift)
        with self.assertRaisesRegex(ValueError, 'Nothing of the model stands under head height'):
            convert.standing(*self.boxes(((-1, -1, 3), (1, 1, 4))))

    def test_walk_under_is_stated_on_a_placeable_that_is_no_group_and_not_underfoot(self):
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / 'set.json'; crane = {'source': 'meshy/x', 'height': 12.0, 'walkUnder': True, 'placeable': {'label': 'X', 'sound': 28}}
            path.write_text(json.dumps({'models': {'ek_x': crane}}), encoding='utf-8'); self.assertIs(convert.load_models(path)['ek_x']['walkUnder'], True)
            for change in ({'walkUnder': False}, {'placeable': None}, {'underfoot': True}, {'lift': 1.9}):  # a drone hung at 1.9 m shut the floor below it (review, 2026-12-22)
                path.write_text(json.dumps({'models': {'ek_x': {key: value for key, value in {**crane, **change}.items() if value is not None}}}), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'walkUnder is true'):
                    convert.load_models(path)

if __name__ == '__main__':
    unittest.main()
