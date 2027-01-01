import contextlib
import io
import json
import os
from pathlib import Path
import re
import struct
import tempfile
import unittest
from unittest import mock

import numpy as np

from tools.itemkit import firearm_fx_pilot as fx
from tools.itemkit import moving_gun_fixture as fixture
from tools.itemkit import procgun

FIRES = {'fire_pst': (.5,), 'fire_pstb': (.44, .5, .56), 'fire_pstt': tuple(.0625 * i for i in range(1, 11)), 'fire_dpst': (.5,)}
EMITTER = '''node emitter {name}
  parent old
  update Explosion
  position 0 {y} -.2
  orientation 0 0 0 0
  birthrate 1
''' + ''.join(f'  {field} 0\n' for field in dict.fromkeys((*fx.FLASH_FIELDS, 'sizeStart', 'sizeEnd', 'texture', 'fps', 'framestart', 'frameend', 'velocity', 'randvel',
                                                           'spread', 'mass', 'bounce_co', 'particleRot', 'bounce', 'xgrid', 'ygrid'))) + 'endnode\n'


class Motion(unittest.TestCase):
    def test_every_key_track_runs_forward_from_rest_to_rest(self):
        for clip, shots in FIRES.items():
            for name, keys in zip(('slide', 'barrel', 'hammer', 'trigger'), procgun.strokes(shots)):
                times = [t for t, _ in keys]
                self.assertEqual((times[0], times[-1]), (0., 1.), (clip, name))
                self.assertTrue(all(b > a for a, b in zip(times, times[1:])), (clip, name, times))
                self.assertEqual(keys[0][1], keys[-1][1], (clip, name))

    def test_the_slide_opens_and_closes_once_for_every_shot(self):
        for shots in FIRES.values():
            slide = procgun.strokes(shots)[0]
            for t in shots:
                near = [v for at, v in slide if t - .009 <= at <= t + (.191 if len(shots) == 1 else .05)]
                self.assertEqual(near[:4], [0., 1., 1., 0.])
            self.assertEqual(sum(v for _, v in slide), 2 * len(shots))

    WHEEL = {**procgun.DESIGN, 'cylinderPivot': (.05, .10), 'hammerCocked': 0., 'hammerDown': 38.}

    def test_a_cylinder_turns_by_one_chamber_after_every_shot(self):
        for clip, shots in FIRES.items():
            cylinder, hammer = procgun.turns(shots)
            for keys in (cylinder, hammer):
                times = [t for t, _ in keys]; self.assertEqual((times[0], times[-1]), (0., 1.), clip); self.assertTrue(all(b > a for a, b in zip(times, times[1:])), (clip, times)); self.assertEqual(keys[0][1], keys[-1][1], clip)
            self.assertEqual(sum(v for _, v in cylinder), len(shots)); fallen = [t for t, v in hammer if v == 'fallen']
            for t in shots:
                self.assertTrue(any(abs(at - (t - .0065)) < 1e-9 for at in fallen), 'the hammer falls on the shot'); self.assertEqual(np.interp(t, *zip(*cylinder)), 0., 'a chamber stands behind the barrel')
        self.assertGreater(procgun.turns([.5])[0][2][0] - .5, .2, 'slow enough to be seen')

    def test_the_cylinder_turns_about_the_bore_and_looks_the_same_after_it(self):
        nodes = procgun.key_nodes(self.WHEEL, [.5], 'r', ['cylinder']); rows = re.search(r'orientationkey \d+\n((?:      .*\n)+)', nodes)[1]; keys = np.array([[float(v) for v in line.split()] for line in rows.splitlines()])
        np.testing.assert_allclose(keys[:, 1:4], np.tile(procgun.direction((0, 1, 0)), (len(keys), 1)), atol=1e-5); self.assertAlmostEqual(np.abs(keys[:, 4]).max(), np.pi / 3, 5); self.assertEqual(np.abs(keys[-1, 4]), 0)

    def test_a_quiet_clip_holds_every_part_at_rest(self):
        nodes = procgun.key_nodes(procgun.DESIGN, [], 'wbwsl_b_053')
        for part in procgun.MOVING:
            block = re.search(rf'(?ms)^  node dummy {part}\n.*?^  endnode\n', nodes)[0]
            for rows in re.findall(r'key (\d+)\n((?:      .*\n)+)    endlist\n', block):
                values = {line.split(None, 1)[1] for line in rows[1].splitlines()}
                self.assertEqual((int(rows[0]), len(values)), (2, 1), part)

    def test_a_gun_without_moving_parts_gets_no_tracks(self): self.assertEqual(procgun.key_nodes(procgun.DESIGN, [.5], 'r', []), '')

    def test_the_slide_travels_back_along_the_bore(self):
        nodes = procgun.key_nodes(procgun.DESIGN, [.5], 'r'); rows = re.search(r'node dummy slide\n.*\n    positionkey \d+\n((?:      .*\n)+)', nodes)[1]
        at = np.array([[float(v) for v in line.split()[1:]] for line in rows.splitlines()]); step = at[2] - at[0]
        self.assertAlmostEqual(np.linalg.norm(step), procgun.DESIGN['stroke'], 5)
        self.assertGreater(step[2], 0)      # the muzzle looks down -z
        np.testing.assert_allclose(step / np.linalg.norm(step), -procgun.direction((0, 1, 0)), atol=1e-4)


