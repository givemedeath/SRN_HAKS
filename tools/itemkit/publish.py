"""Publish user-approved itemkit weapons into the normal release packs (srn_weapon, srn_2da) and the comparison module.

    python -m tools.itemkit.publish ITEM=RUN [ITEM=RUN ...] --statement WORDS [--statement WORDS] --review TEXT
                                    --nwn-root DIR [--date YYYY-MM-DD] [--dry-run]

RUN is the item run directory the user approved: it holds the native package (native/attempt-*/native/native.json and its
HAK) and the fixture module whose blueprint shipped with it (fixture/attempt-*/fixture/userdir/modules/*.mod, or one
refixture-*/fixture/userdir/modules/*.mod). Every payload is copied byte for byte; nothing is regenerated.

The command refuses a name already in srn_weapon and, given --nwn-root, a name the installed base game holds unless the
package's contract recorded it as a stock replacement (allocation.replacesStock: `drive contract --replace-stock`); it checks the blueprint against the package (base item and the three
model parts), extends a carrier row's MaxRange only when an appearance number lies above it (that token and nothing
else), records the items, resources, sources and the user's words in docs/items/approved-weapons-v1.json, adds a male
and a female reviewer per blueprint to test-modules/weapon-waves (templates, placed instances, equip lines and the
generated sw_pairs.nss selector table), recompiles the module scripts, rebuilds srn_weapon, srn_2da and the module,
checks every built payload against its source file, refreshes the validation records and regenerates the combat
release manifest. --dry-run surveys and prints the plan without writing anything.

A thrown weapon (its base item names its own row as RangedWeapon) is published like a blade, and the player and its
reviewers get a stack of it. Other ranged weapons are refused.

A firearm is published from its package folder (firearm-package-*: native/native.json, its HAK and
fixture/userdir/modules/*.mod). Its reviewers are given the carrier's ammunition (FIREARM_AMMO). --effects ITEM=DIR
replaces the package's models that DIR holds under the same names with their firing-effect builds (binary, the package
model plus the srn_flash/srn_casing emitters and fire clips); the record keeps the package model's hash as
preEffectsSha256. A spent-case model (srn_shell_*) is a shared effect: the first gun that carries it adds it under
`firearm-effects`; a later gun must carry the same bytes, which are then not added again. So is the picture of a bright
chamber (srn_chrome).

--replace puts firearm packages in the place of published guns (user, 2026-12-23: "recreate all our existing published
guns"). The item keeps its names, its blueprint byte for byte and its hidden parts, so nothing outside srn_weapon has to
change; the record keeps the hashes of what was replaced under the item's `replacements`. No reviewer is added. An item
with several blueprints (the Colt L36's two finishes, the AK-98 with its launcher) is replaced one shown part at a time:
what its other blueprints show stays, so each finish needs its own package and run. A shared
file (srn_chrome) may change too, when every published gun that uses it is replaced in the same run.

A code-built melee weapon (user, 2026-12-31: "Replace the swords") is replaced the same way from the package folder that
`melee_build --package` writes. It carries all three parts (a shield's one), and every other file the published item owns.

The code-built guns' pictures ship as DDS files (user, 2026-12-29): run `python -m tools.itemkit.compress_pictures` after a
publication, which adds TGAs. A package that would take srn_weapon over its size limit is refused before anything is written.

Publishing grants no production acceptance. The user's own words go in --statement; the client-review sentence in --review.
"""
import argparse
import copy
from dataclasses import dataclass, field
from datetime import date as Date
import hashlib
import json
import math
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools import combat_release_manifest as crm  # the repository's GFF and 2DA readers
from tools import shared_tools
from tools.replace_archive import replacing

REPO = Path(__file__).resolve().parents[2]

PUBLICATION = Path('docs/items/approved-weapons-v1.json')
RELEASE_VALIDATION = Path('docs/items/approved-weapon-waves-release-validation.json')
BASEITEMS = Path('srn_2da/baseitems.2da')
WEAPONS = Path('srn_weapon')
MODULE_ROOT = Path('test-modules/weapon-waves')
MODULE = MODULE_ROOT/'module'
MODULE_ARCHIVE = 'sw_weapon_w2.mod'
BUILT = Path('output')
PACK_LIMIT = 1900 * 2**20      # bytes a pack folder may hold: $packLimit of tools/Test-Repository.ps1 (group 6 of the code-built guns passed it unseen, 2026-12-29)
MODULE_BUILT = Path('output/weapon-waves-test')/MODULE_ARCHIVE
PAIRS_INCLUDE = 'sw_pairs.nss'
SCRIPTS = ('c.nss', 'sw_review.nss', 'sw2_enter.nss')
EXT = {3: 'tga', 2002: 'mdl', 2022: 'txi', 2025: 'uti', 2033: 'dds'}      # dds: the BioWare DDS twins of the package's TGAs; txi: a reflection-masked diffuse's environment map
TYPE = {v: k for k, v in EXT.items()}
# The ammunition a firearm reviewer holds, by carrier base item: the variable sw2_enter.nss's Equip() creates it in.
# The script owns the ammunition blueprint and slot; publishing only adds the new blueprint to that line's condition.
FIREARM_AMMO = {61: 'bullets', 6: 'bolts'}
MELEE = 'code-built-melee-weapon'                 # native.json's kind of a melee_build package
THROWN_STACK = 20                                 # copies of a thrown weapon the player and each reviewer get: a throw uses one up
SHARED_CASE = re.compile(r'^srn_(shell_\w+\.(mdl|tga)|chrome\.tga)$')   # the modelled spent case a gun's emitter throws; the bright chamber's picture
SHARED_EFFECTS = 'firearm-effects'                # the record's owner of what several guns use (sharedResourceItems)
FIREARM_EFFECTS_DOC = 'docs/items/firearm-fx-pilot.md'
GROUP_SIZE = 5                 # reviewer tags end in one digit 0-4 (sw<N>_m<i>)
# Reviewer rows of the comparison area, (male y, female y): the southern row (sw3_ to sw7_), then the sw1_ and sw2_
# rows, which hold five pairs each and have room for more. New groups fill them in this order (user, 2026-11-13:
# "Fill sw1_/sw2_ rows" once the southern row was full). With all three full at 21 pairs (wave 10, 2026-12-11) new rows
# go north of the inspection spot c.nss's Arrange() jumps a selected pair to (INSPECTION, the player behind them): 16 m
# past the third row, two steps clear of the spot (parked reviewers stand still; only the selected pair walks, south
# from the spot), then 12 m apart as before. The inspection camera looks north over them (CAMERA), so a northern row
# starts outside its view. With all six full at 91 pairs (wave 13, 2026-12-22) the area was widened eastward from 80 to
# 160 m: every row runs on past x 75, no reviewer moved, and the new places are south of the camera or far outside its view.
ROWS = ((5.0, 9.0), (15.0, 19.0), (27.0, 31.0), (47.0, 51.0), (59.0, 63.0), (71.0, 75.0))
INSPECTION = ((10.8, 39.0), (13.2, 39.0), (12.0, 37.0))   # c.nss: the male, the female and the player
# c.nss SetCameraFacing(90.0,5.5,65.0) from the player: 5.5 m back at 65 degrees, facing north; a spot is in view when it
# lies north of the camera within CAMERA_SPREAD (tan of the half view angle, 45 degrees) of its line, plus half a step.
CAMERA = (12.0, round(37.0 - 5.5 * math.sin(math.radians(65.0)), 2))
CAMERA_SPREAD = 1.0
ROW_Y = {'m': ROWS[0][0], 'f': ROWS[0][1]}   # the southern row
ROW_START = 5.0
ROW_STEP = 3.5
TILE = 10.0
REVIEWER = re.compile(r'^sw([1-9]\d*)_([mf])([0-4])$')   # no leading zero: the scripts read the literal prefix
WORDS = ('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen '
         'seventeen eighteen nineteen').split()
TENS = 'twenty thirty forty fifty sixty seventy eighty ninety'.split()


class PublishError(ValueError):
    pass


def require(ok, message):
    if not ok: raise PublishError(message)


def sha(data): return hashlib.sha256(data).hexdigest()


