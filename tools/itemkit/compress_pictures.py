"""Ship the code-built guns' pictures as BioWare DDS files instead of TGAs, so that srn_weapon stays under its size limit.

    python -m tools.itemkit.compress_pictures --archive DIR --nwn-root DIR [--date YYYY-MM-DD] [--dry-run]

User decision, 2026-12-29: "Compress them". A 2048 px TGA is 12 MiB, its DDS (DXT1 with a mip chain) 2.7 MiB, and the
game reads the DDS under the same name. Only the pictures of the guns in `traced_pistols.GUNS` are taken; icons, shared
pictures, and pictures with a material (.mtr) or a TXI stay as they are. Run it after `publish`, which adds TGAs.

Every original goes to DIR first (a new folder, with archive-manifest.json) and is read back. Each DDS is decoded and
compared with its original. The publication record keeps the original's name, hash and size under `compressedFrom`; then
the packs are built again and the records follow. A gun replaced later brings a TGA again: run this again.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date as Date
import io
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace

from . import publish as P
from .dds import bioware_dds, tga_size

MEAN_STEP = 3.0      # of 255: the mean difference between a picture and its DDS; the worst of the first 117 had 1.5, an upside-down one has tens


def gun_pictures(repo, pub):
    """The record's rows of the code-built guns' own pictures that still ship as TGAs."""
    from . import procgun
    from .traced_pistols import GUNS
    prefix = {d['item']: procgun.names(d['item'], d['part'])['texture'][:-4] for d in GUNS.values()}; folder = Path(repo)/P.WEAPONS; out = []
    for row in pub['resources']:
        name = Path(row['path']).name
        if row['item'] in prefix and re.fullmatch(re.escape(prefix[row['item']]) + r'_\d{3}\.tga', name) and not any((folder/name).with_suffix(s).is_file() for s in ('.mtr', '.txi', '.dds')): out.append(row)
    return out


def decoded(dds):
    """The top level of a three-channel BioWare DDS as an RGB image: its blocks under a standard header. The format holds the bottom row first."""
    from PIL import Image, ImageOps
    width, height, channels, _ = bioware_dds(dds); P.require(channels == 3, 'Not a three-channel DDS')
    size = max(1, (width + 3)//4) * max(1, (height + 3)//4) * 8
    header = struct.pack('<4s7I44x2I4s5I5I', b'DDS ', 124, 0x81007, height, width, size, 0, 1, 32, 4, b'DXT1', 0, 0, 0, 0, 0, 0x1000, 0, 0, 0, 0)
    return ImageOps.flip(Image.open(io.BytesIO(header + dds[20:20 + size])).convert('RGB'))


def mean_step(tga, dds):
    """The mean difference, in steps of 255, between a TGA (bytes) and its DDS (bytes)."""
    from PIL import Image, ImageChops, ImageStat
    return sum(ImageStat.Stat(ImageChops.difference(Image.open(io.BytesIO(tga)).convert('RGB'), decoded(dds))).mean) / 3


def convert(path, crunch, work):
    """(DDS bytes, mean step) of one RGB TGA."""
    from .native import nwn_dds
    tga = path.read_bytes(); P.require(len(tga) > 18 and tga[2] == 2 and tga[16] == 24, f'{path.name} is not a plain 24-bit TGA')
    target = Path(work)/f'{path.stem}.dds'; nwn_dds(path, target, 'DXT1', crunch=crunch); dds = target.read_bytes(); step = mean_step(tga, dds)
    P.require(step <= MEAN_STEP, f'{target.name} differs from {path.name} by {step:.1f} of 255 on average')
    return dds, step


def compressed_row(row, dds, size, today):
    """The record's row of a picture that ships as a DDS; the approved original stays named in it."""
    old = {'path': row['path'], 'sha256': row['sha256'], 'bytes': row['bytes'], 'size': list(size), 'date': today}
    return {**row, 'path': row['path'][:-4] + '.dds', 'sha256': P.sha(dds), 'bytes': len(dds), 'resourceType': P.TYPE['dds'], 'compressedFrom': old}


