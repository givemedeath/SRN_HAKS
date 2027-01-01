from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import numpy as np
from PIL import Image

from tools.itemkit import compress_pictures, gun_build as B, traced_pistols
from tools.phenomorpher.phenomorpher.engine import neverblender_mdl, rig_native


def off(gun):
    """(gun, the median step of 255 between its picture and its published texture): 2026-12-30 the Hammerli's picture was another version of it (10), and the gunmetal Colt's tint too blue (8)."""
    from scipy import ndimage
    _, item, part, gain = B.plan(gun); name = B.procgun.names(item, part)['texture']; picture, mask = (Image.open(p) for p in B.pictures(gun)); box = mask.point(lambda v: 255 * (v > 127)).getbbox()
    wide, high = box[2] - box[0], box[3] - box[1]; k = B.procgun.sheet_width(high / wide); size = round(256 / k), round(256 * high / wide / k); top = tuple(8 * v for v in size)
    inside = ndimage.binary_erosion(np.pad(np.asarray(mask.crop(box).resize(size, Image.BOX)) > 250, 1), iterations=2)[1:-1, 1:-1]
    path = B.REPO / f'srn_weapon/{name}.dds'; shown = compress_pictures.decoded(path.read_bytes()) if path.is_file() else Image.open(path.with_suffix('.tga')).convert('RGB')
    made = B.procgun.dimmed(np.asarray(picture.crop(box))) * np.asarray(gain or (1., 1., 1.)); made = np.asarray(Image.fromarray(made.round().astype(np.uint8)).resize(size, Image.BOX)).astype(float)
    return gun, float(np.median(abs(made - np.asarray(shown.crop((0, 0, *top)).resize(size, Image.BOX)))[inside]))


class Pictures(unittest.TestCase):
    def test_every_picture_is_the_one_its_published_gun_shows(self):
        with ThreadPoolExecutor(4) as pool: steps = dict(pool.map(off, B.known()))
        self.assertEqual({gun: step for gun, step in steps.items() if step > 4}, {})

    def test_every_gun_has_its_picture_and_mask_and_no_other_file_lies_there(self):
        guns = [*traced_pistols.GUNS, 'hammerli']; found = {p.name for p in B.PICTURES.glob('*.png')}
        self.assertEqual(found, {name for gun in guns for name in (f'{gun}.png', f'{gun}-mask.png')})
        for gun in guns:
            picture, mask = B.pictures(gun)
            with Image.open(picture) as a, Image.open(mask) as b: self.assertEqual((a.size, a.mode, b.mode), (b.size, 'RGB', 'L'), gun); self.assertFalse(a.info, f'{gun}: the picture carries metadata')

    def test_a_second_finish_uses_the_first_ones_picture(self): self.assertEqual(B.pictures('colt-gunmetal'), B.pictures('colt'))

    def test_a_missing_picture_is_named(self):
        with tempfile.TemporaryDirectory() as empty, self.assertRaisesRegex(FileNotFoundError, 'colt-mask.png'): B.pictures('colt', empty)

    def test_a_gun_is_traced_from_the_repository_alone(self):
        with tempfile.TemporaryDirectory() as made:
            out = Path(made) / 'new'; B.build(out, ['sting'], until='trace'); found = json.loads((out / 'sting/trace.json').read_text(encoding='utf-8'))
            self.assertEqual(found['name'], 'sting'); self.assertTrue((out / 'sting/diffuse.png').is_file())


class Plan(unittest.TestCase):
    def test_no_two_guns_share_a_part(self):
        parts = [B.procgun.resref(B.plan(gun)[2]) for gun in B.known()]; self.assertEqual(len(parts), len(set(parts)))
        for gun in B.known(): self.assertTrue((B.REPO / f'srn_weapon/{B.procgun.resref(B.plan(gun)[2])}.mdl').is_file(), gun)

    def test_what_a_step_needs_is_asked_for_before_any_work(self):
        with tempfile.TemporaryDirectory() as made, mock.patch.object(B, 'trace') as trace:
            with self.assertRaisesRegex(ValueError, '--blender, --old, --compiler, --addon'): B.build(Path(made) / 'a', ['colt'])
            Path(made, 'left').write_text('x')
            with self.assertRaisesRegex(FileExistsError, 'new folder'): B.build(made, ['colt'], until='trace')
            trace.assert_not_called()


