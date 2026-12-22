import contextlib
import io
import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from tools.envkit import __main__ as command, drawing


def bars(size=(400, 600)):
    """A grey door on white: a frame, three bars with two white gaps between them, a small white speck on the frame."""
    image = Image.new('RGB', size, 'white'); draw = ImageDraw.Draw(image)
    draw.rectangle([50, 50, 349, 549], fill=(90, 95, 100))  # the door
    draw.rectangle([100, 150, 169, 449], fill=(255, 255, 255)); draw.rectangle([230, 150, 299, 449], fill=(226, 226, 226))  # a gap of white, and one of a `-filled` drawing's off-white
    draw.rectangle([60, 60, 65, 65], fill=(255, 255, 255))  # a highlight
    return image


class DrawingTests(unittest.TestCase):
    def test_the_white_between_bars_is_cut_out_and_the_ground_and_small_specks_are_left(self):
        made, told = drawing.cut(bars(), least=150); self.assertEqual(made.mode, 'RGBA'); alpha = np.asarray(made)[..., 3]
        self.assertEqual((told['pieces'], told['dropped']), (2, 1))
        self.assertTrue((alpha[160:440, 105:165] == 0).all()); self.assertTrue((alpha[160:440, 235:295] == 0).all())  # both gaps, the off-white one too
        self.assertEqual(int((alpha == 0).sum()), 2 * 70 * 300); self.assertAlmostEqual(told['share'], 2 * 70 * 300 / (400 * 600), places=4)
        self.assertTrue((alpha[:40] == 255).all())  # the drawing's ground is no gap
        self.assertEqual(alpha[62, 62], 255)  # nor a speck under `least`
        self.assertLess(np.asarray(made)[300, 130, :3].max(), 40)  # dark under the gap, so a filtered edge shows no white
        solid, _ = drawing.cut(bars(), 'dark'); self.assertEqual(solid.mode, 'RGB'); self.assertLess(np.asarray(solid)[300, 130].max(), 40)
        self.assertEqual(tuple(np.asarray(solid)[300, 200]), (90, 95, 100))  # a bar is as it was
        again, _ = drawing.cut(bars()); self.assertEqual(again.tobytes(), made.tobytes())  # the same picture each time

    def test_a_drawing_cut_in_one_part_and_then_in_another_keeps_the_first_cut(self):
        # Review of PR 275: the second cut took the picture as RGB, and the first cut's dark texels are no white to find again.
        left, _ = drawing.cut(bars(), regions=[[0.0, 0.0, 0.5, 1.0]]); both, told = drawing.cut(left, regions=[[0.5, 0.0, 1.0, 1.0]]); alpha = np.asarray(both)[..., 3]
        self.assertEqual(told['pieces'], 1); self.assertTrue((alpha[160:440, 105:165] == 0).all()); self.assertTrue((alpha[160:440, 235:295] == 0).all())
        whole, _ = drawing.cut(bars()); self.assertEqual(both.tobytes(), whole.tobytes())  # as cut in one go
        dark, _ = drawing.cut(left, 'dark', regions=[[0.5, 0.0, 1.0, 1.0]]); pixels = np.asarray(dark)  # a shelf painted dark beside bars cut open
        self.assertEqual(dark.mode, 'RGBA'); self.assertTrue((pixels[160:440, 105:165, 3] == 0).all()); self.assertTrue((pixels[160:440, 235:295, 3] == 255).all()); self.assertLess(pixels[300, 260, :3].max(), 40)
        solid = bars().convert('RGBA'); plain, _ = drawing.cut(solid, 'dark'); self.assertEqual(plain.mode, 'RGB')  # an alpha channel that hides nothing asks for none

    def test_a_gap_is_looked_for_only_where_asked(self):
        made, told = drawing.cut(bars(), regions=[[0.0, 0.0, 0.5, 1.0]]); alpha = np.asarray(made)[..., 3]
        self.assertEqual(told['pieces'], 1); self.assertTrue((alpha[160:440, 105:165] == 0).all()); self.assertTrue((alpha[160:440, 235:295] == 255).all())
        for bad in ([[0.5, 0, 0.2, 1]], [[0, 0, 1, 1.5]], [[0, 0, 1]], 'all'):
            with self.assertRaisesRegex(ValueError, 'region'):
                drawing.cut(bars(), regions=bad)
        with self.assertRaisesRegex(ValueError, 'open or dark'):
            drawing.cut(bars(), 'clear')
        with self.assertRaisesRegex(ValueError, 'least'):
            drawing.cut(bars(), least=0)

    def test_a_soft_edge_round_a_gap_leaves_no_pale_line(self):
        image = bars(); draw = ImageDraw.Draw(image); draw.rectangle([98, 148, 99, 451], fill=(200, 200, 200)); draw.rectangle([170, 148, 171, 451], fill=(200, 200, 200))  # the bars' soft edges
        made, _ = drawing.cut(image); pixels = np.asarray(made)
        self.assertLess(pixels[300, 99, :3].max(), 100); self.assertEqual(pixels[300, 99, 3], 255)  # darkened, and solid
        self.assertEqual(tuple(pixels[300, 95, :3]), (90, 95, 100))  # the bar beyond it is as it was

    def test_a_prop_is_drawn_out_between_its_bands_and_the_rest_keeps_its_size(self):
        image = Image.new('RGBA', (200, 400), (255, 255, 255, 255)); draw = ImageDraw.Draw(image)
        draw.rectangle([40, 50, 159, 89], fill=(40, 40, 200, 255)); draw.rectangle([40, 90, 159, 289], fill=(200, 40, 40, 255)); draw.rectangle([40, 290, 159, 349], fill=(40, 200, 40, 255))  # rail, cloth, hem
        draw.rectangle([90, 60, 109, 79], fill=(20, 20, 24, 0))  # a gap in the rail
        bands = [[40 / 300, 240 / 300]]; made = drawing.lengthen(image, bands, 1.5); pixels = np.asarray(made)
        self.assertEqual(made.size, (200, 500))  # 200 rows of cloth became 300
        self.assertEqual(tuple(pixels[70, 60]), (40, 40, 200, 255)); self.assertEqual(tuple(pixels[240, 60]), (200, 40, 40, 255)); self.assertEqual(tuple(pixels[420, 60]), (40, 200, 40, 255))
        self.assertEqual(int((pixels[..., 2] == 200).any(axis=1).sum()), 40); self.assertEqual(int((pixels[..., 1] == 200).any(axis=1).sum()), 60)  # the rail and the hem at their size
        self.assertEqual(int((pixels[..., 3] == 0).sum()), 20 * 20); self.assertEqual(set(np.unique(pixels[..., 3]).tolist()), {0, 255})  # the gap at its size, none half see-through
        # An elevation that states its corners is drawn out between them, not between the rows of what the picture shows
        # (review of PR 275): here the box takes in 20 rows of ground over the rail and 30 under the hem.
        corners = [[0.2, 30 / 400], [0.8, 30 / 400], [0.8, 380 / 400], [0.2, 380 / 400]]; self.assertEqual(drawing.outline(image, corners), (30, 350)); self.assertEqual(drawing.outline(image), (50, 300))
        boxed = drawing.lengthen(image, [[60 / 350, 260 / 350]], 1.5, corners); self.assertEqual(boxed.tobytes(), made.tobytes())  # the same cloth, told from the box's top
        moved = drawing.lengthened_corners(corners, 400, 500); self.assertEqual(moved, [[0.2, 0.06], [0.8, 0.06], [0.8, 0.96], [0.2, 0.96]])  # rows 30 and 480 of 500
        with self.assertRaisesRegex(ValueError, 'level box'):
            drawing.lengthen(image, bands, 1.5, [[0.2, 0.1], [0.8, 0.12], [0.8, 0.9], [0.2, 0.9]])
        for bad in ([[0.5, 0.2]], [[0.1, 0.5], [0.4, 0.9]], [], [[0.1, 1.2]]):
            with self.assertRaisesRegex(ValueError, '[Bb]and'):
                drawing.lengthen(image, bad, 1.5)
        with self.assertRaisesRegex(ValueError, 'grow'):
            drawing.lengthen(image, bands, 1.0)

    def test_the_set_is_told_the_new_size_and_where_its_boxes_lie(self):
        spec = {'shape': 'blocks', 'size': [1.0, 0.1, 2.0], 'blocks': [{'front': [0.0, 0.0, 1.0, 0.1]}, {'front': [0.0, 0.1, 1.0, 0.9]}, {'front': [0.0, 0.9, 1.0, 1.0]}]}
        told = drawing.lengthened(spec, [[0.1, 0.9]], 2.8)
        self.assertEqual(told['size'], [1.0, 0.1, 2.8]); self.assertAlmostEqual(told['height'], 2.8, places=3); self.assertAlmostEqual(told['grow'], 1.5, places=4)
        self.assertEqual(told['fronts'], [[0.0, 0.0, 1.0, round(0.2 / 2.8, 4)], [0.0, round(0.2 / 2.8, 4), 1.0, round(2.6 / 2.8, 4)], [0.0, round(2.6 / 2.8, 4), 1.0, 1.0]])  # rail and hem 0.2 m each as before
        with self.assertRaisesRegex(ValueError, 'already'):
            drawing.lengthened(spec, [[0.1, 0.9]], 1.9)
        with self.assertRaisesRegex(ValueError, 'within the prop'):
            drawing.lengthened({**spec, 'blocks': spec['blocks'][1:]}, [[0.05, 0.9]], 2.8)
        for odd in ({'pipe': [[0.1, 0.5, 0.1], [0.9, 0.5, 0.1]], 'thick': 0.05}, {**spec['blocks'][0], 'round': 'upright'}):  # a shape would be drawn out of its own
            with self.assertRaisesRegex(ValueError, 'Only plain boxes'):
                drawing.lengthened({**spec, 'blocks': [*spec['blocks'], odd]}, [[0.1, 0.9]], 2.8)

    def test_a_new_picture_is_named_by_what_was_done_and_not_by_the_version_it_came_from(self):
        self.assertEqual(drawing.new_name('door.png', 'open'), 'door-open.png'); self.assertEqual(drawing.new_name('shelf-filled.png', 'dark'), 'shelf-dark.png')
        self.assertEqual(drawing.new_name('curtain-open.png', 'tall27'), 'curtain-tall27.png')

    def test_the_commands_write_beside_the_drawing_and_never_over_a_version(self):
        with tempfile.TemporaryDirectory() as scratch:
            scratch = Path(scratch); bars().save(scratch / 'door.png'); before = (scratch / 'door.png').read_bytes()
            cut = lambda **said: command.command_cut(Namespace(**{'picture': str(scratch / 'door.png'), 'region': [], 'least': 150, 'dark': False, 'name': None, **said}))
            with contextlib.redirect_stdout(io.StringIO()) as said:
                cut()
            told = json.loads(said.getvalue()); self.assertEqual((told['made'], told['kind'], told['pieces']), ('door-open.png', 'open', 2))
            self.assertEqual((scratch / 'door.png').read_bytes(), before)  # the drawing is left as it is
            with Image.open(scratch / 'door-open.png') as made:
                self.assertEqual(made.mode, 'RGBA')
            with self.assertRaisesRegex(ValueError, 'never written over'):
                cut()
            with self.assertRaisesRegex(ValueError, 'no gap'), contextlib.redirect_stdout(io.StringIO()):
                cut(region=['0,0,0.1,0.05'], name='door-none.png')
            self.assertFalse((scratch / 'door-none.png').exists())
            with self.assertRaisesRegex(ValueError, 'The new picture is a PNG, as the drawing is: door-dark.jpg'):  # a JPEG has no see-through gap and blurs a dark one (review of PR 275)
                cut(dark=True, name='door-dark.jpg')
            self.assertFalse((scratch / 'door-dark.jpg').exists())
            with contextlib.redirect_stdout(io.StringIO()):
                cut(dark=True)
            self.assertTrue((scratch / 'door-dark.png').is_file())
            spec = {'shape': 'blocks', 'size': [1.0, 0.1, 2.0], 'front': {'reference': 'door-open.png'}, 'rear': {'reference': 'door-open.png'}, 'top': {'reference': 'top.png'},
                    'blocks': [{'front': [0.0, 0.0, 1.0, 1.0]}]}
            (scratch / 'set.json').write_text(json.dumps({'props': {'door': spec, 'slab': {'shape': 'slab'}}}), encoding='utf-8')
            lengthen = lambda **said: command.command_lengthen(Namespace(**{'set': str(scratch / 'set.json'), 'prop': 'door', 'references': str(scratch), 'height': 2.6, 'band': ['0.3,0.7'], 'suffix': 'tall26', **said}))
            with contextlib.redirect_stdout(io.StringIO()) as said:
                lengthen()
            told = json.loads(said.getvalue()); self.assertEqual(told['size'], [1.0, 0.1, 2.6]); self.assertEqual(list(told['pictures']), ['door-open.png'])  # once, though two faces show it; the top is not drawn out
            with Image.open(scratch / 'door-tall26.png') as made:
                self.assertEqual(made.height, 600 + round(0.4 * 500 * (told['grow'] - 1)))
            with self.assertRaisesRegex(ValueError, 'never written over'):
                lengthen()
            with self.assertRaisesRegex(ValueError, 'no prop of boxes'):
                lengthen(prop='slab', suffix='tall26b')
            # Stated corners come back for the new picture; two elevations that box one picture differently have no one outline.
            box = [[0.1, 0.05], [0.9, 0.05], [0.9, 0.95], [0.1, 0.95]]; cornered = {**spec, 'front': {'reference': 'door-open.png', 'corners': box}, 'rear': {'reference': 'door-open.png', 'corners': box}}
            (scratch / 'set.json').write_text(json.dumps({'props': {'door': cornered}}), encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()) as said:
                lengthen(suffix='tall26c')
            told = json.loads(said.getvalue())
            with Image.open(scratch / 'door-tall26c.png') as made:
                high = made.height
            self.assertEqual(told['corners'], {key: [[0.1, round(30 / high, 4)], [0.9, round(30 / high, 4)], [0.9, round((570 + high - 600) / high, 4)], [0.1, round((570 + high - 600) / high, 4)]] for key in ('front', 'rear')})
            self.assertEqual(high, 600 + round(0.4 * 540 * told['grow']) - round(0.4 * 540))
            (scratch / 'set.json').write_text(json.dumps({'props': {'door': {**cornered, 'rear': {'reference': 'door-open.png'}}}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'state different corners'):
                lengthen(suffix='tall26d')
            self.assertFalse((scratch / 'door-tall26d.png').exists())
            # Nor are two versions of one drawing, which would be named alike and the second written over the first (review of PR 275).
            (scratch / 'set.json').write_text(json.dumps({'props': {'door': {**spec, 'rear': {'reference': 'door-dark.png'}}}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'would both be written as one picture, <drawing>-tall26e.png: door-open.png and door-dark.png'):
                lengthen(suffix='tall26e')
            self.assertFalse((scratch / 'door-tall26e.png').exists())


if __name__ == '__main__':
    unittest.main()
