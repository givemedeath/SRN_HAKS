# Running a concept sheet through envkit

One concept sheet becomes a building (a tile group) and its props (placeables). This is the order the Stuffer
Shack and the Ares Depot were run in, with the commands that now do each step. Every command is
`python -B -m tools.envkit <command>` with the bundled workspace Python, run from the repository root.

`<sheet>` is the sheet's set name (`ares-depot`), `<root>` its output root (`output/envkit/<sheet>`), `<game>`
the game install folder (the one holding `data/`). Everything under `output/` is ignored by git.

## What a sheet has in the repository

| File | What it states |
| --- | --- |
| `tools/envkit/sets/<sheet>.json` | the sheet, and each asset's crop box, kind, type and subject; `same` where another sheet's model serves, `skip` where it is not made at all |
| `tools/envkit/sets/<sheet>-meshy.json` | the plan: which assets go through Meshy, at what triangle target, under which ledger keys |
| `tools/envkit/sets/<sheet>-built.json` | the flat props built here instead of generated: each one's shape, size, reference and the corners of the faces its picture shows |
| `tools/envkit/sets/signs-built.json`, `signs-game.json` | the signs of every sheet, built here: each one's mount, size, reference and face, and the game set of them all (see "Signs, built") |
| `tools/envkit/sets/<sheet>-game.json` | each generated model's height, name, lit parts, retouching, and the building's tiles and door |

## 1. References

```
envkit crops     --set tools/envkit/sets/<sheet>.json --sheets <sheets> --output <root>/references/<run>
envkit reference --set ... --sheets <sheets> --output <root>/references/<run> --bindings <root>/references/bindings.json [--asset <a>] [--same] [--seed <n>] [--keep-going]
envkit contact   --references <root>/references/<run> --output <root>/references/<run>-contact.png
```

`reference` draws each asset alone on a plain ground with the local image model on the bound ComfyUI. The process is
shared: each job waits for the GPU lease and an empty queue (`headkit.shared_comfy.slot`), one at a time, and leaves
other sessions' jobs alone. The first failure stops the run; with `--keep-going` an asset that fails is said and
passed over, the rest are made, and the run fails at the end. `contact` puts each reference beside
its crop; read it for a changed shape, lost parts, and branding that should not be there. Draw an asset again
with another seed where it fails. Copy the chosen image of each asset to `<root>/references/selected/` under the
name it has (`<asset>-s<seed>-b0.png`): exactly one for each asset the plan names.

