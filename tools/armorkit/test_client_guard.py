"""Who runs, whether one more client may start beside them, and what keeps two apart. The rules are tried on a stand-in for
Windows; on Windows itself a stand-in game, a copy of Python under the game's name, is looked at for real."""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from . import client, client_guard as guard

ROOT = Path(__file__).resolve().parents[2]
GB = 1024 ** 3
SCREEN = (0, 0, 3840, 2100)


class FakeNative:
    """`clients`: {process id: [start time, program, ours, command line]}; `windows`: [(window, process id, rectangle)], front first."""

    def __init__(self, clients=(), *, documents=None, strangers=(), windows=(), screens=(SCREEN,), free=32 * GB, unlocked=True):
        self.clients = {pid: list(row) for pid, row in dict(clients).items()}; self.home = documents; self.strangers = list(strangers)
        self.windows, self.areas, self.memory, self.open = list(windows), list(screens), free, unlocked; self.read = []; self.moved = []

    def processes(self): return [(pid, guard.CLIENT) for pid in self.clients] + [(900 + at, name) for at, name in enumerate(self.strangers)]
    def documents(self): return self.home

    def identity(self, pid):
        if pid not in self.clients: raise OSError('gone')
        return tuple(self.clients[pid][:3])

    def arguments(self, pid):
        self.read.append(pid); told = self.clients[pid][3]
        if isinstance(told, Exception): raise told
        return ['nwmain.exe', *told]

    def program(self, pid): return guard.CLIENT if pid in self.clients else 'explorer.exe'
    def free(self): return self.memory
    def unlocked(self): return self.open
    def screens(self): return self.areas
    def stack(self): return self.windows
    def rects(self, pid): return [rect for _, owner, rect in self.windows if owner == pid]
    def outer(self, pid): return next(((handle, rect) for handle, owner, rect in self.windows if owner == pid), None)
    picture = outer

    def above(self, handle):
        found = []
        for one, owner, rect in self.windows:
            if one == handle: break
            found.append((owner, rect))
        return found

    def move(self, handle, left, top): self.moved.append((handle, left, top))


def game(folder, born=1, program='C:\\Games\\NWN\\bin\\win32\\nwmain.exe', ours=True):
    return [born, program, ours, ['-userdirectory', str(folder), '+TestNewModule', 'm']]


class Process:
    """A stand-in for our own client's Popen."""
    def __init__(self, pid=1): self.pid, self.code, self.kills = pid, None, 0
    def poll(self): return self.code
    def kill(self): self.kills += 1; self.code = 1
    def wait(self, timeout=None): return self.code


class Folders(unittest.TestCase):
    def setUp(self):
        kept = tempfile.TemporaryDirectory(); self.addCleanup(kept.cleanup); self.root = Path(kept.name)
        self.a, self.b = self.root / 'a', self.root / 'b'; self.a.mkdir(); self.b.mkdir()
        change = mock.patch.dict(os.environ, {guard.FOLDER: str(self.root / 'locks'), guard.GATES: str(self.root / 'gates')})
        change.start(); self.addCleanup(change.stop); os.environ.pop(guard.LIMIT, None)


class LimitTests(unittest.TestCase):
    def test_two_clients_unless_one_is_asked_for_and_never_three(self):
        with mock.patch.dict(os.environ): os.environ.pop(guard.LIMIT, None); self.assertEqual(guard.limit(), 2)
        for text, most in (('', 2), ('1', 1), ('2', 2), (' 2 ', 2)):
            with mock.patch.dict(os.environ, {guard.LIMIT: text}): self.assertEqual(guard.limit(), most)
        for text in ('3', '0', 'two', '2.0'):
            with mock.patch.dict(os.environ, {guard.LIMIT: text}), self.assertRaisesRegex(ValueError, 'only 1 and 2'): guard.limit()


