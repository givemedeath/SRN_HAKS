"""The body's neck skin in the published neck pieces: held to `srn_body`'s, and brought up to it when a body's skin changes.

A neck part takes the place of the body's neck, so each carries a copy of the body's neck skin in its own tint
texture (`headgear.beside_neck`: the piece in the first quarter, the skin in the last, its edge as padding in the other
two). Body work does not bake outfits again, so a body whose neck changes leaves every published copy behind: on
2026-12-23 the necks were moved to the chest's shade (docs/phenomorpher/neck-tone.md) and a worn lanyard or cap still
showed the darker neck between a lighter head and chest.

`compare` lists the copies that differ, `refresh` lays the body's skin into them again (`python -m tools.armorkit
neck-skin`). Only tint texels outside the piece's quarter change: no model, map, material or texel of a piece does.
"""
import datetime
import hashlib
import json
from pathlib import Path

import numpy as np

from . import bodyskin, export, headgear, publish, registry
from .registry import require

HEADER = 24  # bytes before the texels of a tint texture


def relaid(blob, skin):
    """The bytes of a neck piece's tint texture with the neck skin `skin` (a tint texture's bytes) laid into it."""
    shades, layers = export.read_tint(blob)
    side = len(shades)
    require(shades.shape == (side, side) and side % 2 == 0, 'A neck piece\'s tint texture is square, with an even side')
    skin_shades, skin_layers = export.read_tint(skin)
    laid = [headgear.around(shades.copy(), np.round(bodyskin.resized(skin_shades, side // 2))),
            headgear.around(layers.copy(), bodyskin.resized(skin_layers, side // 2, 'pick'))]
    return blob[:HEADER] + np.stack(laid, axis=2).tobytes()


def shade(blob):
    """The median shade of the neck skin in a neck piece's tint texture: its last quarter."""
    shades, _ = export.read_tint(blob)
    half = len(shades) // 2
    return int(np.median(shades[half:, half:]))


def compare(root=publish.REPO, body_pack=None):
    """[{name, held, body, blob, fresh}] per published neck piece and body: the tint texture's name, the file that holds
    it (`publish.copies`), its bytes and what they are with the body's present neck skin."""
    root = Path(root)
    body_pack = Path(body_pack) if body_pack else root / 'srn_body'
    parts, _ = publish.published(root)
    listed, rows = publish.copies(root), []
    for part in parts:
        for body in part['bodies'] if part['slot'] == 'neck' else ():
            name = registry.model_name(body, 'neck', part['number']) + '.plt'
            held = root / publish.pack_of(name) / listed.get(name, name)
            blob = held.read_bytes()
            skin = (body_pack / (registry.model_name(body, 'neck', 1) + '.plt')).read_bytes()
            rows.append({'name': name, 'held': held, 'body': body, 'blob': blob, 'fresh': relaid(blob, skin)})
    return rows


def refresh(*, reason=None, root=None, trial=False, dry_run=False, repo=publish.REPO, body_pack=None, today=None):
    """Lay each body's present neck skin into its published neck pieces: the report.

    The handoff takes the new hashes, and each outfit's entry keeps what was replaced under `rebuilt`, as for a part
    drawn again (`publish.relogo`), its bake being the same, and pins this file as the record of the change. It fails,
    and writes nothing into the repository, unless each file is the one published (`published`) and bodies that share a
    held file still share one skin (`copies`). `root`, `trial` and `dry_run` are `publish`'s."""
    repo = Path(repo).resolve()
    require(not (trial and dry_run), 'A trial writes its scratch root; a dry run writes nothing: ask for one of them')
    require(trial or root is None, 'A root is a trial\'s scratch folder: pass trial=True with it, or no root to publish into the repository')
    require(dry_run or reason, 'Published files are replaced with the reason they were: give one')
    body_pack = Path(body_pack) if body_pack else repo / 'srn_body'
    root = publish.seed(root, repo) if trial else repo
    _, handoff = publish.published(root)
    rows = compare(root, body_pack)
    stale = {row['name']: row for row in rows if row['fresh'] != row['blob']}
    failures, targets, held_by = [], {}, {}
    for row in rows:
        held_by.setdefault(row['held'], set()).add(row['fresh'])
    for path, wanted in held_by.items():
        if len(wanted) > 1:
            failures.append(publish.failure('copies', path.name, 'bodies that share this tint texture now have different neck skins: each needs its own file'))
    entries = {name: [] for name in stale}
    for outfit in handoff['outfits']:
        for resource in outfit.get('resources', []):
            if resource['name'] in stale:
                entries[resource['name']].append((outfit, resource))
    for name, row in stale.items():
        if not entries[name] or any(resource['sha256'] != publish.sha(row['held']) for _, resource in entries[name]):
            failures.append(publish.failure('published', name, f'{row["held"].name} is not the file the handoff records as published under this name'))
    report = {'root': str(root), 'trial': bool(trial), 'passed': not failures, 'failures': failures, 'failuresByGate': publish.counted(failures),
              'pieces': len(rows), 'files': sorted({row['held'].name for row in stale.values()}),
              'shades': {name: [shade(row['blob']), shade(row['fresh'])] for name, row in sorted(stale.items())}, 'written': False}
    if dry_run or failures or not stale:
        return report
    source = Path(__file__).resolve()
    record = {'name': '/'.join(source.parts[-2:]), 'sha256': publish.sha(source), 'bytes': source.stat().st_size}
    for name, row in stale.items():
        targets[row['held']] = row['fresh']
        for outfit, resource in entries[name]:
            outfit.setdefault('rebuilt', []).append({'date': today or datetime.date.today().isoformat(), 'reason': reason, 'bake': outfit['bake'],
                                                     'records': outfit['records'], 'files': [dict(resource)]})
            outfit['records'] = [one for one in outfit['records'] if one['name'] != record['name']] + [record]
            resource.update(sha256=hashlib.sha256(row['fresh']).hexdigest(), bytes=len(row['fresh']))
    targets[root / publish.HANDOFF] = (json.dumps(handoff, indent=1) + '\n').encode('utf-8')
    if trial:
        (root / publish.TRIAL).write_text(json.dumps({**publish.TRIAL_MARK, 'written': True}) + '\n', encoding='utf-8')
    publish.replace(targets)
    report['written'] = True
    return report


def command(args):
    """The `neck-skin` command (`refresh`; `--dry-run` only checks, and fails where a copy differs)."""
    report = refresh(reason=args.reason, root=args.trial, trial=bool(args.trial), dry_run=args.dry_run)
    code = publish.finish(report, args)
    return code or int(args.dry_run and bool(report['files']))
