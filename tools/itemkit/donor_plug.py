"""Plug a textured donor where a bake found target faces with no facing donor surface in reach.

A bake's donor preflight fails a reduced target face when no donor triangle within the policy distance faces it: the
donor has a hole or an inward sheet there (a gun's trigger guard, a sword's thin edge). A colour patch (miss_patch)
reaches 3.25 mm at most; past that the donor itself needs surface. `plug` appends that surface and changes nothing
else: the donor's own triangles, UVs, normals and texture keep their values, and every plug triangle takes the colour
of the nearest donor texel through a tiny UV triangle at that point.

Two modes, both reviewed by the user before use (wave-6 Sword edge; wave 7 "Plug all four", 2026-12-08):
- `shell`: the working shell's faces within `radius` of each failed target face whose nearest donor surface is out of
  reach or faces away. Use it when the shell has the surface the donor lacks.
- `target`: the failed reduced faces themselves, mapped back to the raw frame. Use it when the shell around them is
  already covered and the reduction moved those faces off the surface.

The shell and the donor share the raw frame; the fit's rawToNativeMatrix maps it to the target's native frame. The
report predicts the preflight against the plugged donor (miss_patch.screen, with the manifest's reviewed patch) for
review; the bake still decides. A plugged donor is a new donor: its manifest binds it like any other reviewed donor.
"""
import hashlib
import json
from pathlib import Path

import numpy as np

from tools.headkit.common import require

MODES = ('shell', 'target')
UV_STEP = 2e-5                   # the plug triangles' UV size: a point sample of one texel


def _normals(triangles):
    n = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-15)


def _covered(points, normals, vertices, faces, distance, alignment):
    import igl
    face_normals = _normals(vertices[faces])
    d2, nearest, _ = igl.point_mesh_squared_distance(points, vertices, faces)
    return (np.sqrt(d2) <= distance) & (np.einsum('ij,ij->i', face_normals[nearest], normals) >= alignment)


def _native(vertices, matrix):
    return vertices @ matrix[:3, :3].T + matrix[:3, 3]


