"""Build code-drawn melee weapons from their side pictures to compiled game models, in one command.

    python -m tools.itemkit.melee_build OUT [WEAPON...] --blender BLENDER52 --addon NEVERBLENDER [--ascii]

WEAPON is a name in `melee_swords.SWORDS`, `melee_knives.KNIVES` or `melee_clubs.CLUBS` (default: all). Its picture and mask are in `sources/srn_weapon/melee-pictures`.
OUT must be new; OUT/resources then holds each weapon's three part models, its picture and the parts' icons under the
published names, OUT/mesh the triangles. `--ascii` stops before the compiler. A weapon whose published icons are missing
is refused: the new ones take their canvas and place. Nothing here publishes.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from . import melee_native
from .melee_shapes import PICTURES
from .melee_clubs import CLUBS
from .melee_knives import KNIVES
from .melee_swords import SWORDS

REPO = Path(__file__).resolve().parents[2]
WEAPONS = {**SWORDS, **KNIVES, **CLUBS}

# How far along the weapon a closed fist reaches from the hand's point, in metres: male (-.057, .066), female (-.044, .046), measured on
# srn_body's p?h0_handr001. In the stock two-hand clips the left fist's middle is .07 to .15 behind the right one's.
FIST = (-.057, .066)
# Where a weapon lies in the hand: the named shape starts this far above it, so a guard clears the fist and is not a hand's width away.
HOLD = {
    'katana': ('guard', .070), 'nodachi': ('guard', .090), 'claymore': ('guard', .070), 'vibro': ('guard', .068), 'sword': ('guard', .068),
    'mono': ('guard', .070), 'cougarshort': ('guard', .074), 'cougarsword': ('guard', .068),
    'knife': ('guard', .069), 'ceramic': ('guard', .068), 'survival': ('guard', .068), 'vibroknife': ('guard', .072), 'cougarknife': ('guard', .072),
    'victorinox': ('guard', .068), 'kris': ('guard', .066), 'sai': ('hub', .066),
    'mace': ('core', .355), 'club': ('collar', .066), 'stunbaton': ('guard', .070), 'az150': ('box', .068), 'taserclub': ('collar', .071), 'tonfa': ('grip', -.066),
}


def held(name, made):
    """The triangles moved along the weapon to where `HOLD` wants them."""
    if name not in HOLD: return made
    shape, start = HOLD[name]; p = made['p'].copy(); p[..., 1] += start - p[made['shape'] == shape][..., 1].min(); return {**made, 'p': p}


def mesh(name):
    """The weapon's triangles as the game holds it, and its picture."""
    told = WEAPONS[name]; weapon, how = told['build'](); made, picture = weapon.finish(**how); made = held(name, made)
    if told.get('turned'): made = {**made, 'p': made['p'] * (-1, 1, -1), 'n': made['n'] * (-1, 1, -1)}
    return made, picture


def write(name, out, repo=REPO, models=None, texture=None):
    """Its ASCII models, picture and icons. `models` and `texture`: other names than the published ones, for a trial beside them."""
    told = WEAPONS[name]; made, picture = mesh(name); faces = {}
    for (prefix, number), (as_prefix, as_number) in zip(told['models'], models or told['models'], strict=True):
        icons = [Image.open(repo / 'srn_weapon' / f'i{prefix}_{slot}_{number}.tga').convert('RGBA') for slot in melee_native.SLOTS]
        faces.update(melee_native.model(out, as_prefix, as_number, texture or told['texture'], made, picture, told['parts'], icons))
    (out / 'mesh').mkdir(exist_ok=True); np.savez(out / 'mesh' / f'{name}.npz', **made); return faces


def build(out, names=(), blender=None, addon=None, ascii_only=False, repo=REPO):
    out = Path(out).resolve(); names = list(dict.fromkeys(names or WEAPONS)); unknown = [n for n in names if n not in WEAPONS]
    if unknown: raise ValueError(f'No weapon {unknown}; there are {", ".join(WEAPONS)}')
    if out.exists() and any(out.iterdir()): raise FileExistsError(f'{out} is not empty: give a new folder')
    lost = [str(p) for n in names for p in (PICTURES / f'{n}.png', PICTURES / f'{n}-mask.png') if not p.is_file()]
    if lost: raise FileNotFoundError(f'No picture {", ".join(lost)}')
    if not ascii_only:
        if not (blender and addon): raise ValueError('--blender and --addon are needed to compile; --ascii stops before')
        from tools.phenomorpher.phenomorpher.engine import neverblender_mdl
        neverblender_mdl.toolchain(blender, addon)
    out.mkdir(parents=True, exist_ok=True); told = {name: write(name, out, repo) for name in names}
    if not ascii_only:
        from .gun_build import compiled
        compiled(out, blender, addon)
    return told


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0]); parser.add_argument('out', type=Path); parser.add_argument('weapons', nargs='*')
    parser.add_argument('--blender', type=Path); parser.add_argument('--addon', type=Path); parser.add_argument('--ascii', action='store_true'); a = parser.parse_args(argv)
    try: told = build(a.out, a.weapons, a.blender, a.addon, a.ascii)
    except (ValueError, OSError, RuntimeError) as error: parser.exit(1, f'{error}\n')
    for name, faces in told.items(): print(name, sum(faces.values()), 'triangles', faces)
    return 0


if __name__ == '__main__':
    sys.exit(main())
