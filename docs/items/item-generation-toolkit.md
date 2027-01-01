# Item toolkit: Cougar Fineblade pilot

For new runs, follow the [four-weapon lessons and faster finishing sequence](four-weapon-lessons.md).
Use the maintained `render-variants` worker for finish-only variants sharing one
scene; it reuses the eight verified clay views while rendering every finish's
lit/unlit views and icons. Separate geometry variants into separate batches.
Forty-six weapon designs (48 blueprints), including Ingram Smartgun X
(`srn_weapon/sre9a211be_3.uti`), are approved and published (see
[approved-weapons-release.md](approved-weapons-release.md) and `approved-weapons-v1.json`).

The [early-check and recovery guide](early-checks-and-recovery.md) documents the
automatic pre-bake UV/donor checks, measured per-part silhouette shadows and
retained-bake recovery worker. Choose and review the projection plane; keep all
failed bake data and use fresh recovery outputs instead of repeating a completed bake.

Firearm sizing now uses the user-approved
`colt-l36-approved-firearm-grip-v1` reference in
`firearm-grip-standard-v1.json`: the thickness-based Colt fit enlarged uniformly
by 15%. Bind this reference for new firearms and measure their own grip landmarks;
preserve proportions and grip/barrel angle. Do not impose the Cougar melee usable
length or reuse the Colt source multiplier. Review native hand placement on both
shipped Human bodies. The Cougar standard remains applicable to melee weapons.
Firearm fitting rejects any other standard; replaying a pre-Colt firearm fit
requires `"historicalGripStandard": "cougar-approved-grip-v1"` in its fit config.

For new items, the user-selected authoring default is **smooth clay for geometry,
detailed color for saved-shape appearance** (2026-10-23). Use `clay-detail-v1` after
reviewing the pair. Remove shallow decorative grooves, serrations, stippling,
fine grip ribs, lettering, wear and tiny fasteners from clay; retain the silhouette,
proportions, major part boundaries, raised controls, structural members and open
spaces. The detailed original supplies surface appearance. The Ingram Smartgun X
clay v2 demonstrates the requested level of surface simplification; its alpha still
needs conditioning review. Keep all earlier references and accepted outputs.
Legacy CLI/intake defaults remain compatible and do not grant generation approval;
select the reviewed clay/detail route explicitly for new work. Head-specific
landmark alignment, skin/hair ownership and PLT processing do not apply.
When a separate raw clay source is retained, bind it as `inputs.clayReference`.
The geometry background review binds that source's hash and actual alpha route;
the detail review binds the original detailed reference independently. Without a
separate clay source, the existing reference binding remains the default. Both
generation stages consume the clay source when present, so changed source bytes
invalidate its review. This does not approve unreviewed masks or paired framing.
Untextured **renders of generated geometry** remain a review gate before appearance.

Use a separate ignored generation binding for calibration, geometry, appearance
and GPU export. Retain the Python/package, Comfy source, model, endpoint and ledger
bindings; omit Blender, the game client, Embree, UV libraries and fixture HAKs.
CPU processing keeps its separately verified binding. Do not merely filter an
input list after loading a broad binding: binding validation would still check
the unused tools. Generation orchestrators should use `consumed_pins()` to obtain
already verified file pins directly. The legacy `consumed_inputs()` path-list
interface remains compatible. Both reject conflicting pins before deduplication
and open a fresh verification pass for each call; dispatch and completion retain
their independent fresh byte and runtime checks.

Current implementation and pilot status: [Cougar checkpoint](cougar-fineblade-checkpoint.md).
Knife preparation and corrections: [workflow audit](cougar-workflow-audit.md).

Intake accepts `--id` and `--family shortsword|dagger|longsword|firearm-sling`; omitted values preserve the
original Cougar shortsword defaults. New weapon fitting binds `inputs.gripStandard`
to the approved grip JSON. Dagger profiles use the measured installed dagger
contract, not copied shortsword donor dimensions. Optional family `resources`
supplies `texturePrefix`, `blueprint`, `hak`, `module` and `displayName`; collision
checks include both model/icon appearances and explicit texture/blueprint names.
Each family's parts, native adapter, carrier and grip binding live in one record
in `tools/itemkit/routes.py`; a new family starts there. A design ID other than
the three Cougar IDs receives its own hashed `sr<8 hex>`
resources from intake, never a shipped Cougar identity. Shortsword, dagger,
longsword and greatsword fitting, and any `midpoint-depth-two-hand` fit, refuse an
unbound `inputs.gripStandard`. The fixture refuses a comparison HAK named like the
candidate and any bound HAK sharing a resource with it, because the candidate is
listed last and would lose that resource. A two-hand fit whose midpoint width departs
over 5% needs a `gripDeparture` review tied to its `measurementDigest`.
Longsword profiles verify BaseItem1 / WSwLs / ModelType2 against the effective
stack, use separately measured native donors, and start at a recorded 18K visible
budget (`b: 1800, m: 3450, t: 12750`). Private fixtures accept `inputs.comparisonBlueprint` and additional
numbered roles such as `comparisonBlueprint2`; each native UTI supplies its own
verified resref/tag. All comparisons are included in consumed-input verification,
collision checks and the player's inventory. Existing single-comparison defaults
remain compatible.
For post-bake changes, `resize-corners --arrays NPZ --matrix JSON --output FRESH
--bindings BINDINGS` runs through the verified Python launcher and retains exact
native normals, UVs, protected axes and shadow winding. Rebuild dependent package
and fixture outputs for every accepted geometry revision.

Pistol intake uses `--family firearm-sling --id EXPLICIT_DESIGN_ID`. It allocates
the complete pistol to bottom (14,992 visible / 500 shadow), with four-triangle,
zero-shadow inactive slots, within a 15,000 / 500 intake budget (the firearm route
cap in `contracts.FIREARM_ROUTE_BUDGET` is 37,500 / 500). Intake leaves
the generic native gate blocked and grants no fit or generation approval.
The maintained separate firearm adapter is exposed by `firearm-inputs`,
`firearm-prepare`, `firearm-native` and `firearm-fixture`. A preparation specification binds a source
profile with the verified effective stack, comparison HAKs, explicit resource
identity and each Color's final corner arrays, 1K or 2K diffuse and 32x64 RGBA icon.
The source profile supplies namespace/table evidence only, not a pistol grip fit.
Use `firearm-inputs --spec SPEC --bindings BINDINGS --output INPUTS` before the
verified launcher invokes `firearm-prepare --spec SPEC --output FRESH`.
For compilation, use `firearm-inputs --prepared PREPARED --bindings BINDINGS
--output INPUTS`, then launch `firearm-native --prepared PREPARED --output FRESH`.
Both mutating commands also require `--bindings BINDINGS`. A skinned crossbow
needs the qualified offline compiler: pass `--compiler COMPILER_JSON` to both
`firearm-inputs --prepared` and `firearm-native`.
Shields use `shield-inputs --spec SPEC --bindings BINDINGS --output INPUTS`, then the
launcher runs `shield-prepare --spec SPEC --output FRESH`; repeat `shield-inputs` with
`--prepared PREPARED --compiler COMPILER_JSON` before `shield-native`. The spec holds
`profile`, `arrays`, `texture`, `icon`, `impacts` and optional `evidence`, `appearance`
and `alpha`. The 64x96 render is padded to the stock 64x128 canvas. Use
`preflight --scope generation` with split generation bindings.
For the private fixture, enumerate `firearm-inputs --native NATIVE_JSON --manifest
ASSET --bindings BINDINGS --output INPUTS`, then launch `firearm-fixture --native
NATIVE_JSON --manifest ASSET --bindings BINDINGS --output FRESH`. The asset supplies
the pinned fixture template and Human donors; all fixture dependency HAKs stay in
the ignored local bindings. Stock KEY namespaces include UTI names as well as
models, icons and textures, so blueprint collisions cannot hide in stock indexes.

The adapter re-resolves allocation against the effective stack plus comparison
HAKs, checks each complete Color assembly, emits the private table override,
compiles fresh models, and audits
exact native corners, render/shadow flags, blueprint part bytes and HAK payload.
The fixture consumes those exact packaged UTIs, makes both variants accessible,
and adds ranged/reload, projectile/ammunition and variant/placeholder client
checks. This static/native tooling does not establish pistol grip placement,
visual acceptance or observed client behavior. Those gates remain required.

