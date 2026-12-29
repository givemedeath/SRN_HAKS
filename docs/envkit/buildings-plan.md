# Finishing the EnvKit buildings: proposal

2026-12-29. **Proposal, not approved.** Nothing has been built, drawn, sent to Meshy or pushed for it. Checked against
`main` at 23812ffd3, the set files, the additions catalog, the Meshy ledger and the drawings of every building.

## In short

- **48 buildings are left: 41 in code, 1 reskin, 5 through Meshy, 1 to drop.**
- Seven code batches and one Meshy batch, one pull request each. **Batch 1 is five street fronts and costs no credits.**
- Meshy is needed only for batch 8: 195 credits, 265 with two spare tries. The ledger is full (4,365 of 4,365).
- No new pack is needed, if a building's placeable shows its tile group's pictures instead of carrying copies.

## The list

Tiles are columns by rows, each 10 m. Sizes are read off the drawings by a 2.1 m door and are good to about 20%; they are
measured properly when each building is drawn. "Short" marks a building drawn 44 to 58 m wide that is redrawn with fewer
bays to fit four tiles.

| Batch | Building | Method | About (m) | Tiles | Note |
| --- | --- | --- | --- | --- | --- |
| 1 | Casquilho Imports | code | 12 x 11 | 2x2 | |
| 1 | Talismonger | code | 9 x 9 | 2x2 | bay windows modelled |
| 1 | Focused Consulting | code | 12 x 11 | 2x2 | reusable office |
| 1 | Lone Star precinct | code | 13 x 11 | 2x2 | |
| 1 | Coffin Hotel | code | 13 x 11 | 2x2 | four storeys, open stair tower |
| 2 | Centennial control tower | code | 7 x 7 | 2x2 | tapered eight-sided cabin |
| 2 | Hub watch tower | code | 8 x 8 | 2x2 | |
| 2 | Nexus guard tower | code | 7 x 7 | 2x2 | round |
| 2 | Nexus academy hall | code | 18 x 12 | 2x2 | must match the code-built wing |
| 2 | Centennial executive terminal | code | 38 x 18 | 4x2 | |
| 2 | T-Bird hangar | code | 24 x 20 | 3x3 | broken-slope roof, side office |
| 2 | Union Station platform canopy | code | 38 x 9 | 4x1 | cut-out trusses |
| 3 | PCC customs | code | 22 x 14 | 3x2 | open lanes |
| 3 | Sioux checkpoint | reskin of PCC | 22 x 14 | 3x2 | same shell, own paint, as decided |
| 3 | UCAS checkpoint | code | 29 x 15 | 3x2 | open lanes |
| 3 | CAS checkpoint | code | 38 x 15 | 4x2 | short; open lanes |
| 3 | Hub gate portal | code | 38 x 14 | 4x2 | open lanes |
| 3 | Koshari trading house | code | 38 x 24 | 4x3 | short; soft adobe edges |
| 4 | Sports Medical | code | 22 x 15 | 3x2 | |
| 4 | Weekday Eclipse | code | 15 x 13 | 2x2 | half-round front |
| 4 | DocWagon station | code | 16 x 14 | 2x2 | roof helipad |
| 4 | Evo clinic | code | 15 x 13 | 2x2 | |
| 4 | Hargreaves clinic | code | 23 x 17 | 3x2 | round glass atrium |
| 4 | Spiritech | code | 21 x 16 | 3x2 | round annex |
| 4 | NABS studio | code | 22 x 17 | 3x2 | curved glass front |
| 5 | Aztechnology annex | code | 19 x 14 | 3x2 | stepped portal; carving is shallow |
| 5 | Renraku node | code | 24 x 17 | 3x2 | sloped bunker |
| 5 | Utility Hub | code | 24 x 17 | 3x2 | many pipes |
| 5 | GridGuide center | code | 20 x 16 | 3x2 | |
| 5 | Water Reclamation | code | 26 x 22 | 3x3 | tanks, basin, many pipes |
| 5 | MesaMetric | code | 38 x 24 | 4x3 | short |
| 5 | Wuxing terminal | code | 29 x 24 | 3x3 | |
| 6 | Apex Plasmids | code | 38 x 22 | 4x3 | short |
| 6 | WarpDrive campus | code | 38 x 24 | 4x3 | short |
| 6 | Olympics media centre | code | 29 x 19 | 3x2 | without the Olympic rings |
| 6 | Penrose Library | code | 38 x 22 | 4x3 | short; glass dome |
| 6 | Ghostwalker compound | code | 38 x 24 | 4x3 | short; glass dome |
| 6 | Draco Foundation | code, dragon by Meshy | 38 x 26 | 4x3 | short; the gold dragon is a relief of its own |
| 6 | Chavez Casino | code | 38 x 20 | 4x3 | curved wings, neon |
| 7 | Parking garage | code | 20 x 17 | 3x2 | open decks |
| 7 | RTG station | code | 24 x 12 | 3x2 | uses the made canopy |
| 7 | Olympics stadium | code | 78 x 58 | 8x6 | see decision 5; without the rings |
| 8 | Chop Shop | Meshy | 19 x 18 | 3x2 | open bay, scrap, stairs |
| 8 | NeoNET hub | Meshy | 22 x 17 | 3x2 | faceted shell |
| 8 | Mitsuhama lab | Meshy | 25 x 18 | 3x2 | flared, bowed front |
| 8 | Horizon studio | Meshy | 18 x 15 | 3x2 | swept canopy |
| 8 | Olympics aquatics centre | Meshy | 38 x 28 | 4x3 | double-curved roof; without the rings |
| - | Smuggling tunnel | drop | | | an interior, not a building |

