"""PBR Phase 0: can the NWN:EE client read a hak larger than 2 GiB?

The pinned builder (neverwinter.nim nwn_erf) refuses to write an ERF past 2 GiB ("not supported by the file
format"), although the format stores resource offsets as unsigned 32-bit numbers. This probe writes its own
test hak, up to just under 4 GiB, with three small 2DA markers: one at the start, one past 2 GiB and one
near the end. Filler resources fill the space between them. A throwaway client fixture (tools.armorkit
client_fixture) loads the hak, a script reads each marker with Get2DAString and logs what it got, and the
log is the evidence. A marker the client cannot read comes back empty.

    python -m tools.pbr.pack_limit_probe OUTPUT --nwn-root GAME [--size-gib 3.9] [--run]

OUTPUT must not exist. It holds the test hak, the fixture and `probe.json`. The game install is an explicit
argument; no machine path is stored here.
"""
import argparse
import hashlib
import json
import struct
import sys
import time
from pathlib import Path

GIB = 1 << 30
RESTYPE_2DA = 2017
RESTYPE_TXT = 10
HEADER = 160
KEY = 24
ENTRY = 8
CHUNK = 256 << 20          # filler resource size
WRITE = 16 << 20           # bytes written per call
UINT32 = (1 << 32) - 1
FIXTURE = 'pbrprobe'
SCRIPT = 'pbrprobe_q'
DONE = 'pbrdone'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def marker(token):
    return f'2DA V2.0\n\n    VALUE\n0   {token}\n'.encode('ascii')


def plan(size, marks):
    """The resources in data order: [(resref, restype, bytes | filler length)].

    marks: {resref: (offset, token)}. Each marker is placed at the first resource boundary at or after its
    offset; filler fills up to it."""
    require(size <= UINT32, 'An ERF offset is 32 bits: the hak must stay under 4 GiB')
    order, position, fill = [], None, 0
    names = sorted(marks, key=lambda name: marks[name][0])
    count = len(names) + 64   # room for the key and resource lists, refined below
    position = HEADER + count * (KEY + ENTRY)
    for name in names:
        target, token = marks[name]
        while position < target:
            length = min(CHUNK, target - position)
            order.append((f'pbrz_fill{fill:04d}', RESTYPE_TXT, length))
            fill += 1
            position += length
        data = marker(token)
        order.append((name, RESTYPE_2DA, data))
        position += len(data)
    require(len(order) <= count, 'More resources than the lists were sized for')
    require(position <= size, 'The markers do not fit in the requested size')
    return order, HEADER + count * (KEY + ENTRY)


def write_hak(path, size, marks):
    """Write the test hak; return {resref: offset} of every marker, read back from the written lists."""
    order, data_start = plan(size, marks)
    keys = sorted(range(len(order)), key=lambda i: order[i][0])     # key list sorted by resref, as nwn_erf writes it
    offsets, position = {}, data_start
    for index, (name, _, payload) in enumerate(order):
        offsets[index] = position
        position += payload if isinstance(payload, int) else len(payload)
    require(position <= UINT32, 'The last resource ends past 4 GiB')
    entry_count = len(order)
    key_list = HEADER
    resource_list = HEADER + entry_count * KEY
    with Path(path).open('wb') as out:
        now = time.gmtime()
        out.write(b'HAK V1.0')
        out.write(struct.pack('<9I', 0, 0, entry_count, HEADER, key_list, resource_list, now.tm_year - 1900, now.tm_yday - 1, UINT32))
        out.write(b'\0' * 116)
        require(out.tell() == HEADER, 'Header size')
        for res_id, index in enumerate(keys):
            name, restype, _ = order[index]
            out.write(name.encode('ascii').ljust(16, b'\0') + struct.pack('<IHH', res_id, restype, 0))
        for index in keys:
            payload = order[index][2]
            out.write(struct.pack('<II', offsets[index], payload if isinstance(payload, int) else len(payload)))
        out.write(b'\0' * (data_start - out.tell()))
        zeros = b'\0' * WRITE
        for index, (name, _, payload) in enumerate(order):
            require(out.tell() == offsets[index], f'{name} landed at the wrong offset')
            if isinstance(payload, int):
                left = payload
                while left:
                    step = min(left, WRITE)
                    out.write(zeros[:step])
                    left -= step
            else:
                out.write(payload)
    return read_back(path, marks)


