"""An outfit with its own stance and proportions is carried onto a body's joints and fitted round the body."""
import tempfile
import unittest
from unittest import mock
from pathlib import Path

import numpy as np

from tools.headkit import gltf

from . import repose, seams
from .test_split import join, tube

# A stick body in metres, as the SRN bodies stand: z up, facing +y, left at -x, arms hanging a little away.
JOINTS = {'torso_g': (0, 0, 1.2), 'neck_g': (0, 0, 1.6)}
for letter, x in (('l', -1.0), ('r', 1.0)):
    JOINTS.update({letter + 'thigh_g': (0.11 * x, 0, 1.0), letter + 'shin_g': (0.11 * x, 0, 0.55), letter + 'foot_g': (0.11 * x, 0, 0.12),
                   letter + 'bicep_g': (0.22 * x, 0, 1.52), letter + 'forearm_g': (0.24 * x, 0, 1.25), letter + 'hand_g': (0.26 * x, 0, 0.98)})
CROTCH = 0.94


def body(thigh=0.08):
    """(bones, parts) like `measure.body` gives: a matrix per bone and a tube per skin part."""
    J = {name: np.array(p, float) for name, p in JOINTS.items()}
    bones = {}
    for name, p in J.items():
        bones[name] = np.eye(4); bones[name][:3, 3] = p
    parts = {'chest': tube(J['torso_g'], J['neck_g'], 0.16), 'neck': tube(J['neck_g'], J['neck_g'] + (0, 0, 0.1), 0.05, along=4),
             'pelvis': tube(J['torso_g'], (0, 0, CROTCH), 0.15, along=8)}
    for s in 'lr':
        down = seams.unit(J[s + 'hand_g'] - J[s + 'forearm_g'])
        parts.update({'leg' + s: tube(J[s + 'thigh_g'], J[s + 'shin_g'], thigh), 'shin' + s: tube(J[s + 'shin_g'], J[s + 'foot_g'], 0.06),
                      'foot' + s: tube(J[s + 'foot_g'], J[s + 'foot_g'] + (0, 0.1, -0.12), 0.04, along=4),
                      'bicep' + s: tube(J[s + 'bicep_g'], J[s + 'forearm_g'], 0.05), 'fore' + s: tube(J[s + 'forearm_g'], J[s + 'hand_g'], 0.04),
                      'hand' + s: tube(J[s + 'hand_g'], J[s + 'hand_g'] + 0.18 * down, 0.03, along=4)})
    return bones, {name: part[:2] for name, part in parts.items()}


# The doll below, at the body's size: legs that stand wider apart than the body's, and arms held far out.
LEG = lambda z: 0.11 + 0.08 * (CROTCH - z) / CROTCH
ARM = lambda z: 0.22 + 0.35 * (1.56 - z)
ARMPIT, NECK, TOP, HAND_END = 1.44, 1.60, 1.74, 0.75


def arm_half(z):
    """Half the arm's width at a height: a sleeve, a narrow wrist, a wider palm, then fingers."""
    return 0.05 if z > 0.98 else 0.03 if z > 0.94 else 0.06 if z > 0.80 else 0.04


def inside(x, z):
    """Whether the doll, arms hanging beside it, takes a point of its front view."""
    x = abs(x)
    if z < CROTCH:
        return abs(x - LEG(z)) < 0.07 or (z >= HAND_END and abs(x - ARM(z)) < arm_half(z))
    if z < ARMPIT:
        return x < 0.17 or abs(x - ARM(z)) < arm_half(z)
    if z < NECK:
        return x < ARM(z) + 0.05
    return x < 0.06


def held_out(x, z):
    """As `inside`, with the arms held out from the body instead: they end above the hips."""
    x = abs(x)
    arm = z >= 1.20 and abs(x - (0.22 + 1.5 * (1.56 - z))) < 0.07
    if z < CROTCH:
        return abs(x - LEG(z)) < 0.07
    if z < ARMPIT:
        return x < 0.17 or arm
    return x < 0.29 if z < NECK else x < 0.06


HEM = 1.30  # where a short sleeve ends: three quarters of the way from the shoulder to the elbow


def bare(x, z):
    """As `inside`, with nothing of the arms between a short sleeve's hem and a glove: the forearms there are the body's."""
    return inside(x, z) and not (1.0 <= z < HEM and abs(x) > 0.19)


def sleeves_only(x, z):
    """As `bare`, without the gloves: nothing of the arms below the sleeves' hems."""
    return bare(x, z) and not (z < 1.0 and abs(abs(x) - ARM(z)) < 0.07 and abs(abs(x) - LEG(z)) >= 0.07)


def guarded(x, z):
    """As `inside`, with a guard standing off each shoulder, above the armpit: beside the torso and no sleeve."""
    return inside(x, z) or (1.50 <= z < 1.58 and 0.09 < abs(x) - ARM(z) < 0.13)


def parted(x, z):
    """As `inside`, with each arm parted by a thin stretch of nothing: a strap's width, and no bare forearm."""
    return inside(x, z) and not (1.20 <= z < 1.24 and abs(x) > 0.19)


def cuffed(x, z):
    """As `inside`, with each sleeve's cuff stopping just short of the glove, above the wrist: a whole arm."""
    return inside(x, z) and not (0.98 <= z < 1.00 and abs(x) > 0.19)


def notched(x, z):
    """As `bare`, with a notch cut into each shoulder just above the armpit: the top of a loose short sleeve stands
    apart from the torso there for a section, a sliver above where the sleeve joins it."""
    return bare(x, z) and not (ARMPIT + 0.02 <= z < ARMPIT + 0.04 and 0.17 <= abs(x) < 0.19)


def thumbed(x, z):
    """As `inside`, with a thumb standing out from the outer side of each palm: drawn flat, palm to the front."""
    return inside(x, z) or (0.86 <= z < 0.92 and 0.06 <= abs(x) - ARM(z) < 0.15)


