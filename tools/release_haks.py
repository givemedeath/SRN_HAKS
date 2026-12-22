"""Build an SRN_HAKS release: the packs in `hakbuilder.json` that are not excluded, the talk table, and `release.json`.

`release.json` is the file SRN_SPRAWLER's world import reads (`docs/designs/world-module-repo.md` there, "The
release file"): `{tag, commit, packs: [{file, sha256}] in mount order, talkTable: {file, sha256}}`, with a few
extra fields the import ignores. Mount order is `hakbuilder.json` order, first pack highest priority, as SR_NWN's
`content/haks/selection.json` already takes it. Order matters: the PBR placeable pack and the placeable pack share
about 3,000 resource names with different bytes, and the first one listed wins.

Each pack is built with the argv of `tools/Build-Haks.ps1` (copies lists included) and reopened to check its
inventory. nwn_erf writes the day it ran into ERF V1 header bytes 32-39, so each archive's build date is set to the
release commit's committer date, the same rule SR_NWN's `ops/pack/build-srn-haks.ps1` uses: a rebuild of the same
commit on any day gives the same bytes, and so does SR_NWN's build of a pack that has no copies list (SR_NWN does not
apply copies lists, so its `srn_parts` would differ). Every pack and the talk table are built twice, and the
release is refused if any byte differs.

It refuses a dirty checkout, a pack folder holding a file git does not track (ignored files included), a HEAD other
than --commit, an output folder inside the repository or not empty, and any archive of 2 GiB or more (GitHub's limit
for one release asset).

`tools/release-exclusions.json` names packs a release leaves out, each with its reason; `release.json` lists them
under `excluded`. They are the four IP-referencing tilesets SR_NWN refuses (D402 item 2) and the music pack. A pack
that holds a resource of the same name as one now in an excluded pack is refused, and so is one that holds any file of
a type the list bars (`resourceTypes`: `.bmu`, the music).

Usage:
  python tools/release_haks.py --tag v0.1.1 --output DIR [--commit SHA] [--pack NAME ...] [--single-build]
  python tools/release_haks.py --check DIR

--check reads a finished release folder, built here or downloaded from a draft, and refuses it when it holds an
excluded pack or an excluded pack's resources, or when its archives, `release.json` and `SHA256SUMS` disagree. A
folder that is no whole release passes only under a tag ending in -dryrun.

--pack builds a subset for a dry run; its release.json says so and is no release. --single-build skips the second
build (dry runs only; refused with a tag that is not a dry run). Tools come from `tools/shared_tools.py`
(`SRN_TOOLS_ROOT`, filled by `tools/Bootstrap-Tools.ps1`).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import shared_tools  # noqa: E402

ASSET_LIMIT = 2 * 1024 ** 3
TAG = re.compile(r'\Av\d+\.\d+\.\d+(-[0-9A-Za-z.]+)?\Z')
RESOURCE = re.compile(r'\A[a-z0-9_]{1,16}\.[a-z0-9]{2,4}\Z')
PACK_FILE = re.compile(r'\A[a-z0-9_]{1,16}\.hak\Z')


class Refused(Exception):
    pass


def sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def git(*args, repo=ROOT):
    return subprocess.run(['git', '-C', str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def inside(path, root):
    path, root = Path(path).resolve(), Path(root).resolve()
    return path == root or root in path.parents


def exclusions_document(repo=ROOT):
    path = repo / 'tools' / 'release-exclusions.json'
    if not path.is_file():
        raise Refused('tools/release-exclusions.json is missing, so nothing says what a release leaves out')
    document = json.loads(path.read_text(encoding='utf-8-sig'))
    packs = document.get('packs') if isinstance(document, dict) else None
    types = document.get('resourceTypes', {}) if isinstance(document, dict) else None
    if (not isinstance(document, dict) or document.get('kind') != 'srn-release-exclusions'
            or type(document.get('schemaVersion')) is not int
            or document['schemaVersion'] != 1 or not isinstance(packs, dict)
            or not all(isinstance(r, str) and r.strip() for r in packs.values())
            or not isinstance(types, dict)
            or not all(re.match(r'\A[a-z0-9]{2,4}\Z', t) and isinstance(p, str) and p in packs for t, p in types.items())):
        raise Refused('tools/release-exclusions.json is no exclusions list (kind srn-release-exclusions, schema 1, '
                      'packs a map of pack name to reason, resourceTypes a map of file type to one of those packs)')
    return document


def exclusions(repo=ROOT):
    """tools/release-exclusions.json: {pack name: reason} for packs a release leaves out."""
    return exclusions_document(repo)['packs']


def configuration(repo=ROOT):
    data = json.loads((repo / 'hakbuilder.json').read_text(encoding='utf-8-sig'))
    packs = data.get('HakList') or []
    if not packs:
        raise Refused('hakbuilder.json registers no packs')
    return data, packs


def release_packs(repo=ROOT):
    """hakbuilder.json, its packs that a release holds, and {pack name: reason} for those it leaves out."""
    data, registered = configuration(repo)
    left_out = exclusions(repo)
    unknown = sorted(set(left_out) - {p['Name'] for p in registered})
    if unknown:
        raise Refused('tools/release-exclusions.json names packs hakbuilder.json does not register: ' + ', '.join(unknown))
    return data, [p for p in registered if p['Name'] not in left_out], left_out


def copies_of(pack, repo=ROOT):
    """The copies a pack packs under other names: Get-SrnHakCopies in tools/SrnHaks.Common.psm1, same refusals."""
    name = pack['Name']
    if 'Copies' not in pack:
        return {}
    listed = pack['Copies']
    if not isinstance(listed, str) or not listed:
        raise Refused(f"HAK '{name}' names a copies list that does not exist: {listed!r}")
    path = (repo / listed).resolve()
    if not inside(path, repo) or not path.is_file():
        raise Refused(f"HAK '{name}' names a copies list that does not exist: {listed}")
    refused = f"{listed} is no copies list of '{name}' (kind srn-hak-copies, schema 1, a map of copies)."
    try:
        document = json.loads(path.read_text(encoding='utf-8-sig'))
    except ValueError as error:
        raise Refused(refused) from error
    version = document.get('schemaVersion') if isinstance(document, dict) else None
    if (not isinstance(document, dict) or document.get('kind') != 'srn-hak-copies' or type(version) is not int
            or version != 1 or document.get('pack') != name or not isinstance(document.get('copies'), dict)):
        raise Refused(refused)
    source = repo / pack['Path']
    copies = {}
    for copy in sorted(document['copies']):
        held = str(document['copies'][copy])
        for file in (copy, held):
            if not RESOURCE.match(file):
                raise Refused(f"{listed} lists '{file}', which is no resource file name.")
        if Path(copy).suffix != Path(held).suffix:
            raise Refused(f'{listed} lists {copy} as a copy of {held}, a file of another type.')
        if (source / copy).exists():
            raise Refused(f'{name} holds {copy}, which {listed} lists as a copy of {held}.')
        if not (source / held).is_file():
            raise Refused(f'{name} holds no {held}, which {listed} lists {copy} as a copy of.')
        copies[copy] = held
    return copies


def tracked_files(source, repo=ROOT):
    """The files git tracks directly in a pack folder (nwn_erf packs one level, as Build-Haks.ps1 does).

    Reads git's index and never the folder, which CI's test checkout may not hold."""
    relative = Path(os.path.relpath(source, repo)).as_posix().rstrip('/') + '/'
    listed = subprocess.run(['git', '-C', str(repo), 'ls-files', '-z', '--', relative], check=True,
                            capture_output=True).stdout.decode('utf-8').split('\0')
    return sorted(p[len(relative):] for p in listed if p.startswith(relative) and '/' not in p[len(relative):])


def excluded_resources(repo=ROOT):
    """{resource file name, or '.type': excluded pack}: the files git tracks in the packs a release leaves out, and the
    file types tools/release-exclusions.json bars with them, which hold for a file moved out of its pack too."""
    left_out = exclusions(repo)
    barred = {}
    for pack in configuration(repo)[1]:
        if pack['Name'] in left_out:
            held = tracked_files(repo / pack['Path'], repo)
            if not held:
                raise Refused(f"git tracks no file in {pack['Path']}, so nothing says what {pack['Name']} holds")
            barred.update({name.lower(): pack['Name'] for name in held})
    barred.update({f'.{kind}': pack for kind, pack in exclusions_document(repo).get('resourceTypes', {}).items()})
    return barred


def refuse_excluded(file, names, barred):
    held = {n: barred.get(n.lower()) or barred.get(Path(n).suffix.lower()) for n in names}
    held = {n: pack for n, pack in held.items() if pack}
    if held:
        raise Refused(f"{file} holds {len(held)} resource(s) of excluded pack(s) "
                      f"{', '.join(sorted(set(held.values())))}: {', '.join(sorted(held)[:5])}")


def inventory(erf, archive):
    listing = subprocess.run([erf, '-f', str(archive), '-t'], capture_output=True, text=True)
    if listing.returncode:
        raise Refused(f'Failed to reopen {archive.name}')
    return sorted(line.strip() for line in listing.stdout.splitlines() if line.strip())


def stamp_erf_date(path, when):
    """Set an ERF V1 archive's build year (since 1900) and zero-based day of year, header bytes 32-39."""
    with open(path, 'r+b') as stream:
        header = bytearray(stream.read(160))
        if len(header) < 160 or bytes(header[:4]) not in (b'HAK ', b'MOD ') or bytes(header[4:8]) != b'V1.0':
            raise Refused(f'{path.name} is no ERF V1 HAK or MOD archive')
        header[32:36] = (when.year - 1900).to_bytes(4, 'little')
        header[36:40] = (when.timetuple().tm_yday - 1).to_bytes(4, 'little')
        stream.seek(0)
        stream.write(header)


