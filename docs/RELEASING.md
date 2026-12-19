# Releasing SRN_HAKS

A release is the set of packs the server, the Toolset, SRN_WORLD and players all use. It is a tag on a commit in
`main`, and a GitHub Release holding every pack in `hakbuilder.json`, the talk table, `release.json` and
`SHA256SUMS`.

## What makes one

`.github/workflows/release.yml` runs `tools/release_haks.py` when a tag `vMAJOR.MINOR.PATCH` (optionally with a
`-suffix`) is pushed:

1. It refuses a tag on a commit that is not in `main`, and a tag that already has a release or draft.
2. It builds every pack in `hakbuilder.json` except those `tools/release-exclusions.json` names, with the same
   `nwn_erf` arguments as `tools/Build-Haks.ps1`, copies lists included, reopens each archive and checks its inventory
   against the files git tracks. A pack folder holding any other file, ignored ones included, is refused. It builds
   the talk table as `tools/Build-Tlk.ps1` does.
3. It sets each archive's ERF build date (header bytes 32 to 39) to the commit's committer date, so a rebuild of the
   same commit on any day gives the same bytes. SR_NWN's `ops/pack/build-srn-haks.ps1` uses the same rule, so its
   catalog hashes for a commit equal the release's for every pack without a copies list. SR_NWN does not apply
   copies lists, so its `srn_parts` would differ.
4. It builds everything twice from clean and refuses the release if any byte differs, and refuses any archive of
   2 GiB or more (GitHub's limit for one release asset).
5. It attaches the files to a **draft** release. Nothing is published by the workflow.

## release.json

The file SRN_SPRAWLER's world import reads (`docs/designs/world-module-repo.md` there, "The release file"):

| Field | Meaning |
|---|---|
| `tag`, `commit` | The tag and its 40-character commit. |
| `packs` | `{file, sha256, bytes}` for each pack, in mount order. |
| `talkTable` | `{file, sha256, bytes}` for `srn.tlk`. |
| `mountOrder` | Mount order is `hakbuilder.json` order, first pack highest priority. It matters: some packs hold resources of the same name with different bytes, and the first one listed wins. |
| `complete`, `doubleBuild` | `true` for a release. A dry run on some packs says `false`, and is no release. |
| `excluded` | `{pack, reason}` for each pack `tools/release-exclusions.json` leaves out. |
| `buildDateUtc`, `tools` | The ERF build date and the neverwinter.nim version and binary hashes that built it. |

## Packs a release leaves out

`tools/release-exclusions.json` names packs that never go into a release, each with its reason. It starts with the
four IP-referencing tilesets SR_NWN refuses (`srn_t_sjm01`, `srn_t_vac01`, `srn_t_vmp01`, `srn_t_vmr01`; SR_NWN
D402 item 2). Remove an entry only when its reason no longer holds, for example once the operator clears that pack for
export.

## Making a release

1. Choose the commit in `main`, and tag it: `git tag v0.1.0 <commit>` then `git push origin v0.1.0`.
2. Wait for the Release workflow. A full build takes the pack sources (about 13 GB of archives) twice.
3. Open the draft release. Check the table of files against what you expect to ship.
4. Record the asset-rights clearance for this release where you keep it, then publish the draft. SRN_WORLD's import
   asks for the clearance date the first time it sees a release (`--clear-release YYYY-MM-DD`).
5. Hand `release.json` to the consumers: SRN_WORLD's import, and SR_NWN's `content/haks/catalog.json` pins.

The repository is public, so a published release is public. A pushed tag that has not been published is a draft
only you can see.

## Dry runs

A pull request that changes the workflow or `tools/release_haks.py` builds three packs twice and uploads
`release.json` and `SHA256SUMS` as an artifact. The Actions tab's **Run workflow** button does the same for the packs
you name, or for every pack not excluded when the list is empty; it gets the release job's disk space and time limit
for that. A dry run never makes a release.

Locally, with the pinned tools bootstrapped (`tools/Bootstrap-Tools.ps1`):

```
python tools/release_haks.py --tag v0.0.0-dryrun --output ../release-out --pack srn_2da --pack srn_door
```

The checkout must be clean and the output folder outside the repository and empty.
