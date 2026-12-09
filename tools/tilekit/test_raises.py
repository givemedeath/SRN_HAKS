"""srx01's legacy raised tiles rebuilt 3 m high, the most the Toolset's raise tool lifts at a 1 m step (2026-12-07)."""
import json
import unittest
from pathlib import Path

import numpy as np

from tools.tilekit import geometry, raises, walk

REPO = Path(__file__).resolve().parents[2]
PACKS = ('srn_t_srx01', 'srn_t_dgt04', 'srn_t_common')  # what this reads: named so the test selector runs it when one changes
SPEC_PATH = REPO / 'docs' / 'tilesets' / 'srx01' / 'raises.json'
SPEC = json.loads(SPEC_PATH.read_text(encoding='utf-8'))
LOW = 0.2  # the source tiles' low ground


def _heights(text):
    _, _, nodes = geometry.parse(text); moves = geometry.placed(nodes)
    return [moves[id(node)](vertex)[2] for node in nodes if node.kind.lower() != 'aabb' for vertex in node.verts]


class Squeezed(unittest.TestCase):
    def test_the_band_is_squeezed_and_the_top_comes_down_by_the_difference(self):
        high = {'from': 15.0, 'to': 3.0}
        for z, want in ((0.0, 0.0), (0.2, 0.2), (15.2, 3.2), (16.2, 4.2)):
            self.assertAlmostEqual(raises.squeeze(z, high), want)
        self.assertAlmostEqual(raises.squeeze(7.7, high), 1.7)


class Built(unittest.TestCase):
    def test_the_raises_are_what_a_build_of_today_writes(self):
        self.assertEqual(raises.stale(REPO, SPEC_PATH, SPEC_PATH.with_name('raises-built.json')), [])  # a source or the spec changed: build, compile and merge again

    def test_each_rebuilt_tile_stands_3_m_up_and_walks_there(self):
        drop = SPEC['from'] - SPEC['to']
        for one in raises.tiles(SPEC):
            with self.subTest(model=one['name']):
                source = max(_heights(raises._find(REPO, one['model'], '.mdl').read_bytes().decode('cp1252')))
                rebuilt = _heights((REPO / 'sources' / SPEC['pack'] / f'{one["name"]}.mdl').read_text(encoding='ascii'))
                self.assertAlmostEqual(max(rebuilt), max(source - drop, max(z for z in rebuilt if z <= SPEC['keep'])), places=3)  # what stands on top keeps its size, and a low fence or wall its height
                self.assertGreaterEqual(min(rebuilt), -0.5)
                before = walk.load(raises._find(REPO, one['model'], '.wok').read_text(encoding='ascii'))[2][:, 2]
                after = walk.load((REPO / SPEC['pack'] / f'{one["name"]}.wok').read_text(encoding='ascii'))[2][:, 2]
                self.assertAlmostEqual(after.max(), max(before.max() - drop, max(z for z in after if z <= SPEC['keep'])), places=3)  # the top of the raise, or a fence or wall's own height
                if one['kind'] in ('fence', 'wall'):  # a fence or wall's collision on the low ground stands as high as the fence or wall
                    low = [index for index, z in enumerate(before) if 0.25 < z <= SPEC['keep']]  # the walkmesh keeps its corners in order
                    self.assertEqual([round(after[index], 3) for index in low], [round(before[index], 3) for index in low])

    def test_the_stairs_and_raised_street_climb_gently(self):
        for one in (one for one in raises.tiles(SPEC) if one['kind'] in ('stair', 'street')):
            _, faces, placed = walk.load((REPO / SPEC['pack'] / f'{one["name"]}.wok').read_text(encoding='ascii'))
            for face in faces:
                corners = placed[list(face[:3])]; normal = np.cross(corners[1] - corners[0], corners[2] - corners[0])
                if abs(normal[2]) > 1e-9:  # not an upright face
                    self.assertLessEqual(np.linalg.norm(normal[:2]) / abs(normal[2]), 0.3, one['name'])


if __name__ == '__main__':
    unittest.main()
