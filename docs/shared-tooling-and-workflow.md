# Shared tooling and phenotype workflow

New runs resolve shared installations from a durable tool root, verify their bytes,
and record the paths they consume. This prevents an active phenotype session from
depending on executables stored in a worktree that another session retires. Tool
migration proves tool behavior; it does not approve body geometry, equipment fit,
animations, or client rendering.

## Tool resolution

Large jobs may declare consumed file paths with `launch_shared_tool.py
--input-path-list <json>` instead of generating a separate SHA manifest. The
launcher freezes every declared file's actual SHA before dispatch and verifies
the complete snapshot after execution. Existing `--input-manifest` calls still
reject stale expected hashes. A manifest hash already verified in this launch is
reused when freezing; dependency registration uses that same synchronous snapshot.
Other registration callers continue to perform independent byte checks.

The launcher supplies `SRN_VERIFIED_INPUTS` to the child for bookkeeping. A
child may check binding pins against that declared snapshot and must read native
HAK payloads independently. A failed post-execution verification prevents the wrapper
from publishing delivery copies. This is per-launch reuse, not a persistent cache
that trusts timestamps or bypasses stale-input checks.

Both `tools/SrnTools.psm1` and `tools/shared_tools.py` read
`tools/shared-tools.lock.json`. They return path, version, SHA256, installation
origin, selected root, root origin and inventory hash. Root precedence is explicit
`ToolsRoot` or `--tools-root`, then `SRN_TOOLS_ROOT`, then the primary checkout's
`.tools` identified through Git worktree metadata. Bare repositories and exports
without usable Git metadata require an explicit root. Git 2.34 remains supported.

Paths are resolved through junctions and symlinks before validation. Shared tools
and installed runtimes cannot live in any linked worktree, including worktrees of
another repository. Own-checkout vendored compiler and compression tools are the
exception: their bytes and containing checkout are verified. Overrides preserve
explicit callers while enforcing the same location and byte checks. There is no
sibling-worktree search or fallback to a different version.

The portable inventory pins Neverwinter utilities 2.1.2, NWNArmory 1.3.4,
cleanmodels 4.17.5 (Windows; used by `tools/armorkit`), Neverblender 4.1.0 source
files, and the existing vendored executables. Generated
Python caches are excluded from addon identity; added or modified source files
fail verification. Machine paths belong only in ignored local bindings. Ordinary
repository and item-import builds resolve Neverwinter utilities without requiring
Blender, NWNArmory, cleanmodels or a Python installation.

```powershell
Import-Module ./tools/SrnTools.psm1
Resolve-SrnTool -Name erf
./tools/Bootstrap-Tools.ps1 -ToolsRoot $durableToolRoot
```

```text
<bundled-python> -B tools/shared_tools.py --tools-root <durable-root> resolve armory
```

Bootstrap keeps its directory return value and `Force` argument. A package lock
serializes publication. Downloads and extraction use unique staging paths;
archive and executable hashes must pass before publication. Every cache reuse
checks executable bytes. Completion markers are informational. A valid package
is reused unchanged, including with `Force`. A failed stage leaves an existing
package untouched; invalid replaced installations are retained under shared
`staging/replaced-*` for diagnosis. Abandoned stages are never adopted.

NWNArmory, cleanmodels and Neverblender remain manual installs. Resolution prints
the lock's installation text for the tool when it is missing. It never downloads these tools. Python,
Blender and NWN remain explicit installed runtimes with recorded actual hashes;
the Windows Store Python shim is rejected.

## Shared ComfyUI

All sessions and the user share one ComfyUI on one GPU. Every toolkit submits through `tools/headkit/shared_comfy.py`: host GPU lease (`<tools root>/locks/gpu-<index>`), idle queue, proven server. The slot yields its dispatch proof (`proven`: the identity and the one approval it matched), rechecked before any output is accepted (`recheck`): same server process, still matching the approval it ran under. A ComfyUI the toolkit did not start (Comfy Desktop) is usable only while it matches the snapshot the user approved, published in `<tools root>/comfy/shared-comfy.json`. Never start, stop or restart a shared server from a driver. Capture, approval and status: `docs/heads/head-generation-toolkit.md`, "Shared Comfy Desktop (attested)".

