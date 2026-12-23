"""Stock armour inventory: which installed parts are converted, and what they reference."""
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from . import stock_armor as armor


def key_file(path, entries):
    """Minimal KEY V1 with (resref, type) entries and no BIF table rows."""
    table = 64; data = bytearray(table + 22*len(entries))
    data[:8] = b'KEY V1  '; struct.pack_into('<IIII', data, 8, 0, len(entries), 64, table)
    for i, (name, kind) in enumerate(entries):
        at = table + 22*i; data[at:at+len(name)] = name.encode(); struct.pack_into('<HI', data, at+16, kind, i)
    path.write_bytes(bytes(data))


MODEL = '''newmodel {n}
setsupermodel {n} NULL
beginmodelgeom {n}
node dummy {n}
  parent NULL
endnode
node {kind} {n}g
  parent {n}
  bitmap {bitmap}
  verts 0
endnode
endmodelgeom {n}
donemodel {n}
'''


class InventoryTests(unittest.TestCase):
    def test_selection_keeps_real_armour_and_drops_robes_and_bare_parts(self):
        resources = {n: ['k'] for n in ('pfd0_chest001.mdl', 'pfd0_chest005.mdl', 'pfd0_belt001.mdl', 'pfd0_shol001.mdl',
                                        'pfd0_robe003.mdl', 'pfd0_head001.mdl', 'pfd0_footl001.mdl', 'pfd3_chest005.mdl',
                                        'pmg2_neck004.mdl', 'pfd0_chest005.plt', 'c_dog.mdl')}
        rows = armor.selected(resources, armor.SLOTS)
        self.assertEqual(sorted(rows), ['pfd0_belt001.mdl', 'pfd0_chest005.mdl', 'pfd0_shol001.mdl', 'pmg2_neck004.mdl'])
        self.assertEqual(rows['pmg2_neck004.mdl'], {'slot': 'pmg2', 'part': 'neck', 'style': 4})
        self.assertEqual(armor.classify('pfd0_shinl012'), ('pfd0', 'shinl', 12)); self.assertIsNone(armor.classify('pfd0_head001'))

    def test_extraction_pins_models_textures_and_flags_unresolved_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); (root/'game/data').mkdir(parents=True)
            bare = [('pfd0', 2002)] + [(f'pfd0_{part}001', 2002) for part in armor.BARE]
            key_file(root/'game/data/nwn_base.key', [('pfd0_chest005', 2002), ('pfd0_belt002', 2002), ('pmh0_chest005', 2002),
                                                     ('pfd0_chest005', 6), ('pfh0_chest001', 6), ('belt_mat', 2072),
                                                     ('belt_mat_n', 3), *bare])
            texts = {'pfd0_chest005.mdl': MODEL.format(n='pfd0_chest005', kind='danglymesh', bitmap='pfd0_chest005'),
                     'pfd0_belt002.mdl': MODEL.format(n='pfd0_belt002', kind='trimesh', bitmap='missing_tex').replace(
                         '  verts 0', '  materialname belt_mat\n  verts 0'),
                     'belt_mat.mtr': 'texture0 missing_tex\ntexture1 belt_mat_n\n', 'belt_mat_n.tga': 'TGA',
                     'pfd0_chest005.plt': 'PLT', 'pfh0_chest001.plt': 'PLT', **{n + '.mdl': 'native' for n, _ in bare}}
            def run(command, **_):
                out = Path(command[command.index('-d') + 1])
                for name in command[command.index('-d') + 2:]:
                    (out/name).write_text(texts[name], encoding='ascii')
                class Result: returncode = 0; stderr = b''
                return Result()
            tool = root/'extract.exe'; tool.write_bytes(b'x'); nvb = (root/'blender.exe', root/'neverblender')
            tools = {'sha256': 'n', 'blender': {}, 'neverblender': {}, 'cleanmodels': 'v'}
            from . import neverblender_mdl
            with patch.object(armor.subprocess, 'run', side_effect=run), \
                    patch.object(neverblender_mdl, 'decompile_files', return_value=(tools, {'results': []})) as decompile:
                manifest = armor.extract(tool, nvb, root/'game', root/'out', ['pfd0'])
            self.assertEqual(decompile.call_args[0][:2], nvb)  # ASCII sources need no decompile; one batch call
            self.assertEqual(manifest['tools']['decompiler']['compilerSha256'], 'n')
            self.assertEqual(sorted(manifest['models']), ['pfd0_belt002.mdl', 'pfd0_chest005.mdl'])
            self.assertEqual(manifest['counts'], {'models': 2, 'textures': 3, 'fitReferences': 16, 'danglymesh': 1, 'unsupportedMeshTypes': []})
            self.assertIn('pfd0.mdl', manifest['fitReferences']); self.assertNotIn('pfd0_chest001.mdl', manifest['models'])
            self.assertEqual(manifest['models']['pfd0_belt002.mdl']['unresolvedReferences'], ['missing_tex'])
            # Textures a material names are pinned too.
            self.assertEqual(sorted(manifest['textures']), ['belt_mat.mtr', 'belt_mat_n.tga', 'pfd0_chest005.plt'])
            self.assertEqual(manifest['unresolvedMaterialReferences'], ['missing_tex'])
            self.assertEqual(json.loads((root/'out/stock-armor.json').read_text())['override'], False)
            with self.assertRaisesRegex(ValueError, 'Unknown body slot'):
                armor.extract(tool, nvb, root/'game', root/'out2', ['pfa0'])


