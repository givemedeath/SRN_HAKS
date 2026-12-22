# Tools Blueprint

## Overview
Shared toolchains, pipeline runners, test selection engines, and batch orchestration systems for Neverwinter Nights content generation, body phenotyping, garment rigging, character head modeling, and equipment packaging.

## Local Interface & Invariants
- `shared_tools.py`: `resolve_tool`, `resolve_addon`, `resolve_runtime`, `retirement_audit` - Shared cross-worktree binary resolver and migration auditor.
- `test_impact.py`: `catalog`, `select`, `balance`, `run_tests` - Dependency-aware change selection and test impact catalog manager.
- `ci_scope.py` / `ci_result.py`: CI scope classification (`ci-scope.json`) and test result aggregation helpers.
- `combat_release_manifest.py` / `test_combat_release_manifest.py`: Weapon, shield, and equipment release manifest builder and closure verification suite.
- `thin_walls.py`: Thin-wall geometry check helper.
- `release_haks.py` / `test_release_haks.py`: Tagged release builder and checker: every pack `release-exclusions.json` does not leave out and the TLK built twice with fixed ERF dates, plus `release.json` for SRN_WORLD's import (`docs/RELEASING.md`).
- `replace_archive.py`: `replacing` - Builds an archive in a folder beside the existing file and renames it over that file, never writing into it: it may be a hard link to a retired worktree's archive. Every Python builder that rebuilds an archive in place uses it.
- `SrnTools.psm1`: PowerShell module defining `Resolve-SrnRealPath`, `Test-SrnWithin`, `Get-SrnWorktrees`, `Assert-SrnDurablePath`, `Get-SrnToolsRoot`, `Resolve-SrnTool`, `Register-SrnToolUse`, and `Resolve-SrnRuntime` (all except `Get-SrnWorktrees` exported).
- `SrnHaks.Common.psm1`: Shared PowerShell helpers for HAK building, copies manifests (`Get-SrnHakCopies`), tool resolution, and repository validation.
- Build, verification, and import PowerShell scripts: `Bootstrap-Tools.ps1`, `Build-Haks.ps1`, `Build-Tlk.ps1`, `Test-Repository.ps1`, `Allocate-StrRef.ps1`, `Import-Hak.ps1`, `Import-Tlk.ps1`, `Analyze-ItemHak.ps1`, `Analyze-ItemBlueprintErf.ps1`, `Stage-ItemMatches.ps1`, `Build-MdrneeTilesetTestModule.ps1`, `Invoke-NwnCrunch.ps1`, `Invoke-NwnMdlComp.ps1`, `Invoke-SrnRetirementAudit.ps1`, `Resolve-MdrneeTextureResolution.ps1`, and `Resolve-MdrneeEquivalentTextures.ps1`.

## Subdirectories & Boundaries
- [armorkit](./armorkit/README.md) - Modular armor and clothing parts: part registry, `parts_*.2da` table generation, measured seam contract and head envelopes, and isolated game-client fixtures.
- `envkit` - Environment prop and tile-group generation, onboarding, library blueprints, light switching, and additions catalog tooling.
- [headbatch](./headbatch/README.md) - Multi-head batch orchestration, GPU inference pipeline, stage progression, submission budgeting, and client trial module builder.
- [headkit](./headkit/README.md) - Character head creation, fitting, UV unwrapping, texturing, quality gate verification, and NWN native model compilation toolkit.
- [heads](./heads/README.md) - Production pipeline, landmark similarity fitting, neck closure audits, and native asset export toolchain for Neverwinter Nights character heads across a 200-head roster and 7 acceptance gates.
- [import-profiles](./import-profiles/README.md) - JSON import specifications for MDRNEE audio, item, placeable, tile, and talk table assets.
- [itemkit](./itemkit/README.md) - Single-image 3D generation, fitting, UV atlasing, texture baking, shadow proxy generation, inspection fixtures, and native equipment packaging for Neverwinter Nights: Enhanced Edition.
- `pbr` - Cross-pack PBR material generation, verification (`check.py`), and companion texture tooling.
- [phenomorpher](./phenomorpher/README.md) - Intermediate blueprint and runner harness for PhenoMorpher body fitting and armor adaptation.
- [phenotypes](./phenotypes/README.md) - Purpose-built phenotype tools for part generation, rig retargeting, volume-conserving RBF mesh refinement, joint connector auditing, material baking, native compilation, and client preflight verification.
- [robes](./robes/README.md) - Automated pipeline for generating, inspecting, fitting, skinning, and packaging custom NWN robes and garments for Human male phenotype 0 (pmh0) via Meshy AI, Blender, and NWN toolchain fixtures.
- [skykit](./skykit/README.md) - Dynamic skyboxes: keyed land panoramas, an animated sky shader (clouds, stars, moon, storm), sky dome models, `skyboxes.2da` rows, GL previews and a client fixture.
- [tailorkit](./tailorkit/README.md) - Procedural clothes built from the body itself (the street vendor): garment shells, Blender cloth drape, boots on a last, belt-slot apron with a dangly towel, a ballcap on the neck slot; builds on armorkit's foundation.
- `tilekit` - Tileset restyle, material, geometry, walkmesh, compilation, and client-review tooling.
- `vendor` - Pinned vendored legacy executables (`nwnmdlcomp`, `nwn_crunch`).

## Verification
- Run: `pytest tools/`
