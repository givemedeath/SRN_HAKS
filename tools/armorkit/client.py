"""Run a fixture in the game client and collect its log lines and window captures.

Only a client this module started is ever stopped, and only by its process id. A client that is already
running blocks the run instead of being reused or closed, unless two are asked for and the other can be told
apart (`client_guard`, docs/armorkit/two-clients.md).
"""
import re
import subprocess
import sys
import time
from pathlib import Path
from subprocess import Popen

from . import client_guard as guard
from .client_fixture import HOLD, LOG_PREFIX, START
from .registry import require

PROCESS = 'nwmain.exe'
LEASES = {}  # what each client started here holds, by process id
SIZE = (1600, 900)  # the window most tools ask for
# A fresh user directory opens a 1024x768 window and pauses in the background; the fixture pins its own
# window size so captures are comparable and keeps the game running while another window is in front.
SETTINGS = ('[game.auto-pause.on-focus-loss]\nenabled = false\n[graphics.window]\nmode = "windowed"\n'
            '[graphics.window.windowed]\nwidth = {width}\nheight = {height}\n[ui]\nmouseover-feedback = false\n'
            # Keyholing off: the hole the game cuts round the camera's line of sight shows in a capture as black ragged
            # patches on roofs and at doors, which were taken for the tiles' own (user, 2026-11-19 and 2026-11-24).
            '[graphics.keyholing]\nenabled = false\n')
KEYHOLE = re.compile(r'(?m)^([ \t]*\[graphics\.keyholing\][ \t]*\r?\n)((?:(?![ \t]*\[)[^\n]*\n?)*)')


def settings_text(width, height, extra=''):
    """SETTINGS and a caller's own settings as one file, each table written once and a key said twice at its last
    value. A table named twice is not valid TOML: tilekit's settings name keyholing as SETTINGS does, and a file the
    game refuses leaves it at its defaults, with no frame limit (review of PR 193, 2026-11-24)."""
    tables, table = {}, None
    for line in (SETTINGS.format(width=width, height=height) + '\n' + extra).splitlines():
        line = line.strip()
        if line.startswith('['):
            table = tables.setdefault(line, {})
        elif line and not line.startswith('#'):
            require(table is not None and '=' in line, f'A setting stands under no table: {line}')
            table[line.split('=')[0].strip()] = line
    return ''.join(header + '\n' + ''.join(one + '\n' for one in keys.values()) for header, keys in tables.items())


def keyhole_off(text):
    """A settings file the game or an earlier run wrote, with keyholing off."""
    at = KEYHOLE.search(text)
    if not at:
        return text + ('' if text.endswith('\n') or not text else '\n') + '[graphics.keyholing]\nenabled = false\n'
    body, count = re.subn(r'(?m)^([ \t]*enabled[ \t]*=[ \t]*)\w+', r'\g<1>false', at.group(2))
    return text[:at.start(2)] + (body if count else 'enabled = false\n' + body) + text[at.end(2):]


STAMP = re.compile(r'^\[[^\]]*\]\s*')
POLL = 0.5
MARGIN = 0.5  # seconds a capture must finish ahead of the next shot


def command(nwn_root, user_directory, module):
    executable = Path(nwn_root) / 'bin' / 'win32' / PROCESS
    return [str(executable), '-userdirectory', str(Path(user_directory).resolve()), '+TestNewModule', module]


def running():
    """Process ids of every running client, ours or not. A failed query raises: it must never read as "none"."""
    result = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq ' + PROCESS, '/FO', 'CSV', '/NH'], capture_output=True)
    require(result.returncode == 0, 'Could not list running game clients (tasklist failed); not starting one blind')
    # Image names and process ids are ASCII whatever the console code page; a localized "no tasks" line is not parsed.
    rows = result.stdout.decode('ascii', errors='replace').splitlines()
    return [int(row.split('","')[1]) for row in rows if row.lower().startswith('"' + PROCESS)]