**Drop.** The smuggling tunnel sheet draws only the inside of a tunnel. Its wall, gate, ladder, drain, cable and pipe props
are made, and the srx02 interior tileset has sewer tunnels and caverns.

**Not in the 48.**
- *Happenstance* draws a building, a plain two-storey brick box, but you asked for "only the props, not the building" on
  2026-11-23. It would be an easy sixth for batch 1, since its signs, canopy, doors and windows are already props.
- *Rail freight yard*: the control tower, office, service bay and warehouses are made, inside the 8x8 depot. You skipped the
  maintenance shop. You also asked for the buildings as groups of their own; five are defined in the game set
  (tower, office, bay, warehouse, dock warehouse) but were never installed. That is a small job for the end.

## Why mostly code

- **Room.** A Meshy building takes 31 to 41 MiB in `srn_t_common`; 46 of them would be about 1,600 MiB, and 918 are free.
- **Sharpness.** A large Meshy building has about 47 pixels a metre. The code-built ones ship at about 66.
- **Cost.** All by Meshy would be about 1,610 credits before retries.

Code is weaker at some things. Shop interiors are painted on the glass, with no depth. Soft adobe (Koshari, PCC), carving
(Aztechnology) and dense pipework (Utility Hub, Water Reclamation) will be cleaner than drawn. Where the client shows a building is
not good enough, it moves to the Meshy list at 35 credits, on your word.

## Batches: why this order, and what each needs built

| Batch | Buildings | Why here | Builder work |
| --- | --- | --- | --- |
| 1 Street fronts | 5 | smallest and nearest to boxes; proves the method cheaply | the building mode below |
| 2 Towers, airfield | 7 | shapes the builder already has | battlements; repeated canopy bays |
| 3 Checkpoints, adobe | 6 | one lane canopy serves four | rounded edges; lanes proved by walkers |
| 4 Clinics, clubs | 7 | curved glass, on proven boxes | arcs and drums at building size |
| 5 Industrial | 7 | needs the roof and pipe kit to be good | more parts to a building; sloped walls |
| 6 Campuses, landmarks | 7 | largest; needs all of the above | repeated bays at full sharpness; flared roof |
| 7 Open structures | 3 | least like the rest | open decks, spiral ramp, cable masts |
| 8 Meshy | 5 | independent; best judged after batches 4 and 5 | none |

**Building mode (batch 1).** The six code-built buildings are plain boxes and sheds, unlit at night. The box builder makes
richer shapes but has only made props: it stops at 40 parts, 40 m and 2048-pixel pictures, and none of its models has been a
tile group. Batch 1 lifts those limits and adds:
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

The account's own balance was not checked.

## Pack sizes

| Pack | Now | Added | After | Limit |
| --- | --- | --- | --- | --- |
| `srn_t_common` (tile groups) | 982 MiB | about 730 | about 1,710 | 1,900 |
| `srn_envprop` (placeables), pictures shared | 1,749 MiB | under 10 | about 1,760 | 1,900 |
| `srn_envprop`, pictures copied as now | 1,749 MiB | about 260 or more | over the limit | 1,900 |

- The 730 is 26 smaller buildings at about 6 MiB (2048-pixel pictures), 16 larger ones at about 25 (4096) and 5 Meshy ones at about 35.
- The hangar's and station wing's placeables hold exact copies of their tile groups' pictures, so sharing loses nothing. It does mean a
  module using a building placeable must list `srn_t_common` too.
- Meshy buildings stay tile groups only, as the made ones are.
- About 370 tiles are added to each of `dgt04` and `udp1`, 48 of them the stadium's.

## Risks

- **The building mode is new.** If batch 1 does not look right in the client, the plan stops there and the split is redone.
- **Wide buildings change.** Eight lose bays against their sheets.
- **Room in `srn_t_common` is enough but not generous.** Each building moved to Meshy adds 10 to 30 MiB; past about eight, a second tile pack is needed.
- **Shared PC.** Client checks and heavy builds wait for other sessions' test gates and for the client to be free.

## Decisions for you

Approving the plan takes the default of each. Only the first is needed to start.

1. **Start batch 1?** Default: yes, five street fronts, up to a client look before any push.
2. **Meshy.** Default: nothing now; I ask for the 265 credits when batch 8 comes up.
3. **Smuggling tunnel.** Default: drop.
4. **Happenstance's building.** Default: leave it out, as you said. Say so if you want it in batch 1.
5. **Stadium.** Default: decide at batch 7. It takes 48 tiles for one landmark.
6. **Names on buildings.** Default: company sites keep their names on the walls. Focused Consulting, Sports Medical, the executive
   terminal, media centre, parking garage, T-Bird hangar and Utility Hub are built blank, to serve anywhere, with their signs as props.
7. **The five rail buildings as their own groups.** Default: install them after batch 7, if room allows.
