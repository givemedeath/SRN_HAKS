import os
import pickle
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

import numpy as np

from tools.tailorkit import cache, tailor

class DigestTest(unittest.TestCase):
    def test_values_are_read_by_what_they_hold(self):
        a = {'v': np.arange(6.0).reshape(2, 3), 'k': ('x', 1, None, True), 's': {2, 1}}
        b = {'s': {1, 2}, 'k': ('x', 1, None, True), 'v': np.arange(6.0).reshape(2, 3)}
        self.assertEqual(cache.digest(a), cache.digest(b))
        for other in ({**a, 'v': a['v'].reshape(3, 2)}, {**a, 'v': a['v'].astype(np.float32)}, {**a, 'k': ['x', 1, None, True]},
                      {**a, 'k': ('x', 1.0, None, True)}, {**a, 'k': ('x', 1, None, 1)}, {**a, 'extra': None}):
            self.assertNotEqual(cache.digest(a), cache.digest(other))
        self.assertEqual(cache.digest(np.arange(12)[::2]), cache.digest(np.arange(12)[::2].copy()))  # by value, not by layout
        self.assertNotEqual(cache.digest(('ab', 'c')), cache.digest(('a', 'bc')))

    def test_what_cannot_be_read_is_refused(self):
        for value in (object(), {'f': len}, [Path('.')], np.array([object()])):
            with self.assertRaises(cache.Uncacheable):
                cache.digest(value)


class KeyedTest(unittest.TestCase):
    def test_a_mapping_is_answered_for_by_what_was_read_of_it(self):
        held = {'shirt': {'kind': 'tee'}, 'trousers': {'kind': 'jeans'}, 'wear': 0.5}
        marks = cache.Keyed(held)
        self.assertEqual((marks['shirt'], marks.get('glow', 3), 'tie' in marks, 'wear' in marks), ({'kind': 'tee'}, 3, False, True))
        self.assertEqual(sorted(marks.read), ['glow', 'shirt', 'tie', 'wear'])
        self.assertTrue(cache.Keyed({**held, 'trousers': {'kind': 'cargo'}}).answers(marks.read))  # unread: no matter
        for changed in ({**held, 'shirt': {'kind': 'polo'}}, {**held, 'glow': 1}, {**held, 'tie': None}, {k: v for k, v in held.items() if k != 'wear'}):
            self.assertFalse(cache.Keyed(changed).answers(marks.read))
        with self.assertRaises(KeyError):
            marks['nothing']
        self.assertEqual(marks.read['nothing'], cache.Keyed.ABSENT)

    def test_read_whole_it_is_answered_for_whole(self):
        held = {'a': 1, 'b': 2}
        marks = cache.Keyed(held)
        self.assertEqual({**marks}, held)
        self.assertEqual((sorted(marks), len(marks), dict(marks.items())), (['a', 'b'], 2, held))
        self.assertFalse(cache.Keyed({**held, 'c': 3}).answers(marks.read))
        self.assertTrue(cache.Keyed(dict(held)).answers(marks.read))

    def test_a_loader_is_answered_for_by_what_it_was_asked(self):
        parts = {'chest': {'v': np.zeros((2, 3))}, 'neck': {'v': np.ones((2, 3))}}
        own = cache.Keyed(parts.__getitem__)
        own('chest')
        self.assertEqual(list(own.read), ['chest'])
        self.assertTrue(cache.Keyed({**parts, 'neck': {'v': np.zeros((1, 3))}}.__getitem__).answers(own.read))
        self.assertFalse(cache.Keyed({**parts, 'chest': {'v': np.ones((2, 3))}}.__getitem__).answers(own.read))
        with self.assertRaises(cache.Uncacheable):
            len(own)


