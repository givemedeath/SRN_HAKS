import hashlib
import json
import re
import unittest
from types import SimpleNamespace
from unittest import mock

import numpy as np

from tools.itemkit import combat_clip_pilot as pilot

SOURCE = '''newanim custom11lp old
  length 1.0
  transtime 0.1
  animroot rootdummy
  event 0.0 hit
  node dummy rootdummy
    parent old
    positionkey
      0.0 0.0 0.0 1.0
      1.0 0.0 0.0 1.2
    endlist
  endnode
  node trimesh rbicep_g
    parent torso_g
    positionkey
      0.0 0.2 0.0 0.3
    endlist
    orientationkey
      0.0 0.0 1.0 0.0 1.5
    endlist
  endnode
  node trimesh world_mp5
    parent rhand
    orientationkey
      0.0 0.0 1.0 0.0 1.0
    endlist
  endnode
doneanim custom11lp old
'''


class Retarget(unittest.TestCase):
    def fitted(self):
        return pilot.retarget(pilot.read_clip(SOURCE, 'custom11lp'), {'rootdummy', 'rbicep_g'},
                              np.array([0., 0., 1.]), np.array([.1, 0., 2.]))

    def test_drops_foreign_nodes_and_limb_positions(self):
        fitted, dropped = self.fitted()
        self.assertEqual(dropped, ['world_mp5'])
        self.assertNotIn('position', fitted['nodes']['rbicep_g'])
        self.assertIn('orientation', fitted['nodes']['rbicep_g'])

    def test_scales_the_root_to_the_target_bind(self):
        fitted, _ = self.fitted()
        self.assertEqual(fitted['nodes']['rootdummy']['position'][:, 1:4].tolist(), [[.1, 0., 2.], [.1, 0., 2.4]])

    def test_keeps_rotation_keys_and_events(self):
        fitted, _ = self.fitted()
        self.assertEqual(fitted['nodes']['rbicep_g']['orientation'].tolist(), [[0., 0., 1., 0., 1.5]])
        self.assertEqual(fitted['events'], [('0.0', 'hit')])

    def test_text_keeps_the_whole_tree_and_the_torso_root(self):
        fitted, _ = self.fitted()
        tree = [('dummy', 'owner', 'NULL'), ('dummy', 'rootdummy', 'owner'), ('trimesh', 'rbicep_g', 'rootdummy')]
        text = pilot.clip_text('fire_rfl_tm', 'owner', {**fitted, 'animroot': 'torso_g'}, tree)
        for name in ('owner', 'rootdummy', 'rbicep_g'):
            self.assertIn(' ' + name + '\n', text)
        self.assertIn('animroot torso_g', text)

    def test_hand_nodes_are_held_flat_for_the_whole_clip(self):
        fitted, _ = pilot.retarget(pilot.read_clip(SOURCE, 'custom11lp'), {'rootdummy', 'rhand'},
                                   np.array([0., 0., 1.]), np.array([.1, 0., 2.]))
        self.assertEqual(fitted['nodes']['rhand']['orientation'].tolist(), [[0., 1., 0., 0., 0.], [1., 1., 0., 0., 0.]])

    def test_reload_starts_and_ends_raised(self):
        rows = np.array([[0., 0., 0., 0., 0.], [.3, 1., 0., 0., 1.], [1.7, 1., 0., 0., .8], [2., 0., 0., 0., 0.]])
        held = pilot.hold_ends({'transition': .15, 'nodes': {'lbicep_g': {'orientation': rows}}})
        self.assertEqual(held['nodes']['lbicep_g']['orientation'][:, 4].tolist(), [1., 1., .8, .8])
        self.assertEqual(held['nodes']['lbicep_g']['orientation'][:, 0].tolist(), [0., .3, 1.7, 2.])
        self.assertEqual(held['transition'], pilot.RELOAD_BLEND)

    def test_fixed_contact_is_used_as_given(self):
        self.assertEqual(pilot.support_point({'fixed': (-.03, 0., .03)}, 0.).tolist(), [-.03, 0., .03])

    def test_palm_leaves_the_magazine_only_for_the_belt(self):
        weights = pilot.contact_weight(np.array([0., .3, .9, 1.47, 2.]))
        self.assertEqual(weights.tolist(), [1., 1., 0., 1., 1.])

    def test_rest_clip_holds_the_first_pose_without_events(self):
        rows = np.array([[0., 1., 0., 0., .5], [.4, 1., 0., 0., .9]])
        clip = {'length': .8, 'transition': .1, 'events': [(.2, 'hit')],
                'nodes': {'rhand_g': {'orientation': rows}, 'torso_g': {'orientation': rows}}}
        held = pilot.rest_clip(clip)
        self.assertEqual(held['nodes']['rhand_g']['orientation'].tolist(), [[0., 1., 0., 0., .5], [1., 1., 0., 0., .5]])
        self.assertEqual((held['length'], held['events']), (1., []))

    def test_ready_clip_keeps_the_hold_and_adds_the_stock_motion(self):
        hold = np.array([[0., 1., 0., 0., .5], [.4, 1., 0., 0., .9]])
        clip = {'length': .8, 'transition': .1, 'events': [],
                'nodes': {'torso_g': {'orientation': hold}, 'rbicep_g': {'orientation': hold},
                          'rootdummy': {'position': np.array([[0., 0., 0., 1.], [.4, 0., 0., 2.]])}}}
        sway = np.array([[0., 1., 0., 0., .2], [.5, 1., 0., 0., .3], [1., 1., 0., 0., .2]])
        stock = {'nodes': {'torso_g': {'orientation': sway},
                           'rootdummy': {'position': np.array([[0., 0., 0., 3.], [.5, 0., 0., 3.1], [1., 0., 0., 3.]])}}}
        ready = pilot.ready_clip(clip, stock, 2.)
        self.assertEqual(ready['nodes']['rbicep_g']['orientation'][:, 4].tolist(), [.5, .5])
        self.assertAlmostEqual(ready['nodes']['torso_g']['orientation'][1, 4], .6)
        self.assertAlmostEqual(ready['nodes']['torso_g']['orientation'][2, 4], .5)
        self.assertAlmostEqual(ready['nodes']['rootdummy']['position'][1, 3], 1.2)

    def test_every_clip_name_is_action_weapon_slot(self):
        names = [*pilot.CLIPS.values(), *pilot.READY.values(), *pilot.RELOAD_VARIANTS]
        self.assertEqual(len(names), len(set(names)))
        for name in names:
            self.assertRegex(name, r'^(fire|ready|reload|throw)_(rfl|sg|pst|smg|dpst|dsmg|dual|gren)$')
        self.assertTrue(all(len(slot) == 2 for slot in pilot.SLOTS))
        self.assertNotIn('gm', pilot.SLOTS)

    def test_shipped_model_has_every_clip_name(self):
        text = (pilot.REPO / 'srn_body' / 'a_ba_custom.mdl').read_text(encoding='cp1252')
        clips = set(re.findall(r'(?m)^newanim (\S+) a_ba_custom$', text))
        shared = {'fire_dpst', 'fire_dsmg', 'reload_dual', 'throw_gren'}
        codes = {*pilot.CLIPS.values(), *pilot.READY.values(), *pilot.RELOAD_VARIANTS}
        wanted = {f'{code}_{slot}' for code in codes for slot in pilot.SLOTS}
        wanted |= {f'{code}_{slot}l' for code in codes - shared for slot in pilot.SLOTS if slot.endswith('f')}
        self.assertEqual(wanted - clips, set())
        self.assertEqual(len(wanted), 205)  # the 15 automatic rifle clips (AUTO) and the bursts are not counted here
        bursts = {f'{code}_{slot}' for code in pilot.BURSTS for slot in pilot.SLOTS}
        bursts |= {f'{code}_{slot}l' for code, spec in pilot.BURSTS.items() if spec['source'] not in pilot.DUAL
                   for slot in pilot.SLOTS if slot.endswith('f')}
        self.assertEqual(bursts - clips, set())
        self.assertEqual(len(bursts), 115)

    def test_shipped_bursts_start_and_end_at_rest_with_feet_still(self):
        # 1.9.0: every burst starts and ends on the fire clip's first pose, with no events and the hips and legs held.
        text = (pilot.REPO / 'srn_body' / 'a_ba_custom.mdl').read_text(encoding='cp1252')
        for code, spec in pilot.BURSTS.items():
            large = [] if spec['source'] in pilot.DUAL else [s + 'l' for s in pilot.SLOTS if s.endswith('f')]
            for slot in (*pilot.SLOTS, *large):
                clip = pilot.read_clip(text, f'{code}_{slot}')
                self.assertEqual((clip['events'], clip['length']), ([], 1.), code)
                for node, keys in clip['nodes'].items():
                    for kind, rows in keys.items():
                        self.assertTrue(np.allclose(rows[0, 1:], rows[-1, 1:], atol=1e-5), f'{code}_{slot} {node}')
                        if node in pilot.HELD:
                            self.assertEqual(len(rows), 2, f'{code}_{slot} {node}')

    def test_spliced_burst_rebuilds_the_shipped_pistol_burst(self):
        # 2026-12-04: fire_pstt was added by splicing; the same splice rebuilds the shipped fire_pstb from fire_pst.
        text = (pilot.REPO / 'srn_body' / 'a_ba_custom.mdl').read_text(encoding='cp1252')
        stripped = re.sub(r'(?ms)^newanim fire_pstb_\S+ a_ba_custom$.*?^doneanim fire_pstb_\S+ a_ba_custom\s', '', text)
        rebuilt, added = pilot.spliced_burst(stripped, 'fire_pstb', 'fire_pst')
        self.assertEqual(len(added), 15)
        for name in added:
            ours, shipped = pilot.read_clip(rebuilt, name), pilot.read_clip(text, name)
            for node, keys in shipped['nodes'].items():
                for kind, rows in keys.items():
                    self.assertTrue(np.allclose(ours['nodes'][node][kind], rows, atol=2e-5), f'{name} {node} {kind}')
        with self.assertRaisesRegex(ValueError, 'already exists'):
            pilot.spliced_burst(text, 'fire_pstt', 'fire_pstb')
        with self.assertRaisesRegex(ValueError, 'unshifted'):
            pilot.spliced_burst(text, 'fire_rflt', 'fire_rflb')
        with self.assertRaisesRegex(ValueError, 'No fire_pst_<slot>'):
            pilot.spliced_burst(stripped.replace('\n', '\r\n'), 'fire_pstb', 'fire_pst')

    def test_burst_weight_rounds_climb_and_settle(self):
        times, weight = pilot.burst_weight((.4, .5, .6), .5, .2, rise=.02, recover=.05, settle=.2, cap=.3)
        at = lambda t: weight[int(round(t * 1000))]
        self.assertEqual((at(0.), at(.4), at(1.)), (0., 0., 0.))
        self.assertAlmostEqual(at(.42), .5 + .2)
        self.assertAlmostEqual(at(.62), .5 + .3)  # the climb stops at `cap`
        self.assertAlmostEqual(at(.69), .3 * (1 - .07 / .2))
        self.assertLess(len(pilot.key_times(times, weight)), 40)

    def test_shipped_stances_hold_still_without_events(self):
        # 1.8.0: ready_pst and ready_smg were copies of their fire clips, so the stance kicked every second.
        text = (pilot.REPO / 'srn_body' / 'a_ba_custom.mdl').read_text(encoding='cp1252')
        held = (*pilot.CHAIN[2:], 'rhand', 'lhand')
        for stem in pilot.READY.values():
            for slot in (*pilot.SLOTS, *(s + 'l' for s in pilot.SLOTS if s.endswith('f'))):
                clip = pilot.read_clip(text, f'{stem}_{slot}')
                self.assertEqual(clip['events'], [], f'{stem}_{slot}')
                for node in held:
                    for rows in clip['nodes'].get(node, {}).values():
                        self.assertTrue(np.allclose(rows[:, 1:], rows[0, 1:], atol=1e-6), f'{stem}_{slot} {node}')

    def test_delayed_turns_a_loop_later(self):
        clip = {'length': 1., 'events': [('0.0', 'hit')], 'nodes': {
            'torso_g': {'orientation': np.array([[0., 1., 0., 0., 0.], [.2, 1., 0., 0., .4], [1., 1., 0., 0., 0.]]),
                        'position': np.array([[0., 0., 0., 0.], [.2, 0., 0., .1], [1., 0., 0., 0.]])}}}
        late = pilot.delayed(clip, .3)
        keys = late['nodes']['torso_g']
        position = {'times': keys['position'][:, 0], 'values': keys['position'][:, 1:4]}
        self.assertAlmostEqual(pilot.value(position, .5)[2], .1)
        self.assertAlmostEqual(pilot.value(position, 0.)[2], .1 * .3 / .8)
        rotation = {'times': keys['orientation'][:, 0], 'values': pilot.quaternions(keys['orientation'])}
        self.assertAlmostEqual(abs(pilot.value(rotation, .5, True)[0]), np.sin(.2), places=6)
        self.assertEqual(late['events'], clip['events'])
        self.assertEqual(keys['position'][[0, -1], 0].tolist(), [0., 1.])

    def test_kicked_replays_a_squeezed_weaker_kick(self):
        # Rest until 0.1, kicked back 0.1 at 0.2, recovered by 0.5, then still.
        clip = {'length': 1., 'events': [('0.0', 'hit')], 'nodes': {
            'torso_g': {'orientation': np.array([[0., 1., 0., 0., 0.], [.1, 1., 0., 0., 0.], [.2, 1., 0., 0., .4],
                                                 [.5, 1., 0., 0., 0.], [1., 1., 0., 0., 0.]]),
                        'position': np.array([[0., 0., 0., 0.], [.1, 0., 0., 0.], [.2, 0., 0., .1], [.5, 0., 0., 0.],
                                              [1., 0., 0., 0.]])}}}
        auto = pilot.kicked(clip, (.1, .5), (.3, .6), .1, .5)
        keys = auto['nodes']['torso_g']
        position = {'times': keys['position'][:, 0], 'values': keys['position'][:, 1:4]}
        rotation = {'times': keys['orientation'][:, 0], 'values': pilot.quaternions(keys['orientation'])}
        for kick in (.3, .6):
            self.assertAlmostEqual(pilot.value(position, kick + .025)[2], .05)
            self.assertAlmostEqual(abs(pilot.value(rotation, kick + .025, True)[0]), np.sin(.1), places=3)
        for still in (0., .2, .45, .55, .8, 1.):
            self.assertAlmostEqual(pilot.value(position, still)[2], 0.)
        self.assertEqual(auto['events'], clip['events'])

    def test_quaternion_matches_axis_angle(self):
        value = pilot.quaternions(np.array([[0., 0., 1., 0., np.pi]]))[0]
        self.assertTrue(np.allclose(value, [0., 1., 0., 0.]))

    def test_counted_keys_are_read(self):
        counted = SOURCE.replace('    orientationkey\n      0.0 0.0 1.0 0.0 1.5\n    endlist\n',
                                 '    orientationkey 2\n      0.0 0.0 1.0 0.0 1.5\n      1.0 0.0 1.0 0.0 0.5\n')
        rows = pilot.read_clip(counted, 'custom11lp')['nodes']['rbicep_g']['orientation']
        self.assertEqual(rows.tolist(), [[0., 0., 1., 0., 1.5], [1., 0., 1., 0., .5]])

    def test_unread_key_tables_are_refused(self):
        with self.assertRaises(ValueError):
            pilot.read_keys('    scalekey\n      0.0 1.0\n    endlist\n')

    def test_bezier_keys_are_refused(self):
        with self.assertRaises(ValueError):
            pilot.read_clip(SOURCE.replace('positionkey', 'positionbezierkey'), 'custom11lp')