A Sling gun takes one free part number per finish, not a whole shape
(`firearms.plan`). The whole gun is one model in its shown slot (bottom for a
pistol, middle for an SMG, top for a rifle), so each of the nine Colors of each
shape is a separate place for a gun: 220 per slot, from 012 to 255. Set the
package specification's `colour` to `null` for a lone variant to take the lowest
free number, or to an explicit digit to take the lowest free number ending in it.
A number is free when no `.mdl`, `.tga` or `.dds` of that model or icon name, and
no texture of the new gun's name, is in the effective stack or a comparison HAK.
Several finishes in one package still need contiguous Colors on one shape, so the
Toolset can step through them; a lone Color needs no neighbours (the Colt
Manhunter ships 089 alone).

The two hidden parts of every new Sling gun point at one shared invisible pair, number
011 (`wbwsl_b/m/t_011` and their icons, shipped with the Colt L36). No gun is
placed at 011. The package writes the pair only when the stack holds none of it,
and refuses half a pair, so bind the current `srn_weapon` HAK in the stack or as
a comparison HAK. The fixture must load it too: `firearm-fixture` refuses a gun
whose hidden parts none of its HAKs holds. `publish` then requires the pair in `srn_weapon`, and the
publication record lists it under `sharedPlaceholders`; it stays owned by the
Colt. The older specification field `sharedPlaceholders: true` is still accepted
and only adds a refusal when the pair is not shipped. Guns already published
keep their numbers and their own placeholders.

F8 longarms and crossbows (`longarm_plan`) work the same way: the gun is the top
part at one free number, and its bottom and middle point at the invisible pair
015 (`wbwxh_b/m_015`, shipped with the AK-98).
Set `carrierAppearance` and the variant's `colour` both to `null` for the lowest
free number, or give the number; the colour may stay `null` or be its last digit.

A firearm processing profile may enable fitting only after binding its own
reviewed Sling stack, `whole` model and `icon` donors, native frame and grip.
Record the effective `modelType` separately from `packagedModelType: 2`; the latter
declares the isolated override. Pistol `iconDimensions` contains only `b: [32,64]`.
Its exact assembly is the design in bottom and `hidden-placeholder` in middle/top.
Legacy melee model allocation remains unavailable for firearms.

The fit binds `workingSourceSha256`, measured `gripEndpoints`, `gripSurfaceFaces`
and a unit `nativeGripDepthAxis` perpendicular to the fitted grip axis. The surface
selection excludes the barrel/guard and is specific to that working mesh. Measure
all five standard sections after the uniform fit. A midpoint width/depth departure
over 5% retains a measurement report and requires an explicit `gripDeparture`
review tied to its `measurementDigest`; do not silently distort the design.
The same recorded transform applies to donor and working geometry. Fit imports each
distinct source once, measuring the working object before transformation.

Whole-firearm processing uses only its active slot, no `joinY` cuts, and no invented
cut caps. Atlas, bake, shadow and export operate on that mesh; budgets add the two
inactive four-triangle placeholders. `render.firearmViews` supplies exactly `left`,
`right`, `muzzle`, `rear`, `top`, `underside`, `grip` and `oblique`, each with finite
`direction`, `target`, nonparallel `up`, and positive relative `scale`. Clay, lit and
unlit renders share these cameras. `run --stage export` produces `variant.json`
with bound arrays, runtime texture and icon; combine reviewed Color variants through
the separate firearm package commands above. Generic melee `native` is blocked.
The final fixture extracts its own MOD and verifies every resource byte against the
staging payload before returning success.

The Cougar uses a short-sword native contract and the user-approved calibrated grip
defined in [weapon grip sizing](weapon-grip-sizing.md). Future weapons must use that
measured usable length, width and depth as their default hand-fit reference, rather
than scaling from total weapon bounds or copying the Cougar's historical scale factors.
Its reverse has symmetric major construction and no
required text. Preserve blade bevels/channels, compact guard, usable grip, hardware
and the open pommel loop. Fine grip pattern and front branding belong to appearance.

## Source and runtime identity

The integration baseline is headkit commit
`e607a617c273828a37d8fc56dd43d7d8a0070844`; `tools/itemkit/source-lock.json` records
original source hashes and the supplied weapons-kit reference hashes. Headkit source
is local to this checkout. Its original request CLI delegates to the shared
`headkit.generation.prepare_request`, also used by itemkit. Do not execute helpers
or borrow binaries from another worktree.

Use bundled desktop Python and the durable shared tool bank. Runtime paths belong
in ignored local bindings, never the portable examples. Follow
[shared tooling](../shared-tooling-and-workflow.md) for fresh migration smokes.
The item bindings extend headkit's local binding format with `submissionLedger`,
`itemTrialId`, and, for fixtures, `fixtureHaks` (name to pin).
All required Python packages must resolve from the byte-bound `pythonPackages`
installation; configure its directory in `PYTHONPATH` before launching Python.

Install the pinned headkit Comfy adapter only after freezing the executing Comfy
source inventory and external implementation roots. A request requires the running
adapter's source/runtime identity, installed adapter bytes and model hashes to match.
Do not substitute a historical workflow when these checks fail. Items share headkit's
submission implementation, queue lock, 45-minute deadlines, reconciliation and
coordinated release; an uncertain job must never be resubmitted automatically.

For Comfy versions with conditional runtime settings, start the installed adapter's
`custom_nodes/srn_headkit/verified_startup.py` with the same arguments normally passed
to `main.py`, using Comfy's bound Python and working directory. Its audit hook compares
each managed module's complete code object with a fresh compilation of its frozen
source **before execution**, including when Python loads a cached `.pyc`. This proves
the actual conditional assignments and default factories without rerunning them.
The later verifier still checks retained function bytecode and unchanged source/runtime
files. Preloaded modules and ordinary `main.py` startup retain conservative static
state validation; unresolved predicates remain errors. Source scope matches the frozen
inventory: nested environment files have their own runtime inventory, while explicitly
declared implementation dependency roots remain covered by source verification.

The current user-approved limit is **ten geometry generation attempts per model**
(2026-12-15, "Double the limits"; five from 2026-10-23), including attempts already
used, within the shared ledger's ceiling of 200 geometry attempts (100 before
2026-12-15). Historical two- and five-attempt ledgers remain valid until explicitly
upgraded, one step at a time (2 to 5, then 5 to 10). Initialize a new bound durable ledger
once with `init-trial --bindings BINDINGS --evidence AUTHORIZATION` through the shared
launcher. This command refuses to overwrite an existing ledger. All item jobs use
that ledger; input revisions and resumed runs never reset the allowance. Attempts
are reserved under its submission lock. Uncertain POSTs and server rejections count;
local preflight failures before POST do not. Appearance and export reuse a generated
shape and do not consume another geometry attempt. To upgrade the existing trial,
use `set-trial-limit --bindings BINDINGS --maximum 10 --evidence AUTHORIZATION_JSON
--output FRESH_DIRECTORY` through the verified launcher (`--maximum 5` for a
two-attempt ledger). The authorization declares `scope: all-items`,
`maximumGeometryAttempts` equal to the new limit, and the user's authorization text.
It is a consumed, hash-bound input. The command holds the shared submission lock,
rejects outstanding jobs, preserves all job history, and retains before/after
snapshots plus an authorization receipt. Never reset the ledger to gain attempts.
Stable model IDs and original
reference hashes associate history across revisions and accidental renaming. Headkit's
existing CLI and global safety ceiling remain compatible.

## Commands and snapshots

Read-only entrypoints are `python -m tools.itemkit --help`, `status`, and `preflight`.
`intake --reference IMAGE --output FRESH_DIRECTORY` copies the original byte-for-byte
and creates a portable manifest/profile pair. `inputs` writes the launcher input list.

Processing uses this pattern with absolute local binding paths:

