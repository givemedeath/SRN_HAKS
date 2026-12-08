"""srx01's ramp tiles, its 1 m height step and the migration of areas saved with the 15 m step (2026-12-07)."""
import json
import unittest
from pathlib import Path

import numpy as np

from tools.tilekit import geometry, heights, joins, ramp_catalog, ramp_check, ramps, walk

REPO = Path(__file__).resolve().parents[2]
PACKS = ('srn_t_srx01', 'srn_t_dgt04', 'srn_t_udp1', 'srn_t_fcx01', 'srn_t_common')  # what this reads: named so the test selector runs it when one changes
SPEC_PATH = REPO / 'docs' / 'tilesets' / 'srx01' / 'ramps.json'
SPEC = json.loads(SPEC_PATH.read_text(encoding='utf-8'))
DONOR = """newmodel flat
setsupermodel flat null
classification TILE
beginmodelgeom flat
node dummy flat
  parent null
endnode
node light flatml1
  parent flat
  position 2.5 2.5 4.0
  orientation 0.0 0.0 0.0 0.0
endnode
node trimesh ground
  parent flat
  position 0.0 0.0 0.0
  orientation 0.0 0.0 0.0 0.0
  bitmap pavement
  verts 4
    -5.0 -5.0 0.0
    5.0 -5.0 0.0
    -5.0 5.0 0.0
    5.0 5.0 0.0
  faces 2
    2 0 3  1  2 0 3  0
    3 0 1  1  3 0 1  0
  tverts 4
    0.0 0.0 0
    1.0 0.0 0
    0.0 1.0 0
    1.0 1.0 0
endnode
node aabb wm
  parent flat
  position 0.0 0.0 0.0
  orientation 0.0 0.0 0.0 0.0
  verts 4
    -5.0 -5.0 0.0
    5.0 -5.0 0.0
    -5.0 5.0 0.0
    5.0 5.0 0.0
  faces 2
    2 0 3  0  0 0 0  4
    3 0 1  0  0 0 0  4
  aabb -5 -5 0 5 5 0 -1
endnode
endmodelgeom flat
donemodel flat
"""


