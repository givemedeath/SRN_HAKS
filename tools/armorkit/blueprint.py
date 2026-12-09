"""An outfit's toolset blueprints (user, 2026-12-05): each published outfit ships a `.uti` per look in its pack,
coloured as its reference image is, each part's channels on their own where the reference has them apart.

A look file (`docs/armorkit/looks/<model>.json`, kind `srn-armorkit-look`) names the blueprints and their colours:

    {"kind": "srn-armorkit-look", "model": "street-vendor", "reference": "...",
     "colours": {channel: palette row, all six},
     "partColours": {slot: {channel: palette row}},
     "blueprints": [{"resref": "...", "name": "...", "parts": {slot: number, every slot},
                     "partColours": {slot: {channel: palette row}}}]}

A blueprint's own `partColours` (optional) colour its parts over the look's: the street vendor's splash-resistant apron
is black where its canvas apron is tan, on the same channel (user, 2026-12-07).

The fields, as the game reads them (docs/armorkit/spikes.md, sections 1 and 11; nwmain.exe):

* each part's number in the word field `xArmorPart_*` (`registry.SLOTS` fields), the old byte field 0;
* the outfit's colours in `Leather1Color` ... `Metal2Color`;
* a part's own colour of a channel in `APart_<model index>_Col_<channel index>`, the model index the part's
  `ITEM_APPR_ARMOR_MODEL_*` (`registry.SLOTS` models) and the channel's `ITEM_APPR_ARMOR_COLOR_*`.

The rest is the stock clothing blueprint's (`STOCK`, its fields kept here as `BASE`, so writing one needs only the
GFF tool, not the game): base item 16 (armour), AC from the chest's table row."""

import json
import subprocess
from pathlib import Path

from . import registry
from .registry import require

KIND = 'srn-armorkit-look'
STOCK = 'nw_cloth001'
CHANNELS = {'leather1': 0, 'leather2': 1, 'cloth1': 2, 'cloth2': 3, 'metal1': 4, 'metal2': 5}  # ITEM_APPR_ARMOR_COLOR_*
COLOUR_FIELDS = {channel: channel[:-1].capitalize() + channel[-1] + 'Color' for channel in CHANNELS}
# nw_cloth001.uti as the game holds it (read 2026-12-05), less its parts, colours, name and tag, which a look sets
BASE = {'__data_type': 'UTI ', 'AddCost': ('dword', 0), 'BaseItem': ('int', 16), 'Charges': ('byte', 0), 'Cost': ('dword', 1),
        'Identified': ('byte', 1), 'PaletteID': ('byte', 5), 'Plot': ('byte', 0), 'PropertiesList': ('list', []), 'StackSize': ('word', 1),
        'Stolen': ('byte', 0), 'Description': ('cexolocstring', {}), 'DescIdentified': ('cexolocstring', {})}
BYTE_FIELDS = {'neck': ('ArmorPart_Neck',), 'chest': ('ArmorPart_Torso',), 'belt': ('ArmorPart_Belt',), 'pelvis': ('ArmorPart_Pelvis',),
               'robe': ('ArmorPart_Robe',), 'shoulder': ('ArmorPart_LShoul', 'ArmorPart_RShoul'), 'bicep': ('ArmorPart_LBicep', 'ArmorPart_RBicep'),
               'forearm': ('ArmorPart_LFArm', 'ArmorPart_RFArm'), 'hand': ('ArmorPart_LHand', 'ArmorPart_RHand'),
               'thigh': ('ArmorPart_LThigh', 'ArmorPart_RThigh'), 'shin': ('ArmorPart_LShin', 'ArmorPart_RShin'),
               'foot': ('ArmorPart_LFoot', 'ArmorPart_RFoot')}


def _row(value, label):
    require(type(value) is int and 0 <= value <= 175, f'{label}: a colour is a palette row 0-175')
    return value


