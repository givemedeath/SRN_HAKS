import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image, ImageDraw

from tools.envkit import blocks, shapes

RED, GREEN, BLUE, YELLOW = (200, 40, 40), (40, 200, 40), (40, 40, 200), (200, 200, 40)
WHOLE = {'front': [0, 0, 1, 1], 'depth': [0, 1]}
OCTAGON = [[0.293, 0], [0.707, 0], [1, 0.293], [1, 0.707], [0.707, 1], [0.293, 1], [0, 0.707], [0, 0.293]]
ARCH = [[0, 0], [1, 0], [1, 1], [0.8, 1], [0.8, 0.4], [0.65, 0.25], [0.35, 0.25], [0.2, 0.4], [0.2, 1], [0, 1]]
STEPS = [[0, 1], [0, 0.75], [0.25, 0.75], [0.25, 0.5], [0.5, 0.5], [0.5, 0.25], [0.75, 0.25], [0.75, 0], [1, 0], [1, 1]]


def prop(*stated, size=(1, 1, 1), **keys):
    return {'shape': 'blocks', 'size': list(size), 'front': {'reference': 'front.png'}, 'blocks': list(stated), **keys}


def stripes(*colours, upright=True, size=(600, 600)):
    """An elevation of as many equal bands as colours, side by side or one over the other, on white ground."""
    image = Image.new('RGB', (size[0] + 100, size[1] + 100), 'white'); draw = ImageDraw.Draw(image); count = len(colours)
    for index, colour in enumerate(colours):
        a, b = index / count, (index + 1) / count
        draw.rectangle([50 + a * size[0], 50, 49 + b * size[0], 49 + size[1]] if upright else [50, 50 + a * size[1], 49 + size[0], 49 + b * size[1]], fill=colour)
    return image


class Painted:
    """A built prop one can look at: the colour met by a line of sight."""

    def __init__(self, spec, **pictures):
        blocks.check('it', spec); self.colour = blocks.maps(spec, pictures, 'it')['base_color']; self.vertices, _, self.uvs, self.faces = blocks.mesh(spec)

    def look(self, eye, towards):
        """The name of the colour a line from `eye` towards a point meets first: red, green, blue or yellow."""
        eye = np.asarray(eye, float); way = np.asarray(towards, float) - eye; near, found = np.inf, None
        for face in self.faces:
            a, b, c = self.vertices[face]; matrix = np.array([b - a, c - a, -way]).T
            if abs(np.linalg.det(matrix)) < 1e-12:
                continue
            s, t, far = np.linalg.solve(matrix, eye - a)
            if s >= -1e-9 and t >= -1e-9 and s + t <= 1 + 1e-9 and 0 < far < near:
                near, found = far, self.uvs[face[0]] * (1 - s - t) + self.uvs[face[1]] * s + self.uvs[face[2]] * t
        x, y = (found * blocks.SIZE).astype(int); r, g, b = self.colour[min(y, blocks.SIZE - 1), min(x, blocks.SIZE - 1)] > 0.45
        return {(True, False, False): 'red', (False, True, False): 'green', (False, False, True): 'blue', (True, True, False): 'yellow'}.get((r, g, b))


