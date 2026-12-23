"""The frozen seam contract and head envelopes still describe the published bodies, heads and animation."""
import copy
import json
import unittest
from pathlib import Path

import numpy as np

from . import measure, registry, seams

REPO = Path(__file__).resolve().parents[2]
BODY_PACK = REPO / 'srn_body'
HEAD_PACK = REPO / 'srn_head'
ENVELOPES = Path(__file__).with_name('head-envelopes.json')


class BeyondTests(unittest.TestCase):
    def test_a_point_is_read_against_the_last_surface_its_ray_crosses_and_with_facing_the_last_drawn(self):
        # a sleeve 5 cm round along +X with a fold of its cloth turned in 2 cm round, and a point of the arm 4 cm out
        from .test_split import tube
        sleeve, fold = tube((0, 0, 0), (0.3, 0, 0), 0.05, around=32, along=8)[:2], tube((0, 0, 0), (0.3, 0, 0), 0.02, around=32, along=8)[:2]
        v = np.concatenate([sleeve[0], fold[0]])
        f = np.concatenate([sleeve[1], fold[1][:, ::-1] + len(sleeve[0])])  # the fold wound to face in
        point, start, axis = np.array([[0.15, 0.0, 0.04]]), np.zeros(3), np.array([1.0, 0.0, 0.0])
        outside, face = measure.beyond(point, start, axis, v, f)
        self.assertAlmostEqual(float(outside[0]), -0.01, places=3)  # the sleeve, not the fold: read first, a fold pushed a sleeve out 14 cm
        self.assertLess(face[0], len(sleeve[1]))
        self.assertAlmostEqual(float(measure.beyond(point, start, axis, v, f, facing=True)[0][0]), -0.01, places=3)
        turned = np.concatenate([sleeve[1][:, ::-1], fold[1] + len(sleeve[0])])  # the sleeve turned in, the fold out
        self.assertAlmostEqual(float(measure.beyond(point, start, axis, v, turned, facing=True)[0][0]), 0.02, places=3)  # the client draws the fold alone
        self.assertTrue(np.isnan(measure.beyond(point, start, axis, v, turned[:len(sleeve[1])], facing=True)[0][0]))  # nothing drawn over it


class MeasuredBodyTests(unittest.TestCase):
    def test_the_published_bodies_are_the_ones_the_contract_was_measured_on(self):
        contract = seams.load_contract()
        for body in registry.BODIES:
            with self.subTest(body=body):
                measure.require_measured(BODY_PACK, body, contract)

    def test_a_body_changed_since_or_never_measured_is_refused(self):
        contract = copy.deepcopy(seams.load_contract())
        recorded = contract['source']['bodies']
        name = next(key for key in recorded['pmh2'] if 'chest' in key)
        recorded['pmh2'][name] = '0' * 64  # a chest rebuilt after the measurement
        with self.assertRaisesRegex(ValueError, name):
            measure.require_measured(BODY_PACK, 'pmh2', contract)
        missing = recorded['pmo2'].pop(next(key for key in recorded['pmo2'] if 'chest' in key))  # a part it never saw
        self.assertTrue(missing)
        with self.assertRaisesRegex(ValueError, 'pmo2_chest'):
            measure.require_measured(BODY_PACK, 'pmo2', contract)
        del recorded['pfg2']
        with self.assertRaisesRegex(ValueError, 'not measured on pfg2'):
            measure.require_measured(BODY_PACK, 'pfg2', contract)


