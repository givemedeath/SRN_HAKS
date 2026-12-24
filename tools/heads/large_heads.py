"""Keep published heads visible on the Large bodies.

A Large body (phenotype 2) asks for `p??2_headNNN` and takes the published `p??0_headNNN` only when no such model exists.
The base game and `srn_body` ship Large heads of their own, so a published head with one of those numbers never shows on a
Large body: the game draws its own shape, often with the published texture on it. `srn_head` therefore carries a Large copy
of each such head: the published model under the Large name. It draws the published PLT.

A texture under the Large name wins over the one the model names, so where `srn_body` ships one the pack needs the published
PLT under that name too. It is a file of its own, because SR_NWN's build of a pack applies no copies list. `srn_head` must also
be listed before `srn_body` in hakbuilder.json: that is the mount order of a release, and the first pack wins.

    python tools/heads/large_heads.py check            every copy that is needed exists, matches its head, and no other does
    python tools/heads/large_heads.py write            writes the copies after a head or the record changed
    python tools/heads/large_heads.py stock --game G   rewrites the record's list of the base game's Large heads

The record of the base game's heads is docs/heads/large-body-heads-v1.json; it has no Large head textures.
"""
import argparse
import json
import re
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tools/heads')]
from head_normalize import HEAD, mesh_node, require  # noqa: E402

RECORD = ROOT / 'docs/heads/large-body-heads-v1.json'
FIT = re.compile(r'p[mf][hdeog]0_head\d{3}')
LARGE = re.compile(r'p[mf][hdeog]2_head\d{3}')
TEXTURES = (0xe8, 0xe8 + 4*64)  # the mesh node's four texture and material names
MDL = 2002


def large_name(fit):
    return fit[:3] + '2' + fit[4:]


def large_copy(data, fit):
    """The published model's bytes with its model and node names changed to the Large name; textures keep theirs."""
    new = large_name(fit)
    node, before = mesh_node(data, fit)
    end = HEAD + struct.unpack_from('<I', data, 4)[0]
    out, names = bytearray(data), 0
    for match in re.finditer(re.escape(fit.encode('ascii')), data[:end]):
        if not node + TEXTURES[0] <= match.start() < node + TEXTURES[1]:
            out[match.start():match.end()] = new.encode('ascii')
            names += 1
    require(names == 3, f'{fit}: expected its name on the model, the root and the mesh, found {names}')
    out = bytes(out)
    after = mesh_node(out, new)[1]
    require(after['textures'] == before['textures'] and after['textures'][0] == fit, f'{fit}: the copy must draw the published PLT')
    require(all(np.array_equal(before[key], after[key]) for key in before if isinstance(before[key], np.ndarray)),
            f'{fit}: geometry changed')
    return out


def stock_large_heads(game):
    """Names of the base game's Large heads, read from its KEY files."""
    found = set()
    for path in Path(game).rglob('*.key'):
        data = path.read_bytes()
        require(data[:8] == b'KEY V1  ', f'{path.name}: not a V1 KEY file')
        count, offset = struct.unpack_from('<I', data, 12)[0], struct.unpack_from('<I', data, 20)[0]
        for index in range(count):
            name, kind = struct.unpack_from('<16sH', data, offset + 22*index)
            name = name.rstrip(b'\0').decode('latin1').lower()
            if kind == MDL and LARGE.fullmatch(name):
                found.add(name)
    require(found, f'{game}: no Large heads; is this the game folder?')
    return sorted(found)


def needed(root, record):
    """{published head: why the Large body would not show it}"""
    stock = set(record['baseGameLargeHeads'])
    rows = {}
    for path in sorted((Path(root) / 'srn_head').glob('*.mdl')):
        if FIT.fullmatch(path.stem):
            large = large_name(path.stem)
            if (Path(root) / 'srn_body' / f'{large}.mdl').is_file():
                rows[path.stem] = 'srn_body'
            elif large in stock:
                rows[path.stem] = 'base game'
    return rows


def texture_copies(root, rows):
    """{texture name in the pack: the published file it copies}, for the Large textures `srn_body` ships."""
    return {f'{large_name(fit)}.plt': f'{fit}.plt' for fit in rows
            if (Path(root) / 'srn_body' / f'{large_name(fit)}.plt').is_file()}


def problems(root, record):
    heads, found = Path(root) / 'srn_head', []
    rows = needed(root, record)
    for fit in rows:
        path = heads / f'{large_name(fit)}.mdl'
        if not path.is_file():
            found.append(f'{fit}: a Large body shows the head of the {rows[fit]} instead; the Large copy is missing')
        elif path.read_bytes() != large_copy((heads / f'{fit}.mdl').read_bytes(), fit):
            found.append(f'{path.name}: differs from {fit}.mdl')
    wanted = {large_name(fit) for fit in rows}
    found += [f'{p.name}: no published head needs this copy' for p in sorted(heads.glob('*.mdl'))
              if LARGE.fullmatch(p.stem) and p.stem not in wanted]
    copies = texture_copies(root, rows)
    for copy, held in copies.items():
        if not (heads / copy).is_file():
            found.append(f'{copy}: the texture of srn_body hides {held}; the Large copy is missing')
        elif (heads / copy).read_bytes() != (heads / held).read_bytes():
            found.append(f'{copy}: differs from {held}')
    found += [f'{p.name}: no published head needs this copy' for p in sorted(heads.glob('*.plt'))
              if LARGE.fullmatch(p.stem) and p.name not in copies]
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('check', 'write', 'stock'))
    parser.add_argument('--game', type=Path, help='the installed game folder, for stock')
    args = parser.parse_args(argv)
    if args.command == 'stock':
        require(args.game, 'stock needs --game')
        RECORD.write_text(json.dumps({'schemaVersion': 1, 'kind': 'SRN-large-body-heads-v1',
                                      'baseGameLargeHeads': stock_large_heads(args.game)}, indent=1) + '\n',
                          encoding='utf-8', newline='\n')
        return 0
    record = json.loads(RECORD.read_text(encoding='utf-8'))
    if args.command == 'write':
        heads = ROOT / 'srn_head'
        for fit in needed(ROOT, record):
            (heads / f'{large_name(fit)}.mdl').write_bytes(large_copy((heads / f'{fit}.mdl').read_bytes(), fit))
        for copy, held in texture_copies(ROOT, needed(ROOT, record)).items():
            (heads / copy).write_bytes((heads / held).read_bytes())
    found = problems(ROOT, record)
    print('\n'.join(found) or f'{len(needed(ROOT, record))} Large copies match their heads')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
