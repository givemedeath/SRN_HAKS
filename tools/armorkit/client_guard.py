"""Whether one more game client may run on this PC, and what keeps two of them apart.

`client.start` asks here before it starts a client. A second one may start beside a client this module can name: its
process, start time, program, owner and user folder. What it cannot name, it does not run beside, nor beside the game the
user plays on their own folder. `SRN_CLIENT_LIMIT=1` in the environment asks for one client at a time.

    python -m tools.armorkit.client_guard            what runs now, and whether another may start

Two is the most: two clients recorded together for 76 seconds on 2026-12-31, never for a whole run, and never three.
See docs/armorkit/two-clients.md.
"""
import contextlib
import ctypes
import hashlib
import json
import os
import re
import sys
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

from .registry import require

CLIENT = 'nwmain.exe'
STRANGERS = ('nwserver.exe', 'nwtoolset.exe')  # a server shares the game's port; the Toolset is painted with real clicks
LIMIT, MOST = 'SRN_CLIENT_LIMIT', 2
FREE = 6 * 1024 ** 3   # bytes of memory a second client needs free, as tools/headbatch asks for its own
FOLDER, GATES = 'SRN_CLIENT_DIR', 'SR_HOST_SLOT_DIR'
GATE = re.compile(r'(heavy|lane|mutant|c7)-\d+\.lock')
FRAME = (16, 39)       # what a window's border and title add to its picture, wide and high
EVERY = 2.0            # seconds between two looks of the watch
SURE = 3               # looks in a row that tell nothing before our own client is closed: another one closing blurs one or two
WINDOWS = sys.platform == 'win32'


def limit():
    """How many clients may run at once: 2 (the user, 2027-01-01), or 1 where the environment says so."""
    text = os.environ.get(LIMIT, '').strip() or str(MOST)
    require(text in ('1', '2'), f'{LIMIT} is {text!r}: only 1 and 2 are allowed')
    return int(text)


# ---- who runs ----------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Seen:
    """One running client. `folder` is its user folder; `problem` says why it cannot be named. Its command line is
    read once and not kept."""
    pid: int
    born: int = 0
    program: str = ''
    folder: Path | None = None
    problem: str | None = None
    default: bool = False     # on the folder in Documents, where the user plays


def folder_of(arguments, documents):
    """The user folder a command line names, or the default one: (folder, whether it is the default)."""
    at = [index for index, text in enumerate(arguments) if text.lower() == '-userdirectory']
    require(len(at) < 2, 'it names more than one user folder')
    if not at:
        require(documents is not None, 'its user folder is the default one, and that is not known')
        return Path(documents) / 'Neverwinter Nights', True
    named = arguments[at[0] + 1] if at[0] + 1 < len(arguments) else ''
    require(named and absolute(named), 'its user folder is not a full path')
    return Path(named), False


def absolute(text):
    return Path(text).is_absolute() or PureWindowsPath(text).is_absolute()


def same(path):
    """A path as two spellings of it compare: links followed, case and slashes evened."""
    return Path(os.path.normcase(os.path.realpath(path)))


def overlap(one, other):
    """Whether two folders are one, or one lies in the other."""
    one, other = same(one), same(other)
    return one == other or one in other.parents or other in one.parents


def aliases(folder):
    """The folders `nwn.ini` maps the game's own names to, or None where there is no such file yet."""
    try:
        text = (Path(folder) / 'nwn.ini').read_text(encoding='cp1252', errors='replace')
    except FileNotFoundError:
        return None
    found, inside = {}, False
    for line in map(str.strip, text.splitlines()):
        if line.startswith('['):
            inside = line.lower() == '[alias]'
        elif inside and '=' in line and not line.startswith(';'):
            name, value = line.split('=', 1); found[name.strip().upper()] = value.strip()
    return found


