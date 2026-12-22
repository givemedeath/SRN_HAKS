# Releasing SRN_HAKS

A release is the set of packs the server, the Toolset, SRN_WORLD and players all use. It is a tag on a commit in
`main`, and a GitHub Release holding every pack in `hakbuilder.json` that `tools/release-exclusions.json` does not
leave out (34 of 39 today), the talk table, `release.json` and `SHA256SUMS`.

## What makes one

`.github/workflows/release.yml` runs `tools/release_haks.py` when a tag `vMAJOR.MINOR.PATCH` (optionally with a
`-suffix`) is pushed:

1. It refuses a tag on a commit that is not in `main`, and a tag that already has a release or draft.
2. It builds every pack in `hakbuilder.json` except those `tools/release-exclusions.json` names, with the same
   `nwn_erf` arguments as `tools/Build-Haks.ps1`, copies lists included, reopens each archive and checks its inventory
   against the files git tracks. A pack folder holding any other file, ignored ones included, is refused. It builds
   the talk table as `tools/Build-Tlk.ps1` does. It refuses a pack that holds a resource of the same name as one in an
   excluded pack, or any file of a type `resourceTypes` in the exclusions bars (`.bmu`, the music).
3. It sets each archive's ERF build date (header bytes 32 to 39) to the commit's committer date, so a rebuild of the
   same commit on any day gives the same bytes. SR_NWN's `ops/pack/build-srn-haks.ps1` uses the same rule, so its
   catalog hashes for a commit equal the release's for every pack without a copies list. SR_NWN does not apply
   copies lists, so its `srn_parts` would differ.
4. It builds everything twice from clean and refuses the release if any byte differs, and refuses any archive of
   2 GiB or more (GitHub's limit for one release asset).
5. It reads the finished folder back (`--check`, below) and refuses it if an excluded pack is in it.
6. It attaches the files to a **draft** release, whose notes give the pack count and name each pack left out with its
   reason. Nothing is published by the workflow.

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

`tools/release-exclusions.json` names packs that never go into a release, each with its reason:

- `srn_t_sjm01`, `srn_t_vac01`, `srn_t_vmp01` and `srn_t_vmr01`, the four IP-referencing tilesets SR_NWN refuses
  (SR_NWN D402 item 2).
- `srn_music`, by the operator's decision of 2026-12-22. `v0.1.0` was built before it and holds the pack, so that
  draft is not to be published; `--check` refuses it.

Remove an entry only when its reason no longer holds, for example once the operator clears that pack for export. Each
entry also has an `export-ignore` line in `.gitattributes`, which keeps the pack out of the source archives GitHub adds
to every published release, and out of GitHub's "Download ZIP", so build local packs from a clone.

What the check cannot see: a tileset file moved out of its excluded pack, or a copy under another name, looks like any
other file. Only the music is barred by type. A pull request that only adds a barred file to a pack is not stopped; the
full run on `main` and the release build are.

An excluded pack stays in this repository, and `tools/Build-Haks.ps1` still builds it. Without `srn_music`, rows
190-194 and 201-337 of `srn_2da`'s `ambientmusic.2da` name tracks that no released pack holds. The rows stay, so that
no later row changes its number; an area made for a release must not use them. The test modules that mount
`srn_music` (`test-modules/mdrnee_tilesets`, `test-modules/srn_gallery`) need a local build.

## Checking a finished release

```
gh release download v0.1.1 --repo givemedeath/SRN_HAKS --dir ../release-check
python tools/release_haks.py --check ../release-check
```

Run it in a git checkout with the pinned tools bootstrapped (`tools/Bootstrap-Tools.ps1`). The download is about 14 GB.
The check refuses the folder when an excluded pack is in `release.json`, `SHA256SUMS` or the folder itself, when a pack
holds a resource of an excluded pack, when the pack list is not `hakbuilder.json`'s without the exclusions, when a file
is not the one `release.json` describes, or when `release.json` says it is no whole release (a `-dryrun` tag may be a
part of one). It goes by the lists of the checkout it runs in, so a draft built before a pack was excluded is refused.

## Making a release

1. Choose the commit in `main`. The workflow, the script and the exclusions run as they are at that commit, so a tag on
   one older than an exclusion ships the pack: for `srn_music`, take the merge that added its exclusion or a later one.
   Tag it: `git tag v0.1.1 <commit>` then `git push origin v0.1.1`.
2. Wait for the Release workflow. A full build takes the pack sources (about 13 GB of archives) twice.
3. Open the draft release. Check the table of files, and the packs its notes say were left out, against what you
   expect to ship. The workflow has already checked what it uploaded; run `--check` on a download (above) if a file was
   added or replaced by hand since, or a pack was excluded after the tag.
4. Record the asset-rights clearance for this release where you keep it, then publish the draft. SRN_WORLD's import
   asks for the clearance date the first time it sees a release (`--clear-release YYYY-MM-DD`).
5. Hand `release.json` to the consumers: SRN_WORLD's import, SRN_SPRAWLER's tileset, door and marker pins (the import
   takes only exports pinned to the release's commit), and SR_NWN's `content/haks/catalog.json` and
   `content/world/world-pin.json` pins. Every archive's hash changes with the tag's commit date, even where its
   resources do not.

The repository is public, so a published release is public. A pushed tag that has not been published is a draft
only you can see.

## Dry runs

A pull request that changes the workflow, `tools/release_haks.py` or `tools/release-exclusions.json` builds three packs
twice, checks the folder and uploads `release.json` and `SHA256SUMS` as an artifact. The Actions tab's **Run workflow**
button does the same for the packs you name, or for every pack not excluded when the list is empty; it gets the release
job's disk space and time limit for that. A dry run never makes a release.

Locally, with the pinned tools bootstrapped (`tools/Bootstrap-Tools.ps1`):

```
python tools/release_haks.py --tag v0.0.0-dryrun --output ../release-out --pack srn_2da --pack srn_door
```

The checkout must be clean and the output folder outside the repository and empty.
