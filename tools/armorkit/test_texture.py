"""A part's texels are traced back to the generated outfit, coloured there and sorted into tint channels."""
import tempfile
import types
import unittest
from pathlib import Path

import numpy as np

from . import export, texture

SQUARE = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float)  # texture coordinates of a part that fills its texture
FACES = np.array([[0, 1, 2], [0, 2, 3]])
FABRIC, TAN, PLATE = (0.35, 0.32, 0.29), (0.55, 0.44, 0.31), (0.58, 0.60, 0.60)


def shaded(colour, count, rng):
    """One flat material as a generated source shows it: shaded lighter and darker, with a little noise."""
    return np.clip(np.array(colour) * rng.uniform(0.8, 1.1, (count, 1)) + rng.normal(0, 0.006, (count, 3)), 0, 1)


class RasterTests(unittest.TestCase):
    def test_every_texel_of_a_covered_square_has_a_face_and_weights_that_give_its_centre(self):
        owner, weight = texture.raster(SQUARE, FACES, 8)
        self.assertTrue((owner >= 0).all())
        self.assertTrue(np.allclose(weight.sum(axis=2), 1.0))
        centre = (weight[:, :, :, None] * SQUARE[FACES[owner]]).sum(axis=2)
        rows, columns = np.mgrid[0:8, 0:8]
        self.assertTrue(np.allclose(centre, np.stack([(columns + 0.5) / 8, (rows + 0.5) / 8], axis=2)))  # u along a row, v down

    def test_a_face_covers_only_the_centres_inside_it(self):
        owner, _ = texture.raster(SQUARE, FACES[:1], 8)  # the half below the diagonal, counting v downward: u > v
        rows, columns = np.mgrid[0:8, 0:8]
        self.assertTrue(np.array_equal(owner >= 0, columns >= rows))

    def test_a_face_smaller_than_a_texel_still_gets_one(self):
        tiny = np.array([[0.51, 0.51], [0.52, 0.51], [0.51, 0.52]])
        owner, weight = texture.raster(tiny, np.array([[0, 1, 2]]), 8)
        self.assertEqual(np.argwhere(owner == 0).tolist(), [[4, 4]])
        self.assertTrue(np.allclose(weight[4, 4], 1 / 3))

    def test_colours_spread_into_empty_neighbours_and_not_round_the_border(self):
        filled = np.zeros((6, 6), bool); filled[2, 0] = True
        value = np.where(filled, 7, 0)
        wider, spreaded = texture.spread(filled, value, passes=1)
        self.assertEqual(sorted(np.argwhere(wider).tolist()), [[1, 0], [2, 0], [2, 1], [3, 0]])  # not column 5, across the border
        self.assertTrue((spreaded[wider] == 7).all() and (spreaded[~wider] == 0).all())
        self.assertFalse(filled[1, 0])  # the given arrays are left alone

    def test_spread_copies_the_first_neighbour_from_the_previous_pass_only(self):
        def reference(filled, value, passes):
            filled, value = filled.copy(), value.copy()
            h, w = filled.shape
            for _ in range(h + w if passes is None else passes):
                before = filled.copy()
                for y, x in np.argwhere(~before):
                    for row, col in ((y-1, x), (y+1, x), (y, x-1), (y, x+1)):
                        if 0 <= row < h and 0 <= col < w and before[row, col]:
                            filled[y, x], value[y, x] = True, value[row, col]
                            break
                if np.array_equal(filled, before):
                    break
            return filled, value

        rng = np.random.default_rng(314)
        for shape in ((1, 1), (1, 17), (13, 1), (9, 13)):
            labels = np.arange(np.prod(shape), dtype=np.int32).reshape(shape)
            rgb = np.stack([labels, -labels, labels + 1], axis=2).astype(np.float32)
            for seeds in (labels == 0, labels < 0, labels >= 0, labels % 2 == 0, rng.random(shape) < 0.15):
                for passes in (0, 1, 3, 6, None):
                    mask, source = reference(seeds, labels, passes)
                    got, ids, colour = texture.spread(seeds, labels, rgb, passes=passes)
                    np.testing.assert_array_equal(got, mask, strict=True)
                    np.testing.assert_array_equal(ids, source, strict=True)
                    np.testing.assert_array_equal(colour, rgb.reshape(-1, 3)[source], strict=True)
                    for a, b in zip((seeds, labels, rgb), (got, ids, colour)):
                        self.assertFalse(np.shares_memory(a, b))


class SizeTests(unittest.TestCase):
    def test_a_larger_part_gets_a_larger_texture_within_the_limits(self):
        square = lambda side: (np.array([[0, 0, 0], [side, 0, 0], [side, side, 0], [0, side, 0]], float), FACES)
        self.assertEqual(texture.size(*square(0.2)), 256)  # 0.04 m2 at 2.2 mm a texel and 35 % cover: 154, so 256
        self.assertEqual(texture.size(*square(0.4)), 512)
        self.assertEqual(texture.size(*square(0.01)), 128)
        self.assertEqual(texture.size(*square(5.0)), 1024)


class ColourMapTests(unittest.TestCase):
    def test_a_texel_takes_the_colour_of_the_point_it_came_from(self):
        # the part lies anywhere now; its vertices remember where they were on the generated mesh
        positions = np.array([[0, 0, 5], [1, 0, 5], [1, 1, 5], [0, 1, 5]], float)
        read = lambda points: (np.concatenate([points[:, :2], np.zeros((len(points), 4))], axis=1), np.zeros(len(points), bool))
        colour, covered, missed = texture.colour_map(SQUARE, FACES, positions, read, 4)
        self.assertTrue(covered.all() and missed == 0)
        self.assertTrue(np.allclose(colour[1, 2], [0.625, 0.375, 0.0]))  # row 1, column 2: u = 2.5 / 4, v = 1.5 / 4

    def test_a_texel_with_no_colour_found_is_left_uncovered(self):
        positions = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float)
        read = lambda points: (np.ones((len(points), 6)), points[:, 0] > 0.5)
        _, covered, missed = texture.colour_map(SQUARE, FACES, positions, read, 4)
        self.assertEqual(missed, 8)
        self.assertTrue(covered[:, :2].all() and not covered[:, 2:].any())


class MaterialTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(3)
        self.colours = np.concatenate([shaded(FABRIC, 6000, rng), shaded(TAN, 2500, rng), shaded(PLATE, 1500, rng)])
        self.truth = np.repeat([0, 1, 2], [6000, 2500, 1500])
        self.found = texture.materials(self.colours, 3)

    def test_shaded_flat_tones_are_sorted_into_their_materials(self):
        which = texture.labels(self.colours, self.found['tones'])
        order = [int(np.bincount(which[self.truth == k]).argmax()) for k in range(3)]
        self.assertEqual(sorted(order), [0, 1, 2])
        self.assertGreater(np.mean(np.array(order)[self.truth] == which), 0.995)  # shading does not move a texel to another material
        for k, colour in enumerate((FABRIC, TAN, PLATE)):
            self.assertTrue(np.allclose(self.found['colours'][order[k]], colour, atol=0.04))
        self.assertEqual(order[0], 0)  # the heaviest mode comes first
        # a deep crease is much darker than its material and still that material
        creases = np.array([FABRIC, TAN, PLATE]) * 0.55
        self.assertEqual(texture.labels(creases, self.found['tones']).tolist(), order)

    def test_a_materials_highlight_is_still_that_material(self):
        # a warm grey cloth, tan gear and a sky-blue plate, as the second Site Guard was generated
        cloth, gear, plate = (0.36, 0.34, 0.31), (0.56, 0.40, 0.27), (0.36, 0.52, 0.61)
        rng = np.random.default_rng(5)
        found = texture.materials(np.concatenate([shaded(cloth, 6000, rng), shaded(gear, 2500, rng), shaded(plate, 1500, rng)]), 3)
        order = texture.labels(np.array([cloth, gear, plate]), found['tones']).tolist()
        self.assertEqual(sorted(order), [0, 1, 2])
        pale = lambda colour, share: tuple(np.asarray(colour) + share * (0.86 - np.asarray(colour)))  # toward a near white
        for share in (0.2, 0.4, 0.55, 0.65):  # where a plate catches the light it is paler: lighter and less blue at once
            self.assertEqual(texture.labels(np.array([pale(cloth, share), pale(gear, share), pale(plate, share)]), found['tones']).tolist(), order, share)
        washed = np.array([pale(plate, 0.65)])  # measured to the tones alone, this one is the cloth's
        nearest = np.argmin(np.linalg.norm(texture.tone(washed)[:, None] - found['tones'][None], axis=2), axis=1)
        self.assertEqual(nearest.tolist(), [order[0]])

    def test_a_lighter_material_of_the_same_hue_is_not_the_darker_ones_highlight(self):
        # charcoal cloth and pale grey plates: the plates' tone lies on the cloth's line toward white
        grey = lambda *shares: np.array([(share,) * 3 for share in shares])
        dark, light = texture.tone(grey(0.16, 0.88))
        self.assertGreater(np.linalg.norm(light - dark), 14.0)  # far enough apart to be found as two (`materials`, `apart`)
        probe = grey(0.10, 0.16, 0.24, 0.35, 0.65, 0.75, 0.82, 0.88, 0.95)  # the cloth and its highlights, then the plates shaded and lit
        for tones, want in ((np.array([dark, light]), [0, 0, 0, 0, 1, 1, 1, 1, 1]), (np.array([light, dark]), [1, 1, 1, 1, 0, 0, 0, 0, 0])):
            self.assertEqual(texture.labels(probe, tones).tolist(), want)
        blue = texture.tone(np.array([(0.36, 0.52, 0.61)]))[0]  # a material off that line keeps its highlights
        washed = np.array([tuple(np.array((0.36, 0.52, 0.61)) + 0.5 * (0.86 - np.array((0.36, 0.52, 0.61))))])
        self.assertEqual(texture.labels(np.concatenate([probe, washed]), np.array([dark, light, blue])).tolist(), [0, 0, 0, 0, 1, 1, 1, 1, 1, 2])

    def test_a_mesh_face_is_of_the_material_most_of_its_readings_show(self):
        # a strip of 40 cells along x, two faces each; the colour at a point is fabric, from x = 2 tan, from x = 3 plate
        positions = np.array([(x, y, 0.0) for x in np.linspace(0, 4, 41) for y in (0.0, 0.1)])
        faces = np.array([face for i in range(40) for face in ([2 * i, 2 * i + 2, 2 * i + 1], [2 * i + 1, 2 * i + 2, 2 * i + 3])])
        rng = np.random.default_rng(5)
        asked = []

        def read(points):
            asked.append(len(points))
            kind = (points[:, 0] >= 2).astype(int) + (points[:, 0] >= 3)
            values = np.concatenate([shaded(colour, 1, rng) for colour in np.array([FABRIC, TAN, PLATE])[kind]])
            return values, (points[:, 0] > 2.5) & (points[:, 0] < 2.6)  # one cell of the tan has no colour
        which, found = texture.mesh_materials(positions, faces, read, 3)
        self.assertEqual(asked, [4 * len(faces)])  # each face at its middle and toward each corner
        fabric, tan, plate = texture.labels(np.array([FABRIC, TAN, PLATE]), found['tones']).tolist()
        self.assertEqual(fabric, 0)  # the commonest first
        middle = positions[faces].mean(axis=1)[:, 0]
        expected = np.where(middle < 2, fabric, np.where(middle < 3, tan, plate))
        expected[(middle > 2.5) & (middle < 2.6)] = fabric  # a face with no reading is of the commonest material
        self.assertEqual(which.tolist(), expected.tolist())
        # a face across the line between two materials goes to the one three of its four readings show
        across = np.array([(1.9, 0, 0), (2.02, 0, 0), (1.9, 0.1, 0)])
        again, _ = texture.mesh_materials(np.concatenate([positions, across]), np.concatenate([faces, [[82, 83, 84]]]), read, 3)
        self.assertEqual(again[-1], fabric)

    def test_the_mesh_read_finds_a_small_accent_where_the_brief_says_one_is_small(self):
        # laces on 1% of a boot are no material by the colours alone, and one where the brief marks them small
        rng = np.random.default_rng(0)
        colours = np.concatenate([np.tile((200, 40, 40), (600, 1)), np.tile((40, 40, 200), (385, 1)), np.tile((40, 200, 40), (15, 1))]).astype(float) + rng.normal(0, 2, (1000, 3))
        read = lambda points: (colours[np.arange(len(points)) % 1000], np.zeros(len(points), bool))
        positions, faces = rng.random((3000, 3)), np.arange(3000).reshape(-1, 3)
        with self.assertRaisesRegex(ValueError, 'show 2 materials'):
            texture.mesh_materials(positions, faces, read, 3)
        self.assertEqual(len(texture.mesh_materials(positions, faces, read, 3, faint=True)[1]['tones']), 3)

    def test_a_tint_texture_is_filled_to_its_last_texel_from_the_nearest_chart(self):
        which = texture.labels(np.array([FABRIC, TAN, PLATE]), self.found['tones'])
        channels = [None] * 3
        for k, name in zip(which, ('cloth1', 'leather1', 'metal1')):
            channels[k] = name
        colour = np.zeros((32, 32, 3)); covered = np.zeros((32, 32), bool)
        colour[:, :4], covered[:, :4] = TAN, True
        colour[:, 28:], covered[:, 28:] = FABRIC, True
        shades, layers = texture.tint_maps(colour, covered, self.found, channels)
        self.assertTrue((layers[:, :16] == export.LAYERS['leather1']).all() and (layers[:, 16:] == export.LAYERS['cloth1']).all())
        self.assertTrue((shades[:, 4:16] == shades[:, 3:4]).all() and (shades[:, 16:28] == shades[:, 28:29]).all())
        filled, value = texture.spread(np.zeros((4, 4), bool), np.ones((4, 4)), passes=None)
        self.assertFalse(filled.any())  # nothing to spread from: it stops

    def test_a_part_is_tinted_in_the_materials_its_slot_wears_and_no_other(self):
        which = texture.labels(np.array([FABRIC, TAN, PLATE]), self.found['tones'])
        channels = [None] * 3
        for k, name in zip(which, ('cloth1', 'leather1', 'metal1')):
            channels[k] = name
        fabric, tan, plate = which.tolist()
        among = np.ones(3, bool)
        among[tan] = False  # a boot: no tan flap is worn there, though its dark leather has a flap's tone
        self.assertEqual(texture.labels(np.array([FABRIC, TAN, PLATE]), self.found['tones'], among)[1] in (fabric, plate), True)
        colour, covered = np.zeros((16, 16, 3)), np.ones((16, 16), bool)
        colour[:, :8], colour[:, 8:] = TAN, FABRIC
        layers = texture.tint_maps(colour, covered, self.found, channels, speck=0, among=among)[1]
        self.assertFalse((layers == export.LAYERS['leather1']).any())
        self.assertTrue((layers[:, 8:] == export.LAYERS['cloth1']).all())
        only = np.zeros(3, bool)
        only[tan] = True  # a closing takes the first material the part wears, not the outfit's commonest
        closing = np.zeros((16, 16), bool)
        closing[4:8, 10:14] = True
        layers = texture.tint_maps(colour, covered, self.found, channels, speck=0, closing=closing, among=only)[1]
        self.assertTrue((layers == export.LAYERS['leather1']).all())
        # edged, a closing is what its own texels were read as: a shin's, inside the boot it ends in
        closing[4:8, 2:6] = True
        right = closing.copy()
        right[:, :8] = False
        layers = texture.tint_maps(colour, covered, self.found, channels, speck=0, closing=right, edged=True)[1]
        self.assertTrue((layers[:, 8:] == export.LAYERS['cloth1']).all())
        left = closing.copy()
        left[:, 8:] = False
        layers = texture.tint_maps(colour, covered, self.found, channels, speck=0, closing=left, edged=True)[1]
        self.assertTrue((layers[4:8, 2:6] == export.LAYERS['leather1']).all())
        # a material keeps a share of its drawn highlights: what is lighter than its lit shade
        shiny = colour.copy()
        shiny[2:4, 2:4] = np.minimum(np.asarray(TAN, float) * 1.3, 255 if np.max(TAN) > 1 else 1.0)
        full = texture.tint_maps(shiny, covered, self.found, channels, speck=0)[0]
        dulled = texture.tint_maps(shiny, covered, self.found, channels, speck=0, highlights=[0.3] * 3)[0]
        self.assertTrue((dulled[2:4, 2:4] < full[2:4, 2:4]).all())
        self.assertTrue((dulled[8:, :8] == full[8:, :8]).all() and (dulled <= full).all())
        for wrong in (np.zeros(3, bool), np.ones(2, bool)):
            with self.assertRaises(ValueError):
                texture.tint_maps(colour, covered, self.found, channels, among=wrong)

    def test_a_source_with_fewer_materials_than_asked_for_is_refused(self):
        with self.assertRaises(ValueError):
            texture.materials(self.colours[self.truth < 2], 3)
        with self.assertRaises(ValueError):  # a tone on a hundredth of the texels is a mark, not a material
            texture.materials(np.concatenate([self.colours[self.truth < 2], self.colours[self.truth == 2][:80]]), 3)
        with self.assertRaises(ValueError):
            texture.materials(np.zeros((0, 3)), 3)

    def test_a_tint_texture_gives_each_material_its_channel_and_a_shade_by_lightness(self):
        which = texture.labels(np.array([FABRIC, TAN, PLATE]), self.found['tones'])
        channels = [None] * 3
        for k, name in zip(which, ('cloth1', 'leather1', 'metal1')):
            channels[k] = name
        colour = np.zeros((8, 8, 3)); covered = np.zeros((8, 8), bool)
        colour[:, :3], covered[:, :3] = TAN, True
        colour[0, 0], colour[1, 0] = np.array(TAN) * 1.1, np.array(TAN) * 0.8
        colour[:, 3], covered[:, 3] = PLATE, True
        shades, layers = texture.tint_maps(colour, covered, self.found, channels, pad=1, speck=0)
        self.assertTrue((layers[:, :3] == export.LAYERS['leather1']).all() and (layers[:, 3:5] == export.LAYERS['metal1']).all())
        self.assertTrue((layers[:, 5:] == export.LAYERS[channels[0]]).all())  # beyond the spread: the first channel
        middle = texture.MIDDLE * (np.array(TAN) @ texture.LIGHT) / self.found['light'][which[1]]
        self.assertAlmostEqual(shades[4, 1], middle, delta=1)
        self.assertAlmostEqual(shades[0, 0], 1.1 * middle, delta=2)
        self.assertAlmostEqual(shades[1, 0], 0.8 * middle, delta=2)
        self.assertTrue((shades[:, 5:] == texture.MIDDLE).all())
        self.assertTrue(shades.min() >= texture.SHADES[0] and shades.max() <= texture.SHADES[1])
        self.assertEqual(export.read_tint(export.tint(shades, layers))[1].tolist(), layers.tolist())  # it is a tint texture
        with self.assertRaises(ValueError):
            texture.tint_maps(colour, covered, self.found, ['cloth1', 'leather1', 'no such channel'])

    def test_a_closing_is_drawn_in_the_outfits_commonest_material_as_dark_as_its_edge(self):
        fabric = int(texture.labels(np.array([FABRIC]), self.found['tones'])[0])
        self.assertEqual(fabric, 0)  # most of the outfit's texels: the first material
        channels = ['cloth1', 'leather1', 'metal1']
        # a part of tan and plate; its closing's texels were read off its edge, dark tan
        colour = np.zeros((8, 8, 3)); covered = np.ones((8, 8), bool)
        colour[:, :4], colour[:, 4:] = TAN, PLATE
        colour[2:4, 1:3] = np.array(TAN) * 0.6
        closing = texture.face_texels(SQUARE * 0.25 + (0.125, 0.25), FACES, [True, True], 8)
        self.assertTrue(np.array_equal(np.argwhere(closing), [(2, 1), (2, 2), (3, 1), (3, 2)]))
        self.assertFalse(texture.face_texels(SQUARE * 0.25 + (0.125, 0.25), FACES, [False, False], 8).any())
        plain_shades, plain_layers = texture.tint_maps(colour, covered, self.found, channels, speck=0)
        self.assertTrue((plain_layers[closing] != export.LAYERS['cloth1']).all() and (plain_shades[closing] < texture.MIDDLE - 30).all())
        shades, layers = texture.tint_maps(colour, covered, self.found, channels, closing=closing, speck=0)
        self.assertTrue((layers[closing] == export.LAYERS['cloth1']).all())  # a part with no cloth of its own
        self.assertTrue(np.array_equal(shades[closing], plain_shades[closing]))  # the crease it was cut along
        self.assertTrue(np.array_equal(layers[~closing], plain_layers[~closing]) and np.array_equal(shades[~closing], plain_shades[~closing]))
        shades, layers = texture.tint_maps(colour, covered, self.found, channels, closing=closing, speck=0, lit=(201, 150, 140))
        self.assertTrue((layers[closing] == export.LAYERS['cloth1']).all() and np.array_equal(shades[closing], plain_shades[closing]))
        self.assertTrue(np.array_equal(shades[~closing], plain_shades[~closing]))
        # an edge lighter than the cloth's open surface: no lighter than that
        dim = int(plain_shades[closing].max()) - 20
        shades, layers = texture.tint_maps(colour, covered, self.found, channels, closing=closing, speck=0, lit=(dim, 150, 140))
        self.assertTrue((layers[closing] == export.LAYERS['cloth1']).all() and (shades[closing] == dim).all())
        # and evened out: half the closing read twice as dark is one shade between the two, not two
        colour[2, 1:3] = np.array(TAN) * 0.3
        halves = texture.tint_maps(colour, covered, self.found, channels, speck=0)[0]
        self.assertGreater(int(halves[3, 1]) - int(halves[2, 1]), 20)
        shades, _ = texture.tint_maps(colour, covered, self.found, channels, closing=closing, speck=0)
        self.assertEqual(len(set(shades[closing].tolist())), 1)
        self.assertTrue(halves[2, 1] < shades[2, 1] < halves[3, 1])
        # in an armhole's shadow: darker by a set share, the closing's texels only
        shadow = np.zeros((8, 8), bool); shadow[2:6, 2] = True
        dark, layers = texture.tint_maps(colour, covered, self.found, channels, closing=closing, speck=0, shadow=shadow)
        self.assertTrue((layers[closing] == export.LAYERS['cloth1']).all())
        self.assertTrue(np.allclose(dark[2:4, 2], texture.ARMHOLE_SHADE * shades[2:4, 2].astype(float), atol=1))
        self.assertTrue(np.array_equal(dark[~(closing & shadow)], shades[~(closing & shadow)]))
        # and no darker than the darkest shade a texel may get
        low = texture.tint_maps(colour, covered, self.found, channels, closing=closing, speck=0, shadow=shadow, lit=(40, 150, 140))[0]
        self.assertTrue((low[closing & shadow] == texture.SHADES[0]).all() and (low[closing & ~shadow] == 40).all())
        for wrong in ({'shadow': shadow[:4]}, {'padded': shadow[:, :4]}, {'lit': (201, 150)}):  # not a flag per texel, or a shade per material
            with self.assertRaises(ValueError):
                texture.tint_maps(colour, covered, self.found, channels, closing=closing, speck=0, **wrong)

    def test_a_metal_is_drawn_on_its_own_faces_only_and_elsewhere_as_the_faces_material(self):
        channels = ['cloth1', 'leather1', 'metal1']
        colour = np.zeros((8, 8, 3)); covered = np.ones((8, 8), bool)
        colour[:, :4], colour[:, 4:] = TAN, PLATE
        colour[5:, 4:] = np.array(PLATE) * 0.8
        trim = np.full((8, 8), -1)
        trim[4:, 2:6] = 0  # faces of cloth: a frame's, those beside a plate, and what they cover of the leather
        plain_shades, plain_layers = texture.tint_maps(colour, covered, self.found, channels, speck=0)
        shades, layers = texture.tint_maps(colour, covered, self.found, channels, speck=0, trim=trim)
        frame = np.zeros((8, 8), bool); frame[4:, 4:6] = True
        self.assertTrue((plain_layers[frame] == export.LAYERS['metal1']).all() and (layers[frame] == export.LAYERS['cloth1']).all())
        self.assertTrue(np.array_equal(layers[~frame], plain_layers[~frame]))  # only what shows a metal changes
        self.assertTrue(np.array_equal(shades, plain_shades))
        # with most of the texels round it a plate's, a texel of those faces is still not drawn as the plate
        voted = texture.tint_maps(colour, covered, self.found, channels, speck=1, trim=trim)[1]
        self.assertTrue((voted[frame] == export.LAYERS['cloth1']).all())
        self.assertTrue((voted[:4, 4:] == export.LAYERS['metal1']).all() and (voted[:, 6:] == export.LAYERS['metal1']).all())
        with self.assertRaises(ValueError):
            texture.tint_maps(colour, covered, self.found, channels, speck=0, trim=trim[:4])
        with self.assertRaises(ValueError):
            texture.tint_maps(colour, covered, self.found, channels, speck=0, trim=np.full((8, 8), 3))

    def test_what_the_split_made_is_as_light_as_the_parts_own_cloth_where_nothing_shades_it(self):
        channels = ['cloth1', 'leather1', 'metal1']
        # a part of cloth, a third of it in the shade of a fold, with a closing and a cap of plate and of cloth
        colour = np.zeros((64, 64, 3)); covered = np.ones((64, 64), bool)
        colour[:] = FABRIC
        colour[:20] = np.array(FABRIC) * 0.7
        closing = np.zeros((64, 64), bool); closing[40:, :20] = True
        cap = np.zeros((64, 64), bool); cap[40:, 30:] = True
        colour[40:, 30:46] = np.array(FABRIC) * 0.6
        colour[40:, 46:] = PLATE
        shades, layers = texture.tint_maps(colour, covered, self.found, channels, pad=0, closing=closing, cap=cap)
        own = ~closing & ~cap
        flat = np.percentile(shades[own], texture.LIT)
        self.assertGreater(flat, np.median(shades[own]) - 1e-9)
        self.assertGreater(flat, shades[:20].max() + 30)  # the fold is darker than that
        cloth = cap.copy(); cloth[:, 46:] = False
        self.assertTrue((np.abs(shades[closing] - flat) <= 0.5).all() and (np.abs(shades[cloth] - flat) <= 0.5).all())
        self.assertTrue((layers[closing] == export.LAYERS['cloth1']).all() and (layers[cloth] == export.LAYERS['cloth1']).all())
        self.assertTrue((layers[cap & ~cloth] == export.LAYERS['metal1']).all() and (shades[cap & ~cloth] == texture.MIDDLE).all())  # the part has no plate of its own
        # the outfit's own shades, per material
        every = np.concatenate([colour[own], np.tile(np.array(PLATE) * 1.1, (500, 1)), np.tile(np.array(PLATE) * 0.8, (500, 1)), np.tile(PLATE, (2000, 1))])
        lit = texture.lit_shades(every, self.found)
        self.assertEqual(lit.shape, (3,))
        self.assertAlmostEqual(lit[0], flat, delta=1.0)
        self.assertAlmostEqual(lit[2], texture.MIDDLE * (np.array(PLATE) @ texture.LIGHT) / self.found['light'][2], delta=1.0)
        self.assertEqual(lit[1], texture.MIDDLE)  # a material the colours show none of

    def test_a_line_of_one_material_in_another_is_drawn_as_that_other(self):
        channels = ['cloth1', 'leather1', 'metal1']
        colour = np.zeros((64, 64, 3)); covered = np.ones((64, 64), bool)
        colour[:] = FABRIC
        colour[:, 40:] = np.array(FABRIC) * 0.8
        colour[10:50, 20:23] = PLATE  # piping three texels wide
        colour[30:32, 50:52] = PLATE  # a fleck, in the darker cloth
        colour[:, :10] = TAN  # a strap ten texels wide
        line = np.zeros((64, 64), bool); line[10:50, 20:23] = True; line[30:32, 50:52] = True
        as_read = texture.tint_maps(colour, covered, self.found, channels, pad=0, speck=0)
        self.assertTrue((as_read[1][line] == export.LAYERS['metal1']).all())
        shades, layers = texture.tint_maps(colour, covered, self.found, channels, pad=0)
        self.assertTrue((layers[line] == export.LAYERS['cloth1']).all())
        self.assertTrue((np.abs(shades[10:50, 20:23] - as_read[0][0, 30]) <= 1).all())  # at the shade of the cloth round it
        self.assertTrue((np.abs(shades[30:32, 50:52] - as_read[0][0, 60]) <= 1).all())
        self.assertTrue(np.array_equal(layers[~line], as_read[1][~line]) and np.array_equal(shades[~line], as_read[0][~line]))  # the strap stays
        wide = colour.copy(); wide[10:50, 20:32] = PLATE  # twelve texels: a plate
        self.assertTrue((texture.tint_maps(wide, covered, self.found, channels, pad=0)[1][12:48, 21:31] == export.LAYERS['metal1']).all())

    def test_beside_a_pad_a_cap_is_the_outfits_cloth(self):
        channels = ['cloth1', 'leather1', 'metal1']
        # a cap of 120 texels square: a third repeats the rim's cloth, creased dark in a band, a third the pad's strap,
        # and a third, grown from the pad's rim, the pad
        colour = np.zeros((256, 256, 3)); covered = np.ones((256, 256), bool)
        colour[:] = TAN
        cap = np.zeros((256, 256), bool); cap[64:184, 64:184] = True
        colour[64:184, 64:104], colour[64:184, 104:144], colour[64:184, 144:184] = FABRIC, TAN, PLATE
        colour[64:184, 80:84] = np.array(FABRIC) * 0.6
        padded = np.zeros((256, 256), bool); padded[64:184, 144:184] = True
        strap = np.zeros((256, 256), bool); strap[64:184, 104:144] = True
        lit = (201, 150, 140)
        as_read = texture.tint_maps(colour, covered, self.found, channels, pad=0, cap=cap, lit=lit)
        self.assertTrue((as_read[1][strap] == export.LAYERS['leather1']).all())  # wide enough to be no streak
        shades, layers = texture.tint_maps(colour, covered, self.found, channels, pad=0, cap=cap, padded=padded, lit=lit)
        cloth = cap & (as_read[1] == export.LAYERS['cloth1'])
        self.assertTrue((layers[strap] == export.LAYERS['cloth1']).all())
        self.assertTrue((shades[strap] == 201).all())  # at the cloth's lit shade
        self.assertTrue((shades[cloth] == 201).all())  # and so is what was read as cloth
        self.assertTrue((layers[padded] == export.LAYERS['metal1']).all() and (shades[padded] == 140).all())
        self.assertTrue(np.array_equal(layers[~cap], as_read[1][~cap]) and np.array_equal(shades[~cap], as_read[0][~cap]))
        none = texture.tint_maps(colour, covered, self.found, channels, pad=0, cap=cap, padded=np.zeros((256, 256), bool), lit=lit)
        self.assertTrue(np.array_equal(none[0], as_read[0]) and np.array_equal(none[1], as_read[1]))  # a cap with no pad is as it was

    def test_a_cap_keeps_its_rims_materials_without_their_streaks(self):
        channels = ['cloth1', 'leather1', 'metal1']
        # a cap of 128 texels square in a texture of 256: its left half repeats the rim's cloth, creased dark in a band and
        # with a streak of the plate two texels wide; its right half the pad over the knee
        colour = np.zeros((256, 256, 3)); covered = np.ones((256, 256), bool)
        colour[:] = TAN
        cap = np.zeros((256, 256), bool); cap[64:192, 64:192] = True
        colour[64:192, 64:128], colour[64:192, 128:192] = FABRIC, PLATE
        colour[64:192, 80:84] = np.array(FABRIC) * 0.6
        colour[64:192, 100:102] = PLATE
        lit = (201, 150, 140)
        plain_shades, plain_layers = texture.tint_maps(colour, covered, self.found, channels, pad=0, speck=0)
        streak = np.zeros((256, 256), bool); streak[64:192, 100:102] = True
        self.assertTrue((plain_layers[streak] == export.LAYERS['metal1']).all())
        shades, layers = texture.tint_maps(colour, covered, self.found, channels, pad=0, cap=cap, lit=lit)
        self.assertTrue((layers[streak] == export.LAYERS['cloth1']).all())  # the streak is the cloth round it
        cloth = cap & (plain_layers == export.LAYERS['cloth1'])
        self.assertTrue((shades[streak] == 201).all())  # at the cloth's lit shade
        self.assertLess(plain_shades[cloth].min(), texture.MIDDLE - 30)  # the rim's crease, repeated as a stripe
        self.assertTrue((shades[cloth] == 201).all())  # is gone: one shade to a material
        pad = np.zeros((256, 256), bool); pad[64:192, 128:192] = True
        self.assertTrue((layers[pad] == export.LAYERS['metal1']).all() and (shades[pad] == 140).all())  # the pad stays
        self.assertTrue(np.array_equal(layers[~cap], plain_layers[~cap]) and np.array_equal(shades[~cap], plain_shades[~cap]))
        # what lies round the cap has no say in it: tan on every side, and none on the cap
        self.assertNotIn(export.LAYERS['leather1'], layers[cap])
        # where a closing is flagged too, it is the closing's
        closing = np.zeros((256, 256), bool); closing[64:192, 160:192] = True
        shades, layers = texture.tint_maps(colour, covered, self.found, channels, pad=0, closing=closing, cap=cap, lit=lit)
        self.assertTrue((layers[closing] == export.LAYERS['cloth1']).all() and (shades[closing] <= 201).all())
        self.assertTrue((layers[pad & ~closing] == export.LAYERS['metal1']).all())

    def test_what_the_torso_wears_over_a_limb_is_found_by_its_reaching_the_cut(self):
        # a strip of five squares along x, two faces each, and a closing on its left end (vertices of its own)
        v = np.array([(x, y, 0) for x in range(6) for y in (0, 1)] + [(0, 0, 0), (0, 1, 0), (-1, 0.5, 0)], float)
        f = np.array([face for x in range(5) for face in ((2 * x, 2 * x + 2, 2 * x + 3), (2 * x, 2 * x + 3, 2 * x + 1))] + [(12, 13, 14)])
        closing = np.arange(len(f)) == 10
        tan, plate = 1, 2
        material = np.repeat([tan, tan, 0, tan, plate, 0], [2, 2, 2, 2, 2, 1])
        over = texture.overlaid(v, f, material, closing, [tan])
        # the vest's colour next to the cut and joined to it; not the same colour farther along, past the cloth
        self.assertEqual(np.flatnonzero(over).tolist(), [0, 1, 2, 3])
        self.assertEqual(np.flatnonzero(texture.overlaid(v, f, material, closing, [tan, plate])).tolist(), [0, 1, 2, 3])  # a plate away from the cut
        self.assertFalse(texture.overlaid(v, f, material, closing, []).any())
        self.assertFalse(texture.overlaid(v, f, material, np.zeros(len(f), bool), [tan]).any())  # no cut, nothing reaches it

    def test_a_parts_materials_are_told_by_face_and_along_its_cut(self):
        colour = np.zeros((8, 8, 3)); covered = np.ones((8, 8), bool)
        colour[:] = FABRIC
        rows, columns = np.mgrid[0:8, 0:8]
        colour[rows > columns] = TAN  # the texels of the second face: v greater than u
        which = texture.face_materials(SQUARE, FACES, colour, covered, self.found, 8)
        wanted = texture.labels(np.array([FABRIC, TAN]), self.found['tones'])
        self.assertEqual(which.tolist(), wanted.tolist())
        self.assertEqual(texture.face_materials(SQUARE, FACES, colour, np.zeros((8, 8), bool), self.found, 8).tolist(), [-1, -1])
        # along a cut: what a quarter or more of the closings' texels show, the outfit's cloth aside
        seen = np.full((4, 4), 0); seen[0] = [1, 1, 1, 2]; seen[1] = [1, 0, 0, -1]
        closing = np.zeros((4, 4), bool); closing[:2] = True
        self.assertEqual(texture.edge_materials(seen, closing), [1])  # four of seven; the one texel of material 2 is a mark
        self.assertEqual(texture.edge_materials(seen, closing, least=0.1), [1, 2])
        self.assertEqual(texture.edge_materials(seen, np.zeros((4, 4), bool)), [])

    def test_an_outfits_materials_have_the_two_channels_of_their_kind(self):
        self.assertEqual(texture.channels(['cloth', 'leather', 'metal']), [('cloth1', 'cloth2'), ('leather1', 'leather2'), ('metal1', 'metal2')])
        # two materials of a kind have a channel each, the commoner the first
        self.assertEqual(texture.channels(['cloth', 'leather', 'cloth', 'metal', 'metal', 'leather']),
                         [('cloth1', 'cloth1'), ('leather1', 'leather1'), ('cloth2', 'cloth2'), ('metal1', 'metal1'), ('metal2', 'metal2'), ('leather2', 'leather2')])
        self.assertEqual(texture.channels(['metal', 'cloth', 'cloth']), [('metal1', 'metal2'), ('cloth1', 'cloth1'), ('cloth2', 'cloth2')])
        self.assertEqual({name for pair in texture.channels(texture.KINDS) for name in pair}, set(export.LAYERS) - {'skin', 'hair', 'tattoo1', 'tattoo2'})
        for kinds in ([], ['cloth', 'silk'], ['cloth', 'cloth', 'cloth']):
            with self.assertRaises(ValueError):
                texture.channels(kinds)

    def strip(self, squares):
        # squares along x, two faces each: the first is beside the next square, the second beside the one before
        v = np.array([(x, y, 0) for x in range(squares + 1) for y in (0, 1)], float)
        return v, np.array([face for x in range(squares) for face in ((2 * x, 2 * x + 2, 2 * x + 3), (2 * x, 2 * x + 3, 2 * x + 1))])

    def test_a_garment_takes_its_kinds_second_channel_by_the_slot_it_is_worn_on(self):
        # a shirt, a vest across it, trousers that reach up onto the chest part, boots: cloth and leather
        v, f = self.strip(7)
        cloth, leather = 0, 1
        materials = np.repeat([cloth, cloth, leather, cloth, cloth, cloth, leather], 2)
        slots = np.repeat(['chest', 'chest', 'chest', 'chest', 'thigh', 'thigh', 'foot'], 2)
        flags = texture.worn_second(v, f, materials, slots, ['cloth', 'leather'])
        self.assertEqual(flags.shape, (14, 2))
        # the shirt is worn on the chest; the trousers on the thighs, their top on the chest part with them
        self.assertEqual(flags[materials == cloth, cloth].tolist(), [False] * 4 + [True] * 6)
        # the vest is worn on the chest, the boots on the feet
        self.assertEqual(flags[materials == leather, leather].tolist(), [False, False, True, True])
        # cloth showing on the vest's faces is the trousers' on the face beside them and the shirt's on the other
        self.assertEqual(flags[4:6, cloth].tolist(), [True, False])
        # leather showing on cloth is the vest's or the boots' beside it, and elsewhere what the slot the face is on says:
        # on the chest part the vest's, on the thighs leather worn on a leg
        self.assertEqual(flags[materials == cloth, leather].tolist(), [False] * 6 + [True] * 4)
        # a face no material was read for answers as its neighbours and its own slot do
        unread = materials.copy(); unread[13] = -1
        self.assertEqual(texture.worn_second(v, f, unread, slots, ['cloth', 'leather'])[13].tolist(), [True, True])
        # decided by where a garment is worn, not by the part a face is on: with the vest gone, shirt and trousers are one
        whole = texture.worn_second(v, f, np.where(np.arange(14) < 12, cloth, leather), slots, ['cloth', 'leather'])
        self.assertFalse(whole[:12, cloth].any())  # two squares on the thighs, four on the chest
        # an outfit with one garment of a kind is coloured by that kind's first channel, wherever it is worn
        self.assertFalse(texture.worn_second(v, f, np.zeros(14, int), np.repeat('thigh', 14), ['cloth']).any())
        self.assertTrue(texture.worn_second(v, f, materials, slots, ['cloth', 'leather'], second={'cloth': ('chest',), 'leather': ()})[:4, cloth].all())
        for given, kinds in ((materials[:-1], ['cloth', 'leather']), (materials, ['cloth']), (materials, ['cloth', 'silk'])):
            with self.assertRaises(ValueError):
                texture.worn_second(v, f, given, slots, kinds)

    def test_every_strap_on_a_limb_is_coloured_with_the_gloves_and_boots(self):
        # a vest, then down one side: a strap on the upper arm, one on the forearm, a glove; one on the thigh, a boot.
        # Cloth lies between them all, so each is a patch of its own
        v, f = self.strip(11)
        cloth, leather = 0, 1
        materials = np.repeat([leather, cloth, leather, cloth, leather, cloth, leather, cloth, leather, cloth, leather], 2)
        slots = np.repeat(['chest', 'chest', 'bicep', 'bicep', 'forearm', 'forearm', 'hand', 'thigh', 'thigh', 'shin', 'foot'], 2)
        flags = texture.worn_second(v, f, materials, slots, ['cloth', 'leather'])
        self.assertEqual(flags[materials == leather, leather][::2].tolist(), [False, True, True, True, True, True])
        self.assertEqual(set(texture.SECOND['leather']), {'shoulder', 'bicep', 'forearm', 'hand', 'thigh', 'shin', 'foot'})
        # a strap too thin to have faces of its own shows on the sleeve's faces. The sleeve is the shirt's, worn on the
        # chest, but the strap is where the face is: on the forearm
        v, f = self.strip(5)
        thin = texture.worn_second(v, f, np.repeat([leather, cloth, cloth, cloth, cloth], 2),
                                   np.repeat(['chest', 'chest', 'chest', 'forearm', 'forearm'], 2), ['cloth', 'leather'])
        self.assertFalse(thin[:, cloth].any())  # one shirt, on the first cloth channel throughout
        self.assertEqual(thin[:, leather].tolist(), [False] * 6 + [True] * 4)

    def test_what_the_split_added_takes_the_channel_of_the_edge_it_grew_from(self):
        v, f = self.strip(2)
        # a closing of two rings on the strip's left edge, a cap on its right, and an added face that touches nothing
        v = np.concatenate([v, [(-1, 0, 0), (-1, 1, 0), (-2, 0.5, 0), (3, 0.5, 0), (9, 9, 9), (9, 8, 9), (8, 9, 9)]])
        f = np.concatenate([f, [(0, 1, 7), (0, 7, 6), (6, 7, 8), (4, 9, 5), (10, 11, 12)]])
        added = np.arange(9) >= 4
        rows = np.array([[True, False]] * 2 + [[False, True]] * 2 + [[True, True]] * 5)
        flags = texture.added_second(v, f, added, rows)
        self.assertTrue(np.array_equal(flags[:4], rows[:4]))
        self.assertEqual(flags[4:].tolist(), [[True, False]] * 3 + [[False, True]] + [[False, False]])
        self.assertTrue(np.array_equal(texture.added_second(v, f[:4], added[:4], rows[:4]), rows[:4]))
        self.assertTrue(rows[4:].all())  # the rows given are left as they were
        for flagged, given in ((added[:-1], rows), (added, rows[:-1])):
            with self.assertRaises(ValueError):
                texture.added_second(v, f, flagged, given)

    def test_a_texel_takes_its_materials_second_channel_where_its_garment_does(self):
        which = texture.labels(np.array([FABRIC, TAN, PLATE]), self.found['tones'])
        kinds = [None] * 3
        for k, kind in zip(which, texture.KINDS):
            kinds[k] = kind
        channels = texture.channels(kinds)
        fabric, tan = int(which[0]), int(which[1])
        colour = np.zeros((8, 8, 3)); covered = np.ones((8, 8), bool)
        colour[:, :4], colour[:, 4:] = TAN, FABRIC
        covered[:, 7] = False
        second = np.zeros((8, 8, 3), bool)
        second[:4, :, tan] = True  # the upper rows are a garment that takes the leather's second channel
        second[2:, :, fabric] = True
        shades, layers = texture.tint_maps(colour, covered, self.found, channels, pad=0, second=second, speck=0)
        self.assertTrue((layers[:4, :4] == export.LAYERS['leather2']).all() and (layers[4:, :4] == export.LAYERS['leather1']).all())
        self.assertTrue((layers[:2, 4:7] == export.LAYERS['cloth1']).all() and (layers[2:, 4:7] == export.LAYERS['cloth2']).all())
        self.assertTrue((layers[:, 7] == export.LAYERS['cloth1']).all())  # not covered and not spread into: the first channel
        # without the flags every material is on its first channel, the shades the same
        plain_shades, plain = texture.tint_maps(colour, covered, self.found, channels, pad=0, speck=0)
        self.assertTrue(np.array_equal(plain_shades, shades))
        self.assertEqual(sorted(np.unique(plain).tolist()), sorted([export.LAYERS['cloth1'], export.LAYERS['leather1']]))
        # a closing is the outfit's cloth, in the channel the cloth has there
        closing = np.zeros((8, 8), bool); closing[:, 0] = True
        closed = texture.tint_maps(colour, covered, self.found, channels, pad=0, second=second, closing=closing, speck=0)[1]
        self.assertTrue((closed[:2, 0] == export.LAYERS['cloth1']).all() and (closed[2:, 0] == export.LAYERS['cloth2']).all())
        # spread, a chart's edge takes its channel outward with it
        spread = texture.tint_maps(colour, covered, self.found, channels, second=second, speck=0)[1]
        self.assertTrue((spread[:2, 7] == export.LAYERS['cloth1']).all() and (spread[2:, 7] == export.LAYERS['cloth2']).all())
        # the flags of faces, a row of them per face, laid out per texel
        rows = texture.face_texels(SQUARE, FACES, [[True, False, True], [False, True, True]], 8)
        self.assertEqual(rows.shape, (8, 8, 3))
        self.assertTrue(np.array_equal(rows[:, :, 0], texture.face_texels(SQUARE, FACES, [True, False], 8)) and rows[:, :, 2].all())
        self.assertTrue(np.array_equal(rows[:, :, 1], ~rows[:, :, 0]))
        for given in (second[:, :, :2], second[:4]):
            with self.assertRaises(ValueError):
                texture.tint_maps(colour, covered, self.found, channels, second=given)
        with self.assertRaises(ValueError):
            texture.tint_maps(colour, covered, self.found, [('cloth1', 'cloth2'), ('leather1',), ('metal1', 'metal2')])