class ProfileTests(unittest.TestCase):
    def test_a_known_scale_rotation_and_translation_is_recovered(self):
        import numpy as np
        from .retarget import rotations
        rng = np.random.default_rng(1)
        # An elongated limb-like cloud along -z; the new part is scaled, then rotated by a joint frame change, then moved.
        stock = rng.normal(size=(4000, 3))*[.04, .03, .0] + np.c_[np.zeros((4000, 2)), -rng.random(4000)*.3]
        frame = rotations([1, 0, 0, np.deg2rad(28.6)]); scale = np.array([.6, .7, 1.3]); shift = np.array([.002, -.004, .006])
        new = stock @ (frame @ np.diag(scale)).T + shift
        fit = armor.fit_part(stock, new, frame, False)
        np.testing.assert_allclose(fit['scale'], scale, rtol=1e-6); np.testing.assert_allclose(fit['translate'], shift, atol=1e-9)
        self.assertLess(fit['residualMm']['stockToNewMean'], 1e-6)
        # Armory rebuilds the same rotation from the recorded degrees (X, Y, Z with X/Y negated).
        x, y, z = np.deg2rad(armor.armory_rotate(fit['rotation']))
        rebuilt = rotations([0, 0, 1, z]) @ rotations([0, 1, 0, -y]) @ rotations([1, 0, 0, -x])
        np.testing.assert_allclose(rebuilt, frame, atol=1e-12)
        self.assertAlmostEqual(armor.armory_rotate(frame)[0], -28.6)

    def test_renaming_keeps_texture_references(self):
        text = ('newmodel pmh2_chest005\nsetsupermodel pmh2_chest005 NULL\nnode dummy pmh2_chest005\n  parent NULL\nendnode\n'
                'node trimesh pmh2_chest005g\n  parent pmh2_chest005\n  bitmap pmh2_chest005\n  materialname pmh2_chest005\nendnode\n'
                'node dummy pmh2_chest0051\nendnode\n')
        out = armor.renamed(text, 'pmh2_chest005', 'pmg2_chest005')
        self.assertIn('newmodel pmg2_chest005\n', out); self.assertIn('node trimesh pmg2_chest005g\n', out)
        self.assertIn('  parent pmg2_chest005\n', out); self.assertIn('  bitmap pmh2_chest005\n', out)
        self.assertIn('  materialname pmh2_chest005\n', out); self.assertIn('node dummy pmh2_chest0051\n', out)
        self.assertEqual(armor.renamed(text, 'pmh2_chest005', 'pmh2_chest005'), text)

    def test_a_mesh_named_like_its_model_is_renamed_once(self):
        text = ('newmodel pmh2_footl014\nnode dummy pmh2_footl014\n  parent NULL\nendnode\n'
                'node trimesh pmh2_footl014\n  parent pmh2_footl014\n  bitmap pmh2_footl014\nendnode\n')
        out, changes = armor.unique_mesh_names(text, 'pmh2_footl014')
        self.assertIn('node trimesh pmh2_footl014g\n  parent pmh2_footl014\n  bitmap pmh2_footl014\n', out)
        self.assertEqual(changes, [{'node': 'pmh2_footl014', 'type': 'trimesh', 'renamedTo': 'pmh2_footl014g'}])
        self.assertEqual(armor.unique_mesh_names(out, 'pmh2_footl014'), (out, []))
        child = text + 'node dummy hook\n  parent pmh2_footl014\nendnode\n'
        self.assertRaisesRegex(ValueError, 'Ambiguous', armor.unique_mesh_names, child, 'pmh2_footl014')

    def test_indented_neverblender_node_lines_are_recognised(self):
        # The Neverblender decompiler indents node lines; patterns anchored at column 0 silently missed them.
        text = ('newmodel pmh2_footl014\n  node dummy pmh2_footl014\n    parent NULL\n  endnode\n'
                '  node trimesh pmh2_footl014\n    parent pmh2_footl014\n  endnode\n')
        out, changes = armor.unique_mesh_names(text, 'pmh2_footl014')
        self.assertIn('  node trimesh pmh2_footl014g\n    parent pmh2_footl014\n', out)
        self.assertEqual(len(changes), 1)

    def test_armory_values_output_is_parsed(self):
        log = ('scale=(1.2000, 1.1000, 1.3000)\nrotate=(5.00, -3.00, 2.00)\ntranslate=(0.0100, 0.0200, -0.0300)\n'
               '; verts fit: n=66 max_residual=0.00000 mean_residual=0.00000 (note)\n; tverts fit: n=67 max_residual=0.5\n')
        class Result: returncode = 0; stdout = log; stderr = ''
        with patch.object(armor.subprocess, 'run', return_value=Result()):
            scale, rotate, shift, residual, _ = armor.armory_values('armory', 'a.mdl', 'b.mdl')
        self.assertEqual((scale, rotate, shift, residual), ([1.2, 1.1, 1.3], [5., -3., 2.], [.01, .02, -.03], 0.))

    def test_style_sets_refuse_robes_and_bare_parts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'set.json'
            for styles, ok in (([['chest', 5], ['belt', 1]], True), ([['robe', 3]], False), ([['chest', 1]], False), ([['chest', 5], ['chest', 5]], False)):
                path.write_text(json.dumps({'kind': 'PhenoMorpher-stock-armor-style-set', 'styles': styles}))
                with self.subTest(styles=styles):
                    if ok:
                        self.assertEqual(armor.style_set(path), [('chest', 5), ('belt', 1)])
                    else:
                        self.assertRaisesRegex(ValueError, 'not converted', armor.style_set, path)
        ini = armor.armory_ini([('pmh0_chest005', {'scale': [1, 2, 3], 'translate': [0, 0, .5]})])
        self.assertEqual(ini, '[Global]\nntransforms=1\n[s0]\nmatch=pmh0_chest005\nsubstitute=*\nscale=(1,2,3)\nrotate=(0,0,0)\ntranslate=(0,0,0.5)\n')

    def test_every_non_human_body_converts_human_parts(self):
        self.assertEqual([armor.source_slot(s) for s in ('pmg2', 'pfg0', 'pfd2', 'pme0', 'pfo2')], ['pmh2', 'pfh0', 'pfh2', 'pmh0', 'pfh2'])
        self.assertEqual((len(armor.TARGETS), armor.SOURCES), (16, ('pfh0', 'pfh2', 'pmh0', 'pmh2')))
        with self.assertRaisesRegex(ValueError, 'Human bodies are sources only'):
            armor.source_slot('pfh0')


