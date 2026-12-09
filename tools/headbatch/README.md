# Headbatch Orchestration

## Overview
Orchestrates multi-head generation, GPU inference, stage progression, and automated spooling through `headkit` on local workstations. Headbatch manages per-head directory lifecycles, enforces runbook invariants and submission limits, supervises GPU memory budgets, provides auto-advancement for numerical gates, and generates client trial modules. Machine paths are strictly isolated in external `workspace.json` configurations.

## Interface
### Subdirectories & Component Blueprints
- [Headbatch Compatibility](./compat/README.md): Runtime compatibility shims, ComfyUI safetensors loader probe, and VRAM limit supervisor.
- [Headbatch Review Tools](./review/README.md): Read-only visual review tools, contact sheet generators, and stage diagnostic scripts.

### CLI Entry Point & Pipeline Execution
- [`run_headbatch.py:main()`](./run_headbatch.py#L151-L228): Top-level CLI entry point managing `setup`, `reference-check`, `manifest`, `components`, `ownership`, `run`, `gpu`, `gpu-camera`, `gpu-review`, `design`, `trial-spec`, `trial`, `client`, `spool`, `presets`, `status`, `review`, and `env` subcommands.
- [`run_headbatch.py:review(workspace, tool, arguments, slot)`](./run_headbatch.py#L22-L32): Executes a diagnostic review tool from `./review/` within the workspace environment and optional CPU slot lease.

### Workspace & Execution Management
- [`workspace.py:Workspace`](./workspace.py#L30-L171): Encapsulates workspace paths, tool bindings, slot allocation, and isolated Python subprocess environments.
- [`workspace.py:prefix(race, gender)`](./workspace.py#L25-L26): Maps race and gender combinations to NWN model prefixes.
- [`races.json`](./races.json): Race table (letters, appearance rows, race IDs), compact stock fit-head defaults, and design palette names.
- [`workspace.example.json`](./workspace.example.json): Example local `workspace.json` schema with runtime bindings, reference paths, ComfyUI limits, and NWN client settings.
- [`launcher.py:run_stages(workspace, args)`](./launcher.py#L126-L177): Executes stage sequences sequentially with timing metrics and guard verification.
- [`launcher.py:run_gpu(workspace, head, extra)`](./launcher.py#L306-L390): Launches GPU calibration, geometry, or appearance jobs under GPU host leasing.
- [`launcher.py:cpu_slot(workspace)`](./launcher.py#L81-L83): Context manager acquiring exclusive CPU slot lease.
- [`launcher.py:gpu_host_lease(workspace)`](./launcher.py#L87-L96): Context manager securing host-wide GPU execution lease.

### Head Setup & File Management
- [`head_setup.py:set_up(workspace, head, design, ...)`](./head_setup.py#L400-L495): Initializes a head folder from a design receipt, sets up neck cut parameters, and records approval.
- [`head_setup.py:write_manifest(workspace, head)`](./head_setup.py#L145-L149): Generates and writes `manifest.json` synthesizing design receipts, overrides, and GPU outputs.
- [`head_setup.py:revise_clay(workspace, head, replacement_clay, approval)`](./head_setup.py#L274-L275): Replaces geometry clay while preserving GPU ledger history.
- [`body_necks.py:ensure(workspace)`](./body_necks.py#L89-L98): Builds and verifies body-neck reference models for `mesh.neck.cut` from the repository's `srn_body` pack.
- [`reference_record.py:check(head, record, output)`](./reference_record.py#L40-L62): Validates hash-bound external reference intake records and optional measured pairs (evidence only, never visual approval).
- [`head_files.py:write_json(path, data, fresh=False)`](./head_files.py#L12-L17): Atomically writes formatted JSON via temporary file rename.
- [`head_files.py:state(head)`](./head_files.py#L47-L49): Inspects head directory to determine pipeline stage completion state.
- [`head_files.py:fit_matrix(head)`](./head_files.py#L77-L85): Loads reviewed 4x4 coordinate transformation matrix from `fit/matrix.json`.

### Pipeline Invariants & Safety Guards
- [`guards.py:Refused`](./guards.py#L23-L24): Exception raised when a safety precondition fails before dispatch.
- [`guards.py:geometry_cap(head)`](./guards.py#L202-L211): Enforces submission limits (maximum 5 submissions per model).
- [`guards.py:head_lock(head)`](./guards.py#L313-L315): Context manager acquiring file-based mutual exclusion lock on a head directory.
- [`guards.py:only_spooler(workspace)`](./guards.py#L331-L338): Ensures single active spooler process across the workspace.
- [`guards.py:crlf_in_pinned_code(path)`](./guards.py#L54-L58): Rejects files containing CRLF line endings in pinned source directories.
- [`guards.py:clean_stray_bytecode(directory)`](./guards.py#L61-L80): Cleans orphan `__pycache__` and `.pyc` files.

### GPU Contract & Job Management
- [`gpu_inputs.py:freeze(head, stage)`](./gpu_inputs.py#L8-L11): Verifies the runner's prepared dependency closure before GPU consumption.
- [`gpu_contract.py:review_geometry(head, attempt, approval)`](./gpu_contract.py#L200-L214): Records explicit human approval for a geometry attempt.
- [`gpu_contract.py:require_geometry_review(head, attempt)`](./gpu_contract.py#L216-L226): Asserts geometry approval receipt exists before downstream unwrap/bake dispatch.
- [`gpu_contract.py:validate_geometry(head, attempt)`](./gpu_contract.py#L186-L192): Verifies bounding boxes, triangle count limits, and manifoldness.
- [`gpu_job.py:calibrate(comfy, head, seed)`](./gpu_job.py#L205-L268): Executes ComfyUI camera and depth calibration graph.
- [`gpu_job.py:geometry(comfy, head, seed, options)`](./gpu_job.py#L342-L357): Generates GLB shape, validates bounds, and records attempt ledger.
- [`gpu_job.py:appearance(comfy, head, seed)`](./gpu_job.py#L372-L385): Generates multi-view diffuse and normal appearance textures.
- [`resource_budget.py:Watchdog`](./resource_budget.py#L88-L112): Background thread monitoring GPU VRAM against configured thresholds.

### Spooling, Presets & Client Trials
- [`spool.py:Spool`](./spool.py#L42-L502): Auto-advance engine that advances eligible head stages, automatically passing numerical gates and pausing for visual reviews.
- [`presets.py:apply(workspace, head, uv_only, floor_review)`](./presets.py#L109-L114): Applies planned neck-cut slope, reach, and UV margins to `overrides.json`.
- [`trials.py:write_spec(workspace, race, version)`](./trials.py#L124-L161): Generates client test module specification JSON for both sexes of a race.
- [`trials.py:build(workspace, name, version)`](./trials.py#L214-L217): Compiles client trial HAK and module files.
- [`trial_sizing.py:main()`](./trial_sizing.py#L52-L73): Sizes a retained, reviewed compact-reference Troll export for a local trial against the Troll allowance.
- [`client_capture.py:Watcher`](./client_capture.py#L190-L276): Captures unattended screenshots of the private head client, filed against exact log events.

- [client_trial.py](./client_trial.py): Holds CPU/GPU leases through the owned private client lifetime; enforces window/FPS, memory and time limits; closes the child on startup/receipt failures; archives each finished session log.
- [stock_materials.py](./stock_materials.py): Validates the installed stock organic material bytes before a client trial.
- [review/fitassembly.py](./review/fitassembly.py): Shows the bound torso and neck with the stock reference and exact fit attempt.
- [publish_library.py](./publish_library.py): Stages client-reviewed library heads into `srn_head` with their exact reviewed bytes, client galleries (crop boxes in [library-crops.json](./library-crops.json)) and a portable manifest, and verifies built HAKs against manifests. See [head-library-publication.md](../../docs/heads/head-library-publication.md).

## Invariants
- Machine-specific filesystem paths must reside solely in `workspace.json` and never in committed repository files.
- Geometry submissions are strictly capped at 5 attempts per head (`guards.geometry_cap`); model identity and prior attempts must never be reset to gain extra submissions.
- Stages require explicit prerequisite approvals (`guards.approved_attempt`, `gpu_contract.require_geometry_review`); visual gates are never bypassed or auto-approved.
- All file writes to head manifests and receipts must be atomic (`head_files.write_json`).
- Only a single spooler instance may run in a workspace at any time (`spool.lock`).
- Source code in pinned runtime trees must use LF line endings and be free of stray bytecode (`__pycache__`, `.pyc`).

## Side Effects
- Mutates head directories by creating attempt artifacts, receipts, manifests, and `.lock` files.
- Spawns child processes executing Python tools, ComfyUI client jobs, and NWN packaging tools.
- Sends HTTP requests to local ComfyUI endpoints (`/prompt`, `/history`, `/view`, `/interrupt`).
- Appends execution timing records to `{workspace}/timing.log`.
- Builds compiled NWN trial modules (`.mod`) and HAK archives (`.hak`).
- `publish_library.py stage` writes `srn_head` resources, gallery JPEGs and a manifest into the repository checkout it is given (or under `--out` with `--dry-run`).

## Verification
- Run: `pytest tools/headbatch`
