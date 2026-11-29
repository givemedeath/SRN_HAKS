"""A tileset's tiles pointed at their own copies of shared textures, and their coloured meshes made white.

A texture several tilesets draw is restyled for all of them at once. Where one of them should keep the old look, the
restyled set draws a copy under a new name instead: the starship interior keeps its beige slab floor `d_ground03`, and
the Futuristic City draws `fcx_ground03` (user, 2026-11-24). The material spec makes the copy (`copy`); here the
tiles' meshes are given its name.

A mesh also carries colours of its own, which the game multiplies into its texture and adds as glow. The Futuristic
City's monument was red and its sign yellow by those colours, whatever was drawn on them (2026-11-24): `whitened`
gives such a mesh white surface colours, and a white glow where it glowed.

A mesh that glowed for what was drawn on it goes dark when that is drawn anew: Beholder Caves' lava glowed by its
meshes' colours, and the caverns' copy draws dark rock in its place (srx02 release D, 2026-11-28). `darkened` takes
such a mesh's glow away.

The list (`docs/tilesets/<set>/retexture.json`): {"tileset", "copies": {shared texture: the set's own copy},
"white": [textures whose meshes take white colours], "dark": [textures whose meshes glow no more],
"emitters": {an emitter's texture: the colour its particles start in}}. Beholder Caves' smoke rose lava-orange off
the tunnel floors; the caverns' copy starts it grey (user, 2026-11-28: "fix the warm spot on the rock walls"). `write` puts the changed models in a review's overlay."""
import re
from pathlib import Path

from . import inventory, require
from .lamps import PACKS

RESREF = 16
MESH = re.compile(r'(?ims)^[ \t]*node[ \t]+(?:trimesh|danglymesh|skin|animmesh)[ \t]+(\S+).*?^[ \t]*endnode')
BITMAP = re.compile(r'(?im)^([ \t]*(?:bitmap|texture0)[ \t]+)(\S+)')
COLOUR = re.compile(r'(?im)^([ \t]*(selfillumcolor|ambient|diffuse)[ \t]+)([^\r\n]*?)([ \t]*)(?=\r?$)')
WHITE = '1.0 1.0 1.0'


def _geometry(text):
    """(a model's geometry, its animations): only the first is changed."""
    start = re.search(r'(?im)^[ \t]*newanim[ \t]', text)
    return (text[:start.start()], text[start.start():]) if start else (text, '')


def renamed(text, copies):
    """(the model's text with every mesh that draws a texture of `copies` drawing its copy, {texture: copy} as used).
    The walkmesh is no mesh here: what it names is left, as is everything else of it."""
    wanted = {old.lower(): new for old, new in copies.items()}; used = {}
    geometry, rest = _geometry(text)

    def one(found):
        new = wanted.get(found.group(2).lower())
        if new is None:
            return found.group(0)
        used[found.group(2).lower()] = new; return found.group(1) + new
    return MESH.sub(lambda mesh: BITMAP.sub(one, mesh.group(0)), geometry) + rest, used


def whitened(text, textures):
    """(the model's text with the meshes drawing one of `textures` white, their names). A mesh's surface colours become
    white; its glow becomes white only where it glowed, so a mesh that was unlit stays unlit."""
    wanted = {one.lower() for one in textures}; meshes = []
    geometry, rest = _geometry(text)

    def one(found):
        block = found.group(0); bitmap = BITMAP.search(block)
        if not bitmap or bitmap.group(2).lower() not in wanted:
            return block
        glow = [value for line in COLOUR.finditer(block) if line.group(2).lower() == 'selfillumcolor' for value in line.group(3).split()]
        require(all(re.fullmatch(r'[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?', value, re.I) for value in glow), f'{found.group(1)}: a glow that is no colour ({" ".join(glow)})')
        glows = any(float(value) > 0 for value in glow)
        new = COLOUR.sub(lambda line: line.group(1) + (line.group(3) if line.group(2).lower() == 'selfillumcolor' and not glows else WHITE) + line.group(4), block)
        if new != block:
            meshes.append(found.group(1))
        return new
    return MESH.sub(one, geometry) + rest, meshes


