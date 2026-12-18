"""Rows for envkit models in the placeables table.

The table is appended to and never renumbered: a placed object names its row by number, so a row once given stays
that model's. New rows follow the last row's own layout, column for column, so the file reads as before."""
import re

from . import require

COLUMNS = ('Label', 'StrRef', 'ModelName', 'LightColor', 'LightOffsetX', 'LightOffsetY', 'LightOffsetZ', 'SoundAppType', 'ShadowSize', 'BodyBag',
           'LowGore', 'Reflection', 'Static')
TOKEN = re.compile(r'"[^"]*"|\S+')
PREFIX = '[envkit]'
RESREF = re.compile(r'[a-z0-9_]{1,16}')  # a model or blueprint name: the game reads these letters alike whatever the code page
# Rows of the game's lightcolor.2da, which no pack here overrides: 0 Black (no light) to 31 Orange (the NWN:EE
# stock table, kept as SR_NWN content/reference/nwn-ee/r1284/2da/effective/default/lightcolor.2da; review, 2026-11-14).
LIGHT_COLOURS = range(1, 32)
# What each of those rows casts, its RED, GREEN and BLUE (read from the game's table, 2026-12-17): a prop's light is a
# node of its model in that colour (`convert.light_lines`), and its row of this table names none.
LIGHT_RGB = {1: (0.6, 0.6, 0.6), 2: (1.2, 1.2, 1.2), 3: (2, 2, 2), 4: (0.94, 0.94, 0.5), 5: (0.96, 0.87, 0.03), 6: (1.9, 1.9, 1), 7: (1.9, 1.7, 0.06), 8: (0.72, 0.87, 0.56),
             9: (0.06, 0.93, 0.21), 10: (1.4, 1.8, 1.4), 11: (0.12, 1.85, 0.42), 12: (0.65, 0.96, 0.91), 13: (0.18, 0.84, 0.94), 14: (1.3, 1.92, 1.82), 15: (0.36, 1.68, 1.9),
             16: (0.7, 0.7, 1.2), 17: (0.4, 0.4, 0.95), 18: (1.4, 1.4, 2.4), 19: (0.8, 0.8, 1.9), 20: (0.92, 0.65, 0.92), 21: (0.76, 0.25, 0.95), 22: (1.84, 1.3, 1.84),
             23: (1.5, 0.5, 1.9), 24: (1, 0.5, 0.5), 25: (1, 0.15, 0.1), 26: (2, 1.2, 1.2), 27: (2, 0.5, 0.2), 28: (1, 0.75, 0.3), 29: (1, 0.5, 0), 30: (1.85, 1.2, 0.6),
             31: (1.9, 0.7, 0)}
LIGHT = slice(4, 8)  # a row's LightColor and LightOffsetX, Y and Z, counting its number as the first value
SOUND = slice(8, 9)  # a row's SoundAppType, counted likewise


def _read(text):
    """The values of every numbered row of the table that names a model, row by row."""
    end = '\r\n' if '\r\n' in text else '\n'
    for line in text.rstrip('\r\n').split(end)[3:]:
        tokens = TOKEN.findall(line)
        if len(tokens) > 3 and tokens[0].isdigit():
            yield tokens


def rows(text):
    """{model: row number} of every row in the table, by the model it names (lower case)."""
    found = {}
    for tokens in _read(text):
        found.setdefault(tokens[3].lower(), int(tokens[0]))
    return found


def register(text, entries, *, again=False):
    """(text, {model: row}) with one row appended per entry: [{model, label, sound}]. `sound` is the row of
    placeableobjsnds.2da the object sounds like when struck or used, or None for no sound. A model the table already
    names is refused, unless `again`: a fixture's throwaway table gives the model under test a row of its own."""
    end = '\r\n' if '\r\n' in text else '\n'; lines = text.rstrip('\r\n').split(end)
    require(lines[0].startswith('2DA V2.0') and tuple(lines[2].split()) == COLUMNS, 'Unexpected placeables table')
    last = lines[-1]; spans = [match.start() for match in TOKEN.finditer(last)]
    require(len(spans) == len(COLUMNS) + 1 and last.split()[0].isdigit(), 'The last row of the placeables table is not a full row')
    named = set() if again else set(rows(text))
    number, made = int(last.split()[0]), {}
    for entry in entries:
        model, label = entry['model'], entry['label']
        require(RESREF.fullmatch(model), 'A placeable model is a lowercase resref: ' + model)
        require(model not in named, 'The placeables table already names ' + model)
        sound = entry['sound']
        require(label and '"' not in label and (sound is None or (isinstance(sound, int) and sound >= 0)), 'A placeable needs a label and a sound row: ' + model)
        number += 1; named.add(model); made[model] = number
        values = [str(number), f'"{PREFIX}{label}"', '****', model, *light_values(entry.get('light')), '****' if sound is None else str(sound), '1', '0', '****', '****', '1']
        lines.append(_laid(spans, values, len(last)))
    return end.join(lines) + end, made