class NameTests(Folders):
    def seen(self, row, **more):
        clients, _ = guard.look(FakeNative({7: row}, **more)); return clients[0]

    def test_a_client_is_named_by_the_folder_on_its_command_line(self):
        self.assertEqual((self.seen(game(self.a)).folder, self.seen(game(self.a)).problem), (self.a, None))
        upper = game(self.a); upper[3][0] = '-userDirectory'; self.assertEqual(self.seen(upper).folder, self.a)

    def test_what_cannot_be_told_is_a_problem_and_not_a_guess(self):
        twice = game(self.a); twice[3] += ['-userdirectory', str(self.b)]
        for row, words in ((twice, 'more than one user folder'), ([1, 'C:\\nwmain.exe', True, ['-userdirectory']], 'not a full path'),
                           ([1, 'C:\\nwmain.exe', True, ['-userdirectory', 'here']], 'not a full path'), (game(self.a, ours=False), 'another user'),
                           (game(self.a, program='C:\\else.exe'), 'not the game'), ([1, 'C:\\nwmain.exe', True, OSError('refused')], 'refused'),
                           ([1, 'C:\\nwmain.exe', True, []], 'default one, and that is not known')):
            with self.subTest(words): self.assertIn(words, self.seen(row).problem)

    def test_a_client_on_the_default_folder_is_named_only_where_its_own_settings_say_so(self):
        plain, home = [1, 'C:\\nwmain.exe', True, []], self.root / 'Neverwinter Nights'; home.mkdir()
        self.assertIn('no nwn.ini', self.seen(plain, documents=self.root).problem)
        (home / 'nwn.ini').write_text('[Alias]\nHAK=x\n'); self.assertIn('names no HD0', self.seen(plain, documents=self.root).problem)
        (home / 'nwn.ini').write_text(f'[Alias]\nHD0={home}\nHAK={home / "hak"}\n[Game Options]\nX=..\n')
        self.assertEqual((self.seen(plain, documents=self.root).folder, self.seen(plain, documents=self.root).problem), (home, None))

    def test_a_folder_whose_settings_lead_elsewhere_is_a_problem(self):
        for text, words in ((f'HAK={self.b}', 'HAK in its nwn.ini lies outside'), ('LOGS=logs', 'LOGS in its nwn.ini is not a full path')):
            (self.a / 'nwn.ini').write_text(f'[Alias]\nHD0={self.a}\n{text}\n')
            self.assertIn(words, self.seen(game(self.a)).problem)

    def test_a_command_line_is_read_once_for_each_process_and_again_when_its_number_is_used_again(self):
        native, known = FakeNative({7: game(self.a)}), {}
        for _ in range(3): guard.look(native, known)
        self.assertEqual(native.read, [7])
        native.clients[7] = game(self.b, born=2); clients, _ = guard.look(native, known)
        self.assertEqual((native.read, clients[0].folder, len(known)), ([7, 7], self.b, 1))
        native.clients.clear(); guard.look(native, known); self.assertEqual(known, {})

    def test_a_process_that_changes_while_it_is_read_is_a_problem(self):
        native = FakeNative({7: game(self.a)}); read = native.arguments
        def swapped(pid): told = read(pid); native.clients[7][0] = 5; return told
        native.arguments = swapped; self.assertIn('while it was looked at', guard.look(native)[0][0].problem)

    def test_nothing_of_a_command_line_is_kept(self):
        row = game(self.a); row[3] += ['+password', 'secret']
        self.assertNotIn('secret', repr(self.seen(row)))

    def test_a_listing_that_fails_is_not_read_as_none(self):
        native = FakeNative(); native.processes = mock.Mock(side_effect=OSError('no snapshot'))
        with self.assertRaises(OSError): guard.look(native)


