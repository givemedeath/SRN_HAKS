"""A texture's relief estimated by an image model, for the PBR plan's baked tier.

`material.make` guesses relief from brightness (`pictures.height_of`): a dark stain sinks and a pale one rises. For
the surfaces players stand next to the PBR plan bakes relief instead: the geometry model on the shared ComfyUI
(MoGe-2, its normal head, already installed with ComfyUI's own geometry nodes) reads the picture as a photograph of a
surface and returns the normal of every pixel. A texture whose spec says `baked` has its picture sent, de-lit first
where the spec says `delight`, one job at a time as every submission to the shared server is
(headkit.shared_comfy.slot), and the normal map is kept as `<name>.png` with a record, in a folder `material.build`
reads (`--baked`).

The model sees a camera, not a flat texture: what it returns leans as a whole where it took the picture for a surface
seen at an angle. `flattened` takes that broad lean out and keeps the fine relief. A picture is sent with a margin of
itself wrapped round it, cut off again after, so one that tiles still does."""
import hashlib
import json
import uuid
from pathlib import Path

import numpy as np

from . import material, pictures, require

MODEL = 'moge_2_vitl_normal_fp16.safetensors'
MARGIN = 16
SIDE = 1024  # the longer side the model is given


def graph(staged, prefix, model=MODEL):
    """Load the picture, estimate its geometry, render the normals with green up (as the game reads relief), save."""
    return {'100': {'class_type': 'LoadImage', 'inputs': {'image': staged}},
            '7': {'class_type': 'LoadMoGeModel', 'inputs': {'model_name': model}},
            '8': {'class_type': 'MoGeInference', 'inputs': {'moge_model': ['7', 0], 'image': ['100', 0], 'resolution_level': 9,
                                                            'fov_x_degrees': 0.0, 'batch_size': 1, 'force_projection': True,
                                                            'apply_mask': False, 'refine_steps': 0}},
            '10': {'class_type': 'MoGeRender', 'inputs': {'moge_geometry': ['8', 0], 'output': 'normal_opengl'}},
            '9': {'class_type': 'SaveImage', 'inputs': {'images': ['10', 0], 'filename_prefix': prefix}}}


