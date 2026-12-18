"""An outfit's variant written as a bake of its own, and the ledger of its builds (`tailor.write_variant`, `tailor.ledger`)."""
import json
import tempfile
import unittest
from pathlib import Path

from tools.armorkit import publish
from tools.tailorkit import register, tailor


def outfit(folder, body='pmh0', passed=True):
    """A built outfit's folder as `tailor.run` leaves it: its record and the files of its parts and dirty apron."""
    resources = Path(folder) / 'resources'
    resources.mkdir(parents=True)
    models = {'chest': f'{body}_chest4020', 'belt': f'{body}_belt4020', 'neck': f'{body}_neck4020'}
    for name in list(models.values()) + [f'{body}_belt4021']:
        (resources / (name + '.mdl')).write_text(f'newmodel {name}\n', encoding='ascii')
        (resources / (name + '.plt')).write_bytes(b'PLT')
        (resources / (name + '.mtr')).write_text(f'renderhint NormalTangents\ntexture1 {name}n\n', encoding='ascii')
        (resources / (name + 'n.tga')).write_bytes(b'TGA')
    record = {'model': 'street-vendor', 'body': body, 'tier': {'default': 1, 'ankle': 2}, 'number': 4020, 'models': models,
              'built': 'tailor', 'drawn': True, 'compiled': 1, 'ascii': ['belt', 'neck'],
              'variants': {'dirty apron': {'slot': 'belt', 'number': 4021, 'model': f'{body}_belt4021', 'ascii': True}},
              'gates': {'passed': passed, 'failures': []}, 'build': {'source': 'abc'}}
    (Path(folder) / 'bake.json').write_text(json.dumps(record), encoding='utf-8')
    return record


class VariantTest(unittest.TestCase):
    def test_the_dirty_apron_is_a_bake_at_its_own_number_that_publish_reads(self):
        with tempfile.TemporaryDirectory() as work:
            record = outfit(work)
            folder = tailor.write_variant(work, record, 'dirty apron')
            self.assertEqual(folder, Path(work) / '4021')
            own = json.loads((folder / 'bake.json').read_text(encoding='utf-8'))
            self.assertEqual((own['number'], own['models'], own['ascii'], own['compiled']), (4021, {'belt': 'pmh0_belt4021'}, ['belt'], 0))
            self.assertEqual(own['variantOf'], {'number': 4020, 'variant': 'dirty apron'})
            self.assertNotIn('variants', own)
            self.assertEqual(sorted(p.name for p in (folder / 'resources').iterdir()), ['pmh0_belt4021.mdl', 'pmh0_belt4021.mtr', 'pmh0_belt4021.plt', 'pmh0_belt4021n.tga'])
            surveyed = publish.survey(folder)
            self.assertEqual(sorted(surveyed['files']), ['pmh0_belt4021.mdl', 'pmh0_belt4021.mtr', 'pmh0_belt4021.plt', 'pmh0_belt4021n.tga'])
            self.assertEqual(surveyed['wrong'], [])
            # the outfit's own folder publishes only its own number's parts
            self.assertNotIn('pmh0_belt4021.mdl', publish.survey(work)['files'])

    def test_a_variant_of_an_outfit_with_a_badge_does_not_claim_its_logo(self):
        from tools.armorkit import logo
        with tempfile.TemporaryDirectory() as work:
            record = {**outfit(work), 'logo': logo.record()}  # the outfit's lanyard shows the logo strip; its belt does not
            folder = tailor.write_variant(work, record, 'dirty apron')
            self.assertNotIn('logo', json.loads((folder / 'bake.json').read_text(encoding='utf-8')))
            self.assertEqual(publish.survey(folder)['wrong'], [])  # so it is not held to bring the logo's files