def holstered(x, z):
    """As `inside`, with a holster on each thigh below the hand and farther out than the fingers: no glove."""
    return inside(x, z) or (0.55 <= z < 0.62 and 0.52 < abs(x) < 0.60)


def packed(x, z):
    """As `inside`, with a large pack strapped to the right thigh alone: many vertices off to one side, the torso
    as it was."""
    return inside(x, z) or (0.30 <= z < 0.80 and 0.15 < x < 0.40)


def doll(cell=0.02, depth=0.08, inside=inside):
    """A flat figure with shared vertices and no open edge: every cell of a grid that `inside` takes, extruded front
    to back, with a wall wherever a taken cell borders a free one. It is one surface from the feet to the collar,
    as a generated outfit is, and its sections are closed curves."""
    xs = np.arange(-0.72, 0.72 + 1e-9, cell); zs = np.arange(0.0, TOP + 1e-9, cell)
    taken = np.array([[inside((xs[i] + xs[i + 1]) / 2, (zs[k] + zs[k + 1]) / 2) for k in range(len(zs) - 1)] for i in range(len(xs) - 1)])
    index, points, faces = {}, [], []

    def vertex(x, y, z):
        key = (round(x, 6), round(y, 6), round(z, 6))
        if key not in index:
            index[key] = len(points); points.append(key)
        return index[key]

    def quad(a, b, c, d):
        corners = [vertex(*p) for p in (a, b, c, d)]
        faces.extend([(corners[0], corners[1], corners[2]), (corners[0], corners[2], corners[3])])

    free = lambda i, k: not (0 <= i < taken.shape[0] and 0 <= k < taken.shape[1] and taken[i, k])
    for i, k in zip(*np.nonzero(taken)):
        x0, x1, z0, z1 = xs[i], xs[i + 1], zs[k], zs[k + 1]
        quad((x0, depth, z0), (x1, depth, z0), (x1, depth, z1), (x0, depth, z1))
        quad((x0, -depth, z0), (x0, -depth, z1), (x1, -depth, z1), (x1, -depth, z0))
        for x, beside in ((x0, i - 1), (x1, i + 1)):
            if free(beside, k):
                quad((x, depth, z0), (x, -depth, z0), (x, -depth, z1), (x, depth, z1))
        for z, beside in ((z0, k - 1), (z1, k + 1)):
            if free(i, beside):
                quad((x0, depth, z), (x1, depth, z), (x1, -depth, z), (x0, -depth, z))
    return np.array(points), np.array(faces)


SCALE, SHIFT = 0.5, np.array([0.1, -0.2, -0.3])  # the doll comes in its own units and place, as a generated mesh does


class JointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bones, cls.parts = body()
        cls.there = repose.body_joints(cls.bones, cls.parts)
        v, cls.faces = doll()
        cls.vertices = v * SCALE + SHIFT
        cls.here, cls.marks = repose.outfit_joints(cls.vertices, cls.faces, cls.there)

    def own(self, point):
        """A point of the scaled, shifted doll in the doll's own metres."""
        return (np.asarray(point, float) - SHIFT) / SCALE

    def test_the_bodys_joints_and_measures_are_read_from_its_bones_and_parts(self):
        self.assertAlmostEqual(self.there['crotch'], CROTCH, places=6)
        self.assertTrue(np.allclose(self.there['kneel'], (-0.11, 0, 0.55)))
        self.assertTrue(np.allclose(self.there['hips'], (0, 0, 1.0)))
        self.assertAlmostEqual(self.there['upper'], np.hypot(0.02, 0.27), places=6)
        self.assertAlmostEqual(self.there['hand'], 0.18, places=2)
        self.assertEqual(self.there['toel'][2], 0.0)

    def test_the_landmarks_are_found_whatever_the_outfits_units_and_place(self):
        for name, height in (('floor', 0.0), ('crotch', CROTCH), ('armpit', ARMPIT), ('neck', NECK), ('top', TOP)):
            self.assertAlmostEqual((self.marks[name] - SHIFT[2]) / SCALE, height, delta=0.03, msg=name)
        self.assertAlmostEqual(self.marks['middle'], SHIFT[0], delta=0.01)

    def test_the_torsos_joints_lie_on_its_own_mirror_axis_whatever_hangs_to_one_side(self):
        v, faces = doll(inside=packed)
        vertices = v * SCALE + SHIFT
        here, marks = repose.outfit_joints(vertices, faces, self.there)
        self.assertGreater(marks['middle'] - self.marks['middle'], 0.01)  # the pack pulls the median of every vertex aside
        self.assertAlmostEqual(marks['axis'], self.marks['axis'], delta=0.002)  # and not the torso's own middle
        for joint in ('waist', 'neck', 'top'):
            self.assertAlmostEqual(here[joint][0], self.here[joint][0], delta=0.002, msg=joint)
        # the grid's cells put the doll's torso half a cell to its left (-0.01), and its own middle there
        self.assertAlmostEqual(self.own([self.marks['axis'], 0, 0])[0], -0.01, delta=0.002)

    def test_leg_joints_lie_on_the_outfits_own_legs(self):
        for sign, side in ((-1, 'l'), (1, 'r')):
            for joint, height in (('knee', 0.55), ('ankle', 0.12)):
                x, _, z = self.own(self.here[joint + side])
                self.assertAlmostEqual(z, height, delta=0.03, msg=joint)
                self.assertAlmostEqual(x, sign * LEG(height), delta=0.02, msg=joint)  # wider apart than the body's 0.11
            self.assertAlmostEqual(self.own(self.here['hip' + side])[2], 1.0, delta=0.03)

    def test_arm_joints_follow_the_arm_and_the_wrist_is_found_above_the_palm(self):
        for sign, side in ((-1, 'l'), (1, 'r')):
            shoulder, elbow, wrist, tip = (self.own(self.here[joint + side]) for joint in ('shoulder', 'elbow', 'wrist', 'tip'))
            self.assertAlmostEqual(shoulder[2], 1.52, delta=0.03)
            self.assertAlmostEqual(shoulder[0], sign * ARM(1.52), delta=0.03)
            self.assertTrue(0.93 < wrist[2] < 0.99, wrist)  # the narrow sections, not the fingers below the palm
            self.assertAlmostEqual(wrist[0], sign * ARM(wrist[2]), delta=0.03)
            self.assertAlmostEqual(elbow[2], (shoulder[2] + wrist[2]) / 2, delta=0.03)  # the body's upper and fore arm are equal
            self.assertAlmostEqual(elbow[0], sign * ARM(elbow[2]), delta=0.03)
            self.assertLess(tip[2], 0.8)  # the arm is followed to the fingers, and not on into the leg beside them
            self.assertGreater(abs(tip[0]), 0.4)

    def test_the_armpit_of_arms_held_out_is_above_the_hands_and_not_at_the_bare_waist(self):
        vertices, faces = doll(inside=held_out)
        marks = repose.landmarks(vertices, faces)
        self.assertAlmostEqual(marks['armpit'], ARMPIT, delta=0.03)  # nothing is beside the torso from 0.9 to 1.2 either
        self.assertAlmostEqual(marks['crotch'], CROTCH, delta=0.03)

    def test_an_arm_bare_between_a_short_sleeve_and_a_glove_has_its_joints_where_the_whole_arm_has(self):
        v, faces = doll(inside=bare)
        vertices = v * SCALE + SHIFT
        here, marks = repose.outfit_joints(vertices, faces, self.there)
        self.assertAlmostEqual((marks['armpit'] - SHIFT[2]) / SCALE, ARMPIT, delta=0.03)  # and not just above the gloves
        for side in 'lr':
            for joint, most in (('shoulder', 0.03), ('elbow', 0.04), ('wrist', 0.03), ('tip', 0.01)):
                apart = float(np.linalg.norm(self.own(here[joint + side]) - self.own(self.here[joint + side])))
                self.assertLess(apart, most, (joint, side))
        gloves = repose.past(marks, -1, repose.centreline(marks, -1, marks['armpit'] - 0.005 * marks['height'], 'arm'))
        self.assertGreater(len(gloves), 10)
        self.assertLess((gloves[-1, 0] - SHIFT[2]) / SCALE, 1.02)  # the glove, from its upper end down
        self.assertEqual(len(repose.past(self.marks, -1, repose.centreline(self.marks, -1, self.marks['armpit'] - 0.005 * self.marks['height'], 'arm'))), 0)

    def test_a_sleeve_whose_own_line_is_no_arms_takes_the_bodys_shoulder(self):
        v, faces = doll(inside=bare)
        vertices, real = v * SCALE + SHIFT, repose.through

        def skewed(points, toward, height):  # a short, wide sleeve's rings: their line points down and in toward the torso
            middle, _ = real(points, toward, height)
            line = np.array([-0.45 * np.sign(middle[0] - SHIFT[0]), 0.0, -0.9])
            return middle, line / np.linalg.norm(line)
        with mock.patch.object(repose, 'through', skewed):
            here, _ = repose.outfit_joints(vertices, faces, self.there)
            with mock.patch.object(repose, 'SHOULDER_OFF', 1e9):  # left to that line, the shoulder stands far outside the body's
                lost, _ = repose.outfit_joints(vertices, faces, self.there)
        for side in 'lr':
            self.assertGreater(float(np.linalg.norm(self.own(lost['shoulder' + side]) - self.own(self.here['shoulder' + side]))), 0.08, side)
            for joint, most in (('shoulder', 0.05), ('elbow', 0.06), ('wrist', 0.04), ('tip', 0.01)):
                self.assertLess(float(np.linalg.norm(self.own(here[joint + side]) - self.own(self.here[joint + side]))), most, (joint, side))

    def test_a_loose_sleeves_arm_keeps_the_sleeves_depth_and_a_line_ending_behind_the_shoulder_is_not_taken(self):
        v, faces = doll(inside=bare)
        label = np.arange(len(v))
        for _ in range(len(v)):  # the pieces of the doll: the outfit, and a glove beyond each sleeve
            least = label[faces].min(axis=1)
            before = label.copy()
            np.minimum.at(label, faces.ravel(), np.repeat(least, 3))
            if np.array_equal(before, label):
                break
        outfit = np.bincount(label).argmax()
        v = v + np.where(label != outfit, 0.2, 0.0)[:, None] * [0.0, 1.0, 0.0]  # the gloves hang in front of the sleeves
        vertices, real = v * SCALE + SHIFT, repose.through

        def inward(points, toward, height):  # a short, wide sleeve's rings: their line points down and in toward the torso
            middle, _ = real(points, toward, height)
            line = np.array([-0.45 * np.sign(middle[0] - SHIFT[0]), 0.0, -0.9])
            return middle, line / np.linalg.norm(line)

        def backward(points, toward, height):  # or runs up to the shoulder's height well behind the sleeve
            middle, line = real(points, toward, height)
            line = line + [0.0, 0.6, 0.0]
            return middle, line / np.linalg.norm(line)
        with mock.patch.object(repose, 'through', inward):
            here, _ = repose.outfit_joints(vertices, faces, self.there)
        with mock.patch.object(repose, 'through', backward):
            behind, _ = repose.outfit_joints(vertices, faces, self.there)
            with mock.patch.object(repose, 'SHOULDER_BEHIND', 1e9):
                taken, _ = repose.outfit_joints(vertices, faces, self.there)
        for side in 'lr':
            self.assertGreater(here['wrist' + side][1], here['shoulder' + side][1] + 0.05, side)  # the glove is in front
            self.assertAlmostEqual(here['elbow' + side][1], here['shoulder' + side][1], places=9, msg=side)  # the upper arm is not
            self.assertTrue(np.allclose(behind['shoulder' + side], here['shoulder' + side]), side)  # the body's shoulder, both times
            self.assertGreater(abs(taken['shoulder' + side][1] - here['shoulder' + side][1]), 0.03, side)

    def test_a_sliver_of_sleeve_above_the_armpit_is_passed_over_and_the_arm_found_below_it(self):
        v, faces = doll(inside=notched)  # the walk from the sliver ended after one section, and no arm was found
        here, marks = repose.outfit_joints(v * SCALE + SHIFT, faces, self.there)
        for side in 'lr':  # as the bare arm's, without the notch
            for joint, most in (('shoulder', 0.03), ('elbow', 0.04), ('wrist', 0.03), ('tip', 0.01)):
                self.assertLess(float(np.linalg.norm(self.own(here[joint + side]) - self.own(self.here[joint + side]))), most, (joint, side))

    def test_a_sleeves_line_leaves_out_its_hem_rings_one_at_a_time(self):
        # The ring middles of Facility Security's left sleeve, as shares of its height: two at the hem, cut aslant,
        # then seven along the sleeve up to the armpit. All far rings left out at once kept the second hem ring
        # and laid the sleeve 17 degrees below level.
        rings = np.array([[-0.216, -0.194, 0.842], [-0.206, -0.182, 0.84], [-0.191, -0.164, 0.83], [-0.183, -0.164, 0.836],
                          [-0.175, -0.164, 0.842], [-0.167, -0.164, 0.848], [-0.159, -0.165, 0.855], [-0.151, -0.165, 0.861],
                          [-0.143, -0.165, 0.868]])
        sleeve = seams.unit(np.linalg.svd(rings[2:] - rings[2:].mean(axis=0))[2][0])
        middle, along = repose.through(rings, rings[0] + (0, 0, -0.1), 1.0)
        self.assertGreater(abs(float(along @ sleeve)), 0.999)
        self.assertAlmostEqual(float(np.degrees(np.arcsin(-along[2]))), 38.3, delta=1.0)  # pointing down the arm
        with self.assertRaises(ValueError):
            repose.through(rings[:1], rings[0], 1.0)

    def test_a_guard_standing_off_the_shoulder_does_not_move_the_armpit_above_it(self):
        v, faces = doll(inside=guarded)
        here, marks = repose.outfit_joints(v * SCALE + SHIFT, faces, self.there)
        self.assertAlmostEqual((marks['armpit'] - SHIFT[2]) / SCALE, ARMPIT, delta=0.03)  # the arms joined the torso below the guard
        for side in 'lr':
            for joint in ('shoulder', 'elbow', 'wrist'):
                self.assertLess(float(np.linalg.norm(self.own(here[joint + side]) - self.own(self.here[joint + side]))), 0.01, (joint, side))

    def test_an_arm_parted_by_a_thin_stretch_is_followed_through_it_as_a_whole_arm(self):
        v, faces = doll(inside=parted)
        here, marks = repose.outfit_joints(v * SCALE + SHIFT, faces, self.there)
        self.assertAlmostEqual((marks['armpit'] - SHIFT[2]) / SCALE, ARMPIT, delta=0.03)
        for side in 'lr':  # no glove's joints: the shoulder as the whole arm's, the elbow on the arm and not on a sleeve's line
            for joint, most in (('shoulder', 0.01), ('elbow', 0.03), ('wrist', 0.03), ('tip', 0.01)):
                self.assertLess(float(np.linalg.norm(self.own(here[joint + side]) - self.own(self.here[joint + side]))), most, (joint, side))

    def test_an_arm_whose_cuff_stops_short_of_its_glove_is_followed_on_into_the_hand(self):
        v, faces = doll(inside=cuffed)
        here, marks = repose.outfit_joints(v * SCALE + SHIFT, faces, self.there)
        for side in 'lr':
            for joint, most in (('shoulder', 0.01), ('elbow', 0.02), ('wrist', 0.03), ('tip', 0.01)):
                self.assertLess(float(np.linalg.norm(self.own(here[joint + side]) - self.own(self.here[joint + side]))), most, (joint, side))

    def test_what_hangs_below_a_whole_arms_fingers_is_no_glove(self):
        v, faces = doll(inside=holstered)
        here, marks = repose.outfit_joints(v * SCALE + SHIFT, faces, self.there)
        for side in 'lr':
            for joint in ('shoulder', 'elbow', 'wrist', 'tip'):
                self.assertLess(float(np.linalg.norm(self.own(here[joint + side]) - self.own(self.here[joint + side]))), 0.01, (joint, side))
        self.assertAlmostEqual(marks['scale'], 1 / SCALE, delta=0.02)  # the outfit's scale to the body, kept with its landmarks

    def test_a_short_sleeve_without_a_glove_beyond_it_is_refused(self):
        v, faces = doll(inside=sleeves_only)
        with self.assertRaisesRegex(ValueError, 'needs a glove'):
            repose.outfit_joints(v * SCALE + SHIFT, faces, self.there)

    def test_an_outfit_without_separate_legs_or_arms_is_refused(self):
        block = join(tube((0, 0, 0), (0, 0, 1.7), 0.2))
        with self.assertRaises(ValueError):
            repose.landmarks(block[0], block[1])


class ReposeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bones, cls.parts = body()
        v, cls.faces = doll()
        cls.given = v * SCALE + SHIFT
        cls.result = repose.onto_body(cls.given, cls.faces, cls.bones, cls.parts)
        cls.there = repose.body_joints(cls.bones, cls.parts)

    def test_a_turn_takes_one_direction_to_the_other_and_is_a_rotation(self):
        a, b = seams.unit(np.array([0.3, -0.2, 0.9])), seams.unit(np.array([-0.1, 0.5, -0.4]))
        matrix = repose.turn(a, b)
        self.assertTrue(np.allclose(matrix @ a, b))
        self.assertTrue(np.allclose(matrix @ matrix.T, np.eye(3)))
        self.assertAlmostEqual(np.linalg.det(matrix), 1.0)
        self.assertTrue(np.allclose(repose.turn(a, a), np.eye(3)))
        with self.assertRaises(ValueError):
            repose.turn(a, -a)

    def test_the_outfits_joints_end_up_on_the_bodys(self):
        self.assertAlmostEqual(self.result['scale'], 1 / SCALE, delta=0.05)
        again, marks = repose.outfit_joints(self.result['vertices'], self.result['faces'], self.there)
        self.assertAlmostEqual(marks['floor'], 0.0, delta=0.01)  # the soles are on the ground
        # the doll's flat hand, drawn in to the body's (`gloved`), is no wider than its wrist, which is then told
        # from the outfit as it was carried onto the body
        before = repose.outfit_joints(self.result['posed'], self.result['faces'], self.there)[0]
        for joint in ('knee', 'ankle', 'shoulder', 'elbow', 'wrist'):
            for side in 'lr':
                found = before if joint == 'wrist' else again
                error = np.linalg.norm((found[joint + side] - self.there[joint + side])[[0, 2]])
                self.assertLess(error, 0.05, f'{joint}{side} {found[joint + side]} {self.there[joint + side]}')
        # the arms hang beside the body now, and the legs stand under the hips
        self.assertLess(np.abs(self.result['vertices'][:, 0]).max(), 0.45)

    def test_a_flat_glove_drawn_palm_forward_is_turned_till_its_thumb_lies_forward(self):
        v, faces = doll(depth=0.03, inside=thumbed)  # a flat hand, its thumb out to the side
        thumb = (v[:, 2] > 0.865) & (v[:, 2] < 0.915) & (np.abs(v[:, 0]) - ARM(v[:, 2]) > 0.075)
        posed = repose.onto_body(v * SCALE + SHIFT, faces, self.bones, self.parts)['posed']
        for sign, side in ((-1, 'l'), (1, 'r')):
            wrist, tip = self.there['wrist' + side], self.there['tip' + side]
            axis = seams.unit(tip - wrist)
            mine = posed[:len(v)][thumb & (np.sign(v[:, 0]) == sign)] - wrist
            out = seams.unit((mine - (mine @ axis)[:, None] * axis).mean(axis=0))
            self.assertGreater(out[1], 0.9, side)  # forward, as the body's thumb is, and not out to the side

    def test_a_hand_is_turned_only_where_a_thumb_stands_out(self):
        wrist, tip = np.zeros(3), np.array([0.0, 0.0, -0.18])
        palm = np.array([(x, y, z) for x in np.linspace(-0.045, 0.045, 10) for y in (-0.01, 0.01) for z in np.linspace(-0.02, -0.18, 17)])
        self.assertEqual(repose.thumb_turn(palm, wrist, tip), 0.0)  # a mitten: no thumb tells which way it faces
        thumb = np.array([(x, y, z) for x in np.linspace(0.05, 0.10, 6) for y in (-0.01, 0.01) for z in (-0.06, -0.08)])
        gloved = np.concatenate([palm, thumb])
        angle = repose.thumb_turn(gloved, wrist, tip)
        self.assertAlmostEqual(abs(angle), np.pi / 2, delta=0.1)
        turned = repose.turned(thumb, wrist, seams.unit(tip - wrist), angle)
        self.assertGreater(turned[:, 1].mean(), 0.06)  # the thumb, out along +x, now forward
        np.testing.assert_allclose(np.linalg.norm(turned[:, :2], axis=1), np.linalg.norm(thumb[:, :2], axis=1))
        mirrored = gloved * (-1, 1, 1)  # the other hand
        self.assertAlmostEqual(repose.thumb_turn(mirrored, wrist, tip), -angle, delta=1e-6)

    def test_a_leg_pressed_past_the_middle_comes_back_to_its_own_side(self):
        there = {'hipl': np.array([-0.1, 0.0, 1.0]), 'hipr': np.array([0.1, 0.0, 1.0]), 'hips': np.array([0.0, 0.0, 1.0])}
        # a left thigh past the middle, one clear of it, a right thigh past it that half follows the pelvis, and
        # the left of a waistband, which follows the legs by a quarter, and of a chest, which does not
        points = np.array([[0.006, 0.01, 0.7], [-0.05, 0.0, 0.7], [-0.004, 0.0, 0.7], [0.01, 0.0, 1.05], [0.01, 0.0, 1.4]])
        result = repose.apart(points, np.array([-1.0, -1.0, 1.0, -1.0, -1.0]), np.array([1.0, 1.0, 0.5, 0.25, 0.0]), there)
        np.testing.assert_allclose(result[:, 0], [-repose.LEGS_APART, -0.05, repose.LEGS_APART, 0.01 - 0.5 * (0.01 + repose.LEGS_APART), 0.01])
        np.testing.assert_allclose(result[:, 1:], points[:, 1:])
        fitted, weights = self.result['vertices'], self.result['weights']
        legs = weights[[index for index, bone in enumerate(repose.BONES) if repose.kind(bone[0]) in ('thigh', 'shin', 'foot')]].sum(axis=0)
        left = (legs > 0.999) & (self.result['posed'][:, 0] < -0.02)
        self.assertTrue(left.any() and (fitted[left, 0] <= -repose.LEGS_APART + 1e-9).all())

    def test_the_ground_is_set_by_the_feet_and_not_by_a_hem_that_hangs_lower(self):
        # a sole, an ankle that half follows the foot, a shin that barely does, and a hem below them all
        points = np.array([[0, 0, 0.04], [0, 0, 0.12], [0, 0, 0.30], [0, 0, -0.05]], float)
        result = repose.grounded(points, np.array([1.0, 0.5, 0.02, 0.0]))
        np.testing.assert_allclose(result[:, 2], [0.0, 0.10, 0.2992, -0.05])
        np.testing.assert_allclose(repose.grounded(points, np.zeros(4)), points)  # no feet: nothing to set down

    def test_the_sleeves_are_cut_as_the_outfit_came_and_the_other_faces_are_kept(self):
        faces, origin, sleeves = self.result['faces'], self.result['origin'], self.result['sleeves']
        self.assertEqual(set(sleeves), {'l', 'r'})  # the doll's arms are one surface with its torso down to the armpit
        given = len(self.given)
        source = self.result['source']
        self.assertTrue(np.array_equal(source[:given], self.given))  # its own vertices, then those on the cuts
        self.assertEqual(len(source), len(self.result['vertices']))
        whole = np.bincount(origin, minlength=len(self.faces))[origin] == 1
        self.assertTrue(whole.any() and not whole.all())
        self.assertTrue(np.array_equal(faces[whole], self.faces[origin[whole]]))
        self.assertTrue(np.array_equal(np.unique(origin), np.arange(len(self.faces))))
        for side, found in sleeves.items():
            self.assertEqual(found['on'].shape, (4, len(source)))
            self.assertEqual(found['inside'].shape, (len(faces),))
            points = source[found['on'][0]]  # the seam is flat in the pose the outfit came in, wherever the bend took it
            self.assertGreater(len(points), 3)
            self.assertLess(np.linalg.svd(points - points.mean(axis=0), compute_uv=False)[-1], 1e-6)
            self.assertGreater(np.linalg.svd(self.result['vertices'][found['on'][0]] - self.result['vertices'][found['on'][0]].mean(axis=0), compute_uv=False)[-1], 1e-4)
            self.assertFalse(found['on'][1:3].any())  # the doll is flat: the walls in front of it and behind it meet nothing
            self.assertFalse(found['on'][3].any() or found['pad'].any())  # no materials were given: no pad is looked for
            # the torso's own vertices on the cuts follow no bone of that arm; the sleeve's, at the same places, do
            arm = [index for index, bone in enumerate(repose.BONES) if bone[0] in ('upper' + side, 'fore' + side, 'hand' + side)]
            weights = self.result['weights'][arm].sum(axis=0)
            self.assertTrue(found['torso'].any())
            self.assertEqual(weights[found['torso']].max(), 0.0)
            self.assertGreater(weights[found['on'].any(axis=0) & ~found['torso']].max(), 0.02)  # a little, this near the shoulder
            self.assertFalse(found['on'][:, :given].any())  # only vertices the cuts made lie on them
            inside = source[faces[found['inside']]].mean(axis=1)[:, 0] - SHIFT[0]
            self.assertTrue(np.all(inside < 0) if side == 'l' else np.all(inside > 0))

    def test_every_vertex_follows_bones_that_add_up_to_one(self):
        self.assertEqual(self.result['weights'].shape, (len(repose.BONES), len(self.result['vertices'])))
        self.assertTrue(np.allclose(self.result['weights'].sum(axis=0), 1.0))
        self.assertTrue(np.isfinite(self.result['vertices']).all())

    def test_a_shoulder_pad_told_by_its_material_is_parted_along_its_outline(self):
        # a patch of another material round each shoulder joint
        centre = self.given[self.faces].mean(axis=1)
        materials = np.zeros(len(self.faces), int)
        for side in 'lr':
            materials[np.linalg.norm(centre - self.result['joints']['shoulder' + side], axis=1) < 0.07 * SCALE] = 1
        result = repose.onto_body(self.given, self.faces, self.bones, self.parts, materials=materials, padded='lr')
        self.assertTrue(np.array_equal(np.any([found['pad'] for found in result['sleeves'].values()], axis=0), (materials == 1)[result['origin']]))
        for side, found in result['sleeves'].items():
            self.assertTrue(found['pad'].any() and found['on'][3].any())
            # the outline is one edge of the torso and the pad through the bend: no vertex of the torso's own lies on it alone
            self.assertFalse((found['torso'] & ~found['on'][:3].any(axis=0)).any())
        self.assertTrue(np.array_equal(result['source'][:len(self.given)], self.given))
        with self.assertRaises(ValueError):
            repose.onto_body(self.given, self.faces, self.bones, self.parts, materials=materials[:-1])
        with self.assertRaises(ValueError):  # designed with pads, and shows none
            repose.onto_body(self.given, self.faces, self.bones, self.parts, materials=np.zeros(len(self.faces), int), padded='lr')

    def test_a_vertex_follows_only_the_bones_it_is_free_to(self):
        names = [bone[0] for bone in repose.BONES]
        there = self.there  # a trouser leg on the body's own left leg, bent nowhere
        v, f = tube(there['hipl'], there['anklel'], 0.05, around=8, along=20)[:2]
        knee = np.abs(v[:, 2] - there['kneel'][2]) < 0.03
        self.assertTrue(knee.any())
        free = np.ones((len(repose.BONES), len(v)), bool)
        free[names.index('shinl'), knee] = False
        _, plain = repose.repose(v, f, there, there, 1.0, 1.8)
        _, held = repose.repose(v, f, there, there, 1.0, 1.8, free)
        self.assertGreater(plain[names.index('shinl'), knee].min(), 0.3)  # at the knee a vertex follows both bones
        self.assertEqual(held[names.index('shinl'), knee].max(), 0.0)
        self.assertTrue(np.allclose(held.sum(axis=0), 1.0))
        low = v[:, 2] < there['anklel'][2] + 0.1
        self.assertGreater(held[names.index('shinl'), low].min(), 0.5)  # farther down the shin it still does
        with self.assertRaises(ValueError):
            repose.repose(v, f, there, there, 1.0, 1.8, np.zeros_like(free))

    def test_a_vertex_in_the_middle_of_a_bone_follows_that_bone(self):
        names = [bone[0] for bone in repose.BONES]
        posed = self.result['posed']
        for name, point in (('shinl', (-0.11, 0.0, 0.33)), ('forer', (0.25, 0.0, 1.1)), ('torso', (0.0, 0.0, 1.4))):
            near = np.argmin(np.linalg.norm(posed - np.array(point), axis=1))
            self.assertEqual(names[int(np.argmax(self.result['weights'][:, near]))], name)


