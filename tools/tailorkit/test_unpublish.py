import json
import tempfile
import unittest
from pathlib import Path

from tools.armorkit import publish
from tools.tailorkit import unpublish


class UnpublishTest(unittest.TestCase):
    def tree(self, folder, shared=False, copy=False, mapped=False):
        root = Path(folder)
        (root / 'outfits').mkdir()
        (root / 'outfits' / 'office.parts.json').write_text(json.dumps([{'slot': 'chest', 'number': 5010}, {'slot': 'belt', 'number': 5010}]), encoding='utf-8')
        parts = [{'slot': 'chest', 'number': 5010}, {'slot': 'belt', 'number': 5010}, {'slot': 'chest', 'number': 3010}]
        names = {'office': ['pmh0_chest5010.mdl', 'pmh0_belt5010.mdl'] + (['pmh0_chest3010.plt'] if shared else []) + (['belt5010r_ab12.tga', 'pmh0_chest5010.mtr'] if mapped else []),
                 'street-casual': ['pmh0_chest3010.mdl', 'pmh0_chest3010.plt'] + (['pmh0_chest3010.mtr'] if mapped else [])}
        icons = [name + '.plt' for part in parts for name in publish.icon_names(part)]
        handoff = {'outfits': [{'model': model, 'body': 'pmh0', 'number': 5010 if model == 'office' else 3010, 'resources': [{'name': name} for name in files]} for model, files in names.items()],
                   'blueprints': [{'name': 'srn_office.uti', 'model': 'office'}, {'name': 'srn_casual.uti', 'model': 'street-casual'}], 'iconFiles': [{'name': name} for name in icons]}
        for path, document in ((publish.REGISTRY, {'parts': parts}), (publish.HANDOFF, handoff)):
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(json.dumps(document), encoding='utf-8')
        if copy:
            (root / publish.COPIES).write_text(json.dumps({'schemaVersion': 1, 'kind': publish.COPIES_KIND, 'pack': publish.PACK, 'copies': {'srn_office.uti': 'srn_casual.uti'}}), encoding='utf-8')
        every = {name for files in names.values() for name in files} | {'srn_office.uti', 'srn_casual.uti'} | set(icons)
        for name in every:
            (root / publish.pack_of(name)).mkdir(exist_ok=True)
            (root / publish.pack_of(name) / name).write_bytes(b'renderhint NormalTangents\ntexture3 belt5010r_ab12\n' if name.endswith('.mtr') else b'x')
        return root, every, icons

    def test_an_outfit_leaves_the_registry_the_handoff_and_the_packs_and_the_others_stay(self):
        with tempfile.TemporaryDirectory() as folder:
            root, every, icons = self.tree(folder)
            counted = unpublish.taken_out(root, ['office'], outfits=root / 'outfits')
            self.assertEqual({key: counted[key] for key in ('parts', 'entries', 'blueprints', 'files', 'applied')}, {'parts': 2, 'entries': 1, 'blueprints': 1, 'files': 3 + counted['icons'], 'applied': False})
            self.assertTrue(all((root / publish.pack_of(name) / name).is_file() for name in every))  # only counted
            unpublish.taken_out(root, ['office'], outfits=root / 'outfits', apply=True)
            left = {name for name in every if (root / publish.pack_of(name) / name).is_file()}
            self.assertEqual(left, {'pmh0_chest3010.mdl', 'pmh0_chest3010.plt', 'srn_casual.uti'} | {name for name in icons if '3010' in name})
            registry, handoff = (json.loads((root / path).read_text(encoding='utf-8')) for path in (publish.REGISTRY, publish.HANDOFF))
            self.assertEqual(registry['parts'], [{'slot': 'chest', 'number': 3010}])
            self.assertEqual([entry['model'] for entry in handoff['outfits']], ['street-casual'])
            self.assertEqual([one['name'] for one in handoff['blueprints']], ['srn_casual.uti'])
            self.assertTrue(all('3010' in one['name'] for one in handoff['iconFiles']))

    def test_a_file_another_outfit_still_names_stays(self):
        with tempfile.TemporaryDirectory() as folder:
            root, every, _ = self.tree(folder, shared=True)
            unpublish.taken_out(root, ['office'], outfits=root / 'outfits', apply=True)
            self.assertTrue((root / publish.pack_of('pmh0_chest3010.plt') / 'pmh0_chest3010.plt').is_file())

    def test_a_map_the_materials_of_an_outfit_that_stays_name_is_not_taken_out(self):
        with tempfile.TemporaryDirectory() as folder:  # one map under one name for both outfits, recorded with the office worker's entry alone (`publish.shared_maps`)
            root, every, _ = self.tree(folder, mapped=True)
            for apply in (False, True):
                with self.assertRaisesRegex(ValueError, r'take them out together: street-casual \(1 maps, the first belt5010r_ab12.tga\)'):
                    unpublish.taken_out(root, ['office'], outfits=root / 'outfits', apply=apply)
            self.assertTrue(all((root / publish.pack_of(name) / name).is_file() for name in every))  # nothing gone
            (root / publish.pack_of('pmh0_chest3010.mtr') / 'pmh0_chest3010.mtr').write_bytes(b'renderhint NormalTangents\ntexture3 pmh0_chest3010r\n')
            unpublish.taken_out(root, ['office'], outfits=root / 'outfits', apply=True)  # no longer named by what stays: it goes with its outfit
            self.assertFalse((root / publish.pack_of('belt5010r_ab12.tga') / 'belt5010r_ab12.tga').exists())
            self.assertTrue((root / publish.pack_of('pmh0_chest3010.mtr') / 'pmh0_chest3010.mtr').is_file())

    def test_nothing_is_taken_out_of_a_tree_it_does_not_fit(self):
        with tempfile.TemporaryDirectory() as folder:
            root, every, _ = self.tree(folder)
            (root / publish.pack_of('pmh0_belt5010.mdl') / 'pmh0_belt5010.mdl').unlink()
            with self.assertRaisesRegex(ValueError, 'gone'):
                unpublish.taken_out(root, ['office'], outfits=root / 'outfits', apply=True)
            self.assertTrue((root / publish.pack_of('pmh0_chest5010.mdl') / 'pmh0_chest5010.mdl').is_file())
        with tempfile.TemporaryDirectory() as folder:
            root, every, _ = self.tree(folder, copy=True)
            with self.assertRaisesRegex(ValueError, 'copies list'):
                unpublish.taken_out(root, ['office'], outfits=root / 'outfits', apply=True)
        with tempfile.TemporaryDirectory() as folder:
            root, every, _ = self.tree(folder)
            (root / 'outfits' / 'office.parts.json').write_text(json.dumps([{'slot': 'chest', 'number': 5010}, {'slot': 'neck', 'number': 5010}]), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Not published'):
                unpublish.taken_out(root, ['office'], outfits=root / 'outfits', apply=True)


if __name__ == '__main__':
    unittest.main()