class Bent(unittest.TestCase):
    def test_a_mask_lifts_its_corners_one_step_and_its_edges_straight(self):
        self.assertEqual([ramps.lift(12, x, y) for x, y in ((-5, -5), (5, -5), (-5, 5), (5, 5))], [0, 0, 1, 1])
        self.assertAlmostEqual(ramps.lift(12, 3.0, 0.0), 0.5); self.assertAlmostEqual(ramps.lift(1, -5, 0), 0.5); self.assertAlmostEqual(ramps.lift(1, 0, 0), 0.25)
        self.assertEqual(ramps.corners(6), {'BottomLeft': 0, 'BottomRight': 1, 'TopLeft': 1, 'TopRight': 0})

    def test_a_turn_moves_the_corners_counter_clockwise(self):
        self.assertEqual([ramps.turned(1, turn) for turn in range(4)], [1, 2, 8, 4])  # BL, BR, TR, TL
        self.assertEqual([ramps.turned(12, turn) for turn in range(4)], [12, 5, 3, 10])
        for mask in range(16):  # the blend turns with the tile
            for x, y in ((-5, -2), (1.5, 4), (3, -3)):
                self.assertAlmostEqual(ramps.lift(ramps.turned(mask, 1), -y, x), ramps.lift(mask, x, y))

    def test_a_cut_keeps_the_face_and_crosses_no_grid_line(self):
        triangle = np.array([[-5, -5, 0, 0, 0], [5, -5, 0, 1, 0], [5, 5, 0, 1, 1]], float)
        pieces = ramps.cut(triangle)
        self.assertAlmostEqual(sum(joins.flat_area(piece) for piece in pieces), joins.flat_area(triangle))
        for piece in pieces:
            for axis in (0, 1):
                for line in ramps.GRID:
                    self.assertFalse(piece[:, axis].min() < line - 1e-9 and piece[:, axis].max() > line + 1e-9)
            self.assertTrue(np.allclose(piece[:, 3], (piece[:, 0] + 5) / 10))  # u carried with the corner

    def test_a_ramp_model_follows_the_blend_everywhere_and_lifts_its_lights(self):
        for mask in ramps.ALL:
            with self.subTest(mask=mask):
                text, wok = ramps.ramp_model(DONOR, f'srx01_rtest{mask:x}', mask)
                _, root, nodes = geometry.parse(text); self.assertEqual(root, f'srx01_rtest{mask:x}')
                light = next(node for node in nodes if node.kind == 'light')
                self.assertEqual(light.name, f'srx01_rtest{mask:x}ml1'); self.assertAlmostEqual(light.position[2], 4.0 + ramps.lift(mask, 2.5, 2.5), places=5)
                mesh = next(node for node in nodes if node.kind == 'trimesh')
                for x, y, z in mesh.verts:
                    self.assertAlmostEqual(z, ramps.lift(mask, x, y), places=4)
                if mask not in ramps.PLANAR:  # bent: no face spans a grid cell
                    self.assertEqual(len(mesh.faces), 32)
                corners, faces, placed = walk.load(wok)
                self.assertAlmostEqual(sum(joins.flat_area(placed[list(face[:3])]) for face in faces), 100.0, places=4)
                self.assertTrue(all(joins.flat_area(placed[list(face[:3])]) > 0 for face in faces))
                for x, y, z in placed:  # the walkmesh is where the ground is drawn
                    self.assertAlmostEqual(z, ramps.lift(mask, x, y), places=4)

    def test_a_ramp_s_edges_meet_its_neighbours(self):
        """Along a shared edge the lift is the same from both tiles, whatever their masks, where the corner heights agree."""
        for mask in ramps.ALL:
            for other in ramps.ALL:
                if ramps.corners(mask)['BottomRight'] == ramps.corners(other)['BottomLeft'] and ramps.corners(mask)['TopRight'] == ramps.corners(other)['TopLeft']:
                    for y in np.linspace(-5, 5, 11):
                        self.assertAlmostEqual(ramps.lift(mask, 5, y), ramps.lift(other, -5, y))


class Built(unittest.TestCase):
    def test_the_ramps_are_what_a_build_of_today_writes(self):
        self.assertEqual(ramps.stale(REPO, SPEC_PATH, SPEC_PATH.with_name('ramps-built.json')), [])  # a donor or the spec changed: build, compile and merge again

    def test_the_catalog_is_up_to_date_and_says_every_ramp(self):
        self.assertEqual(ramp_catalog.stale(REPO, SPEC_PATH, SPEC_PATH.with_name('ramp-catalog.json')), [])
        made = json.loads(SPEC_PATH.with_name('ramp-catalog.json').read_text(encoding='utf-8'))
        self.assertEqual(sum(len(one['masks']) for one in made['ramps'].values()), len(ramps.tiles(SPEC)))
        self.assertEqual((made['transition'], made['step'], made['grade']), (1.0, 1.0, 0.1))
        tiles = [entry['tile'] for one in made['ramps'].values() for entry in one['masks'].values()]
        self.assertEqual(sorted(tiles), list(range(min(tiles), min(tiles) + len(tiles))))  # after every older tile, numbered in a run
        for donor in SPEC['donors']:
            for key, entry in made['ramps'][str(donor['tile'])]['masks'].items():
                self.assertEqual(key, ramp_catalog.key(entry['mask']))
                self.assertEqual([corner['height'] for corner in entry['corners'].values()], [int(digit) for digit in key])
        arterial = [group for group in made['groups'] if group['name'].startswith('Street_Ramp2')]
        self.assertEqual(len(arterial), 4); self.assertTrue(all(group['rows'] == 1 and group['columns'] == 2 for group in arterial))  # both lanes, one row

    def test_every_ramp_walkmesh_covers_its_tile_and_follows_the_lift(self):
        donors = {}
        for donor in SPEC['donors']:  # what the donor's walkmesh stands at round its rim (a suburb lawn 10 cm up, the arterial's kerbs 20 cm)
            _, _, placed = walk.load(sorted(REPO.glob(f'srn_t_*/{donor["model"]}.wok'))[0].read_text(encoding='ascii'))
            rim = placed[np.abs(placed[:, :2]).max(axis=1) > 5 - 1e-6][:, 2]; donors[donor['tile']] = (rim.min(), rim.max())
        for one in ramps.tiles(SPEC):
            with self.subTest(model=one['model']):
                corners, faces, placed = walk.load((REPO / SPEC['pack'] / f'{one["model"]}.wok').read_text(encoding='ascii'))
                areas = [joins.flat_area(placed[list(face[:3])]) for face in faces]
                self.assertAlmostEqual(sum(areas), 100.0, places=3)
                self.assertTrue(all(area > -1e-9 for area in areas))  # up, or a donor's upright kerb face
                self.assertLessEqual(np.abs(placed[:, :2]).max(), 5 + 1e-6)
                rim = [(x, y, z) for x, y, z in placed if max(abs(x), abs(y)) > 5 - 1e-6]
                low, high = donors[one['donor']]
                self.assertTrue(all(low - 1e-4 <= z - ramps.lift(one['mask'], x, y) <= high + 1e-4 for x, y, z in rim))


