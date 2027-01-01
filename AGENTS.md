# Workspace instructions

- Use the bundled workspace Python on desktop. Never use the Windows Store Python shim. CI uses its explicit setup-python interpreter.
- Shared tool root: explicit argument, then `SRN_TOOLS_ROOT`, then Git's primary checkout `.tools`. Use `tools/SrnTools.psm1` or `tools/shared_tools.py`; do not search other worktrees or borrow executables from them. Pinned vendored tools belong to the consuming checkout.
- Installed Python, Blender and NWN paths stay in ignored, byte-bound local runtime bindings. Shared binaries, local bindings, generated assets and run receipts stay ignored. Never put machine paths in the portable locks.
- Launch new phenotype CLI runs through `launch_shared_tool.py` with fresh local migration evidence and declare actual consumed inputs. Follow `docs/shared-tooling-and-workflow.md`. Direct historical commands remain readable; historical receipts are immutable.
- Before retiring a worktree, run the read-only, target-scoped retirement audit. Recorded references into that target block retirement until their actual consumers migrate to verified local or durable copies; provenance alone is historical. Unrelated missing/drifted records and incomplete declarations elsewhere are advisory, not a global-consensus veto. A clear known-reference report does not prove there are no undeclared reads. Verify the target owner's archive and obtain explicit removal approval separately; audit output never authorizes deletion or proves asset backups.
- Freeze dependency snapshots before dispatch. Verify helper and input hashes afterward. Integrate a parallel candidate only while its parent and all protected neighbors still match. Preserve each target's approved proportions and rig; animation experiments are separately versioned and owned by the target session.
- Numerical connector success does not approve visible anatomy. Review standing and measured worst-case motion before expensive maps; retain cumulative assembly, broader motion, native and client gates before acceptance.
- Resolve instructions chronologically after compaction. Later directions supersede historical stops. Check current goal and latest user direction before changing goal status; a resume summary does not authorize goal changes.
- Read compact resume state from explicit ledger bindings. Reconcile missing, conflicting or stale bindings; do not choose the newest-looking filename. Preserve historical checkpoints and distinguish reference approval, working selection, native validation, client validation and production acceptance.
- Select validation from changed files and their dependencies, including before PR readiness. Run focused affected tests for helper, configuration and documentation changes; when a helper shared by several kits changes, run those kits' whole suites (`tools/test_impact.py` selects them); run the full helper suite when shared infrastructure or a helper the root tools share changes. Run item-import regressions when item-import code or its dependencies change. Validate and rebuild affected HAK packs when pack inputs, assets or build tooling change. Reserve full repository scans and all-pack rebuilds for changes with unknown dependency coverage, repository-wide build changes, explicit release checks or a user request. Keep preview rendering at four threads; record timings before adding concurrency.

## Game clients

Start the game only through `tools/armorkit/client.py`, on a user folder made for the run, and stop only the process you
started. Two may run at once (user, 2027-01-01), never three: for an ordinary capture run ask neither the user nor another
session, and don't wait for another's run to end; the tool refuses where a second would do harm. Keep off while somebody says
they need the only game (a sitting, a frame rate run). See `docs/armorkit/two-clients.md`.

## Firearms are built in code

