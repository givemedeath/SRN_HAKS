"""Put a verified stage of the detailed coats in place of the plain coats published under the same robe numbers.

    python -B -m tools.tailorkit.coat_release STAGE [--trial ROOT [--build] | --apply] [--report FILE]

STAGE is a `coat_production` stage that verifies against reference v3: the closed puffer (4020), the open puffer (4021)
and the blazer (5010) on the bodies the reference pins. armorkit's `publish` adds new registry parts and refuses a
part that is published already; these numbers are published on all twenty bodies, so their robes are replaced in
place, body by body, and nothing else of the outfits moves:

* `srn_robe/`: each staged coat's five files (model, tint texture, material, two maps) over the published ones of
  the same names, and the inventory icons of the robes whose Human Fit model changed, drawn again (`publish.icons`);
* `srn_body/`: the seated overlay each staged coat's model names as its supermodel (`tk_lap1_<body>.mdl`), byte for
  byte the one the reference pins. The body contract (`docs/phenomorpher/game-ready-assets.json`) must list it
  already, with the same hash: adding it is that contract's release, written by hand, and not done here;
* `docs/armorkit/parts-handoff.json`: the replaced robes' entries (tier, bake record, history records, resources)
  and the redrawn icons' hashes. The registry, the parts tables, the blueprints and `hakbuilder.json` stay as they
  are: the part, its bodies, its channels and its colours do not change.

The gates each fail the command with the model and the reason (`released`). Nothing is written unless all pass.
Without a flag nothing is written at all. `--trial ROOT` writes a new scratch folder under `.tmp` or `output`, seeded
with the repository's `srn_robe`, `srn_body` and records, and `--build` packs the two there for a client check;
`--apply` writes the repository. The command exits 1 when a gate fails.

A release grants no approval: the user approves the rollout and the publication before `--apply` (the look of the
nine of reference v2 was approved on 2026-12-29; fifty-five of v3's sixty were shot in the client from a trial
release, the five that are v2's own bytes in the v2 check, and the publication was approved on 2026-12-30:
docs/tailorkit/coat-production.md, Published).
"""
import argparse
import json
import shutil
import struct
import sys
import tempfile
from pathlib import Path

from tools.armorkit import publish, registry
from tools.armorkit.registry import require
from . import coat_baseline as base, coat_production as production

BODY_PACK = 'srn_body'
REFERENCE = 'v3'  # sixty coats, all twenty bodies
CONTRACT = Path('docs/phenomorpher/game-ready-assets.json')
RECORDS = (publish.REGISTRY, publish.HANDOFF, publish.COPIES)


def robe_entry(handoff, model, body, number):
    """The handoff entries of `model`'s robe `number` on `body`: an outfit's other parts of the same number have an
    entry of their own, which holds no robe file."""
    return [entry for entry in handoff['outfits'] if (entry.get('model'), entry.get('body'), entry.get('number')) == (model, body, number)
            and entry.get('resources') and all(publish.ROBE_FILE.search(resource['name']) for resource in entry['resources'])]


def side(path):
    """The longer side of a TGA in texels, from its header; None for a file that is none."""
    with open(path, 'rb') as stream:
        head = stream.read(18)
    return max(struct.unpack_from('<HH', head, 12)) if len(head) == 18 and head[2] in (2, 3, 10, 11) else None