class RuleTests(Folders):
    def one(self, folder=None, **more): return guard.Seen(7, 1, 'nwmain.exe', folder or self.a, **more)

    def test_none_starts_beside_the_game_the_user_plays_themself(self):
        home = self.root / 'Neverwinter Nights'; home.mkdir(); (home / 'nwn.ini').write_text(f'[Alias]\nHD0={home}\n')
        for told in ([], ['-userdirectory', str(home)]):
            native = FakeNative({7: [1, 'C:\\nwmain.exe', True, told]}, documents=self.root); clients, _ = guard.look(native)
            with self.subTest(told):
                self.assertIsNone(clients[0].problem)
                self.assertIn("the user's own game", guard.problem(clients, folder=self.b))
                self.assertIsNone(guard.clash(clients, self.b))       # one that runs already is not closed when the user starts theirs

    def test_a_second_client_starts_beside_a_named_one_on_another_folder(self):
        self.assertIsNone(guard.problem([self.one()], folder=self.b, free=6 * GB))
        self.assertIsNone(guard.problem([], ['nwserver.exe'], self.a, free=0, busy=['heavy-0'], unlocked=False))   # the first client is as it was

    def test_each_reason_not_to(self):
        named = [self.one()]
        for words, wrong in (('cannot be told apart: why', guard.problem([self.one(problem='why')], folder=self.b)),
                             ('never tried', guard.problem([self.one(), self.one(self.root / 'c')], folder=self.b)),
                             ('share a user folder', guard.problem(named, folder=self.a)), ('nwserver.exe runs', guard.problem(named, ['nwserver.exe'], self.b)),
                             ('locked', guard.problem(named, folder=self.b, unlocked=False)), ('heavy-1', guard.problem(named, folder=self.b, busy=['heavy-1'])),
                             ('0.8 GB of memory is free', guard.problem(named, folder=self.b, free=int(.8 * GB))), ('no screen', guard.problem(named, folder=self.b, fits=False))):
            with self.subTest(words): self.assertIn(words, wrong or '')

    def test_folders_overlap_when_one_lies_in_the_other_or_is_reached_by_another_name(self):
        self.assertTrue(guard.overlap(self.a, self.a / 'deep' / 'er') and guard.overlap(self.a / 'deep', self.a) and guard.overlap(self.a, self.b / '..' / 'a'))
        self.assertFalse(guard.overlap(self.a, self.root / 'ab'))
        link = self.root / 'link'
        try: link.symlink_to(self.a, target_is_directory=True)
        except OSError: return        # Windows without the right to make one
        self.assertTrue(guard.overlap(link, self.a))

    def test_only_sr_nwn_s_own_slots_count_as_a_gate(self):
        folder = self.root / 'gates'; self.assertEqual(guard.gates(), []); folder.mkdir()
        for name in ('heavy-0.lock', 'lane-2.lock', 'c7-0.lock', 'mutant-wait-3.ticket', 'heavy-x.lock'): (folder / name).touch()
        self.assertEqual(guard.gates(held=lambda path: 'lane' not in path.name), ['c7-0', 'heavy-0']); self.assertEqual(guard.gates(), [])

    def test_this_pc_is_judged_on_the_window_s_size_too(self):
        native = FakeNative({7: game(self.a)}, windows=[(70, 7, (0, 0, 1616, 939))], screens=[(0, 0, 2560, 1400)])
        self.assertIn('no screen', guard.beside(self.b, (1600, 900), native=native)); self.assertIsNone(guard.beside(self.b, (800, 400), native=native))
        native.areas.append((2560, 0, 5120, 1400)); self.assertIsNone(guard.beside(self.b, (1600, 900), native=native))
        native.windows.clear(); self.assertIn('shows none yet', guard.beside(self.b, (800, 400), native=native))        # it may open anywhere
        self.assertIsNone(guard.beside(self.b, (9999, 9999), native=FakeNative(free=0)))      # nothing runs: nothing to keep apart


