"""Command line for the tailor kit: build a procedural outfit on one body (`tailor.run`), its jacket (`jacket.write`) and its
shoulder pads (`pads.run`), and write the ledger of an
outfit's builds that armorkit's `publish --record` pins (`tailor.ledger`) and the registry its `publish REGISTRY` takes
(`register.registered`)."""
import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = 'tools.tailorkit'

from tools.armorkit.__main__ import layout_library


def command_build(args):
    from . import cache, design, tailor
    store = cache.Store(args.cache, check=args.cache_check) if args.cache else None
    record = tailor.run(args.output, args.body_pack, args.body_textures, args.number, layout_library(args.xatlas), body=args.body,
                        game=args.nwn_root, packs=args.pack, resources=args.resources, wear=args.wear, model=args.model, blender=args.blender,
                        designed=design.load(args.design), store=store)
    if store is not None:
        cache.prune(args.cache)
    print(json.dumps({'body': record.get('body', args.body), 'models': record.get('models'), 'gates': {key: record['gates'][key] for key in ('passed', 'failures', 'triangles')},
                      'compiled': record.get('compiled')}))
    if not record['gates']['passed']:
        raise SystemExit(1)


def jacket_cut(args):
    """(kind, open, style, model, over_number) of the jacket the `jacket` command builds: as its flags say, or with
    `--design` as the design's robe of `--number` says: its kind, whether it is worn open, a street jacket's trim and
    sign, and the outfit it is of. A flag that says otherwise than the design is refused. No code read a design's robe:
    built from flags alone, a street jacket without `--trim` and `--sign` was the Koshari's woven one with their sun
    sign whatever its design said, and passed every gate (review of PR 288, 2026-12-24)."""
    from tools.armorkit.registry import require
    kind, opened, model, over_number = args.kind, bool(args.open), args.model, args.over_number
    style = {key: value for key, value in (('trim', args.trim), ('sign', args.sign)) if value}
    if getattr(args, 'design', None) is not None:
        from . import design
        designed = design.load(args.design)
        robes = [robe for robe in designed['garments']['robe'] if robe['number'] == args.number]
        require(len(robes) == 1, f'{designed["model"]}: its design has no robe {args.number}')
        robe = robes[0]
        said = (('--kind', kind, robe['kind']), ('--trim', args.trim, robe.get('trim')), ('--sign', args.sign, robe.get('sign')),
                ('--model', model, designed['model']), ('--over-number', over_number, designed['number']))
        wrong = [f'{flag} {given!r} (the design: {theirs!r})' for flag, given, theirs in said if given is not None and given != theirs]
        wrong += ['--open (the design: closed)'] if opened and not robe['open'] else []
        require(not wrong, f'{designed["model"]}: robe {args.number} is not built as its design says: ' + ', '.join(wrong))
        kind, opened, model, over_number = robe['kind'], bool(robe['open']), designed['model'], designed['number']
        style = {key: robe[key] for key in ('trim', 'sign') if robe.get(key)}
    kind = kind or 'puffer jacket'
    if kind == 'puffer jacket':  # the street vendor's, as it has always been built
        model, over_number = model or 'street-vendor', over_number or 4020
    return kind, opened, style, model, over_number


AS_PUBLISHED = {('office', 5010): 0.5}  # a published coat's wear where it is not its design's: the office worker's blazer, worn 0.5 over an outfit of 0.3 (2026-12-18)


def jacket_wear(args):
    """The wear the `jacket` command paints at: `--wear`; without it, with `--design`, the design's, as `build` and
    `pads` take it (a published coat's as it was published, `AS_PUBLISHED`); without either, 0.5 as it has always been.
    It was 0.5 whatever the design said: the Koshari's jacket came out cleaner than the clothes under it, worn 0.7,
    and passed every gate (review of PR 288, 2026-12-24)."""
    if args.wear is not None:
        return args.wear
    if getattr(args, 'design', None) is None:
        return 0.5
    from . import design
    designed = design.load(args.design)
    return AS_PUBLISHED.get((designed['model'], args.number), designed['wear'])