class FitTests(unittest.TestCase):
    def setUp(self):
        self.bones, self.parts = body(thigh=0.08)
        self.there = repose.body_joints(self.bones, self.parts)
        self.names = [bone[0] for bone in repose.BONES]

    def follow(self, count, name):
        weight = np.zeros((len(repose.BONES), count)); weight[self.names.index(name)] = 1.0
        return weight

    def radius(self, points, side='l'):
        a, b = self.there['hip' + side], self.there['knee' + side]
        axis = seams.unit(b - a); relative = points - a
        return np.linalg.norm(relative - (relative @ axis)[:, None] * axis, axis=1)

    def test_an_outfit_thinner_than_the_body_is_widened_to_stand_outside_it(self):
        sleeve = tube(self.there['hipl'] + (0, 0, -0.05), self.there['kneel'] + (0, 0, 0.05), 0.05, around=24)[0]
        fitted, report = repose.fit(sleeve, self.follow(len(sleeve), 'thighl'), self.there, self.parts)
        # the body's tube is a 12-sided prism: its flats lie 0.0773 m from the bone
        self.assertGreater(self.radius(fitted).min(), 0.0773 + repose.CLEARANCE / 2)
        self.assertLess(self.radius(fitted).max(), 0.08 + 3 * repose.CLEARANCE)
        self.assertTrue(np.allclose(fitted[:, 2], sleeve[:, 2], atol=1e-6))  # widened across the bone only
        self.assertGreater(report['thighl'][0], 1.5)

    def test_an_outfit_already_outside_the_body_is_left_alone(self):
        sleeve = tube(self.there['hipl'] + (0, 0, -0.05), self.there['kneel'] + (0, 0, 0.05), 0.12, around=24)[0]
        fitted, report = repose.fit(sleeve, self.follow(len(sleeve), 'thighl'), self.there, self.parts)
        self.assertTrue(np.allclose(fitted, sleeve))
        self.assertEqual(report['thighl'], (1.0, 0))

    def test_a_vertex_beside_a_shelf_of_the_body_is_not_set_out_as_far_as_the_shelf(self):
        # a thigh twice as wide above a shelf across the bone as below it, like a chest at the top of its shoulder
        hip, knee = self.there['hipl'], self.there['kneel']
        shelf = hip + (0, 0, -0.23)
        parts = dict(self.parts, legl=join(tube(hip, shelf, 0.12), tube(shelf, knee, 0.06))[:2])
        sleeve = tube(hip + (0, 0, -0.02), knee + (0, 0, 0.02), 0.2, around=48, along=40)[0]
        low = np.array([hip + (0.08, 0, -0.235), hip + (0.08, 0, -0.10)])  # just under the shelf, and well up in the wide half
        posed = np.concatenate([sleeve, low])
        fitted, report = repose.fit(posed, self.follow(len(posed), 'thighl'), self.there, parts)
        self.assertTrue(np.allclose(fitted[:len(sleeve)], sleeve))
        self.assertTrue(np.allclose(fitted[-2], low[0]))  # outside the body where it stands: the shelf a ring up has no say
        self.assertGreater(self.radius(fitted[-1:])[0], 0.1159 + repose.CLEARANCE / 2 - 1e-9)  # inside it: set outside
        self.assertTrue(np.allclose(fitted[-1, 2], low[1, 2]))
        self.assertEqual(report['thighl'], (1.0, 1))

    def test_the_widening_keeps_the_outfits_relief(self):
        sleeve = tube(self.there['hipl'] + (0, 0, -0.05), self.there['kneel'] + (0, 0, 0.05), 0.05, around=96)[0]
        ridge = np.arange(len(sleeve)) % 96 == 0  # a seam down one side, raised 1 cm
        outward = sleeve[ridge, :2] - self.there['hipl'][:2]
        sleeve[ridge, :2] += 0.01 * outward / np.linalg.norm(outward, axis=1, keepdims=True)
        fitted, _ = repose.fit(sleeve, self.follow(len(sleeve), 'thighl'), self.there, self.parts)
        self.assertGreater(self.radius(fitted[ridge]).mean() - self.radius(fitted[~ridge]).mean(), 0.004)

    def test_hands_and_feet_are_not_fitted(self):
        for name, start, end in (('handl', 'wristl', 'tipl'), ('footl', 'anklel', 'toel')):
            glove = tube(self.there[start], self.there[end], 0.01)[0]  # far inside the body's hand or foot
            fitted, report = repose.fit(glove, self.follow(len(glove), name), self.there, self.parts)
            self.assertTrue(np.allclose(fitted, glove), name)
            self.assertNotIn(name, report)

    def open_hand(self, side='l', thumb=0.012):
        """An open glove on a hand bone, as the generator draws one: a palm 10 cm across, four fingers fanned out to
        16 cm across their tips, and a thumb out forward lying `thumb` toward the body (the palm's side) from the
        middle: (points, palm axis toward the body, forward axis, hand axis), in body space."""
        wrist, tip = self.there['wrist' + side], self.there['tip' + side]
        axis = seams.unit(tip - wrist)
        forward = seams.unit(np.array([0.0, 1.0, 0.0]) - axis[1] * axis)
        across = np.cross(axis, forward)
        inward = across if (self.there['hips'] - wrist) @ across > 0 else -across
        rows = [(h, w, q) for h in np.linspace(0.0, 0.095, 20) for w in np.linspace(-0.05, 0.05, 11) for q in (-0.012, 0.012)]
        for finger in range(4):
            spread = -0.06 + 0.04 * finger
            rows += [(h, spread * (h - 0.06) / 0.11, q) for h in np.linspace(0.1, 0.17, 15) for q in (-0.008, 0.008)]
        rows += [(h, 0.05 + 0.8 * (h - 0.02), thumb + q) for h in np.linspace(0.02, 0.08, 10) for q in (-0.008, 0.008)]
        local = np.array(rows)
        return wrist + local[:, :1] * axis + local[:, 1:2] * forward + local[:, 2:] * inward, inward, forward, axis

    def test_a_gloves_fingers_curl_toward_its_palm_and_it_is_drawn_in_to_the_hand(self):
        glove, inward, forward, axis = self.open_hand()
        wrist = self.there['wristl']
        weight = self.follow(len(glove), 'handl')
        fitted, report = repose.gloved(glove, weight, self.there, self.parts)
        tips = (glove - wrist) @ axis > 0.165
        self.assertGreater(float(((fitted[tips] - glove[tips]) @ inward).min()), 0.03)  # toward the palm
        self.assertLess(float(((fitted[tips] - wrist) @ axis).max()), 0.165)  # and up toward the knuckles
        # each ring of it drawn in across the thumb toward the hand's 6 cm tube and a glove's skin a side, evened
        # with the rings beside it, and never to less than half of what it was
        h, before, after = (glove - wrist) @ axis, (glove - wrist) @ forward, (fitted - wrist) @ forward
        bent = (fitted - wrist) @ axis
        for low in np.arange(0.01, 0.08, 0.01):  # the palm and thumb, which the curl leaves where they were along the bone
            ring = (h >= low) & (h < low + 0.01) & (bent < 0.09)
            wide, now = float(np.ptp(before[ring])), float(np.ptp(after[ring]))
            self.assertLess(now, wide - 0.02, low)
            self.assertLessEqual(now, max(0.06 + 2 * repose.GLOVE_SKIN, repose.NARROWEST * wide) + 0.015, low)
            self.assertGreaterEqual(now, repose.NARROWEST * wide - 1e-9, low)
        self.assertLess(abs(float(after[h < 0.09].mean())), 0.01)  # its middle drawn onto the hand's
        self.assertLess(report['handl'][0], 0.8)
        self.assertAlmostEqual(report['handl'][1], repose.KNUCKLES * 0.17, delta=0.005)
        self.assertIsNone(report['handr'])  # nothing follows the right hand

    def test_a_glove_moves_by_its_share_of_the_hand_and_one_with_no_thumb_aside_is_not_curled(self):
        glove, inward, forward, axis = self.open_hand()
        wrist = self.there['wristl']
        weight = self.follow(len(glove), 'handl')
        weight[:, :10] = 0.0
        weight[self.names.index('forel'), :10] = 1.0  # a cuff's edge that follows the forearm
        fitted, _ = repose.gloved(glove, weight, self.there, self.parts)
        self.assertTrue(np.allclose(fitted[:10], glove[:10]))
        flat, _, _, _ = self.open_hand(thumb=0.0)  # a mitten-like glove: its thumb tells no palm
        fitted, report = repose.gloved(flat, self.follow(len(flat), 'handl'), self.there, self.parts)
        tips = (flat - wrist) @ axis > 0.165
        self.assertTrue(np.allclose((fitted[tips] - wrist) @ axis, (flat[tips] - wrist) @ axis))  # not bent along the bone
        few = self.open_hand()[0][:repose.GLOVE - 1]
        self.assertTrue(np.allclose(repose.gloved(few, self.follow(len(few), 'handl'), self.there, self.parts)[0], few))
        # given the outfit's faces, a glove is what holds `GLOVE` faces, as `repose` counts the gloves it turns
        scrap = np.array([(0, 1, 2)] * (repose.GLOVE - 1))
        self.assertTrue(np.allclose(repose.gloved(glove, weight, self.there, self.parts, scrap)[0], glove))

    def test_a_glove_stands_outside_the_forearm_where_the_forearm_runs_on_past_the_wrist(self):
        wrist, elbow = self.there['wristl'], self.there['elbowl']
        axis = seams.unit(wrist - elbow)
        fore = tube(elbow, wrist + 0.03 * axis, 0.04, around=24)[:2]  # a forearm whose skin runs 3 cm into the hand
        cuff = tube(wrist - 0.01 * axis, wrist + 0.06 * axis, 0.03, around=24, along=14)[0]  # a glove's cuff drawn in inside it
        moved = repose.outside_forearm(cuff, wrist, axis, fore, np.random.default_rng(0))
        relative = moved - wrist
        h = relative @ axis
        r = np.linalg.norm(relative - h[:, None] * axis, axis=1)
        over = (h > 0.001) & (h < 0.029)
        self.assertGreater(r[over].min(), 0.04 * np.cos(np.pi / 24) + repose.GLOVE_SKIN - 1e-3)  # outside the skin's flats and a glove's skin
        self.assertLess(r[over].max(), 0.04 + repose.GLOVE_SKIN + 1e-3)
        stays = (h < -1e-6) | (h > 0.03 + repose.HAND_RING / 2 + 1e-6)  # above the wrist, and a ring past the skin's end
        self.assertTrue(np.allclose(moved[stays], cuff[stays]))
        self.assertTrue(np.allclose((moved - cuff) @ axis, 0.0))  # out from the axis only


class LoadTests(unittest.TestCase):
    def test_a_generated_file_is_welded_and_turned_to_the_bodies_axes(self):
        # glTF: +y up, +z toward the viewer; a triangle pair that repeats two vertices
        points = np.array([(1, 2, 3), (4, 5, 6), (7, 8, 10), (4, 5, 6), (7, 8, 10), (0, 1, 0)], np.float32)
        faces = np.array([(0, 1, 2), (3, 5, 4)])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'mesh.glb'
            gltf.write_mesh(path, points, faces)
            vertices, read = repose.load(path)
        self.assertEqual(len(vertices), 4)
        self.assertEqual(len(read), 2)
        self.assertTrue(np.allclose(sorted(vertices.tolist()), sorted([(-1, 3, 2), (-4, 6, 5), (-7, 10, 8), (0, 0, 1)])))
        self.assertTrue(np.allclose(vertices[read[0]], [(-1, 3, 2), (-4, 6, 5), (-7, 10, 8)]))


if __name__ == '__main__':
    unittest.main()
