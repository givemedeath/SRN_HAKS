# Two game clients at once

Sessions share one PC, and two capture runs may go on at once (the user, 2027-01-01). A second client starts beside one that
can be told apart from it; a third never does. The code is `tools/armorkit/client_guard.py`; every tool that starts the game
through `tools/armorkit/client.py` follows it. Nothing needs setting. `SRN_CLIENT_LIMIT=1` in a window's environment keeps
that window's runs to starting alone.

A checkout from before this change still needs `SRN_CLIENT_LIMIT=2`, or merges `main`. Two
`wear` runs of 32 pictures each ran beside each other for 4 min 45 s on 2026-12-31 (see the test below). Three clients, a
full-length run, sound and frame rates beside another client have not been tried.

## What a session does

1. Start the game through `client.start`, never by hand or with `Start-Process`. Ask `client.busy()`, not `client.running()`.
2. Give every run a user folder of its own. Never use the one in Documents.
3. Look first where in doubt: `python -m tools.armorkit.client_guard` names each client and says whether another may start.
4. Never close, move, cover or type into a client you did not start, and never stop one by its name.
5. Take pictures with `client.grab` or `client.capture` only. Never take the whole screen.
6. Start an ordinary capture run without asking the user or another session, and don't wait for another's run to end: the
   tool refuses where a second would do harm. Keep off while somebody says they need the only game.
7. Where a run beside another fails or misses pictures, take only those again, and tell the user what went wrong.

## When a second client does not start

* A running client cannot be told apart: another user's, no readable command line, more than one user folder named, or an
  `nwn.ini` that leads out of its folder.
* The two would share a user folder, or one folder lies in the other.
* The user plays: a client runs on the folder in Documents. One that runs already stays open when the user starts theirs.
* Two run already.
* `nwserver.exe` or the Toolset runs. The Toolset is painted with real mouse clicks.
* An SR_NWN gate, build or lab server runs: one of its host slots is held (`%TEMP%\sr-host-slots`). A sitting there is one.
* Less than 6 GB of memory is free.
* The desktop is locked.
* No screen has room for the window beside the one on show, or the other client shows no window yet or is minimised.
* The other one must be alone: a `tilekit perf` run measures frame rates.

A waiting tool (`--wait`) goes on waiting through all of these.

These are looked at for a second client only. The first one starts as before, also while an SR_NWN gate or lab server runs. An
SR_NWN sitting needs the only client on the PC: start none while one is going on.

## What keeps two apart

* A start lock lets one session at a time look round and start. This also ends the case of two starting in the same second.
* A lock on the user folder, and one of two places. The system frees them when the session ends, so none is ever stale. Lock
  files lie in `%LOCALAPPDATA%\srn-clients` and are never deleted.
* The client's folder is read back from its process as soon as it starts.
* A watch looks round every two seconds. A shared folder closes our own client at once and says why; a client that cannot be
  told apart, or a look that fails, does so the third time in a row. It never closes another. A third client that somebody
  starts by hand is not stopped either.
* The first client's window is put in the top left corner of the main screen as soon as it shows, once, so that a second one
  has room beside it. The game opens in the middle by itself, and on a 3840 pixel screen that leaves room on neither side. A
  first client started with `SRN_CLIENT_LIMIT=1`, or from an older checkout, is not moved: a second one then waits for it, or for somebody to move it.
* Our window is moved clear of the other's, without taking the focus.
* A picture is thrown away when another game's window lies over ours before or after the grab, or came, went or moved
  during it. Ours is moved aside and, where the tool has time for it, the grab is made once more. If that fails too, `wear`
  and the three `itemkit` tools leave the picture out; the others end their run. This check is always on, with one client too.

## Each tool

| Tool | Beside another client |
|---|---|
| `armorkit` `fixture`, `poses`, `wear` | yes |
| `itemkit` `client_capture`, `review_session`, `moving_gun_fixture` | yes |
| `envkit` client checks, `prop_fixture` | yes; its window no longer goes on top where it would cover another game |
| `skykit`, `tilekit` `review` and `walk`, `pbr` probes | yes |
| `tilekit perf` | no, on purpose: it measures frame rates |
| `envkit` `toolset_paint` | no, on purpose: it clicks |
| `headbatch` `client_trial` | starts only alone; another may start beside it |
| `phenotypes` launchers and `run_derived_dwarf_client_test`, `robes` launcher | start only alone; another may start beside them |
| `heads` `Launch.ps1` | for a look by hand; refuses only a second game on its own folder |
| `phenotypes` `native_compile` | runs the game without a window for a moment, on a folder of its own; it counts as a client |

No tool here records sound.

## The test on the PC

Run on 2026-12-31 with the code of PR 340, on one 3840 x 2160 screen: `wear` of outfit 3010 (A) and of 6020 (B), four bodies,
32 pictures each, 10 seconds a picture.

* No picture showed the other game, none was missed, both runs closed their own game only, and each log held its own lines.
* Typing in another program went on while B opened, and A kept its pace.
* B's window was dragged over A's twice: A moved aside within about a second.
* At least 11.6 GB of memory stayed free. A held the network ports 5121 and 64413, B held 65382; neither log named a port error.
* A opened in the middle of the screen and was moved to the corner by hand, or B would have had no room. A's first two
  pictures, taken before B was started, showed the loading screen and bare ground: the shots were counted from the player's
  entry, and the server stood still while the area loaded. Both are mended since: the window goes to the corner by itself,
  and the fixtures of `armorkit`, `envkit` and `tilekit` count from when the player stands in the loaded area
  (`client_fixture.ready_script`). The `itemkit` ones always did, but gave up after 10 seconds; they now wait two minutes.
  `skykit`'s still count from the entry.