def command_jacket(args):
    from . import jacket
    from tools.armorkit.registry import require
    kind, opened, style, model, over_number = jacket_cut(args)
    require(model is not None, f'A {kind} is of an outfit: name it (--model), or its records are the street vendor\'s')
    require(args.over is None or over_number is not None, f'A {kind} is fitted over its own outfit\'s parts: give their number (--over-number)')
    outfit = None if args.over is None else (args.over, over_number)
    record = jacket.write(layout_library(args.xatlas), args.output, args.body_pack, args.body, args.number, args.donor,
                          outfit=outfit, wear=jacket_wear(args), open_front=opened,
                          folders=args.animations, kind=kind, model=model, detail=args.detail, shoulders=args.shoulders,
                          seated=args.seated, **({'style': style} if style else {}))
    result = {'body': args.body, 'models': record['models'], 'triangles': record['triangles'], 'gates': record['gates']}
    if args.sheet and record['gates']['passed']:
        from tools.armorkit import robe
        sheet = Path(args.output) / 'review.png'
        review = robe.review(args.output, args.body_pack, args.animations, body=args.body, sheet=sheet, sheet_only=True, outfit=outfit)
        result.update(sheet=str(sheet), inside=review['inside'])
    print(json.dumps(result))
    if not record['gates']['passed']:
        raise SystemExit(1)


def command_pads(args):
    from . import design, pads
    record = pads.run(args.output, args.body_pack, args.over, layout_library(args.xatlas), design.load(args.design), body=args.body, robe=args.robe,
                      game=args.nwn_root, packs=args.pack, resources=args.resources, wear=args.wear, number=args.number)
    print(json.dumps({'body': args.body, 'models': record['models'], 'gates': record['gates'], 'compiled': record.get('compiled')}))
    if not record['gates']['passed']:
        raise SystemExit(1)


def command_ledger(args):
    from . import tailor
    document = tailor.ledger(args.ledger, args.bake, model=args.model)
    print(json.dumps({'ledger': str(args.ledger), 'builds': len(document['builds'])}))


def command_registry(args):
    from . import register
    document, added = register.registered(args.model, args.output, current=args.current)
    print(json.dumps({'registry': str(args.output), 'parts': len(document['parts']), 'added': [f'{slot} {number}' for slot, number in added]}))


