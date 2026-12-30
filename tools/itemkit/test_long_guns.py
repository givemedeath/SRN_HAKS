"""Rifles and other two-handed guns built in code: their base item, clips, spent case, hold, package and test fixture."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from tools.itemkit import firearm_fx_pilot as fx
from tools.itemkit import moving_gun_fixture as fixture
from tools.itemkit import procgun
from tools.itemkit import traced_pistols as T
from tools.itemkit import test_procgun

REPO = Path(__file__).resolve().parents[2]


class Names(unittest.TestCase):
    def test_a_top_part_is_a_long_guns(self):
        self.assertEqual([procgun.resref(p) for p in (53, 'm_023', 't_017')], ['wbwsl_b_053', 'wbwsl_m_023', 'wbwxh_t_017'])
        self.assertEqual([procgun.base_item(p) for p in (53, 'm_023', 't_017')], [61, 61, 6])

    def test_its_blueprint_is_a_crossbow_with_the_other_two_parts_hidden(self):
        found = fixture.blueprint('one', 't_046'); self.assertEqual([found[k]['value'] for k in ('BaseItem', 'ModelPart1', 'ModelPart2', 'ModelPart3')], [6, 15, 15, 46])
        found = fixture.blueprint('one', 53); self.assertEqual([found[k]['value'] for k in ('BaseItem', 'ModelPart1', 'ModelPart2', 'ModelPart3')], [61, 53, 11, 11])


class Case(unittest.TestCase):
    def test_a_rifle_case_is_a_closed_bottleneck(self):
        radius, length = procgun.SHELLS['rifle']; p, n, u = procgun.case_mesh(radius, length, neck=procgun.NECK); self.assertAlmostEqual(np.ptp(p[..., 2]), length, 6); self.assertAlmostEqual(np.abs(p[..., 0]).max(), radius, 6)
        out = np.linalg.norm(p[..., :2], axis=-1); mouth, wall = out[p[..., 2] > .48 * length].max(), out[np.abs(p[..., 2]) < .2 * length].max(); self.assertTrue(.6 < mouth / wall < .85, (mouth, wall)); self.assertTrue(np.isfinite(n).all() and 0 <= u.min() and u.max() <= 1)
        edges = {}
        for tri in p.round(7).tolist():
            for a, b in zip(tri, tri[1:] + tri[:1]): edges[tuple(a), tuple(b)] = edges.get((tuple(a), tuple(b)), 0) + 1
        self.assertTrue(all(edges.get((b, a)) == count for (a, b), count in edges.items()), 'closed')

    def test_a_straight_case_is_what_it_was(self):
        np.testing.assert_array_equal(procgun.case_mesh(.0062, .029)[0], procgun.case_mesh(.0062, .029, neck=None)[0]); self.assertEqual(procgun.SHELLS['shotgun'], procgun.HULL)

    def test_every_case_has_a_name_and_a_size(self): self.assertEqual({'pistol', *procgun.SHELLS}, {*procgun.CASES}); self.assertTrue(all(len(name) <= 16 for name in procgun.CASES.values()))


class Rifle(unittest.TestCase):
    def setUp(self): test_procgun.Model.setUp(self)

    def rifle(self, **design): return procgun.model(self.root, {**procgun.DESIGN, 'clips': 'fire_rfl', 'case': 'rifle', **design}, 't_017', 'srn_rifle', self.old)

    def test_a_rifle_has_the_rifles_clips_and_case(self):
        text = self.rifle(); self.assertIn('newmodel wbwxh_t_017\n', text); names = set(re.findall(r'(?m)^newanim (\S+?)_[a-z]+ ', text))
        self.assertLessEqual({'fire_rfl', 'fire_rfla', 'fire_rflb', 'fire_rflt', 'ready_rfl'}, names); self.assertNotIn('fire_pst', names)
        self.assertIn(f'chunkName {procgun.CASES["rifle"]}\n', text); self.assertNotIn(procgun.CASE, text)
        clip = re.search(r'(?ms)^newanim fire_rflt_hm .*?^doneanim', text)[0]; self.assertEqual([float(t) for t in re.findall(r'event (\S+) detonate', clip)], list(fx.KICK_TIMES['fire_rflt']))

    def test_every_key_track_of_every_rifle_clip_runs_forward(self):
        for name, clip in re.findall(r'(?ms)^newanim (\S+) (.*?)^doneanim', self.rifle()):
            for count, rows in re.findall(r'(?ms)^\s*(?:position|orientation)key (\d+)\n(.*?)^\s*endlist', clip):
                times = [float(row.split()[0]) for row in rows.splitlines()]; self.assertEqual(len(times), int(count)); self.assertTrue(all(b > a for a, b in zip(times, times[1:])), name)


class RightSide(unittest.TestCase):
    """The case flies to the right, so a bolt opens there alone (user, 2026-12-24)."""
    def setUp(self):
        fakes = {name: mock.MagicMock() for name in ('bpy', 'mathutils', 'procgun_blender')}
        with mock.patch.dict(sys.modules, fakes), mock.patch.object(sys, 'path', [*sys.path]):
            sys.modules.pop('tools.itemkit.procgun_traced', None); from tools.itemkit import procgun_traced; self.sides = procgun_traced.solids; self.core = procgun_traced.core

    def test_the_left_half_of_a_bolt_stands_with_the_frame(self): self.assertEqual(self.sides('slide bolt', 'slide', {}, -.02, .02, False), [(0., .02, 'slide'), (-.02, 0., 'frame')])

    def test_the_core_between_turning_barrels_is_dark_and_sunk(self):
        radius, look = self.core(.03, 6, [3.8]); self.assertEqual(look, 'inside'); self.assertLessEqual(radius, .03 * np.cos(np.pi / 6) + 1e-9); self.assertEqual(self.core(.03, 9, []), (.03, 'steel'))

    def test_a_raised_handle_is_on_the_right_alone(self):
        self.assertEqual(self.sides('slide handle', 'slide', {}, .017, .024, True), [(.017, .024, 'slide')]); self.assertEqual(len(self.sides('lever', 'frame', {}, .017, .024, True)), 2)

    def test_pumps_barrels_and_marked_handles_move_on_both(self):
        for key, one in (('pump', {}), ('slide barrel', {}), ('slide piston', {}), ('slide handle', {'both': True})): self.assertEqual(self.sides(key, 'slide', one, -.02, .02, False), [(-.02, .02, 'slide')], key)


class Pump(unittest.TestCase):
    """A pump gun's fore-end goes with the left hand of the shotgun clip, and the bolt and the spent hull with the fore-end."""
    def setUp(self):
        test_procgun.Model.setUp(self)
        with np.load(self.root / 'parts.npz') as held: data = dict(held)
        data.update({f'pump_{k}': data[f'slide_{k}'] for k in 'pnu'}); np.savez(self.root / 'parts.npz', **data)
        self.text = procgun.model(self.root, {**procgun.DESIGN, 'clips': 'fire_sg', 'case': 'shotgun', 'pumpStroke': .10}, 't_018', 'srn_pump', self.old)

    def clip(self, name): return re.search(rf'(?ms)^newanim {name} .*?^doneanim', self.text)[0]

    def track(self, name, part):
        node = re.search(rf'(?ms)^  node dummy {part}\n.*?^  endnode', self.clip(name))[0]; rows = re.search(r'(?ms)positionkey \d+\n(.*?)endlist', node)[1]
        return np.array([[float(v) for v in row.split()] for row in rows.splitlines() if row.strip()])

    def test_the_pump_goes_with_the_left_hand(self):
        from tools.itemkit import combat_clip_pilot as pilot
        body = (REPO / 'srn_body/a_ba_custom.mdl').read_text(encoding='cp1252')
        for model, slot in (('pmh0', 'hm'), ('pfh0', 'hf')):
            rig = pilot.load_model(REPO / f'srn_body/{model}.mdl'); clip = pilot.read_clip(body, f'fire_sg_{slot}'); nodes = pilot.sampled_nodes(clip, {n: r['parent'] for n, r in rig['nodes'].items()}); hand = []
            for t in np.linspace(0, 1, 41): pose = pilot.sample(rig['nodes'], nodes, t); hand.append((np.linalg.inv(pose['rhand']) @ pose['lhand'])[2, 3])
            hand = np.array(hand); hand = (hand - hand.min()) / np.ptp(hand); times, back = np.array(procgun.PUMP).T; self.assertLess(np.abs(np.interp(np.linspace(0, 1, 41), times, back) - hand).max(), .11, slot)      # the recoil alone moves it by .10, 12 mm

    def test_it_is_forward_at_the_shot_and_back_when_the_hull_flies(self):
        keys = self.track('fire_sg_hm', 'pump'); rest = self.track('ready_sg_hm', 'pump')[0, 1:]; gone = np.linalg.norm(keys[:, 1:] - rest, axis=1); at = lambda t: float(np.interp(t, keys[:, 0], gone))
        self.assertAlmostEqual(gone.max(), .10, 5); self.assertLess(at(.5), 1e-5); self.assertGreater(at(.937), .099); shots = [float(t) for t in re.findall(r'event (\S+) detonate', self.clip('fire_sg_hm'))]
        self.assertEqual(len(shots), 2); self.assertEqual(shots[0], .5); self.assertGreater(at(shots[1]), .05); bolt = self.track('fire_sg_hm', 'slide'); np.testing.assert_allclose(bolt[:, 0], keys[:, 0]); self.assertTrue(np.ptp(self.track('ready_sg_hm', 'pump')[:, 1:], axis=0).max() < 1e-6)

    def test_the_flash_burns_at_the_shot_only_and_the_hull_flies_at_the_rack_only(self):
        clip = self.clip('fire_sg_hm'); shot, rack = (float(t) for t in re.findall(r'event (\S+) detonate', clip)); found = {}
        for name, node in re.findall(r'(?ms)^  node emitter (\S+)\n(.*?)^  endnode', clip):
            rows = re.search(r'(?ms)birthratekey \d+\n(.*?)endlist', node)[1]; t, v = np.array([[float(q) for q in row.split()] for row in rows.splitlines() if row.strip()]).T; found[name] = np.interp(shot, t, v) > 0, np.interp(rack, t, v) > 0
        self.assertEqual(found.pop('srn_casing'), (False, True)); self.assertTrue(found); self.assertEqual({*found.values()}, {(True, False)})


