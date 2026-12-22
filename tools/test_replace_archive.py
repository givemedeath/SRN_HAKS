"""Archive builds replace the file in `output/` and never write into it: it may be a hard link to a retired worktree's
archive (seven archived packs changed on 2026-12-22)."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools import shared_tools
from tools.itemkit import publish
from tools.phenotypes import pack_derived_elf, pack_derived_orc, pack_derived_troll
from tools.replace_archive import replacing

TOOLS = Path(__file__).resolve().parent
PS = shutil.which('pwsh')
OLD = b'an archived build, longer than the header of the new one' * 40


def tools_available():
    try:
        return bool(shared_tools.resolve_tool('erf') and shared_tools.resolve_tool('tlk'))
    except (ValueError, OSError):
        return False


class ReplacingTests(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.target, self.archived = Path(holder.name) / 'output' / 'pack.hak', Path(holder.name) / 'archived.hak'

    def link(self):
        self.archived.write_bytes(OLD)
        self.target.parent.mkdir()
        os.link(self.archived, self.target)

    def test_the_new_file_takes_the_name_and_the_linked_one_keeps_its_bytes(self):
        self.link()
        with replacing(self.target) as built:
            self.assertEqual(built.name, 'pack.hak')
            built.write_bytes(b'new')
            self.assertEqual(self.target.read_bytes(), OLD)
        self.assertEqual((self.target.read_bytes(), self.archived.read_bytes()), (b'new', OLD))
        self.assertEqual(os.listdir(self.target.parent), ['pack.hak'])

    def test_a_first_build_makes_the_folder_and_what_a_killed_build_left_is_cleared(self):
        left = self.target.parent / '.building-pack.hak'
        left.mkdir(parents=True)
        (left / 'pack.hak').write_bytes(b'half')
        with replacing(self.target) as built:
            self.assertFalse(built.exists())
            built.write_bytes(b'new')
        self.assertEqual(self.target.read_bytes(), b'new')
        shutil.rmtree(self.target.parent)
        with replacing(self.target) as built:
            built.write_bytes(b'new')
        self.assertEqual(self.target.read_bytes(), b'new')

    def test_a_build_that_fails_or_makes_nothing_leaves_the_old_file(self):
        self.link()
        with self.assertRaisesRegex(RuntimeError, 'erf failed'), replacing(self.target) as built:
            built.write_bytes(b'half')
            raise RuntimeError('erf failed')
        with self.assertRaises(FileNotFoundError), replacing(self.target):
            pass
        self.assertTrue(os.path.samefile(self.target, self.archived))
        self.assertEqual(self.archived.read_bytes(), OLD)
        self.assertEqual(os.listdir(self.target.parent), ['pack.hak'])


@unittest.skipUnless(PS and tools_available(), 'pwsh or the pinned nwn_erf and nwn_tlk unavailable (run tools/Bootstrap-Tools.ps1)')
class PackBuildTests(unittest.TestCase):
    """A stand-in repository of two packs (srn_weapon with a copies list), a talk table and the comparison module, whose
    built archives are all hard links to files outside `output/`."""

    @classmethod
    def setUpClass(cls):
        # A tool root of the test's own: the scripts record each repository they run in under `consumers` of the root
        # they use, and the shared one must not collect records of temporary folders.
        holder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(holder.cleanup)
        shared, folder = shared_tools.tools_root()[0], Path(shared_tools.resolve_tool('erf')['path']).parent
        shutil.copytree(folder, Path(holder.name) / folder.relative_to(shared))
        environment = mock.patch.dict(os.environ, {'SRN_TOOLS_ROOT': holder.name})
        environment.start()
        cls.addClassCleanup(environment.stop)
        cls.erf = shared_tools.resolve_tool('erf')['path']

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.repo, self.archive = Path(holder.name) / 'repo', Path(holder.name) / 'archive'
        for name in ('Build-Haks.ps1', 'Build-Tlk.ps1', 'Bootstrap-Tools.ps1', 'SrnHaks.Common.psm1', 'SrnTools.psm1',
                     'shared-tools.lock.json', 'toolchain.lock.json'):
            self.write(f'tools/{name}', (TOOLS / name).read_bytes())
        self.write('srn_weapon/b_held.tga', bytes(64))
        self.write('srn_weapon/a_thing.txt', b'thing')
        self.write('srn_2da/thing.2da', b'2DA V2.0\n\n    Label\n0   x\n')
        self.write('docs/copies.json', json.dumps({'kind': 'srn-hak-copies', 'schemaVersion': 1, 'pack': 'srn_weapon',
                                                   'copies': {'a_copy.tga': 'b_held.tga'}}).encode())
        self.write('srn_tlk/srn.tlk.json', json.dumps({'language': 0, 'entries': [{'id': 0, 'text': 'Zero'}, {'id': 1, 'text': 'One'}]}).encode())
        self.write('hakbuilder.json', json.dumps({
            'TlkPath': './output/srn.tlk', 'TlkSource': './srn_tlk/srn.tlk.json', 'OutputPath': './output/',
            'HakList': [{'Name': 'srn_weapon', 'Path': './srn_weapon/', 'CompileModels': False, 'Copies': './docs/copies.json'},
                        {'Name': 'srn_2da', 'Path': './srn_2da/', 'CompileModels': False}]}).encode())
        self.write(publish.MODULE / 'sw2_enter.nss', b'void main() {}\n')
        self.write(publish.MODULE / 'c.nss', b'void main() {}\n')
        self.built = [Path('output/srn_weapon.hak'), Path('output/srn_2da.hak'), Path('output/srn.tlk'), publish.MODULE_BUILT]
        self.archive.mkdir()
        for path in self.built:
            (self.archive / path.name).write_bytes(OLD)
            (self.repo / path).parent.mkdir(parents=True, exist_ok=True)
            os.link(self.archive / path.name, self.repo / path)

    def write(self, name, data):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def build(self, script='Build-Haks.ps1'):
        return subprocess.run([PS, '-NoProfile', '-File', str(self.repo / 'tools' / script)], cwd=self.repo, capture_output=True, text=True)

    def assert_archive_unchanged(self):
        for path in self.built:
            self.assertEqual((self.archive / path.name).read_bytes(), OLD, path.name)
        self.assertEqual([p.name for p in (self.repo / 'output').rglob('.*')], [])  # no staging left

    def listing(self, path):
        return subprocess.run([self.erf, '-t', '-f', str(self.repo / path)], capture_output=True, text=True, check=True).stdout.split()

    def test_a_rebuild_replaces_the_packs_and_the_talk_table(self):
        done = self.build()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assert_archive_unchanged()
        self.assertEqual((self.repo / 'output/srn.tlk').read_bytes()[:8], b'TLK V3.0')
        # The bytes are those of nwn_erf given the pack's own name and the same folders in the same order.
        copies, direct = self.archive / 'copies', self.archive / 'direct' / 'srn_weapon.hak'
        copies.mkdir()
        direct.parent.mkdir()
        shutil.copyfile(self.repo / 'srn_weapon/b_held.tga', copies / 'a_copy.tga')
        subprocess.run([self.erf, '-f', str(direct), '--no-symlinks', '-c', str(self.repo / 'srn_weapon'), str(copies)], check=True)
        undated = lambda data: data[:32] + data[40:]  # the header's build date
        built = (self.repo / 'output/srn_weapon.hak').read_bytes()
        self.assertEqual(built[:8], b'HAK V1.0')
        self.assertEqual(undated(built), undated(direct.read_bytes()))

    def test_a_failed_build_leaves_the_old_archives(self):
        self.write('srn_weapon/unknown.notatype', b'x')
        self.assertNotEqual(self.build().returncode, 0)
        self.assertTrue(os.path.samefile(self.repo / 'output/srn_weapon.hak', self.archive / 'srn_weapon.hak'))
        self.write('srn_tlk/srn.tlk.json', b'{not json')
        (self.repo / 'output/srn.tlk').unlink()
        os.link(self.archive / 'srn.tlk', self.repo / 'output/srn.tlk')
        self.assertNotEqual(self.build('Build-Tlk.ps1').returncode, 0)
        self.assertTrue(os.path.samefile(self.repo / 'output/srn.tlk', self.archive / 'srn.tlk'))
        self.assert_archive_unchanged()

    def test_a_publication_replaces_its_packs_and_the_comparison_module(self):
        publish.rebuild(self.repo, publish.Tools(self.repo, None))
        self.assert_archive_unchanged()
        self.assertEqual((self.repo / publish.MODULE_BUILT).read_bytes()[:8], b'MOD V1.0')
        self.assertEqual(self.listing(publish.MODULE_BUILT), ['c.nss', 'sw2_enter.nss'])
        self.assertEqual(sorted(self.listing('output/srn_weapon.hak')), ['a_copy.tga', 'a_thing.txt', 'b_held.tga'])

    def test_a_derived_body_pack_is_replaced(self):
        folder = self.repo / 'package'
        folder.mkdir()
        for module in (pack_derived_elf, pack_derived_orc, pack_derived_troll):
            target = folder / module.HAK_PATH.name
            os.link(self.archive / 'srn_2da.hak', target)
            with mock.patch.multiple(module, RESOURCES_DIR=self.repo / 'srn_2da', PACKAGE_DIR=folder, HAK_PATH=target,
                                     validate_resources=lambda path: list(path.iterdir())), mock.patch('builtins.print'):
                module.main()
            self.assertEqual(self.listing(target), ['thing.2da'])
        self.assert_archive_unchanged()


if __name__ == '__main__':
    unittest.main()