def light_values(light):
    """The four light values of a row: a light {colour, at} gives its row of lightcolor.2da and where it stands from
    the object's origin, in metres (x, y, z); None gives none (`****`). A row that names a light colour makes the game
    light what stands round the object, as the stock lamp post's does; `SetPlaceableIllumination` and
    `RecomputeStaticLighting` put it out and back on. The kit's own props cast theirs from a node of the model since
    2026-12-17 (`convert.light_lines`) and their rows name none: a row's light is still written for a fixture's
    throwaway table, and read to tell a row that names one (`lit`)."""
    if light is None:
        return ['****'] * 4
    require(isinstance(light, dict) and set(light) == {'colour', 'at'} and type(light['colour']) is int and light['colour'] in LIGHT_COLOURS
            and isinstance(light['at'], list) and len(light['at']) == 3 and all(type(v) in (int, float) for v in light['at']),
            f'A light is {{colour: a row of lightcolor.2da, {LIGHT_COLOURS[0]} (DimWhite) to {LIGHT_COLOURS[-1]} (Orange), at: [x, y, z] metres from the object}}')
    return [str(light['colour']), *(f'{float(v):.4f}' for v in light['at'])]


def lights(text, wanted):
    """(text) with the light values of each model's own row ({model: light or None}) set as given. The kit clears
    them with None: a prop's light is a node of its model (`convert.light_lines`). Nothing else of the table changes."""
    return _set(text, wanted, LIGHT, light_values, 'These have no row to light: ')


def sounded(text, wanted):
    """(text) with the sound of each model's own row ({model: row of placeableobjsnds.2da, or None}) set as given: a
    row was left the sound it was registered with, so a sound corrected in a game set never reached the table (the
    magic props, 2026-12-04, and twenty-three older props, 2026-12-05). Nothing else of the table changes."""
    bad = sorted(model for model, sound in wanted.items() if not (sound is None or (type(sound) is int and sound >= 0)))
    require(not bad, 'A sound is a row of placeableobjsnds.2da, or null for none: ' + ', '.join(bad))
    return _set(text, wanted, SOUND, lambda sound: ['****' if sound is None else str(sound)], 'These have no row to give a sound: ')


def _set(text, wanted, where, values_of, missing):
    """(text) with the values at `where` of each wanted model's own row set to `values_of` what is wanted for it."""
    end = '\r\n' if '\r\n' in text else '\n'; lines = text.rstrip('\r\n').split(end); found = rows(text)
    require(all(model in found for model in wanted), missing + ', '.join(sorted(set(wanted) - set(found))))
    for index in range(3, len(lines)):
        tokens = TOKEN.findall(lines[index])
        if len(tokens) == len(COLUMNS) + 1 and tokens[0].isdigit() and tokens[3].lower() in wanted and found[tokens[3].lower()] == int(tokens[0]):
            values = list(tokens); values[where] = values_of(wanted[tokens[3].lower()])
            if values != tokens:
                lines[index] = _laid([match.start() for match in TOKEN.finditer(lines[index])], values, len(lines[index]))
    return end.join(lines) + end


def _laid(spans, values, width):
    """A row with each value at its column, or one space on where the one before ran long."""
    line = ''
    for start, value in zip(spans, values):
        line = (line.ljust(start) if len(line) < start else line + ' ') + value
    return line.ljust(width)


def lit(text):
    """{model: its row's LightColor} of every row in the table that names a light: the first such row of a model, as
    `rows` and `listed` take a model's first."""
    found = {}
    for tokens in _read(text):
        if len(tokens) > 4 and tokens[4] != '****':
            found.setdefault(tokens[3].lower(), tokens[4])
    return found


def sounds(text):
    """{model: sound row or None} of every row in the table: its SoundAppType, None where it has none."""
    found = {}
    for tokens in _read(text):
        if len(tokens) > 8:
            found.setdefault(tokens[3].lower(), int(tokens[8]) if tokens[8].isdigit() else None)
    return found


def listed(text):
    """{model: (row number, label)} of every row in the table, the label without its quotes."""
    found = {}
    for tokens in _read(text):
        found.setdefault(tokens[3].lower(), (int(tokens[0]), tokens[1].strip('"')))
    return found


def withdraw(text, model, published):
    """(text, the row taken out, {model: its new row}) with `model`'s row gone and every row after it one lower.
    `published` is the table as others have it (the base branch's): the table is never renumbered for them, so only
    a row that stands after the last one published can go, and with it only unpublished rows move. Happenstance's
    trash can was taken out of an unpublished batch by hand, its 26 later rows moved one by one (2026-12-04)."""
    end = '\r\n' if '\r\n' in text else '\n'; lines = text.rstrip('\r\n').split(end); found = rows(text)
    require(model in found, 'The placeables table names no ' + model)
    # Every numbered line counts: the stock table names some models in several rows, and `listed` keeps one of each.
    numbered = (TOKEN.findall(line) for line in published.rstrip('\r\n').replace('\r\n', '\n').split('\n')[3:])
    row = found[model]; last = max((int(tokens[0]) for tokens in numbered if tokens and tokens[0].isdigit()), default=-1)
    require(row > last, f'{model} has row {row} and the published table runs to {last}: a placed object names its row by number, so a published row is '
            'never taken out or moved. Leave the row and stop offering the prop (take its blueprint out of the palette)')
    kept, moved = lines[:3], {}
    for line in lines[3:]:
        tokens = TOKEN.findall(line); number = int(tokens[0]) if tokens and tokens[0].isdigit() else None
        if number == row:
            continue
        if number is not None and number > row:
            line = _laid([match.start() for match in TOKEN.finditer(line)], [str(number - 1), *tokens[1:]], len(line))
            if len(tokens) > 3:
                moved[tokens[3].lower()] = number - 1
        kept.append(line)
    return end.join(kept) + end, row, moved
