import copy
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image, ImageDraw

from tools.envkit import building, convert, glow

SETS = Path(__file__).with_name('sets')


def spec(**changes):
    band = lambda long: {'at': [0, 4.2, long, 4.6], 'out': 0.12}
    return copy.deepcopy({
        'shape': 'building', 'size': [9.0, 8.0, 4.6],
        'pictures': {'front': {'reference': 'front.png', 'size': [9.0, 4.6], 'fine': 1.5}, 'side': {'colour': [120, 70, 60], 'size': [9.0, 4.6]}, 'tar': {'colour': [50, 50, 52], 'size': [3, 3]},
                     'steel': {'colour': [90, 92, 96], 'size': [2, 2]}, 'sign': {'reference': 'sign.png', 'size': [2.0, 1.0], 'trim': True}},
        'walls': {'front': 'front', 'right': 'side', 'rear': 'side', 'left': {'picture': 'side', 'mirror': True, 'from': 0.5}},
        'relief': {'front': [band(9), {'at': [1, 0.6, 4, 3], 'out': -0.3, 'glass': True, 'part': 'shop window'}, {'at': [4.2, 0, 5.3, 2.4], 'out': -0.4}], 'right': [band(8)], 'rear': [band(9)], 'left': [band(8)]},
        'roof': {'picture': 'tar', 'deep': 0.5, 'thick': 0.3}, 'door': {'on': 'front', 'at': 4.75}, **changes})


def pictures(folder=None):
    """A front of nine by 4.6 metres, its left third red and the rest blue, and a sign with a peaked top on white."""
    front = Image.new('RGB', (900, 460), (40, 60, 200)); ImageDraw.Draw(front).rectangle([0, 0, 299, 459], fill=(200, 40, 40))
    sign = Image.new('RGB', (480, 260), 'white'); ImageDraw.Draw(sign).polygon([(40, 230), (40, 130), (240, 30), (439, 130), (439, 230)], fill=(30, 140, 60))
    if folder is not None:
        front.save(Path(folder) / 'front.png'); sign.save(Path(folder) / 'sign.png')
    return {'front': front, 'sign': sign}


def small():
    return mock.patch.object(building, 'SIZE', 512)


def joined(**changes):
    """A hall with a round glass front before it, and a deck raised over a lane beside it, on a pier."""
    return copy.deepcopy({
        'shape': 'building', 'pictures': {**spec()['pictures'], 'drum': {'colour': [60, 40, 90], 'size': [12.0, 3.0]}, 'deck': {'colour': [160, 150, 130], 'size': [8.0, 1.2]}, 'lamp': {'colour': [255, 220, 150], 'size': [0.4, 0.4]}},
        'blocks': {'hall': {'at': [0, 2, 0], 'size': [9.0, 8.0, 4.6], 'walls': spec()['walls'], 'roof': spec()['roof']},
                   'drum': {'at': [2, 0, 0], 'line': [[0, 2.5], [0, 0], [5, 0], [5, 2.5]], 'round': 2.4, 'high': 3.0, 'wall': 'drum', 'relief': [{'at': [1, 0.5, 6, 2.2], 'out': -0.1, 'glass': True, 'part': 'round window'}, {'at': [0, 2.6, 8.0, 3.0], 'out': 0.1}], 'roof': {'picture': 'tar', 'deep': 0.3, 'thick': 0.2}},
                   'deck': {'at': [8.8, 3, 3.0], 'size': [6.0, 6.0, 1.2], 'under': 'tar', 'walls': {wall: 'deck' for wall in building.WALLS}, 'roof': {'picture': 'tar', 'deep': 0.3, 'thick': 0.2},
                            'parts': [{'on': 'front', 'box': [1, -0.3, 2, 0.1], 'out': [-2, -1.6], 'skin': 'lamp', 'glow': True, 'part': 'lane lamp'}]},
                   'pier': {'at': [14.0, 3, 0], 'size': [0.8, 6.0, 3.1], 'walls': {wall: {'picture': 'side', 'from': 0.0} for wall in building.WALLS}, 'roof': {'picture': 'tar', 'deep': 0.1, 'thick': 0.1}}},
        'door': {'block': 'hall', 'on': 'front', 'at': 0.9}, **changes})


