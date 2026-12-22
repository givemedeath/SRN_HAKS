"""An outfit's design document (user, 2026-12-09: "Design docs from sheets"): what TailorKit builds, read off a concept
sheet by Claude and approved by the user before it is built. `docs/tailorkit/designs/<model>.json`, kind
`srn-tailorkit-design`:

    {"schemaVersion": 1, "kind": "srn-tailorkit-design", "model": "street-vendor", "number": 4020,
     "sheet": {"name": ..., "panel": ..., "file": ..., "sha256": ...},
     "look": "docs/armorkit/looks/street-vendor.json", "wear": 0.5,
     "garments": {"shirt": {...}, "forearms": {...}, "hands": {...}, "trousers": {...}, "feet": {...},
                  "apron": {...} | null, "belt": {...} | null, "neck": {...} | null, "robe": [...]},
     "variants": [{"name": ..., "number": ..., ...}]}

Each garment names its `kind` from the kinds TailorKit can build (`KINDS`) and its cut and trim; its colours are the
look file's (armorkit's `blueprint`), each piece on the channel its kind paints it in. What a garment leaves out
takes the kind's defaults (`DEFAULTS`), which are the street vendor's as it was built before designs (2026-12-09).
A `robe` is a jacket, which the kit's `jacket` command builds on its own (`jacket.write`), not `tailor.run`.
Its `look` is a file of the repository. `load` reads and checks one and gives it back whole, every default filled in, so the builders read one shape."""

import copy
import hashlib
import json
from pathlib import Path

from tools.armorkit.registry import require

KIND = 'srn-tailorkit-design'
REPO = Path(__file__).resolve().parents[2]
DESIGNS = REPO / 'docs' / 'tailorkit' / 'designs'

# Per garment, per kind: every setting and its default. A setting given that is not here is refused, so a design
# never names a feature the builders would pass over without a word.
DEFAULTS = {
    'shirt': {
        'work shirt': {
            'sleeve': {'to': 0.45, 'end': 'cuff'},  # of the upper arm from the shoulder joint to the elbow; its end a cuff turned up or `rolled`
            'collar': True, 'placket': True, 'pocket': 'left', 'hood': False,
            'neck': 'buttoned',  # or `open`: unbuttoned at the top, the collar laid open and the chest bare in a V with a chain on it
            'stripe': {'below_neck': 0.215, 'width': 0.026, 'sleeve_from': 0.035},  # metres, or None
            'patch': 'right',  # a patch on that sleeve's outside, in the stripe's channel, or None
        },
        # an office shirt (the office worker 5010): a smooth poplin, a pointed collar, a plain patch pocket without a flap,
        # tucked in; no hood, stripe or patch. `tie`: a necktie worn on it, its knot `neat` at the collar or `loose`,
        # drawn down under an open top button; its blade ends at the waistband (the chest is rigid on the torso: a blade
        # past the waist would cut through the trousers when the body bends). None: no tie.
        'dress shirt': {
            'sleeve': {'to': 0.92, 'end': 'rolled'},
            'collar': True, 'placket': True, 'pocket': 'left', 'neck': 'buttoned', 'tie': 'loose',
        },
    },
    'forearms': {
        'knit sleeves': {'from': 0.16, 'marks': True},  # of the forearm from the elbow: its top; its heat-band marks
        'bare': {},
    },
    'hands': {
        'gloves': {},
        'bare': {},
    },
    'trousers': {
        'work trousers': {},
        'dress trousers': {'crease': True},  # a fine wool, welt pockets behind, no rivets; `crease`: pressed down each leg's front and back
    },
    'feet': {
        'work boots': {},
        'derby shoes': {},  # a low lace-up leather shoe on a slimmer last: a thin sole with a stepped heel, a plain rounded toe
    },
    'apron': {
        'bib apron': {'material': 'canvas', 'straps': 'neck', 'pockets': [], 'stripe': True, 'badge': True, 'bow': True, 'dirt': 0.45},
        # material: canvas | leather; straps: neck (one strap round it) | crossback (over each shoulder, crossed behind);
        # pockets: of 'chest' and 'hip' (a pair each)
    },
    'belt': {
        'utility belt': {'pieces': ['reader', 'holder', 'bottles', 'towel']},
        'leather belt': {'pieces': ['towel']},  # a plain belt and buckle over the apron; pieces of 'towel', 'opener'
    },
    'neck': {
        'work cap': {},
        'badge lanyard': {},  # the outfit's own badge lanyard (`armorkit.lanyard`), laid on its own shirt: the neck part of the outfit's number
    },
    'robe': {
        'puffer jacket': {'open': False},
        # a suit jacket (the office worker 5010): single-breasted, notched lapels, two buttons, flap pockets, its collar
        # laid flat under the shirt's; `open`: worn unbuttoned, the shirt and tie showing between its fronts
        'blazer': {'open': True},
    },
}
# The settings that take one of a few values (a list setting: any of them, each once); the rest are numbers or flags.
CHOICES = {
    ('shirt', 'sleeve.end'): ('cuff', 'rolled'), ('shirt', 'neck'): ('buttoned', 'open'), ('shirt', 'pocket'): ('left', 'right', None), ('shirt', 'patch'): ('left', 'right', None), ('shirt', 'tie'): ('neat', 'loose', None),
    ('apron', 'material'): ('canvas', 'leather'), ('apron', 'straps'): ('neck', 'crossback'), ('apron', 'pockets'): ('chest', 'hip'),
    ('belt', 'pieces'): ('reader', 'holder', 'bottles', 'towel', 'opener'),
}
PIECES = {'leather belt': ('towel', 'opener')}  # the pieces of a belt that takes only some of them
# The least and the most a number may be: a share of a limb, metres, or how soiled.
RANGES = {
    ('shirt', 'sleeve.to'): (0.3, 1.0), ('shirt', 'stripe.below_neck'): (0.0, 1.0), ('shirt', 'stripe.width'): (0.001, 0.3),
    ('shirt', 'stripe.sleeve_from'): (0.0, 0.5), ('forearms', 'from'): (0.05, 0.9), ('apron', 'dirt'): (0.0, 1.0),
}
GARMENTS = tuple(DEFAULTS)
OPTIONAL = ('apron', 'belt', 'neck')  # may be null: the outfit has none
KINDS = {garment: tuple(kinds) for garment, kinds in DEFAULTS.items()}
NULLABLE = ('stripe', 'patch', 'pocket', 'tie')  # settings that may be null: there is none
VARIANT_KEYS = {'name', 'number', 'dirt', 'coated', 'belt', 'bag'}  # a belt-slot variant: the apron soiled, coated, or worn without the
# belt; or, of an outfit without an apron, its belt with a shoulder bag (`bag`: the strap over the right shoulder, the bag on the right hip)


