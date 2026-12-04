"""PBR Phase 0: does a normal map draw correctly on a placeable that ships only as a compiled binary model?

Tile models are compiled by NeverBlender, which gives a mesh tangents only where its material is normal-mapped
(sources/README.md). 1,848 of srn_placeable's models are binaries with no source to compile again. This probe gives a
few of them, and an ASCII model as a control, a material with deliberately strong relief (tilekit's `upscale` route),
and photographs each prop in the client twice: once without the material files and once with them. The captures are
the evidence; they are judged by eye.

    python -m tools.pbr.tangent_probe OUTPUT --nwn-root GAME --model NAME [--model NAME ...] [--relief 6] [--night] [--run]

Bad tangents show when a light moves round a surface: the relief lights from the wrong side, or flips as the light
crosses. One sun cannot show that. `--night` photographs each prop at night by four lamps round it (front-left, front-right,
west and east), one lit at a time, so every prop is seen lit from four sides with and without its material.

Each model is read from srn_placeable with every pack file its name list mentions. OUTPUT must not exist.
"""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

PACK = 'srn_placeable'
NAME = re.compile(rb'([A-Za-z0-9_\-]{3,16})\x00')
SIZES = (64, 128, 256, 512, 1024)
LAMP_MODEL = 'plc_inv'                 # the stock invisible object, given a light of its own row
LAMP = {'colour': 6, 'at': [0.0, 0.0, 1.2]}  # the stock lamp post's light colour, at waist height
LAMPS = (('front-left', -1.5, -1.2), ('front-right', 1.5, -1.2), ('west', -1.8, 0.0), ('east', 1.8, 0.0))  # the front pair graze the faces the camera sees from opposite sides
SPACING = 14.0                         # metres between props at night, so one lamp lights one prop


def require(condition, message):
    if not condition:
        raise ValueError(message)


def table_rows(repo):
    """{model: row number} of srn_2da/placeables.2da, first row per model."""
    lines = (Path(repo) / 'srn_2da' / 'placeables.2da').read_text(encoding='latin-1').splitlines()
    column = lines[2].split().index('ModelName') + 1
    from tools.pbr.inventory import cells_of
    rows = {}
    for line in lines[3:]:
        fields = cells_of(line)
        if len(fields) > column and fields[column] != '****' and fields[0].isdigit():
            rows.setdefault(fields[column].lower(), int(fields[0]))
    return rows


def names_in(model_bytes):
    """Every resref-like name a model mentions: ASCII `bitmap`/`texture` lines and its supermodel, or a binary's
    null-ended strings."""
    if model_bytes[:4] == b'\0\0\0\0':
        return {raw.decode('ascii').lower() for raw in NAME.findall(model_bytes)}
    text = model_bytes.decode('latin-1')
    return ({name.lower() for name in re.findall(r'(?im)^\s*(?:bitmap|texture\d?|renderhint)\s+(\S+)', text)}
            | {name.lower() for name in re.findall(r'(?im)^\s*setsupermodel\s+\S+\s+(\S+)', text)})


def model_files(pack, model):
    """{file name: path} of the model and the pack files it names (textures, TXI, PLT, supermodel)."""
    files = {path.name.lower(): path for path in Path(pack).iterdir()}
    found = files.get(model + '.mdl')
    require(found is not None, f'{PACK} has no {model}.mdl')
    data = found.read_bytes()
    wanted = {model + '.mdl': found}
    for name in names_in(data) - {'null'}:  # the model's own name stays: many props draw a texture named like the model
        for kind in ('tga', 'dds', 'txi', 'plt', 'mdl'):  # no .mtr: the run without materials must have none
            if name + '.' + kind in files:
                wanted[name + '.' + kind] = files[name + '.' + kind]
    textures = sorted({file.rsplit('.', 1)[0] for file in wanted if file.endswith(('.tga', '.dds'))})
    return wanted, textures, data[:4] == b'\0\0\0\0'