class JoinedTests(unittest.TestCase):
    def setUp(self):
        self.spec = joined(); self.spec['pictures']['pier'] = {'colour': [120, 110, 100], 'size': [6.0, 3.1]}; self.spec['blocks']['pier']['walls'] = {wall: 'pier' for wall in building.WALLS}

    def test_blocks_stand_where_they_are_told(self):
        building.check('gate', self.spec); vertices, normals, uvs, faces, spans = building.mesh(self.spec)
        self.assertTrue(np.allclose(vertices.min(0), [-14.8, -10, 0], atol=0.02) and np.allclose(vertices.max(0), [0, 0.1, 4.6], atol=0.02)); self.assertEqual(building.loose(self.spec, vertices, spans), [])
        across = vertices[faces]; way = np.cross(across[:, 1] - across[:, 0], across[:, 2] - across[:, 0]); self.assertTrue((np.einsum('ij,ij->i', way, normals[faces].sum(axis=1)) > 0).all()); self.assertTrue((uvs >= 0).all() and (uvs <= 1).all())
        lane = ((across.max(1) > [-13.9, -8.9, 0.1]) & (across.min(1) < [-9.1, -3.1, 2.6])).all(1); self.assertFalse(lane.any())  # nothing stands in the lane under the deck
        found = building.told(self.spec, vertices, faces, spans); middle = (vertices.min(0) + vertices.max(0)) / 2; self.assertTrue(np.allclose(found['door']['at'][:2], [-0.9 - middle[0], -2 - middle[1]], atol=0.002))

    def test_a_rounded_wall_keeps_its_radius_and_looks_outward(self):
        block = building.blocks(self.spec)[1][1]; line = building._Line(block); self.assertAlmostEqual(block['size'][0], 10 - 4 * 2.4 + np.pi * 2.4, delta=0.03)
        round_ = [one for one in line.path if one[1] > -2.39 and one[0] > -2.39]; self.assertTrue(np.allclose(np.linalg.norm(np.array(round_) + 2.4, axis=1), 2.4))
        self.assertTrue((line.out[:, 1] > -1e-9).all() and line.out[0][0] > 0.99 and line.out[-1][0] < -0.99); u, off = line.reach(np.array([line.place(4.0, 0.5)[:2], line.place(4.0, -0.5)[:2], [-2.5, -3.0]])); self.assertTrue(np.allclose(u[:2], 4.0, atol=0.02)); self.assertTrue(np.allclose(off, [0.5, -0.5, 0.5], atol=0.02))

    def test_the_steps_of_a_rounded_wall_are_closed(self):
        block = building.blocks(self.spec)[1][1]; made = building._Made(self.spec); building._bowed(block, made); building._bowed_roof(block, made); vertices, _, _, faces = made.arrays()
        places, index = np.unique(np.round(vertices, 4), axis=0, return_inverse=True); index = index.ravel(); edges = Counter(tuple(sorted((index[face[i]], index[face[(i + 1) % 3]]))) for face in faces for i in range(3))
        open_ = [(places[a], places[b]) for (a, b), count in edges.items() if count != 2]; ends = lambda one: one[1] < -2.4; floor = lambda one: abs(one[2] - 2.7) < 1e-3
        self.assertEqual([one for one in open_ if not (one[0][2] == one[1][2] == 0) and not all(map(ends, one)) and not all(map(floor, one))], [])

    def test_glass_round_a_corner_is_lit_strip_by_strip(self):
        vertices, _, _, faces, spans = building.mesh(self.spec); lit = [one['box'] for one in building.told(self.spec, vertices, faces, spans)['lit'] if one['part'] == 'round window']; self.assertGreater(len(lit), 6)
        self.assertTrue(all(np.prod(np.subtract(high, low)[:2]) < 0.45 for low, high in lit)); middle = (vertices.min(0) + vertices.max(0)) / 2; block = building.blocks(self.spec)[1]; line = building._Line(block[1])
        held = lambda u, off, z: any((np.asarray(low) <= line.place(u, off, z) + block[2] - [middle[0], middle[1], 0]).all() and (line.place(u, off, z) + block[2] - [middle[0], middle[1], 0] <= np.asarray(high)).all() for low, high in lit)
        self.assertTrue(all(held(u, -0.1, 1.5) for u in np.linspace(1.05, 5.95, 40))); self.assertFalse(any(held(u, 0, 1.5) for u in (0.85, 6.15)) or held(3, 0, 2.4))

    def test_a_raised_block_hangs_on_something_and_has_an_underside(self):
        spec_ = self.spec; spec_['blocks']['deck']['at'] = [9.5, 3, 3.0]; del spec_['blocks']['pier']; vertices, *_, spans = building.mesh(spec_); self.assertEqual(sorted(map(str, building.loose(spec_, vertices, spans))), ['0', 'deck'])
        del spec_['blocks']['deck']['under']
        with self.assertRaisesRegex(ValueError, 'names the picture under it'):
            building.check('gate', spec_)

    def test_glass_belongs_to_one_block(self):
        self.spec['blocks']['deck']['walls']['rear'] = {'picture': 'drum'}; self.spec['pictures']['drum']['size'] = [12.0, 3.0]; self.spec['blocks']['deck']['size'][2] = 3.0; self.spec['pictures']['deck']['size'] = [8.0, 3.0]
        with self.assertRaisesRegex(ValueError, 'shown by more than one block'):
            building.check('gate', self.spec)

    def test_a_line_bulges_outward_and_its_corners_fit(self):
        for line, message in (([[0, 2], [0, 0], [2, 1], [5, 0], [5, 2]], 'bulges outward'), ([[0, 1], [0, 0], [5, 0], [5, 2.5]], 'rounder than its legs')):
            self.spec['blocks']['drum']['line'] = line; self.spec['blocks']['drum']['round'] = 0.0 if 'bulges' in message else 2.4
            with self.assertRaisesRegex(ValueError, message):
                building.check('gate', self.spec)
        self.spec['blocks']['drum'] |= {'line': [[0, 2.5], [0, 0], [5, 0], [5, 2.5]], 'round': 0.3, 'strips': 1, 'roof': {'picture': 'tar', 'deep': 0.3, 'thick': 0.9}}
        with self.assertRaisesRegex(ValueError, 'too tight'):
            building.check('gate', self.spec)

    def test_a_closed_line_meets_itself(self):
        block = self.spec['blocks']['drum']; block |= {'line': [[2.5, 5], [0, 5], [0, 0], [5, 0], [5, 5], [2.5, 5]], 'round': 2.4}; self.spec['pictures']['drum']['size'] = [18.0, 3.0]; building.check('gate', self.spec); own = building.blocks(self.spec)[1][1]
        made = building._Made(self.spec); building._bowed(own, made); vertices, _, _, faces = made.arrays(); places, index = np.unique(np.round(vertices, 4), axis=0, return_inverse=True); index = index.ravel(); edges = Counter(tuple(sorted((index[face[i]], index[face[(i + 1) % 3]]))) for face in faces for i in range(3))
        self.assertEqual([one for one, count in edges.items() if count != 2 and not (places[one[0]][2] == places[one[1]][2] and places[one[0]][2] in (0, 3))], [])

    def test_a_mirrored_line_wall_reads_its_picture_backwards(self):
        drum = self.spec['blocks']['drum']; self.spec['pictures']['drum']['size'] = [12.0, 3.0]; laid = {}
        for mirror in (False, True):
            drum['wall'] = {'picture': 'drum', 'from': 1.0, 'mirror': mirror}; building.check('gate', self.spec); block = building.blocks(self.spec)[1][1]; made = building._Made(self.spec); building._bowed(block, made); building._bowed_roof(block, made)
            vertices, _, uvs, _ = made.arrays(); left, right = made.uv('drum', 1.0, 0)[0], made.uv('drum', 1.0 + block['size'][0], 0)[0]; laid[mirror] = vertices, uvs
        shown = (laid[False][1][:, 0] >= left - 1e-6) & (laid[False][1][:, 0] <= right + 1e-6) & (laid[False][1][:, 1] == laid[True][1][:, 1]); self.assertTrue(np.array_equal(laid[False][0], laid[True][0]))
        walls = shown & (laid[False][0][:, 2] < 2.6 - 1e-6); self.assertTrue(walls.any()); self.assertTrue(np.allclose(laid[False][1][walls, 0] + laid[True][1][walls, 0], left + right, atol=1e-5))
        rim = shown & (np.abs(laid[False][0][:, 2] - 3.0) < 1e-6); self.assertTrue(rim.any()); self.assertTrue(np.allclose(laid[False][1][rim, 0] + laid[True][1][rim, 0], left + right, atol=1e-5))

    def test_a_plate_on_a_line_wall_looks_as_the_line_does(self):
        self.spec['pictures']['sign'] = {'reference': 'sign.png', 'size': [1.0, 0.6], 'trim': True}; board = Image.new('RGB', (100, 60), 'white'); board.paste('navy', (5, 5, 95, 55)); drum = self.spec['blocks']['drum']; long = building.blocks(self.spec)[1][1]['size'][0]
        for middle in (long / 2, long / 4, 0.05 + 0.5, long - 0.55):  # before it, round its corner, and at either end, which look sideways
            with self.subTest(middle=middle):
                drum['parts'] = [{'on': 'front', 'plate': [middle - 0.5, 1.0, middle + 0.5, 1.6], 'out': [0.0, 0.1], 'front': 'sign'}]; building.check('gate', self.spec); block = building.blocks(self.spec)[1][1]; line = building._Line(block); made = building._Made(self.spec); building._part(block, block['parts'][0], made, {'sign': board})
                vertices, normals, _, faces = made.arrays(); corners = vertices[faces]; way = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]); way /= np.linalg.norm(way, axis=1, keepdims=True)
                self.assertTrue(((way * normals[faces[:, 0]]).sum(1) > 0.99).all()); u, off = line.reach(corners.mean(1)[:, :2]); outer, inner = off > 0.09, off < 0.01; self.assertTrue(outer.any() and inner.any())
                out = np.array([line.out[line.strip(one)] for one in u]); self.assertTrue(((way[:, :2] * out).sum(1)[outer] > 0.9).all() and ((way[:, :2] * out).sum(1)[inner] < -0.9).all())

    def test_a_round_pillar_holds_a_wide_deck(self):
        blocks = self.spec['blocks']; del blocks['pier']; self.spec['pictures'] |= {'pillar': {'colour': [120, 110, 100], 'size': [4.0, 3.1]}, 'deck': {'colour': [160, 150, 130], 'size': [16.0, 1.2]}}; blocks['deck'] |= {'at': [9.8, 3, 3.0], 'size': [16.0, 12.0, 1.2]}
        blocks['pillar'] = {'at': [15, 8, 0], 'line': [[0.3, 0.6], [0, 0.6], [0, 0], [0.6, 0], [0.6, 0.6], [0.3, 0.6]], 'round': 0.28, 'high': 3.1, 'wall': 'pillar', 'roof': {'picture': 'tar', 'deep': 0.1, 'thick': 0.05}}
        for at, high, adrift in (([15, 8, 0], 3.1, []), ([17.37, 9.91, 0], 3.1, []), ([15, 8, 0], 2.9, ['0', 'deck']), ([27, 8, 0], 3.1, ['0', 'deck'])):  # under it wherever it stands; too short; beside it
            with self.subTest(at=at, high=high):
                blocks['pillar'] |= {'at': at, 'high': high}; self.spec['pictures']['pillar']['size'] = [4.0, high]; building.check('gate', self.spec); vertices, *_, spans = building.mesh(self.spec); self.assertEqual(sorted(map(str, building.loose(self.spec, vertices, spans))), adrift)

    def test_a_block_whose_empty_corner_alone_meets_another_hangs_in_the_air(self):
        blocks = self.spec['blocks']; del blocks['pier'], blocks['deck']; self.spec['pictures']['three'] = {'colour': [160, 150, 130], 'size': [12.0, 1.0]}
        for at, adrift in (([-5.2, -3, 3.2], ['three']), ([-2.0, 0.5, 3.2], [])):  # its slanted side misses the hall; it runs into it
            with self.subTest(at=at):
                blocks['three'] = {'at': at, 'under': 'tar', 'line': [[0, 6], [0, 0], [6, 0]], 'high': 1.0, 'wall': 'three', 'roof': {'picture': 'tar', 'deep': 0.2, 'thick': 0.1}}
                building.check('gate', self.spec); vertices, *_, spans = building.mesh(self.spec); self.assertEqual(building.loose(self.spec, vertices, spans), adrift)

    def test_a_pipe_and_a_rail_on_a_line_wall_follow_it(self):
        drum = self.spec['blocks']['drum']; drum['relief'] = []
        for places in ([[1, 1, 0.1], [7, 1, 0.1]], [[7, 1, 0.1], [1, 1, 0.1]], [[0.5, 0.5, 0.1], [4, 2, 0.1], [7.5, 0.5, 0.1]]):
            for part in ({'pipe': places, 'thick': 0.05}, {'rail': [[one[0], one[2]] for one in places], 'high': 1.0, 'thick': 0.05}):
                with self.subTest(part=part):
                    drum['parts'] = [{'on': 'front', 'skin': 'steel', **part}]; building.check('gate', self.spec); block = building.blocks(self.spec)[1][1]; made = building._Made(self.spec); building._part(block, block['parts'][0], made, {}); vertices, _, _, faces = made.arrays()
                    u, off = building._Line(block).reach(vertices[faces].mean(1)[:, :2]); self.assertTrue((off > 0.05).all() and (off < 0.15).all()); self.assertTrue(np.allclose([u.min(), u.max()], [min(one[0] for one in places), max(one[0] for one in places)], atol=0.05))

    def test_an_unlit_part_before_slanted_glass_is_refused(self):
        blocks = self.spec['blocks']; drum = blocks['drum']; blocks['hall']['at'] = [0, 3, 0]; drum |= {'line': [[0, 3], [3, 0], [6, 0]], 'round': 0.0, 'relief': [{'at': [0.5, 0.5, 3.7, 2.2], 'out': -0.1, 'glass': True, 'part': 'slanted window'}]}
        for out, found in ((0, [('slanted window', 0)]), (2.0, [])):
            drum['parts'] = [{'on': 'front', 'box': [2, 0, 2.2, 2.1], 'out': [out, out + 0.3], 'skin': 'steel', 'part': 'post'}]; building.check('gate', self.spec); vertices, _, _, faces, spans = building.mesh(self.spec); self.assertEqual(building._before(self.spec, vertices, faces, spans), found)
        drum['parts'][0]['out'] = [0, 0.3]; self.spec['pictures'] |= {key: {'colour': [120, 110, 100], 'size': one['size']} for key, one in self.spec['pictures'].items() if 'reference' in one}
        with tempfile.TemporaryDirectory() as root, self.assertRaisesRegex(ValueError, r'part drum 0 \(post\) in slanted window'):
            building.build('gate', self.spec, root, Path(root) / 'gate')

    def test_a_long_lamp_on_a_slanted_wall_is_refused_where_it_lights_the_wall(self):
        blocks = self.spec['blocks']; drum = blocks['drum']; blocks['hall']['at'] = [0, 3, 0]; drum |= {'line': [[0, 3], [3, 0], [6, 0]], 'round': 0.0, 'relief': []}; lamp = {'on': 'front', 'skin': 'lamp', 'glow': True, 'part': 'lamp'}
        for box, out, more, found in (([1.5, 1, 3, 1.4], [0.1, 0.25], [], [(0, -1)]), ([1.5, 1, 3, 1.4], [0, 0.15], [], []), ([4.6, 1, 6, 1.4], [0.1, 0.25], [], []),  # off the slanted wall; on it, which hides what it lights; off the straight one
                                      ([1.5, 1, 3, 1.4], [0, 0.15], [{'on': 'front', 'box': [2.0, 0.9, 2.4, 1.5], 'out': [0.2, 0.4], 'skin': 'steel'}], [(0, 1)])):  # a post before it
            with self.subTest(box=box, out=out):
                drum['parts'] = [{**lamp, 'box': box, 'out': out}, *more]; self.spec['blocks']['deck']['parts'] = []; building.check('gate', self.spec); vertices, _, _, faces, spans = building.mesh(self.spec); self.assertEqual(building._spilt(self.spec, vertices, faces, spans), found)

    def test_a_door_can_be_reached(self):
        for door, message in (({'block': 'deck', 'on': 'front', 'at': 3.0}, 'stands off the ground'), ({'block': 'hall', 'on': 'front', 'at': 4.5}, 'the door opens into drum')):
            with self.subTest(door=door), self.assertRaisesRegex(ValueError, message):
                building.check('gate', {**self.spec, 'door': door})
        building.check('gate', {**self.spec, 'door': {'block': 'hall', 'on': 'right', 'at': 2.0}})  # under the raised deck
        with self.assertRaisesRegex(ValueError, 'the door opens into drum'):  # half of its leaf
            building.check('gate', {**self.spec, 'door': {'block': 'hall', 'on': 'front', 'at': 1.7}})
        self.spec['blocks']['wall'] = {'at': [0, 1.35, 0], 'size': [1.8, 0.5, 3.1], 'walls': {wall: 'pier' for wall in building.WALLS}, 'roof': {'picture': 'tar', 'deep': 0.1, 'thick': 0.1}}
        with self.assertRaisesRegex(ValueError, 'the door opens into wall'):  # 15 cm before it
            building.check('gate', self.spec)
        self.spec['blocks']['wall']['at'][1] = 0.6; building.check('gate', self.spec)
        self.assertEqual(building.HEAD, convert.OVERHEAD); del self.spec['blocks']['wall'], self.spec['blocks']['drum']; self.spec['door']['at'] = 4.5; self.spec['pictures']['porch'] = {'colour': [120, 110, 100], 'size': [5.0, 0.5]}
        for foot, shut in ((1.5, True), (1.9, True), (2.15, True), (2.2, False), (2.6, False)):  # a porch across its leaf, and one that is walked under
            with self.subTest(foot=foot):
                self.spec['blocks']['porch'] = {'at': [2, 0.5, foot], 'size': [5.0, 1.5, 0.5], 'under': 'tar', 'walls': {wall: 'porch' for wall in building.WALLS}, 'roof': {'picture': 'tar', 'deep': 0.1, 'thick': 0.1}}
                if shut:
                    with self.assertRaisesRegex(ValueError, 'the door opens into porch'):
                        building.check('gate', self.spec)
                else:
                    building.check('gate', self.spec)

    def test_a_block_beside_slanted_glass_is_refused_where_it_would_be_lit(self):
        pale = {'walls': {wall: 'pale' for wall in building.WALLS}, 'roof': {'picture': 'tar', 'deep': 0.4, 'thick': 0.25}}; lamp = {'on': 'front', 'box': [3.6, 1, 6.9, 1.4], 'out': [0, 0.15], 'skin': 'lamp', 'glow': True, 'part': 'lamp'}; glass = {'at': [3.6, 0.4, 6.9, 3.2], 'out': -0.1, 'glass': True, 'part': 'corner window'}
        spec_ = {'shape': 'building', 'pictures': {'wing': {'colour': [90, 110, 120], 'size': [11.0, 4.0]}, 'pale': {'colour': [225, 220, 210], 'size': [4.0, 4.3]}, 'tar': {'colour': [60, 60, 60], 'size': [4.0, 4.0]}, 'lamp': {'colour': [255, 220, 150], 'size': [0.4, 0.4]}},
                 'blocks': {'wing': {'at': [0, 0, 0], 'line': [[0, 6], [0, 2.5], [2.5, 0], [6, 0]], 'high': 4.0, 'wall': 'wing', 'roof': {'picture': 'tar', 'deep': 0.4, 'thick': 0.25}}, 'annex': {'at': [-3.4, 0.9, 0], 'size': [4.0, 4.0, 4.3], **pale}}}
        for own, at, found in (({'relief': [glass]}, [-3.4, 0.9, 0], [('corner window', 'annex')]), ({'parts': [lamp]}, [-3.4, 0.9, 0], [('part wing 0 (lamp)', 'annex')]), ({'relief': [glass]}, [-3.9, 2.6, 0], []), ({'relief': [glass]}, [1.8, 1.5, 0], [])):  # across the corner; beside it; inside the wing
            with self.subTest(own=own, at=at):
                one = copy.deepcopy(spec_); one['blocks']['wing'] |= own; one['blocks']['annex']['at'] = at; building.check('gate', one); self.assertEqual(building._glare(one), found)
                if found:
                    with tempfile.TemporaryDirectory() as root, self.assertRaisesRegex(ValueError, 'annex in '):
                        building.build('gate', one, root, Path(root) / 'gate')

    def test_two_blocks_do_not_show_a_wall_in_one_plane(self):
        blocks = self.spec['blocks']; del blocks['drum'], blocks['pier']; blocks['deck'] |= {'at': [8.8, 3, 3.0]}; self.assertEqual([one[:2] for one in building._flush(self.spec)], [('hall', 'deck')])  # the hall's right wall and the inner face of the deck's parapet
        blocks['deck']['roof']['thick'] = 0.25; self.assertEqual(building._flush(self.spec), [])
        blocks['deck']['at'][1] = 2; self.assertEqual([one[:2] for one in building._flush(self.spec)], [('hall', 'deck')])  # their fronts
        blocks['deck']['at'][1] = 3; blocks['deck']['at'][2] = 0.2; blocks['deck']['size'][0] = 6.0; blocks['beam'] = {'at': [9.5, 3.5, 0.2], 'size': [2.0, 2.0, 0.5], 'under': 'tar', 'walls': {wall: 'deck' for wall in building.WALLS}, 'roof': {'picture': 'tar', 'deep': 0.1, 'thick': 0.1}}; self.assertEqual([one[:2] for one in building._flush(self.spec)], [('deck', 'beam')])  # two undersides
        blocks['deck']['at'][2] = 0.0; del blocks['deck']['under']; blocks['beam']['at'][2] = 0.05; self.assertEqual(building._flush(self.spec), [])  # inside it, where none is seen

    def test_the_shipped_buildings_of_blocks_are_sound(self):
        every = {name: one for set_ in ('street-fronts-2-building.json', 'free-zone-building.json') for name, one in json.loads((SETS / set_).read_text(encoding='utf-8'))['buildings'].items()}; self.assertEqual(len(every), 10)
        board = Image.new('RGB', (100, 100), 'white'); board.paste('navy', (5, 5, 95, 95))
        for name, one in every.items():
            with self.subTest(name):
                building.check(name, one); self.assertEqual((building._flush(one), building._glare(one)), ([], [])); vertices, _, _, faces, spans = building.mesh(one, {part['front']: board for part in building._parts(one) if 'plate' in part}); self.assertGreaterEqual(vertices[:, 2].min(), -1e-3)
                self.assertEqual((building.loose(one, vertices, spans), building._spilt(one, vertices, faces, spans), building._before(one, vertices, faces, spans), building._level(one, vertices, faces, spans)), ([], [], [], []))

    @staticmethod
    def shut(vertices, faces, stated, cell=0.25, clear=2):
        """Square metres of open ground (reached from outside without passing what stands under head height, half a metre off it) that a placeable's blocks shut."""
        points = convert.scatter(vertices, faces, spacing=cell / 2); points = points[points[:, 2] < convert.OVERHEAD][:, :2]; low = points.min(0) - cell * 4
        size = np.ceil((points.max(0) + cell * 4 - low) / cell).astype(int); solid = np.zeros(size, bool); solid[tuple(((points - low) / cell).astype(int).T)] = True
        near = solid.copy(); sides = ((1, 0), (-1, 0), (0, 1), (0, -1))
        for _ in range(clear): near = np.logical_or.reduce([near, *(np.roll(near, step, (0, 1)) for step in sides)])
        open_ = np.zeros(size, bool); open_[0, 0] = True
        while True:
            more = np.logical_or.reduce([open_, *(np.roll(open_, step, (0, 1)) for step in sides)]) & ~near
            if (more == open_).all(): break
            open_ = more
        spots = np.argwhere(open_) * cell + low + cell / 2; hit = np.zeros(len(spots), bool)
        for one in [np.asarray(one) for one in stated] if stated else [convert.outline(one) for one in convert.standing(vertices, faces)]:
            corners = convert.hull(one); edge = np.roll(corners, -1, 0) - corners
            hit |= ((edge[None, :, 0] * (spots[:, None, 1] - corners[None, :, 1]) - edge[None, :, 1] * (spots[:, None, 0] - corners[None, :, 0])) > 0).all(1)
        return float(hit.sum()) * cell ** 2

    def test_no_shipped_building_blocks_the_ground_under_its_overhang(self):
        # User, 2026-12-30, asked after the open areas: the nightclub's placeable shut the ground under its marquee. As `test_blocks` holds the props to it.
        board = Image.new('RGB', (100, 100), 'white'); board.paste('navy', (5, 5, 95, 95)); found, shut = {}, {}
        for built_, game in (('street-fronts-building.json', 'street-fronts-game.json'), ('street-fronts-2-building.json', 'street-fronts-2-game.json'), ('free-zone-building.json', 'free-zone-game.json')):  # in full: the test map follows the names of files to tell what a change of one has to run
            every = json.loads((SETS / built_).read_text(encoding='utf-8'))['buildings']
            for name, model in json.loads((SETS / game).read_text(encoding='utf-8'))['models'].items():
                if 'placeable' in model:
                    spec_ = every[model['source'].split('/', 1)[1]]; vertices, _, _, faces, _ = building.mesh(spec_, {part['front']: board for part in building._parts(spec_) if 'plate' in part}); low = vertices[faces][vertices[faces][:, :, 2].min(1) < convert.OVERHEAD].reshape(-1, 3)
                    found[name] = max(float((low.min(0) - vertices.min(0))[:2].max()), float((vertices.max(0) - low.max(0))[:2].max())) >= 0.5 or any(block['at'][2] >= convert.OVERHEAD for block in spec_.get('blocks', {}).values()), 'walkUnder' in model or 'blocks' in model
                    shut[name] = self.shut(vertices - [*((vertices.min(0) + vertices.max(0)) / 2)[:2], 0], faces, model.get('blocks'))  # the clinic said `walkUnder`, and its two wings, joined in an L, still shut the bay under its canopy; the liaison compound said neither, and shut 23 m² beside its annexe
        self.assertEqual({name: area for name, area in shut.items() if area >= 4.0}, {})  # the clinic shut 6.9 m² that way; a hull's slanted corners take up to 2.4
        self.assertEqual({name for name, (over, open_) in found.items() if over and not open_}, set()); self.assertEqual({name for name, (over, _) in found.items() if over}, {'ek_sf_clubx', 'ek_sf_ucasx', 'ek_sf_pccx', 'ek_sf_siouxx', 'ek_fz_evox', 'ek_fz_gatex', 'ek_fz_casx', 'ek_fz_towerx'}); self.assertEqual(len(found), 15)

    def test_a_leaning_block_stands_in_at_its_top_and_what_hangs_on_it_leans_with_it(self):
        self.spec['blocks'] = {'hall': self.spec['blocks']['hall'], 'shaft': {'at': [12, 2, 0], 'size': [6.0, 6.0, 3.1], 'lean': 0.6, 'walls': {wall: 'pier' for wall in building.WALLS}, 'roof': {'picture': 'tar', 'deep': 0.3, 'thick': 0.2}, 'parts': [{'on': 'front', 'box': [2.5, 2.5, 3.5, 2.9], 'out': [-0.02, 0.2], 'skin': 'steel', 'part': 'hood'}]}}
        building.check('tower', self.spec); vertices, normals, _, faces, spans = building.mesh(self.spec); self.assertEqual(building.loose(self.spec, vertices, spans), [])
        shell = vertices[:spans[0][0]]; own = shell[shell[:, 0] < -11.9]; foot, top = own[own[:, 2] < 1e-6], own[own[:, 2] > 3.1 - 1e-6]
        np.testing.assert_allclose([foot[:, 0].min(), foot[:, 0].max(), foot[:, 1].max()], [-18, -12, -2], atol=1e-6); np.testing.assert_allclose([top[:, 0].min(), top[:, 0].max(), top[:, 1].max()], [-17.4, -12.6, -2.6], atol=1e-6)
        hood = vertices[spans[0][0]:spans[0][1]]; self.assertAlmostEqual(float(hood[:, 1].max()), -5 + 3.2 * (1 - 0.2 * 2.5 / 3.1), places=5)
        way = np.cross(vertices[faces[:, 1]] - vertices[faces[:, 0]], vertices[faces[:, 2]] - vertices[faces[:, 0]]); way /= np.linalg.norm(way, axis=1, keepdims=True); leans = (vertices[faces][:, :, 0] < -11.9).all(1) & (np.abs(way[:, 2]) < 0.5); self.assertGreater(float((way[leans] * normals[faces[leans, 0]]).sum(1).min()), 0.999)  # each looks the way it lies
        spots = np.array([[-15 + 2.9, 0, 0.1], [-15 + 2.9, 0, 3.0], [-15 + 2.2, 0, 2.7]]) - [-15, 0, 0]; block = building.blocks(self.spec)[1][1]; np.testing.assert_array_equal(building._filled(block, spots), [True, False, True])

    def test_a_picture_on_a_long_leaning_wall_stays_straight(self):
        """The Renraku node's rear door (2027-01-01): each half-metre trapezium of its 24-metre wall bent its frame by five centimetres."""
        block = {'size': [24.0, 14.0, 6.0], 'lean': 1.3, 'walls': {wall: 'side' for wall in building.WALLS}, 'roof': {'picture': 'tar'}}; across, heights, _ = building.grid(block)
        for wall, wide in (('front', 24.0), ('right', 14.0)):
            shrink = 2 * 1.3 * np.diff(heights).max() / 6.0  # metres a whole row narrows by, its cells each by their share; a place half way along one is off by a quarter of that
            self.assertLessEqual(np.diff(across[wall]).max() / wide * shrink / 4, building.BEND + 1e-6)
        self.assertEqual(len(building.grid({**block, 'lean': 0.0})[0]['front']), 2)

    def test_a_tall_lamp_on_a_wall_that_leans_is_refused_for_the_bare_wall_in_its_light(self):
        # Review of PR 335, 2026-12-30: its box is square to the axes, and as wide as the lamp is slanted.
        def spilt(lean, box, on='front', more=()):
            tower = {'at': [12, 2, 0], 'size': [6.4, 6.4, 8.0], 'lean': lean, 'walls': {wall: 'tall' for wall in building.WALLS}, 'roof': {'picture': 'tar', 'deep': 0.3, 'thick': 0.2}, 'parts': [{'on': on, 'box': box, 'out': [-0.03, 0.1], 'skin': 'steel', 'glow': True, 'part': 'lamp'}, *more]}
            self.spec['blocks'] = {'hall': self.spec['blocks']['hall'], 'shaft': {key: value for key, value in tower.items() if value}}; building.check('tower', self.spec); vertices, _, _, faces, spans = building.mesh(self.spec); return building._spilt(self.spec, vertices, faces, spans)
        self.spec['pictures']['tall'] = {'colour': [200, 200, 200], 'size': [8.0, 8.0]}
        for on in building.WALLS:
            with self.subTest(on=on):
                self.assertEqual(spilt(0.8, [0.7, 2.0, 0.9, 6.0], on), [(0, -1)]); self.assertEqual(spilt(0, [0.7, 2.0, 0.9, 6.0], on), [])
        self.assertEqual(spilt(0.8, [3.1, 2.0, 3.3, 2.2]), [])  # a short one in the middle hardly slants
        frame = lambda *box: [{'on': 'front', 'box': list(box), 'out': [-0.05, 0.02], 'skin': 'steel', 'part': 'frame'}]
        self.assertEqual(spilt(0.8, [0.7, 2.0, 0.9, 6.0], more=frame(0.2, 1.8, 1.6, 6.2)), [(0, 1)])  # a frame behind it covers the wall, and is lit in its place (review of PR 335, 2026-12-31)
        self.assertEqual(spilt(0, [0.7, 2.0, 0.9, 6.0], more=frame(0.2, 1.8, 1.6, 6.2)), []); self.assertEqual(spilt(0.8, [0.7, 2.0, 0.9, 3.0], more=frame(0.62, 1.9, 0.98, 3.1)), [])  # a short one in a close frame
        self.assertEqual(spilt(0.8, [3.1, 2.0, 3.3, 6.0], more=[*frame(3.0, 1.9, 3.4, 6.1), {'on': 'front', 'box': [3.1, 2.0, 3.3, 6.0], 'out': [0.2, 0.25], 'skin': 'steel', 'part': 'cover'}]), [(0, 2)])  # and a board before it

    def test_a_lamp_on_a_wall_that_leans_is_refused_beside_another_block(self):
        # Review of PR 335, 2026-12-31: only a wall along a line was looked at.
        self.spec['pictures']['tall'] = {'colour': [200, 200, 200], 'size': [8.0, 8.0]}; common = {'walls': {wall: 'tall' for wall in building.WALLS}, 'roof': {'picture': 'tar', 'deep': 0.3, 'thick': 0.2}}
        for lean, left, found in ((0.8, 10.0, [('part shaft 0 (lamp)', 'annexe')]), (0, 10.0, []), (0.8, 9.0, [])):  # beside the lamp; the same upright; a metre off it
            with self.subTest(lean=lean, left=left):
                shaft = {'at': [12, 2, 0], 'size': [6.4, 6.4, 8.0], 'parts': [{'on': 'front', 'box': [1.0, 2.0, 1.2, 6.0], 'out': [-0.03, 0.1], 'skin': 'steel', 'glow': True, 'part': 'lamp'}], **common, **({'lean': lean} if lean else {})}
                self.spec['blocks'] = {'hall': self.spec['blocks']['hall'], 'shaft': shaft, 'annexe': {'at': [left, 2.25, 0], 'size': [3.3, 3.0, 8.0], **common}}; self.spec['door']['at'] = 0.9; building.check('tower', self.spec); self.assertEqual(building._glare(self.spec), found)

    def test_a_leaning_block_is_held_where_it_stands_at_each_height(self):
        # Review of PR 335, 2026-12-31: it was taken to be as wide at its foot as at its top.
        self.spec.pop('door'); self.spec['pictures'] |= {'cab': {'colour': [90, 90, 90], 'size': [8.0, 3.0]}, 'base': {'colour': [90, 90, 90], 'size': [8.0, 8.0]}}; roof = {'picture': 'tar', 'deep': 0.3, 'thick': 0.2}; walls = lambda name: {wall: name for wall in building.WALLS}
        for lean, aside, high, adrift in ((-0.6, 0.0, 3.1, []), (-0.6, 0.6, 3.1, ['cabin']), (-0.6, 0.5, 8.0, []), (-0.6, 0.7, 8.0, ['cabin']), (0.6, 0.0, 8.0, []), (0.6, 0.2, 8.0, ['cabin'])):
            with self.subTest(lean=lean, aside=aside, high=high):  # beside a low base, which only its foot could rest on, or a tall one, which its top reaches
                self.spec['pictures']['base']['size'][1] = high; self.spec['blocks'] = {'base': {'at': [0, 0, 0], 'size': [6.0, 5.0, high], 'walls': walls('base'), 'roof': roof}, 'cabin': {'at': [6.0 + aside, 0, 3.0], 'size': [5.0, 5.0, 3.0], 'under': 'tar', 'lean': lean, 'walls': walls('cab'), 'roof': roof}}
                building.check('tower', self.spec); vertices, *_, spans = building.mesh(self.spec); self.assertEqual(building.loose(self.spec, vertices, spans), adrift)
        self.spec['blocks']['base'] |= {'size': [6.0, 5.0, 3.1], 'at': [0, 0, 0]}; self.spec['pictures']['base']['size'][1] = 3.1; self.spec['blocks'] |= {'cabin': {**self.spec['blocks']['cabin'], 'at': [0.5, 0, 3.0], 'lean': 0.6}, 'arm': {'at': [5.4, 1.0, 5.5], 'size': [2.0, 2.0, 0.5], 'under': 'tar', 'walls': walls('small'), 'roof': {**roof, 'thick': 0.1}}}; self.spec['pictures']['small'] = {'colour': [90, 90, 90], 'size': [2.0, 0.5]}
        vertices, *_, spans = building.mesh(self.spec); self.assertEqual(building.loose(self.spec, vertices, spans), ['arm'])  # beside the drawn-in top of what it would hang on

    def test_leaning_walls_of_two_blocks_in_one_plane_are_refused(self):
        # Review of PR 335, 2026-12-30: only faces square to the axes were compared, and these flicker as those do.
        self.spec.pop('door', None); self.spec['pictures'] |= {'tall': {'colour': [200, 200, 200], 'size': [8.0, 8.0]}, 'less': {'colour': [200, 200, 200], 'size': [8.0, 7.9]}}; lower = {'size': [6.0, 5.8, 7.9], 'walls': {wall: 'less' for wall in building.WALLS}}; tower = lambda left, back, lean: {'at': [left, back, 0], 'size': [6.0, 6.0, 8.0], 'lean': lean, 'walls': {wall: 'tall' for wall in building.WALLS}, 'roof': {'picture': 'tar', 'deep': 0.3, 'thick': 0.2}}
        def flush(*towers): self.spec['blocks'] = dict(zip('ab', towers)); building.check('tower', self.spec); return [one[:2] for one in building._flush(self.spec)]
        for lean in (1.0, -0.6):
            with self.subTest(lean=lean):
                self.assertEqual(flush(tower(0, 0, lean), tower(4, 0, lean)), [('a', 'b')])
        fronts = flush(tower(0, 0, 1.0), {**tower(4, 0.1, 1.0), **lower}); self.assertEqual(fronts, [])  # ten centimetres behind it, and lower
        self.assertEqual(flush(tower(0, 0, 1.0), {**tower(4, 0.1, 0.4), **lower}), [])  # one that cuts through the other

    def test_a_part_off_a_leaning_wall_hangs_in_the_air_however_tall(self):
        # Review of PR 335, 2026-12-31: the box round a tall part that leans reaches into the wall it stands off.
        self.spec['pictures']['tall'] = {'colour': [200, 200, 200], 'size': [8.0, 8.0]}; case = lambda *out: {'on': 'front', 'box': [3.1, 2, 3.3, 6], 'out': list(out), 'skin': 'steel'}
        for lean in (0, 0.8, -0.8):
            for parts, adrift in (([case(-0.03, 0.1)], []), ([case(0.1, 0.2)], [0]), ([case(0.3, 0.4)], [0]), ([case(0, 0.1), case(0.1, 0.2)], []), ([case(0, 0.1), case(0.3, 0.4)], [1])):  # on it; off it; on another part, or off that
                with self.subTest(lean=lean, parts=[one['out'] for one in parts]):
                    self.spec['blocks'] = {'hall': self.spec['blocks']['hall'], 'shaft': {'at': [12, 2, 0], 'size': [6.4, 6.4, 8.0], 'walls': {wall: 'tall' for wall in building.WALLS}, 'roof': {'picture': 'tar', 'deep': 0.3, 'thick': 0.2}, 'parts': parts, **({'lean': lean} if lean else {})}}
                    building.check('tower', self.spec); vertices, *_, spans = building.mesh(self.spec); self.assertEqual(building.loose(self.spec, vertices, spans), adrift)

    def test_a_part_does_not_lie_in_the_plane_of_a_wall(self):
        # Review of PR 335, 2026-12-31: the Hub gate's piers and lane signs flickered along the foot of its deck.
        self.spec['pictures'] |= {key: {'colour': [120, 110, 100], 'size': one['size']} for key, one in self.spec['pictures'].items() if 'reference' in one}; deck = self.spec['blocks']['deck']
        for far, found in ((0.0, [0]), (-0.02, []), (0.02, [])):
            with self.subTest(far=far):
                deck['parts'] = [{'on': 'front', 'box': [1, -3, 2, 0.05], 'out': [-2, far], 'skin': 'steel', 'part': 'post'}]; building.check('gate', self.spec); vertices, _, _, faces, spans = building.mesh(self.spec); self.assertEqual([index for index, _ in building._level(self.spec, vertices, faces, spans)], found)
        deck['parts'][0]['out'] = [-2, 0.0]
        with tempfile.TemporaryDirectory() as root, mock.patch.object(building, '_flush', return_value=[]), self.assertRaisesRegex(ValueError, r'would flicker: deck 0 \(post\)'):
            building.build('gate', self.spec, root, Path(root) / 'gate')

    def test_the_glass_of_a_cabin_that_leans_out_is_lit_where_it_stands(self):
        self.spec['blocks'] = {'hall': {**self.spec['blocks']['hall']}, 'cabin': {'at': [2, 4, 4.1], 'under': 'steel', 'line': [[2.5, 5], [0, 5], [0, 0], [5, 0], [5, 5], [2.5, 5]], 'round': 1.0, 'strips': 1, 'high': 3.0, 'lean': -0.5, 'wall': 'glazed', 'relief': [{'at': [1, 0.5, 15, 2.2], 'out': -0.05, 'glass': True, 'part': 'cabin window'}], 'roof': {'picture': 'tar', 'deep': 0.3, 'thick': 0.2}}}
        self.spec['pictures']['glazed'] = {'colour': [60, 60, 90], 'size': [18.0, 3.0]}; building.check('tower', self.spec); vertices, _, _, faces, spans = building.mesh(self.spec); self.assertEqual(building.loose(self.spec, vertices, spans), [])
        top = vertices[vertices[:, 2] > 7.1 - 1e-6]; np.testing.assert_allclose([top[:, 0].min(), top[:, 0].max()], [-7.5, -1.5], atol=1e-5); lit = [one['box'] for one in building.told(self.spec, vertices, faces, spans)['lit'] if one['part'] == 'cabin window']; self.assertEqual(len(lit), 8)
        self.assertGreater(max(high[1] for _, high in lit) - min(low[1] for low, _ in lit), 5.6)  # wider than at its foot

    def test_what_a_leaning_block_cannot_have_is_refused(self):
        hall = self.spec['blocks']['hall']
        for change, wrong in (({'lean': 3.0}, 'less than a quarter'), ({'lean': 0.3, 'relief': {'front': [{'at': [1, 0.6, 4, 3], 'out': -0.3, 'glass': True}]}}, 'no glass'), ({'lean': 0.3, 'relief': {'front': [{'at': [1, 0.6, 4, 3], 'out': -0.3, 'arch': 0.5}]}}, 'no arch')):
            with self.subTest(wrong), self.assertRaisesRegex(ValueError, wrong):
                building.check('tower', {**self.spec, 'blocks': {**self.spec['blocks'], 'hall': {**hall, **change}}})
        drum = self.spec['blocks']['drum']
        with self.assertRaisesRegex(ValueError, 'no lamp box'):
            building.check('tower', {**self.spec, 'blocks': {**self.spec['blocks'], 'drum': {**drum, 'lean': 0.2, 'parts': [{'on': 'front', 'box': [4, 2.3, 5, 2.5], 'out': [0, 0.1], 'skin': 'lamp', 'glow': True}]}}})

    def test_a_line_stands_on_a_block(self):
        drum = {key: value for key, value in self.spec['blocks']['drum'].items() if key not in ('at', 'relief')}
        with self.assertRaisesRegex(ValueError, 'is told on a block'):
            building.check('drum', {'shape': 'building', 'pictures': self.spec['pictures'], **drum, 'size': [9.0, 2.5, 3.0], 'walls': {'front': 'drum'}})