class Shapes(unittest.TestCase):
    def test_the_native_turn_is_a_rotation_that_puts_the_grip_upright(self):
        np.testing.assert_allclose(procgun.TURN @ procgun.TURN.T, np.eye(3), atol=1e-12); self.assertAlmostEqual(np.linalg.det(procgun.TURN), 1)
        leaning = np.array([0, np.sin(procgun.RAKE), np.cos(procgun.RAKE)]); np.testing.assert_allclose(procgun.direction(leaning), (0, 1, 0), atol=1e-12)

    def closed(self, p):
        points, index = np.unique(p.reshape(-1, 3).round(6), axis=0, return_inverse=True); faces = index.reshape(-1, 3)
        edges = [tuple(e) for f in faces for e in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))]
        self.assertEqual(len(edges), len(set(edges))); self.assertEqual(set(edges), {(b, a) for a, b in edges})
        return float((p[:, 0] * np.cross(p[:, 1], p[:, 2])).sum() / 6)

    def test_the_case_is_a_closed_shell_of_its_size(self):
        p, n, u = procgun.case_mesh(.0062, .029); volume = self.closed(p)
        self.assertGreater(volume, 0); self.assertLess(volume, np.pi * .0062 ** 2 * .029)
        np.testing.assert_allclose(np.ptp(p.reshape(-1, 3), axis=0)[2], .029, atol=1e-9); self.assertLess(len(p), 200)
        self.assertTrue((u >= 0).all() and (u <= 1).all()); np.testing.assert_allclose(np.linalg.norm(n, axis=2), 1, atol=1e-6)
        self.assertGreater((procgun.flat(p) * n).sum(2).min(), 0)

    def test_a_level_the_grip_does_not_reach_is_not_measured(self):
        with tempfile.TemporaryDirectory() as folder:
            box = procgun.boxes({'shadow': [[.017, [-.03, .03], [-.012, .012], 0]]}); np.savez(Path(folder) / 'parts.npz', frame_p=box)
            rows = procgun.grip_sections(folder); self.assertEqual([row['depth'] is None for row in rows], [True, False, False, False, True])

    BARS = [[[0., .02], [.08, .1], .01, .002], [[.02, .05], [.08, .09], .01, .001]]

    def test_the_bright_chamber_is_closed_and_has_its_bars_size(self):
        p, n, u = procgun.chrome_mesh(self.BARS); size = sum((y1 - y0) * ((top - low) * 2 * h - c * c) for (y0, y1), (low, top), h, c in self.BARS)
        self.assertAlmostEqual((p[:, 0] * np.cross(p[:, 1], p[:, 2])).sum() / 6, size, 9); self.assertTrue((u >= 0).all() and (u <= 1).all())
        light = np.asarray(procgun.chrome_picture()).mean((1, 2)); self.assertGreater(light.max(), 240); self.assertLess(light.min(), 60)
        self.assertLess((light * (1 + procgun.SHINE) > 235).mean(), .2, 'mostly light: daylight and its own glow turn it white')

    def test_a_bright_rib_lies_beside_the_middle(self):
        p, _, u = procgun.chrome_mesh([[[0., .02], [.1, .1], .003, None, .02], [[0., .02], [.1, .1], .003, None, -.02]]); self.assertGreater(self.closed(p), 0); self.assertEqual(len(p), 72)
        np.testing.assert_allclose([p[..., 0].min(), p[..., 0].max()], (-.023, .023), atol=2e-4); np.testing.assert_allclose([p[..., 2].min(), p[..., 2].max()], (.097, .103), atol=2e-4); self.assertTrue((u >= 0).all() and (u <= 1).all())

    def test_the_shadow_boxes_are_closed(self): self.assertGreater(self.closed(procgun.boxes(procgun.DESIGN)), 0)

    def test_an_emitter_is_aimed_by_its_axis_and_angle(self):
        x, y, z, angle = map(float, procgun.aimed((1, .2, .3)).split()); k = np.array([x, y, z]); v = np.array([0, 0, 1.])
        turned = v * np.cos(angle) + np.cross(k, v) * np.sin(angle) + k * (k @ v) * (1 - np.cos(angle)); wanted = np.array([1, .2, .3])
        np.testing.assert_allclose(turned, wanted / np.linalg.norm(wanted), atol=1e-5)


