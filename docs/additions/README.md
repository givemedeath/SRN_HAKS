# Additions to shared tables and tilesets

`catalog.json` in this folder lists everything the project has added, on top of what it imported, to two kinds of
shared game data:

- rows of `srn_2da/placeables.2da` (`placeables`)
- tiles and groups of a tileset's set file (`tileGroups` and `terrainTiles`)

An area names a placeable by its row number and a tile by its tile number, so a number once given is never changed
or given to something else. The catalog is the record of who has which number.

Imported rows are recorded separately, under `docs/imports/*-global-row-allocations.json`. The catalog starts where
the imports end: its `baseline` gives the last imported row of the table and the number of imported tiles and groups
of each tileset that has additions. Top-level keys are `baseline`, `placeables`, `tileGroups`, and `terrainTiles`.

## What repository verification enforces

`tools/Test-Repository.ps1` checks the catalog against the packs on every run, locally and in CI:

- every row of `placeables.2da` above the baseline is in the catalog, with the same model and label, and the rows
  run on without a gap
- every group above a tileset's baseline is in the catalog, with the name, size, tile numbers and tile models the
  set file gives it, and every tile above the baseline belongs to one of those groups or to a terrain's entry
- no row and no group has two entries
- every model with a glow map has its whole lights-out set in its pack, and its entry names it under `lights`
- every listed model (`.mdl`), tile walkmesh (`.wok`) and blueprint (`.utp`) is a file of the pack the entry names
- nothing is listed that the packs do not have

A row or tile added without its entry fails verification, and so does an entry left behind.

## Adding placeables

1. Give the model a `placeable` entry in its game set (`tools/envkit/sets/*.json`): a label, a sound row and, for a
   blueprint, a palette `category`.
2. `python -B -m tools.envkit game ...` converts the model.
3. `python -B -m tools.envkit placeables ... --provenance "<PROVENANCE.md section>"` copies its files into
   `srn_envprop`, appends its row after the table's last row and writes its catalog entry. A building's placeable goes
   into `srn_envbuild`: give `--pack srn_envbuild` to this command and to `blueprints`, `packed`, `relight` and `withdraw`.
4. `python -B -m tools.envkit blueprints ... --game <game folder>` writes a blueprint for each catalogued model that
   has a category and rebuilds `srn_placeable/placeablepalstd.itp` (the palette is one file for all of a module's
   placeables and stays in that pack: `--palette-pack`).