```text
<bundled-python> -B tools/itemkit/run_itemkit.py inputs
  --manifest ASSET --bindings BINDINGS --run RUN --stage STAGE --output INPUTS

<bundled-python> -B tools/phenotypes/launch_shared_tool.py
  --toolchain TOOLCHAIN --migration-receipt MIGRATION
  --tool python --output FRESH_LAUNCH --input-path-list INPUTS
  -- tools/itemkit/run_itemkit.py COMMAND --manifest ASSET --bindings BINDINGS --run RUN
```

Commands are `init-trial`, `set-trial-limit`, `prepare`, `request`, `submit`, `collect`,
`reconcile`, `release`, `run`, `resume`, `review`, `status`, `chain`, `adopt`, `measure-fit`,
`refixture`, `resize-corners`, `firearm-inputs`, `firearm-prepare`, `firearm-native`,
`firearm-fixture`, `shield-inputs`, `shield-prepare`, and `shield-native` (in addition to
`intake`, `inputs`, and `preflight` above); use help for stage-specific arguments.
Submission/collection commands use bindings and the shared ledger rather than a run.
Use the same `--output` job directory for `submit` and `collect`: collection reads
that directory's immutable `submission-intent.json`. A new collection directory
cannot recover the submission contract. A lost connection during completion is not a verdict: the job stays `submitted`
and a repeat `collect` resumes from the retained history, even after a Comfy
restart. A restart may change only the session id and pid: the retained history must
name this job, and any other runtime difference stays a terminal failed-validation.
A folder that holds no intent for the token is refused without touching the job.
Preserve a failed-validation receipt and
its terminal ledger state; never reset history to retry a collection.
Include immutable request or job-intent files with `inputs --extra` before dispatch
or collection. Mutable ledger/state files are operational outputs, not frozen assets.

Freeze a new manifest for each phase. Preparation preserves the detailed image.
Record original pixel landmarks, material regions and the frozen generation settings
in the manifest. Input-review approval requires at least four distinct in-frame
landmarks; the complete sampler graph remains byte-bound to the toolkit source.
`request --stage calibrate` inspects the actual image before compiling its Comfy
graph. A meaningful, unclipped existing alpha mask bypasses background removal;
an opaque/effectively full-canvas image uses the installed, hash-bound local BiRefNet
model. Empty/clipped alpha inputs fail. Both detector/crop branches use the same
foreground mask. Comfy retains the original-resolution mask and RGBA cutout plus
the normalized RGB images and normalized mask for review. RGB design pixels are
composited from the source; no clay reference or design redraw is involved.

Inspect the tip, thin edges, grip, hardware and intentional openings in the mask
and cutout before any geometry submission. Pin matching normalized images as
`inputs.geometry` and `inputs.detail`, the mask as `inputs.foregroundMask`, and the
reviewed FOV. `approval.background` must contain `decision: approved`, the selected
`route`, `imageSha256`, `maskSha256`, `referenceSha256` and review `notes`. Geometry
and appearance reject a missing/stale review, full-canvas/clipped masks or visible
background pixels outside that mask. Background calibration does not spend a
geometry attempt; an already submitted bad geometry job remains counted.

Run geometry with the frozen single-image preset (shape1536, shape CFG12, texture
CFG1, texture12 steps; other sampler values unchanged). Retain raw mesh and shape.
An optional `geometrySeedOffset` (integer 0..2147483647) adds the recorded offset
to the three frozen geometry noise seeds only. Omission/zero preserves historical
requests. Use a fresh manifest and distinct offset for a new noise trial; identical
conditioning and identical seeds are not a useful retry. `drive gen` refuses a
geometry attempt whose workflow and seeds match an earlier submitted attempt of
the same design, after the request and before the submit. Appearance keeps its
saved-shape binding and its original texture seed unless the manifest carries
`appearanceSeedOffset` (same range), which moves the one texture noise seed;
`drive textured --appearance-seed N` colours an approved clay again that way
(job `appearance-sN`, manifests `geometry-approved-seedN-v1` and `donor-seedN-v1`).
A repeated appearance request with the same seed is refused like a repeated geometry one. Every submitted geometry job
still counts against the shared model allowance.
`run --stage inspect` renders the raw mesh in seven directions without texturing.
Record the generated-geometry decision with both exact raw-mesh and saved-shape
hashes before requesting appearance. The generation engine verifies redecode
correspondence during collection. Retain the deterministic source export as
`inputs.geometryDonor` and appearance transport as `inputs.field`. Saved fields
may contain XYZ or integer BXYZ coordinates; only a single explicit batch zero is
accepted. Raw data stays unchanged. The sampler still rejects duplicate/out-of-range
coordinates and unreviewed decoder overshoot.

Before `run --stage donor`, inspect the exported thin blade, channels and openings
again and record `approval.sourceDonor` with `decision: approved`,
`geometryDonorSha256`, `fieldSha256` and review `notes`. The pilot's explicit
`processing.sourceFieldPolicy` is `{minimum: -0.02, maximum: 1.032,
allowDecoderOvershoot: true}`; this legacy policy remains supported. Other reviewed
ranges must also supply `fieldSha256` matching the retained field. Bounds must be
finite numbers, include [0,1], and remain within [-0.25,1.25]; values outside the
declared range fail before baking. Raw voxel attributes stay unchanged and samples
are clamped only after interpolation. The donor stage unwraps through the verified
CPU xatlas library, verifies unchanged triangle geometry in the original glTF frame,
bakes the retained field at 4K, then embeds an ordinary diffuse PNG in a retained
GLB. The source atlas is qualified at its actual 4K sampling resolution, including
a clear two-pixel chart-domain gutter. A bounded UV-only repair can isolate fewer
than 3% of faces and surface area; healthy domains, triangle positions and winding
stay exact. It rejects remaining overlap, degeneracy, missing charts or at least
0.1% unsampled surface. Candidate atlases and repair provenance survive failures.
Derived source maps are diagnostics; the final runtime atlas retains its separate
1K gutter and coverage checks. Source sampling remains in the original glTF frame.
Fitted coordinates cannot pass this source-frame check. Review fallback counts,
maps and the actual textured donor; a vertex-color preview is diagnostic only.

Import the reviewed high-resolution textured donor into a fresh fitting manifest,
with its own hash-bound review and retained donor-stage evidence. Keep the prior
manifest/run immutable when recording the donor hash and measured fit.

CPU processing stages (`PROCESSING_STAGES` in `tools/itemkit/__main__.py`) are `prepare`,
`inspect`, `donor`, `fit`, `reduce`, `unwrap`, `finish`, `bake`, `shadow`, `render`,
`native`, `fixture`, `client`; `export` belongs to `GENERATION_STAGES` (though `runner.py:DEPENDENCIES`
and `inputs --stages` also accept `export` for whole-firearm/runner export). Each numerical success needs a recorded review before
consumption. Rejected parents invalidate descendants, including cached results.
Two failures on one code/manifest snapshot stop repeated processing. Preserve failed
attempts and use corrected snapshots; never overwrite historical receipts.

An independently repaired `inputs.workingMesh` may accompany the retained high-resolution
`texturedDonor`. Review the exact working-mesh hash in `approval.workingMesh`; fitting
applies and verifies the same uniform transform on both. Only the closed working parts
become native geometry. A render-only donor is not a native geometry approval.

Final item UVs use a geometry-bound atlas with explicit 4K/2K/runtime/512 audits,
bounded UV-only repair and a clear two-pixel runtime filtering gutter. Subtexel
triangles must remain within sampled charts and below the recorded surface-area
allowance; 512 remains a diagnostic resolution. Hidden caps retain explicit materials.
Only triangles whose three corners lie on a measured join plane are classified as
hidden caps. They deliberately share a reserved dark swatch; that palette must not
overlap any visible UV. Visible UVs are checked at Blender's actual float precision.
Bounded local repairs may disconnect pieces of one original chart without moving
the healthy triangles. Those unchanged pieces retain their original continuous
colour domain for filtering checks; every relocated triangle gets an independent
domain. Keep both connected-component and domain gutter diagnostics, and retain
the original/final UV arrays and domain assignments as proof. Independent domains
must retain the full two-pixel runtime gutter.
The optional `finish` stage projects reviewed reference grip artwork onto the fitted
donor material without changing geometry. The subsequent bake transfers that donor
colour to final UVs at 4K; it never samples the appearance field at fitted coordinates.
Projection misses remain separate from empty atlas padding. An explicit
`processing.missCorrection` policy may correct them by sampling the fitted textured
donor's UVs, within a recorded distance and outward-normal bound. Retain per-texel
target/source faces, source positions/UVs, distances, normal alignment and colours.
The known reference-grip material is evaluated in linear colour with its same
front/reverse masks; verify raw image probes against the bound PNGs. Unsupported
material graphs fail. Do not sample the original generated appearance field.

