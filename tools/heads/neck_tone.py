"""Keep each body's neck skin at the shade of its chest.

Headkit pins every new head's face to the neck texture's median shade (palette.matchBodySkin), so a neck that is
darker than the chest passes its tone on to every head made for it.

  python neck_tone.py check   compares all twenty bodies in srn_body
  python neck_tone.py write   rewrites a neck texture that does not match: fills the padding and any slit drawn into
                              it, moves its median to the chest's and keeps the soft shading within a few shades
"""
import argparse
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import distance_transform_edt

from plt_repair import read_plt, require, write_plt

ROOT = Path(__file__).resolve().parents[2]
BODIES = [f'p{sex}{race}{build}' for sex in 'mf' for race in 'hdeog' for build in '02']
LIMIT = 3          # shades the neck's median may differ from the chest's
SPREAD = 4         # shades the soft shading may move away from the median
PADDING = 15       # texels this much darker than the median are padding or a drawn slit, not skin


def skin(path):
    header, shades, layers = read_plt(Path(path).read_bytes())
    require((layers == 0).any(), f'{path}: no skin texels')
    return header, shades, layers


def median(path):
    _, shades, layers = skin(path)
    return int(np.median(shades[layers == 0]))


def retone(shades, target):
    """The neck's shades with padding and slits filled from the nearest skin and the median moved to `target`."""
    middle = float(np.median(shades)); dark = shades < middle-PADDING
    require(dark.mean() < 0.4, 'Most of a neck texture must be skin')
    near = distance_transform_edt(dark, return_distances=False, return_indices=True)
    filled = shades[tuple(near)].astype(float)
    return np.rint(target+np.clip((filled-np.median(filled))/2, -SPREAD, SPREAD)).astype(np.uint8)


def compare(pack, bodies=BODIES):
    return {body: (median(Path(pack)/f'{body}_neck001.plt'), median(Path(pack)/f'{body}_chest001.plt')) for body in bodies}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('check', 'write')); parser.add_argument('--pack', type=Path, default=ROOT/'srn_body')
    args = parser.parse_args()
    for body, (neck, chest) in compare(args.pack).items():
        if args.command == 'write' and abs(neck-chest) > LIMIT:
            path = args.pack/f'{body}_neck001.plt'; header, shades, layers = skin(path)
            require((layers == 0).all(), f'{path}: only plain skin necks can be rewritten')
            path.write_bytes(write_plt(header, retone(shades, chest), layers))
    rows = compare(args.pack); wrong = [body for body, (neck, chest) in rows.items() if abs(neck-chest) > LIMIT]
    for body, (neck, chest) in rows.items():
        print(f"{body} neck {neck} chest {chest}{'  MISMATCH' if body in wrong else ''}")
    return 1 if wrong else 0


if __name__ == '__main__':
    sys.exit(main())