def ours():
    """Process ids of the clients started here and not stopped yet."""
    return list(LEASES)


def busy(user_directory=None, size=SIZE):
    """Why no client may start now, or None. Ask this and not `running()`: a second client may start beside one that can
    be told apart, where the environment asks for two."""
    if guard.limit() == 1: return 'it is not ours to reuse or close' if running() else None
    try:
        with guard.starting(): return guard.beside(user_directory, size) or guard.full()
    except ValueError as error: return str(error)


def wait_free(timeout, poll=5.0, calm=2):
    """Wait until a client may start for `calm` polls in a row, `poll` seconds apart, at most `timeout` seconds. That is
    while no other runs, or, where two are asked for, while the other can be told apart and the PC has room (`busy`).

    Other sessions share the machine and start their own clients; one that closes may be followed at once by the
    next, so a single empty poll is not enough. A client that is still running then is not ours, and the run is
    refused (`start`) rather than the client closed."""
    deadline, quiet = time.monotonic() + timeout, 0
    while quiet < calm:
        reason = busy(); quiet = 0 if reason else quiet + 1
        if quiet < calm:
            left = deadline - time.monotonic()
            require(left > 0, f'No game client could start for {calm} checks in a row within {timeout:.0f} s; {reason or "one had just closed"}')
            time.sleep(min(poll, left))


def log_lines(user_directory, prefix=LOG_PREFIX):
    """The fixture's evidence lines from the client log, timestamps removed, in order."""
    path = Path(user_directory) / 'logs' / 'nwclientLog1.txt'
    if not path.is_file():
        return []
    found = []
    for line in path.read_text(encoding='cp1252', errors='replace').splitlines():
        text = STAMP.sub('', line.strip())
        if text.startswith(prefix):
            found.append(text)
    return found


class LogTail:
    """The client log's evidence lines read as the log grows, through one open file: `lines()` reads only what was
    written since the last call. `slowest` is the longest one call took, in seconds, since it was last set to 0.
    `close()` it before the log is deleted: the open file would refuse that."""

    def __init__(self, user_directory, prefix=LOG_PREFIX):
        self.path = Path(user_directory) / 'logs' / 'nwclientLog1.txt'; self.prefix = prefix
        self.file = None; self.rest = b''; self.found = []; self.slowest = 0.0

    def lines(self):
        started = time.monotonic()
        if self.file is None and self.path.is_file(): self.file = open(self.path, 'rb')
        if self.file is not None:
            *whole, self.rest = (self.rest + self.file.read()).split(b'\n')      # a line still being written waits
            for raw in whole:
                text = STAMP.sub('', raw.decode('cp1252', errors='replace').strip())
                if text.startswith(self.prefix): self.found.append(text)
        self.slowest = max(self.slowest, time.monotonic() - started)
        return list(self.found)

    def close(self):
        if self.file is not None: self.file.close(); self.file = None


def parse_line(line):
    """`ARMORKIT actor=A b=1 parts=1,2` -> {'actor': 'A', 'b': '1', 'parts': '1,2'}; values may hold spaces."""
    pairs = re.findall(r'(\w+)=(.*?)(?= \w+=|$)', line)
    return dict(pairs)


def shot_numbers(lines):
    """The shot number of every `shot=` line, in log order."""
    return [int(values['shot']) for values in map(parse_line, lines) if 'shot' in values and 'target' in values]