class SeatTests(unittest.TestCase):
    def test_the_seat_is_how_far_the_pelvis_runs_past_the_hip_plane_per_direction(self):
        # a thigh 8 cm round straight down from the joint, in a pelvis 11 cm round whose lower edge dips 3 cm toward +x
        around, along = 96, 40
        angle = 2 * np.pi * np.arange(around) / around
        pelvis = [(0.11 * np.cos(a), 0.11 * np.sin(a), z) for z in np.linspace(0.3, 0.0, along + 1) for a in angle]
        pelvis = np.array(pelvis)
        pelvis[:, 2] -= (0.07 + 0.03 * np.cos(angle))[np.arange(len(pelvis)) % around] * (pelvis[:, 2] == 0.0)
        faces = [(i * around + k, i * around + (k + 1) % around, (i + 1) * around + k) for i in range(along) for k in range(around)]
        faces += [(i * around + (k + 1) % around, (i + 1) * around + (k + 1) % around, (i + 1) * around + k) for i in range(along) for k in range(around)]
        thigh = np.array([(0.08 * np.cos(a), 0.08 * np.sin(a), z) for z in (0.06, -0.5) for a in angle])
        legs = [(k, (k + 1) % around, around + k) for k in range(around)] + [((k + 1) % around, around + (k + 1) % around, around + k) for k in range(around)]
        parts = {'pelvis': (pelvis, np.array(faces)), 'legl': (thigh, np.array(legs))}
        reach = measure.seat(parts, np.zeros(3), (0, 0, -1.0), 'l')
        a, _ = seams.frame((0, 0, -1.0))  # direction k of the seat at k turns over 64 from the frame's first axis, here +x
        self.assertEqual(len(reach), measure.SEAT_DIRECTIONS)
        expected = 0.07 + 0.03 * np.cos(2 * np.pi * np.arange(64) / 64) * a[0]
        self.assertTrue(np.allclose(reach, expected, atol=0.002), np.round(reach - expected, 4))
        # evened over an odd number of directions round each, gaps read across; never an even number, which has no centre
        line = np.array([0.0, np.nan, 2.0, 3.0, 4.0, np.nan])
        self.assertTrue(np.allclose(measure._evened(line, 1), [0.0, 1.0, 2.0, 3.0, 4.0, 2.0]))
        self.assertTrue(np.allclose(measure._evened(line, 3), [1.0, 1.0, 2.0, 3.0, 3.0, 2.0]))
        with self.assertRaises(ValueError):
            measure._evened(line, 4)


class ArmholeTests(unittest.TestCase):
    def test_the_armhole_is_where_the_arm_comes_out_of_the_chest_per_direction(self):
        # an arm 5 cm round straight down from the joint, up into a chest whose underside rises 2.5 cm toward -x
        around = 64
        angle = 2 * np.pi * np.arange(around) / around
        levels = np.arange(0.08, -0.3001, -0.005)
        arm = np.array([(0.05 * np.cos(a), 0.05 * np.sin(a), z) for z in levels for a in angle] + [(0, 0, levels[0]), (0, 0, levels[-1])])
        rows = len(levels)
        faces = [(i * around + k, (i + 1) * around + k, i * around + (k + 1) % around) for i in range(rows - 1) for k in range(around)]
        faces += [(i * around + (k + 1) % around, (i + 1) * around + k, (i + 1) * around + (k + 1) % around) for i in range(rows - 1) for k in range(around)]
        top, bottom = rows * around, rows * around + 1
        faces += [(top, k, (k + 1) % around) for k in range(around)] + [(bottom, (rows - 1) * around + (k + 1) % around, (rows - 1) * around + k) for k in range(around)]
        corners = [(x, y, 0.4 if high else 0.02 + 0.5 * x) for high in (False, True) for y in (-0.3, 0.3) for x in (-0.3, 0.3)]
        box = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
        parts = {'chest': (np.array(corners, float), np.array(box)), 'bicepl': (arm, np.array(faces))}
        line = measure.armhole(parts, np.zeros(3), (0, 0, -1.0), 'l')
        a, _ = seams.frame((0, 0, -1.0))  # direction k at k turns over 64 from the frame's first axis, here +x
        self.assertEqual(len(line), measure.SEAT_DIRECTIONS)
        # the arm shows below the chest: its highest such point is 2 cm, and 2.5 cm more toward +x, above the plane
        expected = -(0.02 + 0.025 * np.cos(2 * np.pi * np.arange(64) / 64) * a[0])
        self.assertTrue(np.allclose(line, expected, atol=0.006), np.round(line - expected, 4))
        self.assertGreater(np.ptp(line), 0.04)
        with self.assertRaises(ValueError):  # an open chest has no inside to tell the arm out of
            measure.armhole({**parts, 'chest': (np.array(corners, float), np.array(box[:-1]))}, np.zeros(3), (0, 0, -1.0), 'l')

    def test_the_winding_number_tells_inside_from_outside(self):
        corners = np.array([(x, y, z) for z in (0.0, 1.0) for y in (0.0, 1.0) for x in (0.0, 1.0)], float)
        box = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])
        wound = measure.winding(np.array([(0.5, 0.5, 0.5), (0.1, 0.9, 0.2), (1.5, 0.5, 0.5), (0.5, 0.5, -0.01)]), corners, box)
        self.assertTrue(np.allclose(np.abs(wound), (1, 1, 0, 0), atol=1e-9))
        # it means that only of a closed surface, and `armhole` asks for one
        self.assertTrue(measure.closed(corners, box))
        self.assertFalse(measure.closed(corners, box[:-1]))
        self.assertFalse(measure.closed(corners, box[:0]))