def native(model, tail=b''):
    """Minimal native model: a root dummy and one mesh child; `tail` lands after texture1's terminator."""
    data = bytearray(12 + 0x200 + 0x264)
    struct.pack_into('<III', data, 0, 0, 0x200 + 0x264, 0)
    data[12 + 0x08:12 + 0x08 + len(model)] = model.encode(); data[12 + 0xa8:12 + 0xac] = b'NULL'
    struct.pack_into('<II', data, 12 + 0x48, 0x100, 2)
    root, mesh = 12 + 0x100, 12 + 0x200
    data[root + 0x20:root + 0x20 + len(model)] = model.encode(); struct.pack_into('<I', data, root + 0x6c, 1)
    struct.pack_into('<III', data, root + 0x48, 0x180, 1, 1); struct.pack_into('<I', data, 12 + 0x180, 0x200)
    data[mesh + 0x20:mesh + 0x21 + len(model)] = (model + 'g').encode(); struct.pack_into('<I', data, mesh + 0x6c, 33)
    data[mesh + 0xe8:mesh + 0xe8 + len(model)] = model.encode()
    data[mesh + 0x129:mesh + 0x129 + len(tail)] = tail
    return bytes(data)


class RigidCorrectionTests(unittest.TestCase):
    def test_non_root_dummies_are_refused_instead_of_left_unfitted(self):
        from .armory_rigid import correct_rigid
        text = MODEL.format(n='pfd0_belt002', kind='trimesh', bitmap='b').replace('  verts 0', '  verts 1\n    0 0 0').replace(
            'endmodelgeom', 'node dummy attach\n  parent pfd0_belt002g\n  position 0 0 0.1\nendnode\nendmodelgeom')
        with tempfile.TemporaryDirectory() as tmp:
            source, target = Path(tmp)/'s.mdl', Path(tmp)/'t.mdl'; source.write_text(text); target.write_text(text)
            with self.assertRaisesRegex(RuntimeError, 'Non-root dummy nodes.*attach'):
                correct_rigid(source, target, {'scale': [1, 1, 1], 'translate': [0, 0, 0]})
            # A pivot whose only children are meshes is baked into them and stays allowed.
            pivoted = MODEL.format(n='pfd0_belt002', kind='trimesh', bitmap='b').replace('  verts 0', '  verts 1\n    0 0 0').replace(
                '  parent pfd0_belt002\n  bitmap', '  parent pivot\n  bitmap').replace(
                'node trimesh', 'node dummy pivot\n  parent pfd0_belt002\n  position 0 0 0.2\nendnode\nnode trimesh')
            source.write_text(pivoted); target.write_text(pivoted)
            proof = correct_rigid(source, target, {'scale': [1, 1, 1], 'translate': [0, 0, 0]})
            self.assertEqual(proof['sourceFrames'][0]['sourceParent'], 'pivot')

    def test_armory_skips_a_scale_or_translate_within_1e_4_of_identity(self):
        # Pinned v1.3.4 drops these, so its raw output must be proven against what it applies (pme0 neck002:
        # profile translate 2.3e-5 m). The baked result still uses the exact profile.
        from .armory_rigid import armory_applied
        self.assertEqual(armory_applied({'scale': [1.00005, 1, 1], 'translate': [2.3e-5, 2.4e-5, -9.999e-5], 'rotate': [1, 0, 0]}),
                         {'scale': [1., 1., 1.], 'translate': [0., 0., 0.], 'rotate': [1, 0, 0]})
        kept = {'scale': [1.0002, 1, 1], 'translate': [1e-4, 5e-5, 0]}
        self.assertEqual(armory_applied(kept), kept)