def released(root, stage, lock, *, body_pack=None, apply=False, draw_icons=publish.icons, channels=publish.tint_channels):
    """Replace the published robes the `lock` pins (`resources`: {body: {'coat<number>': {file: hash}}}) with the
    bakes under `stage` (`<body>/coat<number>`, and `body-overlays` holding the seated overlays and their parents): the
    report. `root` is the tree written to, `body_pack` the bodies' pack read for the parents and the icons' rigs
    (`root`'s own unless given: a trial root's is a copy). Everything is read and every gate run before the first
    write, and nothing is written unless `apply` is set and all pass.

    The gates: `stage` (each bake is a passing robe bake of its folder's body and number, of exactly the pinned
    files), `published` (the part lists the body, one entry of the handoff holds the robe under the same file names,
    in the robe pack, each file there the one recorded, none a copy, none named by another entry), `channels` (the
    part's bodies together use the channels it lists, no more and no fewer), `colours` (the bake suggests the
    colours the part has), `shared` (no material that stays names a map that is replaced), `relief` (a map is at
    most `robe.RELIEF_SIDE` texels a side), `overlays` (the parents in the bodies' pack are the pinned ones, the
    pack holds no other file under a seated overlay's name, and each robe's chain resolves), `contract` (the body
    contract lists each seated overlay with its hash), `icons` (a redrawn icon is a published one, still as
    recorded) and `size` (the robe pack stays under `publish.PACK_LIMIT`)."""
    root, stage = Path(root), Path(stage)
    body_pack = Path(body_pack) if body_pack else root / BODY_PACK
    parts, handoff = publish.published(root)
    robes = {part['number']: part for part in parts if part['slot'] == 'robe'}
    folder, copied = root / publish.ROBE_PACK, publish.copies(root)
    failures, skipped, hashed = [], [], {}

    def fail(gate, model, reason):
        failures.append(publish.failure(gate, model, reason))

    def once(path):
        if path not in hashed:
            hashed[path] = publish.sha(path)
        return hashed[path]

    named = {}  # every published file name: the entries that record it
    for entry in handoff['outfits']:
        for resource in entry.get('resources', []):
            named.setdefault(resource['name'], []).append(entry)
    incoming, plans, bakes = {}, [], []
    for body, jobs in lock['resources'].items():
        for job, pinned in jobs.items():
            number, label = int(job[4:]), f'{body} {job}'
            bake = publish.survey(stage / body / job)
            record = bake['record']
            bakes.append(bake)
            failures += [publish.failure('stage', model, reason) for model, reason in bake['wrong']]
            name = registry.model_name(body, 'robe', number)
            if (record['body'], record['number'], record['models']) != (body, number, {'robe': name}):
                fail('stage', label, 'the bake is not the robe of its folder\'s body and number')
                continue
            if bake['files'].keys() != pinned.keys() or any(once(path) != pinned[file] for file, path in bake['files'].items()):
                fail('stage', label, 'the bake does not hold exactly the files the reference pins')
                continue
            part = robes.get(number)
            if part is None or body not in part['bodies']:
                fail('published', label, f'the registry has no robe {number} on {body}: a new part is published, not released')
                continue
            entries = robe_entry(handoff, record['model'], body, number)
            if len(entries) != 1 or sorted(resource['name'] for resource in entries[0]['resources']) != sorted(pinned):
                fail('published', label, f'the handoff holds {len(entries)} entries of that robe under {record["model"]}, or one of other file names')
                continue
            for resource in entries[0]['resources']:
                held = folder / resource['name']
                if publish.pack_of(resource['name']) != publish.ROBE_PACK or resource['name'] in copied or resource['name'] in copied.values():
                    fail('published', resource['name'], 'it is no file the robe pack holds under its own name')
                elif len(named[resource['name']]) != 1:
                    fail('published', resource['name'], 'another entry of the handoff records it too')
                elif not held.is_file() or once(held) != resource['sha256']:
                    fail('published', resource['name'], f'{publish.ROBE_PACK} does not hold the file published: its hash is not the one the handoff records')
            asked = publish.suggested(record, part['channels'])
            if asked != part.get('colours', {}):
                fail('colours', label, f'the bake suggests {json.dumps(asked, sort_keys=True)} and the registry gives {json.dumps(part.get("colours", {}), sort_keys=True)}')
            for file, path in bake['files'].items():
                if file.endswith('.tga'):
                    from tools.armorkit.robe import RELIEF_SIDE
                    if (side(path) or 0) > RELIEF_SIDE:
                        fail('relief', file, f'a robe map is {side(path)} texels a side, more than {RELIEF_SIDE}')
            incoming.update(bake['files'])
            plans.append((bake, entries[0], part))

    # A part lists the channels its tint textures use on its bodies together, the replaced ones as they will be.
    for number in sorted({part['number'] for _, _, part in plans}):
        part, used = robes[number], set()
        try:
            for body in part['bodies']:
                name = registry.model_name(body, 'robe', number) + '.plt'
                used |= channels(incoming[name] if name in incoming else folder / name)
        except publish.UNREADABLE as error:
            fail('channels', f'robe {number}', f'a tint texture could not be read: {error}')
            continue
        for reason, names in (('lists {}, which none of its tint textures would use', set(part['channels']) - used),
                              ('would have tint textures on {}, which it does not list', used - set(part['channels']))):
            if names:
                fail('channels', f'robe {number}', 'the registry part ' + reason.format(', '.join(sorted(names))))

    # A map replaced under its own name is named by its own material alone.
    replaced = {name[:-4] for name in incoming if name.endswith('.tga')}
    for path in sorted(folder.glob('*.mtr')) if folder.is_dir() else ():
        if path.name not in incoming:
            both = replaced & set(publish.material_maps(path.read_bytes().decode('ascii', errors='replace')))
            if both:
                fail('shared', path.name, f'it stays and names {sorted(both)[0]}, which is replaced')

    # The seated overlays: byte for byte the pinned ones, over the parents the coats were built on.
    staged, overlays = stage / 'body-overlays', {}
    for name, digest in lock['parents'].items():
        if not (body_pack / name).is_file() or once(body_pack / name) != digest:
            fail('overlays', name, f'{body_pack.name} does not hold the parent the coats were built on: build the stage again on this body pack')
    for name, digest in lock['overlays'].items():
        target = root / BODY_PACK / name
        if not (staged / name).is_file() or once(staged / name) != digest:
            fail('overlays', name, 'the stage does not hold the pinned seated overlay')
        elif target.is_file() and once(target) != digest:
            fail('overlays', name, f'{BODY_PACK} holds another file of that name')
        else:
            overlays[name] = 'held' if target.is_file() else 'added'
    if not any(found['gate'] == 'overlays' for found in failures):
        for bake in bakes:
            failures.extend(publish.overlay_failures(bake, staged))
    contract = root / CONTRACT
    if contract.is_file():
        listed = {row['path']: row['sha256'] for row in json.loads(contract.read_text(encoding='utf-8-sig'))['resources']}
        for name, digest in lock['overlays'].items():
            if listed.get(f'{BODY_PACK}/{name}') != digest:
                fail('contract', name, f'{CONTRACT.name} does not list it with its hash: the seated overlays join the body pack with a release of the body contract')
    else:
        skipped.append(f'contract: {root} has no {CONTRACT.name}; a trial does not need the overlays listed, the repository does')

    # The icons of the robes whose Human Fit model is replaced, drawn from the new model.
    icons, work = {}, None
    recorded = {one['name']: one for one in handoff.get('iconFiles', [])}
    try:
        if not failures:
            try:
                icons = draw_icons(sorted({part['number']: part for _, _, part in plans}.values(), key=lambda part: part['number']), incoming, body_pack)
            except publish.UNREADABLE as error:
                fail('icons', publish.ROBE_PACK, f'the icons could not be drawn: {error}')
        for name in sorted(icons):
            held = root / publish.pack_of(name) / name
            if name not in recorded:
                fail('icons', name, 'the handoff records no such icon')
            elif not held.is_file() or once(held) != recorded[name]['sha256']:
                fail('icons', name, 'the published icon is not the one the handoff records')
        writes = dict(incoming)
        if icons:
            work = Path(tempfile.mkdtemp(prefix='tailorkit-release-'))
            for name, blob in icons.items():
                (work / name).write_bytes(blob)
                writes[name] = work / name
        size = sum(path.stat().st_size for path in folder.iterdir() if path.is_file() and path.name not in writes) if folder.is_dir() else 0
        size += sum(path.stat().st_size for name, path in writes.items() if publish.pack_of(name) == publish.ROBE_PACK)
        if size > publish.PACK_LIMIT:
            fail('size', publish.ROBE_PACK, f'it would hold {size / 2 ** 20:,.1f} MB built, past the {publish.PACK_LIMIT / 2 ** 20:,.0f} MB a pack may')

        report = {'root': str(root), 'passed': not failures, 'failures': failures, 'failuresByGate': publish.counted(failures), 'skipped': skipped,
                  'coats': [f'{bake["record"]["body"]} robe {bake["record"]["number"]}' for bake, _, _ in plans], 'files': sorted(incoming),
                  'icons': sorted(icons), 'overlays': overlays, 'written': False}
        if failures or not apply:
            return report
        hashes = {name: once(path) for name, path in writes.items()}
        report['changed'] = sorted(name for name, path in writes.items() if once(root / publish.pack_of(name) / name) != hashes[name])
        pinned_record = lambda path: {'name': '/'.join(path.resolve().parts[-2:]), 'sha256': once(path), 'bytes': path.stat().st_size}
        for bake, entry, _ in plans:
            record = bake['record']
            history = [path for path in (stage / f'{record["model"]}.ledger.json', stage / 'production.json') if path.is_file()]
            entry.update({'tier': record.get('tier'),
                          'bake': {'sha256': bake['sha256'], 'materials': record.get('materials', []), 'triangles': publish.triangles(record)},
                          'records': [pinned_record(path) for path in history],
                          'resources': [{'name': name, 'sha256': hashes[name], 'bytes': path.stat().st_size} for name, path in sorted(bake['files'].items())]})
        for name in icons:
            recorded[name].update({'sha256': hashes[name], 'bytes': writes[name].stat().st_size})
        targets = {root / publish.pack_of(name) / name: path for name, path in writes.items()}
        targets.update({root / BODY_PACK / name: staged / name for name, state in overlays.items() if state == 'added'})
        texts = {root / publish.HANDOFF: (json.dumps(handoff, indent=1) + '\n').encode('utf-8')}
        backup = Path(tempfile.mkdtemp(prefix='tailorkit-release-backup-'))
        saved = {}
        try:
            for index, target in enumerate(list(targets) + list(texts)):
                if target.is_file():
                    saved[target] = backup / str(index)
                    shutil.copyfile(target, saved[target])
            try:
                for target, path in sorted(targets.items()):
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(path, target)
                    require(publish.sha(target) == once(path), f'{target.name} was not copied whole')
                for target, blob in texts.items():
                    target.write_bytes(blob)
            except BaseException:  # the tree is put back as it was: a half-replaced pack would pass for a published one
                for target in list(targets) + list(texts):
                    if target in saved:
                        shutil.copyfile(saved[target], target)
                    else:
                        target.unlink(missing_ok=True)
                raise
        finally:
            shutil.rmtree(backup, ignore_errors=True)
        report['written'] = True
        return report
    finally:
        if work is not None:
            shutil.rmtree(work, ignore_errors=True)