def _typed(value, default, where):
    """`value`, refused unless it is of `default`'s kind: a flag, a number, a word, a list or an object."""
    kinds = {bool: (bool, 'true or false'), int: ((int, float), 'a number'), float: ((int, float), 'a number'), str: (str, 'a word'),
             list: (list, 'a list'), dict: (dict, 'an object')}
    kind, said = kinds[type(default)]
    require(isinstance(value, kind) and (isinstance(default, bool) or not isinstance(value, bool)), f'{where}: {value!r} is not {said}')
    return value


def _merged(given, defaults, where):
    """`given` over `defaults`, key by key, a nested setting merged too; a key the defaults lack is refused."""
    require(isinstance(given, dict), f'{where}: settings are an object')
    unknown = sorted(set(given) - set(defaults))
    require(not unknown, f'{where}: no such setting {", ".join(unknown)}; the settings are {", ".join(sorted(defaults)) or "none"}')
    out = copy.deepcopy(defaults)
    for key, value in given.items():
        if value is None and key in NULLABLE:
            out[key] = None
        elif isinstance(_typed(value, defaults[key], f'{where}.{key}'), dict):
            out[key] = _merged(value, defaults[key], f'{where}.{key}')
        else:
            out[key] = value
    return out


def _garment(name, given, where):
    require(isinstance(given, dict) and isinstance(given.get('kind'), str), f'{where}: a garment names its kind')
    kind = given['kind']
    require(kind in DEFAULTS[name], f'{where}: TailorKit builds no {name} of kind {kind!r}; it builds {", ".join(KINDS[name])}')
    settings = _merged({key: value for key, value in given.items() if key != 'kind'}, DEFAULTS[name][kind], where)
    for (garment, path), allowed in CHOICES.items():
        if garment != name:
            continue
        value = settings
        for key in path.split('.'):
            value = value.get(key) if isinstance(value, dict) else None
            if value is None and key != path.split('.')[-1]:
                break
        else:
            values = value if isinstance(value, list) else [value]
            require(all(one in allowed for one in values) and len(set(values)) == len(values),
                    f'{where}.{path}: {value!r} is not of {", ".join(map(str, allowed))}')
    if name == 'belt':
        refused = [one for one in settings['pieces'] if one not in PIECES.get(kind, CHOICES['belt', 'pieces'])]
        require(not refused, f'{where}.pieces: a {kind} takes no {", ".join(refused)}')
    for (garment, path), (least, most) in RANGES.items():
        if garment != name:
            continue
        value = settings
        for key in path.split('.'):
            value = value.get(key) if isinstance(value, dict) else None
        require(value is None or least <= value <= most, f'{where}.{path}: {value!r} is not {least:g}-{most:g}')
    return {'kind': kind, **settings}


