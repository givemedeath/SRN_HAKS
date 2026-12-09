"""A native contract for one design on any composite melee carrier, including the hafted families.

    python -m tools.itemkit.drive contract FAMILY DESIGN_ID --wave NAME [--visible N] [--replace-stock]

Builds on the measured wave contract (stack, stock baseitems, the shipped Humans and approved weapons): extracts the
installed carrier's three stock parts and icons into a new stack layer, measures the stock grip origin and overall span
(carrier.py), allocates the visible budget from budget-policy.json by the stock length, reserves resources and writes
`contracts/<wave>/family-<name>.json` and `<DESIGN>.<wave>-contract.asset.json`.

--replace-stock lets a design take a base-game appearance slot once 1..25 hold no free one (reserve(); the contract records
the stock names in resources.replacesStock). A slot held by srn_weapon or by a live sibling contract is never taken.

The grip origin is measured, not reviewed in the hand: the first design fitted on a new carrier carries the both-body
hand-fit review that confirms it, exactly as the Claymore's provisional greatsword contract did.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
from tools.headkit.common import ROOT, require
from .routes import ROUTES

BASE = 'contracts/wave1-f45-v1'      # the measured wave-1 contract every new one starts from
PART_SHARE = {'b': .10, 'm': .19, 't': .71}      # pommel/butt, grip, blade or head (wave-1 allocations)
SHADOW = {'b': 100, 'm': 100, 't': 300}
TWO_HAND_SPAN = 0.21516236561400143    # the Katana's measured two-hand usable length (provisional two-hand reference)
CATALOG = ROOT/'docs/items/sr4-catalog/catalog.json'


def display_name(design, catalog=CATALOG):
    """The in-game name: the catalog's own name for the design. Capitalising the slug lost its punctuation (wave 7:
    "Az 150 Stun Baton" shipped for the AZ-150, renamed in its publication PR, user 2026-12-09). A design missing
    from the catalog keeps the slug-made name."""
    rows = json.loads(Path(catalog).read_text(encoding='utf-8'))['rows'] if Path(catalog).is_file() else []
    named = [r['name'] for r in rows if r.get('designId') == design and r.get('name')]
    return named[0] if named else ' '.join(w.capitalize() for w in design.split('-')[1:-1])


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def visible_budget(length):
    """Visible triangles for a melee weapon by its stock length, inside budget-policy.json's melee range."""
    policy = json.loads((Path(__file__).parent/'budget-policy.json').read_text(encoding='utf-8'))['categories']['melee']
    lo, hi = policy['minimum'], policy['maximum']; t = float(np.clip((length - .5) / (1.6 - .5), 0, 1))
    return int(round((lo + t * (hi - lo)) / 500) * 500)


def allocation(visible):
    parts = {p: int(visible * share) // 50 * 50 for p, share in PART_SHARE.items()}
    parts['t'] += visible - sum(parts.values())
    return {'visible': visible, 'shadow': sum(SHADOW.values()), 'parts': {p: {'visible': parts[p], 'shadow': SHADOW[p]} for p in 'bmt'}}


def extract_stock(game, item_class, target):
    """The installed carrier's three part models and icons, by resman lookup without overrides."""
    sys.path.insert(0, str(ROOT/'tools/phenotypes')); from tool_runtime import tool
    cat = tool('resman_cat'); target.mkdir(parents=True, exist_ok=True); rows = []
    with tempfile.TemporaryDirectory(prefix='stock-user-') as user:
        (Path(user)/'override').mkdir()
        for part in 'bmt':
            for name in (f'{item_class}_{part}_011.mdl', f'i{item_class}_{part}_011.tga'):
                data = subprocess.run([str(cat), '--root', str(game), '--userdirectory', user, '--no-ovr', name],
                                      capture_output=True, check=True).stdout
                require(data, 'Installed carrier resource missing: '+name); (target/name).write_bytes(data)
                rows.append({'resource': name, 'file': {'path': (target/name).as_posix(), 'sha256': sha(target/name)}})
    return rows


RETIRED = 'retired.json'


def retired(folder):
    """The retirement record of a contract folder, or None. A retired folder's contracts hold no slots and are no base."""
    path = Path(folder)/RETIRED
    if not path.exists(): return None
    record = json.loads(path.read_text(encoding='utf-8'))
    require(isinstance(record.get('reason'), str) and record['reason'].strip() and record.get('date'),
            f'{path} needs a reason and a date')
    return record


def retire(folder, reason, today, contracts=None):
    """Mark an abandoned or test contract folder retired, so its appearance slots are free again (sibling_models).

    With `contracts` (family file names), only those contracts are retired, in RETIRED_CONTRACTS: a folder that also
    holds published contracts (wave 2's v2 holds the Bat and Stun Staff) keeps them while its abandoned ones (the
    Baton and Tomahawk, re-contracted in v3) give their slots back. Its files stay as they are: a manifest that pins one
    of its contracts still verifies, but nothing new is built on it."""
    folder = Path(folder); require(folder.is_dir() and any(folder.glob('family-*.json')), f'{folder} holds no family contracts')
    require(reason.strip(), 'Retiring a contract folder needs the reason'); require(retired(folder) is None, f'{folder} is already retired')
    if contracts is None:
        record = {'reason': reason, 'date': today, 'contracts': sorted(p.name for p in folder.glob('family-*.json'))}
        (folder/RETIRED).write_text(json.dumps(record, indent=2), encoding='utf-8')
        return record
    names = sorted(set(contracts)); done = retired_contracts(folder)
    for name in names:
        require(Path(name).name == name and name.startswith('family-') and (folder/name).is_file(), f'{folder} holds no contract {name}')
        require(name not in done, f'{name} is already retired')
    rows = [{'contract': name, 'sha256': sha(folder/name), 'reason': reason, 'date': today} for name in names]
    path = folder/RETIRED_CONTRACTS; book = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'contracts': []}
    book['contracts'] += rows; path.write_text(json.dumps(book, indent=2), encoding='utf-8')
    return {'reason': reason, 'date': today, 'contracts': names}


