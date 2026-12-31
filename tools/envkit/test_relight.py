import contextlib
import io
import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest import mock

import numpy as np

from tools.envkit import catalog, convert, placeables, relight

LAMP = {'colour': 1, 'at': [0.0, 0.0, 1.0]}
MODEL = '''newmodel ek_x
beginmodelgeom ek_x
node dummy ek_x
  parent NULL
endnode
node trimesh ek_x_m0
  parent ek_x
  bitmap ek_x
  shadow 0
  verts 4
    0 0 0
    1 0 0
    1 0 1
    0 0 1
  tverts 4
    0 0 0
    1 0 0
    1 1 0
    0 1 0
  normals 4
    0 -1 0
    0 -1 0
    0 -1 0
    0 -1 0
  faces 2
    0 1 2 1 0 1 2 1
    0 2 3 1 0 2 3 1
endnode
endmodelgeom ek_x
donemodel ek_x
'''
# The same mesh as the compiler writes it back: its lines indented, its vertices in another order, each face begun at another corner.
BACK = '''# Rewritten by cleanmodels
newmodel ek_x
beginmodelgeom ek_x
    node dummy ek_x
        parent NULL
    endnode
    node trimesh ek_x_m0
        parent ek_x
        #part-number 1
        bitmap ek_x
        shadow 0
        verts 4
            0 0 1
            1 0 1
            1 0 0
            0 0 0
        faces 2
            2 1 3 1 2 1 3 1
            0 3 1 1 0 3 1 1
        tverts 4
            0 1 0
            1 1 0
            1 0 0
            0 0 0
        normals 4
            -0 -1 0
            0 -1 0
            0 -1 0
            0 -1 0
    endnode
endmodelgeom ek_x
donemodel ek_x
'''
TABLE = ('2DA V2.0\n\n      Label                    StrRef ModelName     LightColor LightOffsetX LightOffsetY LightOffsetZ SoundAppType ShadowSize BodyBag LowGore Reflection  Static \n'
         '0     Armoire                  5645   PLC_A01       ****       ****         ****         ****         13           1          0       ****    ****        1      \n')


