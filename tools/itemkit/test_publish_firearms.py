"""Firearm publication: the package survey, the carrier's ammunition and firing-effect models, on synthetic archives."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools.itemkit import publish as P
from tools.itemkit.test_publish import erf, gff, make_repo, tga

SLING = (b'2DA V2.0\n\n     label        MaxRange   ItemClass   RangedWeapon\n'
         b'22   dagger       100        WSwDg       ****\n61   sling        65         WBwSl       27\n')
EFFECT = b'\0\0\0\0' + b'model wbwsl_b_076 srn_flash01 srn_casing'


def package(root, blueprint='srgun_6', base=61, parts=(76, 16, 16), table=True, tamper=False):
    folder = root/'firearm-package-fit-v1'; (folder/'native').mkdir(parents=True)
    models = [f'wbwsl_{slot}_{number:03}' for slot, number in zip('bmt', parts)]
    uti = gff(b'UTI ', [('BaseItem', 4, base), *[(f'ModelPart{i}', 0, v) for i, v in zip((1, 2, 3), parts)]])
    entries = {**{(m, 2002): f'model {m}'.encode() for m in models}, (f'i{models[0]}', 3): tga(32, 64), ('srgun_076', 3): b'diffuse',
               (blueprint, 2025): uti, **({('baseitems', 2017): b'private table'} if table else {})}
    hak = erf(b'HAK ', entries); (folder/'native/srgunh.hak').write_bytes(hak + (b'x' if tamper else b''))
    record = {'hak': {'path': 'X:/elsewhere/srgunh.hak', 'sha256': hashlib.sha256(hak).hexdigest()}, 'baseItem': base,
              'identity': {'blueprint': blueprint, 'displayName': 'Test Pistol'}, 'allocation': {'itemClass': 'wbwsl'}}
    (folder/'native/native.json').write_text(json.dumps(record), encoding='utf-8')
    modules = folder/'fixture/userdir/modules'; modules.mkdir(parents=True); (modules/'srgunm.mod').write_bytes(erf(b'MOD ', {('x', 2025): b'x'}))
    return folder


class FirearmSurveyTests(unittest.TestCase):
    def test_a_firearm_package_is_surveyed_without_its_private_table(self):
        with tempfile.TemporaryDirectory() as folder:
            found = P.survey('pistol', package(Path(folder)))
            self.assertTrue(found.firearm); self.assertEqual((found.blueprint, found.base_item, found.appearance), ('srgun_6', 61, 76))
            self.assertEqual(sorted(found.files), ['iwbwsl_b_076.tga', 'srgun_076.tga', 'srgun_6.uti', 'wbwsl_b_076.mdl', 'wbwsl_m_016.mdl', 'wbwsl_t_016.mdl'])

    def test_a_changed_package_an_unknown_carrier_or_a_missing_model_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(P.PublishError, 'missing or changed'): P.survey('pistol', package(Path(folder)/'a', tamper=True))
            with self.assertRaisesRegex(P.PublishError, 'no ammunition'): P.survey('pistol', package(Path(folder)/'b', base=22))
            run = package(Path(folder)/'c'); native = json.loads((run/'native/native.json').read_text())
            hak = erf(b'HAK ', {('srgun_6', 2025): gff(b'UTI ', [('BaseItem', 4, 61), ('ModelPart1', 0, 76), ('ModelPart2', 0, 16), ('ModelPart3', 0, 16)])})
            (run/'native/srgunh.hak').write_bytes(hak); native['hak']['sha256'] = hashlib.sha256(hak).hexdigest()
            (run/'native/native.json').write_text(json.dumps(native))
            with self.assertRaisesRegex(P.PublishError, 'does not carry'): P.survey('pistol', run)
            hak = erf(b'HAK ', {('srgun_6', 2025): gff(b'UTI ', [('BaseItem', 4, 61), ('ModelPart1', 0, 76)])})
            (run/'native/srgunh.hak').write_bytes(hak); native['hak']['sha256'] = hashlib.sha256(hak).hexdigest()
            (run/'native/native.json').write_text(json.dumps(native))
            with self.assertRaisesRegex(P.PublishError, 'lacks a ModelPart'): P.survey('pistol', run)
            hak = erf(b'HAK ', {('srgun_6', 2025): b'x', ('srgun_7', 2025): b'x'})        # a second finish would ship unrecorded
            (run/'native/srgunh.hak').write_bytes(hak); native['hak']['sha256'] = hashlib.sha256(hak).hexdigest()
            (run/'native/native.json').write_text(json.dumps(native))
            with self.assertRaisesRegex(P.PublishError, 'more colour variants'): P.survey('pistol', run)

    def test_a_firearm_is_planned_and_its_carrier_row_reaches_the_shown_part(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); (root/'r').mkdir(); repo = make_repo(root/'r'); (repo/P.BASEITEMS).write_bytes(SLING)
            packages, needs, _ = P.plan(repo, [('pistol', package(root))])
            self.assertEqual(needs, {61: (65, 76)}); self.assertTrue(packages[0].firearm)


class FirearmEffectTests(unittest.TestCase):
    def test_an_effect_build_ships_in_place_of_the_package_model_and_is_recorded(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); (root/'r').mkdir(); repo = make_repo(root/'r'); found = P.survey('pistol', package(root))
            effects = root/'effects'; effects.mkdir(); (effects/'wbwsl_b_076.mdl').write_bytes(EFFECT); (effects/'other.mdl').write_bytes(EFFECT)
            P.with_effects(found, effects); self.assertEqual(list(found.effects), ['wbwsl_b_076.mdl'])
            pub, _ = P.load_exact(repo/P.PUBLICATION); pub['groupingPlan']['families'].append({'id': 'F7', 'baseItemId': 61})
            pub.update(sources={}, approvalEvidence={'userStatements': []}, clientReview='', blueprintPublicationPolicy='')
            P.dump(repo/P.PUBLICATION, pub, False)
            record = P.update_publication(repo, [found], {}, ['ok'], 'reviewed', 'policy')
            rows = {r['sourceResource']: r for r in record['resources']}; shown = rows['wbwsl_b_076.mdl']
            self.assertEqual((shown['sha256'], shown['bytes']), (hashlib.sha256(EFFECT).hexdigest(), len(EFFECT)))
            self.assertEqual(shown['preEffectsSha256'], shown['approvedSourceSha256']); self.assertNotEqual(shown['sha256'], shown['preEffectsSha256'])
            self.assertEqual(shown['firearmEffects'], P.effects_text(EFFECT))
            self.assertNotIn('preEffectsSha256', rows['wbwsl_m_016.mdl']); self.assertEqual(record['items'][0]['family'], 'F7')

    def test_the_recorded_effects_are_the_ones_the_model_holds(self):
        flash, gas, casing = b'srn_flash01\0fxpa_flare\0', b'srn_flash01\0FXPA_smoke01\0', b'srn_casing01\0srnfx_casing\0'
        for data, wanted in ((flash + casing, '(muzzle flash; casing emitters; '), (flash, '(muzzle flash; no casings; '),
                             (gas, '(gas puff, no muzzle flash; no casings; '),
                             (flash + gas + casing, '(muzzle flash and smoke; casing emitters; '),
                             (b'srn_flash01\0', '(srn_flash emitters; no casings; ')):
            self.assertIn(wanted, P.effects_text(data))

    def test_an_effect_must_be_a_compiled_effect_model_of_a_firearm(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); found = P.survey('pistol', package(root)); effects = root/'effects'; effects.mkdir()
            with self.assertRaisesRegex(P.PublishError, 'a model of its own'): P.with_effects(found, effects)
            for body in (b'newmodel srn_flash', b'\0\0\0\0plain', b'\0\0\0\0srn_flash srp_test'):
                (effects/'wbwsl_b_076.mdl').write_bytes(body)
                with self.assertRaisesRegex(P.PublishError, 'not a compiled firing-effect model'): P.with_effects(found, effects)


class SharedCaseTests(unittest.TestCase):
    def gun(self, item, case=b'case'):
        files = {n: (b, 'h.hak') for n, b in ((f'{item}.mdl', b'gun'), ('srn_shell_pst.mdl', case), ('srn_shell_pst.tga', b'brass'))}
        return P.Package(item, Path('run'), item, f'{item}_1', 61, 53, Path('h.hak'), Path('m.mod'), files=files, firearm=True)

    def test_the_first_gun_adds_the_case_and_a_later_one_carries_the_same_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            pack = Path(folder)/'srn_weapon'; pack.mkdir(); first, second = self.gun('a'), self.gun('b')
            P.share_cases(folder, [first, second])
            self.assertEqual(sorted(first.files), ['a.mdl', 'srn_shell_pst.mdl', 'srn_shell_pst.tga'])
            self.assertEqual(sorted(second.files), ['b.mdl'])
            for name in ('srn_shell_pst.mdl', 'srn_shell_pst.tga'): (pack/name).write_bytes(first.files[name][0])
            third = self.gun('c'); P.share_cases(folder, [third]); self.assertEqual(sorted(third.files), ['c.mdl'])
            with self.assertRaises(P.PublishError): P.share_cases(folder, [self.gun('d', case=b'other')])

    def test_the_case_is_recorded_as_a_shared_effect(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/P.PUBLICATION; path.parent.mkdir(parents=True)
            P.dump(path, {'items': [], 'resources': [], 'sharedResourceItems': ['firearm-effects'], 'sources': {},
                          'approvalEvidence': {'userStatements': []}, 'clientReview': '', 'blueprintPublicationPolicy': '',
                          'groupingPlan': {'families': [{'baseItemId': 61, 'id': 'F7'}]}}, False)
            record = P.update_publication(Path(folder), [self.gun('a')], {}, ['yes'], 'seen', 'as is')
            self.assertEqual({r['sourceResource']: r['item'] for r in record['resources']},
                             {'a.mdl': 'a', 'srn_shell_pst.mdl': 'firearm-effects', 'srn_shell_pst.tga': 'firearm-effects'})


class ReplacementTests(unittest.TestCase):
    """A published gun, with hidden parts of its own and a DDS twin, and the package that takes its place."""
    UTI = gff(b'UTI ', [('BaseItem', 4, 61), ('ModelPart1', 0, 76), ('ModelPart2', 0, 16), ('ModelPart3', 0, 16)])
    OLD = {'wbwsl_b_076.mdl': b'old model', 'iwbwsl_b_076.tga': b'old icon', 'srgun_076.tga': b'old picture', 'srgun_076.dds': b'twin', 'wbwsl_m_016.mdl': b'hidden', 'iwbwsl_m_016.tga': b'none', 'srgun_6.uti': UTI}

    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        checked = mock.patch.object(P, 'folder_dds_problems', lambda *_: ([], {})); checked.start(); self.addCleanup(checked.stop)      # the twin here is not a real DDS
        self.repo = make_repo(Path(folder.name)); (self.repo/P.BASEITEMS).write_bytes(SLING.replace(b' 65 ', b' 99 '))
        for name, body in self.OLD.items(): (self.repo/P.WEAPONS/name).write_bytes(body)
        rows = [{'item': 'pistol', 'sourceArchive': 'srgunh.hak', 'sourceResource': n, 'approvedSourceSha256': P.sha(b), 'path': f'srn_weapon/{n}', 'sha256': P.sha(b), 'bytes': len(b), 'resourceType': 3,
                 **({'preEffectsSha256': 'x', 'firearmEffects': 'old emitters'} if n == 'wbwsl_b_076.mdl' else {})} for n, b in self.OLD.items()]
        P.dump(self.repo/P.PUBLICATION, {'items': [{'id': 'pistol', 'name': 'Pistol', 'blueprints': ['srgun_6'], 'sourceArchive': 'srgunh.hak', 'status': 'user-approved', 'family': 'F7'}],
               'resources': rows, 'sharedResourceItems': ['firearm-effects'], 'sources': {'srgunh.hak': 'old archive'}, 'approvalEvidence': {'userStatements': []}, 'clientReview': '',
               'blueprintPublicationPolicy': '', 'groupingPlan': {'families': [{'id': 'F7', 'baseItemId': 61}]}}, False)

    def gun(self, **changes):
        files = {'wbwsl_b_076.mdl': b'new model', 'iwbwsl_b_076.tga': b'new icon', 'srgun_076.tga': b'new picture', 'srgun_6.uti': self.UTI, 'srn_chrome.tga': b'chrome', **changes}
        return P.Package('pistol', Path('run'), 'Pistol', 'srgun_6', 61, 76, Path('srgunh.hak'), Path('m.mod'), files={n: (b, 'srgunh.hak') for n, b in files.items() if b}, archives={'srgunh.hak': 'new archive'}, firearm=True)

    def plan(self, gun, **mode):
        with mock.patch.object(P, 'survey', lambda *_: gun): return P.plan(self.repo, [('pistol', 'run')], **mode)

    def test_a_replacement_keeps_names_blueprint_and_hidden_parts(self):
        gun = self.gun(); self.plan(gun, replace=True); record = P.replace_publication(self.repo, [gun], ['yes'], 'Seen.', '2026-12-23')
        rows = {r['sourceResource']: r for r in record['resources']}; self.assertEqual(sorted(rows), sorted({*self.OLD, 'srn_chrome.tga'} - {'srgun_076.dds'})); self.assertEqual(len(rows), len(record['resources']))
        self.assertEqual((rows['wbwsl_b_076.mdl']['sha256'], rows['wbwsl_m_016.mdl']['sha256'], rows['srn_chrome.tga']['item']), (P.sha(b'new model'), P.sha(b'hidden'), 'firearm-effects'))
        self.assertEqual({n for n, r in rows.items() if r.get('sourceArchiveSha256') == 'old archive'}, {'wbwsl_m_016.mdl', 'iwbwsl_m_016.tga'}, 'the hidden parts are not in the new archive')
        self.assertNotIn('firearmEffects', rows['wbwsl_b_076.mdl']); item, = record['items']; old, = item['replacements']
        self.assertEqual(old['replaced'], {n: P.sha(self.OLD[n]) for n in ('iwbwsl_b_076.tga', 'srgun_076.dds', 'srgun_076.tga', 'wbwsl_b_076.mdl')})
        self.assertEqual((old['sourceArchiveSha256'], record['sources']['srgunh.hak']), ('old archive', 'new archive'))

    def test_the_old_pictures_material_and_maps_leave_with_it(self):
        pack = self.repo/P.WEAPONS; shared = 'texture4 both_n\n'; pack.joinpath('srgun_076.mtr').write_text('texture0 srgun_076\ntexture1 srgun_076_n\ntexture2 null\n' + shared); pack.joinpath('else.mtr').write_text(shared)
        for name in ('srgun_076_n.dds', 'both_n.dds'): pack.joinpath(name).write_bytes(name.encode())
        gun = self.gun(); maps = P.picture_maps(self.repo, gun); self.assertEqual(sorted(maps), ['srgun_076.dds', 'srgun_076.mtr', 'srgun_076_n.dds'], 'a map another material reads stays')
        self.plan(gun, replace=True); record = P.replace_publication(self.repo, [gun], ['yes'], 'Seen.', '2026-12-23', {'pistol': maps})
        self.assertEqual(record['items'][0]['replacements'][0]['replaced']['srgun_076_n.dds'], P.sha(b'srgun_076_n.dds'))
        with mock.patch.object(P, 'survey', lambda *_: self.gun()): self.assertLessEqual(set(maps), set(P.publish(self.repo, [('pistol', 'run')], ['yes'], 'Seen.', None, dry_run=True, replace=True)['replaces']['removed']['pistol']))

    def test_an_older_guns_hidden_parts_have_the_shown_parts_number(self):
        same = gff(b'UTI ', [('BaseItem', 4, 61), ('ModelPart1', 0, 76), ('ModelPart2', 0, 76), ('ModelPart3', 0, 76)]); (self.repo/P.WEAPONS/'srgun_6.uti').write_bytes(same)
        pub, _ = P.load_exact(self.repo/P.PUBLICATION); pub['resources'] = [r for r in pub['resources'] if '_016' not in r['path']]
        for name in ('wbwsl_m_076.mdl', 'iwbwsl_m_076.tga', 'wbwsl_t_076.mdl'): (self.repo/P.WEAPONS/name).write_bytes(b'hidden'); pub['resources'].append({'item': 'pistol', 'path': f'srn_weapon/{name}'})
        pub['resources'].append({'item': 'pistol', 'path': 'srn_2da/baseitems.2da'}); gun = self.gun(**{'srgun_6.uti': same}); self.assertEqual(P.replaced_files(self.repo, pub, gun)[1], {'srgun_076.dds'})
        (self.repo/P.WEAPONS/'wbwsl_t_076.mdl').write_bytes(bytes(P.PLACEHOLDER + 1))
        with self.assertRaisesRegex(P.PublishError, "would still show: .'wbwsl_t_076'"): P.replaced_files(self.repo, pub, gun)

    def test_a_second_finish_and_a_second_blueprint_stay(self):
        pub, ascii_only = P.load_exact(self.repo/P.PUBLICATION); pub['items'][0]['blueprints'] += ['srgun_7', 'srgungl']
        finish = gff(b'UTI ', [('BaseItem', 4, 61), ('ModelPart1', 0, 77), ('ModelPart2', 0, 17), ('ModelPart3', 0, 17)])
        more = {'srgun_7.uti': finish, 'srgungl.uti': self.UTI, 'wbwsl_b_077.mdl': b'other finish', 'srgun_077.tga': b'its picture', 'wbwsl_m_017.mdl': b'its hidden part'}
        for name, body in more.items():
            (self.repo/P.WEAPONS/name).write_bytes(body); pub['resources'].append({'item': 'pistol', 'sourceArchive': 'srgunh.hak', 'sourceResource': name, 'path': f'srn_weapon/{name}', 'sha256': P.sha(body)})
        P.dump(self.repo/P.PUBLICATION, pub, ascii_only); gun = self.gun(); self.plan(gun, replace=True)
        same, left = P.replaced_files(self.repo, pub, gun); self.assertEqual(left, {'srgun_076.dds'}); self.assertEqual(same, {'wbwsl_b_076.mdl', 'iwbwsl_b_076.tga', 'srgun_076.tga', 'srgun_6.uti'})
        rows = {r['sourceResource'] for r in P.replace_publication(self.repo, [gun], ['yes'], 'Seen.', '2026-12-23')['resources']}; self.assertLessEqual(set(more), rows)

    def test_a_published_gun_is_replaced_only_when_asked_and_only_whole(self):
        with self.assertRaisesRegex(P.PublishError, 'Already in srn_weapon'): self.plan(self.gun())
        other = gff(b'UTI ', [('BaseItem', 4, 61), ('ModelPart1', 0, 76), ('ModelPart2', 0, 11), ('ModelPart3', 0, 11)])
        with self.assertRaisesRegex(P.PublishError, 'blueprint unchanged'): self.plan(self.gun(**{'srgun_6.uti': other}), replace=True)
        with self.assertRaisesRegex(P.PublishError, "nothing would use: .'srgun_076.dds', 'srgun_076.tga'"): self.plan(self.gun(**{'srgun_076.tga': None}), replace=True)
        gun = self.gun(); gun.item = 'unknown'
        with self.assertRaisesRegex(P.PublishError, 'only a published firearm'): self.plan(gun, replace=True)
        (self.repo/P.WEAPONS/'other.tga').write_bytes(b'x')
        with self.assertRaisesRegex(P.PublishError, "Already in srn_weapon or listed twice: .'other.tga'"): self.plan(self.gun(**{'other.tga': b'y'}), replace=True)

    def test_a_shared_picture_changes_only_with_every_gun_that_uses_it(self):
        pack = self.repo/P.WEAPONS; pack.joinpath('srn_chrome.tga').write_bytes(b'white'); pack.joinpath('wbwsl_b_076.mdl').write_bytes(b'old model srn_chrome')
        pub, ascii_only = P.load_exact(self.repo/P.PUBLICATION); pub['resources'].append({'item': 'firearm-effects', 'path': 'srn_weapon/srn_chrome.tga', 'sourceResource': 'srn_chrome.tga', 'sha256': P.sha(b'white')}); P.dump(self.repo/P.PUBLICATION, pub, ascii_only)
        gun = self.gun(); self.plan(gun, replace=True); self.assertIn('srn_chrome.tga', gun.files); record = P.replace_publication(self.repo, [gun], ['yes'], 'Seen.', '2026-12-23')
        row, = [r for r in record['resources'] if r['path'].endswith('srn_chrome.tga')]; self.assertEqual((row['item'], row['sha256']), ('firearm-effects', P.sha(b'chrome')))
        self.assertEqual(record['items'][0]['replacements'][0]['replaced']['srn_chrome.tga'], P.sha(b'white'))
        pack.joinpath('wbwsl_b_044.mdl').write_bytes(b'another gun srn_chrome')
        with self.assertRaisesRegex(P.PublishError, "outside this run use it: .'wbwsl_b_044.mdl'"): self.plan(self.gun(), replace=True)
        with self.assertRaisesRegex(P.PublishError, 'differs from the file that ships'): self.plan(self.gun())

    def test_guns_replaced_together_carry_the_same_shared_picture(self):
        self.repo.joinpath(P.WEAPONS, 'srn_chrome.tga').write_bytes(b'white')
        def other(chrome): gun = self.gun(**{'srn_chrome.tga': chrome}); gun.item = 'other'; gun.files['wbwsl_b_044.mdl'] = gun.files.pop('wbwsl_b_076.mdl'); return gun
        for order in (1, -1):
            with self.assertRaisesRegex(P.PublishError, 'different versions of a shared file'): P.share_cases(self.repo, [self.gun(), other(b'white')][::order], True)
        self.assertEqual(P.share_cases(self.repo, [self.gun(), other(b'chrome')], True), {'srn_chrome.tga'})
        self.repo.joinpath(P.WEAPONS, 'wbwsl_b_044.mdl').write_bytes(b'another gun srn_chrome')
        with self.assertRaisesRegex(P.PublishError, 'guns outside this run use it'): P.share_cases(self.repo, [self.gun(), other(None)], True)       # in the run, but approved without the new picture

    def test_a_package_that_overfills_the_pack_is_refused(self):
        gun = self.gun(); after = sum(p.stat().st_size for p in (self.repo/P.WEAPONS).iterdir()) - sum(map(len, (self.OLD[n] for n in ('wbwsl_b_076.mdl', 'iwbwsl_b_076.tga', 'srgun_076.tga', 'srgun_076.dds', 'srgun_6.uti')))) + sum(len(b) for b, _ in gun.files.values())
        with mock.patch.object(P, 'PACK_LIMIT', after): self.plan(self.gun(), replace=True)
        with mock.patch.object(P, 'PACK_LIMIT', after - 1), self.assertRaisesRegex(P.PublishError, 'Compress the guns'): self.plan(self.gun(), replace=True)

    def test_a_gun_whose_picture_was_compressed_is_replaced_by_one_with_a_new_picture(self):
        pub, ascii_only = P.load_exact(self.repo/P.PUBLICATION); (self.repo/P.WEAPONS/'srgun_076.tga').unlink(); pub['resources'] = [r for r in pub['resources'] if r['sourceResource'] != 'srgun_076.tga']
        next(r for r in pub['resources'] if r['sourceResource'] == 'srgun_076.dds').update(sourceResource='srgun_076.tga', compressedFrom={'size': [64, 64]}); P.dump(self.repo/P.PUBLICATION, pub, ascii_only)
        gun = self.gun(); self.plan(gun, replace=True); self.assertEqual(P.replaced_files(self.repo, pub, gun)[1], {'srgun_076.dds'})
        record = P.replace_publication(self.repo, [gun], ['yes'], 'Seen.', '2026-12-30'); self.assertEqual(P.compressed_pictures(record), {}); self.assertIn('srn_weapon/srgun_076.tga', {r['path'] for r in record['resources']})

    def test_a_failed_replacement_puts_the_old_gun_back(self):
        def fail(*_): raise RuntimeError('compile failed')
        before = {p.name: p.read_bytes() for p in (self.repo/P.WEAPONS).iterdir()}; gun = self.gun()
        with mock.patch.object(P, 'survey', lambda *_: gun), mock.patch.object(P, 'reviewer_plan', lambda *_: ([('sw1_', 1)], [])), mock.patch.object(P, 'Tools', mock.Mock()), \
             mock.patch.object(P, 'stock_names', lambda *_: set()), mock.patch.object(P, 'rebuild', fail), self.assertRaisesRegex(RuntimeError, 'compile failed'):
            P.publish(self.repo, [('pistol', 'run')], ['yes'], 'Seen.', 'nwn', replace=True)
        self.assertEqual({p.name: p.read_bytes() for p in (self.repo/P.WEAPONS).iterdir()}, before)


class FirearmReviewerTests(unittest.TestCase):
    TEXT = ('void Equip(string name){\n if(name=="sr_cl36_1"||name=="sr3ab64906_5") {object bullets=CreateItemOnObject("nw_wambu001",actor,99);}\n'
            ' if(name=="sra84e4660_5"||name=="sr6abe18c_6") {object bolts=CreateItemOnObject("nw_wambo001",actor,99);}\n}\n'
            'void main(){\nCreateItemOnObject("sr_cl36_1",pc);SetLocalInt(pc,"SW2_ITEMS",1);}\n'
            'Equip("sw1_m0","old",INVENTORY_SLOT_RIGHTHAND,0);\nSendMessageToPC(pc,"Seventeen weapon/finish NPC pairs and more");\n}')

    def pair(self, blueprint, base, firearm=True):
        return {'package': P.Package('i', Path('.'), 'Item', blueprint, base, 76, Path('h'), Path('m'), firearm=firearm), 'prefix': 'sw9_', 'index': 0, 'x': 1.0}

    def test_each_firearm_reviewer_is_handed_its_carriers_ammunition(self):
        out = P.enter_script(self.TEXT, [self.pair('srpistol_6', 61), self.pair('srrifle_7', 6), self.pair('srknife', 22, False)], 20)
        self.assertIn('name=="sr3ab64906_5"||name=="srpistol_6") {object bullets=', out)
        self.assertIn('name=="sr6abe18c_6"||name=="srrifle_7") {object bolts=', out)
        self.assertNotIn('name=="srknife"', out); self.assertIn('Equip("sw9_m0","srrifle_7",INVENTORY_SLOT_RIGHTHAND,0);', out)

    def test_a_script_without_the_ammunition_line_is_refused(self):
        with self.assertRaisesRegex(P.PublishError, 'hands out bullets'):
            P.enter_script(self.TEXT.replace('object bullets', 'object rounds'), [self.pair('srpistol_6', 61)], 18)


class MeleeReplacementTests(unittest.TestCase):
    """A published blade shown as three parts, its older twin in another class, and the code-built package that takes its place."""
    UTI = gff(b'UTI ', [('BaseItem', 4, 22), ('ModelPart1', 0, 81), ('ModelPart2', 0, 81), ('ModelPart3', 0, 81)])
    NAMES = [f'{p}_{s}_{n}' for p, n in (('wswdg', '081'), ('wswss', '071')) for s in 'bmt']

    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup); self.root = Path(folder.name)
        self.repo = make_repo(self.root); (self.repo/P.BASEITEMS).write_bytes(SLING); pack = self.repo/P.WEAPONS
        self.old = {**{f'{n}.mdl': b'old' for n in self.NAMES}, **{f'i{n}.tga': b'old icon' for n in self.NAMES}, 'srblade_07.tga': b'old picture', 'srblade.uti': self.UTI}
        for name, body in self.old.items(): (pack/name).write_bytes(body)
        (pack/'srblade_07.mtr').write_text('texture0 srblade_07\ntexture1 srblade_07_n\n'); (pack/'srblade_07.dds').write_bytes(b'map'); (pack/'srblade_07_n.dds').write_bytes(b'relief')
        rows = [{'item': 'blade', 'sourceArchive': 'old.hak', 'sourceResource': n, 'path': f'srn_weapon/{n}', 'sha256': P.sha(b), 'bytes': len(b), 'resourceType': 3} for n, b in self.old.items()]
        P.dump(self.repo/P.PUBLICATION, {'items': [{'id': 'blade', 'name': 'Blade', 'blueprints': ['srblade'], 'sourceArchive': 'old.hak', 'status': 'user-approved', 'family': 'F1'}], 'resources': rows, 'sharedResourceItems': [],
               'sources': {'old.hak': 'x'}, 'approvalEvidence': {'userStatements': []}, 'clientReview': '', 'blueprintPublicationPolicy': '', 'groupingPlan': {'families': [{'id': 'F1', 'baseItemId': 22}]}}, False)

    def package(self, folder='run', **changes):
        files = {**{(n, 2002): b'\0\0\0\0' + n.encode() + b' srblade_07' for n in self.NAMES}, **{(f'i{n}', 3): b'icon' for n in self.NAMES}, ('srblade_07', 3): b'new picture', ('srblade', 2025): self.UTI}
        for name, body in changes.items(): stem, kind = name.rsplit('__', 1); files[stem, P.TYPE[kind]] = body
        run = self.root/folder; (run/'native').mkdir(parents=True); hak = erf(b'HAK ', {k: v for k, v in files.items() if v is not None}); (run/'native/srbladeh.hak').write_bytes(hak)
        (run/'native/native.json').write_text(json.dumps({'kind': P.MELEE, 'item': 'blade', 'displayName': 'Blade', 'blueprint': 'srblade', 'baseItem': 22, 'itemClass': 'wswdg', 'hak': {'path': 'srbladeh.hak', 'sha256': P.sha(hak)}})); return run

    def test_all_parts_change_and_the_old_material_leaves(self):
        with mock.patch.object(P, 'reviewer_plan', lambda *_: ([], [])): told = P.publish(self.repo, [('blade', self.package())], ['yes'], 'Seen.', None, dry_run=True, replace=True)
        self.assertEqual(told['replaces']['removed']['blade'], ['srblade_07.dds', 'srblade_07.mtr', 'srblade_07_n.dds']); self.assertEqual(told['maxRange'], {})
        gun, = P.plan(self.repo, [('blade', self.package('again'))], replace=True)[0]; record = P.replace_publication(self.repo, [gun], ['yes'], 'Seen.', '2026-12-31')
        self.assertEqual({r['sourceResource'] for r in record['resources']}, set(self.old)); self.assertEqual({r['sourceArchive'] for r in record['resources']}, {'srbladeh.hak'})
        self.assertEqual(set(record['items'][0]['replacements'][0]['replaced']), set(self.old) - {'srblade.uti'})

    def test_a_replacement_still_says_which_names_override_the_base_game(self):
        """Found in review on 2026-12-31: the AZ-150's rows lost the mark when its models were replaced."""
        pub, plain = P.load_exact(self.repo/P.PUBLICATION); marked = {'wswdg_b_081.mdl', 'wswdg_t_081.mdl'}
        for r in pub['resources']: r.update({'replacesStock': True} if r['sourceResource'] in marked else {})
        P.dump(self.repo/P.PUBLICATION, pub, plain); blade, = P.plan(self.repo, [('blade', self.package())], replace=True)[0]; blade.replaces_stock = ['wswdg_m_081.mdl']
        record = P.replace_publication(self.repo, [blade], ['yes'], 'Seen.', '2026-12-31')
        self.assertEqual({r['sourceResource'] for r in record['resources'] if r.get('replacesStock')}, marked | {'wswdg_m_081.mdl'})

    def test_a_package_that_would_show_the_old_blade_or_nothing_is_refused(self):
        for i, (why, change) in enumerate({'does not carry': {'wswdg_t_081__mdl': None}, 'not compiled': {'wswdg_t_081__mdl': b'newmodel srblade_07'}, 'without an inventory icon': {'iwswdg_m_081__tga': None}, 'name no picture': {'wswss_b_071__mdl': b'\0\0\0\0 other'},
                                            'unexpected resources': {'srblade_07__dds': b'x'}}.items()):
            with self.subTest(why), self.assertRaisesRegex(P.PublishError, why): P.survey('blade', self.package(f'bad{i}', **change))
        half = self.package('half', **{f'{n}__mdl': None for n in self.NAMES[3:]}, **{f'i{n}__tga': None for n in self.NAMES[3:]})
        with self.assertRaisesRegex(P.PublishError, 'nothing would use'): P.plan(self.repo, [('blade', half)], replace=True)
        other = self.package('other', srblade__uti=gff(b'UTI ', [('BaseItem', 4, 22), ('ModelPart1', 0, 81), ('ModelPart2', 0, 81), ('ModelPart3', 0, 81), ('Cost', 4, 5)]))
        with self.assertRaisesRegex(P.PublishError, 'blueprint unchanged'): P.plan(self.repo, [('blade', other)], replace=True)
        with self.assertRaisesRegex(P.PublishError, 'the package is of blade'): P.survey('knife', self.package('named'))

    def test_a_new_weapon_is_not_published_this_way(self):
        with self.assertRaisesRegex(P.PublishError, 'only replaces|Already'): P.plan(self.repo, [('blade', self.package())])


if __name__ == '__main__':
    unittest.main()