## Thin walls after a cut

`tools/thin_walls.py` says whether a reduced model's thin walls survived its cut. Any toolkit may run it on a model it
has made; it reads a binary glTF and changes nothing, measuring each mesh where the scene's nodes put it.

```
python tools/thin_walls.py <model.glb> [more.glb ...] [--strict]
```

A generated shell is remeshed into a solid and then cut to a triangle count. Where the solid's walls are thinner than
the cut model's triangles are long, the two skins are simplified apart and cross: rims and thin members come out in
tatters and the shading is patchy. The check prints three measures and warns when one is past its limit:

| Measure | Warns | The dish in tatters | The same dish whole |
| --- | --- | --- | --- |
| `wallOverEdge`: median wall thickness over median edge length | under 0.5 | 0.32 | 0.87 and over |
| `sharedEdgeShare`: edges shared by three faces or more | over 1% | 2.3% | 0.1% and under |
| `normalsAgainstFaces`: faces whose corner normals point against them | over 5% | 21% | 1.7% and under |

It also counts `pieces` and `looseFaces` (faces outside the largest piece) without a limit, since a model may be
several parts by design; envkit, whose remesh makes one solid, warns of a second piece in its own job record.

The figures are the Happenstance satellite dish's (envkit, 2026-12-03). A warning names a symptom, not a fix: the
remedy is the toolkit's own, and differs by what it makes. Envkit made its remesh grid coarser (`local.REMESH`), which
thickens every wall by half a cell and suits a prop. That same change would add millimetres to a weapon's grip and
round off a head's features, so no toolkit takes another's grid: each tunes its own where the check warns. The limits
are `thin_walls.LIMITS`, and `warnings(measured, limits)` takes a toolkit's own under the same three keys
(`wallOverEdge`, `sharedEdges` for the share, `normalsAgainstFaces`); any other key is refused. On the command line a
file that cannot be read has its error as its line, the rest are still measured, and the exit code is 2.

## Adopting the infrastructure

Adoption happens independently in each active target session after it takes this
change. Leave existing configurations, migrations, selections and launch receipts
unchanged. No active Troll or female worktree was migrated by this PR.

1. Install or verify the pinned tools in the durable root. Keep each consuming
   checkout's vendored compiler and compression executables.
2. Create a fresh ignored binding with `bind_shared_runtimes.py`. Supply explicit
   bundled Python and installed Blender paths. `--nwn` is optional and binds the
   runtime without launching it. Use a fresh output filename for each revision.
3. Execute new CLI and isolated addon/import smokes with `launch_shared_tool.py
   --migration-smoke`. Declare every consumed file with repeated `--input`.
4. Before those smokes, freeze `input-pins.json`: toolchain path/hash and initial
   snapshot; active worktree; source and snapshot hashes for launch helpers;
   preserved historical receipts; saved Blender preferences state; `stockAscii`
   and `equipmentInventory` path/hash pins; `sourcePrefix`; and an explicit
   `equipmentFixtures` list of fixture filenames. Use the pinned installed stock
   inventory for the target rather than a hardcoded female prefix or fixture count.
5. Run the equipment success, collision, partial-batch and corrected-transform
   smokes declared by that inventory. The finalizer requires preserved outputs,
   blocked partial acceptance, verified rigid transforms and unchanged topology,
   UVs and material ownership. It cannot accept production profiles or the client.
6. Finalize to a fresh file with `finalize_shared_tool_migration.py`. Its existing
   verification-directory layout is retained: `python-cli-smoke`,
   `armory-cli-smoke`, `blender-import-smoke`, `armory-equipment-launch`,
   `blender-import.json` and `equipment-smoke/proof.json`.
7. Use that fresh migration via `--migration-receipt` for subsequent launches.
   Helper or binding changes require fresh smoke evidence and a new migration.

