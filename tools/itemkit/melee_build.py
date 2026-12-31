"""Build code-drawn melee weapons from their side pictures to compiled game models, in one command.

    python -m tools.itemkit.melee_build OUT [WEAPON...] --blender BLENDER52 --addon NEVERBLENDER [--ascii | --package]

WEAPON is a name in `melee_swords.SWORDS`, `melee_knives.KNIVES`, `melee_clubs.CLUBS` or `melee_shafts.SHAFTS` (default: all). Its picture and mask are in `sources/srn_weapon/melee-pictures`.
OUT must be new; OUT/resources then holds each weapon's three part models, its picture and the parts' icons under the
published names, OUT/mesh the triangles. `--ascii` stops before the compiler. A weapon whose published icons are missing
is refused: the new ones take their canvas and place. `--package` also writes OUT/packages/WEAPON for `publish --replace`:
an archive of the weapon's files with the published blueprint, byte for byte. Nothing here publishes.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from . import melee_native
from .melee_shapes import PICTURES
from .melee_clubs import CLUBS
from .melee_knives import KNIVES
from .melee_shafts import SHAFTS
from .melee_swords import SWORDS

REPO = Path(__file__).resolve().parents[2]
WEAPONS = {**SWORDS, **KNIVES, **CLUBS, **SHAFTS}

# How far along the weapon a closed fist reaches from the hand's point, in metres: male (-.057, .066), female (-.044, .046), measured on
# srn_body's p?h0_handr001. In the stock two-hand clips the left fist's middle is .07 to .15 behind the right one's.
FIST = (-.057, .066)
# Where a weapon lies in the hand: the named shape starts this far above it, so a guard clears the fist and is not a hand's width away.
HOLD = {
    'katana': ('guard', .070), 'nodachi': ('guard', .090), 'claymore': ('guard', .070), 'vibro': ('guard', .068), 'sword': ('guard', .068),
    'mono': ('guard', .070), 'cougarshort': ('guard', .074), 'cougarsword': ('guard', .068),
    'knife': ('guard', .069), 'ceramic': ('guard', .068), 'survival': ('guard', .068), 'vibroknife': ('guard', .072), 'cougarknife': ('guard', .072),
    'victorinox': ('guard', .068), 'kris': ('guard', .066), 'sai': ('hub', .066),
    'mace': ('core', .302), 'baton': ('collar', .066), 'club': ('collar', .066), 'stunbaton': ('guard', .070), 'az150': ('box', .068), 'taserclub': ('collar', .071), 'tonfa': ('grip', -.059),
    'tomahawk': ('haft', -.12), 'combataxe': ('grip', -.165), 'macauitl': ('board', .066),
    # the pole stance: the left hand is .63 to .73 further on, so a staff's middle lies between the two
    'polearm': ('grip', -.075), 'spear': ('butt', -.55), 'staff': ('lower', -.505), 'stunstaff': ('end', -.53), 'telestaff': ('end', -.53),
}

# Overall length in metres: a real weapon's on the 1.80 m Human, a little over it for the short ones, because the game's hands are a fifth
# larger than life (user, 2026-12-31: "size and scaling still needs review and adjustments. many look too large").
SIZE = {
    'katana': .98, 'nodachi': 1.35, 'claymore': 1.30, 'sword': .95, 'cougarsword': 1.08, 'rapier': 1.02, 'mono': .82, 'vibro': .70, 'cougarshort': .68,
    'knife': .33, 'ceramic': .31, 'survival': .33, 'vibroknife': .34, 'cougarknife': .40, 'victorinox': .44, 'kris': .46, 'sai': .50, 'katar': .53,
    'mace': .64, 'club': .62, 'bat': .84, 'baton': .55, 'stunbaton': .54, 'az150': .62, 'taserclub': .62, 'tonfa': .54, 'rattan': .64,
    'tomahawk': .48, 'combataxe': .90, 'macauitl': .92, 'polearm': 1.80, 'spear': 1.95, 'staff': 1.70, 'stunstaff': 1.75, 'telestaff': 1.75,
}
SLIM = {'bat': .88}              # thinner than its picture: the drawn barrel would be 8.7 cm thick at this length, a real one has 6.6
SHORT = {'katar': ('blade', .8)}   # this shape alone, along its length: the frame has to stay wide enough for the fist
HAFTS = ('katar', 'tonfa', 'mace', 'tomahawk', 'combataxe', 'polearm', 'spear', 'staff', 'stunstaff', 'telestaff')      # held across, or by a haft of any length
GRIP, BACK = .115, .07           # the least length of a grip, and how far behind the hand's point a weapon ends at least, in metres: the fist hides .057


def sized(name, made):
    """The triangles at the length `SIZE` gives, scaled about the hand's point."""
    p, n, shape = made['p'], made['n'].copy(), made['shape']; scale = SIZE[name] / np.ptp(p.reshape(-1, 3), 0).max(); p = p * scale; slim = SLIM.get(name, 1.)
    p = p * (slim, 1, slim); n = n / (slim, 1, slim)
    if name in SHORT:
        part, less = SHORT[name]; own = shape == part; z = p[own][..., 2]; p[own] = np.stack((p[own][..., 0], p[own][..., 1], z.max() + (z - z.max()) * less), -1); n[own] = n[own] / (1, 1, less)
    return {**made, 'p': p, 'n': n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-20)}


