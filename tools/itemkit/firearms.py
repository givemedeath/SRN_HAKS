"""Private Sling multipart contracts; no changes to legacy melee adapters.

This module plans explicit assemblies, not arbitrary cross-design combinations.
Native compilation and client validation remain separate gates.
"""
import hashlib
import re

from tools.headkit.common import require
from .contracts import FIREARM_ROUTE_BUDGET, integer, resref, twoda


SLOTS = {'pistol': 'b', 'smg': 'm', 'rifle': 't'}
PART_FIELDS = {'b': 'ModelPart1', 'm': 'ModelPart2', 't': 'ModelPart3'}
# The invisible parts every new gun hides behind, with their icons: wbwsl_b/m/t_011, shipped with the Colt L36, and
# wbwxh_b/m_015, shipped with the AK-98 (the base game's own crossbows hold wbwxh 011 to 014).
SHARED_PLACEHOLDER = 11
LONGARM_PLACEHOLDER = 15


def sling_row(table):
    """Resolve identity from the effective table; never silently adopt another row."""
    rows = twoda(table.decode('utf-8-sig'))
    found = [(key, row) for key, row in rows.items()
             if row.get('label', '').lower() == 'sling']
    require(len(found) == 1, 'One effective Sling row required')
    key, row = found[0]
    require(key == '61' and row['ItemClass'].lower() == 'wbwsl',
            'Unexpected Sling BaseItem or ItemClass; review the installed contract')
    require(row['ModelType'] in ('0', '2'), 'Unsupported effective Sling ModelType')
    require(0 <= int(row['MinRange']) <= int(row['MaxRange']) <= 255,
            'Sling appearance range must fit a byte')
    return key, row


def longarm_row(table):
    """The F8 carrier is already multipart; it needs no display-table override."""
    rows = twoda(table.decode('utf-8-sig'))
    row = rows.get('6', {})
    require(row.get('label', '').lower() == 'heavycrossbow'
            and row.get('ItemClass', '').lower() == 'wbwxh' and row.get('ModelType') == '2',
            'Unexpected Heavy Crossbow carrier identity')
    require((row.get('InvSlotWidth'), row.get('InvSlotHeight')) == ('2','4'),
            'Review changed Heavy Crossbow inventory dimensions')
    require(0 <= int(row['MinRange']) <= int(row['MaxRange']) <= 255,
            'Crossbow appearance range must fit a byte')
    return '6', row


def shared_pair(hidden, occupied):
    """(names, already shipped) of the hidden parts' models and icons; half a pair is neither usable nor free."""
    pair = {n + '.mdl' for n in hidden.values()} | {'i' + n + '.tga' for n in hidden.values()}
    shipped = pair <= occupied
    # A DDS icon would shadow the written one.
    require(shipped or not (pair | {'i' + n + '.dds' for n in hidden.values()}) & occupied,
            'Placeholder resource collision')
    return pair, shipped


def longarm_plan(appearance, occupied, texture_prefix, blueprint_prefix):
    """One rigid longarm at one free top-part number, behind the shared pair.

    Every Color of every shape is a separate place for a whole longarm, as in
    `plan`; the hidden bottom and middle point at LONGARM_PLACEHOLDER, so only
    the top part's names must be free. These addresses do not prove client
    lookup or toolset discovery beyond the installed table's advertised range.
    """
    resref(texture_prefix); resref(blueprint_prefix)
    if appearance is not None:
        integer(appearance, 11, 255, 'raw appearance')
        require(appearance % 10 != 0, 'Raw appearance needs a nonzero colour digit')
    occupied = {name.lower() for name in occupied}
    hidden = {p:resref(f'wbwxh_{p}_{LONGARM_PLACEHOLDER:03d}') for p in ('b','m')}
    pair, shipped = shared_pair(hidden, occupied)
    for value in ([appearance] if appearance is not None else range(11,256)):
        if value % 10 == 0: continue        # 015 is no exception: only bottom and middle parts hide there
        models = {**hidden,'t':resref(f'wbwxh_t_{value:03d}')}
        icons = {p:resref('i'+name) for p,name in models.items()}
        texture = resref(f'{texture_prefix}_{value:03d}')
        blueprint = resref(f'{blueprint_prefix}_{value%10}')
        resources = {models['t']+'.mdl',icons['t']+'.tga',texture+'.tga',blueprint+'.uti'}
        conflicts = resources | {name+ext for name in (models['t'],icons['t']) for ext in ('.mdl','.tga','.dds')} | {texture+ext for ext in ('.dds','.mtr','.txi')}
        if conflicts & occupied: continue
        variant = {'colour':value%10,'models':models,'icons':icons,
                   'utiParts':{PART_FIELDS[p]:value if p=='t' else LONGARM_PLACEHOLDER for p in PART_FIELDS},
                   'texture':texture,'blueprint':blueprint}
        return {'schemaVersion':1,'baseItem':6,'itemClass':'wbwxh','modelType':2,
                'subtype':'rifle','slot':'t','modelIndex':value//10,'appearanceByte':value,
                'placeholderNumber':LONGARM_PLACEHOLDER,
                'colours':[value%10],'placeholders':[] if shipped else sorted(hidden.values()),
                'variants':[variant],'resources':sorted(resources if shipped else resources | pair),'clientValidated':False}
    raise ValueError('No collision-free raw longarm appearance')