def plug(donor_vertices, donor_faces, donor_uv, shell_vertices, shell_faces, target_corners, hidden, failed, matrix, *,
         mode='shell', radius=.012, distance=.003, alignment=.5, patch=None):
    """New plug triangles (raw frame), their UVs and normals, and the prediction for review.

    donor_* and shell_* are raw-frame arrays; target_corners (F, 3, 3) and the failed face indices are the bake's
    joined native target; matrix is the fit's 4x4 rawToNativeMatrix; radius is in native metres."""
    import igl
    require(mode in MODES, f'mode is one of {MODES}')
    require(len(failed) and len(set(failed)) == len(failed), 'The failed faces to plug are required, once each')
    corners = np.asarray(target_corners, float); hidden = np.asarray(hidden, bool)
    require(all(0 <= f < len(corners) and not hidden[f] for f in failed), 'Failed faces must be visible faces of this target')
    require(0 < radius <= .05, 'A plug radius is a few centimetres at most')
    M = np.asarray(matrix, float); require(M.shape == (4, 4), 'Fit matrix must be 4x4')
    dv = np.asarray(donor_vertices, float); df = np.asarray(donor_faces, np.int64); uv = np.asarray(donor_uv, float)
    sv = np.asarray(shell_vertices, float); sf = np.asarray(shell_faces, np.int64)
    dvn = _native(dv, M); centres = corners.mean(1)
    if mode == 'shell':
        svn = _native(sv, M); sc = svn[sf].mean(1)
        near = np.zeros(len(sf), bool)
        for face in failed: near |= np.linalg.norm(sc - centres[face], axis=1) <= radius
        candidates = np.flatnonzero(near)
        # The nearest-face test, stricter than the preflight's on thin parts, as in the reviewed wave-6/7 plugs: it may
        # plug a shell face the preflight would already cover, never miss one it would refuse.
        ok = _covered(sc[candidates], _normals(svn[sf[candidates]]), dvn, df, distance, alignment)
        triangles = sv[sf[candidates[~ok]]]
    else:
        candidates = np.asarray(failed)
        raw = _native(corners[failed].reshape(-1, 3), np.linalg.inv(M)); triangles = raw.reshape(-1, 3, 3)
    require(len(triangles), 'Nothing to plug: every candidate already has facing donor surface in reach')
    # colour: the donor's UV at the point nearest each plug triangle's centre
    _, nearest, points = igl.point_mesh_squared_distance(triangles.mean(1), dv, df)
    t = dv[df[nearest]]; e0, e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0], points - t[:, 0]
    d00, d01, d11 = (e0*e0).sum(1), (e0*e1).sum(1), (e1*e1).sum(1); d20, d21 = (e2*e0).sum(1), (e2*e1).sum(1)
    den = d00*d11 - d01*d01 + 1e-30; bv = (d11*d20 - d01*d21)/den; bw = (d00*d21 - d01*d20)/den; bu = 1 - bv - bw
    at = bu[:, None]*uv[df[nearest, 0]] + bv[:, None]*uv[df[nearest, 1]] + bw[:, None]*uv[df[nearest, 2]]
    at = np.clip(at, 2*UV_STEP, 1 - 2*UV_STEP)
    plug_uv = np.stack([at, at + [UV_STEP, 0], at + [0, UV_STEP]], 1)
    # prediction for every visible target face, before and after: the preflight's own test (miss_patch.screen: any
    # facing donor face in reach, and the manifest's reviewed patch), not the nearest-face test above
    from .miss_patch import screen
    pv = np.vstack([dvn, _native(triangles.reshape(-1, 3), M)])
    pf = np.vstack([df, len(dv) + np.arange(3*len(triangles)).reshape(-1, 3)])
    before = screen(corners, hidden, dvn, df, distance=distance, alignment=alignment, patch=patch)['failedFaces']
    still = screen(corners, hidden, pv, pf, distance=distance, alignment=alignment, patch=patch)['failedFaces']
    report = {'mode': mode, 'radius': radius, 'policyDistance': distance, 'minimumNormalAlignment': alignment,
              'failedFaces': [int(f) for f in failed], 'candidates': int(len(candidates)), 'plugFaces': int(len(triangles)),
              'donorFaces': int(len(df)), 'predictedFailedBefore': len(before), 'predictedFailedAfter': len(still),
              'failedNowCovered': [int(f) for f in failed if f not in set(still)], 'stillFailing': still[:50],
              'givenButNotFailing': [int(f) for f in failed if f not in set(before)],   # check these were meant
              'continuousSurfaceProof': False}
    return triangles, plug_uv, _normals(triangles), report