```text
<bundled-python> -B tools/phenotypes/bind_shared_runtimes.py
  --python <bundled-python> --blender <installed-blender>
  --tools-root <durable-root> --output .tmp/runtime-bindings/run-001.json

<bundled-python> -B tools/phenotypes/launch_shared_tool.py
  --toolchain .tmp/runtime-bindings/run-001.json
  --migration-receipt <fresh-local-migration>
  --tool blender --output <fresh-launch-directory>
  --input <consumed-stock-model> --input <consumed-preview-configuration>
  -- --python <maintained-preview-helper> -- <existing-helper-arguments>
```

These commands show arguments on separate lines for readability; join them or
use the shell's normal continuation syntax. Blender startup remains isolated:
factory preferences, background mode, four threads, and a verified shared addon
bootstrap. The bootstrap reports the paths and hashes of actually loaded modules
and does not save preferences. Python console and receipts use explicit UTF-8.
Legacy NWN model text keeps CP1252 where declared.

New launch records freeze helper/configuration/input bytes before dispatch,
preserve logs and record actual binary hashes, selected root and inventory hash.
Large input sets may use `--input-manifest <file>`: a nonempty JSON array of
individual `path`/`sha256` pins. The launcher verifies each file before dispatch,
freezes the manifest itself, and registers/verifies every enumerated file after
execution. This avoids Windows command-line length limits without treating a
directory as a complete input declaration. When a job consumes a whole input
directory, `--input-tree <dir>` freezes every file and the directory's membership
before and after dispatch; `--provenance <path>` records historical provenance
references alongside active inputs.
Mid-run changes invalidate the result even if the subprocess exits successfully;
the rejected launch still retains its original pins and failure reason. Addon
source files are registered as consumed inputs. Historical schema1 configurations
remain readable; new launches also enforce the portable Armory/addon pins.

## Dependency declarations and retirement

### Head-only migration

The rigid head workflow does not transform equipment with Armory. It may use
`tools/heads/finalize_head_migration.py` with fresh `python-smoke` and
`blender-smoke` launcher directories and `blender-import.json`. Run
`smoke_head_tools.py` through the Python launcher and the existing
`smoke_shared_blender_import.py` through the isolated Blender launcher, each
using `--migration-smoke` and explicit consumed inputs. The finalizer checks
actual bundled-Python execution, a real stock import, pinned addon origins,
launch logs, source preservation and helper bytes. It freezes all smoke files.

This scoped receipt permits Python and Blender only. Armory launches reject it
and still require the full equipment migration above. It does not approve
fitting, native resources, equipment compatibility or client rendering.

Automatic registrations write fresh local receipts under
`.tmp/tool-dependencies` and a consumer record under the shared root's
`consumers`. Entries distinguish executable tools, required inputs and historical
provenance. Utility wrappers and phenotype tool adapters register actual resolved
tools; the launcher registers declared input files and addon sources; equipment
staging reuses its frozen input hashes; joint packets register their complete
consumed hash set. Automatic registrations conservatively remain incomplete.
Python and PowerShell registrations use the same byte-range filesystem lock;
Linux registrations preserve case-sensitive path identities.
Native compilation registers each consumed ASCII model and material file with
its frozen hash before dispatch. Reused donor receipts and binaries are pinned
and registered too; drift rejects the run before its final verification receipt.
Opaque CLI arguments and dynamic resource lookup cannot establish whole-worktree
coverage. Registration of one operation never certifies all other operations.

For complete coverage, reconcile an explicit file declaration against the current
ledger, configurations and every active operation. Include generated sources
borrowed from other worktrees. Enumerate individual files and hashes for directory
inputs; directories without an inventory cannot produce a complete declaration.
A complete declaration replaces superseded active references. A later automatic
registration marks coverage incomplete until reconciled again.

```json
{
  "references": [
    {"path": "<actual-required-file>", "role": "input", "sha256": "<verified-hash>"},
    {"path": "<actual-executable>", "role": "tool", "sha256": "<verified-hash>"},
    {"path": "<historical-parent-receipt>", "role": "provenance", "sha256": "<verified-hash>"}
  ]
}
```

```text
<bundled-python> -B tools/shared_tools.py declare --manifest <reconciled-declaration>
<bundled-python> -B tools/shared_tools.py retirement <target-worktree>
```

