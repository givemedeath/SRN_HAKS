"""Take published TailorKit outfits out of a tree, so that armorkit's `publish` takes their rebuilt bakes as new.

`python -m tools.tailorkit.unpublish MODEL... [--apply]` from the repository's root, on a clean tree. `publish` refuses
a part that is published already and a pack file its handoff does not record, so a republish first takes the
publication out: the outfits' parts leave the registry, their entries, blueprints and icons the handoff, and their
files the packs. `git revert -n <publication commit>` did that while one commit held a publication; once later
changes had rewritten the same published files (the neck skin of 2026-12-23) and merges were squashed, no revert
did (2026-12-24). Without `--apply` it only counts. Then `registry`, `publish --trial`, `publish`, as the README says.
"""
import argparse
import json
from pathlib import Path

from tools.armorkit import publish
from tools.armorkit.registry import require
from . import register


def taken_out(root, models, *, outfits=register.OUTFITS, apply=False):
    """What `models` have published under `root`, and with `apply` its removal: {'parts', 'entries', 'blueprints',
    'icons', 'files'} (counts) and 'packs'. A model's parts are those its registry parts file lists
    (`outfits/<model>.parts.json`); a file another outfit's entry still names stays. Nothing is written unless every
    part is published, no number is shared with another outfit, no file is in the copies list, every file is there and
    no material of an outfit that stays names a map that would go: the bartender taken out alone would have left 649 of
    the street vendor's materials naming maps that were gone (review of PR 312, 2026-12-25)."""
    root = Path(root)
    registry_path, handoff_path = root / publish.REGISTRY, root / publish.HANDOFF
    registry, handoff = (json.loads(path.read_text(encoding='utf-8')) for path in (registry_path, handoff_path))
    mine = {(part['slot'], part['number']) for model in models for part in json.loads((Path(outfits) / f'{model}.parts.json').read_text(encoding='utf-8'))}
    parts = [part for part in registry['parts'] if (part['slot'], part['number']) in mine]
    unpublished = sorted(mine - {(part['slot'], part['number']) for part in parts})
    require(not unpublished, f'Not published: {unpublished}')
    out = [entry for entry in handoff['outfits'] if entry['model'] in models]
    kept = [entry for entry in handoff['outfits'] if entry['model'] not in models]
    numbers = {number for _, number in mine}
    require(all(entry['number'] in numbers for entry in out) and not any(entry['number'] in numbers for entry in kept),
            'An entry of theirs has a number their parts files do not list, or another outfit shares one')
    still = {resource['name'] for entry in kept for resource in entry['resources']}
    blueprints = [one for one in handoff.get('blueprints', []) if one['model'] in models]
    icons = {name for part in parts for name in publish.icon_names(part)}
    icon_files = [one for one in handoff.get('iconFiles', []) if Path(one['name']).stem in icons]
    files = sorted(({resource['name'] for entry in out for resource in entry['resources']} - still) | {one['name'] for one in blueprints + icon_files})
    copies = publish.copies(root)
    require(not set(files) & (set(copies) | set(copies.values())), 'A file of theirs is in the copies list')
    shared = {}  # a map several outfits wear is recorded once, with the entry that kept it (`publish.shared_maps`): the others' materials name it all the same
    for entry in kept:
        for resource in entry['resources']:
            material = root / publish.pack_of(resource['name']) / resource['name']
            if resource['name'].endswith('.mtr') and material.is_file():
                named = {name + '.tga' for name in publish.material_maps(material.read_bytes().decode('ascii', errors='replace'))} & set(files)
                if named:
                    shared.setdefault(entry['model'], set()).update(named)
    require(not shared, 'Materials of outfits that stay name maps that would go: take them out together: '
            + '; '.join(f'{model} ({len(names)} maps, the first {sorted(names)[0]})' for model, names in sorted(shared.items())))
    paths = [root / publish.pack_of(name) / name for name in files]
    missing = [str(path.relative_to(root)) for path in paths if not path.is_file()]
    require(not missing, f'{len(missing)} published files are gone, the first {missing[:3]}')
    if apply:
        for path in paths:
            path.unlink()
        registry['parts'] = [part for part in registry['parts'] if (part['slot'], part['number']) not in mine]
        handoff['outfits'] = kept
        handoff['blueprints'] = [one for one in handoff.get('blueprints', []) if one['model'] not in models]
        handoff['iconFiles'] = [one for one in handoff.get('iconFiles', []) if Path(one['name']).stem not in icons]
        for path, document in ((registry_path, registry), (handoff_path, handoff)):
            path.write_bytes((json.dumps(document, indent=1) + '\n').encode('utf-8'))
    return {'parts': len(parts), 'entries': len(out), 'blueprints': len(blueprints), 'icons': len(icon_files), 'files': len(files),
            'packs': sorted({path.parent.name for path in paths}), 'applied': bool(apply)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', nargs='+', help="an outfit's model, as its parts file is named (street-vendor, bartender, office)")
    parser.add_argument('--apply', action='store_true', help='take them out; without it they are only counted')
    args = parser.parse_args(argv)
    print(json.dumps(taken_out(Path.cwd(), args.model, apply=args.apply)))


if __name__ == '__main__':
    main()