def stretched(made, extra):
    """The grip made longer by `extra` metres backwards from its front end; what lies behind it moves back."""
    p, n = made['p'].copy(), made['n'].copy(); y = p[..., 1].copy(); grip = y[made['shape'] == 'grip']; low, high = grip.min(), grip.max(); more = 1 + extra / (high - low); within = (y >= low) & (y <= high)
    p[..., 1] = np.where(y > high, y, np.where(within, high + (y - high) * more, y - extra)); n[..., 1] = np.where(within, n[..., 1] / more, n[..., 1])
    return {**made, 'p': p, 'n': n / np.linalg.norm(n, axis=-1, keepdims=True).clip(1e-20)}


def fitted(name, made):
    """The weapon at its size and in the hand, with a grip the fist does not hide whole."""
    made = sized(name, made)
    if name not in HAFTS:
        made = stretched(made, max(0., GRIP - np.ptp(made['p'][made['shape'] == 'grip'][..., 1]))); made = held(name, made); made = stretched(made, max(0., made['p'][..., 1].min() + BACK))
    return held(name, made)


def held(name, made):
    """The triangles moved along the weapon to where `HOLD` wants them."""
    if name not in HOLD: return made
    shape, start = HOLD[name]; p = made['p'].copy(); p[..., 1] += start - p[made['shape'] == shape][..., 1].min(); return {**made, 'p': p}


def mesh(name):
    """The weapon's triangles as the game holds it, and its picture."""
    told = WEAPONS[name]; weapon, how = told['build'](); made, picture = weapon.finish(**how); made = fitted(name, made)
    if told.get('turned'): made = {**made, 'p': made['p'] * (-1, 1, -1), 'n': made['n'] * (-1, 1, -1)}
    return made, picture


def write(name, out, repo=REPO, models=None, texture=None):
    """Its ASCII models, picture and icons. `models` and `texture`: other names than the published ones, for a trial beside them."""
    told = WEAPONS[name]; made, picture = mesh(name); faces = {}
    for (prefix, number), (as_prefix, as_number) in zip(told['models'], models or told['models'], strict=True):
        icons = [Image.open(repo / 'srn_weapon' / f'i{prefix}_{slot}_{number}.tga').convert('RGBA') for slot in melee_native.SLOTS]
        faces.update(melee_native.model(out, as_prefix, as_number, texture or told['texture'], made, picture, told['parts'], icons, told.get('solid', ())))
    (out / 'mesh').mkdir(exist_ok=True); np.savez(out / 'mesh' / f'{name}.npz', **made); return faces