RETIRED_CONTRACTS = 'retired-contracts.json'


def retired_contracts(folder):
    """The family file names retired one by one in a contract folder (retire with `contracts`) whose files still hold the
    retired bytes. A record binds the contract's hash: a later contract under the same file name (a design re-contracted
    in a wave copied from this folder) is live and keeps its slot."""
    path = Path(folder)/RETIRED_CONTRACTS
    if not path.exists(): return set()
    rows = json.loads(path.read_text(encoding='utf-8')).get('contracts', [])
    require(all(isinstance(r.get('reason'), str) and r['reason'].strip() and r.get('date') and r.get('contract') and r.get('sha256')
                for r in rows), f'{path}: every retired contract needs a reason, a date and its hash')
    retired = set()
    for r in rows:
        file = Path(folder)/r['contract']
        if not file.is_file(): continue
        if sha(file) == r['sha256']: retired.add(r['contract'])
        else: print(f'{file}: changed since it was retired ({r["date"]}); its slot counts as taken again', file=sys.stderr)
    return retired


def sibling_models(contracts, own, item_class):
    """Model and icon names every other contract on this carrier already pinned, in any wave: not yet in any stack, still taken.

    Only one wave's folder was searched at first: wave 2's first contracts (2026-11-12) took the very slots the
    unpublished wave-1 weapons hold on the same carriers. A retired folder (an abandoned wave, a test) holds none, nor
    does a contract retired on its own."""
    from .contracts import model_names
    taken = set(); folders = [folder for folder in Path(contracts).iterdir() if folder.is_dir()]
    live = {folder: retired(folder) is None for folder in folders}; dropped = {folder: retired_contracts(folder) for folder in folders}
    for path in Path(contracts).glob('*/family-*.json'):
        if path == own or not live[path.parent] or path.name in dropped[path.parent]: continue
        other = json.loads(path.read_text(encoding='utf-8')); index = other.get('resources', {}).get('appearanceIndex')
        if index is None or other.get('native', {}).get('itemClass') != item_class: continue
        for name in model_names(other, index).values(): taken |= {name.lower()+'.mdl', 'i'+name.lower()+'.tga'}
    return taken


MAIN_REFS = ('refs/remotes/origin/main', 'refs/heads/main')