class SeenThroughTests(unittest.TestCase):
    def test_a_face_turned_in_with_nothing_behind_it_and_nothing_close_under_it_is_a_hole(self):
        from .test_bake import box, joined
        v, f = box(side=0.1)
        middle = np.zeros(3)
        self.assertFalse(measure.seen_through(v, f, middle).any())  # wound outward: every face is drawn from outside
        turned = f.copy(); turned[3] = turned[3][::-1]
        self.assertEqual(np.flatnonzero(measure.seen_through(v, turned, middle)).tolist(), [3])  # the far wall is all that is behind it
        self.assertEqual(np.flatnonzero(measure.seen_through(v, turned, np.tile(middle, (len(f), 1)))).tolist(), [3])  # a point per face
        # a lining 1 cm inside the cloth, wound to face in: the cloth is behind it, and it is never seen from there
        lining = box(side=0.08)
        both = joined((v, f), (lining[0], lining[1][:, ::-1]))
        self.assertFalse(measure.seen_through(*both, middle).any())
        # the lining come out through the cloth, 5 mm outside it: the cloth under it is what the client shows
        out = joined((v, f), (box(side=0.11)[0], f[:, ::-1]))
        self.assertFalse(measure.seen_through(*out, middle).any())
        far = joined((v, f), (box(side=0.2)[0], f[:, ::-1]))  # 5 cm outside it: a hole, the cloth seen deep in it
        self.assertEqual(np.flatnonzero(measure.seen_through(*far, middle)).tolist(), list(range(len(f), 2 * len(f))))
        self.assertFalse(measure.seen_through(*far, middle, depth=0.06).any())
        flat = np.concatenate([turned, [[0, 1, 1]]])  # a face with no area is never one
        self.assertEqual(np.flatnonzero(measure.seen_through(v, flat, middle)).tolist(), [3])


