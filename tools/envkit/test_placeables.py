"""A model's row is appended to the placeables table in the table's own layout, and no row there moves."""
import argparse
import contextlib
import io
import json
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from . import additions, catalog, convert, placeables

HEAD = '2DA V2.0\n\n      Label                    StrRef ModelName     LightColor LightOffsetX LightOffsetY LightOffsetZ SoundAppType ShadowSize BodyBag LowGore Reflection  Static \n'
TABLE = (HEAD + '0     Armoire                  5645   PLC_A01       ****       ****         ****         ****         13           1          0       ****    ****        1      \n'
         + '7     "[mdrn]Old Thing, Small" ****   old_thing     ****       ****         ****         ****         27           1          0       ****    ****        1      \n')


class PlaceableTests(unittest.TestCase):
    def test_rows_follow_the_last_row_column_for_column(self):
        text, rows = placeables.register(TABLE, [{'model': 'ek_a', 'label': 'Shop, Bin', 'sound': 28}, {'model': 'ek_b', 'label': 'Shop, Sign', 'sound': 27}])
        self.assertEqual(rows, {'ek_a': 8, 'ek_b': 9}); self.assertTrue(text.startswith(TABLE))  # nothing there moved
        old, first, second = text.rstrip('\n').split('\n')[-3:]
        self.assertEqual(first.split()[0], '8'); self.assertIn('"[envkit]Shop, Bin"', first)
        for column, value in (('****   old_thing', '****   ek_a'), ('27 ', '28 ')):
            self.assertEqual(old.index(column), first.index(value))  # the same columns as the row above
        self.assertEqual(placeables.TOKEN.findall(second)[1:], ['"[envkit]Shop, Sign"', '****', 'ek_b', '****', '****', '****', '****', '27', '1', '0', '****', '****', '1'])
        self.assertEqual(len(first), len(old)); self.assertTrue(text.endswith('\n'))

    def test_a_label_too_long_for_its_column_pushes_the_row_on_instead_of_running_into_the_next_value(self):
        text, _ = placeables.register(TABLE, [{'model': 'ek_a', 'label': 'A Label Much Longer Than The Column It Sits In', 'sound': 28}])
        self.assertEqual(len(placeables.TOKEN.findall(text.rstrip('\n').split('\n')[-1])), len(placeables.COLUMNS) + 1)

    def test_a_model_already_in_the_table_or_a_bad_entry_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'already names old_thing'):
            placeables.register(TABLE, [{'model': 'old_thing', 'label': 'Again', 'sound': 28}])
        with self.assertRaisesRegex(ValueError, 'already names ek_a'):
            placeables.register(TABLE, [{'model': 'ek_a', 'label': 'One', 'sound': 28}, {'model': 'ek_a', 'label': 'Two', 'sound': 28}])
        with self.assertRaisesRegex(ValueError, 'lowercase resref'):
            placeables.register(TABLE, [{'model': 'EK_A', 'label': 'One', 'sound': 28}])
        with self.assertRaisesRegex(ValueError, 'label and a sound'):
            placeables.register(TABLE, [{'model': 'ek_a', 'label': 'Say "hi"', 'sound': 28}])
        with self.assertRaisesRegex(ValueError, 'Unexpected placeables table'):
            placeables.register('not a table\n\nx\n', [{'model': 'ek_a', 'label': 'One', 'sound': 28}])

    def test_the_rows_already_there_are_found_by_model_so_a_placed_model_can_be_converted_again(self):
        self.assertEqual(placeables.rows(TABLE), {'plc_a01': 0, 'old_thing': 7})
        text, made = placeables.register(TABLE, [{'model': 'old_thing', 'label': 'Under Test', 'sound': None}], again=True)  # a fixture's own row
        self.assertEqual(made, {'old_thing': 8}); self.assertEqual(placeables.TOKEN.findall(text.rstrip('\n').split('\n')[-1])[8], '****')
        self.assertEqual(placeables.rows(text)['old_thing'], 7)  # the first row is the model's own

    def test_the_tables_own_line_ends_are_kept(self):
        text, _ = placeables.register(TABLE.replace('\n', '\r\n'), [{'model': 'ek_a', 'label': 'Shop, Bin', 'sound': 28}])
        self.assertNotIn('\n', text.replace('\r\n', '')); self.assertTrue(text.endswith('\r\n'))


    def test_a_light_fills_the_rows_light_columns_and_a_row_already_there_takes_a_new_light(self):
        light = {'colour': 3, 'at': [0, 0.5, 4.2]}
        text, made = placeables.register(TABLE, [{'model': 'ek_a', 'label': 'Yard, Lamp', 'sound': 28, 'light': light}])
        self.assertEqual(placeables.TOKEN.findall(text.rstrip('\n').split('\n')[-1])[4:8], ['3', '0.0000', '0.5000', '4.2000'])
        again = placeables.lights(text, {'ek_a': None, 'old_thing': {'colour': 6, 'at': [1, 2, 3]}})
        before, last = again.rstrip('\n').split('\n')[-2:]
        self.assertEqual(placeables.TOKEN.findall(last)[4:8], ['****'] * 4)
        self.assertEqual(placeables.TOKEN.findall(before)[4:8], ['6', '1.0000', '2.0000', '3.0000'])
        self.assertEqual(again.split('\n')[:4], text.split('\n')[:4])  # rows not named are left as they were
        self.assertEqual(placeables.lights(text, {'ek_a': light}), text)
        self.assertTrue(placeables.lights(text.replace('\n', '\r\n'), {'ek_a': None}).endswith('\r\n'))
        with self.assertRaisesRegex(ValueError, 'no row to light: ek_z'):
            placeables.lights(text, {'ek_z': light})
        for bad in ({'colour': 3}, {'colour': '3', 'at': [0, 0, 1]}, {'colour': 300, 'at': [0, 0, 1]}, {'colour': 32, 'at': [0, 0, 1]}, {'colour': 0, 'at': [0, 0, 1]}, {'colour': 3, 'at': [0, 1]}):
            with self.assertRaisesRegex(ValueError, 'A light is'):
                placeables.light_values(bad)
        # The rows are the stock table's only while no pack here ships its own lightcolor.2da (review, 2026-11-14).
        repo = Path(__file__).resolve().parents[2]
        found = [str(path) for path in repo.glob('srn_*/**/*') if path.name.lower() == 'lightcolor.2da']  # the game reads names alike whatever the case
        self.assertEqual(found, [], 'A pack overrides lightcolor.2da: bound placeables.LIGHT_COLOURS by its rows')


