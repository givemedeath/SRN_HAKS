import unittest

import numpy as np

from tools.armorkit import lanyard, logo, measure, poses


def box(low, high):
    """A closed box, wound to face out."""
    (x0, y0, z0), (x1, y1, z1) = low, high
    v = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    f = np.array([tri for a, b, c, d in quads for tri in ((a, b, c), (a, c, d))])
    middle = v.mean(axis=0)
    normal = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    flip = (normal * (v[f].mean(axis=1) - middle)).sum(axis=1) < 0
    f[flip] = f[flip][:, [0, 2, 1]]
    return v, f


def cylinder(centre, radius, low, high, around=24):
    """A closed upright cylinder, wound to face out."""
    angle = np.arange(around) * 2 * np.pi / around
    ring = np.stack([centre[0] + radius * np.cos(angle), centre[1] + radius * np.sin(angle)], axis=1)
    v = np.concatenate([np.c_[ring, np.full(around, low)], np.c_[ring, np.full(around, high)], [[centre[0], centre[1], low], [centre[0], centre[1], high]]])
    f = []
    for k in range(around):
        n = (k + 1) % around
        f += [(k, n, around + n), (k, around + n, around + k), (2 * around, n, k), (2 * around + 1, around + k, around + n)]
    f = np.array(f)
    middle = np.array([centre[0], centre[1], (low + high) / 2])
    normal = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    flip = (normal * (v[f].mean(axis=1) - middle)).sum(axis=1) < 0
    f[flip] = f[flip][:, [0, 2, 1]]
    return v, f


def rig(neck, torso):
    bones = {}
    for name, at in (('neck_g', neck), ('torso_g', torso)):
        matrix = np.eye(4)
        matrix[:3, 3] = at
        bones[name] = matrix
    return bones


CHEST = box((-0.18, -0.11, 1.15), (0.18, 0.12, 1.6))
NECK = cylinder((0.0, -0.01), 0.06, 1.52, 1.8)
BONES = rig((0.0, -0.01, 1.6), (0.0, 0.0, 1.2))