`Invoke-SrnRetirementAudit.ps1` exposes the same read-only audit with explicit
`-Python`, `-Worktree` and optional `-ToolsRoot`. Reports list consuming worktrees,
required paths inside the target, and missing paths/hash drift **inside that target**.
Historical provenance does not count as an active dependency. References outside
the target are not byte-verified by this retirement audit. Each distinct target
file is freshly hashed once per invocation; every expected pin is still checked,
including conflicting pins. No persistent hash cache or registry mutation is used.

Incomplete declarations, including current worktrees with no registration, remain
visible as advisory information. They do not veto this target's retirement, and
unrelated stale records do not require a registry-wide cleanup or simultaneous
agreement across branches. Schema v2's `knownDependenciesClear` means no blockers
were found in recorded inbound references. `dependencyClear` is retained as a
compatibility alias with that same target-scoped meaning. Neither field proves
absence of undeclared reads. This replaces the former global-consensus policy.

`safeToRetire` remains false: dependency clearance does not prove ignored assets
are archived or authorize removal. The command neither copies nor deletes files.
A target owner must review its archive and known inbound findings, then obtain
explicit removal approval. There is no automatic deletion or force-clear option.
A borrowed generated input needs a verified local or durable copy before its
source worktree is retired. Mark the old location as provenance only after
configurations and actual consumers use the verified copy. Shared kit code used
by a run must be declared with its actual source paths and hashes.

## Iteration order and joint review

Use this order for new candidate geometry:

1. Write the measured proposal against an immutable parent and protected neighbors.
2. Decode geometry and verify preservation, ownership and attachment frames.
3. Review focused joint motion in standing and measured worst-case samples.
4. Review cumulative assembly and the broader motion matrix before promotion.
5. Process maps and native materials after shape review passes.
6. Complete native attribute, equipment and final client acceptance gates.

Do not repeat expensive map bakes for a shape already failing connector review.
Positive Jacobians and contact numbers remain numerical evidence; visible
anatomy requires review. Placement defects, excess cap geometry, material
transitions and preview-import discrepancies need different remedies.

`joint_review_packet.py` produces a new read-only packet from explicit ASCII
path/hash pins for `parent`, `candidate` and `neighbor`. Each declares `joint`,
a rigid 4x4 `attachmentFrame`, and ordered 2x3 `connectorBounds`. Mesh decoding
preserves local node transforms and corner attributes. Bounds are in the declared
attachment-local NWN space before sampled joint world transforms. The configuration
also supplies target/rig/animation revisions, `asciiDirectory`, optional
`stockDirectory`, `prefix`, `contactAxis`, matched `reviewSettings` with positive
`cameraScale` and at most four threads, material input pins, and `motionSamples`
with clip/time and a standing marker.

Pose measurements require a complete bind hierarchy in the supplied root model.
Both cached and uncached sampling reject missing geometry parents and parent
cycles before publishing a packet. An animation found in a supermodel does not
resolve its inherited bind nodes into the root. Supply a verified complete
effective hierarchy when inheritance is needed; the sampler does not infer it
or rewrite the rig or animations.

The packet records input hashes, centers, extents, attachment frames, axial
interval overlap, closest-corner distances, pose inheritance and the worst
measured samples. It includes matched clay, unlit-color and native-material
review settings and diagnostic questions. These are review specifications and
measurements; the packet does not render or approve anatomy. Use the existing
preview renderer for image review. Native-material previews approximate engine
shading; compare against decoded/native attribute evidence when imports disagree.

Troll's selected proportions and frozen rig remain the Troll session's authority.
The female posture experiment remains a separately versioned animation change
owned by that session. No target anatomy, asset selection or animation was
extracted into this infrastructure PR.

## Faster preparation and verification

`PreparationContext` is scoped to one run. It parses each unique model/controller
resource once, decodes geometry once per semantic decoder/settings key, and
shares immutable prepared arrays and palette images. Bytes, target/rig/animation
revision, helper hashes, numpy version and settings participate in reuse identity.
Inputs are verified when accessed and at completion. Changed bytes invalidate
the context; start a fresh run. Caller-defined decoder kinds/settings must cover
their full dependency set. No prepared arrays grant approval, and cached previews
never count as client evidence.