class CodeTest(unittest.TestCase):
    A = '''
        import numpy as np
        from . import b
        from .b import helper as aided, WIDTH
        TABLE = {'one': 1}
        TABLE['two'] = 2
        OTHER = 5

        def stage(points, built=None):
            """Docstring."""
            return aided(points) * WIDTH + b.scale(points) + TABLE['one'] + inner(built)

        def inner(built):
            return 0 if built is None else len(built)

        def built():
            return OTHER

        def unrelated():
            return OTHER + 1
    '''
    B = '''
        WIDTH = 2
        DEPTH = 3

        def helper(points):
            return points + 1

        def scale(points):
            return points * DEPTH

        def other():
            return 7
    '''

    def _digest(self, a=None, b=None, function='stage', **how):
        import importlib
        name = 'cachepkg'
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (folder / name).mkdir()
        (folder / name / '__init__.py').write_text('', encoding='utf-8')
        (folder / name / 'a.py').write_text(textwrap.dedent(self.A if a is None else a), encoding='utf-8')
        (folder / name / 'b.py').write_text(textwrap.dedent(self.B if b is None else b), encoding='utf-8')
        for held in [key for key in sys.modules if key.split('.')[0] == name]:
            del sys.modules[held]
        importlib.invalidate_caches()
        cache.forget()
        sys.path.insert(0, str(folder))
        self.addCleanup(sys.path.remove, str(folder))
        module = __import__(f'{name}.a', fromlist=['a'])
        found, names = cache.code([getattr(module, function)], roots=(folder,), **how)
        return found, {one.split('.', 1)[1] for one in names}

    def test_a_stage_is_read_with_all_it_names_and_no_more(self):
        found, names = self._digest()
        self.assertEqual(names, {'a.stage', 'a.inner', 'a.TABLE', 'b.helper', 'b.WIDTH', 'b.scale', 'b.DEPTH'})  # not `built`: the stage's own
        self.assertEqual(found, self._digest()[0])
        same = (self.A.replace('return OTHER + 1', 'return OTHER + 2'), self.A.replace('OTHER = 5', 'OTHER = 6'),
                self.A.replace('else len(built)', 'else len(built)  # a comment'))
        for a in same:
            self.assertEqual(self._digest(a=a)[0], found)
        self.assertEqual(self._digest(b=self.B.replace('return 7', 'return 8'))[0], found)
        changed_a = (self.A.replace("TABLE['two'] = 2", "TABLE['one'] = 2"), self.A.replace('0 if built is None', '1 if built is None'),
                     self.A.replace('"""Docstring."""', '"""Another."""'), self.A.replace("TABLE = {'one': 1}", "TABLE = {'one': 3}"))
        for a in changed_a:
            self.assertNotEqual(self._digest(a=a)[0], found)
        for b in (self.B.replace('WIDTH = 2', 'WIDTH = 4'), self.B.replace('points + 1', 'points + 2'), self.B.replace('DEPTH = 3', 'DEPTH = 1')):
            self.assertNotEqual(self._digest(b=b)[0], found)

    def test_a_name_reached_by_its_text_brings_its_module(self):
        a = self.A.replace("TABLE['one'] + inner(built)", "TABLE['one'] + inner(built) + globals()['OTHER']")
        found, names = self._digest(a=a)
        self.assertIn('a.*', names)
        self.assertNotEqual(self._digest(a=a.replace('OTHER = 5', 'OTHER = 6'))[0], found)
        self.assertEqual(self._digest(a=a, b=self.B.replace('return 7', 'return 8'))[0], found)

    def test_a_module_handed_on_whole_is_read_whole(self):
        a = self.A.replace('+ inner(built)', '+ inner(b)')
        found, names = self._digest(a=a)
        self.assertIn('b.*', names)
        self.assertNotEqual(self._digest(a=a, b=self.B.replace('return 7', 'return 8'))[0], found)

    def test_code_that_reads_a_file_is_refused_unless_answered_for(self):
        b = self.B.replace('return points + 1', "return points + len(open('x').read())")
        with self.assertRaises(cache.Uncacheable) as raised:
            self._digest(b=b)
        self.assertIn('helper', str(raised.exception))
        self.assertTrue(self._digest(b=b, allowed=('cachepkg.b.helper',))[0])
        self._digest(b=self.B.replace('return 7', "return open('x')"))  # not on the stage's way: no matter

    def test_the_builds_stages_are_followed(self):
        found = {function.__name__: cache.code([function])[1] for function in (tailor.shirt, tailor.trousers_and_shoes, tailor.long_sleeves, tailor.arms, tailor.fitted,
                                                                               tailor.occlusion, tailor.laid_part)}
        self.assertIn('tools.tailorkit.tailor.paint_trousers', found['laid_part'])
        self.assertIn('tools.tailorkit.boot.*', found['trousers_and_shoes'])  # a last reads its measures by their names
        self.assertIn('tools.armorkit.lanyard.hits', found['occlusion'])
        for names in found.values():  # a gate, the record, the command: none of them a stage's
            self.assertFalse({'tools.tailorkit.tailor.gaping', 'tools.tailorkit.tailor.run', 'tools.tailorkit.tailor.built', 'tools.tailorkit.tailor.gates'} & set(names))
        self.assertLess(len(found['occlusion']), 20)


def _made(points, scale=2.0, marks=None, own=None, tool=None):
    _made.calls += 1
    return {'v': points * scale + (marks['lift'] if marks is not None else 0.0) + (own('chest') if own is not None else 0.0) + (tool or 0.0)}