class Migrated(unittest.TestCase):
    RAISED = {2: (0, 3, 0, 3), 430: (0, 15, 0, 15)}

    def area(self, ids, levels, tileset='srx01'):
        return {'Tileset': {'value': tileset}, 'Width': {'value': len(ids)}, 'Height': {'value': 1},
                'Tile_List': {'value': [{'Tile_ID': {'value': tile}, 'Tile_Height': {'value': level}} for tile, level in zip(ids, levels)]}}

    def test_a_legacy_area_s_heights_are_fifteen_times_and_its_flagged_tiles_named(self):
        made, entry = heights.migrate_area(self.area([0, 2, 0, 430], [0, 0, 1, 2]), raised=self.RAISED)
        self.assertEqual([one['Tile_Height']['value'] for one in made['Tile_List']['value']], [0, 0, 3, 6])
        self.assertEqual(entry['state'], 'migrated'); self.assertEqual(entry['legacyRaisedTiles'], {'2': 1, '430': 1}); self.assertEqual(len(entry['review']), 1)
        self.assertEqual(entry['manual'], heights.MOVE)  # its objects on raised ground stand 12 m too high
        self.assertNotIn('manual', heights.migrate_area(self.area([0, 0], [0, 0]), raised=self.RAISED)[1])

    def test_a_current_area_or_another_tileset_s_is_left_alone(self):
        self.assertEqual(heights.migrate_area(self.area([0, 1700], [0, 1]))[1]['state'], 'current')  # it lays a ramp
        self.assertEqual(heights.migrate_area(self.area([0, 0], [0, 3]))[1]['state'], 'current')
        self.assertEqual(heights.migrate_area(self.area([0], [1], 'dgt04'))[1]['state'], 'other tileset')
        entry = heights.migrate_area(self.area([0, 430], [0, 3]), raised=self.RAISED)[1]  # a tool laid a retired tile in a current area
        self.assertEqual((entry['state'], len(entry['review'])), ('current', 1))

    def test_the_legacy_raised_tiles_are_read_from_the_set(self):
        found = heights.raised_tiles((REPO / 'srn_t_srx01' / 'srx01.set').read_bytes().decode('cp1252'))
        self.assertEqual(len(found), 27); self.assertEqual(found[2], (0, 3, 0, 3)); self.assertEqual(found[430], (0, 15, 0, 15))  # rebuilt 3 m high; retired at 15
        self.assertTrue(set(heights.RETIRED) <= set(found))


