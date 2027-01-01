"""Command line for envkit, in the order a set goes through it. `props` lists the props of every onboarded sheet by
type and refuses a duplicate nobody declared; `crops` writes every crop of a set for a look and `reference` redraws
assets on the bound ComfyUI; `meshy` makes paid models under the ledger's cap; `game` converts
generated models to compiled placeables, `placeables` puts them in the pack and the table and `blueprints` gives
them blueprints a builder can paint; `tiles` builds a model as a tile group and `install` puts that group in the shared
pack and its tilesets. Whatever is added to the table or a tileset is entered in the additions catalog, which
repository verification (tools/Test-Repository.ps1) checks against the packs.

A whole sheet is run with the commands beside those (docs/envkit/sheet-runbook.md): `contact` shows a reference run
against its crops, `sheet` sends a sheet's plan through Meshy and collects it, `view` draws a model square on with a
grid to read a game set's boxes from, `check` looks at props, lights, a tile group and doors in the game client, and
`toolset` prepares and reads back a Toolset check of tile groups.

Two commands stand beside a sheet's run. `onboard` brings a new concept sheet into the kit and reviews the sets
against each other: boxes proposed on the sheet, set files written from a spec, pictures of the boxes, the reused
props and the props of a type, a mechanical audit, and the decisions of a review applied. `study` reads the stock
tiles of a tileset, for a question about how the engine wants a tile made. `smears` tells where a generated model's
picture is smudged or printed through, from what stood in front of each surface in its references."""
import argparse
import json
import math
import re
import sys
from pathlib import Path

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = 'tools.envkit'

from . import additions, fresh, local, reference, relight, require

CATALOG = 'docs/additions/catalog.json'  # catalog.PATH, said here so that asking for help imports nothing
MESHY_NEEDS = {'init': ('cap',), 'cap': ('cap', 'reason'), 'prop': ('key', 'image', 'triangles', 'work'), 'text': ('key', 'prompt', 'triangles', 'work'), 'building': ('key', 'image', 'work'),
               'remesh': ('key', 'source', 'triangles', 'work'), 'wait': ('key', 'work'), 'download': ('key', 'work', 'bank'),
               'master': ('key', 'work', 'bank')}


def _generated(root, model):
    """(folder, maps) of a generated model, as a Meshy download or a local job leaves it under the output root."""
    source = Path(root) / model['source']
    return source, {key: source / f'texture_0_{key}.png' for key in local.MAPS}


def _cut_as_built(name, source, maps):
    """Refuse a generated model whose colour picture is see-through in places unless its build says it was cut so.

    The converter keeps a picture's own see-through texels (`convert.open_texels`): a prop of boxes brings the gaps
    between its bars that way and its record states it (`built.json`, `open`). A generator's picture with an alpha
    channel states nothing, and would ship with holes where before its alpha was dropped (review, 2026-12-17)."""
    from PIL import Image
    from . import convert
    picture = maps.get('base_color')
    if picture is None or not Path(picture).is_file():
        return
    try:
        with Image.open(picture) as image:
            cut = convert.open_texels(image) is not None
    except OSError:  # no picture a reader knows: the converter says so itself
        return
    record = Path(source) / 'built.json'
    said = record.is_file() and bool(json.loads(record.read_text(encoding='utf-8')).get('open'))
    require(not cut or said, f'{name}: its colour picture ({picture}) is see-through in places and its build record does not say it was cut (built.json `open`, '
            'as `envkit built` leaves it for a prop of boxes with gaps cut out of its drawing). Flatten the picture, or build the prop with its gaps cut')


def _crunch():
    from tools import shared_tools
    return shared_tools.resolve_tool('crunch', Path(__file__).resolve().parents[2])['path']


def command_crops(args):
    data = reference.load_set(args.set); sheet = reference.resolve_sheet(args.sheets, data['sheet'])
    # A cut is shown as it will be redrawn where the chosen references are given, else by its box on the sheet.
    rows = {name: str(reference.source(data, name, sheet, args.selected, Path(args.output) / f'{name}.png') if args.selected
                      else reference.crop(sheet, asset['box'], Path(args.output) / f'{name}.png'))
            for name, asset in data['assets'].items() if (name in args.asset if args.asset else 'same' not in asset and reference.SKIP not in asset)}
    print(json.dumps(rows, indent=1))


def command_props(args):
    """The props of every onboarded sheet by type; fails when a type is shared without saying same, variant or skip."""
    found = reference.register(args.sets)
    for kind, rows in found['types'].items():
        print(kind + ': ' + ' '.join(rows['original'] + ['variant ' + key for key in rows['variant']] + ['same ' + key for key in rows['same']] + ['skip ' + key for key in rows[reference.SKIP]]))
    print(f"{found['make']} to make, {found['built']} built in code, {found['reuse']} reused, {found[reference.SKIP]} not made")


def command_reference(args):
    from tools.headkit.comfy import Client
    data = reference.load_set(args.set); sheet = reference.resolve_sheet(args.sheets, data['sheet'])
    names = reference.named(data, args.asset, getattr(args, 'same', False))  # a same is not made, unless it is asked for by --same
    for name in names:
        asset = data['assets'][name]
        taken = asset.get('cut') or asset.get('turn')  # a view drawn from another's chosen reference
        require(not taken or args.selected, f'{name} is drawn from the chosen reference of {(taken or {}).get("from")}: give --selected')
    output = Path(args.output); missed = []
    # A drawn asset is taken as it is (`reference.as_drawn`): only a run that redraws one needs the shared ComfyUI.
    redrawn = any(not data['assets'][name].get('drawn') for name in names)
    require(not redrawn or args.bindings, 'Redrawing a reference needs --bindings, the local JSON of the shared ComfyUI')
    local, client = (json.loads(Path(args.bindings).read_text(encoding='utf-8')), Client(args.url)) if redrawn else (None, None)
    for name in names:
        # Each job waits for the shared ComfyUI (`reference.make`). With --keep-going an asset that fails is said and
        # passed over, so that one long busy spell or lost poll does not stop the rest, and the run fails at the end;
        # without it the first failure stops the run.
        asset = data['assets'][name]
        try:
            source = reference.source(data, name, sheet, args.selected, output / 'crops' / f'{name}.png')
            if asset.get('drawn'):
                result = reference.as_drawn(name, source, args.seed, output)
            else:
                text = reference.prompt(asset['kind'], asset['subject'], asset.get('notes', ''), asset.get('unbranded', False), reference.turned(asset), asset.get('slab', True))
                result = reference.make(client, local, args.bindings, name, text, source, args.seed, output, deadline=args.deadline)
        except Exception as failure:
            if not args.keep_going:
                raise
            missed.append(name); print(json.dumps({'asset': name, 'state': 'failed', 'error': str(failure)}), flush=True)
            continue
        print(json.dumps({'asset': name, 'state': result['state'], 'outputs': result['outputs'],
                          'elapsedSeconds': result['elapsedSeconds']}), flush=True)
    require(not missed, f'{len(missed)} of {len(names)} assets were not made: ' + ', '.join(missed))


def command_enlarge(args):
    """The chosen references of a sheet at Meshy's size: references/selected is read, references/sent is written."""
    from tools.headkit.comfy import Client
    # A reference large enough already is only copied: the shared ComfyUI is needed where one is doubled (`reference.enlarge`).
    local, client = (json.loads(Path(args.bindings).read_text(encoding='utf-8')), Client(args.url)) if args.bindings else (None, None)
    root = Path(args.root) / 'references'
    told = reference.enlarge(client, local, args.bindings, root / 'selected', root / 'sent', deadline=args.deadline)
    print(json.dumps({state: sum(one == state for one in told.values()) for state in ('enlarged', 'copied', 'kept')}))


def _retouching(model):
    """What a game set says of turning a model and retouching its colour, as `convert.shape` takes it."""
    from . import convert
    return {key: model[key] for key in convert.RETOUCHING if key in model}


