# PhenoMorpher Blueprint

## System Overview

PhenoMorpher is the project's maintained Python toolkit for measuring NWN bodies,
making conservative phenotype proposals and transferring static modular clothing.
Version 1.0 packages the established numerical backends behind a stable CLI/API.
It uses NumPy and Pillow; it adds no service, automatic landmark detector or new rig
system. The [shipped Human bodies](https://github.com/givemedeath/SRN_HAKS/pull/42)
provide the donor assets. The [full phenotype body release](https://github.com/givemedeath/SRN_HAKS/pull/45)
is packaged separately; its manifest and assets are not included in this toolkit.

## Subdirectories & System Boundaries
- [phenomorpher](./phenomorpher/README.md): Core toolkit package providing the public API (`phenomorpher.api`), managed CLI dispatch (`phenomorpher.cli`), input declaration (`phenomorpher.inputs`), and numerical engine backends (`phenomorpher.engine`).

## Local Interface & Invariants
- **Local Interface**:
  - `[finalize_runtime.py:finalize]`: Finalizes a CPU-only Python shared tool migration receipt from a valid doctor smoke run.
  - `[finalize_runtime.py:verify_doctor]`: Enforces exact doctor launch command, local package Python/JSON input freezing, and loaded package source origin verification.
  - `[finalize_runtime.py:pin]`: Computes path and sha256 pin for runtime tracking.
  - `[run.py:main]`: Managed repository execution wrapper dispatching via `launch_shared_tool.py` with pre-frozen inputs and thread capping.
  - `[run.py:consumed]`: Gathers all package files and dynamic command inputs for frozen launch verification.
- **Local Invariants**:
  - `[finalize_runtime.py:verify_doctor]`: Doctor command must match `['-B', '-m', 'phenomorpher', 'doctor']`; all local package Python and JSON inputs must be frozen at current sha256 hashes; refuses altered or external package sources.
  - `[finalize_runtime.py:finalize]`: Output receipt destination must not already exist; smoke interpreter must match bound runtime toolchain; smoke checks must have passed.
  - `[run.py:main]`: Thread concurrency is capped at four threads (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS = '4'`); launches must be isolated with fresh outputs.

## Global Invariants
- Model roots must remain at the origin with zero rotation, scale, or animation keying.
- Connector tapers must form continuous slopes without shelves, cuff ledges, or pinches.
- Sound joints and natural motion take priority over character proportions or stature.
- Offline tests and geometry proposals create no reference approval, anatomy approval, native/client validation, or production acceptance.

## Global Side Effects
- `[run.py:main]`: Generates temporary input declaration files and dispatches subprocesses via `launch_shared_tool.py`.
- `[finalize_runtime.py:finalize]`: Writes migration receipt `.json` to disk.
- CLI data runs generate compiled models, downsampled textures, and audit receipts in fresh output directories.

## System Verification
- Run: `pytest tools/phenomorpher`

## Setup and entry point

Use bundled workspace Python on desktop, never the Windows Store shim. CI uses
its explicit Python installation. Installed Python/Blender/NWN paths and local
bindings remain ignored. Read [shared tooling](../../docs/shared-tooling-and-workflow.md)
and create a fresh runtime binding and passed migration for this checkout.

For a Python-only migration, use the shared launcher in `--migration-smoke`
mode to run `-B -m phenomorpher doctor`, with `PYTHONPATH` set to this package
and an explicit input list containing its Python/JSON sources. Then finalize
that real smoke using:

```text
<workspace-python> -B tools/phenomorpher/finalize_runtime.py
  --toolchain .tmp/runtime.json --smoke .tmp/pheno-migration-smoke
  --output .tmp/pheno-migration.json
```

The finalizer requires the exact doctor command, all local package Python/JSON inputs,
and byte-matched loaded package origins. It verifies the interpreter and frozen helper/input
hashes. This CPU-only migration cannot authorize Blender, native export or client
work. For an existing wider migration, continue to use its explicit scope.

Optional installation: `<workspace-python> -m pip install --no-deps ./tools/phenomorpher`.
Help/version work without a runtime binding:

```text
<workspace-python> tools/phenomorpher/run.py --help
<workspace-python> -m phenomorpher --help
```

Data runs use the managed repository runner. It enumerates the actually consumed
files and code, dispatches through `launch_shared_tool.py`, freezes hashes before
the run and verifies them afterward. It reuses that one per-launch snapshot for
managed asset checks; there is no persistent timestamp cache. Preview/BLAS work is
capped at four threads. Every launch and artifact destination must be fresh.

```text
<workspace-python> -B tools/phenomorpher/run.py
  --toolchain .tmp/runtime.json --migration-receipt .tmp/migration.json
  --launch-output .tmp/pheno-doctor -- doctor

<workspace-python> -B tools/phenomorpher/run.py
  --toolchain .tmp/runtime.json --migration-receipt .tmp/migration.json
  --launch-output .tmp/pheno-check -- verify-assets
  --root . --manifest docs/phenomorpher/game-ready-assets.json
```

Join the displayed lines or use the shell's continuation syntax. The asset
manifest becomes available when the body PR is checked out or merged; the tool
PR can be installed/tested independently. Never guess a newest-looking artifact.

## Commands and inputs

Spell every option in full, once (list options such as `--slot` or `--input` repeat), with its value as the
next argument: abbreviations, `--name=value` and repeated single options are refused, so the declared inputs are
exactly the files the command reads.

| Command | Consumed input | Output |
|---|---|---|
| `doctor` | Code and bound Python runtime | Numerical/raster smoke and library versions |
| `catalog` | Body release manifest | Target IDs, slots, prefixes and approved bind stature |
| `verify-assets` | Manifest and every declared runtime resource | Exact hash/length verification |
| `native-info` | One rigid native/ASCII model | Node/mesh counts and available source attributes |
| `measure` | Pinned rig/part assembly sidecar | Four 2 mm/px masks, exact geometric dimensions and raster metadata |
| `candidate` | Typed geometry/frame/native-motion bundle and soft guides | Frozen first pass, morph proposal, connector report and neutral clay GLB |
| `replay` | Portable frozen reduction recipes and their source arrays | Independent exact reduced geometry replay |
| `convert-clothing` | Profile, source binding, ASCII garment and frozen body references | Fresh converted model and preservation receipt |
| `anim-library extract-stock` | Pinned `resman_cat`, installed game (`--no-ovr`; its key files and every model BIF are frozen as inputs) and seed models | Fresh stock-chain folder with `stock-models.json` hash pins |
| `anim-library inventory` | Body manifest, its rigs/carriers/textures/materials and the stock pins | Root chains, nearest clip owners, stock deltas, texture headers and usage |
| `anim-library build` | Body manifest rigs/carriers, stock pins, Fit/Large roots | Library ASCII, clip classification and restoration plan |
| `anim-library restore` | Plan, its ASCII and source carriers, EE-compiled library | Library with exact source controller and event bytes |
| `anim-library repoint` | One native root | Root with only its supermodel field changed |
| `compare-motion` | Body manifest rigs/carriers, stock pins, library and repointed root | Per-clip exact/inherited/authorized status and assembled drift |
| `downsample-textures` | Body manifest palettes, maps and materials | Fresh folder of 2:1-reduced textures above the size cap and a receipt |
| `adopt-runtime` | Adoption plan pins: base contract, libraries, roots, comparisons, texture receipt, stock | Staged pack files, next contract, retired list, inventory index and removal list; refuses a staged release that breaks the runtime rules |
| `verify-runtime` | Contract, its rigs/libraries/carriers and palettes/maps; optional stock pins | Runtime layout rules: no private carriers, stock-terminated chains, library parent and evidence, Fit/Large supermodel, model roots at the origin and unkeyed, textures at most 1024 px |
| `rebase-roots` | Contract, its rigs/libraries/carriers and palettes/maps | Fresh folder: offset-root rigs and libraries with the root offset folded into the direct root children (static positions and clip keys), the next contract (`--version`) and `root-rebase-receipt.json`; refuses rotated/scaled/keyed roots, disagreeing offsets, carriers keying the root, bytes outside the patched controllers, any bind or clip world-frame change above 1e-6 and a staged release that breaks the runtime rules |
| `audit-native` | One published binary model and its source (ASCII or binary) | Normalised clip controller and static rig (hierarchy, node types, bind transforms) comparison, quaternions up to sign |
| `sweep` | Contract, the targets' and donors' rigs, parts and head aliases; for motion also every rig and the stock pins | Per-body native, geometry, measurement and v16 connector (neck, penetration) report, optional motion connectors; an explicit `--clip` that a chain cannot resolve fails the run, and default clips that cannot are listed as unavailable |
| `retarget-v2` | Fit (and optional Large) `conversion.json`, stock `baseline.json`, the Human rig of that gender and the stock `a_fa`/`a_ba` chain | Fit-fitted carrier chain, Fit and Large roots naming its top carrier, and `retarget-v2.json` |
| `mdl-compile` | `--blender`, `--neverblender` add-on tree, `<converted>/ascii/*.mdl`, the lookup folders (`ascii`, `resources` except the binaries it writes, each `--resource-dir`); with `--cache <earlier converted folder>`, that folder's receipt and matching binaries (read only) | `<converted>/resources/*.mdl` and `native-compile.json`; every binary is audited against its ASCII source (header, hierarchy, bind transforms, clips). The output folder's own receipt is never reused; binaries are reused only from `--cache` when source, compiler and lookups match |
| `mdl-decompile` | `--blender`, `--neverblender`, each `--input` binary and its folder (skeleton lookup) | Fresh folder of ASCII models and `decompile.json` |
| `armor-extract` | Pinned extractor, `--blender` and `--neverblender`, installed game (`--no-ovr`; key files and the BIFs holding models and textures) | Fresh stock Human armour parts (ASCII), their textures, the textures their materials name, and fit references, with `stock-armor.json` pins |
| `armor-profiles` | Body manifest, its target rigs and bare parts, the stock inventory and its Human references | One scale/rotate/translate per target body and part, with residuals and anisotropy flags |
| `armor-convert` | Stock inventory and the selected Human parts, profiles, pinned NWNArmory, a style set | Calibrated Armory batch per body, corrected and renamed ASCII parts, `conversion.json` |
| `armor-publish` | Body manifest, `conversion.json` files each paired with its compile root (receipts and binaries) | The `srn_armor` pack folder and its hash-pinned contract |
| `verify-armor` | Armour contract and every pack resource | Exact pack inventory, hashes, lengths, native binaries and target-body names |

## Runtime release recipe (new or regenerated bodies)

Every PhenoMorpher step runs through `run.py` with fresh migration evidence. No step runs a module directly.

### Binary models: Blender + Neverblender

`mdl-compile`, `mdl-decompile` and `armor-extract` use the Blender 5.2 install and the Neverblender add-on
installed for it (4.5.1, bundling the cleanmodels v4.10.0 compiler/decompiler). One headless Blender process
(`--background --factory-startup --offline-mode`) handles a whole folder, which is far faster than one client
`compilemodel` launch per model, and the compiler zeroes string-field tails, so binaries carry no client process
memory (`armor-publish` still sanitizes and checks). Lookups use only the named folders: never the game install,
`NWN_ROOT` or `ovr`. Pass both paths explicitly (`--blender <Blender 5.2>/blender.exe`,
`--neverblender <Blender user scripts>/addons/neverblender`); they stay machine-local, and receipts pin the
executable hash and every add-on file hash. Unchanged sources with a receipt from the same compiler build reuse
their binaries.

cleanmodels writes no position/orientation controllers on the model-root node (the EE client did). Each compiled
binary is therefore decoded and compared with its ASCII source; a root offset or any other difference fails the
run before anything is published, so keep model roots at the origin. `tools/phenotypes/native_compile.py` (EE
client) receipts remain readable by `armor-publish` and `anim-library restore`; historical receipts are unchanged.

1. Run `retarget-v2 --fit-converted <fit> --large-converted <large> --baseline <stock baseline>`. It fits one carrier
   chain from the Fit body over `a_fa`/`a_ba`, and the Large root names the same top carrier. The carriers are an
   unpublished intermediate.
2. Compile the carriers and roots with `mdl-compile` and list them in an intermediate manifest. Keep that manifest as
   durable evidence.
3. Run `anim-library build` (with `--authorized-fit-clip` where approved), `mdl-compile` its `converted` folder
   (`--resource-dir` the extracted stock chain), then `anim-library restore`.
4. Run `anim-library repoint` for the Fit and Large roots, then `compare-motion` for each. Fit/Large authorizations
   apply to the Large comparison only; a Fit comparison given one is refused.
5. Run `downsample-textures` for every palette or map above 1024 px.
6. Run `adopt-runtime` with `baseKind: intermediate` for a new body, or `published` to replace a release. It refuses a
   staged release that breaks the runtime rules.
7. Run `verify-runtime` on the adopted contract, then `verify-assets` and the client review.

## Stock armour recipe (`srn_armor`)

Converts the stock Human armour parts onto the 16 non-Human bodies, which were built from the Human bodies
(plan and evidence: `docs/phenomorpher/clothing/`).

1. `armor-extract` the stock Human parts, then `armor-profiles` against the body manifest.
2. `armor-convert` once per Human source with its style set (`docs/phenomorpher/clothing/full-set-<source>.json`)
   and its four `--slot` bodies.
3. `mdl-compile` each body's `converted` folder.
4. `armor-publish` every conversion with its compile root, then `tools/heads/neck_tone.py garments --stock FOLDER` for
   the garment necks' textures, `verify-armor`, `Build-Haks -Pack srn_armor` and the client review.

An assembly sidecar is schemaVersion 1, kind `PhenoMorpher-assembly`, with `rig`
and `parts` hash pins. Paths resolve inside the explicit `--root`. Part keys use
NWN ownership: chest, pelvis, neck, head, bicepl/r, forel/r, handl/r, legl/r,
shinl/r and footl/r. Each pin has `path` and `sha256`. All mesh nodes and their
complete static hierarchy are evaluated; unsupported weighted/animated part
geometry fails explicitly. Models and reference guides use metres, +Z up and
+Y front. Masks are bind/rest measurements; runtime stature is unverified.
If head geometry is omitted, the result is labelled body-only and must not be
treated as full stature. Stock heads are installed-game inputs, not toolkit data.

A candidate bundle is schemaVersion 1, kind `PhenoMorpher-candidate-inputs`, with
`bindMeshes`, `bindFrames`, `motion`, `reference` and optional `policy`. Each
mesh must carry its original `sourceAttributes` from `read_attributes` for the
editable scene and exact companion archive. Use
`phenomorpher.api.save_recipe` to preserve numeric array dtypes. The `motion`
baseline must retain the explicitly accepted source skeleton and all six original
pause1/pause2/walk/run/nwkickl/nwkickr clips, source pins, root and carrier.
Bind the latest published same-gender Human Fit donor; retain the female
**hips level + original upper lean/breathing** baseline. Runtime paths belong in
ignored local input bundles, not the portable tool package.

The public API is `phenomorpher.api`: `fit_candidate`, `audit_connectors`,
`assemble`, `measure`, `cross_section`, `rasterize`, `read_attributes`,
`convert_text`, `verify_assets` and typed recipe I/O. `fit_candidate` freezes
per-part uniform scale, rotation and coordinated chain placement before computing
one smooth anatomy pass. Reference dimensions are soft preferences. Source motion
keys stay exact and Human Fit slugs automatically take the identity path.
Geometry/frame/recipe outputs are proposals; they do not modify published assets.

The candidate GLB is a **neutral diagnostic**, with display-only derived normals.
It is not a replacement for the separately frozen textured scene, material atlas,
native compilation or client gates. Source UV/topology/ownership remain in the
saved recipe. Manually refined Large chest generation/UV/baking continues through
the existing purpose-built part pipeline; this package does not reproduce the
generative service or every historical sculpting trial. Frozen reduction replay
reproduces the selected reduced geometry from retained masters and correspondence.

Clothing parts replace body parts on the rig. The converter retains nodes,
topology, UV/material ownership, complete transforms and authored tangent signs.
It rejects repeated, inherited, cyclic, animated or weighted conversions; robes
and cloaks need a separate bind-aware route. Solid joint overlap is expected.

## Policy, validation and maintenance

Sound joints and natural motion take priority over race/build character, stature
and closer reference agreement. Keep measurement uncertainty separate from design
flexibility; defaults are ±5% segment lengths and ±10% width/depth preferences.
A connector must slope continuously: visible shelves, cuffs and pinches block it.
Do not stack failed taper corrections, chase individual scanlines or use preview
IK to conceal unsuitable raw donor motion. Surface coverage/penetration checks
supplement minimum contact, and visual standing/worst-motion review remains required.

Run the complete package tests with:

```text
<workspace-python> -B -m unittest discover -s tools/phenomorpher/phenomorpher
  -t tools/phenomorpher -v
```

The [pre-publication review](REVIEW.md) records resolved implementation findings.
The [first review follow-up](review-followup-validation.json) and
[second review follow-up](review-followup-2-validation.json) cover later corrections.
The [third follow-up](review-followup-3-validation.json) verifies the migration doctor contract.
The [fourth follow-up](review-followup-4-validation.json) covers resolved-path inventory
uniqueness and coplanar section extents.
The [fifth follow-up](review-followup-5-validation.json) covers floating-point
coplanarity and current body-release links.
The original release [validation receipt](validation.json) records tests, real-asset smokes
and wheel isolation. `source-lineage.json` pins the adopted project modules; their
numerical algorithms are retained with package-relative imports. Historical
version suffixes inside `engine` are implementation lineage, not public commands
or instructions to resume rejected experiments. Windows font lookup and artifact
defaults are portable/environment-based. Only the three required measurement/file
utilities were extracted from the old generator; its service and historical stature
defaults are excluded. Native leaf attachment dummies retain separate internal
identities, including stock female duplicate Impact nodes. Internal modules are not a stable API.

Use source hashes and explicit recipes for reuse, rather than repeatedly rendering
unchanged controls. Preserve historical evidence. Run focused affected tests and
the complete helper suite when shared helpers change. Offline tests create no
reference approval, anatomy approval, native/client validation or production
acceptance. Keep those statuses separate in every handoff.
