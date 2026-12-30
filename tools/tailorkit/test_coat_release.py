"""A release puts staged coats in place of the published robes of the same names, and writes nothing a gate refuses."""
import json
import shutil
import struct
import unittest
from unittest import mock
from pathlib import Path

from tools.armorkit import publish, registry
from tools.armorkit.test_publish import NUMBER, ROBE, Workspace, drawn, overlay, robe_bake
from tools.armorkit.test_registry import document
from tools.tailorkit import coat_release as release

BODY, JOB, LAYER = 'pmh0', f'coat{NUMBER}', 'tk_lap1_pmh0'
ROBE_NAME = f'{BODY}_robe{NUMBER}'
ICON = f'ipm_robe{NUMBER}.plt'


def tree(root):
    """{path under root: hash} of every file below it."""
    return {path.relative_to(root).as_posix(): publish.sha(path) for path in sorted(Path(root).rglob('*')) if path.is_file()}


class ReleaseTest(Workspace):
    """The stand-in repository with a plain robe published on every body, and a stage holding the Human male's
    detailed one: other bytes, a seated overlay as its supermodel."""

    def setUp(self):
        super().setUp()
        self.registry.write_text(json.dumps(document(ROBE)), encoding='utf-8')
        overlay(self.repo / 'srn_body', 'srn_ba_coat', 'a_ba_coat')
        with (self.repo / 'PROVENANCE.md').open('a', encoding='utf-8') as stream:
            stream.write('\nRobes are packed in `srn_robe`.\n')
        report = self.publish([robe_bake(self.root / 'bakes' / body, body) for body in registry.BODIES])
        self.assertTrue(report['passed'], report['failures'])
        self.stage = self.root / 'stage'
        folder = robe_bake(self.stage / BODY / JOB, BODY, LAYER)
        for end in ('.plt', 'n.tga'):
            (folder / 'resources' / (ROBE_NAME + end)).write_bytes(b'detailed ' + end.encode())
        layer = overlay(self.stage / 'body-overlays', LAYER, 'srn_ba_coat', clips='sit')
        shutil.copyfile(self.repo / 'srn_body' / 'srn_ba_coat.mdl', self.stage / 'body-overlays' / 'srn_ba_coat.mdl')
        record = json.loads((folder / 'bake.json').read_text(encoding='utf-8'))
        record['build'] = {'options': {'seated': True}, 'overlay': {'name': LAYER, 'parent': 'srn_ba_coat', 'sha256': publish.sha(layer)}}
        (folder / 'bake.json').write_text(json.dumps(record), encoding='utf-8')
        (self.stage / 'facility-test.ledger.json').write_text('{"bakes": 1}', encoding='utf-8')
        self.folder = folder
        self.lock = {'resources': {BODY: {JOB: {name: publish.sha(path) for name, path in publish.survey(folder)['files'].items()}}},
                     'overlays': {LAYER + '.mdl': publish.sha(layer)}, 'parents': {'srn_ba_coat.mdl': publish.sha(self.repo / 'srn_body' / 'srn_ba_coat.mdl')}}

    def released(self, **changes):
        options = {'draw_icons': lambda parts, pack, body_pack: {name: b'new ' + blob for name, blob in drawn(parts, pack, body_pack).items()},
                   'channels': lambda path: set(ROBE['channels']), **changes}
        return release.released(self.repo, self.stage, self.lock, **options)

    def gates(self, **changes):
        report = self.released(apply=True, **changes)
        self.assertFalse(report['written'])
        return report['failuresByGate']

    def test_a_staged_coat_replaces_the_published_robe_its_icon_and_its_entry(self):
        before = tree(self.repo)
        report = self.released()
        self.assertTrue(report['passed'], report['failures'])
        self.assertEqual((report['written'], report['coats'], report['icons'], report['overlays']),
                         (False, [f'{BODY} robe {NUMBER}'], [ICON], {LAYER + '.mdl': 'added'}))
        self.assertEqual(tree(self.repo), before)  # only read
        report = self.released(apply=True)
        self.assertTrue(report['written'])
        after = tree(self.repo)
        changed = {name for name in before.keys() | after.keys() if before.get(name) != after.get(name)}
        self.assertEqual(changed, {f'srn_robe/{ROBE_NAME}{end}' for end in ('.mdl', '.plt', 'n.tga')} | {f'srn_robe/{ICON}', f'srn_body/{LAYER}.mdl', publish.HANDOFF.as_posix()})
        self.assertEqual(sorted(report['changed']), sorted(Path(name).name for name in changed if name.startswith('srn_robe/')))  # the material is the same file
        for name, digest in self.lock['resources'][BODY][JOB].items():
            self.assertEqual(after[f'srn_robe/{name}'], digest)
        self.assertEqual(after[f'srn_body/{LAYER}.mdl'], self.lock['overlays'][LAYER + '.mdl'])
        handoff = json.loads((self.repo / publish.HANDOFF).read_text(encoding='utf-8'))
        entry, = release.robe_entry(handoff, 'facility-test', BODY, NUMBER)
        self.assertEqual({one['name']: one['sha256'] for one in entry['resources']}, self.lock['resources'][BODY][JOB])
        self.assertEqual((entry['bake']['sha256'], [one['name'] for one in entry['records']]), (publish.sha(self.folder / 'bake.json'), ['stage/facility-test.ledger.json']))
        # every published file is still the one the handoff records, as the repository's own check and the next publication hold it
        for one in [resource for outfit in handoff['outfits'] for resource in outfit['resources']] + handoff['iconFiles']:
            self.assertEqual(after[f'{publish.pack_of(one["name"])}/{one["name"]}'], one['sha256'], one['name'])
        again = self.released(apply=True)  # released already: the same bytes, the overlay held
        self.assertEqual((again['passed'], again['changed'], again['overlays']), (True, [], {LAYER + '.mdl': 'held'}))

    def test_only_the_robes_entry_is_taken_for_an_outfit_with_other_parts_of_the_number(self):
        handoff = {'outfits': [{'model': 'street', 'body': BODY, 'number': 4020, 'resources': [{'name': 'pmh0_belt4020.mdl'}, {'name': 'belt4020n_87e6.tga'}]},
                               {'model': 'street', 'body': BODY, 'number': 4020, 'resources': [{'name': 'pmh0_robe4020.mdl'}, {'name': 'pmh0_robe4020n.tga'}]},
                               {'model': 'street', 'body': 'pfh0', 'number': 4020, 'resources': [{'name': 'pfh0_robe4020.mdl'}]}]}
        self.assertEqual(release.robe_entry(handoff, 'street', BODY, 4020), [handoff['outfits'][1]])

    def test_a_stage_that_is_not_the_pinned_one_or_not_a_published_robe_is_refused(self):
        self.lock['resources'][BODY][JOB][ROBE_NAME + '.plt'] = 'f' * 64
        self.assertEqual(self.gates(), {'stage': 1})
        self.lock['resources'] = {'pmh0': {'coat6021': self.lock['resources'][BODY][JOB]}}
        shutil.copytree(self.folder, self.stage / BODY / 'coat6021')
        self.assertEqual(self.gates(), {'stage': 1})  # a bake of another number than its folder's

    def test_a_published_file_changed_since_or_recorded_twice_is_refused(self):
        before = tree(self.repo)
        held = self.repo / 'srn_robe' / (ROBE_NAME + '.plt')
        saved = held.read_bytes()
        held.write_bytes(b'edited by hand')
        self.assertEqual(self.gates(), {'published': 1})
        held.write_bytes(saved)
        self.assertEqual(tree(self.repo), before)
        handoff = json.loads((self.repo / publish.HANDOFF).read_text(encoding='utf-8'))
        other, = release.robe_entry(handoff, 'facility-test', 'pfh0', NUMBER)
        other['resources'].append({'name': ROBE_NAME + 'n.tga', 'sha256': 'f' * 64, 'bytes': 1})
        (self.repo / publish.HANDOFF).write_text(json.dumps(handoff), encoding='utf-8')
        self.assertEqual(self.gates(), {'published': 1})

    def test_channels_colours_and_map_size_are_held_as_a_publication_holds_them(self):
        self.assertEqual(self.gates(channels=lambda path: set(ROBE['channels']) | ({'leather2'} if 'stage' in Path(path).parts else set())), {'channels': 1})
        self.assertEqual(self.gates(channels=lambda path: {'cloth1'}), {'channels': 1})
        relief = self.folder / 'resources' / (ROBE_NAME + 'n.tga')
        relief.write_bytes(bytes(2) + bytes([2]) + bytes(9) + struct.pack('<HH', 2048, 2048) + bytes([24, 0]))
        self.lock['resources'][BODY][JOB][relief.name] = publish.sha(relief)
        self.assertEqual(self.gates(), {'relief': 1})
        relief.write_bytes(bytes(2) + bytes([2]) + bytes(9) + struct.pack('<HH', 1024, 1024) + bytes([24, 0]))
        self.lock['resources'][BODY][JOB][relief.name] = publish.sha(relief)
        with mock.patch.object(publish, 'suggested', return_value={'cloth1': 3}):
            self.assertEqual(self.gates(), {'colours': 1})
        self.assertTrue(self.released(apply=True)['written'])

    def test_a_material_that_stays_and_names_a_replaced_map_is_refused(self):
        other = self.repo / 'srn_robe' / f'pfh0_robe{NUMBER}.mtr'
        other.write_bytes(other.read_bytes().replace(f'pfh0_robe{NUMBER}n'.encode(), f'{ROBE_NAME}n'.encode()))
        self.assertEqual(self.gates().get('shared'), 1)

    def test_the_overlays_are_the_pinned_ones_over_the_parents_built_on(self):
        parent = self.repo / 'srn_body' / 'srn_ba_coat.mdl'
        saved = parent.read_bytes()
        parent.write_bytes(saved + b'# new clips\n')
        self.assertEqual(self.gates(), {'overlays': 1})  # the bodies' pack moved on since the stage was built
        parent.write_bytes(saved)
        overlay(self.repo / 'srn_body', LAYER, 'srn_ba_coat', clips='sitdown')
        self.assertEqual(self.gates(), {'overlays': 1})  # another file under the overlay's name
        (self.repo / 'srn_body' / (LAYER + '.mdl')).unlink()
        staged = self.stage / 'body-overlays' / (LAYER + '.mdl')
        staged.write_bytes(staged.read_bytes() + b'\n')
        self.assertEqual(self.gates(), {'overlays': 1})

    def test_the_repositorys_body_contract_lists_the_overlays_first(self):
        contract = self.repo / release.CONTRACT
        contract.parent.mkdir(parents=True)
        contract.write_text(json.dumps({'resources': [{'path': 'srn_body/srn_ba_coat.mdl', 'sha256': self.lock['parents']['srn_ba_coat.mdl']}]}), encoding='utf-8')
        self.assertEqual(self.gates(), {'contract': 1})
        contract.write_text(json.dumps({'resources': [{'path': f'srn_body/{LAYER}.mdl', 'sha256': self.lock['overlays'][LAYER + '.mdl']}]}), encoding='utf-8')
        report = self.released(apply=True)
        self.assertEqual((report['written'], report['skipped']), (True, []))

    def test_a_write_that_fails_puts_the_tree_back(self):
        before = tree(self.repo)
        copy, robes = shutil.copyfile, []

        def failing(source, target):
            if Path(target).parent == self.repo / 'srn_robe' and Path(source).parent != Path(target).parent:
                robes.append(target)
                if len(robes) == 2:
                    raise OSError('disk full')
            return copy(source, target)
        with mock.patch.object(release.shutil, 'copyfile', failing), self.assertRaisesRegex(OSError, 'disk full'):
            self.released(apply=True)
        self.assertEqual(tree(self.repo), before)  # the overlay written first is gone again, the first robe file is the old one

    def test_a_trial_root_is_a_new_scratch_folder_with_the_packs_and_records(self):
        with self.assertRaisesRegex(ValueError, 'ignored output or .tmp'):
            release.seed(self.root / 'elsewhere', self.repo)
        root = release.seed(self.repo / '.tmp' / 'trial', self.repo)
        self.assertEqual({name: digest for name, digest in tree(root).items() if name != publish.TRIAL},
                         {name: digest for name, digest in tree(self.repo).items() if name.split('/')[0] in ('srn_robe', 'srn_body', 'docs')})
        with self.assertRaisesRegex(ValueError, 'new folder'):
            release.seed(root, self.repo)
        report = release.released(root, self.stage, self.lock, body_pack=self.repo / 'srn_body', apply=True, draw_icons=drawn, channels=lambda path: set(ROBE['channels']))
        self.assertEqual((report['written'], len(report['skipped'])), (True, 1))  # a trial has no body contract to hold
        self.assertTrue((root / 'srn_body' / (LAYER + '.mdl')).is_file())
        self.assertFalse((self.repo / 'srn_body' / (LAYER + '.mdl')).exists())


if __name__ == '__main__':
    unittest.main()