def plugged_glb(payload, triangles, plug_uv, plug_normals):
    """The donor GLB with the plug triangles appended to its one primitive; its own arrays and image bytes unchanged."""
    from tools.headkit.gltf import load, arrays, encode
    d, b, p = load(payload); dv, df, att = arrays(d, b, p)
    require(len(d.get('meshes', [])) == 1 and len(d['meshes'][0]['primitives']) == 1, 'A plugged donor has one primitive')
    require('TEXCOORD_0' in att and len(d.get('images', [])) == 1 and 'bufferView' in d['images'][0],
            'A plugged donor has UVs and one embedded image')
    require(set(p) <= {'attributes', 'indices', 'material', 'mode'} and p.get('mode', 4) == 4,
            f"A plugged donor's primitive is plain triangles, not {sorted(set(p) - {'attributes', 'indices', 'material', 'mode'})}")
    require(set(att) <= {'POSITION', 'NORMAL', 'TEXCOORD_0'}, f'A plugged donor carries only positions, normals and UVs, not '
            f"{sorted(set(att) - {'POSITION', 'NORMAL', 'TEXCOORD_0'})}: plugging would drop them")
    n = len(triangles); columns = {'POSITION': (np.vstack([dv, triangles.reshape(-1, 3)]), 'VEC3'),
                                   'TEXCOORD_0': (np.vstack([att['TEXCOORD_0'], plug_uv.reshape(-1, 2)]), 'VEC2')}
    if 'NORMAL' in att: columns['NORMAL'] = (np.vstack([att['NORMAL'], np.repeat(plug_normals, 3, 0)]), 'VEC3')
    faces = np.vstack([df, len(dv) + np.arange(3*n).reshape(-1, 3)]).astype(np.uint32)
    blob = bytearray(); views = []; accessors = []
    def add(array, kind, target, bounds=False):
        offset = len(blob); blob.extend(array.tobytes()); blob.extend(b'\0'*((-len(blob)) % 4))
        views.append({'buffer': 0, 'byteOffset': offset, 'byteLength': array.nbytes, 'target': target})
        a = {'bufferView': len(views) - 1, 'componentType': 5125 if kind == 'SCALAR' else 5126,
             'count': array.size if kind == 'SCALAR' else len(array), 'type': kind}
        if bounds: a['min'] = array.min(0).tolist(); a['max'] = array.max(0).tolist()
        accessors.append(a); return len(accessors) - 1
    attributes = {k: add(np.ascontiguousarray(v, np.float32), kind, 34962, k == 'POSITION') for k, (v, kind) in columns.items()}
    indices = add(faces.reshape(-1), 'SCALAR', 34963)
    image = d['images'][0]; view = d['bufferViews'][image['bufferView']]; start = view.get('byteOffset', 0)
    offset = len(blob); blob.extend(b[start:start + view['byteLength']]); blob.extend(b'\0'*((-len(blob)) % 4))
    views.append({'buffer': 0, 'byteOffset': offset, 'byteLength': view['byteLength']})
    document = dict(d, accessors=accessors, bufferViews=views, buffers=[{'byteLength': len(blob)}],
                    images=[{**image, 'bufferView': len(views) - 1}],
                    meshes=[{'primitives': [{'attributes': attributes, 'indices': indices, 'material': p.get('material', 0)}]}])
    out = encode(document, bytes(blob))
    cv, cf, ca = arrays(*load(out))
    require(np.array_equal(cv[:len(dv)], dv) and np.array_equal(cf[:len(df)], df) and
            np.array_equal(ca['TEXCOORD_0'][:len(dv)], att['TEXCOORD_0']) and
            ('NORMAL' not in att or np.array_equal(ca['NORMAL'][:len(dv)], att['NORMAL'])), "The donor's own arrays must survive the plug")
    return out


def plug_run(run, manifest_path, faces, output, *, mode='shell', radius=.012, arrays=None, fit=None):
    """`plug` for a run of the manifest: writes OUTPUT/textured-donor.glb and OUTPUT/report.json (a new folder)."""
    from tools.headkit.gltf import load, arrays as glb_arrays, mesh
    from .miss_patch import _one, run_target
    output = Path(output); require(not output.exists(), f'{output} exists: choose a new folder')
    manifest_path = Path(manifest_path); manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    catalog = manifest_path.parent; inputs = manifest['inputs']
    donor_path = catalog / inputs['texturedDonor']['path']; shell_path = catalog / inputs['workingMesh']['path']
    policy = manifest.get('processing', {}).get('missCorrection', {})
    fit_result = _one(run, ('fit/attempt-*/worker/result.json',), fit, 'fit results', '--fit')
    matrix = json.loads(fit_result.read_text(encoding='utf-8'))['rawToNativeMatrix']
    target = run_target(run, arrays); payload = donor_path.read_bytes()
    dv, df, att = glb_arrays(*load(payload)); shell = mesh(shell_path)
    require('TEXCOORD_0' in att, f'{donor_path.name}: the donor has no UVs')
    triangles, uv, normals, report = plug(dv, df, att['TEXCOORD_0'], shell['positions'], shell['faces'], target['corners'],
                                          target['hiddenCaps'], faces, matrix, mode=mode, radius=radius,
                                          distance=policy.get('maximumDistance', .003), alignment=policy.get('minimumNormalAlignment', .5),
                                          patch=policy.get('unorientedSourcePatch'))
    glb = plugged_glb(payload, triangles, uv, normals)
    output.mkdir(parents=True); (output/'textured-donor.glb').write_bytes(glb)
    report = {**report, 'manifest': str(manifest_path), 'run': str(run), 'target': target['source'], 'fit': str(fit_result),
              'donor': str(donor_path), 'donorSha256': hashlib.sha256(payload).hexdigest(), 'workingMesh': str(shell_path),
              'output': str(output/'textured-donor.glb'), 'sha256': hashlib.sha256(glb).hexdigest()}
    (output/'report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    return report