User decision, 2026-12-23: "We will replace all firearms creation using the new procgen process and will need to
recreate all our existing published guns using it". New firearms are built by `tools/itemkit/procgun.py` and
`procgun_traced.py`, with moving parts and a modelled case, not from a generated mesh. Published firearms are recreated
the same way under their existing names; until its replacement is approved and published, each stays as it is. See
`docs/items/procedural-pistol-experiment.md`. The grip standard below still applies. The other weapons
follow in sets (user, 2026-12-31: "Start planning replacement of the remaining weapons with procedurally generated
variants. Make sure to show the a/b comparisons for each set as they are completed for review."); see
`docs/items/procedural-melee-plan.md`. Each published one stays as it is until its set's look is approved.

## Weapon grip sizing

For firearms, use `colt-l36-approved-firearm-grip-v1` in
`docs/items/firearm-grip-standard-v1.json` (user-approved thickness-based pistol
fit enlarged uniformly by 15%). This supersedes the Cougar melee grip as the
firearm sizing authority. Measure each design's grip and preserve its proportions
and grip/barrel angle; do not blindly reuse the Colt's source scale or force the
melee usable length. Compare thickness, width, usable landmarks and native hand
placement on both shipped Human bodies. Static fit approval is not client or
production approval. The Cougar standard below remains the melee reference.

For future items, use smooth clay references for geometry and detailed color
references for saved-shape appearance (user update 2026-10-23). Simplify shallow
grooves, serrations, stippling, fine grip ribs, lettering, scratches and tiny
fasteners into the texture layer. Preserve silhouette, proportions, major part
boundaries, raised controls, thin structural members and intentional openings.
Inspect alpha edges and paired framing before submission. Keep raw references,
prior clay versions and reviews immutable; a revised clay invalidates dependent
conditioning reviews. This is the authoring default for new work, not permission
to rewrite accepted assets or bypass the existing generation/review gates.

Item generation permits at most ten geometry submissions per model, including
prior attempts, and 200 geometry submissions in the shared ledger (user update
2026-12-15, "Double the limits", from five and 100). Preserve the shared trial
ledger and uncertain-job reconciliation. Use the audited itemkit limit migration
for older two- or five-attempt ledgers; never reset model identity or history to
gain attempts. Head slots and armorkit models keep their own caps.

For future weapons, use the user-approved `cougar-approved-grip-v1` measurements in
`docs/items/weapon-grip-standard-v1.json` and follow `docs/items/weapon-grip-sizing.md`.
Scale from usable grip length, visible-face width and depth in the native hand,
not overall weapon bounds or the original uncorrected native donor thickness.
Record the reference hash and measured fit in each new asset's evidence. Do not
apply the Cougar's historical scale multipliers blindly to other designs. Keep
native attachment placement and require visual hand-fit review for departures.

## Locked Human bodies

The user approved c8 as the current Human bodies on 2026-11-26: c7 with new anatomical `neck001` meshes on all four
Human bodies, the female `head_g` 3.5 cm lower with a trapezius slope on the female chests, and the Human male library
heads scaled by 1.06. See `docs/phenomorpher/human-bodies-lock-c8.md` and its hash manifest. c8 is published in
contract 1.6.0. Start further body work from c8; the c7 record below stays as written.
Since 2026-12-23 (user request, contract 1.12.0-rc.2) the neck skin of all twenty bodies has the chest's shade; keep it
there with `tools/heads/neck_tone.py check`. See `docs/phenomorpher/neck-tone.md`.

The c8 necks reached the Dwarf, Elf, Orc and Troll bodies on 2026-11-27 (contract 1.7.0; user-approved, Elf female
head 2 cm lower, Orc female 3.3 cm), with 56 race library heads rescaled. See
`docs/phenomorpher/race-necks-c8.md`. Race body work starts from 1.7.0. New library heads are sized and placed by
`docs/heads/race-head-standard-v1.md` (headkit export `raceSizing`).

Historical: the user locked c7 as the Human bodies on 2026-10-27. It is the c6 lock (2026-10-26: b13 female hip
and knee joins, c6 torso polish, rebuilt skin textures) plus the Large male `pmh2` with its joint heights
back at Fit. See `docs/phenomorpher/human-bodies-lock-c7.md` and its hash manifest. The c6 record
(`human-bodies-lock.md`) stays as written. c7 was published in contract 1.3.0
(`srn_body/`, `srn_body_tex/`; user-approved 2026-10-27).

## Human female target authority (historical — superseded)

Historical note: The earlier v24 pause on Human female body work (and its "hips level + original upper lean" posture experiment) was superseded on 2026-10-08 when Gate 4 and Gate 5 were approved and published as PR #42 (see `docs/phenotype-human-female-source-adoption-checkpoint.md`). Subsequent female hip and knee join refinements (`b13`) were integrated into `c6` (2026-10-26), and all Human bodies were formally locked at `c7` on 2026-10-27 (contract 1.3.0 in `srn_body/`, `srn_body_tex/`; user-approved 2026-10-27; see `docs/phenomorpher/human-bodies-lock-c7.md`). The c8 necks followed on 2026-11-26 (contract 1.6.0; `docs/phenomorpher/human-bodies-lock-c8.md`). Further body work starts from `c8`.

Shared-infrastructure adoption creates no anatomy, animation or asset approvals and does not resume a paused target goal. Historical receipts/checkpoints remain immutable. Human female PR publication still requires full target validation and explicit final user approval. Other active worktrees are read-only; do not reset, clean, purge or borrow their executable tools.

## Connector taper rule: no shelves

User rule: no shelves when tapering. A connector taper must form a continuous sloped transition between its measured starting and ending contours. Preserve the intended terminal depth/width; spread the transition across eligible anatomy instead of concentrating it into a short band. Do not multiply an existing flare in a way that leaves or introduces a flat shelf, rolled lip, cuff ledge or secondary shoulder at the join. Prefer an explicit endpoint profile, with only small smooth blends at its boundaries.

Review the actual geometry in matched front, side and rear views and in the affected animations before accepting a taper. A new visible shelf blocks that taper even if its numerical geometry checks pass. Preserve protected neighboring parts, garments, UVs, maps and authored normals with explicit lineage; source anatomical features and already approved shapes stay separately documented. The current user-approved ankle shape is preserved while its texture seam is corrected. This rule applies to future phenotype connectors as well as the ongoing torso correction.

Historical female infrastructure checkpoint: `docs/phenotype-human-female-infrastructure-adoption.md` (superseded by PR #42 and the c7 lock). Historical v24 checkpoint and receipts remain unchanged.

Current additive source-adoption progress checkpoint: `docs/phenotype-human-female-source-adoption-checkpoint.md`. Read its explicit ledger bindings before continuation. Historical adoption checkpoints remain unchanged. Its completionV1 closure v1 section (top of that file) supersedes the earlier historical stop on further animation preparation and game-client work: Gate 4 and Gate 5 are complete (user approval 2026-10-08) and the Human bodies ship as PR #42, so that stop no longer holds follow-up work. All Human bodies were locked at c7 (2026-10-27) and are now at c8 (2026-11-26).

## Archives of retired worktrees

Retired worktrees and working data are archived at `<archive-root>` (each folder has `README.txt` and `archive-manifest.json`). Check there before treating masters or evidence as lost. The original Human male worktree (`<worktree-f0b3>`, fitted masters and generated data) is in `human-male-worktree-retirement-2026-10-03-v2`; restore with its `Restore-CompletedHumanWorktree.ps1 -Which original -Destination <new-dir> -IncludeGenerated`. It reuses objects from `human-male-working-data-2026-10-03-v1`; keep both. Restore only into a new directory; archives are read-only and never purged.
