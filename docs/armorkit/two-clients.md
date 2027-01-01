# Two game clients at once

Sessions share one PC. By default a capture tool still starts the game only while no other client runs. With

    SRN_CLIENT_LIMIT=2

in the environment, a second client may start beside one that can be told apart from it. The code is
`tools/armorkit/client_guard.py`; every tool that starts the game through `tools/armorkit/client.py` follows it.

**Not yet tried on the PC with this code.** The switch stays off until the test below has passed there. An earlier recorder,
which is not in this repository, ran beside another client for 76 seconds on 2026-12-31. A whole run beside another, three
clients, and how the game behaves when it is not in front have not been tried by either.

## What a session does

1. Start the game through `client.start`, never by hand or with `Start-Process`. Ask `client.busy()`, not `client.running()`.
2. Give every run a user folder of its own. Never use the one in Documents.
3. Look first where in doubt: `python -m tools.armorkit.client_guard` names each client and says whether another may start.
4. Never close, move, cover or type into a client you did not start, and never stop one by its name.
5. Take pictures with `client.grab` or `client.capture` only. Never take the whole screen.
6. Ask the user before a run beside another client, as for any run on their PC.

## When a second client does not start

* A running client cannot be told apart: another user's, no readable command line, more than one user folder named, or an
  `nwn.ini` that leads out of its folder.
* The two would share a user folder, or one folder lies in the other.
* Two run already.
* `nwserver.exe` or the Toolset runs. The Toolset is painted with real mouse clicks.
* An SR_NWN gate, build or lab server runs: one of its host slots is held (`%TEMP%\sr-host-slots`). A sitting there is one.
* Less than 6 GB of memory is free.
* The desktop is locked.
* No screen has room for the window beside the one on show, or the other client shows no window yet or is minimised.
* The other one must be alone: a `tilekit perf` run measures frame rates.

A waiting tool (`--wait`) goes on waiting through all of these.

These are looked at for a second client only. The first one starts as before, also while an SR_NWN gate or lab server runs, so ask
the user before a run beside one. An SR_NWN sitting needs the only client on the PC: start none while one is going on.

## What keeps two apart

* A start lock lets one session at a time look round and start. This also ends the case of two starting in the same second.
* A lock on the user folder, and one of two places. The system frees them when the session ends, so none is ever stale. Lock
  files lie in `%LOCALAPPDATA%\srn-clients` and are never deleted.
* The client's folder is read back from its process as soon as it starts.
* A watch looks round every two seconds. A shared folder closes our own client at once and says why; a client that cannot be
  told apart, or a look that fails, does so the third time in a row. It never closes another. A third client that somebody
  starts by hand is not stopped either.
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

It needs the user's yes, nothing else running, and about ten minutes. Two sessions, each with `SRN_CLIENT_LIMIT=2`:

1. Start a short `poses` run (A) and, once it takes pictures, a `moving_gun_fixture` run (B) with `--wait 120`. Let both finish.
2. Look at every picture: each shows its own game. Both runs report every shot. Both `nwclientLog1.txt` hold their own lines only.
3. Note whether starting B took the focus, whether A stalled, the least free memory, and each run's frame rate.
4. Drag B's window over A's a few times: A moves aside or ends its run, and no picture shows B.
5. Check whether both games opened a network port, and whether the second one said it could not.

Stop at once if either tool closes a client it did not start. If all is well, set the switch for good (`setx SRN_CLIENT_LIMIT 2`).
Step 4 also shows whether a covered window can be read after all; if it can, the rule about room on a screen may go.