class Steps(unittest.TestCase):
    def old_assets(self, made):
        from tools.itemkit import firearm_fx_pilot as fx
        for name, _ in (fx.OLD_FLASH, fx.OLD_CASING): path = Path(made) / 'old' / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_text('x')
        return Path(made) / 'old'

    def test_a_wrong_tool_is_refused_before_any_work(self):
        with tempfile.TemporaryDirectory() as made, mock.patch.object(B, 'trace') as trace:
            made = Path(made); old = self.old_assets(made); program = made / 'blender.exe'; program.write_text('x'); addon = made / 'addon'; addon.mkdir(); (addon / '__init__.py').write_text('x')
            for tools, why in (((made / 'no.exe', program, old, addon), '--blender'), ((program, program, made / 'none', addon), '--old'), ((program, made / 'no.exe', old, addon), '--compiler'), ((program, program, old, addon), 'bundled cleanmodels')):
                blender, compiler, assets, nvb = tools
                with self.assertRaisesRegex((FileNotFoundError, ValueError), why): B.build(made / 'new', ['colt'], blender, compiler, assets, nvb)
            trace.assert_not_called(); self.assertFalse((made / 'new').exists())

    def test_each_gun_of_a_build_gets_the_files_its_package_wants(self):
        with tempfile.TemporaryDirectory() as made:
            made = Path(made); shared = made / 'converted/resources'; shared.mkdir(parents=True); chrome, case = B.procgun.CHROME, B.procgun.CASES['pistol']; own = {}
            for gun, shows in (('colt', f'{chrome} {case}'), ('squirt', '')):
                _, item, part, _ = B.plan(gun); model = B.procgun.resref(part); own[gun] = {f'{model}.mdl', f'i{model}.tga', B.procgun.names(item, part)['texture'] + '.tga'}
                for name in own[gun]: (shared / name).write_text(shows)
            for name in (f'{chrome}.tga', f'{case}.mdl', f'{case}.tga'): own['colt'].add(name); (shared / name).write_text('x')
            for gun in own: B.handed(made, gun); self.assertEqual({p.name for p in (made / 'ready' / gun).iterdir()}, own[gun])

    def run_build(self, guns, trace=lambda *a: None, mesh=lambda *a: None, **more):
        done = []; fakes = {'trace': lambda base, out, folder: done.append(('trace', base)) or trace(base), 'mesh': lambda out, blender: done.append(('mesh', out.name)) or mesh(out.name),
                            'write': lambda gun, baked, converted, old: done.append(('write', gun, baked.name)), 'compiled': lambda converted, compiler, addon: done.append(('compile', str(addon))),
                            'usable': lambda last, blender, *more: blender, 'handed': lambda out, gun: done.append(('ready', gun))}
        with tempfile.TemporaryDirectory() as made, mock.patch.multiple(B, **fakes):
            try: return B.build(Path(made) / 'new', guns, 'blender', 'compiler', 'old', 'addon', jobs=1, **more), done
            except RuntimeError as error: return str(error), done

    def test_two_finishes_are_traced_once_and_written_twice(self):
        parts, done = self.run_build(['colt', 'colt-gunmetal', 'colt'])
        self.assertEqual(done, [('trace', 'colt'), ('mesh', 'colt'), ('write', 'colt', 'colt'), ('write', 'colt-gunmetal', 'colt'), ('compile', 'addon'), ('ready', 'colt'), ('ready', 'colt-gunmetal')]); self.assertEqual(parts['colt-gunmetal'], 'wbwsl_b_052')

    def test_a_failure_is_named_and_stops_the_next_step(self):
        why, done = self.run_build(['colt', 'sting', 'ak97'], mesh=lambda base: 'no solid' if base != 'sting' else None)
        self.assertIn('colt: no solid', why); self.assertIn('ak97: no solid', why); self.assertNotIn('sting', why); self.assertEqual({step for step, *_ in done}, {'trace', 'mesh'})

    def test_blender_does_not_see_this_pythons_packages(self):
        with mock.patch.dict(B.os.environ, {'PYTHONPATH': 'x', 'KEPT': 'y'}), mock.patch.object(B, 'ran', return_value=None) as ran: B.mesh(Path('out'), 'blender')
        command, log, env = ran.call_args[0]; self.assertNotIn('PYTHONPATH', env); self.assertEqual(env['KEPT'], 'y'); self.assertEqual(command[:4], ['blender', '-b', '-t', '4']); self.assertEqual(command[-4:], list(B.SHOTS))

    def test_relative_paths_are_the_callers_not_the_repositorys(self):
        here = os.getcwd()
        with tempfile.TemporaryDirectory() as made, mock.patch.object(B, 'ran', return_value=None) as ran, mock.patch.multiple(B, write=mock.DEFAULT, compiled=mock.DEFAULT, handed=mock.DEFAULT):
            made = Path(made).resolve(); (made / 'mine').mkdir()
            for name in ('mine/colt.png', 'mine/colt-mask.png', 'blender.exe'): (made / name).write_text('x')
            try: os.chdir(made); B.build('new', ['colt'], 'blender.exe', folder='mine', old=self.old_assets(made), until='model')
            finally: os.chdir(here)      # Windows cannot delete the current folder
            traced, meshed = (call.args[0] for call in ran.call_args_list)
            self.assertEqual(traced[-3:], [made / 'mine/colt.png', made / 'mine/colt-mask.png', made / 'new/colt']); self.assertEqual(meshed[0], made / 'blender.exe')

    def test_a_failed_command_leaves_its_last_lines(self):
        with tempfile.TemporaryDirectory() as made:
            log = Path(made) / 'log'; self.assertIn('the reason', B.ran([B.sys.executable, '-c', 'import sys; sys.exit("the reason")'], log)); self.assertIn('the reason', log.read_text())
            self.assertIsNone(B.ran([B.sys.executable, '-c', 'pass'], log))

    def test_a_tint_leaves_the_transparency(self):
        with tempfile.TemporaryDirectory() as made:
            path = Path(made) / 'i.tga'; Image.fromarray(np.full((4, 4, 4), 200, np.uint8), 'RGBA').save(path); B.tinted(path, (.5, 1., 2.)); self.assertEqual(Image.open(path).getpixel((1, 1)), (100, 200, 255, 200))


