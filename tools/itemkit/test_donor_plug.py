"""donor_plug: a donor with a hole gains surface there, keeps its own arrays and image, and the prediction says so."""
import io
import json
import unittest

import numpy as np

from tools.itemkit.test_shell_repair import sphere


def textured_glb(vertices, faces, uv):
    """A one-primitive GLB with positions, normals, UVs and one embedded 2x2 PNG."""
    from PIL import Image
    from tools.headkit.gltf import encode
    png = io.BytesIO(); Image.new('RGB', (2, 2), (200, 30, 30)).save(png, 'PNG'); png = png.getvalue()
    normals = vertices / np.linalg.norm(vertices, axis=1)[:, None]
    blob = bytearray(); views = []; accessors = []
    for array, kind, target in ((vertices, 'VEC3', 34962), (normals, 'VEC3', 34962), (uv, 'VEC2', 34962),
                                (faces.reshape(-1), 'SCALAR', 34963)):
        array = np.ascontiguousarray(array, np.uint32 if kind == 'SCALAR' else np.float32)
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': array.nbytes, 'target': target}); blob.extend(array.tobytes())
        a = {'bufferView': len(views) - 1, 'componentType': 5125 if kind == 'SCALAR' else 5126, 'count': len(array), 'type': kind}
        if len(accessors) == 0: a['min'] = array.min(0).tolist(); a['max'] = array.max(0).tolist()
        accessors.append(a)
    views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(png)}); blob.extend(png)
    blob.extend(b'\0'*((-len(blob)) % 4))
    document = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}],
                'meshes': [{'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2}, 'indices': 3, 'material': 0}]}],
                'materials': [{'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}}}], 'textures': [{'source': 0}],
                'images': [{'bufferView': 4, 'mimeType': 'image/png'}], 'accessors': accessors, 'bufferViews': views,
                'buffers': [{'byteLength': len(blob)}]}
    return encode(document, bytes(blob)), png


class DonorPlugTests(unittest.TestCase):
    def setUp(self):
        try:
            import igl, PIL  # noqa: F401
        except ImportError: self.skipTest('igl and PIL not on the path (itemkit PYTHONPATH)')
        from tools.itemkit import donor_plug
        self.plug = donor_plug
        self.v, self.f = sphere(radius=.02)
        self.matrix = np.diag([2., 2., 2., 1.]); self.matrix[:3, 3] = (.1, 0, -.05)     # raw -> native: scale 2, moved
        native = self.v @ self.matrix[:3, :3].T + self.matrix[:3, 3]
        self.corners = native[self.f]; self.hidden = np.zeros(len(self.f), bool)
        top = self.f[:, :].tolist(); self.hole = [i for i, face in enumerate(top) if 0 in face]       # the faces at the pole
        self.donor_faces = np.delete(self.f, self.hole, axis=0)
        self.uv = np.c_[self.v[:, 0], self.v[:, 1]] / .05 + .5

    def run_plug(self, mode, failed):
        return self.plug.plug(self.v, self.donor_faces, self.uv, self.v, self.f, self.corners, self.hidden, failed, self.matrix,
                              mode=mode, radius=.02, distance=.003)

    def test_shell_mode_fills_the_hole_from_the_working_shell(self):
        triangles, uv, normals, report = self.run_plug('shell', self.hole)
        self.assertEqual(report['plugFaces'], len(self.hole))
        self.assertEqual(report['predictedFailedBefore'], len(self.hole)); self.assertEqual(report['predictedFailedAfter'], 0)
        self.assertEqual(sorted(report['failedNowCovered']), sorted(self.hole)); self.assertEqual(report['givenButNotFailing'], [])
        self.assertTrue(np.allclose(np.sort(triangles.reshape(-1, 3), 0), np.sort(self.v[self.f[self.hole]].reshape(-1, 3), 0)))
        self.assertTrue(np.all((uv > 0) & (uv < 1)))

    def test_target_mode_plugs_exactly_the_failed_faces_in_the_raw_frame(self):
        triangles, _, _, report = self.run_plug('target', self.hole[:2])
        self.assertEqual(report['plugFaces'], 2)
        far = int(np.argmin(self.corners.mean(1)[:, 2]))                  # never failed: named, plugged, and flagged
        self.assertEqual(self.run_plug('target', [self.hole[0], far])[3]['givenButNotFailing'], [far])
        self.assertTrue(np.allclose(triangles, self.v[self.f[self.hole[:2]]]))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, 'mode'): self.run_plug('both', self.hole)
        with self.assertRaisesRegex(ValueError, 'once each'): self.run_plug('shell', [])
        covered = [int(np.argmin(self.corners.mean(1)[:, 2]))]                     # the far pole: no hole within reach
        with self.assertRaisesRegex(ValueError, 'Nothing to plug'): self.run_plug('shell', covered)
        self.hidden[self.hole[0]] = True
        with self.assertRaisesRegex(ValueError, 'visible faces'): self.run_plug('shell', self.hole)

    def test_the_plugged_glb_keeps_the_donors_arrays_and_image(self):
        from tools.headkit.gltf import load, arrays
        payload, png = textured_glb(self.v, self.donor_faces, self.uv)
        triangles, uv, normals, _ = self.run_plug('shell', self.hole)
        d, b, p = load(self.plug.plugged_glb(payload, triangles, uv, normals)); v, f, att = arrays(d, b, p)
        self.assertEqual(len(f), len(self.donor_faces) + len(self.hole))
        self.assertTrue(np.array_equal(f[:len(self.donor_faces)], self.donor_faces))
        self.assertTrue(np.array_equal(v[:len(self.v)], self.v.astype(np.float32)))
        view = d['bufferViews'][d['images'][0]['bufferView']]
        self.assertEqual(bytes(b[view['byteOffset']:view['byteOffset'] + view['byteLength']]), png)
        self.assertEqual(set(att), {'POSITION', 'NORMAL', 'TEXCOORD_0'})
        coloured = dict(d); coloured['meshes'] = [{'primitives': [{**d['meshes'][0]['primitives'][0],
                                                              'attributes': {**d['meshes'][0]['primitives'][0]['attributes'], 'COLOR_0': 1}}]}]
        from tools.headkit.gltf import encode
        with self.assertRaisesRegex(ValueError, 'COLOR_0'):
            self.plug.plugged_glb(encode(coloured, bytes(b)), triangles, uv, normals)
        extra = dict(d); extra['meshes'] = [{'primitives': [{**d['meshes'][0]['primitives'][0], 'extras': {'note': 1}}]}]   # load refuses targets itself
        with self.assertRaisesRegex(ValueError, 'extras'):
            self.plug.plugged_glb(encode(extra, bytes(b)), triangles, uv, normals)
        json.dumps(d)


if __name__ == '__main__':
    unittest.main()
