"""The local job is one connected graph from a cut-out reference to a textured model at its triangle target."""
import importlib.util
import json
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from . import fresh, local

IMAGING = importlib.util.find_spec('PIL') is not None and importlib.util.find_spec('numpy') is not None


class FreshFolderTests(unittest.TestCase):
    def test_a_folder_appears_only_when_its_work_finished_and_a_failure_does_not_block_the_retry(self):
        with tempfile.TemporaryDirectory() as root:
            target = Path(root) / 'made'
            with self.assertRaisesRegex(ValueError, 'no roughness'):
                with fresh(target) as staging:
                    (staging / 'model.glb').write_bytes(b'x')
                    raise ValueError('no roughness map')
            self.assertFalse(target.exists())
            with fresh(target) as staging:  # the retry starts clean: the first attempt's file is gone
                self.assertEqual(list(staging.iterdir()), []); (staging / 'report.json').write_text('{}', encoding='utf-8')
            self.assertEqual([path.name for path in Path(root).iterdir()], ['made']); self.assertTrue((target / 'report.json').is_file())
            with self.assertRaisesRegex(ValueError, 'fresh folder'):
                with fresh(target):
                    pass


class GraphTests(unittest.TestCase):
    def setUp(self):
        self.graph = local.compile_local('envkit-local/t/reference.png', 7, 3000, 'envkit-local/t')

    def test_every_link_names_an_existing_node(self):
        for node in self.graph.values():
            for value in node['inputs'].values():
                if isinstance(value, list) and len(value) == 2 and isinstance(value[0], str):
                    self.assertIn(value[0], self.graph)

    def test_the_reference_is_cut_out_before_conditioning_and_each_stage_has_its_own_seed(self):
        self.assertEqual(self.graph['3']['inputs']['masks'], ['2', 0]); self.assertEqual(self.graph['2']['inputs']['mask'], ['1', 1])
        self.assertEqual(self.graph['20']['inputs']['image'], ['3', 0])
        # The field of view is measured from that same cut-out, not guessed.
        self.assertEqual((self.graph['5']['inputs']['image'], self.graph['20']['inputs']['camera_angle_x']), (['3', 0], ['6', 0]))
        seeds = [node['inputs']['seed'] for node in self.graph.values() if node['class_type'] == 'KSampler']
        self.assertEqual(sorted(seeds), [7, 8, 9, 10])
        self.assertEqual(self.graph['26']['inputs']['resolution'], '32')  # a choice: the server refuses the number 32

    def test_the_saved_model_is_the_decimated_mesh_with_maps_baked_from_the_dense_one(self):
        self.assertEqual(self.graph['51']['inputs']['target_face_count'], 3000)
        self.assertEqual(self.graph['52']['inputs']['mesh'], ['51', 0])
        self.assertEqual((self.graph['53']['inputs']['mesh'], self.graph['53']['inputs']['reference_mesh']), (['52', 0], ['33', 0]))
        self.assertEqual((self.graph['54']['inputs']['low_poly'], self.graph['54']['inputs']['high_poly']), (['52', 0], ['33', 0]))
        self.assertEqual(self.graph['56']['inputs'], {'mesh': ['55', 0], 'filename_prefix': 'envkit-local/t/model'})
        # One skin, not the two shells that tore the first trash can apart, and a spare of it at a high count.
        self.assertEqual(self.graph['50']['inputs']['sign_mode'], 'solid')
        # A coarse grid, so the walls come out thicker than the model's edges are long (the dish: 512 left it in tatters).
        self.assertEqual((self.graph['50']['inputs']['resolution'], self.graph['50']['inputs']['band']), (192, 2.0))
        self.assertEqual((self.graph['57']['inputs']['mesh'], self.graph['57']['inputs']['target_face_count']), (['50', 0], local.MASTER_TRIANGLES))
        self.assertEqual(self.graph['58']['inputs']['filename_prefix'], 'envkit-local/t/master')
        saved = sorted(node['inputs']['filename_prefix'].rsplit('/', 1)[1] for node in self.graph.values() if node['class_type'] == 'SaveImage')
        self.assertEqual(saved, sorted(local.MAPS))

    def test_a_triangle_target_outside_the_kit_range_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'triangle target'):
            local.compile_local('envkit-local/t/reference.png', 7, 250000, 'envkit-local/t')

    def test_the_fine_remesh_grid_is_taken_only_with_enough_triangles(self):
        fine = local.compile_local('envkit-local/t/reference.png', 7, local.FINE_TRIANGLES, 'envkit-local/t', remesh=local.REMESH_FINE)
        self.assertEqual([node['inputs']['resolution'] for node in fine.values() if node['class_type'] == 'RemeshMesh'], [local.REMESH_FINE])
        self.assertEqual([node['inputs']['resolution'] for node in self.graph.values() if node['class_type'] == 'RemeshMesh'], [local.REMESH])
        with self.assertRaisesRegex(ValueError, 'remesh grid'):
            local.compile_local('envkit-local/t/reference.png', 7, local.FINE_TRIANGLES - 1, 'envkit-local/t', remesh=local.REMESH_FINE)
        with self.assertRaisesRegex(ValueError, 'remesh grid'):
            local.compile_local('envkit-local/t/reference.png', 7, 40000, 'envkit-local/t', remesh=512)