KEYED = '''newanim Fire wbwsl_b_001
  node dummy srn_top
    parent wbwsl_b_001
  endnode
  node emitter SRN_flash01
    parent wbwsl_b_001
    birthratekey 3
      0 0
      0.2500 40
      1 0
    endlist
  endnode
doneanim fire wbwsl_b_001
'''


class Compiled(unittest.TestCase):
    def checked(self, values, number=88, text=KEYED, **row):
        row = {'structure': True, 'metadata': True, 'positionMetres': 0., 'rotationDegrees': 0., 'otherMax': 0., 'invalidControllers': {'published': [], 'source': []}, 'notComparedControllers': [f'controller{number}'], **row}
        told = {'tolerances': rig_native.DEFAULT_TOLERANCES, 'headerDifferences': {}, 'staticRig': {'differences': []}, 'failures': ['fire'], 'clips': {'fire': row}}
        model = {'clips': {'fire': {'nodes': {'srn_flash01': {'controls': {number: {'times': [0., .25, 1.], 'values': values}}}, 'srn_top': {'controls': {}}}}}}
        with tempfile.TemporaryDirectory() as made, mock.patch.object(rig_native, 'compare', return_value=told), mock.patch.object(rig_native, 'load_model', return_value=model):
            source = Path(made) / 'a.mdl'; source.write_text(text); return B.wrong('binary', source)

    def test_a_thrown_knife_s_trail_keys_are_read_too(self):
        """Seen on 2026-12-31: the flying Throwing Knife was refused, because its clips also time the trail's lifetime, speed and frame rate."""
        for number, name in B.TIMED.items():
            source = KEYED.replace('birthratekey', f'{name}key'); self.assertEqual(B.birthrates(source, name), {('fire', 'srn_flash01'): [(0, 0), (.25, 40), (1, 0)]})
            with self.subTest(name): self.assertEqual(self.checked([[0.], [40.], [0.]], number=number, text=source), []); self.assertEqual(self.checked([[0.], [30.], [0.]], number=number, text=source), [f'fire: {name} of srn_flash01'])

    def test_birthrate_keys_are_read(self): self.assertEqual(B.birthrates(KEYED), {('fire', 'srn_flash01'): [(0, 0), (.25, 40), (1, 0)]})

    def test_timed_smoke_passes_only_with_the_keys_that_were_written(self):
        self.assertEqual(self.checked([[0.], [40.], [0.]]), []); self.assertEqual(self.checked([[0.], [30.], [0.]]), ['fire: birthrate of srn_flash01'])

    def test_any_other_difference_still_fails(self):
        keys = [[0.], [40.], [0.]]
        for row in ({'positionMetres': .01}, {'structure': False}, {'notComparedControllers': ['controller36', 'controller88']}, {'invalidControllers': {'published': ['srn_top:position:non-finite'], 'source': []}}):
            self.assertEqual(self.checked(keys, **row), ['fire'], row)

    def test_nothing_is_kept_when_one_model_is_wrong(self):
        def run(tools, jobs, timeout):
            for job in jobs: job['output'].write_text('binary')
            return {'results': [{'warnings': []} for _ in jobs]}
        with tempfile.TemporaryDirectory() as made, mock.patch.multiple(neverblender_mdl, run=run, toolchain=mock.DEFAULT), mock.patch.object(B, 'wrong', side_effect=lambda binary, source: ['fire'] if source.stem == 'b' else []) as wrong:
            made = Path(made); (made / 'ascii').mkdir(); (made / 'resources').mkdir()
            for name in 'ab': (made / f'ascii/{name}.mdl').write_text('ascii')
            with self.assertRaisesRegex(RuntimeError, 'b.mdl: fire'): B.compiled(made, 'blender', 'addon')
            self.assertEqual(list((made / 'resources').iterdir()), []); wrong.side_effect = lambda *a: []; B.compiled(made, 'blender', 'addon')
            self.assertEqual(sorted(p.name for p in made.rglob('*.mdl') if p.parent.name == 'resources'), ['a.mdl', 'b.mdl']); self.assertEqual(sorted(p.name for p in made.iterdir()), ['ascii', 'resources'])


if __name__ == '__main__': unittest.main()