def seed(root, repo=base.ROOT):
    """Make `root` a trial root of a release: a new scratch folder marked as one (`publish.TRIAL`), holding copies of
    the repository's robe pack, bodies' pack and published records. The repository is never one."""
    root, repo = Path(root).resolve(), Path(repo).resolve()
    require((repo / 'output') in root.parents or (repo / '.tmp') in root.parents, f'A trial is written under the repository\'s ignored output or .tmp folder: {root}')
    require(not root.exists(), f'{root} exists: write the trial to a new folder')
    root.mkdir(parents=True)
    (root / publish.TRIAL).write_text(json.dumps(publish.TRIAL_MARK) + '\n', encoding='utf-8')
    for pack in (publish.ROBE_PACK, BODY_PACK):
        shutil.copytree(repo / pack, root / pack)
    for record in RECORDS:
        if (repo / record).is_file():
            (root / record).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(repo / record, root / record)
    return root


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('stage', type=Path, help='a coat_production stage that verifies against the reference')
    parser.add_argument('--reference', choices=tuple(production.LOCKS), default=REFERENCE, help=f'the pinned reference the stage is of (default {REFERENCE})')
    parser.add_argument('--trial', type=Path, metavar='ROOT', help='write a new scratch folder under .tmp or output instead of the repository')
    parser.add_argument('--build', action='store_true', help='with --trial: pack its srn_robe and srn_body for a client check')
    parser.add_argument('--apply', action='store_true', help='write the repository; without it or --trial nothing is written')
    parser.add_argument('--report', type=Path, help='write the whole report to this file')
    args = parser.parse_args(argv)
    if args.trial and args.apply or args.build and not args.trial:
        parser.error('ask for --trial ROOT [--build] or --apply')
    require(Path.cwd() == base.ROOT, 'Release from the repository root')
    production.run(argparse.Namespace(root=args.stage, build=False, reference=args.reference, job=None))  # the stage is the one the reference pins, whole
    lock = base.read(production.LOCKS[args.reference][0])
    root = seed(args.trial) if args.trial else base.ROOT
    report = released(root, args.stage, lock, apply=bool(args.trial or args.apply))
    if args.trial and args.build and report['written']:
        report['built'] = publish.build(root, packs=(publish.ROBE_PACK, BODY_PACK))
    if args.report:
        args.report.write_text(json.dumps(report, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({**report, 'failures': report['failures'][:40]}, indent=1))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
