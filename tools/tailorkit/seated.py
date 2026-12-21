"""Build an experimental seated variant of a detailed TailorKit jacket without repainting it."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np

from tools.armorkit import publish, robe
from tools.armorkit.registry import require
from tools.phenomorpher.phenomorpher.engine import anim_library


# A helper starts at its parent's pivot. In every inherited clip it carries exactly
# the motion its share of skin received before. Only the two seated clips key it.
PARENTS = {'coat_lapt': 'torso_g', 'coat_lapp': 'pelvis_g'}
# Normalized time and forward/up travel in metres at reference waist height.
# The three reference rigs lean furthest forward at 3/4 of sitdown. Gather
# fabric ahead of the bend, then let it settle as the torso straightens.
#                         torso          pelvis
DESCENT = (
    (0.,    (0., 0.),       (0., 0.)),
    (0.125, (0.013, 0.015), (0.013, 0.012)),
    (0.25,  (0.016, 0.025), (0.016, 0.020)),
    (0.375, (0.016, 0.050), (0.012, 0.040)),
    (0.50,  (0.026, 0.095), (0.020, 0.075)),
    (0.625, (0.030, 0.180), (0.040, 0.130)),
    (0.75,  (0., 0.305),    (0.050, 0.210)),
    (0.875, (0., 0.302),    (0.030, 0.219)),
    (1.,    (0.020, 0.220), (0.040, 0.194)),
)
HELPERS = {key: {'parent': parent, 'controls': {}} for key, parent in PARENTS.items()}
CLIPS = ('sitdown', 'sit')


def binding(vertices, bones, matrix, frames, detail):
    """Split the lower fronts' existing trunk weights without changing other influences."""
    scale = float(detail['scale'])
    root = np.asarray(frames['rootdummy'])[:3, 3]
    size = root[2] / robe.WAIST_HEIGHT
    require(scale > 0 and size > 0, 'A coat and a body of positive scale are required')
    require(not set(bones).intersection(HELPERS), 'The jacket already has lap helpers')
    _, forward, height = ((vertices - root) / scale).T
    # Distribute the shortening across the front from lower ribs to hem.
    # Fade smoothly at the sides so the back still hangs behind the seat.
    front = np.clip((forward + 0.15) / 0.265, 0., 1.)
    low = np.clip((0.21 - height) / 0.49, 0., 1.)
    share = low * front**2 * (3. - 2. * front) * (scale / size)
    require(share.max() <= 1.05, 'Jacket is out of scale with the seated overlay')
    share = np.minimum(share, 1.)

    def indices(name):
        piece = detail['pieces'][name]
        start, count = piece['firstVertex'], piece['vertices']
        require(0 <= start < start + count <= len(vertices), f'Invalid vertex range for {name}')
        return slice(start, start + count)

    # The tab and slider share one rigid binding. Carry both from the slider.
    for name in ('slider', 'button1', 'button2'):
        if name in detail['pieces']:
            take = indices(name)
            share[take] = share[take].mean()
            if name == 'slider':
                share[indices('pull')] = share[take.start]
    out = np.column_stack([matrix, np.zeros((len(vertices), len(HELPERS)))])
    rest = dict(frames)
    for j, (helper, parent) in enumerate(PARENTS.items(), len(bones)):
        i = bones.index(parent)
        # The fitted skirt can carry more precision than the native model.
        # Split in native units and keep the original parent total on export.
        out[:, j] = np.minimum(matrix[:, i], np.round(matrix[:, i] * share, robe.DECIMALS))
        out[:, i] -= out[:, j]
        rest[helper] = frames[parent]
    require((out >= -1e-10).all() and ((out > 1e-10).sum(axis=1) <= robe.INFLUENCES).all(),
            'Lap motion would exceed the skinning limits')
    out[np.abs(out) < 1e-10] = 0.
    return [*bones, *HELPERS], out, rest


def seated_clip(name, data, size):
    """At the end of the descent the held pose must take over without a step."""
    require(name in CLIPS and float(data['length']) > 0, f'Unexpected seat clip {name}')
    times, chest, hips = zip(*DESCENT)
    nodes = dict(data['nodes'])
    for helper, track in (('coat_lapt', chest), ('coat_lapp', hips)):
        offsets = track if name == 'sitdown' else (track[-1], track[-1])
        at = times if name == 'sitdown' else (0., 1.)
        values = np.column_stack((np.zeros(len(offsets)), offsets)) * size
        nodes[helper] = {'controls': {8: {'times': np.asarray(at) * data['length'], 'values': values}}}
    return {**data, 'nodes': nodes}