A generic sheet's building view takes `"unbranded": true` in the set: it is drawn without company or place names,
keeping generic words such as FREIGHT (the rail yard, user 2026-11-12). Name a sign's text in the subject so the model
need not guess its letters. A view the sheet does not draw, or draws of another building, is turned from the chosen
reference of one it does: `"turn": {"from": "<view>", "to": "<what it is seen from>"}`, drawn with `--selected` like a
cut (the rail yard's rear, whose corner view showed another building than its front, user 2026-11-13)). The model
tends to draw a turned rear with the gable on the left whichever corner it is asked for; work out which side that puts
the detailed wall on, and where it is the wrong one, cut with `"mirror": true` (the reference flipped left to right
first, its box in the flipped picture). Mirror only a reference without lettering. A rear that is to be the front's
plain mirror image takes `"drawn": true` beside its mirrored cut and is never redrawn: the redraw of a flipped front
draws the block the front's way round again (Aurora Warrens, user 2026-11-15). Before generating a building's
pieces, check that each side wall is the same material in every piece that shows it, that the dock doors match, and
that nothing large (a trailer, a skip) stands in front of the doors: the generator fuses it into the wall.

A building is drawn without its perimeter fence (user, 2026-11-17: "we need to make sure we don't do any more
perimeter fences via meshy and add them in post processing"). Every building prompt says to leave out the fence, its
gate, gate posts and razor wire, and any chain-link, railing or wire standing in front of a wall, and a set whose
building subject or notes ask for one is refused (a note may say to remove it). The fence is built afterwards: the
game set's `fence` parts, or fence sections placed in the group. State it as a `perimeter` on the model, which builds the posts, rails, chain-link sheets
and a coil of barbed wire along the top of every run (user, 2026-11-17: "Fences will generally need to be topped with
spiral barbed wire"):

```
"perimeter": {"box": [[x0, y0], [x1, y1]], "z": [foot, top], "steel": [x, y, z], "concrete": [x, y, z],
              "gateways": [{"side": "north", "from": -7.5, "to": -2.5}]}
```

in metres on the finished model: `steel` and `concrete` are points of the model whose tone the fence and the
gateway posts take, a gateway is an opening in the north, east, south or west side between two places along it, and
`"coil": false` leaves the wire off. The posts are round tubes with caps, the gateway posts capped concrete blocks,
and all of it shows the fence's own picture (`<name>_w`: the wires, galvanised steel rusted at the foot, and pitted
concrete), not one flat colour of the model's (user, 2026-11-17: "the posts for the fences needs to be better than a
square pole and they don't even look like they have any texture applied"). The same parts can be stated one by one as
a `frame` beside `fence` sheets, for a fence that is no rectangle: `{"tube": [from, to], "radius", "cap"}`,
`{"block": [foot, top], "size"}` or `{"coil": [from, to], "radius", "pitch"}`, each with a `picture` point. The Shiawase Barrens power station was generated with
its fence in both views: the fence came back as open frames, its chain-link printed on the rear wall, the transformers
and the roller door, and the surface behind its razor wire smudged. Look at each chosen building reference for a fence
before selecting it.

A generator gives some faces a sliver of the picture, which the game draws out across the whole face as streaks (the
power station's slab showed a square metre of them at its gateway; user, 2026-11-17: "what is this smear?"). Every
build mends them by itself (`convert.relaid`): a face of 0.1 square metres or more that shows under a sixth of the
model's usual grain is cut into pieces and drawn with the sound surface of its own plane beside it, of its own tone.
A build's report counts them (`relaid`) and notes each one it found no surface for; look at those with `view --eye`.
A model built before 2026-11-17 is mended when it is next built and installed from its kept source. A count is not
a smear seen: the Aurora Warrens block's seven such faces (one of 6.8 square metres) and the Night Bazaar gate's two
face into the building, a view with and without the mend showed no difference, and neither was installed again
(user, 2026-11-18). Look before rebuilding an older building for this alone.

A building's views can be drawn without its slab: state `"slab": false` on each of them. The slab shares the
building's one picture (about a fifth of the power station's surface) and a planned walk did not cross from tile to
tile on it; the default stays the slab with its street furniture (user, 2026-11-10: "we should keep the slab"), so
ask before using it on a sheet. Not yet tried through Meshy.

Images that are already clean references on white (made apart from the concept sheets, one object to an image) come
in as a sheet of their own: compose them on white into `<sheets>/NNb_<what>.png`, give the set a box round each and
`"drawn": true`, and `reference` takes each crop as it is, with a receipt naming its hash, and sends nothing to ComfyUI.
The rail freight depot (`56b_rail_freight_depot.png`, 2026-11-13) is the first: four images the operator generated
with ChatGPT from one shared design, a warehouse front and rear, a loading platform and a gantry crane, which replaced
the yard sheet's warehouse. Prompt such a set piece by piece in one conversation, after an overview, with the shared
dimensions and materials in every prompt and each view's handedness named (which wall is on which side).

A sheet whose building view is one wide scene of several buildings is drawn again as separate buildings the same way
(user, 2026-12-10: Olympics, Centennial Airport, Union Station, Denver Nexus and Hub Access, each split into two to
four). Propose the split first, and compare each building with the building views of every other set and with the
props of its kind (`envkit props`: a tower with `guard-tower`, a canopy with `platform-canopy` and `lane-gantry`), so
that none repeats one made or planned. Each building is drawn alone on white with the Codex CLI's image tool from the
concept sheet: its front from the front left corner, then its rear from the sheet and that front, without fence,
ground, vehicles or people. A block that joins another (a hall between wings) is told to end in a plain cut face
after one bay, or it comes back with whole wings of its own; the two are butted in the game set with the block set a
little proud of the wing, since separately generated eaves and courses do not line up (the academy hall, user
2026-12-11). A tower is drawn standing free, without stubs of the wall it stands in. Say what a rear keeps of the
front: a tall feature (the station hall's clock pediment was left off its first rear) and the number of its window
bays (its second had four to the front's five). The pictures go into a companion sheet
`<sheets>/NNb_<what>_buildings.png` with a set `<sheet>-buildings`: every view `"drawn": true` and `"slab": false`,
named `<building>-front` and `<building>-rear`. The original set keeps its props and its scene views, all skipped
together, each with its why (`Wide scene, replaced by the separate building references of <sheet>-buildings.`, or
what serves instead of a view that is not drawn again). The tool draws at about 1.6 megapixels (1774 by 887, 1024 by
1536), so `enlarge` doubles most of them before they are sent. In the plan each building is a piece of its own
(`"props": {}, "pieces": {"<building>": {"views": ["<building>-front", "<building>-rear"], "triangles": n}}`, no
`building`), and in the game set a model of its own with its own `tiles`. The record is
`docs/envkit/reviews/2026-12-11-wide-scene-redraws.txt`; on 2026-12-11 none of the sixteen buildings had a plan.

```
envkit enlarge --root <root> --bindings <root>/references/bindings.json
```

A reference goes to Meshy at 2048 pixels or more on its longer side (user, 2026-11-14), and the local model draws
at about one megapixel. `enlarge` writes each chosen reference to `<root>/references/sent` under the same name:
doubled by the shared ComfyUI's `RealESRGAN_x2plus.pth` where it is smaller, copied where it is not. This sharpens
what was drawn and adds nothing to it. The chosen references in `selected` stay as they are, since a building's
pieces are cut from them in their own pixels. `sheet submit` finds each asset's reference in `selected` and sends
the picture of that name in `sent`; it refuses a smaller picture, and refuses `sent` where it does not hold the
references chosen now (one missing, one made from another picture, one whose enlarging failed). Run `enlarge`
again after choosing another reference. Another seed's picture lies beside the one enlarged before, which stays
as history and is not sent; one chosen again under the same name, or the receipt of an enlarging that failed, is
refused until the picture in `sent` and its record are taken away. `--bindings` is needed only where a reference
is doubled.

## 2. Meshy

The ledger holds the cap, which is the spending the user has approved. A prop costs 20 credits (15 until 2026-12-22),
a building 30 and its remesh 5. Meshy now lands a prop at about twice the triangles asked for (11,600 for 6,000,
18,500 to 23,800 for 10,000 to 12,000), so ask for half of what it may have. There is one ledger for every sheet,
session and worktree: `envkit/meshy-ledger.json` in the shared tool root (`SRN_TOOLS_ROOT`, else the primary
checkout's `.tools`), which every command finds by itself and which stays where it is when a worktree retires. Every
change is made under a lock, so sessions may spend against it at once, and every change writes the day's copy to
`envkit/meshy-ledger-copies/<date>.json` beside it: the tool root is in no repository and no archive, so read a lost
ledger back from the latest copy: copy that file to `envkit/meshy-ledger.json`. Where copies lie beside a missing
ledger, every command says so and `meshy init` refuses to start an empty one in its place, which would forget every
credit counted. `--ledger <file>` names another ledger (a trial's own; an empty name is refused); do not keep the
shared one in a worktree's output again. The paths an entry records (`task`, `downloaded`, the triangle counts) are
where the files lay in the worktree that made the call, in full since 2026-11-17; older entries hold them as they were
given, mostly from their worktree's root. A call is waited for and downloaded in one worktree, and a download
elsewhere says where the task record lies. `status` and every `sheet` command print the `ledger` they worked under.

```
envkit sheet status  --plan tools/envkit/sets/<sheet>-meshy.json --root <root>
envkit meshy cap     --cap <n> --reason "<who approved it, when, for what>"
envkit sheet submit  --plan ... --root <root>
envkit sheet collect --plan ... --root <root>
```

Low-level single-call ledger actions are also available via `envkit meshy <action>` (`init`, `status`, `cap`, `prop`, `text`,
`building`, `remesh`, `wait`, `download`, `master`), though full sheets normally go through `envkit sheet`.

A prop can be made from words instead of a picture (user, 2026-12-24: "use text to model for these two instead of image
to model"), at a prop's price and with a triangle target it keeps close to (10,598 for 10,000):

```
envkit meshy text --key <sheet>-<asset>-t1 --asset <asset> --prompt <file of at most 800 characters> --triangles <n> --work <root>/meshy/work
```

then `wait` and `download` as for any call. A thing Meshy knows well comes out better than from a small sheet crop (the
Draco dragon statuette). One it does not know turns into the nearest it does: a cargo tiltwing, described part by part,
came back as a propeller aeroplane. Send that from a picture.

A call whose answer the ledger cannot read is entered as `uncertain`, and its key is not sent again. Read the answer kept in
`<work>/<key>/create/stdout.json` and Meshy's own task list first: both text calls of 2026-12-24 had been taken and paid
for, with the task's id one level deeper than the tool looked (`test_meshy` holds that form now).

`status` says what the sheet's unsent calls cost (`unsentCredits`) against what the cap has left. Raise the cap only on the
user's word, and say so in the reason. `submit` finds every chosen reference's picture in `<root>/references/sent` and checks the whole of what is unsent
against the cap before it sends anything; a call already in the ledger is not sent again. Meshy holds ten
tasks at once, so `submit` sends what the queue has room for and says which calls it held back: run `collect`,
then `submit` again, until `collect` lists nothing `unsent`. `collect` waits for each call, downloads the models to
`<root>/meshy/models/<key>`, keeps the building's full generation in `<root>/meshy/masters/<key>` and remeshes
it to the plan's triangles. One failed model does not stop the rest, and `failed` lists it on every run until it
is dealt with. The CLI never sends a key twice, so a call that failed or was refused goes again under a new key
in the plan (`"key": "<prefix>-<asset>-a2"`; for a failed remesh, the building's `"remesh"` key alone). A
triangle target changed in the plan, or another reference selected, needs a new key too: `collect` refuses a
call that was sent for another target and `submit` one that was sent with another reference. A building
generated again under a new key needs a new `"remesh"` key with it: `collect` refuses a remesh that was made
from an earlier generation. `collect` ends
in an error while any call has no working model, and `status` lists as `unplanned` whatever the set holds that
the plan makes nothing of.

### Flat props, built

A curb, a piece of sidewalk and a painted wall panel are boxes, and a generator given one picture of a box invents
the side it cannot see. They are built instead:

```
envkit built --set tools/envkit/sets/<sheet>-built.json --references <root>/references/sent --output <root>/built [--prop <name>]
```

Each prop becomes `<root>/built/<name>`: `model.glb`, the four maps and `built.json`, a folder a game set reads by
`"source": "built/<name>"` as it reads a Meshy download. The set states, for each prop:

- `shape`: `slab` (lies on the ground; its picture shows its top and its front) or `panel` (stands upright; its
  picture shows its front).
- `size`: `[length, depth, height]` in metres. A slab's `round` is the radius of its front top edge.
- `reference`: the file name of its chosen reference.
- `top`, `front`: the four corners of that face in the picture, as fractions of it from its top left, clockwise from
  the face's top left. A slab's top starts at its back edge; its front runs from the front edge of the top (the
  rounded edge is part of the front) down to the ground.
- `roughness` (0.9) and `relief` (2.0, how deep the normal map reads the picture's light and dark), where the
  defaults do not suit.

The faces the picture hides (back, ends, a panel's top) are painted plain: the front blurred past reading and greyed,
with noise as coarse as the front's grain. The floor is left out. A face whose corners reach past the prop into the
picture's white background is refused, with the share of it that is background; move the corners in. Read the
corners off the reference, build, and look at the result with `envkit view --eye` through a scratch game set before
giving the props their entries in the game set.

A top drawn from a low camera is a thin strip of the picture, so it is soft from front to back once pulled square.
That reads as worn concrete on the ground; a face that must be crisp wants a reference drawn square on to it.

### Signs, built

A sign is built, not generated (user, 2026-12-10: signs are the first prop family built in code): a box whose face is
its redrawn reference picture, on the mount its sheet draws (`tools/envkit/signs.py`). Nothing is lettered in code. The
signs of every sheet are one built set, `tools/envkit/sets/signs-built.json`, one output root, `output/envkit/signs`,
and one game set, `tools/envkit/sets/signs-game.json` (sixty-three signs, registered 2026-12-11):

```
envkit reference --set tools/envkit/sets/<sheet>.json --sheets <sheets> --output output/envkit/signs/references/<sheet> --bindings <bindings> --asset <sign>
envkit enlarge   --root output/envkit/signs --bindings <bindings>
envkit built     --set tools/envkit/sets/signs-built.json --references output/envkit/signs/references/sent --output output/envkit/signs/built [--prop <name>]
```

The chosen reference of each sign is copied by hand to `output/envkit/signs/references/selected` as
`<sheet>--<asset>-s<seed>-b0.png` (the sheets share asset names; no command does it) and enlarged to `sent` as a Meshy reference is, so
the face is cut from 2048 pixels or more. Where a sheet draws small lettering, state it in the asset's `notes` before
the reference is drawn: ten signs' first drawings guessed at it ("CLIMIC", "CUSTONG"), and other seeds guessed again.
A word the sheet draws differently needs the note to say it replaces the source's (the Olympics display's WINTER GAMES). A sign of the built set states `"shape": "sign"` and:

- `of`: the `<sheet>/<prop>` it makes. `envkit props` counts it as built in code, not as one to make.
- `mount`: `wall` (the panel alone; the game set lifts it), `ground` (a pylon or monument, on a `base` plinth
  `[width, depth, height]` where it has one), `posts` (a round post at each end), `pole` (one pole under its middle),
  `feet` (two legs, each on a foot across it) or `arm` (hung under an arm from a wall plate at -x).
- `size`: the panel's `[width, depth, height]` in metres. `clear` is the height of its foot above the ground on
  posts, a pole or feet, and `post` how thick they, or an arm, are. A sign on a wall or an arm is lifted by the game set.
- `reference` and `front`: the picture and the four corners of the face in it, as for a built panel. Most references
  are drawn at an angle: the corners are the true corners of the flat face, not a rectangle round it, or the lettering
  slopes on the sign in the game (some forty signs did, 2026-12-11). A face whose lines lean a degree or more on the sign,
  across its middle or across either half, is refused when built; `"slant": true` is for a design that is itself
  diagonal (the Horizon pylon, the Penrose totem, the T-Bird pylon's rising wordmark, the Evo pylon's slanting band);
  it turns the check off for the whole face, so look at such a sign's other lines yourself. Leans up to ten degrees are looked for. The corners are read off the
  picture by hand and moved until the build passes and the lettering reads level in `envkit view`; the scratch solver
  that settled the first sixty-two (`square/solve.py`, `solve2.py`) is in the archive
  `envkit-signs-worktree-ignored-2026-12-11-v1`, not in the repository. A plinth's
  `foot` is the corners of its front, where the picture's stripes or stone are to show on it.
- `double`: false for one face on a mount that otherwise shows the picture on both (every mount but `wall`). A sign
  with an arrow has one face: each face reads the right way round, so the arrow on the back would point the other way.
- `lit`: `face` for a panel lit from within (dimmed, so its picture does not wash out), `screen` for a dark display at full strength (the departures board was all but dark by night as a face), `neon` for bright tubes on a dark board (refused where under 2% of the face is bright and coloured: such a sign stands dark by night and is lit as a face); left out for a painted sign.
  `lamp`: true for a lamp bar over the face, whose underside is light; not on an `arm`, whose hangers rise there.
- `steel`: the colour of posts, arms and a plain plinth, read off the picture.

`built.json` gives the model's `height` and its `lit` boxes (the set's own `lit` is kept there as `litAs`), which the game set copies (with `"square": false`, and
both in `measuredAt`, as a bar piece does), each box raised by the sign's `lift`. The game set's entry is written by hand; a test holds it to the built set (`test_signs`), so a sign changed in one is changed in the other. `"backing": true` is for
panels apart on one plate and for a shaped outline: the picture's background within the face is painted `steel`, where
a face that reaches the background is otherwise refused. A lit box stops short of the
panel's edges, foot and top: a box to its very edges lights its plain edges too, and a plinth's top. Two faces of one
picture take one box through the panel, since a conversion gives each texel of the picture to one face alone. The model is centred by its bounds, as a conversion stands
it, so a lamp bar or an arm puts the panel off the origin: take the boxes from `built.json`, not from the panel's size. A sign's light is `"light": null`: it glows and does not light the
street; one drawn with floodlights of its own takes a light at the lamp, as any lit prop does. A sign that is no
box (a cut-out shape, bare neon tubes, a broken slab, a truss) is still generated.

### Props made locally

A simple prop can be made on the shared ComfyUI instead of through Meshy: no credits, about five minutes each, and
coarser painting (labels, bottles and screens come out better from Meshy).

```
envkit local --set tools/envkit/sets/<sheet>.json --references <root>/references/selected --bindings <root>/references/bindings.json
             --output <root>/local --prefix <sheet's two letters>- --attempt l1 --asset <name>[:triangles] [--asset ...] [--fine] [--keep-going]
```

Each prop becomes `<root>/local/<prefix><name>-<attempt>` (`model.glb`, its maps and a record beside it), a folder a game
set reads by `"source": "local/<prefix><name>-<attempt>"`. The references folder holds one picture of each prop
(`<name>-s<seed>-b0.png` as `envkit reference` leaves it), so it is `selected`, where the chosen ones were copied, and
not the run folder, which holds each prop's sheet crop `<name>.png` beside its references; two pictures of one prop
there are refused. A prop whose
folder is there is kept, so a run that stopped is taken up by the same command, and a new attempt takes a new
`--attempt`: a kept prop's line says where it was made otherwise than is asked now (`differs`: count, grid or seed). A prop is cut to 3,000 triangles unless it names its own count; `--fine` remeshes on the fine grid for
props whose small parts matter and wants 12,000 or more. A prop the set states the `same` as another's is refused
without `--same`. The shared ComfyUI is used as it stands: a busy server stops the run, and nothing here starts
or restarts it.

Each prop's line gives its warnings: thin walls the cut crossed, scraps beside the prop, and a cut-out that may
have taken a pale part of the prop. Read them, then look at the props:

```
envkit view --models <scratch game set> --root <root> --model <name> [--model ...] --closeup --output <scratch> --page <scratch>/sheet.png
```

`--closeup` draws each model from five eyes set by its own size (front left, front right, back, from above, from
below) and `--page` lays them out a model to a row under its name and size. This is the sheet a batch of props is
reviewed from. For standalone flat-lit Blender review renders of a single `.glb` (four views plus `stats.json`), run
`blender -b -t 4 --python tools/envkit/preview_blender.py -- MODEL.glb OUT_DIR`.

### Bar counters, built

Pieces that must join are built, not generated: a generated straight, corner and end never shared one section
(Happenstance's bar, 2026-12-04; user 2026-12-07: "procedurally generate the modular bar parts"). `tools/envkit/bar.py`
draws every piece from one cross-section (1.10 m high, 0.70 m deep at the top, a 1 m module) and paints it in a style:

```
envkit bar --output <root>/bar --style club|neon|scrap|lounge --piece straight1|straight2|straight3|cornerOut|cornerIn|end|backbar1|backbar2 [--seed <n>]
```

Each piece becomes `<root>/bar/<style>-<piece, lower case>-s<seed>` (`model.glb`, its maps and `bar.json`), a folder a
game set reads by `"source"`; a folder that is there, an unknown piece or style refuses the whole run before any piece is built. `bar.json` gives the piece's joints (a place and a
heading on the floor: pieces placed joint to joint meet in one outline) and its `lit` boxes, which the game set
copies. The styles are materials alone: `club` is the Happenstance sheet's (steel top, dark framed panels, red light
under the top), `neon` gloss black with lines of light, `scrap` tread plate and corrugated sheet with no light, and
`lounge` black stone, dark veneer and brass. A corner turns a quarter round a 1.05 m radius; `cornerOut` has its
customers outside the curve and `cornerIn` inside. A back bar is the counter against a wall with two shelves of
bottles before a lit back; its bottles stand where its seed puts them.

In the game set a built piece states `"square": false`: a conversion otherwise turns a model to its smallest box
(a quarter round by 45 degrees) and its joints no longer lie where `bar.json` says. A piece with `lit` boxes says
so in `measuredAt` too (`{"height": 1.1, "square": false}`): the boxes are of the piece as it was built.
A `flap` is the way behind the bar: a module long and joined as a 1 m straight is, two posts' width of counter with
the 0.84 m between them open under the top, which lies shut across it (user, 2026-12-08; first drawn raised). It states two
`blocks`, its stubs. Its faces to the way through are painted from the whole of the bartender's band: a sliver of
the plain band drawn out over them, the conversion mended with the flap's picture when it stood raised beside them (`convert.relaid` takes
any sound surface within 12 cm of a face's plane).
A corner states `blocks` too, the builder's own (`bar.blocks`): six convex polygons along its curve in place of the
one block on its footprint, which shut the floor between the counter's inner edge and the chord across it, 0.2 m
deep (review, 2026-12-08). Any placeable that bends round walked ground can state them; the conversion refuses
blocks that leave a corner of the model under head height more than 3 cm outside them.
A style's counter pieces are painted from one picture and its back bars from another, so only the first of each
(`s1`, `bb1`) ships its colour, relief, shine and roughness maps; the others state `"skin": "<that model>"` and their
materials name its maps (32 full sets were 38 of the pieces' 56 MB, 2026-12-08). A piece with a skin still ships a
material and a lights-out material of its own name, its own glow map, which is of its own lit parts, and a 16-pixel
picture of its own name for the game to find its material by. `envkit game` refuses to convert either of two such models while their generated
pictures differ, byte for byte, so after a change of paint build and convert the whole style again; the set refuses a
skin on a model whose pictures are retouched.
`test_bar` holds the published set to the builder's own heights and boxes, so after a change to `bar.py` copy the
new boxes into the set, build and convert the pieces again and register them (`envkit placeables`). Its maps never repeat (the
game does not tile a texture), so a piece's faces are cut a module at a time. A texel glows by the one place it is
read at: where faces at several places are painted from the same rows (a back bar's top, shelves and cornice), one
`lit` box takes in all of them. The published set is `tools/envkit/sets/bar-game.json` (`ek_bar_<c|n|s|l>_<piece>`,
rows 23020-23055); the Happenstance sheet's `bar-straight`, `bar-corner`, `bar-end` and `back-bar` views are covered
by the `club` pieces and are not generated.

### Fittings, built

Plain furniture and fittings are built too (`tools/envkit/fittings.py`; user, 2026-12-08, shown each beside its
generated one: all of them replace the generated ones): what is made of boxes, turned parts and a section drawn along
a run comes out cleaner, lighter (58 to 776 triangles where the generated ones had 12,000 to 40,000) and to the size
asked for, and pieces that join share a section and a picture.

```
envkit fittings --output <root>/fittings [--piece booth1|booth2|boothCorner|ventCeiling|ventWall|fan|cafeSquare|cafeRound|cocktail|meetingTable|boothTable|arcade] [--seed <n>]
```

Each piece becomes `<root>/fittings/<piece, lower case>-s<seed>` (`model.glb`, its maps and `fittings.json`, which
gives its height, its `lit` boxes and its `blocks`). A booth's back is to -y and a wall grille looks to +y; a corner
booth's legs lie along -y and -x and it states two `blocks`, its legs, so the floor in its crook is walked. In the
game set each states `"square": false` and says so in `measuredAt`; the booth pieces state the 2 m bench as their
`skin` and the ceiling grille the wall one. They are published under the Happenstance props' names in
`tools/envkit/sets/happenstance-game.json` (`test_fittings.PUBLISHED`), which `test_fittings` holds to the builder's
heights, boxes and blocks: after a change to `fittings.py` build and convert them again, register them (`envkit
placeables`), and rebuild the srx02 rooms, which bake the booths and tables (`tilekit rooms --spec
docs/tilesets/srx02/merge.json`, then `merge` and `compile`). A piece of another size than the one it replaces moves
what stands with it in a room: seats, lamps over a table, the wall it backs on to. The fan does not turn. The
Happenstance sheet's `booth`, `booth-corner`, `ceiling-vent`, `ceiling-fan`, `meeting-table`, `cafe-table-square`,
`cafe-table-round`, `cocktail-table` and `ar-terminal` views are covered by these pieces and are not generated.
`boothTable` is a 1.4 by 0.75 m top on two columns, for between two 2 m benches: a cafe table there was too small
(user, 2026-12-08). A prop with a screen is listed under `glowing` in `docs/placeables/screen-motion.json` (user,
2026-12-08: "Our displays should all be animated"), or under `pulsing` where its display is not blue or green, which
`tilekit motion` tells by refusing it, or under `blue` where green lamps beside the screen are to stand still; `envkit placeables` writes its material anew, so run `tilekit
motion` after registering one again (`test_motion` fails until then). A changed material also asks for `tilekit
compile` again, which `test_compiled` says (CI of PR 246 failed on it, 2026-12-08). `arcade` is
the AR gaming cabinet: its screen's letters are strokes (`AR_STROKES`) drawn as tubes of light, and its one `lit` box
takes in the screen, the marquee and the trim on the side panels' front edges, by their colour.

In a room (`docs/tilesets/srx02/rooms/`) a bar is laid piece by piece, joint to joint: a counter's front is +y
(`fronts.json`: `n`), an end cap that `faces` as the counter does closes the end to the counter's left as its
customers see it, and one that faces the other way the other end. A room of several tiles keeps its counters and back
bars clear of the lines between its tiles (the nightclub's long bar is two for that) and out of a door's swing; the
build refuses both.

### A building with walls in relief, built

```
envkit built --set tools/envkit/sets/<name>-building.json --references <pictures> --output <root>/built [--prop <name>]
```

A shop, an office or a small plain building is built in code by `tools/envkit/building.py` (user, 2026-12-29:
`docs/envkit/buildings-plan.md`), where `shed` would leave its front flat. The set is `{"buildings": {name: spec}}`; the module's head
describes a spec. In short:

- **Size.** Read it off the drawing by a 2.1 m door leaf, and keep about half a metre of ground inside the tile group's edge.
- **Walls.** One flat, square-on elevation for each wall that differs, drawn at the wall's own proportions, bare: no sign, lamp,
  pipe, cabinet, plant or lettering in it, since those are parts. Never straighten one out of an angled picture. A wall with no
  lettering may be shown `mirror`ed on the other side.
- **Relief.** Read each window, door, pier and band off the finished drawing in metres and state how far it stands back or out.
  A drawing never lands exactly where it was asked to: measure it, do not reuse the numbers in the prompt. A window on a picture
  that two walls show is stated whole on both. Keep an arch off the building's corners.
- **Parts.** What stands on the roof or hangs on a wall is boxes, plates, round pipes, turned pieces and rails. A part that
  touches nothing, or reaches under the ground, is refused. A turned piece is open at an end whose ring has a radius: close with
  a ring of 0 one that is seen from below, such as a lantern's cap.
- **Name and high windows.** Where a painted name is on the front, give the roof an `inside` picture, or it reads backwards inside the
  parapet. A window that reaches the parapet's depth needs one too, and is refused without it: the lining would show the window
  again and leave its top dark, as on the corner office until 2026-12-29. A plain wall's picture will do.
- **More than one box.** A building of several states `blocks`, each with its place, size, walls, roof and parts: a taller hall
  between two wings, an office with a canopy beside it. A block that stands off the ground is open under it: a checkpoint's lanes are a
  raised block on pillars, and the walkmesh leaves them open. Keep a lane 3.5 metres wide between its pillars, and look at the walk picture before the drawings are made.
- **Round and cut corners.** A block with a `line` in place of a size has one wall that follows it: a curved glass wing, a round marquee, a booth
  with cut corners. Draw that wall unrolled, as long as the line. Where the block stands forward of its neighbour, carry the line back into it at the end, or one looks in
  at the open end.
- **Leaning walls and domes.** `lean` on a block draws its walls in by that many metres at the top, or out if negative: a battered tower or
  pier, a control cabin whose windows slant. Glass on a leaning wall asks for a block with a `line`. A turned part with `sides` and `wraps`
  shows its picture that many times round: one drawn bay makes a glass dome.
- **Ground under a canopy, as a placeable.** State `"walkUnder": true`. Wings that meet in an L still count as one shape, and its hull shuts the
  bay in their crook: the clinic's ambulance bay was shut that way (2026-12-30). State its `blocks` instead, one for each wing and pillar.
  So does a stepped plan without a canopy: the Ghostwalker compound shut 23 m² beside its annexe and the sports clinic 17 m² round its bay.
  `test_building` measures the open ground every building shuts, and a walk in the client shows it.
- **No two blocks in one plane.** Keep walls, parapets and roofs of blocks that meet two centimetres apart, or two pictures flicker over each other. The build refuses it where both can be
  seen, since four shipped roofs did so (2026-12-30). A block's parapet lies inside its wall by `thick`: look there first.
  The same goes for a part: a pier or a sign under a raised block whose face stands at `out` 0 and reaches over the foot of its wall flickers there (the Hub's gate, 2026-12-31). The build refuses that too.
- **Room beside slanted glass and doors.** Slanted or round glass is lit in a box square to the axes, so a neighbour's wall close beside it glows too; and a door
  needs its metre of width and a step before it free of other blocks. The build refuses both.
- **Glowing tubes.** A tube is lit in one box round it. State one that runs round a board as a pipe for each leg.
- **Game set.** Copy `height`, `door` (add `type` 58 and the measured `leaf`) and the `lit` boxes from `built.json`. They are on
  the finished model as the game centres it, parts included: build again and copy them again after moving a part. State
  `"square": false` and `"measuredAt": {"height": <height>, "square": false}`: the walls are square already, and squaring them again
  moves the model off its lit boxes. A building under ten metres a side states `"least": [2, 2]` so that its walls keep off the
  edge of its tiles.
- **Light.** Each glowing part has a patch of the maps to itself, so each can be lit apart. A picture's own lamps and coloured
  goods light at a `saturation` of 0.3 and a `value` of 0.55; a pale office behind glass shows only its monitors at that and
  takes 0 and 0.4. Tubes and letters drawn with a white core light only at their rims under those limits: give them a `saturation` of 0. Look at each with `view --lit`.
  Give long rows of small lights `"halo": false`: a placeable holds 31 meshes, and each halo is one (the Hub's gate failed to compile with 26 halos). State a tile `lamps` entry at the lamps over the front and by the back door,
  or the ground before a lit shop stays dark.

### A gabled shed, built

```
envkit built --set tools/envkit/sets/<sheet>-shed.json --references <pictures> --output <root>/built [--prop <name>]
```

A plain gabled building (a hangar, a warehouse) is a box under two roof slopes, and only its paint tells it from
another. `tools/envkit/shed.py` builds it exact instead of generating it (user, 2026-12-11: "try the hangar as a
code-built trial"; accepted 2026-12-11 after the hangar, and run by `built` since): four measures (`"size": [width, depth, eave, ridge]`, sized by its door) and a picture for each
of four faces. The front and the rear are pulled square out of a picture from the corners of
each wall's rectangle, eave to foot, clockwise from the top left as fractions of the picture (the hangar's out of
its two three-quarter references, which only a wall that flat survives: draw a flat elevation instead, see below); the gable above is the
same plane carried up, steadied by its `peak` where the four corners leave it off centre. Corners are never quite on
the drawn edges, so the builder fills over the background the plane takes in along a roof line, at the peak and along
the foot with the wall next to it (the hangar's first builds kept a white line along the rear rakes and a white band
along the front wall's foot, 2026-12-11); a face more than 1% background is refused ("move its corners in"), and
what the plane carries in from past the picture's edge counts as background. The side wall and one roof
slope are flat elevations drawn for the purpose with the Codex CLI from the two references (square on, the face
filling the picture on white): a reference shows them too slanted to read. One side picture paints both side walls
and one roof picture both slopes. The result is a model folder as `built` writes one (`model.glb`, four 4096 pixel
maps, `built.json`), 14 triangles, about 130 pixels a metre for the Centennial hangar against the 47 a generated
building of its size gets. To find the measures, pull the wall square and read the door: its leaf is 2.1 m high.

Made for the Centennial hangar (`centennial-airport-buildings-shed.json`, 17 by 18 m, eave 5.7 m, ridge 8.1 m;
`centennial-airport-game.json`): the tile group `CA_Hangar` (`ek_ca_hang`, 2 by 2, colour 2048, since at 4096 its
relief map is 21 MiB, over the 15 the repository takes without an exception; its door hook at
the front man door) and the placeable `ek_ca_hangx` at 2048 for hangars that only dress a scene (user, 2026-12-11:
"build the tile group and add the placeable at 2048"). A shed as deep or as wide as its tiles is refused ("the
group leaves no ground around it"): the hangar was first measured 20 m deep and built 18, which also suits its
side elevation better. Seen in the client on 2026-12-11: the placeable by day from three sides, and the group in
the city tileset by `check group --mode walk` (five walkers, to the door and to each side, none short): whole,
crisp, no seam at a corner or the ridge, the man doors the figure's height. Not seen: the suburb tileset, the
night (its painted lamps do not light), the door's transition, the Toolset. What it leaves out is everything that
stands off a wall: the roof vents, the lamps, the door frames and the roof's overhang are paint. A building made
this way is not generated as well: both its views in the sheet's `-buildings` set say so (`"skip": "Built in
code, not generated: a shed of <sheet>-shed.json."`), which keeps them out of the reference and Meshy steps.

A ridge level with the eave is a flat roof: the shed is a box of ten triangles, and its roof picture is the whole
roof seen from above with the front at its foot. Three were made on 2026-12-11 (`envkit built --set
<sheet>-shed.json`): the Centennial customs and cargo building (`CA_Customs`, `ek_ca_cust`, 29 by 14.5 m: drawn
30 m wide, which is exactly three tiles and "leaves no ground around it"), a wing of Union Station (`US_Wing`,
`ek_us_wing`) and the Olympic athlete village block as plain apartments (`OC_Apartments`, `ek_oc_apts`), each also
a placeable (`…x`). What they taught:

- **Every wall is painted from a flat elevation, the long ones too.** The first builds pulled the fronts and rears
  out of the three-quarter references, as the hangar's were. A hangar's wall is flat and survives that; a wall
  with depth does not: balcony recesses, window reveals and canopies keep the sides the angled view showed, and
  the storeys drift (user, 2026-12-11: "there is a ton of skewing due to the angles of the reference images").
  Draw the front and the rear square on with the Codex CLI from the two references, as the end wall is drawn, and
  state the corners of the drawn rectangle (`"front": {"reference": "<name>-wallfront.png", "corners": ...}`).
  Count the doors and windows of the drawing against the reference.
- **Branding that ties a building to one place comes off the wall and becomes a prop**, so that the building
  serves elsewhere: the athlete village lost its snowflake (now the wall plaque `ek_oc_snow`, a `panel` of
  `olympics-complex-built.json`, hung 2.6 m up by its game set's `lift`) and the wing its CAS plaque (user,
  2026-12-11). Ask the image tool for the same drawing with the one thing removed.
- **A drawing is made at its face's measures.** The first end wall of the apartment block was drawn square for a
  wall of 13 by 16.4 m, and the wing's roof 1.9 to 1 for 29 by 12 m: each was stretched onto its face by a
  quarter, its windows too tall and its round vents oval, and the checks' front, rear and side views did not show
  it. State the face's width and height in the prompt (the building's `size`, not a guess), give the end wall's
  drawing the front elevation so that its storey bands meet the front's at the corner, and ask for round things to
  stay round. `built` now refuses a square-on picture whose proportions are more than 8% off its face's ("too
  wide/tall for the face"); a face seen at an angle is not judged. Measure with the builder (`shed.stretch`), not
  by the picture's size: its margins hid 13% on the customs building's end wall, which is painted from its drawing
  without the narrow end panels (stated corners). A drawing a little too long can lose its ends that way; one too
  short is drawn again or the building's measure fitted to it (the apartment block is 12.2 m deep for that). A
  stretch that was seen in the game and kept is stated on the face with its direction (`"stretch": 0.13`, too
  wide; negative, too tall), so the set still builds, and only that way and no further; no
  shipped face states one (the hangar's side wall, 12.5% too wide, was drawn again on 2026-12-15 instead).
- A wall that reaches its face's ends keeps them: the sideways fill once drew every row in a hundredth from both
  ends, which smeared the ends of the wing's walls.
- `check props` takes one building at a time ("do not fit one row"), and `check group` asks for the group to be
  installed first.
- **A prop that is a few boxes is built, not generated.** Before a batch goes to Meshy, look at each reference: a
  barrier arm, a plain scanner frame, a curtain on a rail, a flat hanging, a pod, a block bench or a ladder is
  `"shape": "blocks"` in `tools/envkit/sets/blocks-built.json` (`tools/envkit/blocks.py`, 2026-12-15). Draw a flat
  square-on front elevation from the prop's sheet crop, and for anything seen from all round (a cabinet, a kiosk, a
  locker, a case) a side elevation and a view from straight above as well (`side`, `top`: front at the picture's
  bottom), its depth read off the side drawing: with the front alone its ends and top are a blur of the front, and
  fifty-one cabinets read as painted from one direction (user, 2026-12-16). What is flat needs the front alone. State
  each box as its rectangle on that elevation and its depth, and take the prop's length from the drawing's
  proportions. Enclosed white (lattice gaps, the space between rungs) counts as the prop and is painted white: give
  each rung its own box, and where bars, mesh or braces share one box cut the gaps out of the drawing before
  building (an alpha channel, dark colour under the gaps), with `envkit cut --picture <drawing>`: it writes
  `<drawing>-open.png` beside the drawing, which is left as it is, and tells the pieces it cut and the smaller ones
  it left. `--region left,top,right,bottom` (shares of the picture) keeps it to the part that has the gaps, where a
  white label or a lamp elsewhere would be cut too, and `--least` is the smallest piece taken. The prop is then seen through there on every face painted
  from that drawing, and the converter keeps it (`seeThrough` in its report). A cell door, a mesh shutter and a
  billboard's truss stood on white panels, then on dark paint, before they were cut (user, 2026-12-17: "shouldn't in
  between the bars be transparent?"), and a look through all 144 found ten more: the strip over a rack of shields,
  the rings of three curtains, the rails over a gate, the gaps round a banner and two green screens, the strip under
  a barrier's rail. Keep dark paint for a deep prop whose gaps are shadow (a rack of drums, shelving): `envkit cut --dark` writes
  `<drawing>-dark.png`. A prop with a
  `rear` elevation is cut in that drawing too, and one with a `side` in its side. Glass is not cut: a pane cut out
  is a pane gone. `envkit built` names a box whose front is more than 5% plain white, the off-white of a `-filled`
  drawing too; a lamp, a white sign or white paint is named too, and is left. It also names a prop cut in its front
  drawing and not in its rear one. Only what is see-through inside the prop's outline is a gap, so a cut-out
  picture's own ground is filled as a white one is; and `envkit game` and `envkit tiles` refuse a colour picture
  that is see-through in places unless its build record says it was cut (`built.json`, `open`), since the converter
  keeps such texels and a generator's picture with an alpha channel would ship with holes (review, 2026-12-17). Look at the fronts as they are painted before the client does, each box's front
  face of the colour map laid back at its place: the drawing alone does not show which white lies on a box. A rear face mirrors the front. `envkit check props` takes four props a run.
  The game set states the height of the boxes (`envkit built` prints it), not the drawing's: the converter scales a
  model to its stated height, and a desk drawn with monitors on it came out half as large again (PR 270, 2026-12-16;
  `test_blocks` holds the set to it). A frame, gantry or portal states `"walkUnder": true`, or its posts as `blocks`
  where its lintel is under head height, or it shuts the way through it; a prop with `lift` states `"hung": true`.
  So does a tower whose balcony stands out over its shaft (review, 2026-12-23: 0.7 m of open ground was shut round one;
  `test_blocks` refuses an overhang of half a metre that says neither).
  An elevation shows one thing at a place, so a chair before a desk or a lamp before a wall states its `paint`, a stretch
  of its material drawn elsewhere on the front elevation (batch of 2026-12-24). The converter centres a model on what it
  holds, not on its stated `size`: `lit` boxes and the light's place are stated on the centred model, or a cable that
  hangs out behind moves the lamps out of their boxes. `built` names the parts that touch nothing which stands on the
  ground (review, 2026-12-24: a camera's handle stood 4 cm off its head and carts rode 6 cm over their wheels, both seen
  in the client and passed): carry each to what holds it. One that hangs on
  purpose (a hologram, one of a row of wall panels) has one of its blocks named in the prop's `apart`: `[2]`. `test_blocks`
  holds the whole set to it.
  A curtain is walked through and stands over a Troll (user, 2026-12-17: "curtain props need to be able to be walked
  through", "at least 0.9 x troll height", then "make them 1.1 x male troll height", then "drop them down to
  2.7"): state its posts alone as `blocks`, each no wider than 0.1 m, and build it 2.7 m high: over 0.9 of the
  Troll male's 2.7627 m and under the 2.8 m of the lowest interior ceilings (`docs/tilesets/srx02-plan.md`), which
  3.04 m stood through (review, 2026-12-17). Hold an indoor prop's height to that ceiling before making it taller. The Street Doc curtains and the Coffin Hotel divider were
  drawn 1.8 to 1.9 m and blocked their whole length; their drawings were lengthened between rail and hem, not
  scaled, so rings, fittings and footprint kept their size: `envkit lengthen --set <built set> --prop <prop>
  --references <folder> --height 2.7 --band 0.12,0.9 --suffix tall27` writes each elevation's `-tall27` picture and
  prints the size and box fronts to state in the built set (a band is the part drawn out, as shares of the outline
  from its top; several for a prop with a rail half way down). An elevation that states its `corners` is drawn out
  between them and the command prints its new corners too, to state with the new picture. A drawing cut again (another
  `--region`, or `--dark` beside gaps cut open) keeps what was see-through in it. Neither command writes over a picture: a new version
  takes a new name. Send a walker through with `envkit check props --mode
  walk` and a target behind the cloth: its record says whether it went round (`test_blocks` holds the set to both).
  A side or top that is no plain rectangle (a counter before a wall, legs, a post on a base) is drawn over an outline
  made from the boxes, attached as a third image, so each box finds its own paint; a drawing is of the boxes and its
  `corners` are the whole elevation's, worked out from where the boxes lie in it.
- **A prop with slopes, round parts or pipes is built too** (user, 2026-12-21: "Extend the builder"): a block of the
  same `"shape": "blocks"` prop may be an `outline` carried through its box (seen from the front, side or top: a
  console, a barrier, an arch, an eight-sided booth), `taper` to a roof or a tent, be `round` (`upright`, `across`,
  `deep`, with `rings` for a dome or a rim) or be a `pipe` along a path. `tools/envkit/shapes.py` states every key.
  Draw the same flat square-on elevations. Read an outline's points off the drawing that shows it and state them as
  shares of the block's own box, and draw the box in until the outline reaches all its edges.
  - Draw the side and the top of what is seen from all round: a slope is painted by the drawing it looks at most, and
    a face with no drawing gets one flat colour, that of the drawn sides (a booth's roof needs its top view).
  - A drum that stands upright shows its front four times round, so a tank's number is on all four sides; draw a
    `side` where that is wrong. One that lies across is its front mirrored behind, as a pipe is: a lettered one states
    `"rear": "same"`, and lettering on a pipe goes on a box in front of it.
  - A pipe the drawing hides or leaves out takes its paint from another stretch with `paint`, or its own middle
    colour with `"plain": true`.
  - **A body that bends or droops is one turned solid** whose rings lie off its axis (user, 2026-12-24: "try to build the
    rest in code"): an aircraft's fuselage, a swept wing with its dihedral, a fin, an arm or a leg from shoulder to hand.
    Its cuts all have one shape, so state the box in the proportions of a cut. A windscreen or a stripe is painted by
    where it lies on the skin, on the front and the top drawing alike, or it breaks where the one goes over into the other.
    A wing's underside takes the top drawing's paint, since the front shows the body there: look at an aircraft from below too
    (review, 2026-12-24: the cargo jet's stripe lay across its wings).
  - **Plants are `leaves`**: flat blades along middle lines, seen from both sides. Long plain leaves (bamboo, agave) are
    shaped by `widths`; a fir's branch or a flowering stem is a picture cut out of the front drawing. Lay each branch twice,
    the second rolled by `turn`, or it is a line when seen from its edge. The cut must lie on its picture to the pixel: the
    drawing has a margin round it that the cut has too.
  - **People are a `figure`, never turned solids** (user, 2026-12-24, on the containment pod's sleeper: "doesn't look very
    realistic"). A figure is a finished body in `tools/envkit/sets/figures` (`shapes.figure_file` writes one). The sleeper is the
    pack's own Human body and a library head fused into one skin, bent at the joints and dressed in paint. A person the kit
    holds already is used again: state another `at` and `tall`. Judge a figure by its face from near, not by the prop from afar.
  - `envkit lengthen` draws out plain boxes only.
  - The converter turns a model to its smallest footprint. An outline whose smallest box is not square to the prop (a
    triangle, five sides) states `"square": false` in the game set, and in `measuredAt` where it has one.
- **Before a batch goes to Meshy, audit it** (user, 2026-12-16: "I don't want to waste meshy credits on things we
  don't actually need or that have already been completed"). Map every catalogued prop back to its sheet asset, put
  the batch's drawings side by side, and sort them: what is flat stays as built, what is a box or a few (a cabinet, an
  enclosed booth, a table of a top and four legs) is built with side and top drawings, and only what has open
  shelves, curves or things standing on it is generated. Forty props listed for Meshy came to eighteen sent.
- **A prop of boxes with no rear elevation shows its front mirrored behind.** Lettering then reads backwards and a
  screen shows, and glows, on the back (HORIZON behind its billboard, BAY 2 behind its dock door, a console's map on its
  back; 41 of 123 props, review of 2026-12-16). Decide the back of every prop whose front bears lettering, a logo or a
  screen: a thing with two faces (a door, a banner, a sign on posts, a booth) states the front's picture as its `rear`
  too, or `"rear": "same"` on each box where its boxes do not lie the same mirrored or are things of their own (a row
  of banners: with the whole picture as the rear each banner showed its fellow's design behind); equipment with a back
  (a kiosk, a terminal, a cabinet) states `"plain": "rear"` on its boxes, whose backs are then panels in the casing's
  colour, and its lit boxes start at the middle (`y` from 0), so the back does not glow. On a two-faced prop a lit box
  off the middle is stated twice: on the front (`y` from 0) and mirrored across the middle behind (`y` to 0); one box
  through both faces lights the wrong place on the back. The middle is the prop's under a `rear` elevation, and the
  box's own where the box states `"rear": "same"`, whose back is its own front: the cashier booth's beacon, off the
  middle of its roof, was dark along one end from behind with its fellow mirrored about the booth's (review,
  2026-12-17; `test_blocks` holds the set to it). `envkit built` prints a note for each prop it leaves
  mirrored; look at the back in `check props`, by night too, before registering.
- **A lit box is drawn in to the lamp.** A box with room about the lamp lights whatever pale or bright paint lies in
  it as a hard rectangle by night: the wall about a lamp, a yellow counter edge, rust flakes (seven props, review of
  2026-12-16). Read the lamp's own bounds off `envkit view --model <name>:0 --lit`, which draws what each box lights
  on a measured grid, and look again after converting.
- **An enclosed reception desk is an alcove, not a counter against a wall** (user, 2026-12-16: "enclosed alcoves with
  room for chairs and npc's inside"). Build it 3 m deep: a 0.7 m counter, 2 m of clear floor, end walls, the logo wall
  at the back and the roof over all, and state the counter and the walls as its `blocks`, or the whole footprint is
  shut and nothing can be placed inside. Leave a slot a metre wide in one end wall, behind the counter and open to
  the roof, in the boxes and in the `blocks`, or no walker gets in (user, 2026-12-16), and send a walker in: `envkit
  check props --mode walk --model <name> --target in=0,0` (metres from the prop's middle as one stands before its front,
  x to the right, y away) logs its path every quarter second and refuses one that stops short or passes through what
  the set says blocks; `walks.json` beside the captures holds the path. Give it a plain `rear`, or the
  logo reads mirrored on its back. A lit box of
  such a prop lies on the face that carries the paint (the roof's and counter's fronts, the back wall's face), not
  through the whole depth.
- **A building with its ridge along its length is a shed lying sideways.** The builder's ridge runs from front to
  rear, so a long range under a pitched roof (the Nexus academy wing, 2026-12-15) states its gable ends as `front` and
  `rear` and its long wall as `side`: one drawing paints both long walls, mirrored on the far one, so the entrance
  shows on both and a rear door is left out. A gable drawn square on states the corners of its rectangle and its
  `peak` as an angled one does; where shoulders at the eave leave white inside the gable, move the corners in. A roof
  slope wider than the tool's 3 to 1 is cropped by its corners, not stretched. A building one tile wide with a door in
  that side asks its group for a second column (`"least": [2, 3]` in its `tiles`, the fewest columns and rows):
  without it the door has no ground and the group is refused.

Seen in the client on 2026-12-11: each placeable by day from three sides, and each group in the city tileset by
`check group --mode walk`, none short. Not seen: the suburb tileset, the night, the doors' transitions, the Toolset.

## 3. The game set

```
envkit view --source <root>/meshy/models/<key> --height <metres> [--source <key2> --height <metres> ...] --model 01 --output <root>/view [--page <root>/view/all.png]
envkit view --models tools/envkit/sets/<sheet>-game.json --root <root> --model <name>:02:300:0.25 [--lit] --output <root>/view
```

The first draws generated models square on from each side with a metre grid, before the game set names them, each
at a first guess of its height (`--source` and `--height` repeat in pairs); `--page` also puts every model drawn on
one page, to compare the props of a sheet at a glance. The second draws a model as its game set makes it. Read the boxes of lit parts, paint, smoothing, mesh panels,
fences and the door from the grid, in metres on the finished model, and state `measuredAt`: the height they
were read at, or `{"height": ..., "lift": ...}` with each of `lift`, `turn`, `signTilt`, `length` and `depth` the model states,
since the boxes are on the model as lifted, turned, tilted and drawn out or in. Change any of them and the set is refused until
the boxes are read again. `--lit` shows what the lit boxes light. The drawing lets deeper faces show through nearer ones:
what a surface looks like is settled in the client, not here. `--eye` draws it in perspective as the game does, a face
only from its front: a hole there is a hole in the game.

A model scaled to its height can still come out the wrong length (the rail yard's 20 ft container came out 3.5 m long
at its 2.6 m height): `length` draws it out along the longer side of its footprint to that many metres, its height and
width kept. `depth` does the same to the shorter side: a generated door came set in a block of stone 1.7 m deep
and was drawn in to 0.6 m (Talismonger, 2026-12-15); look at a wall piece from the side before registering it, and
give a wall piece its `lift`. Every model is looked at from all round and above as it is converted, and a face seen mostly from behind
is turned round (`turnedFaces` in the report): from 2% to a quarter of each of the rail yard's 25 Meshy models was
wound inside out, a hole in the game. A hole with nothing in it at all is closed with `close`, three of the model's own
vertices a face, read from `envkit view --eye`.

Size a building by its door: scale it until the door leaf is about 2.1 m, then choose the tile group's size.
Its door hook is door type 58. Screens and signs are lit.

Measure before the game set is written, so nothing is measured twice:

```
envkit measure --source <root>/meshy/models/<key> --height <metres> [--leaf <metres>] [--probe label=x0,y0,z0,x1,y1,z1 ...]
```

It prints the footprint and the slab (its top and outline) at that height and, given the door leaf's height as read
there from one close `view --eye --grid 0.5`, the heights worth standing the building at: the one that gives the door
2.1 metres with the tiles it then takes, and for each smaller group the tallest that still fits it with the leaf that
leaves. Choose between them first: the Shiawase Barrens power station was measured at 10 metres (3 by 2 tiles) and
again at 9.55 (2 by 2). A `--probe` box tells what of the model it holds, for a wall's depth or a lamp's place.

A group is built many times while its fence, lit boxes and path nodes are settled. What a build works out from the
model alone (the map of its places, the winding of its faces, how it is squared up) and every compressed map are
kept in ignored `output/envkit/cache` and read back by the next build of the same model: the power station's
build fell from 197 seconds to 35, to the same bytes, and a first build to 115 (the map of places is drawn many
faces at a time and the maps are compressed four at a time). `ENVKIT_NO_CACHE=1` works everything out anew. The
cache tidies itself: the six newest of each kind worked out from a model and the 400 compressed maps last used stay.

`envkit tiles` notes raised ground (a slab, a deck) of a tile that is reached only across the line from the next
tile: a planned walk has not crossed there (see the troubleshooting row on fenced yards). Act on the note before
installing and walking.

### A building in pieces, and a group of several models

A generation gets one 4K texture, which spreads thin over a large building (the yard at its door's size: 47
texels a metre, against about 190 on a prop). Such a building is made in pieces (user, 2026-11-12): each piece's views
are set assets with a `cut` (`{"from": "<whole view>", "box": [x0, y0, x1, y1]}`, in pixels of that view's chosen
reference), drawn by `envkit reference --selected <root>/references/selected`, set on white so that a cut edge is
redrawn as the end of a block, and generated under the plan's `pieces` (`{"<piece>": {"views": [...], "triangles":
n}}`). The pieces keep the one drawing's proportions and colours.

Given a front and a rear view of differing outlines, Meshy makes one face faithfully and the other plain (the yard's
west and centre pieces: faithful rears, plain fronts). Generate the plain face again from its own view alone as a
piece of its own and stand the two back to back in the group, each one's plain wall inside the other. Scale each pair
to one width and the building by its door; line the fronts up by their parapets. `envkit tiles` holds the group's
own model and every placed model that is no placeable to the building budget together; to come within it, give a
piece a lower `triangles` and a new `remesh` key (5 credits: the generation is remeshed again).

The group is the concept's whole scene, not one mesh: the game set's `tiles.parts` places other models of the set
in it (`{"model": ..., "at": [x, y, z], "turn": 0|90|180|270}`, in metres on the group's own model), each drawn
with its own picture under the group's names (`<group>p1`, ...), cut into the same tiles and walked round. A prop
of the sheet stays a placeable as well.

A sheet's buildings can be both: each its own group, for a builder to place alone, and together one large group of
the whole site, which paints a district in one go (user, 2026-11-13: the rail yard's depot is 8 by 8 tiles, its
warehouse, dock warehouse, control tower, office and service bay with the platform, crane and two tracks).
Containers, light towers and rolling stock are props, placed by the builder, not parts of the site. A site with
rails is laid out round its tracks (user: the first layout did not lend itself to "realistic track placement and
train movement"): each track straight through the whole group and out at both edges, on a tile row's centre so track
tiles beside the group meet it, with 1.93 metres either side of its centre clear up to 5.2 metres; a platform's edge
1.7 metres from its track's centre, and the platform clear of the buildings, since a deck 1.28 metres up meets
no door of theirs (user: the depot's platform, laid across its warehouse's dock apron and half its gable, was "not
working out with the warehouse building"; it now stands beside the warehouse, its stairs towards the warehouse's
door, two metres off); a crane's runway along the tracks, its legs outside their corridors, and clear
of buildings all the way across (user: "there would be nowhere for the crane to move here"). The track is built, not
generated: `envkit track` writes a 10 metre straight piece of standard-gauge track on ballast as a model folder
(rails 1.435 metres apart, a sleeper every 0.625 metres, every map seamless along it, 0.31 metres high), and the
game set lays it `underfoot` as a part, one piece on each tile of the row, centred on the tile's column.
`envkit track --piece merge` writes a 30 metre merge, three tiles: a through track with a switch 1.5 metres in, from
which a second track curves off on 15 metre curves, crosses at 27 degrees and runs on beside it 10 metres away, on
the next row (user: "can you make the tracks merge" at both ends of the depot). A main line's turnouts are far
gentler; at the game's scale it reads as a yard crossover. The two tracks share long sleepers until they are 3.2
metres apart. Laid at both ends of two tracks, turned half round at the far end, it makes a passing loop with one
track out at each end, each on its row's centre; the crane then travels between the switches.
`envkit track --piece crane` writes a 10 metre crane runway: two crane rails a metre apart, 0.23 metres high, clipped
to a concrete ground beam, laid underfoot under each of a gantry crane's legs (user: "i think we need to add the crane
tracks, we'll need those as a prop anyway and the scene looks weird without it"). A generated crane can come back
standing on its own short rails (the depot's did, about a metre apart and 0.23 metres high): take them off with a
`clear` box under each leg, check its wheels are kept, and lay the runway on their line, so the wheels meet the
built rails. The runway is a placeable too, for cranes a builder places. A part laid
underfoot is drawn but not surveyed, so the ground is walked flat across it and it may run off the group's edges,
where a raised slab is refused; it stands no higher than the knee. A
part is never a group itself, so a building in both has a second entry of the same source and height without
`tiles` (`ek_rf_towerx`), and its standalone group and the site's must agree on that height. A group places at most
nine different models. No model may be named like another's file (its maps' `_n`, `_s`, `_r`, `_i`, `_o`, `_h`,
a group's `_t` tiles and `p` parts): the set is refused, since one would write over the other in the pack.
`envkit view --models ... --model <site> --eye ...` draws the whole site with its parts before it is cut into tiles.

```
envkit track --output <root>/track/<piece>-s<seed>  [--piece straight|merge|crane|loose|parallel|switch-left|switch-right|crossing|curve|buffer|service] [--seed <seed>]
envkit game  --models ... --root <root> --output <root>/game<n>  [--model <name>]
envkit tiles --models ... --root <root> --output <root>/tiles<n> --model <building>
```

#### Loose track a builder lays

The eight track pieces are placeables too (`ek_rt_*`, `sets/rail-track-game.json`, built by `trackkit.py`; user, 2026-12-24),
so a builder can lay track on any ground. They meet on a five-metre grid: each piece's place is the middle of its through
track, and its ends are five metres from there (the buffer stop's 2.5). Degrees are turns counter-clockwise.

| Piece | Lies from its place | Next to it |
| --- | --- | --- |
| Straight, Service | 5 m either way | every 10 m |
| Parallel | 5 m either way, its tracks 2.5 m to each side | takes over from a passing loop when laid between its two tracks |
| Switch, Left | the same, its track off to the left at 30 degrees | a Curved Track at (10, 5), turned 180: from (15, 5) on the second track runs beside the first |
| Switch, Right | the same, off to the right | a Curved Track at (10, -5), turned 330 |
| Curved | one end 5 m back, the other 5 m on at 30 degrees left | three make a quarter turn |
| Crossing | 5 m along each track, 60 degrees apart | a straight at each end |
| Buffer Stop | 2.5 m either way, its stop at the far end | 7.5 m from the last straight |

A passing loop's other end is a Switch, Right turned 180 at (x, 0) with a Curved Track turned 150 at (x - 10, 5). Two pieces
never lie on the same ground, or their beds flicker: a switch's own second track lies 1.5 centimetres lower for that.
A piece is `underfoot`, and one with something on it states `blocks` as well: they hold all that stands above the knee, and
the rest is walked across. A model whose place is not its middle is put there by a `move` of the whole of it (`track.json`
says how far). Pieces on ballast show one model's pictures (`skin`). To see pieces joined, lay them as a yard in one check.

### A building in another company's livery

Several sheets draw one building block for different companies. Such a block is made once, and the others are
reskins of it (user, 2026-12-10: "per-company reskins", chosen over a neutral shell with brand props): the same mesh
with that company's colours, signs and emblems, built and installed under a name of its own. A reskin is an entry of
the made model's game set that names it:

```
"ek_es_post": {"reskin": "ek_ad_depot", "recolour": [...], "paint": [...], "decal": [...],
               "tiles": {"group": "Eagle_Security", "label": "Eagle Security Precinct 3x3"}}
```

It states no source, height or measurement: `convert.reskinned` gives it the made model's whole entry, its own
`recolour`, `paint`, `decal`, `press`, `copy` and `smooth` after the made model's, its own `tone`, `lit` and `halo` in place of
them where it states any, and its own group and label (a placeable: its own label). Every box is read on the made
model. `envkit view`, `tiles`, `install` and `check group` take it by its own name like any model; `envkit restore`
copies the made model's source for it.

- `recolour` turns one paint into another and keeps its wear: `{"from": [200, 40, 30], "to": [226, 168, 28]}` made
  the depot's Ares red Eagle Security's yellow over the whole picture (hazard stripes, lamp lenses and bands with
  it); with a `box` only there, and a grey `to` takes the colour out and leaves the shape. `reach`
  is the degrees of hue either side that count as the paint (25), `least` the least saturation (0.3).
- `decal` lays a picture of `tools/envkit/sets/liveries` on the faces in a box that look a stated way, upright as
  someone facing the wall sees it: `"fit": "fill"` draws it out to the box's face (a sign board laid over a sign
  board of nearly its shape), `"contain"` (the default) holds it whole and centred. It levels the relief under it and
  evens out the roughness and the metal there, and a lit box that holds it lights it by night as it lit what was there.
- `press` flattens what stands out of a wall face in a box: `{"box": ..., "facing": [0, 1, 0], "depth": 0.12}`. A
  generator models a sign's lettering 3 to 5 cm proud of its board, and the old name then shows through any picture
  laid over it, by its edges in daylight and by its shadows at night (user, 2026-12-11: "I can still see some Ares
  sign text via the geometry of the sign", on the first build, which had only the decals). Every sign board that
  takes a decal is pressed. A face pressed whole into the board is wound to look as the board does: the letters'
  sides and undercuts came to lie in it turned over, and the game draws no face from behind, so each was a hole in
  the new sign (47 on one board).
- `board` makes a sign board one clean panel: `{"box": ..., "facing": [0, 1, 0]}`, with the box and facing of a decal
  that fills it. A generator cuts its picture into pieces along the edges of what it modelled and packs them with
  nothing between, so a board that had a name on it is hundreds of pieces cut along the letters (1,128 faces for the
  depot's front sign). Whatever is drawn over them, the game blends each piece's edge with its neighbour once the
  wall is far enough off to be drawn from the picture at half size, and the old name's outline is back, faintly
  (user, 2026-12-11, of a build whose mesh was flat and whose picture was clean at full size: "still barely
  visible"). The board's faces are taken away and a grid of flat pieces laid over its rectangle, each with a block
  of the picture to itself, at 64 texels a metre or the wall's own if that is more. Every sign board that had
  lettering modelled on it takes one; a small plate (the pillar and tower emblems) does without. With `press`, this
  is how a reskin's mesh differs from the made model's.
- `lit` is the reskin's own where its sign faces are not the made model's: a reskin that states none keeps the made
  model's lit boxes, which fit the old sign (the three reskins lit the Ares sign's box, 40 cm short of the foot of
  the new sign faces and 60 cm on to the frame beside them: user, 2026-12-11, "the lit portion of the sign is not
  quite aligned"). State a box for each lit sign face, a few centimetres either side of its board, and every other
  lit part of the made model again. `envkit view --lit` shows what they light.
- Another company's mark is covered or taken out, never left: a decal over it (the sign boards; a plate with the
  emblem over each Ares triangle), `paint` under a decal that does not cover it all (the board is painted first,
  then the picture is held in it), or `paint` in the wall's own grey over a small mark (the faint triangle on a
  barrier). `smooth` with `tint` does not serve here: a generator gives a marking a texture island of its own, which
  nothing round it can fill (refused: "lies further from any"), and `copy` smeared the barrier beside it.
- Read every box close up before it is stated: `envkit view --eye` from 60 metres off with a field of view of about
  11 degrees and `--grid 0.5` is near enough square on to read a panel's edges to 5 cm. Boxes read from one view of
  the whole front were 20 to 40 cm off, which left strips of the old sign and ragged edges on the first build.
- Look at every face before asking for approval: front, rear, both sides, two corners and the roof
  (`envkit view --eye`), each sign from a raking angle (an eye a few metres off, level with it and well to one side),
  where lettering left in the mesh shows, and by night in the client, where its shadows do.

The pictures are drawn flat and front-on, on a plain magenta ground, with the Codex image tool from crops of the
company's own sheet (its logo, the hero's sign, its wall sign), and cut out of the ground. A sign face is asked for at
the shape of the board it goes on (3.8 to 1 and 1.8 to 1 for the depot's two-part roof sign); an emblem plate is cut
from the sign face, so both show one drawing. Local image models are no substitute (see the references section).

The sheet's building views stay skipped (`Reskin of ...`), state `"reskin": "<set>"` (the made building's set:
see "A new sheet, and a review of the sets"), and the skip names the model that was made in their
place. A sheet whose building has another shape (a glass shopfront where the made block has a wall) is generated,
not reskinned, and a reskin has the made block's shape, not the shape its own sheet draws: say so when it is shown.
The Sioux checkpoint is a reskin of the PCC customs station, which is not made yet (2026-12-10); it waits for it.

After `envkit install`, a reskin's new materials in the tile pack ask for what any new tile group asks: `tilekit
compile` again (`test_compiled`: "the materials ... changed since the models were compiled"), `tilekit ramp-catalog
--spec docs/tilesets/srx01/ramps.json` again (`test_ramps`), the count of the unified set's groups in
`test_toolset_paint`, and each new group's district in `docs/tilesets/srx01/names.json` (it arrives as Unsorted)
with `tilekit merge` after it. `tools/test_impact.py --changed tools/envkit/convert.py --run` says all four.

## 4. Props in the client

Each client check builds a throwaway module and user folder under `<root>/fixtures/<name>` (a new name every
run: a lowercase resref of at most 11 characters, so `tmday1` and not `tm-day-1`, which is refused) and captures
the views. It waits while another game client runs and never closes it. A check refused before its fixture is built
(a model mistyped, a row too wide, a target in a wall) gives its name back; one whose fixture was built has spent it.

```
envkit check props --game <game> --models ... --root <root> --name <name> --built <root>/game<n> --model <a> --model <b> [--mode night]
envkit check props --game <game> --models ... --root <root> --name <name> --built <root>/game<n> --model <a> --mode walk --target in=<x>,<y>
```

Each prop is shown from the front, the back and the side with a figure for scale and one behind it, straight from
the converted folder: nothing is in the packs yet. `--mode walk` takes one prop whose set states `blocks` and sends
a walker to each target inside it (an alcove behind its counter): it must arrive, and round what blocks. Look for
scale against the figure, holes and see-through faces, smeared markings, wires and thin members, and what glows by
night, from the back as well as the front: a lit box that spans the prop's depth lights bright paint on its far side
(see the row on lit strips below). A prop whose conversion notes `blocksLow` is a slab on the ground no higher than
the knee and a block all the same: state `"underfoot": true` for a floor marking or a slab that is walked across.
Correct the game set and convert again until they hold.

## 5. Into the packs

Give each prop the sound of what it is made of before its row is written (`sound`, a row of
`srn_2da/placeableobjsnds.2da`; read the row's label there, do not copy a number from another set): wood 17 small and
18 large, stone and concrete 25 and 26, metal and machines 27 and 28, cloth and upholstery 23 and 24. Row 27 is
small metal: older sets gave it to wooden and cloth props as well, the magic props' first correction repeated that,
and twenty-four published props were given their own material's row (2026-12-05).

```
envkit install    --models ... --built <root>/tiles<n> --model <building> --provenance "<section>"
envkit placeables --models ... --built <root>/game<n> --provenance "<section>"
envkit blueprints --models ... --game <game>
```

(Imported placeable blueprints and palette entries live in `docs/placeables/library.json` and are written by
`envkit library --game <game>`; see `docs/placeables/README.md`.)

Each new blueprint is then listed under its category in `docs/tilesets/srx01/names.json` (`placeables`, with the
category's count), and the srx01 set merged again, which records the names file:

```
tilekit merge --spec docs/tilesets/srx01/merge.json
```

A group new to `srn_t_common` brings a material file, and the compiled tile models are pinned to the materials
they were compiled with; its tiles also move the unified set's numbers under the ramp catalog. So after `install`
and the merge (the hangar's install left both stale, found by the helper tests, 2026-12-11):

```
tilekit compile --blender <blender 5.2> --addon <its neverblender add-on>
tilekit ramp-catalog --spec docs/tilesets/srx01/ramps.json
```

The first compiles every source again (2,873 in 2026-12; the binaries came out the same and only
`sources/compiled.json` changed), the second writes `docs/tilesets/srx01/ramp-catalog.json`.

Afterwards, and before a pull request:

```
envkit packed --models ... [--built <root>/game<n> ...]
envkit stale
python tools/test_impact.py --changed <each changed file> ... --run
```

`envkit stale` finds a tile group whose files in the packs are not what the repository now makes. A build's
report says what it was built from (the model's set entry, those of the models placed in it and its livery
pictures) and which converter built it (`tools/envkit/convert.py`, `glow.py`, `tile.py`). `envkit install` refuses a
build of another set or converter than the checkout's, or one that does not say, and enters both in the group's
catalog entry (`built`). After that every such group is held to its set as it stands, in the helper tests too. A
group this branch installs is also held to the converter: built after the branch's last own change to it, one
still uncommitted in the working tree included. That half needs `origin/main`, which the continuous integration's
checkouts lack, so run it here before the pull request. A merge of main that moves the converter asks no rebuild; a
change to the converter made by hand inside a merge commit is not seen.
A build says both as they were when it started, so do not expect an edit made while it ran to be in it. A new set
whose group says what built it is named in `BUILT_SETS` of `tools/envkit/test_catalog.py` (the test asks for it),
so that a change to the set alone runs the check online; then write the test-impact catalog again
(`python tools/test_impact.py --write-catalog tools/test-impact.json`).

The second runs the helper tests the continuous integration will select for the change. `tools/Test-Repository.ps1`
builds and verifies the packs and runs none of them.

`packed` checks what the repository holds of the set against itself: each prop's row, label and sound (a row's sound
follows the game set when `envkit placeables` registers the model again; a published row's may be corrected, since a
placed object holds only the row's number, and without the built model `envkit sounds --models <set>` sets it in the table), its catalog entry,
its model and blueprint, the row, name and category the blueprint states and whether it is static as the set makes it
(a prop given lit parts, a fire or a light after it had a blueprint keeps a static one, which no script reaches, until
`envkit blueprints` is run for its set again: four desks of the furnishings did, 2026-12-18), its place in the palette, catalog entries
and pack files left over from a prop no longer in the set, and with `--built` every shipped file against its latest
conversion (but not the model of a prop relit in the pack against a conversion made before lights were nodes, whose
bytes it no longer is). It writes nothing and fails where anything is wrong, and also where the standard palette is not in
`--palette-pack`, since no place in it could be checked.

A prop that has not been published can be taken back:

```
envkit withdraw --models ... --model <name> --game <game> [--base origin/main]
```

Fetch the base branch and take the prop out of the game set first. Its row leaves the table and the rows after it move down, its catalog
entry and its files go, and the blueprints and the palette are written again. A row the base branch's table holds
is refused, and so is one before it: a placed object names its row by number, so a published row never moves. The
result names the base commit the published table was read from, and any tileset names file that still lists the
blueprint (`stillListedIn`): take it out of that list by hand and run `tilekit merge` again. If the blueprints
cannot be written at the end, the command says so; `envkit blueprints` finishes it. A moved row that belongs to
another game set has its blueprint's row rewritten in place (`rowsRewritten`); a missing blueprint there refuses the
withdrawal before anything is written.

A prop's cast light is a node of its model (`<name>_l0`), written by `envkit game` where it measured the light from
the model (the report's `lightAt` and `lightNode`), and `placeables` gives its row no light and its catalog entry
`cast`. A light moved, recoloured or taken out in the game set since, or given to a prop converted before it had one or before lights were
nodes (2026-12-17), is refused until the prop is converted again, so that none ships in the air, dark, in an old colour or still lit: the node is in the compiled model, which is copied as it is. A prop
already in the pack with no source to convert again takes its node from `envkit relight --work <fresh folder>
[--models <game set>] [--model <name>]`, which compiles the pack's model again with the node and refuses one whose
meshes come out changed or whose node comes back with another place, colour, radius or strength than it was given.
It refuses a model two game sets light differently. `envkit packed` reports a row of the set that names a light, a
model without its node, one whose node stands elsewhere or is of another hue than the set states (run `envkit
relight` after changing a light in a set; two whites of different strength it cannot tell apart) and an entry
without `cast`. A prop that casts a light is reached by script, so its blueprint is not static, whether or not it
has lit faces.

## 6. The group and the lights in the client

```
envkit check group  --game <game> --models ... --root <root> --name <name> --built <root>/tiles<n> --model <building> --tileset dgt04 [--mode night|near|walk] [--second-storey <val>] [--target label=x,y ...]
envkit check lights --game <game> --models ... --root <root> --name <name> --built <root>/game<n> [--built <root>/game<m>]
```

Both read the packs, so they follow step 5. `group` lays the pack's tile numbers with the built models, and
refuses where the pack holds another build: a building built again is installed again first. `--second-storey` sets the
client's second-storey visibility setting in `--mode near` (default `0`), and `--target label=x,y` (repeatable) adds
extra walker targets in `--mode walk` (in metres from the group's south-west corner as `walk.png` shows it). `walk` also takes the
day's views once its walkers have arrived, so one run of the client checks both, and `day` alone is seldom needed. A
view captured after its shot had passed is taken again once, in a second short run (`retake-<label>.png`), and the
check is refused only if it is late again; a walk is judged by its log, so a late picture of a walker refuses nothing.
One run is about a minute of starting and stopping the client and eight seconds a shot; a run that takes much longer
is waiting for another session's client to close or stalling under another session's GPU work (the power station's
runs took 6 to 11 minutes while the head batch's geometry jobs ran). Day, night and both tilesets in one start of the
client would save two minutes of twenty and were not built. `near` frees the
player to show which storeys the client hides; `night` also puts out every lit model of the group, its own and its
parts', and brings them back (`out`, `out-behind`, `lit-again`). `walk` sends walkers from the far corners of the
area to the door, to each side of the building and onto the ground a walk must go furthest round to reach (a fenced
yard), with one more onto that ground from the next tile out, and logs where they are every shot; it refuses the
group if a walker stops more than a metre short, after writing `captures/walks.json`. The walkers' targets come
from `walk.png`, which `tiles` writes beside the tile sources (a pixel a walk cell, north up: green ground with
room to stand on, pale green ground with room that no walk from round the group is planned onto, red the
building, orange the lesser things in the way and ground too narrow to stand on, which
`tiles` closes: a walk would be planned through a gap no character fits, as it was through the gaps between the
Saeder-Krupp yard's fence sections; dark green in a picture built before 2026-11-12); a
group built before it existed is built again first. Run `walk` in both tilesets (`tile.py` says why). The check
area is 9 tiles across, or as many as hold the group with 3 tiles of ground round it (`checks.area_size`: the 8 by 8
depot's is 14), and a walk shot is held longer in a larger area (`checks.walk_hold`). A capture made after its
shot has passed shows the next view under the wrong name: the depot's client stalled 20 seconds and its log came
late. Such captures are kept as `-late.png` and the check is refused; run it again. `lights`
takes the lit props from the pack, by night, and puts them out and on again by script. Look for the roof and upper
storey from above, the door, and every lit part going out and coming back.

Then write the sheet's section of `PROVENANCE.md` (what was generated, by what, what was retouched, what was
checked and what was left as generated), rebuild the affected packs and run repository verification.

## 7. In the Toolset

Painting the group in the Toolset is the only proof that a builder can.

```
envkit toolset prepare --user <root>/toolset<n>/user --game <game> [--size 12]
envkit toolset saved   --user <root>/toolset<n>/user
envkit check doors     --game <game> --user <root>/toolset<n>/user --output <root>/toolset<n>/doors
envkit toolset retire  --user <root>/toolset<n>/user
```

`prepare` needs the packs built into `output/`. It makes a user folder of its own with a module of one plain
area for each tileset the groups are in (the city and the suburb; `--tileset fcx01` lays a Futuristic City area
instead, for a check of that set; 8 tiles square; `--size` makes them larger, and a group as wide as the area leaves no
corner for the start point: the Rail Freight Depot's 8 by 8 was painted in 12-tile areas), and prints how the
Toolset is started on it (working directory: the Toolset's own folder). The folder's `hak` is a junction to `output/`: run `retire` before deleting the folder, or the built
packs go with it.

To paint many groups of one tileset, use `python -m tools.envkit.toolset_paint` (its docstring says how): it arms each
group, saves, keeps the module and undoes while computer use only clicks, and reads the results.

By computer use (access is asked for `nwtoolset.exe` by that name):

- `tools/envkit/Toolset.ps1 -Do front -Class TfrmFrame` before every batch of clicks; the opening dialogue is
  `TdlgWelcome`.
- The palette trees ignore simulated clicks on their expanders. `-Do reach -Index 1 -Root 1 -Child <n>` opens
  Groups and selects its n-th item; `-Do expand -Index <tree>` lists a tree.
- Check the name of the selected group before painting: neighbouring rows are easy to hit.
- The pending tile under the cursor is the group's bottom-left. A right-click turns it a quarter, anticlockwise,
  and the tile under the cursor turns with the group: after a half turn it is the top-right.
- The palette's object buttons ignore simulated clicks too: `-Do tab -Index 5` shows the placeables, `-Do tab
  -Index 9` the tiles again, and `-Do path -Index 1 -Path <category>/<subcategory>/<n>` selects a blueprint.
  The numbers count down the tree as the Toolset shows it, from 0, and it lists categories by name, not in the
  palette file's order (2026-11-14: Modern Exterior is 5 and Modern Interior 6 of 14, where the file has them
  12 and 13, and a path read from the file selected a stock bookcase). `-Do reach -Index 1 -Root <n> -Child 0`
  opens one category to read its subcategories; read the selected name before placing.
- The wheel over the palette zooms the area view if the view has the focus, a long way for each notch.
- The mouse wheel zooms the area view while the view has the focus; the zoom buttons do nothing.
- Leave the start point's corner tile alone: the Toolset refuses to save with the start on a tile painted over.
- Save with File > Save (ctrl+s did nothing, 2026-11-12), then judge by `saved`, not by the screen: it lists the
  group tiles laid, the doors the Toolset made at the hooks (appearance 58) and the envkit props placed, each
  with its `placeables.2da` row, name and static setting.

Paint the group straight in one toolset folder and turned in another (a quarter turn in one tileset and a half
in the other), and place a few of the sheet's props, lit and static, from both categories.

`check doors` gives each of those doors an area transition to a waypoint in front of the next and starts the
client with the player free in front of the first. Someone clicks each door in turn while it logs where the
player is; `stages` in what it prints is each place the player came to. Run it on both folders.

## A new sheet, and a review of the sets

All 61 FRFZ sheets in use have a set file: the first 55 came in one batch, and the Denver rail freight yard
(`56_denver_rail_freight_yard.png`, 2026-11-12), three street shops (`57_pulse_tech_matrix_gear_shop.png`,
`58_chop_shop_cyberware_clinic.png` and `59_iron_sight_arms_gun_shop.png`, 2026-11-14) and the Barrens power
station (`60_shiawase_barrens_power_station.png`, 2026-11-17) were brought in later with `onboard`, as a sheet that
comes later is. The Happenstance nightclub (`61_happenstance_nightclub.png`, 2026-11-23) came in for its 78 props
alone (user: "only the props, not the building"): its set has no building view, which `audit` tells as `no
building-hero`, and its rows are packed too close for `boxes`, so its boxes were stated by hand. The Council of
Denver hall's sheet 17 was replaced whole by a prop kit (`62_denver_civic_administration_prop_kit.png`, 2026-11-24;
user: "It should fully replace the Council of Denver sheet"): the set keeps its name, `council-hall`, has 76 props and
no building view (the sheet's own note: the shell comes from a tileset), and `17_council_of_denver_intersector_administration_hall.png`
is taken out of `<sheets>`, where `audit` would tell it as a sheet without a set. Nothing had been made from sheet 17;
the props of other sets that were the same as one of its props now name the kit's prop. Those that were the same as its
twin floodlight on a pole, which the kit does not draw, named `parking-garage/light-pole` until 2026-12-10; that pole
and they are now skipped for the stock `[mdrn]Floodlight, 2 Way`. Sheet 60 is sheet 6's Shiawase substation drawn again for the Barrens (user, 2026-11-17): the same
building worn down, on one fenced slab with an open yard, one door (the way down to the utility tunnels) and one
roller door. It was drawn with the Codex CLI's image tool from sheet 6 and revised from its own drawing; where
`boxes` joins a hero to the title block or a row of props to its heading, as it did there, state the boxes by hand
and read them back with `crops`. A sheet from outside the batch is copied into `<sheets>` under its
`NN_<what>.png` name. `boxes` needs scipy, which the bundled Python lacks: put the pinned itemkit library folder
(`.tools/itemkit-python-v1` of the shared tool root) on `PYTHONPATH` for it. The same commands review the sets against each other when props are to be reused. `<sheets>` is the folder
holding the concept sheets, each named `NN_<what>.png`. `boxes` finds drawings on a white sheet; ask for one on
white if a sheet comes dark (the rail yard's first version was, and half its drawings went unfound).

```
envkit props           [--sets tools/envkit/sets]
envkit onboard boxes   --sheet <sheets>/NN_<what>.png --output <scratch>/boxes.png [--split <row>]
envkit onboard sets    --spec <scratch>/spec.txt --sheets <sheets>
envkit onboard crops   --set tools/envkit/sets/<sheet>.json --sheets <sheets> --output <scratch>/crops.png
envkit onboard overlay --sheets <sheets> --output <scratch>/overlay
envkit onboard audit   --sheets <sheets>
envkit onboard types   --sheets <sheets> --output <scratch>/types.png --type <type> [--type <type>]
envkit onboard same    --sheets <sheets> --output <scratch>/same [--only <sheet>]
envkit onboard revise  --decisions <scratch>/decisions.txt
```

`envkit props` lists the props of every onboarded sheet by type and refuses any shared type without a declared `same`,
`variant` or `skip` relation. Its last line counts what is to make, what is built in code (a prop a built set names:
a slab, a panel, a sign), what is reused and what is not made.

An asset that is not made at all states `"skip"` with one line of why (`reference.SKIP`; user, 2026-12-10). It is for
what `same` cannot say, since `same` names an envkit prop of the same type: a building that repeats a made building
or is that building with another company's textures (`Reskin of ...`), and a prop a stock placeable covers
(`Stock placeable: <label>, row <n>.`, the row of `srn_2da/placeables.2da`). A building is skipped view by view,
all of its views together (`audit` tells a set skipped in part), and a view cut or turned from a skipped one is
skipped with it. A skipped asset takes no `same` or `variant`, and a skipped prop no `unbranded`; a building view keeps
its `unbranded`, which says how it is drawn, so that `^` leaves it as it was. A skipped prop keeps its type but is not
its original, nothing is the `same` as it, and a type whose props are all skipped has no original. `envkit crops`,
`reference` and `local` pass a skipped asset over. `reference` and `local` refuse one that is named (there is no
`--same` for it: take the mark off with `^` first); `crops` crops what is named, whatever it states. A Meshy plan
that names a skipped asset is refused, `sheet status` does not tell one as unplanned, and `revise` and `sets` refuse
to skip, or state `same`, what a plan of the set makes: change the plan first.

A skipped building view that is made after all, as another set's made building in this company's livery, also states
`"reskin": "<set>"`, the file name of that building's set (`reference.RESKIN`; review, 2026-12-11: with the skip alone
a reskin dropped out of what is tracked, and nothing said which made building its textures hang on). A decisions line
writes both: `eagle-security/building-hero | -Reskin of the made Ares Depot building, ... | reskin ares-depot`; `^`
and any new relation take it off with the skip. `load_set` takes `reskin` only on a skipped building view, by a safe
name that is not its own set, and refuses a view skipped as `Reskin of ...` that names none. `onboard audit` tells a
set whose views name two buildings, a reskin of no set, of a building that is itself skipped, and of a building no
plan makes (no `<plan>-meshy.json` of that set with a building or pieces): that one is owed a building and waits,
as `sioux-checkpoint: pcc-customs` does until the PCC customs station has a plan. `sheet status` of a plan lists
under `reskins` the sets that are reskins of its building (the Ares Depot's: Eagle Security, Knight Errant, ZDF), so
what a change to that building touches is told. The livery itself is a game set's `reskin` entry: see "A building
in another company's livery".

A type can be closed (`reference.CLOSED`): it has designs enough, and a set that states another made prop of it is
refused with the props to choose a `same` from. `dumpster` is closed after the Happenstance nightclub's (user,
2026-11-24: "I'm pretty sure we have enough dumpsters now, make sure we don't do anymore after this one"), and
`bollard` since 2026-12-10 (user, 2026-12-04: the packs hold about ten). A skipped prop of a closed type is
accepted: nothing is made.

`boxes` proposes a numbered box round each thing drawn on the sheet (T for the building views, P for the prop
set). A spec names them, one block a sheet:

```
@ <sheet> NN
building-hero | B | | corrugated warehouse with a loading dock | 96 56 524 364 | Ignore the caption.
terminal | access-terminal | =ares-depot/checkpoint-terminal | freestanding access terminal | 76 516 204 644
gate | vehicle-gate | ~Branding: Gate with the yard's name. | sliding yard gate | 296 516 464 644
```

The third field is empty for the original of its type, `=set/asset` for a prop another sheet's model serves,
`~what differs` for a variant, `~!what differs` for a variant drawn unbranded and `-why` for a prop that is not
made (`skip`), which a building view takes too. `sets` writes the set files
and refuses a spec the kit would not accept with the sets already there (a type shared without saying so, a box
off the sheet); a set that exists is not written over. `crops` shows each name on its crop, `overlay` every
sheet with its boxes on it, `audit` what a reading would not catch (the sheet changed, boxes overlapping, a
brand word in a prop that is no sign), `types` the made props of a type side by side and `same` each reused
prop beside the one it reuses. What a review decides goes in a decisions file and `revise` applies it, all of
it or none:

```
<sheet>/<asset> | =set/asset            the same as that prop
<sheet>/<asset> | ~what differs         a variant (~! drawn unbranded)
<sheet>/<asset> | -why                  not made, with this line of why (a prop or a building view)
<sheet>/<asset> | ^                     the original of its type; a skipped asset is made after all
<sheet>/<asset> | !                     drawn unbranded
<sheet>/<asset> | type <name>           another type
<sheet>/<asset> | box x0 y0 x1 y1       another crop box
+ <sheet>/<asset> | <type> | <relation> | <subject> | x0 y0 x1 y1     a prop the set missed
* <old-type> > <new-type>               a type renamed in every set
```

Several actions on one line apply in order (`... | ^ | type yard-gate`).

A set's subject or notes reworded by hand leaves the file out of the kit's layout, and its check refuses it for
spacing alone: `envkit onboard layout --set <set file>` writes it again as the kit lays a set out.

## When something looks wrong

- **The old company's name shows through a reskin's new sign** (Eagle Security, Knight Errant and ZDF, 2026-12-11:
  installed with decals only, and the user saw ARES in the client). The generator modelled the lettering 3 to 5 cm
  proud of the sign board, and drew it into the roughness and the metal as well. `press` the board flat under every
  decal; a decal now refuses a wall of which more than 3% still stands out of its plane (`convert.relief_under`), and
  evens out the other maps under itself. A straight-on render does not show it: look from a raking angle and by
  night. See "A building in another company's livery".
- **The old name is still faintly there, flat mesh and clean picture notwithstanding** (the same three, 2026-12-11:
  user, "still barely visible", twice). Two causes, neither seen in a render: faces the press left turned over, which
  the game does not draw (fixed in `pressed`), and the board's texture cut into pieces along the old letters, whose
  edges blend with their neighbours at a distance. Give the sign a `board`. Judge it in the client, from the
  distance a player stands at, with the captures' contrast raised.
- **A mark painted out on concrete shows as a lighter square by day** (the Ares triangle on the south-west barrier of
  the same three, 2026-12-12: one flat grey on a weathered barrier, plain in the client and hardly seen in a render).
  `paint` is for what has one colour of its own, a plate under an emblem or a lamp's lens. On a worn surface `copy`
  the clean stretch of the same surface beside the mark over it: the grain and the wear carry across. `smooth` with
  `tint` does not take off a mark as faint as that one, darker than the concrete and hardly more tinted. Keep the
  copied box on the one face and no longer than the stretch copied from, or the stretch starts again inside it.
- **A rebuild changes pictures its change never touched** (the same three, 2026-12-12: the barrier's rebuild also
  changed the lit sign faces, because the pack merged the day before was built ahead of the converter's last fix).
  Build and install again after the last change to the converter, before the client checks and the pull request:
  `envkit install` now refuses a build made by another converter or from another set entry, and `envkit stale`
  finds a group left behind (run it before the pull request: the converter half is not run by the checks online).
  When a rebuild's pictures differ, find where (`glow.position_map` gives each texel's place).
- **Streaks tear through a reskin's new lettering** (the same three, 2026-12-11: user, "still some defects with the
  signs"). The sides of the pressed letters are left as strips thinner than a texel of the retouching's map, which
  kept the old sign's colours. A decal is now also laid face by face at the picture's own size on whatever lies in
  its wall's plane. Look at each sign from 40 metres with a field of view of 7 degrees (`envkit view --eye`) before
  showing it: a view of the whole front is too coarse to show them.
- **The pull request's `packs` tests fail though the repository check passed** (Happenstance, 2026-12-04: 33 new
  blueprints not listed in `docs/tilesets/srx01/names.json`, and then the srx01 merge record stale once they were;
  both failed only in continuous integration). `tools/Test-Repository.ps1` runs no helper tests. List new
  blueprints in the names file, run `tilekit merge` again, and run `tools/test_impact.py --changed ... --run`
  before pushing: see "Into the packs".
- **A prop the set states the `same` as another sheet's was drawn, generated and packed anyway** (Happenstance,
  2026-12-04: the security camera, storage crate, rope barrier, concrete barrier, concrete planter and bar end, named
  one by one with `--asset`; user: "don't we have enough security cameras already?"). `envkit reference` left a
  `same` out only when no asset was named. It now refuses a named `same` and says which prop serves; `--same` makes
  the duplicate on purpose. Before a sheet's props are made, also look in `srn_2da/placeables.2da` for each kind the
  set makes new: a kind the packs hold several of (cameras, crates, barriers, trash cans, bollards, dumpsters) is
  stated `same` or left out, keeping the ones that are particular to the place.
- **A flat prop has a skirt of ground along the side its picture does not show** (the Happenstance curb made
  locally, 2026-12-03: two seeds, the same skirt along the hidden long side). The generator invents what one picture
  hides. A box is built, not generated: see "Flat props, built". For a prop whose back or mount matters, draw the
  reference from an angle that shows it (the satellite dish: redrawn from lower down on a pedestal, it got one).
- **A locally generated prop's thin walls and members are in tatters** (the same dish: rim, struts and back ragged
  at 15,000 triangles, shards at 5,000). The generator's own mesh is a broken shell far thinner than the remesh grid,
  and a fine grid leaves walls thinner than the model's triangles are long, so the cut crosses the two skins. The
  local job now remeshes on a coarse grid (`local.REMESH`, 192, closing radius 2): walls thicker than the edges, and
  the dish whole at 15,000 and at 5,000. A model made before 2026-12-03 on the 512 grid is made again, not repaired.
  Each local job now records the shared thin-wall check in its record (`walls`, from `tools/thin_walls.py`): read
  its `warnings` before taking the prop. A wire-framed chair at 3,000 triangles was warned of on all three measures
  (walls 0.39 of an edge); such a prop wants more triangles or Meshy.
- **A locally generated prop's small parts are rounded into blobs** (Happenstance's back bar, 2026-12-04: bottles
  as lumps at 6,000, 12,000 and 40,000 triangles; user: "some of them may need higher poly remesh"). The coarse grid
  does it, not the count. Make it again with `envkit local --fine` (`local.REMESH_FINE`, 384) and
  `local.FINE_TRIANGLES` (12,000) or more, which the job refuses below. Read `walls` afterwards: foliage, a bottle
  stand and a table with chairs were still warned of on the fine grid; look at those in the client before taking them.
- **A locally generated prop is a deep slab, or has a cabinet behind it** (Happenstance's straight bar, bollard and
  ceiling vent, 2026-12-04: four attempts each, every seed the same). Its reference was drawn face-on, and the
  generator invents the depth one flat face does not show. Before generating, look at every reference for a second
  face (a top, an end): where there is none, add a view to the asset's `notes` ("from a little above", "three-quarter
  from the front") and draw it again. A new seed does not help. A prop drawn from below (a pendant lamp, a ceiling
  vent) comes back tilted or standing on edge and the converter cannot lay it flat: draw it level from the side, or
  leave it for Meshy.
- **A locally generated prop looks torn or see-through in `envkit view`'s square-on pictures** (the same sheet's
  barrier, bar corner and meeting table, remade for nothing). At 300-500 pixels a metre the picture's texels beat
  against the screen and draw a mesh over the model. Judge a model from `--closeup` or `--eye` views, and use the
  square-on ones with a grid only to measure.
- **A client check's captures show another program, not the game** (Happenstance, 2026-12-04: seven checks, 79
  pictures of the desktop app, which had been left in front of the client). The grab reads the screen where the
  client's window is. `prop_fixture.grab` now puts the client above the other windows before each grab, without
  taking the focus (`uncover`), and refuses a capture while another window lies over it (`covered`). The run after
  that filed plain white windows: the client had opened behind the program in use and drew nothing, though its log
  counted the shots. A capture of one flat colour is refused too (`blank`: 99.9% of its pixels within 6 levels of its median colour, which the
  white windows met and no dark room or night view comes near), and a refused capture is moved aside as `<shot>-refused.png`. Open the first capture of every check
  before reading its report, and run client checks when nobody is working at the machine.
- **A prop from the pack is drawn solid magenta in a client check** (the Spiritech console at its published row,
  2026-12-15). Its moving screen's material names the shader `srn_screenp_fs`, which is in `srn_placeable`, and the
  check's hak held the console's own files only. A check that reads files from the packs (`check lights` with its dark halo, and a group
  check's ground, shared tile files and scale prop) now copies the shaders their materials name, and what those
  include (those of a shader the build holds itself too), from whichever pack holds them, and refuses one of ours (`srn_`) that no pack holds, or that two packs hold
  in copies that differ. Magenta over a whole model is a shader the client could not build; a missing picture is the
  16-pixel stand-in instead.
- **A cut meant for a stray part takes a piece of the prop** (the same sheet's slot machine and sconce: three tries
  each by eye). Measure the stray part first, square-on from two sides at 700 pixels a metre with `:0.1` grid, on a
  scratch set without the cut, then state the `clear` box. A part fused to the prop (a booth's table on its seat) has
  no skin under it and leaves a hole: draw the reference again without it.
- **A locally generated prop has scraps floating beside it, or white unpainted patches** (Happenstance's round café
  table and cocktail table, 2026-12-04: 4 and 2 pieces, white streaks on the pedestal). The job's `walls` record
  counts `pieces` and warns of more than one. The cause was the cut-out: specks of background left at the picture's
  border and in the prop's shadow, each made into a sheet beside the prop. `local.matte` now drops islands under 1% of
  the largest (`local.SPECK`). A model with scraps is made again from the same reference, not repaired.
- **A locally generated prop has white streaks along its legs, rungs or edges** (Happenstance's stools, upholstered
  chair and coffee table, 2026-12-04). The cut-out kept the background seen through the prop, which the fill from the
  border cannot reach, and the one pale pixel of its edge; both were baked on. `local.matte` now cuts out flat,
  background-coloured openings (`local.openings`) and the edge pixel. A flat pale part of the prop itself (a blank
  screen, a white door) is cut the same way and comes back a hole: the job's record states what was cut (`cutOut`:
  `openings` and `specks` as shares of the subject) and warns past 15%. Look at the cut-out (`local.matte`) on a colour
  before a job when a prop has openings; made again, not repaired.
- **Part of the picture is smudged, or has a mesh printed on it, while the rest is crisp** (the power station: a
  warning sign crisp below the height of the fence's razor wire and smudged above it; user, 2026-11-17: "most of the
  texture is crisp and only some parts look smeared. Are those detectable and repairable in a systematic way?"). The
  generator makes a thing drawn in front of a surface into geometry of its own and invents the surface behind it,
  which it draws soft; what was seen through a framed mesh it prints onto the surface behind.
  `envkit smears --source <root>/meshy/models/<key> --height <metres> --view front --view back --output <scratch>`
  finds both from the model's geometry, seen from each side a reference was drawn from square on (`front`, `back`,
  `east`, `west`), and lets the picture confirm each point: `smudged` (behind something nearer, and holding less fine
  detail than the cleanly seen surface), `printed` (inside a frame of nearer things, and holding more) and `plain`
  (the geometry points at it and the picture shows nothing wrong). It writes `smears.json`, the patches largest first
  with their boxes in metres on the model as `view` stands it, and `marked`, a copy of the model with the patches
  painted on (red smudged, yellow printed, blue plain): draw it with `view --source <scratch>/marked --height
  <metres>`, or `--eye` through a game set of one line. It needs scipy, as `onboard boxes` does. On the power
  station its red lay on the bands behind the razor wire and its yellow on the fence panels printed on the walls; a
  bare wall between two pipe runs was marked too, partly yellow, so a patch is a place to look. On a front crowded
  with balconies, pipes and awnings (Aurora Warrens) most of the wall is behind something and most of it is marked,
  nearly all `plain`: its `smudged` there has not been checked by eye. Surface no reference saw is invented whole and
  comes out as detailed as the rest, so it is counted (`shares.unseen`) and not listed. State a `smooth`, `copy` or
  `paint` from a patch's box; a repair is no sharper than the map (the power station's has 43 texels a metre against
  108 to 300 on a prop), so a sign or lettering that must read close up wants a piece of its own or a prop.
- **A lit part does not light.** `envkit view ... --lit` counts for each lit part the texels its box holds and
  the texels it lights (`litParts`). A box that holds much and lights nothing is on the wrong part of the
  model, or on a part too dark to shine.
- **A lit strip sits beside its window or sign** (above it, short of one end, or shifted as the camera moves).
  A lit part with no colour test lights everything in its box, the wall round a recessed window too, and a box
  read off a drawing too fine for the texture is read wrong: the Iron Sight Arms range windows were lit 0.35
  metres too high and the shop's sign 0.25 metres short of one end (operator, 2026-11-14). Draw a building at
  60 to 120 pixels to the metre, where its texels still touch, and bound the box in depth (y on a front wall)
  to the lit surface itself: glass in a recess stands behind the wall's face. A prop's box wants its depth bounded
  as well: the magic props' console, lit by a box across its whole depth with a colour test, glowed in orange streaks
  on its back, and a yellow box on a workbench glowed beside the lit surface (2026-12-04). Draw `view --lit` from
  all four sides (`:0123`) and look at the back by night in the client. `litParts` gives each part's
  `planes`, the depths its light stands at with their shares; a window that shows the wall's depth as a second
  plane is lighting the wall. Each lit part spreads from halo cards of its own, just in front of its own
  foremost light, so name a sign, the windows under it and the strip lights over them as separate parts. A small part named on
  its own (a scanner, a lock panel, a lamp on a post) keeps its card however small it is; a stray end of a large
  part under 0.05 m² gets none (`glow.MAIN`: a check of the four older sets on 2026-11-15 found eight small parts
  that cards of each part's own would have left without a glow). The measure is what the part shows on the
  upright side it lights most, not its whole light: a lamp that shines mostly downward shows little on any side,
  and the Pulse Tech repair bench's lamp lens had no card until it was (2026-11-15).
  A card faces straight ahead or straight to a side, so on glass round a curve or across a corner it stands clear of the glass, one card for
  every strip: state `"halo": false` on those parts. A model also takes 31 mesh nodes at most, and each card is one (the nightclub's 58 cards were
  refused, 2026-12-29).
  For a model with a halo, `litParts` also gives each part's `standOff`: how far in front of its light the card
  that spreads it stands. About nothing is a card of its own; 0.3 metres or more is another part's card, and the
  glow will hang in front of the part and slide off it from a slant; `null` is no card, a part that only glows on
  its own surface (one that faces up or down, or a stray end).
  Look at every lit part close and from a slant in the night check. A prop's boxes are bounded in depth the same
  way: the shooting booths' lane-screen box ran front to back and lit rust specks on the back and the hazard
  stripes on the dividers.
- **A window, lamp or half of a prop stays dark at night** while its twin glows. The lit boxes were drawn for
  the side that was looked at: the Iron Sight Arms range wing has the same window strip on its far wall, its
  rifle cabinet a second door the generator drew dark, and its roof mast two amber lamps, all found unlit by the
  operator or after (2026-11-14). Draw every side by day before stating the lit parts
  (`--model <name>:0123`), roof gear included, and light or note each window, screen and lamp drawn there.
  `view --lit` lists `mirrors`: where a lit part's box, turned over the model's middle left to right or front
  to back, lands on as much surface with far less of it lit. Look at each by day; a sign's mirror is a bare
  back wall and is left. A half the generator drew dark takes the lit half's picture with `copy` and a lit part
  of its own, its `value` set lower, the copy being a little duller. In the night check, look at the far side
  too.
- **A pale patch on the back of a thin prop, or its trim glowing with its lights.** A lit box drawn on the front
  and left the model's full depth lights whatever the back holds within it: the Talismonger door's ward sigil lit
  a patch of the stone behind it, which read as a smeared texture by day (2026-12-15). `view --lit` gives each
  part's `behind`, the share of its light that faces the other way and stands behind its front; over a few
  hundredths on a flat part, end the box at the model's middle (a lamp lit all round has a far side and reads high; a sheet under 5 cm thick reads nothing, so look at its back in the night check). Where trim is as vivid and as bright as the light beside it (gilt beside violet runes:
  the Spiritech dais and pylons), give the lit part a `hue`, a colour of three 0-255 values, and only what is
  within `reach` degrees of that hue (30) glows. A pale texel is judged by the pale texels round it, its own hue
  being noise; a light that is nearly white takes a wide `reach` (the focus case's foci, 85: blue through pink,
  and still no gilt). A lit part on a counter or shelf is boxed to the lamp itself,
  not to its height across the piece (the Talismonger counter's book edges glowed with its crystal ball).
- **A lit tube or letter glows only at its edges, or a lamp only on some of its panes** (review, 2026-12-23: the
  anchor desk's blue strips, the casino sign's letters, the apron lamp's side panes). A `saturation` leaves out the
  pale middle of a drawn light: give the part a `hue` instead, or `value` alone where the box holds nothing else that
  is bright. A box must hold the whole lamp, its left and right panes too, and none of a frame in the light's own
  colour: a word under an arch takes several boxes along it. Before the client check look at each lit prop's `_i`
  picture beside its colour picture, and run `view --lit` (`behind`) on every lit prop, not only on those that look wrong.
- **A thing is painted with what stands before it in a drawing.** The apron lamp's side elevation shows a lantern in
  front of the post, so the post came out with lantern glass on its sides: a `pipe` with a `paint` of its own there. A
  hole in a drawn part keeps the drawing's white too, and one under 5% of its box is not named: look for white spots
  in the colour picture (the platform canopy's brackets).
- **A sign under a beam shows its lower half by night, whole by day** (client, 2026-12-23: the lane canopy's signals).
  Its block stands behind the beam's front, whose own box holds the sign's top in the drawing, so the beam is painted
  with it, front and back. Hang the sign below the beam in the drawing and paint the beam over where it was.
- **Lettering washes out on a lit board of its own colour** (client, 2026-12-23: HOT FOOD, yellow on pale yellow).
  Render `view --lit` does not show it. Paint the letters dark, let the board alone glow (`value` above the letters'
  own) and lower its `gain`; a lit room behind a window takes a `gain` near 0.45.
- **A thing without posts or feet stands on the ground** (review, 2026-12-23: three sponsor banners, upright cloths with
  nothing under them that blocked a strip 3.3 m wide). State `hung` in the built set and `lift` in the game set; from 2.2 m
  up it is walked under.
- **White letters alone light on a coloured sign, grey in a dark ring** (client by night, 2026-12-23: INFORMATION, white on
  blue, `value` 0.8). The field fell under the threshold. Give the part a `value` under the field's own (0.35 there), so
  the whole sign is lit.
- **A lit part lights the wrong thing** (client by night, 2026-12-23: a patch on a case's back, a highlight beside a
  gauge). A `lit` box that runs the whole depth of the prop takes the back too, and `value` alone takes pale casing:
  keep the box to the lit face's own depth and state a `saturation` for a coloured display.
- **What stands on a deck is painted on the deck** (render, 2026-12-23: a dome's seams on the floor under it). Every
  level of a prop shares one top view. Cover the place with a flat pipe (a disc) that states its own `paint`.
- **A square-on view does not show it** (inside a hole, under an overhang, through a fence).
  `envkit view --models ... --root <root> --model <name> --eye <label>=ex,ey,ez,tx,ty,tz[,fov[,reach]] --output <scratch>`
  draws the model as it will ship, fence sheets and all, from an eye at `ex,ey,ez` looking at `tx,ty,tz`, in
  metres on the finished model. `--eye` repeats.
- **The parts of a group do not line up** (fronts, parapets, a piece's height against its neighbour's). Draw the
  group from far off through a long lens, the eye level with its target, with `--grid 0.5`: a line every half metre
  on the upright plane through the target, labelled each metre in x or y and z
  (`--eye front=0,70,7,0,0,7,16,200 --grid 0.5`). Read heights off the grid for what stands on that plane; what
  stands nearer the eye is drawn larger.
- **A roller door, shutter or grille comes back as a wavy moiré.** The generator drew slats finer than its texels.
  Smooth the door with `slats` as well: `{"part": ..., "box": ..., "radius": 0.08, "slats": 0.12}` takes the pattern
  off and draws a joint every 0.12 m up the model. Keep lettering out of the boxes (one under it, one over it and one
  either side), and read the boxes off the texture rather than by eye. A pitch under four texels is refused.
- **A roller or bay door is one flat colour, its slats lost** (the Ghost Riders garage: a flat dark blue with a few
  stray flecks; user, 2026-11-15: "garage and bay doors seem to have problems on a lot of the meshy models, can we
  add reusable checks and repairs for that?"). `game` and `tiles` look for it on every model: each upright panel the
  size of a door that the picture draws in one flat colour, starting near the ground, is an entry of `blankPanels`
  in the report and a note (`convert.blank_panels`) that gives the `smooth` entry which draws it again as slats.
  Look at the panel with `view --eye`; where it is a door, copy the entry into the game set, pull its box in to the
  door's own edges (clear of the jambs, a strip light over it, bollards in front), add a `colour` where the
  generator's shade is wrong, and build again: a panel whose middle lies in a `smooth` box with `slats` is told no
  more. A painted steel plate and the inner face of a wall read the same and are left: a note is a place to look.
  Slats drawn finer than the texels (the moiré above) are not found by this check; the repair is the same.
- **Flames, a fire or a torch came back as a solid, still mesh** (the Ghost Riders burn barrel; user, 2026-11-15:
  "we should remove the flames from the barrel and add that as a vfx"). Take the flames off with a `clear` box
  from just above what burns and state the fire: `"fire": [{"part": ..., "at": [x, y, z], "width": metres}]`, on
  the finished model, at the fire's foot. The game then draws the stock medium flame's own flames there
  (`convert.fire_lines`), scaled to the width, by day and by night. A placeable only; a fire further than 0.3
  metres from the model is refused. A fire that should light the ground takes a `light` in an orange row of
  `lightcolor.2da` (31) at its foot, and what it burns down to is a bed of embers (the next row). A model
  with a fire is compiled by `convert.compile_placeable`: a twin without the fire passes the usual read-back check,
  and the model itself is decompiled again and must hold its fire and every face. A script puts the fire out and
  lights it again by the model's animations (`docs/envkit/lights.md`, A fire), so the prop is placed not static and
  `check lights` stands it among the lit props. A model with a fire takes no `lit` parts: one script for both
  left the flame burning (client, 2026-11-16), and such a set is refused. What should glow on it is its bed of
  embers; a lamp on it is another prop. See the flames in `check props` by day and by night.
- **Embers are one flat glowing colour** (the Ghost Riders barrels: a block built under the charred wood in the
  colour of one glowing texel and lit; user, 2026-11-16: "the embers in the barrel don't look like embers"). A
  built member is one colour all over, and a lit box only brightens what the picture already draws. State the bed
  instead: `"embers": [{"part": ..., "at": [x, y, z], "radius": metres}]`, the middle of its rim on the finished
  model. It is a low mound of its own (`convert.ember_beds`) with a picture of its own, `<name>_e`: dark lumps of
  charcoal under ash with the fire in the gaps between them (`convert.ember_picture`), shown as bright by night as
  by day and left glowing when a script puts the fire out. A placeable only; a bed stated away from the model is
  refused, and so is one over 0.6 m in radius, whose lumps would be too large to read as coals. A prop with a fire
  or a bed of embers says whether it casts a light, as a lit one does (`light`: a row for a fire, null for embers). See it from above in `check props` by day and by night: `view` does not draw it.
- **A floor marking or pad came back as a wedge**, thick at the back and thin at the front (the Ghost Riders parking
  pad, drawn from a slant: half a metre thick at its back at its true width). Scale it by `height` until its
  footprint is right (`view` gives the bounds), then `"level": 0.03` lays its top flat at that thickness, what
  stands proud of the top (wheel stops) left as proud (`convert.levelled`), and `"underfoot": true` gives its
  placeable no block to walk into. Boxes are measured on the model as levelled (`measuredAt` states `level`).
- **A placeable on legs cannot be walked under** (a gantry crane, a canopy on posts: its collision is one block on
  its whole footprint; user, 2026-11-15: "the crane placeable should NOT block walking underneath it"). State
  `"walkUnder": true`: the placeable gets a block for each part of it that stands under head height, told apart
  where 0.6 m of clear ground lies between (`convert.standing`), and the report's `walkBlocks` says how many. Only
  the `.pwk` changes. Every prop that spans something is asked this when its set is written, and so is one that
  leans out over the ground (a street light's arm). One whose opening is under 2.2 m high, or whose lanes are 0.6 m or
  less, comes out as one block all the same (`walkBlocks` 1: a scanner arch 2.1 m high, 2026-12-23): build it higher, or
  say that it blocks. A counter with a wall behind it states both as `blocks`, or its staff's space is shut. A block
  holds the whole of what stands there, not its ends alone: `envkit game` notes `openFaces`, where a face is left to walk into between
  its blocked corners (the box beside the Coffin Hotel's shop, 2026-12-31), which only a curtain or a raised flap is meant to have. A thing that hangs states no `walkUnder`: it is walked under by
  itself from 2.2 m up (`convert.OVERHEAD`), and hung lower it blocks the floor below it (a drone at 1.9 m, 2026-12-22).
- **A floor marking, a slab or a cover cannot be walked across** (the Talismonger ritual circle, 2026-12-04, packed
  as a block 2.6 metres across until a reviewer read its `.pwk`). A placeable is a block the size of its footprint
  unless its set states `"underfoot": true`, which is for what stands no higher than the knee (0.45 m). `envkit
  game` notes `blocksLow`, its height, for every slab (at least four times as far across either way as it is high)
  that lies on the ground that low and whose set says nothing: decide each one when the set is written, `true` for
  what is walked across and `false` for a slab that is meant to block (a dais, a plinth). `envkit placeables`
  refuses to register one whose set still says nothing, the note being easy to miss in a long run, and one whose
  set and conversion differ on `underfoot`: convert it again after stating it, since the `.pwk` is the conversion's.
  The same goes for anything else a set says of converting a model (`walkUnder`, `fire`, `height`, `lit`): `envkit
  game` records the entry it converted and `envkit placeables` refuses one changed since. Only the
  `.pwk` changes. What is laid underfoot does not raise the ground: a character crossing it stands on the tile's
  ground, feet inside the slab; `check props` stands a figure in the middle of one to show it. That is accepted
  (operator, 2026-12-05, of the sidewalk section and the tunnel hatch: "just let the feet clip through"). A collision
  file cannot be stood on: with its faces marked as walkable stone, upright or ramped out to the ground, the sidewalk
  still pushed a figure off (two client runs, 2026-12-05). Ground a character stands on at its own height is a tile's.
- **A raised floor a character should walk on is closed** (a loading bay, a dock apron). A broad flat floor up to
  0.75 m high is walked at its own height (`tile.DECK`, `DECK_AREA`); a higher one, or one under 9 m², is closed.
  `walk.png` shows which. A floor up to 1.5 m high (`tile.PLATFORM`), a loading platform, is walked on where stairs
  lead up to it: steps no taller than 0.35 m down to the ground, no steeper than 1.25 rise over run overall
  (`tile.RISER`, `STAIR`). The walkmesh climbs the stairs, and the platform's edge is closed elsewhere, so no walk
  steps off it (user: "the stairs up onto platform, and the platform itself should be walkable", the rail freight
  depot, 2026-11-13). Without stairs it stays closed. A platform across a tile line is walked by short walks: no
  path node can say a way onto it or along it from tile to tile, since every exit lies at a side's middle, off the
  platform. In the depot a walker went up the stairs from the ground and nine metres along the deck over a tile
  line; one sent twenty metres along it gave up after eight, and ones sent onto its far end from the ground stopped
  at its edge. `walk.png` draws such ground pale, and the check sends no long walk there.
- **Something the generator stood on the floor leaves too narrow a way** (orange on `walk.png` where a character
  must pass, or a `tiles` note of walk cells no walk is planned onto). A path needs a metre clear. Take the thing away with
  `clear`: `{"part": ..., "box": ...}` on the finished model takes every face whose middle lies in the box. Start the
  box a couple of centimetres above the floor, so the floor stays and what stands on it goes, and draw the place again:
  marks the thing left painted on the floor stay. A box that takes nothing is refused.
- **A walker walks straight at its target and stops at the first wall** (a walk check's walker stopped on the
  straight line from where it started). The engine found no route it could follow and gave up. It plans a long walk
  over the tiles' path nodes, from one exit to the next, each at the middle of a side. It does not go far aside round
  a wall between two exits, and a target on a tile split into regions can be taken for the wrong region's ground.
  `tiles` states a side as an exit only where it opens within 3 m of its middle (`tile.REACH`), joins two exits only
  where a walk between them stays within 2 m of the straight way (`tile.ASIDE`), and chooses the group's nodes
  together so walks reach the most ground (`tile.path_nodes`; the report gives each tile's node, and as `offPath` the
  ground no walk is planned onto). The engine takes a target by a side for that side's own: of nodes that reach as
  much, `tiles` takes those that leave no exit cut off from every way out, and notes any it cannot (`tile.cut_off`).
  The rail freight depot's walkers to its warehouse door and its crane's north leg, on the line between its middle
  columns where both tiles had left their shared side alone, walked straight at them (2026-11-13). Its south
  walker, bound for ground by a tile's west side whose east side opened into the service bay's yard, still gave up
  until that tile was stated without its east side (W, no turn). Where walkers still give up, try other nodes for
  the tiles they were bound for:
  edit `PathNode` and `Orientation` of those tiles in the installed set files (copy them aside first), rerun the walk
  check, and state what works under `tiles.nodes` in the game set (`{"t12": {"node": "A", "turn": 0}}`). Then
  rebuild and install. The Saeder-Krupp yard states three this way, and so does the rail freight depot. Walks into
  its service bay's fenced yard, open only at its east end, arrived from the north and walked straight into the fence
  from the south or the east, from outside the group or inside it. The tile east of the yard joined its south and east
  sides to the west side that opens into the yard, past the fence's end. Stated J turned 90 (south with east, north
  with west), walks from the south go round by the next tiles and come in from the north. The tile north of the yard
  had its south side open onto the metre of yard behind the north fence, and a walk to the ground just north of that
  fence was planned into the yard. Stated I turned 270, without its south side, that walk arrives (2026-11-13). To find
  which way in fails, send walkers from chosen starts: a scratch script that wraps `checks.walk_plan` and calls
  `checks.group`, as the walk check does. A short walk into ground with one far way in
  (`pocket-near`) can still give up where long walks arrive: say so in the provenance. A walker that stops near its
  target with something drawn in the way between (`walk.png`) has not arrived, however near: the depot's walker from
  the next tile into the service bay's fenced yard stopped against the fence, half a metre from a target just inside
  it, and passed the check that way until it looked across the gap (`checks.walled`, 2026-11-13).
- **The `west` or `east` walker of a group two rows deep stops in the middle of the north row, whatever nodes are
  stated.** Its target is the last open ground straight in from the middle of that side, which in a group of two
  rows lies on the line between them, and where the building fills its tiles from side to side that ground is a
  narrow strip at the group's edge. The walker comes from the far north corner, is planned into the north tile by its
  north side and finds no way down the strip. Before changing nodes, send walkers of your own to the same spot from
  the next tile out on that side and from the south corner, with the scratch wrapper above. If they arrive, the
  ground is reached and only the one long walk gives up: say so in the provenance, with the starts that arrived.
  Aurora Warrens' west walker stopped at the same spot under three settings of its nodes, and Night Bazaar's west and
  east walkers both stopped so; in each the walkers from beside and from the south corner arrived (2026-11-16).
- **Walkers into a fenced yard arrive in the tile that holds its gateway and give up in the next.** A planned walk
  did not cross from one tile to the next inside the Shiawase Barrens power station's fenced yard, which stands on
  the building's slab: as a 3 by 2 group with one gateway in the middle tile, walkers to the door and the middle of
  the yard arrived and those to its east and west ends walked straight at the fence, with the nodes chosen and with
  the end tiles stated; as a 2 by 2 group with the one gateway in the west tile, the walker to the door in the east
  tile gave up as well (2026-11-17, both tilesets, five builds). Give every tile of the yard a gateway of its own on
  the middle of a side that faces out, and state each of those tiles a node of that one side (`N`, turned), so no
  walk is planned from tile to tile inside the fence: with a vehicle gateway before the roller door and a personnel
  gateway before the tunnel door, every walker arrived. Fit the site to as few tiles as hold it first: at three tiles
  wide the fences ran through the middles of the end tiles.
- **Walkers stop at the jamb of an open hall, whatever nodes were chosen** (the T-Bird hangar, 2027-01-01, a hall over three by
  three tiles with one doorway). Every walk that arrived had been a straight line through the doorway: none was planned. The
  engine searches from tile to tile and gives up after trying ways that lead nowhere, so leave it none. State the nodes
  as a tree: the doorway's tile joins only its outer side to the hall (`L`), the hall's middle tile joins all its own, the
  others join the hall by one side, and the ground outside in each tile is a part of its own with one exit (`Y`, `N`), never
  joined round the building. Sixteen walks of sixteen then arrived, into and out of the hall's corners from every side. Test a
  doorway from starts to one side of it, two tiles off as well as next door: from straight ahead a walker arrives unplanned.
- **Wedges of wall stand round a player inside a building** whose top the game has hidden (the T-Bird hangar, 2027-01-01). A
  face hid or stayed whole, by its middle, and a code-built wall is two large triangles. The converter now cuts every face at
  the tile's `fade` height and, above it, along the lines between tiles, which hide one by one: convert the group again. Look at any building one walks
  into with the game's own camera (`check group --mode near`), from inside the hall as well as from behind the building.
- **A walk check that passed fails after a rebuild that changed nothing walkable** (an underfoot part, a `clear`).
  A rebuild can draw every tile's walkmesh faces a little differently, and a walk the engine can only just plan
  comes out either way. The depot's crane rails and the crane's own stub rails taken away left `walk.png` the same,
  yet its walker to the ground beside the crane's north leg then walked straight at it every time, in both tilesets
  (2026-11-13). The leg's edge lay on the line between two tiles, on the middle of their shared side, where the
  engine puts the exit between them. Swapping the tiles' walkmeshes back one by one showed it was those two tiles
  alone. Moved a metre north, clear of the side's middle, it arrived. So run the walk check again after every
  rebuild, and keep the edge of anything long and heavy that crosses a tile line off the middle of that side by a
  metre or more where the layout allows.
- **Two faces on one plane, both facing out.** A generator makes a thin sheet of two faces back to back; the back
  one ties with the front from outside, so `convert.turn_faces` took it for a face wound wrong and turned it onto the
  front, where the game may draw either. It now leaves such a face as it is (`convert.back_to_back`): from a third to
  over half of what it turned on each of the rail yard's models were such faces (2026-11-13).
- **A flat side shows a lighter or darker triangle only from some angles** (on whichever flat panel is seen
  side-on). That is the area's sky reflected in a large smooth face, not the model: the rail yard's boxcar showed it
  on either side, turned either way round, with its maps flat and its faces split small (client, 2026-11-13).
  Leave it.
- **What stands behind a prop shows through it** (through the gaps of a slatted lid, through an opening in a wall).
  The generator drew the box from outside only, so its far walls are not drawn from inside. `"inside": true` on the
  model in the game set gives every face a back (`convert.backed`; twice the triangles), and the opening shows the
  prop's own inside: the rail yard's dumpster (user: "the dumpster has some see through spots", 2026-11-13), and
  likewise a slit at its 20 ft container's door end and an opening under the back of its dock's roller door. Closing
  faces (`close`) would stretch the picture across such an opening. Use it only where an opening shows: a closed box
  never needs it.
- **A prop is the wrong size beside the figure.** Read the doors, wheels and lamps, not the whole: the rail yard's
  office module stood 3 metres to its ridge, sounding right, but its walls were 2 metres and its doors about 1.7; its
  light tower's lamp heads were nearly 2 metres across at 7.5 metres tall (user: "the office? It's tiny", 2026-11-13).
  Set `height` again (with the boxes of any lit part scaled to match and `measuredAt` with them).
- **A placeable a character should walk on** (a platform, a deck, a dock). The game stands characters only on the
  tiles' walkmeshes; a placeable's walkmesh (`.pwk`) only keeps them out, whatever its faces' materials. Tried in the
  client on 2026-11-13: the loading platform placed static with a walkmesh of a walkable deck, walkable stairs up to
  it and closed sides; the walkers sent onto the deck, by the stairs and from beside it, stopped on the ground at its
  edge. A floor to walk on is a part of a tile group (`tiles.parts`), as the rail freight depot's platform is; as a
  placeable it is scenery to walk round.
- **A railway car's wheels miss the rails, or sink into them.** A generator draws the trucks under the car's sides:
  the rail yard's four cars had the backs of their wheels 0.75 to 0.9 m either side of their middle, where a
  standard-gauge wheelset's stand 0.68, so the wheels ran 0.15 to 0.2 m outside the rails; and stood on the ground,
  they sank the track's height into them (user: "fix the wheel spacing on the rolling stock", 2026-11-13). Read the
  trucks' spans along the car, the top of the trucks and where the wheels' backs stand, from end views cut through
  the wheels, and state them as `wheels` (`convert.gauged`); lift the car by `track.HEIGHT` (0.312). Check it on laid
  track in the client, low along the rails and beside each truck.
- **A hole of many corners in a wall, or a gap the client shows where the model looks closed.** A generator leaves
  slits and gaps with a dozen or more corners (the rail yard's warehouse wall and crane leg sills, user, 2026-11-13).
  Find the rim from a z-buffered elevation (open edges are the faces' edges used once) and state a point on it as
  `fill` (`convert.filled`), not face by face as `close`. Where the faces are there but wound inward, the client shows
  a gap all the same: give the faces in a box backs (`inside: [{box}]`, `convert.backed`). Check both from every side.
  A fill is drawn between its rim's own corners, and where the picture draws those far apart it shows a streak of
  whatever lies between them (the wedge at the foot of the Chop Shop clinic's back wall, 2026-11-14): give the
  fill a `picture`, a point on the wall beside it, and it is drawn wholly in the wall's colour there.
- **A torn aerial dish.** A generator leaves a hole round a dish's feed and draws its bowl in patches (the Renraku
  comms array, 2026-12-22). Lay a clean bowl over it: `built` with `{"dish": [x, y, z], "facing": [x, y, z],
  "radius", "depth", "picture"}` (`convert.bowl`), the lowest point of the bowl, the way it is open, and a pale point
  of the dish for its colour. Fit a parabola to the dish's own faces, then set the bowl far enough forward to cover
  all of them; the feed's arm stands through it. Look closely at every generated dish in the client: from five sides
  at page size the hole passed as a dark hub.
- **A sign spelt wrong.** Paint the stray strokes over in the sign's ground colour (`paint`), measured on a texel
  elevation of the letters (the rail yard's tower read "PREIGHT"; its P's bowl and bar were painted to make an F).
- **Wavy handrails, missing stairs or a leg out of place.** A generator cannot hold a long thin rail straight, leaves
  off stairs to a raised deck and may draw a leg in from its corner (the rail yard's stair tower and walkway, user,
  2026-11-13). Take the wavy rails off with `clear` rods (`{from, to, radius}`) along the flights and boxes on the
  landings, and build straight ones (`built`: `railing` paths on the surface walked, `stairs` from the foot's nosing
  to the deck's edge), coloured from a point of the model's own steel. Move a stray leg whole with `move` (`{box,
  by}`); what tied it on is taken away, so clear what is left standing. Check the treads, rails and leg in the client.
- **Smeared glass.** A generator may draw a window's glass in several layers that share their picture with other
  faces, so `paint` misses some of it (the rail yard's office module, 2026-11-13). Cover each pane with a thin built
  bar (`built`, `bar`, coloured from a dark glass point) just in front of the layers, inside its frame, measured from
  the frame's profile across the window; build a frame-grey bar over a mullion drawn light. Check both faces.
- **A building's floodlight is dark at night, or glows over dark ground** (the power station's five lamp heads;
  user, 2026-11-18: "the tower lights on the tile group aren't lit", "those lamp heads need actual lights"). A
  generator draws a lens dark, and a lit part with a `value` test then lights a tenth of its box (`view --lit`:
  `lit` far under `held`). Paint the lens first: a `paint` entry with the head's box, a warm white and `"facing":
  [0, 0, -1]` takes only the faces that look within 60 degrees of that way, the lens and the head's underside and
  not its housing. Then give the head a light: `tiles.lamps`, `[{"part", "at": [x, y, z], "colour": [r, g, b],
  "radius": metres}]` on the finished model, is a light node of that colour in the tile the place lies in
  (`<tile>_lamp<n>`, twice a main light's strength: at one it hardly showed from seven metres up, and at three over
  12 metres it washed the ground pale by day). A tile's two main lights stay dark until a builder colours them, as
  the Toolset leaves every light of a tile it paints at 0; a lamp's own light is on wherever the group is painted,
  by day as well as by night, as a coloured main light is. Nothing puts it out: colour and multiplier keys on its
  node in the tile's day animation changed nothing in the client, a script that puts the group's lights out swaps
  pictures and does not reach it, and as a source light it would be dark until a builder coloured it. Look for every head, roof gear included, before stating
  them: two of the five were on the roof and had no lit part. A lamp's `at` is the head's lens: one further than
  0.3 metres from the model is refused when the group is built, as a placeable's light is. See it in `check group
  --mode night`: the ground under each head lit in the lamp's colour.
- **`Test-Repository.ps1` refuses a building's relief map at the PR** (`ek_sb_power_n.dds`, 22 MB, 2026-11-18). A
  building at `colour` 4096 keeps its relief at 4096 too, and that map is over the 15 MiB the repository takes a
  file at. `envkit tiles` says so in the report's notes: state a `srn-size-exception` for the file's path in the
  pack in PROVENANCE.md, with the reason, in the commit that adds it.
- **A large building looks blurry close up** (group 3, user, 2027-01-01: "some of the textures are a little blurry ... we can
  use more than one texture file if needed"). One 2048 picture leaves a building of 20 metres 30 to 50 texels a metre,
  whatever its walls were drawn at. State `pages` (2 to 4) in the building's entry and in its game set's, with `colour` 2048:
  its picture is then that many files across and up, each under the 15 MiB limit, and every face shows the one it lies on
  (`convert.paged`). 2 gives a whole 4,000-pixel drawing and adds some 17 MiB to each pack the building is in, 3 some 45.
  Raise `fine` on the walls seen closest before adding files. A placeable's `lights` is then a list, as a group's is (lights.md).
- **A hall's ceiling is smeared** (the T-Bird hangar, 2027-01-01). The underside of a roof made as a deep `plate` shows its
  edge's picture drawn out unless the plate names one of its own (`under`). Of a roof in several lengths, draw one ceiling and
  give each length its share of it by `corners`, as its sheets are, so the ribs run on. Keep chimneys and roof units from
  reaching through: their feet end inside the roof's thickness.
- **A pack will not build: "ERF will exceed 2GB limit"** (`srn_placeable` with the Happenstance props, 2,103 MB,
  2026-11-24). A hak is not built past 2 GiB. Envkit props have their own pack since, `srn_envprop`, and `envkit
  placeables` refuses a pack it would fill past 1,900 MiB (`additions.PACK_ROOM`) before it copies anything: when it
  does, the next sheets need another pack (`--pack`, registered in `hakbuilder.json`, with `ek_off` and the palette
  left where they are), which is the operator's decision. The second pack is `srn_envbuild` (user, 2026-12-30).
- **Saving an area in the Toolset turns a group's tiles into another tile** (the Motorpool Garage, each tile saved as
  tile 512; SRN_SPRAWLER, 2026-12-02). The Toolset (v89.8193.37) mishandles a tile model whose name is a full 16
  characters. A tile model is named in 15 at most (`tilekit.TILE_MODEL`), so a tile group in 11
  (`convert.TILE_NAME_LENGTH`): `envkit tiles` and tilekit's tile writers refuse a longer name, and repository
  verification fails on a set file's `Model=` of 16 characters. The garage's group was renamed `ek_gr_garag`.
- **A lamp glows but lights nothing round it** (a light tower, a street lamp). A glow map lights only the model's
  own faces. Give its `placeable` a `light` (`{"colour": <lightcolor.2da row>, "at": [x, y, z]}`, at the lamp) so
  it casts light as the stock lamp post does (user, of the rail yard's light tower: "Yes, try it",
  2026-11-13). The light is a node of the model, switched by the model's animations (user, 2026-12-17: the
  light-casting props move to light nodes; `docs/envkit/lights.md`): a light named in the prop's row drew a flare
  and, on a static prop, lit from where its offset lay unturned. `check lights` puts it out and on with the faces; the ground should go dark and come back.
  Decide it for every lit prop when its game set is written: the set is refused until a lit prop's `placeable`
  states `light`, a light for what should be bright (a lamp, a floodlight, a work light) and `null` for what only
  glows (a screen, a sign, an indicator, strip lights in a case). The Chop Shop clinic's surgical lamp was
  converted with glowing lenses and no light (user, 2026-11-14: "the lamp needs a light", "make sure you are
  checking for when props need lights from now on", "it should only be for things that should be bright"). A cast light
  is for what lights the area round it as well as glowing (user, 2026-11-15, of a hand scanner terminal and a
  console whose top lamps had been given lights: "just the glow is fine"): a terminal's or console's lamp bar,
  a status lamp and a screen take `null`. A small lamp on a prop takes row 1 (DimWhite); rows 2 and 3 are for
  floodlights and tower lamps, and light a small prop's whole surroundings. A model
  holds one light: of several lamps on one prop it stands at one of them, at or just inside its housing. See it in `check props --mode night`, the ground and
  the figures lit round it.
  While the light was named in the row the game drew a star-shaped flare where it stood, which showed through a
  thin part of the model and hung in the air or on a bare beam where one light was set between two lamps (the Ares
  and Saeder-Krupp gates' and the Iron Sight Arms booths' lights, 2026-11-14). A node has no flare, but the light
  still comes from where it stands, and the ground under a light hung in the air is lit from nowhere: it stays at a
  lamp, of two lamps apart at one of them, of a row at the middle one. Warning beacons only glow. `game` refuses a light more
  than 0.3 metres from the model (`convert.light_gap`) and reports the distance as `lightFromModel`.
- **A glass front, window or cover came back as its frame alone**, or drawn solid (the Chop Shop clinic's
  cyberware case: the two bars of its slanted front and nothing between them; user, 2026-11-14: "Fix the case
  glass too"). State the panes as `glass`: `[{"corners": [3 to 8 points round a flat pane]}]`, with a
  `colour` (`[r, g, b]`) and a `strength` (0 to 1) where the pale blue-grey sheen it has without them will not
  do. Read the corners from the frame's own vertices in the converted model's source file; a bowed bar takes two
  panes, and a round case one `tube`: `[x, y, foot, top, radius]` in the place of `corners`. Each pane is a node of its own, seen from both sides, showing `<name>_g`, a picture added to what is
  behind it: a pane laid over what is behind it (a node's `alpha`) hid the halo of the lights inside the case.
  A placeable only: a tile group does not draw it. See it in `check props` by day and by night, the halos of
  the lights behind it too.
- **Half of a sign or emblem is smeared** while its other half is clean, on something drawn the same both ways
  (the Chop Shop clinic's banner: the right half of its caduceus, on both faces of the cloth). `copy` with
  `"mirror": true` lays the clean half over it from the middle outwards; measure the middle on a gridded
  `--eye` view. A repeating band beside it (stripes) takes a plain `copy` from a whole number of repeats away;
  where the band sags along its length the copy meets it a step out, and `rise` (metres, the height of the step)
  takes the copy from that much higher.
- **A label or sticker the generator invented on a plain panel** (the Chop Shop clinic's vending machine: an
  orange label with scribbled lettering on both sides and the back). A copy keeps each height's own band of the
  wall, so it cannot come from the clean panel above or below: cover each half of the label with the panel beside
  it at the same heights, `"mirror": true`, the two boxes the same length, so that the panel runs on unbroken at
  the label's edges. A faint patch is left where the streaks of the panel stop at the box's top and bottom.
- **A hole only one side shows.** The front, back and side of the client check miss a gap under a rear rim, a
  slot between lids, a length of pole wound inward (the Chop Shop clinic's bin, dumpster and lamp, 2026-11-14).
  `game` reports `seenFromBehind`: the largest patch of the model seen from behind, in cm², and the way it was
  looked at. Look from that way with `--eye` (the game draws nothing there, so the background shows): a hole into
  a box takes `"inside": true`, a part wound inward `inside` boxes. Glass the generator wound inward reads as an
  open front and is left (the clinic's cyberware case, about 1,800 cm² from above). Review every prop from its
  four corners, above and below before the client check, beside its reference.
- **A pale, blocky patch across a window or doorway**, cutting off what is drawn behind it. The generator laid a
  stray face or two over the opening, a square metre each, drawn as a smear: the Pulse Tech shop's left window
  pane (operator, 2026-11-15: "the front window has a pretty major defect. I'm surprised you didn't see that";
  it showed in the gridded front view and was passed over). The full generation has it too, so another reduction
  does not mend it (5 credits spent finding that out), and a `copy` over it stays blocky, the face having few
  texels. `tiles` tells them: each large face lying just in front of fine detail that looks the same way is a
  note and an entry of `veils` in its report, with its size, its middle and how much of it the detail covers
  (`convert.veils`). Look at each close up; take a stray one out with a `clear` box that holds its middle alone,
  narrow in depth, and what the generator drew behind it shows. A pane the generator meant, with the room drawn
  behind it, is told too and is left (one in that shop's west window), so a note is a place to look, not a fault.
  Before stating a building's lit parts, draw every window and the door close up in perspective (`--eye`, 80
  pixels to the metre or more, square on and from a slant) and compare each with the reference: the see-through
  square-on drawings and a view of the whole front do not show it. Never draw a building's full generation
  (`meshy/masters`) with `view`: it took 47 GB of memory and stopped another session's client run.
- **A model of an older sheet has to be converted again** and its sources went into an archive with the worktree
  that made it. `envkit restore --archive <archive> --models <game set> --model <name> --output <folder of your
  own>` copies each model's whole source folder out, checked against the archive's hashes, and prints the root
  to give `game`, `tiles` and `view`. The archive is only read. A folder restored by hand with the model and its
  colour map alone serves `view` and fails `game` at the first missing map (2026-11-15).
- **A question about how the engine wants a tile made.** `envkit study tiles --tileset <tileset> --tile <n>
  --output <scratch>` decompiles stock tiles and tells their fade, light, door and animation lines.
  `envkit study pathnodes --tileset <tileset>` checks the path-node table against a tileset's stock tiles,
  turning each by its Orientation both ways; run it before a group goes into a tileset whose tiles were not
  looked at.
- **A built model glows where it has no light, or a light of it is dark in part** (the club back bar's steel
  worktop glowed in a stripe and the left of every neon back bar edge was dark, 2026-12-08). A texel glows by the
  one place it is read at, the last face's that reads it, and a built model paints several parts from the same
  rows. Keep each `lit` box to its light alone, draw last the faces that lie in the box wherever rows are shared,
  and test it on the position map (`test_bar`: nothing but the lit back in its box, every edge texel in the
  edges' box). A converted glow map (`<name>_i.dds`) shows it: read which rows of it are lit.
- **A built piece shows a slot at a bare end, or a part of it stands through another** (the bar's posts at a cut,
  bottles through the shelf over them, 2026-12-08). `game` reports `seenFromBehind`; look from that way before
  the client check, and hold what is set out at random (a bottle's height) inside the room it stands in.
- **A placeable that bends shuts the floor inside its bend** (the bar's corners, 2026-12-08). A conversion blocks a
  model's whole footprint, to eight sides. State `blocks` in the game set, convex polygons on the finished model,
  with `measuredAt`; look at the `.pwk` from above before the client check.
- **Pieces built from one picture each ship a copy of it** (the bar's 32 pieces, 8 pictures, 38 MB of copies,
  2026-12-08). Compare the maps of a built set by hash before registering it; state `"skin"` on every piece but the
  one that holds the picture (`envkit placeables` notes pieces registered with the same maps). `game` holds the pictures to be the same and `packed` that the pack holds them.

## Tests

`python -B -m unittest discover -s tools/envkit -p "test_*.py" -t .` covers the plan, the ledger, the pictures,
the set files `onboard` writes and the layouts of the checks. The client and the Toolset themselves are not started by the tests.

Before a pull request, after main is merged in, run the catalog check CI's Scope job runs:
`python -B tools/ci_scope.py --check-catalog --base origin/main --full-reason '' --output <scratch>/plan.json`.
`tools/Test-Repository.ps1` does not run it. A test that reads a new file (an envkit test that came to import
headkit's design module, 2026-11-14) leaves `tools/test-impact.json` stale, Scope fails on it and every other
job is skipped. Where it reports the catalog stale, write it again with
`python -B tools/test_impact.py --write-catalog tools/test-impact.json` and commit the file.