def archive(folder, files):
    """Copy the originals into a new folder and read each back."""
    folder = Path(folder); P.require(not folder.exists(), f'{folder} exists: the originals go to a new folder'); (folder/'pictures').mkdir(parents=True); rows = []
    for path in files:
        body = path.read_bytes(); target = folder/'pictures'/path.name; target.write_bytes(body); P.require(target.read_bytes() == body, f'{target} did not read back')
        rows.append({'path': f'pictures/{path.name}', 'sha256': P.sha(body), 'bytes': len(body)})
    (folder/'archive-manifest.json').write_text(json.dumps({'schemaVersion': 1, 'kind': 'compressed-weapon-pictures', 'files': rows}, indent=1) + '\n', encoding='utf-8')
    (folder/'README.txt').write_text('The original TGA pictures of the code-built guns whose srn_weapon copies became DDS files (tools/itemkit/compress_pictures.py).\n'
                                     'docs/items/approved-weapons-v1.json names each one under `compressedFrom`. Read-only; never purge.\n', encoding='utf-8')


def compress(repo, folder, nwn_root, today=None, dry_run=False):
    repo = Path(repo).resolve(); today = today or Date.today().isoformat(); path = repo/P.PUBLICATION; pub, ascii_only = P.load_exact(path); rows = gun_pictures(repo, pub)
    files = [repo/r['path'] for r in rows]; wrong = [f.name for f, r in zip(files, rows) if P.sha(f.read_bytes()) != r['sha256']]
    P.require(rows, 'Every code-built gun has its picture as a DDS already'); P.require(not wrong, f'Pictures that differ from the record: {wrong}')
    if dry_run: return {'dryRun': True, 'pictures': [f.name for f in files], 'bytes': sum(r['bytes'] for r in rows)}
    from .native import dds_converter
    tools = P.Tools(repo, nwn_root); crunch = dds_converter(files)
    with tempfile.TemporaryDirectory() as work, ThreadPoolExecutor(4) as pool: made = list(pool.map(lambda f: convert(f, crunch, work), files))
    archive(folder, files)
    restore = P.snapshot(repo, [SimpleNamespace(files={f.stem + '.dds': None for f in files})], [f.name for f in files])
    try:
        for f, (dds, _) in zip(files, made): f.unlink(); f.with_suffix('.dds').write_bytes(dds)
        new = {id(r): compressed_row(r, dds, tga_size((Path(folder)/'pictures'/f.name).read_bytes()), today) for r, f, (dds, _) in zip(rows, files, made)}
        pub['resources'] = [new.get(id(r), r) for r in pub['resources']]; P.dump(path, pub, ascii_only); P.rebuild(repo, tools)
        validation, _ = P.load_exact(repo/P.MODULE_ROOT/'validation.json')
        built = P.update_records(repo, [], {}, [], [], validation['reviewers']['pairs'], today, True)
        record, as_ascii = P.load_exact(repo/P.RELEASE_VALIDATION); items = list(dict.fromkeys(r['item'] for r in rows))
        record['additions'][-1].update(items=items, payloadsByteIdenticalToNativePackages=False, note='The pictures of these guns ship as DDS files instead of TGAs (tools.itemkit.compress_pictures); models, icons and blueprints did not change.')
        P.dump(repo/P.RELEASE_VALIDATION, record, as_ascii)
        done = subprocess.run([sys.executable, '-B', 'tools/combat_release_manifest.py'], cwd=repo, capture_output=True, text=True)       # again: it holds the hash of the record above
        P.require(done.returncode == 0, 'combat_release_manifest failed: ' + done.stderr[-2000:])
    except BaseException:
        restore(); raise
    return {'pictures': len(files), 'before': sum(r['bytes'] for r in rows), 'after': sum(len(d) for d, _ in made), 'worstMeanStep': round(max(s for _, s in made), 2), 'built': built}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    p.add_argument('--archive', type=Path); p.add_argument('--nwn-root'); p.add_argument('--date'); p.add_argument('--dry-run', action='store_true'); a = p.parse_args(argv)
    if not a.dry_run and not (a.archive and a.nwn_root): p.error('--archive and --nwn-root are required unless --dry-run')
    print(json.dumps(compress(P.REPO, a.archive, a.nwn_root, a.date, a.dry_run), indent=1)); return 0


if __name__ == '__main__':
    sys.exit(main())