The render-only donor may contain inward surfaces. A small explicit
`unorientedSourcePatch` is permitted only with exact target-corner hashing, reviewed
face IDs, less than 3% of faces and surface area, `maximumUnorientedDistance`
(default 2.1 mm, up to 3.0 mm by policy) and at most 0.01% of mapped texels, or up to
3.25 mm and 0.05% of mapped texels when `userApproval` quotes the user's approval
(`tools/itemkit/transfer.py:validate_texture_patch`). It changes colour only; native geometry keeps
its closed, outward topology requirements. Record its distinct texel mask and
require actual lit/unlit review. Missing unapproved surfaces still fail.

Colour export permits only a recorded `1e-5` floating-point range normalization;
larger excursions and nonfinite values fail. Keep raw values and clipping counts.
Padding preserves normalized mapped colours exactly. Never claim byte-exact raw
colour preservation when range normalization changed a mapped value.
Float bake images and diagnostic EXRs use **Non-Color**. Blender's sRGB-tagged
float EXR save/reload converts linear pixels to encoded values; re-encoding those
values would wash out the diffuse. Keep a known-linear-colour conformance receipt.
The CPU PNG writer performs the sole linear-to-sRGB conversion. Ordinary diffuse
materials consume those PNG/TGA maps as sRGB textures.
Review matched clay, lit diffuse and unlit diffuse views using the actual runtime
texture. Keep all renders at four threads and retain elapsed times.
For firearms, also look at every clay straight down the barrel, before it goes to
the reviewer, and count the bores against the detail reference. Side views hide a
muzzle generated twice across its width: wave 13's Sakura Fubuki had 2x4 bores for
four and the Walther Palm Pistol 2x3 for two, found only after texturing.
Render inventory parts with one assembly camera, matching stock multipart icons.
Use the native length axis as camera up for icons, and check each alpha footprint
and the assembled icon; a numerical render success cannot detect a cropped part.
Keep a textured fitted scene and a final visible GLB alongside the native files.

## Long-weapon straightness

Long thin weapons (`straightness.LONG_FAMILIES`: `shortsword`, `longsword`, `greatsword`,
`staff`, `club`, `handaxe`, `battleaxe`, `greataxe`, `halberd`, `scythe`, `spear`) need
`approval.referenceView` before a geometry request: an approved `oblique` pair, or
`side` with `sideViewWaiver: true` and review notes. After each collected clay run
`python -m tools.itemkit.straightness check MESH.glb --family F`; bend, twist and
guard-skew flags are advisory and go to the reviewer with the views. A bowed but
otherwise correct clay can be unbent with `straighten MESH.glb OUT_DIR [--family F]`
(the family picks the limits its result is assessed against, as in `check`). It
bridges wide sections such as a cross-guard; add `--whole` to straighten through
them when a hafted head is cocked on its haft (the saved map keeps that choice). Review
the straightened views like a generated attempt. Appearance and the source bake
stay in the generated frame, so re-apply the saved map with `--map` to the
textured donor and working shell before fitting. See the wave-1 section of
`four-weapon-lessons.md` for calibration and limits.