class ShapesTests(unittest.TestCase):
    def test_every_shape_is_closed_and_looks_outward(self):
        pipe = lambda *path, **keys: {'pipe': [list(one) for one in path], 'thick': 0.1, **keys}; ring = [(0.1, 0.1, 0.5), (0.9, 0.1, 0.5), (0.9, 0.9, 0.5), (0.1, 0.9, 0.5)]; twenty_four = 12 / np.pi * np.sin(np.pi / 12)
        eight = 1 - 2 * 0.293 ** 2
        for block, volume in (({**WHOLE, 'taper': [1, 1]}, 1.0), ({**WHOLE, 'outline': {'seen': 'top', 'points': OCTAGON}}, eight), ({**WHOLE, 'outline': {'seen': 'side', 'points': STEPS}}, 0.625),
                              ({**WHOLE, 'outline': {'seen': 'front', 'points': ARCH}}, 1 - 0.6 * 0.6 - 0.15 * 0.45), ({**WHOLE, 'outline': {'seen': 'front', 'points': ARCH[::-1]}}, 1 - 0.6 * 0.6 - 0.15 * 0.45),
                              ({**WHOLE, 'taper': [0, 1]}, 1 / 3), ({**WHOLE, 'taper': [[1, 0], 1]}, 1 / 2), ({**WHOLE, 'round': 'upright'}, np.pi / 4 * twenty_four), ({**WHOLE, 'round': 'across'}, np.pi / 4 * twenty_four),
                              ({**WHOLE, 'round': 'deep'}, np.pi / 4 * twenty_four), ({**WHOLE, 'round': 'upright', 'rings': [[0, 0], [0.5, 1], [0.5, 0.5], [1, 0.5]]}, np.pi / 4 * twenty_four * (0.5 / 3 + 0.125)),
                              *(({**WHOLE, 'round': way, 'rings': [[0, 0.5, [-0.5, 0.5]], [1, 0.5, [0.5, -0.2]]]}, np.pi / 16 * twenty_four) for way in ('upright', 'across', 'deep')),
                              (pipe((0.1, 0.5, 0.5), (0.9, 0.5, 0.5)), None), (pipe((0.1, 0.9, 0.5), (0.1, 0.2, 0.5), (0.9, 0.2, 0.5), (0.9, 0.2, 0.9)), None), (pipe((0.1, 0.9, 0.5), (0.1, 0.2, 0.5), (0.9, 0.2, 0.5), bend=0), None),
                              (pipe(*ring, closed=True), None), (pipe(*ring, closed=True, bend=0), None), (pipe((0.1, 0.1, 0.2), (0.9, 0.1, 0.2), (0.9, 0.9, 0.5), (0.1, 0.9, 0.8), closed=True), None)):
            with self.subTest(block=str(block)[:120]):
                spec = prop(block, hung=True); blocks.check('it', spec); vertices, normals, uvs, faces = blocks.mesh(spec); edges = Counter(); name = lambda index: tuple(np.round(vertices[index], 5) + 0.0)
                a, b, c = (vertices[faces[:, corner]] for corner in range(3))
                self.assertTrue((np.einsum('ij,ij->i', np.cross(b - a, c - a), normals[faces].mean(1)) > 0).all())  # wound the way it looks
                for face in faces:
                    edges.update((name(face[corner]), name(face[(corner + 1) % 3])) for corner in range(3))
                self.assertFalse([edge for edge, count in edges.items() if edges.get(edge[::-1]) != count])  # and every edge is met by its neighbour's
                found = np.einsum('ij,ij->i', a, np.cross(b, c)).sum() / 6; self.assertGreater(found, 0)
                if volume is not None:
                    self.assertAlmostEqual(found, volume, places=3)
                self.assertTrue((uvs >= 0).all() and (uvs <= 1).all()); self.assertTrue(np.allclose(np.linalg.norm(normals, axis=1), 1))

    def test_a_face_that_slopes_is_painted_by_the_elevation_it_looks_at(self):
        spec = prop({**WHOLE, 'outline': {'seen': 'top', 'points': OCTAGON}, 'rear': 'same'}, side={'reference': 'side.png'})
        made = Painted(spec, front=stripes(RED, GREEN, BLUE), side=stripes(YELLOW))
        self.assertEqual(made.look((0, 3, 0.5), (0, 0, 0.5)), 'green')
        self.assertEqual(made.look((3, 3, 0.5), (0, 0, 0.5)), 'red')  # the viewer's left is +x: the corner face takes the front's own left
        self.assertEqual(made.look((-3, 3, 0.5), (0, 0, 0.5)), 'blue'); self.assertEqual(made.look((3, 0, 0.5), (0, 0, 0.5)), 'yellow')
        self.assertEqual(made.look((-3, -3, 0.5), (0, 0, 0.5)), 'red')  # the same again behind, read the right way round

    def test_a_tapered_block_takes_its_slopes_from_the_top_where_it_is_drawn(self):
        roof = {**WHOLE, 'taper': [[1, 0], 1]}
        spec = prop(roof, size=(1, 1, 0.5), top={'reference': 'top.png'}); made = Painted(spec, front=stripes(BLUE, size=(600, 300)), top=stripes(YELLOW, GREEN, upright=False))
        self.assertEqual((made.look((0, 1, 3), (0, 0.3, 0.2)), made.look((0, -1, 3), (0, -0.3, 0.2))), ('green', 'yellow'))  # the front is at the top view's foot
        made = Painted(prop(roof, size=(1, 1, 0.5)), front=stripes(BLUE, size=(600, 300))); self.assertEqual(made.look((0, 1, 3), (0, 0.3, 0.2)), 'blue')  # with no top view the front shows them

    def test_an_undrawn_top_takes_the_colour_of_the_sides(self):
        ramp = {**WHOLE, 'outline': {'seen': 'side', 'points': [[0, 0.3], [0.3, 0], [1, 0], [1, 1], [0, 1]]}}
        made = Painted(prop(ramp, side={'reference': 'side.png'}), front=stripes(BLUE), side=stripes(RED)); self.assertEqual(made.look((0, -0.2, 3), (0, -0.2, 0)), 'red')
        made = Painted(prop({**WHOLE, 'round': 'upright'}), front=stripes(GREEN)); self.assertEqual(made.look((0, 0, 3), (0, 0, 0)), 'green')

    def test_a_turned_solid_shows_its_front_the_right_way_round_from_every_side(self):
        made = Painted(prop({**WHOLE, 'round': 'upright'}), front=stripes(RED, BLUE))
        for eye, left in (((0, 3, 0), (1, 0, 0)), ((-3, 0, 0), (0, 1, 0)), ((0, -3, 0), (-1, 0, 0)), ((3, 0, 0), (0, -1, 0))):
            eye, left = np.array(eye, float) + [0, 0, 0.5], np.array(left, float) * 0.2
            self.assertEqual((made.look(eye + left, left + [0, 0, 0.5]), made.look(eye - left, -left + [0, 0, 0.5])), ('red', 'blue'))
        for rear, behind in (({}, ('red', 'blue')), ({'rear': 'same'}, ('blue', 'red'))):  # one that lies across carries on over its top, or is lettered again behind
            made = Painted(prop({**WHOLE, 'round': 'across', **rear}), front=stripes(RED, BLUE)); self.assertEqual((made.look((0.3, 0, 3), (0.3, 0, 0)), made.look((-0.3, 0, 3), (-0.3, 0, 0))), ('red', 'blue'))
            self.assertEqual((made.look((0.3, -3, 0.5), (0.3, 0, 0.5)), made.look((-0.3, -3, 0.5), (-0.3, 0, 0.5))), behind)
        made = Painted(prop({**WHOLE, 'round': 'deep'}), front=stripes(RED, BLUE)); self.assertEqual((made.look((0.3, 3, 0.5), (0.3, 0, 0.5)), made.look((3, 0, 0.5), (0, 0, 0.5)), made.look((-3, 0, 0.5), (0, 0, 0.5))), ('red', 'red', 'blue'))  # a disc's rim goes on from its face

    def test_the_light_a_drawing_gives_a_round_thing_is_taken_out(self):
        shade = np.interp(np.arange(700), [50, 200, 649], [0.9, 1.0, 0.35]); image = Image.fromarray((np.asarray(stripes(YELLOW), float) * np.where(np.arange(700) < 50, 1, np.where(np.arange(700) > 649, 1, shade))[None, :, None]).astype(np.uint8))
        spec = prop({**WHOLE, 'round': 'upright'}); drawing = shapes.Drawing(image, [(50, 50), (650, 50), (650, 650), (50, 650)], np.asarray(image.convert('L')) > 250)
        picture, opened, past = shapes.wrap(spec, spec['blocks'][0], {'front': drawing}, 400, 100); light = picture.mean(axis=(0, 2))
        self.assertLess(light.max() / light.min(), 1.35); self.assertIsNone(opened); self.assertLess(past, 0.05)

    def test_a_pipe_is_painted_along_its_run_all_round_it(self):
        front = Image.new('RGB', (700, 700), 'white'); draw = ImageDraw.Draw(front); draw.rectangle([50, 50, 649, 149], fill=GREEN); draw.rectangle([50, 150, 149, 649], fill=RED); draw.rectangle([549, 150, 649, 649], fill=BLUE)
        hoop = {'pipe': [[1 / 12, 1, 0.5], [1 / 12, 1 / 12, 0.5], [11 / 12, 1 / 12, 0.5], [11 / 12, 1, 0.5]], 'thick': 1 / 6 - 0.002, 'bend': 0.1}
        made = Painted(prop(hoop), front=front)
        for eye in ((0, 3), (0, -3)):  # behind, the pipe is where it stands: red is at +x from either side
            self.assertEqual([made.look((x, eye[1], z), (x, 0.0, z)) for x, z in ((5 / 12, 0.4), (0, 11 / 12), (-5 / 12, 0.4))], ['red', 'green', 'blue'])
        made = Painted(prop({**hoop, 'paint': [0.2, 0.02, 0.8, 0.14]}), front=front); self.assertEqual(made.look((5 / 12, 3, 0.4), (5 / 12, 0, 0.4)), 'green')  # its paint from elsewhere on the drawing
        upright = Image.new('RGB', (700, 700), 'white'); draw = ImageDraw.Draw(upright); draw.rectangle([50, 50, 649, 649], fill=RED); draw.rectangle([550, 50, 649, 349], fill=YELLOW); draw.rectangle([550, 350, 649, 649], fill=GREEN)
        made = Painted(prop({'pipe': [[0.1, 0.5, 0.5], [0.9, 0.5, 0.5]], 'thick': 0.1, 'paint': [0.84, 0, 1, 1]}), front=upright)  # a stretch drawn upright is laid along the pipe too, its top at the start
        self.assertEqual([made.look((x, 3, 0.5), (x, 0, 0.5)) for x in (0.3, -0.3)], ['yellow', 'green'])
        with self.assertRaisesRegex(ValueError, 'block 0 lies'):
            Painted(prop({'pipe': [[0.3, 0.5, 0.5], [0.7, 0.5, 0.5]], 'thick': 0.1}), front=front)  # drawn nowhere
        self.assertAlmostEqual(blocks.stands(prop(hoop))[0], 1.0, delta=0.01)

    def test_faces_that_curve_are_shaded_as_one_and_corners_are_not(self):
        around = lambda count: [[0.5 + 0.5 * np.cos(a) / np.cos(np.pi / count), 0.5 + 0.5 * np.sin(a) / np.cos(np.pi / count)] for a in 2 * np.pi * (np.arange(count) + 0.5) / count]
        for count, taper, soft in ((8, [1, 1], False), (8, [0.6, 1], False), (16, [1, 1], True)):  # a roof of eight sides keeps its hips though its faces meet gently
            points = np.array(around(count)); points = ((points - points.min(0)) / (points.max(0) - points.min(0))).clip(0, 1).tolist()
            faces = [face for face in shapes.outlined([1, 1, 1], {**WHOLE, 'outline': {'seen': 'top', 'points': points}, 'taper': taper}, prop(hung=True)) if len(face[1]) == 4]
            self.assertEqual(all(not np.allclose(normals[0], normals[1]) for _, _, normals in faces), soft); self.assertEqual(len(faces), count)

    def test_a_box_that_is_not_square_is_shaded_by_its_corners_in_metres(self):
        table = {'front': [0, 0, 1, 1], 'depth': [0, 1.2], 'outline': {'seen': 'top', 'points': [[0.135, 0], [0.865, 0], [1, 0.2], [1, 0.8], [0.865, 1], [0.135, 1], [0, 0.8], [0, 0.2]]}}  # its long sides turn by 32 degrees at a cut corner, its ends by 58
        for _, corners, normals in (face for face in shapes.outlined([2.8, 1.2, 0.8], table, prop(hung=True)) if len(face[1]) == 4):
            across = np.cross(corners[2] - corners[0], corners[3] - corners[1]); across /= np.linalg.norm(across)
            for corner, normal in zip(corners[:2], normals[:2]):  # an end's corners lie at x = 1.4
                even = abs(normal / np.linalg.norm(normal) @ across) > 0.9999; self.assertEqual(even, abs(abs(corner[0]) - 1.4) < 1e-6)

    def test_an_oval_that_narrows_is_shaded_square_to_its_faces(self):
        cone = {'front': [0, 0, 1, 1], 'depth': [0, 0.5], 'round': 'upright', 'rings': [[0, 0.2], [1, 1]], 'sides': 64}
        for corners, normals, _ in shapes.turned([2, 0.5, 1], cone, prop())[1]:
            across = np.cross(corners[2] - corners[0], corners[3] - corners[1]); middle = normals.mean(0)
            self.assertGreater(abs(across @ middle) / np.linalg.norm(across) / np.linalg.norm(middle), np.cos(np.radians(2)))

    def test_a_mitred_pipe_keeps_its_runs_straight(self):
        for corners, normals, _ in shapes.piped([1, 1, 1], {'pipe': [[0.1, 0.1, 0.5], [0.9, 0.1, 0.5], [0.9, 0.9, 0.5], [0.1, 0.9, 0.5]], 'thick': 0.05, 'bend': 0, 'closed': True}):
            way = (corners[1] + corners[2] - corners[0] - corners[3]); self.assertLess(np.abs(normals @ way / np.linalg.norm(way)).max(), 1e-9)  # its light does not turn towards the corner
        back = {'pipe': [[0.2, 0.5, 0.1], [0.5, 0.5, 0.1], [0.5, 0.5, 0.9]], 'thick': 0.1, 'bend': 0}
        made = Painted(prop(back, top={'reference': 'top.png'}), front=stripes(RED), top=stripes(BLUE)); self.assertEqual([made.look((0, y, 3), (0, y, 0.5)) for y in (0.3, 0.2, 0, -0.3)], ['blue'] * 4)  # all of the run that goes back is painted from above

    def test_a_solid_of_few_flats_is_as_high_as_it_is_built(self):
        for way in ('across', 'deep', 'upright'):
            for sides in (3, 5, 6, 10, 24):
                spec = prop({**WHOLE, 'round': way, 'sides': sides}); self.assertAlmostEqual(np.ptp(blocks.mesh(spec)[0][:, 2]), blocks.stands(spec)[0], places=3)
        self.assertEqual(blocks.stands(prop({**WHOLE, 'round': 'across', 'sides': 6})), (0.866, 0.067))

    def test_a_tall_label_on_a_round_solid_keeps_its_colour(self):
        shade = np.where((np.arange(700) < 50) | (np.arange(700) > 649), 1, np.interp(np.arange(700), [50, 200, 649], [0.9, 1.0, 0.45]))[None, :, None]; spec = prop({**WHOLE, 'round': 'upright'})
        for top, shaded in ((130, False), (130, True), (300, True)):
            image = stripes((70, 95, 80)); ImageDraw.Draw(image).rectangle([250, top, 449, 570], fill=(225, 225, 225))
            image = Image.fromarray((np.asarray(image, float) * (shade if shaded else 1)).astype(np.uint8)); drawing = shapes.Drawing(image, [(50, 50), (650, 50), (650, 650), (50, 650)], np.asarray(image.convert('L')) > 250)
            light = shapes.wrap(spec, spec['blocks'][0], {'front': drawing}, 1000, 320)[0].mean(axis=2)
            self.assertLess(light[12].max() / light[12].min(), 1.15); self.assertAlmostEqual(light[200, 0] / light[12, 0], 225 / (245 / 3), delta=0.2)  # no dark band over it, and as pale as it is drawn

    def test_a_side_drawn_darker_than_the_front_stays_darker(self):
        spec = prop({**WHOLE, 'round': 'upright'}); ground = np.pad(np.zeros((600, 600), bool), 50, constant_values=True)
        flat = lambda light: shapes.Drawing(stripes((light,) * 3), [(50, 50), (650, 50), (650, 650), (50, 650)], ground * 255)
        for front, side in ((200, 100), (180, 130), (60, 120)):
            light = shapes.wrap(spec, spec['blocks'][0], {'front': flat(front), 'side': flat(side)}, 1000, 100)[0].mean(axis=2)[50]
            self.assertTrue(np.allclose(light[[0, 250, 500, 750]] * 255, [front, side, front, side], atol=1))
        shade = np.where((np.arange(700) < 50) | (np.arange(700) > 649), 1, np.interp(np.arange(700), [50, 200, 649], [0.9, 1.0, 0.7])); lying = prop({**WHOLE, 'round': 'across'})  # a tank's front carries on over its top and down behind
        image = Image.fromarray((np.asarray(stripes((200,) * 3), float) * shade[:, None, None]).astype(np.uint8)); drawing = shapes.Drawing(image, [(50, 50), (650, 50), (650, 650), (50, 650)], ground * 255)
        light = shapes.wrap(lying, lying['blocks'][0], {'front': drawing}, 1000, 100)[0].mean(axis=2)[50]; self.assertLess(light.max() / light.min(), 1.1)

    def test_a_rod_of_a_few_pixels_is_painted(self):
        ground = np.pad(np.zeros((600, 600), bool), 50, constant_values=True); drawing = shapes.Drawing(stripes((90, 90, 90)), [(50, 50), (650, 50), (650, 650), (50, 650)], ground * 255)
        for way in ('upright', 'across', 'deep'):
            for drawn in ((), ('side',), ('top',), ('rear',), ('side', 'top', 'rear')):  # two pixels round show no front at all where the sides are drawn
                spec = prop({**WHOLE, 'round': way}, **{key: {'reference': key + '.png'} for key in drawn})
                for wide in range(2, 7):
                    with self.subTest(way=way, drawn=drawn, wide=wide):
                        self.assertTrue(np.allclose(shapes.wrap(spec, spec['blocks'][0], dict.fromkeys(('front', *drawn), drawing), wide, 2)[0] * 255, 90, atol=1)); self.assertEqual(shapes.wrap(spec, spec['blocks'][0], dict.fromkeys(('front', *drawn), drawing), wide, 2)[2], 0.0)

    def test_a_lopsided_shape_does_not_show_its_front_again_behind(self):
        for block, points in (({'outline': {'seen': 'front', 'points': [[0, 0], [0.3, 0], [0.3, 0.6], [1, 0.6], [1, 1], [0, 1]]}}, [[0, 0], [0.3, 0], [0.3, 0.6], [1, 0.6], [1, 1], [0, 1]]),
                              ({'round': 'across', 'rings': [[0, 1], [1, 0.05]]}, [[0, 0], [1, 0.475], [1, 0.525], [0, 1]])):
            picture = Image.new('RGB', (1100, 1100), 'white'); ImageDraw.Draw(picture).polygon([(50 + a * 999, 50 + b * 999) for a, b in points], fill=(60, 60, 160))
            with self.subTest(block=block):
                blocks.maps(prop({**WHOLE, **block}, hung=True), {'front': picture}, 'it')
                with self.assertRaisesRegex(ValueError, "front elevation's ground"):
                    blocks.maps(prop({**WHOLE, **block, 'rear': 'same'}, hung=True), {'front': picture}, 'it')

    def test_what_lies_on_the_ground_has_no_face_there(self):
        for block in ({**WHOLE, 'outline': {'seen': 'top', 'points': OCTAGON}}, {**WHOLE, 'outline': {'seen': 'side', 'points': STEPS}}, {**WHOLE, 'round': 'upright'}):
            down = lambda spec: sum(1 for face in blocks.mesh(spec)[3] if blocks.mesh(spec)[1][face[0]][2] < -0.99); self.assertEqual(down(prop(block)), 0); self.assertGreater(down(prop(block, hung=True)), 0)

    def test_a_turned_prop_has_no_mirrored_back(self):
        self.assertFalse(blocks.mirrored(prop({**WHOLE, 'round': 'upright'}))); self.assertTrue(blocks.mirrored(prop({**WHOLE, 'taper': [0.5, 1]})))
        self.assertTrue(blocks.mirrored(prop({**WHOLE, 'round': 'upright'}, WHOLE))); self.assertTrue(blocks.mirrored(prop({**WHOLE, 'round': 'across'}))); self.assertFalse(blocks.mirrored(prop({**WHOLE, 'round': 'across', 'rear': 'same'})))

    def test_a_ring_lies_off_the_axis_the_way_it_states(self):
        for way, off, end in (('upright', [0.5, 0.25], (-0.25, -0.125, 0)), ('across', [0.5, 0.25], (-0.5, -0.25, 0.375)), ('deep', [0.5, 0.25], (-0.25, -0.5, 0.375))):  # as one faces it its right is -x, its back -y
            block = {**WHOLE, 'round': way, 'rings': [[0, 1], [1, 0.5, off]]}; blocks.check('it', prop(block)); flat, _ = shapes.turned([1, 1, 1], block, prop(block, hung=True)); last = {'upright': 'under', 'across': 'right', 'deep': 'rear'}[way]
            with self.subTest(way=way):
                self.assertTrue(np.allclose(next(corners for one, corners, _ in flat if one == last).mean(0), end, atol=1e-6))

    def test_a_bent_solid_is_painted_where_it_lies_and_shaded_square_to_its_faces(self):
        block = {**WHOLE, 'round': 'across', 'rings': [[0, 0.3, [0, -0.7]], [1, 0.3, [0, 0.7]]]}; ground = Image.new('RGB', (1100, 1100), 'white'); draw = ImageDraw.Draw(ground)
        draw.polygon([(50, 50), (1049, 750), (1049, 1049), (50, 349)], fill=RED); draw.line([(50, 200), (1049, 900)], fill=GREEN, width=60)  # a band along its middle
        made = Painted(prop(block, hung=True), front=ground)
        for x in (0.3, 0, -0.3):
            self.assertEqual(made.look((x, 5, 0.5 + 0.7 * x), (x, 0, 0.5 + 0.7 * x)), 'green'); self.assertEqual(made.look((x, 5, 0.62 + 0.7 * x), (x, 0, 0.62 + 0.7 * x)), 'red')
        for corners, normals, _ in shapes.turned([1, 1, 1], {**block, 'sides': 48}, prop(block, hung=True))[1]:
            across = np.cross(corners[2] - corners[0], corners[3] - corners[1]); middle = normals.mean(0); self.assertGreater(abs(across @ middle) / np.linalg.norm(across) / np.linalg.norm(middle), np.cos(np.radians(5)))

    def test_a_bent_solid_that_runs_deep_takes_no_paint_from_beside_it(self):
        # Review, 2026-12-24: a jet's wings had the stripe of the body before them on their undersides.
        disc = {**WHOLE, 'round': 'deep', 'rings': [[0, 0.4, [0.6, 0]], [1, 0.4, [0.6, 0]]]}  # it fills the right half
        made = Painted(prop(disc, hung=True), front=stripes(RED, GREEN)); self.assertEqual([made.look((x, 0, z), (-0.3, 0, 0.5)) for x, z in ((0, 0.5), (-5, 0.5), (-0.3, 5), (-0.3, -5))], ['green'] * 4)
        made = Painted(prop(disc, hung=True, top={'reference': 'top.png'}), front=stripes(RED, RED), top=stripes(RED, GREEN)); self.assertEqual([made.look((-0.3, 0, z), (-0.3, 0, 0.5)) for z in (5, -5)], ['green'] * 2)

    def test_leaves_are_seen_from_both_sides_and_painted_from_foot_to_tip(self):
        leaf = {'leaves': [[[0.5, 0.5, 0.1], [0.5, 0.5, 0.5], [0.5, 0.5, 0.9]]], 'wide': 0.4, 'widths': [1, 1, 0.5], 'paint': [0, 0, 1, 0.5]}; spec = prop(leaf, WHOLE | {'front': [0, 0.99, 1, 1]})
        made = Painted(spec, front=stripes(RED, BLUE))
        self.assertEqual([made.look((0.02, y, z), (0.02, y, 0.5)) for z in (3, 0.2) for y in (0.3, -0.3)], ['red', 'blue'] * 2)  # its foot at the front, where its paint starts
        self.assertEqual([made.look((x, y, 3), (x, y, 0.5)) for x, y in ((0.17, 0.3), (0.17, -0.35))], ['red', None])  # narrow at its tip: past it one sees the plain floor
        vertices, normals, _, faces = blocks.mesh(prop(leaf)); a, b, c = (vertices[faces[:, corner]] for corner in range(3)); way = np.cross(b - a, c - a); self.assertTrue((np.einsum('ij,ij->i', way, normals[faces].mean(1)) > 0).all())
        self.assertAlmostEqual(way[way[:, 2] > 0, 2].sum(), -way[way[:, 2] < 0, 2].sum()); self.assertAlmostEqual(way[way[:, 2] > 0, 2].sum() / 2, 0.4 * 0.8 * 0.875, places=3)  # as much of it from below as from above
        self.assertEqual(blocks.stands(prop(leaf))[0], round(float(np.ptp(blocks.mesh(prop(leaf))[0][:, 2])), 4))

    def test_a_leaf_is_cut_where_its_drawing_is_open(self):
        leaf = {'leaves': [[[0.5, 0.5, 0.1], [0.5, 0.5, 0.9]]], 'wide': 0.4, 'paint': [0, 0, 1, 1]}; hole = Image.new('L', (700, 700), 255); hole.paste(0, (350, 50, 650, 650))
        spec = prop(leaf); solid = blocks.maps(spec, {'front': stripes(RED)}, 'it', {'front': hole})['base_color']; x, y, wide, high = blocks.layout(spec)[0][(0, 'round')]
        self.assertEqual(solid.shape[2], 4); self.assertTrue((solid[y:y + high, x:x + wide // 2 - 2, 3] == 1).all()); self.assertTrue((solid[y:y + high, x + wide // 2 + 2:x + wide, 3] == 0).all())

    def test_a_figure_keeps_its_own_shape_and_picture(self):
        at = np.array([[1, 1, 0], [-1, 1, 0], [-1, -1, 0], [1, -1, 0], [0, 0, 4]], float) + [5, 7, 2]; sides = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (0, 2, 1), (0, 3, 2)]
        corners = at[np.array(sides)]; middle = at.mean(0)
        square = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]); inward = (square * (corners.mean(1) - middle)).sum(1) < 0; corners[inward] = corners[inward][:, ::-1]
        lit = np.repeat((corners.mean(1) - middle)[:, None], 3, 1); lit /= np.linalg.norm(lit, axis=2, keepdims=True); lit[3] *= -1  # one lit from behind is not to be turned inside out for it
        uvs = np.tile([[0.0, 0.0], [0.5, 0.0], [0.5, 1.0]], (6, 1)); picture = Image.new('RGB', (64, 64), RED); picture.paste((0, 0, 255), (32, 0, 64, 64)); figure = {'figure': 'spike', 'at': [0.5, 0.9, 0.5], 'tall': 0.8, 'fine': 2}
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(shapes, 'FIGURES', Path(folder)):
            shapes.figure_file('spike', corners.reshape(-1, 3), lit.reshape(-1, 3), uvs, picture, folder); spec = prop(figure); blocks.check('it', spec); vertices, normals, where, faces = blocks.mesh(spec); a, b, c = (vertices[faces[:, corner]] for corner in range(3))
            self.assertEqual((len(faces), blocks.stands(spec)), (6, (0.8, 0.1))); np.testing.assert_allclose([vertices.min(0), vertices.max(0)], [[-0.2, -0.2, 0.1], [0.2, 0.2, 0.9]], atol=1e-6)
            way = np.cross(b - a, c - a); self.assertTrue(((way * (vertices[faces].mean(1) - vertices.mean(0))).sum(1) > 0).all()); self.assertTrue(((way * normals[faces].mean(1)).sum(1) > 0).all())
            maps = blocks.maps(spec, {'front': stripes(GREEN)}, 'it')['base_color']; x, y = (where[faces].mean(1) * blocks.SIZE).astype(int).T; np.testing.assert_allclose(maps[y, x], np.tile(np.array(RED) / 255, (6, 1)), atol=0.02)  # its own picture, not the front elevation's
            for block, told in (({**figure, 'figure': 'nobody'}, 'no figure'), ({**figure, 'figure': '../spike'}, 'no figure'), ({**figure, 'tall': 1.2}, 'reaches out'), ({**figure, 'fine': 9}, 'may state fine'), ({**figure, 'paint': [0, 0, 1, 1]}, 'a figure states')):
                with self.subTest(told=told), self.assertRaisesRegex(ValueError, told):
                    blocks.check('it', prop(block))

    def test_a_shape_that_cannot_be_built_is_refused(self):
        outline = lambda *points: {**WHOLE, 'outline': {'seen': 'front', 'points': [list(one) for one in points]}}; pipe = lambda *path, **keys: {'pipe': [list(one) for one in path], 'thick': 0.1, **keys}; level = ((0.1, 0.5, 0.5), (0.9, 0.5, 0.5))
        leaves = lambda *lines, **keys: {'leaves': [[list(one) for one in line] for line in lines], 'wide': 0.1, 'paint': [0, 0, 1, 1], **keys}
        for block, told in (({**WHOLE, 'round': 'upright', 'taper': [1, 1]}, 'one of them'), (leaves(level, front=[0, 0, 1, 1]), 'leaves state leaves'), (leaves(level, paint=None), 'state their paint'), (leaves(level, widths=[0.5, 0.5]), 'the widest 1'), (leaves(level[:1]), 'two to eight places'),
                            (leaves(level + level[:1]), 'double back'), (leaves(((0, 0.5, 0.0), (1, 0.5, 0.0))), 'reaches out'), (leaves(((0.1, 0.5, float('nan')), level[1])), 'two to eight places'), (leaves(*[level] * 121), 'one to 120'),
                            ({**WHOLE, 'round': 'upright', 'rings': [[0, 1], [1, 0.5, [0.6, 0]]]}, 'off the axis'), ({**WHOLE, 'round': 'upright', 'rings': [[0, 1], [1, 0.5, 0.2]]}, 'may state a third'), ({**WHOLE, 'sides': 8}, 'sides, 3 to 64'), ({**WHOLE, 'round': 'sideways'}, 'the way its axis runs'), ({**WHOLE, 'round': 'upright', 'rear': 'same'}, 'neither plain nor rear'),
                            ({**WHOLE, 'round': 'upright', 'rings': [[0, 1], [0.8, 1]]}, 'from one end'), ({**WHOLE, 'round': 'upright', 'rings': [[0, 0.5], [1, 0.5]]}, 'from one end'), ({**WHOLE, 'round': 'upright', 'rings': [[0, 1], [0.6, 1], [0.4, 1], [1, 1]]}, 'from one end'),
                            ({**WHOLE, 'round': 'upright', 'rings': [[0, 0], [0.2, 0], [0.2, 1], [1, 1]]}, 'begins and ends'), ({**WHOLE, 'round': 'across', 'rings': [[0, 1], [0.8, 1], [0.8, 0], [1, 0]]}, 'begins and ends'),
                            ({**WHOLE, 'rings': [[0, 1], [1, 1]]}, 'rings are of a turned solid'), (outline((0, 0), (1, 1), (1, 0), (0, 1)), 'cross or touch'), (outline((0, 0), (0.8, 0), (0.8, 1), (0, 1)), 'every edge'), (outline((0, 0), (1, 1.2), (0, 1)), 'shares of the block'),
                            ({**WHOLE, 'taper': [0.5, 0.8]}, 'fills the box'), ({**WHOLE, 'taper': [2, 1]}, '0 to 1'), ({**outline((0, 0), (1, 0), (0, 1)), 'taper': [0.5, 1]}, 'seen from the top tapers'),
                            (pipe(*level, front=[0, 0, 1, 1]), 'a pipe states'), (pipe(level[0]), 'two or more'), (pipe((0.0, 0.5, 0.5), (1, 0.02, 0.5)), 'reaches out'), (pipe(level[0], level[1], level[0]), 'double back'), (pipe(level[0], level[0]), 'lie apart'),
                            (pipe((0.1, 0.9, 0.5), (0.1, 0.8, 0.5), (0.9, 0.8, 0.5), bend=0.3), 'no room for a bend'), (pipe(*level, plain=True, paint=[0, 0, 1, 1]), 'paint is'), (pipe(*level, paint=[0.5, 0, 0.2, 1]), 'paint is')):
            with self.subTest(told=told, block=str(block)[:100]), self.assertRaisesRegex(ValueError, told):
                blocks.check('it', prop(block))

    def test_a_built_shape_keeps_what_it_was_stated_as(self):
        with tempfile.TemporaryDirectory() as scratch:
            scratch = Path(scratch); stripes(RED, BLUE).save(scratch / 'front.png'); spec = prop({**WHOLE, 'round': 'upright', 'rings': [[0, 0.8], [0.1, 1], [1, 1]]}, of='sheet/drum')
            record = blocks.build('drum', spec, scratch, scratch / 'out'); self.assertEqual(record['blocks'], spec['blocks']); self.assertEqual(record['height'], 1); self.assertTrue((scratch / 'out' / 'model.glb').exists())


if __name__ == '__main__':
    unittest.main()