def validate(look):
    """The look, checked: every channel coloured, part colours on known slots, every blueprint naming every slot."""
    require(isinstance(look, dict) and look.get('kind') == KIND, f'A look file is of kind {KIND}')
    require(set(look.get('colours', {})) == set(CHANNELS), 'A look colours all six channels: ' + ', '.join(CHANNELS))
    for channel, value in look['colours'].items():
        _row(value, channel)
    for slot, given in look.get('partColours', {}).items():
        require(slot in registry.SLOTS, f'Part colours on a slot there is none of: {slot}')
        require(set(given) <= set(CHANNELS), f'{slot}: part colours are on ' + ', '.join(CHANNELS))
        for channel, value in given.items():
            _row(value, f'{slot} {channel}')
    blueprints = look.get('blueprints', [])
    require(blueprints, 'A look names at least one blueprint')
    for entry in blueprints:
        for slot, given in entry.get('partColours', {}).items():
            require(slot in registry.SLOTS, f'{entry.get("resref")}: part colours on a slot there is none of: {slot}')
            require(set(given) <= set(CHANNELS), f'{entry.get("resref")} {slot}: part colours are on ' + ', '.join(CHANNELS))
            for channel, value in given.items():
                _row(value, f'{entry.get("resref")} {slot} {channel}')
        require(isinstance(entry.get('resref'), str) and len(entry['resref']) <= 16 and entry['resref'] == entry['resref'].lower()
                and entry['resref'].replace('_', '').isalnum(), f'A blueprint resref is a lowercase name of at most 16 characters: {entry.get("resref")}')
        require(isinstance(entry.get('name'), str) and entry['name'], f'{entry["resref"]}: a blueprint has a name')
        require(set(entry.get('parts', {})) == set(registry.SLOTS), f'{entry["resref"]}: a blueprint names every slot\'s part: ' + ', '.join(registry.SLOTS))
        for slot, number in entry['parts'].items():
            require(type(number) is int and 0 <= number <= registry.FIELD_LIMIT, f'{entry["resref"]}: {slot} is a part number')
    require(len({entry['resref'] for entry in blueprints}) == len(blueprints), 'Two blueprints share a resref')
    return look


def load(path):
    return validate(json.loads(Path(path).read_text(encoding='utf-8')))


def fields(look, entry):
    """{GFF label: (type, value)}: what one blueprint of `look` sets over the stock blueprint."""
    out = {}
    for slot, row in registry.SLOTS.items():
        for word, byte in zip(row['fields'], BYTE_FIELDS[slot]):
            out[word] = ('word', entry['parts'][slot])
            out[byte] = ('byte', 0)
    for channel, value in look['colours'].items():
        out[COLOUR_FIELDS[channel]] = ('byte', value)
    for given_by in (look.get('partColours', {}), entry.get('partColours', {})):  # the blueprint's own over the look's
        for slot, given in given_by.items():
            for model in registry.SLOTS[slot]['models']:
                for channel, value in given.items():
                    out[f'APart_{model}_Col_{CHANNELS[channel]}'] = ('byte', value)
    return out


def document(look, entry):
    """The GFF document (nwn_gff's JSON) of one blueprint of `look`."""
    item = {label: (value if label == '__data_type' else {'type': value[0], 'value': value[1]}) for label, value in BASE.items()}
    item.update({label: {'type': kind, 'value': value} for label, (kind, value) in fields(look, entry).items()})
    item.update({'TemplateResRef': {'type': 'resref', 'value': entry['resref']}, 'Tag': {'type': 'cexostring', 'value': entry['resref'].upper()},
                 'LocalizedName': {'type': 'cexolocstring', 'value': {'0': entry['name']}},
                 'Comment': {'type': 'cexostring', 'value': f'armorkit look {look["model"]}'}})
    return item


def write(look, output, *, tools_directory=None):
    """Write each blueprint of `look` as `<output>/<resref>.uti`: the paths written."""
    from tools.phenotypes import tool_runtime
    validate(look)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    gff = tool_runtime.tool('nwn_gff', tools_directory)
    written = []
    for entry in look['blueprints']:
        source = output / (entry['resref'] + '.uti.json')
        source.write_text(json.dumps(document(look, entry)), encoding='utf-8')
        try:
            result = subprocess.run([str(gff), '-i', str(source), '-o', str(output / (entry['resref'] + '.uti'))], capture_output=True, timeout=300,
                                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        finally:
            source.unlink()
        require(result.returncode == 0, 'nwn_gff failed: ' + result.stderr.decode(errors='replace')[-2000:])
        written.append(output / (entry['resref'] + '.uti'))
    return written


def missing_parts(look, parts):
    """[(resref, slot, number)]: the parts a blueprint of `look` wears that are neither stock (0-255, the game's own
    rows) nor in `parts` (registry parts)."""
    known = {(part['slot'], part['number']) for part in parts}
    return [(entry['resref'], slot, number) for entry in look['blueprints'] for slot, number in sorted(entry['parts'].items())
            if number > 255 and (slot, number) not in known]


def fixture_blueprints(look):
    """The blueprints of `look` as a client fixture builds them (`client_fixture.build`'s `blueprints`), so a client
    check can wear the blueprint itself."""
    validate(look)
    return {entry['resref']: {'template': STOCK, 'fields': {label: [kind, value] for label, (kind, value) in fields(look, entry).items()}}
            for entry in look['blueprints']}