class SmallPump(unittest.TestCase):
    """The Roomsweeper: a pump gun on a pistol part. Its pump goes with the left hand of its own clip, and kicks in the pistol's as before."""
    clip, track = Pump.clip, Pump.track

    def setUp(self):
        test_procgun.Model.setUp(self); d = {**procgun.DESIGN, 'case': 'shotgun'}
        self.text = procgun.model(self.root, {**d, 'pumpClip': 'fire_psg'}, 33, 'srn_small', self.old); self.plain = procgun.model(self.root, d, 33, 'srn_small', self.old)

    def test_the_pump_is_pulled_in_its_own_clip(self):
        from tools.itemkit import pump_clips
        for slot, _ in pump_clips.slots():
            keys = self.track(f'fire_psg_{slot}', 'slide'); gone = np.linalg.norm(keys[:, 1:] - keys[keys[:, 0] == .45][0, 1:], axis=1); times, back = np.array(procgun.PUMP).T
            np.testing.assert_allclose(np.interp(times, keys[:, 0], gone), back * procgun.DESIGN['stroke'], atol=2e-5)
        shots = [float(t) for t in re.findall(r'event (\S+) detonate', self.clip('fire_psg_hm'))]; self.assertEqual(shots, [.5, procgun.RACK])

    def test_the_pistols_clips_stay_as_they_are(self):
        own = lambda text: {m[1]: m[0] for m in re.finditer(r'(?ms)^newanim (\S+) .*?^doneanim', text) if not m[1].startswith('fire_psg')}; self.assertEqual(own(self.text), own(self.plain)); self.assertIn('fire_pst_hm', own(self.text))

    def test_a_gun_without_a_pump_is_what_it_was(self):
        with np.load(self.root / 'parts.npz') as held: data = {k: held[k] for k in held if not k.startswith('pump_')}
        np.savez(self.root / 'parts.npz', **data); text = procgun.model(self.root, {**procgun.DESIGN, 'clips': 'fire_sg', 'case': 'shotgun'}, 't_018', 'srn_pump', self.old); self.assertNotIn('birthratekey', text); self.assertNotIn('dummy pump', text)