class GunSource(unittest.TestCase):
    def test_the_smg_clips_keep_the_ingram_they_were_measured_on(self):
        part, = pilot.WEAPONS['smg']['parts']; old = b'the old Ingram'
        with mock.patch.object(pilot.subprocess, 'run', return_value=SimpleNamespace(stdout=old)) as run:
            with self.assertRaisesRegex(ValueError, 'differs from the record'):
                pilot.gun_source(part)
            with mock.patch.dict(pilot.BEFORE_CODE, {part: hashlib.sha256(old).hexdigest()}):
                self.assertEqual(pilot.gun_source(part), old)
        self.assertIn(f'{pilot.PRE_EFFECTS_COMMIT}:srn_weapon/{part}', run.call_args[0][0])

    def test_every_gun_a_build_reads_has_a_known_source(self):
        """The Colt and the AK-98 had none after their replacement, and every build stopped (review, 2026-12-24)."""
        parts = {part for spec in pilot.WEAPONS.values() for part in spec['parts']}
        parts |= {f'wbwsl_{slot}_{number:03}.mdl' for _, _, shown in pilot.STANDINS.values() for slot, number in zip('bmt', shown)}
        parts |= {f'wbwxh_{slot}_{part:03}.mdl' for *_, part in (pilot.SLING_RIFLE, pilot.BOW_RIFLE) for slot in 'bmt'}
        record = json.loads((pilot.REPO / 'docs/items/approved-weapons-v1.json').read_text(encoding='utf-8'))
        rows = {r['path']: r for r in record['resources']}; self.assertLessEqual(set(pilot.BEFORE_CODE) - {'wbwsl_b_052.mdl'}, parts)
        for part in sorted(parts):
            shipped = (pilot.REPO / 'srn_weapon' / part).read_bytes()
            self.assertTrue(part in pilot.BEFORE_CODE or b'srn_casing' not in shipped or 'preEffectsSha256' in rows[f'srn_weapon/{part}'], part)


