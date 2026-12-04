"""The thin-wall check (`tools/thin_walls.py`): what it measures on a sound plate and a crossed one, and what it warns of."""
import contextlib
import io
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import thin_walls  # noqa: E402


def plate(cells, thickness, size=1.0):
    """A closed plate `size` square and `thickness` thick, its two skins `cells` squares a side: (vertices, faces),
    every face wound outward, vertices shared."""
    line = np.linspace(-size / 2, size / 2, cells + 1); x, y = np.meshgrid(line, line, indexing='ij')
    top = np.stack([x, y, np.full_like(x, thickness / 2)], -1).reshape(-1, 3); bottom = top * [1, 1, -1]
    at = lambda i, j, layer: layer * (cells + 1) ** 2 + i * (cells + 1) + j; faces = []
    for i in range(cells):
        for j in range(cells):
            a, b, c, d = at(i, j, 0), at(i + 1, j, 0), at(i + 1, j + 1, 0), at(i, j + 1, 0)
            faces += [[a, b, c], [a, c, d]]
            a, b, c, d = at(i, j, 1), at(i + 1, j, 1), at(i + 1, j + 1, 1), at(i, j + 1, 1)
            faces += [[a, c, b], [a, d, c]]
    rim = [(i, 0) for i in range(cells)] + [(cells, j) for j in range(cells)] + [(i, cells) for i in range(cells, 0, -1)] + [(0, j) for j in range(cells, 0, -1)]
    for (i0, j0), (i1, j1) in zip(rim, rim[1:] + rim[:1]):
        a, b, c, d = at(i0, j0, 0), at(i1, j1, 0), at(i1, j1, 1), at(i0, j0, 1)
        faces += [[a, c, b], [a, d, c]]
    return np.concatenate([top, bottom]), np.array(faces)


def outward(vertices, faces):
    """Corner normals that agree with each face, one vertex to a corner: (vertices, faces, normals)."""
    corners = vertices[faces]; facing = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    facing /= np.linalg.norm(facing, axis=1, keepdims=True)
    return corners.reshape(-1, 3), np.arange(len(faces) * 3).reshape(-1, 3), np.repeat(facing, 3, axis=0)


def write_glb(path, vertices, faces, normals=None, nodes=None):
    blobs = [np.asarray(vertices, '<f4').tobytes(), np.asarray(faces, '<u4').tobytes()] + ([np.asarray(normals, '<f4').tobytes()] if normals is not None else [])
    views, offset = [], 0
    for blob in blobs:
        views.append({'buffer': 0, 'byteOffset': offset, 'byteLength': len(blob)}); offset += len(blob)
    accessors = [{'bufferView': 0, 'componentType': 5126, 'count': len(vertices), 'type': 'VEC3'},
                 {'bufferView': 1, 'componentType': 5125, 'count': faces.size, 'type': 'SCALAR'}]
    attributes = {'POSITION': 0}
    if normals is not None:
        accessors.append({'bufferView': 2, 'componentType': 5126, 'count': len(normals), 'type': 'VEC3'}); attributes['NORMAL'] = 2
    document = {'asset': {'version': '2.0'}, 'meshes': [{'primitives': [{'attributes': attributes, 'indices': 1}]}],
                'buffers': [{'byteLength': offset}], 'bufferViews': views, 'accessors': accessors}
    if nodes is not None:
        document.update(nodes=nodes, scenes=[{'nodes': [0]}], scene=0)
    text = json.dumps(document).encode(); text += b' ' * (-len(text) % 4); binary = b''.join(blobs)
    Path(path).write_bytes(b'glTF' + struct.pack('<II', 2, 28 + len(text) + len(binary)) + struct.pack('<II', len(text), 0x4E4F534A) + text
                           + struct.pack('<II', len(binary), 0x004E4942) + binary)