def command_game(args):
    """Convert generated models to compiled game placeables, as the game set states them."""
    from . import convert
    models = convert.load_models(args.models); output = Path(args.output)
    unknown = [name for name in args.model if name not in models]
    require(not unknown, 'Unknown models: ' + ', '.join(unknown))
    crunch = _crunch()
    for name in args.model or list(models):
        model = models[name]; source, maps = _generated(args.root, model); _cut_as_built(name, source, maps)
        # A model that shows another's pictures (`skin`) is held to it here, and so is one whose pictures others show:
        # pictures that differ would ship as the other's, whichever of the two is converted (review, 2026-12-08).
        for partner in [model['skin']] if 'skin' in model else [one for one, said in models.items() if said.get('skin') == name]:
            theirs = _generated(args.root, models[partner])[1]; built = all(path.is_file() for path in theirs.values())
            require(built or 'skin' not in model, f'{name} shows the pictures of {partner} (skin), which is not built under {args.root}: build it first')
            require(not built or convert.same_pictures(maps, theirs), f'{name} and {partner} show one set of pictures (skin) and their own differ: '
                    'build both from one picture and convert both, or take the key out')
        with fresh(output / name) as folder:  # a model that fails leaves nothing in the way of the next attempt
            report = convert.placeable(name, source / 'model.glb', maps, folder / 'source', crunch, height=model['height'],
                                       colour=model.get('colour', 1024), sign_tilt=model.get('signTilt'), lit=model.get('lit'), halo=model.get('halo'),
                                       lift=model.get('lift', 0.0), light=(model.get('placeable') or {}).get('light'), fire=model.get('fire'),
                                       underfoot=model.get('underfoot', False), walk_under=model.get('walkUnder', False), shared=model.get('skin'), blocks=model.get('blocks'), pages=model.get('pages'), **_retouching(model))
            report['compiled'] = {path.name: path.stat().st_size for path in convert.compile_placeable(folder / 'source' / f'{name}.mdl', folder / 'compiled')}
            if model.get('blocks'):  # told here and not by the converter, whose every change asks for the tile groups to be built again
                from . import relight
                left = relight.open_faces((folder / 'source' / f'{name}.mdl').read_text(encoding='cp1252'), name, model['blocks']); report.update({'openFaces': left} if left else {})
            report['set'] = convert.stated(model)  # what was converted: `envkit placeables` refuses a set entry changed since
            (folder / 'report.json').write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8')
        print(json.dumps(report), flush=True)
        for note in convert.blank_notes(name, report['blankPanels']):  # beside the report, which stays the only thing on standard output
            print('note: ' + note, file=sys.stderr, flush=True)
        if 'openFaces' in report:
            x0, y0, x1, y1 = report['openFaces']
            print(f'note: part of {name} stands outside its blocks, within x {x0} to {x1} and y {y0} to {y1}: one walks into it there. State blocks that hold it, unless it is walked through (a curtain, a raised flap)', file=sys.stderr, flush=True)
        if 'blocksLow' in report and 'underfoot' not in model:  # a set that states it either way has decided
            print(f'note: {name} is a slab {report["blocksLow"]} metres high and a block to walk round: state "underfoot": true if it is walked across, false if it is meant to block', file=sys.stderr, flush=True)


def _ground_colour(pack, texture):
    """The mean colour (0-1) of a ground texture in a pack, for the area map; mid grey where it cannot be read."""
    from PIL import Image
    for path in (Path(pack) / f'{texture}.tga', Path(pack) / f'{texture}.dds'):
        try:
            with Image.open(path) as image:
                return [value / 255 for value in image.convert('RGB').resize((1, 1), Image.BOX).getpixel((0, 0))]
        except (OSError, ValueError):
            continue
    return [0.4, 0.4, 0.4]


def command_tiles(args):
    """Build a model's tile group: tile models (compiled), walkmeshes, area-map pictures and the shared material and maps."""
    import numpy as np
    from PIL import Image
    from . import convert, meshy, tile
    models = convert.load_models(args.models)
    require(args.model in models and models[args.model].get('tiles'), 'The game set gives this model no tiles: ' + args.model)
    model = models[args.model]; tiles = model['tiles']
    # What it is built from and what builds it, as they are now: taken at the end of a build of minutes, an edit made
    # meanwhile would be told as what built it. `envkit install` refuses a build of another set or converter than the checkout's.
    said = {'set': additions.built_from(models, args.model), 'converter': additions.converter()}

    def shaped(name):
        """A model of the set as finished, its maps and its picture for the area map (as retouched, which `skin` still has to write)."""
        one = models[name]; source, maps = _generated(args.root, one); _cut_as_built(name, source, maps)
        made = convert.shape(source / 'model.glb', maps, height=one['height'], colour=convert.page_colour(one.get('colour', 1024), one.get('pages')), sign_tilt=one.get('signTilt'),
                             lit=one.get('lit'), halo=one.get('halo'), lift=one.get('lift', 0.0), sight=False, **_retouching(one))
        if made['colour'] is not None:
            colour = np.asarray(made['colour'].convert('RGB').resize((512, 512)), float) / 255
        else:
            with Image.open(maps['base_color']) as image:
                colour = np.asarray(image.convert('RGB').resize((512, 512)), float) / 255
        return made, maps, colour
    with fresh(Path(args.output) / args.model) as folder:  # a group that is refused leaves nothing in the way of the next attempt
        made, maps, colour = shaped(args.model); textures = convert.part_textures(args.model, tiles.get('parts', [])); placed, crunch = [], _crunch()
        counts = {args.model: len(made['faces'])}; shapes = {}
        for name in textures:  # each model placed in the group, shaped once; the building is counted before anything is written
            shapes[name] = shaped(name); counts[name] = len(shapes[name][0]['faces']); shapes[name][0]['underfoot'] = models[name].get('underfoot', False)
        built = convert.building_triangles(models, args.model, counts)
        require(built <= meshy.BUILDING_TRIANGLES, f'The building of {args.model} is {built} triangles, its own and those of the models placed in it that are '
                f'no placeables: more than the building budget of {meshy.BUILDING_TRIANGLES}; remesh its pieces lower')
        report_blank = convert.blank_panels_of({args.model: (made, maps), **{name: one[:2] for name, one in shapes.items()}}, models)
        # A picture cut into several files (`convert.paged`): the group is then the first page's faces with the other pages' beside it, as the models placed in it are.
        drawn = lambda texture, one, own, shade: [(name, page, its, shade if page is one else np.asarray(its['base_color'].resize((512, 512)), float) / 255)
                                                  for name, page, its in (convert.paged(texture, one, own, model['pages']) if model.get('pages') else [(texture, one, own)])]
        (_, whole, own, shade), *pages = drawn(args.model, made, maps, colour); files = convert.skin(args.model, own, folder / 'shared', crunch, whole, colour=model.get('colour', 1024))
        for texture, page, its, page_shade in pages:
            files += convert.skin(texture, its, folder / 'shared', crunch, page, colour=model.get('colour', 1024)); placed.append((texture, page, page_shade))
        for name, texture in textures.items():  # each model placed in the group, once for its pictures, then where it stands
            part, part_maps, part_colour = shapes[name]
            files += convert.skin(texture, part_maps, folder / 'shared', crunch, part, colour=models[name].get('colour', 1024))
            placed += [(texture, convert.place(part, stand['at'], stand.get('turn', 0)), part_colour) for stand in tiles['parts'] if stand['model'] == name]
        report = tile.group(args.model, whole, folder / 'source', ground=tiles['ground'], colour=shade, fade=tiles.get('fade'), door=tiles.get('door'), nodes=tiles.get('nodes'), lamps=tiles.get('lamps', ()), least=tiles.get('least', (1, 1)),
                            ground_colour=_ground_colour(Path(args.repo) / args.pack, tiles['ground']),
                            parts=placed)  # a model placed twice is joined there into one model of the group
        compiled = tile.compile_tiles([folder / 'source' / f'{one["model"]}.mdl' for one in report['tiles']], folder / 'compiled')
        report['parts'] = textures; report['buildingTriangles'] = built; report.update({'pages': [texture for texture, *_ in pages]} if pages else {})
        # The fences built on to the group are drawn by the same tiles and are no part of that count.
        report['fenceTriangles'] = sum(len(one['wire']['faces']) for one in [made, *[one for _, one, _ in placed]] if one.get('wire'))
        report['notes'] += convert.fence_notes(args.model, built, report['fenceTriangles'], meshy.BUILDING_TRIANGLES)
        # A stray face across a window hides what was modelled behind it and is passed over in a view of the whole front.
        report['veils'] = {name: found for name, one in {args.model: made, **{name: shapes[name][0] for name in textures}}.items() if (found := convert.veils(one['vertices'], one['faces']))}
        report['notes'] += [f'{name}: a face of {one["m2"]} m² at {one["at"]} lies over fine detail ({round(one["covers"] * 100)}% of it): look at it close up '
                            f'with `view --eye`; a stray face over an opening takes `clear`' for name, found in report['veils'].items() for one in found]
        report['blankPanels'] = report_blank
        every = {args.model: made, **{name: shapes[name][0] for name in textures}}
        report['relaid'] = {name: len(one['relaid']) for name, one in every.items() if one.get('relaid')}
        report['notes'] += [f'{name}: a face of {face["m2"]} m² at {face["at"]} shows its picture drawn out, and no sound surface of its plane was found to draw it with: '
                            'look at it close up with `view --eye`' for name, one in every.items() for face in one.get('drawnOut') or []]
        report['notes'] += [note for name, found in report['blankPanels'].items() for note in convert.blank_notes(name, found)]
        report.update({'name': args.model, 'compiled': {path.name: path.stat().st_size for path in compiled}, 'textures': {path.name: path.stat().st_size for path in files}})
        report.update(said)
        report['notes'] += convert.oversize_notes(report['textures'])
        (folder / 'report.json').write_text(json.dumps(report, indent=1) + chr(10), encoding='utf-8')
    print(json.dumps(report), flush=True)
    for note in report['notes']:  # beside the report, which stays the only thing on standard output
        print('note: ' + note, file=sys.stderr, flush=True)