def build_pack(pack, destination, erf, when, repo=ROOT, barred=None):
    """Build one pack as tools/Build-Haks.ps1 does, check its inventory, stamp its date and return its sha256."""
    source = repo / pack['Path']
    if not inside(source, repo) or not source.is_dir():
        raise Refused(f"Missing HAK source directory: {pack['Path']}")
    if pack.get('CompileModels'):
        raise Refused(f"{pack['Name']} asks for compiled models, which a release does not build")
    copies = copies_of(pack, repo)
    tracked = tracked_files(source, repo)
    on_disk = sorted(p.name for p in source.iterdir() if p.is_file())
    extra = sorted(set(on_disk) - set(tracked))
    if extra:
        raise Refused(f"{pack['Name']} holds files git does not track (ignored ones included): {', '.join(extra[:5])}")
    refuse_excluded(destination.name, [*tracked, *copies], barred or {})
    entries = [str(source)]
    with tempfile.TemporaryDirectory(prefix=f".copies-{pack['Name']}-", dir=destination.parent) as stage:
        for copy, held in copies.items():
            try:
                os.link(source / held, Path(stage) / copy)
            except OSError:
                shutil.copyfile(source / held, Path(stage) / copy)
        if copies:
            entries.append(stage)
        run = subprocess.run([erf, '-f', str(destination), '--no-symlinks', '-c', *entries], capture_output=True, text=True)
        if run.returncode or not destination.is_file():
            raise Refused(f"Failed to build {pack['Name']}.hak: {run.stderr.strip()[-400:]}")
    if inventory(erf, destination) != sorted(tracked + list(copies)):
        raise Refused(f"{pack['Name']}.hak inventory does not match its source directory and copies list.")
    stamp_erf_date(destination, when)
    return sha256(destination)