def sheet(columns, rows, cell=0.01):
    """A flat sheet of square cells, two faces to a cell: vertices, faces, and the cell (column, row) of each face."""
    xs, ys = np.meshgrid(np.arange(columns + 1), np.arange(rows + 1), indexing='ij')
    points = np.stack([xs.ravel() * cell, np.zeros(xs.size), ys.ravel() * cell], axis=1)
    at = lambda i, j: i * (rows + 1) + j
    faces, cells = [], []
    for i in range(columns):
        for j in range(rows):
            faces += [(at(i, j), at(i + 1, j), at(i + 1, j + 1)), (at(i, j), at(i + 1, j + 1), at(i, j + 1))]
            cells += [(i, j), (i, j)]
    return points, np.array(faces), np.array(cells)


class TrimTests(unittest.TestCase):
    CLOTH, METAL, LEATHER = 0, 1, 2

    def setUp(self):
        # a sheet a metre tall: a plate 12 cm square, a frame a centimetre wide round a tab of cloth, a line of piping
        # between cloth and leather, and a strap of leather a centimetre wide
        self.v, self.f, cells = sheet(40, 100)
        i, j = cells.T
        self.plate = (i >= 4) & (i < 16) & (j >= 60) & (j < 72)
        ring = (i >= 22) & (i < 30) & (j >= 60) & (j < 68)
        self.frame = ring & ~((i >= 23) & (i < 29) & (j >= 61) & (j < 67))
        self.leather = ((i >= 4) & (i < 30) & (j >= 20) & (j < 30)) | ((i == 34) & (j >= 10) & (j < 90))
        self.piping = (i >= 4) & (i < 30) & (j == 30)
        self.tooth = np.zeros(len(self.f), bool)
        self.tooth[np.flatnonzero((i == 16) & (j == 65))[0]] = True  # half a cell standing out of the plate's side
        self.materials = np.where(self.leather, self.LEATHER, np.where(self.plate | self.frame | self.piping | self.tooth, self.METAL, self.CLOTH))

    def test_a_plate_stays_and_a_frame_a_face_wide_goes_to_what_it_lies_on(self):
        out = texture.trimmed(self.v, self.f, self.materials, [self.METAL])
        self.assertGreaterEqual((out[self.plate] == self.METAL).mean(), 0.98)  # all but a corner's face
        self.assertTrue((out[self.frame] == self.CLOTH).all())
        self.assertTrue((out[self.tooth] == self.CLOTH).all())
        self.assertTrue(np.isin(out[self.piping], (self.CLOTH, self.LEATHER)).all())
        self.assertTrue((out[self.piping] == self.LEATHER).any() and (out[self.piping] == self.CLOTH).any())  # from both sides
        other = ~(self.plate | self.frame | self.piping | self.tooth)
        self.assertTrue(np.array_equal(out[other], self.materials[other]))  # a strap of leather as narrow is no trim
        self.assertTrue(np.array_equal(self.materials, np.where(self.leather, self.LEATHER, np.where(other, self.CLOTH, self.METAL))))  # not changed in place

    def test_only_the_metals_named_are_trimmed(self):
        self.assertTrue(np.array_equal(texture.trimmed(self.v, self.f, self.materials, []), self.materials))
        out = texture.trimmed(self.v, self.f, self.materials, [self.LEATHER])
        self.assertTrue((out[self.frame] == self.METAL).all())
        strap = self.leather & (self.v[self.f].mean(axis=1)[:, 0] > 0.33)
        self.assertTrue((out[strap] != self.LEATHER).all() and (out[self.leather & ~strap] == self.LEATHER).mean() > 0.98)

    def test_an_outfit_all_of_one_metal_keeps_it(self):
        v, f, _ = sheet(2, 2)
        self.assertTrue((texture.trimmed(v, f, np.ones(len(f), int), [1]) == 1).all())
        with self.assertRaises(ValueError):
            texture.trimmed(v, f, np.ones(len(f) - 1, int), [1])


