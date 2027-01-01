"""Run a built itemkit fixture in the game client unattended and file what its scripted shots showed.

    python -m tools.itemkit.client_capture FIXTURE_DIR CAPTURES --nwn-root GAME_INSTALL [--wait SECONDS]

FIXTURE_DIR is the folder holding `fixture.json` (the fixture stage's output). The fixture's entry script carries a
dormant shot sequence (fixture.SHOTS): this driver switches it on with a 2DA in the fixture's own override folder,
starts the client through armorkit's client module, saves a short burst of window captures after every
`ITEMKIT_SHOT` line and stops the client it started. A client that is already running blocks the run, unless two are
asked for (docs/armorkit/two-clients.md); `--wait` waits that long for a place first. `review_session` runs many fixtures in one client start.

The result is evidence to review, never a review: `evidence-draft.json` lists the captures and log per body and
required check with `result: "unreviewed"`. A person looks at the pictures and writes the client evidence.
"""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.headkit.common import pin, read, require, verify, write
from tools.itemkit.fixture import CHECKS, SHOTS, SHOT_ACTORS, SHOT_CYCLE, SHOT_HOLD, SHOT_TOGGLE

PREFIX = 'ITEMKIT_'
DONE = 'ITEMKIT_SHOTS done'
TOGGLE_TABLE = '2DA V2.0\n\n   On\n0  1\n'
FRAMES, GAP, SETTLE = 3, 0.5, 0.3
BODIES = dict(SHOT_ACTORS)


def shot_rows(lines):
    """Every `ITEMKIT_SHOT` line as a dict with integer shot and step, in log order."""
    from tools.armorkit.client import parse_line
    rows = []
    for line in lines:
        if line.startswith('ITEMKIT_SHOT '):
            values = parse_line(line)
            rows.append({'shot': int(values['shot']), 'target': values['target'], 'check': values['check'],
                         'step': int(values['step']), 'valid': values.get('valid') == '1'})
    return rows


def evidence_draft(shots, log_name, checks=CHECKS):
    """Captures grouped by body and required check. Unreviewed by construction; lists what was not captured."""
    rows, missing = [], []
    for tag, body in SHOT_ACTORS:
        for check in checks:
            files = [name for shot in shots if shot['target'] == tag and shot['check'] == check and not shot.get('rejected')
                     for name in shot['captures']]
            if files:
                rows.append({'body': body, 'check': check, 'result': 'unreviewed', 'reviewedBy': '', 'notes': '',
                             'screenshots': files, 'logs': [log_name]})
            else:
                missing.append({'body': body, 'check': check})
    return {'observations': rows, 'missing': missing, 'reviewRequired': True}


