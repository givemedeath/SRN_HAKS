from pathlib import Path
import re
import tempfile
import unittest
from unittest import mock

from tools.itemkit import combat_clip_pilot as pilot
from tools.itemkit import firearm_fx_pilot as fx

GUN = '''newmodel wbwsl_b_051
setsupermodel wbwsl_b_051 NULL
setanimationscale 1

beginmodelgeom wbwsl_b_051
node dummy wbwsl_b_051
  parent NULL
endnode
node trimesh wbwsl_b_051v
  parent wbwsl_b_051
  verts 3
    0.0 0.1 -0.3
    0.0 0.2 -0.3
    0.0 0.5 0.1
endnode
endmodelgeom wbwsl_b_051

donemodel wbwsl_b_051
'''


class TaggedGun(unittest.TestCase):
    def test_muzzle_is_the_barrel_tip(self):
        self.assertEqual(fx.muzzle(GUN).round(3).tolist(), [0., .15, -.3])

    def test_each_build_has_one_burst_on_one_set_of_names(self):
        for names, emitter, other, count in (('stock', 'srp_red', 'srp_green', 2), ('replaced', 'srp_green', 'srp_red', 15)):
            text = fx.tagged_gun(GUN, 'fire_pst', names)
            clips = re.findall(r'(?ms)^newanim (\S+) wbwsl_b_051\n(.*?)^doneanim', text)
            self.assertEqual(len(clips), count)
            self.assertNotIn(other, text)
            for _, body in clips:
                self.assertIn('event 0.1 detonate', body)
                self.assertIn(emitter, body)

    def test_replaced_names_cover_every_slot(self):
        text = fx.tagged_gun(GUN, 'fire_pst', 'replaced')
        self.assertIn('newanim fire_pst_tfl wbwsl_b_051', text)
        self.assertNotIn('newanim throwr', text)

    def test_clips_sit_after_the_geometry_and_inside_the_model(self):
        text = fx.tagged_gun(GUN, 'fire_pst', 'stock')
        self.assertLess(text.index('endmodelgeom'), text.index('newanim'))
        self.assertLess(text.rindex('doneanim'), text.index('donemodel'))
        self.assertLess(text.index('node emitter srp_marker'), text.index('endmodelgeom'))
        self.assertIn('classification Character', text)

    def test_quiet_clips_send_no_event(self):
        text = fx.tagged_gun(GUN, 'fire_pst', 'replaced', quiet=True)
        clips = dict(re.findall(r'(?ms)^newanim (\S+) wbwsl_b_051\n(.*?)^doneanim', text))
        self.assertEqual(len(clips), 15 + len(fx.quiet_names()))
        for name in fx.quiet_names():
            self.assertNotIn('event', clips[name])
        for name in ('ready_rfl_hm', 'ready_pst_tfl', 'ready_smg_om', 'reload_rfl_efl', 'reload_dual_df', 'throw_gren_hm'):
            self.assertIn(name, clips)
        self.assertIn('event 0.1 detonate', clips['fire_pst_hm'])

    def test_retimed_hits_move_every_fire_clip_and_leave_the_rest(self):
        text = (fx.REPO / 'srn_body' / 'a_ba_custom.mdl').read_text(encoding='cp1252')
        retimed = fx.retimed_hits(text)
        events = dict(re.findall(r'(?ms)^newanim (\S+) a_ba_custom\n(.*?)^doneanim', retimed))
        for name, body in events.items():
            stem = name.rsplit('_', 1)[0]
            hits = re.findall(r'(?m)^\s*event (\S+) hit$', body)
            if stem in fx.HIT_TIMES:
                self.assertEqual(hits, [str(fx.HIT_TIMES[stem])], name)
        self.assertEqual(re.findall(r'(?m)^\s*event (\S+) hit$', events['throw_gren_hm']), ['0.5'])
        self.assertEqual(retimed.count('\n'), text.count('\n') + 15)

    def test_old_effects_move_onto_the_muzzle_and_port(self):
        def block(name, position, extra=''):
            fields = ''.join(f'  {field} 0\r\n' for field in ('sizeStart', 'sizeEnd', 'sizeStart_y', 'sizeEnd_y',
                                                                  'alphaEnd', 'lifeExp'))
            return (f'node emitter {name}\r\n  parent old\r\n  position {position}\r\n  texture fxpa_smoke02\r\n'
                    f'  fps 0\r\n  framestart 0\r\n  frameend 16\r\n{fields}{extra}endnode\r\n')
        old = block('muzzle_flash01', '0 0.1 -0.28') + block('muzzle_flash02', '0 0.1 -0.38')
        old += 'newanim x old\r\n' + block('muzzle_flash03', '0 0 0') + 'doneanim x old\r\n'
        flashes = fx.emitter_blocks(old, 'muzzle_flash')
        self.assertEqual(sorted(flashes), ['muzzle_flash01', 'muzzle_flash02'])
        casing = fx.emitter_blocks(block('Casings39', '1 2 3'), 'Casings')
        nodes = fx.old_effects('wbwsl_b_051', GUN, flashes, casing, (.025, .1, -.05))
        self.assertEqual(list(nodes), ['srn_flash01', 'srn_flash02', 'srn_casing'])
        self.assertIn('position 0.00000 0.15000 -0.30000', nodes['srn_flash01'])
        self.assertIn('position 0.00000 0.15000 -0.40000', nodes['srn_flash02'])
        self.assertIn('parent wbwsl_b_051', nodes['srn_casing'])
        self.assertIn('position 0.02500 0.10000 -0.05000', nodes['srn_casing'])
        self.assertIn(f'texture {fx.CASING_SHEET}', nodes['srn_casing'])
        self.assertIn('frameend 15', nodes['srn_casing'])
        self.assertIn(f'sizeStart {fx.CASING_SIZE}', nodes['srn_casing'])
        self.assertIn('alphaEnd 0', nodes['srn_flash01'])
        text = fx.tagged_gun(GUN, 'fire_pst', 'replaced', effects=nodes)
        self.assertNotIn('srp_', text)
        self.assertIn(f'event {fx.SHOT_TIME} detonate', text)
        smg = fx.tagged_gun(GUN, 'fire_smg', 'replaced', effects=nodes)
        body = re.search(r'(?ms)^newanim fire_smg_hm wbwsl_b_051\n(.*?)^doneanim', smg)[1]
        self.assertEqual(re.findall(r'event (\S+) detonate', body), [str(t) for t in fx.KICK_TIMES['fire_smg']])
        pistol = dict(re.findall(r'(?ms)^newanim (\S+) wbwsl_b_051\n(.*?)^doneanim', text))
        self.assertEqual(re.findall(r'event (\S+) detonate', pistol['fire_dpst_hm']), ['0.5'])
        self.assertNotIn('fire_dpst_hfl', pistol)
        left = dict(re.findall(r'(?ms)^newanim (\S+) wbwsl_b_051\n(.*?)^doneanim',
                               fx.tagged_gun(GUN, 'fire_pst', 'replaced', effects=nodes, left='left')))
        self.assertEqual(sorted(left), sorted(f'{code}_{slot}' for code in ('fire_dpst', 'fire_dpstb') for slot in fx.pilot.SLOTS))
        self.assertEqual(re.findall(r'event (\S+) detonate', left['fire_dpst_tf']), ['0.73'])
        right = fx.tagged_gun(GUN, 'fire_pst', 'replaced', effects=nodes, left='right')
        self.assertIn('event 0.5 detonate', right)
        self.assertNotIn('newanim fire_pst_', right)
        rifle = dict(re.findall(r'(?ms)^newanim (\S+) wbwsl_b_051\n(.*?)^doneanim', fx.tagged_gun(GUN, 'fire_rfl', 'replaced', effects=nodes)))
        self.assertEqual(len(rifle), 15 * 4)
        self.assertEqual(re.findall(r'event (\S+) detonate', rifle['fire_rfl_hm']), [str(fx.SHOT_TIME)])
        self.assertEqual(len(re.findall('detonate', rifle['fire_rfla_tfl'])), 10)
        self.assertEqual(re.findall(r'event (\S+) detonate', rifle['fire_rflb_hm']), ['0.42', '0.5', '0.58'])
        self.assertEqual(len(re.findall('detonate', rifle['fire_rflt_hfl'])), 10)
        # 1.9.0: pistol and SMG bursts and the SMG single shot fire once per round, each with a round on the shot.
        guns = {stem: dict(re.findall(r'(?ms)^newanim (\S+) wbwsl_b_051\n(.*?)^doneanim',
                                      fx.tagged_gun(GUN, stem, 'replaced', effects=nodes))) for stem in ('fire_pst', 'fire_smg')}
        for stem, code, count in (('fire_pst', 'fire_pstb', 3), ('fire_pst', 'fire_pstt', 10), ('fire_smg', 'fire_smgs', 1),
                                  ('fire_smg', 'fire_smgb', 3), ('fire_smg', 'fire_smgt', 10)):
            for slot in fx.slots():
                times = [float(t) for t in re.findall(r'event (\S+) detonate', guns[stem][f'{code}_{slot}'])]
                self.assertEqual(len(times), count, code)
                self.assertIn(fx.SHOT_TIME, times, code)
        self.assertEqual(re.findall(r'event (\S+) detonate', guns['fire_pst']['fire_dpstb_hm']), ['0.44', '0.5', '0.56'])
        self.assertNotIn('fire_dpstb_hfl', guns['fire_pst'])
        left = dict(re.findall(r'(?ms)^newanim (\S+) wbwsl_b_051\n(.*?)^doneanim',
                               fx.tagged_gun(GUN, 'fire_pst', 'replaced', effects=nodes, left='left')))
        self.assertEqual(re.findall(r'event (\S+) detonate', left['fire_dpstb_of']), ['0.67', '0.73', '0.79'])
        # A gun built before the bursts (as firearm wave 1 was) comes up to the current plan: new clips copied from its
        # own template, old ones retimed, every other clip untouched.
        for stem in ('fire_rfl', 'fire_smg', 'fire_pst'):
            built = fx.tagged_gun(GUN, stem, 'replaced', True, fx.BURST_TIME, nodes)
            older = re.sub(r'(?ms)^newanim fire_(?:rflt|pstb|smgs|smgb|smgt|dpstb)_\S+ wbwsl_b_051\n.*?^doneanim \S+ wbwsl_b_051\n\n?',
                           '', built)
            older = re.sub(r'(?m)^(newanim fire_rflb_\S+ wbwsl_b_051\n(?:  (?!event).*\n)*)((?:  event \S+ detonate\n)+)',
                           lambda m: m[1] + '  event 0.4 detonate\n', older)
            refreshed, added = fx.refreshed_gun(older, stem)
            clips = lambda t: dict(re.findall(r'(?ms)^newanim (\S+) wbwsl_b_051\n(.*?)^doneanim', t))
            self.assertEqual(clips(refreshed), clips(built), stem)
            self.assertEqual(len(added), {'fire_rfl': 15, 'fire_smg': 45, 'fire_pst': 25}[stem])
            self.assertEqual(fx.refreshed_gun(refreshed, stem), (refreshed, []))

    def test_tumbling_sheet_has_sixteen_turning_frames(self):
        import tempfile
        from PIL import Image
        with tempfile.TemporaryDirectory() as folder:
            source = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
            for x in range(4):
                for y in range(4):
                    source.paste((200, 150, 50, 255), (x * 32 + 2, y * 32 + 12, x * 32 + 30, y * 32 + 20))
            source.save(folder + '/old.tga')
            fx.tumbling_sheet(folder + '/old.tga', folder + '/new.tga')
            sheet = Image.open(folder + '/new.tga')
            widths = [sheet.crop(((f % 4) * 64, (f // 4) * 64, (f % 4 + 1) * 64, (f // 4 + 1) * 64)).getbbox()
                      for f in range(16)]
            spans = [box[2] - box[0] for box in widths]
            self.assertEqual(sheet.size, (256, 256))
            self.assertGreater(spans[0], 2 * spans[4])
            self.assertEqual(spans[0], spans[8])

    def test_a_straightened_gun_takes_its_port_with_it(self):
        import numpy as np
        from tools.itemkit.test_firearm_lean import StraightenTests, gun, rolled
        self.assertLessEqual({*fx.STRAIGHTEN, *fx.STANDIN_PARTS}, set(fx.GUNS))
        vertices, faces = gun(); text = StraightenTests().model(rolled(vertices, 3.8), faces)
        done, port, turned = fx.straightened(text, (.022, .125, -.05))
        self.assertLess(turned['after']['leanDegrees'], .3); self.assertNotEqual(done, text)
        pivot = np.array(turned['pivot']); expected = np.array(turned['matrix']) @ (np.array([.022, .125, -.05]) - pivot) + pivot
        np.testing.assert_allclose(port, expected, atol=1e-5); self.assertGreater(abs(port[0] - .022), .004)

    def test_every_shipped_gun_has_a_port_and_a_shipped_part(self):
        self.assertEqual(sorted(fx.GUNS), sorted(fx.PORTS))
        for part, stem in fx.GUNS.values():
            self.assertTrue((fx.REPO / 'srn_weapon' / part).is_file(), part)
            self.assertIn(stem, fx.HIT_TIMES)

    def test_every_gun_goes_quiet_in_each_stance_the_body_takes(self):
        """The Roomsweeper had no clip for its own stance and would have gone on firing in it (review, 2026-12-25)."""
        body = (fx.REPO / 'srn_body/a_ba_custom.mdl').read_text(encoding='cp1252')
        played = {m.rsplit('_', 1)[0] for m in re.findall(r'(?m)^newanim ((?:ready|reload|throw)_\S+)', body)}; self.assertIn('ready_psg', played); self.assertLessEqual(played, set(fx.QUIET_STEMS))
        for path in sorted((fx.REPO / 'srn_weapon').glob('w*.mdl')):
            names = set(re.findall(rb'(?:fire|ready)_[a-z]+_[a-z]{2}l?(?=\0)', data)) if b'srn_flash' in (data := path.read_bytes()) else ()
            for stem in ('rfl', 'sg', 'pst', 'smg', 'psg'):
                if f'fire_{stem}_hm'.encode() in names: self.assertLessEqual({f'ready_{stem}_{slot}'.encode() for slot in fx.slots()}, names, f'{path.name} {stem}')

    def test_no_gun_built_in_code_gets_its_old_mesh_back(self):
        """The Colt and the AK-98 were still listed after their replacement; `--ship` writes every listed gun (review, 2026-12-24)."""
        from tools.itemkit import procgun, traced_pistols
        built = {f'{procgun.resref(part)}.mdl' for d in traced_pistols.GUNS.values() for part in (d['part'], *d.get('also', ()))}
        self.assertIn('wbwsl_b_052.mdl', built); self.assertFalse(built & {part for part, _ in fx.GUNS.values()})

    def test_shipping_puts_the_pump_guns_clips_back(self):
        """A build's own shotgun clips are the AK-98's; shipped as they are, they would undo `pump_clips` (review, 2026-12-24)."""
        from tools.itemkit import pump_clips
        shipped = (fx.REPO / 'srn_body/a_ba_custom.mdl').read_bytes().decode('cp1252'); test = 'newanim srp_still a_ba_custom\n  length 1\ndoneanim srp_still a_ba_custom\n'
        built = re.sub(r'(?ms)^newanim (?:fire|ready)_psg_\S+ a_ba_custom\n.*?^doneanim \S+ a_ba_custom\n', '', shipped).replace('donemodel a_ba_custom', test + 'donemodel a_ba_custom')
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder); hak, repo = folder / 'build/stage-hak', folder / 'repo'; hak.mkdir(parents=True); (repo / 'srn_body').mkdir(parents=True); (repo / 'srn_weapon').mkdir()
            (hak / 'a_ba_custom.mdl').write_bytes(built.encode('cp1252')); (hak / 'a_ba_non_combat.mdl').write_bytes(b'overlay'); (hak / f'{fx.CASING_SHEET}.tga').write_bytes(b'sheet')
            slot, body = next(pump_clips.slots()); (repo / f'srn_body/{body}.mdl').write_bytes((fx.REPO / f'srn_body/{body}.mdl').read_bytes())
            with mock.patch.object(pump_clips, 'slots', lambda: [(slot, body)]): fx.ship(folder / 'build', repo)      # one body: all fifteen are in test_pump_clips
            names = re.findall(r'(?m)^newanim (\S+)', (repo / 'srn_body/a_ba_custom.mdl').read_text(encoding='cp1252'))
        self.assertIn(f'fire_psg_{slot}', names); self.assertIn(f'ready_psg_{slot}', names); self.assertNotIn('srp_still', names)

    def test_shipping_drops_only_the_pilot_clips(self):
        clip = 'newanim {0} a_ba_custom\n  length 1\ndoneanim {0} a_ba_custom\n'
        text = 'x\n' + clip.format('fire_rfl_hm') + clip.format('srp_xbowr_still') + clip.format('fire_rfla_hm') + 'donemodel a_ba_custom\n'
        kept = fx.TEST_CLIP.sub('', text)
        self.assertEqual(re.findall(r'(?m)^newanim (\S+)', kept), ['fire_rfl_hm', 'fire_rfla_hm'])

    def test_the_ak_part_also_plays_the_smg_clips_sr_maps_for_base_6(self):
        plain = {code for code, _, _ in fx.effect_clips('fire_rfl')}
        ak = {code: times for code, times, _ in fx.effect_clips('fire_rfl', root='wbwxh_t_015')}
        self.assertEqual(set(ak) - plain, {'fire_smgs', 'fire_smgb', 'fire_smgt'})
        self.assertEqual([len(ak[c]) for c in ('fire_smgs', 'fire_smgb', 'fire_smgt')], [1, 3, 10])
        self.assertEqual(tuple(ak['fire_smgb']), pilot.BURSTS['fire_smgb']['kicks'])

    def test_a_gun_with_clips_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'Unexpected gun shape'):
            fx.tagged_gun(GUN.replace('donemodel', 'newanim old wbwsl_b_051\ndoneanim old wbwsl_b_051\ndonemodel'), 'fire_pst', 'stock')


class NoProjectile(unittest.TestCase):
    def test_srn_noprj_draws_nothing(self):
        """ammunitiontypes.2da firearm rows point Model here so no bullet or bolt flies (handoff, 2026-12-01)."""
        text = (Path(__file__).resolve().parents[2] / 'srn_weapon' / 'srn_noprj.mdl').read_text(encoding='ascii')
        self.assertRegex(text, r'(?m)^newmodel srn_noprj\s*$')
        self.assertEqual(re.findall(r'(?m)^\s*node (\w+)', text), ['dummy'])

if __name__ == '__main__':
    unittest.main()