class UnderTests(unittest.TestCase):
    def test_a_caps_own_vertices_are_matched_to_the_cloth_they_lie_under(self):
        split = texture.split
        # a part: one own face, a cap of two faces on its edge, a closing
        points = np.array([(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0.2), (2, 1, 0.2), (0, -1, 0)], float)
        faces = np.array([(0, 1, 2), (1, 3, 2), (1, 4, 3), (0, 5, 1)])
        made = np.array([split.OWN, split.CAP, split.CAP, split.CLOSING])
        outfit = np.array([(1, 1, 0.21), (1, 1, 0.5), (2, 1, 0.6), (5, 5, 5)], float)
        only, near = texture.under(points, faces, made, outfit, [False, True, True, True])
        self.assertEqual(only.tolist(), [3, 4])  # not the edge's vertices, which the part's own face uses
        self.assertEqual(near.tolist(), [1, 2])  # the nearest is the belt's, and is not cloth
        only, near = texture.under(points, faces, made, outfit, [True] * 4)
        self.assertEqual(near.tolist(), [0, 2])
        outfit[1] = (1, 1, 3.0)  # the cloth over the cap is out of reach of its edge: the next
        self.assertEqual(texture.under(points, faces, made, outfit, [False, True, True, True], reach=1.5)[1].tolist(), [2, 2])
        self.assertEqual(texture.under(points, faces, made, outfit, [False, True, False, True], reach=1.5)[1].tolist(), [1, 1])  # none within reach: any
        only, near = texture.under(points, faces, made, outfit, [True] * 4, kind=split.CLOSING)
        self.assertEqual((only.tolist(), near.tolist()), ([5], [0]))
        only, near = texture.under(points, faces, made, outfit, [True] * 4, kind=(split.CAP, split.CLOSING))
        self.assertEqual(only.tolist(), [3, 4, 5])
        only, near = texture.under(points, faces[:1], made[:1], outfit, [False] * 4)
        self.assertEqual((len(only), len(near)), (0, 0))  # no cap
        with self.assertRaises(ValueError):
            texture.under(points, faces, made, outfit, [False] * 4)
        with self.assertRaises(ValueError):
            texture.under(points, faces, made[:2], outfit, [True] * 4)