class Support(unittest.TestCase):
    def rig(self):
        def node(parent, x=0., y=0., z=0.):
            return {'parent': parent, 'controls': {8: {'times': np.array([0.]), 'values': np.array([[x, y, z]])}}}
        return {'name': 'test', 'nodes': {
            'rootdummy': node(None, z=1.), 'torso_g': node('rootdummy', z=.3),
            'rbicep_g': node('torso_g', x=.2), 'rforearm_g': node('rbicep_g', z=-.15), 'rhand_g': node('rforearm_g', z=-.15),
            'rhand': node('rhand_g', z=-.1),
            'lbicep_g': node('torso_g', x=-.2), 'lforearm_g': node('lbicep_g', z=-.42), 'lhand_g': node('lforearm_g', z=-.42),
            'lhand': node('lhand_g', z=-.08)}}

    def clip(self):
        forward = [0., 1., 0., 0., 0.]
        return {'length': 1., 'transition': .1, 'animroot': 'rootdummy', 'events': [], 'nodes': {
            'rbicep_g': {'orientation': np.array([[0., 1., 0., 0., 1.2], [1., 1., 0., 0., 1.3]])},
            'rforearm_g': {'orientation': np.array([[0., 1., 0., 0., .2]])},
            'rhand_g': {'orientation': np.array([forward])},
            'lbicep_g': {'orientation': np.array([[0., 1., 0., 0., 1.]])}}}

    def marks(self, tilt=.1):
        barrel = np.array([0., np.sin(tilt), -np.cos(tilt)])
        up = np.array([0., -barrel[2], barrel[1]])
        verts = np.array([[0., y, z] for z in np.arange(-.34, -.1, .005) for y in (.04, .1)])
        return {'barrel': barrel, 'up': up, 'verts': verts, 'front': -.25, 'rear': -.19, 'pump': None,
                'correction': np.array([[1., 0., 0.], up, -barrel])}

    def test_axis_row_round_trips(self):
        matrix = pilot.rotation_between(np.array([1., 2., 3.]), np.array([-2., 1., .5]))
        row = np.array([pilot.axis_row(.5, matrix)])
        self.assertTrue(np.allclose(pilot.quaternion_matrix(pilot.quaternions(row)[0]), matrix))

    def test_rotation_refuses_opposite_directions(self):
        with self.assertRaises(ValueError):
            pilot.rotation_between(np.array([1., 0., 0.]), np.array([-1., 0., 0.]))

    def test_rifle_marks_read_the_tilt_of_the_top_line(self):
        rows = [f'{0.:.3f} {.2 - z * .25:.4f} {z:.3f}' for z in np.arange(-.34, 0., .01)]
        text = f'node trimesh gun\n  verts {len(rows)}\n' + '\n'.join(rows) + '\n  faces 0\n'
        marks = pilot.weapon_marks([text], {'barrel': (-.33, -.03), 'front': -.25, 'rear': -.19, 'pump': None})
        self.assertAlmostEqual(marks['tiltDegrees'], np.degrees(np.arctan(.25)), places=2)
        self.assertTrue(np.allclose(marks['correction'] @ marks['barrel'], [0., 0., -1.]))

    def test_left_palm_lands_on_the_fore_end_and_the_barrel_keeps_the_aim(self):
        root, clip, marks = self.rig(), self.clip(), self.marks()
        solved = pilot.solve_support(clip, root, marks)
        fit = pilot.fit_errors(solved, clip, root, marks)
        self.assertLess(fit['contactMetres'], .005)
        self.assertLess(fit['aimDegrees'], .01)

    def test_short_arms_slide_back_along_the_fore_end(self):
        root, clip, marks = self.rig(), self.clip(), self.marks()
        far = pilot.solve_support(clip, root, marks)['support'][1][0, 2]
        root['nodes']['lforearm_g']['controls'][8]['values'] = np.array([[0., 0., -.35]])
        root['nodes']['lhand_g']['controls'][8]['values'] = np.array([[0., 0., -.35]])
        self.assertGreater(pilot.solve_support(clip, root, marks)['support'][1][0, 2], far)

    def test_pump_follows_the_source_hand_along_the_fore_end(self):
        root, clip, marks = self.rig(), self.clip(), self.marks()
        clip['nodes']['lbicep_g']['orientation'] = np.array([[0., 1., 0., 0., 1.], [.5, 1., 0., 0., 1.4], [1., 1., 0., 0., 1.]])
        solved = pilot.solve_support(clip, root, {**marks, 'pump': -.2})
        travel = solved['support'][1][:, 2]
        self.assertAlmostEqual(travel.min(), -.25)
        self.assertAlmostEqual(travel.max(), -.2)
        self.assertLess(pilot.fit_errors(solved, clip, root, marks)['contactMetres'], .02)

    def test_weapon_is_pulled_in_when_sliding_is_not_enough(self):
        root, clip, marks = self.rig(), self.clip(), self.marks()
        root['nodes']['lforearm_g']['controls'][8]['values'] = np.array([[0., 0., -.31]])
        root['nodes']['lhand_g']['controls'][8]['values'] = np.array([[0., 0., -.31]])
        solved = pilot.solve_support(clip, root, marks)
        fit = pilot.fit_errors(solved, clip, root, marks)
        self.assertGreater(solved['pull'], 0.)
        self.assertLess(fit['contactMetres'], .005)
        self.assertLess(fit['aimDegrees'], .01)

    def test_unreachable_fore_end_is_refused(self):
        root, clip, marks = self.rig(), self.clip(), self.marks()
        root['nodes']['lforearm_g']['controls'][8]['values'] = np.array([[0., 0., -.05]])
        root['nodes']['lhand_g']['controls'][8]['values'] = np.array([[0., 0., -.05]])
        with self.assertRaises(ValueError):
            pilot.solve_support(clip, root, marks)


if __name__ == '__main__':
    unittest.main()
