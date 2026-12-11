import unittest

from tools.itemkit import firearm_clip_coverage as coverage
from tools.itemkit import firearm_fx_pilot as fx


def gun(root, clips, emitters=True):
    """A decompiled gun: an emitter node (unless not `emitters`) and {clip name: detonate times}."""
    text = f'newmodel {root}\nbeginmodelgeom {root}\nnode dummy {root}\n  parent NULL\nendnode\n'
    if emitters:
        text += f'node emitter srn_flash01\n  parent {root}\nendnode\n'
    text += f'endmodelgeom {root}\n'
    for name, times in clips.items():
        events = ''.join(f'  event {t} detonate\n' for t in times)
        text += f'newanim {name} {root}\n  length 1\n{events}  node dummy {root}\n  endnode\ndoneanim {name} {root}\n'
    return text + f'donemodel {root}\n'


def full(codes):
    return {f'{code}_{slot}': coverage.expected_times(code) for code in codes for slot in fx.slots()}


class Coverage(unittest.TestCase):
    def setUp(self):
        codes = [code for codes in coverage.SR_CLASS_CLIPS.values() for code in codes]
        self.body = {f'{code}_{slot}' for code in codes for slot in fx.slots()}
        self.guns = {name: gun(name[:-4], {}, emitters=False)
                     for name in ('wbwxh_b_015.mdl', 'wbwxh_m_015.mdl', 'wbwsl_m_011.mdl', 'wbwsl_t_011.mdl')}
        self.guns['wbwsl_b_051.mdl'] = gun('wbwsl_b_051', full(coverage.SR_CLASS_CLIPS['pistol']))

    def rows(self, report, item):
        return {row['clip']: row for row in report['rows'] if row['item'] == item and row['status'] != 'no emitters'}

    def test_published_guns_play_their_class_clips(self):
        body = coverage.body_clips((coverage.REPO / 'srn_body/a_ba_custom.mdl').read_text(encoding='cp1252'))
        read = lambda part: (coverage.REPO / 'srn_weapon' / f'{part}.mdl').read_bytes()
        self.assertEqual(coverage.check_published(read, body), [])
        rifle = read('wbwxh_t_025')        # a rifle has none of the SMG clips
        problems = coverage.check_published(lambda part: rifle if part == 'wbwxh_t_027' else read(part), body)
        self.assertEqual(len(problems), 3)
        self.assertTrue(all(p.startswith('HK-227X: wbwxh_t_027 fire_smg') for p in problems), problems)

    def test_rifle_clips_alone_leave_the_base_6_smgs_red(self):
        self.guns['wbwxh_t_015.mdl'] = gun('wbwxh_t_015', full(coverage.SR_CLASS_CLIPS['rifle']))
        report = coverage.check(self.guns, self.body)
        self.assertFalse(report['ok'])
        self.assertTrue(all(row['ok'] for row in self.rows(report, 'AK-97').values()))
        uzi = self.rows(report, 'Uzi IV')
        self.assertEqual(set(uzi), {'fire_smgs', 'fire_smgb', 'fire_smgt'})
        self.assertTrue(all(not row['ok'] and row['status'].startswith('missing') for row in uzi.values()))

    def test_the_smg_clips_make_it_green(self):
        codes = [*coverage.SR_CLASS_CLIPS['rifle'], *coverage.SR_CLASS_CLIPS['stockedSmg']]
        self.guns['wbwxh_t_015.mdl'] = gun('wbwxh_t_015', full(codes))
        self.assertTrue(coverage.check(self.guns, self.body)['ok'])

    def test_wrong_detonate_count_is_red(self):
        clips = full([*coverage.SR_CLASS_CLIPS['rifle'], *coverage.SR_CLASS_CLIPS['stockedSmg']])
        clips['fire_smgt_hm'] = (.5,)
        self.guns['wbwxh_t_015.mdl'] = gun('wbwxh_t_015', clips)
        report = coverage.check(self.guns, self.body)
        self.assertFalse(report['ok'])
        self.assertIn('wrong detonate times', self.rows(report, 'HK-227X')['fire_smgt']['status'])

    def test_refreshed_gun_supplies_what_the_check_wants(self):
        text = gun('wbwxh_t_015', full(coverage.SR_CLASS_CLIPS['rifle']))
        refreshed, added = fx.refreshed_gun(text, 'fire_rfl')
        self.assertEqual(len([name for name in added if name.startswith('fire_smg')]), 45)
        self.guns['wbwxh_t_015.mdl'] = refreshed
        self.assertTrue(coverage.check(self.guns, self.body)['ok'])

    def test_an_ascii_part_with_windows_line_ends_is_read(self):
        import tempfile
        from pathlib import Path
        codes = [*coverage.SR_CLASS_CLIPS['rifle'], *coverage.SR_CLASS_CLIPS['stockedSmg']]
        with tempfile.TemporaryDirectory() as work:
            part = Path(work) / 'wbwxh_t_015.mdl'
            part.write_bytes(gun('wbwxh_t_015', full(codes)).replace(coverage.LF, coverage.CRLF).encode('cp1252'))
            self.guns['wbwxh_t_015.mdl'] = coverage.decompiled(part, Path(work))
        self.assertTrue(coverage.check(self.guns, self.body)['ok'])

    def test_a_missing_part_is_a_red_row_not_a_key_error(self):
        report = coverage.check(self.guns, self.body)
        self.assertFalse(report['ok'])
        absent = {(row['item'], row['part']) for row in report['rows'] if row['status'] == 'part not supplied'}
        self.assertIn(('Uzi IV', 'wbwxh_t_015.mdl'), absent)

    def test_a_failed_decompile_names_the_part(self):
        import tempfile
        from pathlib import Path
        import unittest.mock
        failed = unittest.mock.Mock(returncode=1, stderr='hash mismatch', stdout='')
        with tempfile.TemporaryDirectory() as work, \
                unittest.mock.patch.object(coverage.subprocess, 'run', return_value=failed):
            part = Path(work) / 'wbwxh_t_015.mdl'
            part.write_bytes(b'\0\0\0\0binary')
            with self.assertRaisesRegex(RuntimeError, 'wbwxh_t_015.mdl: hash mismatch'):
                coverage.decompiled(part, Path(work) / 'out')

    def test_parts_follow_the_base_item(self):
        self.assertEqual(coverage.part_names(6, (15, 15, 15)), ['wbwxh_b_015.mdl', 'wbwxh_m_015.mdl', 'wbwxh_t_015.mdl'])
        self.assertEqual(coverage.part_names(61, (51, 11, 11)), ['wbwsl_b_051.mdl', 'wbwsl_m_011.mdl', 'wbwsl_t_011.mdl'])


if __name__ == '__main__':
    unittest.main()