class SanitizeTests(unittest.TestCase):
    def test_string_tails_are_zeroed_and_nothing_else_changes(self):
        dirty = native('pfd0_chest005', b'Authorization: Bearer abc')
        self.assertEqual(armor.leaked_text(dirty), ['string field tails are not zeroed', 'header- or credential-like text'])
        clean = armor.sanitize_binary(dirty)
        self.assertEqual(armor.leaked_text(clean), [])
        self.assertEqual(clean, native('pfd0_chest005'))
        self.assertEqual(armor.sanitize_binary(clean), clean)

    def test_header_text_outside_string_fields_is_reported(self):
        data = bytearray(native('pfd0_chest005')); data[12 + 0x190:12 + 0x19a] = b'X-Session:'
        self.assertEqual(armor.leaked_text(bytes(data)), ['header- or credential-like text'])


class PackTests(unittest.TestCase):
    def fixture(self, root, slots=armor.TARGETS, tail=b''):
        """One converted, compiled chest005 per body slot, and the body contract."""
        from .anim_library import digest
        compiled = root/'compiled'; models = {}
        for slot in slots:
            res = compiled/slot/'converted/resources'; res.mkdir(parents=True); name = f'{slot}_chest005'
            binary = native(name, tail); (res/(name + '.mdl')).write_bytes(binary)
            (compiled/slot/'converted/native-compile.json').write_text(json.dumps({'complete': True, 'clientSha256': 'c', 'models': [
                {'name': name + '.mdl', 'sourceSha256': 'a', 'binarySha256': digest(binary)}]}))
            models[slot] = {'source': armor.source_slot(slot), 'models': {name + '.mdl': {
                'source': armor.source_slot(slot) + '_chest005.mdl', 'part': 'chest', 'style': 5, 'sourceAsciiSHA256': 'x',
                'asciiSHA256': 'a', 'meshTypes': ['trimesh'], 'textureReferences': [armor.source_slot(slot) + '_chest005']}}}
        conversion = root/'conversion.json'
        conversion.write_text(json.dumps({'kind': armor.CONVERT_KIND, 'stockInventorySHA256': 's', 'profilesSHA256': 'p',
            'armory': {'sha256': armor.ARMORY_SHA256}, 'slots': models}))
        body = root/'body.json'; body.write_text(json.dumps({'resources': [{'path': 'srn_body/pfd0_chest001.mdl'}]}))
        return conversion, compiled, body

    def test_published_pack_is_sanitized_verifies_and_rejects_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); conversion, compiled, body = self.fixture(root, tail=b'Authorization: Bearer abc'); manifest = root/'armor.json'
            result = armor.publish([(conversion, compiled)], body, root, manifest)
            self.assertEqual((result['resources'], result['targets']), (16, 16))
            published = (root/'srn_armor/pfd0_chest005.mdl').read_bytes()
            self.assertEqual(published, native('pfd0_chest005')); self.assertNotIn(b'Bearer', published)
            row = json.loads(manifest.read_text())['resources'][0]
            self.assertNotEqual(row['sha256'], row['compiledSHA256'])
            self.assertRaises(FileExistsError, armor.publish, [(conversion, compiled)], body, root, manifest)
            (root/'srn_armor/pfd0_chest006.mdl').write_bytes(b'\0\0\0\0x')
            self.assertRaisesRegex(ValueError, 'outside its contract', armor.verify_pack, root, manifest)
            (root/'srn_armor/pfd0_chest006.mdl').unlink()
            # A texture the pack carries is held to the contract too, and only one a part names may be there.
            contract = json.loads(manifest.read_text()); held = json.loads(manifest.read_text())
            for name, reason in (('pmh0_chest005.plt', None), ('pmh0_chest006.plt', 'Not a texture')):
                (root/'srn_armor'/name).write_bytes(b'tint')
                held['textures'] = [{'path': 'srn_armor/' + name, 'sha256': armor.digest(b'tint'), 'bytes': 4}]; manifest.write_text(json.dumps(held))
                if reason:
                    self.assertRaisesRegex(ValueError, reason, armor.verify_pack, root, manifest)
                else:
                    self.assertTrue(armor.verify_pack(root, manifest)['verified'])
                    (root/'srn_armor'/name).write_bytes(b'dark')
                    self.assertRaisesRegex(ValueError, 'texture differs from its contract', armor.verify_pack, root, manifest)
                (root/'srn_armor'/name).unlink()
            manifest.write_text(json.dumps(contract))
            # A launch pin never substitutes for hashing the bytes actually read.
            pins = {str((root/r['path']).resolve()): r['sha256'] for r in json.loads(manifest.read_text())['resources']}
            self.assertTrue(armor.verify_pack(root, manifest, pins)['verified'])
            (root/'srn_armor/pfd0_chest005.mdl').write_bytes(native('pfd0_chest005', b'Authorization: Bearer abc'))
            self.assertRaisesRegex(ValueError, 'differs', armor.verify_pack, root, manifest)
            self.assertRaisesRegex(ValueError, 'launch pin', armor.verify_pack, root, manifest, pins)

    def test_publish_refuses_partial_packs_and_mismatched_binaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); conversion, compiled, body = self.fixture(root, slots=armor.TARGETS[:15])
            self.assertRaisesRegex(ValueError, 'missing: ' + armor.TARGETS[15], armor.publish, [(conversion, compiled)], body, root, root/'m.json')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); conversion, compiled, body = self.fixture(root)
            data = json.loads(conversion.read_text()); data['slots']['pfd0']['models']['pfd0_chest005.mdl']['asciiSHA256'] = 'b'
            conversion.write_text(json.dumps(data))
            self.assertRaisesRegex(ValueError, 'does not match', armor.publish, [(conversion, compiled)], body, root, root/'m.json')
            body.write_text(json.dumps({'resources': [{'path': 'srn_body/pfd0_chest005.mdl'}]})); data['slots']['pfd0']['models']['pfd0_chest005.mdl']['asciiSHA256'] = 'a'
            conversion.write_text(json.dumps(data))
            self.assertRaisesRegex(ValueError, 'shadows', armor.publish, [(conversion, compiled)], body, root, root/'m.json')

    def test_neverblender_receipts_name_their_compiler_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); conversion, compiled, body = self.fixture(root)
            for slot in armor.TARGETS:
                path = compiled/slot/'converted/native-compile.json'; data = json.loads(path.read_text())
                data.pop('clientSha256'); data['compilerSha256'] = 'nvb'; path.write_text(json.dumps(data))
            armor.publish([(conversion, compiled)], body, root, root/'m.json')
            self.assertEqual(json.loads((root/'m.json').read_text())['nativeCompilerSHA256'], 'nvb')


class NearestTests(unittest.TestCase):
    def test_pruned_search_equals_the_full_distance_matrix_exactly(self):
        rng = np.random.default_rng(11)
        for a, b in ((rng.normal(size=(900, 3)), rng.normal(size=(700, 3))),
                     (rng.normal(size=(50, 3)), rng.normal(size=(3, 3))),
                     (np.zeros((5, 3)), np.c_[np.zeros(40), rng.normal(size=(40, 2))])):  # every x equal, a full window
            full = np.sqrt(((a[:, None, :] - b[None, :, :])**2).sum(-1)).min(1)
            self.assertTrue(np.array_equal(armor.nearest(a, b), full))
            self.assertTrue(np.array_equal(armor.nearest(a, b, chunk=7), full))


if __name__ == '__main__':
    unittest.main()