def build_tlk(data, destination, tlk, repo=ROOT):
    source = repo / data['TlkSource']
    if not inside(source, repo) or not source.is_file():
        raise Refused(f"Missing canonical TLK source: {data['TlkSource']}")
    run = subprocess.run([tlk, '-i', str(source), '-l', 'json', '-o', str(destination), '-k', 'tlk'], capture_output=True, text=True)
    if run.returncode or not destination.is_file():
        raise Refused(f'nwn_tlk failed to produce the shared TLK: {run.stderr.strip()[-400:]}')
    return sha256(destination)


def twice(label, build, destination, single):
    """Build into destination; unless single, build again beside it and refuse unless the bytes match."""
    first = build(destination)
    if not single:
        # Same file name in a side folder: nwn_erf takes the archive type from the name's extension.
        holder = destination.parent / '.second-build'
        holder.mkdir(exist_ok=True)
        try:
            if build(holder / destination.name) != first:
                raise Refused(f'{label} differs between two builds of the same commit')
        finally:
            shutil.rmtree(holder, ignore_errors=True)
    if destination.stat().st_size >= ASSET_LIMIT:
        raise Refused(f'{destination.name} is {destination.stat().st_size} bytes, over the 2 GiB limit for one release asset')
    return first


def check_checkout(commit, repo=ROOT):
    head = git('rev-parse', 'HEAD', repo=repo)
    if commit and head != commit:
        raise Refused(f'HEAD is {head}, not the release commit {commit}')
    if git('status', '--porcelain', '--untracked-files=normal', repo=repo):
        raise Refused('The checkout has uncommitted or untracked files; a release is built from a clean commit')
    return head


