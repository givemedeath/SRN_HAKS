"""PBR Phase 0: does a normal map draw correctly on a placeable that ships only as a compiled binary model?

Tile models are compiled by NeverBlender, which gives a mesh tangents only where its material is normal-mapped
(sources/README.md). 1,848 of srn_placeable's models are binaries with no source to compile again. This probe gives a
few of them, and an ASCII model as a control, a material with deliberately strong relief (tilekit's `upscale` route),
and photographs each prop in the client twice: once without the material files and once with them. The captures are
the evidence; they are judged by eye.

    python -m tools.pbr.tangent_probe OUTPUT --nwn-root GAME --model NAME [--model NAME ...] [--relief 6] [--run]

Each model is read from srn_placeable with every pack file its name list mentions. OUTPUT must not exist.
"""
import argparse
import json
import re
import shlex
import shutil
import sys
from pathlib import Path

PACK = 'srn_placeable'
NAME = re.compile(rb'([A-Za-z0-9_\-]{3,16})\x00')
SIZES = (64, 128, 256, 512, 1024)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def table_rows(repo):
    """{model: row number} of srn_2da/placeables.2da, first row per model."""
    lines = (Path(repo) / 'srn_2da' / 'placeables.2da').read_text(encoding='latin-1').splitlines()
    column = lines[2].split().index('ModelName') + 1
    rows = {}
    for line in lines[3:]:
        try:
            fields = shlex.split(line)
        except ValueError:
            continue
        if len(fields) > column and fields[column] != '****':
            rows.setdefault(fields[column].lower(), int(fields[0]))
    return rows


def names_in(model_bytes):
    """Every resref-like name a model mentions: ASCII `bitmap`/`texture` lines, or a binary's null-ended strings."""
    if model_bytes[:4] == b'\0\0\0\0':
        return {raw.decode('ascii').lower() for raw in NAME.findall(model_bytes)}
    text = model_bytes.decode('latin-1')
    return {name.lower() for name in re.findall(r'(?im)^\s*(?:bitmap|texture\d?|renderhint)\s+(\S+)', text)}


def model_files(pack, model):
    """{file name: path} of the model and the pack files it names (textures, TXI, PLT, supermodel)."""
    files = {path.name.lower(): path for path in Path(pack).iterdir()}
    found = files.get(model + '.mdl')
    require(found is not None, f'{PACK} has no {model}.mdl')
    data = found.read_bytes()
    wanted = {model + '.mdl': found}
    for name in names_in(data) - {'null', model}:
        for kind in ('tga', 'dds', 'txi', 'plt', 'mdl', 'mtr'):
            if name + '.' + kind in files:
                wanted[name + '.' + kind] = files[name + '.' + kind]
    textures = sorted({file.rsplit('.', 1)[0] for file in wanted if file.endswith(('.tga', '.dds'))})
    return wanted, textures, data[:4] == b'\0\0\0\0'


def fitted(side):
    return max([size for size in SIZES if size <= max(side, 64)] or [64])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('output')
    parser.add_argument('--nwn-root', required=True)
    parser.add_argument('--model', action='append', required=True)
    parser.add_argument('--relief', type=float, default=6.0)
    parser.add_argument('--materials', type=Path, help='materials built already (`tilekit material`): used for the textures they cover instead of a test material')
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
                written = [path.name for path in sorted(args.materials.iterdir()) if path.name.lower() == f'{texture}.mtr'
                           or re.fullmatch(re.escape(texture) + r'(_[nsri])?\.dds', path.name.lower())]
                for name in written:
                    shutil.copyfile(args.materials / name, maps / name)
                if (maps / f'{texture}.tga').exists() and (maps / f'{texture}.dds').exists():
                    (maps / f'{texture}.tga').unlink()
                made_for.append({'texture': texture, 'built': str(args.materials), 'written': written})
                continue
            old = np.asarray(material.current(repo, texture, packs=(PACK,)).convert('RGBA'))
            height, width = old.shape[:2]
            made = material.make(old, {'route': 'upscale', 'size': [fitted(width), fitted(height)], 'relief': args.relief, 'roughness': 0.45})
            written = material.write(texture, made, maps, crunch)
            for kind in ('tga', 'dds'):
                stale = maps / f'{texture}.{kind}'
                if kind == 'tga' and stale.exists() and (maps / f'{texture}.dds').exists():
                    stale.unlink()   # the written DDS is the colour map; a TGA beside it would win
            made_for.append({'texture': texture, 'size': [width, height], 'written': written})
        record['models'].append({'model': model, 'row': rows[model], 'binary': binary, 'textures': made_for})
    props, shots = [], []
    for index, one in enumerate(record['models']):
        x = 34.0 + index * 6.0
        props.append({'model': one['model'], 'appearance': one['row'], 'position': [x, 42.0], 'bearing': 3.1416})
        for facing, label in ((90, 'front'), (35, 'side')):
            shots.append({'label': f'{one["model"]}-{label}', 'stand': [x, 42.0], 'facing': facing, 'distance': 6.0, 'pitch': 68, 'height': 1.0})
    table = repo / 'srn_2da' / 'placeables.2da'
    record['fixtures'] = {}
    for key, resources in (('off', plain), ('on', maps)):
        fixture = prop_fixture.build('pbrtan' + key, resources, props, shots, output / key, args.nwn_root, table)
        record['fixtures'][key] = fixture
        if args.run:
            from tools.armorkit import client
            client.wait_free(args.wait)
            evidence = prop_fixture.run(args.nwn_root, fixture, output / key / 'captures', late_ok=True, extra_settings=(
                '[graphics.framelimiter]\nenabled = true\n[graphics.framelimiter.foreground]\ntarget-fps = 30\n'
                '[graphics.framelimiter.background]\ntarget-fps = 30\n[graphics.framelimiter.non-interactive]\ntarget-fps = 30\n'))
            record['fixtures'][key]['evidence'] = evidence
    (output / 'probe.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(record['models'], indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