def published_names(repo=ROOT):
    """The resource names srn_weapon holds in this checkout and on main.

    A wave's stack carries the srn_weapon layer as of its base contract; weapons published since are held by their live
    contracts (sibling_models), and this listing also guards a slot whose contract folder was retired. The checkout a
    contract runs in can lag main, so the main refs it knows are read too (as last fetched: nothing is fetched here)."""
    folder = Path(repo)/'srn_weapon'
    names = {p.name.lower() for p in folder.iterdir() if p.is_file()} if folder.is_dir() else set()
    # The repository is the one at `repo`: an inherited GIT_DIR or GIT_WORK_TREE would point git elsewhere.
    env = {k: v for k, v in os.environ.items() if k not in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR')}
    for ref in MAIN_REFS:
        try:
            done = subprocess.run(['git', '-C', str(repo), 'ls-tree', '-z', '--name-only', ref, '--', 'srn_weapon/'],
                                  capture_output=True, env=env)
        except OSError: break                     # no git here: the checkout's own listing stands
        if done.returncode == 0:
            names |= {Path(n).name.lower() for n in done.stdout.decode('utf-8').split('\0') if n}
    return names


def base_grip_origin(source, item_class):
    """The grip origin the base contracts already hold for this carrier, or None.

    A hand contact a base contract holds was reviewed in the hand (the Staff's installed contact, the Claymore's
    in-game approval): it outranks a fresh measurement of the stock parts (wave 2's first Bat contract measured
    -0.0712 against the reviewed -0.0630, 2026-11-12). Base contracts that disagree are refused, not picked by name."""
    known = [f['native']['gripOrigin'] for f in (json.loads(p.read_text(encoding='utf-8')) for p in sorted(Path(source).glob('family-*.json')))
             if f.get('native', {}).get('itemClass', '').lower() == item_class.lower()]
    require(all(np.allclose(k, known[0]) for k in known),
            f'The base contract holds different grip origins for {item_class}: choose the reviewed one with --base')
    return known[0] if known else None


def build(ws, family_name, design, wave, *, visible=None, base=BASE, replace_stock=False):
    from .carrier import assemble, decode_stock, measure
    from .contracts import family, native_contract, reserve
    from tools.headkit.common import verification_pass
    route = ROUTES.get(family_name); require(route and route.adapter == 'composite' and route.carrier, 'A composite melee family required')
    handoff = ws.handoff; source = handoff/base; target = handoff/'contracts'/wave
    for folder, role in ((source, 'base'), (target, 'wave')):
        require(not retired(folder), f'The {role} contract folder {folder.name} is retired: start from another')
    if not target.exists():
        shutil.copytree(source, target)
        for old in target.glob('family*.json'): old.unlink()
        for ledger in (RETIRED_CONTRACTS,): (target/ledger).unlink(missing_ok=True)   # the base's retirements are not the wave's
    cls = route.carrier.item_class; folder = target/'stack-resources'/cls
    # Each carrier gets its own stack file: the wave's stack.json is never rewritten, so a family contracted earlier
    # in the wave keeps the stack bytes it pins.
    stack_path = target/f'stack-{cls}.json'
    if not stack_path.exists():
        stack = json.loads((target/'stack.json').read_text(encoding='utf-8')); layer = f'installed-stock-{cls}-donors'
        if not any(l.get('name') == layer for l in stack['layers']):
            game = ws.setting('nwnRoot'); require(game, 'Workspace needs nwnRoot to extract the stock carrier')
            rows = extract_stock(game, cls, folder)
            for row in rows: row['file']['path'] = Path(row['file']['path']).relative_to(target).as_posix()
            stack['layers'].insert(2, {'name': layer, 'resources': rows})
        stack_path.write_text(json.dumps(stack, indent=2), encoding='utf-8')
    stack = json.loads(stack_path.read_text(encoding='utf-8'))
    standard = json.loads((ROOT/'docs/items/weapon-grip-standard-v1.json').read_text(encoding='utf-8'))
    positions, faces = assemble([decode_stock(folder/f'{cls}_{p}_011.mdl') for p in 'bmt'])
    carrier = measure(positions, faces, standard['usableLength'], route.hold)
    grip_length = standard['usableLength'] if route.hold == 'one' else TWO_HAND_SPAN
    known = base_grip_origin(source, cls)
    measured = 'Stock span' if known else 'Grip origin and stock span'
    origin_note = ('Grip origin kept from the base contract\'s reviewed contact on this carrier.' if known else
                   'The first design fitted on this carrier carries the both-body hand-fit review that confirms the origin.')
    if known: carrier['gripOrigin'] = known
    from PIL import Image
    from .contracts import twoda
    table = next(row['file']['path'] for l in stack['layers'] for row in l['resources'] if row['resource'].lower() == 'baseitems.2da')
    row = twoda((target/table).read_text(encoding='utf-8-sig'))[str(route.carrier.base_item)]
    footprint = [int(row['InvSlotWidth']) * 32, int(row['InvSlotHeight']) * 32]
    canvases = {}
    for p in 'bmt':
        with Image.open(folder/f'i{cls}_{p}_011.tga') as icon: canvases[p] = list(icon.size)
    icons = {'iconDimensions': dict.fromkeys('bmt', footprint)}
    if any(c != footprint for c in canvases.values()): icons['iconCanvasDimensions'] = canvases
    base_family = json.loads(next(source.glob('family-*.json')).read_text(encoding='utf-8'))
    from .contracts import resource_stem
    stem = resource_stem(design)          # the intake's identity, from the whole ID: a shared suffix never shares names
    budget = allocation(visible or visible_budget(carrier['length']))
    from .contracts import NEW_ITEM_TEXTURE_SIZE
    profile = {k: base_family[k] for k in ('schemaVersion', 'kind', 'materialRoute', 'bakeSize')}
    profile['runtimeTextureSize'] = NEW_ITEM_TEXTURE_SIZE      # not the base contract's: older bases are 1K
    draft = json.loads((handoff/f'{design}.family.json').read_text(encoding='utf-8'))
    profile.update(sourceExport=draft['sourceExport'], family=family_name, nativePackaging='enabled', budgets=budget,
                   allowedAssemblies=[dict.fromkeys('bmt', design)],
                   notes=(f'{design} on the installed {route.carrier.label} carrier (BaseItem {route.carrier.base_item}, {cls}). '
                          f'{budget["visible"]} visible triangles for a {carrier["length"]:.2f} m stock carrier (budget-policy.json melee range).'),
                   resources={'texturePrefix': stem, 'blueprint': stem, 'hak': stem+'h', 'module': stem+'m',
                              'displayName': display_name(design)},
                   native={'baseItem': route.carrier.base_item, 'itemClass': cls, 'modelType': 2,
                           'donors': {p: f'{cls}_{p}_011.mdl' for p in 'bmt'}, 'iconDonors': {p: f'i{cls}_{p}_011.tga' for p in 'bmt'},
                           **icons, 'frame': np.eye(3).tolist(), 'gripOrigin': carrier['gripOrigin'], 'gripLength': grip_length,
                           'stockSpan': carrier['span'], 'axes': {'width': 'Z', 'length': '+Y'},
                           'partAssignments': ({'b': 'butt', 'm': 'grip', 't': 'haft and head'} if route.shape == 'hafted'
                                               else {'b': 'pommel', 'm': 'grip', 't': 'blade and guard'}),
                           'measurementNotes': (f'{measured} measured from the installed {cls} parts by tools/itemkit/carrier.py '
                                                f'({carrier["method"]}, handle run {carrier["handleRun"][0]:.3f}..{carrier["handleRun"][1]:.3f} m). '
                                                'Grip dimensions use the approved Cougar standard. ' + origin_note),
                           'baseitemsSha256': base_family['native']['baseitemsSha256'], 'reviewed': True,
                           'productionStackApproved': False, 'stack': {'path': stack_path.name, 'sha256': sha(stack_path)}})
    name = design.rsplit('-', 1)[0][4:] if design.startswith('sr4-') else design
    path = target/f'family-{name}.json'; require(not path.exists(), path.name+' exists in this wave')
    out = handoff/f'{design}.{wave}-contract.asset.json'; require(not out.exists(), out.name+' exists')
    try:
        with verification_pass('family-contract-'+design):
            path.write_text(json.dumps(profile, indent=2), encoding='utf-8')
            stock = set(); _, resources = native_contract(path, profile, stock=stock)
            held = sibling_models(target.parent, path, cls) | published_names()
            slot = reserve(profile, {n.lower() for n in resources} | held, stock=stock - held, replace_stock=replace_stock)
            profile['resources']['appearanceIndex'] = slot['modelIndex']
            if slot.get('replacesStock'):
                profile['resources']['replacesStock'] = slot['replacesStock']
                profile['notes'] += (f' Appearance slot {slot["modelIndex"]} replaces the base-game {cls} shape {slot["modelIndex"]} colour 1 '
                                     f'({len(slot["replacesStock"])} stock names in resources.replacesStock): slots 1..25 were all taken '
                                     '(user approval 2026-11-15 to replace base-game weapon parts on every carrier).')
            path.write_text(json.dumps(profile, indent=2), encoding='utf-8')
            family(path, validate_native=True)
    except BaseException:
        path.unlink(missing_ok=True)     # nothing pins a contract that never validated: a fixed rerun starts clean
        raise
    manifest = json.loads((handoff/f'{design}.asset.json').read_text(encoding='utf-8'))
    manifest['familyProfile'] = {'path': path.relative_to(handoff).as_posix(), 'sha256': sha(path)}
    out.write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    return {'family': str(path), 'manifest': str(out), 'carrier': carrier, 'budget': budget, 'slot': slot['modelIndex'],
            **({'replacesStock': slot['replacesStock']} if slot.get('replacesStock') else {})}