class BuildingTests(unittest.TestCase):
    def test_walls_with_a_relief_are_closed_and_look_outward(self):
        building.check('shop', spec()); vertices, normals, uvs, faces, _ = building.mesh(spec())
        places, index = np.unique(np.round(vertices, 4), axis=0, return_inverse=True); index = index.ravel(); edges = Counter(tuple(sorted((index[face[i]], index[face[(i + 1) % 3]]))) for face in faces for i in range(3))
        loose = [(places[a], places[b]) for (a, b), count in edges.items() if count != 2]
        # But for the foot, which stands on the ground, and the roof's own seams, laid in tiles inside the parapet.
        roof = lambda one: max(abs(one[0]) - 4.2, abs(one[1]) - 3.7) < 1e-3 and one[2] > 4.09
        self.assertEqual([one for one in loose if not (one[0][2] == one[1][2] == 0) and not (roof(one[0]) and roof(one[1]))], [])
        across = vertices[faces]; way = np.cross(across[:, 1] - across[:, 0], across[:, 2] - across[:, 0]); self.assertTrue((np.einsum('ij,ij->i', way, normals[faces].sum(axis=1)) > 0).all())
        self.assertTrue(np.allclose(vertices.min(0), [-4.62, -4.12, 0]) and np.allclose(vertices.max(0), [4.62, 4.12, 4.6]))  # the cornice, closed round every corner
        self.assertTrue(((np.abs(np.abs(vertices[:, 0]) - 4.62) < 1e-6) & (np.abs(np.abs(vertices[:, 1]) - 4.12) < 1e-6)).any())
        self.assertTrue((uvs >= 0).all() and (uvs <= 1).all())

    def test_a_place_on_a_wall_is_told_as_one_faces_it(self):
        size = [9.0, 8.0, 4.6]
        for index, wall in enumerate(building.WALLS):  # each wall ends where the next begins, going round to the right
            origin, along, outward = building._axes(size, wall); after, _, _ = building._axes(size, building.WALLS[(index + 1) % 4])
            self.assertTrue(np.allclose(origin + along * building.length(size, wall), after)); self.assertTrue(np.allclose(np.cross(-outward, [0, 0, 1]), along))
            self.assertAlmostEqual(float(np.degrees(np.arctan2(outward[1], outward[0])) % 360), building.FACING[wall])

    def test_a_wall_shows_its_picture_the_right_way_round(self):
        with small():
            vertices, normals, uvs, faces, _ = building.mesh(spec()); colour = building.maps(spec(), pictures())['base_color']; front = [index for index in range(len(vertices)) if normals[index][1] > 0.99 and abs(vertices[index][1] - 4) < 1e-6]
            left = [index for index in front if vertices[index][0] > 4.4]; right = [index for index in front if vertices[index][0] < -4.4]
            shade = lambda index: colour[min(int(uvs[index][1] * 512), 511), min(int(uvs[index][0] * 512), 511)]
            self.assertTrue(all(shade(index)[0] > shade(index)[2] for index in left) and all(shade(index)[0] < shade(index)[2] for index in right)); self.assertTrue(left and right)  # the viewer's left is +x

    def test_a_mirrored_wall_reads_its_picture_backwards(self):
        made = building._Made(spec()); building._walls(spec(), made); vertices, normals, uvs, _ = made.arrays(); x, _, wide, _ = made.spots['side']
        ends = {round(float(vertices[i][1]), 2): (uvs[i][0] * building.SIZE - x) / wide * 9 for i in range(len(vertices)) if normals[i][0] > 0.99 and abs(vertices[i][0] - 4.5) < 1e-6}
        self.assertAlmostEqual(ends[-4.0], 8.5, places=2); self.assertAlmostEqual(ends[4.0], 0.5, places=2)

    def test_the_parapets_inner_faces_take_a_plain_picture_where_one_is_stated(self):
        def lining(one):  # the picture the middle of the front parapet's inner face shows
            building.check('shop', one); vertices, normals, uvs, _, _ = building.mesh(one); spots, _ = building.layout(one)
            inner = [i for i in range(len(vertices)) if normals[i][1] < -0.99 and abs(vertices[i][1] - 3.7) < 1e-6]; u, v = uvs[inner].mean(0) * building.SIZE
            return [name for name, (x, y, wide, high) in spots.items() if x <= u <= x + wide and y <= v <= y + high]
        roof = spec()['roof']; self.assertEqual(lining(spec()), ['front']); self.assertEqual(lining(spec(roof={**roof, 'inside': 'side'})), ['side'])
        with self.assertRaisesRegex(ValueError, 'inside the parapet'):
            building.check('shop', spec(roof={**roof, 'inside': 'tar'}))

    def test_a_wall_is_drawn_after_the_sides_of_its_recesses(self):
        # The converter lights a texel by where the last face drawn with it stands: the reveals, drawn last, lit lines on the walls round the windows (2026-12-29).
        one = spec(); one['relief']['front'][1]['arch'] = 0.8; vertices, normals, uvs, faces, _ = building.mesh(one); x, y, wide, high = building.layout(one)[0]['front']; at = uvs[faces] * building.SIZE
        shown = np.flatnonzero(((at >= [x - 1, y - 1]) & (at <= [x + wide + 1, y + high + 1])).all((1, 2)) & (vertices[faces][:, :, 2].max(1) <= 4.1)); face = normals[faces[shown, 0]] @ [0, 1, 0] > 0.99
        self.assertTrue(face.any() and not face.all()); self.assertLess(shown[~face].max(), shown[face].min())

    def test_recesses_are_darkened_and_glass_shines(self):
        with small():
            made = building.maps(spec(), pictures()); spots, _ = building.layout(spec()); x, y, wide, high = spots['front']; look = lambda kind, u, z: made[kind][y + int((1 - z / 4.6) * high), x + int(u / 9 * wide)]
            self.assertLess(look('base_color', 5.2, 1.0)[2], 0.85 * look('base_color', 7.5, 1.0)[2]); self.assertLess(look('roughness', 2.5, 2.0), 0.5); self.assertGreater(look('roughness', 7.5, 2.0), 0.8)

    def test_an_arch_fills_the_corners_over_a_window(self):
        arched = spec(); arched['relief']['front'][1]['arch'] = 0.8; building.check('shop', arched); vertices, normals, _, faces, _ = building.mesh(arched)
        middle = vertices[faces].mean(1); ahead = [(4.5 - x, z) for (x, y, z), face in zip(middle, faces) if normals[face[0]][1] > 0.99 and abs(y - 4) < 1e-6]
        self.assertTrue(any(1 < u < 1.4 and 2.4 < z < 3 for u, z in ahead)); self.assertFalse(any(2 < u < 3 and z < 2.9 and z > 0.6 for u, z in ahead))
        across = vertices[faces]; way = np.cross(across[:, 1] - across[:, 0], across[:, 2] - across[:, 0]); self.assertTrue((np.einsum('ij,ij->i', way, normals[faces].sum(axis=1)) > 0).all())

    def test_the_corners_over_an_arch_are_painted_as_wall(self):
        arched = spec(); arched['relief']['front'][1]['arch'] = 0.8; light, glass = building.shades(arched, 'front', 900, 460); at = lambda u, z: (int((4.6 - z) * 100), int(u * 100))
        self.assertFalse(glass[at(1.1, 2.9)]); self.assertTrue(glass[at(2.5, 2.8)] and glass[at(1.1, 1.5)]); self.assertGreater(light[at(1.1, 2.9)], 0.95)

    def test_a_window_inside_an_arched_recess_leaves_the_corners_over_the_arch_wall(self):
        nested = spec(relief={**spec()['relief'], 'front': [{'at': [1, 0, 4, 3], 'out': -0.1, 'arch': 0.8}, {'at': [1.1, 0.6, 3.9, 2.95], 'out': -0.3, 'glass': True}, {'at': [3.6, 2.6, 4.4, 3.2], 'out': 0.1, 'glass': True}]}); building.check('shop', nested)
        light, glass = building.shades(nested, 'front', 900, 460); at = lambda u, z: (int((4.6 - z) * 100), int(u * 100)); self.assertFalse(glass[at(1.2, 2.9)]); self.assertGreater(light[at(1.2, 2.9)], 0.95); self.assertTrue(glass[at(2.5, 2)] and glass[at(3.8, 2.9)])  # the last stands before the corner

    def test_an_arch_keeps_off_the_buildings_corners(self):
        for at in ([0, 0, 3, 3], [6, 0, 9, 3], [3, 2, 5, 4.6]):
            with self.subTest(at), self.assertRaisesRegex(ValueError, 'reaches a corner or the top'):
                building.check('shop', spec(relief={**spec()['relief'], 'front': [{'at': at, 'out': -0.3, 'arch': 0.8}]}))

    def test_an_arch_is_filled_level_with_the_wall_round_it(self):
        made = lambda *rows: spec(relief={**spec()['relief'], 'front': list(rows)}); arch = {'at': [1, 0.6, 4, 3], 'out': -0.2, 'arch': 0.8}; bay = {'at': [0.5, 0, 5, 4], 'out': 0.15}
        for one, face in ((made(arch), 0), (made(bay, arch), 0.15), (made(bay, {**arch, 'face': 0.05}), 0.05), (made({**arch, 'out': -0.4}, {'at': [4, 0, 5, 3], 'out': -0.1}), -0.1)):
            with self.subTest(face=face):
                building.check('shop', one); vertices, normals, _, faces, _ = building.mesh(one); middle = vertices[faces].mean(1)
                self.assertTrue(any(1 < 4.5 - x < 1.15 and 2.5 < z < 3 and abs(y - 4 - face) < 1e-6 and normals[face_[0]][1] > 0.99 for (x, y, z), face_ in zip(middle, faces)))
        self.assertGreater(building.shades(made(bay, arch), 'front', 900, 460)[0][170, 110], 0.95)
        for wrong in (made(arch, {'at': [4, 0, 5, 3], 'out': -0.2}), made(arch, {'at': [0, 3, 9, 3.5], 'out': -0.2}), made({**arch, 'face': 0.3}), made({**arch, 'out': 0.1})):
            with self.subTest(wrong['relief']['front']), self.assertRaisesRegex(ValueError, 'the arch at'):
                building.check('shop', wrong)

    def test_recesses_of_two_walls_do_not_meet_inside(self):
        porch = lambda deep, right=8.8: {'at': [5.5, 0, right, 2.6], 'out': -deep}; window = lambda out, foot=0.8: {'at': [0.4, foot, 1.4, foot + 1.4], 'out': out}; made = lambda front, right, **more: spec(relief={**spec()['relief'], 'front': [front], 'right': [right]}, **more)
        for one in (made(porch(1.2), window(-0.2)), made(porch(0.4), window(-0.3)), made(porch(1.2), window(-0.3, 2.6)), made(porch(1.2), window(0.3)), made(porch(0.3, 9), {'at': [0, 0, 1.4, 2.6], 'out': -0.3})):
            with self.subTest(one['relief']):
                building.check('shop', one)
        with self.assertRaisesRegex(ValueError, 'the front wall and the right'):
            building.check('shop', made(porch(1.2), window(-0.3)))
        shallow = spec(size=[9.0, 5.0, 4.6], relief={'front': [{'at': [1, 0, 4, 3], 'out': -3}], 'rear': [{'at': [5, 0, 8, 3], 'out': -3}]})
        with self.assertRaisesRegex(ValueError, 'the front wall and the rear'):
            building.check('shop', shallow)

    def test_a_recess_does_not_break_through_the_parapet(self):
        made = lambda top, out: spec(relief={**spec()['relief'], 'front': [{'at': [3, 0, 6, top], 'out': out}]}); building.check('shop', made(4.6, -0.2)); building.check('shop', made(4.1, -0.5))
        for top, out in ((4.6, -0.5), (4.3, -0.3)):
            with self.subTest(top=top), self.assertRaisesRegex(ValueError, 'front wall reaches above the roof'):
                building.check('shop', made(top, out))

    def test_glass_on_a_picture_two_walls_show_is_stated_on_both(self):
        both = spec()['relief']; walls = {'front': 'front', 'right': 'side', 'rear': 'steel', 'left': 'side'}; pictures = {**spec()['pictures'], 'side': {'colour': [120, 70, 60], 'size': [8.0, 4.6]}, 'steel': {'colour': [90, 92, 96], 'size': [9.0, 4.6]}}
        pane = {'at': [2, 1, 4, 3], 'out': -0.2, 'glass': True, 'part': 'pane'}; made = lambda left: spec(walls=walls, pictures=pictures, relief={**both, 'right': [*both['right'], pane], 'left': [*both['left'], *left]})
        with self.assertRaisesRegex(ValueError, 'pane.*left wall too'):
            building.check('shop', made([]))
        pier = {'at': [2, 1, 2.8, 3], 'out': 0.1}; piered = made([pane]); piered['relief']['right'].append(pier); building.check('shop', piered); _, glass = building.shades(piered, 'side', 800, 460); self.assertTrue(glass[260, 240] and glass[260, 350])  # the pier is the right wall's alone
        with self.assertRaisesRegex(ValueError, 'nothing over it that this wall has not'):  # in the game the right wall's window was dark where the left wall's had the pier (2026-12-29)
            building.check('shop', made([pane, pier]))
        both_piered = made([pane, pier]); both_piered['relief']['right'].append(pier); building.check('shop', both_piered)
        arch = {**pane, 'arch': 0.5}; narrow = {'at': [2, 1, 2.4, 3], 'out': -0.2, 'glass': True}
        for right, left, fine in ((arch, arch, True), (arch, pane, True), (pane, arch, False), (narrow, narrow, True), (narrow, {**narrow, 'at': [2.01, 1, 2.39, 3]}, True), (narrow, {**narrow, 'at': [2.1, 1, 2.4, 3]}, False)):
            one = made([left]); one['relief']['right'][-1] = right
            with self.subTest(right=right, left=left):
                if fine:
                    building.check('shop', one)
                else:
                    self.assertRaisesRegex(ValueError, 'stays unlit', building.check, 'shop', one)

    def test_glass_another_wall_shows_is_stated_there_whole(self):
        both = spec()['relief']; pictures = {**spec()['pictures'], 'side': {'colour': [120, 70, 60], 'size': [14.0, 4.6]}, 'steel': {'colour': [90, 92, 96], 'size': [9.0, 4.6]}}; pane = lambda left, right: {'at': [left, 1, right, 3], 'out': -0.2, 'glass': True}
        for mirror in (False, True):  # the left wall shows the picture from 5 to 13 m
            made = lambda *right, left=(): spec(walls={'front': 'front', 'right': 'side', 'rear': 'steel', 'left': {'picture': 'side', 'from': 5.0, 'mirror': mirror}}, pictures=pictures, relief={**both, 'right': [*both['right'], pane(*right)], 'left': [*both['left'], *left]})
            there = lambda a, b: pane(8 - b, 8 - a) if mirror else pane(a, b)
            building.check('shop', made(2, 4.9)); building.check('shop', made(5.5, 7, left=[there(0.5, 2)]))
            for wrong in (made(4, 5.9), made(4, 5.9, left=[there(0, 0.9)]), made(5.5, 7, left=[there(1, 1.6)])):
                with self.subTest(mirror=mirror), self.assertRaisesRegex(ValueError, 'left wall too'):
                    building.check('shop', wrong)

    def test_a_cap_is_as_wide_as_the_longest_wall(self):
        capped = lambda size: spec(pictures={**spec()['pictures'], 'cap': {'colour': [90, 90, 90], 'size': size}}, roof={**spec()['roof'], 'cap': 'cap'}); building.check('shop', capped([9.0, 0.8]))
        for size in ([3.0, 0.8], [9.0, 0.3]):
            with self.assertRaisesRegex(ValueError, 'on the cap'):
                building.check('shop', capped(size))

    def test_a_recess_at_a_corner_is_no_deeper_than_the_strip_beside_it(self):
        made = lambda wide: spec(relief={**spec()['relief'], 'front': [{'at': [7, 0, 9, 3], 'out': -0.5}], 'right': [{'at': [0, 0, wide, 4.6], 'out': 0.1}]}); building.check('shop', made(0.6))
        with self.assertRaisesRegex(ValueError, 'right wall runs to the corner'):
            building.check('shop', made(0.2))

    def test_parts_stand_where_they_are_told(self):
        parts = [{'on': 'roof', 'box': [2, 0, 4, 1.2], 'out': [-4, -2.5], 'skin': 'steel'}, {'on': 'right', 'pipe': [[1, 0, 0.1], [1, 3, 0.1], [4, 3, 0.1]], 'thick': 0.1, 'skin': 'steel'},
                 {'on': 'roof', 'turned': [[0, 0.2], [1, 0.2], [1, 0]], 'at': [6, 0, -3], 'skin': 'steel'}, {'on': 'roof', 'rail': [[1, -1], [5, -1]], 'high': 1.0, 'skin': 'steel'},
                 {'on': 'front', 'plate': [5.5, 3.0, 7.5, 4.0], 'out': [0, 0.1], 'front': 'sign'}]
        full = spec(parts=parts); building.check('shop', full); vertices, normals, _, faces, spans = building.mesh(full, pictures()); boxes = [(vertices[a:b].min(0), vertices[a:b].max(0)) for a, b in spans]
        for (low, high), want in zip(boxes, ([[0.5, 0, 4.1], [2.5, 1.5, 5.3]], [[-4.65, 0, 0], [-4.55, 3.05, 3.05]], [[-1.7, 0.8, 4.1], [-1.3, 1.2, 5.1]], [[-0.525, 2.975, 4.1], [3.525, 3.025, 5.125]], [[-3, 4, 3], [-1, 4.1, 4]])):
            self.assertTrue(np.allclose(low, want[0], atol=0.03) and np.allclose(high, want[1], atol=0.03), (low, high, want))
        across = vertices[faces]; way = np.cross(across[:, 1] - across[:, 0], across[:, 2] - across[:, 0]); self.assertTrue((np.einsum('ij,ij->i', way, normals[faces].sum(axis=1)) > -1e-9).all())
        self.assertEqual(building.loose(full, vertices, spans), [])

    def test_a_plate_is_cut_to_its_outline(self):
        tops, feet = building._profile(pictures()['sign']); self.assertAlmostEqual(tops[0], 0.5, delta=0.03); self.assertAlmostEqual(tops[len(tops) // 2], 0, delta=0.03); self.assertTrue((feet > 0.97).all())

    def test_a_deep_plate_shows_a_roof_of_its_own_on_its_slopes(self):
        gable = Image.new('RGB', (440, 240), 'white'); ImageDraw.Draw(gable).polygon([(20, 220), (220, 20), (420, 220)], fill='navy'); plate = {'on': 'front', 'plate': [0.5, 4.6, 8.5, 6.6], 'out': [-6.0, 0], 'front': 'sign'}
        for top in (None, 'sheet'):
            one = spec(parts=[{**plate, **({'top': top} if top else {})}]); one['pictures'] = {**one['pictures'], 'sheet': {'colour': [90, 60, 50], 'size': [9.0, 6.0]}}; building.check('hangar', one)
            vertices, _, uvs, faces, spans = building.mesh(one, {**pictures(), 'sign': gable}); low, high = spans[0]; own = faces[(faces[:, 0] >= low) & (faces[:, 0] < high)]; way = np.cross(vertices[own[:, 1]] - vertices[own[:, 0]], vertices[own[:, 2]] - vertices[own[:, 0]]); slopes = own[way[:, 2] > 0.3 * np.linalg.norm(way, axis=1)]
            self.assertGreater(len(slopes), 100); place = building.layout(one)[0].get('sheet'); self.assertEqual(place is not None, top is not None)
            if place:  # all of it, from the left eave to the right one and from the front back
                shown = uvs[slopes.ravel()] * building.SIZE - place[:2]; self.assertTrue((shown > -1).all() and (shown < np.array(place[2:4]) + 1).all()); self.assertTrue((np.ptp(shown, axis=0) > 0.95 * np.array(place[2:4])).all())
        with self.assertRaisesRegex(ValueError, 'names the pictures it shows'):
            building.check('hangar', spec(parts=[{**plate, 'top': 'nothing'}]))

    def test_a_deep_plate_shows_a_ceiling_of_its_own_on_its_underside(self):
        """The T-Bird hangar (user, 2027-01-01: "the inside ceiling textures don't line up well either in the hangar"): a strip of the roof's edge was drawn out over each length of it."""
        gable = Image.new('RGB', (440, 240), 'white'); ImageDraw.Draw(gable).polygon([(20, 220), (20, 180), (220, 20), (420, 180), (420, 220), (220, 60)], fill='navy'); shown = []
        for near in (-6.0, -3.0):  # a length alone, and the front one of two whose ceiling runs on
            one = spec(parts=[{'on': 'front', 'plate': [0.5, 4.6, 8.5, 6.6], 'out': [near, 0], 'front': 'sign', 'top': 'sheet', 'under': 'ceiling'}]); one['pictures'] = {**one['pictures'], 'sheet': {'colour': [90, 60, 50], 'size': [9.0, -near]}, 'ceiling': {'colour': [70, 60, 50], 'size': [9.0, -near]}}; building.check('hangar', one)
            vertices, normals, uvs, faces, spans = building.mesh(one, {**pictures(), 'sign': gable}); low, high = spans[0]; own = faces[(faces[:, 0] >= low) & (faces[:, 0] < high)]; way = np.cross(vertices[own[:, 1]] - vertices[own[:, 0]], vertices[own[:, 2]] - vertices[own[:, 0]]); below = own[way[:, 2] < -0.3 * np.linalg.norm(way, axis=1)]
            x, y, wide, high = building.layout(one)[0]['ceiling']; at = (uvs[below.ravel()] * building.SIZE - [x, y]) / [wide, high]; self.assertTrue((at > -0.02).all() and (at < 1.02).all() and (np.ptp(at, axis=0) > 0.95).all())
            self.assertTrue((normals[below.ravel()][:, 2] < 0).all()); shown.append(np.corrcoef(at[:, 1], vertices[below.ravel()][:, 1])[0, 1])
        self.assertTrue((np.abs(shown) > 0.99).all() and shown[0] * shown[1] > 0)  # from the front back, the way the upper side runs

    def test_a_building_of_several_pages_is_drawn_that_much_finer(self):
        """Group 3 (user, 2027-01-01: "some of the textures are a little blurry"): walls drawn at 150 texels a metre shipped at 30 to 50."""
        whole = building.layout(spec())[1]
        for pages in (2, 3):
            one = spec(pages=pages); building.check('shop', one); places, scale = building.layout(one); self.assertAlmostEqual(scale / whole, building.PAGE * pages / building.SIZE, delta=0.03)
            _, _, uvs, _, _ = building.mesh(one); x, y, wide, high = places['front']; self.assertTrue((uvs >= 0).all() and (uvs <= 1).all()); self.assertLess(x + wide, building.PAGE * pages)
        with mock.patch.object(building, 'PAGE', 256):
            self.assertEqual({key: value.shape[:2] for key, value in building.maps(spec(pages=2), pictures()).items()}, dict.fromkeys(('base_color', 'metallic', 'roughness', 'normal'), (512, 512)))
        for wrong in (1, 5, 2.0, True):
            with self.assertRaisesRegex(ValueError, 'pages is 2 to 4'):
                building.check('shop', spec(pages=wrong))

    def test_no_side_of_a_plate_is_drawn_out(self):
        gable = Image.new('RGB', (440, 240), 'white'); ImageDraw.Draw(gable).polygon([(20, 220), (220, 20), (420, 220)], fill='navy'); plate = {'on': 'front', 'plate': [0.5, 4.6, 8.5, 6.6], 'front': 'sign'}
        for more in ({'out': [-0.1, 0.1], 'skin': 'steel'}, {'out': [-6.0, 0], 'top': 'sheet'}):  # a board's back, and the underside of a roof
            one = spec(parts=[{**plate, **more}]); one['pictures'] = {**one['pictures'], 'sheet': {'colour': [90, 60, 50], 'size': [9.0, 6.0]}}; vertices, _, uvs, faces, spans = building.mesh(one, {**pictures(), 'sign': gable})
            low, high = spans[0]; own = (faces[:, 0] >= low) & (faces[:, 0] < high); least, _, area, _ = convert.picture_grain(vertices, uvs, faces); usual = np.median(least[area > 1e-8])
            self.assertFalse((own & (area >= convert.STRETCH_AREA) & (least < usual * convert.STRETCH_SHARE)).any()); self.assertEqual(building._drawn(one, vertices, uvs, faces), {})

    def test_a_building_the_converter_would_cut_to_pieces_is_refused(self):
        one = spec(); one['pictures'] = {key: {**picture, 'fine': 0.1} if key == 'tar' else picture for key, picture in one['pictures'].items()}
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(building, 'DRAWN', 100):
            pictures(folder)
            with self.assertRaisesRegex(ValueError, r'so little of their picture.*tar \('):
                building.build('hut', one, folder, Path(folder) / 'out')
            self.assertFalse((Path(folder) / 'out').exists())

    def test_a_part_that_hangs_in_the_air_is_refused(self):
        adrift = spec(parts=[{'on': 'front', 'box': [1, 1, 2, 2], 'out': [0.5, 0.8], 'skin': 'steel', 'part': 'lamp'}])
        with tempfile.TemporaryDirectory() as folder:
            pictures(folder)
            with small(), self.assertRaisesRegex(ValueError, 'lamp'):
                building.build('shop', adrift, folder, Path(folder) / 'out')
        for one in ({'on': 'roof', 'box': [2, 0.4, 4, 1.2], 'out': [-4, -2.5], 'skin': 'steel'}, {'on': 'front', 'box': [1, 5, 2, 6], 'out': [0, 0.1], 'skin': 'steel'}):
            vertices, _, _, _, spans = building.mesh(spec(parts=[one])); self.assertEqual(building.loose(spec(parts=[one]), vertices, spans), [0])

    def test_a_part_is_held_by_the_wall_it_stands_before_not_by_its_furthest_relief(self):
        cornice = [{'at': [0, 4.2, 9, 4.6], 'out': 0.3}, {'at': [1, 0.6, 4, 3], 'out': -0.4}]; box = lambda at, out: {'on': 'front', 'box': at, 'out': out, 'skin': 'steel'}
        for part, adrift in ((box([6, 1, 7, 2], [0.25, 0.5]), True), (box([6, 1, 7, 2], [0, 0.5]), False), (box([6, 4.3, 7, 4.5], [0.3, 0.5]), False), (box([2, 1, 3, 2], [0, 0.2]), True), (box([2, 1, 3, 2], [-0.4, 0.2]), False), (box([3, 1, 5, 2], [0, 0.2]), False)):
            with self.subTest(part=part):
                one = spec(relief={**spec()['relief'], 'front': cornice}, parts=[part]); vertices, _, _, _, spans = building.mesh(one); self.assertEqual(building.loose(one, vertices, spans), [0] if adrift else [])

    def test_the_parapet_and_the_wall_over_an_arch_hold_a_part(self):
        relief = {**spec()['relief'], 'front': [{'at': [1, 0.6, 4, 3], 'out': -0.3, 'arch': 0.8}]}
        for at, out, adrift in (([1.1, 2.7, 1.2, 2.9], [0, 0.15], False), ([1.1, 2.7, 1.2, 2.9], [0.1, 0.25], True), ([2.4, 2.4, 2.6, 2.6], [0, 0.15], True), ([4, 4.6, 4.2, 4.8], [-8, 0], False), ([4, 4.2, 4.2, 4.4], [-0.5, -0.3], False), ([4, 4.2, 4.2, 4.4], [-0.7, -0.5], True)):
            with self.subTest(at=at, out=out):
                one = spec(relief=relief, parts=[{'on': 'front', 'box': at, 'out': out, 'skin': 'steel'}]); vertices, _, _, _, spans = building.mesh(one); self.assertEqual(building.loose(one, vertices, spans), [0] if adrift else [])

    def test_a_turned_part_faces_outward_whichever_end_it_is_told_from(self):
        rings = [[0, 0], [0, 0.2], [1, 0.1], [1, 0]]
        for told in (rings, rings[::-1]):
            one = spec(parts=[{'on': 'roof', 'turned': told, 'at': [6, 0, -3], 'skin': 'steel'}]); vertices, _, _, faces, spans = building.mesh(one); held = vertices[faces[faces[:, 0] >= spans[0][0]]] - vertices[spans[0][0]:].mean(0)
            self.assertAlmostEqual(np.einsum('ij,ij->i', np.cross(held[:, 0], held[:, 1]), held[:, 2]).sum() / 6, 0.0714, places=3)

    def test_a_dome_shows_one_bay_of_its_picture_round_and_round(self):
        rings = [[0, 3.0], [1.0, 2.6], [1.8, 1.4], [2.0, 0]]; part = {'on': 'roof', 'turned': rings, 'at': [4.5, 0, -4], 'sides': 24, 'wraps': 12, 'skin': 'bay', 'glow': True, 'part': 'dome'}
        one = spec(parts=[part]); one['pictures']['bay'] = {'colour': [250, 210, 140], 'size': [1.6, 3.6]}
        with small():
            building.check('dome', one); vertices, normals, uvs, faces, spans = building.mesh(one, pictures()); a, b = spans[0]; x, y, wide, high = building.layout(one)[0]['bay#0']; own = faces[(faces[:, 0] >= a) & (faces[:, 0] < b)]
            u = (uvs[a:b, 0] * 512 - x) / wide; v = 1 - (uvs[a:b, 1] * 512 - y) / high; foot = np.abs(vertices[a:b, 2] - vertices[a:b, 2].min()) < 1e-6; crown = vertices[a:b, 2] > vertices[a:b, 2].max() - 1e-6
        self.assertEqual(sorted(set(u.round(4))), [0.0, 0.5, 1.0]); np.testing.assert_allclose([v[foot].max(), v[crown].min()], [0, 1], atol=1e-6); self.assertGreater(len(own), 24 * 4)
        middle = vertices[a:b].mean(0); self.assertTrue((((vertices[a:b] - [middle[0], middle[1], vertices[a:b, 2].min() - 1]) * normals[a:b]).sum(1) > 0).all())
        for change in ({'sides': 25}, {'sides': 2, 'wraps': 1}, {'wraps': 0}):
            with self.subTest(change), self.assertRaisesRegex(ValueError, 'sides'):
                building.check('dome', {**one, 'parts': [{**part, **change}]})

    def test_a_part_under_the_ground_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            pictures(folder)
            with small(), self.assertRaisesRegex(ValueError, r'under the ground.*\(step\)'):
                building.build('shop', spec(parts=[{'on': 'front', 'box': [1, -0.5, 2, 1], 'out': [0, 0.2], 'skin': 'steel', 'part': 'step'}]), folder, Path(folder) / 'out')

    def test_the_converter_leaves_a_buildings_faces_as_they_are_wound(self):
        """The ledges of the Chavez Casino's wings (2026-12-31): turned over as seen from behind, each was a crack."""
        over = lambda vertices, faces: (np.asarray(faces)[:, [0, 2, 1]], len(faces))  # a look from outside that takes every face for one seen from behind
        with tempfile.TemporaryDirectory() as folder:
            pictures(folder); made = Path(folder) / 'out'
            with small():
                building.build('shop', spec(), folder, made)
            shape = lambda: convert.shape(made / 'model.glb', {'base_color': made / 'texture_0_base_color.png'}, height=4.6, square=False)
            with mock.patch.object(convert, 'turn_faces', over):
                self.assertEqual(shape()['facesTurned'], 0)
                (made / 'built.json').unlink(); self.assertGreater(shape()['facesTurned'], 0)  # a model from elsewhere is still looked over

    def test_the_record_tells_the_game_set_its_height_door_and_lights(self):
        lamp = {'on': 'front', 'box': [7, 2.5, 7.4, 2.7], 'out': [0, 0.4], 'skin': 'steel', 'glow': True, 'part': 'lamp'}; mast = {'on': 'roof', 'pipe': [[1, 0, -1], [1, 3, -1]], 'thick': 0.1, 'skin': 'steel'}
        with tempfile.TemporaryDirectory() as folder:
            pictures(folder)
            with small():
                record = building.build('shop', spec(parts=[lamp, mast]), folder, Path(folder) / 'out')
            self.assertEqual(json.loads((Path(folder) / 'out/built.json').read_text(encoding='utf-8')), record); points = convert.read_glb(Path(folder) / 'out/model.glb')[0]
        self.assertAlmostEqual(record['height'], 7.1); self.assertEqual([one['part'] for one in record['lit']], ['shop window', 'lamp']); self.assertEqual(record['door']['facing'], 90)
        self.assertAlmostEqual(record['door']['at'][1], 4 - (4.4 - 4.12) / 2, places=2)  # the lamp stands further out than the cornice behind: the middle of the bounds is off the building's
        self.assertAlmostEqual(float(np.ptp(points @ convert.TO_GAME.T, axis=0)[2]), 7.1, places=3)

    def test_every_box_told_as_lit_holds_a_place_of_the_maps(self):
        lamp = lambda wall, u: {'on': wall, 'box': [u, 2.5, u + 0.4, 2.7], 'out': [0, 0.3], 'skin': 'steel', 'glow': True, 'part': f'lamp {wall} {u}'}; pane = {'at': [1, 2.7, 3, 3.7], 'out': -0.1, 'glass': True, 'part': 'upper window'}; both = spec()['relief']
        one = spec(parts=[lamp('front', 7), lamp('front', 6), lamp('right', 2), lamp('left', 2)], walls={'front': 'front', 'right': 'side', 'rear': 'steel', 'left': {'picture': 'side', 'mirror': True}},
                   pictures={**spec()['pictures'], 'side': {'colour': [120, 70, 60], 'size': [8.0, 4.6]}, 'steel': {'colour': [90, 92, 96], 'size': [9.0, 4.6]}}, relief={**both, 'right': [*both['right'], pane], 'left': [*both['left'], {**pane, 'at': [5, 2.7, 7, 3.7]}]})
        building.check('shop', one); vertices, _, uvs, faces, spans = building.mesh(one); lit = building.told(one, vertices, faces, spans)['lit']; middle = np.append((vertices[:, :2].min(0) + vertices[:, :2].max(0)) / 2, 0)
        self.assertEqual([row['part'] for row in lit], ['shop window', 'upper window', 'lamp front 7', 'lamp front 6', 'lamp right 2', 'lamp left 2'])  # the window both walls show, told once
        where, covered = glow.position_map(vertices - middle, uvs, faces, 1024)
        for row in lit:
            self.assertTrue(glow.inside(where, covered, row['box']).any(), row['part'])

    def lit(self, one, name, wide=1024):
        """(which texels of a picture are glass, which lie in a lit box), as the converter finds them."""
        building.check('shop', one); vertices, _, uvs, faces, spans = building.mesh(one, pictures()); middle = np.append((vertices[:, :2].min(0) + vertices[:, :2].max(0)) / 2, 0); where, covered = glow.position_map(vertices - middle, uvs, faces, wide)
        within = np.any([glow.inside(where, covered, row['box']) for row in building.told(one, vertices, faces, spans)['lit']], axis=0); x, y, across, up = (round(value * wide / building.SIZE) for value in building.layout(one)[0][name])
        return (building.shades(one, name, across, up)[1] if name in one['pictures'] else None), within[y:y + up, x:x + across]

    def test_glass_the_roof_or_a_part_shows_again_is_refused(self):
        high = {**spec()['relief'], 'front': [{'at': [1, 2.6, 4, 4.2], 'out': -0.2, 'glass': True}]}; plain = {**spec()['pictures'], 'in': {'colour': [90, 90, 90], 'size': [9, 1]}}; roof = spec()['roof']; box = {'on': 'roof', 'box': [1, 0, 3, 1], 'out': [-3, -2], 'skin': 'steel'}
        for wrong in (spec(relief=high), spec(relief=high, roof={**roof, 'cap': 'front'}), spec(relief=high, pictures=plain, roof={**roof, 'inside': 'front', 'cap': 'in'}), spec(parts=[{**box, 'front': 'front'}])):
            with self.subTest(wrong['roof'], parts=wrong.get('parts')), self.assertRaisesRegex(ValueError, 'would stay dark.*the picture front'):
                building.check('shop', wrong)
        glass, lit = self.lit(spec(relief=high, pictures=plain, roof={**roof, 'inside': 'in'}), 'front'); self.assertTrue(glass.any()); self.assertLess((glass & ~lit).sum(), 0.01 * glass.sum())
        building.check('shop', spec(relief={**high, 'front': [{'at': [1, 2.6, 4, 3.8], 'out': -0.2, 'glass': True}]})); building.check('shop', spec(parts=[{**box, 'front': 'front', 'glow': True}, {**box, 'box': [4, 0, 5, 1], 'front': 'side'}]))  # what glows has a patch of its own

    def test_glass_before_the_corner_over_an_arch_is_lit(self):
        one = spec(relief={**spec()['relief'], 'front': [{'at': [1, 0, 4, 3], 'out': -0.1, 'arch': 0.8}, {'at': [3.6, 2.4, 4.4, 3.2], 'out': 0.1, 'glass': True}]}); glass, lit = self.lit(one, 'front'); self.assertTrue(glass.any()); self.assertLess((glass & ~lit).sum(), 0.02 * glass.sum())

    def test_a_glowing_tube_or_board_does_not_light_the_wall_it_hangs_on(self):
        tube = {'on': 'front', 'pipe': [[5.6, 2.6, 0.02], [5.6, 3.9, 0.02], [8.4, 3.9, 0.02], [8.4, 2.6, 0.02]], 'thick': 0.04, 'skin': 'steel', 'glow': True}; board = {'on': 'front', 'plate': [5.5, 3, 7.5, 4], 'out': [0, 0.1], 'front': 'sign', 'glow': True}; dark = {**spec()['relief'], 'front': []}
        for part, patch in ((tube, 'steel#0'), (board, 'sign#0'), ({'on': 'roof', 'pipe': [[2, 0.02, -2], [4, 0.02, -2], [4, 0.02, -4]], 'thick': 0.04, 'skin': 'steel', 'glow': True}, 'steel#0')):
            with self.subTest(part=part):
                one = spec(relief=dark, parts=[part]); self.assertEqual(self.lit(one, 'front')[1].sum(), 0); self.assertEqual(self.lit(one, 'tar')[1].sum(), 0); self.assertTrue(self.lit(one, patch)[1].any())
        self.assertGreater(self.lit(spec(relief=dark, parts=[board]), 'sign#0')[1].mean(), 0.7)  # its face, not its back, which shows the same picture

    def test_a_glowing_tube_keeps_its_light_off_whatever_it_lies_on(self):
        tube = lambda on, *line: {'on': on, 'pipe': list(line), 'thick': 0.04, 'skin': 'steel', 'glow': True}; case = {'on': 'roof', 'box': [2, 0, 4, 1], 'out': [-4, -2], 'skin': 'steel', 'top': 'lid'}; more = {**spec()['pictures'], 'lid': {'colour': [230, 230, 230], 'size': [2, 2]}}
        for what, parts, picture in (('the top of the parapet', [tube('front', [1, 4.62, -0.1], [8, 4.62, -0.1], [8, 4.62, -0.25])], 'front'), ('its inner face', [tube('roof', [2, 0.3, -0.32], [4, 0.3, -0.32], [4, 0.1, -0.32])], 'front'),
                                     ('another part', [case, tube('roof', [2.2, 1.02, -3.8], [3.8, 1.02, -3.8], [3.8, 1.02, -2.2])], 'lid')):
            with self.subTest(what):
                one = spec(relief={**spec()['relief'], 'front': []}, pictures=more, parts=parts); self.assertEqual(self.lit(one, picture)[1].sum(), 0); self.assertTrue(self.lit(one, f'steel#{len(parts) - 1}')[1].any())

    def test_a_glowing_tube_is_lit_wherever_one_sees_it(self):
        for wall in building.WALLS:  # its back shows the picture its front does, and lies on the wall
            for line in ([[2, 1, 0.02], [2, 3, 0.02]], [[2, 2, 0.02], [5, 2, 0.02]])[:2 if wall == 'right' else 1]:
                with self.subTest(wall=wall, line=line):
                    one = spec(relief={}, parts=[{'on': wall, 'pipe': line, 'thick': 0.04, 'skin': 'steel', 'glow': True}]); vertices, normals, uvs, faces, spans = building.mesh(one); x, y, wide, high = (value / building.SIZE for value in building.layout(one)[0]['steel#0']); lit = self.lit(one, 'steel#0')[1]
                    seen = faces[(faces[:, 0] >= spans[0][0]) & (normals[faces].mean(1) @ building._axes(one['size'], wall)[2] > 0.3)]; at = (uvs[seen].mean(1) - [x, y]) / [wide, high] * lit.shape[::-1]; self.assertGreater(lit[at[:, 1].astype(int), at[:, 0].astype(int)].mean(), 0.97)

    def test_what_stands_within_a_glowing_tube_is_refused(self):
        tube = {'on': 'front', 'pipe': [[5.6, 2.6, 0.02], [5.6, 3.9, 0.02], [8.4, 3.9, 0.02], [8.4, 2.6, 0.02]], 'thick': 0.04, 'skin': 'steel', 'glow': True, 'part': 'neon'}; board = lambda far: {'on': 'front', 'box': [5.7, 2.7, 8.3, 3.8], 'out': [0, far], 'skin': 'steel', 'part': 'board'}; legs = [{**tube, 'pipe': tube['pipe'][index:index + 2]} for index in range(3)]
        with tempfile.TemporaryDirectory() as folder, small():
            pictures(folder)
            for index, (wrong, words) in enumerate(((dict(parts=[tube, board(0.03)]), r'\(board\) in part 0 \(neon\)'), (dict(parts=[tube], relief={**spec()['relief'], 'front': [{'at': [6, 0, 7, 4], 'out': 0.02}]}), 'a wall or the roof in part 0'))):
                with self.subTest(words), self.assertRaisesRegex(ValueError, 'would be lit with it.*' + words):
                    building.build('shop', spec(**wrong), folder, Path(folder) / f'wrong{index}')
            building.build('shop', spec(parts=[*legs, board(0.03)]), folder, Path(folder) / 'legs'); building.build('shop', spec(parts=[tube]), folder, Path(folder) / 'alone')

    def test_what_a_building_cannot_be_is_refused(self):
        wrong = [dict(size=[9, 8]), dict(walls={'front': 'front'}), dict(extra=1), dict(roof={'picture': 'none', 'deep': 0.5, 'thick': 0.3}), dict(door={'on': 'front', 'at': 12}), dict(relief={'front': [{'at': [1, 0, 12, 2], 'out': 1}]}),
                 dict(size=[10.0, 8.0, 4.6]), dict(size=[9.0, 8.0, 5.6]), dict(parts=[{'on': 'front', 'box': [1, 1, 2, 2], 'out': [0, 0.1]}]), dict(parts=[{'on': 'front', 'plate': [1, 1, 2, 2], 'out': [0, 0.1], 'front': 'front'}]),
                 dict(parts=[{'on': 'front', 'facing': 'rear', 'box': [1, 1, 2, 2], 'out': [0, 0.1], 'skin': 'steel'}]), dict(relief={'front': [{'at': [1, 0, 2, 2], 'out': 0.2, 'arch': 0.5}]}), dict(relief={'front': [{'at': [1, 0, 2, 2], 'out': -0.2, 'arch': 0.5, 'face': 'wall'}]})]
        for changes in wrong:
            with self.subTest(changes), self.assertRaises(ValueError):
                building.check('shop', spec(**changes))

    def test_the_shipped_buildings_are_sound_and_bear_no_name_backwards(self):
        every = json.loads((SETS / 'street-fronts-building.json').read_text(encoding='utf-8'))['buildings']; self.assertEqual(len(every), 5)
        for name, one in every.items():
            with self.subTest(name):
                board = Image.new('RGB', (100, 100), 'white'); board.paste('navy', (5, 5, 95, 95)); drawn = {part['front']: board for part in one['parts'] if 'plate' in part}
                building.check(name, one); vertices, _, _, faces, spans = building.mesh(one, drawn); self.assertEqual(building.loose(one, vertices, spans), []); self.assertEqual(building._level(one, vertices, faces, spans), []); self.assertLess(len(faces), 12000)
                self.assertTrue(all(part['turned'][0][1] == 0 for part in one['parts'] if part.get('part') == 'lantern cap'))  # closed underneath: one stands below them
                self.assertTrue(all(shown.get('picture') != 'front' for shown in one['walls'].values() if isinstance(shown, dict) and shown.get('mirror')))

    def test_a_drawing_off_its_metres_is_refused(self):
        with small(), self.assertRaisesRegex(ValueError, 'front.*too tall'):
            building.maps(spec(), {**pictures(), 'front': Image.new('RGB', (600, 460), 'red')})


if __name__ == '__main__':
    unittest.main()