def darkened(text, textures):
    """(the model's text with the meshes drawing one of `textures` glowing no more, their names). A mesh's glow is
    taken away where it is set and where its animations raise it (glow keys, bezier tangents too); a mesh that glowed
    nowhere is left."""
    wanted = {one.lower() for one in textures}; meshes = []; drawing = set()
    geometry, rest = _geometry(text)

    def one(found):
        block = found.group(0); bitmap = BITMAP.search(block)
        if not bitmap or bitmap.group(2).lower() not in wanted:
            return block
        drawing.add(found.group(1).lower())
        new = COLOUR.sub(lambda line: line.group(1) + ('0.0 0.0 0.0' if line.group(2).lower() == 'selfillumcolor' else line.group(3)) + line.group(4), block)
        if new != block and any(float(value) > 0 for line in COLOUR.finditer(block) if line.group(2).lower() == 'selfillumcolor' for value in line.group(3).split()):
            meshes.append(found.group(1)); return new
        return block
    geometry = MESH.sub(one, geometry)
    if drawing and rest:  # a glow the animations raise, with or without one set: its keys go dark too
        def animated(found):
            if found.group(1).lower() not in drawing:
                return found.group(0)
            out, keys, lit = [], False, False
            for line in found.group(0).splitlines(keepends=True):
                words = line.split()
                if words and keys and re.fullmatch(NUMBER, words[0]) and len(words) >= 4:
                    lit = lit or any(float(value) != 0 for value in words[1:] if re.fullmatch(NUMBER, value))
                    body = line.rstrip('\r\n'); end = line[len(body):]; lead = body[:len(body) - len(body.lstrip())]
                    line = lead + ' '.join([words[0], *('0.0' for _ in words[1:])]) + end  # a bezier key's tangents too
                elif words:
                    keys = words[0].lower() in ('selfillumcolorkey', 'selfillumcolorbezierkey')
                out.append(line)
            if lit and found.group(1).lower() not in {mesh.lower() for mesh in meshes}:
                meshes.append(found.group(1))
            return ''.join(out)
        rest = ANIMATED.sub(animated, rest)
    return geometry + rest, meshes


ANIMATED = re.compile(r'(?ims)^[ \t]*node[ \t]+\S+[ \t]+(\S+).*?^[ \t]*endnode')
EMITTER = re.compile(r'(?ims)^[ \t]*node[ \t]+emitter[ \t]+(\S+).*?^[ \t]*endnode')
EMITTER_TEXTURE = re.compile(r'(?im)^[ \t]*texture[ \t]+(\S+)')
START = re.compile(r'(?im)^([ \t]*colorStart[ \t]+)([^\r\n]*?)([ \t]*)(?=\r?$)')
LATER = re.compile(r'(?im)^[ \t]*(colorMid|colorEnd)\b[ \t]*([^\r\n]*)')
NUMBER = r'[-+]?(?:\d+\.?\d*|\.\d+)'


def emitter_colours(spec):
    """A retexture list's {emitter texture, lower case: start colour}, each colour three numbers 0-1."""
    found = spec.get('emitters', {}); require(isinstance(found, dict), '`emitters` maps an emitter\'s texture to a colour')
    for name, colour in found.items():
        require(isinstance(name, str) and re.fullmatch(r'[A-Za-z0-9_\-]{1,%d}' % RESREF, name), f'{name}: a texture\'s name is at most {RESREF} letters, digits, _ or -')
        parts = str(colour).split()
        require(len(parts) == 3 and all(re.fullmatch(NUMBER, one) and 0 <= float(one) <= 1 for one in parts), f'{name}: a colour is three numbers 0-1, not {colour!r}')
    return {name.lower(): ' '.join(str(colour).split()) for name, colour in found.items()}