class ByHand(unittest.TestCase):
    """A bolt, a lever and barrels that break open are worked after a single shot; a burst leaves no time for it."""
    clip = Pump.clip; MOVES = {'bolt': {'boltTurn': 62.}, 'lever': {'leverDrop': 38.}, 'break': {'barrelDrop': -8., 'barrelBack': -.024, 'barrelPivot': (.1, .08)}}

    def setUp(self):
        test_procgun.Model.setUp(self)
        with np.load(self.root / 'parts.npz') as held: data = dict(held)
        data.update({f'{part}_{k}': data[f'slide_{k}'] for part in ('lever', 'reel') for k in 'pnu'}); np.savez(self.root / 'parts.npz', **data)

    def build(self, **design): self.text = procgun.model(self.root, {**procgun.DESIGN, 'clips': 'fire_rfl', 'case': 'rifle', 'leverPivot': (.05, .07), 'reelPivot': (.1, .06), **design}, 't_017', 'srn_rifle', self.old); return self

    def keys(self, name, part, kind):
        node = re.search(rf'(?ms)^  node dummy {part}\n.*?^  endnode', self.clip(name))[0]; found = re.search(rf'(?ms){kind}key \d+\n(.*?)endlist', node)
        return np.array([[float(v) for v in row.split()] for row in found[1].splitlines() if row.strip()])

    def gone(self, name, part, kind):
        keys = self.keys(name, part, kind); far = np.linalg.norm(keys[:, 1:] - keys[0, 1:], axis=1) if kind == 'position' else np.degrees(keys[:, 4]); return lambda t: float(np.interp(t, keys[:, 0], far))

    def test_the_keys_run_forward_from_shut_to_shut_and_stay_shut_until_after_the_shot(self):
        for how in procgun.BY_HAND:
            opened, up, hammer = procgun.worked(.5, how)
            for keys in (opened, up, hammer): self.assertEqual((keys[0][0], keys[-1][0]), (0., 1.)); self.assertEqual(keys[0][1], keys[-1][1]); self.assertTrue(all(b[0] > a[0] for a, b in zip(keys, keys[1:])), how)
            self.assertGreater(min(t for t, v in opened if v == 1.), .6); self.assertEqual(np.interp(.55, *zip(*opened)), 0.)

    def test_a_bolts_handle_is_up_before_it_opens_and_until_it_is_home(self):
        self.build(worked='bolt', **self.MOVES['bolt']); back, up = self.gone('fire_rfl_hm', 'slide', 'position'), self.gone('fire_rfl_hm', 'slide', 'orientation'); self.assertAlmostEqual(back(.75), procgun.DESIGN['stroke'], 5)
        for t in np.linspace(0, 1, 201):
            if back(t) > 1e-5: self.assertAlmostEqual(up(t), -62., 2)
        self.assertEqual((up(.5), up(1.)), (0., 0.)); axis = self.keys('fire_rfl_hm', 'slide', 'orientation')[2, 1:4]; np.testing.assert_allclose(axis, procgun.direction((0, 1, 0)), atol=1e-5)

    def test_a_lever_swings_while_the_bolt_opens(self):
        self.build(worked='lever', **self.MOVES['lever']); back, drop = self.gone('fire_rfl_hm', 'slide', 'position'), self.gone('fire_rfl_hm', 'lever', 'orientation')
        for t in np.linspace(0, 1, 101): self.assertAlmostEqual(drop(t) / 38., back(t) / procgun.DESIGN['stroke'], 3)

    def test_barrels_slide_forward_and_drop_and_the_burst_leaves_them_shut(self):
        self.build(worked='break', **self.MOVES['break']); at, drop = self.keys('fire_rfl_hm', 'barrel', 'position'), self.gone('fire_rfl_hm', 'barrel', 'orientation'); moved = at[at[:, 0] == .69][0, 1:] - at[0, 1:]
        np.testing.assert_allclose(moved, procgun.direction((0, .024, 0)), atol=2e-6); self.assertAlmostEqual(drop(.75), -8., 2); self.assertAlmostEqual(self.gone('fire_rflb_hm', 'barrel', 'position')(.7), 0.); self.assertAlmostEqual(self.gone('fire_rflb_hm', 'barrel', 'orientation')(.7), 0.)

    def test_the_case_flies_when_the_breech_is_open_and_the_flash_burns_at_the_shot(self):
        for how, more in self.MOVES.items():
            clip = self.build(worked=how, **more).clip('fire_rfl_hm'); shot, out = (float(t) for t in re.findall(r'event (\S+) detonate', clip)); self.assertEqual((shot, out), (.5, procgun.BY_HAND[how][2])); found = {}
            for name, node in re.findall(r'(?ms)^  node emitter (\S+)\n(.*?)^  endnode', clip):
                rows = re.search(r'(?ms)birthratekey \d+\n(.*?)endlist', node)[1]; t, v = np.array([[float(q) for q in row.split()] for row in rows.splitlines() if row.strip()]).T; found[name] = np.interp(shot, t, v) > 0, np.interp(out, t, v) > 0
            self.assertEqual(found.pop('srn_casing'), (False, True), how); self.assertEqual({*found.values()}, {(True, False)}, how); self.assertNotIn('birthratekey', self.clip('fire_rflb_hm'))

    def test_a_drum_turns_on_by_one_shell_a_shot(self):
        self.build(reelTurn=60.)
        for clip in ('fire_rfl', 'fire_rflb', 'fire_rflt', 'fire_rfla'):      # its face looks the same after a sixth of a turn, so it jumps back, as a revolver's cylinder does
            turn = np.degrees(self.keys(f'{clip}_hm', 'reel', 'orientation')[:, 4]); self.assertEqual(np.isclose(turn, -60., atol=.01).sum(), self.clip(f'{clip}_hm').count(' detonate\n'), clip); self.assertEqual((turn[0], turn[-1]), (0., 0.))

    def test_a_drum_about_the_bore_turns_on_by_one_tube_a_shot(self):
        with np.load(self.root / 'parts.npz') as held: data = {k: held[k] for k in held if not k.startswith('hammer_')}      # a drum launcher's hammer does not show
        np.savez(self.root / 'parts.npz', **data, **{f'cylinder_{k}': data[f'slide_{k}'] for k in 'pnu'}); self.build(cylinderPivot=(.1, .04), cylinderTurn=40.)
        for clip in ('fire_rfl', 'fire_rflb', 'fire_rflt', 'fire_rfla'):
            keys = self.keys(f'{clip}_hm', 'cylinder', 'orientation'); turn = np.degrees(keys[:, 4]); self.assertEqual(np.isclose(np.abs(turn), 40., atol=.01).sum(), self.clip(f'{clip}_hm').count(' detonate\n'), clip); self.assertEqual((turn[0], turn[-1]), (0., 0.))

    def test_a_belt_moves_up_by_one_round_a_shot(self):
        with np.load(self.root / 'parts.npz') as held: data = dict(held)
        np.savez(self.root / 'parts.npz', **data, **{f'belt_{k}': data[f'slide_{k}'] for k in 'pnu'}); self.build(beltStep=.012)
        for clip in ('fire_rfl', 'fire_rflb', 'fire_rflt', 'fire_rfla'):      # one round looks like the next, so it jumps back
            at = self.keys(f'{clip}_hm', 'belt', 'position')[:, 1:]; moved = at - at[0]; up = np.isclose(moved, procgun.direction((0, 0, .012)), atol=2e-6).all(1); self.assertEqual(up.sum(), self.clip(f'{clip}_hm').count(' detonate\n'), clip); np.testing.assert_allclose(at[-1], at[0])

    def test_every_belt_hangs_in_a_well_whose_upper_end_is_covered(self):
        """The first round goes up behind a thicker part, and the one that waits under the last has a part in front of it."""
        belts = {gun: d for gun, d in T.SHOULDERED.items() if 'belt' in d}; self.assertEqual(len(belts), 6)
        for gun, d in belts.items():
            belt = d['belt']; first, last, count = belt['rows']; step = (last - first) / (count - 1); r, (x0, x1, top, low, _) = belt['radius'], belt['bed']; k = 1000 * d['length'] / 1900; half = {key: h for key, _, h, *_ in d['areas']}
            self.assertLess(2 * r, 1.45 * step, gun); self.assertLessEqual(x0, belt['x'][0], gun); self.assertGreaterEqual(x1, belt['x'][2], gun); self.assertGreaterEqual(low, last + r, gun); self.assertLess(top, first - .6 * r, gun)
            cover = [(min(y for _, y in points), max(y for _, y in points)) for key, _, h, points, *_ in d['areas'] if not isinstance(h, tuple) and h > max(half[key] for key in belt['in']) and h > belt['out'] + r * k and min(x for x, _ in points) <= belt['x'][0] and max(x for x, _ in points) >= belt['x'][2] - 1]
            for row in (first - step, *([last + step] if belt.get('spare', 1) else [])): self.assertTrue(any(a <= row <= b for a, b in cover), (gun, row, cover))

    def test_keys_that_run_back_or_past_the_clip_are_refused(self):
        """The Auto-Assault 16's drum had keys at 1.15 s and then one at 1 s in full auto, and jerked at the loop's seam."""
        d = {**procgun.DESIGN, 'reelTurn': 60., 'reelPivot': (.1, .06)}; turn = procgun.turns(fx.KICK_TIMES['fire_rfla'])[0]
        self.assertLess(turn[-2][0], 1.); self.assertEqual((turn[-3][1], turn[-1]), (1., (1., 0.))); self.assertIn('orientationkey', procgun.key_nodes(d, fx.KICK_TIMES['fire_rfla'], 'x', ('reel',)))
        for keys in ([(0., 0.), (1.15, 1.), (1., 0.)], [(0., 0.), (1.2, 0.)]):
            with mock.patch.object(procgun, 'turns', return_value=(keys, [])), self.assertRaisesRegex(ValueError, 'run forward'): procgun.key_nodes(d, [.5], 'x', ('reel',))

    def test_every_design_that_is_worked_by_hand_has_what_moves(self):
        worked = {gun: d for gun, d in T.SHOULDERED.items() if 'worked' in d}; self.assertEqual({d['worked'] for d in worked.values()}, {*procgun.BY_HAND})
        for gun, d in worked.items():
            parts = {part for _, part, *_ in d['areas']} | {part for part, *_ in d['tubes']}; self.assertLessEqual({'bolt': {'boltTurn', 'balls'}, 'lever': {'leverDrop', 'lever'}, 'break': {'hinge', 'barrelDrop', 'barrelBack'}}[d['worked']], {*d}, gun)
            self.assertIn({'bolt': 'slide', 'lever': 'lever', 'break': 'barrel'}[d['worked']], parts, gun)
            if d['worked'] == 'break': self.assertLess(d['barrelDrop'], 0, f'{gun}: the muzzle drops'); self.assertLess(d['barrelBack'], 0, f'{gun}: the barrels go forward'); self.assertGreater(d['bore'] + 200, d['hinge'][1]); self.assertGreater(d['hinge'][1], d['bore'], f'{gun}: the hinge is under the bore')


