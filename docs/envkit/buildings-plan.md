# Finishing the EnvKit buildings: proposal

2026-12-29, regrouped the same day by how much the game needs each building (user request). **Groups and defaults approved by the user on
2026-12-29** ("Start with Happenstance"): group 1 starts with its four street fronts and Happenstance's building, up to a client look before
any push. Not approved: Meshy credits (asked at group 2) and any push or merge. Checked against `main` at 23812ffd3, the set files, the additions catalog, the Meshy
ledger and the drawings of every building.

## In short

- **48 buildings are left: 41 in code, 1 reskin, 5 through Meshy, 1 to drop.** The 47 to make are in five groups, most needed first.
  Happenstance's building, which was not in the 48, is added to group 1 (user, 2026-12-29).
- **Group 1 is nine buildings for the first three districts of the game, and costs no credits.**
- Meshy is first needed in group 2. In all it is 195 credits, 265 with two spare tries. The ledger is full (4,365 of 4,365).
- No new pack is needed, if a building's placeable shows its tile group's pictures instead of carrying copies.

## How need was judged

From SR_NWN `a03cde5e7` (`design/lore`, `design/runs/DENVER-CONTENT.md`) and SRN_SPRAWLER `ab0ca5f` (its coverage policy and canon
shortlist), as of today. The references in the tables, such as L-024 or RUN-02, are SR_NWN's lore records.

1. A place, job site or police force in the first three districts with written content: the Hub, South Broadway and the Aurora Warrens.
2. The Hub's other canon places, its edge, and places the first jobs use where something already made can stand in.
3. A canon or named place in a later district, or one a later starter run plays at.
4. A company or utility with no place or job in the lore yet.
5. Later than the game's start date (19 September 2070), or with no known place.

Each table is in order of need. The grouping is my reading of those documents, not a rule in them.

The three areas the run loop has today are all interiors (`srx02`), so no job waits for a building. These buildings give the job sites
and districts their outside, which the area generator lays from the same tile groups.

## The list

Tiles are columns by rows, each 10 m. Sizes are read off the drawings by a 2.1 m door and are good to about 20%; they are
measured properly when each building is drawn. "Short" marks a building drawn 44 to 58 m wide that is redrawn with fewer
bays to fit four tiles.

### Group 1: The first three districts

| Building | Why it is needed | Method | About (m) | Tiles | Note |
| --- | --- | --- | --- | --- | --- |
| UCAS checkpoint | Hub sector crossing (L-024): officers and commuters are placed there already; RUN-02 | code | 29 x 15 | 3x2 | open lanes |
| PCC customs | the shell the Sioux post is painted from; later the way into Pueblo | code | 22 x 14 | 3x2 | open lanes |
| Sioux checkpoint | the stricter side of the same Hub crossing; Sgt. Two Rivers' post (C-049) | reskin of PCC | 22 x 14 | 3x2 | same shell, own paint, as decided |
| Talismonger | the Broadway Strip (L-031) has a talismonger placed and no shop; Chinatown and the Hub want one too | code | 9 x 9 | 2x2 | |
| Focused Consulting | two job sites: the Lawrence Row drop office (L-029) and Mercer's shopfront (L-032) | code | 12 x 10.5 | 2x2 | reusable office, built with no name on it |
| Sports Medical | job site: the rival clinic at Sable Crossing (L-037); also the clinic by Union Station (C-006) | code | 22 x 15 | 3x2 | |
| Weekday Eclipse | stands in for Klub Karma (L-030), where Wheezer gives out jobs | code | 15 x 13 | 2x2 | half-round front |
| Lone Star precinct | polices UCAS in the lore and has no building | code | 13 x 10.5 | 2x2 | |
| Casquilho Imports | canon front of the family that holds much of CAS (F-002) | code | 10.5 x 9 | 2x2 | |
| Happenstance | the nightclub its published props belong to; not one of the 48 (user, 2026-12-29) | code | 15 x 13.8 | 2x2 | wears its own sign, martini and canopy |

### Group 2: The rest of the Hub and its edge