def contact_sheets(captures, columns=4, size=(480, 270)):
    """One sheet per body from the middle frame of every shot, labelled with its check and shot number."""
    from PIL import Image, ImageDraw
    captures = Path(captures); sheets = {}
    # A rejected burst is kept on disk but never shown as its check: it may show another shot's view.
    record = captures/'capture.json'
    rejected = {name for shot in (read(record)['shots'] if record.is_file() else []) if shot.get('rejected') for name in shot['captures']}
    for _, body in SHOT_ACTORS:
        files = sorted((f for f in captures.glob(f'{body}-*-1.png') if f.name not in rejected), key=lambda f: int(f.stem.split('-')[-2]))
        if not files: continue
        width, height = size; rows = (len(files) + columns - 1) // columns
        sheet = Image.new('RGB', (width * columns, height * rows), (20, 20, 20))
        for index, path in enumerate(files):
            with Image.open(path) as source: image = source.convert('RGB').resize(size)
            ImageDraw.Draw(image).text((6, 6), path.stem[len(body) + 1:-2], fill=(255, 230, 120))
            sheet.paste(image, ((index % columns) * width, (index // columns) * height))
        target = captures/f'sheet-{body}.jpg'; sheet.save(target, quality=90); sheets[body] = str(target)
    return sheets


class Writer:
    """Writes pictures on a thread of its own, in order. Making a file stopped the capture loop for five seconds now
    and then (and opening the log, before `client.LogTail`, for eleven), and the shot after it was lost: the loop
    hands a picture over and goes on. `wait()` returns once all are written, with the longest one write took."""

    def __init__(self, save):
        from concurrent.futures import ThreadPoolExecutor
        self.save = save; self.pool = ThreadPoolExecutor(max_workers=1); self.pending = []; self.slowest = 0.0

    def __call__(self, image, path): self.pending.append(self.pool.submit(self.one, image, path))

    def one(self, image, path):
        started = time.monotonic(); self.save(image, path); self.slowest = max(self.slowest, time.monotonic() - started)

    def wait(self):
        pending, self.pending = self.pending, []
        for written in pending: written.result()          # a failed write is raised here
        slowest, self.slowest = round(self.slowest, 2), 0.0
        return slowest

    def close(self): self.pool.shutdown(wait=True)


def actor(row):
    """The body a shot looks at; a shot without one is refused, never filed."""
    body = BODIES.get(row['target']); require(body and row['valid'], f"Shot {row['shot']} has no actor to look at")
    return body


def passed(rows):
    """Shots a later line of the same log read overtook: their views are gone, and capturing them would spend the
    live shot's hold."""
    return [{**row, 'body': actor(row), 'captures': [], 'rejected': 'next shot began'} for row in rows]


def file_shots(client, process, user, captures, rows, previous_read, frames=FRAMES, gap=GAP, settle=SETTLE, hold=SHOT_HOLD, log=None, save=None):
    """Capture the newest shot of one log read into `captures`; the shots that read already passed are filed as rejected.
    `log` returns the log's lines where the caller reads it through a `client.LogTail`; `save` is the caller's `Writer`."""
    if not rows: return []
    row = rows[-1]; body = actor(row)
    # The shot fired after the previous log read, and the camera is free for the next one `hold` seconds after
    # firing; the next shot moves the camera before it logs, so the log alone cannot show a late burst.
    hold_ends = previous_read + hold
    # The pictures are taken first and written afterwards, so the writing is outside the hold.
    time.sleep(settle); names = []; images = []; started = time.monotonic(); refused = None
    try:
        for frame in range(frames):
            images.append(client.grab(process.pid)); names.append(f"{body}-{row['check']}-{row['shot']:02d}-{frame}.png")
            if frame < frames - 1: time.sleep(gap)
    except OSError as error:      # the system refuses a grab now and then ('screen grab failed'): this shot is lost, not the run
        refused = f'{error}'; names = []; images = []
    took = round(time.monotonic() - started, 2)
    # A burst that ran into the next shot shows the wrong thing: keep the files, never file them.
    newest = shot_rows(log() if log else client.log_lines(user, PREFIX))[-1]['shot']
    rejected = (refused or ('next shot began' if newest != row['shot'] else
                            'burst overran the shot hold' if time.monotonic() > hold_ends else None))
    started = time.monotonic()
    for name, image in zip(names, images): (save or client.save)(image, Path(captures) / name)
    return [*passed(rows[:-1]), {**row, 'body': body, 'captures': names, 'grabSeconds': took,
                                 'saveSeconds': round(time.monotonic() - started, 2), **({'rejected': rejected} if rejected else {})}]


def run(nwn_root, fixture_dir, captures, *, timeout=None, frames=FRAMES, gap=GAP, settle=SETTLE, wait=0):
    from tools.armorkit import client
    fixture_dir = Path(fixture_dir); captures = Path(captures)
    record = read(fixture_dir / 'fixture.json'); verify([record['module'], record['hak'], *record['fixtureHaks']])
    user = Path(record['userDirectory']); module = Path(record['module']['path']).stem
    require(settle + (frames - 1) * gap + .3 <= SHOT_HOLD, 'The capture burst must end inside a shot')
    total = len(SHOTS) * len(SHOT_ACTORS)
    # Two full motion cycles reach every shot unless the camera was contended twice; allow a third.
    timeout = 60 + 3 * SHOT_CYCLE * 6 if timeout is None else timeout
    # Before anything is written: a refused start must not leave an empty captures folder to block the next attempt.
    if wait: client.wait_free(wait)
    refused = client.busy(user); require(not refused, f'A game client is already running; {refused} (--wait SECONDS waits for it)')
    toggle = user / 'override' / (SHOT_TOGGLE + '.2da'); toggle.parent.mkdir(exist_ok=True)
    require(not toggle.exists(), 'A scripted-shot toggle is already in this fixture; another capture may be running')
    captures.mkdir(parents=True, exist_ok=False)
    (user / 'settings.tml').write_text(client.SETTINGS.format(width=1600, height=900), encoding='utf-8')
    toggle.write_text(TOGGLE_TABLE, encoding='ascii')
    shots, seen, finished = [], 0, False
    try:
        process = client.start(nwn_root, user, module); tail = client.LogTail(user, PREFIX); writer = Writer(client.save)
        try:
            deadline = time.monotonic() + timeout; previous_read = time.monotonic()
            while time.monotonic() < deadline and not finished:
                time.sleep(.05)          # a short poll keeps the hold deadline below close to the shot's real firing time
                require(process.poll() is None, 'The client exited before the fixture finished')
                read_at = time.monotonic(); lines = tail.lines()
                shots += file_shots(client, process, user, captures, shot_rows(lines[seen:]), previous_read, frames, gap, settle, log=tail.lines, save=writer)
                seen = len(lines); finished = DONE in lines; previous_read = read_at
            slowest = writer.wait()
        finally:
            writer.close(); tail.close(); client.stop(process)
    finally:
        toggle.unlink(missing_ok=True)
    log = user / 'logs' / 'nwclientLog1.txt'
    if log.is_file(): shutil.copyfile(log, captures / 'nwclientLog1.txt')
    lines = client.log_lines(user, PREFIX)
    result = {'fixture': pin(fixture_dir / 'fixture.json'), 'module': record['module'], 'hak': record['hak'],
              'fixtureHaks': record['fixtureHaks'], 'finished': finished, 'shotsExpected': total, 'shots': shots,
              'slowestWrite': slowest,
              'equipped': [line for line in lines if line.startswith('ITEMKIT_EQUIPPED')],
              'failures': [line for line in lines if 'FAILED' in line],
              'clientValidated': False, 'productionAccepted': False}
    write(captures / 'capture.json', result, fresh=True)
    write(captures / 'evidence-draft.json', {'module': record['module'], 'hak': record['hak'], 'fixtureHaks': record['fixtureHaks'],
                                             **evidence_draft(shots, 'nwclientLog1.txt')}, fresh=True)
    require(finished, f'The fixture did not finish its shots within {timeout} s ({len(shots)} of {total} captured)')
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('fixture', type=Path); parser.add_argument('captures', type=Path)
    parser.add_argument('--nwn-root', type=Path, required=True, help='game install folder (holds bin/win32/nwmain.exe)')
    parser.add_argument('--timeout', type=float)
    parser.add_argument('--wait', type=float, default=0, help="seconds to wait for another session's client to close first")
    a = parser.parse_args(argv)
    result = run(a.nwn_root, a.fixture, a.captures, timeout=a.timeout, wait=a.wait)
    rejected = [shot['shot'] for shot in result['shots'] if shot.get('rejected')]
    print(json.dumps({'captures': str(a.captures), 'shots': len(result['shots']), 'expected': result['shotsExpected'],
                      'rejected': rejected, 'equipped': result['equipped'], 'failures': result['failures'],
                      'sheets': contact_sheets(a.captures)}, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
