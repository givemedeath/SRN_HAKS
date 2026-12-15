"""The shared review session: its scripts, item table, merged base-item table and resume rule (no client is started)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools.headkit.common import pin
from tools.itemkit import review_session as R
from tools.itemkit.fixture import SHOTS, entry_script, shot_script

TABLE = ('2DA V2.0\n\n     label  MaxRange  ItemClass\n'
         '6    xbow   {xbow}  WBwXh\n22   dagger 100  WSwDg\n61   sling  {sling}  {klass}\n')


class ScriptTests(unittest.TestCase):
    def test_the_session_script_reads_the_item_and_its_carry_at_run_time(self):
        text = R.session_script('right', 'sr_it_prior')
        self.assertNotIn('ITEM_RESREF', text); self.assertNotIn('@', text.replace('"@"', ''))
        self.assertIn('GetItemPossessedBy(t,GetLocalString(GetModule(),"ITK_ITEM"))', text)
        for number in range(len(R.CARRIES)): self.assertIn(f'if(GetLocalInt(GetModule(),"ITK_CARRY")=={number}) {{', text)
        self.assertEqual(len(R.PLAN_LINE.findall(text)), len(R.SESSION_SHOTS) * len(R.CARRIES))
        self.assertLess(len(R.SESSION_SHOTS) * 3, len(SHOTS))                                  # a third of a fixture's shots, or fewer
        self.assertEqual(text.count('"firing",n,'), len(R.CARRIES)); self.assertIn(',6,5.0));', text)   # one long hold a carry
        self.assertIn('if(n==4 || n==10) ItkAmmo(t);', text); self.assertIn('ItkClip(male,fire); ItkClip(female,fire);', text)
        self.assertIn('SetLocalInt(female,"STEP",36);', text); self.assertIn('if(n==13) ItkPark(t);', text)
        self.assertIn('SetCameraFacing(ItkFacing(t,check,facing),', text); self.assertIn('check!="firing"', text)
        self.assertEqual(text.count('ItkStart(0);'), 1); self.assertEqual(text.count('DelayCommand(4.0,ItkWatch(pc));'), 1)   # the routine does not call itself
        self.assertIn('  ItkStart(0);\n}', text); self.assertIn('ExecuteScript("sr_it_prior",GetModule());', text)
        self.assertEqual(text.count('void ItkDone()'), 1); self.assertIn('WriteTimestampedLogEntry("ITEMKIT_SESSION done")', text)
        self.assertLess(text.index('void ItkStart(int index)'), text.index('void ItkDone()'))     # declared before its first use
        self.assertIn('INVENTORY_SLOT_LEFTHAND));', R.session_script('left'))

    def test_each_actor_is_given_a_stack_so_a_thrown_weapon_lasts_through_its_attacks(self):
        self.assertIn('item=CreateItemOnObject(r,actor,99);', R.ENTRY)
        self.assertNotIn('CreateItemOnObject(r,actor);', R.session_script('right', 'sr_it_prior'))

    def test_the_heartbeat_follows_the_current_item(self):
        script = 'void main(){ object blade=GetItemPossessedBy(OBJECT_SELF,"sr_cougar"); }'
        self.assertEqual(R.session_heartbeat(script), 'void main(){ object blade=GetItemPossessedBy(OBJECT_SELF,GetLocalString(GetModule(),"ITK_ITEM")); }')
        with self.assertRaises(ValueError): R.session_heartbeat('void main(){}')

    def test_the_item_table_numbers_the_carries_and_names_the_firing_clip(self):
        table = R.items_table([{'item': 'sr_a', 'carry': 'hip', 'fire': 'fire_pst'}, {'item': 'sr_b', 'carry': 'shoulder', 'fire': ''}]).decode('ascii')
        self.assertEqual(table, '2DA V2.0\n\n   Item  Carry  Fire\n0  sr_a  0  fire_pst\n1  sr_b  1  ****\n')

    def test_the_session_shots_leave_the_two_bodies_apart_and_fit_the_item_time(self):
        # The female's step s falls in the male's step s + 40 - offset: no step of his may be shot then.
        male = {row[0] for row in R.SESSION_SHOTS}; shift = 40 - R.SESSION_OFFSET
        self.assertFalse(male & {step + shift for step in male})
        self.assertEqual(max(male) + shift + 1, R.SESSION_STEPS)
        self.assertEqual(R.SESSION_SHOTS[-1][2], R.FIRE_CHECK)

    def test_a_fixture_shot_keeps_its_line_and_a_row_may_hold_longer(self):
        # Built fixtures are told apart by these lines: a row without its own hold must be written as it always was.
        self.assertIn('  if(n==1) DelayCommand(1.3,ItkTry(pc,t,base+0,"front-rear-sides",n,270.0,3.2,80.0,1.00));', shot_script())
        with self.assertRaisesRegex(ValueError, 'holds inside its own step'): shot_script(((1, 2.0, 'idle', 0, 2, 80, 1, 4.5),), checks=('idle',))
        with self.assertRaisesRegex(ValueError, 'every melee client check'): shot_script(R.SESSION_SHOTS)

    def test_a_fixture_entry_script_names_its_item_hand_and_carry(self):
        # fixture_item reads these from a built module; the same expressions on the script the fixture stage writes.
        for carry in R.CARRIES:
            entry = entry_script('sr_gun_7', carry=carry)
            found = [name for name in R.CARRIES if all(line in entry for line in R.PLAN_LINE.findall(R.shot_script(R.SHOT_CARRY[name], 'right')))]
            self.assertEqual(found, [carry])


class BaseItemTests(unittest.TestCase):
    def test_each_carrier_row_comes_from_the_packages_that_use_it(self):
        pistol_a = TABLE.format(xbow=20, sling=76, klass='WBwSl').encode(); pistol_b = TABLE.format(xbow=20, sling=77, klass='WBwSl').encode()
        rifle = TABLE.format(xbow=100, sling=65, klass='WBwSl').encode()
        merged = R.merged_baseitems([(61, pistol_a), (61, pistol_b), (6, rifle)]).decode('latin-1')
        rows = {line.split()[0]: line.split() for line in merged.splitlines()[3:]}
        self.assertEqual((rows['61'][2], rows['6'][2], rows['22'][2]), ('77', '100', '100'))

    def test_packages_that_disagree_on_a_row_are_refused(self):
        one = TABLE.format(xbow=20, sling=76, klass='WBwSl').encode(); other = TABLE.format(xbow=20, sling=77, klass='WOther').encode()
        with self.assertRaisesRegex(ValueError, 'disagree on base-item row 61'): R.merged_baseitems([(61, one), (61, other)])
        with self.assertRaisesRegex(ValueError, 'different rows or columns'): R.merged_baseitems([(61, one), (61, one + b'70 new 1 X\n')])


class BuildTests(unittest.TestCase):
    def test_a_blueprint_is_carried_on_its_base_item_and_tagged_with_its_resref(self):
        parsed = {'Tag': 'sr_a', 'BaseItem': 61}; row = {'item': 'sr_a', 'resources': {}}
        with mock.patch('tools.combat_release_manifest.parse_gff', side_effect=lambda body: parsed):
            self.assertEqual(R.carrier(row, {('sr_a', 2025): b'uti'}), 61)
            self.assertEqual(R.carrier({'item': 'sr_a', 'resources': {('sr_a', 2025): b'uti'}}, {}), 61)     # from the module
            parsed['Tag'] = 'SR_OTHER'
            with self.assertRaisesRegex(ValueError, 'is not its resref'): R.carrier(row, {('sr_a', 2025): b'uti'})
            with self.assertRaisesRegex(ValueError, 'No blueprint sr_a'): R.carrier(row, {})

    def test_two_guns_planned_onto_one_part_number_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); items = {}; archives = {}
            for name in ('a', 'b'):
                hak = root/f'{name}.hak'; hak.write_bytes(name.encode()); bound = pin(hak)
                items[name] = {'item': f'sr_{name}', 'slot': 'right', 'carry': 'hip', 'previous': '', 'hak': name, 'haks': {name: bound},
                               'resources': {}, 'module': bound, 'fixture': bound}
                archives[bound['path']] = {('wbwsl_b_014', 2002): name.encode(), ('wbwsl_m_011', 2002): b'hidden'}
            with mock.patch.object(R, 'fixture_item', side_effect=lambda name: dict(items[name])),                  mock.patch.object(R, 'read_erf', side_effect=lambda path: archives[path]), mock.patch.object(R, 'carrier', return_value=61),                  mock.patch.object(R, 'Tools'), mock.patch.object(R, 'assemble', return_value='built'):
                with self.assertRaisesRegex(ValueError, 'different resources named wbwsl_b_014'): R.build(root/'session', ['a', 'b'], root)
                self.assertFalse((root/'session').exists())
                for archive in archives.values(): archive[('wbwsl_b_014', 2002)] = b'same'
                self.assertEqual(R.build(root/'session', ['a', 'b'], root), 'built')

    def test_a_build_that_fails_after_its_checks_leaves_no_session_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); hak = root/'own.hak'; hak.write_bytes(b'hak'); bound = pin(hak)
            item = {'item': 'sr_a', 'slot': 'right', 'carry': 'hip', 'previous': '', 'hak': 'own', 'haks': {'own': bound},
                    'resources': {}, 'module': bound, 'fixture': bound}
            with mock.patch.object(R, 'fixture_item', return_value=item), mock.patch.object(R, 'read_erf', return_value={}), \
                 mock.patch.object(R, 'carrier', return_value=61), mock.patch.object(R, 'Tools'), \
                 mock.patch.object(R, 'assemble', side_effect=ValueError('script_comp failed')):
                with self.assertRaisesRegex(ValueError, 'script_comp failed'): R.build(root/'session', [root], root)
                self.assertFalse((root/'session').exists())
                (root/'odd').mkdir(); (root/'odd'/'a_name_longer_than_sixteen.mdl').write_bytes(b'x')
                with self.assertRaisesRegex(ValueError, 'Not resource file names'): R.build(root/'session', [root], root, resources=root/'odd')
            with mock.patch('tools.armorkit.client.running', return_value=[]):
                with self.assertRaisesRegex(ValueError, 'burst must end inside a shot'): R.capture(root, root, root, frames=5, gap=.6)


class ResumeTests(unittest.TestCase):
    def test_a_session_whose_items_are_all_captured_starts_no_client(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); session = root/'session'; user = session/'userdir'; (user/'override').mkdir(parents=True)
            module = user/'itk.mod'; module.write_bytes(b'mod'); fixture = root/'fixture.json'; fixture.write_bytes(b'{}')
            record = {'module': pin(module), 'haks': [], 'userDirectory': str(user),
                      'schemaVersion': 2, 'items': [{'item': name, 'carry': 'hip', 'fire': 'fire_pst', 'fixture': pin(fixture)} for name in ('sr_a', 'sr_b')]}
            (session/'session.json').write_text(json.dumps(record), encoding='utf-8'); captures = root/'captures'
            for name in ('sr_a', 'sr_b'):
                (captures/name).mkdir(parents=True); (captures/name/'capture.json').write_text(json.dumps({'finished': name == 'sr_a'}), encoding='utf-8')
            tables = []
            def start(*_):
                tables.append((user/'override'/'itk_items.2da').read_bytes()); raise AssertionError('no client')
            with mock.patch('tools.armorkit.client.start', side_effect=start), \
                 mock.patch('tools.armorkit.client.running', return_value=[]):
                self.assertEqual(R.capture(session, captures, root, only=['sr_a']), {'captured': [], 'alreadyCaptured': ['sr_a'], 'unfinished': []})
                with self.assertRaisesRegex(ValueError, 'Not in this session'): R.capture(session, captures, root, only=['sr_c'])
                with self.assertRaisesRegex(ValueError, 'Name the items'): R.capture(session, captures, root, again=True)
                with self.assertRaisesRegex(AssertionError, 'no client'): R.capture(session, captures, root, only=['sr_a'], again=True)
                with self.assertRaisesRegex(AssertionError, 'no client'): R.capture(session, captures, root)
            # the unfinished item alone was put in the table, and the toggle did not outlive the failed start
            self.assertEqual(tables[-1], R.items_table([{'item': 'sr_b', 'carry': 'hip', 'fire': 'fire_pst'}]))
            self.assertEqual((user/'override'/'itk_items.2da').read_bytes(), R.items_table(record['items']))   # every item again afterwards
            self.assertFalse((user/'override'/'itk_shots.2da').exists())


class FlashTests(unittest.TestCase):
    def test_the_brightest_picture_of_a_burst_is_the_sheet_frame(self):
        from PIL import Image
        dark = Image.new('RGB', (640, 360), (40, 40, 40)); lit = dark.copy(); lit.paste((255, 250, 200), (100, 80, 120, 95))
        faint = dark.copy(); faint.paste((255, 250, 200), (100, 80, 104, 84)); pictures = iter([dark, dark, faint, lit, dark] + [dark] * 500)
        client = mock.Mock(); client.grab.side_effect = lambda pid: next(pictures); saved = {}
        client.save.side_effect = lambda image, path: saved.__setitem__(Path(path).name, image)
        client.log_lines.return_value = ['ITEMKIT_SHOT shot=4 target=sr_it_male check=firing step=12 valid=1']
        row = {'shot': 4, 'target': 'sr_it_male', 'check': 'firing', 'step': 12, 'valid': True}
        clock = iter(range(10 ** 6))
        with mock.patch.object(R.time, 'monotonic', side_effect=lambda: next(clock) * .1):
            shot = R.fire_burst(client, mock.Mock(pid=1), 'user', 'folder', row, previous_read=0.0)
        self.assertNotIn('rejected', shot); self.assertGreater(shot['flash'], 0); self.assertGreaterEqual(shot['pictures'], 5)
        self.assertEqual(shot['captures'], ['human-male-firing-04-0.png', 'human-male-firing-04-1.png', 'human-male-firing-04-2.png'])
        self.assertIs(saved['human-male-firing-04-1.png'], lit); self.assertIs(saved['human-male-firing-04-0.png'], faint)
        self.assertEqual((shot['flash'], shot['longestGap']), (300, .1))

    def test_a_burst_without_flash_keeps_the_pictures_that_moved_most(self):
        from PIL import Image
        still = Image.new('RGB', (640, 360), (40, 40, 40)); thrown = still.copy(); thrown.paste((200, 120, 60), (200, 100, 360, 220))
        half = still.copy(); half.paste((200, 120, 60), (200, 100, 260, 140)); pictures = iter([still, still, half, thrown, still] + [still] * 500)
        client = mock.Mock(); client.grab.side_effect = lambda pid: next(pictures); saved = {}
        client.save.side_effect = lambda image, path: saved.__setitem__(Path(path).name, image)
        client.log_lines.return_value = ['ITEMKIT_SHOT shot=4 target=sr_it_male check=firing step=12 valid=1']
        row = {'shot': 4, 'target': 'sr_it_male', 'check': 'firing', 'step': 12, 'valid': True}
        clock = iter(range(10 ** 6))
        with mock.patch.object(R.time, 'monotonic', side_effect=lambda: next(clock) * .1):
            shot = R.fire_burst(client, mock.Mock(pid=1), 'user', 'folder', row, previous_read=0.0, fires=False)
        self.assertLess(shot['flash'], R.FLASH_MIN); self.assertGreater(shot['motion'], 0)
        self.assertIs(saved['human-male-firing-04-1.png'], thrown); self.assertIs(saved['human-male-firing-04-0.png'], half)
        # a gun keeps its brightest frames however small its flash: the burst is never refiled by motion
        pictures = iter([still, still, half, thrown, still] + [still] * 500); clock = iter(range(10 ** 6)); saved.clear()
        with mock.patch.object(R.time, 'monotonic', side_effect=lambda: next(clock) * .1):
            gun = R.fire_burst(client, mock.Mock(pid=1), 'user', 'folder', row, previous_read=0.0)
        self.assertNotIn('motion', gun)
        self.assertIs(saved['human-male-firing-04-1.png'], still)    # all equally dark: the earliest picture, not the throw
        self.assertNotIn(thrown, saved.values())                       # the most-moved picture is not chosen for a gun

    def test_a_flash_in_the_first_picture_counts_and_a_stalled_burst_is_rejected(self):
        from PIL import Image
        dark = Image.new('RGB', (640, 360), (40, 40, 40)); lit = dark.copy(); lit.paste((255, 250, 200), (100, 80, 120, 95))
        row = {'shot': 4, 'target': 'sr_it_male', 'check': 'firing', 'step': 12, 'valid': True}
        def burst(pictures, times):
            client = mock.Mock(); feed = iter(pictures + [dark] * 500); client.grab.side_effect = lambda pid: next(feed)
            client.log_lines.return_value = ['ITEMKIT_SHOT shot=4 target=sr_it_male check=firing step=12 valid=1']
            clock = iter(times)
            with mock.patch.object(R.time, 'monotonic', side_effect=lambda: next(clock)):
                return R.fire_burst(client, mock.Mock(pid=1), 'user', 'folder', row, previous_read=0.0)
        first = burst([lit], [n * .1 for n in range(200)])
        self.assertEqual((first['flash'], first.get('rejected')), (300, None))
        # two pictures two seconds apart: whatever happened between them was not seen
        stalled = burst([dark], [0.0, 0.1, 2.1, 4.7, 4.8, 4.9])
        self.assertEqual((stalled['pictures'], stalled['rejected']), (3, 'burst stalled'))

    def test_a_refused_grab_costs_a_picture_and_not_the_run(self):
        from PIL import Image
        dark = Image.new('RGB', (640, 360), (40, 40, 40)); feed = iter([dark, OSError('screen grab failed')] + [dark] * 500)
        def grab(pid):
            picture = next(feed)
            if isinstance(picture, OSError): raise picture
            return picture
        client = mock.Mock(); client.grab.side_effect = grab; written = []
        row = {'shot': 4, 'target': 'sr_it_male', 'check': 'firing', 'step': 12, 'valid': True}; line = ['ITEMKIT_SHOT shot=4 target=sr_it_male check=firing step=12 valid=1']
        clock = iter(range(10 ** 6))
        with mock.patch.object(R.time, 'monotonic', side_effect=lambda: next(clock) * .1), mock.patch.object(R.time, 'sleep'):
            shot = R.fire_burst(client, mock.Mock(pid=1), 'user', 'folder', row, previous_read=0.0, log=lambda: line,
                                save=lambda image, path: written.append(Path(path).name))
        self.assertEqual((shot['refused'], shot.get('rejected'), written), (1, None, shot['captures']))      # read and written the caller's way
        client.log_lines.assert_not_called(); client.save.assert_not_called()
        # a still shot whose grab is refused is lost by itself
        client.grab.side_effect = OSError('screen grab failed')
        with mock.patch.object(R.cc.time, 'sleep'):
            still = R.cc.file_shots(client, mock.Mock(pid=1), 'user', 'folder', [{**row, 'check': 'idle'}], 0.0, log=lambda: line, save=written.append)
        self.assertEqual((still[0]['rejected'], still[0]['captures']), ('screen grab failed', []))

    def test_pictures_are_written_on_a_thread_of_their_own_and_a_failed_write_is_raised(self):
        import threading
        held = threading.Event(); done = []
        def save(image, path):
            held.wait(5); done.append(path)
            if image == 'bad': raise OSError('disk')
        writer = R.cc.Writer(save)
        try:
            writer('a', 'one.png'); writer('b', 'two.png'); self.assertEqual(done, [])        # handed over, not waited for
            held.set(); self.assertGreaterEqual(writer.wait(), 0); self.assertEqual(done, ['one.png', 'two.png'])
            writer('bad', 'three.png')
            with self.assertRaisesRegex(OSError, 'disk'): writer.wait()
        finally:
            held.set(); writer.close()


if __name__ == '__main__':
    unittest.main()