| Building | Why it is needed | Method | About (m) | Tiles | Note |
| --- | --- | --- | --- | --- | --- |
| Ghostwalker compound | canon Liaison Office (L-020), on the area generator's shortlist | code | 38 x 24 | 4x3 | short; glass dome |
| Evo clinic | canon Evo enclave in the Hub (L-021), on the shortlist | code | 15 x 13 | 2x2 | |
| Mitsuhama lab | canon Mitsuhama enclave in the Hub (L-023), on the shortlist | Meshy | 25 x 18 | 3x2 | flared, bowed front |
| Hub gate portal | the walled Hub needs its gates; for example the I-25 checkpoint | code | 38 x 14 | 4x2 | open lanes |
| CAS checkpoint | CAS surrounds the Hub on the other sides | code | 38 x 15 | 4x2 | short; open lanes |
| Hub watch tower | goes with the gates and the wall | code | 8 x 8 | 2x2 | |
| Union Station platform canopy | finishes the made station; the Hub's rail checkpoint, Old Nob's post (C-008) | code | 38 x 9 | 4x1 | cut-out trusses |
| Parking garage | the Night Bazaar sits in parking decks (L-035); the made bazaar stands in until then | code | 20 x 17 | 3x2 | open decks |
| Coffin Hotel | a runner safehouse; the run loop has one, the lore names no hotel | code | 13 x 11 | 2x2 | four storeys, open stair tower |
| DocWagon station | the lore's medical response (J-011); no fixed place yet | code | 16 x 14 | 2x2 | roof helipad |
| Chop Shop | job site: the Kirillov garage (L-034); the made motorpool can stand in | Meshy | 19 x 18 | 3x2 | open bay, scrap, stairs |

### Group 3: Later districts with a named place

| Building | Why it is needed | Method | About (m) | Tiles | Note |
| --- | --- | --- | --- | --- | --- |
| Chavez Casino | canon Lakeside casino, Pueblo's busiest venue (L-006); RUN-14 | code | 38 x 20 | 4x3 | curved wings, neon |
| Centennial control tower | canon Centennial Airport (D-05); also the Stapleton tower (C-020) | code | 7 x 7 | 1x1 | tapered eight-sided cabin |
| Centennial executive terminal | the same airport; its hangar and customs hall are made | code | 38 x 18 | 4x2 | |
| Koshari trading house | the Koshari hold Lakewood's smuggling (F-003); RUN-11 | code | 38 x 24 | 4x3 | short; soft adobe edges |
| Wuxing terminal | canon Wuxing offices in Englewood (D-03) | code | 29 x 24 | 4x3 | |
| Aztechnology annex | canon Aztechnology ruins in Englewood (D-03) | code | 19 x 14 | 2x2 | stepped portal; carving is shallow |
| T-Bird hangar | smugglers at Stapleton (D-07); the made hangar can stand in | code | 24 x 20 | 3x3 | broken-slope roof, side office; open, its hall walked from both the placeable and the tile group (user, 2027-01-01) |
| Renraku node | outside of the first job's Renraku site, which is an interior today | code | 24 x 17 | 3x2 | sloped bunker |
| Penrose Library | the university campus (D-03); not named itself | code | 38 x 22 | 4x3 | short; glass dome |

### Group 4: Company and utility sites with no place yet

| Building | Why it is needed | Method | About (m) | Tiles | Note |
| --- | --- | --- | --- | --- | --- |
| Hargreaves clinic | named clinic, sector unknown (L-016) | code | 23 x 17 | 3x2 | round glass atrium |
| Horizon studio | company listed, no site | Meshy | 18 x 15 | 3x2 | swept canopy |
| NeoNET hub | company listed, no site | Meshy | 22 x 17 | 3x2 | faceted shell |
| NABS studio | company listed, no site | code | 22 x 17 | 3x2 | curved glass front |
| MesaMetric | company listed, no site | code | 38 x 24 | 4x3 | short |
| Spiritech | company listed, no site | code | 21 x 16 | 3x2 | round annex |
| Apex Plasmids | company listed, no site | code | 38 x 22 | 4x3 | short |
| WarpDrive campus | company listed, no site | code | 38 x 24 | 4x3 | short |
| GridGuide center | not in the lore; useful run site | code | 20 x 16 | 3x2 | |
| Utility Hub | not in the lore; useful run site | code | 24 x 17 | 3x2 | many pipes |
| Water Reclamation | not in the lore; useful run site | code | 26 x 22 | 3x3 | tanks, basin, many pipes |
| RTG station | not in the lore; the Hub's rail stop is Union Station | code | 24 x 12 | 3x2 | uses the made canopy |

### Group 5: After the game's date, or unplaced