def command_track(args):
    from . import track
    print(json.dumps(track.build(Path(args.output), args.seed, args.piece)))


def command_local(args):
    """Props of a sheet made on the shared ComfyUI instead of through Meshy (`local.run`)."""
    from tools.headkit.comfy import Client
    from . import local
    data = reference.load_set(args.set); jobs = [local.wanted(text, args.triangles) for text in args.asset]
    names = reference.named(data, [name for name, _ in jobs], args.same)  # a same is not made, unless it is asked for by --same
    other = [name for name in names if data['assets'][name]['kind'] != 'prop']
    require(not other, 'Only props are made locally: ' + ', '.join(other))
    bound = json.loads(Path(args.bindings).read_text(encoding='utf-8'))
    missed = local.run(Client(args.url), bound, jobs, args.references, args.output, args.attempt, seed=args.seed, prefix=args.prefix, fine=args.fine,
                       deadline=args.deadline, keep_going=args.keep_going, say=lambda line: print(line, flush=True))
    require(not missed, f'{len(missed)} of {len(jobs)} props were not made: ' + ', '.join(missed))


def command_bar(args):
    from . import bar
    pieces = args.piece or bar.PIECES + bar.SHELF_PIECES; folders = {piece: Path(args.output) / f'{args.style}-{piece.lower()}-s{args.seed}' for piece in pieces}
    # Every piece is checked before any is built: a run refused part way left the pieces before it, which then refused the corrected run.
    require(args.style in bar.STYLES, 'A style of bar is one of ' + ', '.join(bar.STYLES) + ': ' + str(args.style))
    unknown = [piece for piece in pieces if piece not in bar.PIECES + bar.SHELF_PIECES]
    require(not unknown, 'A piece of bar is one of ' + ', '.join(bar.PIECES + bar.SHELF_PIECES) + ': ' + ', '.join(unknown))
    require(len(folders) == len(pieces), 'A piece is named once: ' + ', '.join(pieces))
    there = [str(folder) for folder in folders.values() if folder.exists()]
    require(not there, 'A fresh folder is required for each piece; these are there: ' + ', '.join(there))
    for piece, folder in folders.items():
        record = bar.build(folder, piece, args.style, args.seed)
        print(json.dumps({key: record[key] for key in ('piece', 'style', 'seed', 'box', 'joints', 'triangles', 'lit', 'blocks')}), flush=True)


def command_fittings(args):
    from . import fittings
    pieces = args.piece or list(fittings.PIECES); folders = {piece: Path(args.output) / f'{piece.lower()}-s{args.seed}' for piece in pieces}
    unknown = [piece for piece in pieces if piece not in fittings.PIECES]
    require(not unknown, 'A fitting is one of ' + ', '.join(fittings.PIECES) + ': ' + ', '.join(unknown))
    require(len(folders) == len(pieces), 'A piece is named once: ' + ', '.join(pieces))
    there = [str(folder) for folder in folders.values() if folder.exists()]
    require(not there, 'A fresh folder is required for each piece; these are there: ' + ', '.join(there))
    for piece, folder in folders.items():
        record = fittings.build(folder, piece, args.seed)
        print(json.dumps({key: record[key] for key in ('piece', 'seed', 'box', 'triangles', 'lit', 'blocks')}), flush=True)


def _version(target):
    require(not target.exists(), f'{target} is there already. A version of a drawing is never written over: give it another name')
    return target


def command_cut(args):
    """Cut the white gaps out of a drawing, into a new picture beside it (`drawing.cut`)."""
    import hashlib
    from PIL import Image
    from . import drawing
    source = Path(args.picture); require(source.is_file(), f'No picture at {source}'); kind = 'dark' if args.dark else 'open'
    target = _version(source.with_name(args.name or drawing.new_name(source.name, kind)))
    require(target.suffix.lower() == '.png', f'The new picture is a PNG, as the drawing is: {target.name}')  # another format loses the see-through gaps, or blurs a dark one
    regions = [[float(value) for value in region.split(',')] for region in args.region]
    with Image.open(source) as image:
        made, told = drawing.cut(image, kind, regions or None, args.least)
    require(told['pieces'], f'{source.name} has no gap of {args.least} texels or more where it was looked at ({told["dropped"]} smaller): nothing is written')
    made.save(target)
    print(json.dumps({'from': source.name, 'made': target.name, 'kind': kind, **told, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()}))


def command_lengthen(args):
    """Draw a prop of boxes out downwards between bands of its outline, into new pictures beside its drawings, and tell
    the built set's new size and box fronts, and the new corners of an elevation that states them (`drawing.lengthen`,
    `drawing.lengthened`, `drawing.lengthened_corners`). The set is not written."""
    import hashlib
    from PIL import Image
    from . import drawing
    props = json.loads(Path(args.set).read_text(encoding='utf-8'))['props']; require(args.prop in props, f'Not in the set: {args.prop}'); spec = props[args.prop]
    require(isinstance(spec, dict) and spec.get('shape') == 'blocks', f'{args.prop} is no prop of boxes')
    bands = [[float(value) for value in band.split(',')] for band in args.band]; told = drawing.lengthened(spec, bands, args.height)
    faces = {key: spec[key] for key in ('front', 'side', 'rear') if isinstance(spec.get(key), dict)}  # the top is seen from above
    names = list(dict.fromkeys(face['reference'] for face in faces.values()))
    # An elevation that states its corners is drawn out between them, and they are told anew: the picture's height
    # changes, so the old shares would name other rows of it (review of PR 275, 2026-12-17).
    stated = {name: [face.get('corners') for face in faces.values() if face['reference'] == name] for name in names}
    split = sorted(name for name, each in stated.items() if any(one != each[0] for one in each))
    require(not split, 'Shown by elevations that state different corners, so there is no one outline to draw out: ' + ', '.join(split))
    # Two versions of one drawing (`door-open.png` for the front, `door-filled.png` for the rear) would be named alike,
    # and the second written over the first with both checks passed (review of PR 275, 2026-12-17).
    named = {}
    for name in names:
        named.setdefault(drawing.new_name(name, args.suffix), []).append(name)
    alike = sorted(' and '.join(each) for each in named.values() if len(each) > 1)
    require(not alike, f'These would both be written as one picture, <drawing>-{args.suffix}.png: ' + '; '.join(alike) + '. Lengthen a prop whose elevations show versions of one drawing from pictures named apart')
    folder = Path(args.references); targets = {name: _version(folder / drawing.new_name(name, args.suffix)) for name in names}
    missing = [name for name in names if not (folder / name).is_file()]; require(not missing, 'No picture: ' + ', '.join(missing))
    made, heights = {}, {}
    for name in names:  # every picture before any is written: one with corners that cannot be drawn out refuses them all
        with Image.open(folder / name) as image:
            made[name] = drawing.lengthen(image, bands, told['grow'], stated[name][0]); heights[name] = (image.height, made[name].height)
    for name, target in targets.items():
        made[name].save(target)
    corners = {key: drawing.lengthened_corners(face['corners'], *heights[face['reference']]) for key, face in faces.items() if 'corners' in face}
    print(json.dumps({'prop': args.prop, **told, **({'corners': corners} if corners else {}),
                      'pictures': {name: {'made': target.name, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()} for name, target in targets.items()}}, indent=1))