def lamp_switch(tags, lit):
    """One line of script: every lamp of `tags` out, then `lit` on, and the area's lighting worked out again."""
    out = ''.join(f'SetPlaceableIllumination(GetObjectByTag("{tag}"),FALSE);' for tag in tags if tag != lit)
    return out + f'SetPlaceableIllumination(GetObjectByTag("{lit}"),TRUE);RecomputeStaticLighting(GetArea(pc));'


def night_scene(name, models):
    """(props, shots) of a night fixture: each model with four lamps round it, and a shot per lamp from the front."""
    props, tags = [], []
    for index, one in enumerate(models):
        props.append({'model': one['model'], 'appearance': one['row'], 'position': [30.0 + index * SPACING, 42.0], 'bearing': 3.1416})
    for index, one in enumerate(models):
        x = 30.0 + index * SPACING
        for side, dx, dy in LAMPS:
            tags.append(f'{name}_p{len(props)}')
            props.append({'model': LAMP_MODEL, 'light': LAMP, 'position': [x + dx, 42.0 + dy], 'bearing': 0.0, 'static': False})
    shots = []
    for index, one in enumerate(models):
        x = 30.0 + index * SPACING
        for number, (side, _, _) in enumerate(LAMPS):
            shots.append({'label': f'{one["model"]}-{side}', 'stand': [x, 42.0], 'facing': 90, 'distance': 5.0, 'pitch': 70, 'height': 1.0,
                          'run': lamp_switch(tags, tags[index * len(LAMPS) + number])})
    return props, shots