class SoftMapTests(unittest.TestCase):
    def test_colours_are_read_at_the_vertices_and_spread_evenly_between_them(self):
        positions = np.array([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], float)
        read = lambda points: (np.stack([points[:, 0] ** 2, points[:, 1], np.full(len(points), 0.5)], axis=1), np.zeros(len(points), bool))
        soft = texture.soft_map(SQUARE, FACES, positions, read, 16)
        sharp, covered, _ = texture.colour_map(SQUARE, FACES, positions, read, 16)
        self.assertTrue(covered.all())
        self.assertTrue(np.allclose(soft[..., 1:], sharp[..., 1:], atol=1e-9))  # what is even between the vertices is as it was
        across = np.sqrt(sharp[..., 0])  # how far across each texel lies
        self.assertTrue(np.allclose(soft[..., 0], across, atol=1e-9))  # and the rest is, now, too
        self.assertGreater(np.abs(soft[..., 0] - sharp[..., 0]).max(), 0.2)


class FieldTests(unittest.TestCase):
    """A field of 256 voxels a side with one coloured sheet of voxels at x index 32."""

    @classmethod
    def setUpClass(cls):
        y, z = (axis.reshape(-1) for axis in np.mgrid[0:256, 0:256])
        coords = np.stack([np.full(len(y), 32), y, z], axis=1)
        attrs = np.tile(np.array([0.2, 0.4, 0.6, 0.0, 0.5, 1.0], np.float32), (len(y), 1))
        attrs[y >= 128, 0] = 0.8  # the upper half is redder
        with tempfile.TemporaryDirectory() as folder:
            np.savez(Path(folder) / 'field.npz', coords=coords, attrs=attrs, resolution=np.array(256))
            cls.field, cls.levels = texture.open_field(Path(folder) / 'field.npz')
        cls.on_sheet = (32 + 0.5) / 256 - 0.5

    def read(self, x_voxels, y):
        return texture.read_field(self.field, self.levels, np.array([[self.on_sheet + x_voxels / 256, y, 0.0]]))

    def test_a_point_on_the_shell_is_read_between_its_voxels(self):
        values, missed = self.read(0, -0.25)
        self.assertFalse(missed[0])
        self.assertTrue(np.allclose(values[0, :3], [0.2, 0.4, 0.6], atol=1e-5))
        self.assertAlmostEqual(float(self.read(0, 0.25)[0][0, 0]), 0.8, places=5)

    def test_a_point_a_few_voxels_off_the_shell_takes_the_nearest_voxel(self):
        values, missed = self.read(3, 0.25)
        self.assertFalse(missed[0])
        self.assertTrue(np.allclose(values[0, :3], [0.8, 0.4, 0.6], atol=1e-5))  # its own side of the sheet, not the other half

    def test_a_point_farther_off_takes_the_mean_of_the_nearest_block(self):
        y = (128 + 0.5) / 256 - 0.5  # just inside the redder half, whose blocks of 32 start at this row
        values, missed = self.read(20, y)
        self.assertFalse(missed[0])
        self.assertTrue(np.allclose(values[0, :3], [0.8, 0.4, 0.6], atol=1e-5))

    def test_a_point_far_from_any_voxel_is_missed(self):
        self.assertTrue(self.read(170, 0.25)[1][0])