class CommandTests(unittest.TestCase):
    def test_the_command_ships_a_models_files_and_enters_it_and_its_lights_in_the_catalog(self):
        with tempfile.TemporaryDirectory() as scratch:
            repo = Path(scratch); pack, dark, built = repo / 'props', repo / 'shared', repo / 'built' / 'ek_a'
            for folder in (pack, dark, built / 'compiled', built / 'source', repo / 'sets', repo / 'tables', repo / 'docs'):
                folder.mkdir(parents=True)
            given = lambda label: (repo / 'sets' / 'shop.json').write_text(json.dumps({'models': {'ek_a': {'source': 'models/a', 'height': 1.0, 'placeable': {'label': label, 'sound': 28}}}}),
                                                                           encoding='utf-8')
            given('Shop, Bin')
            (repo / 'tables' / 'placeables.2da').write_bytes(TABLE.encode('cp1252'))
            (built / 'compiled' / 'ek_a.mdl').write_bytes(b'compiled')
            files = {name: name.encode() for name in ('ek_a.mtr', 'ek_a.pwk', 'ek_a_i.dds', 'ek_a_o.mtr', 'ek_a_o.dds', 'ek_a_h.mtr', 'ek_a_s.dds', 'ek_a_w.dds', convert.HALO_OUT + '.mtr')}
            for name, content in files.items():
                (built / 'source' / name).write_bytes(content)
            listed = repo / 'docs' / 'catalog.json'
            catalog.save(listed, {'schemaVersion': 1, 'kind': catalog.KIND, 'placeables': [], 'tileGroups': [],
                                  'baseline': {'placeables': {'table': 'tables/placeables.2da', 'lastImportedRow': 7}, 'tilesets': {}}})

            def run(provenance=None, into='props'):
                with contextlib.redirect_stdout(io.StringIO()) as said:
                    additions.command_placeables(argparse.Namespace(models=str(repo / 'sets' / 'shop.json'), built=str(repo / 'built'), repo=str(repo), pack=into, dark_pack='shared',
                                                                    table='tables/placeables.2da', catalog='docs/catalog.json', provenance=provenance, model=[]))
                return json.loads(said.getvalue())
            with self.assertRaisesRegex(ValueError, 'name its PROVENANCE.md section'):
                run()
            given('Shop \u2192 Bin')  # an arrow the game's code page lacks
            with self.assertRaisesRegex(ValueError, 'code page lacks'):
                run('Shop props')
            given('Shop, Bin')
            with mock.patch.object(additions, 'PACK_ROOM', 10), self.assertRaisesRegex(ValueError, 'not built past 2 GiB'):  # a pack with no room left: srn_placeable, 2026-11-24
                run('Shop props')
            self.assertEqual(list(pack.iterdir()), [])  # each refused before anything was copied
            given('Shop, Bin'); self.assertEqual(run('Shop props')['rows'], {'ek_a': 8})
            self.assertEqual(run()['rows'], {'ek_a': 8})  # converted again: the row stands
            with self.assertRaisesRegex(ValueError, 'ek_a \\(row 8\\) is in props in the catalog, not shared'):  # into another pack: it would be in two
                run(into='shared')
            self.assertFalse((dark / 'ek_a.mdl').exists()); self.assertEqual(catalog.load(listed)['placeables'][0]['pack'], 'props')
            entry, = catalog.load(listed)['placeables']
            self.assertEqual((entry['row'], entry['model'], entry['label'], entry['provenance']), (8, 'ek_a', '[envkit]Shop, Bin', 'Shop props'))
            self.assertEqual(entry['lights'], {'lit': 'ek_a', 'out': 'ek_a_o', 'glow': 'ek_a_i', 'halo': 'ek_a_h', 'dark': convert.HALO_OUT})
            # What was built is only read: the catalog once went to the last file the copying had named.
            self.assertEqual({path.name: path.read_bytes() for path in (built / 'source').iterdir()}, files)
            self.assertTrue((dark / (convert.HALO_OUT + '.mtr')).is_file()); self.assertFalse((pack / (convert.HALO_OUT + '.mtr')).exists())  # the shared dark halo has one home
            self.assertEqual((repo / 'tables' / 'placeables.2da').read_bytes().count(b'ek_a'), 1)  # one row, however often it is converted
            self.assertEqual((pack / 'ek_a.mdl').read_bytes(), b'compiled'); self.assertTrue((pack / 'ek_a_o.mtr').is_file())
            self.assertTrue((pack / 'ek_a_w.dds').is_file())  # its fence's wire picture, shipped with it
            lit = ('ek_a_i.dds', 'ek_a_o.mtr', 'ek_a_o.dds', 'ek_a_h.mtr', 'ek_a_w.dds')
            for name in lit:  # built again with no lit parts and no fence
                (built / 'source' / name).unlink()
            self.assertEqual(run()['removed'], ['ek_a_i.dds', 'ek_a_o.dds', 'ek_a_o.mtr', 'ek_a_h.mtr', 'ek_a_w.dds'])
            self.assertNotIn('lights', catalog.load(listed)['placeables'][0])
            # Its light files leave the pack with its lights, and its wire picture with its fence: a glow map left behind would read as a lit model.
            self.assertFalse(any((pack / name).exists() for name in lit)); self.assertTrue((pack / 'ek_a_s.dds').is_file())
            # A light is a node of the model, where the conversion measured it (`convert.placeable`), and the row names none.
            lamp = {'label': 'Shop, Bin', 'sound': 28, 'light': {'colour': 3, 'at': [0, 0.5, 2]}}
            (repo / 'sets' / 'shop.json').write_text(json.dumps({'models': {'ek_a': {'source': 'models/a', 'height': 1.0, 'placeable': lamp}}}), encoding='utf-8')
            for told in ({}, {'lightAt': [0.0, 0.5, 1.0]}, {'lightAt': [0.0, 0.5, 2.0]},  # converted before it had a light, with its light elsewhere, before lights were nodes,
                         {'lightAt': [0.0, 0.5, 2.0], 'lightNode': 'ek_a_l0'}, {'lightAt': [0.0, 0.5, 2.0], 'lightNode': 'ek_a_l0', 'lightColour': 1}):  # and in no colour or another (review of PR 275)
                (built / 'report.json').write_text(json.dumps(told), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, r'Convert these again \(envkit game\).*ek_a'):
                    run()
            self.assertNotIn(b'0.5000', (repo / 'tables' / 'placeables.2da').read_bytes())
            (built / 'report.json').write_text(json.dumps({'lightAt': [0.0, 0.5, 2.0], 'lightNode': 'ek_a_l0', 'lightColour': 3}), encoding='utf-8'); run()
            self.assertNotIn(b'0.5000', (repo / 'tables' / 'placeables.2da').read_bytes()); self.assertEqual(placeables.lit((repo / 'tables' / 'placeables.2da').read_bytes().decode('cp1252')), {})
            self.assertEqual(catalog.load(listed)['placeables'][0]['cast'], 'ek_a_l0')  # what a script switches by the model's animations
            # A light taken out of the game set since is still in the compiled model, which would ship casting it with no `cast` to say so (review of PR 275).
            (repo / 'sets' / 'shop.json').write_text(json.dumps({'models': {'ek_a': {'source': 'models/a', 'height': 1.0, 'placeable': {'label': 'Shop, Bin', 'sound': 28}}}}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, r'Convert these again \(envkit game\): they were converted with a light the game set no longer states: ek_a'):
                run()
            self.assertEqual(catalog.load(listed)['placeables'][0]['cast'], 'ek_a_l0')  # nothing was written
            # A sound follows the game set as a light does: a row once kept the sound it was registered with (the magic props, 2026-12-04).
            table = lambda: (repo / 'tables' / 'placeables.2da').read_bytes().decode('cp1252')
            self.assertEqual(placeables.sounds(table())['ek_a'], 28)
            set_as = lambda **more: (repo / 'sets' / 'shop.json').write_text(json.dumps({'models': {'ek_a': {'source': 'models/a', 'height': 1.0, 'placeable': {**lamp, 'sound': 18}, **more}}}), encoding='utf-8')
            set_as(); before = table(); run()
            self.assertEqual(placeables.sounds(table())['ek_a'], 18); self.assertEqual(len(table()), len(before))  # in its column, nothing else moved
            # A slab left a block is decided before it is registered: its note alone let the ritual circle through (2026-12-04).
            (built / 'report.json').write_text(json.dumps({'lightAt': [0.0, 0.5, 2.0], 'lightNode': 'ek_a_l0', 'lightColour': 3, 'blocksLow': 0.11}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'slabs on the ground.*ek_a'):
                run()
            set_as(underfoot=False); run()  # stated a block
            set_as(underfoot=True)  # stated walked across after converting: the collision file built is still the block
            with self.assertRaisesRegex(ValueError, r'Convert these again \(envkit game\).*differ on whether they are laid underfoot: ek_a'):
                run()
            (built / 'report.json').write_text(json.dumps({'lightAt': [0.0, 0.5, 2.0], 'lightNode': 'ek_a_l0', 'lightColour': 3, 'underfoot': True}), encoding='utf-8'); run()
            # All a set says of converting a model is held so, where the conversion recorded it (`convert.stated`).
            laid = {'source': 'models/a', 'height': 1.0, 'underfoot': True}
            (built / 'report.json').write_text(json.dumps({'lightAt': [0.0, 0.5, 2.0], 'lightNode': 'ek_a_l0', 'lightColour': 3, 'underfoot': True, 'set': convert.stated({**laid, 'placeable': lamp})}), encoding='utf-8'); run()
            self.assertEqual(convert.stated(laid), convert.stated({**laid, 'placeable': {'label': 'Other', 'sound': 17}}))  # its row's label and sound are no part of it
            (built / 'report.json').write_text(json.dumps({'lightAt': [0.0, 0.5, 2.0], 'lightNode': 'ek_a_l0', 'lightColour': 3, 'underfoot': True, 'set': convert.stated({**laid, 'height': 1.2})}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'their game set entry has changed since they were converted: ek_a'):
                run()
            (built / 'report.json').write_text(json.dumps({'lightAt': [0.0, 0.5, 2.0], 'lightNode': 'ek_a_l0', 'lightColour': 3, 'underfoot': True}), encoding='utf-8')
            set_as()  # and the other way: built to be walked across, its set no longer saying so
            with self.assertRaisesRegex(ValueError, 'differ on whether they are laid underfoot: ek_a'):
                run()

    def test_the_sounds_command_gives_rows_their_sets_sounds_without_a_built_model(self):
        with tempfile.TemporaryDirectory() as scratch:
            repo = Path(scratch); (repo / 'sets').mkdir(); (repo / 'tables').mkdir(); table = repo / 'tables' / 'placeables.2da'
            text, _ = placeables.register(TABLE, [{'model': 'ek_a', 'label': 'Shop, Bin', 'sound': 28}, {'model': 'ek_b', 'label': 'Shop, Rug', 'sound': 27}])
            table.write_bytes(text.encode('cp1252'))
            placed = lambda label, sound: {'source': 'models/x', 'height': 1.0, 'placeable': {'label': label, 'sound': sound}}
            (repo / 'sets' / 'shop.json').write_text(json.dumps({'models': {'ek_a': placed('Shop, Bin', 28), 'ek_b': placed('Shop, Rug', 24), 'ek_c': placed('Shop, New', 17)}}), encoding='utf-8')

            def run(*only):
                with contextlib.redirect_stdout(io.StringIO()) as said:
                    additions.command_sounds(argparse.Namespace(models=str(repo / 'sets' / 'shop.json'), repo=str(repo), table='tables/placeables.2da', model=list(only)))
                return json.loads(said.getvalue())['changed']
            self.assertEqual(run(), {'ek_b': [27, 24]})  # ek_a is right already and ek_c has no row yet
            after = table.read_bytes().decode('cp1252')
            self.assertEqual(placeables.sounds(after), {**placeables.sounds(text), 'ek_b': 24}); self.assertEqual(placeables.listed(after), placeables.listed(text))
            self.assertEqual(run(), {}); self.assertEqual(table.read_bytes().decode('cp1252'), after)
            with self.assertRaisesRegex(ValueError, 'no row yet.*ek_c'):
                run('ek_c')
            with self.assertRaisesRegex(ValueError, 'no placeable row: ek_z'):
                run('ek_z')

    def test_a_rows_sound_is_set_in_its_column_and_nothing_else_changes(self):
        text, _ = placeables.register(TABLE, [{'model': 'ek_a', 'label': 'Shop, Bin', 'sound': 28}, {'model': 'ek_b', 'label': 'Shop, Rug', 'sound': 27}])
        again = placeables.sounded(text, {'ek_b': 24, 'ek_a': None})
        self.assertEqual(placeables.sounds(again), {**placeables.sounds(text), 'ek_a': None, 'ek_b': 24})
        self.assertEqual([len(line) for line in again.split('\n')], [len(line) for line in text.split('\n')])
        self.assertEqual(placeables.sounded(text, {'ek_b': 27}), text); self.assertEqual(placeables.listed(again), placeables.listed(text))
        with self.assertRaisesRegex(ValueError, 'no row to give a sound: ek_z'):
            placeables.sounded(text, {'ek_z': 28})
        with self.assertRaisesRegex(ValueError, 'A sound is a row'):
            placeables.sounded(text, {'ek_a': '28'})


class WithdrawTests(unittest.TestCase):
    """A prop that was never published leaves the table, the catalog and the pack, and the rows after it move down."""
    def setUp(self):
        self.text, _ = placeables.register(TABLE, [{'model': f'ek_{letter}', 'label': f'Shop, {letter.upper()}', 'sound': 28} for letter in 'abc'])  # rows 8, 9, 10; TABLE is what others have

    def test_a_row_goes_and_the_rows_after_it_move_down_in_their_columns(self):
        text, row, moved = placeables.withdraw(self.text, 'ek_b', TABLE)
        self.assertEqual((row, moved, placeables.listed(text)['ek_c'], 'ek_b' in placeables.rows(text)), (9, {'ek_c': 9}, (9, '[envkit]Shop, C'), False))
        before, after = self.text.rstrip('\n').split('\n'), text.rstrip('\n').split('\n')
        self.assertEqual(after[:-1], before[:-2])  # every row before it as it was
        self.assertEqual(placeables.TOKEN.findall(after[-1])[1:], placeables.TOKEN.findall(before[-1])[1:])  # nothing of the moved row changes but its number
        self.assertEqual(after[-1].index('ek_c'), before[-1].index('ek_c')); self.assertEqual(len(after[-1]), len(before[-1]))
        self.assertEqual(placeables.withdraw(self.text, 'ek_c', TABLE)[1:], (10, {}))  # the last row: nothing moves
        self.assertTrue(placeables.withdraw(self.text.replace('\n', '\r\n'), 'ek_b', TABLE)[0].endswith('\r\n'))

    def test_a_published_row_is_never_taken_out_or_moved(self):
        with self.assertRaisesRegex(ValueError, 'old_thing has row 7 and the published table runs to 7'):
            placeables.withdraw(self.text, 'old_thing', TABLE)
        published, _ = placeables.register(TABLE, [{'model': 'ek_a', 'label': 'Shop, A', 'sound': 28}, {'model': 'ek_b', 'label': 'Shop, B', 'sound': 28}])
        with self.assertRaisesRegex(ValueError, 'ek_a has row 8 and the published table runs to 9'):  # others have ek_b at 9: it cannot move
            placeables.withdraw(self.text, 'ek_a', published)
        self.assertEqual(placeables.withdraw(self.text, 'ek_c', published)[1], 10)
        with self.assertRaisesRegex(ValueError, 'names no ek_z'):
            placeables.withdraw(self.text, 'ek_z', TABLE)
        # The stock table names some models in several rows: a published row that reuses an earlier model still counts.
        reused = TABLE + TABLE.rstrip('\n').split('\n')[-1].replace('7 ', '9 ', 1) + '\n'  # others have a row 9 naming old_thing again
        with self.assertRaisesRegex(ValueError, 'ek_a has row 8 and the published table runs to 9'):
            placeables.withdraw(self.text, 'ek_a', reused)

    def scratch(self, folder):
        repo = Path(folder); pack = repo / 'props'
        for one in (pack, repo / 'sets', repo / 'tables', repo / 'docs'):
            one.mkdir(parents=True)
        (repo / 'tables' / 'placeables.2da').write_bytes(self.text.encode('cp1252'))
        entry = lambda letter, row: {'row': row, 'model': f'ek_{letter}', 'label': f'[envkit]Shop, {letter.upper()}', 'pack': 'props', 'madeBy': 'envkit', 'source': 'sets/shop.json',
                                     'provenance': 'Shop props', 'added': '2026-12-04', 'blueprint': f'ek_{letter}', 'category': 215}
        catalog.save(repo / 'docs' / 'catalog.json', {'schemaVersion': 1, 'kind': catalog.KIND, 'placeables': [entry('a', 8), entry('b', 9), entry('c', 10)], 'tileGroups': [],
                                                      'baseline': {'placeables': {'table': 'tables/placeables.2da', 'lastImportedRow': 7}, 'tilesets': {}}})
        for name in ('ek_a.mdl', 'ek_a.utp', 'ek_b.mdl', 'ek_b.utp', 'ek_b.pwk', 'ek_b_n.dds', 'ek_b_o.mtr', 'ek_b_x.mdl', 'ek_b_x_n.dds', 'ek_bb.mdl', 'ek_c.mdl', 'ek_c.utp'):
            (pack / name).write_bytes(name.encode())
        self.given = lambda *letters: (repo / 'sets' / 'shop.json').write_text(json.dumps({'models': {
            f'ek_{letter}': {'source': f'models/{letter}', 'height': 1.0, 'placeable': {'label': f'Shop, {letter.upper()}', 'sound': 28, 'category': 215}} for letter in letters}}), encoding='utf-8')
        return repo, pack

    def test_the_command_takes_the_prop_out_of_table_catalog_and_pack_and_has_the_blueprints_written_again(self):
        with tempfile.TemporaryDirectory() as folder:
            repo, pack = self.scratch(folder)
            args = argparse.Namespace(models=str(repo / 'sets' / 'shop.json'), repo=str(repo), pack='props', table='tables/placeables.2da', catalog='docs/catalog.json',
                                      palette_pack='shelf', game=str(repo / 'game'), base='origin/main', model=['ek_b'])
            shown = mock.Mock(returncode=0, stdout=TABLE.encode('cp1252'), stderr=b'')
            self.given('a', 'c', 'b_x')
            with mock.patch.object(additions, '_run', return_value=shown), self.assertRaisesRegex(ValueError, 'game folder .* or the palette\'s pack \\(shelf\\) is missing'):
                additions.command_withdraw(args)  # asked before anything is written
            self.assertTrue((pack / 'ek_b.mdl').is_file()); (repo / 'game').mkdir(); (repo / 'shelf').mkdir()
            names = repo / 'docs' / 'tilesets' / 'city'; names.mkdir(parents=True); (names / 'names.json').write_text('{"placeables": {"blueprints": [{"resref": "ek_b"}]}}', encoding='utf-8')
            self.given('a', 'b', 'c', 'b_x')
            with mock.patch.object(additions, '_run', return_value=shown), mock.patch.object(additions, 'command_blueprints') as again, contextlib.redirect_stdout(io.StringIO()) as said:
                with self.assertRaisesRegex(ValueError, 'Take these out of the game set first.*ek_b'):
                    additions.command_withdraw(args)
                self.given('a', 'c', 'b_x'); additions.command_withdraw(args)
            again.assert_called_once_with(args)  # a moved row's blueprint names its row
            told = json.loads(said.getvalue())
            self.assertEqual((told['withdrawn'], told['removed']), ({'ek_b': 9}, ['ek_b.mdl', 'ek_b.pwk', 'ek_b.utp', 'ek_b_n.dds', 'ek_b_o.mtr']))
            self.assertEqual((told['stillListedIn'], told['publishedAt'].split()[0]), (['docs/tilesets/city/names.json'], 'origin/main'))  # for the reader to act on
            # ek_b_x is a model of the set in its own right and ek_bb another name: neither is ek_b's.
            self.assertEqual(sorted(path.name for path in pack.iterdir()), ['ek_a.mdl', 'ek_a.utp', 'ek_b_x.mdl', 'ek_b_x_n.dds', 'ek_bb.mdl', 'ek_c.mdl', 'ek_c.utp'])
            self.assertEqual([(entry['model'], entry['row']) for entry in catalog.load(repo / 'docs' / 'catalog.json')['placeables']], [('ek_a', 8), ('ek_c', 9)])
            self.assertEqual(placeables.rows((repo / 'tables' / 'placeables.2da').read_bytes().decode('cp1252')), {'plc_a01': 0, 'old_thing': 7, 'ek_a': 8, 'ek_c': 9})
            # The blueprints not written again: said with what finishes the job, since this command cannot be run again.
            self.given('a')
            with mock.patch.object(additions, '_run', return_value=shown), mock.patch.object(additions, 'command_blueprints', side_effect=ValueError('no palette')), \
                    contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, 'withdrawn, but the blueprints were not written again \\(no palette\\): run `envkit blueprints`'):
                additions.command_withdraw(argparse.Namespace(**{**vars(args), 'model': ['ek_c']}))
            self.assertEqual(placeables.rows((repo / 'tables' / 'placeables.2da').read_bytes().decode('cp1252')), {'plc_a01': 0, 'old_thing': 7, 'ek_a': 8})
            (repo / 'tables' / 'placeables.2da').write_bytes(self.text.encode('cp1252'))  # as it was, for the refusal below
            gone = mock.Mock(returncode=128, stdout=b'', stderr=b'fatal: invalid object name')
            with mock.patch.object(additions, '_run', return_value=gone), self.assertRaisesRegex(ValueError, 'published table could not be read at origin/main'):
                self.given('a', 'b_x'); additions.command_withdraw(argparse.Namespace(**{**vars(args), 'model': ['ek_c']}))

    def test_a_moved_row_of_another_set_has_its_blueprint_given_the_new_row(self):
        with tempfile.TemporaryDirectory() as folder:
            repo, pack = self.scratch(folder); (repo / 'game').mkdir(); (repo / 'shelf').mkdir(); self.given('a')  # ek_c is another set's, and not yet published
            args = argparse.Namespace(models=str(repo / 'sets' / 'shop.json'), repo=str(repo), pack='props', table='tables/placeables.2da', catalog='docs/catalog.json',
                                      palette_pack='shelf', game=str(repo / 'game'), base='origin/main', model=['ek_b'])
            shown = mock.Mock(returncode=0, stdout=TABLE.encode('cp1252'), stderr=b''); wrote = []
            gff = (lambda path: {'Appearance': {'value': 10}, 'Tag': {'value': Path(path).stem}}, lambda document, path: wrote.append((Path(path).name, document)))
            patched = lambda: (mock.patch.object(additions, '_run', return_value=shown), mock.patch.object(additions, '_gff', return_value=gff), mock.patch.object(additions, 'command_blueprints'))
            (pack / 'ek_c.utp').rename(pack / 'kept.utp'); one, two, three = patched()
            with one, two, three, self.assertRaisesRegex(ValueError, "blueprints of these moved rows are missing.*props/ek_c.utp"):
                additions.command_withdraw(args)
            self.assertTrue((pack / 'ek_b.mdl').is_file()); (pack / 'kept.utp').rename(pack / 'ek_c.utp'); one, two, three = patched()  # refused before anything was written
            with one, two, three, contextlib.redirect_stdout(io.StringIO()) as said:
                additions.command_withdraw(args)
            self.assertEqual(wrote, [('ek_c.utp', {'Appearance': {'value': 9}, 'Tag': {'value': 'ek_c'}})])
            self.assertEqual(json.loads(said.getvalue())['rowsRewritten'], ['ek_c.utp'])

    def test_several_are_told_by_the_rows_they_had_and_a_blueprint_not_rewritten_is_said(self):
        with tempfile.TemporaryDirectory() as folder:
            repo, pack = self.scratch(folder); (repo / 'game').mkdir(); (repo / 'shelf').mkdir(); self.given('b_x')  # none of the three is this set's any more
            args = argparse.Namespace(models=str(repo / 'sets' / 'shop.json'), repo=str(repo), pack='props', table='tables/placeables.2da', catalog='docs/catalog.json',
                                      palette_pack='shelf', game=str(repo / 'game'), base='origin/main', model=['ek_a'])
            shown = mock.Mock(returncode=0, stdout=TABLE.encode('cp1252'), stderr=b'')

            def write(document, path):
                if Path(path).name == 'ek_c.utp':
                    raise ValueError('ek_c.utp could not be written')
            gff = (lambda path: {'Appearance': {'value': 0}}, write); bare = (lambda path: {'Tag': {'value': 'x'}}, write)
            with mock.patch.object(additions, '_run', return_value=shown), mock.patch.object(additions, '_gff', return_value=bare), mock.patch.object(additions, 'command_blueprints'), \
                    self.assertRaisesRegex(ValueError, 'ek_b.utp states no row'):
                additions.command_withdraw(args)
            self.assertTrue((pack / 'ek_a.mdl').is_file())  # found before anything was written
            with mock.patch.object(additions, '_run', return_value=shown), mock.patch.object(additions, '_gff', return_value=gff), mock.patch.object(additions, 'command_blueprints') as again, \
                    self.assertRaisesRegex(ValueError, 'withdrawn, but these blueprints of other game sets still state their old rows \\(ek_c.utp could not be written\\): props/ek_c.utp\\. Run `envkit blueprints`'):
                additions.command_withdraw(args)
            again.assert_not_called(); self.assertFalse((pack / 'ek_a.mdl').exists())
            (repo / 'tables' / 'placeables.2da').write_bytes(self.text.encode('cp1252'))
            catalog.save(repo / 'docs' / 'catalog.json', {**catalog.load(repo / 'docs' / 'catalog.json'), 'placeables': [
                {**entry, 'model': f'ek_{letter}', 'row': row, 'blueprint': f'ek_{letter}', 'label': f'[envkit]Shop, {letter.upper()}'}
                for entry in catalog.load(repo / 'docs' / 'catalog.json')['placeables'][:1] for letter, row in (('a', 8), ('b', 9), ('c', 10))]})
            (pack / 'ek_a.mdl').write_bytes(b''); both = argparse.Namespace(**{**vars(args), 'model': ['ek_a', 'ek_b']})
            with mock.patch.object(additions, '_run', return_value=shown), mock.patch.object(additions, '_gff', return_value=(gff[0], lambda document, path: None)), \
                    mock.patch.object(additions, 'command_blueprints'), contextlib.redirect_stdout(io.StringIO()) as said:
                additions.command_withdraw(both)
            self.assertEqual(json.loads(said.getvalue())['withdrawn'], {'ek_a': 8, 'ek_b': 9})  # not 8 and 8

    def test_a_palette_that_is_not_there_is_a_problem_and_never_a_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            repo, pack = self.scratch(folder); self.given('a', 'b', 'c'); data = catalog.load(repo / 'docs' / 'catalog.json')
            for stray in ('ek_b_x.mdl', 'ek_b_x_n.dds', 'ek_bb.mdl'):
                (pack / stray).unlink()
            rows = {'ek_a': 8, 'ek_b': 9, 'ek_c': 10}
            read = lambda path: {'Appearance': {'value': rows[Path(path).stem]}, 'TemplateResRef': {'value': Path(path).stem}, 'PaletteID': {'value': 215}}
            args = argparse.Namespace(models=str(repo / 'sets' / 'shop.json'), repo=str(repo), pack='props', table='tables/placeables.2da', catalog='docs/catalog.json', palette_pack='shelf', built=None)
            with mock.patch.object(additions, '_gff', return_value=(read, None)), mock.patch.object(additions, '_catalogued', return_value=(data, None, {'source': 'sets/shop.json'})),                     contextlib.redirect_stdout(io.StringIO()) as said, self.assertRaisesRegex(ValueError, '1 things are wrong'):
                additions.command_packed(args)
            self.assertEqual(json.loads(said.getvalue())['problems'], ["the standard palette is not at shelf/placeablepalstd.itp, so no place in it was checked (--palette-pack)"])

    def test_what_the_repository_holds_of_a_set_is_checked_against_itself(self):
        with tempfile.TemporaryDirectory() as folder:
            repo, pack = self.scratch(folder); self.given('a', 'b', 'c')
            models = convert.load_models(repo / 'sets' / 'shop.json'); data = catalog.load(repo / 'docs' / 'catalog.json')
            sheets = {f'ek_{letter}.utp': {'Appearance': {'value': row}, 'TemplateResRef': {'value': f'ek_{letter}'}, 'PaletteID': {'value': 215}} for letter, row in (('a', 8), ('b', 9), ('c', 10))}
            read = lambda path: sheets[Path(path).name]; listing = {'ek_a': 215, 'ek_b': 215, 'ek_c': 215}
            for stray in ('ek_b_x.mdl', 'ek_b_x_n.dds', 'ek_bb.mdl'):
                (pack / stray).unlink()
            check = lambda **said: additions.packed(models, 'sets/shop.json', self.text, data, pack, read=read, palette=listing, own='ek_', **said)
            self.assertEqual(check(), [])
            # A cast light is a node of the model: a row that still names one, a model without its node and a catalog that does not say so are each told.
            lamp = placeables.lights(self.text, {'ek_c': {'colour': 3, 'at': [0, 0, 1]}}); self.assertEqual(placeables.lit(lamp), {'ek_c': '3'})
            twice = placeables.register(lamp, [{'model': 'ek_c', 'label': 'Again', 'sound': None, 'light': {'colour': 5, 'at': [0, 0, 1]}}], again=True)[0]
            self.assertEqual(placeables.lit(twice), {'ek_c': '3'})  # a model's first row, as `rows` and `listed` take it
            self.assertEqual(additions.packed(models, 'sets/shop.json', lamp, data, pack, read=read, palette=listing, own='ek_'),
                             ['ek_c: row 10 names a light (3): a light is a node of the model, and its row names none (envkit relight)'])
            models['ek_c']['placeable']['light'] = {'colour': 3, 'at': [0, 0, 1]}; entry = next(one for one in data['placeables'] if one['model'] == 'ek_c'); bare = (pack / 'ek_c.mdl').read_bytes()
            self.assertEqual(check(), ['ek_c: its model in props has no light node and the game set states a light (envkit relight, or convert it again)', 'ek_c: the catalog says it casts None, not ek_c_l0'])
            where, colour = convert.light_marks(models['ek_c']['placeable']['light'])
            (pack / 'ek_c.mdl').write_bytes(bare + b'ek_c_l0' + where + b'--' + colour); entry['cast'] = 'ek_c_l0'; self.assertEqual(check(), [])
            # The node's name does not say which light it is: one moved or recoloured in the set since is told too (review of PR 275).
            models['ek_c']['placeable']['light'] = {'colour': 31, 'at': [0, 0.5, 1]}
            self.assertEqual(check(), ['ek_c: its model in props casts a light of another place and colour than the game set states (envkit relight, or convert it again)'])
            models['ek_c']['placeable']['light'] = {'colour': 2, 'at': [0, 0, 1.25]}  # another white is 1 1 1 too: only its place tells
            self.assertEqual(check(), ['ek_c: its model in props casts a light of another place than the game set states (envkit relight, or convert it again)'])
            models['ek_c']['placeable']['light'] = {'colour': 3, 'at': [0, 0, 1]}
            # A model relit in the pack is no longer the bytes of a conversion made before lights were nodes; one converted since is held to its bytes.
            older = repo / 'older' / 'ek_c'; (older / 'compiled').mkdir(parents=True); (older / 'source').mkdir(); (older / 'compiled' / 'ek_c.mdl').write_bytes(bare)
            (older / 'source' / 'ek_c.pwk').write_bytes(b'another'); (older / 'report.json').write_text(json.dumps({'lightAt': [0.0, 0.0, 1.0]}), encoding='utf-8'); shipped = (pack / 'ek_c.pwk').read_bytes() if (pack / 'ek_c.pwk').is_file() else None
            told = [line for line in check(built=[repo / 'older']) if line.startswith('ek_c:')]
            self.assertEqual(told, ['ek_c: the pack does not hold these as ' + str(repo / 'older') + ' converted them: ek_c.pwk'])
            (older / 'report.json').write_text(json.dumps({'lightAt': [0.0, 0.0, 1.0], 'lightNode': 'ek_c_l0', 'lightColour': 3}), encoding='utf-8')
            self.assertEqual([line for line in check(built=[repo / 'older']) if line.startswith('ek_c:')], ['ek_c: the pack does not hold these as ' + str(repo / 'older') + ' converted them: ek_c.mdl, ek_c.pwk'])
            (older / 'report.json').unlink()  # no report says nothing of when it was converted: the model is compared
            self.assertEqual([line for line in check(built=[repo / 'older']) if line.startswith('ek_c:')], ['ek_c: the pack does not hold these as ' + str(repo / 'older') + ' converted them: ek_c.mdl, ek_c.pwk'])
            del models['ek_c']['placeable']['light']
            self.assertEqual(check(), ['ek_c: its model in props has a light node and the game set states no light (convert it again)', 'ek_c: the catalog says it casts ek_c_l0, not None'])
            (pack / 'ek_c.mdl').write_bytes(bare); del entry['cast']; self.assertEqual(check(), [])
            for bad in ('other_l0', 'ek_c', 'ek_c_m0', 'ek_c_l'):
                with self.assertRaisesRegex(ValueError, 'cast light is a light node of its model'):
                    catalog.checked({**data, 'placeables': [{**entry, 'cast': bad}]})
            models['ek_b']['skin'] = 'ek_a'; self.assertEqual(check(), ['ek_b: shows the pictures of ek_a (skin), which props does not hold'])
            for suffix in ('', '_n', '_s', '_r'):
                (pack / f'ek_a{suffix}.dds').write_bytes(b'')
            self.assertEqual(check(), []); del models['ek_b']['skin']
            data['placeables'].append({'model': 'ek_else', 'row': 99, 'source': 'another-game.json'}); (pack / 'ek_elseq2_n.dds').write_bytes(b''); self.assertEqual(check(), [])  # a picture file of another set's building (group 3, 2027-01-01)
            (pack / 'ek_elseq17.dds').write_bytes(b''); (pack / 'ek_aq2.dds').write_bytes(b''); self.assertEqual(check(), ["ek_aq2.dds: a file in props that is no known model's", "ek_elseq17.dds: a file in props that is no known model's"])
            data['placeables'].pop(); [(pack / name).unlink() for name in ('ek_elseq2_n.dds', 'ek_elseq17.dds', 'ek_aq2.dds')]
            sound = models['ek_a']['placeable']['sound']; models['ek_a']['placeable']['sound'] = sound + 1  # a row keeps the sound it was registered with (the magic props, 2026-12-04)
            self.assertEqual(check(), [f'ek_a: row 8 sounds as row {sound} of placeableobjsnds.2da, the game set says {sound + 1}'])
            models['ek_a']['placeable']['sound'] = sound; self.assertEqual(placeables.sounds(self.text)['ek_a'], sound)
            built = repo / 'built'
            for name in ('ek_a', 'ek_b', 'ek_c'):
                (built / name / 'compiled').mkdir(parents=True); (built / name / 'source').mkdir(); (built / name / 'compiled' / f'{name}.mdl').write_bytes(f'{name}.mdl'.encode())
            (built / 'ek_b' / 'source' / 'ek_b_n.dds').write_bytes(b'ek_b_n.dds'); self.assertEqual(check(built=[built]), [])
            later = repo / 'later' / 'ek_b'; (later / 'compiled').mkdir(parents=True); (later / 'source').mkdir(); (later / 'compiled' / 'ek_b.mdl').write_bytes(b'converted again')
            self.assertEqual(check(built=[built, repo / 'later']), ['ek_b: the pack does not hold these as ' + str(repo / 'later') + ' converted them: ek_b.mdl'])
            self.assertEqual(check(built=[repo / 'nowhere'])[0], 'ek_a: converted in none of the folders given')
            # Each thing that went wrong by hand on Happenstance, 2026-12-04: a blueprint left at its old row, a prop out of the palette, a stray file, a prop out of the set.
            sheets['ek_c.utp']['Appearance']['value'] = 11; del listing['ek_a']; listing['ek_z'] = 215; (pack / 'ek_gone_n.dds').write_bytes(b'')
            (pack / 'ek_c.mdl').unlink(); data['placeables'][1]['label'] = '[envkit]Shop, Other'
            self.given('a', 'b', 'c'); wrong = check()
            self.assertEqual(wrong, ["ek_a: the palette lists it under None, not 215", "ek_b: the catalog says label [envkit]Shop, Other, not [envkit]Shop, B", 'ek_c: no model in props',
                                     "ek_c: its blueprint states row, name and category (11, 'ek_c', 215), not (10, 'ek_c', 215)", 'ek_z: listed in the palette and not catalogued',
                                     "ek_gone_n.dds: a file in props that is no known model's"])
            # A blueprint is static or not as its game set makes it: one made before its prop was lit stayed static, and no script reached it (review of PR 275).
            sheets['ek_b.utp']['Static'] = {'value': 1}; self.assertEqual(check(), wrong)
            models['ek_b']['lit'] = [{'box': [[0, 0, 0], [1, 1, 1]]}]; self.assertIn('ek_b: its blueprint is static, and the game set makes it not static (envkit blueprints)', check())
            sheets['ek_b.utp']['Static'] = {'value': 0}; self.assertEqual(check(), wrong)
            del models['ek_b']['lit']; self.assertIn('ek_b: its blueprint is not static, and the game set makes it static (envkit blueprints)', check())
            models['ek_b']['placeable']['static'] = False; self.assertEqual(check(), wrong); del models['ek_b']['placeable']['static']; del sheets['ek_b.utp']['Static']
            def torn(path):  # a blueprint that cannot be read is one thing wrong, and the rest are still checked
                if Path(path).name == 'ek_a.utp':
                    raise ValueError('ek_a.utp could not be read')
                return sheets[Path(path).name]
            read = torn; self.assertIn('ek_a: its blueprint could not be read (ek_a.utp could not be read)', check()); self.assertEqual(len(check()), len(wrong) + 1)
            self.given('a', 'c'); models = convert.load_models(repo / 'sets' / 'shop.json')
            self.assertIn('ek_b: catalogued from this set (row 9) and not in it', check())

    def test_a_model_that_shows_anothers_pictures_ships_with_them_and_without_its_own(self):
        """The built bar (2026-12-08): a piece given a `skin` after it was packed left its own three maps behind."""
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            pack, built = Path(folder) / 'pack', Path(folder) / 'built'; pack.mkdir(); built.mkdir()
            for name in ('ek_b.dds', 'ek_b_n.dds', 'ek_b_s.dds', 'ek_b_r.dds', 'ek_b_i.dds', 'ek_b_s.mdl', 'ek_a_n.dds'):
                (pack / name).write_bytes(b'old')
            for name in ('ek_b.dds', 'ek_b_i.dds'):  # what a conversion with a skin writes
                (built / name).write_bytes(b'new')
            (pack / 'ek_b_n.mtr').write_bytes(b'old')  # no file of a conversion: a material of that name is another model's
            self.assertEqual(additions._unlit(pack, 'ek_b', built, {'ek_a': {}, 'ek_b': {}}), [])  # a model with maps of its own, whatever its conversion holds
            self.assertEqual(additions._unlit(pack, 'ek_b', built, {'ek_a': {}, 'ek_b': {'skin': 'ek_a'}}), ['ek_b_n.dds', 'ek_b_r.dds'])
            # Another model's files stay: `ek_b_s` is a model of another set here (review, 2026-12-08), and its picture went with ek_b's shine.
            self.assertEqual(sorted(path.name for path in pack.iterdir()), ['ek_a_n.dds', 'ek_b.dds', 'ek_b_i.dds', 'ek_b_n.mtr', 'ek_b_s.dds', 'ek_b_s.mdl'])
            self.assertFalse(additions._skinned(pack, 'ek_a'))
            # What a shipped material names and the pack does not hold is told, whatever the set says (review, 2026-12-08).
            (pack / 'ek_b.mtr').write_text('renderhint NormalAndSpecMapped\n\ntexture0 ek_a\ntexture1 ek_a_n\ntexture2 null\ntexture5 ek_b_i\n', encoding='cp1252')
            self.assertEqual(additions._unnamed(pack, 'ek_b'), ['ek_b.mtr names ek_a']); self.assertEqual(additions._unnamed(pack, 'ek_c'), [])
            # And models registered with the same pictures, each its own, are named for a skin.
            for name, shade in (('ek_a', b'1'), ('ek_b', b'1'), ('ek_c', b'1'), ('ek_d', b'2')):
                (built / name / 'source').mkdir(parents=True)
                for suffix in ('', '_n'):
                    (built / name / 'source' / f'{name}{suffix}.dds').write_bytes(shade)
            self.assertEqual(additions._twins(built, ['ek_a', 'ek_b', 'ek_c', 'ek_d'], {'ek_a': {}, 'ek_b': {}, 'ek_c': {'skin': 'ek_a'}, 'ek_d': {}}), [['ek_a', 'ek_b']])
            for name in ('ek_a.dds', 'ek_a_s.dds', 'ek_a_r.dds'):
                (pack / name).write_bytes(b'')
            self.assertTrue(additions._skinned(pack, 'ek_a'))


if __name__ == '__main__':
    unittest.main()