class LedgerTest(unittest.TestCase):
    def test_the_ledger_pins_each_bake_and_how_it_was_built(self):
        with tempfile.TemporaryDirectory() as work:
            folders = []
            for body in ('pmh0', 'pfh0'):
                record = outfit(Path(work) / body, body)
                folders += [Path(work) / body, tailor.write_variant(Path(work) / body, record, 'dirty apron')]
            document = tailor.ledger(Path(work) / 'ledger.json', folders)
            self.assertEqual([(b['number'], b['body']) for b in document['builds']], [(4020, 'pfh0'), (4020, 'pmh0'), (4021, 'pfh0'), (4021, 'pmh0')])
            self.assertTrue(all(len(b['bake']) == 64 and b['build'] == {'source': 'abc'} for b in document['builds']))
            self.assertEqual(json.loads((Path(work) / 'ledger.json').read_text(encoding='utf-8')), document)

    def test_a_bake_that_failed_its_gates_or_is_of_another_outfit_is_refused(self):
        with tempfile.TemporaryDirectory() as work:
            outfit(Path(work) / 'a', passed=False)
            with self.assertRaises(ValueError):
                tailor.ledger(Path(work) / 'ledger.json', [Path(work) / 'a'])
            outfit(Path(work) / 'b')
            with self.assertRaises(ValueError):
                tailor.ledger(Path(work) / 'ledger.json', [Path(work) / 'b'], model='street-casual')


    def test_a_robes_bake_must_hide_what_its_registered_part_hides(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work) / 'robe'
            folder.mkdir()
            bake = {'model': 'street-vendor', 'body': 'pmh0', 'number': 4020, 'models': {'robe': 'pmh0_robe4020'},
                    'hide': ['BICEPR', 'BICEPL'], 'gates': {'passed': True}, 'build': {'source': 'abc'}}
            (folder / 'bake.json').write_text(json.dumps(bake), encoding='utf-8')
            part = {'slot': 'robe', 'number': 4020, 'hide': ['BICEPL', 'BICEPR']}
            self.assertEqual(len(tailor.ledger(Path(work) / 'ledger.json', [folder], parts=[part])['builds']), 1)
            for other in ({**part, 'hide': ['CHEST', 'BICEPR', 'BICEPL']}, {**part, 'number': 4021}, {**part, 'slot': 'chest'}):
                with self.assertRaises(ValueError):
                    tailor.ledger(Path(work) / 'ledger.json', [folder], parts=[other])

    def test_the_kits_own_jacket_parts_hide_what_the_jacket_bakes_hide(self):
        from tools.tailorkit import jacket, register
        robes = {part['number']: part['hide'] for part in register.parts_of('street-vendor') if part['slot'] == 'robe'}
        self.assertEqual({number: sorted(hide) for number, hide in robes.items()}, {4020: sorted(jacket.HIDE), 4021: sorted(jacket.HIDE)})


class SourceTest(unittest.TestCase):
    def test_the_digest_changes_with_any_kit_file(self):
        with tempfile.TemporaryDirectory() as work:
            for folder in tailor.SOURCES:
                (Path(work) / folder).mkdir(parents=True)
                (Path(work) / folder / 'a.py').write_text('x = 1\n', encoding='utf-8')
            before = tailor.source_digest(work)
            (Path(work) / tailor.SOURCES[1] / 'a.py').write_text('x = 2\n', encoding='utf-8')
            self.assertNotEqual(tailor.source_digest(work), before)


class CollapsedTest(unittest.TestCase):
    def test_a_face_with_two_corners_at_one_written_point_is_found(self):
        import numpy as np
        vertices = np.array([[0, 0, 0], [1e-7, 0, 0], [0, 1, 0], [1, 0, 0], [0, 0, 1e-5]], float)
        faces = np.array([[0, 1, 2], [0, 3, 2], [3, 2, 4], [4, 0, 3]])
        self.assertEqual(tailor.collapsed(vertices, faces).tolist(), [True, False, False, False])



class RegistryTest(unittest.TestCase):
    def test_the_outfits_parts_are_added_to_the_registry_as_published_and_checked(self):
        with tempfile.TemporaryDirectory() as work:
            # the registry as it stood before the outfit was published: the repository's own holds it since 2026-12-09
            before = json.loads(register.REGISTRY.read_text(encoding='utf-8'))
            before['parts'] = [part for part in before['parts'] if part.get('set') != 'street-vendor']
            (Path(work) / 'before.json').write_text(json.dumps(before), encoding='utf-8')
            out = Path(work) / 'registry.json'
            document, added = register.registered('street-vendor', out, current=Path(work) / 'before.json')
            self.assertIn(('belt', 4021), added)
            self.assertEqual(json.loads(out.read_text(encoding='utf-8')), document)
            # a registry that already holds them adds nothing; one that holds another part of that number is refused
            self.assertEqual(register.registered('street-vendor', Path(work) / 'again.json', current=out)[1], [])
            changed = json.loads(out.read_text(encoding='utf-8'))
            next(part for part in changed['parts'] if (part['slot'], part['number']) == ('belt', 4021))['channels'] = ['cloth1']
            (Path(work) / 'changed.json').write_text(json.dumps(changed), encoding='utf-8')
            with self.assertRaises(ValueError):
                register.registered('street-vendor', Path(work) / 'third.json', current=Path(work) / 'changed.json')



class ReliefTests(unittest.TestCase):
    def test_a_parts_normal_map_is_written_at_most_relief_side_and_its_roughness_as_drawn(self):
        import numpy as np
        image = np.full((1024, 1024, 3), 0.5)
        image[..., 2] = 1.0
        with tempfile.TemporaryDirectory() as work:
            tailor.write_relief(work, 'pmh0_chest4020', image, rough=np.full((1024, 1024), 0.7))
            normal, rough = (Path(work) / 'pmh0_chest4020n.tga').read_bytes(), (Path(work) / 'pmh0_chest4020r.tga').read_bytes()
            self.assertEqual([int.from_bytes(blob[12:14], 'little') for blob in (normal, rough)], [tailor.RELIEF_SIDE, 1024])
            tailor.write_relief(work, 'pmh0_hand4020', image[:256, :256])
            self.assertEqual(int.from_bytes((Path(work) / 'pmh0_hand4020n.tga').read_bytes()[12:14], 'little'), 256)


if __name__ == '__main__':
    unittest.main()