def command_built(args):
    from . import blocks, building, built, shed, signs
    data = json.loads(Path(args.set).read_text(encoding='utf-8'))
    if isinstance(data, dict) and 'sheds' in data:  # a set of sheds (`<sheet>-shed.json`): gabled buildings, each a model folder too
        shed.run(args.set, args.references, args.output, args.prop); return
    if isinstance(data, dict) and 'buildings' in data:  # a set of buildings with walls in relief, a sunk roof and what stands on it
        building.run(args.set, args.references, args.output, args.prop); return
    props = data['props']
    unknown = sorted(set(args.prop) - set(props))
    require(not unknown, 'Not in the set: ' + ', '.join(unknown))
    unsafe = sorted(name for name in props if reference.NAME.fullmatch(name) is None)  # a prop's name is its folder's
    require(not unsafe, 'Built prop names must be safe IDs: ' + ', '.join(unsafe))
    for name in args.prop or props:
        sign = isinstance(props[name], dict) and props[name].get('shape') == 'sign'  # a sign says what the game set copies: its height and lit boxes
        boxes = isinstance(props[name], dict) and props[name].get('shape') == 'blocks'  # a prop of a few boxes, painted from flat elevations
        record = (signs if sign else blocks if boxes else built).build(name, props[name], args.references, Path(args.output) / name)
        print(json.dumps({'prop': name, 'shape': record['shape'], 'size': record['size'], **({'height': record['height'], 'lit': record['lit']} if sign else {'height': record['height']} if boxes else {}),
                          'folder': str(Path(args.output) / name)}), flush=True)
        if boxes and blocks.mirrored(props[name]):
            print(f'note: {name} states no rear: its back is its front mirrored. Where the front bears lettering, a logo or a screen, state the front as its "rear" '
                  'too (a door, a banner), or "plain": "rear" on the box that bears it (a kiosk, a cabinet)', file=sys.stderr, flush=True)
        if boxes and record.get('white'):
            print(f'note: {name} is plain white over much of the front of ' + ', '.join(f'box {index} ({share:.0%})' for index, share in record['white'].items()) + ': white inside a prop is painted as drawn. '
                  'Where it is the gap between bars, braces or mesh, cut it out of the drawing (an alpha channel) with dark colour under it', file=sys.stderr, flush=True)
        if boxes and record.get('loose'):
            print(f'note: {name} has parts that hang in the air: ' + ', '.join(f'block {"+".join(map(str, one))} ({gap * 100:.0f} cm off)' for one, gap in record['loose']) + '. Carry each to what holds it, or name one block of it in `apart` where it hangs on purpose', file=sys.stderr, flush=True)
        if boxes and 'front' in record.get('open', []) and 'rear' in props[name] and 'rear' not in record['open']:
            print(f'note: {name} is cut open in its front drawing and not in its rear one: it is seen through from the front and shows a panel from behind. '
                  'Cut the same gaps out of the rear drawing', file=sys.stderr, flush=True)


def ledger_path(args):
    """The ledger a command works under: the one --ledger names, or the shared one where it is left out. An empty
    name is a script's unset variable, not a wish for the shared ledger and its cap."""
    from . import meshy
    if args.ledger is None:
        return meshy.shared_ledger()
    require(args.ledger.strip(), '--ledger names a file; leave it out for the shared ledger')
    return Path(args.ledger)


def command_meshy(args):
    from . import meshy
    missing = ['--' + name for name in MESHY_NEEDS.get(args.action, ()) if not getattr(args, name)]
    require(not missing, f'envkit meshy {args.action} needs ' + ', '.join(missing))  # said before the ledger is touched
    path = ledger_path(args)
    if args.action == 'init':
        meshy.Ledger.create(path, args.cap)
    ledger = meshy.Ledger(path)
    if args.action == 'cap':
        ledger.raise_cap(args.cap, args.reason)
    elif args.action in ('prop', 'text', 'building', 'remesh'):
        arguments = (meshy.prop_arguments(args.image[0], args.triangles) if args.action == 'prop' else
                     meshy.text_arguments(Path(args.prompt).read_text(encoding='utf-8'), args.triangles) if args.action == 'text' else
                     meshy.building_arguments(args.image) if args.action == 'building' else
                     meshy.remesh_arguments(ledger.entry(args.source)['taskId'], args.triangles))
        print(json.dumps({'key': args.key, 'task': meshy.submit(ledger, args.key, args.asset, args.action, arguments, args.work)}))
    elif args.action == 'wait':
        print(json.dumps(meshy.wait(ledger, args.key, args.work)))
    elif args.action in ('download', 'master'):
        print(json.dumps(meshy.download(ledger, args.key, args.work, args.bank, master=args.action == 'master')))
    rows = [{k: row.get(k) for k in ('key', 'asset', 'operation', 'state', 'estimate', 'credits', 'taskId')} for row in ledger.data['entries']]
    print(json.dumps({'ledger': str(ledger.path), 'cap': ledger.data['cap'], 'committed': ledger.committed(), 'entries': rows if args.action == 'status' else len(rows)}, indent=1))


def command_contact(args):
    from . import view
    print(json.dumps({'references': view.contact(args.references, args.output, args.columns), 'picture': args.output}))


def command_sheet(args):
    from . import meshy, sheet
    plan = sheet.load_plan(args.plan); ledger = meshy.Ledger(ledger_path(args)); root = Path(args.root); work = root / 'meshy' / 'work'
    failed = []
    if args.action == 'submit':
        print(json.dumps({'sent': sheet.submit(ledger, plan, root / 'references' / 'selected', work, sent=root / 'references' / 'sent')}))
    elif args.action == 'collect':
        made = sheet.collect(ledger, plan, work, root / 'meshy' / 'models', root / 'meshy' / 'masters'); failed = made['failed']; print(json.dumps(made))
    print(json.dumps({'ledger': str(ledger.path), **sheet.status(ledger, plan)}, indent=1))  # which ledger: none need be named now
    require(not failed, 'Calls of the plan have no working model: ' + ', '.join(failed))  # after the status, so that a failed collect does not end as a good one


def _views(text):
    """name[:sides[:scale[:grid]]] as (name, sides, scale, grid): sides are digits, 0 the front."""
    parts = text.split(':'); parts += [''] * (4 - len(parts)); number = re.compile(r'\d+(\.\d+)?')
    require(len(parts) == 4 and parts[0] and re.fullmatch('[0-3]*', parts[1]) and re.fullmatch(r'\d*', parts[2]) and (not parts[3] or number.fullmatch(parts[3])),
            'A view is name[:sides[:scale[:grid]]], the sides digits 0 to 3, the scale whole pixels to the metre and the grid metres: ' + text)
    scale, grid = int(parts[2] or 0), float(parts[3] or 0)
    require((not parts[2] or scale > 0) and (not parts[3] or grid > 0), 'A view\'s scale and grid are more than nothing: ' + text)
    return parts[0], [int(side) for side in parts[1] or '0'], scale or None, grid or None