A handle too short for the hand at the chosen size can be lengthened alone with
`stretch MESH.glb OUT_DIR --span LO HI --factor K`: the span (fractions of the
length from the principal frame's low end; the report names `longAxis` and the `lowEndVertex` it counts from) grows by K,
the end below it stays and everything above moves along the axis unchanged.
Re-apply its `stretch-map.npz` with `--map` to the textured donor, review the
views, then fit at the natural size (wave-4 Sai). A factor in [0.4, 1) shortens the
span instead: a long body comes down to the chosen length while its grip keeps the
hand fit an even scale would shrink (the wave-5 Tonfa's shaft). `narrow MESH.glb OUT_DIR --span
LO HI --band INNER OUTER --factor K` pulls side parts such as sai prongs towards
the centreline: across the width band (distances from the centreline as fractions
of the length) the extent shrinks to K, and everything beyond moves in unchanged.
It refuses a span that would cut through the side parts. `level MESH.glb OUT_DIR --span LO HI --band INNER
OUTER` shears side parts that curl out of the blade's plane (guard arms bowed to
one face) back into it: past the band's inner distance, each width bin of the arms
keeps its thickness and shape but its depth midline moves onto the plane of the mesh
outside the span, fading in up to the outer distance (wave-6 Monofilament Sword).
It refuses a band that the blade or grip outside the span reaches, and its
`level-map.npz` carries to the donor and shell like the others.
When one `drive textured --straight DIR` folder holds several maps, each map's
measuring report (`straighten.json`, `thin.json`, `level.json`) must sit beside it
and show it was measured on the previous map's output; otherwise the step refuses.

The same check flags a slab guard (`guardSectionRatio`) and an over-thick blade
(`bladeDepthToWidth`). `thin MESH.glb OUT_DIR` halves the blade depth by default
(`--factor` or `--ratio` to choose); it runs after straightening and its map carries
to the donor and shell the same way. `tools/itemkit/autofit.py` measures the fit
inputs from a straight shell: landmarks, a grip span sized to the stock carrier
length, vertex-free part cuts and a 40,000-triangle working shell. These measure
and never approve; hand-fit review on both Human bodies is unchanged.

Straightening also squares flat end caps that are tilted off the long axis (0.5 to
30 degrees), such as a club's pommel and head; the correction is stored in the
map's `ends` and carries to the donor and shell with the rest. A blade point or a
rounded butt is not a flat cap and is left alone.

A one-hand weapon with a round grip can keep its section round: set
`fit.sizingAuthority` to `usable-length-round`. The fit then applies one transverse
scale so the grip's midpoint diameter equals the approved face width, instead of
scaling depth and width separately. The depth departs from the standard by
construction, so the fit always stops until `fit.gripDeparture` carries an approved
review with the digest from the worker's retained `grip-measurement.json`. See the
Club continuation in `four-weapon-lessons.md`.
The fit override `roundBasis: "depth"` (recorded as `fit.roundBasis`) sizes the
diameter to the approved grip depth instead of the face width, for a thin stick that
the face width makes too thick (the wave-6 Rattan Stick, 3.0 cm instead of 4.8 cm).

## Chained stages

Consecutive processing stages can run in one verified launch:

    python tools/itemkit/run_itemkit.py inputs --manifest M --bindings B --run RUN --stages fit reduce ... native --output LIST
    python tools/phenotypes/launch_shared_tool.py ... --input-path-list LIST -- tools/itemkit/run_itemkit.py chain         --manifest M --bindings B --run RUN --stages fit reduce ... native --notes "..."

`chain` runs each stage as `run` would and approves every stage but the last with the given notes, which must say what
the approval rests on (the numerical gates). The last stage is left unreviewed for a person. It refuses a plan with a
missing parent, a repeated stage or the `client` stage before running anything, and a failed stage stops the chain.
Each stage still takes its own fresh verification passes and writes its own attempt and receipt; only the launcher's
input freeze, the input listing and the per-stage review launches are paid once instead of per stage.

Measured on the wave-1 Club (2026-11-11, fit through native, same inputs): about 37 minutes stage by stage, about 13
minutes chained. Triangle counts were identical and the baked texture differed from a stage-by-stage run by at most
one colour level, the same as two stage-by-stage runs differ from each other. Roughly half of the chained time is
still verification inside the stages. End a chain at `render` when the look has not been reviewed yet.

Since 2026-11-15 a chain starts fewer Blender processes and reads fewer files (each Blender launch costs most of a
minute before any work, and one pass over a stage's inputs opened about 6,600 files):

- A stage pins the byte-bound libraries it loaded (`runner.STAGE_LIBRARIES`; loading another fails the stage), not
  every library in the bindings. The driver sets the launcher's hash cache (`SRN_LAUNCH_HASH_CACHE`, as headbatch does).
- An item process reads its bindings without hashing the byte-bound libraries (`contracts.bindings`,
  `verify_libraries=False`): the stage that loads a library hashes and pins it, so a process that loads none no
  longer reads every library folder at start. Headkit's own loader still verifies them all.
- The automatic approval of a stage the chain just ran continues that stage's completion pass; the new receipt and
  the stage's outputs are still read fresh. A reused stage, and every review a person files, takes a pass of its own.
- `finish` starts no Blender without a `donorFinish` projection and hands the unwrapped scene on (`workerSkipped`).
  `fit` and `reduce` write the part arrays the next stage reads (`uvSource`), and `render` writes the export arrays
  (`exportArrays`), inside the launch they already have. A receipt from before this has none, and the next stage
  then extracts them in a launch of its own, as before.

Measured on the wave-4 Mace (fit through native, same manifest, a machine other sessions were also using): 10 Blender
launches became 6, and the time outside Blender's own work fell from 1,042 s to 838 s of a 1,375 s chain. What is left
is mostly the fresh verification passes of each stage and the launcher's own start-up, which this change keeps.

## Unattended client capture

A built fixture can be photographed without anyone driving the client:

    python -m tools.itemkit.client_capture FIXTURE_DIR CAPTURES --nwn-root GAME_INSTALL

`FIXTURE_DIR` holds the fixture stage's `fixture.json`. The fixture's entry script carries a dormant shot sequence
(`fixture.SHOTS`): the driver switches it on with a 2DA in the fixture's own override folder, so the module bytes are
the same for an interactive look and a capture run. It then starts the client through `tools/armorkit/client.py`,
which refuses to start while any client is running, unless [two are asked for](../armorkit/two-clients.md), and stops only the one it started. The player is hidden; the
camera is attached to each Human actor at stated moments of the existing motion sequence (four sides, hand close-up,
shadow, unequipped and re-equipped, walk, run, two attack frames, shield, off-hand, armour and gloves). Three window
captures are saved after each `ITEMKIT_SHOT` line. A shot that finds the camera in use is taken on the next cycle,
so a run lasts five to nine minutes. A burst that may show another shot's view is kept on disk but marked `rejected`
in `capture.json` and left out of the evidence draft and the contact sheets: a shot already followed by the next
one in the same log read is not captured at all ('next shot began'), and a burst that ended after the shot's hold
is 'burst overran the shot hold'. Its check is then listed as missing.

The greatsword carrier rests on the shoulder, so its fixture uses `fixture.SHOULDER_SHOTS`: the same moments framed
higher and a metre further off, with the close-ups aimed at the chest where the hand is. The framing follows the
route's `carry` (`fixture.carry_for`): the greataxe, halberd and scythe carriers are also shouldered. Other carries
(staff, bow) still use the hip framing until their own is measured.

`--wait SECONDS` waits for another session's client to close before starting. A refused start writes nothing, so the
same captures folder can be named again.

### Several items in one client start

    python -m tools.itemkit.review_session build SESSION FIXTURE_DIR [FIXTURE_DIR ...] --nwn-root GAME_INSTALL
        [--resources FOLDER] [--fire BLUEPRINT=CLIP ...]
    python -m tools.itemkit.review_session capture SESSION CAPTURES --nwn-root GAME_INSTALL [--wait SECONDS] [--items A,B]

A fixture is one item with its own module, user directory and copy of the shared packs. `build` joins any number of
built fixtures of one hand in a session:

- **One user directory.** Its HAKs are hard links to the fixtures' pinned files, so a session adds no pack copies.
  New fixtures link their shared packs to the bound files the same way (`fixture.link_or_copy`); the pins are verified
  before every use as before.
- **One module.** It is the first fixture's module with every item's blueprint. Its entry script reads the reviewed
  item and its carry from `itk_items.2da` in the session's override folder, and when an item's shots are done it
  takes that item from the actors, hands them the next one and restarts the motion sequence. The motion heartbeat
  re-equips the current item. Without the capture toggle the session shows the table's first item for a look by hand.
- **One table of base items.** Firearm packages carry a private `baseitems.2da`. When they differ, a small HAK listed
  first holds one merged table: each carrier row as the packages that use it have it, with the widest appearance range.
  Packages that disagree on a row beyond that range are refused.
- **Five shots a body, not sixteen.** A session takes the front, the right side, the hand close up, the attack stance
  and the firing (`review_session.SESSION_SHOTS`); rear, left side, shadow, equip, walk, run, shield, off hand and
  armour stay with the single-fixture capture. The female runs four steps behind the male, so an item takes 17 steps
  (about 100 seconds) where the full list took 40. Each still shot holds 2.6 s for its three pictures.
- **Firing.** The actors are given bullets and bolts, and each item's firing clip replaces the stock shot: `fire_pst`
  on the sling row and `fire_rfl` on the crossbow row unless `--fire BLUEPRINT=CLIP` names another (`fire_smg`,
  `fire_sg`; empty for none). The firing shot holds five seconds of an attack round. The driver takes pictures the
  whole time, scores each by how much of it is bright, and writes the three best; frame 1, the one on the contact
  sheet, is the brightest. `capture.json` records `flash` per shot (the brightest picture's bright area over the
  burst's dimmest) and the run prints it per body: a firearm whose flash is 0 showed no muzzle flash. A burst that
  took no picture for half a second (`longestGap`) may have missed the flash and is rejected as `burst stalled`.
  The attack and firing shots are framed from the direction of the actor's target (an attacking actor has turned,
  and `GetFacing` did not say where to), so they stay side views. An actor stops attacking after its own firing
  shot: left shooting, its flash was the brightest thing in the other actor's burst.
- **Lost shots.** About one shot in ten used to be rejected (`next shot began`, `burst overran the shot hold`). The
  cause was the driver's own file work: opening the client log on every poll stopped it for up to eleven seconds now
  and then, and making a picture file for five (2026-11-18), and the shot after was lost. The log is now read through
  one open file (`client.LogTail`) and the pictures are written on a thread of their own (`client_capture.Writer`),
  so neither holds up a shot. Each shot records what would show it again: `waited` (the longest turn of the poll
  loop since the shot before), `readSeconds` (the longest log read), `grabSeconds`, and `seen` (when the driver found
  the shot, in seconds from the item's start, to set against the log's own times); `capture.json` records
  `slowestWrite`. A grab the system refuses (`screen grab failed`) loses that still shot, or one picture of a firing
  burst (`refused`), and no longer the run. `--again` retakes an item.
- **Effect models.** `--resources FOLDER` puts a folder's files in the first-listed session HAK, where they win over
  every pack: the compiled models with firing effects, when a fixture's bound `srn_weapon.hak` predates them.

`capture` starts the client once and files each item under `CAPTURES/<blueprint>/` in the single-fixture layout
(`capture.json`, `evidence-draft.json`, contact sheets). It writes the item table itself: items with a finished
capture are left out, so a second run takes up where a stopped one ended, and `--items` picks a subset without a
rebuild; with `--again` it retakes finished items whose shots were rejected. When it ends it puts every item back
in the table. It exits 1 while any item is unfinished. A session built before the shot list was shortened is
refused: build it again. A build that fails removes the session folder it began; every blueprint's tag must be its
resref, which is how the scripts find the item on an actor.

Session captures are review material. The client stage's evidence names the item's own fixture module and HAKs
(`fixture.validate_evidence`), which a session does not run, so the single-fixture capture stays the route to that
evidence. Shields (the left hand) go in a session of their own.

`capture.json` records the shots and equip lines. `evidence-draft.json` groups the pictures by body and required
check with `result: "unreviewed"` and lists any check without a picture. It is material for the client evidence, not
the evidence: a person still looks, judges and writes the review. The fixture area keeps only the two review actors;
the template's idle lineup is left out. The driver also writes one contact sheet per body (`sheet-<body>.jpg`, the
middle frame of every shot).

## Item workspace and driver

`tools/itemkit/drive.py` runs every wave step as one command; it replaces the per-wave driver scripts that lived
outside the repository (wave-1's `wave.py`, `auto_fit.py`, `condition_oblique.py`, `views.py`). Machine paths live in
an ignored item workspace, found from `--workspace`, then `$SRN_ITEM_WORKSPACE`, then `output/itemkit/workspace.json`.
Start from `tools/itemkit/workspace.example.json`; relative paths resolve against the workspace file. `bindings` is
the processing binding and `generationBindings` the generation one, both inside `runtime`.

    python -m tools.itemkit.drive gen ID geometry --manifest calibrated-v2          # one GPU job through the ledger
    python -m tools.itemkit.drive fit ID SRC DST WORKING.glb DONOR.glb --overrides O.json --donor-review "user's words"
    python -m tools.itemkit.drive batch ID:SUFFIX ID:SUFFIX --stages fit,reduce,unwrap,finish,bake,shadow,render --jobs 2
    python -m tools.itemkit.drive refixture ID SUFFIX NAME --capture
    python -m tools.itemkit.drive contract greataxe ID --wave NAME

Every processing command goes through `run_itemkit.py inputs` and the verified shared-tool launcher, exactly as a
hand-typed run. Nothing in the driver approves a design: approvals it writes quote words passed in `--notes` or
`--donor-review`, and `batch` and `chain` approve intermediate stages only as numerical passes.
`python -m tools.itemkit.drive --help` lists every command.

`drive condition DESIGN ID` keys and measures an angled colour/clay pair and stops: keying fills enclosed holes and
drops secondary components, so whether openings and thin members survived needs a person's look at the keyed
images. Running it again with `--notes "user's words" --keyed DETAIL_SHA,CLAY_SHA` (the hashes the first call
printed) conditions the pair and writes the approvals with those words.

### Measure-only fit and fit preview

    run_itemkit.py measure-fit --manifest M --bindings B --run RUN --output RUN/measure-N

runs the fit worker's grip measurement without spending a fit attempt (`kind: fit-measurement`, `stageAttempt:
false`) and writes `measurement.json`: the departure flag, the worker's own `measurementDigest`, the fit matrix,
native length, fitted bounds and two x-ray previews (`fit-preview-broad-face.png`, `fit-preview-edge.png`) of the
fitted item over the stock carrier's part boxes, the standard grip cylinder at the grip origin and a 10 cm bar. The
digest is the one the fit stage checks, so a departure review can bind it before the first fit attempt. `drive fit`
does this automatically: when the measured fit departs and no digest is given, it writes `<DST>-measure` and runs the
preview. It writes `<DST>` with the digest bound only when `--authority` carries the user's words approving the
departure; without them it stops after the preview with `departureNeedsAuthority`, and the re-run with `--authority`
reuses that candidate and its newest measurement (it refuses if the working shell, donor or overrides differ). `drive preview ID SUFFIX`
runs only the measure. Measured on the Club: about 2 minutes, the same digest as the wave-1 fit.

### Rebuilding a fixture

    run_itemkit.py refixture --manifest M --bindings B --run RUN --fixture-inputs DOC --output RUN/refixture-N

builds only a fresh fixture from the run's existing native result after fixture code changes, instead of rerunning
the chain. It verifies the native chain at the code version it was recorded with (the receipts' `codeVersion`; their
own source-file pins are not rechecked against today's files) and takes the fixture's own inputs from a `kind: fixture-inputs` document beside
the manifests (`drive fixture-inputs` writes one, with its pinned files in its own `fixture-inputs/<ID>.<NAME>/` folder
so a later document never rewrites them; it also carries the fixture HAK pins, so the processing bindings every
native receipt pins are never edited). The receipt is `kind: fixture-rebuild`, never a pipeline stage and
never client-stage eligible: a release still needs the full chain at the current code. About 2 minutes against
15 for a chain.

### Parallel processing

`drive batch` runs one chain per item, at most three at once (the per-part run concurrency rule), each Blender
rendering on four threads. Items are independent: a failed item is recorded with its error and the rest continue.
Two Club fits ran side by side in about 2 minutes on 2026-11-11.

### Texture outliers

The bake stage adds an advisory `textureOutliers` block (`texture_check.check_bake`): per UV island, a
31-pixel median background, a smoothed residual and connected blobs above a contrast floor are flagged with a
heatmap. It found the Club's grip squiggle (3 blobs) and nothing on plain grain. It never fails the stage (an error in
the check is recorded in the block instead); a person
looks at the heatmap. `python -m tools.itemkit.texture_check BAKE_ATTEMPT` runs it on an existing bake.

### Clubs, axes and polearms

The composite melee routes add `club` (28), `handaxe` (38), `battleaxe` (2), `spear` (58), and the two-handed,
shouldered `greataxe` (18), `halberd` (10) and `scythe` (55), all on their installed carriers with the Cougar grip
standard. They are `shape: hafted`: the fit finds the head as the widest end (turned to +Y), scales uniformly to the
stock carrier's length or a chosen `targetLength`, and places the hand at the carrier's measured grip origin. One-hand
hafted fits use `usable-length-round` and always stop for a digest-bound departure review; two-hand fits use the
uniform two-hand rule.

The fit frame's long axis is measured, but which way its width axis points is arbitrary. A head that has a blade on
one side and a spike on the other (the tomahawk) can come out facing backwards in the hand. Look at it in the
client, then refit with `"turnAboutAxis": true` in the overrides. This turns the fit half a turn about the long
axis (native Y), so the edge and back swap sides. The landmarks, scale and grip measurements stay the same, but
earlier bake patches name faces by their corners and must be measured again.

The long axis's sign is arbitrary too. `bladeAtLowEnd` and `headAtLowEnd` name an end of that axis, so nobody can
tell from the shell which end they mean: the wave-7 AZ-150's first fit (2026-12-08) put the hand on the control box,
at the wrong end. Name the end in the working shell's own glTF axes instead: `"bladeToward": "+x"` (one of `+x`,
`-x`, `+y`, `-y`, `+z`, `-z`) is the direction from the grip to the blade or head. The fit turns it into the frame's
`bladeAtLowEnd` (or `headAtLowEnd` on a hafted route) and refuses an axis more than about 45 degrees off the long one.
The landmarks still count from the pommel or butt end. `drive fit` (with `--measure-only` too)
reports `ends`: the pommel and blade end points in the shell's glTF coordinates, so check them against the shell
before the fit is written. A side grip keeps its reviewed `bladeAtLowEnd` and reports no `ends`.

A staff is one long shaft, not a hilt. The per-axis hilt calibration sizes a hilt's depth and face width separately
to the Cougar section (30 x 50 mm). On the 1.90 m stun staff, whose shaft is 1.2:1, it scaled one cross axis by 0.40
and the other by 0.56, so the staff looked flattened from the side (user, 2026-11-12). The `staff` route therefore has
`section='uniform'` (`midpoint-depth-uniform`, `grip.transverse_uniform`): a single cross-section scale brings the
grip's midpoint depth to the standard, and the shaft keeps its own proportions. The face width then departs from the
standard by construction, so it needs a review bound to the measurement digest, like the round one-hand rule. For a
thicker shaft, `"sectionBasis": "visibleFaceWidth"` in the overrides makes the face width meet the standard instead,
still with one scale (the user chose a 41 x 49 mm stun staff grip over 30 x 35 mm). Fitting
refuses the per-axis calibration on any route that isn't grip-bound if it would flatten the section by more than 10%.

A katar is held by the crossbar inside its frame, and a tonfa by the side handle: in both, the grip runs across the
weapon instead of along it (user, 2026-11-14: "Fist on crossbar", "By the side handle"). `"sideGrip": true` in a
one-hand bladed fit's overrides makes the frame's width axis (the larger cross spread) the grip axis, so the long body
lies across the hand along native Z. Nothing along that axis is found automatically: the overrides must give
`bladeAtLowEnd`, all four landmarks along the grip axis (counted from the grip's own end, with the body above
`bladeStart`) and a `targetLength` for the long body. Two options help a real shell:

- `"alignGripAxis": true` turns the frame onto the centreline of the grip band itself. The whole-weapon frame leans
  towards a long body: the Tonfa's handle sat about 3.5 degrees off it. Use it only when the band holds nothing but
  the grip.
- `"gripAcross": F` places the grip at fraction F of the long body (from the low end of the frame's width axis) when
  the band also cuts the rest of the weapon (the Katar's crossbar lies beside its blade). A grip point in the wrong
  place fails with "No section outline encloses the grip axis". F counts in the frame after `turnAboutAxis`, which
  reverses the width axis: turning a fit means giving 1 - F (the Katar's 0.26 became 0.74).

The fit is `side-grip-uniform` (`grip.side_grip_uniform`): one uniform scale from the chosen length, since any
transverse correction of the grip would also stretch the body lying across it. The grip is measured only on the
section outline that encloses the grip axis (`grip.section_dimensions(..., around)`), and the difference from the
standard always needs a review bound to the measurement digest. Inventory icons stand a side-grip weapon's body upright
in the cell. The parts are slices across the grip axis, so the body lies in all three, mostly in the grip part (the
Katar: 60% of its surface in `m`, which the dagger family gives 19% of the budget). `processing.partBudgets`
(`{part: {visible, shadow}}`) re-splits the family's unchanged visible and shadow totals for a side grip only
(`parts.side_grip_budgets`, applied where the runner loads the family). Which way the body points (forward past the knuckles or back along the forearm) depends on the frame;
check it in the client and refit with `"turnAboutAxis": true` if needed. A body that belongs at the little-finger end
of the fist, with the reviewed pommel past the thumb (a tonfa's shaft along the back of the forearm, the knob forward),
takes `"reverseGrip": true`: a half-turn about the body's own axis through the grip origin, keeping the landmarks,
probes and the way the body points. The body is then the low part (`b`), so re-split `processing.partBudgets` to suit.

`drive contract FAMILY ID --wave NAME` (`family_contract.py`) builds a native contract for a design on any of these
carriers from the measured wave-1 contract: it extracts the stock `_011` parts and icons into a new stack layer
(in a per-carrier `stack-<class>.json`, so the wave's `stack.json` and earlier contracts keep their pinned bytes),
measures the stock grip origin and span (`carrier.py`, from the binary models' triangle sections), sets the icon size
from `baseitems.2da`, allocates the visible budget from `budget-policy.json` by stock length (7,500 at 0.5 m to 22,500
at 1.6 m and over) and reserves resources, skipping slots that other live contracts on the same carrier pinned (in
any wave) and names `srn_weapon` holds in this checkout or on main (`refs/remotes/origin/main` and `refs/heads/main`
as last fetched, since the checkout running the contract can lag main). The grip origin is measured, not reviewed in a hand: the first design on a
new carrier carries the both-body hand-fit review that confirms it.

### Taking a base-game appearance slot (`--replace-stock`)

The user approved replacing base-game weapon parts on every carrier (2026-11-15) once a carrier's slots are used up.
`drive contract FAMILY ID --wave NAME --replace-stock` allows it; without the flag a full carrier is refused as before.

- **A free slot always comes first.** The flag only matters when no slot in 1..25 is free.
- **Only stock-only slots are taken.** A slot qualifies when every name it holds (the three part models, their TGA
  icons and the icons' DDS twins) is in the stack's installed KEY namespace (`nwn-key-namespace-v1`) and nothing else
  holds it: no other stack layer lists or inventories it (the `srn_weapon` layer, the shipped bodies, the comparison
  weapons, the fixture templates; the `installed-stock-*` extraction layers count as stock), no live sibling contract
  in any wave pinned it, and `srn_weapon` does not hold it in this checkout or on main. A slot that a project
  resource or a sibling already holds is never taken. The slot's texture name is the design's own and must be free.
- **Highest stock slot first** (shape 9 down to 1). The low shapes are the base game's default looks: shape 1 is the
  stock donor every contract measures and the first appearance in the toolset, so it is kept the longest.
- **The contract records it.** `resources.replacesStock` lists the stock names the slot overrides, sorted, and the
  contract's notes say so. `native` (prepare) repeats the check on the pinned stack: the pinned slot must hold exactly
  the recorded names, and they must still be stock-only. A contract without the record cannot pin an occupied slot.
- **Colour 1 only, not the whole shape.** Stock carriers hold shapes 1–9 in colours 1–4 (`wswls_b_011` to
  `wswls_t_094`). A replacement overrides only the `N1` variant of its shape. The allocator, the package, the fixture
  blueprint and publication all carry one colour per design. Taking `N2`–`N4` as well would need three renamed copies
  of every part model and icon (18 more files) that would all look the same, and would change more base-game items.
  The capacity is the same either way, one design per shape, because no design is ever given colours 2–9. The cost:
  in the toolset and in the in-game appearance changer, shape N's colours 2–4 still show the stock part next to the
  new colour 1. Stock blueprints that use part number `N1` show the new part, part by part (the user accepted this).
- **DDS twins override the stock DDS icons.** The base game ships most part icons as both TGA and BioWare DDS (DXT5
  with a mip chain; some shapes have no icons at all, such as wswls shape 9). Every package carries DDS twins of its
  icons (below), so a replacement overrides both names. Still look at the inventory icon in the first stock-slot
  fixture: the client, not the converter, proves the override.

Publication then copies the replacing models and icons into `srn_weapon` and records them as stock replacements
(`approved-weapons-release.md`).

## Native and geometry contracts

The supplied profile remains `pending-contract` until the actual effective content
stack is measured. `native.stack` points to a pinned JSON inventory with `complete:
true`, `order: low-to-high`, and ordered `layers`, each containing `resources` entries
of `{resource, file: {path, sha256}}`. Resource paths are relative to the stack file.
Inventory the actual selected stack, including all appearance and texture collisions;
an extracted donor subset is not a complete stack. Later layers override earlier ones.

A layer may instead combine selected resource bytes with `nameInventory`, avoiding
bulk extraction of unrelated payloads. `nwn-key-namespace-v1` binds copied/live KEY
indexes, current KEY membership, the selected BIF source archives, and a qualified
extraction proof/launch. The reader independently enumerates model, texture and
table names from the KEY tables; unextracted names still block allocations.
Selected resource hashes must match the extraction, and changed source bytes,
new KEY files or incomplete proofs reject the contract. Runtime paths remain in
ignored evidence/bindings; the portable family points to relative evidence files.
`published-human-namespace-v1` binds both approved shipped Human manifests for
the historical PR42 body namespace. For the current accepted PhenoMorpher 1.1.0
publication, bind the complete selected Human resource closure as explicit layer
resources, including shared animation/material dependencies and the unchanged
shipped appearance table. Both Human fixtures use appearance 15100. Actual body
payload hashes are checked when building the HAK; a namespace check does not
validate body geometry or motion.

Record `baseItem`, effective `baseitemsSha256`, lowercase `itemClass`, `modelType`,
all `b/m/t` donor resource names, native rotation `frame`, `gripOrigin`, measured
`gripLength`, and donor `iconDimensions` for `b/m/t`. Set `reviewed` only after inspecting
the donors. The first pilot requires composite ModelType2. Names are allocated without
collisions in the supported model1..25 range, with `model*10+colour <=255`; UTI fields
use that encoded byte. A contract made with `--replace-stock` may hold a stock-only slot it records in
`resources.replacesStock` (see above).

Every composite package carries BioWare DDS twins beside its TGAs (user, 2026-11-15). `native` (prepare) converts
each part icon to DXT5 and the shared diffuse texture to DXT1, both with a generated mip chain, using the vendored
NWN Crunch (`native.nwn_dds`: `-fileformat nwn -DXT5|-DXT1 -mipMode Generate`). DXT5 with mips is the base game's
own icon format: converting a stock icon TGA this way gives the stock DDS's size, levels and header. The checks
read back each header (dimensions, three or four channels, not a standard `DDS ` file). The converter's pin is in
`prepared.json` as `ddsConverter`. The package then holds exactly one DDS per TGA. A preparation made before this
change, without `ddsConverter`, holds none and still compiles. The TGAs stay as the uncompressed copies. The tool
lock provides NWN Crunch for `windows-x64` only, so composite packaging runs on Windows; elsewhere `native` stops with
`Tool unsupported on this platform: crunch`. The client
loads the DXT texture, so client review sees the compressed result that ships. No gameplay table changes or mixed assemblies are generated.

Fit inputs are a reviewed positive uniform matrix bound to the textured donor hash,
plus measured grip endpoints in NWN/Blender basis (glTF conversion is `(x,-z,y)`).
Apply the same transform to donor and low mesh. Configure two natural `joinY` cuts,
opening probes and sampled thickness probes. Cuts get explicit hidden caps; arbitrary
holes are not filled. Nonclosed/inconsistently wound parts fail. Reduction must retain
mating contours, opening probes and measured thin features; failures require a bounded
geometry correction, never blanket wrapping or automatic gate relaxation.

The current **preliminary** target policy is recorded in
`tools/itemkit/budget-policy.json`. Counts mean triangles for the complete visible
assembly, including all parts, hardware and caps:

| Item category | Preliminary visible target | Selection |
|---|---:|---|
| Melee weapons | 7,500–22,500 | Length and overall size |
| Firearms | 15,000–37,500 | Size and type: pistol, SMG, rifle |

The user raised every visible budget by 50% on 2026-11-11 (the ranges were 5,000–15,000
and 10,000–25,000). Shadow budgets did not change. Items already processed keep their
counts; one takes the larger budget only when it is reprocessed under a fresh profile.

These ranges are adjustable starting targets. Choose an exact cap and per-part
allocation in each fresh family profile; the range maximum is not an automatic
target for every model. The portable Cougar starting profile is 7,500 visible
triangles in the previous part proportions. Its shadow budgets remain unchanged:

| Part | Preliminary visible cap | Shadow triangles |
|---|---:|---:|
| Blade/guard (`t`) | 4,688 | 300 |
| Grip (`m`) | 1,687 | 100 |
| Pommel (`b`) | 1,125 | 100 |
| Complete assembly | 7,500 | 500 |

These are portable starting allocations. The shipped, measured Cougar production family
reallocates the same 5K whole-item cap to pommel 1,200, grip 1,375 and blade/guard
2,425, fitting the actual natural boundaries. Its visible result is 1,174/1,360/2,422.
The selected closed shadow result is 96/96/296. Its explicit `shadowPommel`
projected-loop method retains the measured opening with a variable-thickness,
96-triangle closed silhouette; it does not change visible geometry.

The firearm route caps the whole item at 37,500 visible / 500 shadow
(`contracts.FIREARM_ROUTE_BUDGET`; user, 2026-11-17: "raise the firearm cap to 37,500"; 15,000 before, and
10,000 before 2026-11-11), including active hidden placeholders. The shield route stays at 15,000 / 500
(`contracts.FIXED_ROUTE_BUDGET`). No firearm above 15,000 has been checked in the client yet; choose a
pistol's budget near the bottom of the firearm range and a rifle's by its size. Shipped profiles under the cap stay valid. SMG/rifle slot reservations exist; no subtype size
thresholds or shadow budget increases have been established. Preserve historical profiles and receipts;
derive a fresh profile/manifest for future processing. New targets confer no geometry,
native, client or production approval.

The optional 768/200K source export is an explicit donor trial, not a runtime
budget or evidence that narrow openings survive. Retain the raw source regardless.
`sourceExport` requires `remeshResolution` and `targetFaceCount`; optional `signMode`
selects `udf` or `sdf`, and boolean `manifold` requires explicit `sdf`. Omitted
options preserve the frozen headkit export recipe. Conditional Comfy options must
use its scalar selector and flattened sub-widget keys. A source with non-manifold
edges or invalid vertex links is rejected before further UV/bake work, even when
its renders look acceptable. The Cougar UDF trial failed that physical gate.

Unwrap after fitting/splitting/reduction. Bake the **fitted textured donor** onto the
final atlas at4K, with profile-controlled cage/ray distances. Inspect unpadded masks:
visible misses fail, geometrically identified internal cut caps use an explicit colour,
and only empty atlas padding is extended. Derive 2K/1K/512. The runtime diffuse of a new
contract is 2K (user, 2026-11-15: "also up all items to 2k"; `contracts.NEW_ITEM_TEXTURE_SIZE`,
written by `drive contract`); a contract written before that keeps its 1K, and the firearm
package route takes either. The atlas gutter and coverage gates run at the contract's size.
The atlas is packed at twice the runtime size, so a 2K item's island padding is measured in 2K texels (a 1K
item's layout is unchanged); the Mace went from 0.484 to 0.532 useful coverage at 2K. `processing.textureSharpen`
(`{radius, amount}`: 0.3-2 texels, amount up to 1) is an optional unsharp mask on each derived map after the box
filter; the 4K bake is never sharpened. It is off unless a manifest sets it, and a look approval decides a default.
`processing.metal` (`{darken, reflection}`) uses the donor stage's metallic map, pinned as the `donorMetallic`
input (`maps/metallic-4096.png` beside the textured donor) and baked onto the final parts in a second pass over
the colour bake's rays. `darken` (0.3-1) is the linear colour factor on full metal: the generator gives metal a
bright albedo, which the game shows as pale steel because it has no metal shading (Defiance T-250, 2026-11-17:
0.40-0.55 brought its receiver back to the reference's gunmetal). `reflection` (0-0.6) lowers the texture's alpha
on metal, which the game reads as its environment-map mask, as the base game's metal textures do; with it the
derived maps are RGBA, the native TGA keeps the alpha and its DDS twin is DXT5. A `.txi` beside it names the
environment map (`envmaptexture chrome1`): without one the game shows the alpha as transparency. Zero writes no alpha. Both are
off unless a manifest sets them, and the in-game look of a reflection strength still needs a client check.
No original appearance-field sampling at transformed coordinates is permitted.

Rendering uses four CPU threads, matched clay/textured views and measured native icon
dimensions. The exporter writes separate visible and closed outward shadow meshes.
Native compilation uses the maintained isolated compiler and fixed-string sanitizer;
decoded corners, normals, UVs and shadow geometry must roundtrip. HAK hashes must
exactly match packaged resources.

## Private client fixture and acceptance

Runtime verification inventories active interpreter/import roots and hashes executable
sources, native libraries, configuration, kernel/compiler inputs and loaded module
origins. Inactive base-interpreter site-packages, documentation, sample images and
distribution RECORD listings are excluded. Fresh membership and byte hashes remain
required; no timestamp cache substitutes for a byte check. Comfy source membership,
complete startup execution proof and retained live code checks remain separate gates.
Compiled expected-code hashes may be reused only for identical source bytes.

Generation requests retain the server runtime attestation. Its bytes are verified
inside Comfy at preparation and again under the shared submission lock; the client
and launcher do not consume a duplicate copy of that inventory. Client assets,
selected checkpoint pins and source inputs retain before/after checks. Use
`itemkit inputs --stage calibrate|geometry|appearance|export` to freeze only checkpoints
selected by that stage. The trial ledger and 45-minute job deadline still apply.

Pin `fixtureTemplate` (an isolated Human test module), `maleCreature` and `femaleCreature`
(Human UTC donors), and `nwscript` in the processing manifest before starting the CPU
chain. Bind each dependency HAK explicitly in `fixtureHaks`. The fixture clones these
inputs into its own user directory, adds the candidate item/HAK, and creates both actors.
Its entry script requests equipment; script execution alone is not a fit/attack pass.

Inspect both Human bodies in front/rear/side views, idle, walk, run, equip/unequip,
actual attacks, shadows, gloves/armor and supported shield/off-hand combinations.
Record specific responding-client observations, screenshot pins and log pins for
every matrix row. Use `run --stage client --evidence EVIDENCE` with the unchanged
processing manifest; include the evidence and nested files via `inputs --extra`.
The evidence must match the exact module, candidate HAK and all fixture HAKs.
`clientValidated` and `productionAccepted` are distinct; no command grants production
acceptance. Publication/promotion requires the user's explicit approval.

Unqualified firearm/Sling profiles remain blocked. The separate pistol adapter
supports the explicit multipart/Color contract above; synthetic native qualification
does not validate a generated pistol or observed ammunition/animation behavior.
The shield route (`tools/itemkit/shield_native.py`: `shield-inputs`, `shield-prepare`,
`shield-native`) is implemented and Riot Shield (`srn_weapon/sr800e341u.uti`) is published.
Multiview qualification, tinting and other player appearances remain deferred.
