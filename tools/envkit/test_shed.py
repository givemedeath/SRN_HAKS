import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image, ImageDraw

from tools.envkit import shed

SETS = Path(__file__).resolve().parent / 'sets'


def spec(**changes):
    faces = {'front': {'reference': 'front.png', 'corners': [[0.1, 0.4], [0.9, 0.4], [0.9, 0.9], [0.1, 0.9]]},
             'rear': {'reference': 'front.png', 'corners': [[0.1, 0.4], [0.9, 0.4], [0.9, 0.9], [0.1, 0.9]]},
             'side': {'reference': 'flat.png'}, 'roof': {'reference': 'flat.png'}}
    return {'size': [8.0, 12.0, 5.0, 8.0], 'faces': faces, **changes}


def pictures(folder):
    """A gable wall drawn square on (red, on white: its rectangle from 0.4 to 0.9 down, its peak at the top middle), and a
    flat green elevation with a white margin."""
    front = Image.new('RGB', (400, 400), 'white'); draw = ImageDraw.Draw(front)
    draw.polygon([(40, 360), (360, 360), (360, 160), (200, 40), (40, 160)], fill=(200, 30, 30)); front.save(Path(folder) / 'front.png')
    flat = Image.new('RGB', (400, 200), 'white'); ImageDraw.Draw(flat).rectangle([20, 20, 379, 179], fill=(30, 160, 60)); flat.save(Path(folder) / 'flat.png')