def command_view(args):
    from . import convert, view
    require(bool(args.models) != bool(args.source), 'Give a game set (--models, --root, --model) or generated models (--source, --height)')
    drawn = []  # (name, pictures) of each model, for the page
    if args.source:
        require(len(args.height) == len(args.source), 'Each generated model is stood at a height: give a --height in metres for each --source')
        require(not getattr(args, 'closeup', False), '--closeup draws a model of a game set (--models, --root, --model): a generated model is drawn square on')
        require(not args.lit and not args.root and not args.eye and args.grid is None and len(args.model) <= 1,
                'A generated model has no set to give it lit boxes: it is drawn from --source, --height and one --model of its sides (0123)')
        _, sides, scale, grid = _views('raw:' + (args.model[0] if args.model else '0'))
        for source, height in zip(args.source, args.height):
            told = view.raw(source, height, args.output, sides=sides, scale=scale, grid=grid); drawn.append((Path(source).name, told['pictures']))
            print(json.dumps({'source': source, **told}), flush=True)
    else:
        require(args.root and args.model, 'A game set is drawn with --root and --model')
        require(args.grid is None or args.eye or getattr(args, 'closeup', False), 'A square-on view takes its grid in --model name:sides:scale:grid; --grid is for --eye views')
        models = convert.load_models(args.models)
        closeup = getattr(args, 'closeup', False); require(not (args.eye and closeup), 'Give --eye or --closeup, not both')
        if closeup:  # five eyes set about each model by its own size: what a prop is judged from
            require(not args.lit and args.grid is None and all(':' not in name for name in args.model), 'With --closeup a model is named alone, without grid or lit parts')
            for name in args.model:
                told = view.perspective(models, args.root, name, args.output, view.around)
                drawn.append((f"{name}  {' x '.join(format(value, '.2f') for value in told['size'])} m", told['pictures']))
                print(json.dumps({'model': name, **told}), flush=True)
        elif args.eye:  # from stated eyes, in place of the square-on views
            require(not args.lit and all(':' not in name for name in args.model), 'With --eye a model is named alone, and its lit parts are not shown')
            eyes = [view.eye(text) for text in args.eye]; require(len({label for label, *_ in eyes}) == len(eyes), 'Each eye has a label of its own')
            for name in args.model:
                told = view.perspective(models, args.root, name, args.output, eyes, grid=args.grid); drawn.append((name, told['pictures']))
                print(json.dumps({'model': name, **told}), flush=True)
        else:
            for name, sides, scale, grid in map(_views, args.model):
                told = view.elevations(models, args.root, name, args.output, sides=sides, scale=scale, grid=grid, lit=args.lit); drawn.append((name, told['pictures']))
                print(json.dumps({'model': name, **told}), flush=True)
    if args.page:
        print(json.dumps({'page': args.page, 'models': view.page(drawn, args.page, **({'columns': 1} if getattr(args, 'closeup', False) else {}))}), flush=True)


def command_restore(args):
    from . import restore
    print(json.dumps(restore.sources(args.archive, args.output, args.models, args.model)))


def command_onboard(args):
    from . import onboard
    needs = {'boxes': ('sheet', 'output'), 'sets': ('spec', 'sheets'), 'crops': ('set', 'sheets', 'output'), 'overlay': ('sheets', 'output'), 'audit': ('sheets',),
             'types': ('sheets', 'output', 'type'), 'same': ('sheets', 'output'), 'revise': ('decisions',), 'layout': ('set',)}[args.action]
    missing = [name for name in needs if not getattr(args, name)]; require(not missing, f'onboard {args.action} needs ' + ', '.join('--' + name for name in missing))
    takes = needs + {'boxes': ('split',), 'same': ('only',)}.get(args.action, ())
    extra = [name for name in ('sheets', 'sheet', 'split', 'spec', 'set', 'type', 'only', 'decisions', 'output') if getattr(args, name) not in (None, []) and name not in takes]
    require(not extra, f'onboard {args.action} does not take ' + ', '.join('--' + name for name in extra))
    if args.action == 'boxes':
        told = onboard.propose(args.sheet, args.output, args.split)
    elif args.action == 'sets':
        told = onboard.write_sets(args.spec, args.sheets, args.sets)
    elif args.action == 'crops':
        told = {'crops': onboard.crops_page(args.set, args.sheets, args.output)}
    elif args.action == 'overlay':
        told = {'pages': onboard.overlay(args.sets, args.sheets, args.output)}
    elif args.action == 'audit':
        told = onboard.audit(args.sets, args.sheets)
    elif args.action == 'types':
        told = {'props': onboard.type_page(args.sets, args.sheets, args.output, args.type)}
    elif args.action == 'same':
        told = onboard.same_pages(args.sets, args.sheets, args.output, only=args.only)
    elif args.action == 'layout':
        told = {'changed': onboard.relayout(args.set)}
    else:
        told = {'changed': onboard.revise(args.decisions, args.sets)}
    print(json.dumps(told, indent=1))


def command_measure(args):
    """Measure a generated building before its game set is written (`measure.study`)."""
    from . import measure
    boxes = {}
    for one in args.probe or []:
        label, _, numbers = one.partition('='); values = [float(value) for value in numbers.split(',')] if numbers else []
        require(label and len(values) == 6, 'A probe is label=x0,y0,z0,x1,y1,z1 in metres on the model as it stands'); boxes[label] = [values[:3], values[3:]]
    print(json.dumps(measure.study(Path(args.source) / 'model.glb', args.height, args.leaf, boxes), indent=1))


def command_smears(args):
    """The places a generated model's picture is smudged or printed through, as patches with their boxes."""
    from . import smears
    told = smears.study(args.source, args.height, args.view, args.output)
    print(json.dumps({**{key: told[key] for key in ('surface', 'shares', 'found', 'marked')}, 'patches': len(told['patches']),
                      'largest': told['patches'][:12]}, indent=1))


def command_study(args):
    from . import study
    if args.action == 'pathnodes':
        require(not args.tile and not args.output, 'study pathnodes takes --packs and --tileset alone')
        print(json.dumps(study.path_nodes(args.packs, args.tileset), indent=1))
        return
    require(args.tile and args.output and len(args.tileset) == 1, 'study tiles needs --tile and --output, and reads one --tileset')
    for row in study.tiles(args.packs, args.tileset[0], args.tile, args.output):
        print(json.dumps(row), flush=True)


def command_check(args):
    from . import checks
    if args.kind == 'doors':
        require(args.user and args.output, 'check doors needs --user (the Toolset user folder) and --output (a fresh folder for captures)')
        print(json.dumps(checks.doors(args.game, args.user, args.output, ticks=args.ticks)))
        return
    needs = {'props': ('models', 'root', 'name', 'built', 'model'), 'lights': ('models', 'root', 'name', 'built'), 'group': ('models', 'root', 'name', 'built', 'model', 'tileset')}[args.kind]
    missing = ['--' + name for name in needs if not getattr(args, name)]
    require(not missing, f'envkit check {args.kind} needs ' + ', '.join(missing))
    require(args.kind == 'lights' or len(args.built) == 1, 'One built folder is checked at a time')
    modes = {'props': ('day', 'night', 'walk'), 'lights': ('night',), 'group': ('day', 'night', 'near', 'walk')}[args.kind]; mode = args.mode or modes[0]
    require(mode in modes, f'envkit check {args.kind} has no --mode {mode}: ' + ' or '.join(modes))
    require(not getattr(args, 'target', None) or args.kind == 'group' or mode == 'walk', 'A --target is a place a walk check sends a walker: check group or props --mode walk')
    if args.kind == 'props' and mode == 'walk':
        require(len(args.model) == 1, 'One prop is walked into at a time')
        targets = {}
        for text in args.target:
            label, _, place = text.partition('=')
            try:
                x, y = (float(value) for value in place.split(','))
            except ValueError:
                x = y = None
            require(re.fullmatch('[a-z][a-z0-9-]*', label) and x is not None and math.isfinite(x) and math.isfinite(y) and label not in targets, "A target is label=x,y, in metres from the prop's middle as one stands before its front, x to the right and y away, each label its own: " + text)
            targets[label] = (x, y)
        made = checks.prop_walk(args.game, args.repo, args.root, args.name, args.models, args.built[0], args.model[0], targets)
    elif args.kind == 'props':
        made = checks.props(args.game, args.repo, args.root, args.name, args.models, args.built[0], args.model, night=mode == 'night')
    elif args.kind == 'lights':
        made = checks.lights(args.game, args.repo, args.root, args.name, args.models, args.built)
    else:
        require(len(args.model) == 1, 'One tile group is checked at a time')
        targets = {}
        for text in args.target:
            label, _, place = text.partition('=')
            try:
                x, y = (float(value) for value in place.split(','))
            except ValueError:
                x = y = None
            require(re.fullmatch('[a-z][a-z0-9-]*', label) and x is not None and math.isfinite(x) and math.isfinite(y) and label not in targets, "A target is label=x,y, in metres from the group's south-west corner, each label its own: " + text)
            targets[label] = (x, y)
        made = checks.group(args.game, args.repo, args.root, args.name, args.models, args.built[0], args.model[0], args.tileset, mode, second_storey=args.second_storey, targets=targets)
    print(json.dumps(made))


