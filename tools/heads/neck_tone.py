"""Keep each body's neck skin at the shade of its chest.

Headkit pins every new head's face to the neck texture's median shade (palette.matchBodySkin), so a neck that is
darker than the chest passes its tone on to every head made for it.

  python neck_tone.py check   compares all twenty bodies in srn_body
  python neck_tone.py write   rewrites a neck texture that does not match: fills the padding and any slit drawn into
                              it, moves its median to the chest's and keeps the soft shading within a few shades
  python neck_tone.py garments [--stock FOLDER]
                              brings the skin above the collar of the male garment necks in srn_armor to the body
                              neck's shade and records the files in the pack's contract; the collar keeps its bytes.
                              FOLDER holds the base game's own textures and is needed only for one not yet in the pack
"""
import argparse
import hashlib
import json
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

# The textures of the male necks with a collar. The women's name the body's own neck texture and need none, and the
# client draws the body's neck for number 2.
GARMENTS = ['pmh0_neck003', 'pmh0_neck005', 'pmh0_neck006']
ARMOUR = 'docs/phenomorpher/clothing/srn-armor-assets.json'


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


def lift(shades, layers, target):
    """The skin texels' median moved to `target` with their soft shading kept within SPREAD; every other texel as it was."""
    out = shades.copy(); mask = layers == 0
    require(mask.any(), 'No skin texels to lift')
    moved = shades[mask].astype(float); moved -= np.median(moved)
    out[mask] = np.clip(np.rint(target+np.clip(moved, -SPREAD, SPREAD)), 0, 255)
    return out


def compare_garments(root):
    """{garment neck: (its skin's median, the body neck's)} for the textures in srn_armor; None for one not there."""
    root = Path(root); found = {}
    for name in GARMENTS:
        path = root/f'srn_armor/{name}.plt'
        found[name] = (median(path) if path.is_file() else None, median(root/f'srn_body/{name[:4]}_neck001.plt'))
    return found


def lift_garments(root, stock=None):
    """Write the garment necks that do not match the body and their rows in the armour contract."""
    root = Path(root); contract = root/ARMOUR; data = json.loads(contract.read_text(encoding='utf-8'))
    rows = {row['path']: row for row in data.get('textures', [])}
    for name, (own, body) in compare_garments(root).items():
        if own is not None and abs(own-body) <= LIMIT: continue
        path = root/f'srn_armor/{name}.plt'
        require(own is not None or stock, f'{name}: not in srn_armor yet; give --stock with the base game\'s file')
        before = (path if own is not None else Path(stock)/path.name).read_bytes()
        header, shades, layers = read_plt(before); after = write_plt(header, lift(shades, layers, body), layers)
        path.write_bytes(after); key = f'srn_armor/{path.name}'
        rows[key] = {'path': key, 'sha256': hashlib.sha256(after).hexdigest(), 'bytes': len(after), 'source': path.name,
                     'sourceSHA256': rows[key]['sourceSHA256'] if key in rows else hashlib.sha256(before).hexdigest(),
                     'builder': 'tools/heads/neck_tone.py'}
    data['textures'] = [rows[key] for key in sorted(rows)]
    contract.write_text(json.dumps(data, indent=1)+'\n', encoding='utf-8', newline='\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('check', 'write', 'garments')); parser.add_argument('--pack', type=Path, default=ROOT/'srn_body')
    parser.add_argument('--stock', type=Path)
    args = parser.parse_args()
    if args.command == 'garments': lift_garments(ROOT, args.stock)
    for body, (neck, chest) in compare(args.pack).items():
        if args.command == 'write' and abs(neck-chest) > LIMIT:
            path = args.pack/f'{body}_neck001.plt'; header, shades, layers = skin(path)
            require((layers == 0).all(), f'{path}: only plain skin necks can be rewritten')
            path.write_bytes(write_plt(header, retone(shades, chest), layers))
    rows = compare(args.pack); wrong = [body for body, (neck, chest) in rows.items() if abs(neck-chest) > LIMIT]
    for body, (neck, chest) in rows.items():
        print(f"{body} neck {neck} chest {chest}{'  MISMATCH' if body in wrong else ''}")
    for name, (own, body) in compare_garments(ROOT).items():
        bad = own is None or abs(own-body) > LIMIT; wrong += [name]*bad
        print(f"{name} skin {own} body {body}{'  MISMATCH' if bad else ''}")
    return 1 if wrong else 0


if __name__ == '__main__':
    sys.exit(main())
