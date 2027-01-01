"""The additions catalog keeps one entry per row and per group, and a blueprint and its palette entry are what the
Toolset reads."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from . import blueprints, catalog

PLACED = {'row': 22740, 'model': 'ek_a', 'label': '[envkit]Shop, Bin', 'pack': 'props', 'madeBy': 'envkit', 'source': 'tools/envkit/sets/shop.json',
          'provenance': 'Shop props', 'added': '2026-11-11'}
GROUP = {'tileset': 'dgt04', 'group': 57, 'name': 'Shop', 'rows': 1, 'columns': 2, 'tiles': [434, 435], 'models': ['ek_shop_t00', 'ek_shop_t01'], 'pack': 'tiles',
         'madeBy': 'envkit', 'source': 'tools/envkit/sets/shop.json', 'provenance': 'Shop tile group', 'added': '2026-11-11'}


def empty():
    return {'schemaVersion': 1, 'kind': catalog.KIND, 'placeables': [], 'tileGroups': [],
            'baseline': {'placeables': {'table': 'tables/placeables.2da', 'lastImportedRow': 22739},
                         'tilesets': {'dgt04': {'set': 'sets/dgt04.set', 'importedTiles': 429, 'importedGroups': 52}}}}


class CatalogTests(unittest.TestCase):
    def test_an_entry_is_added_once_and_a_row_or_group_keeps_what_it_was_given(self):
        data = empty(); catalog.put_placeable(data, PLACED); catalog.put_group(data, GROUP)
        catalog.put_placeable(data, {'row': 22740, 'model': 'ek_a', 'label': '[envkit]Shop, Bin', 'pack': 'props', 'blueprint': 'ek_a', 'category': 158})  # converted again
        self.assertEqual(len(data['placeables']), 1)
        self.assertEqual((data['placeables'][0]['blueprint'], data['placeables'][0]['provenance']), ('ek_a', 'Shop props'))  # what it said of its origin stands
        with self.assertRaisesRegex(ValueError, 'Row 22740 belongs to ek_a'):
            catalog.put_placeable(data, {**PLACED, 'model': 'ek_b'})
        catalog.put_group(data, {**GROUP, 'label': 'Shop 1x2'}); self.assertEqual(len(data['tileGroups']), 1)
        with self.assertRaisesRegex(ValueError, 'Group 57 of dgt04 is Shop'):
            catalog.put_group(data, {**GROUP, 'tiles': [436, 437]})
        catalog.put_group(data, {**GROUP, 'tileset': 'udp1', 'group': 106, 'tiles': [676, 677]})  # the same group in another tileset is its own entry
        self.assertEqual(len(data['tileGroups']), 2)

    def test_the_file_is_written_in_a_fixed_order_and_read_back_whole(self):
        data = empty(); catalog.put_group(data, {**GROUP, 'tileset': 'udp1', 'group': 106}); catalog.put_group(data, GROUP)
        catalog.put_placeable(data, {**PLACED, 'row': 22741, 'model': 'ek_b'}); catalog.put_placeable(data, PLACED)
        data['baseline']['tilesets']['udp1'] = {'set': 'sets/udp1.set', 'importedTiles': 676, 'importedGroups': 106}
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / 'catalog.json'; catalog.save(path, data); again = catalog.load(path)
            self.assertEqual([entry['row'] for entry in again['placeables']], [22740, 22741])
            self.assertEqual([(entry['tileset'], entry['group']) for entry in again['tileGroups']], [('dgt04', 57), ('udp1', 106)])
            self.assertTrue(path.read_bytes().endswith(b'}\n')); self.assertNotIn(b'\r', path.read_bytes())
            path.write_text(json.dumps({**again, 'placeables': [{'row': 22740}]}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'placeable entry is incomplete'):
                catalog.load(path)
            path.write_text(json.dumps({**again, 'tileGroups': [{**GROUP, 'models': ['ek_shop_t00']}]}), encoding='utf-8')  # two tiles, one model
            with self.assertRaisesRegex(ValueError, 'tile group entry is incomplete'):
                catalog.load(path)
            path.write_text(json.dumps({**again, 'placeables': again['placeables'] + [{**PLACED, 'model': 'ek_c'}]}), encoding='utf-8')  # as a merge can leave it
            with self.assertRaisesRegex(ValueError, 'more than one entry for: 22740'):
                catalog.load(path)
            lights = {'lit': 'ek_a', 'out': 'ek_a_o', 'glow': 'ek_a_i'}
            for given in (lights, {**lights, 'halo': 'ek_a_h', 'dark': 'ek_off'}):  # without a halo, and with one
                path.write_text(json.dumps({**again, 'placeables': [{**PLACED, 'lights': given}]}), encoding='utf-8')
                self.assertEqual(catalog.load(path)['placeables'][0]['lights'], given)
            path.write_text(json.dumps({**again, 'placeables': [{**PLACED, 'lights': {**lights, 'halo': 'ek_a_h'}}]}), encoding='utf-8')  # a halo with nothing to darken it
            with self.assertRaisesRegex(ValueError, 'lights name its material'):
                catalog.load(path)
            # A group whose tiles show several lit materials, its own and its parts' (2026-11-12), lists each; so does a placeable whose picture is cut into several files (2027-01-01).
            several = [{'lit': 'ek_shop', 'out': 'ek_shop_o', 'glow': 'ek_shop_i'}, {'lit': 'ek_shopp1', 'out': 'ek_shopp1_o', 'glow': 'ek_shopp1_i'}]
            path.write_text(json.dumps({**again, 'tileGroups': [{**GROUP, 'lights': several}]}), encoding='utf-8')
            self.assertEqual(catalog.load(path)['tileGroups'][0]['lights'], several)
            path.write_text(json.dumps({**again, 'placeables': [{**PLACED, 'lights': several}]}), encoding='utf-8'); self.assertEqual(catalog.load(path)['placeables'][0]['lights'], several)
            for entries in ({**again, 'tileGroups': [{**GROUP, 'lights': [several[0], several[0]]}]}, {**again, 'placeables': [{**PLACED, 'lights': several[:1]}]}):
                path.write_text(json.dumps(entries), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'lights name its material'):
                    catalog.load(path)
            # Tiles of no group, a copied terrain's (2026-11-19), are listed by their terrain; a tile is listed once.
            terrain = {'tileset': 'dgt04', 'terrain': 'Tower_2', 'tiles': [440, 441], 'models': ['n_t01', 'n_t02'], 'pack': 'tiles', 'madeBy': 'tilekit',
                       'source': 'specs/towers.json', 'provenance': 'Towers', 'added': '2026-11-19'}
            catalog.save(path, {**again, 'terrainTiles': [{**terrain, 'terrain': 'Tower_3', 'tiles': [442], 'models': ['n_t03']}, terrain]})
            self.assertEqual([entry['tiles'][0] for entry in catalog.load(path)['terrainTiles']], [440, 442])
            for broken, message in (({**terrain, 'models': ['n_t01']}, 'terrain tiles entry is incomplete'), ({**terrain, 'terrain': 'Tower_3'}, 'more than one entry for'),
                                    ({**terrain, 'tiles': [443], 'models': ['n_t04']}, 'more than one entry for')):  # a tile, or a terrain, listed twice
                path.write_text(json.dumps({**again, 'terrainTiles': [terrain, broken]}), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, message):
                    catalog.load(path)
            path.write_text(json.dumps({**again, 'baseline': {'placeables': again['baseline']['placeables']}}), encoding='utf-8')  # the tilesets left out
            with self.assertRaisesRegex(ValueError, 'baseline has placeables and tilesets'):
                catalog.load(path)
            path.write_text('{"kind": "something else"}', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Additions catalog required'):
                catalog.load(path)


BUILT_SETS = ('tools/envkit/sets/ares-depot-game.json', 'tools/envkit/sets/company-sites-game.json', 'tools/envkit/sets/denver-nexus-game.json', 'tools/envkit/sets/free-zone-game.json', 'tools/envkit/sets/free-zone-2-game.json', 'tools/envkit/sets/free-zone-3-game.json', 'tools/envkit/sets/lakeside-game.json', 'tools/envkit/sets/mitsuhama-lab-buildings-game.json', 'tools/envkit/sets/street-fronts-2-game.json', 'tools/envkit/sets/street-fronts-game.json', 'tools/envkit/sets/union-station-game.json')  # the game sets with a tile group that says what built it


class StaleTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('git'), 'the history half is told by git')
    def test_a_group_built_before_its_branch_last_changed_the_converter_is_found(self):
        """The Ares Depot's reskins (2026-12-12): merged as built before the last fix to their decals, and nothing said so."""
        import argparse
        import contextlib
        import io
        import os
        import subprocess
        from unittest import mock
        from . import additions, convert
        with tempfile.TemporaryDirectory() as scratch:
            repo = Path(scratch); listed = repo / catalog.PATH; listed.parent.mkdir(parents=True); (repo / 'tools' / 'envkit' / 'sets').mkdir(parents=True)
            who = {**os.environ, 'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@example.invalid', 'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@example.invalid'}

            def git(*words):
                done = subprocess.run(['git', '-C', str(repo), '-c', 'core.autocrlf=false', '-c', 'commit.gpgsign=false', *words], capture_output=True, text=True, env=who)
                self.assertEqual(done.returncode, 0, done.stderr); return done.stdout.strip()
            now = lambda: additions.converter(lambda name: (repo / name).read_bytes())
            stale = lambda: additions.stale(repo, 'main', catalog.PATH)

            def write(name, text, say):
                (repo / name).write_text(text, encoding='utf-8'); git('add', '-A'); git('commit', '-q', '-m', say)

            def install(by, say=None, entry='tiles'):
                (repo / GROUP['source']).write_text(json.dumps({'models': {'ek_shop': {'source': 'models/a', 'height': 4.0, 'tiles': {
                    'ground': 'pavement', 'group': 'Shop', 'label': entry, 'sets': {'dgt04': 'Concrete'}}}}}), encoding='utf-8')
                made = additions.built_from(convert.load_models(repo / GROUP['source']), 'ek_shop')
                catalog.save(listed, {**empty(), 'tileGroups': [{**GROUP, 'built': {'set': made, 'converter': by}}]})
                if say:
                    git('add', '-A'); git('commit', '-q', '-m', say)
            git('init', '-q', '-b', 'main')
            for name in additions.CONVERTER:
                (repo / name).write_text('one\n', encoding='utf-8')
            catalog.save(listed, empty()); git('add', '-A'); git('commit', '-q', '-m', 'base')
            self.assertEqual(additions.stale(repo, 'no-such-branch', catalog.PATH), [])  # no base to tell the branch by: nothing is checked
            git('checkout', '-q', '-b', 'work'); first = now(); install(first, 'a group'); self.assertEqual(stale(), [])
            # The base changes the converter and is merged in: that asks no rebuild of this branch's groups.
            git('checkout', '-q', 'main'); write(additions.CONVERTER[1], 'two\n', 'another branch, merged'); git('checkout', '-q', 'work'); git('merge', '-q', '--no-edit', 'main')
            self.assertNotEqual(now(), first); self.assertEqual(stale(), [])
            # The branch changes it itself, after the group was built: the group is found, and by name.
            (repo / additions.CONVERTER[0]).write_text('three\n', encoding='utf-8'); found, = stale(); self.assertIn('uncommitted', found)  # before it is committed, too
            write(additions.CONVERTER[0], 'three\n', 'a fix to the converter')
            found, = stale(); self.assertIn(GROUP['name'] + ' in dgt04', found); self.assertIn('build it again', found)
            with mock.patch('shutil.which', return_value=None):  # without git the converter half is left out, and nothing fails
                self.assertEqual(stale(), [])
            (repo / additions.CONVERTER[0]).write_bytes(b'three\r\n'); self.assertEqual(len(stale()), 1)  # line endings are no change, and no rebuild
            git('checkout', '-q', '--', additions.CONVERTER[0])
            install(now()); self.assertEqual(stale(), [])  # built again and installed, committed or not
            install(now(), 'the group built again'); fixed = now()
            # Changed again in the working tree: the build by the last commit's converter is no longer the branch's last.
            (repo / additions.CONVERTER[0]).write_text('three and a half\n', encoding='utf-8'); self.assertEqual(len(stale()), 1); git('checkout', '-q', '--', additions.CONVERTER[0])
            # Built since the branch's last change, then the base moves the converter again: still good.
            git('checkout', '-q', 'main'); write(additions.CONVERTER[2], 'four\n', 'yet another branch'); git('checkout', '-q', 'work'); git('merge', '-q', '--no-edit', 'main')
            self.assertNotEqual(now(), fixed); self.assertEqual(stale(), [])
            # A pull request is checked at its merge commit, whose first parent is the base: the branch is its second.
            install(first, 'the old build put back'); git('checkout', '-q', 'main'); git('merge', '-q', '--no-ff', '--no-edit', 'work'); git('branch', '-f', 'base', 'HEAD~1')
            self.assertEqual(len(additions.stale(repo, 'base', catalog.PATH)), 1)
            # A group the base gained after another branch left it is the base's, not that branch's: a branch that
            # changes the converter and installs nothing has nothing to build again, at its merge commit either.
            git('checkout', '-q', '-b', 'other', 'base~1'); write(additions.CONVERTER[0], 'five\n', 'another fix, no group installed')
            git('checkout', '-q', '-b', 'trial', 'main'); git('merge', '-q', '--no-ff', '--no-edit', '-X', 'theirs', 'other')
            self.assertEqual(additions.stale(repo, 'main', catalog.PATH), [])
            # The catalog named by its whole path is the same file at each commit: a branch that changes the converter
            # after the group reached the base has nothing of its own to build again, however the catalog is named.
            git('checkout', '-q', '-b', 'late', 'main'); write(additions.CONVERTER[0], 'six\n', 'a later fix, no group installed')
            self.assertEqual(additions.stale(repo, 'main', catalog.PATH), []); self.assertEqual(additions.stale(repo, 'main', str(listed)), [])
            # What the set makes the group from is held to its build with no history at all: its entry changed and not built again.
            git('checkout', '-q', 'work'); install(now()); self.assertEqual(stale(), [])

            def command():  # `envkit stale` itself: what it prints, and it fails if anything is found
                with contextlib.redirect_stdout(io.StringIO()) as said:
                    try:
                        additions.command_stale(argparse.Namespace(repo=str(repo), base='main', catalog=catalog.PATH)); failed = None
                    except ValueError as refused:
                        failed = str(refused)
                return json.loads(said.getvalue()), failed
            self.assertEqual(command(), ({'base': 'main', 'converter': now(), 'stale': []}, None))
            entry = json.loads((repo / GROUP['source']).read_text(encoding='utf-8')); entry['models']['ek_shop']['height'] = 5.0
            (repo / GROUP['source']).write_text(json.dumps(entry), encoding='utf-8')
            found, = stale(); self.assertIn('has changed since it was built', found); self.assertEqual(additions.stale(repo, 'no-such-branch', catalog.PATH), [found])
            self.assertEqual(command(), ({'base': 'main', 'converter': now(), 'stale': [found]}, found))
            (repo / GROUP['source']).unlink(); found, = stale(); self.assertIn('no longer there', found)

    def test_what_a_group_is_built_from_is_its_entry_the_models_placed_in_it_and_its_livery_pictures(self):
        from unittest import mock
        from . import additions, convert
        with tempfile.TemporaryDirectory() as scratch:
            liveries = Path(scratch); (liveries / 'mark.png').write_bytes(b'one')
            tiles = {'ground': 'pavement', 'group': 'Shop', 'label': 'Shop', 'sets': {'dgt04': 'Concrete'}, 'parts': [{'model': 'ek_bin', 'at': [0, 0, 0]}]}
            models = {'ek_shop': {'source': 'a', 'height': 4.0, 'tiles': tiles, 'decal': [{'box': [[0, 0, 0], [1, 1, 1]], 'facing': [0, 1, 0], 'image': 'mark.png'}]},
                      'ek_bin': {'source': 'b', 'height': 1.0}, 'ek_far': {'source': 'c', 'height': 1.0}}
            with mock.patch.object(convert, 'LIVERIES', liveries):
                first = additions.built_from(models, 'ek_shop')
                self.assertEqual(additions.built_from({**models, 'ek_far': {'source': 'c', 'height': 2.0}}, 'ek_shop'), first)  # a model it does not place
                self.assertNotEqual(additions.built_from({**models, 'ek_bin': {'source': 'b', 'height': 2.0}}, 'ek_shop'), first)
                self.assertNotEqual(additions.built_from({**models, 'ek_shop': {**models['ek_shop'], 'height': 5.0}}, 'ek_shop'), first)
                (liveries / 'mark.png').write_bytes(b'two'); self.assertNotEqual(additions.built_from(models, 'ek_shop'), first)

    def test_a_repository_is_held_to_its_own_livery_pictures(self):
        """Another checkout than the one this runs from: its set is read against its pictures (review, 2026-12-15)."""
        from unittest import mock
        from . import additions, convert
        with tempfile.TemporaryDirectory() as scratch:
            repo = Path(scratch); liveries = repo / 'tools' / 'envkit' / 'sets' / 'liveries'; liveries.mkdir(parents=True); (repo / catalog.PATH).parent.mkdir(parents=True)
            from PIL import Image
            Image.new('RGB', (8, 4)).save(liveries / 'only-there.png'); self.assertFalse((convert.LIVERIES / 'only-there.png').exists())
            box = [[0, 0, 0], [1, 1, 1]]
            models = {'ek_shop': {'source': 'models/a', 'height': 4.0, 'measuredAt': 4.0, 'decal': [{'box': box, 'facing': [0, 1, 0], 'image': 'only-there.png'}],
                                  'tiles': {'ground': 'pavement', 'group': 'Shop', 'label': 'Shop', 'sets': {'dgt04': 'Concrete'}}}}
            (repo / GROUP['source']).write_text(json.dumps({'models': models}), encoding='utf-8'); kept = convert.LIVERIES
            with mock.patch.object(convert, 'LIVERIES', liveries):
                made = additions.built_from(convert.load_models(repo / GROUP['source']), 'ek_shop')
            catalog.save(repo / catalog.PATH, {**empty(), 'tileGroups': [{**GROUP, 'built': {'set': made, 'converter': 'x'}}]})
            self.assertEqual(additions.stale(repo, 'no-such-branch', catalog.PATH), []); self.assertEqual(convert.LIVERIES, kept)
            Image.new('RGB', (8, 4), (9, 9, 9)).save(liveries / 'only-there.png'); self.assertEqual(len(additions.stale(repo, 'no-such-branch', catalog.PATH)), 1)
            (liveries / 'only-there.png').unlink(); found, = additions.stale(repo, 'no-such-branch', catalog.PATH)  # a set that cannot be read is told, not raised
            self.assertIn('cannot be read', found); self.assertIn('only-there.png', found)
            liveries.rmdir(); found, = additions.stale(repo, 'no-such-branch', catalog.PATH); self.assertIn('cannot be read', found)  # nor are this checkout's pictures read in their place

    def test_every_group_that_says_what_built_it_is_what_the_repository_now_makes(self):
        """The repository itself: each such group against its game set, and this branch's own against the converter
        where the checkout has origin/main (the continuous integration's sparse checkouts have not)."""
        from . import additions
        repo = Path(__file__).resolve().parents[2]
        self.assertEqual(additions.stale(repo), [])
        # Each set such a group is built from is named here, which is what has a change to the set alone select this
        # test (`tools/test_impact.py` reads the path): one the catalog has and this does not is a set no check holds.
        self.assertEqual(sorted({entry['source'] for entry in catalog.load(repo / catalog.PATH)['tileGroups'] if 'built' in entry}), sorted(BUILT_SETS))


