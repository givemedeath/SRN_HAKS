import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from tools.envkit import blocks, convert, reference, shapes


def frame(path, size=(700, 1100), box=(50, 50, 650, 1050), posts=120, lintel=150):
    """A red frame on white: two posts and a lintel, a blue band down the left post."""
    image = Image.new('RGB', size, 'white'); draw = ImageDraw.Draw(image); left, top, right, bottom = box
    draw.rectangle([left, top, right - 1, top + lintel - 1], fill=(200, 40, 40))
    draw.rectangle([left, top, left + posts - 1, bottom - 1], fill=(40, 40, 200)); draw.rectangle([right - posts, top, right - 1, bottom - 1], fill=(200, 40, 40))
    image.save(path)


SPEC = {'shape': 'blocks', 'of': 'sheet/arch', 'size': [1.2, 0.4, 2.0], 'front': {'reference': 'arch.png'},
        'blocks': [{'front': [0.0, 0.0, 0.2, 1.0], 'depth': [0.0, 0.4]}, {'front': [0.8, 0.0, 1.0, 1.0], 'depth': [0.0, 0.4]}, {'front': [0.2, 0.0, 0.8, 0.15], 'depth': [0.05, 0.35]}]}


class BlocksTests(unittest.TestCase):
    def test_a_frame_is_three_boxes_painted_from_its_front_elevation(self):
        with tempfile.TemporaryDirectory() as scratch:
            scratch = Path(scratch); frame(scratch / 'arch.png')
            record = blocks.build('arch', SPEC, scratch, scratch / 'out')
            self.assertEqual(record['kind'], 'envkit-blocks'); self.assertEqual(set(record['referenceSha256']), {'front'})
            self.assertEqual(json.loads((scratch / 'out' / 'built.json').read_text())['files'], record['files'])
            vertices, normals, uvs, faces = blocks.mesh(SPEC)
            self.assertEqual(len(faces), 2 * (5 + 5 + 6))  # the lintel is off the ground and has an underside
            self.assertTrue(np.allclose(vertices.min(0), [-0.6, -0.2, 0.0]) and np.allclose(vertices.max(0), [0.6, 0.2, 2.0]))
            for a, b, c in faces:  # every face is wound to look the way its normal does
                self.assertGreater(np.cross(vertices[b] - vertices[a], vertices[c] - vertices[a]) @ normals[a], 0)
            self.assertTrue((uvs >= 0).all() and (uvs <= 1).all())
            # The viewer's left is +x: the blue post is the one there, on its front and, mirrored, on its rear.
            colour = np.asarray(Image.open(scratch / 'out' / 'texture_0_base_color.png').convert('RGB'), float) / 255
            spots, _ = blocks.layout(SPEC)
            middle = lambda key: colour[spots[key][1] + spots[key][3] // 2, spots[key][0] + spots[key][2] // 2]
            self.assertGreater(middle((0, 'front'))[2], 0.6); self.assertGreater(middle((0, 'rear'))[2], 0.6); self.assertGreater(middle((1, 'front'))[0], 0.6)
            front = [index for index in range(len(vertices)) if normals[index][1] > 0.5 and vertices[index][0] > 0.3]
            self.assertTrue(front)  # the first block's front face stands at +x, looking +y

    def test_a_block_off_the_prop_or_an_elevation_off_its_measures_is_refused(self):
        with tempfile.TemporaryDirectory() as scratch:
            scratch = Path(scratch); frame(scratch / 'arch.png')
            hole = {**SPEC, 'blocks': SPEC['blocks'] + [{'front': [0.3, 0.4, 0.7, 0.9], 'depth': [0.0, 0.4]}]}  # in the opening
            with self.assertRaisesRegex(ValueError, 'block 3 lies'):
                blocks.build('arch', hole, scratch, scratch / 'hole')
            with self.assertRaisesRegex(ValueError, 'too tall'):
                blocks.build('arch', {**SPEC, 'size': [1.6, 0.4, 2.0]}, scratch, scratch / 'wide')
            self.assertAlmostEqual(blocks.stretch('front', SPEC, Image.open(scratch / 'arch.png')), 0.0, places=2)
            for wrong, told in (({'blocks': []}, 'one to'), ({'blocks': [{'front': [0.5, 0, 0.2, 1], 'depth': [0, 0.4]}]}, 'left of its right'),
                                ({'blocks': [{'front': [0, 0, 1, 1], 'depth': [0, 0.9]}]}, 'inside the depth'), ({'lid': {}}, 'unknown keys'), ({'front': {'reference': '../x.png'}}, 'file name'),
                                ({'hung': 1}, 'hung is true'), ({'front': {'reference': 'arch.png', 'corners': [[0.1, 0.1], [0.9, 0.2], [0.9, 0.9], [0.1, 0.8]]}}, 'upright rectangle')):
                with self.assertRaisesRegex(ValueError, told):
                    blocks.check('arch', {**SPEC, **wrong})

    def test_a_side_elevation_paints_the_ends_mirrored_on_the_far_one(self):
        with tempfile.TemporaryDirectory() as scratch:
            scratch = Path(scratch); frame(scratch / 'arch.png')
            side = Image.new('RGB', (300, 1100), 'white'); draw = ImageDraw.Draw(side)
            draw.rectangle([50, 50, 149, 1049], fill=(40, 200, 40)); draw.rectangle([150, 50, 249, 1049], fill=(200, 200, 40)); side.save(scratch / 'side.png')  # green at the front, yellow behind
            spec = {**SPEC, 'side': {'reference': 'side.png'}}
            blocks.build('arch', spec, scratch, scratch / 'out')
            colour = np.asarray(Image.open(scratch / 'out' / 'texture_0_base_color.png').convert('RGB'), float) / 255; spots, _ = blocks.layout(spec)
            x, y, wide, high = spots[(0, 'right')]; self.assertGreater(colour[y + high // 2, x + wide // 5][1], 0.6); self.assertLess(colour[y + high // 2, x + wide // 5][0], 0.4)  # its left is the front: green
            x, y, wide, high = spots[(0, 'left')]; self.assertGreater(colour[y + high // 2, x + wide // 5][0], 0.6)  # mirrored: its left is the back, yellow

    def test_a_top_view_paints_what_looks_up_with_the_front_at_its_bottom(self):
        with tempfile.TemporaryDirectory() as scratch:
            scratch = Path(scratch); frame(scratch / 'arch.png')
            top = Image.new('RGB', (700, 300), 'white'); draw = ImageDraw.Draw(top)
            draw.rectangle([50, 50, 649, 149], fill=(200, 200, 40)); draw.rectangle([50, 150, 649, 249], fill=(40, 200, 40)); top.save(scratch / 'top.png')  # yellow at the back, green at the front
            spec = {**SPEC, 'top': {'reference': 'top.png'}}
            blocks.build('arch', spec, scratch, scratch / 'out')
            colour = np.asarray(Image.open(scratch / 'out' / 'texture_0_base_color.png').convert('RGB'), float) / 255; spots, _ = blocks.layout(spec)
            x, y, wide, high = spots[(0, 'top')]; near, far = colour[y + high - 3, x + wide // 2], colour[y + 2, x + wide // 2]  # the face's bottom edge is the prop's front
            self.assertLess(near[0], 0.4); self.assertGreater(near[1], 0.6); self.assertGreater(far[0], 0.6)
            with self.assertRaisesRegex(ValueError, 'the top elevation is'):
                blocks.build('arch', {**spec, 'size': [1.2, 1.2, 2.0], 'blocks': [{'front': [0, 0, 1, 1], 'depth': [0, 1.2]}]}, scratch, scratch / 'deep')


    def test_a_box_behind_another_is_painted_plain_not_with_the_others_picture(self):
        """The reception alcoves (user, 2026-12-16): the back wall below the counter showed the counter's logo again."""
        with tempfile.TemporaryDirectory() as scratch:
            scratch = Path(scratch); frame(scratch / 'arch.png')
            spec = {**SPEC, 'blocks': [{**SPEC['blocks'][0], 'plain': True}, *SPEC['blocks'][1:]]}
            blocks.build('arch', spec, scratch, scratch / 'out')
            colour = np.asarray(Image.open(scratch / 'out' / 'texture_0_base_color.png').convert('RGB'), float) / 255; spots, _ = blocks.layout(spec)
            middle = lambda key: colour[spots[key][1] + spots[key][3] // 2, spots[key][0] + spots[key][2] // 2]
            for way in ('front', 'rear'):
                self.assertLess(np.ptp(middle((0, way))), 0.45)  # the blue post, greyed
            self.assertGreater(np.ptp(middle((1, 'front'))), 0.5)  # the other post keeps its picture
            with self.assertRaisesRegex(ValueError, 'block 0 states'):
                blocks.build('arch', {**SPEC, 'blocks': [{**SPEC['blocks'][0], 'plain': 1}, *SPEC['blocks'][1:]]}, scratch, scratch / 'bad')
            # Its rear keeps a rear elevation's picture: the alcoves' back walls lost their panelling below the counter's height.
            blocks.build('arch', {**spec, 'rear': {'reference': 'arch.png'}}, scratch, scratch / 'drawn')
            colour = np.asarray(Image.open(scratch / 'drawn' / 'texture_0_base_color.png').convert('RGB'), float) / 255
            spots, _ = blocks.layout({**spec, 'rear': {'reference': 'arch.png'}})
            self.assertLess(np.ptp(middle((0, 'front'))), 0.45); self.assertGreater(np.ptp(middle((0, 'rear'))), 0.5)

    def test_a_lettered_box_is_plain_behind_not_its_front_mirrored(self):
        # Review, 2026-12-16: HORIZON read backwards behind the billboard, and the map console showed its map on its back.
        with tempfile.TemporaryDirectory() as scratch:
            scratch = Path(scratch); frame(scratch / 'arch.png')
            image = Image.open(scratch / 'arch.png'); ImageDraw.Draw(image).rectangle([80, 450, 140, 650], fill='white'); image.save(scratch / 'arch.png')  # a screen on the blue post
            spec = {**SPEC, 'blocks': [{**SPEC['blocks'][0], 'plain': 'rear'}, *SPEC['blocks'][1:]]}
            blocks.build('arch', spec, scratch, scratch / 'out')
            colour = np.asarray(Image.open(scratch / 'out' / 'texture_0_base_color.png').convert('RGB'), float) / 255; spots, _ = blocks.layout(spec)
            middle = lambda key: colour[spots[key][1] + spots[key][3] // 2, spots[key][0] + spots[key][2] // 2]
            self.assertLess(np.ptp(middle((0, 'front'))), 0.1)  # the screen, before
            self.assertGreater(middle((0, 'rear'))[2] - middle((0, 'rear'))[0], 0.4)  # behind, a panel in the casing's blue, not the screen and not grey
            self.assertGreater(np.ptp(middle((1, 'rear'))), 0.5)  # the other post is mirrored as ever
            with self.assertRaisesRegex(ValueError, 'block 0 states'):
                blocks.build('arch', {**SPEC, 'blocks': [{**SPEC['blocks'][0], 'plain': 'front'}, *SPEC['blocks'][1:]]}, scratch, scratch / 'bad')

    def test_a_banner_shows_its_front_again_behind(self):
        with tempfile.TemporaryDirectory() as scratch:
            scratch = Path(scratch); frame(scratch / 'arch.png')
            spec = {**SPEC, 'blocks': [{**SPEC['blocks'][0], 'rear': 'same'}, *SPEC['blocks'][1:]]}
            self.assertTrue(blocks.mirrored(SPEC)); self.assertFalse(blocks.mirrored(spec)); self.assertFalse(blocks.mirrored({**SPEC, 'hung': True}))
            self.assertFalse(blocks.mirrored({**SPEC, 'rear': SPEC['front']}))
            blocks.build('arch', spec, scratch, scratch / 'out')
            colour = np.asarray(Image.open(scratch / 'out' / 'texture_0_base_color.png').convert('RGB'), float) / 255; spots, _ = blocks.layout(spec)
            x, y, wide, high = spots[(0, 'front')]; front = colour[y:y + high, x:x + wide]; x, y, wide, high = spots[(0, 'rear')]
            self.assertLess(np.abs(colour[y:y + high, x:x + wide] - front).max(), 1e-6)  # not mirrored
            for bad in ({'rear': 'mirrored'}, {'rear': 'same', 'plain': 'rear'}):
                with self.assertRaisesRegex(ValueError, 'block 0 states'):
                    blocks.build('arch', {**SPEC, 'blocks': [{**SPEC['blocks'][0], **bad}, *SPEC['blocks'][1:]]}, scratch, scratch / 'bad')
            # Under a rear elevation a box's own word on its back would do nothing, unsaid: refused.
            for mark in ({'rear': 'same'}, {'plain': 'rear'}):
                with self.assertRaisesRegex(ValueError, 'block 0 states its own rear'):
                    blocks.check('arch', {**SPEC, 'rear': SPEC['front'], 'blocks': [{**SPEC['blocks'][0], **mark}, *SPEC['blocks'][1:]]})
            blocks.check('arch', {**SPEC, 'rear': SPEC['front'], 'blocks': [{**SPEC['blocks'][0], 'plain': True}, *SPEC['blocks'][1:]]})  # an alcove's wall keeps its rear elevation

    def test_a_gap_cut_out_of_the_drawing_is_seen_through_on_the_faces_painted_from_it(self):
        # User, 2026-12-17, of a cell door whose bars stood on white, then on dark paint: "shouldn't in between the bars
        # be transparent?" The drawing's alpha channel says where; white left inside a prop is named by the build.
        with tempfile.TemporaryDirectory() as scratch:
            scratch = Path(scratch); frame(scratch / 'arch.png')
            record = blocks.build('arch', SPEC, scratch, scratch / 'solid')
            self.assertNotIn('open', record); self.assertNotIn('white', record)
            def mode(folder):
                with Image.open(scratch / folder / 'texture_0_base_color.png') as picture:
                    return picture.mode
            self.assertEqual(mode('solid'), 'RGB')
            with Image.open(scratch / 'arch.png') as first:
                drawn = first.convert('RGB')
            image = drawn.convert('RGBA'); ImageDraw.Draw(image).rectangle([60, 300, 159, 699], fill=(20, 20, 24, 0)); image.save(scratch / 'arch.png')  # a gap in the blue post
            record = blocks.build('arch', SPEC, scratch, scratch / 'out'); self.assertEqual(record['open'], ['front'])
            with Image.open(scratch / 'out' / 'texture_0_base_color.png') as picture:
                self.assertEqual(picture.mode, 'RGBA'); shown = picture.copy()
            alpha = np.asarray(shown)[..., 3]; spots, _ = blocks.layout(SPEC)
            at = lambda key, across, down: alpha[spots[key][1] + int(spots[key][3] * down), spots[key][0] + int(spots[key][2] * across)]
            self.assertEqual((at((0, 'front'), 0.5, 0.45), at((0, 'front'), 0.5, 0.1), at((0, 'front'), 0.95, 0.45)), (0, 255, 255))  # the gap, the post above it and beside it
            self.assertEqual((at((0, 'rear'), 0.5, 0.45), at((0, 'rear'), 0.05, 0.45)), (0, 255))  # mirrored behind
            self.assertEqual({int(at((0, way), 0.5, 0.45)) for way in ('left', 'right', 'top')} | {int(at((1, 'front'), 0.5, 0.45))}, {255})  # nothing else is cut
            x, y, wide, high = spots[(0, 'front')]; self.assertLess(np.asarray(shown)[y + int(high * 0.45), x + wide // 2, :3].max(), 40)  # dark under the gap
            # One with a rear of its own, or a plain box, is cut only where its own picture is.
            plain = blocks.build('arch', {**SPEC, 'blocks': [{**SPEC['blocks'][0], 'plain': True}, *SPEC['blocks'][1:]]}, scratch, scratch / 'plain')
            self.assertEqual(mode('plain'), 'RGB'); self.assertEqual(plain['open'], ['front'])
            # A drawing on no ground at all (a cut-out picture) is not seen through where a box lies on its ground:
            # that is filled, as it is on a white ground (review, 2026-12-17).
            ground = np.asarray(blocks.local.subject(drawn)); cut = np.dstack([np.asarray(drawn), np.where(ground, 255, 0).astype(np.uint8)])
            Image.fromarray(cut, 'RGBA').save(scratch / 'arch.png')
            self.assertNotIn('open', blocks.build('arch', SPEC, scratch, scratch / 'cutout')); self.assertEqual(mode('cutout'), 'RGB')
            # White left inside the prop is painted white, and the build says which box: the off-white of a `-filled`
            # drawing too (226 of 255, which a first threshold of 243 did not see; review, 2026-12-17), and not a box
            # whose front is painted plain.
            for name, fill in (('white', 'white'), ('filled', (226, 226, 226))):
                image = drawn.copy(); ImageDraw.Draw(image).rectangle([60, 300, 159, 699], fill=fill); image.save(scratch / 'arch.png')
                record = blocks.build('arch', SPEC, scratch, scratch / name)
                self.assertEqual(list(record['white']), [0], name); self.assertGreater(record['white'][0], blocks.WHITE)
            self.assertNotIn('white', blocks.build('arch', {**SPEC, 'blocks': [{**SPEC['blocks'][0], 'plain': True}, *SPEC['blocks'][1:]]}, scratch, scratch / 'plainwhite'))

    def test_the_build_names_white_left_on_a_box_and_a_front_cut_where_the_rear_is_not(self):
        # What `envkit built` says beside its record (review, 2026-12-17): fourteen props stood on white panels unseen,
        # and a door cut in one of its two drawings is open from one side only.
        import contextlib, io
        from argparse import Namespace
        from tools.envkit import __main__ as command
        with tempfile.TemporaryDirectory() as scratch:
            scratch = Path(scratch); frame(scratch / 'arch.png'); frame(scratch / 'archrear.png')
            with Image.open(scratch / 'arch.png') as first:
                image = first.convert('RGBA')
            draw = ImageDraw.Draw(image); draw.rectangle([60, 300, 159, 699], fill=(20, 20, 24, 0)); draw.rectangle([540, 300, 639, 699], fill=(255, 255, 255, 255)); image.save(scratch / 'arch.png')
            props = {'arch': {**SPEC, 'rear': {'reference': 'archrear.png'}}, 'plain': {**SPEC, 'front': {'reference': 'archrear.png'}}}
            (scratch / 'set.json').write_text(json.dumps({'props': props}), encoding='utf-8')
            said = {}
            for name in props:
                with contextlib.redirect_stderr(io.StringIO()) as noted, contextlib.redirect_stdout(io.StringIO()):
                    command.command_built(Namespace(set=str(scratch / 'set.json'), references=str(scratch), output=str(scratch / 'out'), prop=[name]))
                said[name] = noted.getvalue()
            self.assertRegex(said['arch'], r'note: arch is plain white over much of the front of box 1 \(\d+%\)')
            self.assertIn('note: arch is cut open in its front drawing and not in its rear one', said['arch'])
            self.assertNotIn('plain white', said['plain']); self.assertNotIn('cut open', said['plain'])

    def test_the_shipped_props_show_no_lettering_or_screen_mirrored_behind(self):
        # A lit part of a prop built of boxes with no rear elevation is a screen, a sign or a lamp: what glows lies on
        # the front (its box does not reach behind the middle), unless the prop is one seen from both sides.
        sets = Path(blocks.__file__).with_name('sets'); props = json.loads((sets / 'blocks-built.json').read_text(encoding='utf-8'))['props']
        models = {model['source'].split('/', 1)[1]: model for model in json.loads((sets / 'blocks-game.json').read_text(encoding='utf-8'))['models'].values()}
        for key in ('horizon-studio--billboard', 'street-doc--floor-scale', 'sports-medical--sanitizer-stand', 'hub-access--map-console'):
            self.assertTrue(any(block.get('plain') == 'rear' for block in props[key]['blocks']), key)
            self.assertTrue(all(min(one['box'][0][1], one['box'][1][1]) >= 0 for one in models[key]['lit']), key)
        # The props found with lettering, a logo or a screen on their fronts (41 of the 123 that stood free with no
        # rear, each front looked at): none is left with its front mirrored behind, and a plain back does not glow.
        for key in ('wuxing-terminal--dock-door', 'pcc-gate-arm', 'penrose-library--banners', 'parking-garage--ticket-machine', 'coffin-pod-bank'):
            self.assertIn(key, props); self.assertFalse(blocks.mirrored(props[key]), key)
        for key, spec in props.items():
            if spec['shape'] == 'blocks' and 'rear' not in spec and all(block.get('plain') == 'rear' for block in spec['blocks']):
                self.assertTrue(all(min(one['box'][0][1], one['box'][1][1]) >= 0 for one in models[key].get('lit') or []), key)
        # A two-faced prop's back is its front again, so what glows off its middle glows mirrored behind: a lit box off
        # the middle that reached through both faces lit the wrong place on the back (the guard booth's screen, 2026-12-16).
        # Mirrored about what: under a rear elevation the prop's middle; where a box states "rear": "same" its back is
        # its own front, so about that box's middle. The cashier booth's beacon, a box off the middle of its roof, was
        # dark along one end from behind with its fellow mirrored about the booth's (review, 2026-12-17).
        def middle(spec, box):
            if 'rear' in spec:
                return 0.0
            length, _, height = spec['size']; foot = blocks.stands(spec)[1]
            spans = [(length / 2 - block['front'][2] * length, length / 2 - block['front'][0] * length, (1 - block['front'][3]) * height - foot, (1 - block['front'][1]) * height - foot)
                     for block in spec['blocks'] if 'front' in block]  # a pipe glows nowhere
            shift = (min(one[0] for one in spans) + max(one[1] for one in spans)) / 2; (x0, _, z0), (x1, _, z1) = box  # the model is centred on its boxes
            over = lambda one: max(0.0, min(max(x0, x1), one[1] - shift) - max(min(x0, x1), one[0] - shift)) * max(0.0, min(max(z0, z1), one[3]) - max(min(z0, z1), one[2]))
            most = max(spans, key=over)  # the box the lit part lies on
            return (most[0] + most[1]) / 2 - shift
        for key, spec in props.items():
            if spec['shape'] == 'blocks' and (spec.get('rear') == spec['front'] or any(block.get('rear') for block in spec['blocks'])):
                lit = models[key].get('lit') or []
                for one in lit:
                    (x0, y0, z0), (x1, y1, z1) = one['box']
                    self.assertTrue(abs(x0 + x1) <= 0.02 or min(y0, y1) >= 0 or max(y0, y1) <= 0, (key, one))
                    if abs(x0 + x1) > 0.02 and min(y0, y1) >= 0:  # and one on the front has its fellow behind, or the back's lamp stays dark
                        span = lambda box: (min(box[0][0], box[1][0]), max(box[0][0], box[1][0]), min(box[0][2], box[1][2]), max(box[0][2], box[1][2]))
                        about = 2 * middle(spec, one['box']); want = (about - max(x0, x1), about - min(x0, x1), min(z0, z1), max(z0, z1))
                        self.assertTrue(any(max(other['box'][0][1], other['box'][1][1]) <= 0 and np.allclose(span(other['box']), want, atol=0.015) for other in lit), (key, one))
        self.assertEqual([block.get('rear') for block in props['hub-access--sector-banners']['blocks']], ['same'] * 6)  # each banner its own front behind, not its fellow's

    def test_the_shipped_alcoves_leave_a_way_in_behind_the_counter(self):
        # The reception alcoves (user, 2026-12-16: "there needs to be a slot on the side of each to allow entrance"): an
        # end wall starts a metre behind the counter, in the boxes and in what blocks a walker.
        sets = Path(blocks.__file__).with_name('sets'); props = json.loads((sets / 'blocks-built.json').read_text(encoding='utf-8'))['props']
        models = {model['source'].split('/', 1)[1]: model for model in json.loads((sets / 'blocks-game.json').read_text(encoding='utf-8'))['models'].values()}
        alcoves = [key for key, spec in props.items() if spec['shape'] == 'blocks' and any(block.get('plain') is True and block['front'][3] == 1 and block['front'][2] - block['front'][0] > 0.5 for block in spec['blocks'])]  # a plain back wall down to the floor; the traffic wall's plain strip hides behind its monitors, the cable run's foot plates are narrow
        self.assertGreaterEqual(len(alcoves), 11)
        for key in alcoves:
            counter = min(block['depth'][1] for block in props[key]['blocks'] if block['depth'][0] == 0 and block['front'][3] == 1)
            ends = [block for block in props[key]['blocks'] if block['front'][2] - block['front'][0] < 0.5]  # not the back wall
            self.assertEqual(len(ends), 2, key); self.assertTrue(any(block['depth'][0] - counter >= 0.9 for block in ends), key)
            spans = [(min(y for _, y in shape), max(y for _, y in shape), max(x for x, _ in shape) - min(x for x, _ in shape)) for shape in models[key]['blocks']]
            front = max(low for low, _, _ in spans)  # the counter's inner edge
            self.assertTrue(any(front - high >= 0.9 for _, high, wide in spans if wide < 0.5), key)

    def test_a_block_that_states_its_paint_shows_that_material_on_every_face_and_not_what_is_drawn_where_it_stands(self):
        # A chair before a desk (2026-12-24): the front elevation shows one thing at a place, so the chair wore the desk's drawers.
        picture = Image.new('RGB', (440, 240), 'white'); draw = ImageDraw.Draw(picture); draw.rectangle((20, 20, 419, 219), fill=(40, 60, 200)); draw.rectangle((320, 20, 419, 59), fill=(200, 40, 40))
        paint = [0.76, 0.02, 0.98, 0.18]; box = {'front': [0.1, 0.3, 0.6, 1.0], 'depth': [0.2, 0.7], 'paint': paint}
        spec = lambda *blocks_: {'shape': 'blocks', 'size': [2.0, 1.0, 1.0], 'front': {'reference': 'a.png'}, 'blocks': list(blocks_)}
        plain = {'front': [0.0, 0.5, 1.0, 1.0], 'depth': [0.7, 1.0]}
        for block in (box, {**box, 'round': 'upright'}, {**box, 'outline': {'seen': 'side', 'points': [[0, 0], [1, 0.5], [1, 1], [0, 1]]}}):
            one = spec(block, plain); blocks.check('chair', one); colour = blocks.maps(one, {'front': picture})['base_color']; spots, _ = blocks.layout(one)
            for (index, way), (x, y, wide, high) in spots.items():
                face = colour[y:y + high, x:x + wide].reshape(-1, 3)
                if index == 0:
                    self.assertLess(abs(face - np.array((200, 40, 40)) / 255).max(), 0.02, way)
            x, y, wide, high = spots[(1, 'front')]; self.assertGreater(colour[y:y + high, x:x + wide, 2].mean(), 0.7)
        for wrong in ({'plain': True}, {'rear': 'same'}, {'paint': [0.5, 0, 0.4, 1]}, {'paint': [0, 0, 1]}):
            with self.assertRaises(ValueError):
                blocks.check('chair', spec({**box, **wrong}))
        # A stretch beside the drawing was built in the ground's white, unsaid, where a pipe's was refused (review, 2026-12-24).
        narrow = Image.new('RGB', (440, 240), 'white'); draw = ImageDraw.Draw(narrow); draw.rectangle((20, 20, 219, 219), fill=(40, 60, 200)); draw.rectangle((400, 200, 419, 219), fill=(40, 60, 200))
        for block in (box, {**box, 'round': 'upright'}, {'pipe': [[0.1, 0.5, 0.5], [0.4, 0.5, 0.5]], 'thick': 0.1}):
            with self.assertRaisesRegex(ValueError, 'ground'):
                blocks.maps(spec({**block, 'paint': [0.6, 0.1, 0.9, 0.5]}), {'front': narrow})

    def test_a_part_that_hangs_in_the_air_is_named(self):
        # Review, 2026-12-24: a camera's handle beside its head, floodlights over their bar, carts over their wheels, a
        # mast's beacon between its legs.
        spec = lambda *blocks_, **more: {'shape': 'blocks', 'size': [2.0, 1.0, 1.0], 'front': {'reference': 'a.png'}, 'blocks': list(blocks_), **more}
        foot = {'front': [0.0, 0.5, 0.4, 1.0], 'depth': [0.2, 0.8]}; lamp = {'front': [0.1, 0.1, 0.3, 0.45], 'depth': [0.3, 0.7]}; post = {'pipe': [[0.2, 0.7, 0.5], [0.2, 0.3, 0.5]], 'thick': 0.05}
        self.assertEqual(blocks.loose(spec(foot, lamp)), [([1], 0.05)])
        for held in (spec(foot, lamp, post), spec(foot, {**lamp, 'front': [0.1, 0.1, 0.3, 0.5]}), spec(foot, {**foot, 'front': [0.6, 0.5, 1.0, 1.0]}), spec(foot, {**lamp, 'round': 'upright'}, post)):
            self.assertEqual(blocks.loose(held), [])  # joined, touching, two that stand, a turned one on its post
        self.assertEqual(blocks.loose(spec(foot, {**post, 'pipe': [[0.6, 0.7, 0.5], [0.6, 0.3, 0.5]]})), [([1], 0.375)])
        self.assertEqual(blocks.loose(spec(lamp, hung=True)), [])  # what hangs on a wall
        # A post let into a tapered foot touches none of its faces, and is held by it; one beside it is not.
        plinth = {**foot, 'front': [0.0, 0.5, 0.4, 1.0], 'taper': [0.5, 1]}; inside = {'front': [0.19, 0.2, 0.21, 0.6], 'depth': [0.49, 0.51], 'round': 'upright'}
        self.assertEqual(blocks.loose(spec(plinth, inside)), [])
        self.assertEqual([one for one, _ in blocks.loose(spec(plinth, {**inside, 'front': [0.35, 0.2, 0.37, 0.6]}))], [[1]])
        self.assertEqual(blocks.loose(spec(foot, lamp, apart=[1])), [])  # what hangs on purpose
        blocks.check('prop', spec(foot, lamp, apart=[1]))
        for wrong in ([], [2], [1, 1], [True], 1, ['1']):
            with self.assertRaisesRegex(ValueError, 'apart lists one block'):
                blocks.check('prop', spec(foot, lamp, apart=wrong))

    def test_no_shipped_prop_has_a_part_that_hangs_in_the_air(self):
        # User, 2026-12-24: "Check them", of fourteen older props the check named: eight had parts joined to nothing
        # (three barrier arms, a bench's seat, lamps, a sign, pipes). What hangs on purpose says so in `apart`.
        props = json.loads((Path(blocks.__file__).with_name('sets') / 'blocks-built.json').read_text(encoding='utf-8'))['props']
        self.assertEqual({name: found for name, spec in props.items() if spec['shape'] == 'blocks' and (found := blocks.loose(spec))}, {})
        for name in ('hub-access--reader-panels', 'horizon-studio--holo-podium'):  # and `apart` is stated of what does hang
            self.assertTrue(blocks.loose({key: value for key, value in props[name].items() if key != 'apart'}), name)

    def test_no_shipped_prop_blocks_the_ground_under_its_overhang(self):
        # Review, 2026-12-23: a guard tower's balcony, four metres up, shut 0.7 m of open ground all round its shaft. What
        # stands out over a walker's head by half a metre or more says `walkUnder`, or states its `blocks`.
        sets = Path(blocks.__file__).with_name('sets'); props = json.loads((sets / 'blocks-built.json').read_text(encoding='utf-8'))['props']
        def out(spec):
            wide, deep, high = spec['size']; every, low = [], []
            for block in spec['blocks']:
                if 'pipe' in block:
                    along, back, down = zip(*block['pipe']); half = block['thick'] / 2
                    span = (min(along) * wide - half, max(along) * wide + half, min(down) - half, max(down) + half); foot = (1 - max(back)) * high
                else:
                    left, _, right, bottom, near, far = shapes.bounds(spec['size'], block); span = (left * wide, right * wide, near, far); foot = (1 - bottom) * high
                every.append(span); low += [span] * (foot < convert.OVERHEAD)
            edges = lambda spans: np.array([-min(s[0] for s in spans), max(s[1] for s in spans), -min(s[2] for s in spans), max(s[3] for s in spans)])
            return float((edges(every) - edges(low)).max())
        self.assertGreater(out({'size': [4.0, 4.0, 5.0], 'blocks': [{'front': [0.25, 0.2, 0.75, 1.0], 'depth': [1.0, 3.0]}, {'front': [0.0, 0.0, 1.0, 0.2], 'depth': [0.0, 4.0]}]}), 0.9)
        for name, model in json.loads((sets / 'blocks-game.json').read_text(encoding='utf-8'))['models'].items():
            spec = props[model['source'].split('/', 1)[1]]
            if spec['shape'] == 'blocks' and not any(key in model for key in ('walkUnder', 'blocks', 'lift', 'underfoot')):
                self.assertLess(out(spec), 0.5, name)

    def test_every_built_prop_names_a_made_prop_of_a_sheet(self):
        # 2026-12-24: a planter named by its label and not by its sheet's prop stopped `envkit props` for every sheet.
        self.assertGreater(reference.register(Path(blocks.__file__).with_name('sets'))['built'], 0)

    def test_a_prop_is_as_high_as_its_boxes_and_a_hung_one_has_an_underside(self):
        self.assertEqual(blocks.stands(SPEC), (2.0, 0.0))
        desk = {**SPEC, 'blocks': [{'front': [0.0, 0.25, 1.0, 0.9], 'depth': [0.0, 0.4]}]}  # what stands on it, and its feet, are left out
        self.assertEqual(blocks.stands(desk), (1.3, 0.2))
        box = {**SPEC, 'blocks': [{'front': [0.0, 0.0, 1.0, 1.0], 'depth': [0.0, 0.4]}]}
        self.assertEqual(len(blocks.mesh(box)[3]), 2 * 5); self.assertEqual(len(blocks.mesh({**box, 'hung': True})[3]), 2 * 6)

    def test_the_shipped_curtains_are_walked_through_and_stand_over_a_troll(self):
        # User, 2026-12-17: "curtain props need to be able to be walked through" and "the curtains aren't tall enough
        # either, they should be at least 0.9 x troll height", then "go ahead and make them 1.1 x male troll height"
        # (3.04 m), then, those standing through the 2.8 m ceilings of the interiors (docs/tilesets/srx02-plan.md;
        # review of PR 270), "drop them down to 2.7". Cloth blocks nobody: only the posts at its ends do, stated as
        # `blocks`, and the Troll male stands 2.7627 m (docs/phenomorpher/race-sizing/plan.md).
        sets = Path(blocks.__file__).with_name('sets'); models = json.loads((sets / 'blocks-game.json').read_text(encoding='utf-8'))['models']
        curtains = {name: model for name, model in models.items() if any(word in model['placeable']['label'] for word in ('Curtain', 'Privacy Divider'))}
        self.assertGreaterEqual(len(curtains), 3)
        for name, model in curtains.items():
            self.assertGreaterEqual(model['height'], 2.7, name); self.assertLess(model['height'], 2.8, name)  # over 0.9 of a Troll, under the ceiling
            self.assertTrue(model.get('blocks'), name)
            for corners in model['blocks']:  # a post: no block is wider than a hand's breadth either way
                xs, ys = [x for x, _ in corners], [y for _, y in corners]
                self.assertLessEqual(max(max(xs) - min(xs), max(ys) - min(ys)), 0.1, name)
            self.assertLess(sum((max(x for x, _ in one) - min(x for x, _ in one)) * (max(y for _, y in one) - min(y for _, y in one)) for one in model['blocks']), 0.02, name)

    def test_the_shipped_game_set_states_each_prop_as_high_as_its_boxes(self):
        # The converter scales a model to its stated height: a desk given its elevation's, which also shows what stands
        # on it, came out half as large again (38 props, found in review, 2026-12-16). One lifted hangs, and shows its underside.
        sets = Path(blocks.__file__).with_name('sets'); props = json.loads((sets / 'blocks-built.json').read_text(encoding='utf-8'))['props']
        for name, model in json.loads((sets / 'blocks-game.json').read_text(encoding='utf-8'))['models'].items():
            spec = props[model['source'].split('/', 1)[1]]
            if spec['shape'] == 'blocks':
                self.assertLess(abs(model['height'] / blocks.stands(spec)[0] - 1), 0.01, name)  # a hair off is the slivers the layout dropped
                self.assertEqual(bool(model.get('lift')), bool(spec.get('hung')), name)

if __name__ == '__main__':
    unittest.main()