def start(nwn_root, user_directory, module, *, width=SIZE[0], height=SIZE[1], alone=False):
    """Start the game on a module. `alone`: no other client may run beside it, whatever the environment says."""
    require(sys.platform == 'win32', 'The client fixture runs on Windows')
    user = Path(user_directory).resolve()  # the client runs from its own folder, so a relative path would name another one
    two = guard.limit() > 1
    with guard.admitted(user, (width, height), running, alone=alone) as lease:
        settings = user / 'settings.tml'
        if not settings.exists():
            settings.write_text(settings_text(width, height), encoding='utf-8')
        else:  # one left by an earlier run, or rewritten by the game with its own defaults
            # read and written byte for byte but for the keyholing lines: a character it cannot decode stops no run
            old = settings.read_bytes().decode('utf-8', errors='surrogateescape')
            settings.write_bytes(keyhole_off(old).encode('utf-8', errors='surrogateescape'))
        log = user / 'logs' / 'nwclientLog1.txt'
        if log.exists():
            log.unlink()
        arguments = command(nwn_root, user, module)
        process = Popen(arguments, cwd=Path(arguments[0]).parent)
        try:
            if two:  # what it runs on is read back from the process: another folder than the one asked for ends it here
                lease.watch = guard.Watch(process, user)
                require(not lease.watch.look_once(), f'Our own client was closed at once: {lease.watch.problem}')
                lease.watch.start()
            LEASES[process.pid] = lease
        except BaseException:  # nobody would hold it: it must not run on
            LEASES.pop(process.pid, None)
            if process.poll() is None: process.kill()
            process.wait(timeout=30); raise
    return process


def release(process):
    """Let go of what a client started here held, once it has closed."""
    lease = LEASES.pop(process.pid, None)
    if lease: lease.drop()


