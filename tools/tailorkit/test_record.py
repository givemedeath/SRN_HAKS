"""An outfit's variant written as a bake of its own, and the ledger of its builds (`tailor.write_variant`, `tailor.ledger`)."""
import json
import tempfile
import unittest
from pathlib import Path

from tools.armorkit import publish
from tools.tailorkit import tailor


def outfit(folder, body='pmh0', passed=True):
    """A built outfit's folder as `tailor.run` leaves it: its record and the files of its parts and dirty apron."""
    resources = Path(folder) / 'resources'
    resources.mkdir(parents=True)
    models = {'chest': f'{body}_chest4020', 'belt': f'{body}_belt4020', 'neck': f'{body}_neck4020'}
    for name in list(models.values()) + [f'{body}_belt4021']:
        (resources / (name + '.mdl')).write_text(f'newmodel {name}\n', encoding='ascii')
        (resources / (name + '.plt')).write_bytes(b'PLT')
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
            self.assertEqual(sorted(p.name for p in (folder / 'resources').iterdir()), ['pmh0_belt4021.mdl', 'pmh0_belt4021.plt'])
            surveyed = publish.survey(folder)
            self.assertEqual(sorted(surveyed['files']), ['pmh0_belt4021.mdl', 'pmh0_belt4021.plt'])
            self.assertEqual(surveyed['wrong'], [])
            # the outfit's own folder publishes only its own number's parts
            self.assertNotIn('pmh0_belt4021.mdl', publish.survey(work)['files'])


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


if __name__ == '__main__':
    unittest.main()