class ShedTests(unittest.TestCase):
    def test_the_shed_is_its_size_and_closed_but_for_its_floor(self):
        vertices, normals, uvs, faces = shed.mesh(spec())
        self.assertTrue(np.allclose(vertices.min(axis=0), [-4, -6, 0]) and np.allclose(vertices.max(axis=0), [4, 6, 8]))
        self.assertEqual(len(faces), 2 * 3 + 2 * 2 + 2 * 2)  # two gable walls of three faces, two side walls, two slopes
        for face in faces:  # each face is wound to its normal, which points out of the shed
            a, b, c = vertices[face]; normal = np.cross(b - a, c - a)
            self.assertGreater(normal @ normals[face[0]], 0); self.assertGreater(normal @ (vertices[face].mean(axis=0) - [0, 0, 3]), 0)
        self.assertTrue((uvs >= 0).all() and (uvs <= 1).all())

    def test_a_flat_roof_makes_a_box(self):
        flat = spec(size=[8.0, 12.0, 5.0, 5.0]); shed.check('box', flat); vertices, normals, uvs, faces = shed.mesh(flat)
        self.assertTrue(np.allclose(vertices.min(axis=0), [-4, -6, 0]) and np.allclose(vertices.max(axis=0), [4, 6, 5]))
        self.assertEqual(len(faces), 5 * 2)  # four walls and the roof
        for face in faces:
            a, b, c = vertices[face]; normal = np.cross(b - a, c - a)
            self.assertGreater(normal @ normals[face[0]], 0); self.assertGreater(normal @ (vertices[face].mean(axis=0) - [0, 0, 2]), 0)
        self.assertEqual(shed.measures(flat)['roof'], (8.0, 12.0))
        top = [index for index in range(len(vertices)) if normals[index][2] == 1]; spots, _ = shed.layout(flat); left, upper, wide, high = spots['roof']
        for index in top:  # seen from above with the front at the foot: +x is the picture's left, the front its foot
            across = (uvs[index][0] * shed.SIZE - left) / wide; down = (uvs[index][1] * shed.SIZE - upper) / high
            self.assertEqual((across < 0.5, down > 0.5), (vertices[index][0] > 0, vertices[index][1] > 0))
        peaked = spec(size=[8.0, 12.0, 5.0, 5.0]); peaked['faces']['front']['peak'] = [0.5, 0.1]
        with self.assertRaises(ValueError):
            shed.check('box', peaked)
        with tempfile.TemporaryDirectory() as folder:
            pictures(folder); colour, past = shed.face_picture('front', flat, Image.open(Path(folder) / 'front.png'))
            striped = Image.new('RGB', (400, 200), (255, 255, 255)); pixels = striped.load()
            for across in range(40, 360):
                for down in range(20, 180):
                    pixels[across, down] = (200, 30, 30) if across < 42 or across >= 358 else (30, 30, 200)
            striped.save(Path(folder) / 'front.png'); ends, _ = shed.face_picture('front', flat, Image.open(Path(folder) / 'front.png'))
        self.assertTrue((colour[..., 0] > 0.6).all())  # the wall's rectangle alone, no gable over it
        middle = ends[ends.shape[0] // 2]  # a wall that reaches the face's ends keeps them: nothing is carried out over them
        self.assertTrue(middle[2, 0] > 0.6 and middle[-3, 0] > 0.6 and middle[len(middle) // 2, 2] > 0.6)

    def test_the_faces_share_the_maps_at_one_scale_without_overlap(self):
        spots, scale = shed.layout(spec()); taken = np.zeros((shed.SIZE, shed.SIZE), int)
        for name, (across, up) in shed.measures(spec()).items():
            left, top, wide, high = spots[name]
            self.assertEqual((wide, high), (int(across * scale), int(up * scale)))
            taken[top - shed.PAD:top + high + shed.PAD, left - shed.PAD:left + wide + shed.PAD] += 1
        self.assertEqual(taken.max(), 1); self.assertGreater(taken.mean(), 0.5)  # no two faces on a pixel, most of the map used

    def test_a_gable_wall_is_carried_up_to_its_peak_and_filled_out_past_its_roof_lines(self):
        with tempfile.TemporaryDirectory() as folder:
            pictures(folder); colour, past = shed.face_picture('front', spec(), Image.open(Path(folder) / 'front.png'))
        high, wide = colour.shape[:2]
        self.assertLess(past, 0.01)
        row = high // 10  # a little under the peak, clear of the drawing's soft edge
        self.assertGreater(colour[row, wide // 2, 0], 0.7); self.assertLess(colour[row, wide // 2, 1], 0.2)  # under the peak is wall
        self.assertGreater(colour[row, 2, 0], 0.6); self.assertLess(colour[row, 2, 1], 0.4)  # and so is what lies past the roof line

    def test_background_under_a_roof_line_is_filled_over(self):
        with tempfile.TemporaryDirectory() as folder:
            pictures(folder); low = Image.open(Path(folder) / 'front.png').convert('RGB')
        ImageDraw.Draw(low).polygon([(40, 160), (200, 40), (360, 160), (200, 52)], fill='white')  # the drawn roof edge lies under the stated one
        colour, past = shed.face_picture('front', spec(), low); high, wide = colour.shape[:2]
        self.assertGreater(past, 0.0); inside = shed.gable(wide, high, spec())
        self.assertFalse(((colour.min(axis=2) > 0.6) & inside)[high // 10:].any())  # no white is left inside the wall

    def test_background_along_the_foot_and_at_the_peak_is_filled_over(self):
        deep = spec(); deep['faces']['front']['corners'] = [[0.1, 0.4], [0.9, 0.4], [0.9, 0.92], [0.1, 0.92]]; deep['faces']['front']['peak'] = [0.5, 0.08]
        with tempfile.TemporaryDirectory() as folder:  # the foot and the peak are stated a little past the drawn ones
            pictures(folder); colour, past = shed.face_picture('front', deep, Image.open(Path(folder) / 'front.png'))
        high, wide = colour.shape[:2]; inside = shed.gable(wide, high, deep)
        self.assertGreater(past, 0.0); self.assertFalse(((colour.min(axis=2) > 0.6) & inside).any())  # white at neither

    def test_a_steep_gable_has_no_background_at_its_peak(self):
        steep = spec(size=[2.0, 8.0, 3.0, 9.0])  # its peak lies far above the drawn one, and above the picture
        with tempfile.TemporaryDirectory() as folder:
            pictures(folder); colour, _ = shed.face_picture('front', steep, Image.open(Path(folder) / 'front.png'))
        high, wide = colour.shape[:2]
        self.assertFalse(shed.gable(wide, high, steep)[0].any())  # an even number of pixels across, so its top row holds no wall at all
        top = colour[:shed.INSET + 1]; self.assertTrue((top[..., 0] > 0.6).all() and (top[..., 1] < 0.4).all())  # and is wall all the same

    def test_a_flat_elevation_is_taken_by_its_subject(self):
        with tempfile.TemporaryDirectory() as folder:
            pictures(folder); colour, past = shed.face_picture('side', spec(), Image.open(Path(folder) / 'flat.png'))
        self.assertEqual(past, 0.0); self.assertTrue((colour[..., 1] > 0.5).all())

    def test_a_wall_past_the_building_is_refused(self):
        wide = spec(); wide['faces']['front']['corners'] = [[0.0, 0.4], [1.0, 0.4], [1.0, 0.95], [0.0, 0.95]]
        with tempfile.TemporaryDirectory() as folder:
            pictures(folder); images = {face: Image.open(Path(folder) / wide['faces'][face]['reference']).convert('RGB') for face in shed.FACES}
            with self.assertRaisesRegex(ValueError, 'background'):
                shed.maps(wide, images)

    def test_a_square_on_picture_of_other_proportions_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            pictures(folder); images = {face: Image.open(Path(folder) / spec()['faces'][face]['reference']).convert('RGB') for face in shed.FACES}
            self.assertLess(abs(shed.stretch('side', spec(), images['side'])), shed.STRETCH); self.assertEqual(round(shed.stretch('front', spec(), images['front']), 6), 0)
            angled = spec(); angled['faces']['front']['corners'] = [[0.1, 0.4], [0.9, 0.45], [0.9, 0.9], [0.1, 0.95]]
            self.assertIsNone(shed.stretch('front', angled, images['front']))  # seen at an angle: its corners say nothing of its proportions
            square = Image.new('RGB', (400, 400), 'white'); ImageDraw.Draw(square).rectangle([20, 20, 379, 379], fill=(30, 160, 60))  # 1 to 1, for a wall of 12 by 5 m
            self.assertLess(shed.stretch('side', spec(), square), -0.5)
            with self.assertRaisesRegex(ValueError, 'side face.*too tall'):
                shed.maps(spec(), {**images, 'side': square})
            kept = spec(); kept['faces']['side']['stretch'] = 0.2; shed.check('kept', kept)
            with self.assertRaisesRegex(ValueError, 'too tall'):  # a stretch seen and accepted is stated, and still bounds the face
                shed.proportioned('kept', 'side', kept, square)
            for share in (0.05, 0.3, True):
                kept['faces']['side']['stretch'] = share
                with self.assertRaises(ValueError):
                    shed.check('kept', kept)
            wide = Image.new('RGB', (400, 200), 'white'); ImageDraw.Draw(wide).rectangle([20, 35, 379, 164], fill=(30, 160, 60)); kept['faces']['side']['stretch'] = -0.2
            shed.check('kept', kept)
            with self.assertRaisesRegex(ValueError, 'too wide'):  # accepted too tall is not accepted too wide
                shed.proportioned('kept', 'side', kept, wide)
            kept['faces']['side']['stretch'] = 0.2
            with self.assertRaisesRegex(ValueError, 'too wide'):
                shed.proportioned('shed', 'side', spec(), wide)
            shed.proportioned('kept', 'side', kept, wide)

    def test_a_wall_carried_past_its_picture_is_refused(self):
        tall = spec(); tall['faces']['front']['corners'] = [[0.1, 0.1], [0.9, 0.1], [0.9, 0.9], [0.1, 0.9]]  # its peak lies above the picture
        with tempfile.TemporaryDirectory() as folder:
            pictures(folder); red = Image.new('RGB', (400, 400), (200, 30, 30)); ImageDraw.Draw(red).rectangle([0, 0, 399, 5], fill='white')
            colour, past = shed.face_picture('front', tall, red)
            self.assertGreater(past, shed.BACKGROUND)  # what the picture does not hold counts as background, not as wall
            images = {face: Image.open(Path(folder) / tall['faces'][face]['reference']).convert('RGB') for face in shed.FACES}
            with self.assertRaisesRegex(ValueError, 'background'):
                shed.maps(tall, {**images, 'front': red})

    def test_check_refuses_what_it_cannot_build(self):
        shed.check('good', spec()); peaked = spec(); peaked['faces']['front']['peak'] = [0.5, 0.1]; shed.check('good', peaked)
        low = spec(size=[8.0, 12.0, 5.0, 4.0]); sided = spec(); sided['faces']['side']['peak'] = [0.5, 0.1]
        bare = spec(); del bare['faces']['rear']['corners']; pathed = spec(); pathed['faces']['roof']['reference'] = 'a/b.png'
        turned = spec(); turned['faces']['front']['corners'] = turned['faces']['front']['corners'][::-1]  # counter-clockwise
        three = spec(); three['faces']['rear']['corners'] = three['faces']['rear']['corners'][:3]
        ragged = spec(); ragged['faces']['side']['corners'] = [[0.1, 0.1], [0.9], [0.9, 0.9], [0.1, 0.9]]
        for bad in (low, sided, bare, pathed, turned, three, ragged, spec(shape='shed'), {'size': [8.0, 12.0, 5.0, 8.0], 'faces': {}}):
            with self.assertRaises(ValueError):
                shed.check('bad', bad)
        for name in ('../x', 'a/b', 'Hut', '', None):  # a shed's name is its folder's
            with self.assertRaisesRegex(ValueError, 'named as its folder'):
                shed.check(name, spec())

    def test_build_writes_a_model_folder_and_its_record(self):
        with tempfile.TemporaryDirectory() as folder:
            pictures(folder); record = shed.build('hut', spec(), folder, Path(folder) / 'out' / 'hut'); made = Path(folder) / 'out' / 'hut'
            self.assertEqual(sorted(path.name for path in made.iterdir()),
                             ['built.json', 'model.glb', 'texture_0_base_color.png', 'texture_0_metallic.png', 'texture_0_normal.png', 'texture_0_roughness.png'])
            self.assertEqual(json.loads((made / 'built.json').read_text(encoding='utf-8')), record)
            self.assertEqual((record['shape'], record['size'], sorted(record['referenceSha256'])), ('shed', [8.0, 12.0, 5.0, 8.0], sorted(shed.FACES)))
            with Image.open(made / 'texture_0_base_color.png') as colour:
                self.assertEqual(colour.size, (shed.SIZE, shed.SIZE))
            with self.assertRaisesRegex(ValueError, 'fresh'):
                shed.build('hut', spec(), folder, made)

    def test_the_command_builds_a_shed_named_twice_once(self):
        with tempfile.TemporaryDirectory() as folder:
            given = ['--set', str(Path(folder) / 'set.json'), '--references', folder, '--output', str(Path(folder) / 'out')]
            (Path(folder) / 'set.json').write_text(json.dumps({'set': 'x', 'sheds': {'hut': spec()}}), encoding='utf-8')
            record = {'size': spec()['size'], 'pixelsPerMetre': 1.0}  # the build itself has its own test: here it is only counted
            with mock.patch.object(shed, 'build', return_value=record) as build, contextlib.redirect_stdout(io.StringIO()) as said:
                shed.main(given + ['--shed', 'hut', '--shed', 'hut'])
            self.assertEqual((build.call_count, len(said.getvalue().splitlines())), (1, 1))
            self.assertEqual(build.call_args.args, ('hut', spec(), folder, Path(folder) / 'out' / 'hut'))
            with self.assertRaisesRegex(ValueError, 'Not in the set'):
                shed.main(given + ['--shed', 'barn'])
            from tools.envkit import __main__ as command  # `envkit built` takes a set of sheds as it takes a set of props
            with mock.patch.object(shed, 'build', return_value=record) as build, contextlib.redirect_stdout(io.StringIO()):
                command.main(['built'] + given + ['--prop', 'hut'])
            self.assertEqual(build.call_args.args, ('hut', spec(), folder, Path(folder) / 'out' / 'hut'))
            (Path(folder) / 'set.json').write_text(json.dumps({'models': {}}), encoding='utf-8')  # another kind of set file
            with self.assertRaisesRegex(ValueError, 'states its set and its sheds'):
                shed.main(given)

    def test_the_shipped_sets_of_sheds_are_buildable(self):
        found = sorted(SETS.glob('*-shed.json')); self.assertTrue(found)
        for path in found:
            data = json.loads(path.read_text(encoding='utf-8')); self.assertEqual(set(data), {'set', 'sheds'})
            self.assertTrue((SETS / f"{data['set']}.json").is_file())
            for name, one in data['sheds'].items():
                shed.check(name, one); shed.mesh(one)


if __name__ == '__main__':
    unittest.main()