def number_word(n):
    require(0 <= n < 1000, f'No word for {n}')
    if n >= 100: return WORDS[n // 100] + ' hundred' + (' ' + number_word(n % 100) if n % 100 else '')
    if n < 20: return WORDS[n]
    tens, ones = divmod(n, 10)
    return TENS[tens - 2] + ('-' + WORDS[ones] if ones else '')


def read_erf(source):
    """{(resref, type): bytes} of a HAK/MOD/ERF V1.0 archive (a path or its bytes)."""
    data = source if isinstance(source, bytes) else Path(source).read_bytes()
    require(len(data) >= 160 and data[4:8] == b'V1.0', f'Not an ERF V1.0 archive: {source if not isinstance(source, bytes) else "bytes"}')
    count = struct.unpack_from('<I', data, 16)[0]; keys, resources = struct.unpack_from('<II', data, 24)
    out = {}
    for i in range(count):
        resref, resource, kind = struct.unpack_from('<16sIH', data, keys + 24*i)
        require(resource < count, f'ERF key {i} names resource {resource} of {count}')
        offset, size = struct.unpack_from('<II', data, resources + 8*resource)     # the key's own resource ID, not its position
        out[(resref.rstrip(b'\0').decode('ascii').lower(), kind)] = data[offset:offset + size]
    return out


def load_exact(path):
    """JSON plus the ensure_ascii setting that reproduces its bytes (indent 2, trailing newline), so a rewrite keeps the format."""
    raw = Path(path).read_bytes(); data = json.loads(raw)
    for ascii_only in (False, True):
        if (json.dumps(data, indent=2, ensure_ascii=ascii_only) + '\n').encode('utf-8') == raw: return data, ascii_only
    raise PublishError(f'{path} is not in the indent-2 JSON form this command rewrites')


def dump(path, data, ascii_only):
    Path(path).write_bytes((json.dumps(data, indent=2, ensure_ascii=ascii_only) + '\n').encode('utf-8'))


@dataclass
class Package:
    item: str
    run: Path
    name: str
    blueprint: str
    base_item: int
    appearance: int
    hak: Path
    module: Path
    files: dict = field(default_factory=dict)     # srn_weapon file name -> (bytes, source archive)
    replaces_stock: list = field(default_factory=list)   # base-game names the contract's stock slot overrides
    archives: dict = field(default_factory=dict)  # source archive name -> sha256, hashed once by survey
    melee: bool = False                           # a code-built melee weapon's package (melee_build --package): only replaces a published one
    firearm: bool = False                         # published from a firearm package; its reviewers hold ammunition
    thrown: bool = False                          # its base item is its own ammunition (set by plan); handed out in a stack
    effects: dict = field(default_factory=dict)   # file name -> the firing-effect build that ships in its place
    shared: list = field(default_factory=list)    # hidden placeholder models another design ships (firearms.plan)


def one(paths, what):
    paths = sorted(paths)
    require(len(paths) == 1, f'Expected one {what}, found {len(paths)}: {[str(p) for p in paths]}')
    return paths[0]


def survey(item, run):
    """The approved package of one run: verified HAK, its resources and the blueprint from the fixture module."""
    run = Path(run)
    if (run/'native/native.json').is_file(): return survey_firearm(item, run)
    native_path = one(run.glob('native/attempt-*/native/native.json'), f'native.json under {run}')
    native = json.loads(native_path.read_text(encoding='utf-8'))
    hak = native_path.parent/Path(native['hak']['path']).name
    require(hak.is_file(), f'{item}: native HAK missing: {hak}')
    hak_bytes = hak.read_bytes()
    require(sha(hak_bytes) == native['hak']['sha256'], f'{item}: native HAK missing or changed: {hak}')
    modules = sorted(run.glob('fixture/attempt-*/fixture/userdir/modules/*.mod')) or sorted(run.glob('refixture-*/fixture/userdir/modules/*.mod'))
    module = one(modules, f'fixture module under {run}')
    blueprint = native['identity']['blueprint']
    module_bytes = module.read_bytes()
    uti = read_erf(module_bytes).get((blueprint, 2025))
    require(uti is not None, f'{item}: {module.name} has no blueprint {blueprint}.uti')
    fields = crm.parse_gff(uti)
    models = native['allocation']['models']
    require(set(models) == {'b', 'm', 't'}, f'{item}: this command publishes three-part (b/m/t) weapons; the package has {sorted(models)}')
    parts = [int(models[p].rsplit('_', 1)[1]) for p in ('b', 'm', 't')]
    require(fields.get('BaseItem') == native['baseItem'], f'{item}: blueprint base item {fields.get("BaseItem")} != package {native["baseItem"]}')
    require(len(set(parts)) == 1 and all(fields.get(f'ModelPart{i}') == parts[0] for i in (1, 2, 3)),
            f'{item}: blueprint model parts do not match the package models {models}')
    package = Package(item, run, native['identity']['displayName'], blueprint, native['baseItem'], parts[0], hak, module,
                      archives={hak.name: sha(hak_bytes), module.name: sha(module_bytes)},
                      replaces_stock=list(native['allocation'].get('replacesStock', [])))
    for (resref, kind), body in read_erf(hak_bytes).items():
        require(kind in EXT, f'{item}: unexpected resource type {kind} in {hak.name}')
        package.files[f'{resref}.{EXT[kind]}'] = (body, hak.name)
    package.files[f'{blueprint}.uti'] = (uti, module.name)
    stray = sorted(n for n in package.replaces_stock if n not in package.files)
    require(not stray, f'{item}: the recorded stock replacement names files the package does not carry: {stray}')
    alone = sorted(n for n in package.files if n.endswith('.dds') and n[:-4]+'.tga' not in package.files)
    require(not alone, f'{item}: a DDS file is published only as the twin of the package\'s own TGA: {alone}')
    bad = dds_problems({n: body for n, (body, _) in package.files.items()})
    require(not bad, f'{item}: DDS twins that are not sound BioWare DDS copies of their TGA: {bad}')
    return package


def survey_firearm(item, run):
    """The approved firearm package: its verified HAK (the private base-item table left out) and its own blueprint.
    A firearm shows one part and hides two placeholders, so its three part numbers differ; the highest is the
    appearance its carrier row must reach."""
    native = json.loads((run/'native/native.json').read_text(encoding='utf-8'))
    if native.get('kind') == MELEE: return survey_melee(item, run, native)
    hak = run/'native'/Path(native['hak']['path']).name
    require(hak.is_file(), f'{item}: native HAK missing: {hak}')
    hak_bytes = hak.read_bytes()
    require(sha(hak_bytes) == native['hak']['sha256'], f'{item}: native HAK missing or changed: {hak}')
    require(native['baseItem'] in FIREARM_AMMO, f'{item}: no ammunition is known for carrier base item {native["baseItem"]}')
    module = one(run.glob('fixture/userdir/modules/*.mod'), f'fixture module under {run}')
    blueprint = native['identity']['blueprint']; resources = read_erf(hak_bytes)
    uti = resources.get((blueprint, 2025))
    require(uti is not None, f'{item}: {hak.name} has no blueprint {blueprint}.uti')
    # One blueprint per published item: the record, the reviewers and the carrier row are planned from this one alone.
    others = sorted(resref for resref, kind in resources if kind == 2025 and resref != blueprint)
    require(not others, f'{item}: the package carries more colour variants ({others}) than this command publishes; package each finish on its own')
    fields = crm.parse_gff(uti); prefix = native['allocation']['itemClass']
    require(fields.get('BaseItem') == native['baseItem'], f'{item}: blueprint base item {fields.get("BaseItem")} != package {native["baseItem"]}')
    parts = [fields.get(f'ModelPart{i}') for i in (1, 2, 3)]
    require(all(type(number) is int for number in parts), f'{item}: blueprint {blueprint} lacks a ModelPart field: {parts}')
    missing = [f'{prefix}_{slot}_{number:03}' for slot, number in zip('bmt', parts) if (f'{prefix}_{slot}_{number:03}', 2002) not in resources]
    # firearms.plan writes no placeholders once the shared invisible pair ships: the hidden parts are then another
    # design's, which srn_weapon or another package of this run must carry (checked in plan).
    slot = native['allocation'].get('slot')
    hidden = {f'{prefix}_{s}_{number:03}' for s, number in zip('bmt', parts) if s != slot}
    shared = missing if slot in ('b', 'm', 't') and not native['allocation'].get('placeholders') else []
    require(not missing or (shared and set(missing) <= hidden),
            f'{item}: the blueprint shows models the package does not carry: {missing}')
    package = Package(item, run, native['identity']['displayName'], blueprint, native['baseItem'], max(parts), hak, module,
                      archives={hak.name: sha(hak_bytes)}, firearm=True, shared=shared, replaces_stock=list(native['allocation'].get('replacesStock', [])))
    for (resref, kind), body in resources.items():
        if kind == 2017 and resref == 'baseitems': continue         # the package's private table; the release has its own
        require(kind in EXT, f'{item}: unexpected resource type {kind} in {hak.name}')
        package.files[f'{resref}.{EXT[kind]}'] = (body, hak.name)
    alone = sorted(n for n in package.files if n.endswith('.dds') and n[:-4]+'.tga' not in package.files)
    require(not alone, f'{item}: a DDS file is published only as the twin of the package\'s own TGA: {alone}')
    bad = dds_problems({n: body for n, (body, _) in package.files.items()})
    require(not bad, f'{item}: DDS twins that are not sound BioWare DDS copies of their TGA: {bad}')
    return package


def survey_melee(item, run, native):
    """The package of a code-built melee weapon: its verified HAK, whose blueprint shows compiled models it carries:
    three parts, or a shield's one. `projectiles` in native.json names models that only fly and have no icon."""
    hak = run/'native'/Path(native['hak']['path']).name
    require(hak.is_file() and sha(hak.read_bytes()) == native['hak']['sha256'], f'{item}: native HAK missing or changed: {hak}')
    require(native['item'] == item, f'{item}: the package is of {native["item"]}')
    resources = read_erf(hak); odd = sorted(f'{n}.{EXT.get(k, k)}' for n, k in resources if EXT.get(k) not in ('mdl', 'tga', 'txi', 'uti')); require(not odd, f'{item}: unexpected resources in {hak.name}: {odd}')
    blueprint = native['blueprint']; found = [n for n, k in resources if EXT[k] == 'uti']; require(found == [blueprint], f'{item}: the package carries the blueprints {found}, not {blueprint} alone')
    fields = crm.parse_gff(resources[blueprint, TYPE['uti']]); parts = [fields.get(f'ModelPart{i}') for i in (1, 2, 3)]; prefix = native['itemClass']
    require(fields.get('BaseItem') == native['baseItem'] and all(type(n) is int for n in parts), f'{item}: blueprint {blueprint} does not show {prefix} of base item {native["baseItem"]}')
    models = {n: body for (n, k), body in resources.items() if EXT[k] == 'mdl'}; pictures = {n for n, k in resources if EXT[k] == 'tga'}
    shown = [f'{prefix}_{parts[0]:03}'] if parts[1:] == [0, 0] else [f'{prefix}_{slot}_{number:03}' for slot, number in zip('bmt', parts)]; flying = set(native.get('projectiles', []))
    missing = [n for n in [*shown, *sorted(flying)] if n not in models]; require(not missing, f'{item}: the blueprint shows models the package does not carry: {missing}')
    plain = sorted(n for n, body in models.items() if not body.startswith(b'\0\0\0\0')); require(not plain, f'{item}: models that are not compiled: {plain}')
    bare = sorted(n for n in models if n not in flying and f'i{n}' not in pictures); require(not bare, f'{item}: models without an inventory icon: {bare}')
    icons = {f'i{n}' for n in models}; unseen = {n for n, body in models.items() if len(body) <= PLACEHOLDER and n in shown and n != shown[len(shown) // 2]}      # a chain's two empty parts
    dark = sorted(n for n, body in models.items() if n not in unseen and not any(t.encode() in body.lower() for t in pictures - icons)); require(not dark, f'{item}: models that name no picture of the package: {dark}')
    package = Package(item, run, native['displayName'], blueprint, native['baseItem'], max(parts), hak, run/'native/native.json', archives={hak.name: sha(hak.read_bytes())}, melee=True, replaces_stock=list(native.get('replacesStock', [])))
    package.files = {f'{n}.{EXT[k]}': (body, hak.name) for (n, k), body in resources.items()}; stray = sorted(set(package.replaces_stock) - set(package.files))
    require(not stray, f'{item}: the recorded stock replacement names files the package does not carry: {stray}'); return package


def with_effects(package, folder):
    """Bind the firing-effect builds in `folder` to the package models of the same names."""
    found = {f.name: f.read_bytes() for f in sorted(Path(folder).glob('*.mdl')) if f.name in package.files}
    require(package.firearm and found, f'{package.item}: --effects needs a firearm package and a model of its own in {folder}')
    for name, body in found.items():
        require(body.startswith(b'\0\0\0\0') and b'srn_flash' in body and b'srp_' not in body,
                f'{package.item}: {name} is not a compiled firing-effect model')
    package.effects = found
    return package


def dds_problems(files):
    """{name: problem} for each DDS in {file name: bytes} that is not a whole-mip BioWare DDS the size of its TGA."""
    from tools.itemkit.dds import twin_problem
    out = {}
    for name, body in files.items():
        if name.endswith('.dds'):
            problem = twin_problem(body, files[name[:-4]+'.tga']) if name[:-4]+'.tga' in files else 'no TGA beside it'
            if problem: out[name] = problem
    return out


def material_textures(path):
    """The DDS names, in small letters, that a material (.mtr) reads."""
    return {re.sub(r'\.(dds|tga)$', '', m[1].lower()) + '.dds' for m in re.finditer(r'(?mi)^\s*texture\d+\s+(\S+)', Path(path).read_text(encoding='latin-1'))}


def compressed_pictures(pub):
    """{name: (width, height)} of the pictures that ship as a DDS alone (compress_pictures.py): the record names their originals."""
    return {Path(r['path']).name: tuple(r['compressedFrom']['size']) for r in pub['resources'] if 'compressedFrom' in r}


def folder_dds_problems(folder, compressed=None):
    """(DDS names, dds_problems) for every DDS in a pack folder: each DDS read in full (its length is checked), only
    the 18-byte header of its TGA, both matched by name in any case. A DDS that a material (.mtr) in the folder names
    is a PBR map (the PBR upfit's standard DDS, its TGA kept as the fallback), not a twin, and is left out. One in
    `compressed` (compressed_pictures) ships alone: it is checked against its original's recorded size, and must have no TGA."""
    from tools.itemkit.dds import bioware_dds
    files = {p.name.lower(): p for p in Path(folder).iterdir() if p.is_file()}
    materials = set()
    for n, path in files.items():
        if n.endswith('.mtr'): materials |= material_textures(path)
    dds = {n: p.read_bytes() for n, p in files.items() if n.endswith('.dds') and n not in materials}
    def header(path):
        with open(path, 'rb') as f: return f.read(18)
    tgas = {n[:-4]+'.tga': header(files[n[:-4]+'.tga']) for n in dds if n[:-4]+'.tga' in files}
    alone = {n.lower(): size for n, size in (compressed or {}).items()}; bad = dds_problems({n: b for n, b in {**dds, **tgas}.items() if n not in alone})
    for n, size in alone.items():
        if n not in dds: bad[n] = 'recorded as a compressed picture and not in the folder'; continue
        try: found = bioware_dds(dds[n])[:2]
        except ValueError as error: bad[n] = str(error); continue
        if found != size: bad[n] = f'{found[0]}x{found[1]} differs from its original {size[0]}x{size[1]}'
        elif n[:-4]+'.tga' in files: bad[n] = 'a compressed picture with a TGA beside it'
    return sorted(dds), bad


def stock_names(nwn_root):
    """The resource names of the installed base game (its data and lang/en/data KEY indexes, as the stock namespace binds)."""
    from tools.itemkit.native_stack import key_names
    root = Path(nwn_root); keys = sorted([*(root/'data').glob('*.key'), *(root/'lang/en/data').glob('*.key')])
    require(keys, f'No KEY index under {root}/data: --nwn-root must be the NWN:EE install')
    return set().union(*(key_names(k) for k in keys))


def stock_overrides(packages, stock):
    """{item: [names]} of package files that override the base game; refused unless the contract recorded each one."""
    out = {}
    for p in packages:
        hits = sorted(n for n in p.files if n in stock)
        undeclared = sorted(set(hits) - set(p.replaces_stock))
        require(not undeclared, f'{p.item}: would override base-game resources its contract did not record as a stock '
                                f'replacement (drive contract --replace-stock): {undeclared}')
        if hits: out[p.item] = hits
    return out


def table_row(lines, row):
    for index, line in enumerate(lines):
        tokens = line.split()
        if tokens and tokens[0] == str(row).encode(): return index
    raise PublishError(f'baseitems.2da has no row {row}')


def maxrange_needs(repo, packages):
    """{row: (current, required)} for carrier rows whose MaxRange lies below a new appearance number."""
    header, rows = crm.parse_2da((repo/BASEITEMS).read_text(encoding='latin-1'))
    needs = {}
    for p in packages:
        current = int(rows[p.base_item]['MaxRange'])            # plan() has checked every base item is a row
        minimum = rows[p.base_item].get('MinRange', '****')
        require(minimum == '****' or p.appearance >= int(minimum),
                f'{p.item}: appearance {p.appearance} is below row {p.base_item} MinRange {minimum}')
        if p.appearance > max(current, needs.get(p.base_item, (0, 0))[1]): needs[p.base_item] = (current, p.appearance)
    return needs


def extend_maxrange(table, needs):
    """The table bytes with only the MaxRange token of each needed row replaced; every other byte is kept."""
    lines = table.split(b'\n'); column = lines[2].split().index(b'MaxRange') + 1
    for row, (current, required) in needs.items():
        index = table_row(lines, row); line = lines[index]
        spans = [m.span() for m in re.finditer(rb'\S+', line)]; start, end = spans[column]
        require(int(line[start:end]) == current, f'Row {row} MaxRange changed while publishing')
        new = str(required).encode(); width = end - start
        if len(new) <= width: line = line[:start] + new + b' '*(width - len(new)) + line[end:]
        else:                                         # take padding after the token, keeping at least one space before the next
            extra = len(new) - width
            require(line[end:end + extra + 1] == b' '*(extra + 1), f'Row {row}: no padding to widen MaxRange to {required}')
            line = line[:start] + new + line[end + extra:]
        lines[index] = line
    return b'\n'.join(lines)


# --- comparison module -------------------------------------------------------------------------------------------

def groups_of(tags):
    """[(prefix, size)] of the placed reviewer groups in selector order, checked to be complete male/female pairs."""
    seen = {}
    for tag in tags:
        match = REVIEWER.match(tag)
        if match: seen.setdefault(int(match[1]), set()).add((match[2], int(match[3])))
    groups = []
    for number in sorted(seen):
        size = len({i for _, i in seen[number]})
        require(seen[number] == {(s, i) for s in 'mf' for i in range(size)}, f'Reviewer group sw{number}_ is not complete pairs 0..{size - 1}')
        groups.append((f'sw{number}_', size))
    require([int(p[2:-1]) for p, _ in groups] == list(range(1, len(groups) + 1)), 'Reviewer groups must be sw1_, sw2_, ... without gaps')
    return groups


def pairs_include(groups):
    """The generated NWScript selector table both c.nss and sw_review.nss include."""
    start, starts = 0, []
    for prefix, size in groups: starts.append((prefix, start, size)); start += size
    lines = ['// Generated by tools.itemkit.publish from the placed reviewers (sr_it_floor.git); do not edit by hand.',
             f'int SwPairCount(){{return {start};}}',
             'int SwGroupStart(string prefix){' + ''.join(f'if(prefix=="{p}")return {s};' for p, s, _ in starts) + 'return -1;}',
             'string SwPairPrefix(int pair){' + ''.join(f'if(pair<{s + n})return "{p}";' for p, s, n in starts) + 'return "";}']
    return '\n'.join(lines) + '\n'


def plan_pairs(creatures, packages, area_width, area_height=None, obstacles=()):
    """New reviewer tags and positions: groups of up to five after the last group. Each group stands together in the
    first row (ROWS order) with room for all of it, after that row's last reviewer. A group no row takes whole is split:
    its first pairs go where the most of them stand together, the rest likewise. A row is skipped when it lies
    past the area's far edge, or when any of the group's spots is within half a step of another object
    (`obstacles`: (x, y) of the area's placeables, doors, triggers, waypoints, stores and other creatures), or when it
    is in the inspection camera's view (CAMERA): an empty northern row starts past it."""
    groups = groups_of(c['Tag']['value'] for c in creatures)
    placed = [c for c in creatures if REVIEWER.match(c['Tag']['value'])]
    require(placed, 'No reviewers are placed in the comparison area to continue from')
    seen = lambda x, y: y > CAMERA[1] and abs(x - CAMERA[0]) < (y - CAMERA[1]) * CAMERA_SPREAD + ROW_STEP / 2
    def first_clear(row):                            # an empty row's first spot: the first one out of the camera's view
        x = ROW_START
        while any(seen(x, y) for y in row): x += ROW_STEP
        return x
    free = {}
    for male, female in ROWS:
        xs = [c['XPosition']['value'] for c in placed if c['YPosition']['value'] in (male, female)]   # either line
        free[male, female] = max(xs) + ROW_STEP if xs else first_clear((male, female))
    clear = lambda x, y: not seen(x, y) and all(math.hypot(x - ox, y - oy) >= ROW_STEP / 2 for ox, oy in obstacles)
    def fits(row, size):
        xs = [free[row] + ROW_STEP * i for i in range(size)]
        return (xs[-1] <= area_width - ROW_STEP and (area_height is None or max(row) <= area_height - ROW_STEP)
                and all(clear(x, y) for x in xs for y in row))
    number = len(groups) + 1; pairs = []
    for start in range(0, len(packages), GROUP_SIZE):
        # c.nss and sw_review.nss read a reviewer's group up to its first underscore (sw10_ on; they read four characters,
        # sw1_ to sw9_, until wave 6 placed the tenth group, 2026-11-15). A tag stays within NWN's 32 characters.
        require(number <= 99, f'Reviewer group sw{number}_ is past what the module selector reads (sw1_ to sw99_)')
        group = packages[start:start + GROUP_SIZE]
        index = 0
        while index < len(group):
            size, row = next(((n, r) for n in range(len(group) - index, 0, -1) for r in ROWS if fits(r, n)), (0, None))
            require(size, f'No room left in the comparison rows for {len(group) - index} reviewer pairs from {group[index].item}')
            for index in range(index, index + size):
                pairs.append({'package': group[index], 'prefix': f'sw{number}_', 'index': index, 'x': free[row],
                              'y': {'m': row[0], 'f': row[1]}})
                free[row] += ROW_STEP
            index += 1
        number += 1
    return groups, pairs


def reviewer_plan(repo, packages):
    """plan_pairs on the module as it stands, read with the repository's own GFF reader: no tool and no write needed."""
    module = repo/MODULE; git = module/'sr_it_floor.git'
    require(git.is_file(), f'No comparison module area at {git}')
    area = crm.parse_gff(git.read_bytes()); are = crm.parse_gff((module/'sr_it_floor.are').read_bytes())
    creatures = [{k: {'value': c[k]} for k in ('Tag', 'XPosition', 'YPosition')} for c in area['Creature List']]
    obstacles = [(c['XPosition'], c['YPosition']) for c in area['Creature List'] if not REVIEWER.match(c['Tag'])]
    for key in ('Placeable List', 'Door List', 'TriggerList', 'WaypointList', 'StoreList', 'SoundList', 'Encounter List'):
        for o in area.get(key) or []:
            x, y = o.get('XPosition', o.get('X')), o.get('YPosition', o.get('Y'))
            if isinstance(x, (int, float)) and isinstance(y, (int, float)): obstacles.append((x, y))
    height = are.get('Height')
    return plan_pairs(creatures, packages, are['Width']*TILE, None if height is None else height*TILE, obstacles)


def reviewer(template, tag, name, sex, x, y):
    """A template/instance copy for one reviewer: tag, resref, name and position (x, y: its row's male or female y)."""
    record = copy.deepcopy(template)
    record['Tag']['value'] = tag; record['TemplateResRef']['value'] = tag
    record['FirstName']['value'] = {'0': f'{name} / {"male" if sex == "m" else "female"}'}
    record['XPosition']['value'] = x; record['YPosition']['value'] = y
    return record


def enter_script(text, pairs, total):
    """sw2_enter.nss with the new blueprints given to the player, the new reviewers equipped and the pair count updated."""
    eol = '\r\n' if '\r\n' in text else '\n'      # the module scripts are stored -text with CRLF; keep the file's own endings
    lines = text.split(eol)
    give = next((i for i, l in enumerate(lines) if re.match(r'CreateItemOnObject\("[^"]+",pc\);SetLocalInt\(pc,"SW2_ITEMS"', l)), None)
    require(give is not None, 'sw2_enter.nss: the line that gives the player the last item and sets SW2_ITEMS was not found')
    lines[give:give] = [f'CreateItemOnObject("{p["package"].blueprint}",pc{f",{THROWN_STACK}" if p["package"].thrown else ""});' for p in pairs]
    equips = [i for i, l in enumerate(lines) if l.startswith('Equip("')]
    require(equips, 'sw2_enter.nss: no reviewer Equip lines were found'); tell = equips[-1] + 1
    lines[tell:tell] = [f'Equip("{p["prefix"]}{s}{p["index"]}","{p["package"].blueprint}",INVENTORY_SLOT_RIGHTHAND,0);' for p in pairs for s in 'mf']
    text = eol.join(lines)
    for p in pairs:
        if p['package'].thrown:
            # Equip() hands out one of each item except the names on this line.
            text, count = re.subn(rf'(int count=1;if\(name=="[^)]+")(\)count={THROWN_STACK};)', lambda m: f'{m[1]}||name=="{p["package"].blueprint}"{m[2]}', text)
            require(count == 1, 'sw2_enter.nss: the line that hands out a stack of a thrown weapon was not found once')
        if not p['package'].firearm: continue
        # Equip() hands out ammunition by blueprint name: add this one to its carrier's condition.
        kind = FIREARM_AMMO[p['package'].base_item]
        text, count = re.subn(r'(name=="[^"]+")(\) \{object ' + kind + '=)', lambda m: f'{m[1]}||name=="{p["package"].blueprint}"{m[2]}', text)
        require(count == 1, f'sw2_enter.nss: the line that hands out {kind} was not found once')
    text, count = re.subn(r'SendMessageToPC\(pc,"[A-Za-z -]+ weapon/finish NPC pairs',
                          f'SendMessageToPC(pc,"{number_word(total).capitalize()} weapon/finish NPC pairs', text)
    require(count == 1, 'sw2_enter.nss: the pair-count message was not found once')
    return text


class Tools:
    def __init__(self, repo, nwn_root):
        self.repo, self.nwn_root = repo, nwn_root
        self.path = {name: shared_tools.resolve_tool(name, repo)['path'] for name in ('gff', 'script_comp', 'erf')}

    def run(self, name, *args, cwd=None):
        done = subprocess.run([self.path[name], *map(str, args)], cwd=cwd, capture_output=True, text=True)
        require(done.returncode == 0, f'{name} failed: {done.stdout[-2000:]}{done.stderr[-2000:]}')
        return done.stdout

    def to_json(self, path, folder):
        target = Path(folder)/(Path(path).name + '.json'); self.run('gff', '-i', path, '-o', target)
        return json.loads(target.read_text(encoding='utf-8'))

    def to_gff(self, data, path, folder):
        source = Path(folder)/(Path(path).name + '.json'); source.write_text(json.dumps(data), encoding='utf-8')
        self.run('gff', '-i', source, '-l', 'json', '-k', 'gff', '-o', path)

    def compile(self, folder, scripts):
        with tempfile.TemporaryDirectory() as user:
            self.run('script_comp', '--root', self.nwn_root, '--userdirectory', user, '--no-ovr', '-d', '.', '-c', *scripts, cwd=folder)


def add_reviewers(repo, planned, tools, work):
    """Reviewer templates and instances, equip lines and the selector table for the layout reviewer_plan checked
    before any write; returns the new tags and the pair total."""
    module = repo/MODULE; groups, pairs = planned
    git = tools.to_json(module/'sr_it_floor.git', work)
    creatures = git['Creature List']['value']
    last = groups[-1][0]
    templates = {s: tools.to_json(module/f'{last}{s}0.utc', work) for s in 'mf'}
    placed = {c['Tag']['value']: c for c in creatures}
    for p in pairs:
        for s in 'mf':
            tag = f'{p["prefix"]}{s}{p["index"]}'
            require(tag not in placed and not (module/f'{tag}.utc').exists(), f'Reviewer {tag} already exists')
            tools.to_gff(reviewer(templates[s], tag, p['package'].name, s, p['x'], p['y'][s]), module/f'{tag}.utc', work)
            creatures.append(reviewer(placed[f'{last}{s}0'], tag, p['package'].name, s, p['x'], p['y'][s]))
    tools.to_gff(git, module/'sr_it_floor.git', work)
    groups = groups_of(c['Tag']['value'] for c in creatures); total = sum(n for _, n in groups)
    (module/PAIRS_INCLUDE).write_bytes(pairs_include(groups).encode('ascii'))
    enter = module/'sw2_enter.nss'
    enter.write_bytes(enter_script(enter.read_bytes().decode('ascii'), pairs, total).encode('ascii'))
    tools.compile(module, SCRIPTS)
    return [f'{p["prefix"]}{s}{p["index"]}' for p in pairs for s in 'mf'], total


# --- packs, payload checks and records ---------------------------------------------------------------------------

def rebuild(repo, tools):
    shell = shutil.which('pwsh') or shutil.which('powershell')
    require(shell, 'PowerShell is needed to run tools/Build-Haks.ps1')
    done = subprocess.run([shell, '-NoProfile', '-Command', "& ./tools/Build-Haks.ps1 -Pack @('srn_weapon','srn_2da') -SkipTlk"],
                          cwd=repo, capture_output=True, text=True)
    require(done.returncode == 0, 'Build-Haks failed: ' + done.stdout[-2000:] + done.stderr[-2000:])
    with replacing(repo/MODULE_BUILT) as built:
        tools.run('erf', '-c', '-e', 'MOD', '-f', built, repo/MODULE)
        listed = sorted(line.strip() for line in tools.run('erf', '-t', '-f', built).splitlines() if line.strip())
        require(listed == sorted(p.name for p in (repo/MODULE).iterdir() if p.is_file()), f'{MODULE_ARCHIVE} does not hold exactly the files of its folder')


def payload_exact(archive, folder, suffixes):
    """Every archive entry equals a source file of the folder and every source file is in the archive."""
    entries = sorted(read_erf(archive).values())
    sources = sorted(p.read_bytes() for p in Path(folder).iterdir() if p.is_file() and p.suffix.lower() in suffixes)
    return entries == sources, len(entries)


def effects_text(model):
    """What a compiled effect model shows when it fires, read from its emitter and texture names: not every gun ejects
    casings, and some only puff gas (`fxpa_smoke01` with no `fxpa_flare` flash)."""
    data = model.lower()
    flash, smoke, casing = b'fxpa_flare' in data, b'fxpa_smoke01' in data, b'srn_casing' in data
    muzzle = 'muzzle flash' if flash else 'gas puff, no muzzle flash' if smoke else 'srn_flash emitters'
    return f'{FIREARM_EFFECTS_DOC} ({muzzle}{" and smoke" if flash and smoke else ""}; ' \
           f'{"casing emitters" if casing else "no casings"}; with their detonate clips)'


def update_publication(repo, packages, needs, statements, review, policy, overrides=None):
    path = repo/PUBLICATION; pub, ascii_only = load_exact(path)
    families = {f['baseItemId']: f['id'] for f in pub['groupingPlan']['families']}
    for p in packages:
        require(p.base_item in families, f'{p.item}: base item {p.base_item} is not in the grouping plan')
        # The record's order: the item's package files by name, then its blueprint.
        replaced = set((overrides or {}).get(p.item, ()))
        for name, (body, archive) in sorted(p.files.items(), key=lambda f: (f[0].endswith('.uti'), f[0])):
            shipped = p.effects.get(name, body)
            shared = p.firearm and SHARED_CASE.match(name)
            require(not shared or SHARED_EFFECTS in pub.get('sharedResourceItems', []), f'The record has no shared owner {SHARED_EFFECTS} for {name}')
            pub['resources'].append({'item': SHARED_EFFECTS if shared else p.item, 'sourceArchive': archive, 'sourceResource': name, 'approvedSourceSha256': sha(body),
                                     'path': f'{WEAPONS.as_posix()}/{name}', 'sha256': sha(shipped), 'bytes': len(shipped),
                                     'resourceType': TYPE[name.rsplit('.', 1)[1]], **({'replacesStock': True} if name in replaced else {}),
                                     **({'preEffectsSha256': sha(body), 'firearmEffects': effects_text(shipped)} if name in p.effects else {})})
        pub['items'].append({'id': p.item, 'name': p.name, 'blueprints': [p.blueprint], 'sourceArchive': p.hak.name,
                             'status': 'user-approved', 'family': families[p.base_item],
                             **({'replacesStock': p.replaces_stock} if p.replaces_stock else {}),
                             **({'sharedPlaceholders': sorted(f'{m}.mdl' for m in p.shared)} if p.shared else {})})
        pub['sources'].update(p.archives)
    pub['approvalEvidence']['userStatements'] += [s for s in statements if s not in pub['approvalEvidence']['userStatements']]
    pub['clientReview'] += ' ' + review
    pub['blueprintPublicationPolicy'] += ' ' + policy
    if needs:
        table = sha((repo/BASEITEMS).read_bytes())
        for r in pub['resources']:
            if r['path'] == BASEITEMS.as_posix(): r['sha256'] = table
        pub['displayTable']['overrideSha256'] = table
        rows = {r['baseItem']: r for r in pub['additionalDisplayRows']}
        for row, (current, required) in sorted(needs.items()):
            if row == pub['displayTable']['baseItem']: pub['displayTable']['changes']['MaxRange']['after'] = str(required)
            elif row in rows: rows[row]['changes']['MaxRange']['after'] = str(required)
            else: pub['additionalDisplayRows'].append({'baseItem': row, 'changes': {'MaxRange': {'before': str(current), 'after': str(required)}}})
    dump(path, pub, ascii_only)
    return pub


def update_records(repo, packages, needs, statements, tags, total, today, replace=False):
    weapons = repo/WEAPONS; built = {}
    for archive, folder, suffixes in ((repo/BUILT/'srn_weapon.hak', weapons, ('.tga', '.mdl', '.uti', '.dds', '.txi', '.mtr')),
                                      (repo/BUILT/'srn_2da.hak', repo/'srn_2da', ('.2da',)),
                                      (repo/MODULE_BUILT, repo/MODULE, None)):
        if suffixes is None: suffixes = tuple({p.suffix.lower() for p in Path(folder).iterdir() if p.is_file()})
        exact, count = payload_exact(archive, folder, suffixes)
        require(exact, f'{archive.name} does not carry exactly the files of {folder}')
        built[archive.name] = {'resources': count, 'sha256': sha(archive.read_bytes())}
    pub, _ = load_exact(repo/PUBLICATION)
    compressed = compressed_pictures(pub); dds, bad = folder_dds_problems(weapons, compressed)
    require(not bad, f'srn_weapon holds DDS twins that are not sound BioWare DDS copies of their TGA: {bad}')
    path = repo/RELEASE_VALIDATION; rv, ascii_only = load_exact(path)
    rv.update(weaponDesigns=len(pub['items']), blueprints=sum(len(i['blueprints']) for i in pub['items']),
              weaponResources=built['srn_weapon.hak']['resources'], publicationPins=len(pub['resources']),
              modelsDecoded=len(list(weapons.glob('*.mdl'))), imagesChecked=len(list(weapons.glob('*.tga'))))
    # TGAs are counted as before; each DDS twin's header, whole mip chain and size against its TGA are checked above.
    if dds or 'ddsTwinsChecked' in rv: rv['ddsTwinsChecked'] = len(dds) - len(compressed)
    if compressed or 'compressedPicturesChecked' in rv: rv['compressedPicturesChecked'] = len(compressed)
    if 'updated' not in rv:
        items = list(rv.items()); at = [k for k, _ in items].index('date') + 1; rv = dict(items[:at] + [('updated', today)] + items[at:])
    rv['updated'] = today
    for entry in rv['builtArchives']:
        if entry['archive'] in built: entry.update(built[entry['archive']])
    for row, (current, required) in needs.items():
        rv['baseitemTableChanges'].setdefault(str(row), {'MaxRange': [str(current), str(required)]})['MaxRange'][1] = str(required)
    rv.setdefault('additions', []).append({'date': today, 'items': [p.item for p in packages],
                                           'payloadsByteIdenticalToNativePackages': not any(p.effects for p in packages),
                                           **({'firingEffectModels': sorted(n for p in packages for n in p.effects)} if any(p.effects for p in packages) else {}),
                                           'rebuiltArchivesPayloadExact': True, 'baseitemTableChanged': bool(needs), 'comparisonReviewers': tags,
                                           **({'replacement': True} if replace else {}),
                                           'note': 'Replaced with tools.itemkit.publish --replace, under the published names.' if replace else
                                                   'Published with tools.itemkit.publish. The new comparison reviewers were not run in that module\'s client.'})
    dump(path, rv, ascii_only)
    module_hash = built[MODULE_ARCHIVE]['sha256']
    path = repo/MODULE_ROOT/'manifest.json'; manifest, ascii_only = load_exact(path)
    manifest['releasePublication']['sha256'] = sha((repo/PUBLICATION).read_bytes())
    known = {r['path']: r for r in manifest['resources']}
    for f in sorted((repo/MODULE).iterdir()):
        rel = f.relative_to(repo).as_posix(); entry = {'sha256': sha(f.read_bytes()), 'bytes': f.stat().st_size}
        if rel in known: known[rel].update(entry)
        else: manifest['resources'].append({'path': rel, **entry})
    manifest.update(reviewerPairs=total, reviewerNPCs=2*total)
    dump(path, manifest, ascii_only)
    path = repo/MODULE_ROOT/'validation.json'; validation, ascii_only = load_exact(path)
    for entry in validation['archives']:
        if entry['archive'] == MODULE_ARCHIVE: entry.update(built[MODULE_ARCHIVE])
    validation['reviewers'].update(pairs=total, NPCs=2*total)
    approval = validation['clientApproval']
    numbers = [int(m[1] or 1) for m in (re.fullmatch(r'extension(\d*)', k) for k in approval) if m]   # 'extension' is the first
    key = 'extension' + str(max(numbers, default=0) + 1)
    if not replace: approval[key] = {'date': today, 'addedPairs': len(tags)//2, 'status': 'items-approved-from-private-itemkit-fixtures',
                     'statements': statements, 'moduleSha256': module_hash,
                     'note': f'{", ".join(p.name for p in packages)} reviewer pairs were added ({", ".join(sorted({t.split("_")[0] + "_" for t in tags}))}). '
                             "They were not run in this module's client; each item was reviewed in its own itemkit fixture."}
    dump(path, validation, ascii_only)
    done = subprocess.run([sys.executable, '-B', 'tools/combat_release_manifest.py'], cwd=repo, capture_output=True, text=True)
    require(done.returncode == 0, 'combat_release_manifest failed: ' + done.stderr[-2000:])
    return built


def share_cases(repo, packages, replace=False):
    """Drop a firearm's shared files (SHARED_CASE) that already ship, or that an earlier package of this run adds, unchanged.
    A replacement may change one, when every published model that names it is replaced in the same run by a package that
    carries the same new file: a gun's look was approved with the file in its own package. Returns the changed ones."""
    held, changed, carried, versions = {}, set(), {}, {}
    for p in packages:
        for name in p.files:
            if p.firearm and SHARED_CASE.match(name): carried.setdefault(name, set()).update(p.files); versions.setdefault(name, {}).setdefault(p.files[name][0], []).append(p.item)
    mixed = {name: list(found.values()) for name, found in versions.items() if len(found) > 1}
    require(not (replace and mixed), f'The packages of one replacement carry different versions of a shared file: {mixed}')
    for p in packages:
        for name in [n for n in p.files if p.firearm and SHARED_CASE.match(n)]:
            path = Path(repo)/WEAPONS/name; body = p.files[name][0]
            first = held.setdefault(name, path.read_bytes() if path.is_file() else None)
            if first is None: held[name] = body; continue
            if replace and first != body and name not in changed:
                stem = name[:-4].encode(); others = sorted(f.name for f in path.parent.glob('*.mdl') if f.name not in carried[name] and stem in f.read_bytes().lower())
                require(not others, f'{p.item}: {name} differs from the one that ships, and guns outside this run use it: {others}')
                held[name] = body; changed.add(name); continue
            require(first == body, f'{p.item}: {name} differs from the file that ships under that name; package the shipped files')
            del p.files[name]
    return changed


PLACEHOLDER = 4096      # bytes: an invisible part's compiled model has 1,588


def replaced_files(repo, pub, p):
    """Which published files of its item a replacement takes the place of, and which leave with them. The blueprint and the
    hidden parts stay, and so does what the item's other blueprints show; anything else of the item's must be carried again,
    or be the DDS or TXI of a picture that is."""
    item = next((i for i in pub['items'] if i['id'] == p.item), None)
    require(item and (p.firearm or p.melee), f'{p.item}: only a published firearm or melee weapon is replaced, by a package of its own kind')
    require(p.blueprint in item['blueprints'] and p.files[f'{p.blueprint}.uti'][0] == (Path(repo)/WEAPONS/f'{p.blueprint}.uti').read_bytes(),
            f'{p.item}: a replacement carries a published blueprint unchanged, and only that one: {item["blueprints"]}')
    fields = crm.parse_gff(p.files[f'{p.blueprint}.uti'][0]); parts = [fields[f'ModelPart{i}'] for i in (1, 2, 3)]
    shown_part = re.compile(r'i?(\w+_[bmt]_\d+)\.\w+'); carried = {m[1] for n in p.files if (m := shown_part.fullmatch(n))}; prefix = next(iter(carried))[:5] if carried else ''
    hidden = set() if p.melee else {f'{prefix}_{slot}_{n:03}' for slot in 'bmt' for n in parts} - carried       # an older long gun's hidden parts have the shown part's number
    seen = sorted(n for n in {f'{prefix}_{slot}_{n:03}' for slot, n in zip('bmt', parts)} & hidden if (f := Path(repo)/WEAPONS/f'{n}.mdl').is_file() and f.stat().st_size > PLACEHOLDER)
    require(not seen, f'{p.item}: parts of the old gun that are not placeholders would still show: {seen}')
    others = [b for b in item['blueprints'] if b != p.blueprint]; shown = [crm.parse_gff((Path(repo)/WEAPONS/f'{b}.uti').read_bytes()) for b in others]
    numbers = {f[f'ModelPart{i}'] for f in shown for i in (1, 2, 3)} - {max(parts)}; stays = re.compile(r'\w+_(' + '|'.join(f'{n:03}' for n in numbers) + r')\.(mdl|tga|dds|txi)') if numbers else None
    owned = {Path(r['path']).name for r in pub['resources'] if r['item'] == p.item and Path(r['path']).parent == WEAPONS}      # the Colt's record holds the base-item table too
    left = {n for n in owned - set(p.files) if not ((m := shown_part.fullmatch(n)) and m[1] in hidden) and n not in {f'{b}.uti' for b in others} and not (stays and stays.fullmatch(n))}
    kept = sorted(n for n in left if not (n.endswith(('.dds', '.txi')) and n[:-4] + '.tga' in p.files))
    require(not kept, f'{p.item}: the package leaves published files behind that nothing would use: {kept}')
    return owned & set(p.files), left


def picture_maps(repo, p):
    """The PBR upfit's files ({name: hash}) of the pictures a replacement brings again: the material of the same name and
    the maps that only it reads. The record does not list them. Left behind, the game would put the old picture and
    relief on the new model (seen in the client, 2026-12-23: Predator IV, Security 600)."""
    folder = Path(repo)/WEAPONS; found = {}; old = [folder/f'{n[:-4]}.mtr' for n in p.files if n.endswith('.tga') and n[:-4] + '.mtr' not in p.files and (folder/f'{n[:-4]}.mtr').is_file()]
    if not old: return {}
    names = {f.name.lower() for f in old}; others = set().union(*(material_textures(f) for f in folder.glob('*.mtr') if f.name.lower() not in names))
    for path in old:
        for f in (path, *(folder/n for n in sorted(material_textures(path) - others) if n not in p.files)):
            if f.is_file(): found[f.name] = sha(f.read_bytes())
    return found


def replace_publication(repo, packages, statements, review, today, maps=None):
    """The record after a replacement: the same items under the same names, new hashes, the old ones kept with the item."""
    path = repo/PUBLICATION; pub, ascii_only = load_exact(path)
    for p in packages:
        same, left = replaced_files(repo, pub, p); item = next(i for i in pub['items'] if i['id'] == p.item)
        rows = {Path(r['path']).name: r for r in pub['resources'] if r['item'] in (p.item, SHARED_EFFECTS)}
        same = same | {n for n in p.files if SHARED_CASE.match(n) and n in rows}        # a shared file that changes for all its guns at once
        item.setdefault('replacements', []).append({'date': today, 'sourceArchive': item['sourceArchive'], 'sourceArchiveSha256': pub['sources'].get(item['sourceArchive']),
                                                    'replaced': {n: rows[n]['sha256'] for n in sorted(same | left) if n in left or rows[n]['sha256'] != sha(p.files[n][0])} | (maps or {}).get(p.item, {})})
        item['sourceArchive'] = p.hak.name
        pub['resources'] = [r for r in pub['resources'] if not (r['item'] == p.item and Path(r['path']).name in left)]
        for name, (body, archive) in sorted(p.files.items(), key=lambda f: (f[0].endswith('.uti'), f[0])):
            shared = SHARED_CASE.match(name); require(not shared or SHARED_EFFECTS in pub.get('sharedResourceItems', []), f'The record has no shared owner {SHARED_EFFECTS} for {name}')
            row = {'item': SHARED_EFFECTS if shared else p.item, 'sourceArchive': archive, 'sourceResource': name, 'approvedSourceSha256': sha(body),
                   'path': f'{WEAPONS.as_posix()}/{name}', 'sha256': sha(body), 'bytes': len(body), 'resourceType': TYPE[name.rsplit('.', 1)[1]],
                   **({'replacesStock': True} if name in p.replaces_stock or rows.get(name, {}).get('replacesStock') else {})}       # the name still overrides the base game's
            if name in same: old = rows[name]; old.clear(); old.update(row)       # no note about the old model's effects outlives it
            else: pub['resources'].append(row)
        for r in pub['resources']:       # a row that stays came from the old archive, whose name the new one takes over
            before = pub['sources'].get(r['sourceArchive'])
            if before and before != p.archives.get(r['sourceArchive'], before) and Path(r['path']).name not in p.files: r.setdefault('sourceArchiveSha256', before)
        pub['sources'].update(p.archives)
    pub['approvalEvidence']['userStatements'] += [s for s in statements if s not in pub['approvalEvidence']['userStatements']]
    pub['clientReview'] += ' ' + review
    pub['blueprintPublicationPolicy'] += f' {", ".join(p.name for p in packages)}: replaced under the published names, blueprints unchanged.'
    dump(path, pub, ascii_only)
    return pub


def plan(repo, items, stock=None, replace=False):
    """The surveyed packages, the MaxRange changes and the declared stock overrides ({} when `stock` is None: unchecked)."""
    packages = [survey(item, run) for item, run in items]
    require(len({p.item for p in packages}) == len(packages), 'An item is listed twice')
    changed = share_cases(repo, packages, replace)
    published = {f.name.lower() for f in (repo/WEAPONS).iterdir()}
    # A DDS already in srn_weapon that fails its twin check would fail the post-rebuild check: refuse before any write.
    pub, _ = load_exact(repo/PUBLICATION)
    _, broken = folder_dds_problems(repo/WEAPONS, compressed_pictures(pub))
    require(not broken, f'srn_weapon already holds DDS twins that are not sound BioWare DDS copies of their TGA: {broken}')
    known = {i['id'] for i in pub['items']}
    names = [n for p in packages for n in p.files]
    replaced = {n for p in packages for n in replaced_files(repo, pub, p)[0]} | changed if replace else set()
    clashes = sorted({n for n in names if n in published - replaced} | {n for n in names if names.count(n) > 1})
    require(not clashes, f'Already in srn_weapon or listed twice: {clashes}')
    leaving = {n for p in packages for n in replaced_files(repo, pub, p)[1]} if replace else set(); stays = sum(f.stat().st_size for f in (repo/WEAPONS).iterdir() if f.is_file() and f.name not in replaced | leaving)
    size = stays + sum(len(p.effects.get(n, body)) for p in packages for n, (body, _) in p.files.items())
    require(size <= PACK_LIMIT, f'srn_weapon would hold {size/2**20:,.0f} MiB; tools/Test-Repository.ps1 keeps a pack under {PACK_LIMIT/2**20:,.0f} MiB. Compress the guns\' pictures first: python -m tools.itemkit.compress_pictures')
    fresh = [p.item for p in packages if p.melee and not replace]; require(not fresh, f'A code-built melee package only replaces a published weapon (--replace): {fresh}')
    require(replace or not known & {p.item for p in packages}, f'Already published: {sorted(known & {p.item for p in packages})}')
    unshipped = sorted({(p.item, f) for p in packages for n in p.shared for f in (n + '.mdl', 'i' + n + '.tga')
                        if f not in published and f not in names})   # the inventory icon is built from every part's icon
    require(not unshipped, f'Shared placeholder models or icons neither in srn_weapon nor in another package: {unshipped}')
    _, rows = crm.parse_2da((repo/BASEITEMS).read_text(encoding='latin-1'))
    missing = [p.item for p in packages if p.base_item not in rows]
    require(not missing, f'Base items not in {BASEITEMS.as_posix()}: {missing}')
    # A thrown weapon names its own row: it is its own ammunition and goes in the right hand like a blade.
    for p in packages: p.thrown = rows[p.base_item].get('RangedWeapon', '****') == str(p.base_item)
    ranged = [p.item for p in packages if rows[p.base_item].get('RangedWeapon', '****') != '****' and not p.firearm and not p.thrown]
    # The reviewer equip lines are right-hand lines; a firearm package adds its carrier's ammunition, a bow is written by hand.
    require(not ranged, f'Ranged weapons other than firearm packages and thrown weapons are not published by this command: {ranged}')
    slots = {p.item: rows[p.base_item].get('EquipableSlots', '****') for p in packages}
    left = [item for item, value in slots.items() if value != '****' and not int(value, 16) & 0x10]
    require(replace or not left, f'Items that cannot go in the right hand are not published by this command: {left}')   # 0x10: right hand
    overrides = stock_overrides(packages, stock) if stock is not None else {}
    needs = maxrange_needs(repo, packages); require(not (replace and needs), f'A replacement needs no wider table row: {needs}')
    return packages, needs, overrides


def publish(repo, items, statements, review, nwn_root, today=None, dry_run=False, effects=None, replace=False):
    repo = Path(repo).resolve(); today = today or Date.today().isoformat()
    require(statements and all(isinstance(s, str) and s.strip() for s in statements) and isinstance(review, str) and review.strip(),
            "Publishing needs the user's words (--statement) and the review sentence (--review)")
    try: require(Date.fromisoformat(today).isoformat() == today, '')
    except ValueError: raise PublishError(f'--date {today} is not a YYYY-MM-DD date') from None
    stock = stock_names(nwn_root) if nwn_root else None
    require(not (replace and effects), '--effects is for new guns; a replacement carries its emitters and clips itself')
    packages, needs, overrides = plan(repo, items, stock, replace)
    unknown = sorted(set(effects or {}) - {p.item for p in packages})
    require(not unknown, f'--effects names items that are not being published: {unknown}')
    for p in packages:
        if p.item in (effects or {}): with_effects(p, effects[p.item])
    summary = {'items': [{'id': p.item, 'name': p.name, 'blueprint': p.blueprint, 'baseItem': p.base_item, 'appearance': p.appearance,
                          'files': sorted(p.files), **({'replacesStock': overrides[p.item]} if p.item in overrides else {}),
                          **({'firingEffectModels': sorted(p.effects)} if p.effects else {})}
                         for p in packages],
               'maxRange': {str(r): {'before': c, 'after': n} for r, (c, n) in needs.items()},
               'stockCheck': 'checked against the installed KEY indexes' if stock is not None else 'skipped: no --nwn-root'}
    # Room for the reviewers is checked before anything is written (a dry run without the module skips it), and this
    # checked layout is the one add_reviewers writes.
    left, maps = {}, {}
    if replace:
        pub, _ = load_exact(repo/PUBLICATION); maps = {p.item: picture_maps(repo, p) for p in packages}; left = {p.item: sorted(replaced_files(repo, pub, p)[1] | set(maps[p.item])) for p in packages}; summary['replaces'] = {'removed': left}
    planned = reviewer_plan(repo, [] if replace else packages) if not dry_run or (repo/MODULE).is_dir() else None
    if planned:
        summary['plannedReviewers'] = [f'{p["prefix"]}{s}{p["index"]}' for p in planned[1] for s in 'mf']
        summary['plannedReviewerPositions'] = {f'{p["prefix"]}{s}{p["index"]}': [p['x'], p['y'][s]] for p in planned[1] for s in 'mf'}
    if dry_run: return {'dryRun': True, **summary}
    tools = Tools(repo, nwn_root)
    restore = snapshot(repo, packages, [n for names in left.values() for n in names])
    try:
        for name in (n for names in left.values() for n in names): (repo/WEAPONS/name).unlink()
        for p in packages:
            for name, (body, _) in p.files.items(): (repo/WEAPONS/name).unlink(missing_ok=True); (repo/WEAPONS/name).write_bytes(p.effects.get(name, body))      # never through a hard link
        if needs: (repo/BASEITEMS).write_bytes(extend_maxrange((repo/BASEITEMS).read_bytes(), needs))
        fired = [p.name for p in packages if p.effects]
        policy = (f'{", ".join(p.name for p in packages)}: blueprints and resources byte-identical to the approved itemkit packages'
                  + (f' ({", ".join(fired)}: the shown model ships as its firing-effect build, the package model kept as preEffectsSha256)' if fired else '')
                  + (''.join(f'; row {r} MaxRange {c}->{n}' for r, (c, n) in sorted(needs.items())) if needs else '; no table change')
                  + ''.join(f'; {p.name} replaces base-game {", ".join(overrides[p.item])}' for p in packages if p.item in overrides) + '.')
        if replace: replace_publication(repo, packages, statements, review, today, maps); tags, total = [], sum(size for _, size in planned[0])      # the reviewers hold the same blueprints
        else:
            update_publication(repo, packages, needs, statements, review, policy, overrides)
            with tempfile.TemporaryDirectory() as work: tags, total = add_reviewers(repo, planned, tools, work)
        rebuild(repo, tools)
        built = update_records(repo, packages, needs, statements, tags, total, today, replace)
    except BaseException:
        restore(); raise                          # the tracked tree is back as it was; built archives in output/ may be stale
    return {**summary, 'reviewers': tags, 'pairs': total, 'built': built}


def snapshot(repo, packages, left=()):
    """A function that puts every tracked file a publication touches back as it is now, and removes the files it adds."""
    records = [PUBLICATION, RELEASE_VALIDATION, BASEITEMS, MODULE_ROOT/'manifest.json', MODULE_ROOT/'validation.json',
               crm.JSON_OUT, crm.MD_OUT]
    saved = {repo/p: (repo/p).read_bytes() for p in records if (repo/p).is_file()}
    module = repo/MODULE
    if module.is_dir(): saved.update({f: f.read_bytes() for f in module.iterdir() if f.is_file()})
    names = {*left, *(name for p in packages for name in p.files)}; saved.update({repo/WEAPONS/n: (repo/WEAPONS/n).read_bytes() for n in names if (repo/WEAPONS/n).is_file()})
    created = [repo/WEAPONS/name for name in names]

    def restore():
        for f in created: f.unlink(missing_ok=True)
        if module.is_dir():
            for f in module.iterdir():
                if f.is_file() and f not in saved: f.unlink()
        for f, body in saved.items(): f.write_bytes(body)
    return restore


def parse_item(text):
    item, sep, run = text.partition('=')
    if not sep or not item or not run: raise argparse.ArgumentTypeError('items are ITEM=RUN_DIR')
    return item, Path(run)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    p.add_argument('items', nargs='+', type=parse_item, help='ITEM=RUN_DIR')
    p.add_argument('--statement', action='append', default=[], help="the user's approval, in their words (repeatable)")
    p.add_argument('--review', help='the client-review sentence for the publication record')
    p.add_argument('--nwn-root', help='NWN:EE install (for the script compiler); not needed with --dry-run')
    p.add_argument('--date'); p.add_argument('--dry-run', action='store_true')
    p.add_argument('--effects', action='append', default=[], type=parse_item, help="ITEM=DIR of a firearm's compiled firing-effect models")
    p.add_argument('--replace', action='store_true', help='the items are published firearms or melee weapons: put these packages in their place, under the same names')
    a = p.parse_args(argv)
    if not a.dry_run and not a.nwn_root: p.error('--nwn-root is required unless --dry-run')
    result = publish(REPO, a.items, a.statement, a.review, a.nwn_root, a.date, a.dry_run, dict(a.effects), a.replace)
    print(json.dumps(result, indent=1, default=str))
    return 0


if __name__ == '__main__':
    sys.exit(main())
