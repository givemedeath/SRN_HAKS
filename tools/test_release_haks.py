"""tools/release_haks.py: the release file's shape, its byte-for-byte rebuilds and what it refuses."""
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