class Migrating(unittest.TestCase):
    def test_two_areas_of_one_name_are_refused_and_earlier_copies_skipped(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); out = root / 'migrated'
            for one in (root / 'a' / 'town.are', root / 'b' / 'other.are', out / 'town.are'):
                one.parent.mkdir(parents=True, exist_ok=True); one.write_bytes(b'')
            self.assertEqual(sorted(one.name for one in heights._area_files([root], out)), ['other.are', 'town.are'])  # not the copy in out
            (root / 'b' / 'town.are').write_bytes(b'')
            with self.assertRaisesRegex(ValueError, 'Two areas are named town.are'):
                list(heights._area_files([root], out))
            (root / 'b' / 'town.are').unlink()
            self.assertEqual(len(list(heights._area_files([root / 'a', root / 'a' / 'town.are'], out))), 1)  # one area named twice is one
            with self.assertRaisesRegex(ValueError, 'would overwrite the originals'):  # out is an input's own folder
                heights.migrate_paths([root / 'a' / 'town.are'], root / 'a', repo=REPO, dry=True)
            self.assertFalse((root / 'a' / 'migration-report.json').exists())
            with self.assertRaisesRegex(ValueError, 'no .are, .mod or folder'):  # a misspelled path stops the run before anything is written
                list(heights._area_files([root / 'a' / 'town.are', root / 'nope.are'], out))

    def test_a_build_forgets_a_tile_with_its_compiled_copy_and_manifest_row(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for one in ('sources/srn_t_x/a.mdl', 'srn_t_x/a.mdl', 'srn_t_x/a.wok', 'sources/srn_t_x/b.mdl'):
                (root / one).parent.mkdir(parents=True, exist_ok=True); (root / one).write_bytes(b'x')
            (root / 'sources' / 'compiled.json').write_text(json.dumps({'kind': 'tilekit-compiled-models', 'models': {'srn_t_x/a.mdl': {}, 'srn_t_x/b.mdl': {}}}), encoding='utf-8')
            ramps.forget(root, {'sources/srn_t_x/a.mdl', 'srn_t_x/a.wok'})
            self.assertEqual(sorted(one.relative_to(root).as_posix() for one in root.rglob('*.*')), ['sources/compiled.json', 'sources/srn_t_x/b.mdl'])
            self.assertEqual(list(json.loads((root / 'sources' / 'compiled.json').read_text(encoding='utf-8'))['models']), ['srn_t_x/b.mdl'])


class ClientCheck(unittest.TestCase):
    def test_the_check_area_lays_the_live_set_s_tiles(self):
        laid, doors, _ = ramp_check.layout((REPO / 'srn_t_srx01' / 'srx01.set').read_bytes().decode('cp1252'))
        self.assertEqual(len(laid), ramp_check.WIDTH * ramp_check.HEIGHT); self.assertTrue(doors)
        self.assertEqual({height for _, _, height in laid.values()}, {0, 1, ramp_check.RAISE})

    def test_the_stair_troll_waits_and_each_walker_is_judged_by_its_own_ground(self):
        made = {one['tag']: one for one in ramp_check.walkers()}
        self.assertEqual(made['stair.troll'].get('wait'), ramp_check.WAIT['stair.troll']); self.assertNotIn('wait', made['stair.human'])
        lines = [f'{walk.PREFIX} walk=plateau.human trace=  45.00, 125.00,  3.00', f'{walk.PREFIX} walk=plateau.human leg=0 at=  45.00, 125.00,  3.00',
                 f'{walk.PREFIX} walk=concrete.human trace=  25.00, 50.00,  1.00', f'{walk.PREFIX} walk=concrete.human leg=0 at=  25.00, 12.00,  0.00']
        told = ramp_check.verdict(lines, [made['plateau.human'], made['concrete.human']])
        self.assertEqual((told['plateau.human']['worst'], told['concrete.human']['worst']), (0.0, 0.0))


if __name__ == '__main__':
    unittest.main()