def part_name(part, index, colour):
    require(part in PART_FIELDS, 'Unknown firearm slot')
    integer(index, 1, 25, 'model index')
    integer(colour, 1, 9, 'colour index')
    integer(index * 10 + colour, 11, 255, 'encoded appearance')
    return resref(f'wbwsl_{part}_{index * 10 + colour:03d}')


def plan(subtype, colours, occupied, texture_prefix, blueprint_prefix):
    """One free part number (11..255, nonzero Color digit) per finish of a gun.

    The whole gun is the one model in the shown slot, so every Color of every
    shape is a separate place for one; other guns may hold the other Colors of
    the same shape. `colours=None` takes the lowest number whose blueprint
    name is free too, as `longarm_plan` does. Explicit
    Colors take the lowest shape with all of those numbers free; several must
    be contiguous, so the Toolset steps through one design's finishes. A lone
    Color needs no neighbours (the Colt Manhunter ships 089 alone).

    The two hidden parts point at one shared invisible pair at
    SHARED_PLACEHOLDER. The pair is listed in `placeholders` (to be written)
    only while nothing occupies it; afterwards that list is empty and the gun
    relies on the shipped pair. No gun is ever placed at that number.
    """
    require(subtype in SLOTS, 'Unknown firearm subtype')
    require(colours is None or isinstance(colours, (list, tuple)) and len(colours) >= 1,
            'At least one explicit Color required')
    if colours is not None:
        require(len(set(colours)) == len(colours), 'Duplicate Color')
        for colour in colours:
            integer(colour, 1, 9, 'colour index')
        colours = sorted(colours)
        require(colours == list(range(colours[0], colours[-1] + 1)), 'Contiguous Colors required')
    resref(texture_prefix); resref(blueprint_prefix)
    occupied = {name.lower() for name in occupied}
    slot = SLOTS[subtype]
    hidden = {p: part_name(p, *divmod(SHARED_PLACEHOLDER, 10)) for p in PART_FIELDS if p != slot}
    pair, shipped = shared_pair(hidden, occupied)

    def free(number):
        model = part_name(slot, *divmod(number, 10)); texture = resref(f'{texture_prefix}_{number:03d}')
        return not ({n + ext for n in (model, 'i' + model) for ext in ('.mdl', '.tga', '.dds')}
                    | {texture + ext for ext in ('.tga', '.dds', '.txi', '.mtr')}) & occupied
    numbers = [n for n in range(11, 256) if n % 10 and n != SHARED_PLACEHOLDER and free(n)]
    if colours is None:
        numbers = [n for n in numbers if f'{blueprint_prefix}_{n % 10}.uti' not in occupied]
        require(numbers, 'No collision-free firearm part number')
        colours = [numbers[0] % 10]; index = numbers[0] // 10
    else:
        candidates = [i for i in range(1, 26) if all(i * 10 + c in numbers for c in colours)]
        require(candidates, 'No collision-free firearm part number')
        index = candidates[0]
    variants = []
    all_resources = set() if shipped else set(pair)
    for colour in colours:
        models = {**hidden, slot: part_name(slot, index, colour)}
        models = {p: models[p] for p in PART_FIELDS}
        texture = resref(f'{texture_prefix}_{index:02d}{colour}')
        blueprint = resref(f'{blueprint_prefix}_{colour}')
        require(blueprint + '.uti' not in occupied, 'Blueprint resource collision')
        names = {models[slot]+'.mdl', 'i'+models[slot]+'.tga', texture+'.tga', blueprint+'.uti'}
        require(not names & all_resources, 'Generated resource aliases another variant or placeholder')
        all_resources |= names
        variants.append({'colour': colour, 'models': models,
                         'icons': {p: 'i'+name for p, name in models.items()},
                         'utiParts': {PART_FIELDS[p]: index*10+colour if p == slot else SHARED_PLACEHOLDER
                                      for p in PART_FIELDS},
                         'texture': texture, 'blueprint': blueprint})
    return {'schemaVersion': 1, 'baseItem': 61, 'itemClass': 'wbwsl', 'modelType': 2,
            'subtype': subtype, 'slot': slot, 'modelIndex': index, 'placeholderNumber': SHARED_PLACEHOLDER,
            'slotReservations': dict(SLOTS), 'colours': list(colours),
            'placeholders': [] if shipped else sorted(hidden.values()), 'variants': variants,
            'resources': sorted(all_resources), 'clientValidated': False}