def _spoiled(points):
    points += 1.0
    return points


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        _made.calls = 0

    def test_a_stage_is_made_once_from_the_same(self):
        store = cache.Store(self.folder)
        points = np.arange(6.0).reshape(2, 3)
        first = store.memo('made', _made, {'points': points})
        again = cache.Store(self.folder).memo('made', _made, {'points': points.copy()})
        np.testing.assert_array_equal(first['v'], again['v'])
        self.assertEqual((_made.calls, store.used), (1, {'made': {'read': 0, 'made': 1}}))
        self.assertIsNot(first['v'], points)
        store.memo('made', _made, {'points': points, 'scale': 3.0})
        store.memo('made', _made, {'points': points + 1})
        store.memo('other', _made, {'points': points})
        self.assertEqual(_made.calls, 4)
        self.assertEqual(store.used['made'], {'read': 0, 'made': 3})

    def test_what_is_read_in_part_counts_in_part(self):
        store = cache.Store(self.folder)
        points, marks, parts = np.zeros(3), {'lift': 1.0, 'glow': 5}, {'chest': 2.0, 'neck': 9.0}
        first = store.memo('made', _made, {'points': points}, keyed={'marks': marks, 'own': parts.__getitem__}, tools={'tool': 0.5})
        np.testing.assert_array_equal(first['v'], [3.5, 3.5, 3.5])
        store.memo('made', _made, {'points': points}, keyed={'marks': {**marks, 'glow': 6}, 'own': {**parts, 'neck': 1.0}.__getitem__}, tools={'tool': 0.5})
        self.assertEqual(_made.calls, 1)
        store.memo('made', _made, {'points': points}, keyed={'marks': {**marks, 'lift': 2.0}, 'own': parts.__getitem__}, tools={'tool': 0.5})
        store.memo('made', _made, {'points': points}, keyed={'marks': marks, 'own': {**parts, 'chest': 3.0}.__getitem__}, tools={'tool': 0.5})
        self.assertEqual(_made.calls, 3)
        store.memo('made', _made, {'points': points}, keyed={'marks': {**marks, 'lift': 2.0}, 'own': parts.__getitem__}, tools={'tool': 0.5})
        self.assertEqual((_made.calls, store.used['made']), (3, {'read': 2, 'made': 3}))

    def test_a_stage_that_writes_into_what_it_was_given_is_refused(self):
        with self.assertRaises(cache.Uncacheable):
            cache.Store(self.folder).memo('spoiled', _spoiled, {'points': np.zeros(3)})

    def test_a_kept_result_that_differs_is_refused_when_checked(self):
        points = np.arange(3.0)
        cache.Store(self.folder).memo('made', _made, {'points': points})
        self.assertEqual(cache.Store(self.folder, check=True).memo('made', _made, {'points': points})['v'].tolist(), [0.0, 2.0, 4.0])
        self.assertEqual(_made.calls, 2)  # made again, and the same
        kept, = self.folder.rglob('*.pickle')
        kept.write_bytes(pickle.dumps({'v': points * 5}, protocol=4))
        self.assertEqual(cache.Store(self.folder).memo('made', _made, {'points': points})['v'].tolist(), [0.0, 5.0, 10.0])  # unchecked: read as kept
        with self.assertRaises(cache.Uncacheable):
            cache.Store(self.folder, check=True).memo('made', _made, {'points': points})

    def test_a_half_written_result_is_made_again(self):
        points = np.arange(3.0)
        cache.Store(self.folder).memo('made', _made, {'points': points})
        kept, = self.folder.rglob('*.pickle')
        kept.write_bytes(kept.read_bytes()[:20])
        self.assertEqual(cache.Store(self.folder).memo('made', _made, {'points': points})['v'].tolist(), [0.0, 2.0, 4.0])
        self.assertEqual(_made.calls, 2)

    def test_a_result_another_build_holds_open_is_not_stored_and_stands(self):
        from unittest import mock
        points = np.arange(3.0)
        with mock.patch.object(cache.os, 'replace', side_effect=PermissionError):  # the same result, stored by another build and open in a third (Windows)
            store = cache.Store(self.folder)
            self.assertEqual(store.memo('made', _made, {'points': points})['v'].tolist(), [0.0, 2.0, 4.0])
        self.assertEqual((store.used['made'], [path.name for path in self.folder.rglob('*') if path.is_file()]), ({'read': 0, 'made': 1}, []))  # no half of it left
        real = os.replace
        with mock.patch.object(cache.os, 'replace', lambda a, b: real(a, b) if str(b).endswith('.pickle') else (_ for _ in ()).throw(PermissionError())):
            cache.Store(self.folder).memo('made', _made, {'points': points})  # its manifest alone refused: the result without one is made again
        self.assertEqual(cache.Store(self.folder).memo('made', _made, {'points': points})['v'].tolist(), [0.0, 2.0, 4.0])
        self.assertEqual(_made.calls, 3)
        self.assertEqual(cache.Store(self.folder).memo('made', _made, {'points': points})['v'].tolist(), [0.0, 2.0, 4.0])
        self.assertEqual(_made.calls, 3)  # stored whole the third time, and read

    def test_a_prune_and_a_read_beside_another_builds_do_not_fail(self):
        from unittest import mock
        store = cache.Store(self.folder)
        points = np.arange(3.0)
        store.memo('made', _made, {'points': points})
        partial = next(self.folder.rglob('*.pickle')).with_suffix('.pickle.1.part')
        partial.write_bytes(b'half')
        calls = _made.calls
        with mock.patch.object(cache.os, 'utime', side_effect=FileNotFoundError):  # its manifest pruned by another build as it was read
            self.assertEqual(store.memo('made', _made, {'points': points})['v'].tolist(), [0.0, 2.0, 4.0])
        self.assertEqual(_made.calls, calls)
        with mock.patch.object(cache.Path, 'unlink', side_effect=PermissionError):  # a result another build holds open is left
            self.assertEqual(cache.prune(self.folder, keep=0)[0], 0)
        real = cache.Path.stat
        gone = lambda path, **given: (_ for _ in ()).throw(FileNotFoundError()) if path.suffix in ('.part', '.pickle') else real(path, **given)
        with mock.patch.object(cache.Path, 'stat', gone):  # a file renamed or pruned since it was listed
            self.assertEqual(cache.prune(self.folder, keep=0), (0, 0))
        self.assertEqual(cache.prune(self.folder, keep=0)[0], 1)

    def test_a_store_is_pruned_to_what_was_read_last(self):
        import os
        store = cache.Store(self.folder)
        for k in range(4):
            store.memo('made', _made, {'points': np.full(1000, float(k))})
        kept = sorted(self.folder.rglob('*.json'), key=lambda path: path.stat().st_mtime)
        for age, manifest in enumerate(kept):
            os.utime(manifest, (1000.0 + age, 1000.0 + age))
        size = kept[0].with_suffix('.pickle').stat().st_size
        self.assertEqual(cache.prune(self.folder, keep=2 * size + 10), (2, 2 * size))
        self.assertEqual(sorted(path.name for path in self.folder.rglob('*.json')), sorted(path.name for path in kept[2:]))
        self.assertEqual(cache.main([str(self.folder), '--keep-gb', '0']), 0)
        self.assertEqual(list(self.folder.rglob('*.pickle')), [])