The pose bridge preserves its existing arguments and gains optional `context`.
The maintained pose renderer and effective material exporter use preparation
contexts. The shared render helper bounds EEVEE and CPU Cycles at four threads.
Preparation counts and stage timings are recorded before proposing more concurrency.
Regenerate benchmark evidence from a clean Git export after helper changes.
The validation record pins the committed helper bytes, and clean-checkout tests
verify the complete declared helper set. This avoids binding evidence to local
line endings that differ from the committed files. Preserve older run receipts.

`launch_shared_tool.py` hashes every declared input before the run and again
after it, and snapshots every `.py` input into the launch folder. For a headkit
stage launch (about 3,800 inputs, 1.4 GB, 1,500 Python helpers) that took 26-33 s
of a launch whose stage may take seconds. Setting `SRN_LAUNCH_HASH_CACHE` to a local
SQLite path (machine state: never a portable lock, a receipt input or committed)
enables `launch_hash_cache.py`:
- A file reuses its recorded SHA-256 only while its size, `st_mtime_ns`, file index
  and device are unchanged since it was hashed. A writer that keeps size and
  timestamp (one that resets mtime) is not detected; without the variable every
  input is hashed in full, as before.
- A file modified within 2 s of the stat is hashed and never stored (a write may
  still be in progress); a digest is stored only when the stat before and after
  hashing match. The post-run check uses the same cache, so a file written during
  the run has a new stamp, is rehashed and invalidates the launch.
- Helper snapshots come from a read-only content-addressed store beside the cache,
  hardlinked into the launch folder: the link is the same file as the verified store
  entry, so the folder keeps its snapshots without copying and rehashing them. A link
  across volumes falls back to copy and hash.
- Several launches may share the cache (SQLite WAL); `launch.json` records
  `hashCache` with hits, misses and recent-file refusals, or `null` when disabled.
On the headkit input set a warm cache took a launch from about 32 s to 6.5 s.

`tools/test_impact.py` builds a catalog of local imports, literal helper launches,
configuration dependencies and documents read by literal path. Use
`--changed <repository-relative-file> --run` for iterations. Tests run from their
import root, so package tests such as `tools/phenomorpher/phenomorpher/**` run
package-qualified with the invoking interpreter. Unknown or uncovered changes,
unresolved dependencies, shared infrastructure listed in `tools/ci-scope.json`
and helpers shared with the root tools trigger the full Python suite. A helper or
configuration is shared when its dependent tests span more than one suite folder
(phenotypes, heads, robes, the PhenoMorpher package, a kit or root tools). Shared by
kits only, it runs every test of those kits and no other kit's (user decision
2026-11-24: a tilekit helper that envkit also uses ran every suite, 20 minutes for 2).
Markdown that no test reads selects no helper tests;
`srn_*` asset changes, and ASCII sources in `sources/<pack>/`, select tests that name that pack. Dynamic dependencies still
require full-suite review; focused selection is a convenience, not a release gate.
Refresh the tracked `tools/test-impact.json` with `--write-catalog` when helpers
change; CI rejects a stale catalog.

`--run` splits each import root's selected modules into duration-balanced shards
(`tools/ci-test-durations.json`) and runs `--jobs` of them at once (default 3), one
child process each, longest first. Each shard's output is printed whole when it
finishes, under a `=== <root>: N modules, exit E, S s` header. `--jobs 1` keeps the
serial order; CI uses it because its runners are already sharded per job. The
full local helper suite took about 19 minutes serially and 6 minutes with `--jobs 3`
(2026-10-25).

CI runs one entry workflow, `.github/workflows/ci.yml`:
1. **Scope** runs `tools/ci_scope.py` once. It publishes the changed files, the
   selected suites with reasons, the item-import and wheel decisions, and the
   duration-balanced shards from `tools/ci-test-durations.json`.
