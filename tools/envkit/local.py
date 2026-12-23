"""Local generation for simple props: one ComfyUI job from a reference image to a textured low-poly GLB.

The shape and texture stages are the head kit's Pixal3D-on-Trellis-2 settings (tools/headkit/templates/geometry.json and
appearance.json), joined in one graph and followed by ComfyUI's own mesh nodes: remesh, decimate to a triangle target,
unwrap, bake colour, metal and roughness from the generated colour field and a normal map from the dense mesh. Nothing
is reviewed between the stages; the result is judged as a whole, like a Meshy prop.

The conditioning wants the subject cut out, so `matte` makes the reference's plain background transparent first."""
import urllib.error
import uuid
from pathlib import Path

from . import fresh, require

SUBFOLDER = 'envkit-local'
MODEL, VISION = 'pixal3d_int8_convrot.safetensors', 'dino_v3_L_naf_fp32.safetensors'
SHAPE_VAE, TEXTURE_VAE = 'trellis_2_shape_vae_bf16.safetensors', 'trellis_2_texture_vae_bf16.safetensors'
MOGE = 'moge_2_vitl_normal_fp16.safetensors'
MAPS = ('base_color', 'metallic', 'roughness', 'normal')
MASTER_TRIANGLES = 200000
REMESH, REMESH_BAND = 192, 2.0  # the remesh grid and its closing radius in cells (see compile_local)
REMESH_FINE, FINE_TRIANGLES = 384, 12000  # a finer grid for props whose small parts matter, and the fewest triangles it is cut to (see compile_local)