def validate(document):
    """The design, checked and whole: every garment with every setting, defaults filled in."""
    require(isinstance(document, dict) and document.get('kind') == KIND and document.get('schemaVersion') == 1,
            f'A design is of kind {KIND}, schema 1')
    unknown = sorted(set(document) - {'schemaVersion', 'kind', 'model', 'number', 'sheet', 'look', 'wear', 'garments', 'variants', 'notes'})
    require(not unknown, f'A design has no setting {", ".join(unknown)}')
    model = document.get('model')
    require(isinstance(model, str) and model and model == model.lower() and model.replace('-', '').isalnum(), 'A design names its model in lowercase')
    number = document.get('number')
    require(type(number) is int and 1000 <= number <= 9999, f'{model}: its number is a part number 1000-9999')
    sheet = document.get('sheet')
    require(isinstance(sheet, dict) and isinstance(sheet.get('name'), str) and sheet['name'], f'{model}: it names the sheet it was read from')
    look = document.get('look')
    require('look' not in document or isinstance(look, str) and (REPO / look).is_file() and not Path(look).is_absolute() and (REPO / look).resolve().is_relative_to(REPO), f'{model}: its look {look!r} is no file of the repository')
    wear = document.get('wear', 0.5)
    require(isinstance(wear, (int, float)) and not isinstance(wear, bool) and 0.0 <= wear <= 1.0, f'{model}: wear is 0-1')
    given = document.get('garments')
    require(isinstance(given, dict), f'{model}: its garments are an object')
    unknown = sorted(set(given) - set(GARMENTS))
    require(not unknown, f'{model}: TailorKit builds no {", ".join(unknown)}; its garments are {", ".join(GARMENTS)}')
    garments = {}
    for name in GARMENTS:
        if name == 'robe':
            robes = given.get('robe', [])
            require(isinstance(robes, list), f'{model}.robe: a list of robes, each with its number')
            garments['robe'] = []
            for k, robe in enumerate(robes):
                require(isinstance(robe, dict) and type(robe.get('number')) is int, f'{model}.robe[{k}]: a robe has its number')
                require(1000 <= robe['number'] <= 9999, f'{model}.robe[{k}]: its number is a part number 1000-9999')
                garments['robe'].append({'number': robe['number'], **_garment('robe', {key: value for key, value in robe.items() if key != 'number'}, f'{model}.robe[{k}]')})
            continue
        require(name in given, f'{model}: it says what is worn as its {name}' + (' (null for none)' if name in OPTIONAL else ''))
        if given[name] is None:
            require(name in OPTIONAL, f'{model}: every outfit has its {name}')
            garments[name] = None
            continue
        garments[name] = _garment(name, given[name], f'{model}.{name}')
    variants = []
    require(isinstance(document.get('variants', []), list), f'{model}: its variants are a list, empty for none')
    for k, variant in enumerate(document.get('variants', [])):
        require(isinstance(variant, dict) and isinstance(variant.get('name'), str) and type(variant.get('number')) is int,
                f'{model}.variants[{k}]: a variant has its name and number')
        unknown = sorted(set(variant) - VARIANT_KEYS)
        require(not unknown, f'{model}.variants[{k}]: no such setting {", ".join(unknown)}')
        bagged = variant.get('bag') is True
        require(garments['apron'] is not None or bagged, f'{model}.variants[{k}]: a variant is of the apron or a shoulder bag\'s, and the outfit has no apron')
        require(garments['apron'] is None or 'bag' not in variant, f'{model}.variants[{k}]: a shoulder bag is not worn over an apron')
        require(not bagged or (garments['belt'] is not None and not set(variant) & {'dirt', 'coated', 'belt'}),
                f'{model}.variants[{k}]: a shoulder bag is worn with the outfit\'s belt, and has no dirt, coating or belt setting')
        settings = {'dirt': 0.0 if garments['apron'] is None else garments['apron']['dirt'], 'coated': False, 'belt': True, 'bag': False}
        for key in set(variant) & set(settings):
            _typed(variant[key], settings[key], f'{model}.variants[{k}].{key}')
        require(0.0 <= variant.get('dirt', 0.0) <= 1.0, f'{model}.variants[{k}].dirt: {variant.get("dirt")!r} is not 0-1')
        require(1000 <= variant['number'] <= 9999, f'{model}.variants[{k}]: its number is a part number 1000-9999')
        variants.append({**settings, **variant})
    names = [variant['name'] for variant in variants]
    require(len(set(names)) == len(names), f'{model}: two of its variants share a name')
    numbers = [number] + [variant['number'] for variant in variants]
    require(len(set(numbers)) == len(numbers), f'{model}: two of its belt parts share a number')
    robes = [robe['number'] for robe in garments['robe']]
    require(len(set(robes)) == len(robes), f'{model}: two robes share a number')
    return {**document, 'wear': float(wear), 'garments': garments, 'variants': variants}


def digest(designed):
    """The sha256 of a design as it is built, for the build's record (`tailor.run`)."""
    return hashlib.sha256(json.dumps(designed, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()


def load(path):
    """The design at `path`, or the model's in `DESIGNS` when `path` names no file."""
    path = Path(path)
    if not path.suffix and not path.is_file():
        path = DESIGNS / f'{path.name}.json'
    require(path.is_file(), f'No design at {path}')
    designed = validate(json.loads(path.read_text(encoding='utf-8')))
    require(path.resolve().parent != DESIGNS or designed['model'] == path.stem, f'{path} is a design of {designed["model"]}, not {path.stem}')
    return designed