class ReliefTests(unittest.TestCase):
    """A flat square of the simplified outfit, facing +z, u along +x and v along +y, under a tilted fine surface."""
    POSITIONS = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float) * 0.2
    NORMALS = np.tile([0.0, 0.0, 1.0], (4, 1))

    @staticmethod
    def reads(normal, missed=False):
        value = texture.tensors(np.array([normal], float))
        value[:, 3:] += 0.5
        return lambda points: (np.repeat(value, len(points), axis=0), np.full(len(points), missed))

    def bake(self, normal, **options):
        posed = options.pop('posed', self.POSITIONS * 1.8)
        added = options.pop('added', None)
        return texture.normal_map(SQUARE, FACES, options.pop('positions', self.POSITIONS), self.NORMALS, posed, self.reads(normal, **options), 8, added=added)

    def test_a_fine_surface_tilted_along_u_or_v_shows_in_red_or_green(self):
        tilt = np.radians(30)
        along_u, covered, missed = self.bake((np.sin(tilt), 0, np.cos(tilt)))
        self.assertTrue(covered.all() and missed == 0)
        self.assertTrue(np.allclose(along_u, [0.5 + 0.5 * np.sin(tilt), 0.5, 0.5 + 0.5 * np.cos(tilt)]))
        along_v = self.bake((0, np.sin(tilt), np.cos(tilt)))[0]
        self.assertTrue(np.allclose(along_v, [0.5, 0.5 + 0.5 * np.sin(tilt), 0.5 + 0.5 * np.cos(tilt)]))
        self.assertTrue(np.allclose(self.bake((0, -np.sin(tilt), -np.cos(tilt)))[0], along_v))  # a face wound the other way reads the same

    def test_a_reading_of_another_surface_and_a_texel_with_no_reading_stay_flat(self):
        steep = np.radians(80)
        self.assertTrue(np.allclose(self.bake((np.sin(steep), 0, np.cos(steep)))[0], texture.FLAT))
        image, _, missed = self.bake((0.5, 0, 0.866), missed=True)
        self.assertTrue(np.allclose(image, texture.FLAT) and missed == 64)

    def test_a_face_the_split_made_stays_flat(self):
        # the second face is a cap's: on the generated mesh its vertices repeat the rim's, so it has no area there
        positions = self.POSITIONS.copy(); positions[3] = positions[0]
        image = self.bake((0.5, 0, 0.866), positions=positions, posed=self.POSITIONS * 1.8)[0]
        rows, columns = np.mgrid[0:8, 0:8]
        self.assertTrue(np.allclose(image[columns < rows], texture.FLAT))  # the half the second face covers
        self.assertTrue(np.allclose(image[columns > rows], [0.75, 0.5, 0.933], atol=1e-3))
        # a flat closing spans its opening from rim to rim and is as large there as worn: only its flag tells it
        whole = self.bake((0.5, 0, 0.866))[0]
        self.assertTrue(np.allclose(whole[columns < rows], [0.75, 0.5, 0.933], atol=1e-3))
        flagged = self.bake((0.5, 0, 0.866), added=np.array([False, True]))[0]
        self.assertTrue(np.allclose(flagged[columns < rows], texture.FLAT) and np.allclose(flagged[columns > rows], [0.75, 0.5, 0.933], atol=1e-3))
        with self.assertRaises(ValueError):
            self.bake((0.5, 0, 0.866), added=np.array([True]))

    def test_the_directions_of_a_high_detail_mesh_are_read_whatever_its_winding(self):
        # a sheet of small triangles tilted 20 degrees about y, every other one wound backwards
        tilt = np.radians(20); grid = np.linspace(-0.2, 0.2, 81)
        x, y = (axis.reshape(-1) for axis in np.meshgrid(grid, grid, indexing='ij'))
        vertices = np.stack([x * np.cos(tilt), y, -x * np.sin(tilt)], axis=1)
        index = np.arange(81 * 81).reshape(81, 81)
        a, b, c, d = index[:-1, :-1].reshape(-1), index[1:, :-1].reshape(-1), index[1:, 1:].reshape(-1), index[:-1, 1:].reshape(-1)
        faces = np.concatenate([np.stack([a, b, c], axis=1), np.stack([a, d, c], axis=1)])  # the second set runs the other way round
        field, levels = texture.normal_field(vertices, faces, side=256)
        points = np.array([[0.05 * np.cos(tilt), 0.03, -0.05 * np.sin(tilt)], [-0.1 * np.cos(tilt), -0.07, 0.1 * np.sin(tilt) + 2 / 256]])
        values, missed = texture.read_field(field, levels, points)
        self.assertFalse(missed.any())
        fine = texture.fine_normals(values, np.tile([0.0, 0.0, 1.0], (2, 1)))
        self.assertTrue(np.allclose(fine, [np.sin(tilt), 0, np.cos(tilt)], atol=1e-3))
        self.assertTrue(np.allclose(texture.fine_normals(values, np.tile([0.0, 0.0, -1.0], (2, 1))), [-np.sin(tilt), 0, -np.cos(tilt)], atol=1e-3))

    def test_a_normal_map_is_written_bottom_row_first_with_the_material_that_binds_it(self):
        image = np.zeros((2, 4, 3)); image[0, 0] = (1.0, 0.5, 0.0)
        blob = texture.tga(image)
        self.assertEqual(len(blob), 18 + 2 * 4 * 3)
        self.assertEqual((blob[2], int.from_bytes(blob[12:14], 'little'), int.from_bytes(blob[14:16], 'little'), blob[16], blob[17]), (2, 4, 2, 24, 0))
        self.assertEqual(list(blob[18:21]), [0, 128, 255])  # the row at v = 0 comes first, stored blue, green, red
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(texture.write_relief(folder, 'pmh0_bicepl6030', image), 'pmh0_bicepl6030n')
            self.assertEqual((Path(folder) / 'pmh0_bicepl6030n.tga').read_bytes(), blob)
            material = (Path(folder) / 'pmh0_bicepl6030.mtr').read_text().splitlines()
            self.assertEqual(material[:2], ['renderhint NormalTangents', 'texture1 pmh0_bicepl6030n'])
            self.assertFalse(any(line.startswith('texture0') for line in material))  # the tint texture stays the colour
            with self.assertRaises(ValueError):
                texture.write_relief(folder, 'pmh0_bicepl60300', image)  # 17 characters with the n

    def test_a_normal_map_reads_back_and_comes_down_to_a_side_with_its_directions_whole(self):
        image = np.full((4, 4, 3), 0.5); image[..., 2] = 1.0  # flat: straight out
        image[:2, :2] = (np.array([0.6, 0.0, 0.8]) + 1.0) / 2.0  # one block leaning along u
        blob = texture.tga(image)
        np.testing.assert_allclose(texture.read_tga(blob), (np.round(image * 255) / 255), atol=1e-9)
        small = texture.relief_at(texture.read_tga(blob), 2)
        self.assertEqual(small.shape, (2, 2, 3))
        vectors = small * 2.0 - 1.0
        np.testing.assert_allclose(np.linalg.norm(vectors, axis=-1), 1.0, atol=1e-9)
        np.testing.assert_allclose(vectors[0, 0], [0.6, 0.0, 0.8], atol=0.01)
        np.testing.assert_allclose(vectors[1, 1], [0.0, 0.0, 1.0], atol=0.01)
        self.assertIs(texture.relief_at(image, 4), image)  # no larger than asked: kept
        opposed = np.full((2, 2, 3), 0.5); opposed[0, 0, 0], opposed[1, 1, 0] = 1.0, 0.0  # (1,0,0), (-1,0,0) and two zeros
        np.testing.assert_allclose(texture.relief_at(opposed, 1)[0, 0], [0.5, 0.5, 1.0])  # cancelled out: flat, not grey
        with self.assertRaises(ValueError):
            texture.relief_at(np.zeros((6, 6, 3)), 4)  # does not come down evenly
        with self.assertRaises(ValueError):
            texture.read_tga(b'\x00' * 18)
        clear = np.dstack([image, np.linspace(0, 1, 16).reshape(4, 4)])  # 32 bits: the alpha comes back with it
        np.testing.assert_allclose(texture.read_tga(texture.tga(clear)), np.round(clear * 255) / 255, atol=1e-9)