| Building | Why it is needed | Method | About (m) | Tiles | Note |
| --- | --- | --- | --- | --- | --- |
| Olympics media centre | the games are in 2072; the game starts in September 2070 | code | 29 x 19 | 3x2 | without the Olympic rings |
| Olympics aquatics centre | as above | Meshy | 38 x 28 | 4x3 | double-curved roof; without the rings |
| Olympics stadium | as above; 48 tiles | code | 78 x 58 | 8x6 | see decision 5; without the rings |
| Nexus academy hall | Colorado Springs, sector unresolved (L-004) | code | 18 x 12 | 2x2 | must match the code-built wing |
| Nexus guard tower | as above | code | 7 x 7 | 2x2 | round |
| Draco Foundation | not in the lore | code, dragon by Meshy | 38 x 26 | 4x3 | short; the gold dragon is a relief of its own |

**Drop.** The smuggling tunnel sheet draws only the inside of a tunnel. Its wall, gate, ladder, drain, cable and pipe props
are made, and the srx02 interior tileset has sewer tunnels and caverns.

**Not in the 48.**
- *Happenstance* draws a building, a plain two-storey brick box, but you asked for "only the props, not the building" on
  2026-11-23. **By need it belongs in group 1:** it is a canon place (L-027), the area generator's Middle pilot stands on it, and RUN-05
  plays there. It is easy, since its signs, canopy, doors and windows are already props. The user added it on 2026-12-29.
- *Council Hall* is a canon place too (L-019). You replaced its sheet with the prop kit, whose shell comes from a tileset.
- *Rail freight yard*: the control tower, office, service bay and warehouses are made, inside the 8x8 depot. You skipped the
  maintenance shop. You also asked for the buildings as groups of their own; five are defined in the game set
  (tower, office, bay, warehouse, dock warehouse) but were never installed. That is a small job for the end.
- *No sheet draws* a PuebSec station or the Lakewood prison (RUN-13), which the lore names.

## Why mostly code

- **Room.** A Meshy building takes 31 to 41 MiB in `srn_t_common`; 46 of them would be about 1,600 MiB, and 918 are free.
- **Sharpness.** A large Meshy building has about 47 pixels a metre. The code-built ones ship at about 66.
- **Cost.** All by Meshy would be about 1,610 credits before retries.

Code is weaker at some things. Shop interiors are painted on the glass, with no depth. Soft adobe (Koshari, PCC), carving
(Aztechnology) and dense pipework (Utility Hub, Water Reclamation) will be cleaner than drawn. Where the client shows a building is
not good enough, it moves to the Meshy list at 35 credits, on your word.

## Groups: what each needs

Groups are made in order, in rounds of about five buildings, one pull request a round.

| Group | Buildings | Tiles | Builder work | Meshy credits | Added to `srn_t_common` |
| --- | --- | --- | --- | --- | --- |
| 1 First three districts | 9 | 44 | the building mode below; open lanes proved by walkers; a half-round front | 0 | about 55 MiB |
| 2 Rest of the Hub | 11 | 66 | tapered tower, repeated canopy bays, glass dome, helipad, open parking decks | 70 | about 200 |
| 3 Later districts | 9 | 78 | tapered cabin, broken-slope roof, curved wings, soft adobe, sloped walls | 0 | about 170 |
| 4 Companies, utilities | 12 | 93 | drums and curved glass, the pipe kit, cable masts | 70 | about 205 |
| 5 After 2070, unplaced | 6 | 86 | battlements, round tower, flared roof, stadium bowl | 55 | about 105 |

**Group 1 goes in two rounds.** First five plain street fronts: Talismonger, Casquilho, Focused Consulting, Lone Star and Happenstance. You see them in the client
before anything else is built. Then the three checkpoints, Sports Medical and Weekday Eclipse.
Round 1 was merged on 2026-12-29 (PR 326), round 2 on 2026-12-30 (PR 330).

**Group 2** started on 2026-12-30 on the user's word, who sees each round in the game before any push. First round, all in code: Ghostwalker compound, Evo clinic,
Hub gate portal, CAS checkpoint and Hub watch tower (`tools/envkit/sets/free-zone-building.json`). Second round, in code too and
the first in `srn_envbuild`: parking garage, Coffin Hotel, DocWagon station and Union Station's platform canopy (`tools/envkit/sets/free-zone-2-building.json`).
The Mitsuhama lab went to Meshy as a trial of one large building (user, 2026-12-31) and its model was accepted; the Chop Shop is built in code
instead, for no credits. Both come in a pull request of their own
(`tools/envkit/sets/mitsuhama-lab-buildings-game.json`, `tools/envkit/sets/free-zone-3-building.json`).