def check_output(output, repo=ROOT):
    output = Path(output).resolve()
    if inside(output, repo) or inside(repo, output):
        raise Refused('The output folder must be outside the repository')
    if output.exists() and any(output.iterdir()):
        raise Refused(f'The output folder {output} is not empty')
    output.mkdir(parents=True, exist_ok=True)
    return output


def release(tag, output, commit=None, packs=None, single=False, repo=ROOT, tools_root=None, log=print):
    if not TAG.match(tag or ''):
        raise Refused(f"'{tag}' is no release tag (vMAJOR.MINOR.PATCH, optionally with a -suffix)")
    data, registered, left_out = release_packs(repo)
    names = [p['Name'] for p in registered]
    if packs:
        unknown = [p for p in packs if p not in names]
        if unknown:
            raise Refused('Unknown or excluded HAK pack(s): ' + ', '.join(unknown))
    subset = bool(packs) and sorted(set(packs)) != sorted(names)
    if single and not subset and not tag.endswith('-dryrun'):
        raise Refused('--single-build is for dry runs: give --pack or a tag ending in -dryrun')
    head = check_checkout(commit, repo)
    output = check_output(output, repo)
    when = dt.datetime.fromtimestamp(int(git('show', '-s', '--format=%ct', head, repo=repo)), dt.timezone.utc)
    erf = shared_tools.resolve_tool('erf', repo=repo, root=tools_root)
    tlk = shared_tools.resolve_tool('tlk', repo=repo, root=tools_root)

    barred = excluded_resources(repo)
    chosen = [p for p in registered if not packs or p['Name'] in packs]
    rows = []
    for pack in chosen:
        file = f"{pack['Name']}.hak"
        if not PACK_FILE.match(file):
            raise Refused(f'{file} is no 16-character resource name')
        target = output / file
        digest = twice(file, lambda d, p=pack: build_pack(p, d, erf['path'], when, repo, barred), target, single)
        rows.append({'file': file, 'sha256': digest, 'bytes': target.stat().st_size})
        log(f'{file}  {digest}  {target.stat().st_size} bytes')
    tlk_file = Path(data['TlkPath']).name
    target = output / tlk_file
    digest = twice(tlk_file, lambda d: build_tlk(data, d, tlk['path'], repo), target, single)
    talk = {'file': tlk_file, 'sha256': digest, 'bytes': target.stat().st_size}
    log(f'{tlk_file}  {digest}  {talk["bytes"]} bytes')

    document = {
        'schemaVersion': 1,
        'kind': 'srn-haks-release',
        'tag': tag,
        'commit': head,
        'complete': not subset,
        'buildDateUtc': when.date().isoformat(),
        'doubleBuild': not single,
        'mountOrder': 'hakbuilder.json order; the first pack has the highest priority',
        'tools': {'neverwinterNim': erf['version'], 'nwn_erf': erf['sha256'], 'nwn_tlk': tlk['sha256']},
        'packs': rows,
        'talkTable': talk,
        'excluded': [{'pack': name, 'reason': left_out[name]} for name in sorted(left_out)],
    }
    (output / 'release.json').write_text(json.dumps(document, indent=2) + '\n', encoding='utf-8')
    sums = [f"{r['sha256']}  {r['file']}" for r in rows] + [f"{talk['sha256']}  {talk['file']}"]
    (output / 'SHA256SUMS').write_text('\n'.join(sums) + '\n', encoding='utf-8')
    return document