class RelightTests(unittest.TestCase):
    def test_a_face_left_open_between_its_blocked_ends_is_told(self):
        # A box a metre wide with a block at each end: its corners are held and its front is walked into (review of PR 337, 2026-12-31).
        box = np.array([[x, y, z] for z in (0.0, 1.75) for y in (0.0, 0.5) for x in (0.0, 1.0)]); front = [[0, 1, 5], [0, 5, 4]]
        ends = [[[0, 0], [0.04, 0], [0.04, 0.5], [0, 0.5]], [[0.96, 0], [1, 0], [1, 0.5], [0.96, 0.5]]]; whole = [[[0, 0], [1, 0], [1, 0.5], [0, 0.5]]]
        def text(corners, node='ek_x_m0'):
            rows = [f'node trimesh {node}', '  bitmap ek_x', '  verts 8', *(f'    {x} {y} {z}' for x, y, z in corners), '  tverts 1', '    0 0 0']
            return '\n'.join([*rows, '  faces 2', *(f'    {a} {b} {c} 1 0 0 0 0' for a, b, c in front), 'endnode', 'endmodelgeom ek_x'])
        self.assertEqual(len(convert.outside(box, ends, convert.BLOCK_SLACK)), 0)
        found = relight.open_faces(text(box), 'ek_x', ends); self.assertLess(found[0], 0.25); self.assertGreater(found[2], 0.75); self.assertEqual((found[1], found[3]), (0.0, 0.0))
        self.assertIsNone(relight.open_faces(text(box), 'ek_x', whole))
        self.assertIsNone(relight.open_faces(text(box * [1, 1, 0.2]), 'ek_x', ends))  # a sill under the knee is stepped over
        self.assertIsNone(relight.open_faces(text(box + [0, 0, 3]), 'ek_x', ends))  # and what hangs over head height is walked under
        self.assertIsNone(relight.open_faces(text(box), 'ek_x', [[[0, 0.08], [1, 0.08], [1, 0.5], [0, 0.5]]]))  # a face a hand out of its block
        self.assertIsNone(relight.open_faces(text(box, 'ek_x_halo0'), 'ek_x', ends))  # the glow round a lamp is no wall

    def test_the_conversion_notes_a_face_left_open(self):
        from tools.envkit import __main__ as command
        models = {name: {'source': 'local/a', 'height': 1.0, **said} for name, said in (('ek_a', {'blocks': [[[0, 0], [1, 0], [1, 1]]]}), ('ek_b', {}))}
        def placeable(name, model, maps, source, *rest, **said):
            source.mkdir(parents=True); (source / f'{name}.mdl').write_text('', encoding='cp1252'); return {'blankPanels': []}
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(convert, 'load_models', return_value=models), mock.patch.object(command, '_generated', return_value=(Path(folder), {})), \
                mock.patch.object(command, '_crunch', return_value=None), mock.patch.object(convert, 'placeable', side_effect=placeable), mock.patch.object(convert, 'compile_placeable', return_value=[]), \
                mock.patch.object(relight, 'open_faces', return_value=[0.2, 0.0, 0.8, 0.0]) as asked, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as noted:
            command.command_game(Namespace(models='set.json', root=folder, output=str(Path(folder) / 'out'), model=[]))
            told = {name: json.loads((Path(folder) / 'out' / name / 'report.json').read_text(encoding='utf-8')) for name in models}
        self.assertEqual((told['ek_a']['openFaces'], 'openFaces' in told['ek_b'], asked.call_count), ([0.2, 0.0, 0.8, 0.0], False, 1))
        self.assertEqual(noted.getvalue().count('note: '), 1); self.assertIn('note: part of ek_a stands outside its blocks, within x 0.2 to 0.8', noted.getvalue())

    def test_a_model_is_the_same_whatever_order_its_vertices_are_listed_in(self):
        before, after = relight.meshes(MODEL), relight.meshes(BACK)
        self.assertEqual(sum(before['ek_x_m0']['triangles'].values()), 2); self.assertEqual(relight.differences(before, after), [])
        self.assertEqual(relight.differences(before, relight.meshes(BACK.replace('2 1 3 1 2 1 3 1', '2 3 1 1 2 3 1 1'))), ['ek_x_m0 has 1 triangles it lost and 1 it gained, of 2'])  # a face turned over
        self.assertEqual(relight.differences(before, relight.meshes(BACK.replace('            1 1 0\n', '            1 0.9 0\n'))), ['ek_x_m0 has 2 triangles it lost and 2 it gained, of 2'])  # a picture moved
        self.assertEqual(relight.differences(before, relight.meshes(BACK.replace('shadow 0', 'shadow 1'))), ['ek_x_m0 says otherwise of shadow'])
        self.assertEqual(relight.differences(before, relight.meshes(BACK.replace('bitmap ek_x', 'bitmap ek_y'))), ['ek_x_m0 says otherwise of bitmap'])
        lit = relight.meshes(convert.relit(BACK, 'ek_x', LAMP)); self.assertEqual(lit['ek_x_l0']['kind'], 'light')
        self.assertEqual(relight.differences(before, lit), ['ek_x_l0 is new']); self.assertEqual(relight.differences(before, lit, added=['ek_x_l0']), [])
        self.assertEqual(relight.differences(lit, before), ['ek_x_l0 is gone'])
        with self.assertRaisesRegex(ValueError, 'named twice'):
            relight.meshes(MODEL.replace('node dummy ek_x', 'node dummy ek_x_m0'))
        # A sliver with two corners alike is the same triangle from whichever corner it is listed (review of PR 275).
        sliver = lambda face: relight.meshes('node trimesh s\n verts 3\n 0 0 0\n 0 0 0\n 1 0 0\n faces 1\n ' + face + '\nendnode\n')
        self.assertEqual(relight.differences(sliver('0 1 2 1 0 0 0 1'), sliver('1 2 0 1 0 0 0 1')), []); self.assertEqual(relight.differences(sliver('0 1 2 1 0 0 0 1'), sliver('2 0 1 1 0 0 0 1')), [])

    def test_what_a_model_says_of_itself_and_its_animations_are_read(self):
        fire = convert.model_text('ek_x', np.zeros((3, 3)), np.tile([0, 0, 1.0], (3, 1)), np.zeros((3, 2)), np.array([[0, 1, 2]]), fire=[{'at': [0, 0, 1], 'width': 0.5}])
        self.assertEqual(relight.header('# a comment\nnewmodel ek_x\n  classification   character\nbeginmodelgeom ek_x\nnode dummy ek_x\n'), ['newmodel ek_x', 'classification character'])
        had = relight.animations(fire); self.assertEqual(list(had), ['on', 'off2on', 'on2off', 'off']); self.assertEqual(sorted(had['on2off']), ['', 'ek_x', 'ek_x_f0'])
        self.assertIn('birthratekey 2', had['on2off']['ek_x_f0']); self.assertEqual(had['on'][''], ['length 0.0333333', 'transtime 0', 'animroot ek_x'])
        lit = relight.animations(convert.relit(fire, 'ek_x', LAMP)); self.assertIn('ek_x_l0', lit['on']); self.assertEqual(relight.animations(convert.relit(fire, 'ek_x', LAMP), leave=['ek_x_l0']), had)
        # A model that had a fire keeps the keys that put it out: one compiled without them is refused, though its geometry is whole.
        with tempfile.TemporaryDirectory() as folder:
            pack = Path(folder) / 'ek_x.mdl'; pack.write_bytes(b'old'); state = {}

            def compiled(source, output):
                state['source'] = Path(source).read_text(encoding='cp1252'); Path(output).mkdir(parents=True, exist_ok=True); (Path(output) / 'ek_x.mdl').write_bytes(b'new'); return [Path(output) / 'ek_x.mdl']
            for back, why in ((lambda source: source, None), (lambda source: source.replace('      0.0333333 0\n', '      0.0333333 10\n', 1), 'came out with these animations changed by more than its light: on2off')):
                read = lambda model, target, tool=None: fire if Path(model).read_bytes() == b'old' else back(state['source'])
                with mock.patch.object(convert, 'compile_placeable', side_effect=compiled), mock.patch.object(relight, 'decompiled', side_effect=read):
                    if why:
                        with self.assertRaisesRegex(ValueError, why):
                            relight.relight('ek_x', LAMP, pack, Path(folder) / 'work', tool='cleanmodels')
                    else:
                        self.assertEqual(relight.relight('ek_x', LAMP, pack, Path(folder) / 'work', tool='cleanmodels')[1]['had'], False)

    def scratch(self, folder, light=LAMP):
        repo = Path(folder); (repo / 'pack').mkdir(); (repo / 'tables').mkdir(); (repo / 'docs').mkdir(); (repo / 'sets').mkdir()
        (repo / 'pack' / 'ek_x.mdl').write_bytes(b'\0\0\0\0old'); text, rows = placeables.register(TABLE, [{'model': 'ek_x', 'label': 'Shop, Lamp', 'sound': 28, 'light': {'colour': 1, 'at': [0, 0, 1]}}])
        (repo / 'tables' / 'placeables.2da').write_bytes(text.encode('cp1252'))
        entry = {'row': rows['ek_x'], 'model': 'ek_x', 'label': '[envkit]Shop, Lamp', 'pack': 'pack', 'madeBy': 'envkit', 'source': 'sets/shop-game.json', 'provenance': 'Shop', 'added': '2026-12-17'}
        data = {'schemaVersion': 1, 'kind': catalog.KIND, 'baseline': {'placeables': {'table': 'tables/placeables.2da', 'lastImportedRow': 0}, 'tilesets': {}}, 'placeables': [entry], 'tileGroups': []}
        catalog.save(repo / 'docs' / 'catalog.json', data)
        placed = {'label': 'Shop, Lamp', 'sound': 28, **({'light': light} if light else {})}
        (repo / 'sets' / 'shop-game.json').write_text(json.dumps({'models': {'ek_x': {'source': 'models/x', 'height': 1.0, 'placeable': placed}}}), encoding='utf-8')
        return repo, Namespace(models=[str(repo / 'sets' / 'shop-game.json')], model=[], work=str(repo / 'work'), repo=str(repo), pack='pack', table='tables/placeables.2da', catalog='docs/catalog.json')

    def tools(self, back):
        """The compiler and the decompiler stood in for: a compile leaves a binary, a decompile of the pack's model gives
        BACK and one of the new model gives `back(source text)`."""
        state = {}

        def compiled(source, output):
            state['source'] = Path(source).read_text(encoding='cp1252'); Path(output).mkdir(parents=True, exist_ok=True)
            (Path(output) / Path(source).name).write_bytes(b'\0\0\0\0new'); return [Path(output) / Path(source).name]

        def decompiled(model, target, tool=None):
            return BACK if Path(model).read_bytes().endswith(b'old') else back(state['source'])
        return mock.patch.object(convert, 'compile_placeable', side_effect=compiled), mock.patch.object(relight, 'decompiled', side_effect=decompiled), mock.patch.object(relight, '_tool', return_value='cleanmodels')

    def test_a_light_named_in_a_row_becomes_a_node_of_the_model_and_the_row_and_catalog_say_so(self):
        with tempfile.TemporaryDirectory() as folder:
            repo, args = self.scratch(folder); one, two, three = self.tools(lambda source: source)
            self.assertEqual(placeables.lit((repo / 'tables' / 'placeables.2da').read_bytes().decode('cp1252')), {'ek_x': '1'})
            with one, two, three, contextlib.redirect_stdout(io.StringIO()) as said:
                relight.command(args)
            told = [json.loads(line) for line in said.getvalue().splitlines()]
            self.assertEqual(told[0], {'model': 'ek_x', 'node': 'ek_x_l0', 'meshes': 1, 'triangles': 2, 'had': False}); self.assertEqual(told[-1], {'models': 1, 'triangles': 2, 'hadNode': []})
            self.assertEqual((repo / 'pack' / 'ek_x.mdl').read_bytes(), b'\0\0\0\0new')
            text = (repo / 'tables' / 'placeables.2da').read_bytes().decode('cp1252'); self.assertEqual(placeables.lit(text), {}); self.assertEqual(placeables.sounds(text)['ek_x'], 28)
            self.assertEqual(catalog.load(repo / 'docs' / 'catalog.json')['placeables'][0]['cast'], 'ek_x_l0')
            source = (repo / 'work' / 'ek_x' / 'source' / 'ek_x.mdl').read_text(encoding='cp1252')
            self.assertEqual(source.count('node light ek_x_l0'), 5); self.assertIn('position 0.00000 0.00000 1.00000', source)
            with self.assertRaisesRegex(ValueError, 'holds files already'):  # the work is kept, and not written over
                relight.command(args)

    def test_nothing_is_written_when_a_model_comes_out_changed_by_more_than_its_light(self):
        for back, why in ((lambda source: source.replace('2 1 3 1 2 1 3 1', '2 3 1 1 2 3 1 1'), 'came out changed by more than its light'),
                          (lambda source: BACK, 'compiled without its light node'),
                          # what the geometry's comparison does not read: the model's own lines before it (review of PR 275)
                          (lambda source: source.replace('newmodel ek_x\n', 'newmodel ek_x\nclassification tile\n', 1), 'came out saying otherwise of itself before its geometry: classification tile'),
                          # the node is left out of that comparison, so what it says is held to what was written (review of PR 275)
                          (lambda source: source.replace('position 0.00000 0.00000 1.00000', 'position 0 0 0', 1), 'compiled with a light of another position than it was given'),
                          (lambda source: source.replace('  color 1.000 1.000 1.000\n', '', 1).replace('  radius 12\n', '  radius 5\n', 1), 'compiled with a light of another color, radius than it was given')):
            with tempfile.TemporaryDirectory() as folder:
                repo, args = self.scratch(folder); one, two, three = self.tools(back); table = (repo / 'tables' / 'placeables.2da').read_bytes(); listed = (repo / 'docs' / 'catalog.json').read_bytes()
                with one, two, three, contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, why):
                    relight.command(args)
                self.assertEqual((repo / 'pack' / 'ek_x.mdl').read_bytes(), b'\0\0\0\0old'); self.assertEqual((repo / 'tables' / 'placeables.2da').read_bytes(), table)
                self.assertEqual((repo / 'docs' / 'catalog.json').read_bytes(), listed)

    def test_only_models_that_cast_a_light_and_are_the_packs_are_taken(self):
        with tempfile.TemporaryDirectory() as folder:
            repo, args = self.scratch(folder, light=None)
            with self.assertRaisesRegex(ValueError, 'No model that casts a light'):
                relight.command(args)
        with tempfile.TemporaryDirectory() as folder:
            repo, args = self.scratch(folder)
            with self.assertRaisesRegex(ValueError, 'cast no light in the game sets given: ek_y'):
                relight.command(Namespace(**{**vars(args), 'model': ['ek_y']}))
            # Two sets that light one model differently: neither is taken for the other (review of PR 275).
            other = repo / 'sets' / 'yard-game.json'; other.write_text((repo / 'sets' / 'shop-game.json').read_text(encoding='utf-8').replace('"colour": 1', '"colour": 31'), encoding='utf-8')
            self.assertNotEqual(other.read_text(encoding='utf-8'), (repo / 'sets' / 'shop-game.json').read_text(encoding='utf-8'))
            with self.assertRaisesRegex(ValueError, 'Two game sets state different lights for these: ek_x'):
                relight.command(Namespace(**{**vars(args), 'models': [*args.models, str(other)]}))
            (repo / 'pack' / 'ek_x.mdl').unlink()
            with self.assertRaisesRegex(ValueError, 'Not models of pack with a row and a catalog entry: ek_x'):
                relight.command(args)

    def test_the_shipped_light_casting_props_cast_their_light_from_a_node(self):
        # User, 2026-12-17: the 63 light-casting props move to light nodes. A row that names a light draws a flare and,
        # on a static prop, lights from where its offset lies unturned (docs/envkit/lights.md).
        repo = Path(convert.__file__).resolve().parents[2]; table = (repo / 'srn_2da' / 'placeables.2da').read_bytes().decode('cp1252')
        entries = {entry['model']: entry for entry in catalog.load(repo / 'docs' / 'additions' / 'catalog.json')['placeables']}
        self.assertEqual({model: colour for model, colour in placeables.lit(table).items() if model in entries}, {})  # no row of the kit names a light
        cast, lit = {}, {}
        for path in sorted((repo / 'tools' / 'envkit' / 'sets').glob('*-game.json')):
            for name, model in convert.load_models(path).items():
                if (model.get('placeable') or {}).get('light') and name in entries:
                    cast[name] = entries[name]['pack']; lit[name] = model['placeable']['light']
        self.assertGreaterEqual(len(cast), 63)
        for name, pack in cast.items():
            held = (repo / pack / f'{name}.mdl').read_bytes()
            self.assertEqual(entries[name].get('cast'), f'{name}_l0', name); self.assertIn(f'{name}_l0'.encode('ascii'), held, name)
            # and the light its game set states: one moved or recoloured in a set reaches the pack by `envkit relight` (review of PR 275)
            where, colour = convert.light_marks(lit[name]); self.assertIn(where, held, f'{name}: its light stands elsewhere than its game set states'); self.assertIn(colour, held, f'{name}: its light is of another colour than its game set states')
        self.assertEqual(sorted(name for name, entry in entries.items() if 'cast' in entry and name not in cast), [])


if __name__ == '__main__':
    unittest.main()