class BlueprintTests(unittest.TestCase):
    def test_a_blueprint_is_scenery_of_its_row_that_a_script_can_reach_only_if_asked(self):
        made = blueprints.blueprint('ek_a', 22740, 'Shop, Bin', 158, comment='envkit: sets/shop.json')
        value = lambda key: made[key]['value']
        self.assertEqual((made['__data_type'], value('Appearance'), value('TemplateResRef'), value('Tag'), value('PaletteID')), ('UTP ', 22740, 'ek_a', 'ek_a', 158))
        self.assertEqual((value('LocName'), value('Static'), value('Plot'), value('Useable')), ({'0': 'Shop, Bin'}, 1, 1, 0))
        self.assertEqual(blueprints.blueprint('ek_a', 22740, 'Shop, Bin', 158, static=False)['Static']['value'], 0)  # its lights can be put out by script
        self.assertTrue(all(made[event] == {'type': 'resref', 'value': ''} for event in blueprints.EVENTS))
        for resref, category in (('EK_A', 158), ('ek_a_name_much_too_long', 158), ('ek_caf\u00e9', 158), ('ek_a', 300)):
            with self.assertRaisesRegex(ValueError, 'blueprint'):
                blueprints.blueprint(resref, 22740, 'Shop, Bin', category)

    def test_the_palette_is_the_games_own_with_ours_added_on_the_packs_tree(self):
        node = lambda **fields: {'__struct_id': 0, **{key: blueprints.field('list' if key == 'LIST' else 'dword' if key == 'STRREF' else 'byte', value) for key, value in fields.items()}}
        listed = lambda resref: {'__struct_id': 0, 'RESREF': blueprints.field('resref', resref), 'STRREF': blueprints.field('dword', 1)}
        skeleton = {'MAIN': blueprints.field('list', [node(ID=9, STRREF=1592), node(STRREF=7000, LIST=[node(ID=158, STRREF=7001), node(ID=156, STRREF=7002)]),
                                                      node(ID=16, STRREF=6000, LIST=[node(ID=17, STRREF=6001)]), node(STRREF=8000, LIST=[node(ID=200, STRREF=8001)])])}
        stock = {'MAIN': blueprints.field('list', [node(ID=9, STRREF=1592, LIST=[listed('plc_barrel')]), node(ID=16, STRREF=6000, LIST=[node(ID=17, STRREF=6001, LIST=[listed('plc_chest')])])])}
        ours = [{'resref': 'ek_trash', 'name': 'Shop, Trash Can', 'category': 158}, {'resref': 'ek_bin', 'name': 'Shop, Bin', 'category': 158}]
        made = blueprints.palette(skeleton, stock, ours)
        self.assertEqual(blueprints.listing(made), {'plc_barrel': 9, 'plc_chest': 17, 'ek_bin': 158, 'ek_trash': 158})
        top = made['MAIN']['value']; self.assertEqual(len(top), 3)  # the branch with nothing under it is left out
        streets = top[1]['LIST']['value']; self.assertEqual(len(streets), 1)  # and so is the empty category beside ours
        self.assertEqual([one['NAME']['value'] for one in streets[0]['LIST']['value']], ['Shop, Bin', 'Shop, Trash Can'])
        self.assertEqual(top[1]['STRREF']['value'], 7000); self.assertNotIn('ID', top[1])
        self.assertEqual(blueprints.listing(blueprints.palette(skeleton, stock, [])), {'plc_barrel': 9, 'plc_chest': 17})
        with self.assertRaisesRegex(ValueError, 'category 77'):
            blueprints.palette(skeleton, stock, [{'resref': 'ek_x', 'name': 'X', 'category': 77}])
        with self.assertRaisesRegex(ValueError, 'already lists plc_barrel'):
            blueprints.palette(skeleton, stock, [{'resref': 'plc_barrel', 'name': 'Again', 'category': 9}])
        loose = {'MAIN': blueprints.field('list', stock['MAIN']['value'] + [node(STRREF=9000, LIST=[listed('plc_stray')])])}  # a blueprint under no category
        with self.assertRaisesRegex(ValueError, 'outside any category'):
            blueprints.palette(skeleton, loose, [])
        with self.assertRaisesRegex(ValueError, 'the pack\'s tree lacks: 9'):
            blueprints.palette({'MAIN': blueprints.field('list', [node(ID=158, STRREF=7001)])}, stock, [])


if __name__ == '__main__':
    unittest.main()