def check_release(folder, repo=ROOT, tools_root=None):
    """Read a finished release folder back and refuse it unless it is what this checkout's lists allow.

    The exclusions and the pack list are this checkout's, not the ones release.json reports, so a draft built before a
    pack was excluded is refused."""
    folder = Path(folder)
    try:
        document = json.loads((folder / 'release.json').read_text(encoding='utf-8-sig'))
        rows = [*document['packs'], document['talkTable']]
        if not all(isinstance(row['file'], str) for row in rows) or not all(
                isinstance(row['pack'], str) for row in document['excluded']):
            raise TypeError('a file or pack name is no text')
        if not TAG.match(document['tag']) or not re.match(r'\A[0-9a-f]{40}\Z', document['commit']):
            raise ValueError('its tag or commit is not one')
        listed = [row['file'] for row in rows]
        digests = {row['file']: (row['sha256'], row['bytes']) for row in rows}
        reported = {row['pack'] for row in document['excluded']}
        complete = document['complete'] is True
        whole = complete and document['doubleBuild'] is True
        dry = document['tag'].endswith('-dryrun')
        sums = (folder / 'SHA256SUMS').read_text(encoding='utf-8').splitlines()
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise Refused(f'{folder} holds no readable release.json and SHA256SUMS: {error!r}') from error
    data, registered, left_out = release_packs(repo)
    on_disk = sorted(p.name for p in folder.iterdir())
    problems = []
    for name in sorted(left_out):
        file = f'{name}.hak'
        where = [place for place, held in (('release.json', file in listed), ('the folder', file in on_disk),
                                           ('SHA256SUMS', any(line.split()[-1:] == [file] for line in sums))) if held]
        if where:
            problems.append(f"{file} is excluded, but is in {', '.join(where)}")
    if not whole and not dry:
        problems.append(f"release.json says {document['tag']} is no whole release built twice")
    if reported != set(left_out):
        problems.append('release.json reports other exclusions than tools/release-exclusions.json: '
                        + ', '.join(sorted(reported ^ set(left_out))))
    allowed = [f"{p['Name']}.hak" for p in registered]
    chosen = allowed if complete else [f for f in allowed if f in listed]
    if listed != [*chosen, Path(data['TlkPath']).name]:
        problems.append('release.json does not list the packs of hakbuilder.json that are not excluded, in its order, '
                        'and the talk table: ' + ', '.join(sorted(set(listed) ^ {*chosen, Path(data['TlkPath']).name})
                                                           or ['order or a repeated file']))
    if sums != [f"{row['sha256']}  {row['file']}" for row in rows]:
        problems.append('SHA256SUMS and release.json disagree')
    if on_disk != sorted({*listed, 'release.json', 'SHA256SUMS'}):
        problems.append('The folder and release.json name different files: '
                        + ', '.join(sorted(set(on_disk) ^ {*listed, 'release.json', 'SHA256SUMS'})))
    if problems:
        raise Refused('; '.join(problems))
    erf = shared_tools.resolve_tool('erf', repo=repo, root=tools_root)['path']
    barred = excluded_resources(repo)
    for file in listed:
        path = folder / file
        if (sha256(path), path.stat().st_size) != digests[file]:
            raise Refused(f'{file} is not the file release.json describes')
        if path.suffix == '.hak':
            refuse_excluded(file, inventory(erf, path), barred)
    return document


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--tag')
    parser.add_argument('--output')
    parser.add_argument('--check', metavar='DIR', help='Check a finished release folder instead of building one')
    parser.add_argument('--commit', help='Refuse unless HEAD is this commit')
    parser.add_argument('--pack', action='append', help='Build only these packs (a dry run, not a release)')
    parser.add_argument('--single-build', action='store_true', help='Build once (dry runs only)')
    parser.add_argument('--tools-root')
    args = parser.parse_args(argv)
    if args.check is not None:
        if args.tag or args.output or args.commit or args.pack or args.single_build:
            parser.error('--check takes only --tools-root beside it')
    elif not args.tag or not args.output:
        parser.error('give --tag and --output, or --check')
    try:
        if args.check is not None:
            document = check_release(args.check, tools_root=args.tools_root)
            print(f"{'Release' if document['complete'] else 'Dry run (subset)'} {document['tag']} at {document['commit']}: {len(document['packs'])} packs checked, "
                  f"none of the {len(document['excluded'])} excluded")
            return 0
        document = release(args.tag, args.output, args.commit, args.pack, args.single_build, tools_root=args.tools_root)
    except (Refused, ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f'Refused: {error}', file=sys.stderr)
        return 2
    print(f"{'Release' if document['complete'] else 'Dry run (subset)'} {document['tag']} at {document['commit']}: "
          f"{len(document['packs'])} packs and {document['talkTable']['file']} in {args.output}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