class Model(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(); self.addCleanup(self.folder.cleanup); root = Path(self.folder.name); rng = np.random.default_rng(1); rows = {}
        for part in ('frame', *procgun.MOVING): rows |= {f'{part}_p': rng.random((4, 3, 3)), f'{part}_n': np.tile((0, 0, 1.), (4, 3, 1)), f'{part}_u': rng.random((4, 3, 2))}
        np.savez(root / 'parts.npz', **rows); old = root / 'old'
        for source, names in ((fx.OLD_FLASH, ('muzzle_flash01', 'muzzle_flash02')), (fx.OLD_CASING, ('Casings',))):
            path = old / source[0]; path.parent.mkdir(parents=True); path.write_text(''.join(EMITTER.format(name=name, y=index) for index, name in enumerate(names)))
        self.root, self.old = root, old; self.text = procgun.model(root, procgun.DESIGN, 53, 'srn_shrike', old)

    def test_one_node_per_moving_part_and_a_key_track_in_every_clip(self):
        geometry, clips = self.text.split('endmodelgeom')[0], re.findall(r'(?ms)^newanim (\S+) .*?^doneanim', self.text)
        for part in ('gun', *procgun.MOVING, 'cast'): self.assertEqual(geometry.count(f'node trimesh {part}\n'), 1)
        wanted = sum(len(slots) for _, _, slots in fx.effect_clips('fire_pst')) + len(fx.quiet_names())
        self.assertEqual(len(clips), wanted)
        for part in procgun.MOVING: self.assertEqual(self.text.count(f'  node dummy {part}\n'), wanted)
        self.assertEqual(self.text.count('donemodel'), 1); self.assertTrue(self.text.isascii())

    def test_the_keys_follow_the_clips_own_shots(self):
        clip = re.search(r'(?ms)^newanim fire_pstb_hm .*?^doneanim', self.text)[0]
        self.assertEqual(re.findall(r'event (\S+) detonate', clip), ['0.44', '0.5', '0.56']); slide = re.search(r'(?ms)node dummy slide.*?positionkey (\d+)', clip)
        self.assertEqual(int(slide[1]), 14)

    def test_the_casing_emitter_throws_the_case_model(self):
        block = re.search(r'(?ms)^node emitter srn_casing\n.*?^endnode\n', self.text)[0]
        self.assertEqual(re.findall(r'(?m)^\s*chunkName (\S+)', block), [procgun.CASE]); self.assertIn('update Explosion', block)
        self.assertIn(f'newmodel {procgun.CASE}\n', procgun.case_model(.0062, .029)); self.assertLessEqual(len(procgun.CASE), 16)

    def test_a_squirt_gun_sprays_droplets_while_it_fires_and_throws_no_case(self):
        text = procgun.model(self.root, {**procgun.DESIGN, 'fires': 'jet'}, 28, 'srn_squirt', self.old); made = dict(re.findall(r'(?ms)^node emitter (\S+)\n(.*?)^endnode\n', text)); self.assertNotIn('srn_casing', made)
        drops = {name for name, block in made.items() if re.search(r'(?mi)^\s*texture fxpa_dot01$', block)}; self.assertEqual(len(drops), 7); self.assertEqual(len(made), 9); tip = np.array(procgun.native((0, procgun.DESIGN['muzzle'], procgun.DESIGN['boreZ'])))
        for name in drops:
            self.assertIn('update Fountain\n', made[name]); self.assertRegex(made[name], r'(?mi)^\s*birthrate 0$'); self.assertLess(np.linalg.norm([float(v) for v in re.search(r'(?m)position (.*)$', made[name])[1].split()] - tip), .001)
        for clip, first, last in (('fire_pst_hm', .5, .5), ('fire_pstb_hm', .44, .56)):
            body = re.search(rf'(?ms)^newanim {clip} .*?^doneanim', text)[0]
            for name in drops:
                rows = re.search(rf'(?ms)^  node emitter {name}\n.*?birthratekey (\d+)\n(.*?)endlist', body); t, v = np.array([[float(q) for q in row.split()] for row in rows[2].splitlines() if row.strip()]).T
                self.assertEqual(len(t), int(rows[1])); self.assertTrue((np.diff(t) > 0).all()); at = lambda x: np.interp(x, t, v); self.assertTrue(at(first) > 0 and at(last) > 0 and at(0) == at(.3) == at(.7) == at(1) == 0, (clip, name))

    def test_a_flamethrower_burns_while_it_is_aimed_and_stops_before_the_kick_lifts_it(self):
        text = procgun.model(self.root, {**procgun.DESIGN, 'fires': 'flame'}, 82, 'srn_torch', self.old); made = dict(re.findall(r'(?ms)^node emitter (\S+)\n(.*?)^endnode\n', text)); self.assertNotIn(procgun.CASE, text)
        fire = {name for name, block in made.items() if 'update Fountain\n' in block}; self.assertEqual(len(fire), len(procgun.FLAME)); self.assertEqual(len(made), 2 + len(fire))
        for clip in ('fire_pst_hm', 'fire_pstb_hm', 'fire_pstt_hm'):
            body = re.search(rf'(?ms)^newanim {clip} .*?^doneanim', text)[0]; shots = [float(s) for s in re.findall(r'event (\S+) detonate', body)]
            for name in fire:
                rows = re.search(rf'(?ms)^  node emitter {name}\n.*?birthratekey (\d+)\n(.*?)endlist', body); t, v = np.array([[float(q) for q in row.split()] for row in rows[2].splitlines() if row.strip()]).T
                self.assertEqual(len(t), int(rows[1])); self.assertTrue((np.diff(t) > 0).all() and t[-1] <= 1, clip); self.assertTrue(all(np.interp(s, t, v) > 0 for s in shots) and np.interp(max(shots[0] - .2, .05), t, v) > 0 and np.interp(shots[-1] + .06, t, v) == 0 and v[0] == v[-1] == 0, clip)

    def test_a_flare_flies_off_along_the_bore_and_leaves_smoke(self):
        text = procgun.model(self.root, {**procgun.DESIGN, 'fires': 'flare'}, 83, 'srn_flare', self.old); made = dict(re.findall(r'(?ms)^node emitter (\S+)\n(.*?)^endnode\n', text)); self.assertNotIn(procgun.CASE, text); value = lambda block, name: re.search(rf'(?mi)^\s*{name} (.*)$', block)[1].strip()
        star = [block for block in made.values() if float(value(block, 'velocity')) == procgun.STAR[0]]; smoke = [block for block in made.values() if value(block, 'texture') == 'fxpa_smoke01']; self.assertEqual((len(star), len(smoke), len(made)), (2, 5, 8)); self.assertEqual(len({value(block, 'orientation') for block in star + smoke}), 1)

    def test_a_reel_turns_while_the_hook_is_out_and_back_to_where_it_was(self):
        with np.load(self.root / 'parts.npz') as z: parts = {**z, **{f'reel_{c}': z[f'slide_{c}'] for c in 'pnu'}}
        folder = self.root / 'grapple'; folder.mkdir(); np.savez(folder / 'parts.npz', **parts); text = procgun.model(folder, {**procgun.DESIGN, 'fires': 'gas', 'reelPivot': (.1, .08)}, 79, 'srn_grapple', self.old); self.assertEqual(text.split('endmodelgeom')[0].count('node trimesh reel\n'), 1)
        clip = re.search(r'(?ms)^newanim fire_pst_hm .*?^doneanim', text)[0]; rows = re.search(r'(?ms)node dummy reel\n.*?orientationkey (\d+)\n(.*?)endlist', clip); turns = np.array([[float(q) for q in row.split()] for row in rows[2].splitlines() if row.strip()]); self.assertEqual(len(turns), int(rows[1]))
        self.assertAlmostEqual(np.degrees(np.abs(turns[:, 4]).max()), procgun.REEL, delta=.5); self.assertAlmostEqual(turns[0, 4], turns[-1, 4], places=4)

    def test_a_launcher_blows_out_of_its_back_too_and_throws_no_case(self):
        design = {**procgun.DESIGN, 'fires': 'rocket', 'breech': procgun.DESIGN['muzzle'] - .9}; text = procgun.model(self.root, design, 't_047', 'srn_rocket', self.old); made = dict(re.findall(r'(?ms)^node emitter (\S+)\n(.*?)^endnode\n', text)); self.assertNotIn(procgun.CASE, text)
        self.assertEqual({name[:-2]: sum(n[:-2] == name[:-2] for n in made) for name in made}, {'srn_flash': 9, 'srn_blast': 9, 'srn_smoke': 5}); tip = np.array(procgun.native((0, design['muzzle'], design['boreZ']))); along = procgun.direction((0, 1., 0))
        far = lambda name: (np.array([float(v) for v in re.search(r'(?m)^\s*position (.*)$', made[name])[1].split()]) - tip) @ along
        self.assertAlmostEqual(far('srn_flash01'), 0, 4); self.assertGreater(far('srn_flash09'), .1); self.assertAlmostEqual(far('srn_blast01'), -.9, 4); self.assertLess(far('srn_smoke05'), far('srn_blast01') - .3)
        for name, block in made.items(): self.assertEqual(re.findall(r'(?mi)^\s*(?:xgrid|ygrid|frameEnd) (\S+)', block), ['15', '4', '4'], f'{name}: both stock sheets are four by four')      # as 8 by 4 the smoke had straight edges (LAW, Vogeljager, Arbelast II, first film)
        clip = re.search(r'(?ms)^newanim fire_pst_hm .*?^doneanim', text)[0]; self.assertTrue(all(f'node emitter {name}\n' in clip for name in made))

    def test_a_white_line_along_the_edge_is_left_out_of_the_texture(self):
        """Seen on the Browning Scout and three more of the catalogue: ten pixels of white round the whole gun."""
        from PIL import Image
        inside = np.zeros((300, 700), bool); inside[50:250, 50:650] = True; picture = np.zeros((300, 700, 3), np.uint8); picture[inside] = 235; picture[60:240, 60:640] = 70; picture[120:140, 200:400] = 240      # a bright part in the middle stays
        Image.fromarray(picture).save(self.root / 'line.png'); Image.fromarray((255 * inside).astype(np.uint8)).save(self.root / 'line-mask.png'); sheet = np.asarray(procgun.skin(self.root / 'line.png', self.root / 'line-mask.png', self.root / 'line')); k = 2048 / 600
        self.assertLess(sheet[2:int(60 * k), 2:].max(), 90); self.assertGreater(sheet[int(80 * k), int(250 * k)].min(), 180)
        picture[inside] = 200; self.assertFalse(procgun.rim(picture, inside).any(), 'a bright gun has no line')

    def test_a_needler_puffs_gas_and_throws_no_case(self):
        text = procgun.model(self.root, {**procgun.DESIGN, 'fires': 'gas'}, 29, 'srn_needler', self.old); puffs = re.findall(r'(?ms)^node emitter (\S+)\n(.*?)^endnode\n', text)
        self.assertEqual([name for name, _ in puffs], [f'srn_flash{i:02}' for i in range(1, 6)]); self.assertNotIn(procgun.CASE, text); self.assertNotIn('srn_casing', text)
        for _, block in puffs: self.assertEqual(re.findall(r'(?mi)^\s*(?:texture|xgrid|ygrid) (\S+)', block), ['fxpa_smoke01', '4', '4'])
        spots = [np.array([float(v) for v in re.search(r'(?m)^\s*position (.*)$', block)[1].split()]) for _, block in puffs]; first = re.search(r'(?ms)^node emitter srn_flash01\n.*?^\s*position ([^\n]*)', self.text)[1]
        np.testing.assert_allclose(spots[0], [float(v) for v in first.split()], atol=5e-4); along = spots[4] - spots[0]      # from the muzzle on, along the bore
        np.testing.assert_allclose(along / np.linalg.norm(along), procgun.direction((0, 1, 0)), atol=1e-3)
        with self.assertRaises(ValueError): procgun.model(self.root, {**procgun.DESIGN, 'fires': 'steam'}, 29, 'srn_needler', self.old)

    def test_a_taser_throws_lightning(self):
        text = procgun.model(self.root, {**procgun.DESIGN, 'fires': 'shock'}, 77, 'srn_taser', self.old); bolts = re.findall(r'(?ms)^node emitter (\S+)\n(.*?)^endnode\n', text)
        self.assertTrue(bolts); self.assertTrue(all(name.startswith('srn_flash') and 'fxpa_elect' in body and 'fxpa_flare' not in body for name, body in bolts)); self.assertNotIn(procgun.CASE, text)

    def test_a_laser_and_a_microwave_pulse_leave_along_the_bore_and_throw_no_case(self):
        tip = np.array(procgun.native((0, procgun.DESIGN['muzzle'], procgun.DESIGN['boreZ']))); value = lambda block, name: re.search(rf'(?mi)^\s*{name} (.*)$', block)[1]
        for fires, texture, count in (('laser', 'fxpa_dot01', procgun.BEAM[0]), ('wave', 'fxpa_ringwave', len(procgun.PULSE))):
            text = procgun.model(self.root, {**procgun.DESIGN, 'fires': fires}, 75, 'srn_beam', self.old); made = dict(re.findall(r'(?ms)^node emitter (\S+)\n(.*?)^endnode\n', text)); self.assertNotIn(procgun.CASE, text); self.assertTrue(all(name.startswith('srn_flash') for name in made))
            light = [block for block in made.values() if value(block, 'texture') == texture]; self.assertEqual(len(light), count, fires); self.assertGreater(len(made), count, 'a glow at the mouth as well'); speeds = [float(value(block, 'velocity')) for block in light]; self.assertEqual(len(set(speeds)), count); self.assertGreater(min(speeds), 0)
            sheet = '2' if fires == 'wave' else '1'; self.assertTrue(all(value(block, 'xgrid') == value(block, 'ygrid') == sheet for block in light), 'one ring of the four on the sheet')
            self.assertTrue(all(float(value(block, 'lifeExp')) <= .15 for block in made.values() if value(block, 'texture') == 'fxpa_flare'), 'the glow is gone before the gun kicks up')
            for block in light: self.assertEqual(value(block, 'orientation'), procgun.aimed(procgun.direction((0, 1., 0)))); np.testing.assert_allclose([float(v) for v in value(block, 'position').split()], tip, atol=1e-3)
            clip = re.search(r'(?ms)^newanim fire_pst_hm .*?^doneanim', text)[0]; self.assertTrue(all(f'node emitter {name}\n' in clip for name in made), fires)

    def test_a_machine_pistol_is_a_middle_part_with_its_own_clips(self):
        text = procgun.model(self.root, {**procgun.DESIGN, 'clips': 'fire_smg'}, 'm_023', 'srn_smg', self.old); self.assertIn('newmodel wbwsl_m_023\n', text); names = set(re.findall(r'(?m)^newanim (\S+?)_[a-z]+ ', text)); self.assertLessEqual({'fire_smg', 'fire_smgs', 'fire_smgb', 'fire_smgt', 'fire_dsmg'}, names); self.assertNotIn('fire_pst', names)
        self.assertEqual(procgun.names('ingram-smartgun-x', 'm_023'), {'blueprint': 'sre9a211be_3', 'texture': 'sre9a211be_023', 'hak': 'sre9a211beh'}); self.assertEqual((procgun.part_name('53'), procgun.part_name('m_038')), (53, 'm_038'))

    def test_a_pitch_turns_the_whole_gun_muzzle_down_about_the_hand(self):
        spot = lambda text, name: np.array(re.search(rf'(?ms)^node \S+ {name}\n.*?^  position (.*?)$', text)[1].split(), float); flat, down = (procgun.model(self.root, {**procgun.DESIGN, 'pitch': angle}, 53, 'srn_gun', self.old) for angle in (0, 9))
        a, b = (spot(text, 'slide') - procgun.ORIGIN for text in (flat, down)); self.assertAlmostEqual(np.linalg.norm(a), np.linalg.norm(b), 4); self.assertAlmostEqual(np.degrees(np.arccos(a @ b / (a @ a))), 9, delta=.1)
        a, b = (spot(text, 'srn_flash01') - procgun.ORIGIN for text in (flat, down)); self.assertGreater(a[1], b[1] + .01, 'the native frame has its height along y'); self.assertAlmostEqual(procgun.RAKE, float(np.arctan2(procgun.TURN[1, 1], procgun.TURN[1, 2])), 9)

    def test_a_shotgun_throws_its_own_red_hull(self):
        text = procgun.model(self.root, {**procgun.DESIGN, 'case': 'shotgun'}, 33, 'srn_shotgun', self.old); self.assertIn('chunkName srn_shell_sg\n', text); self.assertNotIn(procgun.CASE, text)
        self.assertIn('newmodel srn_shell_sg\n', procgun.case_model(*procgun.HULL, 'srn_shell_sg')); wall = np.asarray(procgun.case_picture(hull=True))[20:30].mean((0, 1)); self.assertGreater(wall[0], 2 * wall[1])

    def test_a_revolver_flashes_and_throws_no_case(self):
        rng = np.random.default_rng(2); parts = dict(np.load(self.root / 'parts.npz')); parts = {k: v for k, v in parts.items() if k[:-2] not in ('slide', 'barrel')} | {f'cylinder_{k}': rng.random((4, 3, w)) for k, w in (('p', 3), ('n', 3), ('u', 2))}
        folder = self.root / 'wheel'; folder.mkdir(); np.savez(folder / 'parts.npz', **parts); text = procgun.model(folder, {**Motion.WHEEL, 'fires': 'flash only'}, 21, 'srn_wheel', self.old)
        self.assertEqual(re.findall(r'(?m)^node trimesh (\S+)', text), ['gun', 'hammer', 'trigger', 'cylinder', 'cast']); self.assertNotIn(procgun.CASE, text); self.assertNotIn('srn_casing', text); self.assertIn('node emitter srn_flash01', text)

    def test_the_pilots_muzzle_is_put_back(self): self.assertEqual(fx.muzzle.__name__, 'muzzle')


class Package(unittest.TestCase):
    def test_a_gun_that_is_no_pistol_is_not_called_one(self):
        """Group 4's flamethrowers, grenade launcher and grapple gun were once published as pistols (review of PR 323)."""
        from tools.itemkit import traced_pistols as T
        text = lambda gun, title: procgun.described(T.GUNS[gun]['item'], T.GUNS[gun]['part'], title)
        self.assertEqual([text('blazer', 'Shiawase Blazer'), text('grapple', 'Grapple Gun'), text('scout', 'Cavalier Scout'), text('ak97c', 'AK-97 Carbine')], ['Shiawase Blazer flamethrower.', 'Grapple Gun.', 'Cavalier Scout pistol.', 'AK-97 Carbine.'])
        plain = {**T.GUNS['redline']}; del plain['kind']
        with mock.patch.dict(T.GUNS, redline=plain), self.assertRaises(ValueError): text('redline', 'Ares Redline')      # a laser whose design says no kind
        repo = Path(procgun.__file__).resolve().parents[2]; names = {i['id']: i['name'] for i in json.loads((repo / 'docs/items/approved-weapons-v1.json').read_text(encoding='utf-8'))['items']}; kinds = {}
        def read(x):
            if isinstance(x, dict) and 'entryId' in x and 'catalogSubcategory' in x: kinds.setdefault(str(x['entryId']).lower()[2:], x['catalogSubcategory'])
            for one in x.values() if isinstance(x, dict) else x if isinstance(x, list) else (): read(one)
        read(json.loads((repo / 'docs/items/sr4-catalog/catalog.json').read_text(encoding='utf-8')))
        for gun, d in T.CATALOG.items():
            if gun in ('gyrojet', 'america'): continue      # pistols that the catalogue files elsewhere
            self.assertTrue('kind' in d or any(word in kinds.get(d['item'][-10:], '') for word in ('Pistols', 'Hold-Outs')), f'{gun}: say what kind of weapon it is')
            if 'kind' in d and d['item'] in names: self.assertIn(text(gun, names[d['item']]).encode(), (repo / f"srn_weapon/{procgun.names(d['item'], d['part'])['blueprint']}.uti").read_bytes(), gun)

    ITEM = 'sr4-hammerli-620s-bc108e405c'

    def files(self, folder, texture='srbc108e40_053', head=bytes(4), case=b' srn_shell_pst'):
        folder.mkdir()
        for name, body in (('wbwsl_b_053.mdl', head + texture.encode() + case), ('iwbwsl_b_053.tga', b'i'), ('srbc108e40_053.tga', b't'), ('srn_shell_pst.mdl', head), ('srn_shell_pst.tga', b's')): (folder / name).write_bytes(body)
        return folder

    def test_names_follow_the_catalogue_item(self):
        self.assertEqual(procgun.names(self.ITEM, 53), {'blueprint': 'srbc108e40_3', 'texture': 'srbc108e40_053', 'hak': 'srbc108e40h'})
        with self.assertRaises(ValueError): procgun.names('shrike', 53)

    def test_the_publisher_reads_the_package(self):
        from tools.itemkit import publish
        with tempfile.TemporaryDirectory() as folder:
            run = Path(folder) / 'run'; procgun.package(self.files(Path(folder) / 'r'), run, 53, self.ITEM, 'Hammerli 620S')
            (run / 'fixture/userdir/modules').mkdir(parents=True); (run / 'fixture/userdir/modules/one.mod').write_bytes(b'')
            found = publish.survey(self.ITEM, run)
            self.assertEqual((found.name, found.blueprint, found.appearance, found.firearm), ('Hammerli 620S', 'srbc108e40_3', 53, True))
            self.assertEqual(found.shared, ['wbwsl_m_011', 'wbwsl_t_011'])
            self.assertEqual(sorted(found.files), ['iwbwsl_b_053.tga', 'srbc108e40_053.tga', 'srbc108e40_3.uti', 'srn_shell_pst.mdl', 'srn_shell_pst.tga', 'wbwsl_b_053.mdl'])

    def test_a_machine_pistol_keeps_its_middle_part_and_a_shotgun_its_hull(self):
        from tools.itemkit import publish
        with tempfile.TemporaryDirectory() as folder:
            held, run = Path(folder) / 'r', Path(folder) / 'run'; held.mkdir()
            for name, body in (('wbwsl_m_023.mdl', bytes(4) + b'sre9a211be_023 srn_shell_sg'), ('iwbwsl_m_023.tga', b'i'), ('sre9a211be_023.tga', b't'), ('srn_shell_sg.mdl', bytes(4)), ('srn_shell_sg.tga', b's')): (held / name).write_bytes(body)
            made = procgun.package(held, run, 'm_023', 'ingram-smartgun-x', 'Ingram Smartgun X'); self.assertEqual(made['allocation']['slot'], 'm'); self.assertIn('srn_shell_sg.mdl', made['allocation']['resources'])
            (run / 'fixture/userdir/modules').mkdir(parents=True); (run / 'fixture/userdir/modules/one.mod').write_bytes(b''); found = publish.survey('ingram-smartgun-x', run)
            self.assertEqual((found.blueprint, sorted(found.shared)), ('sre9a211be_3', ['wbwsl_b_013', 'wbwsl_t_013']))

    def test_a_private_texture_an_uncompiled_model_or_a_stray_file_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            stray = self.files(Path(folder) / 'c'); (stray / 'more.tga').write_bytes(b'')
            for bad in (self.files(Path(folder) / 'a', texture='srn_hammerli'), self.files(Path(folder) / 'b', head=b'newm'), stray, self.files(Path(folder) / 'd', case=b'')):      # the last: cases beside a gun that throws none
                with self.assertRaises(ValueError): procgun.package(bad, Path(folder) / 'out', 53, self.ITEM, 'Hammerli 620S')
            self.assertFalse((Path(folder) / 'out').exists())


class Traced(unittest.TestCase):
    """What a gun traced from a catalogue picture changes: no hammer, its own shadow, port and texture."""
    def test_a_design_without_a_hammer_gets_no_hammer_track(self):
        text = procgun.key_nodes(procgun.DESIGN, [.5], 'gun', ['slide', 'barrel', 'trigger'])
        self.assertEqual(re.findall(r'node dummy (\S+)', text), ['slide', 'barrel', 'trigger'])

    def test_a_designs_own_shadow_boxes_are_used(self):
        d = {**procgun.DESIGN, 'shadow': [[.01, [0, .2], [0, .05], 0]]}
        self.assertEqual(len(procgun.boxes(d)), 12); self.assertAlmostEqual(float(procgun.boxes(d)[..., 1].max()), .2)

    def test_a_black_slot_under_the_edge_does_not_run_up_over_it(self):
        """The Antioch-2's rail: its bright rim was replaced by the nearest colour, which was the black of the slots 12 pixels below."""
        from PIL import Image
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder); picture = np.full((200, 1000, 3), 90, np.uint8); inside = np.zeros((200, 1000), bool); inside[40:160] = True; picture[~inside] = 0; picture[40:54, :] = 230; picture[54:74, 300:700] = 4
            Image.fromarray(picture).save(folder / 'p.png'); Image.fromarray((255 * inside).astype(np.uint8)).save(folder / 'm.png')
            sheet = np.asarray(procgun.skin(folder / 'p.png', folder / 'm.png', folder, 1000)).max(-1); self.assertGreater(sheet[1:12, 320:680].min(), 40); self.assertLess(sheet[20:28, 320:680].max(), 30)

    def test_the_skin_fills_the_background_from_the_nearest_inside_colour(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder); picture = np.zeros((120, 220, 3), np.uint8); mask = np.zeros((120, 220), np.uint8)
            mask[10:110, 10:210] = 255; mask[45:75, 90:130] = 0; picture[mask > 0] = (200, 40, 40)      # a frame with a hole, black outside
            Image.fromarray(picture).save(folder / 'p.png'); Image.fromarray(mask).save(folder / 'm.png')
            sheet = np.asarray(procgun.skin(folder / 'p.png', folder / 'm.png', folder, 500)); self.assertEqual(sheet.shape, (500, 500, 3))
            self.assertLess(np.abs(sheet[:250].astype(int) - (160, 32, 32)).max(), 6); self.assertGreater(len(np.unique(sheet[300:].reshape(-1, 3), axis=0)), 5)

    def test_the_skin_makes_its_folder_and_draws_a_tall_picture_smaller(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for name, high in (('long', 100), ('tall', 180)): Image.new('RGB', (200, high), (200, 40, 40)).save(folder / f'{name}.png'); Image.new('L', (200, high), 255).save(folder / f'{name}-mask.png')
            procgun.skin(folder / 'long.png', folder / 'long-mask.png', folder / 'new/skin', 500); self.assertTrue((folder / 'new/skin/diffuse.png').is_file())
            procgun.icon(folder / 'long.png', folder / 'new/icon', 53); self.assertTrue((folder / 'new/icon/iwbwsl_b_053.tga').is_file())
            sheet = np.asarray(procgun.skin(folder / 'tall.png', folder / 'tall-mask.png', folder, 500)).astype(int); red = np.abs(sheet - (160, 32, 32)).max(-1) < 14
            self.assertAlmostEqual(np.flatnonzero(red.any(1)).max(), 500 * procgun.TALL, delta=3, msg='the plain squares stay free'); self.assertAlmostEqual(np.flatnonzero(red[50]).max(), 500 * procgun.TALL / .9, delta=3)


class Fixture(unittest.TestCase):
    def test_views_fill_missing_cells_and_refuse_a_label_with_a_space(self):
        lines = fixture.views_table([{'label': 'slow', 'speed': .1}]).decode().splitlines(); self.assertEqual(lines[2].split(), list(fixture.COLUMNS))
        self.assertEqual(len(lines[3].split()), len(fixture.COLUMNS) + 1); self.assertIn('0.1', lines[3].split())
        for bad in ([{'label': 'two words'}], [{'label': ''}], [{'label': 'a'}, {'label': 'a'}], [{'label': 'a', 'mode': 'atack'}], [{'label': 'a', 'actor': 'orc'}], [{'label': 'a', 'gun': 2}],
                    [{'label': 'Slow'}, {'label': 'slow'}], [{'label': 'a/b'}], [{'label': 'a.'}], [{}], [{'label': 'a', 'clip': ''}], [{'label': 'a', 'clip': 'fire pst'}], [{'label': 'a', 'distance': 3}],
                    [{'label': 'a', 'speed': 0}], [{'label': 'a', 'mode': 'cut', 'speed': .08, 'hold': 3}]):
            with self.subTest(bad), self.assertRaises(AssertionError): fixture.views_table(bad, 1)
        fixture.views_table([{'label': 'a', 'mode': 'cut', 'speed': .08, 'hold': 6}, {'label': 'a.2'}], 1)
        self.assertEqual(fixture.views_table([{'label': 'coat', 'outfit': 'srn_vendorjko'}]).split()[-1], b'srn_vendorjko'); self.assertIn('Dress(a,Cell("Outfit",n))', fixture.ENTER)

    def test_a_view_in_the_wrong_clothes_is_refused(self):
        line = 'MGUN_VIEW n=0 label=coat held=mgun_1 worn={} facing=90.0 combat=0'; view = {'label': 'coat', 'outfit': 'SRN_vendorjko'}
        self.assertIsNone(fixture.undressed(line.format('srn_vendorjko'), view)); self.assertIn('wears nw_cloth001, not', fixture.undressed(line.format('nw_cloth001'), view)); self.assertIn('wears nothing', fixture.undressed(line.format(''), view))
        self.assertIn('build it again', fixture.undressed('MGUN_VIEW n=0 label=coat held=mgun_1 facing=90.0', view)); self.assertIn('" worn="+GetResRef(GetItemInSlot(INVENTORY_SLOT_CHEST,a))', fixture.ENTER)

    def test_outfits_are_refused_for_a_module_already_built(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()) as said: fixture.main('OUT --gun g --parts 53 --template t --packs p --views v --nwn-root n --again --outfits a.uti'.split())
        self.assertIn('--outfits needs a new OUT', said.getvalue())

    def test_a_folder_without_packs_is_refused_before_anything_is_made(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError): fixture.build(Path(folder) / 'out', folder, [53], folder, Path(folder) / 'none', folder)
            self.assertFalse((Path(folder) / 'out').exists())

    def test_a_pack_with_a_tested_guns_old_dds_or_material_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder); gun, packs = folder / 'gun', folder / 'packs'; gun.mkdir(); packs.mkdir(); (gun / 'sr1_053.tga').write_bytes(b't'); names = (b'sr1_053', 3), (b'sr1_053', 2033), (b'sr1_053_n', 2033), (b'other', 2072)
            head = bytearray(160); struct.pack_into('<I', head, 16, len(names)); struct.pack_into('<I', head, 24, 160)
            (packs / 'w.hak').write_bytes(bytes(head) + b''.join(struct.pack('<16sIHH', name, i, kind, 0) for i, (name, kind) in enumerate(names)))
            with self.assertRaisesRegex(ValueError, r'w\.hak: sr1_053\.dds'): fixture.build(folder / 'out', gun, [53], folder, packs, folder)
            self.assertFalse((folder / 'out').exists()); (gun / 'sr1_053.dds').write_bytes(b'd'); self.assertEqual(fixture.leftovers(gun, packs.glob('*.hak')), [])

    def test_a_part_the_gun_folder_has_no_model_for_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder); gun, packs = folder / 'gun', folder / 'packs'; gun.mkdir(); packs.mkdir(); (packs / 'w.hak').write_bytes(b'short'); (gun / 'wbwxh_t_105.mdl').write_bytes(b'm')
            with self.assertRaisesRegex(ValueError, r'wbwsl_b_105\.mdl.*t_105'): fixture.build(folder / 'out', gun, ['t_105', 105], folder, packs, folder)
            self.assertFalse((folder / 'out').exists())

    @mock.patch.dict(os.environ, {'SRN_CLIENT_LIMIT': '1'})
    def test_a_client_that_cannot_be_checked_is_closed(self):
        class Client:
            closed = 0
            def start(self, *_a, **_k): return type('Process', (), {'pid': 7})
            def running(self): raise ValueError('Could not list running game clients')
            def stop(self, process): self.closed += 1
        client = Client()
        with self.assertRaises(ValueError): fixture.started(client, '', '', (1, 1), 0)
        self.assertEqual(client.closed, 1)

    class Clock:
        """Time that passes only when the code sleeps or a picture is taken, so a busy machine changes nothing."""
        now = 0.
        def monotonic(self): return self.now
        def sleep(self, seconds): self.now += seconds

    def filmed(self, folder, clock, grab, script):
        """`film` over a pretend game: `script` holds (seconds from the start, log line)."""
        from unittest import mock
        from tools.armorkit import client
        tail = mock.Mock(); tail.lines.side_effect = lambda: [line for at, line in script if clock.now >= at]
        views = [{'label': label, 'hold': .4} for label in ('one', 'two')]; user = Path(folder) / 'user'; (user / 'override').mkdir(parents=True)
        with mock.patch.multiple(client, LogTail=mock.Mock(return_value=tail), start=mock.Mock(return_value=mock.Mock(pid=7, poll=lambda: None)), running=lambda: [7], stop=mock.Mock(), grab=grab), mock.patch.object(fixture, 'time', clock):
            return fixture.film(user, views, Path(folder) / 'shots', 'game')

    SCRIPT = ((0, 'MGUN_VIEW n=0 label=one worn=nw_cloth001'), (1.0, 'MGUN_VIEW n=1 label=two worn=nw_cloth001'), (1.8, 'MGUN_DONE'))

    def test_a_picture_taken_after_its_views_hold_is_dropped(self):
        from PIL import Image
        calls, clock = [], self.Clock()
        def grab(_pid):
            calls.append(1); clock.sleep(.8 if len(calls) == 3 else .02); return Image.new('RGB', (4, 4))      # the third ends after the hold
        with tempfile.TemporaryDirectory() as folder:
            record = self.filmed(folder, clock, grab, self.SCRIPT); self.assertEqual(record[0]['frames'], 2); self.assertGreater(record[1]['frames'], 2)
            self.assertEqual(len(list((Path(folder) / 'shots/one').iterdir())), 2)

    def test_a_picture_that_cannot_be_written_stops_the_run(self):
        class Broken:
            def convert(self, _mode): raise OSError('disk full')
        clock = self.Clock()
        def grab(_pid): clock.sleep(.05); return Broken()
        with tempfile.TemporaryDirectory() as folder, self.assertRaises(OSError): self.filmed(folder, clock, grab, self.SCRIPT)

    def test_a_view_without_a_picture_stops_the_run(self):
        from PIL import Image
        clock = self.Clock()
        def grab(_pid):
            clock.sleep(.05)
            if clock.now < 1: raise OSError('screen grab failed')
            return Image.new('RGB', (4, 4))
        with tempfile.TemporaryDirectory() as folder, self.assertRaisesRegex(RuntimeError, 'No picture was taken of one$'): self.filmed(folder, clock, grab, self.SCRIPT)

    @mock.patch.dict(os.environ, {'SRN_CLIENT_LIMIT': '1'})
    def test_a_client_that_slips_in_is_waited_for_and_never_joined(self):
        class Process: pid = 7
        class Client:
            tries, waits, closed = 0, 0, 0
            def wait_free(self, timeout, poll): self.waits += 1
            def start(self, *_a, **_k):
                self.tries += 1
                if self.tries == 1: raise ValueError('A game client is already running; it is not ours to reuse or close')
                return Process
            def running(self): return [7, 9] if self.tries == 2 else [7]      # the second try starts beside another's
            def stop(self, process): self.closed += 1
        client = Client(); self.assertEqual(fixture.started(client, '', '', (1, 1), 60), Process); self.assertEqual((client.tries, client.waits, client.closed), (3, 3, 1))
        with self.assertRaises(ValueError): fixture.started(Client(), '', '', (1, 1), 0)

    def test_client_rules_are_in_the_settings(self):
        self.assertEqual(fixture.LIMITS.count('target-fps = 200'), 3); self.assertIn('enabled = true', fixture.LIMITS)


if __name__ == '__main__': unittest.main()