def smoked(text, colours):
    """(the model's text with each emitter drawing a texture of `colours` starting in its colour, their names).
    Animations are left."""
    meshes = []
    geometry, rest = _geometry(text)

    def one(found):
        block = found.group(0); texture = EMITTER_TEXTURE.search(block)
        colour = colours.get(texture.group(1).lower()) if texture else None
        if colour is None:
            return block
        for later in LATER.finditer(block):  # the particles turn to these as they rise: a warm one undoes the start's
            values = [float(value) for value in later.group(2).split()[:3] if re.fullmatch(NUMBER, value)]
            require(len(values) == 3, f'{found.group(1)}: its {later.group(1)} is not three numbers: {later.group(2).strip()!r}')
            require(max(values) - min(values) < 1e-6, f'{found.group(1)}: its {later.group(1)} {later.group(2).strip()} is not grey: only the start colour is set')
        new = START.sub(lambda line: line.group(1) + colour + line.group(3), block)
        if new != block:
            meshes.append(found.group(1))
        return new
    return EMITTER.sub(one, geometry) + rest, meshes


def checked(spec):
    """A retexture list's ({texture: copy}, [white textures], [dark textures]), each name one a model can carry."""
    copies, white, dark = spec.get('copies', {}), spec.get('white', []), spec.get('dark', [])
    require(isinstance(copies, dict) and isinstance(white, list) and isinstance(dark, list) and (copies or white or dark or spec.get('emitters')), 'A retexture list has `copies`, `white`, `dark` or `emitters`')
    require(not {one.lower() for one in white} & {one.lower() for one in dark}, 'A texture is white or dark, not both')
    for name in list(copies) + list(copies.values()) + list(white) + list(dark):
        require(isinstance(name, str) and re.fullmatch(r'[A-Za-z0-9_\-]{1,%d}' % RESREF, name), f'{name}: a texture\'s name is at most {RESREF} letters, digits, _ or -')
    low = [new.lower() for new in copies.values()]
    require(len(set(low)) == len(low) and not set(low) & {old.lower() for old in copies}, 'Each copy has a name of its own, and none is a texture copied')
    return copies, white, dark


def write(repo, tileset, spec, folder, *, shared=()):
    """Write the changed models of a tileset into `folder` (a review's overlay; a model already there is changed in
    place) and tell {model: {'copies': {texture: copy}, 'white': [meshes], 'dark': [meshes], 'emitters': [emitters]} or 'shared
    with ...'}. A model another
    tileset draws too is left, unless that tileset is in `shared` (the merged set, which takes the change with the
    tile). A model whose walkmesh would differ afterwards is a refusal: nothing here touches one."""
    from .apply import noted
    copies, white, dark = checked(spec); colours = emitter_colours(spec); folder = Path(folder); folder.mkdir(parents=True, exist_ok=True); told = {}
    require(str(spec.get('tileset', tileset)).lower() == tileset.lower(), f'The list is {spec.get("tileset")}\'s, not {tileset}\'s: its copies are that set\'s own')
    low = {old.lower(): new for old, new in copies.items()}
    white = list(white) + [low[one.lower()] for one in white if one.lower() in low]  # a copied texture is drawn under its copy's name by then
    dark = list(dark) + [low[one.lower()] for one in dark if one.lower() in low]
    for name, file, text, others, source in inventory.drawn_copies(repo, tileset.lower(), folder, PACKS):
        new, used = renamed(text, copies); new, meshes = whitened(new, white); new, unlit = darkened(new, dark); new, smoke = smoked(new, colours)
        if new == text:
            continue
        if set(others) - {one.lower() for one in shared}:
            told[name] = 'shared with ' + ', '.join(others); continue
        require(inventory.walk_hash(new) == inventory.walk_hash(text), f'{name}: the walkmesh would change')
        noted(folder, file, source); (folder / file).write_bytes(new.encode('cp1252'))
        told[name] = {**({'copies': used} if used else {}), **({'white': meshes} if meshes else {}), **({'dark': unlit} if unlit else {}), **({'emitters': smoke} if smoke else {})}
    return told