@unittest.skipUnless(IMAGING, 'needs Pillow and numpy')
class MatteTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(); self.addCleanup(self.folder.cleanup); self.root = Path(self.folder.name)

    def test_the_background_goes_but_white_inside_the_object_stays(self):
        from PIL import Image, ImageDraw
        image = Image.new('RGB', (64, 64), (252, 252, 252)); draw = ImageDraw.Draw(image)
        draw.rectangle([16, 16, 47, 47], fill=(40, 60, 200)); draw.rectangle([28, 28, 35, 35], fill=(255, 255, 255))  # a white mark on the bin
        source = self.root / 'ref.png'; image.save(source)
        with Image.open(local.matte(source, self.root / 'out' / 'ref.png')) as cut:
            alpha = cut.getchannel('A')
            self.assertEqual((alpha.getpixel((2, 2)), alpha.getpixel((20, 20)), alpha.getpixel((31, 31))), (0, 255, 255))

    def test_every_attempt_keeps_its_own_record_and_none_is_written_over(self):
        import json
        from unittest import mock
        from PIL import Image, ImageDraw
        image = Image.new('RGB', (64, 64), (252, 252, 252)); ImageDraw.Draw(image).rectangle([16, 16, 47, 47], fill=(40, 60, 200))
        source = self.root / 'ref.png'; image.save(source)
        bound = {'comfyInput': str(self.root / 'in'), 'comfyOutput': str(self.root / 'out')}; output = self.root / 'models' / 'bin'

        class Idle:
            def request(self, path):
                return {'queue_running': [], 'queue_pending': []}

        def timed_out(client, graph, token, record, deadline, **options):
            record['promptId'] = 'p-1'; raise ValueError('The job did not finish in time')

        def finished(client, graph, token, record, deadline, **options):
            made = self.root / 'out' / local.SUBFOLDER / token; made.mkdir(parents=True)
            for name in ('model_00001_.glb', *(f'{kind}_00001_.png' for kind in local.MAPS)):
                (made / name).write_bytes(b'x')
        with mock.patch('tools.headkit.design.dispatch', timed_out), self.assertRaisesRegex(ValueError, 'in time'):
            local.make(Idle(), bound, 'bin', source, 7, 3000, output)
        first = list(output.parent.glob('bin.failed-*.json')); self.assertEqual(len(first), 1); kept = first[0].read_bytes()
        self.assertEqual((json.loads(kept)['state'], json.loads(kept)['promptId'], output.exists()), ('failed', 'p-1', False))
        measured = {'pieces': 1, 'warnings': []}
        with mock.patch('tools.headkit.design.dispatch', finished), mock.patch.object(local, 'walls', return_value=measured):  # the retry is not blocked, and names itself apart
            self.assertEqual(local.make(Idle(), bound, 'bin', source, 7, 3000, output)['state'], 'complete')
        self.assertEqual(first[0].read_bytes(), kept)  # the timed-out job can still be traced by its own record
        kept_record = json.loads((output.parent / 'bin.json').read_text(encoding='utf-8'))
        self.assertEqual((kept_record['state'], kept_record['walls']), ('complete', measured))
        self.assertEqual((kept_record['cutOut']['openings'], kept_record['cutOut']['warnings']), (0.0, []))
        # A model the thin-wall check cannot read is still a made model: the check's error is recorded, not the job failed.
        other = output.parent / 'bin2'
        with mock.patch('tools.headkit.design.dispatch', finished), mock.patch.object(local, 'walls', side_effect=ValueError('no whole faces')):
            made = local.make(Idle(), bound, 'bin', source, 7, 3000, other)
        self.assertEqual((made['state'], made['walls']['error'], other.is_dir(), (output.parent / 'bin2.json').is_file()), ('complete', 'no whole faces', True, True))
        self.assertEqual(sorted(path.name for path in output.iterdir()), ['model.glb', *sorted(f'texture_0_{kind}.png' for kind in local.MAPS)])
        with mock.patch('tools.headkit.design.dispatch', finished), self.assertRaisesRegex(ValueError, 'Fresh output folder'):
            local.make(Idle(), bound, 'bin', source, 7, 3000, output)

    def test_walls_are_measured_and_a_scrap_beside_the_prop_is_warned_of(self):
        import numpy as np
        from tools.test_thin_walls import outward, plate, write_glb
        vertices, faces = plate(20, 0.1); scrap, few = plate(2, 0.1)
        write_glb(self.root / 'one.glb', *outward(vertices, faces))
        write_glb(self.root / 'two.glb', *outward(np.concatenate([vertices, scrap + [3.0, 0, 0]]), np.concatenate([faces, few + len(vertices)])))
        found = local.walls(self.root / 'one.glb')
        self.assertEqual((found['pieces'], found['warnings']), (1, [])); self.assertGreater(found['wallOverEdge'], 1.5)
        said = local.walls(self.root / 'two.glb')['warnings']
        self.assertEqual(len(said), 1); self.assertIn('2 separate pieces', said[0])

    def test_specks_the_fill_left_are_not_part_of_the_subject(self):
        import numpy as np
        from PIL import Image
        picture = np.full((200, 200, 3), 255, np.uint8); picture[60:140, 60:140] = (90, 60, 40)
        picture[0:2, 30:34] = (200, 200, 200); picture[150:153, 30:33] = (215, 215, 215)  # a border fringe and a shadow fleck
        picture[20:50, 150:180] = (40, 60, 90)  # a second part of the prop, drawn apart: kept
        source = self.root / 'specks.png'; Image.fromarray(picture).save(source)
        with Image.open(local.matte(source, self.root / 'specks-out.png')) as cut:
            alpha = np.asarray(cut.getchannel('A')) > 0
        self.assertEqual(int(alpha.sum()), 78 * 78 + 28 * 28)  # each part less the one pixel of its edge
        self.assertTrue(local.subject(Image.fromarray(picture))[0, 31])  # the plain subject still has them, as the built props' guard needs

    def test_background_seen_through_the_prop_is_cut_out_and_white_on_the_prop_is_kept(self):
        import numpy as np
        from PIL import Image
        picture = np.full((300, 300, 3), 250, np.uint8); picture[50:250, 50:250] = (90, 60, 40)
        picture[80:140, 80:140] = 250  # an opening: the background, flat
        noise = np.random.default_rng(1).integers(-12, 6, (60, 60, 1)); picture[160:220, 160:220] = np.clip(246 + noise, 0, 255)  # a pale label, uneven
        source = self.root / 'holes.png'; Image.fromarray(picture).save(source)
        with Image.open(local.matte(source, self.root / 'holes-out.png')) as cut:
            alpha = np.asarray(cut.getchannel('A')) > 0
        self.assertFalse(alpha[85:135, 85:135].any()); self.assertTrue(alpha[160:220, 160:220].all())
        # What was cut is reported, and a cut that may have taken a pale part of the prop is warned of.
        cut = {}; local.matte(source, self.root / 'holes-out2.png', report=cut)
        self.assertEqual((cut['openings'], cut['specks'], cut['warnings']), (0.09, 0.0, []))
        picture[60:240, 60:150] = 250; Image.fromarray(picture).save(source)  # a blank white door, flat as the background
        cut = {}; local.matte(source, self.root / 'holes-out3.png', report=cut)
        self.assertGreater(cut['openings'], local.OPENED); self.assertIn('pale part of the prop', cut['warnings'][0])
        self.assertTrue(local.subject(Image.fromarray(picture))[100, 100])

    def test_an_image_with_no_plain_background_is_refused(self):
        from PIL import Image
        source = self.root / 'full.png'; Image.new('RGB', (32, 32), (10, 10, 10)).save(source)
        with self.assertRaisesRegex(ValueError, 'matte kept'):
            local.matte(source, self.root / 'full-out.png')