class ReliefShadeTests(unittest.TestCase):
    """A normal map of 32 texels a side with one fold running down it: the fine surface leans along u on either side."""

    @staticmethod
    def fold(ridge):
        image = np.empty((32, 32, 3)); image[:] = texture.FLAT
        lean = np.sin(np.radians(30)) * (1 if ridge else -1)
        image[:, 12:16, 0], image[:, 16:20, 0] = 0.5 - 0.5 * lean, 0.5 + 0.5 * lean  # away from the middle on a ridge, toward it in a crease
        image[:, 12:20, 2] = 0.5 + 0.5 * np.cos(np.radians(30))
        return image

    def test_a_flat_map_leaves_the_shade_alone(self):
        image = np.empty((16, 16, 3)); image[:] = texture.FLAT
        self.assertTrue(np.allclose(texture.relief_shade(image), 1.0))

    def test_a_ridge_is_lighter_along_its_top_and_a_crease_darker_along_its_bottom(self):
        ridge, crease = texture.relief_shade(self.fold(True)), texture.relief_shade(self.fold(False))
        self.assertTrue((ridge[:, 15:17] > 1.15).all())  # the limit is 1.2
        self.assertTrue((crease[:, 15:17] < 0.8).all())
        self.assertTrue((ridge[:, 15:17] > crease[:, 15:17] + 0.4).all())
        self.assertTrue(np.allclose(ridge[:, :5], 1.0) and np.allclose(ridge[:, 27:], 1.0))  # nothing far from the fold: a texel past where the bend is read
        self.assertTrue(np.allclose(ridge, ridge[:1]))  # the same all the way along it
        low, high = texture.RELIEF_SHADE
        for shade in (ridge, crease):
            self.assertTrue(shade.min() >= low and shade.max() <= high)

    def test_a_normal_that_flips_from_texel_to_texel_is_evened_and_a_fold_keeps_its_strength(self):
        # the edge of a garment lying on another: along a line the normal leans one way in one texel and the other in the next
        image = np.empty((32, 32, 3)); image[:] = texture.FLAT
        image[16, ::2, 1], image[16, 1::2, 1] = 0.8, 0.2
        image[16, :, 2] = 0.5 + 0.5 * np.sqrt(1 - 0.36)
        flecks = np.abs(np.diff(texture.relief_shade(image, broad=((1, 1.0),))[15:18, 4:28], axis=1)).max()
        low, high = texture.RELIEF_SHADE
        # unevened, the rows beside the line turn 0.3 one way and the other: the lightest and the darkest shade side by side
        self.assertLess(flecks, 0.25 * (high - low))
        ridge = texture.relief_shade(self.fold(True))
        self.assertTrue((ridge[:, 15:17] > 1.15).all())  # a fold two texels wide keeps its strength

    def test_a_fold_along_u_shows_as_one_along_v_does(self):
        turned = np.transpose(self.fold(True), (1, 0, 2))[:, :, [1, 0, 2]]  # the same fold, running along u
        self.assertTrue(np.allclose(texture.relief_shade(turned), texture.relief_shade(self.fold(True)).T))

    def test_charts_lying_close_are_not_read_as_bends_at_each_others_edges(self):
        # two charts four texels apart, each level but leaning its own way, as the packing leaves them
        image = np.empty((16, 32, 3)); image[:] = texture.FLAT
        charts = np.full((16, 32), -1); charts[:, 4:14], charts[:, 18:28] = 0, 1
        for chart, lean in ((0, -0.4), (1, 0.4)):
            image[charts == chart] = (0.5 + 0.5 * lean, 0.5, 0.5 + 0.5 * np.sqrt(1 - lean * lean))
        level = 1 - texture.SLOPE * (1 - np.sqrt(1 - 0.16))
        self.assertTrue(np.allclose(texture.relief_shade(image, charts)[charts >= 0], level))
        self.assertFalse(np.allclose(texture.relief_shade(image)[charts >= 0], level))  # without the charts their edges show
        # the chart of a texel comes from the faces: two triangles that share no laid-out vertex are two charts
        uvs = np.array([[0, 0], [0.4, 0], [0, 0.4], [0.6, 0.6], [1, 0.6], [0.6, 1]], float)
        found = texture.chart_map(uvs, np.array([[0, 1, 2], [3, 4, 5]]), 16)
        self.assertEqual((found[1, 1] >= 0, found[10, 10] >= 0, found[1, 1] != found[10, 10], found[15, 0]), (True, True, True, -1))

    def test_a_tilted_surface_is_darker_however_it_tilts(self):
        image = np.empty((16, 16, 3)); image[:] = (0.5 + 0.5 * np.sin(np.radians(40)), 0.5, 0.5 + 0.5 * np.cos(np.radians(40)))
        self.assertTrue(np.allclose(texture.relief_shade(image), 1 - texture.SLOPE * (1 - np.cos(np.radians(40)))))

    def test_smoothing_keeps_a_level_map_level_to_its_border(self):
        self.assertTrue(np.allclose(texture.smooth(np.full((9, 7, 2), 0.3), 2), 0.3))
        step = np.zeros((8, 8)); step[:, 4:] = 1.0
        self.assertTrue(np.allclose(texture.smooth(step, 1)[3], [0, 0, 0, 1 / 3, 2 / 3, 1, 1, 1]))

    def test_the_relief_reaches_the_tint_texture(self):
        rng = np.random.default_rng(3)
        found = texture.materials(np.concatenate([shaded(FABRIC, 6000, rng), shaded(TAN, 2500, rng), shaded(PLATE, 1500, rng)]), 3)
        colour = np.empty((32, 32, 3)); colour[:] = TAN
        covered = np.ones((32, 32), bool)
        channels = ['cloth1', 'leather1', 'metal1']
        plain = texture.tint_maps(colour, covered, found, channels)[0]
        deep = texture.tint_maps(colour, covered, found, channels, relief=self.fold(False))[0]
        self.assertTrue((deep[:, 15:17] < plain[:, 15:17] - 20).all())  # the crease is darker in the shade
        self.assertTrue(np.array_equal(deep[:, :5], plain[:, :5]))
        colour[:, 15:17] = np.array(TAN) * 0.7  # the generated colour already shows the crease about as dark as the relief would
        twice = texture.tint_maps(colour, covered, found, channels, relief=self.fold(False))[0]
        once = texture.tint_maps(colour, covered, found, channels)[0]
        self.assertTrue((twice[:, 15:17] >= once[:, 15:17] - 5).all())  # the darker of the two, not one on top of the other


class FakeAtlas:
    """Stands in for the unwrapping library: every face becomes a chart of its own."""
    atlas_count = 1

    def add_mesh(self, vertices, faces):
        self.vertices, self.faces = vertices, faces

    def generate(self, chart_options, pack_options):
        self.options = chart_options, pack_options

    def __getitem__(self, index):
        mapping = self.faces.reshape(-1)
        uvs = np.tile(np.array([[0, 0], [1, 0], [0, 1]], np.float32), (len(self.faces), 1))
        return mapping.astype(np.uint32), np.arange(len(mapping), dtype=np.uint32).reshape(-1, 3), uvs


class LayoutTests(unittest.TestCase):
    def test_the_layout_repeats_vertices_and_keeps_the_part(self):
        made = []
        library = types.SimpleNamespace(Atlas=lambda: made.append(FakeAtlas()) or made[-1], ChartOptions=types.SimpleNamespace, PackOptions=types.SimpleNamespace)
        vertices = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float)
        mapping, faces, uvs = texture.layout(library, vertices, FACES, 128)
        self.assertEqual((len(mapping), faces.shape, uvs.shape), (6, (2, 3), (6, 2)))
        self.assertTrue(np.array_equal(vertices[mapping[faces]], vertices[FACES]))
        self.assertEqual((made[0].options[1].resolution, made[0].options[1].padding), (128, texture.PAD))

    def test_a_layout_that_changes_the_part_is_refused(self):
        class Wrong(FakeAtlas):
            def __getitem__(self, index):
                mapping, faces, uvs = super().__getitem__(index)
                return mapping[::-1].copy(), faces, uvs
        library = types.SimpleNamespace(Atlas=Wrong, ChartOptions=types.SimpleNamespace, PackOptions=types.SimpleNamespace)
        with self.assertRaises(ValueError):
            texture.layout(library, np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float), FACES, 128)

    def test_a_part_whose_charts_fill_little_of_its_texture_is_laid_out_larger(self):
        class Small(FakeAtlas):  # charts a tenth of the texture across, as a hand's many small ones leave it
            def __getitem__(self, index):
                mapping, faces, uvs = super().__getitem__(index)
                return mapping, faces, uvs * self.share
        sizes = []

        def library(share):
            def atlas():
                made = Small(); made.share = share
                generate = made.generate
                made.generate = lambda chart_options, pack_options: sizes.append(pack_options.resolution) or generate(chart_options, pack_options)
                return made
            return types.SimpleNamespace(Atlas=atlas, ChartOptions=types.SimpleNamespace, PackOptions=types.SimpleNamespace)
        vertices = np.array([[0, 0, 0], [0.2, 0, 0], [0.2, 0.2, 0], [0, 0.2, 0]], float)
        # the fake lays each of the two faces over half the square: 0.04 m2 on a whole texture, 0.78 mm a texel at 256
        mapping, faces, uvs, side = texture.laid_out(library(1.0), vertices, FACES)
        self.assertEqual((side, sizes), (256, [256]))
        self.assertAlmostEqual(texture.texel_span(vertices[mapping], faces, uvs, side), 0.2 / 256)
        self.assertTrue(np.array_equal(vertices[mapping[faces]], vertices[FACES]))
        del sizes[:]  # on a tenth of it each way a texel spans 7.8 mm: twice the size, and again, until it spans 2.2 or less
        self.assertEqual((texture.laid_out(library(0.1), vertices, FACES)[3], sizes), (1024, [256, 512, 1024]))
        self.assertEqual(texture.laid_out(library(0.1), vertices, FACES, 512)[3], 512)  # no larger than the limit
        self.assertEqual(texture.laid_out(library(0.01), vertices, FACES)[3], texture.SIZES[1])
        self.assertEqual(texture.laid_out(library(1.0), np.array([[0, 0, 0], [5, 0, 0], [5, 5, 0], [0, 5, 0]], float), FACES, 512)[3], 512)