def contained(folder, default=False):
    """Refuse a user folder whose own settings send the game elsewhere."""
    mapped = aliases(folder)
    require(mapped is not None or not default, 'it runs on the default user folder, which has no nwn.ini to check')
    require(not default or 'HD0' in mapped, 'it runs on the default user folder, whose nwn.ini names no HD0')
    root = same(folder)
    for name, value in (mapped or {}).items():
        require(absolute(value), f'{name} in its nwn.ini is not a full path')
        require(same(value) == root or root in same(value).parents, f'{name} in its nwn.ini lies outside its user folder')


def name(pid, native, documents, known=None):
    """The `Seen` of one process. `known` holds what earlier looks found, so that a command line is read once for each
    process, start time and program."""
    try:
        born, program, ours = native.identity(pid)
    except OSError as error:
        return Seen(pid, problem=f'it cannot be looked at ({error})')
    key = (pid, born, program)
    if known is not None and key in known: return known[key]
    try:
        require(ours, 'another user of this PC runs it')
        require(PureWindowsPath(program).name.lower() == CLIENT, 'its program is not the game')
        folder, default = folder_of(native.arguments(pid), documents); contained(folder, default)
        default = default or documents is not None and same(folder) == same(Path(documents) / 'Neverwinter Nights')
        require(native.identity(pid)[:2] == (born, program), 'it closed while it was looked at')
        seen = Seen(pid, born, program, folder, default=default)
    except (OSError, ValueError) as error:
        return Seen(pid, born, program, problem=str(error))   # not kept: the next look may be able to tell
    if known is not None: known[key] = seen
    return seen


def look(native=None, known=None):
    """(every running client, the names of strangers that run). A listing that fails raises: it never reads as none."""
    native = native or Native(); running = native.processes(); documents = native.documents()
    clients = [name(pid, native, documents, known) for pid, program in running if program == CLIENT]
    if any(one.problem for one in clients):          # one that closed since it was listed is no client any more
        left = {pid for pid, _ in native.processes()}; clients = [one for one in clients if not one.problem or one.pid in left]
    if known is not None:
        for key in set(known) - {(one.pid, one.born, one.program) for one in clients}: del known[key]
    return clients, sorted({program for _, program in running if program in STRANGERS})


# ---- may another start -------------------------------------------------------------------------------------------

def gates(folder=None, held=None):
    """SR_NWN's host slots in use now: its gates, builds and lab servers hold one while they run (ops/lanes/host-slots.ps1)."""
    folder = Path(folder or os.environ.get(GATES) or Path(tempfile.gettempdir()) / 'sr-host-slots')
    if not folder.is_dir(): return []
    return sorted(path.stem for path in folder.iterdir() if GATE.fullmatch(path.name) and (held or slot_held)(path))


def slot_held(path):
    """Whether another process has a lock file open for itself alone."""
    if not WINDOWS: return False
    try:
        with open(path, 'r+b'): return False
    except PermissionError: return True
    except FileNotFoundError: return False


def clash(others, folder=None):
    """What is wrong with these clients running together, one of them on `folder`, or None."""
    for one in others:
        if one.problem: return f'the client with process id {one.pid} cannot be told apart: {one.problem}'
    placed = [one.folder for one in others] + ([folder] if folder else [])
    for index, one in enumerate(placed):
        if any(overlap(one, other) for other in placed[index + 1:]): return 'two clients would share a user folder'
    return None


def problem(others, strangers=(), folder=None, *, free=None, busy=(), unlocked=True, fits=True):
    """Why a client on `folder` may not start beside `others`, or None. Judges only what it is given; the first client is
    held to nothing here."""
    if not others: return None
    if len(others) >= MOST: return f'{len(others)} clients run already, and more than {MOST} were never tried'
    if wrong := clash(others, folder): return wrong
    if any(one.default for one in others): return "the user's own game runs, on the folder in Documents"
    if strangers: return f'{" and ".join(strangers)} runs on this PC'
    if not unlocked: return 'the desktop is locked'
    if busy: return f'an SR_NWN gate, build or lab server is running ({", ".join(busy)})'
    if free is not None and free < FREE: return f'{free / 1024 ** 3:.1f} GB of memory is free, and a second client needs {FREE // 1024 ** 3}'
    if not fits: return 'no screen has room for its window beside the one on show, or that client shows none yet'
    return None