def flattened(normal, broad=None):
    """A normal map (uint8 RGB) with its broad lean taken out: the blurred slope of every pixel's neighbourhood is
    subtracted and the vectors made unit again, so a surface the model saw at an angle lies flat and its fine relief
    stays. broad: the blur in pixels, an eighth of the shorter side by default."""
    vector = np.asarray(normal, np.float64)[..., :3] / 127.5 - 1
    radius = int(broad) if broad else max(4, min(vector.shape[:2]) // 8)
    for axis in (0, 1):
        lean = pictures._wrapped_blur(pictures._wrapped_blur(vector[..., axis], radius), radius)
        vector[..., axis] -= lean
    vector[..., 2] = np.maximum(vector[..., 2], 0.05)
    vector /= np.linalg.norm(vector, axis=2, keepdims=True)
    return np.uint8(np.clip(vector * 0.5 + 0.5, 0, 1) * 255 + 0.5)


def supported(name, how):
    """Refuse a baked texture whose colour map is not made from the picture the bake reads: a `redrawn` or `doubled`
    texture's colour comes from another picture, and a `wrap: rows` facade's from one whose top and bottom were joined,
    so their relief would not line up with what is drawn over it (review of PR 211). A `master` route's colour is the scan's,
    toned to the old picture, so it is refused too. Bake those when that is needed."""
    require(not (how.get('redrawn') or how.get('doubled') or how.get('wrap') == 'rows' or how.get('route') == 'master'),
            f'{name}: a baked texture cannot also be redrawn, doubled, wrap rows or take a master scan yet: its relief would come from another picture than its colour')


def _source(old, how):
    """The picture sent to the model and its fingerprint: the old picture, de-lit as the spec says."""
    picture = np.ascontiguousarray(np.asarray(old)[..., :3])
    if how.get('delight'):
        # De-lit as `material.make` de-lights the colour drawn over it: a picture with holes leaves them out of its shade.
        held = np.asarray(old)
        picture = pictures.delit(picture, float(how['delight']), broad=how.get('delightBroad'),
                                 alpha=held[..., 3] if held.ndim == 3 and held.shape[2] == 4 else None)
    return picture, hashlib.sha256(repr(picture.shape).encode() + picture.tobytes()).hexdigest()


def bake(client, local, bindings_path, repo, spec, folder, *, only=None, deadline=1200, say=print, stock=None):
    """Every texture of `spec` that asks to be `baked`, its normal map estimated into `folder` as <name>.png with a
    record beside it. One there already, made from the same picture by the same model, is passed over; one made from
    another is refused. Returns {name: 'baked' | 'kept'}."""
    from PIL import Image
    from tools.headkit import design
    textures = spec.get('textures'); require(isinstance(textures, dict) and textures, 'A material spec lists its textures')
    chosen = sorted(textures) if only is None else list(only); require(set(chosen) <= set(textures), 'Not in the spec: ' + ', '.join(sorted(set(chosen) - set(textures))))
    folder = Path(folder); work = folder / 'jobs'; work.mkdir(parents=True, exist_ok=True); told = {}
    for name in chosen:
        how = textures[name]
        if not how.get('baked'):
            continue
        supported(name, how)
        # The same picture `material.build` starts from, `over` included, or `normal_of` refuses what is baked here.
        old = np.asarray(material.current(repo, how.get('copy', name), stock=stock, over=bool(how.get('over')), **material.of_spec(spec)))
        picture, source = _source(old, how)
        target, record = folder / f'{name}.png', folder / f'{name}.json'
        # Written record first, picture last by a rename (`material.kept_last`): a record alone is a bake stopped
        # between the two, made again; a picture is only there whole and with its record.
        if target.exists():
            was = json.loads(record.read_text(encoding='utf-8')) if record.is_file() else {}
            require(record.is_file() and was.get('source') == source and was.get('model') == MODEL and was.get('bakedBroad') == how.get('bakedBroad'),
                    f'{target} was not baked from the {name} the game draws now by {MODEL} with its spec\'s bakedBroad: take it and its record away and bake again')
            told[name] = 'kept'; continue
        height, width = picture.shape[:2]
        sent = np.pad(picture, ((MARGIN, MARGIN), (MARGIN, MARGIN), (0, 0)), mode='wrap')
        scale = min(1.0, SIDE / max(sent.shape[:2]))
        token = uuid.uuid4().hex; base = f'{name}-{token[:8]}'; staged = work / f'{base}-in.png'
        Image.fromarray(sent).resize((max(1, round(sent.shape[1] * scale)), max(1, round(sent.shape[0] * scale))), Image.LANCZOS).save(staged)
        built = graph(f'{design.SUBFOLDER}/{token}/reference-0.png', f'{design.SUBFOLDER}/{token}/{base}')
        receipt = {'schemaVersion': 1, 'kind': 'tilekit-baked', 'texture': name, 'model': MODEL, 'token': token,
                   'outputPrefix': built['9']['inputs']['filename_prefix'], 'outputs': []}
        design._execute(client, local, bindings_path, built, receipt, {'reference-0.png': staged}, work, base, 1, None, queue={'deadline': deadline})
        with Image.open(work / f'{base}-b0.png') as made:
            normal = np.asarray(made.convert('RGB').resize(sent.shape[1::-1], Image.LANCZOS))
        normal = flattened(normal[MARGIN:MARGIN + height, MARGIN:MARGIN + width], how.get('bakedBroad'))
        record.write_text(json.dumps({'kind': 'tilekit-baked', 'texture': name, 'source': source, 'model': MODEL,
                                      'delight': how.get('delight'), 'bakedBroad': how.get('bakedBroad')}, indent=1) + '\n', encoding='utf-8')
        material.kept_last(Image.fromarray(normal), target)
        told[name] = 'baked'
        if say: say(json.dumps({'texture': name, 'state': 'baked', 'size': [width, height]}), flush=True)
    return told


def normal_of(folder, name, old, how):
    """The baked normal map of a texture (uint8 RGB array) that `bake` left in `folder`, refused when it was baked from
    another picture than the one the game draws now."""
    from PIL import Image
    supported(name, how)
    path = Path(folder) / f'{name}.png' if folder is not None else None
    require(path is not None and path.is_file(), f'{name} is to be baked and has no baked normal map: run `tilekit bake` and give its folder as --baked')
    kept = Path(folder) / f'{name}.json'
    require(kept.is_file(), f'{name}: its baked normal map has no record beside it; bake it again')
    was = json.loads(kept.read_text(encoding='utf-8'))
    require(was.get('source') == _source(old, how)[1] and was.get('model') == MODEL and was.get('bakedBroad') == how.get('bakedBroad'),
            f'{name}: its baked normal map was made from another picture or bakedBroad; bake it again')
    with Image.open(path) as picture:
        return np.asarray(picture.convert('RGB'))