def compare(output, labels, keep=0.5):
    """Side-by-side crops of each shot, without the material on the left and with it on the right, the middle
    `keep` of each capture, as OUTPUT/cmp-<shot>.jpg. A shot missing on either side is listed as missing rather than
    ending the comparison."""
    from PIL import Image
    made = []
    for index, label in enumerate(labels):
        name = f'shot-{index:02d}-{label}.png'; halves = []; late = False; paths = []
        for key in ('off', 'on'):
            path = output / key / 'captures' / name
            if not path.is_file():  # prop_fixture keeps a shot taken after its hold as <shot>-late.png
                path = path.with_name(f'shot-{index:02d}-{label}-late.png'); late = True
            paths.append(path)
        if not all(path.is_file() for path in paths):
            made.append({'missing': label}); continue
        for path in paths:
            with Image.open(path) as picture:
                width, height = picture.size; w, h = int(width * keep), int(height * keep)
                halves.append(picture.convert('RGB').crop(((width - w) // 2, (height - h) // 2, (width + w) // 2, (height + h) // 2)))
        joined = Image.new('RGB', (halves[0].width * 2 + 8, halves[0].height)); joined.paste(halves[0], (0, 0)); joined.paste(halves[1], (halves[0].width + 8, 0))
        target = output / f'cmp-shot-{index:02d}-{label}{"-late" if late else ""}.jpg'; joined.save(target, quality=90); made.append(target.name)
    return made


def material_files(folder, texture):
    """The file names in `folder` of a built material for `texture`: its `.mtr` and every picture it names, read from
    the material itself, so a material whose maps carry another `stem` (a name too long for its map suffixes) brings
    them along (review of PR 211). A name the material gives that the folder lacks is refused."""
    from tools.pbr.check import material_textures
    folder = Path(folder); held = {path.name.lower(): path.name for path in folder.iterdir()}
    named = material_textures((folder / f'{texture}.mtr').read_text(encoding='latin-1'))
    files = [held[f'{texture}.mtr']]
    for name in sorted(set(named.values())):
        found = [held[name + kind] for kind in ('.dds', '.tga', '.txi') if name + kind in held]
        require(found or name == texture, f'{folder / (texture + ".mtr")} names {name}, which {folder} does not hold')
        files += found
    return files


def fitted(side):
    return max([size for size in SIZES if size <= max(side, 64)] or [64])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('output')
    parser.add_argument('--nwn-root', required=True)
    parser.add_argument('--model', action='append', required=True)
    parser.add_argument('--relief', type=float, default=6.0)
    parser.add_argument('--materials', type=Path, help='materials built already (`tilekit material`): used for the textures they cover instead of a test material')
    parser.add_argument('--night', action='store_true', help='at night, each prop lit by four lamps in turn')
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--wait', type=float, default=1800.0, help='seconds to wait for another client to close')
    args = parser.parse_args(argv)
    from tools import shared_tools
    from tools.envkit import prop_fixture
    from tools.tilekit import material

    repo = Path(__file__).resolve().parents[2]
    output = Path(args.output).resolve()
    require(not output.exists(), f'OUTPUT must be a new folder: {output}')
    rows = table_rows(repo)
    plain, maps = output / 'resources-off', output / 'resources-on'
    plain.mkdir(parents=True); maps.mkdir()
    crunch = shared_tools.resolve_tool('crunch', repo)['path']
    record = {'models': []}
    for model in args.model:
        model = model.lower()
        require(model in rows, f'{model} is not listed in placeables.2da')
        wanted, textures, binary = model_files(repo / PACK, model)
        require(textures, f'{model} names no texture its pack holds')
        for name, path in wanted.items():
            shutil.copyfile(path, plain / name)
            shutil.copyfile(path, maps / name)
        made_for = []
        for texture in textures:
            import numpy as np
            if args.materials and (args.materials / f'{texture}.mtr').is_file():
                written = material_files(args.materials, texture)
                for name in written:
                    shutil.copyfile(args.materials / name, maps / name)
                if (maps / f'{texture}.tga').exists() and (maps / f'{texture}.dds').exists():
                    (maps / f'{texture}.tga').unlink()
                made_for.append({'texture': texture, 'built': str(args.materials), 'written': written})
                continue
            old = np.asarray(material.current(repo, texture, packs=(PACK,)).convert('RGBA'))
            height, width = old.shape[:2]
            made = material.make(old, {'route': 'upscale', 'size': [fitted(width), fitted(height)], 'relief': args.relief, 'roughness': 0.45})
            written = material.write(texture, made, maps, crunch, stem=texture.replace('-', '_')[:material.STEM])
            for kind in ('tga', 'dds'):
                stale = maps / f'{texture}.{kind}'
                if kind == 'tga' and stale.exists() and (maps / f'{texture}.dds').exists():
                    stale.unlink()   # the written DDS is the colour map; a TGA beside it would win
            made_for.append({'texture': texture, 'size': [width, height], 'written': written})
        record['models'].append({'model': model, 'row': rows[model], 'binary': binary, 'textures': made_for})
    props, shots = [], []
    for index, one in enumerate(record['models'] if not args.night else ()):
        x = 34.0 + index * 6.0
        props.append({'model': one['model'], 'appearance': one['row'], 'position': [x, 42.0], 'bearing': 3.1416})
        for facing, label in ((90, 'front'), (35, 'side')):
            shots.append({'label': f'{one["model"]}-{label}', 'stand': [x, 42.0], 'facing': facing, 'distance': 6.0, 'pitch': 68, 'height': 1.0})
    table = repo / 'srn_2da' / 'placeables.2da'
    record['fixtures'] = {}; record['night'] = args.night
    for key, resources in (('off', plain), ('on', maps)):
        if args.night:
            props, shots = night_scene('pbrtan' + key, record['models'])
        fixture = prop_fixture.build('pbrtan' + key, resources, props, shots, output / key, args.nwn_root, table, night=args.night)
        record['fixtures'][key] = fixture
        if args.run:
            from tools.armorkit import client
            client.wait_free(args.wait)
            evidence = prop_fixture.run(args.nwn_root, fixture, output / key / 'captures', late_ok=True, extra_settings=(
                '[graphics.framelimiter]\nenabled = true\n[graphics.framelimiter.foreground]\ntarget-fps = 30\n'
                '[graphics.framelimiter.background]\ntarget-fps = 30\n[graphics.framelimiter.non-interactive]\ntarget-fps = 30\n'))
            record['fixtures'][key]['evidence'] = evidence
    (output / 'probe.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')  # before comparing: the runs' records survive it
    if args.run:
        record['compared'] = compare(output, [shot['label'] for shot in shots])
        (output / 'probe.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(record['models'], indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