def beside(folder=None, size=None, *, native=None):
    """`problem` for this PC as it is now."""
    native = native or Native(); others, strangers = look(native)
    if not others: return None
    return problem(others, strangers, folder, free=native.free(), busy=gates(), unlocked=native.unlocked(), fits=size is None or fits(size, others, native))


def full():
    """Why no place for a client is free, or None. Asked inside `starting`, so that nobody else starts on what it tries."""
    places = [Lock(f'place-{number}') for number in range(MOST)]; free = [place for place in places if place.take()]
    for place in free: place.drop()
    return None if free else 'both places are taken, or the one that runs must be alone'


# ---- locks -------------------------------------------------------------------------------------------------------

def lock_folder():
    return Path(os.environ.get(FOLDER) or Path(os.environ.get('LOCALAPPDATA') or tempfile.gettempdir()) / 'srn-clients')


class Lock:
    """A file held by this process alone. The system lets go of it when the process ends, so a lock is never stale and
    no lock file is ever deleted. `take()` does not wait."""
    AT = 1 << 20     # the locked byte lies past the text, which others may read

    def __init__(self, title):
        self.path = lock_folder() / f'{title}.lock'; self.file = None; self.nonce = uuid.uuid4().hex

    def take(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        file = open(self.path, 'a+b')
        try:
            if WINDOWS:
                import msvcrt
                file.seek(self.AT); msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            file.close(); return False
        self.file = file; self.write({'pid': os.getpid(), 'nonce': self.nonce, 'since': int(time.time())})
        return True

    def write(self, told):
        self.file.seek(0); self.file.truncate(); self.file.write(json.dumps(told).encode('ascii')); self.file.flush()

    def drop(self):
        if self.file is None: return
        file, self.file = self.file, None
        try: file.seek(0); file.truncate()
        finally: file.close()      # closing lets go of the lock


@contextlib.contextmanager
def starting(wait=30.0):
    """One session at a time looks round and starts its client; what the next one sees is then complete."""
    lock = Lock('start'); deadline = time.monotonic() + wait
    while not lock.take():
        require(time.monotonic() < deadline, 'A game client is already running or starting: another session held the start lock too long')
        time.sleep(.1)
    try: yield
    finally: lock.drop()


class Lease:
    """What a running client of ours holds: its user folder, and one of the places for clients (all of them where it must
    run `alone`)."""

    def __init__(self, folder, alone=False):
        self.folder = same(folder); self.locks = []; self.watch = None
        try:
            self.hold(Lock('folder-' + hashlib.sha256(str(self.folder).encode('utf-8')).hexdigest()[:32]), 'another session uses this user folder')
            places = [Lock(f'place-{number}') for number in range(MOST)]
            if alone:
                for place in places: self.hold(place, 'this one must run alone')
            else:
                taken = next((place for place in places if place.take()), None)
                require(taken is not None, 'A game client is already running: both places are taken, or one must run alone')
                self.locks.append(taken)
        except BaseException:
            self.drop(); raise

    def hold(self, lock, reason):
        require(lock.take(), f'A game client is already running: {reason}'); self.locks.append(lock)

    def drop(self):
        if self.watch: self.watch.end()
        while self.locks: self.locks.pop().drop()


@contextlib.contextmanager
def admitted(folder, size, running, *, alone=False, native=None):
    """The `Lease` of a client about to start; the caller starts it inside. `running` lists every client's process id, as
    `client.running` does. Every refusal begins with the words a waiting caller looks for."""
    with starting():
        if alone or limit() == 1: wrong = 'it is not ours to reuse or close' if running() else None
        else: wrong = beside(folder, size, native=native)
        require(not wrong, f'A game client is already running; {wrong}')
        lease = Lease(folder, alone)
        try: yield lease
        except BaseException: lease.drop(); raise


# ---- while it runs -----------------------------------------------------------------------------------------------

class Watch(threading.Thread):
    """Looks round every `every` seconds while our client runs, puts its new window in a corner, so that a second one has
    room beside it, and moves it clear of another client's. A shared
    folder ends our own client at once; a client it cannot name, or a look that fails, ends it when `SURE` looks in a row
    say so. No other client is ever ended. A third one that somebody starts by hand ends nothing: it was not let in here."""

    def __init__(self, process, folder, *, native=None, every=EVERY):
        super().__init__(daemon=True)
        self.process, self.folder, self.every = process, folder, every
        self.native = native or Native(); self.known = {}; self.over = threading.Event(); self.problem = None; self.unsure = 0; self.placed = None

    def step(self):
        clients, _ = look(self.native, self.known)
        if self.process.poll() is not None: return None
        mine = next((one for one in clients if one.pid == self.process.pid), None); others = [one for one in clients if one is not mine]
        require(mine is not None, 'our own client is not among those that run')
        require(not mine.problem, f'our own client cannot be named: {mine.problem}')
        if same(mine.folder) != same(self.folder): return 'our own client runs on another user folder than it was given'
        if wrong := clash([one for one in others if not one.problem], self.folder): return wrong
        self.aside(); wrong = clash(others); require(not wrong, wrong)
        return None

    def aside(self):
        """Put our own window in its place, clear of every other game's. A window that is made anew meanwhile spoils one try, no more."""
        try: self.place([rect for _, rect in shown(self.process.pid, self.native)])
        except OSError: pass

    def place(self, taken):
        """Move our own window where it touches no other client's. Where there is no such place it stays, and `covered`
        refuses the pictures it would spoil. Where no other game shows a window, a new one of ours goes to a corner, once:
        the game opens in the middle, which leaves a second no room on a 3840 pixel screen (2026-12-31)."""
        mine = self.native.outer(self.process.pid)
        if not mine: return
        (left, top, right, bottom), new = mine[1], mine[0] != self.placed
        if any(crosses(mine[1], rect) for rect in taken) or (new and not taken):
            spot = room((right - left, bottom - top), taken, self.native.screens())
            if spot and spot != (left, top): self.native.move(mine[0], *spot)
        self.placed = mine[0]

    def look_once(self):
        """What ends our own client now, or None. Says what `step` does; whatever that raised, it told nothing."""
        try: self.problem = self.step(); self.unsure = 0
        except Exception as error:
            self.unsure += 1; self.problem = f'{self.unsure} looks round in a row told nothing: {error}' if self.unsure >= SURE else None
        if self.problem and self.process.poll() is None:
            print(f'Closing our own client: {self.problem}', file=sys.stderr, flush=True); self.process.kill()
        return self.problem

    def run(self):
        while not self.over.is_set() and self.process.poll() is None and not self.look_once(): self.over.wait(self.every)

    def end(self):
        self.over.set()
        if self.is_alive() and threading.current_thread() is not self: self.join(10)


# ---- windows -----------------------------------------------------------------------------------------------------

def crosses(one, other):
    return one[0] < other[2] and other[0] < one[2] and one[1] < other[3] and other[1] < one[3]


def room(size, taken, screens):
    """Where a window of this size touches none of `taken` and stays on one screen: (left, top), or None."""
    wide, high = size
    for left, top, right, bottom in screens:
        lefts = {left, *(rect[2] for rect in taken), *(rect[0] - wide for rect in taken)}
        tops = {top, *(rect[3] for rect in taken), *(rect[1] - high for rect in taken)}
        for y in sorted(tops):
            for x in sorted(lefts):
                spot = (x, y, x + wide, y + high)
                if x >= left and y >= top and spot[2] <= right and spot[3] <= bottom and not any(crosses(spot, rect) for rect in taken): return x, y
    return None


def covered(pid, native=None):
    """The process id of another game client whose window lies over this one's picture, or None. A grab can read what is on
    the screen there (envkit's 79 pictures of the wrong program, 2026-12-04), so the picture would show the other game."""
    if native is None and not WINDOWS: return None
    native = native or Native(); mine = native.picture(pid)
    if not mine: return None
    over = [owner for owner, rect in native.above(mine[0]) if owner != pid and crosses(rect, mine[1])]
    return next((owner for owner in over if native.program(owner) == CLIENT), None)


def shown(pid, native):
    """[(process id, rectangle)] of every other game client's windows on show."""
    programs = {}
    for _, owner, _ in (stack := native.stack()):
        if owner not in programs: programs[owner] = native.program(owner)
    return [(owner, rect) for _, owner, rect in stack if owner != pid and programs[owner] == CLIENT]


def view(pid, native=None):
    """Where the other games' windows and this one's picture are, or None while no other game shows one. A picture taken
    while this changed may show the other game, even where nothing lies over it before or after."""
    if native is None and not WINDOWS: return None
    native = native or Native(); others = shown(pid, native)
    return (native.picture(pid), sorted(others)) if others else None


def touches(pid, native=None):
    """Whether another game client's window and this one's cross, whichever is in front."""
    if native is None and not WINDOWS: return False
    native = native or Native(); mine = native.outer(pid)
    return bool(mine) and any(crosses(rect, mine[1]) for _, rect in shown(pid, native))


def fits(size, others, native):
    """Whether a client's window finds room beside the others'. One that shows none yet, or is minimised, may open anywhere:
    then nobody can say."""
    each = [native.rects(one.pid) for one in others]; taken = [rect for rects in each for rect in rects]
    return all(each) and room((size[0] + FRAME[0], size[1] + FRAME[1]), taken, native.screens()) is not None


# ---- the system --------------------------------------------------------------------------------------------------

class Native:
    """What this module asks of Windows. Tests give one of their own."""

    def __init__(self):
        require(WINDOWS, 'Game clients are looked for on Windows only')
        from ctypes import wintypes
        self.w = wintypes
        self.kernel, self.security, self.user, self.shell = (ctypes.WinDLL(dll, use_last_error=True) for dll in ('kernel32', 'advapi32', 'user32', 'shell32'))
        self.nt, self.dwm, self.sessions = ctypes.WinDLL('ntdll'), ctypes.WinDLL('dwmapi'), ctypes.WinDLL('wtsapi32', use_last_error=True)
        w, pointer, P = wintypes, ctypes.c_void_p, ctypes.POINTER

        class Entry(ctypes.Structure):
            _fields_ = [('size', w.DWORD), ('usage', w.DWORD), ('pid', w.DWORD), ('heap', ctypes.c_size_t), ('module', w.DWORD), ('threads', w.DWORD),
                        ('parent', w.DWORD), ('priority', w.LONG), ('flags', w.DWORD), ('file', w.WCHAR * 260)]
        self.Entry = Entry; self.Each = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        for function, answer, *takes in (
                (self.kernel.CreateToolhelp32Snapshot, w.HANDLE, w.DWORD, w.DWORD), (self.kernel.Process32FirstW, w.BOOL, w.HANDLE, P(Entry)),
                (self.kernel.Process32NextW, w.BOOL, w.HANDLE, P(Entry)), (self.kernel.OpenProcess, w.HANDLE, w.DWORD, w.BOOL, w.DWORD),
                (self.kernel.CloseHandle, w.BOOL, w.HANDLE), (self.kernel.GetCurrentProcess, w.HANDLE), (self.kernel.LocalFree, pointer, pointer),
                (self.kernel.QueryFullProcessImageNameW, w.BOOL, w.HANDLE, w.DWORD, w.LPWSTR, P(w.DWORD)),
                (self.kernel.GetProcessTimes, w.BOOL, w.HANDLE, P(w.FILETIME), P(w.FILETIME), P(w.FILETIME), P(w.FILETIME)),
                (self.security.OpenProcessToken, w.BOOL, w.HANDLE, w.DWORD, P(w.HANDLE)),
                (self.security.GetTokenInformation, w.BOOL, w.HANDLE, ctypes.c_int, pointer, w.DWORD, P(w.DWORD)),
                (self.security.EqualSid, w.BOOL, pointer, pointer),
                (self.nt.NtQueryInformationProcess, ctypes.c_long, w.HANDLE, ctypes.c_int, pointer, w.ULONG, P(w.ULONG)),
                (self.shell.CommandLineToArgvW, P(w.LPWSTR), w.LPCWSTR, P(ctypes.c_int)),
                (self.shell.SHGetFolderPathW, ctypes.c_long, w.HWND, ctypes.c_int, w.HANDLE, w.DWORD, w.LPWSTR),
                (self.user.EnumWindows, w.BOOL, self.Each, w.LPARAM), (self.user.GetWindowThreadProcessId, w.DWORD, w.HWND, P(w.DWORD)),
                (self.user.IsWindowVisible, w.BOOL, w.HWND), (self.user.IsIconic, w.BOOL, w.HWND), (self.user.GetWindowTextLengthW, ctypes.c_int, w.HWND),
                (self.user.GetWindowRect, w.BOOL, w.HWND, P(w.RECT)), (self.user.GetClientRect, w.BOOL, w.HWND, P(w.RECT)),
                (self.user.ClientToScreen, w.BOOL, w.HWND, P(w.POINT)),
                (self.user.SetThreadDpiAwarenessContext, pointer, pointer),
                (self.user.SetWindowPos, w.BOOL, w.HWND, w.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.UINT),
                (self.dwm.DwmGetWindowAttribute, ctypes.c_long, w.HWND, w.DWORD, pointer, w.DWORD),
                (self.sessions.WTSQuerySessionInformationW, w.BOOL, w.HANDLE, w.DWORD, ctypes.c_int, P(pointer), P(w.DWORD)),
                (self.sessions.WTSFreeMemory, None, pointer)):
            function.restype, function.argtypes = answer, takes

    @staticmethod
    def check(done):
        if not done: raise ctypes.WinError(ctypes.get_last_error())
        return done

    @contextlib.contextmanager
    def opened(self, pid):
        handle = self.check(self.kernel.OpenProcess(0x1000, False, pid))       # PROCESS_QUERY_LIMITED_INFORMATION
        try: yield handle
        finally: self.kernel.CloseHandle(handle)

    def processes(self):
        """(process id, program name in small letters) of the client, the server and the Toolset."""
        snapshot = self.kernel.CreateToolhelp32Snapshot(2, 0); found = []
        self.check(snapshot not in (None, ctypes.c_void_p(-1).value))
        try:
            entry = self.Entry(); entry.size = ctypes.sizeof(entry); more = self.check(self.kernel.Process32FirstW(snapshot, ctypes.byref(entry)))
            while more:
                program = entry.file.lower()
                if program == CLIENT or program in STRANGERS: found.append((entry.pid, program))
                more = self.kernel.Process32NextW(snapshot, ctypes.byref(entry))
            if ctypes.get_last_error() not in (0, 18): self.check(False)      # 18: no more files
        finally: self.kernel.CloseHandle(snapshot)
        return found

    def owner(self, process):
        token = self.w.HANDLE(); self.check(self.security.OpenProcessToken(process, 8, ctypes.byref(token)))
        try:
            size = self.w.DWORD(); self.security.GetTokenInformation(token, 1, None, 0, ctypes.byref(size))
            told = ctypes.create_string_buffer(max(size.value, 1)); self.check(self.security.GetTokenInformation(token, 1, told, size, ctypes.byref(size)))
            return told
        finally: self.kernel.CloseHandle(token)

    def program_of(self, handle):
        size = self.w.DWORD(32768); text = ctypes.create_unicode_buffer(size.value)
        self.check(self.kernel.QueryFullProcessImageNameW(handle, 0, text, ctypes.byref(size))); return text.value

    def program(self, pid):
        """The name of a process's program in small letters, or None."""
        try:
            with self.opened(pid) as handle: return PureWindowsPath(self.program_of(handle)).name.lower()
        except OSError: return None

    def identity(self, pid):
        """(start time, program, whether our own user runs it)."""
        with self.opened(pid) as handle:
            born, *rest = (self.w.FILETIME() for _ in range(4)); self.check(self.kernel.GetProcessTimes(handle, ctypes.byref(born), *map(ctypes.byref, rest)))
            theirs, ours = self.owner(handle), self.owner(self.kernel.GetCurrentProcess())
            sid = lambda told: ctypes.c_void_p.from_buffer(told)       # TOKEN_USER begins with the pointer
            return (born.dwHighDateTime << 32) | born.dwLowDateTime, self.program_of(handle), bool(self.security.EqualSid(sid(theirs), sid(ours)))

    def arguments(self, pid):
        """A process's command line, split as Windows splits it."""
        size = self.w.ULONG(65536 + 64); told = ctypes.create_string_buffer(size.value)
        with self.opened(pid) as handle:
            status = self.nt.NtQueryInformationProcess(handle, 60, told, size, ctypes.byref(size))      # ProcessCommandLineInformation
        if status: raise OSError(f'its command line cannot be read (0x{status & 0xffffffff:08x})')
        length = ctypes.c_ushort.from_buffer(told).value; at = ctypes.c_void_p.from_buffer(told, ctypes.sizeof(ctypes.c_void_p)).value
        text = ctypes.wstring_at(at, length // 2) if length else ''
        count = ctypes.c_int(); found = self.shell.CommandLineToArgvW(text or ' ', ctypes.byref(count)); self.check(found)
        try: return [found[index] for index in range(count.value)]
        finally: self.kernel.LocalFree(found)

    def documents(self):
        text = ctypes.create_unicode_buffer(1024)
        return text.value if self.shell.SHGetFolderPathW(None, 5, None, 0, text) == 0 and text.value else None

    def free(self):
        class Memory(ctypes.Structure):
            _fields_ = [('size', self.w.DWORD), ('load', self.w.DWORD)] + [(part, ctypes.c_ulonglong) for part in ('total', 'free', 'page', 'commit', 'virtual', 'room', 'more')]
        told = Memory(); told.size = ctypes.sizeof(told); self.check(self.kernel.GlobalMemoryStatusEx(ctypes.byref(told)))
        return min(told.free, told.commit)

    def unlocked(self):
        """Whether this session is at the screen and not locked."""
        told, size = ctypes.c_void_p(), self.w.DWORD()
        if not self.sessions.WTSQuerySessionInformationW(None, 0xffffffff, 25, ctypes.byref(told), ctypes.byref(size)): return False
        try:
            if size.value < 20: return False
            level, _, _, state, flags = ctypes.cast(told, ctypes.POINTER(ctypes.c_long * 5)).contents
            return level == 1 and state == 0 and flags == 1
        finally: self.sessions.WTSFreeMemory(told)

    @contextlib.contextmanager
    def exact(self):
        """The screen's own pixels: a program that knows nothing of scaling is told others for some calls and not for all."""
        before = self.user.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
        try: yield
        finally:
            if before: self.user.SetThreadDpiAwarenessContext(before)

    def stack(self, until=None):
        """[(window, process id, rectangle)] of every titled window on show, front first; those before `until` where it is given."""
        found = []

        @self.Each
        def visit(handle, _):
            if handle == until: return False
            if self.user.IsWindowVisible(handle) and not self.user.IsIconic(handle) and self.user.GetWindowTextLengthW(handle):
                owner = self.w.DWORD(); self.user.GetWindowThreadProcessId(handle, ctypes.byref(owner)); found.append((handle, owner.value, self.drawn(handle)))
            return True
        with self.exact(): self.user.EnumWindows(visit, 0)
        return found

    def drawn(self, handle):
        """What is drawn of a window, without its see-through border; all of it where that is not told."""
        rect = self.w.RECT()
        if self.dwm.DwmGetWindowAttribute(handle, 9, ctypes.byref(rect), ctypes.sizeof(rect)): self.user.GetWindowRect(handle, ctypes.byref(rect))
        return rect.left, rect.top, rect.right, rect.bottom

    def above(self, handle): return [(owner, rect) for _, owner, rect in self.stack(handle)]

    def rects(self, pid): return [rect for _, owner, rect in self.stack() if owner == pid]

    def window(self, pid): return next((handle for handle, owner, _ in self.stack() if owner == pid), None)

    def outer(self, pid):
        """(window, rectangle) of a client with its border, as `move` counts it."""
        handle = self.window(pid); rect = self.w.RECT()
        if handle is None: return None
        with self.exact(): self.check(self.user.GetWindowRect(handle, ctypes.byref(rect)))
        return handle, (rect.left, rect.top, rect.right, rect.bottom)

    def picture(self, pid):
        """(window, rectangle) of a client's picture, without border and title."""
        handle = self.window(pid); inner, corner = self.w.RECT(), self.w.POINT()
        if handle is None: return None
        with self.exact(): self.check(self.user.GetClientRect(handle, ctypes.byref(inner))); self.check(self.user.ClientToScreen(handle, ctypes.byref(corner)))
        return handle, (corner.x, corner.y, corner.x + inner.right, corner.y + inner.bottom)

    def screens(self):
        """Every screen's free area, the main one first."""
        found = []; each = ctypes.WINFUNCTYPE(self.w.BOOL, self.w.HANDLE, self.w.HANDLE, ctypes.POINTER(self.w.RECT), self.w.LPARAM)

        class Info(ctypes.Structure):
            _fields_ = [('size', self.w.DWORD), ('all', self.w.RECT), ('work', self.w.RECT), ('flags', self.w.DWORD)]

        @each
        def visit(screen, *_):
            info = Info(); info.size = ctypes.sizeof(info)
            if self.user.GetMonitorInfoW(self.w.HANDLE(screen), ctypes.byref(info)):
                found.append((not info.flags & 1, (info.work.left, info.work.top, info.work.right, info.work.bottom)))
            return True
        with self.exact(): self.user.EnumDisplayMonitors(None, None, visit, 0)
        return [rect for _, rect in sorted(found)]

    def move(self, handle, left, top):
        """Move a window of ours: its size, its place in the stack and the focus stay as they are. The game is asked and
        not waited for: one that is loading would hold up the watch."""
        with self.exact(): self.user.SetWindowPos(handle, None, left, top, 0, 0, 0x0001 | 0x0004 | 0x0010 | 0x4000)   # NOSIZE, NOZORDER, NOACTIVATE, ASYNCWINDOWPOS


def main():
    native = Native(); clients, strangers = look(native); most = limit()
    for one in clients: print(f'client {one.pid}: {one.problem or one.folder}')
    for one in strangers: print(one)
    if not clients: print('No client runs.')
    wrong = (f'one runs already, and {LIMIT} is 1' if clients else None) if most == 1 else beside(native=native)
    print(f'Another may not start: {wrong}' if wrong else 'Another may start.')
    return int(bool(wrong))


if __name__ == '__main__': sys.exit(main())