class LanyardTests(unittest.TestCase):
    def test_a_ray_meets_the_first_surface_with_the_normal_against_it(self):
        v, f = box((-1, -1, -1), (1, 1, 1))
        distance, normal = lanyard.hits([[0.0, 5.0, 0.0], [5.0, 5.0, 0.0]], [[0.0, -1.0, 0.0], [0.0, -1.0, 0.0]], v, f)
        self.assertAlmostEqual(distance[0], 4.0)
        np.testing.assert_allclose(normal[0], [0.0, 1.0, 0.0], atol=1e-9)
        self.assertTrue(np.isnan(distance[1]))

    def test_a_card_rests_on_the_chests_most_forward_point_at_its_lean(self):
        corner, right, up, out, standoff = lanyard.card_place(*CHEST, 0.0, 1.45)
        np.testing.assert_allclose(out, [0.0, 1.0, 0.0], atol=1e-9)
        np.testing.assert_allclose(up, [0.0, 0.0, 1.0], atol=1e-9)
        self.assertLess(right[0], 0)  # the viewer's right, seen from the front, is -x
        self.assertAlmostEqual(corner[1], 0.12 + lanyard.REST)
        self.assertAlmostEqual(standoff, lanyard.REST)
        # on a chest leaning back as it rises, the card leans with it, its top back (a sign once turned it the other way)
        v = CHEST[0].copy()
        v[:, 1] = np.where(v[:, 1] > 0, 0.12 - 0.3 * (v[:, 2] - 1.6), v[:, 1])
        _, _, up, out, standoff = lanyard.card_place(v, CHEST[1], 0.0, 1.45)
        self.assertLess(up[1], -0.2)
        self.assertGreater(out[2], 0.2)
        self.assertLess(standoff, 0.005)

    def test_a_card_over_nothing_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'over nothing'):
            lanyard.card_place(*CHEST, 1.0, 1.45)

    def test_a_box_keeps_sharp_edges_and_faces_out(self):
        v, f, uv, n = lanyard.box((0, 0, 1), (-1, 0, 0), (0, 0, 1), (0, 1, 0), (0.05, 0.08, 0.004), (0.5, 0.5, 1, 1), (0, 0, 0.1, 0.1))
        middle = v.mean(axis=0)
        normal = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        self.assertTrue(((normal * (v[f].mean(axis=1) - middle)).sum(axis=1) > 0).all())
        self.assertEqual(len({tuple(np.round(row, 6)) for row in n}), 6)  # one normal per side

    def test_the_lanyard_lies_on_what_is_worn_and_its_badge_reads_right(self):
        made, (out, up), measures = lanyard.build(BONES, CHEST, NECK)
        self.assertEqual(logo.reads_right(*made['badge'][:3], out, up), [])
        self.assertEqual(measures['strapThrough'], 0.0)
        strap = made['strap'][0]
        top = strap[:len(strap) // 4]  # the band's top face is its first (`band`): what shows of the strap is outside
        for v, f in (CHEST, NECK):
            self.assertTrue((measure.winding(top, v, f) < 0.5).all())
        # round the back of the neck, on its root, not riding up it nor out on the shoulders
        behind = strap[strap[:, 1] < -0.05]
        self.assertTrue(len(behind))
        self.assertLess(np.hypot(behind[:, 0], behind[:, 1] + 0.01).max(), 0.06 + 0.04)
        self.assertLess(behind[:, 2].max(), 1.6 + 0.04)
        # the card hangs on the midline in front of the chest, its top at CARD_TOP of the way down to the waist
        card = made['card'][0]
        self.assertAlmostEqual(card[:, 0].mean(), 0.0, places=6)
        self.assertGreater(card[:, 1].min(), 0.12)
        self.assertAlmostEqual(measures['cardTop'], lanyard.CARD_TOP * (1.6 - 1.2), places=6)
        self.assertLess(sum(len(made[key][1]) for key in made), lanyard.BUDGET)

    def test_the_model_carries_the_neck_and_the_badge_on_the_logo_material(self):
        made, _, _ = lanyard.build(BONES, CHEST, NECK)
        neck = (NECK[0], NECK[1], np.zeros((len(NECK[0]), 2)), np.tile([0, 0, 1.0], (len(NECK[0]), 1)))
        text = lanyard.model_text('pmh0_neck2000', neck, lanyard.joined(made['strap'], made['clip'], made['card']), made['badge'])
        self.assertEqual(logo.node_failures(text, 'pmh0_neck2000b'), [])
        self.assertIn('node trimesh pmh0_neck2000g', text)  # the neck is rigid, as the body's own
        # the lanyard and its badge follow the torso: rigid on the neck part, the card sank into the shirt standing
        for node in ('pmh0_neck2000h', 'pmh0_neck2000b'):
            block = text.split(f'node skin {node}\n')[1].split('endnode')[0]
            self.assertIn(f'    {lanyard.BONE} 1.0000', block)
        self.assertEqual(lanyard.BONE, 'torso_g')

    def test_the_tint_puts_the_strap_on_cloth_the_card_on_leather_and_the_clip_on_metal(self):
        shades, layers = lanyard.tint()
        size = len(layers)
        self.assertEqual(layers[size // 4, size // 4], 4)  # cloth1
        self.assertEqual(layers[3 * size // 4, 3 * size // 4], 6)  # leather1
        self.assertEqual(layers[size // 8, 7 * size // 8], 3)  # metal2
        self.assertTrue(((shades >= 30) & (shades <= 240)).all())

    def test_a_neckwear_part_is_skinned_in_the_client_check(self):
        neck = poses.entries(['neck'], 2000, 1)[0]
        self.assertEqual((neck['neckCategory'], neck['mesh'], neck['coverage']['headgear']), ('neckwear', 'skinned', False))
        self.assertEqual(poses.entries(['neck'], 1000, 1)[0]['neckCategory'], 'headgear')


if __name__ == '__main__':
    unittest.main()
