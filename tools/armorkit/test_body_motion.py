"""What the motion audit of the bare bodies found and had put right (docs/phenomorpher/large-bodies-motion-audit.md)."""
from pathlib import Path
import re
import unittest

import numpy as np

from tools.armorkit import measure
from tools.phenomorpher.phenomorpher.engine import anim_library, native_motion

BODIES = Path(__file__).resolve().parents[2] / 'srn_body'
SEATED = {'h': 'srn_fa_h0', 'd': 'srn_an_df', 'e': 'srn_an_ef', 'o': 'srn_an_of', 'g': 'srn_an_gf'}  # the model each race's women take `sit` from
DEEPEST = 0.03  # metres a hand may lie in the thigh it rests on: 42 to 147 mm on the Large before


def to_surface(point, corners):
    """The distance from a point to the nearest of these triangles."""
    a, b, c = corners[:, 0], corners[:, 1], corners[:, 2]
    normal = np.cross(b - a, c - a)
    normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-12)[:, None]
    height = np.einsum('fi,fi->f', point - a, normal)
    foot = point - height[:, None] * normal
    over = np.all([np.einsum('fi,fi->f', np.cross(q - p, foot - p), normal) >= 0 for p, q in ((a, b), (b, c), (c, a))], axis=0)
    best = np.abs(height[over]).min(initial=np.inf)
    for p, q in ((a, b), (b, c), (c, a)):
        share = np.clip(np.einsum('fi,fi->f', point - p, q - p) / np.maximum(np.einsum('fi,fi->f', q - p, q - p), 1e-12), 0, 1)
        best = min(best, np.linalg.norm(p + share[:, None] * (q - p) - point, axis=1).min())
    return best


class LargeBodyEnds(unittest.TestCase):
    def test_the_womens_hip_piece_has_no_open_edge(self):
        for race in SEATED:
            name = f'pf{race}2'
            self.assertTrue(measure.closed(*measure.body(BODIES, name)[1]['pelvis']), name)


class SeatedHands(unittest.TestCase):
    def test_the_hands_rest_on_the_thighs(self):
        self.deepest = {}
        for race, owner in SEATED.items():
            clip = anim_library.load_model(BODIES / f'{owner}.mdl')['clips']['sit']
            for build in '02':
                name = f'pf{race}{build}'
                rest, parts = measure.body(BODIES, name)
                nodes = anim_library.load_model(BODIES / f'{name}.mdl')['nodes']
                keys = {(name if node == owner else node): row for node, row in clip['nodes'].items()}
                for time in (0.0, clip['length'] / 2):
                    pose = native_motion.sample(nodes, keys, time)
                    for side in 'lr':
                        hand, thigh = ((parts[key][0], pose[bone] @ np.linalg.inv(rest[bone])) for key, bone in
                                       ((f'hand{side}', f'{side}hand_g'), (f'leg{side}', f'{side}thigh_g')))
                        hand, thigh = (points @ turn[:3, :3].T + turn[:3, 3] for points, turn in (hand, thigh))
                        corners = thigh[parts[f'leg{side}'][1]]
                        hand = np.unique(np.round(hand[((hand > thigh.min(0)) & (hand < thigh.max(0))).all(1)], 5), axis=0)
                        inside = hand[measure.winding(hand, thigh, parts[f'leg{side}'][1]) > 0.5]
                        depth = max((to_surface(point, corners) for point in inside), default=0.0)
                        self.deepest[name, side] = max(self.deepest.get((name, side), 0.0), depth)
                        self.assertLess(depth, DEEPEST, f'{name} {side} hand at {time:.1f} s')

    def test_sitting_down_ends_in_the_held_pose(self):
        def arm(clip, bone, time):
            return native_motion.sample({bone: {'parent': None, 'controls': {}}}, {bone: clip['nodes'][bone]}, time)[bone][:3, :3]
        for owner in SEATED.values():  # else the hands jump as `sit` takes over: 15 to 94 mm when `sit` alone had new arms
            clips = anim_library.load_model(BODIES / f'{owner}.mdl')['clips']
            for bone in (f'{side}{part}_g' for side in 'lr' for part in ('bicep', 'forearm', 'hand')):
                np.testing.assert_allclose(arm(clips['sitdown'], bone, clips['sitdown']['length']), arm(clips['sit'], bone, 0.0), atol=2e-3,
                                           err_msg=f'{owner} {bone}')

    def test_a_long_coat_sits_with_the_same_arms(self):
        def arms(path, name):
            clip = re.search(rf'(?ms)^newanim {name} .*?^doneanim', path.read_text(encoding='cp1252'))[0]
            return {bone: np.array([line.split() for line in block.strip().splitlines()], float) for bone, block in
                    re.findall(r'(?s)node \S+ ([lr](?:bicep|forearm|hand)_g)\n(?:(?!endnode).)*?orientationkey[^\n]*\n(.*?)endlist', clip)}
        for owner, name in ((owner, name) for owner in SEATED.values() for name in ('sitdown', 'sit')):
            coat = arms(BODIES / f'{owner}_coat.mdl', name)
            clip = anim_library.load_model(BODIES / f'{owner}.mdl')['clips'][name]
            self.assertEqual(len(coat), 6, owner)
            for bone, keys in coat.items():
                pose = {t: native_motion.sample({bone: {'parent': None, 'controls': {}}}, {bone: clip['nodes'][bone]}, t)[bone][:3, :3] for t in keys[:, 0]}
                for time, *axis, angle in keys:
                    x, y, z = np.array(axis) / max(np.linalg.norm(axis), 1e-9)
                    cross = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
                    turn = np.eye(3) + np.sin(angle) * cross + (1 - np.cos(angle)) * cross @ cross
                    np.testing.assert_allclose(turn, pose[time], atol=2e-3, err_msg=f'{owner} {name} {bone} at {time}')


if __name__ == '__main__':
    unittest.main()