def overlay(body, plays, frames):
    """One local overlay per body, inherited by every seated cut on it."""
    name = 'tk_lap1_' + body
    models, _ = plays['body']
    size = float(frames['rootdummy'][2, 3]) / robe.WAIST_HEIGHT
    clips = {}
    for clip in CLIPS:
        owner, data = plays['clips'][clip]
        clips[clip] = seated_clip(clip, data, size)
        # Female clips can be rooted on the previous animation model itself.
        if data.get('animroot') == owner:
            clips[clip]['animroot'] = name
    layer = {'parent': plays['supermodel'], 'model': body, 'nodes': models[body]['nodes'], 'clips': clips}
    return name, robe.overlay_text(name, layer, extra=HELPERS)


def build(source, output, body_pack, animations):
    """Recreate the exact approved ASCII mesh before changing its skin and supermodel."""
    source, output = Path(source), Path(output)
    report = json.loads((source / 'robe.json').read_text(encoding='utf-8'))
    require(report['built'] == 'tailor' and report['gates']['passed'] and 'detail' in report['fit'],
            'Expected a passing detailed TailorKit jacket')
    body, name = report['body'], report['models']['robe']
    require(name == f"{body}_robe{report['number']}" and len(body) == 4 and body.isalnum() and
            isinstance(report['number'], int), 'Invalid jacket identity')
    with np.load(source / 'robe.npz') as data:
        v, f, weights, bones = data['v'], data['f'], data['matrix'], data['bones'].tolist()
        frames = {key[7:]: data[key] for key in data.files if key.startswith('frame__')}
    original = (source / 'resources' / (name + '.mdl')).read_bytes()
    meshes = publish.ascii_meshes(original.decode('cp1252'))
    uv = np.vstack([m['uv'] for m in meshes]).reshape(-1, 3, 2)
    nodes = {**robe.body_rig(body_pack, body)[0], **robe.helper_nodes()}
    plays = robe.animated(body, body_pack, list(animations))
    base = robe.model_text(name, plays['supermodel'], nodes, body, frames, v, f, uv, bones, weights)
    require(base.encode('cp1252') == original, 'Source skin, geometry, UVs or skeleton do not match the coat')
    layer, motion = overlay(body, plays, frames)
    bones, weights, frames = binding(v, bones, weights, frames, report['fit']['detail'])
    nodes.update(HELPERS)
    text = robe.model_text(name, layer, nodes, body, frames, v, f, uv, bones, weights)
    resources = output / 'resources'
    output.mkdir(parents=True, exist_ok=False)
    resources.mkdir()
    for suffix in ('.plt', '.mtr', 'n.tga', 'r.tga'):
        shutil.copyfile(source / 'resources' / (name + suffix), resources / (name + suffix))
    for model, content in ((layer, motion), (name, text)):
        (resources / (model + '.mdl')).write_bytes(content.encode('cp1252'))
    parsed = anim_library.load_model(resources / (layer + '.mdl'))
    require(parsed['parent'] == plays['supermodel'] and set(parsed['clips']) == set(CLIPS),
            'Seated overlay did not round-trip')
    failures = robe.gates(v, f, bones, weights, nodes)
    for model in (name, layer):
        failures += robe.model_failures(resources / (model + '.mdl'))
    np.savez_compressed(output / 'motion.npz', v=v, f=f, matrix=weights, bones=np.array(bones),
                        **{'frame__' + key: value for key, value in frames.items()})
    record = {'body': body, 'model': name, 'overlay': layer, 'parent': plays['supermodel'],
              'sourceSha256': hashlib.sha256(original).hexdigest(), 'triangles': len(f),
              'resources': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(resources.iterdir())},
              'failures': failures}
    (output / 'motion.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    require(not failures, '; '.join(failures))
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', help='A detailed jacket build including robe.npz and resources')
    parser.add_argument('output', help='A new folder for this motion study')
    parser.add_argument('--body-pack', required=True)
    parser.add_argument('--animations', required=True, action='append')
    args = parser.parse_args()
    print(json.dumps(build(args.source, args.output, args.body_pack, args.animations)))


if __name__ == '__main__':
    main()
