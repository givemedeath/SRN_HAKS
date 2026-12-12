"""Desk check: every fire clip SR_NWN plays on a firearm has a gun copy that fires the effects once per round.

NWN plays the gun clip with the same name as the body clip. A gun part with no clip of that name sends no `detonate`,
so no muzzle flash or casing shows (EA23 sitting r1, 2026-12-03: SR's SMGs on base 6 fired nothing).

For each SR_NWN firearm (`SR_FIREARMS`, its base item and model parts) and each fire name SR maps for its class
(`SR_CLASS_CLIPS`), the part that carries the emitters must have that clip on every slot the body set (`a_ba_custom`)
carries, with one `detonate` per round at the body clip's round times (`firearm_fx_pilot.KICK_TIMES`). Parts with no
emitters (the AK's empty `b` and `m` parts) are listed but play nothing, so they need no clips. Only the parts
`SR_FIREARMS` names are checked: if SR moves a firearm to another model part, update it.

    python tools/itemkit/firearm_clip_coverage.py [--weapon-dir srn_weapon] [--body srn_body/a_ba_custom.mdl]

Exit code 1 when any clip is missing or mistimed. Binary parts are decompiled with `tools/Invoke-NwnMdlComp.ps1`.
"""
import argparse
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.append(str(REPO))
from tools.itemkit import firearm_fx_pilot as fx

# SR_NWN's firearms, from its item-catalog.json and FirearmClipTable.cs (branch orch/EA23-close, 2026-12-03).
# Model parts are ModelPart1-3, the b, m and t parts.
SR_FIREARMS = {
    'Colt Manhunter': ('pistol', 61, (51, 11, 11)),
    'Steyr TMP': ('pistol', 61, (51, 11, 11)),
    'Uzi IV': ('stockedSmg', 6, (15, 15, 15)),
    'HK-227X': ('stockedSmg', 6, (15, 15, 15)),
    'AK-97': ('rifle', 6, (15, 15, 15)),
    'FN HAR': ('rifle', 6, (15, 15, 15)),
}
# The shown part each gun has of its own in srn_weapon (waves 7 and 9), checked whether or not SR_NWN points at it yet.
PUBLISHED = {
    'Colt Manhunter': ('pistol', 'wbwsl_b_089'), 'Steyr TMP': ('pistol', 'wbwsl_b_099'),
    'Uzi IV': ('stockedSmg', 'wbwxh_t_019'), 'FN HAR': ('rifle', 'wbwxh_t_029'),
    'Ruger Super Warhawk': ('pistol', 'wbwsl_b_021'), 'HK-227X': ('stockedSmg', 'wbwxh_t_027'),
    'Ares Alpha': ('rifle', 'wbwxh_t_025'), 'Ranger Arms SM-4': ('rifle', 'wbwxh_t_026'),
}
# The fire names SR maps for each class: single shot, burst, full auto. Pistol full auto played fire_pst until
# fire_pstt shipped (2026-12-04, EA23 sitting r2).
SR_CLASS_CLIPS = {'rifle': ('fire_rfl', 'fire_rflb', 'fire_rflt'),
                  'stockedSmg': ('fire_smgs', 'fire_smgb', 'fire_smgt'),
                  'pistol': ('fire_pst', 'fire_pstb', 'fire_pstt')}
BASE_PREFIX = {6: 'wbwxh', 61: 'wbwsl'}
CRLF, LF = chr(13) + chr(10), chr(10)
CLIP = re.compile(r'(?ms)^newanim (\S+) \S+\n(.*?)^doneanim ')


def part_names(base, parts):
    prefix = BASE_PREFIX[base]
    return [f'{prefix}_{letter}_{number:03}.mdl' for letter, number in zip('bmt', parts)]


def gun_clips(text):
    """{clip name: [detonate times]} for one decompiled gun."""
    return {m[1]: [float(t) for t in re.findall(r'(?m)^\s*event (\S+) detonate\s*$', m[2])]
            for m in CLIP.finditer(text)}


def binary_clips(data):
    """`gun_clips` read straight from a compiled model: the decompiler takes minutes on these guns. Offsets are in the
    model data, after the 12-byte file header: a clip's name at 8, animation root at 120, events (pointer, count) at
    184; an event is its time and a 32-byte name."""
    clips = {}
    for match in re.finditer(rb'fire_[a-z0-9_]+\0', data):
        start = match.start() - 8
        if start < 12 or start + 196 > len(data) or data[start + 8 + len(match[0]):start + 72].strip(b'\0'):
            continue
        root = data[start + 120:start + 184].split(b'\0')[0]
        pointer, count = struct.unpack_from('<2I', data, start + 184)
        if not re.fullmatch(rb'[a-z0-9_]+', root) or 12 + pointer + 36 * count > len(data):
            continue
        events = [data[12 + pointer + 36 * i:12 + pointer + 36 * (i + 1)] for i in range(count)]
        clips[match[0][:-1].decode('ascii')] = [struct.unpack_from('<f', e)[0] for e in events
                                                if e[4:].split(b'\0')[0] == b'detonate']
    return clips