class RunTests(unittest.TestCase):
    """Several props made one after another by the command (`envkit local`)."""
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(); self.addCleanup(self.folder.cleanup); self.root = Path(self.folder.name)
        self.references = self.root / 'references'; self.references.mkdir()
        for name in ('keg-s101-b0.png', 'stool.png', 'stool-high-s101-b0.png', 'sofa-s101-b0.png', 'sofa-s202-b0.png'):
            (self.references / name).write_bytes(b'png')

    def test_a_prop_has_one_reference_and_a_count(self):
        self.assertEqual(local.chosen(self.references, 'keg').name, 'keg-s101-b0.png')
        self.assertEqual(local.chosen(self.references, 'stool').name, 'stool.png')  # not stool-high's, whose name begins the same
        for name, said in (('sofa', 'found 2: sofa-s101-b0.png, sofa-s202-b0.png'), ('lamp', 'found 0')):
            with self.assertRaisesRegex(ValueError, f'One reference of {name} is wanted.*{said}'):
                local.chosen(self.references, name)
        with self.assertRaises(ValueError) as two:  # two seeds: no crop lies there, so nothing points at another folder
            local.chosen(self.references, 'sofa')
        self.assertNotIn('references/selected', str(two.exception))
        (self.references / 'keg.png').write_bytes(b'png')  # a run folder: the sheet crop beside the reference drawn from it
        with self.assertRaisesRegex(ValueError, r'found 2: keg-s101-b0.png, keg.png \(a run folder holds the sheet crop.*references/selected'):
            local.chosen(self.references, 'keg')
        (self.references / 'keg.png').unlink()
        self.assertEqual((local.wanted('keg', 3000), local.wanted('booth:12000', 3000)), (('keg', 3000), ('booth', 12000)))
        for text in ('', ':3000', 'keg:many'):
            with self.assertRaisesRegex(ValueError, 'name\\[:triangles\\]'):
                local.wanted(text, 3000)

    def test_props_are_made_in_turn_a_made_one_is_kept_and_a_failure_stops_or_is_passed_over(self):
        calls, lines = [], []

        def make(client, bound, name, reference, seed, triangles, output, *, deadline, remesh):
            calls.append((name, reference.name, seed, triangles, output.name, remesh))
            if name == 'stool':
                raise ValueError('ComfyUI refused the job' if not self.busy else 'ComfyUI is busy; nothing submitted')
            output.mkdir(parents=True)
            return {'state': 'complete', 'walls': {'faces': 2990, 'pieces': 2, 'warnings': ['2 separate pieces']}, 'cutOut': {'warnings': ['a pale part']}}
        jobs = [('keg', 12000), ('stool', 12000), ('stool-high', 15000)]; self.busy = False
        bound = {'comfyInput': str(self.root), 'comfyOutput': str(self.references)}
        run = lambda **said: local.run('client', bound, jobs, self.references, self.root / 'local', 'l1', prefix='hs-', say=lines.append, **said)
        with mock.patch.object(local, 'make', make):
            with self.assertRaisesRegex(ValueError, 'ComfyUI refused the job'):  # the first failure stops the run
                run()
            self.assertEqual([call[0] for call in calls], ['keg', 'stool']); calls.clear(); lines.clear()
            self.assertEqual(run(keep_going=True, fine=True, seed=7), ['stool'])
            self.assertEqual(calls, [('stool', 'stool.png', 7, 12000, 'hs-stool-l1', local.REMESH_FINE), ('stool-high', 'stool-high-s101-b0.png', 7, 15000, 'hs-stool-high-l1', local.REMESH_FINE)])
            told = [json.loads(line) for line in lines]
            self.assertEqual([(one['asset'], one['state']) for one in told], [('keg', 'kept'), ('stool', 'failed'), ('stool-high', 'complete')])  # the keg was made by the run before
            self.assertEqual((told[2]['faces'], told[2]['warnings']), (2990, ['2 separate pieces', 'a pale part']))
            # A kept prop is not made again whatever is asked now: its line says where its record differs, and its reference is not looked for.
            self.assertNotIn('differs', told[0]); (self.references / 'keg-s202-b0.png').write_bytes(b'png'); lines.clear(); calls.clear()
            (self.root / 'local' / 'hs-keg-l1.json').write_text(json.dumps({'triangles': 3000, 'remesh': local.REMESH, 'seed': 7}), encoding='utf-8')
            self.assertEqual(run(keep_going=True, fine=True, seed=7), ['stool'])
            self.assertEqual(json.loads(lines[0])['differs'], {'triangles': [3000, 12000], 'remesh': [local.REMESH, local.REMESH_FINE]})
            (self.references / 'keg-s202-b0.png').unlink()
            (self.root / 'local' / 'hs-keg-l1.json').write_text('{"triangles": 30', encoding='utf-8'); lines.clear()  # a record cut short: kept, and said
            self.assertEqual(run(keep_going=True), ['stool']); self.assertEqual(json.loads(lines[0])['warnings'], ['hs-keg-l1.json could not be read, so what the prop was made with is not known'])
            for wrong, said in (({'comfyInput': str(self.root)}, 'comfyOutput'), ({**bound, 'comfyInput': str(self.root / 'moved')}, 'comfyInput')):
                with self.assertRaisesRegex(ValueError, f'missing or no folder: {said}$'):  # before the first job, not after it
                    local.run('client', wrong, jobs, self.references, self.root / 'local', 'l1', prefix='hs-', say=lines.append)
            self.busy = True; (self.root / 'local' / 'hs-stool-high-l1').rmdir(); calls.clear()
            with self.assertRaisesRegex(ValueError, 'ComfyUI is busy'):  # a busy server stops the run whatever is asked: nothing after it would be sent
                run(keep_going=True)
            self.assertEqual([call[0] for call in calls], ['stool'])
            with self.assertRaisesRegex(ValueError, 'One reference of lamp'):  # every reference is found before the first job is sent
                local.run('client', bound, [('keg', 3000), ('lamp', 3000)], self.references, self.root / 'other', 'l1', say=lines.append)
            self.assertFalse((self.root / 'other').exists())
            # A count the job would refuse, and a prop named twice, are found before the first job and not five minutes in.
            calls.clear()
            for asked, fine, said in (([('keg', 12000), ('sofa', 6000)], True, 'sofa:6000'), ([('keg', 100)], False, 'keg:100'), ([('keg', 3000), ('keg', 6000)], False, 'named once in a run: keg')):
                with self.assertRaisesRegex(ValueError, said):
                    local.run('client', bound, asked, self.references, self.root / 'counts', 'l1', fine=fine, say=lines.append)
            self.assertEqual(calls, [])
            with self.assertRaisesRegex(ValueError, 'A run and a prefix'):
                local.run('client', bound, jobs, self.references, self.root / 'local', 'L 1', say=lines.append)

    def test_the_command_reaches_its_run_and_refuses_a_prop_the_set_states_the_same(self):
        # Asked for through the command line itself: its first option for the attempt's label was named --run, which
        # is where every command keeps its own function, and the command could not be called at all (2026-12-04).
        from . import __main__ as command
        sheet = str(Path(__file__).with_name('sets') / 'happenstance.json')
        asked = ['local', '--set', sheet, '--references', str(self.references), '--bindings', str(self.root / 'none.json'), '--output', str(self.root / 'local'), '--attempt', 'l1']
        with self.assertRaisesRegex(ValueError, r'security-camera \(same as stuffer-shack/security-camera\)'):
            command.main([*asked, '--asset', 'security-camera'])
        (self.root / 'none.json').write_text('{}', encoding='utf-8'); (self.references / 'dartboard-s101-b0.png').write_bytes(b'png')
        with mock.patch.object(local, 'run', return_value=['dartboard']) as ran, mock.patch('tools.headkit.comfy.Client'), self.assertRaisesRegex(ValueError, '1 of 1 props were not made: dartboard'):
            command.main([*asked, '--asset', 'dartboard:6000', '--fine', '--prefix', 'hs-'])
        self.assertEqual((ran.call_args.args[2:6], ran.call_args.kwargs['fine'], ran.call_args.kwargs['prefix']), (([('dartboard', 6000)], str(self.references), str(self.root / 'local'), 'l1'), True, 'hs-'))


if __name__ == '__main__':
    unittest.main()