class StagedTest(unittest.TestCase):
    def test_without_a_store_a_stage_is_only_called(self):
        _made.calls = 0
        out = tailor.staged(None, 'made', _made, {'points': np.ones(2)}, keyed={'marks': {'lift': 1.0}}, tools={'tool': 1.0})
        self.assertEqual((out['v'].tolist(), _made.calls), ([4.0, 4.0], 1))

    def test_the_shade_of_what_is_near_is_the_shade_of_the_whole(self):
        rng = np.random.default_rng(3)
        grid = np.array([(x, y) for x in range(9) for y in range(9)], float) * 0.02
        faces = np.array([(i * 9 + j, i * 9 + j + 1, (i + 1) * 9 + j) for i in range(8) for j in range(8)] + [((i + 1) * 9 + j, i * 9 + j + 1, (i + 1) * 9 + j + 1) for i in range(8) for j in range(8)])
        floor = np.column_stack([grid, 0.004 * rng.standard_normal(len(grid))])
        roof = np.column_stack([grid * 0.5 + 0.03, np.full(len(grid), 0.03)])
        far = np.column_stack([grid, np.full(len(grid), 5.0)])
        scene = (np.concatenate([far, floor, roof]), np.concatenate([faces, faces + len(grid), faces + 2 * len(grid)]))
        normals = np.tile([0.0, 0.0, 1.0], (len(floor), 1))
        wanted = floor[:, 0] < 0.1
        near = tailor.near_scene(scene, floor[wanted])
        self.assertEqual(len(near[1]), 2 * len(faces))  # what is out of sight is left
        whole = tailor.occlusion(floor, normals, scene, wanted=wanted)
        np.testing.assert_array_equal(tailor.occlusion(floor, normals, near, wanted=wanted), whole)
        self.assertLess(whole[wanted].min(), 0.95)
        self.assertEqual(len(tailor.near_scene(scene, floor[:0])[1]), 0)


if __name__ == '__main__':
    unittest.main()