def main(argv=None):
    parser = argparse.ArgumentParser(prog='python -m tools.tailorkit', description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('build', help="build a design's outfit on one body, write and gate its parts")
    p.add_argument('output', help='a folder for the outfit: its ASCII and compiled parts, textures and bake.json')
    p.add_argument('--design', default='street-vendor', help="the outfit's design: a file, or a model's name in docs/tailorkit/designs (default street-vendor)")
    p.add_argument('--number', type=int, help="the outfit's part number (default the design's); its variants keep the design's numbers")
    p.add_argument('--body', default='pmh0'); p.add_argument('--body-pack', required=True, help="folder holding the bodies' models")
    p.add_argument('--body-textures', required=True, help="folder of the bodies' material files and maps")
    p.add_argument('--xatlas', required=True, help='folder holding the layout library (from the local runtime binding)')
    p.add_argument('--model', help="the model's name (default the design's)"); p.add_argument('--wear', type=float, help="default the design's")
    p.add_argument('--nwn-root', help='game install folder: the parts are compiled with its compiler')
    p.add_argument('--pack', action='append', default=[], help="built pack folder the compiler reads and the skins' names are checked against (srn_parts, srn_robe, srn_vendor)")
    p.add_argument('--resources', action='append', default=[], help='folder the compiler looks animations up in')
    p.add_argument('--blender', help="an installed Blender's path (from the local runtime binding): drape the shirt, sleeves, trousers and apron as cloth")
    p.add_argument('--cache', help="a folder the build's slow stages are kept in and read from (`cache`): for work in progress, not for an outfit that is published or pinned")
    p.add_argument('--cache-check', action='store_true', help='make every kept stage again and refuse one that differs')
    p.set_defaults(handler=command_build)
    p = commands.add_parser('jacket', help="build a jacket on the robe slot on one body, from SWLOR's robe 221: the street vendor's puffer jacket, the office worker's blazer")
    p.add_argument('output', help='a folder for the jacket: its ASCII model, textures, robe.json and bake.json')
    p.add_argument('--number', type=int, required=True, help="the jacket's robe number")
    p.add_argument('--body', default='pmh0'); p.add_argument('--body-pack', required=True, help="folder holding the bodies' models")
    p.add_argument('--xatlas', required=True, help='folder holding the layout library (from the local runtime binding)')
    p.add_argument('--donor', required=True, help="SWLOR's pmh0_robe221.mdl (sw_pt_robe), the ASCII coat it is shaped from")
    p.add_argument('--over', help="folder of the outfit's compiled parts it is fitted over (the vendor build's resources)")
    p.add_argument('--over-number', type=int, help="their part number (the puffer jacket's default: 4020)")
    p.add_argument('--wear', type=float, help="default the design's with --design, 0.5 without")
    p.add_argument('--open', action='store_true', help='worn open: its front cut away and lined (robe 4021), the shirt showing')
    p.add_argument('--design', help="the outfit's design (a file, or a model's name in docs/tailorkit/designs): its robe of this number says the jacket's cut, whether it is worn open, "
                                    "a street jacket's trim and sign, and the outfit it is of; a flag that says otherwise is refused")
    p.add_argument('--kind', choices=('puffer jacket', 'blazer', 'street jacket'), help="its cut (default the design's, or the puffer jacket; a blazer is the office worker's, robe 5010; a street jacket a ganger's, cut off at the waist)")
    p.add_argument('--model', help="the outfit it is of, in its records (the puffer jacket's default: street-vendor)")
    p.add_argument('--animations', action='append', required=True, help="folder of the base game's animation models (the jacket is rested standing); repeat for each")
    p.add_argument('--trim', choices=('woven', 'piping'), help="a street jacket's trim: woven bands (the default) or plain piping")
    p.add_argument('--sign', help="the gang's sign on a street jacket's back and right sleeve (a print of motif.PRINTS; default the sun sign)")
    p.add_argument('--sheet', action='store_true', help='draw nine offline poses from front and left in OUTPUT/review.png after the gates pass')
    p.add_argument('--detail', action='store_true', help='model zip and pockets on either puffer, or lapels, collar, flaps and buttons on an open blazer')
    p.add_argument('--shoulders', action='store_true', help='smooth the fitted armholes and seat the lining behind the finished shoulders')
    p.add_argument('--seated', action='store_true', help='bind seated joints and stage a body overlay (requires --detail --shoulders)')
    p.set_defaults(handler=command_jacket)
    p = commands.add_parser('pads', help="build a design's shoulder pads on the shoulder slot on one body, over its built outfit")
    p.add_argument('output', help='a folder for the pads: their ASCII and compiled models, textures and bake.json')
    p.add_argument('--design', required=True, help="the outfit's design, which names its shoulders: a file, or a model's name in docs/tailorkit/designs")
    p.add_argument('--over', required=True, help="folder of the outfit's compiled parts they are fitted over (its build's resources)")
    p.add_argument('--robe', help="folder of the outfit's jacket (its build's resources): the pads are fitted over it, and have no strap")
    p.add_argument('--number', type=int, help="the pads' part number, and the outfit's parts' (default the design's)")
    p.add_argument('--body', default='pmh0'); p.add_argument('--body-pack', required=True, help="folder holding the bodies' models")
    p.add_argument('--xatlas', required=True, help='folder holding the layout library (from the local runtime binding)')
    p.add_argument('--wear', type=float, help="default the design's")
    p.add_argument('--nwn-root', help='game install folder: the pads are compiled with its compiler')
    p.add_argument('--pack', action='append', default=[], help="built pack folder the compiler reads and the pads' names are checked against")
    p.add_argument('--resources', action='append', default=[], help='folder the compiler looks animations up in')
    p.set_defaults(handler=command_pads)
    p = commands.add_parser('ledger', help="write the record of an outfit's builds for armorkit's publish --record")
    p.add_argument('ledger', help='the file to write')
    p.add_argument('--bake', action='append', required=True, help="a build's folder or its variant's (OUTPUT/<number>); repeat for each")
    p.add_argument('--model', default='street-vendor')
    p.set_defaults(handler=command_ledger)
    p = commands.add_parser('registry', help="write the registry with an outfit's parts (outfits/<model>.parts.json) for armorkit's publish")
    p.add_argument('output', help="the registry file to write; not the repository's own, which publish writes")
    p.add_argument('--model', default='street-vendor')
    p.add_argument('--current', default=str(Path(__file__).resolve().parents[2] / 'docs' / 'armorkit' / 'parts-registry.json'),
                   help="the registry as published (default: the repository's)")
    p.set_defaults(handler=command_registry)
    args = parser.parse_args(argv)
    args.handler(args)


if __name__ == '__main__':
    main()
