"""tools/release_haks.py: the release file's shape, its byte-for-byte rebuilds and what it refuses."""
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import release_haks  # noqa: E402
import shared_tools  # noqa: E402


def tools_available():
    try:
        shared_tools.resolve_tool('erf')
        shared_tools.resolve_tool('tlk')
        return True
    except (ValueError, OSError):
        return False


def git(repo, *args):
    return subprocess.run(['git', '-C', str(repo), '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                           '-c', 'commit.gpgsign=false', *args], check=True, capture_output=True, text=True).stdout.strip()


class ErfDateTests(unittest.TestCase):
    def test_stamp_sets_year_and_day_and_nothing_else(self):
        with tempfile.TemporaryDirectory() as holder:
            path = Path(holder) / 'x.hak'
            body = bytearray(b'HAK V1.0' + bytes(152) + b'payload')
            path.write_bytes(bytes(body))
            when = release_haks.dt.datetime(2026, 12, 19, tzinfo=release_haks.dt.timezone.utc)
            release_haks.stamp_erf_date(path, when)
            data = path.read_bytes()
            self.assertEqual(int.from_bytes(data[32:36], 'little'), 126)
            self.assertEqual(int.from_bytes(data[36:40], 'little'), 352)
            self.assertEqual(data[:32] + data[40:], bytes(body[:32] + body[40:]))

    def test_stamp_refuses_other_archives(self):
        with tempfile.TemporaryDirectory() as holder:
            path = Path(holder) / 'x.erf'
            path.write_bytes(b'ERF V1.0' + bytes(200))
            with self.assertRaises(release_haks.Refused):
                release_haks.stamp_erf_date(path, release_haks.dt.datetime(2026, 1, 1))


class ExclusionsTests(unittest.TestCase):
    def test_a_document_that_is_no_object_is_refused(self):
        with tempfile.TemporaryDirectory() as holder:
            repo = Path(holder)
            (repo / 'tools').mkdir()
            for document in ([], 'a pack name', None):
                (repo / 'tools' / 'release-exclusions.json').write_text(json.dumps(document))
                with self.assertRaisesRegex(release_haks.Refused, 'no exclusions list'):
                    release_haks.exclusions(repo)


class RepositoryTests(unittest.TestCase):
    """This repository's own lists, read from git's index (CI checks the pack folders out only for pack tests)."""

    def test_the_music_and_the_four_tilesets_are_left_out(self):
        left_out = release_haks.exclusions()
        self.assertLessEqual({'srn_' + name for name in ('music', 't_sjm01', 't_vac01', 't_vmp01', 't_vmr01')}, set(left_out))
        registered = [p['Name'] for p in release_haks.configuration()[1]]
        self.assertLessEqual(set(left_out), set(registered))

    def test_no_released_pack_holds_a_resource_of_an_excluded_one(self):
        barred = release_haks.excluded_resources()
        packs, left_out = release_haks.release_packs()[1:]
        self.assertEqual(set(barred.values()), set(left_out))
        self.assertEqual(barred['.bmu'], 'srn_' + 'music')
        for pack in packs:
            names = release_haks.tracked_files(release_haks.ROOT / pack['Path'])
            self.assertTrue(names, pack['Name'])
            release_haks.refuse_excluded(pack['Name'], names, barred)

    def test_source_archives_leave_the_same_packs_out(self):
        """GitHub adds a source archive to every published release; export-ignore keeps a folder out of it."""
        folders = {p['Name']: Path(p['Path']).as_posix() for p in release_haks.configuration()[1]}
        lines = release_haks.git('check-attr', 'export-ignore', '--', *folders.values()).splitlines()
        ignored = {line.split(': ')[0] for line in lines if line.endswith(': set')}
        self.assertEqual(ignored, {folders[name] for name in release_haks.exclusions()})


@unittest.skipUnless(tools_available(), 'pinned nwn_erf and nwn_tlk unavailable (run tools/Bootstrap-Tools.ps1)')
class ReleaseTests(unittest.TestCase):
    """A stand-in repository: packs srn_b and srn_a (in that order), srn_a with one copy, and a two-entry talk table."""

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        base = Path(holder.name)
        self.repo, self.out = base / 'repo', base / 'out'
        (self.repo / 'tools').mkdir(parents=True)
        for name in ('shared-tools.lock.json', 'toolchain.lock.json'):
            shutil.copyfile(TOOLS / name, self.repo / 'tools' / name)
        (self.repo / 'srn_b').mkdir()
        (self.repo / 'srn_b' / 'thing.2da').write_bytes(b'2DA V2.0\n\n    Label\n0   x\n')
        (self.repo / 'srn_a').mkdir()
        (self.repo / 'srn_a' / 'held.tga').write_bytes(bytes(64))
        (self.repo / 'docs').mkdir()
        (self.repo / 'docs' / 'copies.json').write_text(json.dumps(
            {'kind': 'srn-hak-copies', 'schemaVersion': 1, 'pack': 'srn_a', 'copies': {'copy_of_held.tga': 'held.tga'}}))
        (self.repo / 'srn_tlk').mkdir()
        tlk = TOOLS.parent / 'srn_tlk' / 'srn.tlk.json'
        if tlk.is_file():
            shutil.copyfile(tlk, self.repo / 'srn_tlk' / 'srn.tlk.json')
        else:
            (self.repo / 'srn_tlk' / 'srn.tlk.json').write_text(json.dumps(
                {'language': 0, 'entries': [{'id': 0, 'text': 'Bad Strref'}, {'id': 1, 'text': 'One'}]}))
        (self.repo / 'hakbuilder.json').write_text(json.dumps({
            'TlkPath': './output/srn.tlk', 'TlkSource': './srn_tlk/srn.tlk.json', 'OutputPath': './output/',
            'HakList': [{'Name': 'srn_b', 'Path': './srn_b/', 'CompileModels': False},
                        {'Name': 'srn_a', 'Path': './srn_a/', 'CompileModels': False, 'Copies': './docs/copies.json'}]}))
        (self.repo / 'tools' / 'release-exclusions.json').write_text(json.dumps(
            {'schemaVersion': 1, 'kind': 'srn-release-exclusions', 'packs': {}}))
        git(self.repo, 'init', '-q')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'fixture')

    def run_release(self, *args, **kwargs):
        # The real checkout's tool root: the stand-in repository has none of its own.
        root = shared_tools.tools_root()[0]
        return release_haks.release(*args, repo=self.repo, tools_root=str(root), log=lambda *_: None, **kwargs)

    def test_release_file_is_what_the_world_import_reads(self):
        document = self.run_release('v1.2.3', self.out)
        self.assertEqual(document['commit'], git(self.repo, 'rev-parse', 'HEAD'))
        self.assertTrue(document['complete'])
        self.assertTrue(document['doubleBuild'])
        # SRN_SPRAWLER scripts/lib/world-repo.mjs checkRelease: these patterns, packs in mount order.
        self.assertRegex(document['commit'], r'\A[0-9a-f]{40}\Z')
        self.assertEqual([p['file'] for p in document['packs']], ['srn_b.hak', 'srn_a.hak'])
        for row in document['packs'] + [document['talkTable']]:
            self.assertRegex(row['sha256'], r'\A[0-9a-f]{64}\Z')
            self.assertEqual(release_haks.sha256(self.out / row['file']), row['sha256'])
        self.assertRegex(document['talkTable']['file'], r'\A[a-z0-9_]{1,16}\.tlk\Z')
        self.assertEqual(json.loads((self.out / 'release.json').read_text()), document)
        sums = (self.out / 'SHA256SUMS').read_text().splitlines()
        self.assertEqual(len(sums), 3)
        listing = subprocess.run([shared_tools.resolve_tool('erf')['path'], '-f', str(self.out / 'srn_a.hak'), '-t'],
                                 capture_output=True, text=True, check=True).stdout.split()
        self.assertEqual(sorted(listing), ['copy_of_held.tga', 'held.tga'])

    def test_a_rebuild_gives_the_same_bytes(self):
        first = self.run_release('v1.0.0', self.out)
        second = self.run_release('v1.0.0', self.out.with_name('out2'))
        self.assertEqual(first['packs'], second['packs'])
        self.assertEqual(first['talkTable'], second['talkTable'])

    def test_a_subset_is_marked_as_no_release(self):
        document = self.run_release('v1.0.0', self.out, packs=['srn_a'], single=True)
        self.assertFalse(document['complete'])
        self.assertFalse(document['doubleBuild'])
        self.assertEqual([p['file'] for p in document['packs']], ['srn_a.hak'])

    def test_refusals(self):
        cases = [
            (dict(tag='latest', output=self.out), 'no release tag'),
            (dict(tag='v1.0.0', output=self.repo / 'inside'), 'outside the repository'),
            (dict(tag='v1.0.0', output=self.out, packs=['srn_z']), 'Unknown or excluded HAK pack'),
            (dict(tag='v1.0.0', output=self.out, single=True), 'dry runs'),
            (dict(tag='v1.0.0', output=self.out, commit='0' * 40), 'not the release commit'),
        ]
        for kwargs, words in cases:
            with self.subTest(words=words), self.assertRaisesRegex(release_haks.Refused, words):
                self.run_release(**kwargs)
        self.out.mkdir()
        (self.out / 'stale.hak').write_bytes(b'x')
        with self.assertRaisesRegex(release_haks.Refused, 'not empty'):
            self.run_release('v1.0.0', self.out)
        (self.repo / 'srn_a' / 'new.tga').write_bytes(b'x')
        with self.assertRaisesRegex(release_haks.Refused, 'uncommitted or untracked'):
            self.run_release('v1.0.0', self.out.with_name('out3'))

    def test_excluded_packs_are_left_out_and_listed(self):
        (self.repo / 'tools' / 'release-exclusions.json').write_text(json.dumps(
            {'schemaVersion': 1, 'kind': 'srn-release-exclusions', 'packs': {'srn_b': 'not cleared'}}))
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'exclude')
        document = self.run_release('v1.0.0', self.out)
        self.assertTrue(document['complete'])
        self.assertEqual([p['file'] for p in document['packs']], ['srn_a.hak'])
        self.assertEqual(document['excluded'], [{'pack': 'srn_b', 'reason': 'not cleared'}])
        self.assertFalse((self.out / 'srn_b.hak').exists())
        with self.assertRaisesRegex(release_haks.Refused, 'excluded'):
            self.run_release('v1.0.0', self.out.with_name('out2'), packs=['srn_b'])

    def exclude(self, *names, types=None):
        (self.repo / 'tools' / 'release-exclusions.json').write_text(json.dumps(
            {'schemaVersion': 1, 'kind': 'srn-release-exclusions', 'packs': {n: 'not cleared' for n in names},
             'resourceTypes': types or {}}))
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'exclude')

    def check(self, folder=None):
        return release_haks.check_release(folder or self.out, self.repo, str(shared_tools.tools_root()[0]))

    def test_a_resource_of_an_excluded_pack_is_refused_in_another(self):
        self.exclude('srn_b')
        (self.repo / 'srn_a' / 'thing.2da').write_bytes(b'2DA V2.0\n\n    Label\n0   other\n')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'held twice')
        with self.assertRaisesRegex(release_haks.Refused, r'srn_a\.hak holds 1 .*srn_b: thing\.2da'):
            self.run_release('v1.0.0', self.out)

    def test_a_copy_named_as_an_excluded_resource_is_refused(self):
        (self.repo / 'srn_b' / 'copy_of_held.tga').write_bytes(bytes(8))
        self.exclude('srn_b')
        with self.assertRaisesRegex(release_haks.Refused, r'srn_a\.hak holds 1 .*copy_of_held\.tga'):
            self.run_release('v1.0.0', self.out)

    def test_a_file_of_a_barred_type_is_refused_once_moved(self):
        (self.repo / 'srn_b' / 'tune.bmu').write_bytes(b'BMU V1.0')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'music')
        git(self.repo, 'mv', 'srn_b/tune.bmu', 'srn_a/other.bmu')
        self.exclude('srn_b')
        self.run_release('v1.0.0', self.out)
        self.check()
        self.exclude('srn_b', types={'bmu': 'srn_b'})
        with self.assertRaisesRegex(release_haks.Refused, r'srn_a\.hak holds 1 .*srn_b: other\.bmu'):
            self.run_release('v1.0.0', self.out.with_name('out2'))
        with self.assertRaisesRegex(release_haks.Refused, r'srn_a\.hak holds 1 .*srn_b: other\.bmu'):
            self.check()

    def test_letter_case_hides_nothing(self):
        barred = {'thing.2da': 'srn_b', '.bmu': 'srn_b'}
        for name in ('THING.2da', 'Other.BMU'):
            with self.subTest(name), self.assertRaisesRegex(release_haks.Refused, 'srn_b'):
                release_haks.refuse_excluded('srn_a.hak', [name], barred)

    def test_an_excluded_pack_git_tracks_nothing_of_is_refused(self):
        builder = json.loads((self.repo / 'hakbuilder.json').read_text())
        builder['HakList'][0]['Path'] = './gone/'
        (self.repo / 'hakbuilder.json').write_text(json.dumps(builder))
        self.exclude('srn_b')
        with self.assertRaisesRegex(release_haks.Refused, 'tracks no file in ./gone/'):
            self.run_release('v1.0.0', self.out)

    def test_a_broken_or_missing_exclusions_list_is_refused(self):
        self.run_release('v1.0.0', self.out)
        for types in ({'bmu': 'srn_a'}, {'.bmu': 'srn_b'}, {'bmu': ['srn_b']}, ['bmu']):
            with self.subTest(types=types), self.assertRaisesRegex(release_haks.Refused, 'no exclusions list'):
                self.exclude('srn_b', types=types)
                self.check()
        self.exclude('srn_z')
        with self.assertRaisesRegex(release_haks.Refused, 'does not register: srn_z'):
            self.check()
        (self.repo / 'tools' / 'release-exclusions.json').unlink()
        git(self.repo, 'commit', '-qam', 'gone')
        for run in (self.check, lambda: self.run_release('v1.0.0', self.out.with_name('out2'))):
            with self.assertRaisesRegex(release_haks.Refused, 'is missing'):
                run()

    def test_check_accepts_what_the_build_wrote(self):
        self.assertEqual(self.run_release('v1.0.0', self.out), self.check())
        subset = self.out.with_name('out2')
        self.run_release('v1.0.0-dryrun', subset, packs=['srn_a'], single=True)
        self.assertFalse(self.check(subset)['complete'])
        self.run_release('v1.0.0', self.out.with_name('out4'), packs=['srn_a'], single=True)
        with self.assertRaisesRegex(release_haks.Refused, 'no whole release'):
            self.check(self.out.with_name('out4'))
        self.exclude('srn_b')
        out = self.out.with_name('out3')
        self.assertEqual(self.run_release('v1.0.0', out), self.check(out))

    def test_check_refuses_a_release_built_before_the_exclusion(self):
        self.run_release('v1.0.0', self.out)
        self.exclude('srn_b')
        with self.assertRaisesRegex(release_haks.Refused, r'srn_b\.hak is excluded, but is in release\.json, the folder, SHA256SUMS'):
            self.check()

    def test_check_refuses_a_folder_that_was_changed(self):
        # A third pack, so that two are left to be out of order.
        builder = json.loads((self.repo / 'hakbuilder.json').read_text())
        builder['HakList'].append({'Name': 'srn_d', 'Path': './srn_d/', 'CompileModels': False})
        (self.repo / 'hakbuilder.json').write_text(json.dumps(builder))
        (self.repo / 'srn_d').mkdir()
        (self.repo / 'srn_d' / 'more.tga').write_bytes(bytes(32))
        self.exclude('srn_b')
        self.run_release('v1.0.0', self.out)
        release, sums, pack = (self.out / n for n in ('release.json', 'SHA256SUMS', 'srn_a.hak'))
        document, original, archive = json.loads(release.read_text()), sums.read_text(), pack.read_bytes()
        kept = {p.name: p.read_bytes() for p in self.out.iterdir()}

        def restore():
            for path in self.out.iterdir():
                path.unlink()
            for name, data in kept.items():
                (self.out / name).write_bytes(data)

        cases = {
            'an excluded archive dropped in': (lambda: (self.out / 'srn_b.hak').write_bytes(archive), r'srn_b\.hak is excluded, but is in the folder'),
            'an excluded pack in the sums': (lambda: sums.write_text(original + f"{'0' * 64}  srn_b.hak\n"), 'is in SHA256SUMS'),
            'another file dropped in': (lambda: (self.out / 'notes.txt').write_bytes(b'x'), 'different files: notes.txt'),
            'a pack missing': (pack.unlink, 'different files: srn_a.hak'),
            'a pack changed': (lambda: pack.write_bytes(archive + b'x'), 'not the file release.json describes'),
            'an exclusion unreported': (lambda: release.write_text(json.dumps({**document, 'excluded': []})), 'other exclusions.*srn_b'),
            'a pack unlisted': (lambda: release.write_text(json.dumps({**document, 'packs': []})), 'not excluded, in its order'),
            'the packs in another order': (lambda: release.write_text(json.dumps(
                {**document, 'packs': document['packs'][::-1]})), 'order or a repeated file'),
            'other sums': (lambda: sums.write_text(original.replace(original[:64], '0' * 64)), 'SHA256SUMS and release.json disagree'),
            'an exclusion the list does not have': (lambda: release.write_text(json.dumps(
                {**document, 'excluded': [*document['excluded'], {'pack': 'srn_c', 'reason': 'x'}]})), 'other exclusions.*srn_c'),
            'another size': (lambda: release.write_text(json.dumps({**document, 'packs': [
                {**document['packs'][0], 'bytes': 1}, *document['packs'][1:]]})), 'not the file release.json describes'),
            'built once': (lambda: release.write_text(json.dumps({**document, 'doubleBuild': False})), 'no whole release'),
            'a part of a release': (lambda: release.write_text(json.dumps({**document, 'complete': False})), 'no whole release'),
            'no tag': (lambda: release.write_text(json.dumps({**document, 'tag': 'latest'})), 'no readable release.json'),
            'no commit': (lambda: release.write_text(json.dumps({**document, 'commit': None})), 'no readable release.json'),
            'a name that is no text': (lambda: release.write_text(json.dumps(
                {**document, 'excluded': [{'pack': 1, 'reason': 'x'}]})), 'no readable release.json'),
            'no release file': (release.unlink, 'no readable release.json'),
            'a release file of another shape': (lambda: release.write_text('[]'), 'no readable release.json'),
        }
        for name, (change, words) in cases.items():
            with self.subTest(name):
                restore()
                self.check()
                change()
                with self.assertRaisesRegex(release_haks.Refused, words):
                    self.check()

    def test_check_reads_the_archives_and_not_only_their_names(self):
        """An excluded pack renamed to an allowed one, with release.json and SHA256SUMS made to match."""
        self.run_release('v1.0.0', self.out)
        self.exclude('srn_b')
        (self.out / 'srn_b.hak').replace(self.out / 'srn_a.hak')
        document = json.loads((self.out / 'release.json').read_text())
        document['packs'] = [{**document['packs'][0], 'file': 'srn_a.hak'}]
        document['excluded'] = [{'pack': 'srn_b', 'reason': 'not cleared'}]
        (self.out / 'release.json').write_text(json.dumps(document))
        (self.out / 'SHA256SUMS').write_text(''.join(
            f"{row['sha256']}  {row['file']}\n" for row in [*document['packs'], document['talkTable']]))
        with self.assertRaisesRegex(release_haks.Refused, r'srn_a\.hak holds 1 .*srn_b: thing\.2da'):
            self.check()

    def test_the_command_line_takes_a_build_or_a_check(self):
        for args in ([], ['--tag', 'v1.0.0'], ['--check', 'x', '--tag', 'v1.0.0'], ['--check', 'x', '--single-build']):
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                release_haks.main(args)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(release_haks.main(['--check', str(self.out)]), 2)

    def test_an_exclusion_of_an_unknown_pack_is_refused(self):
        (self.repo / 'tools' / 'release-exclusions.json').write_text(json.dumps(
            {'schemaVersion': 1, 'kind': 'srn-release-exclusions', 'packs': {'srn_z': 'gone'}}))
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'exclude')
        with self.assertRaisesRegex(release_haks.Refused, 'does not register: srn_z'):
            self.run_release('v1.0.0', self.out)

    def test_an_ignored_file_in_a_pack_is_refused(self):
        (self.repo / '.gitignore').write_text('*.bak\n')
        git(self.repo, 'add', '-A')
        git(self.repo, 'commit', '-q', '-m', 'ignore')
        (self.repo / 'srn_a' / 'old.bak').write_bytes(b'x')
        with self.assertRaisesRegex(release_haks.Refused, 'does not track.*old.bak'):
            self.run_release('v1.0.0', self.out)

    def test_copies_lists_are_read_as_strictly_as_the_build(self):
        builder = json.loads((self.repo / 'hakbuilder.json').read_text())
        for copies, document, words in (
                ('', None, 'does not exist'),
                ('./docs/copies.json', {'kind': 'srn-hak-copies', 'schemaVersion': 1.0, 'pack': 'srn_a',
                                        'copies': {'copy_of_held.tga': 'held.tga'}}, 'no copies list')):
            with self.subTest(words=words):
                builder['HakList'][1]['Copies'] = copies
                (self.repo / 'hakbuilder.json').write_text(json.dumps(builder))
                if document:
                    (self.repo / 'docs' / 'copies.json').write_text(json.dumps(document))
                with self.assertRaisesRegex(release_haks.Refused, words):
                    release_haks.copies_of(builder['HakList'][1], self.repo)

    def test_a_broken_copies_list_is_refused(self):
        (self.repo / 'docs' / 'copies.json').write_text(json.dumps(
            {'kind': 'srn-hak-copies', 'schemaVersion': 1, 'pack': 'srn_a', 'copies': {'x.tga': 'missing.tga'}}))
        git(self.repo, 'commit', '-qam', 'broken')
        with self.assertRaisesRegex(release_haks.Refused, 'holds no missing.tga'):
            self.run_release('v1.0.0', self.out)


if __name__ == '__main__':
    unittest.main()