class Loop(unittest.TestCase):
    def test_full_auto_runs_on_over_the_loops_seam(self):
        shots = fx.KICK_TIMES['fire_rfla']; self.assertEqual(shots[0], 0); slide, barrel, hammer, trigger = procgun.strokes(shots)
        for keys in (slide, barrel, hammer, trigger): self.assertEqual((keys[0][0], keys[-1][0]), (0., 1.)); self.assertEqual(keys[0][1], keys[-1][1]); self.assertTrue(all(b[0] > a[0] for a, b in zip(keys, keys[1:])))
        self.assertTrue(0 < slide[0][1] < 1, 'caught on its way back'); times, places = zip(*slide)
        for t in shots: self.assertAlmostEqual(np.interp(t + .018, times, places), 1, msg=f'open just after the shot at {t}'); self.assertAlmostEqual(np.interp(t + .07, times, places), 0, msg=f'closed again after {t}')


class Package(unittest.TestCase):
    def test_the_publisher_reads_a_rifles_package(self):
        from tools.itemkit import publish
        with tempfile.TemporaryDirectory() as folder:
            held, run = Path(folder) / 'r', Path(folder) / 'run'; held.mkdir(); case = procgun.CASES['rifle']
            for name, body in (('wbwxh_t_017.mdl', bytes(4) + b'sr32dc7d7e_017 ' + case.encode()), ('iwbwxh_t_017.tga', b'i'), ('sr32dc7d7e_017.tga', b't'), (f'{case}.mdl', bytes(4)), (f'{case}.tga', b's')): (held / name).write_bytes(body)
            made = procgun.package(held, run, 't_017', 'sr4-ak-97-32dc7d7ec4', 'AK-97'); self.assertEqual((made['baseItem'], made['allocation']['itemClass'], made['allocation']['slot']), (6, 'wbwxh', 't'))
            (run / 'fixture/userdir/modules').mkdir(parents=True); (run / 'fixture/userdir/modules/one.mod').write_bytes(b''); found = publish.survey('sr4-ak-97-32dc7d7ec4', run)
            self.assertEqual((found.blueprint, found.base_item, found.appearance), ('sr32dc7d7e_7', 6, 17)); self.assertTrue(all(name.startswith(('wbwxh_b_', 'wbwxh_m_')) for name in found.shared))

    def test_its_inventory_picture_is_twice_the_size(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as folder:
            Image.new('RGBA', (300, 90), (90, 90, 90, 255)).save(Path(folder) / 'a.png'); self.assertEqual([procgun.icon(Path(folder) / 'a.png', folder, part).size for part in (53, 't_017')], [(32, 64), (64, 128)])


class Published(unittest.TestCase):
    def test_every_long_gun_takes_a_published_ones_place(self):
        items = {i['id']: i for i in json.loads((REPO / 'docs/items/approved-weapons-v1.json').read_text(encoding='utf-8'))['items']}
        for gun, d in T.LONG.items():
            found = procgun.names(d['item'], d['part']); self.assertIn(found['blueprint'], items[d['item']]['blueprints'], gun)
            self.assertIn(found['texture'].encode(), (REPO / f'srn_weapon/{procgun.resref(d["part"])}.mdl').read_bytes().lower(), gun)

    def test_a_catalogue_long_gun_is_published_under_its_part_or_the_part_is_free(self):
        items = {i['id'] for i in json.loads((REPO / 'docs/items/approved-weapons-v1.json').read_text(encoding='utf-8'))['items']}; self.assertTrue(T.CATALOG_LONG); self.assertFalse({*T.CATALOG_LONG} & {*T.LONG, *T.PISTOLS, *T.CATALOG})
        for gun, d in T.CATALOG_LONG.items():
            self.assertEqual(d['item'] in items, (REPO / f'srn_weapon/{procgun.resref(d["part"])}.mdl').is_file(), f'{gun}: its part is not free, or it is published under another')
            if d['case'] == 'pistol' or gun in ('ak97c', 'm24a3'): self.assertLessEqual({'fire_smgs', 'fire_smgb', 'fire_smgt'}, {*fx.EXTRA_CLIPS.get(procgun.resref(d['part']), ())}, f'{gun}: without a flash in the SMG clips')      # machine pistols and carbines; a full rifle fires in the rifle clips only

    def test_a_guns_own_drawing_is_named_before_it_is_traced(self):
        self.assertIn('printed28', T.drawing(T.GUNS['desert']['item'])); self.assertIn('no-own-art', T.drawing(T.GUNS['collapse']['item'])); self.assertIsNone(T.drawing('no such gun'))

    def test_the_picture_is_cut_in_whole_areas(self):
        for gun, d in T.SHOULDERED.items():
            keys = [key for key, *_ in d['areas']]; self.assertEqual(len(keys), len(set(keys)), gun); self.assertLessEqual({*d.get('hollows', {})}, {*keys, 'body'}, gun); self.assertTrue(12 <= d['half'][1] <= 18, gun); k = d['length'] / 1900; travel = (d['barrelBack'] if d.get('worked') == 'break' else d['stroke']) / k      # barrels that break open go forward
            moving = [[x for x, _ in points] for part, points in (*((a[1], a[3]) for a in d['areas']), *((t[0], t[2]) for t in d['tubes'])) if part in ('slide', 'barrel')]; self.assertTrue(moving, gun)
            for (a, b), *_ in d['chrome']: self.assertTrue(any(min(xs) - 5 <= a and b <= max(xs) + 5 and (max(xs) - travel < b if travel > 0 else min(xs) - travel > a) for xs in moving), f'{gun}: the chrome at {a} to {b} shows at rest or never')

    def test_no_hollow_comes_out_of_a_sloped_edge(self):
        """The bolt's channel in the R990 once cut through its receiver's rounded top: a black hole behind the bolt."""
        for gun, d in {**T.SHOULDERED, **{gun: {**d, 'hollows': {key: cuts for key, cuts in d['hollows'].items() if key != 'slide barrel'}} for gun, d in T.CATALOG.items() if 'areas' in d and 'hollows' in d}}.items():
            areas = {key: (half, (more or [{}])[0]) for key, _, half, _, *more in d['areas']}
            for key, cuts in d.get('hollows', {}).items():
                half, more = (d['half'][0], d) if key == 'body' else areas[key]
                for _, rows, hollow, *_ in cuts:
                    for name, row in zip(('slope', 'under'), rows):
                        if name in more: end, full, share = more[name]; wall = half * (share + (1 - share) * float(np.clip((row - end) / (full - end), 0, 1))); self.assertGreater(wall, hollow + .4, f'{gun}: {key} at row {row}')

    def test_a_wooden_stock_and_its_grip_are_one_piece_and_a_handles_slot_is_in_the_part_under_it(self):
        """The grip of the Remington 950 stood as a block of its own under the stock, and a copy of its bolt handle stayed painted on the wood."""
        mask = np.zeros((500, 1900), bool); mask[20:120, 100:1890] = True; mask[100:420, 300:480] = True; mask[100:240, 560:700] = True; mask[140:210, 600:660] = False
        gun = {**next(d for d in T.CATALOG_LONG.values() if 'gripIn' in d), 'tubes': [], 'chrome': [], 'knobs': [], 'areas': [('stock', 'frame', 17.5, [(90, 10), (900, 10), (900, 200), (90, 200)])], 'guard': [(540, 118), (720, 118), (720, 250), (540, 250)], 'trigger': [(620, 118), (640, 118), (640, 180), (620, 180)], 'grip': [(290, 200), (490, 200), (490, 430), (290, 430)]}
        with mock.patch.dict(T.GUNS, {'one': gun}): plates = T.standing('one', mask)[0]['plates']
        self.assertEqual(len(plates['stock']['outer']), 1); self.assertGreater(max(y for _, y in plates['stock']['outer'][0]), 410)
        for gun, d in T.SHOULDERED.items():
            areas = {key: (more or [{}])[0] for key, _, _, _, *more in d['areas']}; self.assertIn(d.get('gripIn', 'body'), {*areas, 'body'}, gun)
            for key, one in areas.items(): self.assertIn(one.get('slot', True), {*areas, True}, f'{gun}: {key}')

    def test_nothing_that_stands_still_fills_the_space_a_drum_turns_in(self):
        mask = np.zeros((500, 1900), bool); mask[20:480, 700:1300] = True; mask[180:260, 100:1890] = True; mask[100:200, 100:700] = True; mask[260:450, 300:480] = True
        gun = {**T.CATALOG_LONG['gl67'], 'tubes': [], 'chrome': [], 'knobs': [], 'areas': [], 'drum': (720, 1280, 250, 230, 12), 'guard': [(480, 250), (640, 250), (640, 400), (480, 400)], 'trigger': [(540, 250), (560, 250), (560, 255), (540, 255)], 'grip': [(290, 250), (490, 250), (490, 460), (290, 460)]}
        mask[250:400, 480:640] = True; mask[262:385, 500:620] = False
        with mock.patch.dict(T.GUNS, {'one': gun}): taken = T.standing('one', mask)[1]
        self.assertFalse(any(area[:, 720:1281].any() for area in taken.values())); self.assertTrue(taken['body'][200, 200:700].all())

    def test_turning_barrels_reach_the_muzzle_and_their_bores_leave_a_wall(self):
        barrels = {gun: d for gun, d in T.CATALOG_LONG.items() if len(d.get('drum', ())) > 5}; self.assertIn('vindicator', barrels)
        for gun, d in barrels.items():
            _, end, row, radius, count, bore = d['drum']; share = np.sin(np.pi / count); size = 1000 * radius * d['length'] / 1900 * share / (1 + share); self.assertEqual((end, row), (d['muzzle'], d['bore']), gun); self.assertGreater(size, bore + 2, gun)
            mask = np.zeros((700, 1900), bool); mask[row - radius:row + radius, d['drum'][0]:end] = True; mask[200:640, 100:900] = True; mask[430:480, 585:620] = False
            with mock.patch.dict(T.GUNS, {'one': {**d, 'areas': [], 'hollows': {}, 'knobs': []}}): self.assertFalse(any(area[row, d['drum'][0]:end].any() for area in T.standing('one', mask)[1].values()), gun)
            self.assertGreater(T.buried({**d, 'hand': (d['hand'][0] + 200, d['hand'][1] - 220)}), .07, 'the palm lies in the turning barrels')

    def test_a_bored_tube_is_open_at_its_end(self):
        for gun, d in T.SHOULDERED.items():
            for _, row, rings, bore, *more in d['tubes']:
                if bore: self.assertLess(more[0] if more else 1700, rings[-1][0] - 20, f'{gun}: the bore at row {row} would begin past the tube'); self.assertLess(bore, 1000 * d['length'] / 1900 * rings[-1][1], gun)


class Hold(unittest.TestCase):
    def test_every_long_gun_is_level_and_lies_in_the_support_hand(self):
        self.assertTrue(T.LONG); self.assertFalse({*T.LONG} & {*T.PISTOLS}); parts = [d['part'] for d in T.SHOULDERED.values()]; self.assertEqual(len(parts), len(set(parts)))
        for gun, d in T.SHOULDERED.items():
            self.assertAlmostEqual(np.degrees(procgun.RAKE) - d['pitch'], T.LEVEL, delta=1., msg=f'{gun}: the clips hold the gun level at this rake'); self.assertTrue(d['part'].startswith('t_'), gun)
            self.assertIn(d['clips'], ('fire_rfl', 'fire_sg', 'fire_smg'), gun); self.assertTrue(.4 < d['length'] < 1.5, gun)

    def test_the_support_palm_is_measured_from_the_pictures_underside(self):
        gun = {'length': .95, 'hand': (500, 400), 'pitch': 3.}; area = np.zeros((700, 1900), bool); column, row = T.palm(gun)      # .5 mm a pixel
        self.assertTrue(850 < column < 1100 and 250 < row < 400, (column, row)); area[100:round(row), :] = True; self.assertAlmostEqual(T.hold(gun, area), 0, delta=.0006)
        area[100:round(row) + 20, :] = True; self.assertAlmostEqual(T.hold(gun, area), .010, delta=.0006, msg='the palm lies in the fore-end')


    def test_no_wide_part_swallows_the_support_hand(self):
        """The Retiarius Large's first film: the left hand was inside the barrel and two fingertips came out of its side."""
        for gun, d in T.CATALOG_LONG.items(): self.assertLessEqual(T.buried(d), T.BURIED, gun)
        self.assertGreater(T.buried({**T.CATALOG_LONG['retlarge'], 'hand': (235, 480)}), T.BURIED)
        gun = T.CATALOG_LONG['gl67']; self.assertGreater(T.buried({**gun, 'hand': (gun['hand'][0] - 200, gun['hand'][1])}), .07, 'the palm lies in the drum')

    def test_a_pumps_fore_end_lies_under_the_palm_and_has_room_behind_it(self):
        pumps = {gun: d for gun, d in T.LONG.items() if 'pumpStroke' in d}; self.assertTrue(pumps); self.assertEqual({d['clips'] for d in pumps.values()}, {'fire_sg'})
        for gun, d in pumps.items():
            k = d['length'] / 1900; self.assertEqual(d['pumpStroke'], T.PUMP_HOLD[1], gun); areas = {key: (part, [x for x, _ in points]) for key, part, _, points, *_ in d['areas']}; self.assertEqual({key for key, (part, _) in areas.items() if part == 'pump'}, {'pump', 'pump bar'}, gun)
            left, right = min(areas['pump'][1]), max(areas['pump'][1]); column, _ = T.palm(d); self.assertTrue(left + .02 / k < column < right - .02 / k, f'{gun}: the palm at column {column:.0f} is not on the fore-end, {left} to {right}')
            receiver = min(x for _, row, rings, *_ in d['tubes'] for x, _ in rings if x > 950) + 6; self.assertGreater(left - d['pumpStroke'] / k, receiver - 6, f'{gun}: the fore-end would go into the receiver'); self.assertLess(min(areas['pump bar'][1]), receiver + 6, f'{gun}: the bar ends in the open')


class Fixture(unittest.TestCase):
    def test_the_shooter_has_bolts_and_plays_the_clip_on_the_crossbows_shot(self):
        self.assertIn('nw_wambo001', fixture.ENTER); self.assertIn('INVENTORY_SLOT_BOLTS', fixture.ENTER); self.assertIn('Map(a,"xbowshot",clip)', fixture.ENTER); self.assertIn('Map(a,"xbowrdy",', fixture.ENTER)


if __name__ == '__main__': unittest.main()
