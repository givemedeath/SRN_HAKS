"""The imported placeables' names and blueprints."""
import json
import tempfile
import unittest
from pathlib import Path

from . import library, placeables

REPO = Path(__file__).resolve().parents[2]
TABLE = '2DA V2.0\r\n\r\n      ' + ' '.join(placeables.COLUMNS) + '\r\n' + '7      [mdrn]Chair_desk   ****  chair  **** **** **** **** 28 1 0 **** **** 1\r\n8      "[mdrn]A desk"   ****  desk   **** **** **** **** 28 1 0 **** **** 1\r\n'
CHAIR = {'row': 7, 'model': 'chair', 'name': 'Chair, Desk (Grey)', 'category': 174, 'blueprint': 'chair'}


class Library(unittest.TestCase):
    def test_a_row_takes_its_name_and_keeps_everything_else(self):
        made = library.relabelled(TABLE, [CHAIR]).split('\r\n'); self.assertEqual(made[4], TABLE.split('\r\n')[4])
        before, after = (placeables.TOKEN.findall(line) for line in (TABLE.split('\r\n')[3], made[3]))
        self.assertEqual(after, [before[0], '"[mdrn]Chair, Desk (Grey)"', *before[2:]]); self.assertEqual(library.relabelled('\r\n'.join(made), [CHAIR]), '\r\n'.join(made))

    def test_a_row_of_another_import_keeps_its_own_prefix(self):
        made = library.relabelled(TABLE, [{**CHAIR, 'prefix': '[lpat]'}]).split('\r\n')
        self.assertEqual(placeables.TOKEN.findall(made[3])[1], '"[lpat]Chair, Desk (Grey)"')
        for prefix in ('lpat', '[LPAT]', '[a b]', None, 7):
            with self.assertRaisesRegex(ValueError, 'label prefix'):
                library.checked([{**CHAIR, 'prefix': prefix}])

    def test_a_row_of_another_model_or_none(self):
        for entry, wanted in (({**CHAIR, 'model': 'desk'}, 'is chair, not desk'), ({**CHAIR, 'row': 9}, 'lacks rows 9')):
            with self.assertRaisesRegex(ValueError, wanted):
                library.relabelled(TABLE, [entry])

    def test_two_entries_of_one_name_or_blueprint_and_names_a_table_cannot_hold(self):
        other = {'row': 8, 'model': 'desk', 'name': 'Desk', 'category': 174, 'blueprint': 'desk'}; self.assertEqual(library.checked([CHAIR, other]), [CHAIR, other])
        for change, wanted in (({'name': 'chair, desk (grey)'}, 'the name'), ({'blueprint': 'chair'}, 'the blueprint'), ({'row': 7}, 'the row'), ({'name': 'A "desk"'}, 'no plain name'), ({'name': 'Desk '}, 'no plain name'), ({'blueprint': 'udp2-p-06'}, 'resref'), ({'row': 6}, 'order')):
            with self.assertRaisesRegex(ValueError, wanted):
                library.checked([CHAIR, {**other, **change}])

    def test_the_library_is_read_whole_or_not_at_all(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'library.json'; path.write_text(json.dumps({'schemaVersion': 1, 'kind': library.KIND, 'placeables': [CHAIR]}), encoding='utf-8')
            self.assertEqual(library.load(path), [CHAIR]); path.write_text('{"kind": "other"}', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'library required'):
                library.load(path)


    def test_a_blueprint_written_for_an_entry_since_removed_is_stale(self):
        other = {'row': 8, 'model': 'desk', 'name': 'Desk', 'category': 174, 'blueprint': 'desk'}
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual((library.written(folder), library.stale(folder, [CHAIR])), ([], []))
            path = Path(folder) / library.WRITTEN; path.parent.mkdir(parents=True); path.write_text(library.record([CHAIR, other]), encoding='utf-8')
            self.assertEqual((library.written(folder), library.stale(folder, [CHAIR]), library.stale(folder, [CHAIR, other])), (['chair', 'desk'], ['desk'], []))
            path.write_text('{"kind": "other"}', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'written blueprints required'):
                library.written(folder)


class Pack(unittest.TestCase):
    def test_a_stale_record_and_a_blueprint_no_entry_names_are_told(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder); (repo / 'docs/placeables').mkdir(parents=True); (repo / 'srn_2da').mkdir()
            (repo / library.TREE).write_text(json.dumps({'branches': [{'branch': 'Room', 'categories': [{'id': 174, 'name': 'Seats'}]}]}), encoding='utf-8')
            (repo / 'srn_2da' / 'placeables.2da').write_bytes(library.relabelled(TABLE, [CHAIR]).encode('cp1252'))
            for pack, names in (('srn_placeable', ('chair.utp', 'placeablepalstd.itp')), ('srn_envprop', ())):
                (repo / pack).mkdir(); [(repo / pack / name).write_bytes(b'') for name in names]
            (repo / library.WRITTEN).write_text(library.record([CHAIR]), encoding='utf-8'); self.assertEqual(library.wrong(repo, [CHAIR]), [])
            (repo / 'srn_placeable' / 'desk.utp').write_bytes(b''); (repo / library.WRITTEN).write_text(library.record([CHAIR, {**CHAIR, 'blueprint': 'desk'}]), encoding='utf-8')
            self.assertEqual(library.wrong(repo, [CHAIR]), [f'{library.WRITTEN} does not list the blueprints of the library: run envkit library', 'desk.utp is in the placeable pack, though no entry names it: add an entry for it or delete it'])

    def test_a_withdrawn_piece_leaves_a_blank_row_and_no_model(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder); (repo / 'docs/placeables').mkdir(parents=True); (repo / 'srn_2da').mkdir(); self.assertEqual(library.withdrawn(repo), [])
            (repo / library.TREE).write_text(json.dumps({'branches': [{'branch': 'Room', 'categories': [{'id': 174, 'name': 'Seats'}]}]}), encoding='utf-8')
            for pack, names in (('srn_placeable', ('chair.utp', 'chair.mdl', 'placeablepalstd.itp')), ('srn_envprop', ())):
                (repo / pack).mkdir(); [(repo / pack / name).write_bytes(b'') for name in names]
            (repo / library.WRITTEN).write_text(library.record([CHAIR]), encoding='utf-8'); table = library.relabelled(TABLE, [CHAIR]); path = repo / 'srn_2da' / 'placeables.2da'
            path.write_bytes(table.encode('cp1252')); desk = {'model': 'desk', 'name': 'A desk', 'rows': [8], 'reason': 'no place in the setting'}
            record = lambda *all: (repo / library.WITHDRAWN).write_text(json.dumps({'schemaVersion': 1, 'kind': library.WITHDRAWN_KIND, 'placeables': list(all)}), encoding='utf-8')
            record(desk); self.assertEqual(library.wrong(repo, [CHAIR]), ["row 8 of the placeables table was withdrawn and is ('[mdrn]A desk', 'desk'): it stays blank"])
            path.write_bytes(table.replace('"[mdrn]A desk"', '****').replace('desk ', '**** ', 1).encode('cp1252')); self.assertEqual(library.wrong(repo, [CHAIR]), [])
            (repo / 'srn_envprop' / 'desk.mdl').write_bytes(b''); self.assertEqual(library.wrong(repo, [CHAIR]), ['desk was withdrawn and is in a placeable pack'])
            (repo / 'srn_envbuild').mkdir(); (repo / 'srn_envprop' / 'desk.mdl').rename(repo / 'srn_envbuild' / 'desk.mdl'); self.assertEqual(library.wrong(repo, [CHAIR]), ['desk was withdrawn and is in a placeable pack'])
            (repo / 'srn_envbuild' / 'desk.mdl').unlink(); record(desk, {**desk, 'model': 'chair', 'rows': []})
            self.assertEqual(library.wrong(repo, [CHAIR]), ['chair was withdrawn and is in a placeable pack', 'Chair, Desk (Grey) is in the library, though its row or model was withdrawn'])
            for bad, wanted in (((desk, {**desk, 'model': 'other'}), 'withdrawn twice'), (({**desk, 'rows': ['8']},), 'incomplete')):
                record(*bad)
                with self.assertRaisesRegex(ValueError, wanted):
                    library.withdrawn(repo)

    def test_the_table_and_the_pack_are_as_the_library_says(self):
        self.assertEqual(library.wrong(REPO, library.load(REPO / library.PATH))[:5], [])


if __name__ == '__main__':
    unittest.main()