def window(pid):
    """The client's top-level window handle, or None while it has none."""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.WinDLL('user32', use_last_error=True)
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    # Handles are pointer-sized: without these declarations ctypes passes them back as C ints.
    user32.EnumWindows.argtypes = (callback, wintypes.LPARAM)
    user32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.IsWindowVisible.argtypes = (wintypes.HWND,)
    user32.GetWindowTextLengthW.argtypes = (wintypes.HWND,)
    found = []

    @callback
    def visit(handle, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(handle, ctypes.byref(owner))
        if owner.value == pid and user32.IsWindowVisible(handle) and user32.GetWindowTextLengthW(handle):
            found.append(handle)
        return True
    user32.EnumWindows(visit, 0)
    return found[0] if found else None


def grab(pid, tries=2):
    """The client window's own pixels, whether or not it is in front. An OSError, as from a grab the system refuses, where
    another game client lies over it, or one came, went or moved meanwhile: the picture could show that one. It is tried
    `tries` times; a caller that counts from the grab's start, or never looks whether its shot was over, asks for one."""
    from PIL import ImageGrab
    handle = window(pid)
    require(handle is not None, 'The client has no window to capture')
    for _ in range(tries):  # a game that opens beside ours spoils one grab, not the run
        clear(pid); before = guard.view(pid); image = ImageGrab.grab(window=handle)
        if window(pid) != handle: raise OSError("The client's window changed during the grab")
        if not guard.covered(pid) and guard.view(pid) == before: return image
    raise OSError('Another game client came, went or moved during the grab: the picture could show it')


def clear(pid, tries=4, pause=0.4):
    """Come back once no other game client lies over this one, after moving ours aside. An OSError where one stays."""
    for left in reversed(range(tries)):
        other = guard.covered(pid)
        if not other: return
        lease = LEASES.get(pid)
        if lease and lease.watch: lease.watch.aside()
        if left: time.sleep(pause)
    raise OSError(f'Another game client (process id {other}) lies over this one: the picture could show it')


def save(image, path):
    """Write a grabbed picture as `path`."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    image.convert('RGB').save(path)
    return Path(path)


def capture(pid, path, tries=2):
    """Save the client window's own pixels as `path`, whether or not it is in front: `grab` and `save` in one, for
    the callers that time the whole of it themselves (envkit's prop fixture, itemkit's scripted shots). They and
    their tests were left calling this when it was split in two (CI on main, 2026-11-17)."""
    return save(grab(pid, tries), path)


def stop(process):
    """Close the client this module started. Takes the Popen from start(), never a bare name."""
    require(isinstance(process, subprocess.Popen), 'Only a client started here can be stopped')
    lease = LEASES.get(process.pid)
    if lease and lease.watch: lease.watch.end()
    if process.poll() is None:
        subprocess.run(['taskkill', '/PID', str(process.pid), '/F'], capture_output=True)
        process.wait(timeout=30)
    release(process)


def run(nwn_root, record, captures, *, timeout=None, settle=1.5, until='done', tolerate=False):
    """Start the client on a built fixture, capture after each `shot=` line, stop it, and return the evidence.

    record: the dict fixture.build returned. captures: folder for the window captures. The game holds each
    shot for `record['hold']` seconds and only then moves on, so a capture belongs to its shot as long as
    it is taken inside that time. A capture that would come after the next shot began is refused, and so
    is a shot whose actor does not exist: a wrong picture must never be filed as evidence. So is a grab
    that ended after the next shot began: the window's pixels are read at some time inside it, and one
    took 8.7 s where they take 2 (2026-11-16), which stopped the shot after it and not itself. The picture
    is written only once that is known, so the time to encode it is not counted against its shot.

    With `tolerate` a shot that was not captured in its time, or whose grab the system refused, stops
    nothing: it is left out and its number listed under `missed` in the evidence, for the caller to look at
    again. The evidence's captures are named for their shots, `shot-NN.png`."""
    user = record['userDirectory']
    hold, begin, count = record.get('hold', HOLD), record.get('start', START), record.get('shots', 0)
    require(POLL + settle + MARGIN <= hold, f'settle {settle} s leaves no time to capture inside a {hold} s shot')
    timeout = begin + count * hold + 180 if timeout is None else timeout
    process = start(nwn_root, user, Path(record['module']).stem)
    shots, missed, seen = [], [], 0

    def latest(lines):
        """The number of the shot on screen. Where the fixture goes on after its own shots (`until` is not their
        end), their `done` line ends the last of them as a next shot would: what follows changes the window
        before it announces itself, and a slow capture of the last shot would be filed showing it (review of
        PR 162, 2026-11-16)."""
        top = max(shot_numbers(lines))
        return top + 1 if until != 'done' and top == count - 1 and f'{LOG_PREFIX} done' in lines else top

    def lost(number, reason):
        require(tolerate, reason)
        missed.append(number)
    try:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            time.sleep(POLL)
            require(process.poll() is None, 'The client exited before the fixture finished')
            lines = log_lines(user)
            for line in lines[seen:]:
                values = parse_line(line)
                if 'shot' in values and 'target' in values:
                    number = int(values['shot'])
                    require(values.get('valid') != '0', f'Shot {number} has no actor to look at: {values["target"]}')
                    if tolerate and number < latest(lines):  # over already: no settle spent on it, or the shots after it are lost with it
                        lost(number, f'Shot {number} was over before it was seen')
                        continue
                    time.sleep(settle)
                    newest = latest(log_lines(user))
                    if newest != number:
                        lost(number, f'Shot {number} was not captured before shot {newest} began; '
                             'the client or the driver stalled, so the picture would show the wrong shot')
                        continue
                    try:
                        image = grab(process.pid)
                    except OSError as error:  # the system refuses a grab now and then ('screen grab failed')
                        if not tolerate:
                            raise
                        lost(number, f'Shot {number} could not be captured: {error}')
                        continue
                    newest = latest(log_lines(user))
                    if newest != number:  # the grab outlasted the shot: what it read may be the next one
                        lost(number, f'The capture of shot {number} ended after shot {newest} began, so the picture may show the wrong shot')
                        continue
                    shots.append(str(save(image, Path(captures) / f'shot-{number:02d}.png')))
            seen = len(lines)
            if any(line == f'{LOG_PREFIX} {until}' for line in lines):
                break
        else:
            raise ValueError('The fixture did not finish within the timeout')
        return {'lines': log_lines(user), 'captures': shots, 'missed': missed}
    finally:
        stop(process)