2. **Repository verification** and the reusable `shared-tooling.yml` consume that
   plan; neither diffs the base itself. Each helper shard is its own job per OS,
   item import has one owner job per OS, and the wheel job installs PhenoMorpher
   in an isolated venv and runs its packaged tests outside the checkout.
   Helper jobs use blobless cone-mode sparse checkouts. Test shards check out
   `testCheckout` from `tools/ci-scope.json` plus root files; the `packs` group
   collects every test whose transitive catalog closure names an `srn_*` pack, and
   only its shards (`packs-1` and `packs-2`, since 2026-12-23) check those packs out, with each one's `sources/<pack>` folder of
   ASCII model sources where it has one. Item import checks out `.github` and
   `tools`; the wheel job checks out `tools/phenomorpher`. Scope uses the
   `testCheckout` folders and `sources` with full blobless history; verification keeps the
   complete tree. `tools/test_impact.py` catalogs pack names from HEAD as
   well as disk, and its runner fails a leg when a test looks at a committed pack
   or `sources/<pack>` folder the checkout omitted, so a missing pack cannot pass silently.
3. **CI result** passes only when every selected job succeeded. It rejects
   failures, cancellations and selected jobs that were skipped or missing, and
   re-evaluates after "Re-run failed jobs".

Pushes to `main` and manual runs with `full` keep full coverage. A newer commit
cancels the older run of the same pull request. All jobs share one tool-cache key
per runner OS through `.github/actions/srn-tools`. Per-test durations are uploaded
as artifacts; refresh `tools/ci-test-durations.json` from them when shards drift.
Every catalogued test module needs an entry there: a pull request that adds a test
module adds its seconds (summed from `unittest --durations 0`), and one that removes
a module removes its entry. `test_ci_scope` fails otherwise, because an unmeasured
module weighs the median and unbalances both CI shards and local `--jobs` runs.

Before PR readiness select validation from the changed files and their dependencies:
focused affected tests for helper, configuration and documentation changes, the whole
suites of the kits that share a changed helper (the full helper suite when the root
tools share it or shared infrastructure changes), clean-checkout tests and affected native tool
smokes. Reserve full repository verification and all-pack rebuilds for unknown dependency
coverage, repository-wide build changes, release checks or an explicit request.
Item-import regressions run only when `tools/Test-ItemImportScope.ps1` finds item-import
changes; CI applies the same patterns from `tools/ci-scope.json`.
Windows/Linux CI uses an explicit selected interpreter, an explicit shared cache
root and cache keys derived from both tool locks. The copied manual Armory/Blender
installs are verified locally; CI does not download them or launch NWN.

## Current state and integration

`resume_summary.py` uses a fresh binding file that pins the authoritative ledger
path/hash and maps these fields to explicit JSON pointers: `partsBank`,
`targetRevision`, `toolMigration`, `latestDirection`, `rejectedAlternatives`,
`blockers`, `nextAction`, `referenceApproval`, `workingSelection`,
`nativeValidation`, `clientValidation` and `productionAcceptance`.
Optional dependency pins bind actual selected files as well as ledger text.
Multiple pointers for one field must agree. The direction must be unsuperseded
and its sequence must equal the ledger's `currentDirectionSequence`.

Generate to a fresh output with `--bindings` and `--output`. `verify_summary`
rejects stale ledger, binding or dependency bytes. Reconcile missing or
contradictory bindings rather than inferring authority from filenames or old
checkpoint prose. Historical checkpoints remain intact. Later human directions
always take precedence over the saved summary. It changes no goal status.

Parallel candidates may derive from an immutable parent. Before integration,
`verify_integration` checks the expected parent and protected neighbor hashes;
stale selections are rejected. This guard verifies preservation only and creates
no reference, working, native, client or production approval.

## Validation results and limits

The extraction manifest in `docs/shared-tool-extraction.json` records reviewed helper
hashes before changes. Tool, workflow and CI/documentation changes are separate
commits within one PR. Active source worktrees and historical evidence remain
unchanged. The validation record in `docs/shared-tool-validation.json` contains the
executed test results and representative preparation timings.

The benchmark is a synthetic CPU sampler workload, not a production render,
map bake, native compiler or client performance measurement. Real Blender and
Armory smokes verify tool execution and actual addon origin. Fresh target-local
equipment migration and visual/native/client acceptance remain required when
each session adopts this infrastructure. No client was launched for this PR.