def private_override(table, allocation):
    """Change only ModelType and the necessary appearance range tokens.

    Preserve every other byte, including whitespace, comments and other rows.
    The reported diff is checked independently against the parsed original.
    """
    key, row = sling_row(table)
    values = [value for v in allocation['variants'] for value in v['utiParts'].values()]
    require(values and all(type(v) is int and 11 <= v <= 255 for v in values),
            'Validated encoded assembly parts required')
    edits = {'ModelType': '2'}
    if min(values) < int(row['MinRange']): edits['MinRange'] = str(min(values))
    if max(values) > int(row['MaxRange']): edits['MaxRange'] = str(max(values))
    edits = {name: value for name, value in edits.items() if row[name] != value}
    lines = table.splitlines(keepends=True)
    meaningful = [i for i, line in enumerate(lines)
                  if line.strip() and not line.lstrip().startswith(b'//')]
    header_index = 2 if lines[meaningful[1]].lstrip().upper().startswith(b'DEFAULT:') else 1
    columns = lines[meaningful[header_index]].split()
    target = [i for i in meaningful[header_index+1:] if lines[i].split()[0] == key.encode()]
    require(len(target) == 1, 'Unique Sling row required')
    line_index = target[0]
    spans = list(re.finditer(rb'\S+', lines[line_index]))
    changes = []
    for name, value in edits.items():
        token = spans[columns.index(name.encode()) + 1]
        changes.append((token.start(), token.end(), value.encode()))
    line = lines[line_index]
    for start, end, value in sorted(changes, reverse=True): line = line[:start]+value+line[end:]
    lines[line_index] = line
    result = b''.join(lines)
    before, after = twoda(table.decode('utf-8-sig')), twoda(result.decode('utf-8-sig'))
    expected = {k: dict(v) for k, v in before.items()}
    expected[key].update(edits)
    require(after == expected, 'Private override changed unrelated fields')
    return result, {'resource': 'baseitems.2da', 'intentionalOverride': True, 'baseItem': int(key),
                    'originalSha256': hashlib.sha256(table).hexdigest(),
                    'overrideSha256': hashlib.sha256(result).hexdigest(),
                    'changes': {k: {'before': row[k], 'after': v} for k, v in edits.items()},
                    'unrelatedBytesPreserved': True}


def validate_assembly(allocation, variant, counts):
    """Validate exact declared assembly and caps, including active placeholders."""
    require(variant in allocation['variants'], 'Undeclared Color/assembly')
    longarm = allocation['itemClass'] == 'wbwxh'
    if longarm:
        require(allocation['subtype'] in ('rifle','crossbow'), 'Unsupported F8 presentation')
    slot = 't' if longarm else SLOTS[allocation['subtype']]
    if longarm:
        value = integer(allocation['appearanceByte'],11,255,'raw appearance')
        require(allocation['baseItem']==6 and allocation['modelType']==2 and slot=='t'
                and value%10==variant['colour'] and value//10==allocation['modelIndex'],
                'Malformed F8 longarm allocation')
    else:
        require(allocation['baseItem']==61 and allocation['itemClass']=='wbwsl', 'Unsupported firearm carrier')
    shared = LONGARM_PLACEHOLDER if longarm else SHARED_PLACEHOLDER
    require(allocation.get('placeholderNumber', shared) == shared, 'Hidden parts must point at the shared placeholder pair')
    for p in PART_FIELDS:
        if p == slot: number = allocation['modelIndex']*10+variant['colour']
        # Packages planned before the shared pair hid their parts at the longarm's own byte, or a Sling's shape 1 in its own Color.
        elif 'placeholderNumber' not in allocation: number = value if longarm else 10+variant['colour']
        else: number = shared
        expected = f'wbwxh_{p}_{number:03d}' if longarm else part_name(p, *divmod(number, 10))
        require(variant['models'][p] == expected and variant['icons'][p] == 'i'+expected,
                'Mixed or malformed firearm assembly')
        require(variant['utiParts'][PART_FIELDS[p]] == number, 'UTI part mismatch')
    require(set(counts) == set(PART_FIELDS), 'All active parts must be counted')
    for p, values in counts.items():
        require(set(values) == {'visible', 'shadow'}, 'Visible and shadow counts required')
        integer(values['visible'], 4, FIREARM_ROUTE_BUDGET['visible'], 'visible triangles')
        integer(values['shadow'], 0, FIREARM_ROUTE_BUDGET['shadow'], 'shadow triangles')
        if p != slot:
            require(values == {'visible': 4, 'shadow': 0}, 'Placeholder must be four triangles with no shadow')
    require(sum(x['visible'] for x in counts.values()) <= FIREARM_ROUTE_BUDGET['visible'], 'Complete firearm visible budget exceeded')
    require(sum(x['shadow'] for x in counts.values()) <= FIREARM_ROUTE_BUDGET['shadow'], 'Complete firearm shadow budget exceeded')
    return True