def read_back(path, marks):
    """Open the written hak as a reader would (unsigned offsets) and check every marker's bytes."""
    found = {}
    with Path(path).open('rb') as stream:
        head = stream.read(HEADER)
        require(head[:8] == b'HAK V1.0', 'Not a hak')
        _, _, count, _, key_list, resource_list = struct.unpack('<6I', head[8:32])
        stream.seek(key_list)
        keys = [stream.read(KEY) for _ in range(count)]
        stream.seek(resource_list)
        entries = [struct.unpack('<II', stream.read(ENTRY)) for _ in range(count)]
        for raw in keys:
            name = raw[:16].rstrip(b'\0').decode('ascii')
            res_id, restype, _ = struct.unpack('<IHH', raw[16:])
            if name in marks:
                offset, length = entries[res_id]
                stream.seek(offset)
                require(stream.read(length) == marker(marks[name][1]), f'{name} reads back wrong')
                found[name] = offset
    require(set(found) == set(marks), 'A marker is missing from the key list')
    return found


def probe_script(marks):
    reads = ' '.join(f'+" {name}="+Get2DAString("{name}","VALUE",0)' for name in sorted(marks))
    return ('void main() {\n'
            f'  WriteTimestampedLogEntry("ARMORKIT pbrprobe"{reads});\n'
            f'  WriteTimestampedLogEntry("ARMORKIT {DONE}");\n'
            '}\n')


def settings():
    """Frame limiter on for every state (never an uncapped client) on top of the fixture's own settings."""
    return ('[graphics.framelimiter]\nenabled = true\n[graphics.framelimiter.foreground]\ntarget-fps = 30\n'
            '[graphics.framelimiter.background]\ntarget-fps = 30\n[graphics.framelimiter.non-interactive]\ntarget-fps = 30\n')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('output')
    parser.add_argument('--nwn-root', required=True)
    parser.add_argument('--size-gib', type=float, default=3.9)
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--wait', type=float, default=0.0, help='seconds to wait for another session\'s client to close')
    args = parser.parse_args(argv)
    from tools.armorkit import client, client_fixture

    output = Path(args.output).resolve()
    require(not output.exists(), f'OUTPUT must be a new folder: {output}')
    size = int(args.size_gib * GIB)
    # The high marker (64 MiB under the end) must land past the middle one (32 MiB past 2 GiB), or `hi` reads nothing new.
    require(size > 2 * GIB + (128 << 20), 'The probe is about packs past 2 GiB: give at least 2.13 GiB')
    stamp = hashlib.sha256(str(time.time()).encode()).hexdigest()[:8]
    marks = {'pbrp_lo': (0, f'lo_{stamp}'),
             'pbrp_mid': (2 * GIB + (32 << 20), f'mid_{stamp}'),
             'pbrp_hi': (size - (64 << 20), f'hi_{stamp}')}
    output.mkdir(parents=True)
    hak = output / 'pbrbig.hak'
    started = time.monotonic()
    offsets = write_hak(hak, size, marks)
    record = {'hak': hak.name, 'bytes': hak.stat().st_size, 'writeSeconds': round(time.monotonic() - started, 1),
              'markers': {name: {'offset': offsets[name], 'token': marks[name][1]} for name in sorted(marks)},
              'expected': {name: marks[name][1] for name in marks}}
    fixture = client_fixture.build({
        'name': FIXTURE, 'haks': [str(hak)], 'scripts': {SCRIPT: probe_script(marks)},
        'actors': [{'label': 'Probe', 'body': 'pmh0', 'position': [40.0, 34.0], 'appearance': 6, 'race': 6,
                    'bare': True, 'script': SCRIPT}],
        'shots': []}, output / 'fixture', args.nwn_root)
    user = Path(fixture['userDirectory'])
    (user / 'settings.tml').write_text(client.settings_text(1280, 720, settings()), encoding='utf-8')
    record['fixture'] = fixture
    if args.run:
        if args.wait:
            client.wait_free(args.wait)
        evidence = client.run(args.nwn_root, fixture, output / 'captures', until=DONE)
        line = next((text for text in evidence['lines'] if text.startswith('ARMORKIT pbrprobe')), '')
        got = client.parse_line(line) if line else {}
        record['log'] = evidence['lines']
        record['read'] = {name: got.get(name, '') for name in marks}
        record['passed'] = all(record['read'][name] == marks[name][1] for name in marks)
    (output / 'probe.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: record.get(key) for key in ('bytes', 'markers', 'read', 'passed')}, indent=2))
    return 0 if record.get('passed', True) else 1


if __name__ == '__main__':
    sys.exit(main())
