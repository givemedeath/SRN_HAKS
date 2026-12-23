"""The neck skin baked into a published neck piece is the body's own, and is relaid without touching the piece."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from . import bodyskin, export, headgear, neck_skin, publish, registry
from .test_registry import document, part

NUMBER = 2000
PIECE = part(slot='neck', number=NUMBER, set=..., group=..., families=['accessory'], neckCategory='neckwear', genderedCut=False, tiers={})


def skin(shade):
    shades = np.full((8, 8), shade, np.uint8)
    shades[0], shades[:, 0] = shade - 2, shade - 1  # the edges the padding is made of
    return export.tint(shades, np.zeros((8, 8), np.uint8))


def piece(neck, side=32):
    """A piece's texture as `headgear.beside_neck` lays it out: noise on the cloth layer, and the neck's skin."""
    rng = np.random.default_rng(5)
    whole = np.zeros((side, side, 2))
    whole[:side // 2, :side // 2] = np.stack([rng.integers(20, 230, (side // 2, side // 2)), np.full((side // 2, side // 2), 4)], axis=2)
    headgear.around(whole, bodyskin.resized(np.stack(export.read_tint(neck), axis=2).astype(float), side // 2))
    return export.tint(whole[..., 0].astype(int), whole[..., 1].astype(int))


class Refresh(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.repo = Path(self.folder.name) / 'repo'
        for pack in ('srn_parts', 'srn_body', 'docs/armorkit'):
            (self.repo / pack).mkdir(parents=True)
        self.old = {body: piece(skin(110)) for body in registry.BODIES}
        copies, outfits = {}, []
        for body in registry.BODIES:
            (self.repo / 'srn_body' / f'{body}_neck001.plt').write_bytes(skin(145 if body[1] == 'm' else 128))
            name, kept = f'{body}_neck{NUMBER}.plt', f'{body[:2]}h0_neck{NUMBER}.plt'
            if name == kept:
                (self.repo / 'srn_parts' / name).write_bytes(self.old[body])
            else:
                copies[name] = kept
        for body in registry.BODIES:
            name = f'{body}_neck{NUMBER}.plt'
            held = self.repo / 'srn_parts' / copies.get(name, name)
            outfits.append({'model': 'lanyard-test', 'body': body, 'number': NUMBER, 'bake': {'sha256': 'b'}, 'records': [{'name': 'lanyard.py', 'sha256': 'r', 'bytes': 1}],
                            'resources': [{'name': name, 'sha256': publish.sha(held), 'bytes': held.stat().st_size}, {'name': f'{body}_neck{NUMBER}.mdl', 'sha256': 'm', 'bytes': 1}]})
        self.write(publish.REGISTRY, document(PIECE))
        self.write(publish.HANDOFF, {'kind': publish.HANDOFF_KIND, 'outfits': outfits})
        self.write(publish.COPIES, {'schemaVersion': 1, 'kind': publish.COPIES_KIND, 'pack': publish.PACK, 'copies': copies})

    def write(self, path, value):
        (self.repo / path).write_text(json.dumps(value, indent=1) + '\n', encoding='utf-8', newline='\n')

    def held(self):
        return {path.name: path.read_bytes() for path in (self.repo / 'srn_parts').iterdir()} | {'handoff': (self.repo / publish.HANDOFF).read_bytes()}

    def test_the_skin_is_relaid_the_piece_kept_and_the_records_follow(self):
        before = self.held()
        report = neck_skin.refresh(repo=self.repo, dry_run=True)
        self.assertEqual((report['passed'], report['pieces'], report['files'], report['written']),
                         (True, 20, [f'pfh0_neck{NUMBER}.plt', f'pmh0_neck{NUMBER}.plt'], False))
        self.assertEqual(self.held(), before)
        with self.assertRaisesRegex(ValueError, 'the reason'):
            neck_skin.refresh(repo=self.repo)
        report = neck_skin.refresh(repo=self.repo, reason='lighter necks', today='2026-12-23')
        self.assertTrue(report['written'], report['failures'])
        for sex, shade in (('m', 145), ('f', 128)):
            blob = (self.repo / 'srn_parts' / f'p{sex}h0_neck{NUMBER}.plt').read_bytes()
            self.assertEqual(blob, piece(skin(shade)))  # what a bake over the present body would have laid
            self.assertEqual(neck_skin.shade(blob), shade)
            self.assertEqual(report['shades'][f'p{sex}g2_neck{NUMBER}.plt'], [110, shade])
            for now, then in zip(export.read_tint(blob), export.read_tint(self.old[f'p{sex}h0'])):
                np.testing.assert_array_equal(now[:16, :16], then[:16, :16])
        for outfit in json.loads((self.repo / publish.HANDOFF).read_text(encoding='utf-8'))['outfits']:
            tint, model = outfit['resources']
            self.assertEqual(tint['sha256'], publish.sha(self.repo / 'srn_parts' / f'{outfit["body"][:2]}h0_neck{NUMBER}.plt'))
            self.assertEqual((model['sha256'], outfit['bake']), ('m', {'sha256': 'b'}))
            self.assertEqual([one['name'] for one in outfit['records']], ['lanyard.py', 'armorkit/neck_skin.py'])
            was, = outfit['rebuilt']
            self.assertEqual((was['date'], was['reason'], [one['name'] for one in was['files']], len(was['records'])),
                             ('2026-12-23', 'lighter necks', [tint['name']], 1))
        before = self.held()
        report = neck_skin.refresh(repo=self.repo, reason='again')
        self.assertEqual((report['passed'], report['files'], report['written']), (True, [], False))
        self.assertEqual(self.held(), before)

    def test_a_file_changed_by_hand_and_a_shared_file_for_two_skins_fail_and_write_nothing(self):
        path = self.repo / 'srn_parts' / f'pmh0_neck{NUMBER}.plt'
        path.write_bytes(piece(skin(111)))
        before = self.held()
        report = neck_skin.refresh(repo=self.repo, reason='lighter necks')
        self.assertEqual((report['failuresByGate'], report['written']), ({'published': 10}, False))
        path.write_bytes(self.old['pmh0'])
        (self.repo / 'srn_body' / 'pfg2_neck001.plt').write_bytes(skin(90))
        report = neck_skin.refresh(repo=self.repo, reason='lighter necks')
        self.assertEqual([(one['gate'], one['model']) for one in report['failures']], [('copies', f'pfh0_neck{NUMBER}.plt')])
        self.assertFalse(report['written'])
        self.assertEqual(self.held(), {**before, path.name: self.old['pmh0']})


class Published(unittest.TestCase):
    def test_every_published_neck_piece_carries_the_present_neck_skin(self):
        for pack in ('srn_body', 'srn_parts', 'srn_office', 'srn_vendor'):
            if not (publish.REPO / pack).is_dir():
                self.skipTest(f'{pack} not present')
        rows = neck_skin.compare()
        self.assertGreaterEqual(len(rows), 60)
        wrong = {row['name']: (neck_skin.shade(row['blob']), neck_skin.shade(row['fresh'])) for row in rows if row['blob'] != row['fresh']}
        self.assertEqual(wrong, {}, 'a body\'s neck skin changed under a published piece: run python -m tools.armorkit neck-skin --reason TEXT')


if __name__ == '__main__':
    unittest.main()