def command_toolset(args):
    from . import toolset
    if args.action == 'prepare':
        made = toolset.prepare(args.user, Path(args.repo) / 'output', tilesets=tuple(args.tileset) or toolset.GROUPS, game=args.game, size=toolset.SIZE if args.size is None else args.size)
    elif args.action == 'saved':
        made = toolset.saved(Path(args.user) / 'modules' / f'{toolset.MODULE}.mod', args.repo)
    else:
        made = {'junctionRemoved': toolset.retire(args.user)}
    print(json.dumps(made, indent=1))


def main(argv=None):
    parser = argparse.ArgumentParser(prog='envkit')
    LEDGER = "another ledger than the shared one, <shared tool root>/envkit/meshy-ledger.json"
    commands = parser.add_subparsers(dest='command', required=True)
    sub = commands.add_parser('meshy', help='paid Meshy calls under the ledger cap')
    sub.add_argument('action', choices=['init', 'status', 'cap', 'prop', 'text', 'building', 'remesh', 'wait', 'download', 'master'])
    sub.add_argument('--ledger', help=LEDGER)
    sub.add_argument('--cap', type=int); sub.add_argument('--reason', help='cap: the approval a raise rests on, in a few words')
    sub.add_argument('--key', help='ledger key of this call')
    sub.add_argument('--asset')
    sub.add_argument('--image', action='append', default=[], help='reference image (repeat for building views)')
    sub.add_argument('--prompt', help='text: file holding the description a prop is made from')
    sub.add_argument('--triangles', type=int, help='prop target, or remesh ceiling')
    sub.add_argument('--source', help='remesh: ledger key of the generation to remesh')
    sub.add_argument('--work', help='folder for CLI transcripts and task records')
    sub.add_argument('--bank', help='download: fresh folder for the model')
    sub.set_defaults(run=command_meshy)
    sub = commands.add_parser('game', help='convert generated models to compiled placeables')
    sub.add_argument('--models', required=True, help='game set file: each model source, height and lit parts')
    sub.add_argument('--root', required=True, help="the set's output root, holding the generated models")
    sub.add_argument('--output', required=True, help='folder that takes one fresh folder per model')
    sub.add_argument('--model', action='append', default=[], help='limit to these models (repeatable)')
    sub.set_defaults(run=command_game)
    sub = commands.add_parser('tiles', help='build a model as a tile group')
    sub.add_argument('--models', required=True); sub.add_argument('--root', required=True); sub.add_argument('--output', required=True)
    sub.add_argument('--model', required=True); sub.add_argument('--repo', default='.'); sub.add_argument('--pack', default='srn_t_common', help='pack holding the ground texture')
    sub.set_defaults(run=command_tiles)
    sub = commands.add_parser('install', help='put a built tile group into the shared pack and its tilesets')
    sub.add_argument('--models', required=True); sub.add_argument('--built', required=True, help='the folder `tiles` built into')
    sub.add_argument('--model', required=True); sub.add_argument('--repo', default='.'); sub.add_argument('--pack', default='srn_t_common')
    sub.add_argument('--catalog', default=CATALOG); sub.add_argument('--provenance', help='PROVENANCE.md section of a group new to the catalog')
    sub.add_argument('--dark-pack', default='srn_envprop', help='the one pack holding the dark halo lit models share')
    sub.set_defaults(run=additions.command_install)
    sub = commands.add_parser('stale', help='find the tile groups built from another set entry than the set has now, or, of this branch\'s, before it last changed the converter')
    sub.add_argument('--repo', default='.'); sub.add_argument('--base', default='origin/main'); sub.add_argument('--catalog', default=CATALOG)
    sub.set_defaults(run=additions.command_stale)
    sub = commands.add_parser('placeables', help='put converted models into the placeable pack and the placeables table')
    sub.add_argument('--models', required=True); sub.add_argument('--built', required=True, help='the folder `game` converted into')
    sub.add_argument('--repo', default='.'); sub.add_argument('--pack', default='srn_envprop'); sub.add_argument('--table', default='srn_2da/placeables.2da')
    sub.add_argument('--model', action='append', default=[], help='limit to these models (repeatable)')
    sub.add_argument('--catalog', default=CATALOG); sub.add_argument('--provenance', help='PROVENANCE.md section of models new to the catalog')
    sub.add_argument('--dark-pack', default='srn_envprop', help='the one pack holding the dark halo lit models share')
    sub.set_defaults(run=additions.command_placeables)
    sub = commands.add_parser('blueprints', help='give catalogued placeables blueprints and list them in the standard palette')
    sub.add_argument('--models', required=True); sub.add_argument('--game', required=True, help='the game install folder (the one holding data/)')
    sub.add_argument('--repo', default='.'); sub.add_argument('--pack', default='srn_envprop'); sub.add_argument('--catalog', default=CATALOG)
    sub.add_argument('--palette-pack', default='srn_placeable', help='the one pack holding the standard placeable palette')
    sub.set_defaults(run=additions.command_blueprints)
    sub = commands.add_parser('withdraw', help='take props that were never published out of the pack, the table and the catalog; the rows after them move down')
    sub.add_argument('--models', required=True, help='the game set, with the props already taken out of it'); sub.add_argument('--model', action='append', default=[], help='a prop to withdraw (repeatable)')
    sub.add_argument('--base', default='origin/main', help='the git revision whose table is what others have: its rows never move')
    sub.add_argument('--game', required=True, help='the game install folder: the blueprints and the palette are written again')
    sub.add_argument('--repo', default='.'); sub.add_argument('--pack', default='srn_envprop'); sub.add_argument('--table', default='srn_2da/placeables.2da')
    sub.add_argument('--catalog', default=CATALOG); sub.add_argument('--palette-pack', default='srn_placeable')
    sub.set_defaults(run=additions.command_withdraw)
    sub = commands.add_parser('sounds', help="give the rows of a game set's props the sounds the set states (a row's number never changes)")
    sub.add_argument('--models', required=True); sub.add_argument('--model', action='append', default=[], help='a prop to set (repeatable; default: every prop of the set that has a row)')
    sub.add_argument('--repo', default='.'); sub.add_argument('--table', default='srn_2da/placeables.2da')
    sub.set_defaults(run=additions.command_sounds)
    sub = commands.add_parser('relight', help="give the pack's light-casting props their light as a node of the model, in place of the light their rows name")
    sub.add_argument('--models', action='append', default=[], help='game set file (repeatable; default every game set of the kit)')
    sub.add_argument('--model', action='append', default=[], help='limit to these models (repeatable)'); sub.add_argument('--work', required=True, help='a fresh folder for the decompiled and compiled models')
    sub.add_argument('--repo', default='.'); sub.add_argument('--pack', default='srn_envprop'); sub.add_argument('--table', default='srn_2da/placeables.2da'); sub.add_argument('--catalog', default=CATALOG)
    sub.set_defaults(run=relight.command)
    sub = commands.add_parser('packed', help="check a game set's props as the repository holds them: table, catalog, files, blueprints and palette")
    sub.add_argument('--models', required=True); sub.add_argument('--built', action='append', default=[], help='also compare every shipped file with the folder `game` converted it into (repeatable: the last that holds a model is its latest)')
    sub.add_argument('--repo', default='.'); sub.add_argument('--pack', default='srn_envprop'); sub.add_argument('--table', default='srn_2da/placeables.2da')
    sub.add_argument('--catalog', default=CATALOG); sub.add_argument('--palette-pack', default='srn_placeable'); sub.add_argument('--dark-pack', default='srn_envprop')
    sub.set_defaults(run=additions.command_packed, provenance=None)
    sub = commands.add_parser('library', help='write the names and blueprints of the imported placeables (docs/placeables/library.json)')
    sub.add_argument('--game', required=True, help='the game install folder (the one holding data/)'); sub.add_argument('--repo', default='.')
    sub.add_argument('--table', default='srn_2da/placeables.2da'); sub.add_argument('--catalog', default=CATALOG)
    sub.add_argument('--palette-pack', default='srn_placeable', help='the one pack holding the standard placeable palette, and the blueprints')
    sub.set_defaults(run=additions.command_library)
    sub = commands.add_parser('contact', help='one picture of a reference run, each reference beside its crop')
    sub.add_argument('--references', required=True, help='a reference run folder, with its crops folder'); sub.add_argument('--output', required=True, help='the picture to write')
    sub.add_argument('--columns', type=int, default=3); sub.set_defaults(run=command_contact)
    sub = commands.add_parser('sheet', help="a sheet's models through Meshy, as its plan states them")
    sub.add_argument('action', choices=['status', 'submit', 'collect'])
    sub.add_argument('--plan', required=True, help="the sheet's plan, sets/<sheet>-meshy.json"); sub.add_argument('--ledger', help=LEDGER)
    sub.add_argument('--root', required=True, help="the sheet's output root: references/selected and references/sent are read, meshy/ is written")
    sub.set_defaults(run=command_sheet)
    sub = commands.add_parser('enlarge', help="a sheet's chosen references at Meshy's size (2048 pixels or more on the longer side)")
    sub.add_argument('--root', required=True, help="the sheet's output root: references/selected is read, references/sent is written")
    sub.add_argument('--bindings', help='local JSON with absolute comfyInput and comfyOutput; needed where a reference is under 2048 pixels')
    sub.add_argument('--url', default='http://127.0.0.1:8188'); sub.add_argument('--deadline', type=int, default=2400)
    sub.set_defaults(run=command_enlarge)
    sub = commands.add_parser('view', help='a model seen square on with a metre grid, to read a game set\'s boxes from')
    sub.add_argument('--models', help='game set file'); sub.add_argument('--root', help="the set's output root")
    sub.add_argument('--source', action='append', default=[], help='instead of a game set: a generated model folder (repeatable, each with a --height)')
    sub.add_argument('--height', type=float, action='append', default=[], help='with --source: the height in metres it is stood at, one for each --source in order')
    sub.add_argument('--model', action='append', default=[], help='name[:sides[:scale[:grid]]], sides as digits (0 front, 1, 2 back, 3); with --source, the sides alone')
    sub.add_argument('--lit', action='store_true', help='show what the lit boxes light, and count what each holds and lights'); sub.add_argument('--output', required=True)
    sub.add_argument('--eye', action='append', default=[], help='instead of square on: label=ex,ey,ez,tx,ty,tz[,fov[,reach]], the eye and what it looks at in metres on the model (repeatable)')
    sub.add_argument('--closeup', action='store_true', help="instead of square on: five views about each model, set by its own size (front left, front right, back, from above, from below); with --page, a review sheet with a row for each model")
    sub.add_argument('--grid', type=float, help='with --eye: a measuring grid this many metres apart on the upright plane through each target; the eyes level with their targets')
    sub.add_argument('--page', help='also one picture of every model drawn, side by side under their names')
    sub.set_defaults(run=command_view)
    sub = commands.add_parser('measure', help='measure a generated building: footprint, slab, the heights that fit its door and its tiles, and its walls')
    sub.add_argument('--source', required=True, help='a generated model folder'); sub.add_argument('--height', type=float, required=True, help='the height in metres it is stood at')
    sub.add_argument('--leaf', type=float, help="its door leaf's height in metres as measured at that height")
    sub.add_argument('--probe', action='append', help='label=x0,y0,z0,x1,y1,z1: what of the model a box holds (repeatable)'); sub.set_defaults(run=command_measure)
    sub = commands.add_parser('smears', help="where a generated model's picture is smeared: what stood in front of each surface in its references")
    sub.add_argument('--source', required=True, help='a generated model folder'); sub.add_argument('--height', type=float, required=True, help='the height in metres it is stood at')
    sub.add_argument('--view', action='append', required=True, choices=['front', 'back', 'east', 'west'], help='a side a reference was drawn from, square on (repeatable)')
    sub.add_argument('--output', required=True, help='a folder for smears.json and the marked copy of the model')
    sub.set_defaults(run=command_smears)
    sub = commands.add_parser('track', help='a piece of railway track, built to gauge, as a model folder a game set reads')
    sub.add_argument('--output', required=True, help="a fresh folder under the set's output root"); sub.add_argument('--seed', type=int, default=0, help='the seed of its maps')
    sub.add_argument('--piece', choices=['straight', 'merge', 'crane', 'loose', 'parallel', 'switch-left', 'switch-right', 'crossing', 'curve', 'buffer', 'service'], default='straight',
                     help="a straight 10 m piece, a 30 m merge of the next row's track into this one, 10 m of a gantry crane's runway rail, or a piece of the loose track a builder lays (`trackkit.PIECES`)")
    sub.set_defaults(run=command_track)
    sub = commands.add_parser('bar', help='pieces of a modular bar counter, built to one cross-section, as model folders a game set reads')
    sub.add_argument('--output', required=True, help="a folder under the set's output root: each piece gets <style>-<piece>-s<seed> in it")
    sub.add_argument('--style', default='club', help="the counter's materials: club, neon, scrap or lounge (`bar.STYLES`, which refuses any other)")
    sub.add_argument('--piece', action='append', default=[], help='limit to these pieces (repeatable): straight1, straight2, straight3, cornerOut, cornerIn, end, flap (the way behind the bar, its top shut across it), backbar1, backbar2 (`bar.PIECES`, `bar.SHELF_PIECES`); a backbar is the counter against the wall under shelves of bottles')
    sub.add_argument('--seed', type=int, default=0, help='the seed of its maps')
    sub.set_defaults(run=command_bar)
    sub = commands.add_parser('fittings', help='booth seating, a vent grille, a ceiling fan, tables and a gaming cabinet built in code, as model folders a game set reads')
    sub.add_argument('--output', required=True, help='folder that takes one fresh folder per piece, <piece>-s<seed>')
    sub.add_argument('--piece', action='append', default=[], help='limit to these pieces (repeatable): booth1, booth2, boothCorner, ventCeiling, ventWall, fan, cafeSquare, cafeRound, cocktail, meetingTable, boothTable, arcade (`fittings.PIECES`, which refuses any other)')
    sub.add_argument('--seed', type=int, default=0, help='the seed of its maps')
    sub.set_defaults(run=command_fittings)
    sub = commands.add_parser('local', help="a sheet's props made on the shared ComfyUI instead of through Meshy, one after another")
    sub.add_argument('--set', required=True, help='the sheet set: a prop it states the same as another is refused'); sub.add_argument('--references', required=True, help='folder holding one reference picture of each prop')
    sub.add_argument('--bindings', required=True, help='local JSON with absolute comfyInput and comfyOutput'); sub.add_argument('--output', required=True, help='folder that takes one fresh folder per prop, <prefix><name>-<attempt>')
    sub.add_argument('--asset', action='append', default=[], required=True, help='name[:triangles] (repeatable)'); sub.add_argument('--attempt', required=True, help='a label for this attempt (l1, h2): a prop whose folder is there is kept')  # not --run: that is the command's own function here
    sub.add_argument('--prefix', default='', help="put before each folder's name (hs-)"); sub.add_argument('--triangles', type=int, default=3000, help='the count a prop is cut to where it names none')
    sub.add_argument('--fine', action='store_true', help='the fine remesh grid, for props whose small parts matter; 12000 triangles or more')
    sub.add_argument('--same', action='store_true', help="make a prop the set states the same as another sheet's: a duplicate made on purpose")
    sub.add_argument('--seed', type=int, default=101); sub.add_argument('--url', default='http://127.0.0.1:8188'); sub.add_argument('--deadline', type=int, default=3600)
    sub.add_argument('--keep-going', action='store_true', help='pass over a prop that fails and make the rest; the run fails at the end')
    sub.set_defaults(run=command_local)
    sub = commands.add_parser('built', help='flat props built as boxes, and gabled sheds, painted with their reference pictures, as model folders a game set reads')
    sub.add_argument('--set', required=True, help="built set file: each prop's shape, size, reference and the corners of the faces its picture shows; or a set of sheds (<sheet>-shed.json)")
    sub.add_argument('--references', required=True, help='folder holding the reference pictures'); sub.add_argument('--output', required=True, help='folder that takes one fresh folder per prop')
    sub.add_argument('--prop', action='append', default=[], help='limit to these props (repeatable)')
    sub.set_defaults(run=command_built)
    sub = commands.add_parser('cut', help="cut the white gaps between a drawing's bars out of it, into a new picture beside it")
    sub.add_argument('--picture', required=True, help='the drawing; it is left as it is')
    sub.add_argument('--region', action='append', default=[], help='look only here: left,top,right,bottom as shares of the picture (repeatable; default all of it)')
    sub.add_argument('--least', type=int, default=150, help='texels the smallest gap has: a smaller piece of white is left (a highlight, a speck of a label)')
    sub.add_argument('--dark', action='store_true', help='paint the gaps dark instead of see-through: the depth of a rack or a shelf')
    sub.add_argument('--name', help='file name of the new picture (default: <drawing>-open.png, or -dark.png)')
    sub.set_defaults(run=command_cut)
    sub = commands.add_parser('lengthen', help='draw a prop of boxes out downwards between bands of its outline, into new pictures, and tell its new size and boxes')
    sub.add_argument('--set', required=True, help='built set file'); sub.add_argument('--prop', required=True, help='the prop of boxes')
    sub.add_argument('--references', required=True, help='folder holding its drawings; the new ones are written beside them')
    sub.add_argument('--height', type=float, required=True, help='metres the prop is to stand, over its boxes')
    sub.add_argument('--band', action='append', required=True, help='top,bottom of a part drawn out, as shares of the outline from its top (repeatable, top to bottom)')
    sub.add_argument('--suffix', required=True, help='what the new pictures are named by: <drawing>-<suffix>.png')
    sub.set_defaults(run=command_lengthen)
    sets = str(Path(__file__).with_name('sets'))
    sub = commands.add_parser('onboard', help='bring a concept sheet into the kit and review the sets against each other')
    sub.add_argument('action', choices=['boxes', 'sets', 'crops', 'overlay', 'audit', 'types', 'same', 'revise', 'layout'])
    sub.add_argument('--sets', default=sets, help='the folder of set files'); sub.add_argument('--sheets', help='the folder holding the concept sheets')
    sub.add_argument('--sheet', help='boxes: the sheet to find drawings on'); sub.add_argument('--split', type=int, help='boxes: the row the prop set starts at')
    sub.add_argument('--spec', help='sets: the spec naming each box'); sub.add_argument('--set', help='crops, layout: the set file')
    sub.add_argument('--type', action='append', default=[], help='types: a prop type (repeatable)'); sub.add_argument('--only', action='append', default=[], help='same: only rows with a prop of this set (repeatable)')
    sub.add_argument('--decisions', help='revise: the decisions of a review'); sub.add_argument('--output', help='the picture to write, or for overlay and same the start of its pages\' names')
    sub.set_defaults(run=command_onboard)
    sub = commands.add_parser('restore', help="copy models' generated sources out of an archive of a retired worktree, hashes checked")
    sub.add_argument('--archive', required=True, help='the archive folder, holding archive-manifest.json and objects/'); sub.add_argument('--models', required=True, help='game set file')
    sub.add_argument('--model', action='append', required=True, help='a model of the game set (repeatable)'); sub.add_argument('--output', required=True, help='a folder of your own; never the archive')
    sub.set_defaults(run=command_restore)
    sub = commands.add_parser('study', help='read the stock tiles of a tileset in the packs')
    sub.add_argument('action', choices=['pathnodes', 'tiles']); sub.add_argument('--packs', default=str(Path(__file__).resolve().parents[2]), help='the folder holding srn_t_<tileset> and srn_t_common')
    sub.add_argument('--tileset', action='append', required=True, help='a tileset name, as in srn_t_<name> (pathnodes: repeatable)')
    sub.add_argument('--tile', action='append', type=int, default=[], help='tiles: a tile number of the set file (repeatable)'); sub.add_argument('--output', help='tiles: a folder for the decompiled models')
    sub.set_defaults(run=command_study)
    sub = commands.add_parser('check', help='look at props, lights, a tile group or doors in the game client')
    sub.add_argument('kind', choices=['props', 'lights', 'group', 'doors'])
    sub.add_argument('--game', required=True, help='the game install folder (the one holding data/)'); sub.add_argument('--repo', default='.')
    sub.add_argument('--models', help='game set file'); sub.add_argument('--root', help="the set's output root: fixtures/<name> is written")
    sub.add_argument('--name', help='a new fixture name, a lowercase resref of at most 11 characters'); sub.add_argument('--built', action='append', default=[], help='the folder `game` or `tiles` built into (lights: repeatable, the first that holds a model serves)')
    sub.add_argument('--model', action='append', default=[]); sub.add_argument('--tileset', choices=['dgt04', 'udp1'])
    sub.add_argument('--mode', choices=['day', 'night', 'near', 'walk'], help='props: day (default), night or walk (one prop, walkers sent to each --target inside it; refused if one stops short or walks through what blocks); group: day (default), night (lights put out and on again), near or walk (walkers sent across the area; refused if one stops short); lights are seen by night'); sub.add_argument('--second-storey', default='0', help='near: the client\'s second-storey setting')
    sub.add_argument('--target', action='append', default=[], help="group --mode walk: label=x,y, another place to send a walker, in metres from the group's south-west corner as walk.png shows it (repeatable); props --mode walk: label=x,y, where a walker is sent, in metres from the prop's middle as one stands before its front, x to the right and y away")
    sub.add_argument('--user', help='doors: the Toolset user folder'); sub.add_argument('--output', help='doors: a fresh folder for captures')
    sub.add_argument('--ticks', type=int, default=150, help='doors: how long the player is watched, two seconds a tick')
    sub.set_defaults(run=command_check)
    sub = commands.add_parser('toolset', help='prepare a Toolset check of tile groups, read what it saved, retire it')
    sub.add_argument('action', choices=['prepare', 'saved', 'retire']); sub.add_argument('--user', required=True, help='the Toolset user folder (fresh for prepare)')
    sub.add_argument('--repo', default='.'); sub.add_argument('--game', help='prepare: the game install folder, to say how the Toolset is started')
    sub.add_argument('--tileset', action='append', default=[], choices=['dgt04', 'udp1', 'fcx01'])
    sub.add_argument('--size', type=int, help='prepare: tiles along each side of an area; wider than the group, for the start point')
    sub.set_defaults(run=command_toolset)
    sub = commands.add_parser('props', help='the props of every onboarded sheet by type; refuses undeclared duplicates')
    sub.add_argument('--sets', default=str(Path(__file__).with_name('sets'))); sub.set_defaults(run=command_props)
    parsers = {}
    for name, run in (('crops', command_crops), ('reference', command_reference)):
        sub = parsers[name] = commands.add_parser(name)
        sub.add_argument('--set', required=True, help='set file naming the sheet and each asset crop')
        sub.add_argument('--sheets', required=True, help='folder holding the concept sheets')
        sub.add_argument('--output', required=True)
        sub.add_argument('--asset', action='append', default=[], help='limit to these assets (repeatable)')
        sub.add_argument('--selected', help='folder of the chosen references, which the pieces of a building (cut) are drawn from')
        sub.set_defaults(run=run)
    sub = parsers['reference']
    sub.add_argument('--bindings', help='local JSON with absolute comfyInput and comfyOutput; not needed when every asset is drawn')
    sub.add_argument('--same', action='store_true', help="draw an --asset the set states the same as another sheet's prop: a duplicate made on purpose")
    sub.add_argument('--url', default='http://127.0.0.1:8188')
    sub.add_argument('--seed', type=int, default=101)
    sub.add_argument('--deadline', type=int, default=2400)
    sub.add_argument('--keep-going', action='store_true', help='pass over an asset that fails and make the rest; the run fails at the end')
    args = parser.parse_args(argv)
    args.run(args)


if __name__ == '__main__':
    main()