class RasterHeldTests(unittest.TestCase):
    def test_a_layout_drawn_before_is_given_again_and_another_is_drawn(self):
        first = texture.raster(SQUARE, FACES, 16)
        again = texture.raster(SQUARE.copy(), FACES.copy(), 16)
        self.assertIs(first[0], again[0])  # held, whatever arrays name it
        with self.assertRaises(ValueError):
            first[0][0, 0] = 5  # and not to be written to
        for other in (texture.raster(SQUARE, FACES, 8), texture.raster(SQUARE * 0.5, FACES, 16), texture.raster(SQUARE, FACES[:1], 16)):
            self.assertFalse(other[0].shape == first[0].shape and np.array_equal(other[0], first[0]))
        self.assertLessEqual(len(texture._RASTERS), texture.RASTERS_HELD)
        fresh = texture._raster(SQUARE, FACES, 16)  # a layout met again after others pushed it out is drawn the same
        back = texture.raster(SQUARE, FACES, 16)
        self.assertTrue(np.array_equal(fresh[0], back[0]) and np.array_equal(fresh[1], back[1]))


class SharpenTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(3)
        self.found = texture.materials(np.concatenate([shaded(FABRIC, 6000, rng), shaded(TAN, 2500, rng), shaded(PLATE, 1500, rng)]), 3)
        self.channels = ['cloth1', 'leather1', 'metal1']

    def tinted(self, colour, **more):
        return texture.tint_maps(colour, np.ones(colour.shape[:2], bool), self.found, self.channels, speck=0, **more)

    def test_an_edge_within_a_material_is_drawn_firmer_and_a_level_surface_left(self):
        colour = np.empty((32, 32, 3)); colour[:] = FABRIC
        colour[:, 16:] = np.array(FABRIC) * 0.85  # a soft step in one cloth
        plain, layers = self.tinted(colour)
        sharp, same = self.tinted(colour, sharpen=texture.SHARPEN)
        plain, sharp = plain.astype(int), sharp.astype(int)
        self.assertTrue(np.array_equal(layers, same))
        self.assertTrue((sharp[:, 15] > plain[:, 15] + 3).all() and (sharp[:, 16] < plain[:, 16] - 3).all())  # lighter on its light side, darker on its dark
        self.assertTrue(np.array_equal(sharp[:, :12], plain[:, :12]) and np.array_equal(sharp[:, 20:], plain[:, 20:]))  # past its reach
        self.assertTrue(np.array_equal(self.tinted(colour, sharpen=(2, 0.0))[0], plain))
        self.assertTrue(sharp.min() >= texture.SHADES[0] and sharp.max() <= texture.SHADES[1])

    def test_nothing_is_sharpened_across_two_materials_or_on_a_closing(self):
        colour = np.empty((32, 32, 3)); colour[:, :16], colour[:, 16:] = FABRIC, PLATE
        plain, sharp = self.tinted(colour)[0], self.tinted(colour, sharpen=texture.SHARPEN)[0]
        self.assertTrue(np.array_equal(plain, sharp))  # each material level on its own side of the line
        colour[:] = FABRIC; colour[:, 16:] = np.array(FABRIC) * 0.85
        closing = np.zeros((32, 32), bool); closing[8:24, 13:19] = True
        plain, sharp = self.tinted(colour, closing=closing)[0], self.tinted(colour, closing=closing, sharpen=texture.SHARPEN)[0]
        self.assertTrue(np.array_equal(plain[closing], sharp[closing]))


class WearTests(unittest.TestCase):
    """What a brief's `wear` draws into a tint texture: mottle, scuffed ridges, grime in creases."""

    def setUp(self):
        rng = np.random.default_rng(3)
        self.found = texture.materials(np.concatenate([shaded(FABRIC, 6000, rng), shaded(TAN, 2500, rng), shaded(PLATE, 1500, rng)]), 3)
        self.kinds = ['cloth', 'leather', 'metal']
        self.channels = ['cloth1', 'leather1', 'metal1']
        self.covered = np.ones((32, 32), bool)
        self.level, self.none = np.full((32, 32), 0.5), np.zeros((32, 32))

    def tinted(self, tone, wear, **more):
        colour = np.empty((32, 32, 3)); colour[:] = tone
        return texture.tint_maps(colour, self.covered, self.found, self.channels, speck=0, wear=wear, **more)[0].astype(int)

    def test_a_grain_is_the_same_whenever_it_is_read_and_stays_in_range(self):
        points = np.random.default_rng(1).uniform(-2, 2, (4000, 3))
        first = texture.grain(points, 0.1)
        self.assertTrue(np.array_equal(first, texture.grain(points, 0.1)))
        self.assertTrue(first.min() >= 0 and first.max() <= 1 and first.std() > 0.1)
        self.assertFalse(np.allclose(first, texture.grain(points, 0.1, seed=1)))
        # soft: two points a hundredth of a cell apart read nearly alike, and a lattice point reads the same from either side
        self.assertLess(np.abs(texture.grain(points + 0.001, 0.1) - first).max(), 0.05)
        self.assertAlmostEqual(float(texture.grain([[0.1 - 1e-9, 0.2, 0.3]], 0.1)[0]), float(texture.grain([[0.1 + 1e-9, 0.2, 0.3]], 0.1)[0]), places=5)

    def test_the_fields_follow_the_generated_outfit_not_the_layout(self):
        positions = np.array([[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]], float)
        mottle, scuff = texture.wear_fields(SQUARE, FACES, positions, 64, 2.0)
        self.assertEqual((mottle.shape, scuff.shape), ((64, 64), (64, 64)))
        for field in (mottle, scuff):
            self.assertTrue(field.min() >= 0 and field.max() <= 1)
        self.assertGreater(mottle.std(), 0.1)
        self.assertTrue(0.2 < (scuff > 0.5).mean() < 0.8)  # about half an edge is scuffed
        # the same surface laid out mirrored wears the same patches, mirrored
        again = texture.wear_fields(SQUARE[[1, 0, 3, 2]], FACES, positions, 64, 2.0)
        self.assertTrue(np.allclose(again[0][:, ::-1], mottle, atol=0.05) and np.allclose(again[1][:, ::-1], scuff, atol=0.15))
        # and half a part laid out leaves the rest of its texture level and unscuffed
        half, none = texture.wear_fields(SQUARE * 0.5, FACES, positions, 64, 2.0)
        self.assertTrue((half[40:, 40:] == 0.5).all() and (none[40:, 40:] == 0).all())

    def test_no_wear_changes_nothing(self):
        plain = self.tinted(TAN, None, relief=ReliefShadeTests.fold(True))
        clean = self.tinted(TAN, (0.0, self.kinds, self.level + 0.4, self.none + 1), relief=ReliefShadeTests.fold(True))
        self.assertTrue(np.array_equal(plain, clean))

    def test_a_surface_is_mottled_lighter_and_darker(self):
        mottle = self.level.copy(); mottle[:, :8], mottle[:, 24:] = 0.0, 1.0
        plain, worn = self.tinted(FABRIC, None), self.tinted(FABRIC, (1.0, self.kinds, mottle, self.none))
        share = texture.WEAR['cloth'][0]
        self.assertTrue(np.array_equal(worn[:, 8:24], plain[:, 8:24]))
        self.assertTrue(np.allclose(worn[:, :8], plain[:, :8] * (1 - share), atol=1) and np.allclose(worn[:, 24:], plain[:, 24:] * (1 + share), atol=1))
        half = self.tinted(FABRIC, (0.5, self.kinds, mottle, self.none))
        self.assertTrue(np.allclose(half[:, :8], plain[:, :8] * (1 - share / 2), atol=1))

    def test_a_ridge_is_scuffed_pale_where_its_scuff_lies_and_a_crease_holds_grime(self):
        scuff = self.none.copy(); scuff[:16] = 1.0
        ridge = ReliefShadeTests.fold(True)
        plain, worn = self.tinted(PLATE, None, relief=ridge), self.tinted(PLATE, (1.0, self.kinds, self.level, scuff), relief=ridge)
        self.assertTrue((worn[:14, 15:17] > plain[:14, 15:17] + 15).all())  # the top of the ridge, where it is scuffed
        self.assertTrue(np.array_equal(worn[18:, 15:17], plain[18:, 15:17]) and np.array_equal(worn[:, :5], plain[:, :5]))  # not off the scuff, nor without a ridge
        cloth = self.tinted(FABRIC, (1.0, self.kinds, self.level, scuff), relief=ridge) - self.tinted(FABRIC, None, relief=ridge)
        self.assertTrue((cloth[:14, 15:17] < (worn - plain)[:14, 15:17]).all())  # a plate is rubbed paler than cloth
        crease = ReliefShadeTests.fold(False)
        plain, worn = self.tinted(FABRIC, None, relief=crease), self.tinted(FABRIC, (1.0, self.kinds, self.level, self.none), relief=crease)
        self.assertTrue((worn[:, 15:17] < plain[:, 15:17] - 5).all())
        self.assertTrue(np.array_equal(worn[:, :5], plain[:, :5]))
        self.assertTrue(worn.min() >= texture.SHADES[0] and worn.max() <= texture.SHADES[1])
        # a fine surface that only tilts away is darker by its slope, and is no crease: it holds no grime
        tilt = np.radians(40)
        tilted = np.empty((32, 32, 3)); tilted[:] = (np.array([np.sin(tilt), 0.0, np.cos(tilt)]) + 1) / 2
        plain, worn = self.tinted(FABRIC, None, relief=tilted), self.tinted(FABRIC, (1.0, self.kinds, self.level, self.none), relief=tilted)
        self.assertTrue((plain < self.tinted(FABRIC, None)).all() and np.array_equal(worn, plain))

    def test_closings_and_caps_are_left_even(self):
        mottle = np.random.default_rng(2).uniform(0, 1, (32, 32))
        closing, cap = np.zeros((32, 32), bool), np.zeros((32, 32), bool)
        closing[4:10, 4:10], cap[20:26, 20:26] = True, True
        worn = self.tinted(FABRIC, (1.0, self.kinds, mottle, self.none), closing=closing, cap=cap, lit=(170, 150, 140))
        self.assertEqual((len(set(worn[closing].tolist())), len(set(worn[cap].tolist()))), (1, 1))
        self.assertGreater(len(set(worn[~closing & ~cap].tolist())), 10)

    def test_wear_names_a_kind_per_material_and_its_fields_per_texel(self):
        for wrong in ((1.0, self.kinds[:2], self.level, self.none), (1.0, ['cloth', 'silk', 'metal'], self.level, self.none),
                      (1.0, self.kinds, self.level[:4], self.none)):
            with self.assertRaises(ValueError):
                self.tinted(FABRIC, wrong)


if __name__ == '__main__':
    unittest.main()