def package(name, out, repo=REPO):
    """OUT/packages/NAME: what `publish.survey` reads for a weapon that takes a published one's place."""
    from . import publish
    from .native import write_verified_hak
    told = WEAPONS[name]; record, _ = publish.load_exact(repo / publish.PUBLICATION); item = next(i for i in record['items'] if i['id'] == told['item'])
    if len(item['blueprints']) != 1: raise ValueError(f'{name}: {told["item"]} has the blueprints {item["blueprints"]}; this command knows weapons with one')
    blueprint = item['blueprints'][0]; uti = repo / 'srn_weapon' / f'{blueprint}.uti'; fields = publish.crm.parse_gff(uti.read_bytes()); shown = f'{fields["ModelPart1"]:03}'
    prefix = next((p for p, number in told['models'] if number == shown), None)
    if prefix is None: raise ValueError(f'{name}: the blueprint {blueprint} shows part {shown}, not one of {told["models"]}')
    parts = [f'{p}_{slot}_{number}' for p, number in told['models'] for slot in melee_native.SLOTS]
    files = [out / 'resources' / f for p in parts for f in (f'{p}.mdl', f'i{p}.tga')] + [out / 'resources' / f'{told["texture"]}.tga', uti]
    folder = out / 'packages' / name / 'native'; folder.mkdir(parents=True); hak = folder / f'{blueprint}h.hak'; write_verified_hak(hak, files)
    native = {'kind': publish.MELEE, 'item': told['item'], 'displayName': item['name'], 'blueprint': blueprint, 'baseItem': fields['BaseItem'], 'itemClass': prefix, 'replacesStock': item.get('replacesStock', []), 'hak': {'path': hak.name, 'sha256': publish.sha(hak.read_bytes())}}
    (folder / 'native.json').write_text(json.dumps(native, indent=2) + '\n', encoding='utf-8', newline='\n'); return folder.parent


def build(out, names=(), blender=None, addon=None, ascii_only=False, repo=REPO, packages=False):
    out = Path(out).resolve(); names = list(dict.fromkeys(names or WEAPONS)); unknown = [n for n in names if n not in WEAPONS]
    if unknown: raise ValueError(f'No weapon {unknown}; there are {", ".join(WEAPONS)}')
    if out.exists() and any(out.iterdir()): raise FileExistsError(f'{out} is not empty: give a new folder')
    lost = [str(p) for n in names for p in (PICTURES / f'{n}.png', PICTURES / f'{n}-mask.png') if not p.is_file()]
    if lost: raise FileNotFoundError(f'No picture {", ".join(lost)}')
    if packages and ascii_only: raise ValueError('--package needs the compiled models: leave --ascii out')
    if not ascii_only:
        if not (blender and addon): raise ValueError('--blender and --addon are needed to compile; --ascii stops before')
        from tools.phenomorpher.phenomorpher.engine import neverblender_mdl
        neverblender_mdl.toolchain(blender, addon)
    out.mkdir(parents=True, exist_ok=True); told = {name: write(name, out, repo) for name in names}
    if not ascii_only:
        from .gun_build import compiled
        compiled(out, blender, addon)
        if packages:
            for name in names: package(name, out, repo)
    return told


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0]); parser.add_argument('out', type=Path); parser.add_argument('weapons', nargs='*')
    parser.add_argument('--blender', type=Path); parser.add_argument('--addon', type=Path); parser.add_argument('--ascii', action='store_true'); parser.add_argument('--package', action='store_true'); a = parser.parse_args(argv)
    try: told = build(a.out, a.weapons, a.blender, a.addon, a.ascii, packages=a.package)
    except (ValueError, OSError, RuntimeError) as error: parser.exit(1, f'{error}\n')
    for name, faces in told.items(): print(name, sum(faces.values()), 'triangles', faces)
    return 0


if __name__ == '__main__':
    sys.exit(main())