class MeasuredContractTests(unittest.TestCase):
    def test_contract_planes_and_rings_match_the_bodies_in_the_pack(self):
        contract = seams.load_contract()
        self.assertEqual(set(contract['source']['bodies']), set(registry.BODIES))
        for name in registry.BODIES:
            for filename, digest in contract['source']['bodies'][name].items():
                self.assertEqual(measure.sha(BODY_PACK / filename), digest, filename + ' changed since the contract was frozen')
            bones, parts = measure.body(BODY_PACK, name)
            for joint, rows in measure.joints(bones, parts).items():
                frozen = contract['joints'][joint]['bodies'][name]['sides']
                self.assertEqual(set(rows), set(frozen), f'{name} {joint}')
                for side, row in rows.items():
                    self.assertEqual(set(row), set(frozen[side]), f'{name} {joint} {side}')
                    for key, value in row.items():
                        self.assertTrue(np.allclose(value, frozen[side][key], atol=1e-4), f'{name} {joint} {side} {key}')

    def test_animation_models_in_the_pack_are_the_ones_the_bends_were_sampled_from(self):
        contract = seams.load_contract()
        for name in registry.BODIES:
            recorded = contract['source']['animation'][name]['models']
            carried = {model: BODY_PACK / (model + '.mdl') for model in recorded if (BODY_PACK / (model + '.mdl')).is_file()}
            self.assertTrue(carried, name + ': no inherited animation model is carried by the body pack')
            for model, path in carried.items():
                self.assertEqual(measure.sha(path), recorded[model], f'{model} changed since the bends were sampled: re-measure the seam contract')

    def test_the_male_body_is_centred_and_the_female_is_not(self):
        """Why the right side is recorded: a mirror of the left planes fits one authoring body and not the other."""
        bones, _ = measure.body(BODY_PACK, 'pmh0')
        for joint in ('shoulder', 'elbow', 'wrist', 'hip', 'knee', 'ankle'):
            (lp, ln), (rp, rn) = seams.plane(bones, joint, 'l'), seams.plane(bones, joint, 'r')
            self.assertTrue(np.allclose(lp * (-1, 1, 1), rp, atol=2e-3) and np.allclose(ln * (-1, 1, 1), rn, atol=2e-2), joint)
        bones, _ = measure.body(BODY_PACK, 'pfh0')
        left, right = seams.plane(bones, 'shoulder', 'l')[0], seams.plane(bones, 'shoulder', 'r')[0]
        self.assertGreater(abs(left[0] + right[0]), 0.005)

    def test_recorded_head_envelopes_reproduce_from_the_published_heads(self):
        frozen = json.loads(ENVELOPES.read_text(encoding='utf-8'))
        self.assertEqual(len(frozen['bodies']), 10)
        made = measure.head_envelopes(HEAD_PACK, BODY_PACK)
        for name, row in frozen['bodies'].items():
            self.assertEqual(made['bodies'][name]['heads'], row['heads'], name + ': published heads changed: re-measure the head envelopes')
            for key in ('min', 'max', 'rings', 'headBone', 'firstSlice'):
                self.assertTrue(np.allclose(made['bodies'][name][key], row[key], atol=1e-4), f'{name} {key}')
            self.assertTrue(all(len(ring) == seams.DIRECTIONS for ring in row['rings']))

    def test_head_rings_cover_surface_between_vertices(self):
        """One big triangle has vertices in three cells only; its surface crosses many more."""
        vertices = np.array([[0.0, 0.0, 0.0], [0.2, 0.0, 0.0], [0.0, 0.2, 0.1]])
        points = measure.surface_points(vertices, np.array([[0, 1, 2]]))
        self.assertGreater(len(points), 1000)
        gaps = np.linalg.norm(points[:, None] - np.array([[0.1, 0.05, 0.025]])[None], axis=2).min()
        self.assertLess(gaps, measure.SURFACE_STEP)
        self.assertEqual(len(measure.surface_points(vertices * 0.001, np.array([[0, 1, 2]]))), 3)

    def test_clearance_of_the_body_over_itself_is_zero(self):
        bones, parts = measure.body(BODY_PACK, 'pfh0')
        for side in ('l', 'r'):
            gap = measure.clearance(parts['fore' + side], 'forearm', bones, parts, 'elbow', side)
            self.assertTrue(np.nanmax(np.abs(gap)) < 0.012, side)

    def test_clearance_refuses_what_a_plane_section_cannot_measure(self):
        bones, parts = measure.body(BODY_PACK, 'pmh0')
        with self.assertRaisesRegex(ValueError, 'cannot be measured at the shoulder'):
            measure.clearance(parts['chest'], 'chest', bones, parts, 'shoulder')
        with self.assertRaisesRegex(ValueError, 'does not end at the knee'):
            measure.clearance(parts['chest'], 'chest', bones, parts, 'knee')
        gap = measure.clearance(parts['bicepl'], 'bicep', bones, parts, 'shoulder')
        self.assertTrue(np.nanmax(np.abs(gap)) < 0.012)


if __name__ == '__main__':
    unittest.main()