class ThinWallsTest(unittest.TestCase):
    def test_a_plate_thicker_than_its_edges_is_sound(self):
        found = thin_walls.measure(*outward(*plate(20, 0.1)))
        self.assertEqual((found['faces'], found['openEdges'], found['sharedEdges']), (2 * 20 * 20 * 2 + 2 * 80, 0, 0))
        self.assertGreater(found['wallOverEdge'], 1.5); self.assertEqual(found['normalsAgainstFaces'], 0.0)
        self.assertEqual(thin_walls.warnings(found), []); self.assertEqual((found['pieces'], found['looseFaces']), (1, 0))

    def test_a_scrap_beside_the_model_is_a_second_piece(self):
        vertices, faces = plate(20, 0.1); scrap, few = plate(2, 0.1)
        found = thin_walls.measure(*outward(np.concatenate([vertices, scrap + [3.0, 0, 0]]), np.concatenate([faces, few + len(vertices)])))
        self.assertEqual((found['pieces'], found['looseFaces']), (2, len(few)))

    def test_a_plate_thinner_than_its_edges_is_warned_of(self):
        found = thin_walls.measure(*outward(*plate(4, 0.02)))
        self.assertLess(found['wallOverEdge'], 0.2)
        said = thin_walls.warnings(found)
        self.assertEqual(len(said), 1); self.assertIn('of an edge thick', said[0])
        self.assertEqual(thin_walls.warnings(found, {'wallOverEdge': 0.05}), [])  # a toolkit may set its own limit

    def test_touching_skins_and_turned_normals_are_counted(self):
        vertices, faces = plate(10, 0.05); count = 11 * 11
        middle = [index for index in range(count) if 0.2 < abs(vertices[index, 0]) < 0.45 and abs(vertices[index, 1]) < 0.3]
        merged = faces.copy()
        for index in middle:  # the two skins pinched together there: one vertex serves both
            merged[merged == index + count] = index
        corners, rows, normals = outward(vertices, merged)
        found = thin_walls.measure(corners, rows, normals)
        self.assertGreater(found['sharedEdges'], 20); self.assertGreater(found['sharedEdgeShare'], 0.01)
        self.assertTrue(any('shared by three faces' in line for line in thin_walls.warnings(found)))
        corners, rows, normals = outward(*plate(10, 0.2)); normals[: len(normals) // 5] *= -1
        found = thin_walls.measure(corners, rows, normals)
        self.assertAlmostEqual(found['normalsAgainstFaces'], 0.2, places=2)
        self.assertTrue(any('normals pointing against' in line for line in thin_walls.warnings(found)))
        self.assertIsNone(thin_walls.measure(corners, rows)['normalsAgainstFaces'])

    def test_a_solid_with_nothing_thin_has_no_wall_to_measure(self):
        vertices, faces = plate(40, 1.0)  # a cube: no face has another close behind it
        found = thin_walls.measure(*outward(vertices, faces))
        self.assertIsNone(found['wallOverEdge']); self.assertEqual(thin_walls.warnings(found), [])

    def test_a_hole_shows_as_open_edges_and_split_corners_count_as_one_place(self):
        vertices, faces = plate(6, 0.3)
        self.assertEqual(thin_walls.measure(*outward(vertices, faces[1:]))['openEdges'], 3)
        with self.assertRaises(ValueError):
            thin_walls.measure(np.zeros((3, 3)), np.array([[0, 1, 2]]))

    def test_files_are_read_and_the_command_reports_each(self):
        with tempfile.TemporaryDirectory() as temp:
            sound, thin = Path(temp) / 'sound.glb', Path(temp) / 'thin.glb'
            write_glb(sound, *outward(*plate(20, 0.1))); write_glb(thin, *plate(4, 0.02))
            found = thin_walls.check(sound)
            self.assertEqual((found['warnings'], found['normalsAgainstFaces']), ([], 0.0))
            self.assertIsNone(thin_walls.check(thin)['normalsAgainstFaces'])  # a file without normals
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                self.assertEqual(thin_walls.main([str(sound), str(thin)]), 0)
                self.assertEqual(thin_walls.main([str(sound), str(thin), '--strict']), 1)
                self.assertEqual(thin_walls.main([str(sound), '--strict']), 0)
            rows = [json.loads(line) for line in printed.getvalue().splitlines()]
            self.assertEqual([bool(row['warnings']) for row in rows], [False, True, False, True, False])
            (Path(temp) / 'not.glb').write_bytes(b'nope')
            with self.assertRaises(ValueError):
                thin_walls.check(Path(temp) / 'not.glb')
            # One file that cannot be read has its error as its line, and the files after it are still measured.
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                self.assertEqual(thin_walls.main([str(Path(temp) / 'not.glb'), str(Path(temp) / 'gone.glb'), str(sound)]), 2)
            rows = [json.loads(line) for line in printed.getvalue().splitlines()]
            self.assertEqual(['error' in row for row in rows], [True, True, False]); self.assertEqual(rows[2]['warnings'], [])

    def test_meshes_are_measured_where_the_scene_puts_them(self):
        # One mesh shown twice, 3 m apart: two sound pieces. Read in the mesh's own space they would lie on each other,
        # every edge shared by four faces (review, 2026-12-04).
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'two.glb'
            write_glb(path, *outward(*plate(20, 0.1)), nodes=[
                {'children': [1, 2], 'scale': [2.0, 2.0, 2.0]}, {'mesh': 0}, {'mesh': 0, 'translation': [1.5, 0.0, 0.0], 'rotation': [0.0, 0.0, 0.7071068, 0.7071068]}])
            vertices, faces, normals = thin_walls.read_glb(path)
            self.assertEqual((len(faces), round(float(np.ptp(vertices[:, 0])), 3)), (2 * 1760, 5.0))  # 2 m plates, the second 3 m along
            found = thin_walls.check(path)
            self.assertEqual((found['pieces'], found['sharedEdges'], found['normalsAgainstFaces'], found['warnings']), (2, 0, 0.0, []))
            # A mirroring node turns its faces round, so its normals still agree with them.
            write_glb(path, *outward(*plate(20, 0.1)), nodes=[{'mesh': 0, 'scale': [-1.0, 1.0, 3.0]}])
            found = thin_walls.check(path)
            self.assertEqual((found['pieces'], found['normalsAgainstFaces'], found['warnings']), (1, 0.0, []))

    def test_a_limit_that_is_not_one_is_refused(self):
        measured = thin_walls.measure(*plate(20, 0.1))
        self.assertEqual(thin_walls.warnings(measured, {'sharedEdges': 0.5}), [])
        with self.assertRaisesRegex(ValueError, 'sharedEdgeShare'):  # the measure's name, not its limit's
            thin_walls.warnings(measured, {'sharedEdgeShare': 0.5})


if __name__ == '__main__':
    unittest.main()
