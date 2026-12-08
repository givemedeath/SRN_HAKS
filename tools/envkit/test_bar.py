"""A bar counter's pieces are one cross-section: they meet at their joints, and their maps repeat a panel at a time."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from . import bar, convert, glow, local


def _outline(piece, joint):
    """The corners of a piece that lie on the cut at `joint`, as (across the counter, height), rounded to a millimetre."""
    x, y, heading = joint; vertices = bar.mesh(piece)[0]; along = np.radians(heading)
    out = (vertices[:, 0] - x) * np.cos(along) + (vertices[:, 1] - y) * np.sin(along)
    across = -(vertices[:, 0] - x) * np.sin(along) + (vertices[:, 1] - y) * np.cos(along)
    return {(round(abs(float(a)), 3), round(float(z), 3)) for a, z in zip(across[np.abs(out) < 1e-6], vertices[np.abs(out) < 1e-6, 2])}


class BarTest(unittest.TestCase):
    def test_every_piece_is_the_counters_height_and_depth_and_stands_over_its_middle(self):
        for piece in bar.PIECES:
            vertices, normals, uvs, faces = bar.mesh(piece); low, high = vertices.min(0), vertices.max(0)
            self.assertAlmostEqual(float(high[2]), bar.height(piece), msg=piece); self.assertAlmostEqual(float(low[2]), 0.0, msg=piece)
            np.testing.assert_allclose(low[:2] + high[:2], 0.0, atol=1e-9, err_msg=piece)  # where a conversion stands it: its joints hold
            self.assertTrue(0.0 <= uvs.min() and uvs.max() <= 1.0, piece)  # no face runs past the maps' edge: the game does not repeat them
            np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1.0, atol=1e-9, err_msg=piece)
        self.assertEqual(float(np.ptp(bar.mesh('straight3')[0][:, 0])), 3 * bar.MODULE)
        self.assertAlmostEqual(float(np.ptp(bar.mesh('straight1')[0][:, 1])), 2 * bar.REACH)
        with self.assertRaisesRegex(ValueError, 'A piece of bar is one of'):
            bar.mesh('zigzag')

    def test_pieces_meet_in_one_outline_at_every_joint(self):
        """What a generated set of pieces never did: each cut shows the same section, whichever piece it is cut from."""
        wanted = _outline('straight1', bar.joints('straight1')[0])
        self.assertIn((bar.REACH, bar.HEIGHT), wanted); self.assertIn((bar.FOOT, 0.0), wanted)
        for piece in bar.PIECES:
            for joint in bar.joints(piece):
                self.assertTrue(wanted <= _outline(piece, joint) or piece == 'end', (piece, joint))
        # An end rounds off both sides of the run it closes: its outline at the joint is the front half's, either side.
        ring = (round(bar.END_RING * bar.REACH, 3), bar.HEIGHT)  # on the top's line, where its paint turns to follow the rim: no corner of the section
        self.assertEqual({point for point in _outline('end', bar.joints('end')[0]) if point[0] > 0.01} - {ring}, {point for point in wanted if point[0] > 0.01})
        self.assertEqual(bar.joints('cornerOut'), [(-0.7, 0.35, 180.0), (0.35, -0.7, -90.0)])  # a quarter turn, to a round measure
        self.assertEqual(bar.joints('cornerIn'), [(-0.7, -0.35, 180.0), (0.35, 0.7, 90.0)])

    def test_every_face_is_wound_to_be_seen_from_outside(self):
        for piece in bar.PIECES:
            vertices, normals, _, faces = bar.mesh(piece)
            across = np.cross(vertices[faces[:, 1]] - vertices[faces[:, 0]], vertices[faces[:, 2]] - vertices[faces[:, 0]])
            self.assertTrue((np.einsum('ij,ij->i', across, normals[faces].sum(1)) > 0).all(), piece)

    def test_a_corners_customers_stand_outside_or_inside_its_curve(self):
        for piece, outside in (('cornerOut', True), ('cornerIn', False)):
            vertices, normals, uvs, faces = bar.mesh(piece); top, bottom = bar.BANDS['panel']
            panelled = np.unique(faces[((uvs[faces][:, :, 1] * bar.SIZE > top) & (uvs[faces][:, :, 1] * bar.SIZE < bottom)).all(1)])
            joints = bar.joints(piece); middle = np.array([joints[0][0], joints[1][1]])  # the curve's own middle
            reach = np.linalg.norm(vertices[panelled][:, :2] - middle, axis=1)
            self.assertEqual(bool(np.median(reach) > bar.RADIUS), outside, piece)

    def test_its_maps_repeat_a_module_at_a_time_and_a_style_is_only_its_materials(self):
        for style in bar.STYLES:
            colour = bar.maps(style, 1)['base_color'] * 255
            for band in ('top', 'panel', 'back', 'plinth', 'lip'):
                top, bottom = bar.BANDS[band]; part = colour[top:bottom]
                # From the last column to the first little more than from one to the next there, at the post's middle, or anywhere.
                seam = np.abs(part[:, 0] - part[:, -1]).mean(); step = max(np.abs(np.diff(part, axis=1)).mean(), np.abs(part[:, 1] - part[:, 0]).mean())
                self.assertLess(seam, 2.5 * step + 2, (style, band))
        with self.assertRaisesRegex(ValueError, 'A style of bar is one of'):
            bar.maps('tiki')
        self.assertEqual(bar.lit('straight2', 'scrap'), [])  # no strip, nothing lit
        box, = bar.lit('cornerOut', 'club')
        self.assertEqual([one['part'] for one in bar.lit('end', 'neon')], ['light strip under the top', 'lines of light in the panels', "light in the top's edge"])
        self.assertEqual((box['box'][0][2], box['box'][1][2]), (round(bar.HEIGHT - bar.TOP - bar.STRIP - 0.005, 3), round(bar.HEIGHT - bar.TOP + 0.005, 3)))

    def test_a_piece_is_written_as_a_model_folder_and_converts_as_it_was_built(self):
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch) / 'piece'; record = bar.build(folder, 'cornerOut', 'club', 2)
            self.assertEqual(sorted(record['files']), ['model.glb', *sorted(f'texture_0_{kind}.png' for kind in local.MAPS)])
            self.assertEqual(json.loads((folder / 'bar.json').read_text(encoding='utf-8')), record)
            with Image.open(folder / 'texture_0_base_color.png') as picture:
                self.assertEqual(picture.size, (bar.SIZE, bar.SIZE))
            with self.assertRaisesRegex(ValueError, 'fresh folder'):
                bar.build(folder, 'cornerOut', 'club', 2)
            maps = {kind: folder / f'texture_0_{kind}.png' for kind in local.MAPS}
            # Stood square, a quarter round is turned 45 degrees to its smaller box and joins nothing: the set says not to.
            self.assertNotEqual(convert.shape(folder / 'model.glb', maps, height=bar.HEIGHT)['angles'], (0.0, 0.0, 0.0))
            made = convert.shape(folder / 'model.glb', maps, height=bar.HEIGHT, square=False)
            self.assertAlmostEqual(made['scale'], 1.0, places=6); self.assertEqual(made['angles'], (0.0, 0.0, 0.0))
            np.testing.assert_allclose(made['vertices'], bar.mesh('cornerOut')[0], atol=1e-5)

    def test_a_back_bar_is_a_shelf_unit_of_bottles_lit_from_behind(self):
        for piece, wide in (('backbar1', 1.0), ('backbar2', 2.0)):
            vertices, normals, uvs, faces = bar.shelf_mesh(piece, 4); low, high = vertices.min(0), vertices.max(0)
            np.testing.assert_allclose(high - low, [wide, bar.SHELF_DEPTH, bar.SHELF_HEIGHT], atol=1e-9)
            np.testing.assert_allclose(low[:2] + high[:2], 0.0, atol=1e-9); self.assertTrue(0.0 <= uvs.min() and uvs.max() <= 1.0, piece)
            across = np.cross(vertices[faces[:, 1]] - vertices[faces[:, 0]], vertices[faces[:, 2]] - vertices[faces[:, 0]])
            self.assertTrue((np.einsum('ij,ij->i', across, normals[faces].sum(1)) > 0).all(), piece)  # seen from outside
            self.assertLess(len(faces), 5000 * wide / 2 + 1, piece)  # a room's budget gives a prop up to 10,000
            np.testing.assert_array_equal(bar.shelf_mesh(piece, 4)[0], vertices)  # its bottles stand where its seed puts them
            top, bottom = bar.SHELF_BANDS['bottles']
            bottles = vertices[np.unique(faces[(uvs[faces][:, :, 1] * bar.SIZE > top).all(1)])]
            self.assertTrue((np.abs(bottles[:, 0]) < wide / 2 - bar.SHELF_SIDE).all() and (np.abs(bottles[:, 1]) < bar.SHELF_DEPTH / 2).all(), piece)  # inside the unit
        self.assertEqual(bar.shelf_lit('backbar2', 'scrap'), [])
        box, *counters = bar.shelf_lit('backbar2', 'neon')  # the back alone, of what is behind the bottles: a bottle before it does not glow
        self.assertLess(box['box'][1][1], -bar.SHELF_DEPTH / 2 + 0.05)
        # Its lower half is lit as the counter is, but for the top's edge: the shelves and the cornice are painted from the
        # same rows, and a texel glows by the one place it is read at, so one box takes in every edge of that material.
        self.assertEqual([one['part'] for one in counters[:2]], [one['part'] for one in bar.lit('straight2', 'neon')[:2]])
        edges = counters[2]['box']; self.assertEqual(counters[2]['part'], 'light in the edges of the top and the shelves')
        self.assertLess(edges[0][2], bar.HEIGHT - bar.TOP); self.assertGreater(edges[1][2], bar.SHELF_HEIGHT)
        self.assertGreater(edges[0][1], -bar.SHELF_DEPTH / 2 + 0.05)  # clear of the lit back, and of the bottles before it
        # Its lower half is the counter: the same section to the front, and the counter's own paint, row for row.
        vertices = bar.shelf_mesh('backbar1')[0]; front = vertices[:, 1].max()
        for reach, z in ((bar.REACH, bar.HEIGHT), (bar.BODY, bar.PLINTH), (bar.FOOT, 0.0)):
            self.assertTrue((np.abs(vertices[:, 1] - (front - bar.REACH + reach)) + np.abs(vertices[:, 2] - z) < 1e-9).any(), (reach, z))
        counter, unit = bar.maps('club', 1), bar.shelf_maps('club', 1)
        for band in ('panel', 'plinth', 'lip', 'strip'):
            (top, bottom), (from_top, from_bottom) = bar.SHELF_BANDS[band], bar.BANDS[band]
            np.testing.assert_array_equal(unit['base_color'][top:bottom], counter['base_color'][from_top:from_bottom], band)
        with tempfile.TemporaryDirectory() as scratch:
            record = bar.build(Path(scratch) / 'unit', 'backbar1', 'lounge', 1)
            self.assertEqual((record['height'], record['depth'], record['joints']), (bar.SHELF_HEIGHT, bar.SHELF_DEPTH, []))

    def test_a_back_bars_lights_are_its_lights_alone_and_whole(self):
        """A texel glows by the one place it is read at, and the shelves, cornice and uprights are painted from the
        counter's rows: a steel worktop glowed in a stripe and half of each neon edge was dark (review, 2026-12-08)."""
        size = 256; rows = lambda band: slice(*(edge * size // bar.SIZE for edge in bar.SHELF_BANDS[band]))
        vertices, _, uvs, faces = bar.shelf_mesh('backbar2', 0); where, covered = glow.position_map(vertices, uvs, faces, size)
        back, *_, edges = bar.shelf_lit('backbar2', 'neon')
        held = glow.inside(where, covered, back['box']); within = np.zeros_like(held); within[rows('back')] = True
        self.assertTrue(held[rows('back')].mean() > 0.9); self.assertFalse((held & ~within).any())  # the lit back, and nothing else of the unit
        self.assertEqual(edges['part'], 'light in the edges of the top and the shelves')
        lip = np.zeros_like(held); lip[rows('lip')] = True; lip &= covered
        self.assertTrue(glow.inside(where, covered, edges['box'])[lip].all())  # every edge of the top's material is in its box

    def test_no_bottle_stands_up_into_what_is_over_its_shelf(self):
        top, _ = bar.SHELF_BANDS['bottles']; under = bar.SHELF_HEIGHT - bar.CORNICE
        for seed in range(6):
            vertices, _, uvs, faces = bar.shelf_mesh('backbar2', seed); z = vertices[np.unique(faces[(uvs[faces][:, :, 1] * bar.SIZE > top).all(1)])][:, 2]
            for over in (*(shelf - bar.SHELF_BOARD for shelf in bar.SHELVES[1:]), under):
                self.assertFalse(((z > over - bar.BOTTLE_CLEAR + 1e-9) & (z < over + bar.SHELF_BOARD - 1e-9)).any(), (seed, over))

    def test_a_cut_closes_its_posts_and_a_panel_is_painted_at_its_own_height(self):
        for piece in ('straight1', 'straight3'):
            vertices, normals, _, _ = bar.mesh(piece); proud = np.abs(vertices[:, 1] - (bar.BODY + bar.PROUD)) < 1e-9
            for way in (-1.0, 1.0):  # the post's end at either cut, looking out of the piece
                self.assertTrue((proud & (np.abs(normals[:, 0] - way) < 1e-9) & (np.abs(vertices[:, 0] - way * np.ptp(vertices[:, 0]) / 2) < 1e-9)).any(), (piece, way))
        rise = bar.HEIGHT - bar.TOP - bar.PLINTH
        for y0, z0, y1, z1, band, across0, across1, _ in bar.profile():
            if band in ('panel', 'back') and {z0, z1} == {bar.PLINTH, bar.HEIGHT - bar.TOP - bar.STRIP}:  # the face under the strip, front and back
                self.assertEqual({across0, across1}, {1.0, bar.STRIP / rise}, band)

    def test_an_ends_top_follows_its_rim(self):
        """Laid flat, the top's edge paint ran straight and stopped where the curve began (review, 2026-12-08)."""
        vertices, _, uvs, _ = bar._made('end').arrays(); reach = np.hypot(vertices[:, 0], vertices[:, 1])
        top = np.isclose(vertices[:, 2], bar.HEIGHT) & (uvs[:, 1] * bar.SIZE < bar.BANDS['top'][1])  # the top's own faces, not the lip's that meet them
        rim = top & np.isclose(reach, bar.REACH); self.assertGreater(int(rim.sum()), 20)
        across = (uvs[:, 1] * bar.SIZE - bar.BANDS['top'][0] - bar.INSET) / (bar.BANDS['top'][1] - bar.BANDS['top'][0] - 2 * bar.INSET)
        np.testing.assert_allclose(across[rim], 0.0, atol=1e-6)  # the paint's front edge, all the way round: laid flat it read from 0 to 1 across
        middle = top & (reach < bar.END_RING * bar.REACH + 1e-6)
        self.assertTrue(((across[middle] > (1 - bar.END_RING) / 2 - 1e-6) & (across[middle] < (1 + bar.END_RING) / 2 + 1e-6)).all())  # the middle keeps clear of both edges

    def test_a_corner_blocks_its_counter_and_not_the_floor_inside_its_curve(self):
        """One block on a corner's footprint shut the bartender out of the crook of the bar (review, 2026-12-08)."""
        for piece in bar.PIECES:
            stated = bar.blocks(piece)
            if piece == 'flap':
                continue  # its own test
            if piece not in ('cornerOut', 'cornerIn'):
                self.assertIsNone(stated, piece); continue  # convex from above: its footprint is its block
            vertices = bar.mesh(piece)[0]; polygons = [convert.hull(one) for one in stated]
            self.assertEqual(len(convert.outside(vertices, polygons, convert.BLOCK_SLACK)), 0, piece)  # nothing of it is walked through
            self.assertTrue(all(len(one) == 4 for one in polygons), piece)
            # The floor just inside its inner edge lies in its footprint's hull, which reaches the chord across the curve.
            low, high = vertices[:, :2].min(0), vertices[:, :2].max(0); rim = vertices[np.isclose(vertices[:, 2], bar.HEIGHT)][:, :2]
            centre = min(([low[0], low[1]], [low[0], high[1]], [high[0], low[1]], [high[0], high[1]]), key=lambda corner: float(np.ptp(np.hypot(*(rim - corner).T))))  # the box's corner the curve turns about
            reach = np.hypot(*(rim - centre).T); self.assertAlmostEqual(float(reach.min()), bar.RADIUS - bar.REACH, places=3, msg=piece)
            floor = [np.array(centre) + (bar.RADIUS - bar.REACH - gap) * np.array([np.cos(angle), np.sin(angle)]) * np.sign(np.array([(low + high)[0] / 2 - centre[0], (low + high)[1] / 2 - centre[1]]))
                     for gap, angle in ((0.05, 20), (0.05, 45), (0.05, 70), (0.15, 45)) for angle in [np.radians(angle)]]  # between the inner edge and the chord across it, 0.2 m deep
            self.assertEqual(len(convert.outside(floor, polygons)), len(floor), piece)
            self.assertEqual(len(convert.outside(floor, [convert.hull(vertices)])), 0, piece)  # which one block on its footprint shut

    def test_a_flap_is_a_way_through_between_two_stubs_of_the_counter(self):
        """The way behind the bar (user, 2026-12-08): a module long, joined as a 1 m straight is, its top raised on one stub."""
        vertices, normals, uvs, faces = bar.mesh('flap'); self.assertEqual(bar.joints('flap'), bar.joints('straight1'))
        self.assertAlmostEqual(float(np.ptp(vertices[:, 0])), bar.MODULE); self.assertAlmostEqual(bar.height('flap'), bar.HEIGHT + bar.MODULE - 2 * bar.STUB)
        low = vertices[vertices[:, 2] < bar.HEIGHT - 1e-6]; way = (np.abs(low[:, 0]) < bar.MODULE / 2 - bar.STUB - 1e-6)
        self.assertFalse(way.any())  # nothing of the counter stands in the way through
        raised = vertices[vertices[:, 2] > bar.HEIGHT + 1e-6]; self.assertAlmostEqual(float(raised[:, 0].max()), -bar.MODULE / 2 + bar.STUB - bar.FLAP_BACK)  # the flap stands on the first stub, back from its face
        self.assertAlmostEqual(float(np.ptp(raised[:, 1])), 2 * bar.REACH)  # as wide as the top it was
        stated = bar.blocks('flap'); polygons = [convert.hull(one) for one in stated]; self.assertEqual(len(polygons), 2)
        self.assertEqual(len(convert.outside(vertices, polygons, convert.BLOCK_SLACK)), 0)  # all of it is blocked,
        walked = [[x, y] for x in (-0.3, 0.0, 0.3) for y in (-0.3, 0.0, 0.3)]; self.assertEqual(len(convert.outside(walked, polygons)), len(walked))  # and the way is not
        self.assertGreaterEqual(bar.MODULE - 2 * bar.STUB, 0.8)  # wide enough to walk
        # Its lights are a 1 m straight's, and the flap's own faces come before the stubs', whose places the boxes hold.
        self.assertEqual([one['part'] for one in bar.lit('flap', 'neon')], ['light strip under the top', "light in the top's edge"])  # no panel stands between its posts
        self.assertEqual(bar.lit('flap', 'neon')[1]['box'][1][2], round(bar.height('flap') + 0.005, 3))  # the raised flap's edges with the stubs'
        first_low = int(np.argmax(vertices[faces].max(1)[:, 2] <= bar.HEIGHT + 1e-6)); self.assertTrue((vertices[faces[:first_low]].max(1)[:, 2] > bar.HEIGHT).all())
        self.assertTrue((vertices[faces[first_low:]][:, :, 2] <= bar.HEIGHT + 1e-6).all())

    def test_the_published_set_states_what_the_builder_gives(self):
        """Its boxes are copies of the builder's: a measure changed here leaves the set lighting the model that was."""
        models = json.loads((Path(__file__).parent / 'sets' / 'bar-game.json').read_text(encoding='utf-8'))['models']
        pieces = {piece.lower(): piece for piece in bar.PIECES + bar.SHELF_PIECES}; self.assertEqual(len(models), len(bar.STYLES) * len(pieces))
        for name, model in models.items():
            style, piece, seed = model['source'].removeprefix('bar/').split('-'); piece = pieces[piece]; shelf = piece in bar.SHELF_PIECES
            self.assertEqual(seed, 's0', name); self.assertIs(model['square'], False, name)
            self.assertEqual(model['height'], round(bar.height(piece), 4), name)
            boxes = bar.shelf_lit(piece, style) if shelf else bar.lit(piece, style)
            self.assertEqual(model.get('lit', []), boxes, name)
            blocks = None if shelf else bar.blocks(piece); self.assertEqual(model.get('blocks'), blocks, name)  # where a corner blocks the ground
            self.assertEqual(model.get('measuredAt'), {'height': model['height'], 'square': False} if boxes or blocks else None, name)
            # one picture a style for the counters and one for the back bars: the first of each holds it, the rest show it
            owner = name.rsplit('_', 1)[0] + ('_bb1' if shelf else '_s1')  # a flap is the counter's paint too; self.assertEqual(model.get('skin'), None if name == owner else owner, name)
        for piece, style in (('zigzag', 'club'), ('end', 'tiki')):
            with tempfile.TemporaryDirectory() as scratch, self.assertRaisesRegex(ValueError, 'is one of .*(backbar2|lounge): '):
                bar.build(Path(scratch) / 'piece', piece, style)

    def test_no_shelf_edge_lies_in_an_uprights_face_and_an_end_is_closed(self):
        """Two faces in one plane are drawn now one, now the other: the shelves' edges crossed the uprights so (review, 2026-12-08)."""
        vertices, normals, uvs, faces = bar.shelf_mesh('backbar2', 0); row = uvs[:, 1] * bar.SIZE
        ahead = (np.abs(normals[:, 1] - 1) < 1e-9) & (vertices[:, 2] > bar.HEIGHT + 1e-6)  # what faces the room over the worktop
        band = lambda name: (row > bar.SHELF_BANDS[name][0]) & (row < bar.SHELF_BANDS[name][1])
        uprights, edges = set(np.round(vertices[ahead & band('panel'), 1], 6)), set(np.round(vertices[ahead & band('lip'), 1], 6))
        self.assertTrue(uprights and edges and not uprights & edges, (uprights, edges))
        vertices, normals, _, _ = bar.mesh('end'); joint = np.abs(vertices[:, 0] - vertices[:, 0].min()) < 1e-9
        self.assertTrue((joint & (np.abs(normals[:, 0] + 1) < 1e-9)).any())  # a face over its joint: it stood open there

    def test_the_command_refuses_a_run_before_it_builds_any_of_it(self):
        from argparse import Namespace
        from . import __main__ as command
        with tempfile.TemporaryDirectory() as scratch:
            asked = lambda *pieces, style='club': Namespace(output=scratch, style=style, piece=list(pieces), seed=0)
            for args, said in ((asked('straight1', 'cornerout'), 'A piece of bar is one of .*backbar2: cornerout'), (asked('straight1', style='tiki'), 'A style of bar is one of'),
                               (asked('end', 'end'), 'named once')):
                with self.assertRaisesRegex(ValueError, said):
                    command.command_bar(args)
            self.assertEqual(list(Path(scratch).iterdir()), [])
            (Path(scratch) / 'club-end-s0').mkdir()
            with self.assertRaisesRegex(ValueError, 'fresh folder is required for each piece'):
                command.command_bar(asked('straight1', 'end'))
            self.assertEqual([path.name for path in Path(scratch).iterdir()], ['club-end-s0'])

    def test_a_bottles_label_is_on_the_side_of_it_that_faces_the_room(self):
        """Its sides and back are its glass: they ran from the skin's edge to its middle, half the label mirrored (review, 2026-12-08)."""
        top, _ = bar.SHELF_BANDS['bottles']; vertices, normals, uvs, faces = bar.shelf_mesh('backbar2', 3)
        bottles = np.unique(faces[(uvs[faces][:, :, 1] * bar.SIZE > top).all(1)]); across = (uvs[bottles, 0] * bar.SKINS) % 1 - 0.5  # through its skin, from its middle
        away = (normals[bottles, 1] < -1e-6) & (normals[bottles, 2] < 0.99)  # what faces the wall, its cap apart
        self.assertTrue(away.any() and (np.abs(across[away]) > 0.42).all(), float(np.abs(across[away]).min()))
        self.assertTrue((np.abs(across[~away]) < 0.3).any())  # and the label where it is looked at


if __name__ == '__main__':
    unittest.main()
