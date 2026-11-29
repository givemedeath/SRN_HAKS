"""A tile open to the sky over its floor is given a ceiling at its walls' top, high enough over any floor walked."""
import unittest

import numpy as np

from tools.tilekit import ceilings, geometry, inventory
from tools.tilekit.test_strip import box, room

PACKS = ('srn_t_tfb01',)  # what this reads: named so the test selector runs it when one changes


def open_room(floor=0.0):
    """The strip tests' room without the lid on its walls: open to the sky, as Modern Interior was drawn."""
    return room(floor=floor).replace('\n'.join(box('lid', -5, 5, -5, 5, 3, 3, ('bitmap black',))) + '\n', '')


class Capping(unittest.TestCase):
    def test_an_open_room_gets_a_ceiling_at_its_walls_top_and_keeps_its_walkmesh(self):
        text = open_room(); self.assertNotEqual(text, room())
        made, high = ceilings.capped(text, 'tst', 'plaster')
        self.assertEqual(high, 3.0)
        _, _, nodes = geometry.parse(made); ceiling = [node for node in nodes if node.name == 'tst_ceil']
        self.assertEqual(len(ceiling), 1); self.assertEqual({round(point[2], 3) for point in ceiling[0].verts}, {3.0})
        self.assertIn('bitmap plaster', ceiling[0].look)
        self.assertEqual(inventory.walk_hash(made), inventory.walk_hash(text))

    def test_a_set_with_taller_walls_takes_its_ceiling_at_its_own_storey(self):  # the caverns' rock walls top at 4 m
        made, high = ceilings.capped(open_room(), 'tst', 'rock', storey=4.0)
        self.assertEqual(high, 4.0)
        _, _, nodes = geometry.parse(made); self.assertEqual({round(point[2], 3) for node in nodes if node.name == 'tst_ceil' for point in node.verts}, {4.0})
        with self.assertRaisesRegex(ValueError, 'troll'):
            ceilings.capped(open_room(), 'tst', 'rock', storey=2.0)

    def test_a_tile_with_no_floor_walked_is_ceiled_only_when_asked(self):  # the caverns' pits showed the sky
        pit = open_room().replace('node aabb', 'node trimesh notwalk', 1) if 'node aabb' in open_room() else None
        self.assertIsNotNone(pit)
        self.assertEqual(ceilings.capped(pit, 'tst', 'rock', storey=4.0), (None, 'no floor walked'))
        made, high = ceilings.capped(pit, 'tst', 'rock', storey=4.0, unwalked=True)
        self.assertEqual(high, 4.0)
        _, _, nodes = geometry.parse(made); self.assertEqual({round(point[2], 3) for node in nodes if node.name == 'tst_ceil' for point in node.verts}, {4.0})

    def test_a_shaped_ceiling_meets_its_neighbours_and_keeps_a_troll_s_headroom(self):  # user: "make sure the roofs look realistic"
        half = geometry.HALF
        for shape, seed in (('rock', 'a'), ('rock', 'b'), ('vault', 'a')):
            verts, uvs, faces = ceilings.shaped(4.0, shape, 1.0, seed)
            edge = {round(z, 4) for x, y, z in verts if abs(abs(x) - half) < 1e-9 or abs(abs(y) - half) < 1e-9}
            along = {(round(x, 3), round(y, 3)): z for x, y, z in verts}
            for t in [step * ceilings.GRID - half for step in range(int(2 * half / ceilings.GRID) + 1)]:  # every edge alike, either way along it
                self.assertAlmostEqual(along[(round(-half, 3), round(t, 3))], along[(round(t, 3), round(half, 3))], 6)
                self.assertAlmostEqual(along[(round(half, 3), round(t, 3))], along[(round(half, 3), round(-t, 3))], 6)
            for a, b, c, *_ in faces:  # facing down
                pa, pb, pc = (np.asarray(verts[k]) for k in (a, b, c)); self.assertLess(np.cross(pb - pa, pc - pa)[2], 0)
        rock = [z for _, _, z in ceilings.shaped(4.0, 'rock', 1.0, 'a')[0]]; self.assertLessEqual(max(rock), 4.0); self.assertLess(min(rock), 3.6)
        self.assertNotEqual(rock, [z for _, _, z in ceilings.shaped(4.0, 'rock', 1.0, 'b')[0]])
        vault = [z for _, _, z in ceilings.shaped(3.5, 'vault', 0.6, 'a')[0]]; self.assertAlmostEqual(max(vault), 4.1); self.assertGreaterEqual(min(vault), 3.5)
        low = [z for _, _, z in ceilings.shaped(4.0, 'rock', 3.0, 'a', lambda x, y: 3.2)[0]]; self.assertGreaterEqual(min(low), 3.2)
        made, high = ceilings.capped(open_room(), 'tst', 'rock', storey=4.0, shape='rock', amount=3.0)
        _, _, nodes = geometry.parse(made); points = [point for node in nodes if node.name == 'tst_ceil' for point in node.verts]
        self.assertGreaterEqual(min(z for _, _, z in points), ceilings.CLEAR - 1e-6)  # the floor is walked at 0 m
        self.assertEqual(inventory.walk_hash(made), inventory.walk_hash(open_room()))
        bright, _ = ceilings.capped(open_room(), 'tst', 'rock', storey=4.0, shape='rock', amount=1.0, shade=1.0)  # the caverns' walls draw at full colour
        _, _, nodes = geometry.parse(bright); self.assertIn('diffuse 1.0 1.0 1.0', [node for node in nodes if node.name == 'tst_ceil'][0].look)

    def test_a_dome_rises_round_from_its_walls_tops_and_hangs_a_skirt(self):  # user: "Caverns should have higher rounded roofs"
        half = geometry.HALF
        walls = [(x, -half + 1.0, 3.8) for x in np.arange(-half, half + 0.01, 0.5)]  # a wall along one side, its top at 3.8 m
        verts, uvs, faces = ceilings.shaped(4.0, 'dome', 1.8, 'a', walls=walls)
        at = {(round(x, 2), round(y, 2)): z for x, y, z in verts[:(int(2 * half / ceilings.GRID) + 1) ** 2]}
        self.assertAlmostEqual(at[(0.0, round(-half + 1.0, 2))], 3.8, 6)  # meets the wall's top
        self.assertGreater(at[(0.0, 0.0)], 5.0); self.assertLessEqual(max(at.values()), 5.8 + 1e-6)  # the crown, away from it
        rising = [at[(0.0, round(-half + 1.0 + step * 0.5, 2))] for step in range(7)]
        self.assertEqual(rising, sorted(rising))  # rounding up from the wall
        self.assertGreater(len(faces), (int(2 * half / ceilings.GRID)) ** 2 * 2)  # the skirt's faces too
        alone = ceilings.shaped(4.0, 'dome', 1.8, 'a')[0]; self.assertAlmostEqual(alone[0][2], 5.8, 6)  # no walls: the crown's height at the edges, as a neighbour open to it has
        made, _ = ceilings.capped(open_room(), 'tst', 'rock', storey=4.0, shape='dome', amount=1.8)
        _, _, nodes = geometry.parse(made); points = [point for node in nodes if node.name == 'tst_ceil' for point in node.verts]
        walked = geometry.walkable(nodes, step=0.5)  # over a floor walked, a troll's headroom; a skirt may hang lower only where no one walks
        over = [z for x, y, z in points if any(abs((i + 0.5) * 0.5 - x) <= 0.5 and abs((j + 0.5) * 0.5 - y) <= 0.5 for i, j in walked)]
        self.assertTrue(over); self.assertGreaterEqual(min(over), ceilings.CLEAR - 1e-6)
        self.assertEqual(inventory.walk_hash(made), inventory.walk_hash(open_room()))

    def test_a_dome_s_skirt_stands_inside_its_cell_and_none_hangs_where_it_cannot(self):  # review: neighbours' skirts flickered in one plane
        half = geometry.HALF; grid = (int(2 * half / ceilings.GRID) + 1) ** 2
        verts, uvs, faces = ceilings.shaped(4.0, 'dome', 1.8, 'a')
        skirt = verts[grid:]
        self.assertTrue(skirt); self.assertLessEqual(max(max(abs(x), abs(y)) for x, y, _ in skirt), half - ceilings.INSET + 1e-9)
        for a, b, c, *_ in faces:
            pa, pb, pc = (np.asarray(verts[k]) for k in (a, b, c)); self.assertGreater(np.linalg.norm(np.cross(pb - pa, pc - pa)), 1e-9)
        flat = ceilings.shaped(4.0, 'dome', 1.8, 'a', lambda x, y: 9.0)  # held at its headroom everywhere: nothing can hang
        self.assertEqual(len(flat[0]), grid)

    def test_a_room_with_its_lid_is_left_alone(self):
        self.assertEqual(ceilings.capped(room(), 'tst', 'plaster'), (None, 'ceiled already'))

    def test_a_floor_walked_a_storey_up_takes_its_ceiling_a_storey_over_it(self):
        made, high = ceilings.capped(open_room(floor=3.0), 'tst', 'plaster')  # its walls stop at the floor: no top clear of it
        self.assertEqual(high, 6.0); self.assertGreaterEqual(high - 3.0, ceilings.CLEAR)

    def test_a_stair_rises_into_a_closed_well_and_every_face_looks_into_the_room(self):
        import numpy as np
        verts, _, faces = ceilings.lid(3.0, ([1.0, -1.0, 3.0, 2.0], 4.6))
        points = np.asarray(verts)
        self.assertEqual(sorted({round(z, 2) for z in points[:, 2]}), [3.0, 4.6])
        middle = np.array([2.0, 0.5, 3.8])  # inside the well, under its lid
        for a, b, c, *_ in faces:
            normal = np.cross(points[b] - points[a], points[c] - points[a]); centre = (points[a] + points[b] + points[c]) / 3
            if abs(normal[2]) > 1e-9:
                self.assertLess(normal[2], 0)  # level faces look down
            else:
                self.assertGreater(np.dot(normal, middle - centre), 0)  # the well's sides look into it
        covered = sum(abs(np.cross(points[b] - points[a], points[c] - points[a])[2]) / 2 for a, b, c, *_ in faces)
        self.assertAlmostEqual(covered, 100.0, places=3)  # the cell is closed overhead: frame and well lid together


if __name__ == '__main__':
    unittest.main()
