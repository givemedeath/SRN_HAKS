"""The pump guns' clips: the left hand on the fore-end from the shot to the end of the pull, on every body."""
import json
from pathlib import Path
import re
import unittest

import numpy as np

from tools.itemkit import combat_clip_pilot as pilot, procgun, pump_clips as P, traced_pistols as T

BODIES = pilot.REPO / 'srn_body'


def palm(root, clip, time):
    """Where the left palm lies in the weapon's frame."""
    pose = pilot.sample(root['nodes'], pilot.sampled_nodes(clip, {n: r['parent'] for n, r in root['nodes'].items()}), time)
    return (np.linalg.inv(pose['rhand']) @ pose['lhand'])[:3, 3]


class PumpClips(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.new = (BODIES / 'a_ba_custom.mdl').read_bytes().decode('cp1252')      # shipped with these clips since contract 1.12.0-rc.3
        cls.old = re.sub(r'(?ms)^newanim (?:fire|ready)_psg_\S+ a_ba_custom\n.*?^doneanim \S+ a_ba_custom\n', '', cls.new); cls.again, cls.pulls = P.spliced(cls.old, BODIES)
        cls.roots = {slot: pilot.load_model(BODIES / f'{body}.mdl') for slot, body in P.slots()}

    def test_only_the_shotgun_clips_change_and_two_come_new(self):
        found = lambda text: {m[1]: m[0] for m in re.finditer(r'(?ms)^newanim (\S+) a_ba_custom\n.*?^doneanim \S+ a_ba_custom\n', text)}; old, new = found(self.old), found(self.again)
        self.assertEqual({n for n in new if n not in old}, {f'{stem}_psg_{slot}' for stem in ('fire', 'ready') for slot in self.roots}); self.assertLessEqual({n for n in old if old[n] != new.get(n)}, {f'{stem}_sg_{slot}' for stem in ('fire', 'ready') for slot in self.roots})
        kept = re.sub(r'(?ms)^newanim (?:fire|ready)_(?:sg|psg)_\S+ a_ba_custom\n.*?^doneanim \S+ a_ba_custom\n', '', self.again); self.assertEqual(kept, re.sub(r'(?ms)^newanim (?:fire|ready)_sg_\S+ a_ba_custom\n.*?^doneanim \S+ a_ba_custom\n', '', self.old))

    def check(self, stem, hold, level, strokes):
        start, end = (np.array([0., y, z]) for z, y in P.line(hold, level))
        for slot, root in self.roots.items():
            clip = pilot.read_clip(self.new, f'fire_{stem}_{slot}')
            for time in np.linspace(0, 1, 41):
                share = np.interp(time, *zip(*strokes)); gap = np.linalg.norm(palm(root, clip, time) - (start + share * (end - start))); self.assertLess(gap, .012, f'{stem} {slot} at {time:.3f}')
            for time in (0., .5, 1.): self.assertLess(np.linalg.norm(palm(root, pilot.read_clip(self.new, f'ready_{stem}_{slot}'), time) - start), .004, f'ready {slot}')

    def test_the_hand_stays_on_the_long_guns_pump(self): self.check('sg', T.PUMP_HOLD, T.LEVEL, procgun.PUMP)

    def test_the_hand_stays_on_the_roomsweepers_pump(self): self.check('psg', P.ROOMSWEEPER, P.SMALL_LEVEL, procgun.PUMP)

    def test_the_aim_and_the_right_hand_stay_the_clips_own(self):
        for new, old in (('fire_sg', 'fire_sg'), ('fire_psg', 'fire_sg')):
            for slot, root in self.roots.items():
                parents = {n: r['parent'] for n, r in root['nodes'].items()}; a, b = (pilot.sampled_nodes(pilot.read_clip(text, f'{stem}_{slot}'), parents) for text, stem in ((self.new, new), (self.old, old)))
                for time in (0., .3, .5, .62, .9):
                    p, q = pilot.sample(root['nodes'], a, time)['rhand'], pilot.sample(root['nodes'], b, time)['rhand']; bore = lambda level: np.array([0., np.sin(np.radians(level)), -np.cos(np.radians(level))]); self.assertGreater((p[:3, :3] @ bore(P.SMALL_LEVEL if new == 'fire_psg' else T.LEVEL)) @ (q[:3, :3] @ bore(T.LEVEL)), np.cos(np.radians(1.)), f'{new} {slot} at {time}'); self.assertLess(np.linalg.norm(p[:3, 3] - q[:3, 3]), .15, f'{new} {slot}')

    def test_no_elbow_jumps(self):
        for slot, root in self.roots.items():
            parents = {n: r['parent'] for n, r in root['nodes'].items()}
            for stem in ('fire_sg', 'fire_psg'):
                nodes = pilot.sampled_nodes(pilot.read_clip(self.new, f'{stem}_{slot}'), parents); poses = [pilot.sample(root['nodes'], nodes, t) for t in np.linspace(.45, .75, 25)]
                bend = np.array([(np.linalg.inv(p['torso_g']) @ p['lforearm_g'])[:3, 3] for p in poses]); self.assertLess(np.linalg.norm(np.diff(bend, axis=0), axis=1).max(), .045, f'{stem} {slot}')

    def test_a_clip_ends_as_it_begins(self):
        for slot, root in self.roots.items():
            for stem in ('fire_sg', 'fire_psg'): clip = pilot.read_clip(self.new, f'{stem}_{slot}'); self.assertLess(np.linalg.norm(palm(root, clip, 0.) - palm(root, clip, 1.)), .012, f'{stem} {slot}')

    def test_the_roomsweeper_is_where_the_hand_is(self):
        """Its pump's underside, in its own picture's pixels, at the marks the clip was solved on."""
        d = T.PISTOLS['roomsweeper']; points = next(p for key, _, _, p, *_ in d['areas'] if key == 'slide pump'); k = d['length'] / 1900; (z, y), travel = P.ROOMSWEEPER; turn = np.radians(P.SMALL_LEVEL - d.get('pitch', 0))
        ahead, over = -(z - procgun.ORIGIN[2]), y - procgun.ORIGIN[1]; column = d['hand'][0] + (np.cos(turn) * ahead + np.sin(turn) * over) / k; row = d['hand'][1] - (np.cos(turn) * over - np.sin(turn) * ahead) / k
        columns = [x for x, _ in points]; self.assertTrue(min(columns) + 60 < column < max(columns) - 60, column); self.assertLess(abs(row - 378) * k, .004, row); self.assertEqual(travel, d['stroke'])


class CoatOverlays(unittest.TestCase):
    def test_a_long_coat_moves_with_every_firearm_clip(self):
        """The coats' own copies of the clips still held the shotgun as before the pump guns, and had none of the bursts (review, 2026-12-25)."""
        def arms(name):
            """{clip: the left and right upper arm's keys as (time, turn matrix)} of the clips that end in a body's slot."""
            text = (BODIES / name).read_text(encoding='cp1252'); found = {}
            for clip in re.finditer(r'(?ms)^newanim ((?:fire|ready|reload|throw)_\S+) .*?^doneanim', text):
                found[clip[1]] = []
                for arm in sorted(re.findall(r'(?ms)^\s*node \S+ ([lr]bicep_g)\n(.*?)^\s*endnode', clip[0])):
                    block = re.search(r'(?s)orientationkey[^\n]*\n(.*?)endlist', arm[1]); found[clip[1]].append(np.array([line.split() for line in block[1].strip().splitlines()], float))
            return found
        body = arms('a_ba_custom.mdl'); self.assertEqual(len(body), 365)
        for name in ('srn_ba_coat.mdl', 'srn_fa_coat.mdl'):
            coat = arms(name); self.assertEqual(set(body) - set(coat), set(), name)
            for clip, tracks in body.items():
                self.assertEqual([len(t) for t in tracks], [len(t) for t in coat[clip]], f'{name} {clip}')
                for one, two in zip(tracks, coat[clip]):
                    np.testing.assert_allclose(one[:, 0], two[:, 0], atol=1e-4); turn = [np.c_[t[:, 1:4] / np.maximum(np.linalg.norm(t[:, 1:4], axis=1, keepdims=True), 1e-9) * np.sin(t[:, 4:] / 2), np.cos(t[:, 4:] / 2)] for t in (one, two)]
                    self.assertGreater(np.abs((turn[0] * turn[1]).sum(1)).min(), .99999, f'{name} {clip}')


if __name__ == '__main__': unittest.main()