def check_published(read, body):
    """read: part name -> its compiled bytes. Returns the problems, one line each."""
    problems = []
    for item, (kind, part) in PUBLISHED.items():
        data = read(part)
        if b'srn_flash' not in data:
            problems.append(f'{item}: {part} has no flash emitters')
        clips = binary_clips(data)
        for code in SR_CLASS_CLIPS[kind]:
            slots = [slot for slot in fx.slots() if f'{code}_{slot}' in body]
            want = [round(t, 4) for t in expected_times(code)]
            bad = [slot for slot in slots if [round(t, 4) for t in clips.get(f'{code}_{slot}', ())] != want]
            if bad or not slots:
                problems.append(f'{item}: {part} {code} missing or mistimed on {len(bad)} of {len(slots)} slots')
    return problems


def has_emitters(text):
    geometry = text.split('\nnewanim', 1)[0]
    return re.search(r'(?m)^node emitter ', geometry) is not None


def body_clips(text):
    return {m[1] for m in re.finditer(r'(?m)^newanim (\S+) ', text)}


def expected_times(code):
    return tuple(fx.KICK_TIMES.get(code, (fx.SHOT_TIME,)))


def check(guns, body):
    """guns: {part file name: decompiled text}; body: the set of body clip names. Returns a report dict."""
    rows, parts = [], {}
    for part, text in guns.items():
        parts[part] = {'emitters': has_emitters(text), 'clips': gun_clips(text)}
    for item, (kind, base, numbers) in SR_FIREARMS.items():
        names = part_names(base, numbers)
        absent = [name for name in names if name not in parts]
        if absent:
            rows += [{'item': item, 'class': kind, 'part': name, 'clip': None, 'status': 'part not supplied',
                      'ok': False} for name in absent]
            continue
        carriers = [name for name in names if parts[name]['emitters']]
        for code in SR_CLASS_CLIPS[kind]:
            want = expected_times(code)
            slots = [slot for slot in fx.slots() if f'{code}_{slot}' in body]
            for name in names:
                if not parts[name]['emitters']:
                    rows.append({'item': item, 'class': kind, 'part': name, 'clip': code, 'status': 'no emitters',
                                 'ok': True})
                    continue
                clips = parts[name]['clips']
                missing = [slot for slot in slots if f'{code}_{slot}' not in clips]
                mistimed = [slot for slot in slots if f'{code}_{slot}' in clips
                            and tuple(round(t, 4) for t in clips[f'{code}_{slot}']) != tuple(round(t, 4) for t in want)]
                ok = bool(slots) and not missing and not mistimed
                status = ('no body clip' if not slots else 'ok' if ok else
                          f'missing on {len(missing)} of {len(slots)} slots' if missing else
                          f'wrong detonate times on {len(mistimed)} slots')
                rows.append({'item': item, 'class': kind, 'part': name, 'clip': code, 'rounds': len(want),
                             'slots': len(slots), 'status': status, 'ok': ok})
            if not carriers:
                rows.append({'item': item, 'class': kind, 'part': None, 'clip': code, 'status': 'no part has emitters',
                             'ok': False})
    return {'ok': all(row['ok'] for row in rows), 'rows': rows}


def decompiled(path, work):
    data = path.read_bytes()
    if not data.startswith(b'\0\0\0\0'):
        return data.decode('cp1252').replace(CRLF, LF)
    out = work / path.name
    command = ['pwsh', '-NoProfile', '-File', str(REPO / 'tools/Invoke-NwnMdlComp.ps1'), '-Mode', 'Decompile',
               '-InputModel', str(path), '-OutputModel', str(out)]
    run = subprocess.run(command, capture_output=True, text=True, timeout=300)
    if run.returncode or not out.exists():
        raise RuntimeError(f'Could not decompile {path.name}: {(run.stderr or run.stdout).strip()}')
    return out.read_text(encoding='cp1252')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--weapon-dir', default=str(REPO / 'srn_weapon'))
    parser.add_argument('--body', default=str(REPO / 'srn_body/a_ba_custom.mdl'))
    parser.add_argument('--json', help='Also write the report here')
    options = parser.parse_args(argv)
    needed = sorted({name for _, base, numbers in SR_FIREARMS.values() for name in part_names(base, numbers)})
    with tempfile.TemporaryDirectory() as work:
        guns = {name: decompiled(Path(options.weapon_dir) / name, Path(work)) for name in needed}
    body = body_clips(Path(options.body).read_text(encoding='cp1252'))
    report = check(guns, body)
    report['published'] = check_published(lambda part: (Path(options.weapon_dir) / f'{part}.mdl').read_bytes(), body)
    report['ok'] = report['ok'] and not report['published']
    for row in report['rows']:
        if row['status'] != 'no emitters':
            print(f"{'OK ' if row['ok'] else 'RED'} {row['item']:15} {row['class']:10} {row['part'] or '-':16} "
                  f"{row['clip'] or '-':10} {row['status']}")
    for problem in report['published']:
        print('RED', problem)
    quiet = sorted({row['part'] for row in report['rows'] if row['status'] == 'no emitters'})
    print('no emitters, play nothing:', ', '.join(quiet))
    print('scope: the parts in SR_FIREARMS (SR_NWN catalog, 2026-12-03) and PUBLISHED; other srn_weapon parts are not checked')
    print('GREEN' if report['ok'] else 'RED')
    if options.json:
        Path(options.json).write_text(json.dumps(report, indent=1), encoding='utf-8')
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