Running step 3 again for models that already have rows replaces their files and leaves the table alone (except each
row's light and sound, which follow the game set). Rebuilding a model without features it previously shipped removes
the stale sidecar files from the pack (`tools/envkit/additions.py:_unlit`): glow map (`_i`), lights-out material
(`_o`), halo (`_h`), fence wire (`_w`), glass (`_g`), and embers (`_e`).

Other `envkit` commands that maintain or validate `catalog.json`, `srn_2da/placeables.2da`, and `srn_envprop`:

- `python -B -m tools.envkit sounds --models <set> [--model <name> ...]`: updates `placeables.2da` sound rows from the
  game set without rebuilding the model.
- `python -B -m tools.envkit packed --models <set> [--built <dir> ...]`: verifies `placeables.2da`, `catalog.json`,
  pack files, blueprints, and palette entries against the game set (and against converted output when `--built` is
  given).
- `python -B -m tools.envkit withdraw --models <set> --model <name> --game <game folder> [--base origin/main]`: removes
  unpublished props from `srn_envprop`, `placeables.2da`, and `catalog.json`, renumbering later unpublished rows and
  regenerating blueprints and the palette (refuses any row already present in `--base`).

Rules the commands follow, and that a row added by hand must follow too:

- rows are appended; no row is renumbered, reused or left empty
- the label starts with `[envkit]`, as imported rows start with their own tag (`[mdrn]`, or `[lpat]` for Lady
  Patricia's 60 props, rows `22918`–`22977`, supported via `prefix` in `tools/envkit/library.py` and
  `docs/placeables/library.json`)
- the model is named `ek_<set>_<thing>` in lowercase, at most 14 characters (11 for a tile group, whose tiles add
  `_t` and two digits and are named in 15 at most: the Toolset loses a tile whose model's name is a full 16); `ek_ss_` is the Stuffer Shack set

## Blueprints and the palette

A blueprint is named as its model (`ek_ss_trash.utp`) and lives in `srn_envprop`. Blueprints in a hak are not on
the Toolset's Custom tab, which lists only the module's own. They are offered on the Standard tab because
`placeablepalstd.itp` lists them: that file is the game's own palette with ours added, laid out on the category
tree in `placeablepal.itp`. It is rebuilt whole by `envkit blueprints` and by `envkit library` (the imported
placeables: `docs/placeables/README.md`), so it needs the game installed; do not edit it by hand.

Categories are the IDs of `placeablepal.itp`, defined across 9 top-level branches in `docs/placeables/categories.json`.
Envkit blueprints sit under Shadowrun City (19 categories: IDs 208 to 226), and each is listed with its category in
`docs/tilesets/srx01/names.json` (`placeables`), which `tilekit merge` locks:

| ID | Category | Used for |
| --- | --- | --- |
| 208 | Shadowrun City > Signs and Screens | signs, neon and screens |
| 209 | Shadowrun City > Lights | lamps and floodlights |
| 210 | Shadowrun City > Security | cameras, scanners and guard posts |
| 211 | Shadowrun City > Barriers, Fences and Gates | fences, bollards, chains and stanchions |
| 212 | Shadowrun City > Vehicles and Rail | vehicles and rail stock |
| 213 | Shadowrun City > Rubble and Trash | bins, dumpsters and litter |
| 214 | Shadowrun City > Machines and Vending | machines that stand outside |
| 215 | Shadowrun City > Utilities and Power | cabinets, pipes, vents and rooftop units |
| 216 | Shadowrun City > Storage and Cargo | crates, racks and containers |
| 217 | Shadowrun City > Building Parts | doors, windows, canopies and planters |
| 218 | Shadowrun City > Shop and Workshop Fittings | shop and workshop equipment |
| 219 | Shadowrun City > Billboards and Adverts | billboards, hoardings and street ads |
| 220 | Shadowrun City > Road Signs and Markings | street signs, signals and road markings |
| 221 | Shadowrun City > Street Furniture | benches, booths, kiosks and street fixtures |
| 222 | Shadowrun City > Market and Street Food | stalls, carts and street-food fixtures |
| 223 | Shadowrun City > Playground and Sport | playground and outdoor sport props |
| 224 | Shadowrun City > Ground Stains and Litter | ground decals, stains and loose litter |
| 225 | Shadowrun City > Graffiti and Bullet Holes | graffiti, tags and bullet-hole decals |
| 226 | Shadowrun City > Buildings and Ruins | exterior buildings, shacks and ruins |

A blueprint is scenery: it cannot be destroyed or used. A model with lit parts gets a blueprint that is not static,
so a script can put its lights out; the others are static.

## Lights

A model with lit parts ships with a lights-out material and dark textures, and its catalog entry names them under
`lights`. The dark halo they all share, `ek_off`, is kept in one pack (`srn_envprop`, the commands' `--dark-pack`),
so installing a lit tile group can write those three files there. The commands write both for placeables and tile groups alike. [docs/envkit/lights.md](../envkit/lights.md)
is the standard for those files and shows how a script uses them.

## Adding a tile group

1. Give the model a `tiles` entry in its game set: ground texture, group name, palette label and the terrain it
   stands on in each tileset.
2. `python -B -m tools.envkit tiles ...` builds the group.
3. `python -B -m tools.envkit install ... --provenance "<PROVENANCE.md section>"` copies its files into
   `srn_t_common`, appends its tiles and group to each tileset's set file, lists it in each palette and writes its
   catalog entries, one per tileset.

Each entry says what built its files under `built`: `set`, a digest of what the game set makes the group from, and
`converter`, a digest of the code that made them, both read from the build's report. Step 3 refuses a build of
another set entry or converter than the checkout's, or one that does not say: build it again. It also refuses a group
new to the catalog from a set outside the repository or one git ignores, which the entry could not name.
`envkit stale` and the helper tests find a group whose set has changed since
([docs/envkit/sheet-runbook.md](../envkit/sheet-runbook.md), "Afterwards, and before a pull request").

A tileset's first addition needs a baseline first: add `"<name>": {"set": ..., "importedTiles": ..., "importedGroups": ...}`
under `baseline.tilesets`, with the counts the set file has before anything is added. Running step 3 again for a
group already installed rebuilds it under the tile numbers it has (recording entries under `tileGroups`), removing
stale feature files (`_i`, `_o`, `_h`, `_w`, `_g`, `_e` via `_unlit`) and dropped group-part textures (`<name>p1`–`p9`
via `_dropped_parts`).

## Adding something by hand

A group made without envkit (the arcology groups are the example) gets its entry by hand, with
`"madeBy": "hand"` and the same fields as the entries beside it. `source` says where it came from and `provenance`
names its section of `PROVENANCE.md`.

The catalog records tiles by their group. Tiles of no group, such as a terrain copied by `tilekit terrain`
(`tools/tilekit/terrain.py`), are listed under `terrainTiles`, one entry per terrain: `tileset`, `terrain`, `tiles`
and their `models` in the same order, `pack`, `madeBy`, `source`, `provenance` and `added`. A tile is listed under
one terrain at most. A tile that is also in a group (a terrain's roof access) is listed in both. `tilekit terrain`
writes these entries, and the new groups', into its overlay's `made-from.json`; `tilekit apply` writes them here when it
moves the overlay into the packs, as envkit's `install` does for its groups.

A row's label is changed by hand, in the table and in its catalog entry together; `envkit placeables` refuses to
convert a model again under a label other than the one its row has.

## Two branches adding at once

Two branches that both append will take the same numbers. Git shows it as a conflict in the table or set file and
in the catalog. The branch that merges second takes the next free numbers: revert its rows or tiles, merge, and run
its command again. Do this before any area uses the numbers.