def subject(image, tolerance=18):
    """Where `image` is its subject and not its plain background (a boolean array): everything not reachable from the
    image border through pixels within `tolerance` of the corner colour. White inside the object (a label, a recycling
    mark) is kept."""
    import numpy as np
    from scipy import ndimage
    shown = np.asarray(image.convert('RGB'), int); height, width = shown.shape[:2]; ground = np.zeros((height, width), bool)
    # Pillow's own flood fill gave the same answer a pixel at a time, half a minute for a sheet of 1900 by 2000 (2026-12-22).
    for x, y in [(0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1), (width // 2, 0), (width // 2, height - 1),
                 (0, height // 2), (width - 1, height // 2)]:
        if not ground[y, x]:
            near = (np.abs(shown - shown[y, x]).sum(axis=2) <= tolerance) & ~ground; labels, _ = ndimage.label(near); ground |= labels == labels[y, x]
    return ~ground


SPECK = 0.01  # a kept island under this share of the largest is background the fill did not reach, not the prop


def islands(kept, share=SPECK):
    """`kept` without its specks: the islands (joined by sides or corners) under `share` of the largest are dropped. A
    drawn background is not quite plain at the picture's border and in the prop's shadow, and the fill leaves specks
    there; the generator makes each into a sheet standing beside the prop and paints the prop white behind it
    (Happenstance's two round tables, 2026-12-04)."""
    import numpy as np
    from scipy import ndimage
    labels, count = ndimage.label(kept, structure=np.ones((3, 3), int))
    if count < 2:
        return kept
    sizes = np.bincount(labels.ravel()); sizes[0] = 0
    return (sizes >= share * sizes.max())[labels] & kept


OPENING, FLAT, CLOSE = 400, 2.5, 8  # an opening: this many pixels or more, this even, and this close to the background colour


def openings(image, kept, tolerance=18):
    """Where `kept` is really the background seen through the prop (between a stool's legs, through a chair's back): a
    boolean array. The fill from the border cannot reach those, and the generator bakes them onto the prop as white
    streaks along its legs (Happenstance's stools, chairs and coffee table, 2026-12-04). An opening is told from white
    on the prop itself by being flat: on sixteen references the openings varied by under 2.0 a channel and stood within
    6 of the corner colour, while highlights on metal and pale paint varied by 2.7 and more."""
    import numpy as np
    from scipy import ndimage
    pixels = np.asarray(image.convert('RGB')).astype(int); corner = pixels[0, 0]
    labels, count = ndimage.label((np.abs(pixels - corner).max(axis=2) <= tolerance) & kept)
    found = np.zeros(kept.shape, bool)
    for index, area in enumerate(ndimage.find_objects(labels), 1):
        region = labels[area] == index
        if region.sum() < OPENING:
            continue
        inside = pixels[area][region]
        if inside.std(axis=0).mean() <= FLAT and np.abs(inside - corner).max(axis=1).mean() <= CLOSE:
            found[area] |= region
    return found


OPENED = 0.15  # openings past this share of the subject are warned of: a flat pale part of the prop may be among them


def matte(source, target, tolerance=18, report=None):
    """Write `source` with its plain background made transparent: `subject`, less the background seen through it
    (`openings`), less its specks (`islands`), less the one pixel of its edge, which is half background on every drawn
    reference and is baked on as a pale line. `report`, a dict, is given what was cut: `openings` and `specks` as
    shares of the subject, and a warning where the openings are past OPENED (a flat pale panel of the prop itself, a
    blank screen or a white door, is cut out as one and comes back a hole)."""
    import numpy as np
    from PIL import Image
    from scipy import ndimage
    image = Image.open(source).convert('RGB'); whole = subject(image, tolerance)
    opened = openings(image, whole, tolerance); joined = islands(whole & ~opened)
    kept = ndimage.binary_erosion(joined, structure=np.ones((3, 3), bool))
    if report is not None:
        area = max(int(whole.sum()), 1); share = round(float(opened.sum()) / area, 4)
        report.update(openings=share, specks=round(float((whole & ~opened & ~joined).sum()) / area, 4), warnings=[
            f'{share:.0%} of the subject was cut out as background seen through it (over {OPENED:.0%}): look at the cut-out for a pale part of the prop'] if share > OPENED else [])
    covered = float(kept.mean())
    require(0.03 < covered < 0.97, f'The matte kept {covered:.0%} of the image; the background is not plain or the subject fills the frame')
    image.putalpha(Image.fromarray(kept.astype(np.uint8) * 255, 'L')); target = Path(target); target.parent.mkdir(parents=True, exist_ok=True); image.save(target)
    return target


def compile_local(image, seed, triangles, prefix, *, texture=2048, shape_resolution=1024, remesh=REMESH):
    """The whole job as an API graph. `image` is a staged RGBA reference; outputs go under `prefix`. `remesh` is the
    remesh grid: REMESH, or REMESH_FINE for a prop of small parts cut to FINE_TRIANGLES or more."""
    require(remesh == REMESH or (remesh == REMESH_FINE and type(triangles) is int and triangles >= FINE_TRIANGLES),
            f'The remesh grid is {REMESH}, or {REMESH_FINE} for a model of {FINE_TRIANGLES} triangles or more: on the fine grid a lower count tears thin walls')
    require(type(seed) is int and 0 <= seed < 2 ** 63 and type(triangles) is int and 200 <= triangles <= 100000, 'A seed and a triangle target (200-100000) are required')
    link = lambda node, slot=0: [node, slot]
    sampler = lambda model, cond, latent, steps, cfg, scheduler, offset: {'class_type': 'KSampler', 'inputs': {
        'seed': seed + offset, 'steps': steps, 'cfg': cfg, 'sampler_name': 'euler', 'scheduler': scheduler, 'denoise': 1.0, 'model': link(model),
        'positive': link(cond, 0), 'negative': link(cond, 1), 'latent_image': latent}}
    node = lambda kind, **inputs: {'class_type': kind, 'inputs': inputs}
    graph = {
        '1': node('LoadImage', image=image), '2': node('InvertMask', mask=link('1', 1)),
        '3': node('ImageCropToMask', images=link('1'), masks=link('2'), width=1024, height=1024, pad_factor=1.1, grow_mask=0, background='#000000'),
        '10': node('UNETLoader', unet_name=MODEL, weight_dtype='default'), '11': node('CLIPVisionLoader', clip_name=VISION),
        '12': node('VAELoader', vae_name=SHAPE_VAE), '13': node('VAELoader', vae_name=TEXTURE_VAE),
        # The camera's field of view is measured from the image, as the conditioning node asks and the head kit does;
        # a fixed guess bends the proportions of anything not drawn at that angle.
        '4': node('LoadMoGeModel', model_name=MOGE),
        '5': node('MoGeInference', moge_model=link('4'), image=link('3'), resolution_level=9, fov_x_degrees=0, batch_size=1,
                  force_projection=True, apply_mask=True, refine_steps=3),
        '6': node('MoGeGeometryToFOV', moge_geometry=link('5'), axis='horizontal', unit='degrees'),
        '20': node('Pixal3DConditioning', clip_vision_model=link('11'), image=link('3'), camera_angle_x=link('6')),
        # Shape: coarse structure, shape at that structure, then the shape again at the higher resolution.
        '21': node('CFGOverride', cfg=1, start_percent=0.667, end_percent=1, model=link('10')), '22': node('RescaleCFG', multiplier=0.7, model=link('21')),
        '23': node('ModelSamplingSD3', shift=5, model=link('22')), '24': node('EmptyTrellis2LatentStructure', batch_size=1),
        '25': sampler('23', '20', link('24'), 12, 7.5, 'normal', 0),
        '26': node('VaeDecodeStructureTrellis2', resolution='32', samples=link('25'), vae=link('12')),  # a choice, sent as text
        '27': node('Trellis2ShapeStage', positive=link('20', 0), negative=link('20', 1), voxel=link('26')),
        '28': node('CFGOverride', cfg=1, start_percent=0.769, end_percent=1, model=link('10')), '29': node('RescaleCFG', multiplier=0.5, model=link('28')),
        '30': sampler('29', '27', link('27', 2), 20, 12, 'normal', 1),
        '31': node('Trellis2UpsampleStage', target_resolution=shape_resolution, positive=link('27', 0), negative=link('27', 1), shape_latent=link('30'), vae=link('12')),
        '32': sampler('29', '31', link('31', 2), 12, 7.5, 'simple', 2),
        '33': node('VaeDecodeShapeTrellis', samples=link('32'), vae=link('12')),
        # Colour field on that shape.
        '40': node('ModelSamplingSD3', shift=3, model=link('10')),
        '41': node('Trellis2TextureStage', positive=link('20', 0), negative=link('20', 1), shape_latent=link('32')),
        '42': sampler('40', '41', link('41', 2), 12, 1, 'normal', 3),
        '43': node('VaeDecodeTextureTrellis', samples=link('42'), vae=link('13'), shape_subdivides=link('33', 1)),
        # Game mesh: a clean surface, cut to the triangle target, unwrapped, with the maps baked from the dense result.
        # `solid` gives one watertight skin with sharp edges kept. The first trash can used `udf`, which leaves an inner
        # shell behind the outer one; cutting that pair to 3,000 triangles tore it into shards.
        # The grid is coarse on purpose. The generator's mesh is a broken shell thinner than a cell of any grid (the
        # Happenstance dish: 11.6 million faces in 11,933 pieces, half a million open edges), and the remeshed surface
        # sits half a cell out from it. At 512 the walls came out about 3 of those cells thick, a third of an edge of
        # the 15,000-triangle model, and the cut crossed the two skins: 574 edges shared by three faces or more, a
        # fifth of the normals against their faces, the rim and struts in tatters. At REMESH with a closing radius of
        # REMESH_BAND cells the walls are thicker than the edges are long, and the same cut left 4 such edges.
        # The coarse grid also rounds small parts off: Happenstance's back bar kept blobs for bottles at 6,000,
        # 12,000 and 40,000 triangles on it, and got bottles at 40,000 on REMESH_FINE with no wall warning (user,
        # 2026-12-04: "some of them may need higher poly remesh"). Thin foliage and chair legs were still warned of
        # there, so the fine grid is asked for by prop, with FINE_TRIANGLES or more, and its `walls` are read.
        '50': node('RemeshMesh', mesh=link('33'), resolution=remesh, sign_mode='solid', band=REMESH_BAND, project_back=0, fix_poles=False, smooth_iters=0,
                   drop_small_components=0.01, precluster_max_verts=20000000, **{'sign_mode.fill': 20.0, 'sign_mode.qef': True}),
        '51': node('DecimateMesh', mesh=link('50'), target_face_count=triangles, placement_mode='qem',
                   **{'placement_mode.line_quadric_weight': 1.0, 'placement_mode.feature_edge_quadric_weight': 5.0,
                      'placement_mode.feature_edge_min_dihedral_deg': 30.0, 'placement_mode.clamp_v_to_edge': True}),
        '52': node('UnwrapMesh', mesh=link('51'), segmenter='pec', resolution=texture, padding=2, weld_distance=0),
        '53': node('BakeTextureFromVoxel', mesh=link('52'), voxel_colors=link('43'), texture_size=texture, reference_mesh=link('33')),
        '54': node('BakeNormalMapFromMesh', low_poly=link('52'), high_poly=link('33'), resolution=texture, cage_distance=0.05, ignore_backfaces=True),
        '55': node('ApplyTextureToMesh', mesh=link('52'), base_color=link('53', 0), metallic=link('53', 1), roughness=link('53', 2), normal_map=link('54')),
        '56': node('SaveGLB', mesh=link('55'), filename_prefix=prefix + '/model'),
        # The spare: the same skin at a high count, without maps (see the Meshy master rule in meshy.py).
        '57': node('DecimateMesh', mesh=link('50'), target_face_count=MASTER_TRIANGLES, placement_mode='midpoint'),
        '58': node('SaveGLB', mesh=link('57'), filename_prefix=prefix + '/master'),
    }
    for number, (name, source) in enumerate(zip(MAPS, (link('53', 0), link('53', 1), link('53', 2), link('54'))), 60):
        graph[str(number)] = node('SaveImage', images=source, filename_prefix=f'{prefix}/{name}')
    return graph


def walls(model):
    """The shared thin-wall check's measures of a made model (`tools/thin_walls.py`), with its warnings and one of this
    kit's own: the remesh makes one solid, so a second piece is a scrap the generator left beside the prop."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('thin_walls', Path(__file__).resolve().parents[1] / 'thin_walls.py')
    thin_walls = importlib.util.module_from_spec(spec); spec.loader.exec_module(thin_walls)
    found = thin_walls.check(model)
    if found['pieces'] > 1:
        found['warnings'].append(f"{found['pieces']} separate pieces, {found['looseFaces']} faces outside the largest: scraps beside the prop")
    return found


def chosen(references, name):
    """The one reference picture of `name` in a folder: `<name>.png`, or `<name>-s<seed>-b0.png` as `envkit reference`
    leaves it. Two of them (two seeds) are refused: which one is meant is said by a folder that holds one."""
    import re
    found = sorted(path for path in Path(references).glob(name + '*.png') if re.fullmatch(re.escape(name) + r'(-s\d+-b0)?\.png', path.name))
    crop = ' (a run folder holds the sheet crop beside its references: give the folder of chosen ones, references/selected)' if len(found) > 1 and any(path.name == name + '.png' for path in found) else ''
    require(len(found) == 1, f'One reference of {name} is wanted in {references}, found {len(found)}: ' + ', '.join(path.name for path in found) + crop)
    return found[0]


def wanted(text, triangles):
    """name[:triangles] as (name, triangles): a prop and the count it is cut to, `triangles` where none is given."""
    name, _, count = text.partition(':')
    require(name and (not count or count.isdigit()), 'A prop to make is name[:triangles]: ' + text)
    return name, int(count) if count else triangles


def run(client, local, jobs, references, output, run, *, seed=101, prefix='', fine=False, deadline=3600, keep_going=False, say=print):
    """Make several props one after another on the bound ComfyUI: jobs [(name, triangles)], each from its one reference
    in `references` (`chosen`) into `<output>/<prefix><name>-<run>`. A prop whose folder is there is kept and not made
    again, so a run that stopped is taken up by the same command; its line says where its record differs from what
    is asked now (`differs`: count, grid or seed), and its reference is not looked for. Each prop's line is said as it ends: its state, its
    folder and what its record warns of (`walls`, `cutOut`). A prop that fails stops the run unless `keep_going`;
    a busy server always does, since nothing after it would be submitted either. Returns the names not made."""
    import json
    require(re_label(run) and (not prefix or re_label(prefix.rstrip('-'))), 'A run and a prefix are lowercase letters, digits and hyphens: ' + f'{prefix!r} {run!r}')
    remesh = REMESH_FINE if fine else REMESH; missed = []
    # Everything a job would be refused for is asked before the first is sent: five minutes each is too long to find out in turn.
    twice = sorted({name for name, _ in jobs if [one for one, _ in jobs].count(name) > 1})
    require(jobs and not twice, 'Each prop is named once in a run: ' + ', '.join(twice))
    few = [f'{name}:{triangles}' for name, triangles in jobs if not 200 <= triangles <= 100000 or (fine and triangles < FINE_TRIANGLES)]
    require(not few, f'A prop is cut to 200-100000 triangles, and to {FINE_TRIANGLES} or more on the fine grid: ' + ', '.join(few))
    absent = [key for key in ('comfyInput', 'comfyOutput') if not local.get(key) or not Path(local[key]).is_dir()]
    require(not absent, 'The bindings name the ComfyUI input and output folders as they are on this machine; missing or no folder: ' + ', '.join(absent))
    folders = {name: Path(output) / f'{prefix}{name}-{run}' for name, _ in jobs}
    pictures = {name: chosen(references, name) for name, _ in jobs if not folders[name].exists()}  # every reference still needed, found before the first job is sent
    for name, triangles in jobs:
        folder = folders[name]
        if folder.exists():
            asked = {'triangles': triangles, 'remesh': remesh, 'seed': seed}; receipt = folder.parent / (folder.name + '.json')
            try:  # a record that cannot be read is said and the prop kept: it is the folder that says the prop is made
                made = json.loads(receipt.read_text(encoding='utf-8')) if receipt.is_file() else {}; unread = not isinstance(made, dict)
            except (OSError, ValueError):
                unread = True
            made = {} if unread else made
            differs = {key: [made[key], value] for key, value in asked.items() if key in made and made[key] != value}  # [as made, as asked]: kept all the same, and said
            say(json.dumps({'asset': name, 'state': 'kept', 'folder': str(folder), **({'differs': differs} if differs else {}),
                            **({'warnings': [f'{receipt.name} could not be read, so what the prop was made with is not known']} if unread else {})})); continue
        try:
            record = make(client, local, name, pictures[name], seed, triangles, folder, deadline=deadline, remesh=remesh)
        except Exception as failure:
            if not keep_going or 'ComfyUI is busy' in str(failure):
                raise
            missed.append(name); say(json.dumps({'asset': name, 'state': 'failed', 'error': str(failure)})); continue
        walls = record['walls']
        say(json.dumps({'asset': name, 'state': record['state'], 'folder': str(folder), 'triangles': triangles, 'remesh': remesh, 'faces': walls.get('faces'),
                        'pieces': walls.get('pieces'), 'warnings': walls.get('warnings', []) + record['cutOut'].get('warnings', [])}))
    return missed


def re_label(text):
    import re
    return bool(re.fullmatch('[a-z0-9][a-z0-9-]{0,31}', text))


def make(client, local, name, reference, seed, triangles, output, *, texture=2048, deadline=3600, remesh=REMESH):
    """Run one prop on the bound ComfyUI and copy its model and maps into a fresh `output` folder, named as a Meshy
    download is (`model.glb`, `texture_0_<map>.png`). A busy server is left alone.

    Every attempt leaves its own record beside the output and none is written over: `<output>.json` for the one that
    made the model, `<output>.failed-<token>.json` for one that did not. The first carries `walls`: what the cut did to
    the model's thin walls, with warnings to read before the prop is taken (they never fail the job), and `cutOut`: what
    the cut-out took from the reference (`matte`). A job that timed out may still be running on
    the server, and its record is what names it."""
    import json
    import shutil
    from tools.headkit import design
    output = Path(output); receipt = output.parent / (output.name + '.json')
    require(not output.exists() and not receipt.exists(), 'Fresh output folder required: ' + str(output))
    queue = client.request('/queue')
    require(not queue.get('queue_running') and not queue.get('queue_pending'), 'ComfyUI is busy; nothing submitted')
    token = uuid.uuid4().hex; prefix = f'{SUBFOLDER}/{token}'
    staged = Path(local['comfyInput']) / SUBFOLDER / token / 'reference.png'
    cut = {}; matte(reference, staged, report=cut)
    graph = compile_local(f'{SUBFOLDER}/{token}/reference.png', seed, triangles, prefix, texture=texture, remesh=remesh)
    record = {'asset': name, 'seed': seed, 'triangles': triangles, 'remesh': remesh, 'token': token, 'cutOut': cut, 'graph': graph}
    try:
        try:
            design.dispatch(client, graph, token, record, deadline=deadline, local=local)
        except urllib.error.HTTPError as error:  # the server's reason for refusing a graph is in the response body
            raise ValueError('ComfyUI refused the job: ' + error.read().decode('utf-8', 'replace')[:3000]) from error
        made = Path(local['comfyOutput']) / SUBFOLDER / token
        models = sorted(made.glob('model*.glb'))
        require(len(models) == 1, f'Expected one model, found {len(models)}')
        with fresh(output) as staging:  # a job missing a map leaves no half-filled output folder
            shutil.copyfile(models[0], staging / 'model.glb')
            for master in sorted(made.glob('master*.glb'))[:1]:
                shutil.copyfile(master, staging / 'master.glb')
            for kind in MAPS:
                images = sorted(made.glob(kind + '*.png'))
                require(len(images) == 1, f'Expected one {kind} map, found {len(images)}')
                shutil.copyfile(images[0], staging / f'texture_0_{kind}.png')
        try:  # the model is made and in its folder: a check that cannot read it is recorded, and does not unmake the job
            record['walls'] = walls(output / 'model.glb')
        except Exception as error:
            record['walls'] = {'error': str(error), 'warnings': ['The thin-wall check could not measure the model: ' + str(error)]}
        record['state'] = 'complete'
    except Exception as error:
        record.update(state='failed', error=str(error)); raise
    finally:
        output.parent.mkdir(parents=True, exist_ok=True)
        if record.get('state') != 'complete':
            receipt = output.parent / f'{output.name}.failed-{token}.json'
        with receipt.open('x', encoding='utf-8') as stream:  # never over a record already there
            stream.write(json.dumps(record, indent=1))
    return record