**Building mode (group 1).** The six code-built buildings are plain boxes and sheds, unlit at night. The box builder makes
richer shapes but has only made props: it stops at 40 parts, 40 m and 2048-pixel pictures, and none of its models has been a
tile group. Group 1 lifts those limits and adds:
- a kit of roof units, vents, masts, railings, pipe runs, lamps and recessed doors, placed in metres;
- lit windows and signs, with the standard lights-out files;
- placeables that show the tile group's pictures (today that works only within one pack).

Every wall is drawn as a flat, square-on elevation, about four to a building, so about 170 drawings in all. The local image model
does them first, at no credit cost; about one in five needed a second try on the props. Codex is the fallback.

## Meshy credits

Prices from the runbook: a building 30 plus 5 for its remesh, a prop 20.

| | Credits |
| --- | --- |
| Five buildings | 175 |
| Draco's dragon relief | 20 |
| Two spare building tries (about one in six had to be repeated so far) | 70 |
| **Most it would spend** | **265** (cap 4,365 to 4,630) |

They fall in group 2 (Mitsuhama, Chop Shop), group 4 (Horizon, NeoNET) and group 5 (aquatics centre, dragon). I ask each time.

The account's own balance was not checked.

## Pack sizes

| Pack | Now | Added | After | Limit |
| --- | --- | --- | --- | --- |
| `srn_t_common` (tile groups) | 982 MiB | about 730 | about 1,710 | 1,900 |
| `srn_envprop` (placeables), pictures shared | 1,749 MiB | under 10 | about 1,760 | 1,900 |
| `srn_envprop`, pictures copied as now | 1,749 MiB | about 260 or more | over the limit | 1,900 |

Decided 2026-12-30 (user: "New pack"): the placeables of the first fifteen buildings filled `srn_envprop` to 1,867 MiB, and later ones go, with their
pictures, into a pack of their own, `srn_envbuild`.

- The 730 is 26 smaller buildings at about 6 MiB (2048-pixel pictures), 16 larger ones at about 25 (4096) and 5 Meshy ones at about 35.
- The hangar's and station wing's placeables hold exact copies of their tile groups' pictures, so sharing loses nothing. It does mean a
  module using a building placeable must list `srn_t_common` too.
- Meshy buildings stay tile groups only, as the made ones are.
- About 370 tiles are added to each of `dgt04` and `udp1`, 48 of them the stadium's.

## Risks

- **The building mode is new.** If the first four street fronts do not look right in the client, the plan stops there and the split is redone.
- **Wide buildings change.** Eight lose bays against their sheets.
- **Room in `srn_t_common` is enough but not generous.** Each building moved to Meshy adds 10 to 30 MiB; past about eight, a second tile pack is needed.
- **Order by need puts harder shapes earlier.** Ghostwalker and the parking garage come in group 2, before the simpler towers of group 3.
- **Shared PC.** Client checks and heavy builds wait for other sessions' test gates and for the client to be free.

## Decisions for you

The plan was approved on 2026-12-29 with the default of each, but for the fourth.

1. **Start group 1?** Default: yes, its first four street fronts, up to a client look before any push.
2. **Meshy.** Default: nothing now; I ask at group 2, for 70 credits plus 35 for a spare try.
3. **Smuggling tunnel.** Default: drop.
4. **Happenstance's building.** Decided 2026-12-29: made, in the first round of group 1.
5. **Stadium.** Default: decide at group 5. It takes 48 tiles for one landmark that is not built until 2072.
6. **Names on buildings.** Default: company sites keep their names on the walls. Focused Consulting, Sports Medical, Weekday Eclipse, the executive
   terminal, media centre, parking garage, T-Bird hangar and Utility Hub are built blank, to serve anywhere, with their signs as props.
7. **The five rail buildings as their own groups.** Default: install them after group 3, if room allows.
8. **Who polices UCAS.** The lore says Lone Star, with Knight Errant in CAS. The area generator's list (your choice of 2026-12-22) puts Knight
   Errant in UCAS and has no Lone Star. Default: build Lone Star; that list then needs a line for it, in SRN_SPRAWLER.