class LockTests(Folders):
    def test_a_lock_is_held_by_one_and_freed_by_its_holder_s_end(self):
        code = 'import sys; from tools.armorkit.client_guard import Lock; one = Lock("x"); print(one.take(), flush=True); sys.stdin.read()'
        other = subprocess.Popen([sys.executable, '-B', '-c', code], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            self.assertEqual(other.stdout.readline().strip(), 'True'); ours = guard.Lock('x'); self.assertFalse(ours.take())
            self.assertIn(f'"pid": {other.pid}', ours.path.read_text())             # who holds it can be read
            other.kill(); other.wait(10)
            deadline = time.monotonic() + 10
            while not ours.take(): self.assertLess(time.monotonic(), deadline); time.sleep(.05)
            self.assertIn(ours.nonce, ours.path.read_text()); ours.drop(); self.assertTrue(ours.path.is_file()); self.assertEqual(ours.path.read_text(), '')
        finally: other.kill(); other.wait(10); other.stdin.close(); other.stdout.close()

    def test_two_places_and_one_folder_each_and_one_that_must_be_alone(self):
        first, second = guard.Lease(self.a), guard.Lease(self.b)
        with self.assertRaisesRegex(ValueError, 'already running: both places'): guard.Lease(self.root / 'c')
        second.drop()
        with self.assertRaisesRegex(ValueError, 'already running: another session uses'): guard.Lease(self.a)
        with self.assertRaisesRegex(ValueError, 'must run alone'): guard.Lease(self.b, alone=True)
        guard.Lease(self.b).drop(); first.drop()         # a refused one kept nothing
        alone = guard.Lease(self.b, alone=True)
        with self.assertRaisesRegex(ValueError, 'must run alone'): guard.Lease(self.a)
        alone.drop(); guard.Lease(self.a).drop()

    def test_a_start_is_let_in_one_at_a_time_and_a_failed_one_leaves_nothing(self):
        held = guard.Lock('start'); self.assertTrue(held.take())
        with self.assertRaisesRegex(ValueError, 'start lock'), guard.starting(wait=0): pass
        held.drop()
        with self.assertRaises(KeyError), guard.admitted(self.a, (1, 1), lambda: [], native=FakeNative()): raise KeyError
        with mock.patch.dict(os.environ, {guard.LIMIT: '1'}), self.assertRaisesRegex(ValueError, 'already running; it is not ours'), guard.admitted(self.a, (1, 1), lambda: [5]): pass
        with guard.admitted(self.a, (1, 1), lambda: [], native=FakeNative()) as lease: pass
        lease.drop()

    def test_two_are_let_in_only_where_the_limit_says_so(self):
        native = FakeNative({7: game(self.a)}, windows=[(70, 7, (0, 0, 9, 9))])
        with mock.patch.dict(os.environ, {guard.LIMIT: '2'}):
            with guard.admitted(self.b, (1, 1), lambda: [7], native=native) as lease: pass
            lease.drop()
            with self.assertRaisesRegex(ValueError, 'already running; two clients would share'), guard.admitted(self.a, (1, 1), lambda: [7], native=native): pass
            with self.assertRaisesRegex(ValueError, 'already running; it is not ours'), guard.admitted(self.b, (1, 1), lambda: [7], alone=True, native=native): pass


class WatchTests(Folders):
    def watch(self, native, pid=1, looks=1):
        process = Process(pid); watch = guard.Watch(process, self.a, native=native)
        with contextlib.redirect_stderr(io.StringIO()) as said:
            for _ in range(looks): watch.look_once()
        return watch, process, said.getvalue()

    def test_a_named_neighbour_ends_nothing(self):
        watch, process, said = self.watch(FakeNative({1: game(self.a), 2: game(self.b)})); self.assertEqual((watch.problem, process.kills, said), (None, 0, ''))

    def test_what_ends_our_own_client_and_no_other(self):
        failing = FakeNative({1: game(self.a)}); failing.processes = mock.Mock(side_effect=OSError('no snapshot'))
        for words, native, looks in (('cannot be told apart', FakeNative({1: game(self.a), 2: game(self.b, ours=False)}), 3), ('share a user folder', FakeNative({1: game(self.a), 2: game(self.a)}), 1),
                                     ('not among those', FakeNative({2: game(self.b)}), 3), ('another user folder', FakeNative({1: game(self.b)}), 1), ('no snapshot', failing, 3)):
            with self.subTest(words):
                if looks > 1: self.assertEqual(self.watch(native, looks=looks - 1)[1].kills, 0)     # one that closes blurs a look or two
                watch, process, said = self.watch(native, looks=looks); self.assertIn(words, watch.problem); self.assertIn(words, said); self.assertEqual(process.kills, 1)

    def test_a_neighbour_that_closes_while_it_is_looked_at_is_no_client(self):
        native = FakeNative({1: game(self.a), 2: game(self.b)}); read = native.identity
        def closing(pid): native.clients.pop(2, None); return read(pid)
        native.identity = closing; self.assertEqual([one.pid for one in guard.look(native)[0]], [1])

    def test_looks_that_tell_nothing_count_only_in_a_row(self):
        native = FakeNative({1: game(self.a)}); listed = native.processes; process = Process(); watch = guard.Watch(process, self.a, native=native)
        for fails in (True, True, False, True, True):
            native.processes = mock.Mock(side_effect=OSError('no snapshot')) if fails else listed; self.assertIsNone(watch.look_once())
        self.assertEqual(process.kills, 0)

    def test_a_window_made_anew_while_ours_is_moved_ends_nothing(self):
        native = FakeNative({1: game(self.a), 2: game(self.b)}, windows=[(20, 2, (0, 0, 9, 9))]); native.outer = mock.Mock(side_effect=OSError('no such window'))
        _, process, _ = self.watch(native, looks=5); self.assertEqual(process.kills, 0)

    def test_a_client_that_has_closed_is_no_problem(self):
        process = Process(); process.code = 0; watch = guard.Watch(process, self.a, native=FakeNative()); self.assertIsNone(watch.look_once()); self.assertEqual(process.kills, 0)

    def test_our_window_is_moved_clear_and_only_ours(self):
        two = {1: game(self.a), 2: game(self.b)}
        native = FakeNative(two, windows=[(10, 1, (100, 100, 1716, 1039)), (20, 2, (0, 0, 1616, 939))]); self.watch(native); self.assertEqual(native.moved, [(10, 1616, 0)])
        native = FakeNative(two, windows=[(10, 1, (1616, 0, 3232, 939)), (20, 2, (0, 0, 1616, 939))]); self.watch(native); self.assertEqual(native.moved, [])
        native = FakeNative(two, windows=[(10, 1, (0, 0, 3000, 2000)), (20, 2, (0, 0, 1616, 939))]); self.watch(native); self.assertEqual(native.moved, [])   # no room: it stays

    def test_the_first_game_opens_in_a_corner_so_that_a_second_has_room(self):
        centred = (1112, 592, 2728, 1531)        # where the game opens by itself on a 3840 x 2160 screen (2026-12-31)
        native = FakeNative({1: game(self.a)}, windows=[(10, 1, centred)]); process = Process(); watch = guard.Watch(process, self.a, native=native)
        first = [guard.Seen(1, folder=self.a)]; self.assertFalse(guard.fits((1600, 900), first, native))
        watch.look_once(); self.assertEqual(native.moved, [(10, 0, 0)])
        native.windows = [(10, 1, (0, 0, 1616, 939))]; self.assertTrue(guard.fits((1600, 900), first, native))
        native.windows = [(10, 1, centred)]; watch.look_once(); self.assertEqual(len(native.moved), 1)      # somebody moved it back: it is theirs to place
        native.windows = [(11, 1, centred)]; watch.look_once(); self.assertEqual(native.moved[1:], [(11, 0, 0)])        # the game made its window anew
        self.assertEqual((watch.problem, process.kills), (None, 0))

    def test_a_window_that_shows_late_or_fits_nowhere_ends_nothing(self):
        native = FakeNative({1: game(self.a)}); process = Process(); watch = guard.Watch(process, self.a, native=native)
        watch.look_once(); self.assertEqual(native.moved, [])
        native.windows = [(10, 1, (50, 50, 1666, 989))]; watch.look_once(); self.assertEqual(native.moved, [(10, 0, 0)])
        native = FakeNative({1: game(self.a)}, windows=[(10, 1, (-8, -8, 3848, 2160))]); self.watch(native); self.assertEqual(native.moved, [])
        native = FakeNative({1: game(self.a)}, windows=[(10, 1, (0, 0, 1616, 939))]); self.watch(native); self.assertEqual(native.moved, [])      # there already

    def test_a_first_move_that_fails_is_made_at_the_next_look(self):
        native = FakeNative({1: game(self.a)}, windows=[(10, 1, (1112, 592, 2728, 1531))]); move = native.move; watch = guard.Watch(Process(), self.a, native=native)
        native.move = mock.Mock(side_effect=OSError('no such window')); self.assertIsNone(watch.look_once())
        native.move = move; watch.look_once(); self.assertEqual(native.moved, [(10, 0, 0)])

    def test_it_runs_until_it_is_ended(self):
        native = FakeNative({1: game(self.a)}); process = Process(); watch = guard.Watch(process, self.a, native=native, every=.01); watch.start(); watch.end(); self.assertFalse(watch.is_alive())
        watch = guard.Watch(process, self.a, native=native, every=.01); watch.start(); native.clients[3] = game(self.a)
        with contextlib.redirect_stderr(io.StringIO()): watch.join(10)
        self.assertEqual(process.kills, 1)


class WindowTests(unittest.TestCase):
    def test_room_beside_is_found_on_any_screen(self):
        self.assertEqual(guard.room((1616, 939), [(0, 0, 1616, 939)], [SCREEN]), (1616, 0))
        self.assertEqual(guard.room((1616, 939), [(200, 0, 1816, 939)], [(0, 0, 1920, 2000)]), (0, 939))
        self.assertIsNone(guard.room((1616, 939), [(0, 0, 1616, 939)], [(0, 0, 2560, 1400)]))
        self.assertEqual(guard.room((1616, 939), [(0, 0, 1616, 939)], [(0, 0, 2560, 1400), (-1920, 0, 0, 1040)]), (-1920, 0))
        self.assertEqual(guard.room((10, 10), [], [SCREEN]), (0, 0))

    def test_only_a_game_that_lies_over_the_picture_counts(self):
        ours, clients = (10, 1, (0, 0, 100, 100)), {1: game('/a'), 2: game('/b')}
        covered = lambda *windows: guard.covered(1, FakeNative(clients, windows=windows))
        self.assertEqual(covered((20, 2, (50, 50, 200, 200)), ours), 2)
        self.assertIsNone(covered(ours, (20, 2, (50, 50, 200, 200))))           # it lies behind
        self.assertIsNone(covered((20, 2, (100, 0, 200, 100)), ours))           # it touches the edge
        self.assertIsNone(covered((30, 3, (0, 0, 100, 100)), ours))             # no game: envkit judges those itself
        self.assertIsNone(guard.covered(5, FakeNative(clients)))                # no window
        view = lambda *windows: guard.view(1, FakeNative(clients, windows=windows))
        self.assertIsNone(view(ours, (30, 3, (0, 0, 9, 9)))); self.assertNotEqual(view(ours, (20, 2, (500, 0, 600, 100))), view(ours, (20, 2, (501, 0, 601, 100))))
        touches = lambda *windows: guard.touches(1, FakeNative(clients, windows=windows))
        self.assertTrue(touches(ours, (20, 2, (50, 50, 200, 200)))); self.assertFalse(touches(ours, (20, 2, (100, 0, 200, 100))) or touches(ours, (30, 3, (0, 0, 9, 9))) or touches())


class ClientTests(Folders):
    """armorkit's `client`, which every capture tool starts the game with, asks the guard."""

    def test_the_client_starts_only_while_it_is_let_in_and_holds_its_place_until_it_stops(self):
        started = Process(4)
        with mock.patch.dict(os.environ, {guard.LIMIT: '1'}), mock.patch.object(client.sys, 'platform', 'win32'), mock.patch.object(client, 'running', return_value=[]), \
                mock.patch.object(client, 'Popen', return_value=started):
            self.assertIs(client.start('game', self.a, 'm'), started)
            self.assertFalse(guard.Lock('folder-x').path.exists()); self.assertEqual(client.ours(), [4])
            with self.assertRaisesRegex(ValueError, 'another session uses'): client.start('game', self.a, 'm')
            started.code = 0; client.release(started); self.assertEqual(client.ours(), []); guard.Lease(self.a).drop()
            with mock.patch.object(client, 'Popen', side_effect=OSError('no game')), self.assertRaises(OSError): client.start('game', self.a, 'm')
            guard.Lease(self.a).drop()

    def test_a_start_that_did_not_take_its_folder_is_closed(self):
        native = FakeNative({7: game(self.b), 4: game(self.root / 'c')}, windows=[(70, 7, (0, 0, 9, 9))]); started = Process(4)
        with mock.patch.dict(os.environ, {guard.LIMIT: '2'}), mock.patch.object(client.sys, 'platform', 'win32'), mock.patch.object(guard, 'Native', return_value=native), \
                mock.patch.object(client, 'Popen', return_value=started), contextlib.redirect_stderr(io.StringIO()):
            other = native.clients.pop(4); client.Popen.side_effect = lambda *_, **__: native.clients.update({4: other}) or started
            with self.assertRaisesRegex(ValueError, 'another user folder'): client.start('game', self.a, 'm')
        self.assertEqual(started.kills, 1); guard.Lease(self.a).drop()

    def test_a_picture_another_game_lies_over_is_refused_as_a_grab_that_failed(self):
        image = mock.Mock(); grabber = mock.Mock(grab=mock.Mock(return_value=image)); pil = mock.MagicMock(ImageGrab=grabber)
        with mock.patch.dict(sys.modules, {'PIL': pil}), mock.patch.object(client, 'window', return_value=5):
            for answers, views, words in (([None, None], [1, 1], None), ([9] * 4, [], 'lies over'), ([9, None, None], [1, 1], None), ([None, 9, None, None], [1, 1, 1], None),
                                          ([None, 9, None, 9], [1, 1], 'came, went or moved'), ([None] * 4, [None, 2, 2, 3], 'came, went or moved'), ([None] * 4, [None, 2, 2, 2], None)):
                with self.subTest(answers=answers, views=views), mock.patch.object(guard, 'covered', side_effect=answers), mock.patch.object(guard, 'view', side_effect=views), \
                        mock.patch.object(client.time, 'sleep'):
                    if words is None: self.assertIs(client.grab(1), image); continue
                    with self.assertRaisesRegex(OSError, words): client.grab(1)
        with mock.patch.dict(sys.modules, {'PIL': pil}), mock.patch.object(client, 'window', side_effect=[5, 6]), mock.patch.object(guard, 'covered', return_value=None), \
                mock.patch.object(guard, 'view', return_value=None), self.assertRaisesRegex(OSError, 'changed'): client.grab(1)

    def test_a_wait_ends_when_there_is_a_place_not_when_nobody_runs(self):
        with mock.patch.object(client, 'running', return_value=[7]):
            with mock.patch.dict(os.environ, {guard.LIMIT: '1'}): self.assertIn('not ours', client.busy())
            with mock.patch.object(guard, 'beside', side_effect=['0.8 GB', None, None]), mock.patch.object(client.time, 'sleep'): client.wait_free(10)
            with mock.patch.dict(os.environ, {guard.LIMIT: '2'}), mock.patch.object(guard, 'beside', return_value='0.8 GB'), self.assertRaisesRegex(ValueError, '0.8 GB'): client.wait_free(0)

    def test_a_wait_goes_on_while_one_that_must_be_alone_holds_the_places(self):
        with mock.patch.dict(os.environ, {guard.LIMIT: '2'}), mock.patch.object(guard, 'beside', return_value=None) as beside:
            alone = guard.Lease(self.a, alone=True); self.assertIn('must be alone', client.busy()); alone.drop(); self.assertIsNone(client.busy())
            self.assertEqual(beside.call_args.args, (None, client.SIZE))        # room is asked for even where a tool names no size
            guard.Lease(self.a).drop()                                          # the question kept nothing

    def test_a_covered_client_is_moved_aside_before_its_picture_is_given_up(self):
        lease = mock.Mock()
        with mock.patch.dict(client.LEASES, {1: lease}), mock.patch.object(guard, 'covered', side_effect=[9, None]), mock.patch.object(client.time, 'sleep'): client.clear(1)
        lease.watch.aside.assert_called_once_with()

    def test_a_game_that_nobody_would_hold_does_not_run_on(self):
        started = Process(4)
        with mock.patch.dict(os.environ, {guard.LIMIT: '2'}), mock.patch.object(client.sys, 'platform', 'win32'), mock.patch.object(guard, 'beside', return_value=None), \
                mock.patch.object(client, 'Popen', return_value=started), mock.patch.object(guard, 'Watch', side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            client.start('game', self.a, 'm')
        self.assertEqual((started.kills, client.ours()), (1, [])); guard.Lease(self.a).drop()

    def test_no_tool_asks_only_whether_a_client_runs(self):
        """A tool that refuses on `client.running()` refuses the second client too; `client.busy()` is the question."""
        asking = [path.relative_to(ROOT).as_posix() for path in (ROOT / 'tools').rglob('*.py') if not path.name.startswith('test_') and path.parent.name != 'armorkit'
                  and any(words in path.read_text(encoding='utf-8', errors='replace') for words in ('client.running()', 'running=client.running'))]
        self.assertEqual(sorted(asking), ['tools/itemkit/moving_gun_fixture.py',     # it looks once more after its own start
                                          'tools/tilekit/perf.py'])                  # frame rates are measured alone


@unittest.skipUnless(sys.platform == 'win32', 'Windows only')
class WindowsTests(Folders):
    """A copy of this Python under the game's name, with the game's arguments."""
    WINDOW = ('import sys, tkinter; root = tkinter.Tk(); root.title("game"); root.geometry(sys.argv[1]); root.update(); print("up", flush=True); root.mainloop()')

    def setUp(self):
        super().setUp(); base = Path(sys.base_prefix); self.exe = self.root / 'bin' / 'nwmain.exe'; self.exe.parent.mkdir(); shutil.copyfile(sys._base_executable, self.exe)
        self.env = {**os.environ, 'PYTHONHOME': str(base), 'PATH': str(base) + os.pathsep + os.environ['PATH']}

    def game(self, *arguments, code='import sys; print("up", flush=True); sys.stdin.read()', first=()):
        process = subprocess.Popen([str(self.exe), '-c', code, *first, *arguments], env=self.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        def close(): process.kill(); process.wait(10); process.stdin.close(); process.stdout.close()
        self.addCleanup(close); self.assertEqual(process.stdout.readline().strip(), 'up')
        return process

    def test_the_stand_in_is_seen_named_and_told_from_another(self):
        spaced = self.root / 'my game'; spaced.mkdir(); one, two = self.game('-userdirectory', str(spaced), '+TestNewModule', 'm'), self.game('-userdirectory', 'near')
        clients = {row.pid: row for row in guard.look()[0]}
        self.assertEqual((clients[one.pid].folder, clients[one.pid].problem), (spaced, None)); self.assertIn('not a full path', clients[two.pid].problem)
        self.assertTrue(os.path.samefile(clients[one.pid].program, self.exe)); self.assertNotEqual(clients[one.pid].born, 0)
        self.assertIn(one.pid, client.running()); one.kill(); one.wait(10)
        self.assertNotIn(one.pid, {row.pid for row in guard.look()[0]})

    def test_the_system_answers(self):
        native = guard.Native(); self.assertGreater(native.free(), 0); self.assertTrue(native.screens()); self.assertTrue(Path(native.documents()).is_absolute())
        self.assertIn(native.unlocked(), (True, False)); self.assertEqual(native.program(os.getpid()), Path(sys._base_executable).name.lower())
        born, _, ours = native.identity(os.getpid()); self.assertTrue(born and ours); self.assertEqual(native.arguments(os.getpid())[1:], sys.orig_argv[1:])
        with self.assertRaises(OSError): native.identity(4_000_000_001)

    def test_a_slot_of_sr_nwn_held_by_powershell_is_seen(self):
        folder = self.root / 'gates'; folder.mkdir(); path = folder / 'heavy-0.lock'
        script = f"$f = New-Object System.IO.FileStream('{path}', 'OpenOrCreate', 'ReadWrite', 'None'); 'held'; [Console]::In.ReadLine() | Out-Null; $f.Dispose(); 'free'; [Console]::In.ReadLine() | Out-Null"
        shell = subprocess.Popen(['powershell', '-NoProfile', '-Command', script], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            self.assertEqual(shell.stdout.readline().strip(), 'held'); self.assertEqual(guard.gates(), ['heavy-0'])
            shell.stdin.write('\n'); shell.stdin.flush(); self.assertEqual(shell.stdout.readline().strip(), 'free'); self.assertEqual(guard.gates(), [])
        finally: shell.kill(); shell.wait(10); shell.stdin.close(); shell.stdout.close()

    def test_windows_are_told_apart_moved_and_found_covered(self):
        first = self.game('-userdirectory', str(self.a), code=self.WINDOW, first=['300x200+100+100']); second = self.game('-userdirectory', str(self.b), code=self.WINDOW, first=['300x200+150+150'])
        native = guard.Native(); one, two = native.outer(first.pid), native.outer(second.pid); self.assertTrue(one and two, 'no window came up')
        self.assertTrue(guard.crosses(one[1], two[1]))
        pids = (first.pid, second.pid); over = [guard.covered(pid) for pid in pids]
        self.assertIn(over, ([second.pid, None], [None, first.pid]))         # one lies over the other, whichever came to the front
        watch = guard.Watch(second, self.b); self.assertIsNone(watch.look_once()); time.sleep(.5)
        self.assertEqual([guard.covered(pid) for pid in pids], [None, None]); self.assertEqual(native.outer(first.pid), one)     # ours moved, the other did not
        self.assertEqual([side - corner for side, corner in zip(native.outer(second.pid)[1][2:], native.outer(second.pid)[1][:2])], [side - corner for side, corner in zip(two[1][2:], two[1][:2])])


if __name__ == '__main__':
    unittest.main()
