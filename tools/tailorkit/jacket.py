"""The street vendor's cold-weather layer (user, 2026-12-08): a quilted puffer jacket on the robe slot, its sleeves to
the wrists, zipped shut. Its shape starts from a published coat (user: "start with a good SWLOR or MDRNEE coat as a
base"): SWLOR's robe 221, a fitted hip-length jacket with a stand collar, read from its ASCII model with its own skin
weights (`donor`), its arms turned out into an A-pose by those weights and its surface subdivided (`base`). Armorkit's
robe rig sizes and seats it on a body over the vendor's own shirt and trousers and weights it in that A-pose
(`robe.rig`); here its trunk is wrapped round its hollows and its hem hung straight (`boxed`), its sleeves drawn up to
end at the wrists (`cuffed`), it is rebuilt in rows that follow its baffles (`rowed`) and puffed out in those
baffles, horizontal round the body and in rings down the sleeves, held close at the collar, cuffs and hem (`puffed`).
The donor is closed, its hem, cuffs and collar turned in, so it needs no lining. Last it is rested standing as the
body's idle holds its arms (`stood`) and parted at its armholes (`apart`): the trunk on the torso alone, each sleeve on
its own arm's bones, its top a ball on the shoulder joint. It is laid out and painted procedurally (`paint`) and
written as armorkit writes a robe (`robe.model_text`), shipped as ASCII. It hides the arms (`HIDE`); the shirt is
drawn under it, zipped too.

Worn open (`made(open_front=True)`, robe 4021 beside the zipped 4020; user, 2026-12-08: "both zipped and unzipped
versions"), its front is cut away in a narrow V that widens to the hem (`OPEN`), as the sheet's cold-weather layer
hangs, its front panels lined behind (`lined_front`) and a half zip down each edge; the shirt shows between its
fronts.

Channels: the shell's nylon in the first cloth, the knit collar, cuffs and hem band in the second, the zip in the
first metal; an open jacket's lining in the second cloth."""

import hashlib
import json
import re
import shutil
from pathlib import Path

import numpy as np

import scipy.spatial

from tools.armorkit import export, publish, registry, robe, seams, shell, texture
from tools.armorkit.registry import require
from .tailor import AO_DARK, DRESS_SHADE, EVEN as DRESS_EVEN, SEAM_LINE, STITCHED, WEATHER, _band as _line, _smooth, _stitches, _unit, bridged, built, occlusion, relief, texels, weathered

DONOR = 'pmh0_robe221.mdl'  # SWLOR's (sw_pt_robe), its male Human cut, fitted to every body by the rig as one armorkit robe
# is: its female cut's sleeves are not apart from its body below the armpits, however far its arms are turned out
ARMS_OUT = 40.0  # degrees each of the donor's arms is turned out from its side by its own weights: an A-pose `robe.sleeves` reads
SUBDIVIDE = 2  # times each of the donor's triangles is cut in four for the rig and the fit: 654 become 10,464; after the
# first (2,616) they are the columns `rowed` cuts in rows, each point laid back on the fitted surface (`on_surface`)
SLEEVE_FROM = 0.3  # the share of a triangle's weight on an arm from which it is cut once more for the rig: rigged with
# sleeves as coarse as the trunk, `robe.sleeves` misreads them and the jacket was seated half a metre high
EVEN = (3, 0.4)  # rounds the subdivided donor is evened over its neighbours, and how far each: its facets rounded off
SETTLE = (1, 0.35)  # rounds the puffed shell is evened over, and how far each: its creases at the hem and in the armpit settled
HEM_BINS = 48  # directions round the trunk the hem's height is read in
HEM_EASE = 0.06  # metres up from the hem the trunk is eased over to level it: the donor's hem fell 3 cm to a point at
# the middle of the back and front (the zip, 2026-12-08); a puffer's hem runs straight round
HEM_ROOM = 0.012  # metres below the waist the jacket stands outside the trunk's girth at the waist at most: it hangs straight
BAFFLE = (0.085, 0.068)  # metres from stitch line to stitch line, round the body and down the sleeves
PUFF = (0.006, 0.016)  # metres the shell stands out at a stitch line, and more at a baffle's middle: rowed, 2 mm
# more at the stitch lines, the coarse columns between its points lying that far inside the fitted surface
SNUG = ((0.05, 0.05, 0.25), (0.02, 0.04, 0.35), (0.03, 0.05, 0.3), (0.012, 0.03, 0.0))  # (from the edge, over, the least share
# of the puff) at the collar's top, the hem, each cuff (knit bands, close) and an open jacket's zipped edges, flat
# there: puffed a third, each baffle stepped the edge out and back, a saw-tooth down each front (2026-12-08)
# the left upper arm's turn from hanging with the arms up (conjure2, halfway): raised, and twisted round its own length
RAISED = np.array([[0.58, -0.24, 0.78], [0.28, -0.84, -0.47], [0.77, 0.49, -0.41]])
TWISTED = np.array([[0.839, -0.545, 0.0], [0.545, 0.839, 0.0], [0.0, 0.0, 1.0]])  # twisted in as the women stand
# (pause1's left arm, 33 degrees), where the back of the shoulder stood out, a torn fold (pfd0, pfg2, 2026-12-11)
# swung back as a walk's back stroke, where the shirt came through the front of the shoulder (pfg2, 2026-12-11)
SWUNG = np.array([[0.941, 0.287, 0.181], [-0.331, 0.896, 0.297], [-0.077, -0.339, 0.937]])
# the turns of an arm the armholes are evened in (`armholes_evened`) before hanging, and rounds
ARMHOLE_POSES = ((RAISED, 10), (TWISTED, 18))
RIM_EVEN = 12  # rounds (`rim_evened`)
DRAPED = (0.03, (0.5, 1.05))  # (`draped`): off a deep bust the fronts stood up clear of the collarbones (pfd0, 2026-12-11)
LINED_ENDS = 0.04  # metres from an open jacket's hem where its level faces, turned in, are not lined
HEM_TURNED = (0.015, 0.02, 0.09)  # metres in from an open jacket's fronts at the hem (`hem_turned`)
YOKE = 0.12  # metres round its collar it is lined behind too
CHESTED = (0.45, 0.95)  # (`chested`): eased as far as the collar, the jacket's shoulders sank into the shirt with the arms up
COLLAR_HELD = 0.06  # metres round the collar what eases the shoulders leaves alone (`collared`): it sank into its own neck
COLLAR_TOP = 0.015  # metres from the collar's top its rim is read in
HIDE = ('BICEPR', 'BICEPL', 'FORER', 'FOREL')  # the gloves show below its cuffs. The shirt is drawn under it, zipped too:
# parted at the armholes (`apart`), a swinging arm opens the shoulder, and with the chest hidden the zipped jacket
# showed the sky through it there (pmh0, 2026-12-11); worn open, the shirt shows between its fronts
OPEN = (0.05, 0.11)  # metres from the middle to each front's edge at the collar's top and at the hem, an open jacket's V
LINING_SHADE = 90
SIDE = 2048  # texels a side of its tint texture (`robe.BUDGET`); its normal map `robe.RELIEF_SIDE`
SHELL_SHADE, KNIT_SHADE = 95, 80  # drawn dark: under the shell's sheen its black row read light slate at 150 (2026-12-08)
SHELL_ROUGH, KNIT_ROUGH = 0.45, 0.8  # the nylon shell's sheen (at 0.3 the client's reflections greyed it), the knit's none
FAR = 9.0  # metres an endless mark reads as between corners (a cuff's distance off the sleeves: `finite`)
ZIP = (0.009, 0.0035)  # metres: the zip's half width with its tape, and its teeth's
ROWS = 2  # edges a baffle is built with from stitch line to stitch line, its stitch line and its crest (`rowed`):
# about 7,200 triangles on pmh0 against 23,376 subdivided (about 9,800 at 3); the subdivided donor gives the rows their columns
CUFF = (0.15, 0.0)  # metres before the wrist joint the sleeve is squeezed from, and from it to the cuff's end: the hand
# bends free below the cuff (the donor's sleeves ended 17 cm past the wrist, over the hands)
SLEEVED = (2.0, 0.8, 0.04)  # times a sleeve's overrun past its wrist it is drawn up over, the most of the arm, and metres
# between its points a gap is: the rig fitted the short sleeves of the Dwarves and the large females but left the donor's
# cuff ends 25 to 45 cm on, and drawn in over the last 15 cm they crumpled the sleeve in rings (2026-12-11)
WRIST = (0.3, 0.85, 0.12, 0.02, 0.012)  # (`wristed`): from where along the forearm to where a sleeve is brought onto its line,
# metres before the wrist its end is levelled from, past the wrist it ends and out of the hand's own wrist it stands
SLEEVE_EVEN = (25, 0.5, 0.2, 0.75)  # (`elbow_evened`)
ELBOW = 0.45  # of the shorter arm bone, either side of the elbow, the sleeve bends over (`elbowed`)
TOGETHER = 0.006  # metres round each point whose points' weights it takes the mean of: at the open front's hem the
# turned-in layer, 1 to 4 mm inside, was the pelvis's and the outer the thigh's, and they split 32 to 45 cm as the
# Troll's leg swung (pmg2, 2hslasho and mount1start, 2026-12-09). One pass, not chained: the hem's points lie closer
# than that all along it
SHOULDER_CLEAR = (0.01, 0.03, 3)  # (metres a point is set outside the body with the arms down, most it is moved a pass,
# passes): the armhole's points blended between the trunk and an arm fell in as the arm hung (2026-12-08); only the
# neck, and an open jacket's chest, are drawn under it (`shoulders_clear`)
SHOULDER_ROOM = 0.0  # metres inside its sleeve's outer side, the arms down, a trunk point may stand at most
# (2026-12-08): girth scaled round a deep chest left the trunk's shoulders as wide as it, square past the hanging
# sleeves on the Dwarves, the Trolls and the female Elf; the Humans' stood just inside theirs already
SIDE_ROOM = (0.03, 0.08, 0.6)  # (metres the trunk's sides stand outside the shirt and trousers at most below the
# armpits, metres up to the armpits it is eased over, |cos| of the angle off the side from which it is held): sized
# round the chest's depth the donor's sides stood well out past the arms on the Dwarf, Orc and Troll bodies, and the
# hanging sleeves were lost inside them, a quilted barrel with the hands below it (pfd0, pfg2, 2026-12-08)
STRAY = 0.9  # upper arms' lengths off its arm's line past which a point weighted to that arm takes its nearest trunk
# point's weights: on the short-armed Dwarves the rig weighted hem points by the cuffs to the forearm (pmd2, pfd2)
ELBOW_PAST = 1.15  # upper arms' lengths from the shoulder past which a point mostly on the trunk keeps no arm weight:
# by the armholes they lie within 0.93 on every body; the Dwarves' strays at 1.2 to 2.3 (2026-12-08)

HALF_HUNG = 45.0  # degrees out from the body's hanging arms the jacket's rest: between hung and raised, so neither is
# turned far. Rigged near a T (the Dwarves' arms 70 degrees out), all that was done with the arms hung was carried
# back there through half-turned points, and the rest came out torn: shards behind the armpits with the arms up (2026-12-11)
BLENDED = 45  # rounds each point's weights are evened over its neighbours (`blended`): the rig's turn from trunk to arm
# across one or two edges creased the armhole as the arm hung, folded over on the Dwarves and Trolls (2026-12-10)
ARMHOLE = (24, 0.5, 4, 0.6)  # (rounds, rate, edges, out) the jacket is evened with its arms hung down, round the armhole that many edges
# past where it blends, no nearer the middle than that share of the shoulder joint's distance: the chest's baffles (`hung`)
HUNG_ROOM = 0.03  # metres inside its sleeve's outer side a trunk point is brought before the armhole is evened (`hung`): a
# corner of the trunk stood out behind the shoulder as a wing (Dwarves, the female Elf and Troll, 2026-12-10)
SLEEVE_ROOM = (0.5, 0.025, 0.04, 0.03, 0.08)  # the share of a sleeve's way into the trunk, its arms hung down, the trunk
# is drawn in by (the sleeve stands out by the rest); metres the trunk and the sleeve are moved at most; metres below
# the armpit it is eased in over; and metres above the waist the trunk is drawn in no more from: the hips fill it there,
# as the shirt does under an open jacket, and the sleeve alone moves (`hung`)
APRON_CLEAR = (0.012, 0.035, 0.04, 4)  # metres the jacket's trunk stands outside the apron, how near one the apron must pass
# to count, the most a point is moved a pass, and passes (`apron_clear`): the armhole evened drew the
# chest in through the straps on the Dwarves, and the permit stood through the male Dwarf's (2026-12-10)
SHIRT_CLEAR = (0.012, 0.08, 4)  # (`shirt_clear`) metres: pushed straight out from the trunk's middle off the shirt, as it is off the
# apron, an open jacket's fronts stood up at the female Dwarf's collarbones (2026-12-11)
SLEEVE_STEP = (0.03, 0.04)  # metres up and front to back of the places a sleeve's inside is read at
STOOD = ('pause1', 0.5)  # the clip and the share of it the jacket is finally rested in (`apart`), standing: its trunk
# and sleeves part at the armhole there, so it is whole as it is most seen. The female Dwarf's idle holds her arms 34
# degrees out from hanging, and rested hanging her sleeves stood off her shoulders standing (pfd0, 2026-12-11); rested
# in armorkit's standard 19 degrees the male Dwarf's sleeves stood turned in their armholes, a ring round each (pmd0)
# The trunk follows the torso alone, outside the sleeves' tops (user, 2026-12-15: "keep the jacket outside the sleeve
# tops"): its armholes rode the shoulders' helpers, half the arm's swing, from 2026-12-11, and raised they stood up
# beside the head as flat flaps (pfg2, pfd0 client, 2026-12-15, the sleeves painted apart to tell them from the trunk)
ARMHOLE_IN = (0.0, 0.45)  # (`apart`) metres out past its shoulder joint the trunk may reach, from that share of the upper
# arm's length below the joint up: the rest goes to the sleeve, so the armhole lies at the shoulder (user, 2026-12-15:
# "pull the armholes in to the shoulder"). Cut where the donor's sleeve parts, the trunk reached 7 to 11 cm out over the
# upper arm, and raised the arm left it standing as a flat flap; cut only 12 cm down, a sliver under the Troll's
# armpit stood out as a wing (pfg2, pfd0 client, 2026-12-15)
PANEL = (6, 0.006, 8)  # (`apart`) rings an armhole's panel is laid in, metres it lies off the shirt, rounds it is evened
TUBE = (0.5, 0.015, 0.005)  # (`apart`) each sleeve rebuilt above the first baffle ring that many rows past the lowest
# point it parts from the trunk at, where it is whole round the arm, in rings that many metres apart, kept metres off
# the arm under it. The donor's sleeve runs into the trunk down the inside of the upper arm (half way on the Dwarves):
# parted there and raised, the arms showed half a sleeve at the shoulder, thin, creased and jagged under the arm
# (pfd0, pmd0, pmh0 client, 2026-12-11)
BALL = (0.98, 0.004, 0.08, 1.0, 6, 0.12, 0.02)  # (`apart`) the shoulder built as the body's own is (user, 2026-12-15: "rebuild the
# shoulders from the body's parts"): each sleeve ends in a ball centred on its shoulder joint, as the body's upper arm
# does, the ball as wide as the sleeve and no less than what of the body's chest and upper arm, read to that share of
# their points out past the joint, lies under it; the trunk's armhole is drawn in to metres inside the ball, over
# metres from its rim or that many times what its rim stood outside the ball if that is more (the Dwarf's stood 10 cm
# off a 5 cm ball, and the arm raised showed into the armhole, pfd0 client, 2026-12-15) but no more than the next
# metres (over 23 cm the Troll's chest creased), its rim first evened that many rounds, and nowhere to less than
# the last metres outside the shirt. However the arm turns the ball stays where
# it is. Before, the sleeve's top was a tube centred on the sleeve, 5 to 7 cm off the joint: raised, it swung out of
# the shoulder, on the arm alone, on the shoulder's helper and drawn in toward the arm's line alike, and the trunk's
# shoulder, cut where the donor's sleeve parts, stood over it as a flat flap (pfg2, pfd0 client, 2026-12-12 to 15)
CENTRED = (0.04, 0.034, 0.01, 12, (0.3, 0.6), (0.6, 1.6), 0.008)  # (`sleeve_centred`) each sleeve below its ball set round its own arm's
# bones, as the body's upper arm and forearm are: metres either side of the elbow its line turns over from the upper
# arm's to the forearm's, metres either side of a place along it its rings are read over (a baffle), metres from one
# such place to the next, ways round the arm they are read in, the shares of the forearm it is let go over (the cuff
# is set round the wrist already, `wristed`), the least and most a ring's width one way is of its mean, and metres
# a point is left in or out of its ring's width evened along the arm, a baffle's own rise: drawn up a short arm the
# sleeve's rings lay crumpled at the elbow, a ruff 2 cm high where the sleeve's top joins (pmd0). The donor's
# sleeve stood 4 to 7 cm out of its arm's line from the shoulder to the elbow, oval, the arm's inner side through it:
# under a ball on the shoulder joint the raised arm ran out and back in a wave, thin at the elbow (user, 2026-12-15:
# "the elbows look a bit odd"; pmh0, pfg2, pmd0 client)
SEAM_EVENED = (0.04, 12)  # (`apart`) metres either side of where it parts smoothed, and rounds, once rested standing:
# turned there through its blended weights, the armpit folded and the parting zigzagged 30 cm down the Troll's arm
RIM_LINED = (0.04, 0.003)  # (`apart`) metres of the trunk lined inside from where each sleeve parts from it, and how far
# in: a moving arm opens a sliver between them, and through it the cloth's inside showed as a hole (pfd0, 2026-12-11)

# A blazer (the office worker's suit jacket, robe 5010; user, 2026-12-17: "it needs a blazer jacket") is the same coat
# cut another way (`KINDS`): no baffles (`puff`: it stands off what is worn evenly), its stand collar laid down so the
# shirt's shows over it (`COLLAR_FLAT`), its fronts hanging apart as an unbuttoned jacket's do (`open`), and painted as
# wool with notched lapels, flap pockets and buttons (`paint_blazer`).
COLLAR_FLAT = (0.015, 0.3)  # metres out from the collar's top rim what stands is read to, and the share of its height it keeps
BLAZER_SHADE = (DRESS_SHADE, 104, 52)  # its wool, as the dress trousers are drawn (one suit), its lining and its buttons
BLAZER_ROUGH = (0.85, 0.5)  # wool has no sheen; its lining a little
LAPEL = (0.11, 0.085, 0.03, 0.045)  # metres: the gorge (where collar and lapel meet) below the collar's top, a lapel's width
# there, how far over the waist it ends at the top button, and the collar's width round the neck
BUTTONS = (0.022, 0.095, 0.0085)  # metres: in from the front's edge, from the top button down to the second, a button's radius
FLAP = (0.075, 0.05, 0.035, 0.14)  # metres: a pocket flap's top below the waist, its height, in from the front's edge, its width
WELT = (0.19, 0.022, 0.07, 0.095)  # the chest pocket's welt, on the wearer's left: below the collar's top, tall, in from the edge, wide
VENT = 0.17  # metres up from the hem the back's middle seam is a vent
CUFF_BUTTONS = (0.028, 0.018, 3, 0.0055)  # metres from a cuff's end to its first button, between them, how many, a button's radius
PRESSED = (16, 0.5, -0.53)  # (`pressed`) rounds a smooth cut's trunk is evened, each a step in and a step out again, so it keeps
# its size: without a puffer's rows the fit's facets showed as a crumpled lapel by the shoulder (pfh0 client, 2026-12-17)
SKIRT = (0.03, 0.09)  # (`skirted`) metres above and below the waist over which a smooth cut's trunk passes from the chest to the
# hips: the whole trunk on the chest, its hem stood a hand off the seat sitting (the chest leans back, the hips forward)
FITTED = {'g': (0.03, 0.10)}  # (`closed_in`) by the body's race letter, a smooth cut's trunk: metres it stands outside the
# shirt and trousers at the most all round, where they hold it out, and metres below the neck it is eased in over.
# The Trolls alone (user, 2026-12-17: "some of the chests and upper arms look like balloons. is that the troll?", then
# "Slim the Troll first"): sized round the chest's depth, the donor's back stood 15 to 18 cm behind a Troll's shirt
# from the hem to the collar, a smooth barrel; the other bodies' blazers stay as approved.
# A puffer is the donor's coat scaled to enclose the body, and nothing drew it in again: its front stood 19 cm off a
# Large Ork or Troll woman's belly and its back 11 to 14 cm behind a Troll man's, where the Human man's stands 5 to 8
# (per metre of the body's size; user, 2026-12-29, of the side views: "these three don't look right", then "Yes, pull it
# in"). It is drawn in as a Troll's blazer is (`closed_in`): metres per metre of the body's size it stands outside the
# outfit at the most all round, plumb below the bust and the shoulder blades, and over which it is eased in below the
# neck. A blazer likewise, where `FITTED` names no room for the body's race: it stood 13 to 14 cm off a Large Human, Elf
# or Ork woman's belly, 3 to 5 off the Human man's. Not on the Human man and woman, whose coats the user approved in
# the client as they hang (2026-12-29); the Trolls' blazers keep `FITTED`, approved there too.
ALL_ROUND = {'puffer jacket': (0.045, 0.10), 'blazer': (0.03, 0.10)}
AS_APPROVED = ('pmh0', 'pfh0')


def fit_room(kind, body, frames):
    """The room `closed_in` draws a `kind` of jacket's trunk in to on `body`, or None where it hangs as fitted."""
    fit = (KINDS[kind]['fit'] or {}).get(body[2:3])
    if fit is not None or kind not in ALL_ROUND or body in AS_APPROVED:
        return fit
    size = float(np.asarray(frames['rootdummy'], float)[2, 3]) / robe.WAIST_HEIGHT
    return tuple(value * size for value in ALL_ROUND[kind])


KINDS = {'puffer jacket': {'puff': PUFF, 'open': OPEN, 'collar': None, 'press': None, 'skirt': None, 'fit': None, 'channels': ('cloth1', 'cloth2', 'metal1')},
         'blazer': {'puff': (0.004, 0.0), 'open': (0.075, 0.10), 'collar': COLLAR_FLAT, 'press': PRESSED, 'skirt': SKIRT, 'fit': FITTED,
                    'channels': ('cloth1', 'cloth2', 'leather1')},
         # a ganger's jacket (the gangers' sheet, panel 10; 2026-12-22): the blazer's smooth cut with its collar left standing, cut off
         # at the waist (`crop`, `cropped`: metres its hem lies over the waist's joint, and from how far over the waist the trunk is
         # drawn up to it; its hem on the belt, 3 cm under the joint: 1.2 cm over it, it left a hand's breadth of shirt bare over the belt, user, 2026-12-22:
         # "jacket hem should come down further on the waist"), painted by `paint_street`
         'street jacket': {'puff': (0.004, 0.0), 'open': (0.07, 0.105), 'collar': None, 'press': PRESSED, 'skirt': None, 'fit': FITTED, 'crop': (-0.030, 0.20),
                           'channels': ('cloth1', 'cloth2', 'leather1', 'leather2', 'metal1')}}
STREET_SHADE = 44  # a street jacket's cloth: low, on the neutral grey row (cloth 60), which reads black
STREET = {'band': (0.007, 0.054), 'hem': 0.036, 'cuff': 0.044, 'collar': 0.028, 'sleeve': (0.44, 0.044, 0.010, 0.022), 'snaps': (0.070, 0.072, 0.0052),
          'pocket': (0.15, 0.090, 0.075, 0.028), 'back': (0.19, 0.085), 'emblem': (0.20, 0.030), 'epaulette': (0.070, 0.008, 0.021)}  # metres: its woven band, in
# from a front's edge and wide; its knit hem's, cuffs' and collar's heights; the bands round each upper sleeve, the first one's top as a share of the upper arm,
# its width, the gap to the second and the second's width; its snaps, in from the edge, apart and their radius; a chest pocket's flap, below the collar's top, in
# from the edge, wide and tall; the sun sign on its back, its middle below the collar's top and its size; the emblem on the right sleeve, its middle as a share
# of the upper arm and its size; a shoulder strap, from the middle to its pointed end, its other end inside the shoulder's joint, and half its width
THREADS = (('cloth1', STREET_SHADE - 10), ('cloth2', 128), ('leather1', 192), ('leather2', 118), ('cloth2', 74), ('leather1', 116))  # a woven band's yarns by
# `motif`'s codes: the ground, its two colours, a third, and the two again drawn darker


def donor(path):
    """(vertices, faces, weights, joints) of a robe's ASCII model: its skin node's points in body space, its faces, each
    point's {bone: weight} and every node's position in body space."""
    lines = Path(path).read_text(encoding='cp1252', errors='replace').splitlines()
    nodes, current, i = {}, None, 0
    while i < len(lines):
        words = lines[i].strip().split()
        if words and words[0] == 'node':
            current = {'kind': words[1], 'name': words[2].lower(), 'parent': None, 'position': np.zeros(3)}
            nodes[current['name']] = current
        elif words and current is not None:
            if words[0] == 'parent':
                current['parent'] = words[1].lower()
            elif words[0] == 'position' and len(words) == 4:
                current['position'] = np.array([float(w) for w in words[1:]])
            elif words[0] in ('verts', 'faces', 'weights', 'tverts'):
                count = int(words[1])
                current[words[0]] = lines[i + 1:i + 1 + count]
                i += count
            elif words[0] == 'newanim':
                break
        i += 1

    def at(name):
        node = nodes.get(name)
        return np.zeros(3) if node is None else node['position'] + (at(node['parent']) if node['parent'] else 0.0)
    skins = [node for node in nodes.values() if node['kind'] == 'skin' and 'weights' in node]
    require(len(skins) == 1, f'{path}: a donor robe has one skin node, not {len(skins)}')
    skin = skins[0]
    vertices = np.array([[float(w) for w in line.split()[:3]] for line in skin['verts']]) + at(skin['name'])
    faces = np.array([[int(w) for w in line.split()[:3]] for line in skin['faces']])
    weights = []
    for line in skin['weights']:
        words = line.split()
        weights.append({words[k].lower(): float(words[k + 1]) for k in range(0, len(words), 2)})
    return vertices, faces, weights, {name: at(name) for name in nodes}


def _turn(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def a_posed(vertices, weights, joints, degrees=ARMS_OUT):
    """The donor's points with each arm turned out about its shoulder by `degrees` (body left is -x), each point moved
    by its own weights, as the client would skin it."""
    moves = {}
    for side, sign in (('l', 1.0), ('r', -1.0)):
        turn, pivot = _turn(sign * np.radians(degrees)), joints[side + 'bicep_g']
        for bone in (side + 'bicep_g', side + 'forearm_g', side + 'hand_g'):
            moves[bone] = (turn, pivot)
    out = np.zeros_like(vertices)
    for k, (point, weight) in enumerate(zip(vertices, weights)):
        total = sum(weight.values())
        for bone, share in weight.items():
            turn, pivot = moves.get(bone, (np.eye(3), np.zeros(3)))
            out[k] += share / total * (turn @ (point - pivot) + pivot)
    return out


def subdivided(vertices, faces):
    """Each triangle cut in four at its edges' middles."""
    points, made, out = list(np.asarray(vertices, float)), {}, []

    def middle(a, b):
        key = (min(a, b), max(a, b))
        if key not in made:
            made[key] = len(points)
            points.append((points[a] + points[b]) / 2)
        return made[key]
    for a, b, c in np.asarray(faces, int).tolist():
        ab, bc, ca = middle(a, b), middle(b, c), middle(c, a)
        out += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
    return np.array(points), np.array(out)


def evened(vertices, faces, rounds, rate, keep=None, loose=None):
    """`vertices` evened over their neighbours, their open rims and `keep` held; a rim's points flagged in `loose` are
    not held for being on a rim."""
    vertices, faces = np.array(vertices, float), np.asarray(faces, int)
    edges = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
    pairs, counts = np.unique(edges, axis=0, return_counts=True)
    held = np.zeros(len(vertices), bool)
    held[pairs[counts == 1].ravel()] = True
    if loose is not None:
        held &= ~np.asarray(loose, bool)
    if keep is not None:
        held |= keep
    degree = np.maximum(np.bincount(pairs.ravel(), minlength=len(vertices)), 1).astype(float)
    for _ in range(rounds):
        total = np.zeros_like(vertices)
        np.add.at(total, pairs[:, 0], vertices[pairs[:, 1]])
        np.add.at(total, pairs[:, 1], vertices[pairs[:, 0]])
        vertices = np.where(held[:, None], vertices, vertices + rate * (total / degree[:, None] - vertices))
    return vertices


def pressed(vertices, faces, keep, press=PRESSED, loose=None):
    """`vertices` with the fit's facets pressed out: evened over their neighbours `press[0]` rounds, each a step in
    (`press[1]`) and a step out (`press[2]`), which smooths without shrinking; `keep` held, and the open rims but
    for those of `loose`."""
    vertices = np.array(vertices, float)
    for _ in range(press[0]):
        vertices = evened(vertices, faces, 1, press[1], keep, loose)
        vertices = evened(vertices, faces, 1, press[2], keep, loose)
    return vertices


def trunk_pressed(vertices, faces, trunk, marks, press=PRESSED):
    """The parted jacket's `trunk` (a flag per point) pressed (`pressed`): its outside together with what `apart`
    closed in behind each armhole, and its lining carried with the nearest of the outside, so neither comes through
    the other. Its fronts' edges, hem and neck are held; the sleeves are left. Nothing round an armhole is held, not
    what is closed in there nor the armhole's own rim (`marks['seam']`, `marks['hidden']`): held, those stood among
    the trunk's own points, and pressed up to them the trunk was left a comb of ridges down the chest beside the
    armhole and a saw-toothed rim that showed as the arm came forward, worse than the creases (pfh0 client, user
    2026-12-17: "female jacket chest looks worse near the shoulder area now"; faded out toward the armhole instead,
    the creases there stayed as they were)."""
    vertices, faces, trunk = np.array(vertices, float), np.asarray(faces, int), np.asarray(trunk, bool)
    lining = np.asarray(marks['lining'], float) > 0.5
    armhole = np.asarray(marks['seam'], bool) if 'seam' in marks else np.zeros(len(vertices), bool)
    if 'hidden' in marks:
        armhole = armhole | np.asarray(marks['hidden'], bool)
    free = trunk & ~lining
    outside = faces[free[faces].any(axis=1) & ~lining[faces].any(axis=1)]
    out = pressed(vertices, outside, ~free, press, armhole)
    carried = trunk & lining
    if carried.any() and free.any():
        near = scipy.spatial.cKDTree(vertices[free]).query(vertices[carried])[1]
        out[carried] += (out[free] - vertices[free])[near]
    return out


def skirted(vertices, bones, matrix, frames, skirt=SKIRT):
    """(bones, matrix): the trunk's weight on the chest passed to the hips below the waist, shared over `skirt` (metres
    above and below it), as the body's own chest and hips part there; the sleeves are left as they are."""
    bones, matrix = list(bones), np.array(matrix, float)
    require('torso_g' in bones, 'The jacket follows no chest')
    if 'pelvis_g' not in bones:
        bones, matrix = bones + ['pelvis_g'], np.column_stack([matrix, np.zeros(len(matrix))])
    chest, hips = bones.index('torso_g'), bones.index('pelvis_g')
    waist = float(np.asarray(frames['torso_g'], float)[2, 3])
    low = 1.0 - _smooth(waist - skirt[1], waist + skirt[0], np.asarray(vertices, float)[:, 2])
    moved = low * matrix[:, chest]
    matrix[:, chest] -= moved
    matrix[:, hips] += moved
    return bones, matrix


def cropped(vertices, faces, torso, on_arm, crop):
    """A jacket cut off at the waist (`KINDS`' `crop`): the trunk below `crop[1]` over the waist's joint drawn up evenly
    so its hem, run straight (`levelled`), lies `crop[0]` over it. What hung over the hips now lies round the waist, at
    the waist's own girth (`boxed` held it within `HEM_ROOM` of that), so the hem stands a little off the belt."""
    vertices = np.array(vertices, float)
    trunk = on_arm < 0.3
    level = float(vertices[trunk, 2].min())
    top, target = float(torso[2]) + crop[1], float(torso[2]) + crop[0]
    if level >= target:
        return vertices
    low = trunk & (vertices[:, 2] < top)
    vertices[low, 2] = top - (top - vertices[low, 2]) * (top - target) / (top - level)
    return evened(vertices, faces, 2, 0.3, keep=~low)


PIPING = 0.007  # metres: a piped street jacket's lines (`STYLE`)
CROP_ROOM = 0.016  # metres a cropped jacket's hem stands outside the shirt and trousers under it
BACK_ROOM = (0.028, 0.05, 0.10, 0.04)  # a cropped jacket's back: metres it stands off the shirt's at the most; metres behind the torso's line from which that holds
# in full; and metres under the neck's joint between which it passes to none, the shoulders and collar left. The smooth cut's back bows 7 cm off the shirt
# between the shoulder blades (on the Human female up to 10 cm under the neck's joint); a long jacket falls straight from there, but drawn in to a hem on the belt it stood as a hump (user, 2026-12-22: "looks like
# something is puffed up in the upper back of the jacket too")


def tapered(vertices, faces, frames, parts, on_arm, crop, room=CROP_ROOM, back=BACK_ROOM):
    """A cropped jacket's trunk drawn in to its hem (user, 2026-12-22: "what's up with the flare at the bottom of the
    jacket?": drawn up from the hips, the hem kept their girth and stood off the waist as a bell). From `crop[1]`
    over the waist's joint down to the hem at `crop[0]` each point is brought towards `room` outside what is worn
    there (`parts`, round the upright line through the torso), by a share that rises evenly from none to all: one
    slope from the chest to the hem, no shelf where it starts and none at the hem. Its back is kept within
    `back` of the shirt's from the hem up to the shoulders (`BACK_ROOM`), passing to the taper below. Nothing is set
    out, and the sleeves are left."""
    from scipy.ndimage import maximum_filter
    vertices = np.array(vertices, float)
    torso = np.asarray(frames['torso_g'], float)[:3, 3]
    reach, bottom = robe.round_outside(parts, [name for name in ('chest', 'pelvis') if name in parts], torso)
    reach = maximum_filter(reach, size=(11, 5), mode=('wrap', 'nearest'))  # sampled faces leave gaps (`closed_in`)
    rel = vertices[:, :2] - torso[:2]
    radius = np.linalg.norm(rel, axis=1)
    turn = ((np.arctan2(rel[:, 1], rel[:, 0]) + np.pi) / robe.ROUND_STEP[0]).astype(int).clip(0, reach.shape[0] - 1)
    level = ((vertices[:, 2] - bottom) / robe.ROUND_STEP[1]).astype(int)
    there = np.zeros(len(vertices))
    within = (level >= 0) & (level < reach.shape[1])
    there[within] = reach[turn[within], level[within]]
    top, hem = float(torso[2]) + crop[1], float(torso[2]) + crop[0]
    share = _smooth(top, hem, vertices[:, 2]) * (on_arm < 0.3) * (there > 0)
    target = np.minimum(radius, there + room)
    neck = float(np.asarray(frames['neck_g'], float)[2, 3]) if 'neck_g' in frames else float(torso[2]) + 0.47
    behind = _smooth(0.0, back[1], -rel[:, 1]) * (1 - _smooth(neck - back[2], neck - back[3], vertices[:, 2])) * (on_arm < 0.3) * (there > 0)
    drawn = np.maximum(share * (radius - target), behind * (radius - np.minimum(radius, there + back[0])))
    moved = drawn > 1e-6
    if not moved.any():
        return vertices
    # what is worn is read in samples: the new distances are evened over the mesh, not the points, which evened draw every
    # ring in by its chords' sag and left a lip at the hem and a step where the slope starts
    out = radius - drawn
    out = evened(np.column_stack([out, np.zeros((len(out), 2))]), faces, 4, 0.4, keep=~moved | (on_arm >= 0.3))[:, 0]
    vertices[:, :2] = torso[:2] + rel * (out / np.maximum(radius, 1e-9))[:, None]
    return vertices


def refined(points, faces, chosen):
    """Each `chosen` triangle cut in four (`subdivided`), and so are those beside them with two or three edges cut;
    those with one edge cut are cut in two across it, so no edge is left with a point in its middle that one of its
    faces lacks (a crack in the client)."""
    points, faces, chosen = list(np.asarray(points, float)), np.asarray(faces, int), np.array(chosen, bool)
    sides = np.stack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]], axis=1)  # (F, 3, 2)
    keys = np.sort(sides, axis=2)
    while True:
        cut = {tuple(edge) for edge in keys[chosen].reshape(-1, 2).tolist()}
        count = np.array([sum(tuple(edge) in cut for edge in face) for face in keys.tolist()])
        grown = chosen | (count >= 2)
        if (grown == chosen).all():
            break
        chosen = grown
    made, out = {}, []

    def middle(a, b):
        key = (min(a, b), max(a, b))
        if key not in made:
            made[key] = len(points)
            points.append((points[a] + points[b]) / 2)
        return made[key]
    for (a, b, c), whole, many in zip(faces.tolist(), chosen, count):
        if whole:
            ab, bc, ca = middle(a, b), middle(b, c), middle(c, a)
            out += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        elif many == 1:
            while (min(a, b), max(a, b)) not in cut:
                a, b, c = b, c, a
            m = middle(a, b)
            out += [(a, m, c), (m, b, c)]
        else:
            out.append((a, b, c))
    return np.array(points), np.array(out)


def base(path):
    """(vertices, faces, coarse) of the jacket's base: the donor (`donor`) A-posed (`a_posed`), welded, subdivided,
    its sleeves once more (`refined`) and evened, for the rig and the fit; `coarse` its faces after the first cut,
    on the same vertices, that `made` builds in rows. The donor is closed, its hem, cuffs and collar turned in: it
    needs no lining."""
    vertices, faces, weights, joints = donor(path)
    posed = a_posed(vertices, weights, joints)
    arm = np.array([sum(share for bone, share in weight.items() if bone[1:] in ('bicep_g', 'forearm_g', 'hand_g')) / sum(weight.values())
                    for weight in weights])
    welded, back = np.unique(np.round(vertices, 5), axis=0, return_inverse=True)
    back = back.ravel()
    points = np.zeros((len(welded), 4))
    np.add.at(points, back, np.column_stack([posed, arm]))  # the arm's share rides along as a fourth coordinate
    points /= np.bincount(back)[:, None]
    faces = back[faces]
    coarse = None
    for _ in range(SUBDIVIDE):
        points, faces = subdivided(points, faces)
        coarse = faces if coarse is None else coarse
    points, faces = refined(points, faces, points[faces, 3].mean(axis=1) > SLEEVE_FROM)
    return evened(points[:, :3], faces, *EVEN), faces, coarse


def arm_share(bones, matrix):
    """{side: the share of each vertex's weight on that arm}."""
    return {side: matrix[:, [bones.index(b) for b in (side + 'bicep_g', side + 'forearm_g', side + 'hand_g') if b in bones]].sum(axis=1)
            for side in 'lr'}


def boxed(vertices, faces, frames, on_arm):
    """The fitted jacket's trunk wrapped round its hollows (`tailor.bridged`: the donor is nipped at the waist) and
    below the waist held within `HEM_ROOM` of the trunk's girth there, direction by direction: a puffer hangs straight."""
    torso = np.asarray(frames['torso_g'], float)[:3, 3]
    shoulders = min(float(np.asarray(frames[side + 'bicep_g'])[2, 3]) for side in 'lr')
    vertices = bridged(vertices, faces, on_arm < 0.3, float(vertices[:, 2].min()) - 0.01, shoulders - 0.04)
    rel = vertices - torso
    radius = np.hypot(rel[:, 0], rel[:, 1])
    bins = 36
    which = (((np.arctan2(rel[:, 1], rel[:, 0]) + np.pi) / (2 * np.pi) * bins).astype(int)) % bins
    band = (np.abs(vertices[:, 2] - torso[2]) < 0.03) & (on_arm < 0.3)
    girth = np.zeros(bins)
    np.maximum.at(girth, which[band], radius[band])
    girth = np.maximum.reduce([girth, np.roll(girth, 1), np.roll(girth, -1)])
    low = (vertices[:, 2] < torso[2]) & (on_arm < 0.3)
    cap = girth[which] + HEM_ROOM
    scale = np.where(low & (radius > cap) & (girth[which] > 0), cap / np.maximum(radius, 1e-9), 1.0)
    vertices = vertices.copy()
    vertices[:, :2] = torso[:2] + rel[:, :2] * scale[:, None]
    return evened(vertices, faces, 6, 0.4, keep=on_arm > 0.3)


def shoulders_in(vertices, frames, bones, matrix, bind, room=SHOULDER_ROOM):
    """The trunk drawn in across (x only, front and back left) wherever, its arms hung down in the body's `bind`
    frames, it would stand wider than its side's sleeve less `room`; a point half on the arm is moved by what it has of
    the trunk. Not evened after: a corner's neighbours are its sleeve's, out along the A-posed arm, and evening drew
    it straight back out (pfd2, 2026-12-08); the corner comes out flat, as a hanging shoulder."""
    vertices = np.array(vertices, float)
    torso = np.asarray(frames['torso_g'], float)[:3, 3]
    arms = arm_share(bones, matrix)
    down = robe.deform(vertices, bones, matrix, frames, {**frames, **{name: bind[name] for name in frames if name in bind}})
    for side, sign in (('l', -1.0), ('r', 1.0)):
        sleeve = arms[side] >= 0.5
        if not sleeve.any():
            continue
        cap = float(((down[sleeve, 0] - torso[0]) * sign).max()) - room
        out = (down[:, 0] - torso[0]) * sign - cap
        trunk = np.clip(1.0 - np.maximum(arms['l'], arms['r']) / 0.5, 0.0, 1.0)
        mine = (out > 0) & (trunk > 0) & ((vertices[:, 0] - torso[0]) * sign > 0)
        vertices[mine, 0] -= sign * out[mine] * trunk[mine]
    return vertices


def together(vertices, matrix, near=TOGETHER):
    """(matrix, count): each point given the mean weights of the points within `near` of it, itself among them;
    `count` the points with any near."""
    pairs = scipy.spatial.cKDTree(np.asarray(vertices, float)).query_pairs(near, output_type='ndarray')
    if not len(pairs):
        return matrix, 0
    sums, counts = np.array(matrix, float), np.ones(len(vertices))
    for a, b in ((0, 1), (1, 0)):
        np.add.at(sums, pairs[:, a], matrix[pairs[:, b]])
        np.add.at(counts, pairs[:, a], 1.0)
    return robe.limited(sums / counts[:, None]), int(len(np.unique(pairs)))


def shoulders_clear(vertices, faces, frames, bones, matrix, bind, worn, names, clear=SHOULDER_CLEAR):
    """(vertices, count): the jacket skinned into the body's `bind` frames (arms down) and each point over the
    shoulders, unless it is all sleeve, inside the parts `names` of the outfit `worn` there set `clear[0]` out of it;
    the move carried back to rest through the point's blended bones, at most `clear[1]`, and again up to `clear[2]`
    passes while points stay inside. Each push spread over its neighbours (`faces`). Only parts the jacket leaves
    showing are named: those it hides (`robe.HIDE`) the client does not draw."""
    vertices = np.asarray(vertices, float)
    names = [name for name in names if name in worn]
    if not names:
        return vertices, 0
    posed = {**frames, **{name: bind[name] for name in frames if name in bind}}
    turn = np.zeros((len(vertices), 3, 3))
    for column, bone in enumerate(bones):
        move = np.asarray(posed[bone], float) @ np.linalg.inv(np.asarray(frames[bone], float))
        turn += matrix[:, column, None, None] * move[:3, :3]
    back = np.linalg.pinv(turn)  # the pseudo-inverse: a blend of turns far apart is singular (review of PR 230)
    arms = arm_share(bones, matrix)
    # a sleeve's inside passes into the chest with the arm down, hidden by the trunk; and under the arms the sleeve and
    # the chest press together hanging, out of sight: pushed apart there the jacket folded over at rest (128 faces, pfd2)
    armpit = min(float(np.asarray(bind[side + 'bicep_g'], float)[2, 3]) for side in 'lr') - robe.ARMPIT / 2
    free = np.maximum(arms['l'], arms['r']) < 0.98
    count = 0
    for _ in range(clear[2]):
        skinned = robe.deform(vertices, bones, matrix, frames, posed)
        cleared, pushed = robe.pushed_out(skinned, worn, names, clear[0], faces)
        if not pushed:
            break
        cleared = np.where((free & (skinned[:, 2] > armpit))[:, None], cleared, skinned)
        moves = np.einsum('nij,nj->ni', back, cleared - skinned)
        moves *= np.minimum(1.0, clear[1] / np.maximum(np.linalg.norm(moves, axis=1), 1e-12))[:, None]
        vertices = vertices + moves
        count += pushed
    return vertices, count


def _pairs(faces):
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    return np.unique(np.sort(edges, axis=1), axis=0)


def _shared(values, faces, rounds):
    """Each point's `values` evened over its neighbours across `faces`, halfway a round."""
    pairs, values = _pairs(np.asarray(faces, int)), np.array(values, float)
    degree = np.maximum(np.bincount(pairs.ravel(), minlength=len(values)), 1)[:, None]
    for _ in range(rounds):
        total = np.zeros_like(values)
        np.add.at(total, pairs[:, 0], values[pairs[:, 1]])
        np.add.at(total, pairs[:, 1], values[pairs[:, 0]])
        values = 0.5 * values + 0.5 * total / degree
    return values


def collared(vertices, trunk, near=COLLAR_HELD):
    """Which of the `trunk` points are the collar's or beside it: `near` metres down from its top and out from its rim."""
    return trunk & (collar_mark(vertices, trunk) < near)


def blended(matrix, faces, rounds=BLENDED, keep=None):
    """Each point's weights evened over its neighbours across `faces`, halfway a round, those of `keep` held."""
    first = matrix = np.array(matrix, float)
    for _ in range(rounds):
        matrix = _shared(matrix, faces, 1)
        if keep is not None:
            matrix[keep] = first[keep]
    return robe.limited(matrix)


def chested(vertices, frames, bones, matrix, over=CHESTED):
    """`matrix` with no weight on an arm nearer the middle than `over[0]` of the shoulder joints' distance, all of it
    from `over[1]` on: the torso takes what is let go."""
    matrix = np.array(matrix, float)
    middle = float(np.asarray(frames['torso_g'], float)[0, 3])
    for side, sign in (('l', -1.0), ('r', 1.0)):
        joint = abs(float(np.asarray(frames[side + 'bicep_g'], float)[0, 3]) - middle)
        share = _smooth(over[0] * joint, over[1] * joint, (np.asarray(vertices)[:, 0] - middle) * sign)
        for name in ('bicep_g', 'forearm_g', 'hand_g'):
            if side + name in bones:
                column = bones.index(side + name)
                matrix[:, bones.index('torso_g')] += matrix[:, column] * (1.0 - share)
                matrix[:, column] *= share
    return robe.limited(matrix)


def arms_turned(names, nodes, bind, left):
    """{name: frame} of the body's `bind` frames among `names`, its left arm turned by `left` (3x3) about the shoulder
    from hanging and its right arm as mirrored."""
    frames = {name: np.asarray(bind[name], float).copy() for name in names if name in bind}
    mirror = np.diag([-1.0, 1.0, 1.0])
    for side, turn in (('l', np.asarray(left, float)), ('r', mirror @ np.asarray(left, float) @ mirror)):
        pivot = frames[side + 'bicep_g'][:3, 3].copy()
        move = np.eye(4)
        move[:3, :3], move[:3, 3] = turn, pivot - turn @ pivot
        for name in robe.descendants(nodes, side + 'bicep_g'):
            if name in frames:
                frames[name] = move @ frames[name]
    return frames


def half_hung(vertices, bones, matrix, frames, nodes, bind, degrees=HALF_HUNG):
    """(vertices, frames): the fitted jacket with its upper arms let down by its own weights to `degrees` off how they
    hang in the body's `bind` frames, and those rest frames: what is done to its shape after is done there."""
    target = {**frames, **arms_turned(frames, nodes, bind, _turn(np.radians(degrees)))}
    return robe.deform(vertices, bones, matrix, frames, target), target


def _carry(vertices, frames, bones, matrix, posed):
    """(now, back): the jacket skinned from its rest `frames` into the `posed` ones, and per point the 3x3 that carries a
    move made there back to rest through its blended bones."""
    turn = np.zeros((len(vertices), 3, 3))
    for column, bone in enumerate(bones):
        turn += matrix[:, column, None, None] * (np.asarray(posed[bone], float) @ np.linalg.inv(np.asarray(frames[bone], float)))[:3, :3]
    return robe.deform(vertices, bones, matrix, frames, posed), np.linalg.pinv(turn, rcond=0.2)


def _carried(back, move, most=1.5):
    """`move`, made posed, carried `back` to rest (`_carry`), each at most `most` times as long: a point blended between
    turns far apart came back flung."""
    out = np.einsum('nij,nj->ni', back, move)
    far, near = np.linalg.norm(out, axis=1), most * np.linalg.norm(move, axis=1)
    return out * np.minimum(1.0, near / np.maximum(far, 1e-12))[:, None]


def _armhole(now, faces, on_arm, posed):
    """The points round the armholes (`ARMHOLE`) of the jacket standing as `now` in the `posed` frames."""
    middle = float(np.asarray(posed['torso_g'], float)[0, 3])
    blend, pairs = (on_arm > 0.03) & (on_arm < 0.97), _pairs(faces)
    for _ in range(ARMHOLE[2]):
        near = blend.copy()
        near[pairs[blend[pairs].any(axis=1)]] = True
        blend = near
    joint = min(abs(float(np.asarray(posed[side + 'bicep_g'], float)[0, 3]) - middle) for side in 'lr')
    return blend & (np.abs(now[:, 0] - middle) > ARMHOLE[3] * joint) & ~collared(now, on_arm < 0.5)


def armholes_evened(vertices, faces, frames, bones, matrix, posed, rounds):
    """The jacket evened round its armholes as its arms lie in the `posed` frames (`rounds` at `ARMHOLE`'s rate)."""
    vertices, faces = np.array(vertices, float), np.asarray(faces, int)
    posed = {**frames, **posed}
    now, back = _carry(vertices, frames, bones, matrix, posed)
    arms = arm_share(bones, matrix)
    blend = _armhole(now, faces, np.maximum(arms['l'], arms['r']), posed)
    return vertices + _carried(back, evened(now, faces, rounds, ARMHOLE[1], keep=~blend) - now)


def hung(vertices, faces, frames, bones, matrix, bind, filled=False):
    """The jacket as its arms hang (the body's `bind` frames), where it is mostly seen: round the armholes evened
    (`ARMHOLE`), and below the armpits the trunk drawn in and the sleeve out where the two lie in each other
    (`SLEEVE_ROOM`), the cuffs with them; carried back to rest through each point's blended bones.
    `filled`: the trunk is over something seen (an open jacket's shirt) and is left where it is."""
    from scipy.ndimage import maximum_filter, minimum_filter
    vertices, faces = np.array(vertices, float), np.asarray(faces, int)
    posed = {**frames, **{name: bind[name] for name in frames if name in bind}}
    before, back = _carry(vertices, frames, bones, matrix, posed)
    arms = arm_share(bones, matrix)
    on_arm = np.maximum(arms['l'], arms['r'])
    now = before.copy()
    middle = float(np.asarray(posed['torso_g'], float)[0, 3])
    armpit = min(float(np.asarray(posed[side + 'bicep_g'], float)[2, 3]) for side in 'lr') - robe.ARMPIT
    share, most_in, most_out, over, above = SLEEVE_ROOM
    waist = float(np.asarray(posed['torso_g'], float)[2, 3])
    share = share * (0.0 if filled else 1.0) * np.clip((now[:, 2] - waist) / above, 0.0, 1.0)
    low, depth = now[:, 2].min(), now[:, 1].min()
    size = tuple(int(np.ptp(now[:, k]) / step) + 1 for k, step in ((2, SLEEVE_STEP[0]), (1, SLEEVE_STEP[1])))
    at = tuple(((now[:, k] - start) / step).astype(int) for k, start, step in ((2, low, SLEEVE_STEP[0]), (1, depth, SLEEVE_STEP[1])))
    moved = np.zeros(len(now), bool)
    for side, sign in (('l', -1.0), ('r', 1.0)):
        out = (now[:, 0] - middle) * sign
        sleeve, trunk = arms[side] > 0.9, (on_arm < 0.1) & (out > 0)
        inner, outer = np.full(size, np.inf), np.full(size, -np.inf)
        np.minimum.at(inner, (at[0][sleeve], at[1][sleeve]), out[sleeve])
        np.maximum.at(outer, (at[0][trunk], at[1][trunk]), out[trunk])
        inner, outer = minimum_filter(inner, 3), maximum_filter(outer, 3)
        deep = np.where(np.isfinite(inner) & np.isfinite(outer), np.clip(outer - inner, 0.0, None), 0.0)
        mine = deep[at]
        ease = np.clip((armpit - now[:, 2]) / over, 0.0, 1.0)
        face = inner[at] + np.where(sleeve, 0.0, (1 - share) * mine)  # where the trunk's side is brought to
        deeper = trunk & (mine > 0) & (out > face)
        step = np.where(deeper, np.minimum(out - np.where(deeper, face, 0.0), most_in), 0.0)
        outside = np.full(size, -np.inf)
        np.maximum.at(outside, (at[0][sleeve], at[1][sleeve]), out[sleeve])
        thick = np.clip(maximum_filter(outside, 3) - inner, 0.0, None)  # a sleeve keeps three quarters of its thickness (a Dwarf's cuff)
        wide = sleeve & (mine > 0) & (out < outer[at] - share * mine)  # its inner side only
        step = np.where(wide, -np.minimum(np.where(wide, outer[at], 0.0) - share * mine - out, np.minimum(most_out, np.where(wide, thick[at], 0.0) / 4)), step)
        now[:, 0] -= sign * ease * step
        moved |= ease * np.abs(step) > 1e-4
    blend = _armhole(now, faces, on_arm, posed)
    now = evened(now, faces, 3, 0.4, keep=~moved)
    now = evened(now, faces, ARMHOLE[0], ARMHOLE[1], keep=~blend)
    return vertices + np.einsum('nij,nj->ni', back, now - before)


def draped(vertices, faces, frames, bones, matrix, bind, worn, room=DRAPED):
    """An open jacket's fronts laid to the shirt (`worn`'s chest) above the bust, its arms hung down (the body's `bind`
    frames): drawn in to `room[0]` off it, eased in over `room[1]` of the way up from the waist to the armpits."""
    vertices = np.array(vertices, float)
    posed = {**frames, **{name: bind[name] for name in frames if name in bind}}
    now, back = _carry(vertices, frames, bones, matrix, posed)
    v, f = (np.asarray(item) for item in worn['chest'])
    middle = np.asarray(bind['torso_g'], float)[:3, 3]
    top = min(float(np.asarray(bind[side + 'bicep_g'], float)[2, 3]) for side in 'lr')
    up = _smooth(*room[1], (now[:, 2] - middle[2]) / (top - middle[2]))
    arms = arm_share(bones, matrix)
    share = up * _smooth(0.0, 0.05, now[:, 1] - middle[1]) * (1.0 - _smooth(0.1, 0.6, np.maximum(arms['l'], arms['r'])))
    nearest = on_surface(now, v.astype(float), f)
    off = now - nearest
    far = np.linalg.norm(off, axis=1)
    move = -off * (np.clip(far - room[0], 0.0, None) / np.maximum(far, 1e-9) * share)[:, None]
    move = _shared(move, faces, 3)
    return vertices + np.einsum('nij,nj->ni', back, move)


def apron_of(pack, body, number, bind):
    """The points of the outfit's apron (the skin of its belt part) in the body's `bind` frames, its faces' middles among them; None without one."""
    path = Path(pack) / (registry.model_name(body, 'belt', number) + '.mdl')
    if not path.is_file() or not publish.is_ascii_model(path.read_bytes()):
        return None
    skins = re.findall(r'^node skin .*?^endnode', path.read_text(encoding='cp1252'), flags=re.M | re.S)
    meshes = [mesh for text in skins for mesh in publish.ascii_meshes(text)]
    if not meshes:
        return None
    belt = np.asarray(bind['belt_g'], float)
    points = np.concatenate([np.concatenate([mesh['position'], mesh['position'][mesh['faces']].mean(axis=1)]) for mesh in meshes])
    points = points @ belt[:3, :3].T + belt[:3, 3]
    return np.unique(np.round(points, 4), axis=0)


def shirt_clear(vertices, faces, frames, bones, matrix, posed, worn, sleeves=(0.6, 1.0), clear=SHIRT_CLEAR):
    """The jacket's trunk set `clear[0]` out of the shirt (`worn`'s chest) in the `posed` frames, wherever it lies in
    it or nearer, along the shirt's own normals and evened over `clear[2]` rounds, no point within `clear[1]` of it left
    out, but for its collar and, over the share on an arm `sleeves` gives, its sleeves; and only off what of the shirt
    faces out of the trunk (from its middle line, below the shoulders), never its ends turned in. Carried back to rest through each point's blended bones."""
    vertices, faces = np.array(vertices, float), np.asarray(faces, int)
    posed = {**frames, **posed}
    now, back = _carry(vertices, frames, bones, matrix, posed)
    v, f = np.asarray(worn['chest'][0], float), np.asarray(worn['chest'][1], int)
    normals = export.vertex_normals(v, f)
    if np.einsum('ij,ij->i', normals, v - v.mean(axis=0)).mean() < 0:
        normals = -normals
    nearest = on_surface(now, v, f)
    far, which = scipy.spatial.cKDTree(v).query(nearest, k=6)
    way = _unit((normals[which] / np.maximum(far, 1e-4)[..., None]).sum(axis=1))
    out = np.einsum('ij,ij->i', now - nearest, way)
    arms = arm_share(bones, matrix)
    on_arm = np.maximum(arms['l'], arms['r'])
    mine = (np.linalg.norm(now - nearest, axis=1) < clear[1]) & ~collared(now, on_arm < 0.5, COLLAR_HELD / 2)
    # only off what of the shirt faces out of the trunk: a tucked shirt ends at the waist in a face turned down and
    # in, hidden in the trousers, and a point of the jacket's back nearest that was set "out" of it 4 cm into the
    # small of the back, a ledge across a smooth jacket (the blazer over the dress shirt, pfh0, 2026-12-17)
    middle = np.asarray(posed['torso_g'], float)[:3, 3]
    shoulders = min(float(np.asarray(posed[side + 'bicep_g'], float)[2, 3]) for side in 'lr' if side + 'bicep_g' in posed) if 'lbicep_g' in posed or 'rbicep_g' in posed else np.inf
    axis = np.column_stack([np.full(len(now), middle[0]), np.full(len(now), middle[1]), np.minimum(now[:, 2], shoulders - 0.10)])
    mine &= np.einsum('ij,ij->i', way, _unit(now - axis)) > 0.0
    short = np.where(mine, np.clip(clear[0] - out, 0.0, 0.04), 0.0) * (1.0 - _smooth(*sleeves, on_arm))
    first = short[:, None] * way
    move = first
    for _ in range(clear[2]):
        move = _shared(move, faces, 1)
        less = np.linalg.norm(move, axis=1) < short  # evened, no point keeps less than it needs
        move[less] = first[less]
    return vertices + _carried(back, move)


def _outward(points, bind, hem):
    """(from, way, far): each point's place on the trunk's upright middle between the `hem` and the armpits, the
    direction from there to it and how far it lies."""
    low = min(hem, float(np.asarray(bind['torso_g'], float)[2, 3]))
    top = max(low, min(float(np.asarray(bind[side + 'bicep_g'], float)[2, 3]) for side in 'lr') - robe.ARMPIT)
    start = np.array(points, float)
    start[:, :2] = np.asarray(bind['torso_g'], float)[:2, 3]
    start[:, 2] = np.clip(start[:, 2], low, top)
    way = points - start
    far = np.linalg.norm(way, axis=1)
    return start, way / np.maximum(far, 1e-9)[:, None], far


def apron_clear(vertices, faces, frames, bones, matrix, bind, apron, clear=APRON_CLEAR):
    """(vertices, count): the jacket's trunk, its arms hung down (the body's `bind` frames), set out from the trunk's middle past the `apron` (`apron_of`) wherever it passes near; carried back to rest through each
    point's blended bones."""
    vertices = np.array(vertices, float)
    posed = {**frames, **{name: bind[name] for name in frames if name in bind}}
    rest, back = _carry(vertices, frames, bones, matrix, posed)
    arms = arm_share(bones, matrix)
    trunk = np.maximum(arms['l'], arms['r']) < 0.9
    gap, near, most, passes = clear
    hem = float(rest[:, 2].min())
    apron = apron[apron[:, 2] > hem - near]
    start, way, reach = _outward(apron, bind, hem)
    ball = 0.15  # metres: how near two directions lie is read on a tube of this radius round the trunk's middle
    tree = scipy.spatial.cKDTree(start + ball * way)
    count = 0
    for _ in range(passes):
        now = robe.deform(vertices, bones, matrix, frames, posed)
        start, way, far = _outward(now, bind, hem)
        # not the hem's turned-in underside, shut across under the trunk
        mine = np.flatnonzero(trunk & ~collared(now, trunk, COLLAR_HELD / 2) & (np.abs(export.vertex_normals(now, faces)[:, 2]) < 0.8))
        # on the tube things lie nearer than they do: `near` shrinks with the point's distance
        found = tree.query_ball_point(start[mine] + ball * way[mine], near * np.minimum(1.0, ball / np.maximum(far[mine], 1e-9)))
        short = np.zeros(len(now))
        short[mine] = [max(0.0, reach[k].max() + gap - far[i]) if k else 0.0 for i, k in zip(mine, found)]
        if not (short > 1e-4).any():
            break
        count += int((short > 1e-4).sum())
        move = robe.spread(way * np.minimum(short, most)[:, None], faces)
        vertices = vertices + np.einsum('nij,nj->ni', back, move)
    return vertices, count


def sides_in(vertices, faces, frames, parts, on_arm, room=SIDE_ROOM):
    """The trunk's sides below the armpits drawn in to `room[0]` outside the reach of the outfit's chest and pelvis
    (`parts`, in the rest `frames`) round the upright line through the torso, direction by direction and per height,
    eased in over `room[1]` below the armpits and from the side's middle to `room[2]` of the way round; front and back
    are left as they hang (the apron's bib lies under them)."""
    from scipy.ndimage import maximum_filter
    vertices = np.array(vertices, float)
    torso = np.asarray(frames['torso_g'], float)[:3, 3]
    reach, bottom = robe.round_outside(parts, [name for name in ('chest', 'pelvis') if name in parts], torso)
    reach = maximum_filter(reach, size=(11, 5), mode='wrap')  # 5 degrees and 1 cm each way: sampled faces leave gaps
    top = min(float(np.asarray(frames[side + 'bicep_g'])[2, 3]) for side in 'lr') - robe.ARMPIT
    rel = vertices[:, :2] - torso[:2]
    radius = np.linalg.norm(rel, axis=1)
    angle = np.arctan2(rel[:, 1], rel[:, 0])
    turn = ((angle + np.pi) / robe.ROUND_STEP[0]).astype(int).clip(0, reach.shape[0] - 1)
    level = ((vertices[:, 2] - bottom) / robe.ROUND_STEP[1]).astype(int)
    there = np.zeros(len(vertices))
    within = (level >= 0) & (level < reach.shape[1])
    there[within] = reach[turn[within], level[within]]
    side = np.clip((np.abs(np.cos(angle)) - room[2]) / (1.0 - room[2]), 0.0, 1.0)
    ease = np.clip((top - vertices[:, 2]) / room[1], 0.0, 1.0)
    share = side * ease * (on_arm < 0.3) * (there > 0)
    target = np.where(radius > there + room[0], there + room[0], radius)
    scale = (radius + share * (target - radius)) / np.maximum(radius, 1e-9)
    moved = share * (radius - target) > 1e-6
    vertices[:, :2] = torso[:2] + rel * scale[:, None]
    return evened(vertices, faces, 4, 0.4, keep=~moved | (on_arm >= 0.3)) if moved.any() else vertices


def closed_in(vertices, faces, frames, parts, on_arm, room):
    """The trunk drawn in all round, front and back as well as its sides (`sides_in` leaves those to hang over an
    apron's bib), to `room[0]` outside the outfit's chest and pelvis (`parts`, in the rest `frames`) round the upright
    line through the torso, direction by direction and per height, as cloth hangs: plumb below whatever holds it out
    above, so it falls from the shoulder blades and the bust past the waist and the seat and is laid into neither
    (let in 0.3 m a metre below them, a female Troll's blazer was dented at the waist as she walked; spanned straight
    from the blades to the pelvis' lowest reach, its hem clung to the seat and stood in spikes between the legs:
    pfg2 client, 2026-12-17). Eased in over `room[1]` below the neck; the sleeves are left, and nothing is set out."""
    from scipy.ndimage import maximum_filter
    vertices = np.array(vertices, float)
    torso = np.asarray(frames['torso_g'], float)[:3, 3]
    reach, bottom = robe.round_outside(parts, [name for name in ('chest', 'pelvis') if name in parts], torso)
    # 5 degrees and 1 cm each way: sampled faces leave gaps. Round the angle alone: wrapped along the height too, the
    # pelvis' lowest rows stood in the top ones, and falling plumb from there held the trunk out by the neck to the
    # seat's reach (26 cm where a female Troll's chest reaches 16: review of PR 276, 2026-12-18)
    reach = maximum_filter(reach, size=(11, 5), mode=('wrap', 'nearest'))
    reach = np.maximum.accumulate(reach[:, ::-1], axis=1)[:, ::-1]  # plumb below what stands out above
    top = float(np.asarray(frames['neck_g'], float)[2, 3]) if 'neck_g' in frames else bottom + reach.shape[1] * robe.ROUND_STEP[1]
    rel = vertices[:, :2] - torso[:2]
    radius = np.linalg.norm(rel, axis=1)
    turn = ((np.arctan2(rel[:, 1], rel[:, 0]) + np.pi) / robe.ROUND_STEP[0]).astype(int).clip(0, reach.shape[0] - 1)
    level = ((vertices[:, 2] - bottom) / robe.ROUND_STEP[1]).astype(int)
    there = np.zeros(len(vertices))
    within = (level >= 0) & (level < reach.shape[1])
    there[within] = reach[turn[within], level[within]]
    share = np.clip((top - vertices[:, 2]) / room[1], 0.0, 1.0) * (on_arm < 0.3) * (there > 0)
    target = np.where(radius > there + room[0], there + room[0], radius)
    scale = (radius + share * (target - radius)) / np.maximum(radius, 1e-9)
    moved = share * (radius - target) > 1e-6
    vertices[:, :2] = torso[:2] + rel * scale[:, None]
    return evened(vertices, faces, 4, 0.4, keep=~moved | (on_arm >= 0.3)) if moved.any() else vertices


def unstrayed(vertices, frames, bones, matrix, far=STRAY):
    """(matrix, count): each point weighted to an arm but `far` upper arms' lengths off that arm's line (shoulder to
    hand) given the weights of the nearest point weighted to no arm."""
    matrix = np.array(matrix, float)
    arms = arm_share(bones, matrix)
    stray = np.zeros(len(vertices), bool)
    for side in 'lr':
        shoulder, elbow, hand = (np.asarray(frames[side + name], float)[:3, 3] for name in ('bicep_g', 'forearm_g', 'hand_g'))
        # off the arm's line run on past the hand: the donor's sleeve ends lie past it until `cuffed` draws them in
        # (pmd2's 48 cm out), and they are still in the sleeve
        line = hand - shoulder
        t = np.clip((vertices - shoulder) @ line / float(line @ line), 0.0, None)
        off = np.linalg.norm(vertices - (shoulder + t[:, None] * line), axis=1)
        upper = float(np.linalg.norm(elbow - shoulder))
        stray |= (arms[side] > 0) & (off > far * upper)
        # mostly trunk, partly arm: only by the armhole, on the upper arm. Past the elbow or on the forearm it is a
        # hem point by the cuff (the Dwarves' arms end near the hem), drawn across to the hand as the arm hangs
        lower = matrix[:, [bones.index(side + b) for b in ('forearm_g', 'hand_g') if side + b in bones]].sum(axis=1)
        mixed = (arms[side] > 0) & (arms[side] < 0.5)
        stray |= mixed & ((lower > 0) | (np.linalg.norm(vertices - shoulder, axis=1) > ELBOW_PAST * upper))
    trunk = (arms['l'] == 0) & (arms['r'] == 0)
    count = int(stray.sum())
    if stray.any() and trunk.any():
        nearest = np.flatnonzero(trunk)[scipy.spatial.cKDTree(vertices[trunk]).query(vertices[stray])[1]]
        matrix[stray] = matrix[nearest]
    arms = arm_share(bones, matrix)  # a stray just given the trunk's weights is no sleeve point to copy
    # the other way: a point in a sleeve past the elbow weighted mostly to the trunk stayed by the hip as the arm hung,
    # and the sleeve's underside was drawn out to it (pmd2, pfd2, 2026-12-08): it takes its nearest sleeve point's
    for side in 'lr':
        shoulder, elbow, hand = (np.asarray(frames[side + name], float)[:3, 3] for name in ('bicep_g', 'forearm_g', 'hand_g'))
        upper, line = float(np.linalg.norm(elbow - shoulder)), hand - shoulder
        t = np.clip((vertices - shoulder) @ line / float(line @ line), 0.0, None)
        off = np.linalg.norm(vertices - (shoulder + t[:, None] * line), axis=1)
        past = (vertices - shoulder) @ ((elbow - shoulder) / upper) > upper
        sleeve = arms[side] >= 0.5
        lost = past & (off < 0.5 * upper) & (arms[side] < 0.5)
        if lost.any() and sleeve.any():
            matrix[lost] = matrix[np.flatnonzero(sleeve)[scipy.spatial.cKDTree(vertices[sleeve]).query(vertices[lost])[1]]]
            count += int(lost.sum())
    return matrix, count


def cuffed(vertices, frames, arms, from_wrist=CUFF[0], end=CUFF[1]):
    """Each sleeve drawn up its forearm so its cuff ends `end` along the forearm from the wrist joint: the donor's
    sleeves reach over the hands, rigid on the forearms, and the hand turned out through them in the client
    (2026-12-08). The sleeve from `from_wrist` before the wrist on is squeezed along the forearm, its turned-in cuff
    with it; a sleeve short of the wrist is drawn down to it from the elbow."""
    vertices = np.array(vertices, float)
    for side in 'lr':
        elbow, wrist = (np.asarray(frames[side + name], float)[:3, 3] for name in ('forearm_g', 'hand_g'))
        axis = seams.unit(wrist - elbow)
        mine = arms[side] > 0.5
        along = (vertices - wrist) @ axis
        reach = float(along[mine].max()) if mine.any() else end
        if abs(reach - end) < 1e-4:
            continue
        # short of it, drawn down along the whole forearm: the Orc's and the Troll's large females' sleeves ended 7 cm
        # up the forearm, and the robe hides the forearm (2026-12-09)
        start = from_wrist if reach > end else float(np.linalg.norm(wrist - elbow))
        moved = mine & (along > -start)
        scale = (end + start) / (reach + start)
        vertices[moved] += np.outer((-start + (along[moved] + start) * scale) - along[moved], axis)
    return vertices


def sleeved(vertices, frames, arms, over=SLEEVED):
    """Each sleeve that runs past its wrist drawn up to it along the arm, shoulder to wrist, the draw spread over
    `over[0]` times what it ran past by, at most `over[1]` of the arm; the points at its end a gap of `over[2]` from
    the rest closed up to them first, the rest read from its last point short of the wrist: read past the wrist
    alone, strays beyond a sleeve that ended short of it were taken for the sleeve, and all of it was drawn up to them."""
    vertices = np.array(vertices, float)
    for side in 'lr':
        shoulder, wrist = (np.asarray(frames[side + name], float)[:3, 3] for name in ('bicep_g', 'hand_g'))
        axis, whole = seams.unit(wrist - shoulder), float(np.linalg.norm(wrist - shoulder))
        along = (vertices - wrist) @ axis
        mine = arms[side] > 0.5
        short = along[mine & (along <= 0)]
        ends = np.sort(np.concatenate([short[short == short.max()][:1] if len(short) else short, along[mine & (along > 0)]]))
        for k in np.flatnonzero(np.diff(ends) > over[2])[::-1]:  # its end left where it was as the sleeve was drawn up
            lost = mine & (along >= ends[k + 1])
            vertices[lost] -= (ends[k + 1] - ends[k]) * axis
        along = (vertices - wrist) @ axis
        reach = float(along[mine].max()) if mine.any() else 0.0
        if reach <= 1e-4:
            continue
        start = min(over[0] * reach, over[1] * whole)
        moved = mine & (along > -start)
        vertices[moved] += np.outer((along[moved] + start) * (start / (reach + start) - 1.0), axis)
    return vertices


def wristed(vertices, frames, arms, hands, wrist=WRIST):
    """Each sleeve set round its wrist: its middle brought onto the forearm's line, from `wrist[0]` of the way down it
    to wholly at `wrist[1]`, spread there to stand `wrist[4]` out of the wrist of its hand
    (`hands`: {side: its points}), and its end levelled all round to `wrist[3]` past the joint over the last `wrist[2]`.
    Kept off the hips (`hung`), a Dwarf's cuffs stood outboard and up to 9 cm short on the inner side: the hands hung
    out of their inner edge, and parted from them with the arms up (user, 2026-12-11)."""
    vertices = np.array(vertices, float)
    for side in 'lr':
        elbow, hand = (np.asarray(frames[side + name], float)[:3, 3] for name in ('forearm_g', 'hand_g'))
        axis, whole = seams.unit(hand - elbow), float(np.linalg.norm(hand - elbow))
        across = seams.unit(np.cross(axis, [0.0, 1.0, 0.0]))
        ways = np.array([across, np.cross(axis, across)])
        mine = arms[side] > 0.5
        along = (vertices - elbow) @ axis
        low, end = wrist[0] * whole, whole + wrist[3]
        points = mine & (along > low)
        if not points.any():
            continue
        flat = (vertices - elbow) @ ways.T
        # the middle of the sleeve's extent each way, in rings down it
        steps = np.linspace(low, max(float(along[points].max()), low + 0.02), 12)
        reach, stands = (np.asarray(hands[side], float) - elbow) @ axis, (np.asarray(hands[side], float) - elbow) @ ways.T
        stub = np.abs(reach - whole) < 0.03
        need = wrist[4] + (float(np.linalg.norm(stands[stub], axis=1).max()) if stub.any() else 0.0)
        half, middles = 0.75 * (steps[1] - steps[0]) + 0.01, []
        for at in steps:
            ring = flat[points & (np.abs(along - at) < half)]
            top, low_side = (ring.max(axis=0), ring.min(axis=0)) if len(ring) > 5 else (np.full(2, np.nan),) * 2
            middles.append(np.concatenate([(top + low_side) / 2, np.maximum(1.0, need / np.maximum((top - low_side) / 2, 1e-3))]))
        middles = np.array(middles)
        held = np.isfinite(middles[:, 0])
        smooth = np.column_stack([np.interp(steps, steps[held], middles[held, k]) for k in range(4)])
        smooth[1:-1] = (smooth[:-2] + 2 * smooth[1:-1] + smooth[2:]) / 4
        onto = _smooth(low, wrist[1] * whole, along) * points
        at = np.column_stack([np.interp(along, steps, smooth[:, k]) for k in range(4)])
        onto_wrist = (flat - at[:, :2]) * np.minimum(at[:, 2:], 2.5)
        vertices += (onto[:, None] * (onto_wrist - flat)) @ ways
        # its end levelled: each direction round the wrist drawn to it, the turned-in cuff's middle as they are together
        flat = (vertices - elbow) @ ways.T
        radius, start = np.linalg.norm(flat, axis=1), whole - min(wrist[2], 0.6 * whole)
        low_end = points & (along > start)
        if not low_end.any():
            continue
        turn = np.arctan2(flat[:, 1], flat[:, 0])
        looks = np.linspace(-np.pi, np.pi, 24, endpoint=False)
        shell_points = low_end & (radius > 0.4 * np.median(radius[low_end]))
        reach = np.array([along[shell_points & (np.abs(np.angle(np.exp(1j * (turn - look)))) < 0.3)].max(initial=-np.inf) for look in looks])
        seen = np.isfinite(reach)
        reach = np.interp(looks, looks[seen], reach[seen], period=2 * np.pi)
        reach = (np.roll(reach, 1) + 2 * reach + np.roll(reach, -1)) / 4
        edge = np.interp(turn, looks, reach, period=2 * np.pi)
        inner = _smooth(0.2, 0.6, radius / max(float(np.median(radius[shell_points])), 1e-6))
        edge = edge * inner + reach.mean() * (1 - inner)
        edge = np.maximum(edge, start + 0.02)
        vertices[low_end] += np.outer(((along - start) * ((end - start) / (edge - start) - 1.0))[low_end], axis)
    return vertices


def hand_gap(vertices, frames, arms, hands):
    """The widest gap, in metres, between a sleeve's end and the hand below it in any direction round the wrist (below 0,
    they lap): a hand apart from its sleeve floats, its forearm hidden (`HIDE`)."""
    widest = -np.inf
    for side in 'lr':
        elbow, wrist = (np.asarray(frames[side + name], float)[:3, 3] for name in ('forearm_g', 'hand_g'))
        axis = seams.unit(wrist - elbow)
        across = seams.unit(np.cross(axis, [0.0, 1.0, 0.0]))
        ways = np.array([across, np.cross(axis, across)])
        sleeve, hand = (points - wrist for points in (np.asarray(vertices)[arms[side] > 0.5], np.asarray(hands[side], float)))
        sleeve = sleeve[(sleeve @ axis > -0.25) & (np.linalg.norm(sleeve @ ways.T, axis=1) > 0.005)]
        turn = [np.arctan2(*(points @ ways.T).T[::-1]) for points in (sleeve, hand)]
        for look in np.linspace(-np.pi, np.pi, 12, endpoint=False):
            near = [np.abs(np.angle(np.exp(1j * (t - look)))) < 0.6 for t in turn]
            if near[1].any():
                end = (sleeve[near[0]] @ axis).max() if near[0].any() else -0.25
                widest = max(widest, float((hand[near[1]] @ axis).min() - end))
    return widest


def hand_failures(gap):
    """Why a jacket whose sleeves' ends stand `gap` metres off its hands (`hand_gap`, rounded; None where no hand was
    found below a sleeve) fails its gates: nothing measured is no pass."""
    if gap is None:
        return ['no hand was found below a sleeve to measure its gap from']
    return [f'a hand stands {gap} m apart from its sleeve'] if gap > 0 else []


def elbow_evened(vertices, faces, frames, arms, even=SLEEVE_EVEN):
    """Each sleeve evened, `even[0]` rounds at `even[1]`, from `even[2]` of the arm to `even[3]`: the donor's upper sleeve
    laps over its lower one at the elbow, a ledge round the arm. Its cuff and shoulder are left as they are."""
    held = np.ones(len(vertices), bool)
    for side in 'lr':
        shoulder, wrist = (np.asarray(frames[side + name], float)[:3, 3] for name in ('bicep_g', 'hand_g'))
        along = (vertices - shoulder) @ (wrist - shoulder) / float((wrist - shoulder) @ (wrist - shoulder))
        held &= ~((arms[side] > 0.5) & (along > even[2]) & (along < even[3]))
    return evened(vertices, faces, even[0], even[1], keep=held)


def elbowed(vertices, frames, bones, matrix, over=ELBOW):
    """`matrix` with each point's weight on an arm shared between the upper arm and the forearm by where along the arm it
    lies, turning from one to the other over `over` of the shorter of the two either side of the elbow."""
    matrix = np.array(matrix, float)
    for side in 'lr':
        shoulder, elbow, wrist = (np.asarray(frames[side + name], float)[:3, 3] for name in ('bicep_g', 'forearm_g', 'hand_g'))
        upper, lower = bones.index(side + 'bicep_g'), bones.index(side + 'forearm_g')
        reach = over * min(np.linalg.norm(elbow - shoulder), np.linalg.norm(wrist - elbow))
        axis = seams.unit(wrist - shoulder)
        share = _smooth(-reach, reach, (vertices - elbow) @ axis)
        whole = arm_share(bones, matrix)[side]
        if side + 'hand_g' in bones:
            matrix[:, bones.index(side + 'hand_g')] = 0.0  # its sleeves end at the wrist: the hand bends free below them
        matrix[:, upper], matrix[:, lower] = whole * (1.0 - share), whole * share
    return robe.limited(matrix)


def cut(data, faces, column, region, level):
    """(data, faces): every edge of a `region` face whose ends lie either side of `level` in `data[:, column]` cut
    there, its point's row the ends' rows mixed, and every face with a cut edge split along it (cut on two edges in
    three, on one in two toward its far corner, on three in four), so no edge keeps a point one of its faces lacks."""
    data, faces = np.asarray(data, float), np.asarray(faces, int)
    value = data[:, column]
    ends = faces[region]
    ends = np.unique(np.sort(np.concatenate([ends[:, [0, 1]], ends[:, [1, 2]], ends[:, [2, 0]]]), axis=1), axis=0)
    ends = ends[(value[ends[:, 0]] - level) * (value[ends[:, 1]] - level) < 0]
    if not len(ends):
        return data, faces
    a, b = ends[:, 0], ends[:, 1]
    points = data[a] + ((level - value[a]) / (value[b] - value[a]))[:, None] * (data[b] - data[a])
    points[:, column] = level
    made = {(p, q): len(data) + k for k, (p, q) in enumerate(ends.tolist())}
    data = np.concatenate([data, points])

    def middle(p, q):
        return made.get((p, q) if p < q else (q, p), -1)
    out = []
    for p, q, r in faces.tolist():
        cuts = (middle(p, q), middle(q, r), middle(r, p))
        many = sum(c >= 0 for c in cuts)
        if many == 0:
            out.append((p, q, r))
        elif many == 3:
            pq, qr, rp = cuts
            out += [(p, pq, rp), (pq, q, qr), (rp, qr, r), (pq, qr, rp)]
        elif many == 1:
            while middle(p, q) < 0:
                p, q, r = q, r, p
            m = middle(p, q)
            out += [(p, m, r), (m, q, r)]
        else:
            while middle(q, r) >= 0:  # turned so q-r is the edge left whole: p alone on its side of the level
                p, q, r = q, r, p
            pq, rp = middle(p, q), middle(r, p)
            out.append((p, pq, rp))  # the quad (pq, q, r, rp) beyond split on its shorter diagonal
            if np.linalg.norm(data[pq, :3] - data[r, :3]) <= np.linalg.norm(data[q, :3] - data[rp, :3]):
                out += [(pq, q, r), (pq, r, rp)]
            else:
                out += [(pq, q, rp), (q, r, rp)]
    return data, np.array(out)


def rowed(vertices, faces, frames, matrix, arms, carried, rows=ROWS):
    """(vertices, faces, matrix, arms, seam, carried): the jacket rebuilt in rows that follow its baffles (user, 2026-12-08):
    cut first where its weight turns from trunk to arm (half on an arm: the armhole's `seam`), then the trunk along
    `rows` levels a body baffle and each sleeve along as many a sleeve baffle, so every stitch line and crest is an
    edge and the rings come out clean and even. Each new point's weights, and `carried`, are its edge's ends' mixed."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    on_arm = np.maximum(arms['l'], arms['r'])
    z = vertices[:, 2]
    body = (z - z.min()) / BAFFLE[0]
    sleeve = np.zeros(len(vertices))
    for side, other in (('l', 'r'), ('r', 'l')):
        shoulder, hand = np.asarray(frames[side + 'bicep_g'])[:3, 3], np.asarray(frames[side + 'hand_g'])[:3, 3]
        sleeve = np.where(arms[side] >= arms[other], ((vertices - shoulder) @ seams.unit(hand - shoulder)) / BAFFLE[1], sleeve)
    width = matrix.shape[1]
    data = np.column_stack([vertices, matrix, arms['l'], arms['r'], on_arm - 0.5, body, sleeve, np.asarray(carried, float)])
    turn, rise, along = 3 + width + 2, 3 + width + 3, 3 + width + 4
    data, faces = cut(data, faces, turn, np.ones(len(faces), bool), 0.0)
    for column, arm in ((rise, False), (along, True)):
        region = (data[faces, turn].mean(axis=1) > 0) == arm
        span = data[np.unique(faces[region]), column]
        for k in range(int(np.ceil(span.min() * rows)), int(np.floor(span.max() * rows)) + 1):
            data, faces = cut(data, faces, column, region, k / rows)
            region = (data[faces, turn].mean(axis=1) > 0) == arm
    keep = np.unique(faces)
    index = np.full(len(data), -1)
    index[keep] = np.arange(len(keep))
    data, faces = data[keep], index[faces]
    matrix = robe.limited(data[:, 3:3 + width])
    return (data[:, :3], faces, matrix, {'l': data[:, 3 + width], 'r': data[:, 3 + width + 1]},
            np.abs(data[:, turn]) < 1e-9, data[:, -1])


def on_surface(points, vertices, faces, near=12):
    """Each of `points` moved to the closest point of the surface (`vertices`, `faces`), sought on the `near` faces
    whose middles lie nearest it."""
    points, vertices, faces = np.asarray(points, float), np.asarray(vertices, float), np.asarray(faces, int)
    near = min(near, len(faces))
    which = scipy.spatial.cKDTree(vertices[faces].mean(axis=1)).query(points, k=near)[1].reshape(len(points), near)
    a, b, c = (vertices[faces[which, k]] for k in range(3))  # (P, near, 3) each
    p = points[:, None, :]
    normal = np.cross(b - a, c - a)
    normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-12)
    flat = p - np.einsum('pki,pki->pk', p - a, normal)[..., None] * normal

    def inside(u, v, w):
        return np.einsum('pki,pki->pk', np.cross(v - u, flat - u), normal) >= 0
    within = inside(a, b, c) & inside(b, c, a) & inside(c, a, b)

    def along(u, v):
        t = np.clip(np.einsum('pki,pki->pk', p - u, v - u) / np.maximum(np.einsum('pki,pki->pk', v - u, v - u), 1e-12), 0, 1)
        return u + t[..., None] * (v - u)
    candidates = np.stack([np.where(within[..., None], flat, along(a, b)), along(b, c), along(c, a)], axis=2)  # (P, near, 3, 3)
    candidates = candidates.reshape(len(points), near * 3, 3)
    best = np.linalg.norm(candidates - p, axis=2).argmin(axis=1)
    return candidates[np.arange(len(points)), best]


def levelled(vertices, faces, torso, on_arm, ease=HEM_EASE):
    """The jacket's hem run straight round: direction by direction round the trunk its lowest point set at the hem's
    median height and the trunk eased to it over `ease` metres above."""
    vertices = np.array(vertices, float)
    rel = vertices - torso
    which = (((np.arctan2(rel[:, 1], rel[:, 0]) + np.pi) / (2 * np.pi) * HEM_BINS).astype(int)) % HEM_BINS
    trunk = on_arm < 0.3
    lowest = np.full(HEM_BINS, np.inf)
    np.minimum.at(lowest, which[trunk], vertices[trunk, 2])
    found = np.isfinite(lowest)
    lowest = np.where(found, lowest, np.median(lowest[found]))
    level = float(np.median(lowest[found]))
    low = lowest[which]
    top = max(level, float(lowest.max())) + ease
    eased = trunk & (vertices[:, 2] < top)
    z = vertices[eased, 2]
    vertices[eased, 2] = top - (top - z) * (top - level) / (top - low[eased])
    return evened(vertices, faces, 2, 0.3, keep=~eased)


def collar_mark(vertices, trunk):
    """How far each point lies down from the top of the collar of the `trunk`, or out from its rim: the Dwarves' shoulders
    reach as high as the collar, and its knit ran down over them (2026-12-11)."""
    z = vertices[:, 2]
    top = vertices[trunk & (z > z[trunk].max() - COLLAR_TOP)]
    middle = (top[:, :2].min(axis=0) + top[:, :2].max(axis=0)) / 2
    out = np.linalg.norm(vertices[:, :2] - middle, axis=1)
    return np.maximum(z[trunk].max() - z, out - float(np.linalg.norm(top[:, :2] - middle, axis=1).max()))


def marks_of(vertices, frames, arms):
    """What puffing and painting read per point: where round the body's baffles and down each sleeve's, how far from
    the collar's top, the hem and each cuff, and how much of it is sleeve."""
    z = vertices[:, 2]
    on_arm = np.maximum(arms['l'], arms['r'])
    marks = {'arm': np.clip((on_arm - 0.3) / 0.4, 0.0, 1.0), 'body': (z - z.min()) / BAFFLE[0], 'sleeve': np.zeros(len(vertices)),
             'collar': z.max() - z, 'hem': z - z.min(), 'cuff': np.full(len(vertices), np.inf),
             'torso': np.asarray(frames['torso_g'], float)[:3, 3]}
    # the hem is not level (it falls lower behind): each point's height above the hem in its own direction round the trunk
    rel = vertices - marks['torso']
    which = (((np.arctan2(rel[:, 1], rel[:, 0]) + np.pi) / (2 * np.pi) * HEM_BINS).astype(int)) % HEM_BINS
    trunk = on_arm < 0.3
    marks['collar'] = collar_mark(vertices, trunk)
    lowest = np.full(HEM_BINS, np.inf)
    np.minimum.at(lowest, which[trunk], z[trunk])
    lowest = np.where(np.isfinite(lowest), lowest, z.min())
    lowest = np.minimum.reduce([lowest, np.roll(lowest, 1), np.roll(lowest, -1)])
    marks['hem'] = np.where(trunk, z - lowest[which], z - z.min())
    for side in 'lr':
        shoulder, hand = np.asarray(frames[side + 'bicep_g'])[:3, 3], np.asarray(frames[side + 'hand_g'])[:3, 3]
        axis = seams.unit(hand - shoulder)
        mine = arms[side] > 0.5
        marks['sleeve'] = np.where(mine, ((vertices - shoulder) @ axis) / BAFFLE[1], marks['sleeve'])
        cuff = float(((vertices[mine] - shoulder) @ axis).max()) if mine.any() else 0.0
        marks['cuff'] = np.where(mine, cuff - (vertices - shoulder) @ axis, marks['cuff'])
    return marks


def _rows(s):
    """0 at a stitch line, 1 at a baffle's middle: the rounded rise of a puffed channel."""
    return np.sin(np.pi * np.mod(s, 1.0)) ** 0.6


def puffed(vertices, faces, marks, by=PUFF):
    """The jacket stood out along its normals by `by`, in baffles (`_rows`), held close (`SNUG`) at the collar's top,
    the hem and the cuffs, and evened (`SETTLE`)."""
    normals = export.vertex_normals(vertices, faces)
    if (np.einsum('ij,ij->i', normals, vertices - vertices.mean(axis=0)) < 0).mean() > 0.5:
        normals = -normals
    arm = marks['arm']
    puff = by[0] + by[1] * ((1 - arm) * _rows(marks['body']) + arm * _rows(marks['sleeve'])) * (1 - marks.get('seam', 0))
    for key, (edge, over, least) in zip(('collar', 'hem', 'cuff', 'edge'), SNUG):
        if key in marks:
            puff *= np.clip((marks[key] - edge) / over, least, 1.0)
    return evened(vertices + puff[:, None] * normals, faces, *SETTLE)


def collar_flat(vertices, trunk, flat=COLLAR_FLAT):
    """The trunk's stand collar laid down: what stands within `flat[0]` of its top rim's reach round the neck keeps
    `flat[1]` of its height over where it leaves the shoulders, so a shirt's collar shows over it as over a suit
    jacket's. (vertices, metres its top came down)."""
    vertices = np.array(vertices, float)
    z = vertices[:, 2]
    top = float(z[trunk].max())
    rim = vertices[trunk & (z > top - COLLAR_TOP)]
    middle = (rim[:, :2].min(axis=0) + rim[:, :2].max(axis=0)) / 2
    reach = float(np.linalg.norm(rim[:, :2] - middle, axis=1).max()) + flat[0]
    out = np.linalg.norm(vertices[:, :2] - middle, axis=1)
    # where it leaves the shoulders: the lowest of what stands inside the rim's reach, direction by direction round the neck
    bins = 24
    which = ((np.arctan2(vertices[:, 1] - middle[1], vertices[:, 0] - middle[0]) + np.pi) / (2 * np.pi) * bins).astype(int) % bins
    standing = trunk & (out < reach) & (z > top - 0.12)
    base = np.full(bins, np.inf)
    np.minimum.at(base, which[standing], z[standing])
    found = np.isfinite(base)
    base = np.where(found, base, np.median(base[found]) if found.any() else top)
    for _ in range(2):
        base = (np.roll(base, 1) + 2 * base + np.roll(base, -1)) / 4
    low = base[which]
    moved = standing & (z > low)
    vertices[moved, 2] = low[moved] + (z[moved] - low[moved]) * flat[1]
    return vertices, top - float(vertices[trunk, 2].max())


def opened_front(vertices, faces, torso, on_arm, opening=OPEN):
    """(vertices, faces, kept, edge): the jacket with its front cut away in a V, `opening` (`OPEN`) from the middle at the
    collar's top and at the hem, the vertices no face uses dropped; `kept` the old index of each vertex left, `edge`
    the fronts' edges' vertices, those on rims the cut made. A point both fronts still share (the V's tip at the collar
    on a coarse surface) is split, one for each, and each edge point set on its own front's side of the V by the faces
    it bounds: drawn to one side, the other front's faces spanned the opening (pfh2, 2026-12-08)."""
    centre = vertices[faces].mean(axis=1)
    z = vertices[:, 2]
    share = np.clip((z.max() - centre[:, 2]) / max(float(np.ptp(z)), 1e-9), 0.0, 1.0)
    half = opening[0] + (opening[1] - opening[0]) * share
    cut = (centre[:, 1] > torso[1]) & (np.abs(centre[:, 0] - torso[0]) < half) & (on_arm[faces].mean(axis=1) < 0.3)
    before = {tuple(e) for e in np.sort(rims(faces), axis=1).tolist()}
    faces = faces[~cut].copy()
    made = np.unique(np.array([e for e in np.sort(rims(faces), axis=1).tolist() if tuple(e) not in before], int).reshape(-1, 2))
    sides = np.sign(vertices[faces].mean(axis=1)[:, 0] - torso[0])
    kept, edge = list(range(len(vertices))), set(made.tolist())
    for point in made.tolist():
        around = np.flatnonzero((faces == point).any(axis=1))
        if (sides[around] > 0).any() and (sides[around] < 0).any():
            twin = len(kept)
            kept.append(point)
            edge.add(twin)
            for face in around[sides[around] < 0]:
                faces[face][faces[face] == point] = twin
    kept = np.array(kept)
    vertices = vertices[kept].copy()
    flag = np.zeros(len(vertices), bool)
    flag[list(edge)] = True
    used = np.unique(faces)
    index = np.full(len(vertices), -1)
    index[used] = np.arange(len(used))
    vertices, faces, kept, flag = vertices[used], index[faces], kept[used], flag[used]
    # each front's edge drawn straight: its points set on the V, on the side of the faces they bound
    edge = np.flatnonzero(flag)
    middles = np.zeros(len(vertices))
    np.add.at(middles, faces.ravel(), np.repeat(vertices[faces].mean(axis=1)[:, 0], 3))
    side = np.sign(middles[edge] / np.maximum(np.bincount(faces.ravel(), minlength=len(vertices))[edge], 1) - torso[0])
    share = np.clip((z.max() - vertices[edge, 2]) / max(float(np.ptp(z)), 1e-9), 0.0, 1.0)
    vertices[edge, 0] = torso[0] + side * (opening[0] + (opening[1] - opening[0]) * share)
    return vertices, faces, kept, flag


def rim_evened(vertices, faces, edge, rounds=RIM_EVEN):
    """The fronts' edges (`_front_rim`) evened along themselves, their ends held."""
    vertices = np.array(vertices, float)
    on = np.zeros(len(vertices), bool)
    on[_front_rim(faces, edge)] = True
    links = rims(faces)
    links = links[on[links].all(axis=1)]
    many = np.bincount(links.ravel(), minlength=len(vertices))
    for _ in range(rounds):
        total = np.zeros_like(vertices)
        np.add.at(total, links[:, 0], vertices[links[:, 1]])
        np.add.at(total, links[:, 1], vertices[links[:, 0]])
        vertices[many == 2] = (vertices[many == 2] + total[many == 2] / 2) / 2
    return vertices


def _front_rim(faces, edge):
    """The vertices on the fronts' edges: rim vertices `edge` marks (`opened_front`'s, carried through `rowed`)."""
    rim = np.unique(rims(faces))
    return rim[np.asarray(edge, float)[rim] > 1 - 1e-6]


def rims(faces):
    """The edges (a, b) only one face has, in that face's order."""
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    keys, back, counts = np.unique(np.sort(edges, axis=1), axis=0, return_inverse=True, return_counts=True)
    return edges[counts[back.ravel()] == 1]


def hem_turned(vertices, faces, torso, on_arm, matrix, edge, turned=HEM_TURNED):
    """(vertices, faces, matrix, edge): an open jacket's fronts turned in at the hem at most `turned[0]` + `turned[1]`, each
    point moved taking its wall's weights, the faces past `turned[2]` dropped and the points turned
    in no longer on a front's `edge` (kept, one bounded two rims as its lining joined it, pfe2): the donor's hem is shut across with a floor, whose
    cut ends stood out past the fronts' corners as spikes (pfg2, 2026-12-11)."""
    vertices = np.array(vertices, float)
    low = (vertices[:, 2] < vertices[:, 2].min() + 3 * LINED_ENDS) & (on_arm < 0.3) & (vertices[:, 1] > torso[1])
    here = np.flatnonzero(low)
    around = scipy.spatial.cKDTree(vertices[here][:, :1]).query_ball_point(vertices[here][:, :1], 0.02)
    inset = np.zeros(len(vertices))
    walls = [vertices[here[k]] for k in around]
    inset[here] = [near[near[:, 2] < near[:, 2].min() + LINED_ENDS, 1].max() for near in walls] - vertices[here, 1]
    down = _unit(np.cross(vertices[faces[:, 1]] - vertices[faces[:, 0]], vertices[faces[:, 2]] - vertices[faces[:, 0]]))[:, 2] < -0.7
    floor = low & np.isin(np.arange(len(vertices)), faces[down]) & (vertices[:, 2] < vertices[:, 2].min() + 2 * LINED_ENDS)
    deep = low[faces].any(axis=1) & down & ((inset[faces].max(axis=1) > turned[2]) | ~low[faces].all(axis=1)) \
        & (vertices[faces].mean(axis=1)[:, 2] < vertices[:, 2].min() + LINED_ENDS)
    far = floor & (inset > turned[0])
    vertices[far, 1] += (inset[far] - turned[0]) - turned[1] * (1.0 - np.exp(-(inset[far] - turned[0]) / turned[1]))
    wall = np.flatnonzero(low & ~far & (inset < turned[0]))
    matrix = np.array(matrix, float)
    if far.any() and len(wall):
        matrix[far] = matrix[wall[scipy.spatial.cKDTree(vertices[wall]).query(vertices[far])[1]]]
    edge = np.where(far, 0.0, edge)  # no longer a front's edge: its lining is not joined there
    return vertices, faces[~deep], matrix, edge


def lined_front(vertices, faces, torso, on_arm, marked, gap=shell.GAP):
    """(vertices, faces, lining, source): an open jacket with its front panels lined `gap` inside, as `shell.lined`
    lines a whole robe, and the lining joined to the shell along each front's edge; the back and sleeves, unseen
    inside, are left unlined (`robe.BUDGET`). `lining` flags the vertices added, `source` the shell vertex each copies
    (its weights); `marked` flags the fronts' edges (`_front_rim`)."""
    centre = vertices[faces].mean(axis=1)
    up = np.abs(_unit(np.cross(vertices[faces[:, 1]] - vertices[faces[:, 0]], vertices[faces[:, 2]] - vertices[faces[:, 0]]))[:, 2])
    # the fronts, but for the level faces by the hem, its turned-in underside (`ends`, `LINED_ENDS`): lined, it folded
    # out at the corners (2026-12-08). The collar's top, left unlined with it then, is lined again
    z = vertices[:, 2]
    ends = centre[:, 2] < z.min() + LINED_ENDS
    # and the yoke behind, seen inside over the shirt's collar
    front = ((centre[:, 1] > torso[1]) | (collar_mark(vertices, on_arm < 0.3)[faces].mean(axis=1) < YOKE)) \
        & (on_arm[faces].mean(axis=1) < 0.3) & ((up < 0.5) | ~ends)
    used = np.unique(faces[front])
    copy = np.full(len(vertices), -1)
    copy[used] = len(vertices) + np.arange(len(used))
    normals = export.vertex_normals(vertices, faces)
    inside = vertices[used] - gap * normals[used]
    lining = copy[faces[front]][:, ::-1]
    edge = rims(faces)
    fronts = np.zeros(len(vertices), bool)
    fronts[_front_rim(faces, marked)] = True
    edge = edge[(copy[edge] >= 0).all(axis=1) & fronts[edge].all(axis=1)]  # the fronts' edges
    a, b = edge[:, 0], edge[:, 1]
    band = np.concatenate([np.stack([b, a, copy[a]], axis=1), np.stack([b, copy[a], copy[b]], axis=1)])
    source = np.concatenate([np.arange(len(vertices)), used])
    flags = np.concatenate([np.zeros(len(vertices), bool), np.ones(len(used), bool)])
    return np.concatenate([vertices, inside]), np.concatenate([faces, lining, band]), flags, source


def front_finished(vertices, faces, torso, on_arm, matrix, edge, marks, *, track_lining=False):
    """(vertices, faces, matrix, marks): an open jacket's fronts finished: the hem turned in (`hem_turned`), the fronts'
    edges evened (`rim_evened`), `marks['edge']` read again from those edges, and the fronts lined (`lined_front`,
    `marks['lining']`); `edge` flags the fronts' edges, `marks` per point."""
    vertices, faces, matrix, edge = hem_turned(vertices, faces, torso, on_arm, matrix, edge)
    used = np.unique(faces)
    index = np.full(len(vertices), -1)
    index[used] = np.arange(len(used))
    marks = {key: (value[used] if np.ndim(value) == 1 and len(value) == len(vertices) else value) for key, value in marks.items()}
    vertices, faces, matrix, on_arm, edge = vertices[used], index[faces], matrix[used], on_arm[used], edge[used]
    vertices = rim_evened(vertices, faces, edge)
    # read again from the fronts' edges as they are now: read before the hem was turned in, its floor's cut ends
    # still counted as edge, and the zip (`zip_line`) ran on along the hem's underside at each front's corner
    marks['edge'] = scipy.spatial.cKDTree(vertices[_front_rim(faces, edge)]).query(vertices)[0]
    vertices, faces, lining, source = lined_front(vertices, faces, torso, on_arm, edge)
    matrix = matrix[source]
    marks = {key: (value[source] if np.ndim(value) == 1 and len(value) == len(source) - lining.sum() else value) for key, value in marks.items()}
    marks['lining'] = lining
    if track_lining:
        marks['backing'] = source
    return vertices, faces, matrix, marks


def loops(faces):
    """The open rims of `faces` as loops, each its points in order, each edge as its one face holds it. Rims that meet
    at a point each come out a loop of their own, the point in both: walked by each point's one next point, the
    second rim there was lost and the first cut short."""
    following = {}
    for a, b in rims(np.asarray(faces, int)):
        following.setdefault(int(a), []).append(int(b))
    out = []
    for start in list(following):
        while following[start]:
            path, place = [start], {start: 0}
            while following.get(path[-1]):
                point = following[path[-1]].pop(0)
                if point in place:  # round to a point it passed: that loop is whole, and the walk goes on from there
                    out.append(path[place[point]:])
                    for passed in path[place[point] + 1:]:
                        del place[passed]
                    del path[place[point] + 1:]
                else:
                    place[point] = len(path)
                    path.append(point)
            if len(path) > 1:  # a rim that does not close (an edge two faces hold the same way round)
                out.append(path)
    return out


def _band(inner, outer):
    """The faces joining loop `inner`, as faces beside it hold it, to `outer`, as many points round."""
    count, out = len(inner), []
    for k in range(count):
        a, b, c, d = inner[k], inner[(k + 1) % count], outer[k], outer[(k + 1) % count]
        out += [(b, a, c), (b, c, d)]
    return out


def stood(frames, body, body_pack, folders, at=STOOD):
    """(rest, posed): `frames` with the arms as a robe on `body` holds them `at` (clip, share of it) against its trunk,
    the shoulder helpers at the joints unturned, as the game draws a worn robe's nodes under the torso; and the same
    with the helpers as the robe overlays of its animation chain (`robe.animated`, the base game's animations in
    `folders`) turn them then, half their arms' swing (`robe.helper_rows`), for `unposed`."""
    from tools.phenomorpher.phenomorpher.engine import native_motion
    nodes, bind, _ = robe.body_rig(body_pack, body)
    plays = robe.animated(body, body_pack, list(folders))
    models, owners = plays['body']
    require(at[0] in owners and at[0] in plays['clips'], f'{body} plays no {at[0]}: the jacket is rested in it (--animations)')
    data = models[owners[at[0]]['owner']]['clips'][at[0]]
    skeleton = robe.robe_nodes({**nodes, **robe.helper_nodes()}, {**frames, **robe.helper_rest(frames)}, body)
    posed = native_motion.sample(skeleton, robe.robe_keys(at[0], *plays['clips'][at[0]], body), at[1] * float(data['length']))
    back = np.asarray(bind['torso_g'], float) @ np.linalg.inv(np.asarray(posed['torso_g'], float))
    out = dict(frames)
    for side in 'lr':
        for name in ('bicep_g', 'forearm_g', 'hand_g'):
            if side + name in frames:
                out[side + name] = back @ np.asarray(posed[side + name], float)
    rest = {**out, **robe.helper_rest(out)}
    return rest, {**rest, **{helper: back @ np.asarray(posed[helper], float) for helper in robe.HELPERS}}


def unposed(vertices, bones, matrix, frames, posed):
    """`vertices` carried back through their blended bones from the `posed` frames to the rest `frames`: the shape that
    skinned into `posed` is `vertices` again."""
    vertices = np.asarray(vertices, float)
    carry = np.zeros((len(vertices), 4, 4))
    for column, bone in enumerate(bones):
        carry += matrix[:, column, None, None] * (np.asarray(posed[bone], float) @ np.linalg.inv(np.asarray(frames[bone], float)))
    return np.linalg.solve(carry[:, :3, :3], (vertices - carry[:, :3, 3])[..., None])[..., 0]


def _pieces(faces, count, edged=False):
    """Per face of `faces`, the number of the piece it is in (joined through shared points, or through shared edges
    alone if `edged`), `count` points."""
    import scipy.sparse
    import scipy.sparse.csgraph
    faces = np.asarray(faces, int)
    if not len(faces):
        return np.zeros(0, int)
    rows = np.repeat(np.arange(len(faces)), 3)
    graph = scipy.sparse.coo_matrix((np.ones(len(rows)), (rows, faces.ravel())), shape=(len(faces), count)).tocsr()
    joined = (graph @ graph.T).tocsr()
    if edged:
        joined.data = (joined.data >= 2.0).astype(float)
        joined.eliminate_zeros()
    return scipy.sparse.csgraph.connected_components(joined, directed=False)[1]


def _reach(origins, directions, vertices, faces, nearest=False):
    """Per ray (`origins`, unit `directions`), how far along it the farthest (or `nearest`) face of (`vertices`,
    `faces`) it meets lies; nan where it meets none."""
    origins, directions = np.asarray(origins, float), np.asarray(directions, float)
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    out = np.full(len(origins), np.nan)
    if not len(faces):
        return out
    a, b, c = (vertices[faces[:, k]] for k in range(3))
    ab, ac = b - a, c - a
    cross = np.cross(directions[:, None, :], ac[None, :, :])
    det = np.einsum('fi,rfi->rf', ab, cross)
    ok = np.abs(det) > 1e-12
    inverse = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    to = origins[:, None, :] - a[None, :, :]
    u = np.einsum('rfi,rfi->rf', to, cross) * inverse
    q = np.cross(to, ab[None, :, :])
    v = np.einsum('ri,rfi->rf', directions, q) * inverse
    t = np.einsum('fi,rfi->rf', ac, q) * inverse
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
    far = np.where(hit, t, np.inf).min(axis=1) if nearest else np.where(hit, t, -np.inf).max(axis=1)
    return np.where(np.isfinite(far), far, np.nan)


def sleeve_centred(points, shoulder, elbow, wrist, parts=(), centred=CENTRED, room=TUBE[2]):
    """`points` of a sleeve set round its arm's bones (`shoulder` to `elbow` to `wrist`): each ring along it brought
    onto the arm's line, made as wide every way round as it is in the mean, evened along the arm but for a baffle's rise,
    and stood `room` or more off the arm's own `parts` ((vertices, faces) each) under it; all read over a baffle's
    length (`centred`). Past the middle of the forearm it is left as it is."""
    points = np.asarray(points, float)
    shoulder, elbow, wrist = (np.asarray(joint, float) for joint in (shoulder, elbow, wrist))
    upper, lower = _unit(elbow - shoulder), _unit(wrist - elbow)
    along_upper, along_lower = (points - elbow) @ upper, (points - elbow) @ lower
    turn = _smooth(-centred[0], centred[0], 0.5 * (along_upper + along_lower))
    along = (1.0 - turn) * along_upper + turn * along_lower
    line = elbow + ((1.0 - turn) * along_upper)[:, None] * upper + (turn * along_lower)[:, None] * lower
    way = (1.0 - turn)[:, None] * upper + turn[:, None] * lower
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    across = np.cross(upper, lower)  # the elbow's own axis, square to the arm all along it
    for other in ([0.0, 0.0, 1.0], [1.0, 0.0, 0.0]):
        if np.linalg.norm(across) > 1e-6:
            break
        across = np.cross(upper, other)
    across = _unit(across)
    beside = np.cross(way, across)
    off = points - line
    flat = np.stack([off @ across, np.einsum('ij,ij->i', off, beside)], axis=1)
    kept_along = off - flat[:, :1] * across - flat[:, 1:] * beside
    hold = 1.0 - _smooth(centred[4][0], centred[4][1], along / max(float(np.linalg.norm(wrist - elbow)), 1e-9))
    count = int(centred[3])
    stations = np.arange(float(along.min()), float(along.max()) + centred[2], centred[2])
    spokes = 2.0 * np.pi * np.arange(count) / count
    spokes = np.stack([np.cos(spokes), np.sin(spokes)], axis=1)
    windows = [np.abs(along - station) < centred[1] for station in stations]
    read = np.array([window.sum() >= 2 * count for window in windows])
    if not read.any():
        return points

    def filled(values):  # places with too few points to read take the nearest read ones'
        values = np.array(values, float)
        for column in range(values.shape[1]):
            values[:, column] = np.interp(stations, stations[read], values[read, column])
        return values

    def at(grid, angle):  # a value read per place along the arm and way round it, at each point
        place = np.clip((along - stations[0]) / centred[2], 0.0, len(stations) - 1.0)
        first = np.minimum(place.astype(int), max(len(stations) - 2, 0))
        second = np.minimum(first + 1, len(stations) - 1)
        share = place - first
        round_ = (angle % (2.0 * np.pi)) / (2.0 * np.pi / count) - 0.5
        low = np.floor(round_).astype(int)
        part = round_ - low
        low, high = low % count, (low + 1) % count
        return ((1.0 - share) * ((1.0 - part) * grid[first, low] + part * grid[first, high])
                + share * ((1.0 - part) * grid[second, low] + part * grid[second, high]))

    # each ring's middle: half way between its two sides every way across it, so points crowded on one side do not draw it
    middles = np.zeros((len(stations), 2))
    for index, window in enumerate(windows):
        if read[index]:
            reach = (flat[window] @ spokes.T).max(axis=0)
            middles[index] = np.linalg.lstsq(spokes, 0.5 * (reach - np.roll(reach, count // 2)), rcond=None)[0]
    middles = filled(middles)
    for _ in range(2):
        middles[1:-1] = 0.25 * middles[:-2] + 0.5 * middles[1:-1] + 0.25 * middles[2:]
    place = np.clip((along - stations[0]) / centred[2], 0.0, len(stations) - 1.0)
    full = flat - np.stack([np.interp(place, np.arange(len(stations)), middles[:, k]) for k in range(2)], axis=1)
    wide, angle = np.linalg.norm(full, axis=1), np.arctan2(full[:, 1], full[:, 0])
    sector = np.floor((angle % (2.0 * np.pi)) / (2.0 * np.pi / count)).astype(int) % count
    # round: each way round it as wide as the ring's mean
    shape = np.ones((len(stations), count))
    for index, window in enumerate(windows):
        if read[index]:
            sums = np.bincount(sector[window], wide[window], count)
            some = np.bincount(sector[window], minlength=count)
            if (some > 0).sum() >= 3:  # a way round with no point takes its neighbours'
                found = np.flatnonzero(some > 0)
                mean = np.interp(np.arange(count), found, (sums[found] / some[found]), period=count)
                shape[index] = mean / float(mean.mean())
    shape = np.clip(filled(shape), centred[5][0], centred[5][1])
    wide = wide / at(shape, angle)
    # even along the arm, but for each baffle's own rise
    level = filled(np.array([[wide[window].mean() if read[index] else 0.0] for index, window in enumerate(windows)]))[:, 0]
    for _ in range(2):
        level[1:-1] = 0.25 * level[:-2] + 0.5 * level[1:-1] + 0.25 * level[2:]
    level = np.interp(place, np.arange(len(stations)), level)
    wide = level + np.clip(wide - level, -centred[6], centred[6])
    # and off the arm under it, a whole baffle lifted alike where any of it lay too near
    if len(parts):
        out = np.cos(angle)[:, None] * across + np.sin(angle)[:, None] * beside
        skin = np.full(len(points), -np.inf)
        for first in range(0, len(points), 128):
            some = slice(first, first + 128)
            for part in parts:
                skin[some] = np.fmax(skin[some], _reach((line + kept_along)[some], out[some], *part))
        short = np.clip(np.nan_to_num(skin, nan=-np.inf, neginf=-np.inf) + room - wide, 0.0, None)
        lift = np.zeros((len(stations), count))
        for index, window in enumerate(windows):
            np.maximum.at(lift[index], sector[window], short[window])
        lift = np.maximum(lift, np.maximum(np.roll(lift, 1, axis=1), np.roll(lift, -1, axis=1)))  # read between ways round
        wide = wide + at(lift, angle)
    full = wide[:, None] * np.stack([np.cos(angle), np.sin(angle)], axis=1)
    flat = flat + hold[:, None] * (full - flat)
    return line + flat[:, :1] * across + flat[:, 1:] * beside + kept_along


def cap_directions(way, axis):
    """Unfold backward steps around a sleeve without rotating the rest of the ring."""
    # Irregular donor rims can double back in polar angle. Extruding that order
    # all the way to the pole folds a strip of triangles inside the shoulder.
    turns = np.arctan2(np.cross(way, np.roll(way, -1, axis=0)) @ axis,
                       np.sum(way * np.roll(way, -1, axis=0), axis=1))
    winding = np.sign(turns.sum())
    turns *= winding
    if turns.min() > 1e-7:
        return way
    step = 0.25 * (2 * np.pi / len(way))
    # Unroll three copies so the choice of first vertex cannot bias a fold at
    # the seam. With a minimum angular step removed, the sequence must increase.
    phase = np.r_[0., np.cumsum(np.tile(turns - step, 3))[:-1]]
    lo = np.minimum.accumulate(phase[::-1])[::-1]
    hi = np.maximum.accumulate(phase)
    correction = (0.5 * (lo + hi) - phase).reshape(3, -1)[1]
    angle = correction * winding
    return np.cos(angle)[:, None] * way + np.sin(angle)[:, None] * np.cross(axis, way)


def apart(vertices, faces, frames, bones, matrix, marks, under, rest, panel=PANEL, tube=TUBE, lined=RIM_LINED,
          seam_evened=SEAM_EVENED, armhole_in=ARMHOLE_IN, ball=BALL):
    """(vertices, faces, bones, matrix, marks): the jacket parted at its armholes (user, 2026-12-11: "Separate sleeves").
    The arms raised (conjure2), each upper arm rolls 144 degrees about its own line, and a point weighted part to the
    trunk and part to the arm falls in to a third of its distance off that line: blended over the top third of the
    upper arm, the sleeves came out thin and twisted at the shoulder on every body (pmh0, pfd0, pfg2). Here the jacket
    is skinned into its `rest` frames (`stood`) through its blended bones, then parted along the seam `rowed`
    cut (`marks['seam']`): each sleeve follows its arm alone, as the body's own parts do, and the trunk the torso
    alone; the shoulders' helpers are carried, unweighted.
    The trunk out past each shoulder joint goes to that sleeve (`armhole_in`), so the armhole lies at the shoulder.
    Each sleeve is kept only from its first baffle ring past where it parts, set round its arm's bones from there
    down (`sleeve_centred`), and rebuilt above that (`tube`) as the body's own upper arm is built: rings turning from the sleeve's line to its bone's, ending in a ball centred on
    the shoulder joint (`ball`), which stays where it is however the arm turns. The trunk's armhole is drawn in onto
    that ball and closed behind it by a panel lying `panel[1]` off the shirt's shoulder (`under['chest']`, the body's
    parts in `rest`), and the trunk is lined inside along where it parts (`lined`). New points take their marks from
    the seam's or rim's points; `marks['hidden']` flags them, painted as open, and `marks['ball']` gives each
    shoulder's ball's radius. Every sleeve point, its ball's too, follows its own arm's bones alone, and every trunk
    point the torso alone."""
    vertices, faces, matrix = np.array(vertices, float), np.asarray(faces, int), np.array(matrix, float)
    fitted = vertices
    vertices = robe.deform(vertices, bones, matrix, frames, rest)
    arms = arm_share(bones, matrix)
    armed, seam = np.asarray(marks['arm']) > 0.5, np.asarray(marks['seam'], bool)
    if seam.any() and seam_evened[1]:
        near = scipy.spatial.cKDTree(vertices[seam]).query(vertices)[0] < seam_evened[0]
        # evened along the surface only, laid back on it: evened free, the shoulders shrank in a ring round each
        # armhole (pmd0, 2026-12-11)
        smoothed = evened(vertices, faces, seam_evened[1], 0.5, keep=~near)
        vertices = np.where(near[:, None], on_surface(smoothed, vertices, faces), vertices)
    sleeve = (armed | seam)[faces].all(axis=1) & armed[faces].any(axis=1)
    left = arms['l'][faces].mean(axis=1) > arms['r'][faces].mean(axis=1)
    # the trunk out past each shoulder joint is that sleeve's (`armhole_in`)
    middle = np.asarray(rest['torso_g'], float)[:3, 3]
    centres = vertices[faces].mean(axis=1)
    chest = np.asarray(under['chest'][0], float), np.asarray(under['chest'][1], int)
    chest_normals = export.vertex_normals(*chest)
    if (np.einsum('ij,ij->i', chest_normals, chest[0] - chest[0].mean(axis=0)) < 0).mean() > 0.5:
        chest_normals = -chest_normals
    nearest = scipy.spatial.cKDTree(chest[0])
    # the body's own shoulder under each ball: its upper arm's top and its chest's cap, out past the joint and above it;
    # the wider side's for both, so a pocket on one side leaves the shoulders alike
    shoulder = 0.0
    for side in 'lr':
        joint, elbow = (np.asarray(rest[side + name], float)[:3, 3] for name in ('bicep_g', 'forearm_g'))
        axis = _unit(elbow - joint)
        out = (joint - middle) * [1.0, 1.0, 0.0]
        out /= max(float(np.linalg.norm(out)), 1e-9)
        below = [chest[0][((chest[0] - joint) @ out > 0.0) & ((chest[0] - joint) @ axis < 0.0)]]
        if under.get('bicep' + side) is not None:
            body_points = np.asarray(under['bicep' + side][0], float)
            below.append(body_points[(body_points - joint) @ axis < 0.0])
        below = np.linalg.norm(np.concatenate(below) - joint, axis=1)
        below = below[below < 0.5 * float(np.linalg.norm(elbow - joint))]
        if len(below):
            shoulder = max(shoulder, float(np.quantile(below, ball[0])))
    for side in 'lr':
        joint = np.asarray(rest[side + 'bicep_g'], float)[:3, 3]
        out = (joint - middle) * [1.0, 1.0, 0.0]
        out /= max(float(np.linalg.norm(out)), 1e-9)
        deep = armhole_in[1] * float(np.linalg.norm(np.asarray(rest[side + 'forearm_g'], float)[:3, 3] - joint))
        past = ((centres - joint) @ out > armhole_in[0]) & (centres[:, 2] > joint[2] - deep) & ~sleeve
        # but not what lies on the shirt outside the ball: the Dwarf's back runs on out past the joint under the arm,
        # and cut there the trunk left it bare beside the sleeve (pmd0 client, 2026-12-15)
        held = np.flatnonzero(past)
        past[held[np.linalg.norm(on_surface(centres[held], *chest) - joint, axis=1) > shoulder + tube[2]]] = False
        sleeve |= past
        left = np.where(past, side == 'l', left)
    # only each sleeve's largest piece is sleeve and the trunk's largest trunk: a stray island of either left more
    # than one rim round an armhole, and so did one held on by a single point (pfh2, 2026-12-15)
    for _ in range(2):
        for side in (True, False):
            chosen = np.flatnonzero(sleeve & (left == side))
            piece = _pieces(faces[chosen], len(vertices), edged=True)
            if len(chosen):
                sleeve[chosen[piece != np.bincount(piece).argmax()]] = False
        others = np.flatnonzero(~sleeve)
        piece = _pieces(faces[others], len(vertices), edged=True)
        if len(others):
            sleeve[others[piece != np.bincount(piece).argmax()]] = True
    helpers = [helper for helper, (_, arm) in robe.HELPERS.items() if arm in bones]
    bones = list(bones) + helpers
    matrix = np.hstack([matrix, np.zeros((len(matrix), len(helpers)))])
    trunk_row = np.zeros(len(bones))
    trunk_row[bones.index('torso_g')] = 1.0
    trunk_faces = faces[~sleeve]
    trunk = np.unique(trunk_faces)
    weights = matrix.copy()
    weights[trunk] = trunk_row
    points, rows, sources, flags, pieces = [vertices], [weights], [np.arange(len(vertices))], [np.zeros(len(vertices), bool)], [trunk_faces]
    panel_faces, parted, balls, armholes, shifts = [], [], {}, {}, []

    def put(new, row, source, hidden=True):
        start = sum(len(p) for p in points)
        points.append(np.asarray(new, float))
        rows.append(np.broadcast_to(row, (len(points[-1]), len(bones))).copy())
        sources.append(np.broadcast_to(source, (len(points[-1]),)).copy())
        flags.append(np.full(len(points[-1]), hidden))
        return list(range(start, start + len(points[-1])))
    for side in 'lr':
        mine = [bones.index(side + name) for name in ('bicep_g', 'forearm_g', 'hand_g') if side + name in bones]
        others = [column for column in range(len(bones)) if column not in mine]
        whole = faces[sleeve & (left == (side == 'l'))]
        ring = np.intersect1d(np.unique(whole), trunk)
        # kept from the first baffle ring past the lowest point it parts at (`rowed` cut the rings across the line
        # from the shoulder to the hand, in the rows' `frames`): whole round the arm from there
        start = np.asarray(frames[side + 'bicep_g'], float)[:3, 3]
        reach = np.asarray(frames[side + ('hand_g' if side + 'hand_g' in frames else 'forearm_g')], float)[:3, 3]
        along = (fitted - start) @ seams.unit(reach - start) / BAFFLE[1]
        level = np.ceil(along[ring].max() * ROWS + tube[0]) / ROWS
        kept = along[whole].min(axis=1) >= level - 0.25 / ROWS
        require(kept.any(), f'{side} sleeve: no ring past where it parts')
        # its largest piece alone: a stray strip past the ring left a second rim there (pfd2's open jacket, 2026-12-12)
        piece = _pieces(whole[kept], len(vertices))
        kept[np.flatnonzero(kept)[piece != np.bincount(piece).argmax()]] = False
        own = whole[kept]
        used = np.unique(own)
        share = matrix[used].copy()
        share[:, mine[0]] += share[:, others].sum(axis=1)
        share[:, others] = 0.0
        moved = np.full(len(vertices), -1)
        # set round its arm's own bones from there down, as its ball is on the shoulder joint (`sleeve_centred`)
        joints = [np.asarray(rest[side + name], float)[:3, 3] for name in ('bicep_g', 'forearm_g', 'hand_g') if side + name in rest]
        set_round = vertices[used]
        if len(joints) == 3:
            arm_parts = [(np.asarray(under[name][0], float), np.asarray(under[name][1], int)) for name in ('bicep' + side, 'fore' + side) if name in under]
            set_round = sleeve_centred(vertices[used], *joints, arm_parts, room=tube[2])
        moved[used] = put(set_round, share / share.sum(axis=1, keepdims=True), used, hidden=False)
        pieces.append(moved[own])
        # the sleeve's kept rim, and the ball its top ends in: centred on the shoulder joint, as wide as the sleeve and
        # no less than the body's own shoulder under it (`ball`)
        source_of = np.concatenate(sources)
        found = [loop for loop in loops(moved[own]) if abs(float(along[source_of[loop]].mean()) - level) < 0.5 / ROWS]
        require(len(found) > 0, f'{side} sleeve: no rim at its kept ring')
        sleeve_loop = max(found, key=len)
        rim = np.concatenate(points)[sleeve_loop]
        joint, elbow = (np.asarray(rest[side + name], float)[:3, 3] for name in ('bicep_g', 'forearm_g'))
        axis = _unit(elbow - joint)
        # a rim not set round its bone (no hand bone to read the arm by) sits 5 to 7 cm off it; the rings turn to the bone's line by the joint
        aside = rim.mean(axis=0) - joint
        aside = aside - (aside @ axis) * axis
        off = rim - joint - aside
        rim_along = off @ axis
        way = off - rim_along[:, None] * axis
        rim_wide = np.linalg.norm(way, axis=1)
        way = way / np.maximum(rim_wide, 1e-9)[:, None]
        radius = float(np.median(rim_wide))
        out = (joint - middle) * [1.0, 1.0, 0.0]
        out /= max(float(np.linalg.norm(out)), 1e-9)
        arm_part = under.get('bicep' + side)
        radius = max(radius, shoulder + tube[2])
        balls[side] = round(radius, 4)
        # the trunk's armhole drawn in onto the ball, then closed: rings drawn in toward its middle and down onto the
        # shirt's shoulder
        found = [loop for loop in loops(trunk_faces) if np.isin(loop, ring).mean() > 0.8]
        require(len(found) == 1, f'{side} armhole: {len(found)} rims along the seam')
        loop = np.array(found[0])
        parted.append((loop, trunk_faces))
        for _ in range(ball[4]):  # the rim evened along itself: cut face by face it ran jagged
            vertices[loop] = 0.5 * vertices[loop] + 0.25 * (np.roll(vertices[loop], 1, axis=0) + np.roll(vertices[loop], -1, axis=0))
        before = np.linalg.norm(vertices[loop] - joint, axis=1)
        far = np.linalg.norm(vertices[trunk] - joint, axis=1)
        reach = min(max(ball[2], ball[3] * float(np.median(before) - radius)), ball[5])
        pull = 1.0 - _smooth(0.0, reach, scipy.spatial.cKDTree(vertices[loop]).query(vertices[trunk])[0])
        drawn = np.where(far > radius - ball[1], far + pull * (radius - ball[1] - far), far)
        # never in under the shirt: its shoulder blade and collarbone lie farther off the joint than the ball, and
        # drawn in past them the trunk let the shirt through in patches (pfg2, pfd0 client, 2026-12-15)
        moved_in = np.flatnonzero(drawn < far - 1e-6)
        ways = (vertices[trunk][moved_in] - joint) / np.maximum(far[moved_in], 1e-9)[:, None]
        for first in range(0, len(moved_in), 128):
            some = moved_in[first:first + 128]
            shirt = _reach(np.broadcast_to(joint, (len(some), 3)), ways[first:first + 128], *chest)
            drawn[some] = np.minimum(far[some], np.maximum(drawn[some], np.nan_to_num(shirt, nan=0.0) + ball[6]))
        vertices[trunk] = joint + (vertices[trunk] - joint) * (drawn / np.maximum(far, 1e-9))[:, None]
        # and off the shirt's nearest side too, straight out from it: clear along the joint's ray alone, a face still
        # cut across the bust beside the armhole (pfd0 client, 2026-12-15)
        some = trunk[moved_in]
        for _ in range(2):
            onto = on_surface(vertices[some], *chest)
            straight = chest_normals[nearest.query(onto)[1]]
            short = np.clip(ball[6] - np.einsum('ij,ij->i', vertices[some] - onto, straight), 0.0, None)
            vertices[some] += short[:, None] * straight
        rim = vertices[loop]
        after = np.linalg.norm(rim - joint, axis=1)
        armholes[side] = [round(float(value), 3) for value in (np.median(before), before.max(), np.median(after), after.max())]
        centre = rim.mean(axis=0)
        previous = list(loop)
        for k in range(1, panel[0] + 1):
            drawn = centre + (rim - centre) * (1.0 - k / (panel[0] + 1))
            onto = on_surface(drawn, *chest) + chest_normals[nearest.query(drawn)[1]] * panel[1]
            mix = _smooth(0.0, 0.5, k / (panel[0] + 1))
            ring_ids = put(drawn * (1.0 - mix) + onto * mix, trunk_row, loop)
            panel_faces += _band(previous, ring_ids)
            previous = ring_ids
        last = put(on_surface(centre[None], *chest) + chest_normals[nearest.query(centre)[1]] * panel[1], trunk_row, loop[0])[0]
        panel_faces += [(previous[(k + 1) % len(previous)], previous[k], last) for k in range(len(previous))]
        # the sleeve's top: rings from its kept rim to the joint, turning from the sleeve's line and width to the
        # ball's, then the ball's far half
        arm_row = np.zeros(len(bones))
        arm_row[mine[0]] = 1.0
        count = max(2, int(np.ceil(float(rim_along.mean()) / tube[1])))
        # where the kept sleeve begins inside the elbow's bend (the Dwarves', the Trolls': by the elbow itself) the
        # rings above it bend on with its rim, easing to the upper arm alone where the bend ends: left on the upper
        # arm alone they creased against the rim as the elbow bent
        bent = np.zeros((len(sleeve_loop), len(bones)))
        bends = 1.0
        if len(mine) > 1 and len(joints) == 3:
            lower_share = np.concatenate(rows)[sleeve_loop][:, mine[1]]
            bent[:, mine[1]], bent[:, mine[0]] = lower_share, -lower_share
            over = ELBOW * min(float(np.linalg.norm(joints[1] - joints[0])), float(np.linalg.norm(joints[2] - joints[1])))
            above = over - float(np.linalg.norm(joints[1] - joints[0])) + float(rim_along.mean())  # from the rim up to the bend's end
            bends = max(1.0, count * above / max(float(rim_along.mean()), 1e-9))
        previous = list(sleeve_loop)
        crown = cap_directions(way, axis) if 'backing' in marks else way
        for k in range(1, count + 1):
            share = _smooth(0.0, 1.0, k / count)
            # Keep the existing lower sleeve. Turn gradually over the first
            # half of the rebuilt tube, then carry the unfolded order to the pole.
            across = way if crown is way else _unit(way + _smooth(0.0, 0.5, k / count) * (crown - way))
            origins = joint + aside * (1.0 - share) + (rim_along * (1.0 - k / count))[:, None] * axis
            ring_wide = rim_wide * (1.0 - share) + radius * share
            if arm_part is not None:
                skin = _reach(origins, across, *arm_part)
                ring_wide = np.maximum(ring_wide, np.nan_to_num(skin, nan=0.0) + tube[2])
            ring_ids = put(origins + ring_wide[:, None] * across, arm_row + (1.0 - _smooth(0.0, 1.0, k / bends)) * bent, source_of[sleeve_loop])
            shifts.append((ring_ids, rim_along * k / count))
            pieces.append(np.array(_band(previous, ring_ids)))
            previous = ring_ids
        domed = max(2, int(np.ceil(0.5 * np.pi * radius / tube[1])))
        for k in range(1, domed):
            angle = 0.5 * np.pi * k / domed
            ring_ids = put(joint - radius * np.sin(angle) * axis + radius * np.cos(angle) * crown, arm_row, source_of[sleeve_loop])
            shifts.append((ring_ids, rim_along + radius * angle))
            pieces.append(np.array(_band(previous, ring_ids)))
            previous = ring_ids
        pole = put((joint - radius * axis)[None], arm_row, source_of[sleeve_loop[0]])[0]
        shifts.append(([pole], rim_along[:1] + 0.5 * np.pi * radius))
        pieces.append(np.array([(previous[(k + 1) % len(previous)], previous[k], pole) for k in range(len(previous))]))
    vertices, matrix, source, hidden = (np.concatenate(a) for a in (points, rows, sources, flags))
    panel_faces = np.array(panel_faces, int)
    vertices = evened(vertices, panel_faces, panel[2], 0.5, keep=~hidden | ~np.isin(np.arange(len(vertices)), panel_faces))
    faces = np.concatenate(pieces + [panel_faces]).astype(int)
    used = np.unique(faces)  # the sleeves' own points were copied: the trunk's no longer hold them
    index = np.full(len(vertices), -1)
    index[used] = np.arange(len(used))
    count = len(marks['arm'])
    vertices, faces, matrix, source, hidden = vertices[used], index[faces], matrix[used], source[used], hidden[used]
    normals = export.vertex_normals(vertices, faces)
    extra, extra_faces, start = [], [], len(vertices)
    for rim, own in parted:
        rim, own = index[rim], index[own]
        near = scipy.spatial.cKDTree(vertices[rim]).query(vertices)[0] < lined[0]
        chosen = own[near[own].all(axis=1)]
        inner = np.unique(chosen)
        copy = np.full(len(vertices), -1)
        copy[inner] = start + np.arange(len(inner))
        start += len(inner)
        extra.append(inner)
        extra_faces.append(copy[chosen][:, ::-1])
    inner = np.concatenate(extra)
    faces = np.concatenate([faces, *extra_faces])
    vertices = np.concatenate([vertices, vertices[inner] - lined[1] * normals[inner]])
    matrix, source = np.concatenate([matrix, matrix[inner]]), np.concatenate([source, source[inner]])
    hidden = np.concatenate([hidden, np.ones(len(inner), bool)])
    marks = {key: (np.asarray(value)[source] if np.ndim(value) == 1 and len(value) == count else value) for key, value in marks.items()}
    marks['hidden'] = hidden
    if 'backing' in marks:
        # Keep the exact shell parent through the sleeve cut. The final inner strip
        # copies the compacted trunk, whereas the front lining predates the cut.
        parent = np.arange(len(vertices))
        lining = marks['lining']
        parent[lining] = index[marks['backing'][lining]]
        parent[len(used):] = inner
        marks['backing'] = parent
    if 'sleeve' in marks:  # the baffles' stitch lines carried on up each sleeve's top: left the rim's, it read as a plate
        along_sleeve = np.array(marks['sleeve'], float)
        for ids, metres in shifts:
            along_sleeve[index[np.asarray(ids)]] -= np.asarray(metres, float) / BAFFLE[1]
        marks['sleeve'] = along_sleeve
    marks['ball'] = balls
    marks['armhole'] = armholes  # its rim's distance off the joint: median and most, before and after it is drawn in
    return vertices, faces, bones, robe.limited(matrix), marks


def fitted_shoulders(vertices, faces, matrix, bones, frames, marks):
    """Ease the torso into its two armhole panels and re-seat the backing after the last shirt clearance pass."""
    marks = marks.copy()
    parent = marks.pop('backing')
    lining, hidden = marks['lining'], marks['hidden']
    torso = matrix[:, bones.index('torso_g')] > 0.999
    strip = hidden & (parent != np.arange(len(vertices)))
    # The rim strip can copy the back of the lining, putting a second face *outside*
    # the shoulder. A cut through the outer shell can also leave orphaned lining.
    keep = ~((parent < 0) | (strip & lining))[faces].any(axis=1)
    # Where the front already lines an entire face, keep just that lining. At the
    # edge, retain the adjoining strip to cover the opening when the arm swings.
    covered = {tuple(sorted(row)) for row in parent[faces[keep & lining[faces].all(axis=1)]]}
    for k in np.flatnonzero(keep & strip[faces].all(axis=1)):
        if tuple(sorted(parent[faces[k]])) in covered:
            keep[k] = False
    surface = faces[(torso & ~strip & ~lining)[faces].all(axis=1)]
    boundary = surface[hidden[surface].any(axis=1) & ~hidden[surface].all(axis=1)]
    rim = np.unique(boundary[~hidden[boundary]])
    require(len(rim), 'No shoulder panel meets the jacket trunk')
    distance = scipy.spatial.cKDTree(vertices[rim]).query(vertices)[0]
    length = min(np.linalg.norm(np.asarray(frames[s + 'bicep_g'])[:3, 3] -
                                np.asarray(frames[s + 'forearm_g'])[:3, 3]) for s in 'lr')
    # Restrict the transition to a fifth of the upper arm. Hold the opening and
    # limit local shrinkage on long, irregular triangles beside the armpit.
    front = _smooth(0.04, 0.08, marks['edge'])
    weight = (1.0 - _smooth(0.0, 0.20 * length, distance)) * front
    free = torso & ~lining & ~strip & (weight > 0)
    smooth = evened(vertices, surface, 6, 0.4, keep=~free, loose=free)
    delta = weight[:, None] * (smooth - vertices)
    delta *= np.minimum(1.0, 0.012 / np.maximum(np.linalg.norm(delta, axis=1), 1e-9))[:, None]
    result = vertices + delta
    # Read normals on the finished outside alone. The nearby sleeve follows a
    # different bone and cannot supply a reliable anchor for the lining.
    normals = export.vertex_normals(result, surface)
    inside = (strip | lining) & (parent >= 0)
    outer = parent[inside]
    gap = np.where(strip[inside], RIM_LINED[1], shell.GAP)[:, None]
    target = result[outer] - gap * normals[outer]
    # The liner must follow even the held shell beside the lapel. Reusing the
    # wider exterior fade here left it crossing the female blazer shoulder.
    blend = (1.0 - _smooth(0.20 * length, 0.36 * length, distance[outer])) * _smooth(0.0, 0.025, marks['edge'][outer])
    result[inside] += blend[:, None] * (target - result[inside])
    used, inverse = np.unique(faces[keep], return_inverse=True)
    compact = {key: (value[used] if np.shape(value) == (len(vertices),) else value) for key, value in marks.items()}
    report = {'rimVertices': len(rim), 'removedFaces': int((~keep).sum()),
              'maxShift': float(np.linalg.norm(delta, axis=1).max())}
    return result[used], inverse.reshape(-1, 3), matrix[used], compact, report


def made(base_mesh, body_pack, body, outfit=None, open_front=False, *, folders, kind='puffer jacket', shoulders=False):
    """(vertices, faces, frames, bones, matrix, marks, record) of the jacket on `body`: the base rigged (`robe.rig`,
    over `outfit` = (pack folder, number), the vendor's own parts), boxed and puffed, with `open_front` cut open and
    lined behind its fronts, and finally rested standing and parted at its armholes (`stood`, `apart`: the clips
    read from `folders`); `marks` per vertex. `kind` is its cut (`KINDS`): the puffer, or a blazer."""
    cut_as = KINDS[kind]
    fitted, faces, frames, bones, matrix, record = robe.rig(*base_mesh[:2], body_pack, body, outfit, held=True)
    require('coat' not in record, 'A hip-length jacket rides no coat bones')
    arms = arm_share(bones, matrix)
    torso = np.asarray(frames['torso_g'], float)[:3, 3]
    nodes, bind, parts = robe.body_rig(body_pack, body)
    worn = robe.worn_under(body, bind, parts, outfit)
    under = robe.moved_parts(worn, bind, frames)
    # strays read first: a sleeve end the rig gave the trunk (the Dwarves') is drawn in to the cuff only once it is
    # the arm's, else it stays where the fit left it, past the hand
    matrix, record['strayWeights'] = unstrayed(fitted, frames, bones, matrix)
    arms = arm_share(bones, matrix)
    fitted = sleeved(fitted, frames, arm_share(bones, matrix))
    matrix = elbowed(fitted, frames, bones, matrix)
    matrix = blended(matrix, faces, keep=collared(fitted, np.maximum(arms['l'], arms['r']) < 0.3))
    matrix = chested(fitted, frames, bones, matrix)
    fitted = elbow_evened(fitted, faces, frames, arm_share(bones, matrix))
    fitted, frames = half_hung(fitted, bones, matrix, frames, nodes, bind)
    under = robe.moved_parts(worn, bind, frames)
    arms = arm_share(bones, matrix)
    drawn = cuffed(fitted, frames, arms)
    surface = boxed(drawn, faces, frames, np.maximum(arms['l'], arms['r']))
    surface = sides_in(surface, faces, frames, under, np.maximum(arms['l'], arms['r']))
    fit = fit_room(kind, body, frames)
    if fit is not None:
        surface = closed_in(surface, faces, frames, under, np.maximum(arms['l'], arms['r']), fit)
    surface = shoulders_in(surface, frames, bones, matrix, bind)
    surface = levelled(surface, faces, torso, np.maximum(arms['l'], arms['r']))
    if cut_as.get('crop') is not None:
        surface = cropped(surface, faces, torso, np.maximum(arms['l'], arms['r']), cut_as['crop'])
        surface = tapered(surface, faces, frames, under, np.maximum(arms['l'], arms['r']), cut_as['crop'])
    if cut_as['collar'] is not None:
        surface, record['collarDown'] = collar_flat(surface, np.maximum(arms['l'], arms['r']) < 0.3, cut_as['collar'])
        record['collarDown'] = round(record['collarDown'], 4)
    surface = surface, faces
    kept = np.unique(base_mesh[2])  # fitted fine, built coarse: the finer cuts' points dropped (`rowed` rebuilds them)
    index = np.full(len(fitted), -1)
    index[kept] = np.arange(len(kept))
    vertices, faces, matrix = surface[0][kept], index[base_mesh[2]], matrix[kept]
    arms = arm_share(bones, matrix)
    on_arm = np.maximum(arms['l'], arms['r'])
    torso = np.asarray(frames['torso_g'], float)[:3, 3]
    if open_front:
        vertices, faces, kept, edge = opened_front(vertices, faces, torso, on_arm, cut_as['open'])
        matrix, arms, on_arm = matrix[kept], {side: share[kept] for side, share in arms.items()}, on_arm[kept]
    else:
        edge = np.zeros(len(vertices), bool)
    vertices, faces, matrix, arms, seam, edge = rowed(vertices, faces, frames, matrix, arms, edge)
    vertices = on_surface(vertices, *surface)  # the coarse faces cut across the fitted bust and shoulders by up to 2 cm
    # and the coarse cuff fell 7 cm short of the wrist where the donor's sleeve was squeezed most (pfg2, pfo2): drawn
    # down to it again
    vertices = cuffed(vertices, frames, arms)
    on_arm = np.maximum(arms['l'], arms['r'])
    marks = marks_of(vertices, frames, arms)
    marks['arm'] = (on_arm > 0.5 + 1e-9).astype(float)  # rowed, each part follows its own baffles to the armhole's seam
    marks['seam'] = seam
    marks['lining'] = np.zeros(len(vertices), bool)
    marks['edge'] = np.full(len(vertices), np.inf)
    marks['open'] = bool(open_front)
    if open_front:
        marks['edge'] = scipy.spatial.cKDTree(vertices[_front_rim(faces, edge)]).query(vertices)[0]
    vertices = puffed(vertices, faces, marks, cut_as['puff'])
    vertices = shoulders_in(vertices, frames, bones, matrix, bind)  # the rows and the puff stood them out again
    vertices = shoulders_in(vertices, frames, bones, matrix, bind, HUNG_ROOM)
    for turn, rounds in ARMHOLE_POSES:
        vertices = armholes_evened(vertices, faces, frames, bones, matrix, arms_turned(frames, nodes, bind, turn), rounds)
    vertices = hung(vertices, faces, frames, bones, matrix, bind, filled=open_front)
    if open_front:
        vertices = draped(vertices, faces, frames, bones, matrix, bind, worn)
    vertices, record['shoulderClear'] = shoulders_clear(vertices, faces, frames, bones, matrix, bind, worn, ('neck',))
    apron = None if outfit is None else apron_of(outfit[0], body, outfit[1], bind)
    if apron is not None and len(apron):
        vertices, record['apronClear'] = apron_clear(vertices, faces, frames, bones, matrix, bind, apron)
    # off the shirt, with the arms raised too, when the shoulders sink; zipped too, its shirt drawn (`HIDE`)
    # raised, less of the sleeves: the shirt's own shoulders under them pushed them up in horns (pmd0, 2026-12-11)
    for turn, sleeves in ((RAISED, (0.1, 0.5)), (np.eye(3), (0.6, 1.0)), (TWISTED, (0.6, 1.0)), (SWUNG, (0.6, 1.0))) * 2:
        vertices = shirt_clear(vertices, faces, frames, bones, matrix, arms_turned(frames, nodes, bind, turn), worn, sleeves)
    if open_front:
        vertices, faces, matrix, marks = front_finished(vertices, faces, torso, on_arm, matrix, edge, marks, track_lining=shoulders)
    elif shoulders:
        marks['backing'] = np.arange(len(vertices))
    hands = {side: under['hand' + side][0] for side in 'lr'}
    vertices = wristed(vertices, frames, arm_share(bones, matrix), hands)
    gap = hand_gap(vertices, frames, arm_share(bones, matrix), hands)
    record['handGap'] = round(gap, 4) if np.isfinite(gap) else None  # None: no hand found below a sleeve (`hand_failures`)
    matrix, record['weightsTogether'] = together(vertices, matrix)
    rest, posed = stood(frames, body, body_pack, folders)
    vertices, faces, bones, matrix, marks = apart(vertices, faces, frames, bones, matrix, marks, robe.moved_parts(worn, bind, rest), rest)
    record['ball'], record['armhole'] = marks.pop('ball'), marks.pop('armhole')  # metres, each shoulder's
    if cut_as['press'] is not None:
        # a smooth cut: pressed last, as it stands. Rested from the fit's pose to hanging and its armholes drawn in
        # onto their balls, the trunk is left creased over the breast and by the shoulders; rows hide that, plain
        # wool does not (pressed before `apart`, or in it once rested, the creases came back). Then set off the shirt
        # once more where pressing laid it in
        vertices = trunk_pressed(vertices, faces, np.asarray(matrix)[:, list(bones).index('torso_g')] > 0.999, marks, cut_as['press'])
        vertices = shirt_clear(vertices, faces, rest, bones, matrix, arms_turned(rest, nodes, bind, np.eye(3)), worn, (0.6, 1.0))
    if shoulders:
        vertices, faces, matrix, marks, record['shoulders'] = fitted_shoulders(vertices, faces, matrix, bones, rest, marks)
    if cut_as['skirt'] is not None:
        bones, matrix = skirted(vertices, bones, matrix, rest, cut_as['skirt'])
    # carried back from the helpers as the overlays turn them standing to their unturned rest: since `apart` weights
    # no point to a helper (the trunk on the torso alone, 2026-12-15) this moves none, and is kept for one that does
    vertices = unposed(vertices, bones, matrix, rest, posed)
    return vertices, faces, rest, bones, matrix, marks, record


def paint(points, normals, marks, wear=0.5, opened=None):
    """(shade, layer, height, rough) per texel: the nylon shell with its ripstop grid, the stitch lines between its
    baffles, the zip down the front on its tape, the knit collar, cuffs and hem band; a little wear."""
    shade = np.full(len(points), float(SHELL_SHADE))
    layer = np.full(len(points), export.LAYERS['cloth1'])
    height = np.zeros(len(points))
    rough = np.full(len(points), SHELL_ROUGH)
    arm = marks['arm']
    seam = (1 - arm) * np.minimum(np.mod(marks['body'], 1.0), 1 - np.mod(marks['body'], 1.0)) * BAFFLE[0] \
        + arm * np.minimum(np.mod(marks['sleeve'], 1.0), 1 - np.mod(marks['sleeve'], 1.0)) * BAFFLE[1]  # metres to the nearest stitch line
    grid = 0.5 * ((np.mod(points[:, 0] + points[:, 2], 0.005) < 0.0004) | (np.mod(points[:, 1] - points[:, 2], 0.005) < 0.0004))
    height += 0.00003 * grid
    shade += 4 * grid - 26 * (1 - _smooth(0.0, 0.010, seam)) + 10 * _smooth(0.01, 0.03, seam)  # deep at the seam, lit on the rise
    shade -= STITCHED * _stitches(seam, points[:, 0] + points[:, 1] + points[:, 2])
    height -= 0.0006 * (1 - _smooth(0.0, 0.004, seam))
    if 'trim' in marks:
        from . import puffer
        piece = np.rint(marks['trim']).astype(int)
        across = marks['border'] / marks['scale']
        tape, welt, hardware = piece == puffer.TAPE, piece == puffer.WELT, piece == puffer.HARDWARE
        teeth = tape & (np.abs(across) < ZIP[1])
        # The raised strips carry their own stitching and do not inherit baffle seams.
        shade[tape] = 65 - STITCHED * _stitches(np.abs(across[tape]) - 0.012, points[tape, 2])
        height[tape] = 0.0
        shade[teeth] = 150 + 40 * (np.mod(points[teeth, 2], 0.004) < 0.002)
        height[teeth] = 0.0004
        shade[hardware] = 170
        height[hardware] = 0.0
        layer[hardware | teeth] = export.LAYERS['metal1']
        rough[hardware | teeth] = 0.34
        shade[welt] = np.where(across[welt] < 0.001, 40, SHELL_SHADE + 8 + 4 * grid[welt])
        shade[welt] -= STITCHED * _stitches(across[welt] - 0.019, points[welt, 2])
        height[welt] = 0.00003 * grid[welt]
    else:
        torso = marks['torso']
        front = (points[:, 1] > torso[1]) & (arm < 0.5)
        if marks['open']:  # worn open: half a zip down each front's edge
            across = marks['edge']
        else:
            across = np.abs(points[:, 0] - torso[0])
        zip_ = front & (across < ZIP[0])
        teeth = zip_ & (across < ZIP[1])
        shade = np.where(zip_, 70, shade)
        layer = np.where(teeth, export.LAYERS['metal1'], layer)
        shade = np.where(teeth, 150 + 40 * (np.mod(points[:, 2], 0.004) < 0.002), shade)
        height += 0.0004 * teeth
        shade -= STITCHED * front * _stitches(across - ZIP[0] - 0.003, points[:, 2])
    knit = (marks['collar'] < SNUG[0][0]) | (marks['hem'] < SNUG[1][0]) | (marks['cuff'] < SNUG[2][0])
    knit &= ~teeth
    ribs = 0.5 + 0.5 * np.sin(2 * np.pi * (points[:, 0] + points[:, 1]) / 0.004)
    layer = np.where(knit, export.LAYERS['cloth2'], layer)
    shade = np.where(knit, KNIT_SHADE + 12 * ribs, shade)
    height = np.where(knit, 0.0003 * ribs, height)
    rough = np.where(knit, KNIT_ROUGH, rough)
    lining = marks['lining'] > 0.5
    layer = np.where(lining, export.LAYERS['cloth2'], layer)
    shade = np.where(lining, LINING_SHADE, shade)
    height = np.where(lining, 0.0, height)
    rough = np.where(lining, KNIT_ROUGH, rough)
    if opened is not None:
        shade *= 1.0 - AO_DARK * (1.0 - np.clip(opened, 0.0, 1.0))
    shade += wear * (12 * (texture.grain(points, 0.03, seed=401) - 0.5) + 5 * (texture.grain(points, 0.004, seed=403) - 0.5))
    shade += wear * WEATHER * 0.5 * weathered(points, normals, 405)
    grime = (1 - _smooth(0.0, 0.06, marks['cuff'])) + 0.5 * (1 - _smooth(0.0, 0.05, marks['hem']))
    shade -= wear * 20 * np.clip(grime, 0, 1) * (0.5 + texture.grain(points, 0.012, seed=407))
    return np.clip(np.round(shade), texture.SHADES[0], texture.SHADES[1]).astype(int), layer, height, rough


def paint_blazer(points, normals, marks, wear=0.3, opened=None):
    """(shade, layer, height, rough) per texel of a blazer: a fine wool in the first cloth, drawn as the dress
    trousers are; a collar round the neck and a notched lapel down each front to the top button (`LAPEL`), both raised a
    little with a shadow under their edges; two buttons on the wearer's right front and their holes on the left
    (`BUTTONS`), a flap pocket on each hip (`FLAP`) and a welt on the left chest (`WELT`); a seam down the back's middle,
    a vent at its foot (`VENT`); buttons at each cuff (`CUFF_BUTTONS`, `marks['arms']`: each side's elbow and wrist);
    the lining in the second cloth, the buttons in the first leather (a spare channel: they are no metal)."""
    count = len(points)
    shade = np.zeros(count)  # shades off the wool's own, evened at the end (`DRESS_EVEN`)
    layer = np.full(count, export.LAYERS['cloth1'])
    height = 0.00004 * texture.grain(points, 0.0009, seed=501)
    rough = np.full(count, BLAZER_ROUGH[0])
    shade += 10 * (texture.grain(points, 0.0012, seed=503) - 0.5) + 6 * (texture.grain(points, 0.02, seed=505) - 0.5)
    shade += 5 * (np.mod(points[:, 0] + points[:, 1] + 1.4 * points[:, 2], 0.0024) < 0.0012)  # a twill's slant
    arm = marks['arm']
    torso = marks['torso']
    trunk = arm < 0.5
    x, z = points[:, 0] - torso[0], points[:, 2]
    detailed = 'trim' in marks
    if detailed:
        trunk &= marks['trim'] < 0.5
    front = (points[:, 1] > torso[1]) & trunk
    edge = marks['edge'] if marks['open'] else np.abs(x)
    collar = marks['collar']
    gorge, wide, over_waist, band = LAPEL
    if detailed:
        scale = marks['scale']
        top = marks['top']
        high, low = top - gorge * scale, torso[2] + over_waist * scale
        raised = (marks['trim'] > 0.5) & (marks['trim'] < 1.5)
        shade += 7 * raised
        shade -= STITCHED * raised * _stitches(marks['border'] - 0.004 * scale, z + points[:, 0])
    else:
        top = float(np.max(z[trunk & (collar < 0.01)])) if (trunk & (collar < 0.01)).any() else float(z.max())
        high, low = top - gorge, torso[2] + over_waist  # the gorge and the top button
        lapel_wide = wide * np.clip((z - low) / max(high - low, 1e-6), 0.0, 1.0) ** 0.85
        lapel = front & (z <= high) & (z > low) & (edge < lapel_wide)
        neckband = trunk & (((collar < band) & ~(front & (z <= high))) | (front & (z > high) & (edge < band + 0.01)))
        raised = lapel | neckband
        under = np.where(front & (z <= high), edge - lapel_wide, np.where(front, edge - (band + 0.01), collar - band))  # metres outside a lapel's or the collar's edge
        shade += 7 * raised
        height += 0.0014 * raised
        shade -= 30 * trunk * ~raised * (1 - _smooth(0.0, 0.006, under)) * ((z > low) | ~front)
        shade -= STITCHED * raised * _stitches(-under - 0.005, z + points[:, 0])
        shade -= SEAM_LINE * front * _line(z - high, 0.0006) * (edge < wide)  # the gorge's seam, collar to lapel
        notch = front & (np.abs(z - high) < 0.012) & (edge > wide - 0.018 * (1 - np.abs(z - high) / 0.012)) & (edge < wide + 0.004)
        shade -= 34 * notch
        height -= 0.0014 * notch
    # the fronts' edges below the lapels and the hem: a row of stitches inside them
    shade -= STITCHED * front * (z <= low) * _stitches(edge - 0.005, z)
    shade -= STITCHED * trunk * _stitches(marks['hem'] - 0.006, points[:, 0] + points[:, 1])
    # two buttons on the wearer's right front, their holes on the left
    inset, drop, radius = BUTTONS
    button = np.zeros(count, bool)
    if detailed:
        inset, drop, radius = inset * scale, drop * scale, radius * scale
        button = marks['trim'] > 1.5
        rim = 1 - _smooth(0.0, 0.4 * radius, marks['border'][button])
        shade[button] = BLAZER_SHADE[2] - DRESS_SHADE + 26 * rim
        height[button] = 0.
    for at in (low, low - drop):
        if not detailed:
            r = np.hypot(edge - BUTTONS[0], z - at)
            mine = front & (x > 0) & (r < radius)
            button |= mine
            holes = mine & (np.minimum.reduce([np.hypot(edge - BUTTONS[0] + a, z - at + b) for a in (-0.0028, 0.0028) for b in (-0.0028, 0.0028)]) < 0.0012)
            shade = np.where(mine, BLAZER_SHADE[2] - DRESS_SHADE + 26 * _smooth(0.5 * radius, radius, r) - 30 * holes, shade)
            height = np.where(mine, 0.0012 - 0.0006 * holes, height)
        hole = front & (x < 0) & (np.abs(z - at) < 0.0012) & (edge > inset - 0.012) & (edge < inset + 0.012)
        shade -= 30 * hole
        shade -= STITCHED * front * (x < 0) * _stitches(np.abs(z - at) - 0.0026, edge) * (np.abs(edge - inset) < 0.014)
    # a flap pocket on each hip, a welt on the left chest
    if not detailed:
        below, tall, inside, width = FLAP
        across, down = edge - inside, (torso[2] - below) - z
        corner = np.maximum(np.maximum(-across, across - width), down - tall)  # metres outside the flap's sides and foot
        flap = front & (down > 0) & (corner < 0) & (np.minimum(across, width - across) + (tall - down) > 0.012)
        shade += 5 * flap
        height += 0.0009 * flap
        shade -= SEAM_LINE * front * _line(down, 0.0007) * (across > -0.004) * (across < width + 0.004)
        shade -= 24 * front * ~flap * (down > 0) * (1 - _smooth(0.0, 0.005, corner)) * (corner < 0.005)
        shade -= STITCHED * flap * _stitches(np.minimum(np.minimum(across, width - across), tall - down) - 0.004, z + points[:, 0])
    below, tall, inside, width = WELT
    across, down = edge - inside, (top - below) - z - 0.12 * (edge - inside)  # it slants up toward the arm
    welt = front & (x < 0) & (down > 0) & (down < tall) & (across > 0) & (across < width) & ~raised
    shade += 6 * welt
    height += 0.0006 * welt
    shade -= SEAM_LINE * front * (x < 0) * ~raised * (_line(down, 0.0006) + _line(down - tall, 0.0006)) * (across > 0) * (across < width)
    # the back: a seam down its middle, a vent at its foot; a seam where each side meets the back
    back = (points[:, 1] < torso[1]) & trunk
    shade -= SEAM_LINE * back * _line(x, 0.0006)
    vent = back & (marks['hem'] < VENT)
    shade -= 26 * vent * _line(x, 0.0014)
    shade -= 10 * vent * _smooth(0.03, 0.0, np.abs(x)) * (x > 0)
    # each sleeve: buttons up from the cuff on its outer rear, a row of stitches round the cuff
    sleeve = arm > 0.5
    shade -= STITCHED * sleeve * _stitches(marks['cuff'] - 0.006, points[:, 0] + points[:, 1])
    first, step, many, small = CUFF_BUTTONS
    for side, (elbow, wrist) in marks.get('arms', {}).items():
        axis = _unit(np.asarray(wrist, float) - np.asarray(elbow, float))
        sign = 1.0 if side == 'r' else -1.0
        way = np.array([sign * 0.6, -0.8, 0.0])  # out and behind
        way = _unit(way - (way @ axis) * axis)
        side_way = np.cross(axis, way)
        rel = points - np.asarray(wrist, float)
        mine = sleeve & (sign * (points[:, 0] - torso[0]) > 0) & (rel @ way > 0)
        for k in range(many):
            r = np.hypot(rel @ side_way, marks['cuff'] - (first + k * step))
            disc = mine & (r < small)
            button |= disc
            shade = np.where(disc, BLAZER_SHADE[2] - DRESS_SHADE + 22 * _smooth(0.4 * small, small, r), shade)
            height = np.where(disc, 0.001, height)
        shade -= SEAM_LINE * mine * _line(rel @ side_way + 0.009, 0.0005) * (marks['cuff'] < first + many * step + 0.02)  # the cuff's vent
    layer = np.where(button, export.LAYERS['leather1'], layer)
    rough = np.where(button, 0.4, rough)
    # the lining: behind the fronts alone. What lines the yoke and the armholes is drawn as the wool: where the
    # armholes are drawn in onto the shoulders (`apart`) it stands through the shell in slivers, unseen in a lining
    # of the shell's colour (the puffer's) and pale patches on the shoulders in one of its own (pmh0 client, 2026-12-17)
    lining = (marks['lining'] > 0.5) & (points[:, 1] > torso[1]) & (normals[:, 1] < 0.2) & (z < high) & trunk
    layer = np.where(lining, export.LAYERS['cloth2'], layer)
    shade = np.where(lining, BLAZER_SHADE[1] - DRESS_SHADE + 6 * (texture.grain(points, 0.02, seed=507) - 0.5), shade)
    height = np.where(lining, 0.0, height)
    rough = np.where(lining, BLAZER_ROUGH[1], rough)
    cloth = ~button & ~lining
    shade += cloth * wear * (10 * (texture.grain(points, 0.03, seed=509) - 0.5) + 0.4 * WEATHER * weathered(points, normals, 511))
    shade -= cloth * wear * 12 * np.clip(1 - _smooth(0.0, 0.05, marks['cuff']), 0, 1) * (0.5 + texture.grain(points, 0.012, seed=513))
    shade = DRESS_SHADE + np.where(cloth, DRESS_EVEN, 1.0) * shade  # dark cloth on the neutral row: its shading evened (`tailor.EVEN`)
    if opened is not None:
        shade *= 1.0 - AO_DARK * (1.0 - np.clip(opened, 0.0, 1.0))
    return np.clip(np.round(shade), texture.SHADES[0], texture.SHADES[1]).astype(int), layer, height, rough


SIGN_SCALE = {'winged a': 1.7}  # a sign's size on the back against the sun sign's: a narrow figure is drawn larger (the Angels' read small in the client, 2026-12-22)
STYLE = {'trim': ('woven', 'piping'), 'sign': ('sun sign', 'crown', 'winged a', 'eagle', 'skull', 'grin', 'maw')}  # a street jacket's style: its trim woven
# bands (the Koshari's) or `piping`, plain lines of the first colour along its fronts and a plain band round each sleeve (the Aurora Angels' riding
# jacket); and the gang's `sign` on its back and its right sleeve (`motif.PRINTS`)


def paint_street(points, normals, marks, wear=0.5, opened=None):
    """(shade, layer, height, rough) per texel of a street jacket (`KINDS`): a black canvas in the first cloth, drawn low for
    the neutral grey row; a ribbed knit collar, hem and cuffs, two lines of the band's first colour round each; a woven
    band (`motif.woven`: its colours the second cloth, the first and the second leather, spare channels, thread) down
    each front inside its edge and two round each upper sleeve (`marks['upper']`: each side's shoulder and elbow), the
    gang's sign in a ring over them on the right sleeve; a buttoned strap on each shoulder; snaps beside the bands (the
    first metal); a flapped pocket on each breast; the gang's sun sign on the back in the band's first colour; side
    seams and a yoke's. `marks['style']` (`STYLE`) pipes it in plain lines and draws another gang's sign."""
    from . import motif
    style = marks.get('style') or {}
    piped, sign = style.get('trim') == 'piping', style.get('sign', 'sun sign')
    signed = lambda u, v, size: motif.printed(sign, u, v, size / motif.SPAN[sign])
    count = len(points)
    canvas = np.sin(2 * np.pi * (points[:, 0] + points[:, 2]) / 0.0022) * np.sin(2 * np.pi * (points[:, 1] - points[:, 2]) / 0.0022)
    shade = 10 * canvas + 10 * (texture.grain(points, 0.006, seed=801) - 0.5)  # off the cloth's own shade, evened at the end
    layer = np.full(count, export.LAYERS['cloth1'])
    height = 0.00009 * canvas
    rough = np.full(count, 0.8)
    arm, torso = marks['arm'], marks['torso']
    trunk, sleeve = arm < 0.5, arm > 0.5
    x, z = points[:, 0] - torso[0], points[:, 2]
    front, back = (points[:, 1] > torso[1]) & trunk, (points[:, 1] < torso[1]) & trunk
    edge = marks['edge'] if marks['open'] else np.abs(x)
    collar, hem, cuff = marks['collar'], marks['hem'], marks['cuff']
    top = float(np.max(z[trunk & (collar < 0.01)])) if (trunk & (collar < 0.01)).any() else float(z.max())
    thread = np.full(count, -1)
    straps, studs = np.zeros(count, bool), np.zeros(count, bool)
    creases = np.zeros(count)
    inset, wide = STREET['band']
    banded = front & (edge > inset) & (edge < inset + wide) & (collar > STREET['collar']) & (hem > STREET['hem'])
    thread = np.where(banded, np.where(np.minimum(edge - inset, inset + wide - edge) < PIPING, 1, -1) if piped else motif.woven(z, edge - inset, wide, 'trim'), thread)
    shade -= SEAM_LINE * front * (_line(edge - inset, 0.0006) + _line(edge - inset - wide, 0.0006))
    for side, (shoulder, elbow) in marks.get('upper', {}).items():  # round each upper sleeve
        shoulder, elbow = np.asarray(shoulder, float), np.asarray(elbow, float)
        long = float(np.linalg.norm(elbow - shoulder))
        axis = (elbow - shoulder) / long
        rel = points - shoulder
        down = rel @ axis
        flat = rel - down[:, None] * axis
        ahead = _unit(np.array([0.0, 1.0, 0.0]) - axis[1] * axis)
        around = np.arctan2(flat @ np.cross(axis, ahead), flat @ ahead)
        mine = sleeve & ((x > 0) == (side == 'r'))
        # the sleeve creased where the elbow bends: a few uneven folds across it, none a ripple (even waves read as wood grain, client, 2026-12-22)
        ridge = (1.0 - np.abs(2.0 * texture.grain(flat + (3.0 * down)[:, None] * axis, 0.05, seed=813) - 1.0)) ** 4
        creases += mine * (0.25 + 0.75 * np.exp(-((down - long) / 0.07) ** 2)) * (ridge - 0.25)
        start, wide, gap, narrow = STREET['sleeve']
        start *= long
        for begin, width, band in ((start, wide, 'sleeve'), (start + wide + gap, narrow, 'stripe')):
            ring = mine & (down > begin) & (down < begin + width)
            thread = np.where(ring, 1 if piped else motif.woven((around + np.pi) * 0.058, down - begin, width, band), thread)
            shade -= SEAM_LINE * mine * (_line(down - begin, 0.0006) + _line(down - begin - width, 0.0006))
        if side == 'r':  # the gang's sign in a ring on the right sleeve's outside, over the bands
            out = _unit(np.array([1.0, 0.0, 0.0]) - axis[0] * axis)
            turn = np.arctan2(flat @ np.cross(axis, out), flat @ out)
            u, v = turn * np.linalg.norm(flat, axis=1), down - STREET['emblem'][0] * long
            size = STREET['emblem'][1]
            facing = mine & (np.abs(turn) < 1.2)
            thread = np.where(facing & signed(u, -v, size), 1, thread)
            thread = np.where(facing & (np.abs(np.hypot(u, v) - 1.28 * size) < 0.0024), 2, thread)
        # a strap on the shoulder, buttoned at its pointed end by the collar
        reach, inside, half = STREET['epaulette']
        far = abs(float(shoulder[0] - torso[0])) - inside
        along, across = np.abs(x) - reach, np.abs(points[:, 1] - shoulder[1])
        rim = np.minimum(np.minimum(along - np.clip(across - half * 0.3, 0.0, None), far - np.abs(x)), half - across)
        strap = ((x > 0) == (side == 'r')) & (normals[:, 2] > 0.3) & (rim > 0) & (z > shoulder[2] - 0.03) & (collar > STREET['collar'])
        straps |= strap
        shade += 10 * strap
        height += 0.0005 * strap * _smooth(0.0, 0.005, rim)  # thin: at 1.2 mm with a sharp rim it read from behind as a pad puffed up on the shoulder (client, 2026-12-22)
        shade -= STITCHED * strap * _stitches(rim - 0.004, points[:, 0] + points[:, 1])
        studs |= strap & (np.hypot(along - 0.013, across) < STREET['snaps'][2])
    knit = (trunk & ((collar < STREET['collar']) | (hem < STREET['hem']))) | (sleeve & (cuff < STREET['cuff']))
    deep = np.where(sleeve, cuff / STREET['cuff'], np.where(collar < STREET['collar'], collar / STREET['collar'], hem / STREET['hem']))
    ribs = 0.5 + 0.5 * np.sin(2 * np.pi * (points[:, 0] + points[:, 1]) / 0.004)
    shade = np.where(knit, -8 + 18 * ribs, shade)
    height = np.where(knit, 0.0003 * ribs, height)
    thread = np.where(knit & ((np.abs(deep - 0.34) < 0.075) | (np.abs(deep - 0.66) < 0.075)), 1, thread)
    shade -= SEAM_LINE * 1.5 * ~knit * _line(np.where(sleeve, cuff - STREET['cuff'], np.minimum(collar - STREET['collar'], hem - STREET['hem'])), 0.0008)
    # snaps down each front beside its band
    inside, apart, radius = STREET['snaps']
    snap = (front & ~knit & (np.hypot(edge - inside, np.mod(z, apart) - apart / 2) < radius)) | (studs & ~knit)
    thread = np.where(straps, -1, thread)
    # a flapped pocket on each breast
    below, inside, wide, tall = STREET['pocket']
    across, down = edge - inside, (top - below) - z
    rim = np.minimum(np.minimum(across, wide - across), np.minimum(down, tall - down))
    flap = front & (rim > 0) & (down > 0)
    shade += 12 * flap
    height += 0.0010 * flap * _smooth(0.0, 0.003, rim)
    shade -= STITCHED * flap * _stitches(rim - 0.004, z + points[:, 0])
    shade -= 30 * front * ~flap * (down > tall) * (down < tall + 0.008) * (across > 0) * (across < wide)
    snap |= flap & (np.hypot(across - wide / 2, down - (tall - 0.009)) < radius)
    # the back: a yoke's seam, a seam down each side, the gang's sun sign
    shade -= SEAM_LINE * 1.5 * back * _line(top - z - 0.115, 0.0007)
    shade -= SEAM_LINE * trunk * _line(points[:, 1] - torso[1], 0.0007) * (np.abs(x) > 0.08)
    at, size = STREET['back']
    size *= SIGN_SCALE.get(sign, 1.0)
    on_back = back & (normals[:, 1] < -0.2) & signed(x, z - (top - at), size)
    thread = np.where(on_back & (texture.grain(points, 0.0035, seed=803) > 0.36 * wear), 1, thread)
    yarn = thread >= 0
    picked, tint = motif.worn(points, np.clip(thread, 0, None), [value for _, value in THREADS], wear, 811)
    thread = np.where(yarn, picked, -1)
    for k, (channel, _) in enumerate(THREADS):
        layer = np.where(thread == k, export.LAYERS[channel], layer)
    shade = np.where(yarn, tint - STREET_SHADE, shade)
    height += 0.0004 * (thread > 0)
    lining = (marks['lining'] > 0.5) & (points[:, 1] > torso[1]) & (normals[:, 1] < 0.2) & trunk
    layer = np.where(lining, export.LAYERS['cloth1'], layer)
    shade = np.where(lining, -30 + 6 * (texture.grain(points, 0.02, seed=805) - 0.5), shade)
    height = np.where(lining, 0.0, height)
    cloth = (layer == export.LAYERS['cloth1']) & ~lining
    shade = np.where(cloth & ~yarn, DRESS_EVEN * shade, shade)  # its weave evened, drawn low on the neutral row; its wear is not
    # worn (user, 2026-12-22: "looks too clean and crisp too. Outfits need to look at least a little worn and more natural"): faded unevenly and bleached on
    # the shoulders, rubbed pale along every edge, crumpled all over and folded at the elbows and over the hem, grimy at the cuffs
    # (its small stains all but left out: scattered evenly over black they read as dots)
    shade += cloth * wear * (14 * (texture.grain(points, 0.03, seed=807) - 0.5) + 0.55 * WEATHER * weathered(points, normals, 809, fade=12.0, blotch=10.0, spots=3.0))
    rim = np.minimum(np.where(front, edge, np.inf), np.minimum(hem, np.minimum(collar, np.where(sleeve, cuff, np.inf))))
    shade += cloth * wear * 30 * np.clip(1 - _smooth(0.0, 0.016, rim), 0, 1) * (0.3 + texture.grain(points, 0.009, seed=815))
    crumple = texture.grain(points, 0.023, seed=817) - 0.5
    ridge = (1.0 - np.abs(2.0 * texture.grain(points * np.array([1.0, 1.0, 3.0]), 0.06, seed=819) - 1.0)) ** 4
    creases += trunk * (0.2 + 0.8 * np.exp(-((hem - 0.07) / 0.06) ** 2)) * (ridge - 0.25)  # gathered over the hem's knit
    worked = np.clip(2 * wear, 0.0, 1.0) * ~knit * ~lining
    shade += worked * (10 * crumple + 14 * creases)
    height += worked * (0.0012 * crumple + 0.0022 * creases)
    shade -= cloth * wear * 14 * sleeve * (1 - _smooth(0.0, 0.07, cuff)) * texture.grain(points, 0.014, seed=821)
    shade = STREET_SHADE + shade
    layer = np.where(snap, export.LAYERS['metal1'], layer)
    shade = np.where(snap, 196.0, shade)
    height += 0.0012 * snap
    rough = np.where(snap, 0.36, rough)
    if opened is not None:
        shade *= 1.0 - AO_DARK * (1.0 - np.clip(opened, 0.0, 1.0))
    return np.clip(np.round(shade), texture.SHADES[0], texture.SHADES[1]).astype(int), layer, height, rough


PAINTERS = {'blazer': paint_blazer, 'street jacket': paint_street}  # by kind; the puffer's is `paint`


def finite(mark):
    """A mark as the texture reads it between corners: `FAR` where it is far everywhere off its part, else as it is. Held
    at `FAR` itself, every baffle past the ninth of a Troll's was one dark stitch line (2026-12-11)."""
    mark = np.asarray(mark, float)
    return np.where(np.isfinite(mark), mark, FAR)


def zip_line(vertices, faces, marks, step=0.002):
    """Points every `step` metres down an open jacket's two front edges: its zip is measured from them. Read between
    corners, a triangle with all three on the edge was teeth all over (2026-12-11)."""
    shell = np.asarray(faces)[~np.asarray(marks['lining'], bool)[faces].any(axis=1)]  # nor the lining's join to its edge
    edges = rims(shell)
    edges = edges[(np.asarray(marks['edge'])[edges] == 0).all(axis=1)]
    a, b = vertices[edges[:, 0]], vertices[edges[:, 1]]
    count = max(2, int(np.ceil(np.linalg.norm(b - a, axis=1).max() / step)) + 1)
    return np.concatenate([a + (b - a) * share for share in np.linspace(0.0, 1.0, count)])


def write(xatlas, output, body_pack, body, number, donor_path, outfit=None, wear=0.5, open_front=False, folders=(), kind='puffer jacket',
          model='street-vendor', detail=False, shoulders=False, seated=False, style=None):
    """Build the jacket on `body` as robe `number` into `output` (`ascii`, `resources`, `robe.npz`, `robe.json` and
    `bake.json` as `robe.fixture_record` writes them, hiding the parts of `HIDE`), worn
    open with `open_front`; animated by the robe overlays of the base game's animations in `folders` (`robe.animated`),
    which key its shoulder helpers; the jacket carries those unweighted (`apart`). `kind` is its cut (`KINDS`: the
    puffer jacket, or a blazer, painted by `paint_blazer`), `model` the outfit it is of. `style` is a street jacket's
    (`STYLE`: its `trim` and its `sign`). The record."""
    require(style is None or (kind == 'street jacket' and set(style) <= set(STYLE) and all(style[key] in STYLE[key] for key in style)),
            f'A jacket\'s style is a street jacket\'s: {STYLE}')
    require(kind in KINDS, f'TailorKit builds no jacket of kind {kind!r}; it builds {", ".join(KINDS)}')
    require(not detail or kind != 'blazer' or open_front, '--detail requires --open for a blazer')
    require(not detail or kind in ('puffer jacket', 'blazer'), f'--detail models a puffer\'s or a blazer\'s pieces, none of a {kind}\'s')
    require(len(folders) > 0, "The jacket is rested standing and animated by the base game's animations (--animations)")
    output = Path(output)
    if seated:
        from . import seated as motion
        require(detail and shoulders, '--seated requires --detail and --shoulders')
        motion.check_cut(body, number, kind, model, open_front, outfit)
        require(not output.exists(), 'Use a fresh output folder for --seated')
    for folder in (output / 'ascii', output / 'resources'):
        folder.mkdir(parents=True, exist_ok=True)
    vertices, faces, frames, bones, matrix, marks, fit = made(base(donor_path), body_pack, body, outfit, open_front,
                                                            folders=folders, kind=kind, shoulders=shoulders)
    if detail:
        if kind == 'blazer':
            from . import blazer
            vertices, faces, matrix, marks, fit['detail'] = blazer.attach(vertices, faces, matrix, marks, frames, LAPEL, BUTTONS, FLAP)
        else:
            from . import puffer
            vertices, faces, matrix, marks, fit['detail'] = puffer.attach(vertices, faces, matrix, marks)
    mapping, laid, uvs, _ = texture.laid_out(xatlas, vertices, faces, SIDE)
    side = SIDE
    span = texture.texel_span(vertices[mapping], laid, uvs, side)
    normals = export.vertex_normals(vertices, faces)
    ao = occlusion(vertices, normals, (vertices, faces), wanted=~marks['hidden'])  # what `apart` closed in is seen only as an arm moves
    # Interpolate the scalar marks and occlusion together. Keep non-vertex metadata as supplied.
    fields = {key: finite(value)[mapping] for key, value in marks.items()
              if np.ndim(value) == 1 and len(value) == len(vertices)}
    covered, points, owner, samples = texels(vertices[mapping], laid, uvs, side, {**fields, 'occlusion': ao[mapping]})
    opened = samples.pop('occlusion')
    owner = np.maximum(owner, 0).reshape(-1)
    face_normals = _unit(np.cross(*(vertices[mapping][laid[:, k]] - vertices[mapping][laid[:, 0]] for k in (1, 2))))
    # each mark read where the texel lies between its face's corners: read at one corner, the baffles' shading stepped
    # face by face into triangles in the client (2026-12-08); a mark that is far everywhere off its part held at `FAR`
    texel_marks = {**marks, **{key: value.reshape(-1) for key, value in samples.items()}, **({'style': dict(style)} if style else {})}
    if open_front and (not detail or kind != 'puffer jacket'):
        texel_marks['edge'] = scipy.spatial.cKDTree(zip_line(vertices, faces, marks)).query(points.reshape(-1, 3))[0]
    if kind == 'blazer':
        texel_marks['arms'] = {side: tuple(np.asarray(frames[side + name], float)[:3, 3] for name in ('forearm_g', 'hand_g')) for side in 'lr'}
    if kind == 'street jacket':
        texel_marks['upper'] = {side: tuple(np.asarray(frames[side + name], float)[:3, 3] for name in ('bicep_g', 'forearm_g')) for side in 'lr'}
    painter = PAINTERS.get(kind, paint)
    shade, layer, height, rough = painter(points.reshape(-1, 3), face_normals[owner], texel_marks, wear, opened.reshape(-1))
    shade, layer, height, rough = (a.reshape(side, side) for a in (shade, layer, height, rough))
    _, shade, layer = texture.spread(covered, shade, layer, passes=None)
    name = registry.model_name(body, 'robe', number)
    # the shoulder helpers are keyed by the robe overlays of the body's chain, published in the body pack
    nodes = {**robe.body_rig(body_pack, body)[0], **robe.helper_nodes()}
    welded = mapping[laid]
    plays = robe.animated(body, body_pack, list(folders))
    supermodel = plays['supermodel']
    if seated:
        overlay = motion.stage_overlay(output, body, plays, frames)
        supermodel = overlay['name']
        bones, matrix, frames = motion.binding(vertices, bones, matrix, frames, fit['detail'], body=body, number=number)
        nodes.update(motion.helpers(body))
        fit['bones'] = bones
        fit['overlay'] = overlay
    text = robe.model_text(name, supermodel, nodes, body, frames, vertices, welded, uvs[laid], bones, matrix)
    (output / 'ascii' / (name + '.mdl')).write_text(text, encoding='cp1252', newline='\n')
    for folder in ('ascii', 'resources'):
        (output / folder / (name + '.plt')).write_bytes(export.tint(shade.astype(int), layer.astype(int)))
    image = texture.relief_at(relief(height, covered, span), robe.RELIEF_SIDE)
    step = side // robe.RELIEF_SIDE
    texture.write_relief(output / 'resources', name, image, rough=rough[::step, ::step])
    np.savez_compressed(output / 'robe.npz', v=vertices, f=welded, matrix=matrix, bones=np.array(bones),
                        **{'frame__' + key: np.asarray(value, float) for key, value in frames.items()})
    failures = robe.gates(vertices, welded, bones, matrix, nodes) + robe.model_failures(output / 'ascii' / (name + '.mdl'))
    failures += hand_failures(fit['handGap'])
    record = {'model': model, 'kind': kind, 'body': body, 'number': number, 'models': {'robe': name}, 'built': 'tailor', 'drawn': True,
              'donor': {'model': Path(donor_path).name, 'sha256': hashlib.sha256(Path(donor_path).read_bytes()).hexdigest()},
              'over': None if outfit is None else {'pack': Path(outfit[0]).name, 'number': outfit[1]}, 'fit': fit,
              'open': bool(open_front), 'triangles': int(len(welded)), 'gates': {'passed': not failures, 'failures': failures}}
    (output / 'robe.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8', newline='\n')
    shutil.copyfile(output / 'ascii' / (name + '.mdl'), output / 'resources' / (name + '.mdl'))
    bake = {'model': model, 'body': body, 'number': number, 'tier': robe.TIER, 'models': {'robe': name}, 'compiled': 0,
            'ascii': ['robe'], 'hide': list(HIDE), 'built': 'tailor', 'drawn': True, 'gates': record['gates'],
            'build': built(body_pack, body, {'wear': wear, 'open': bool(open_front), 'over': record['over'], **({} if kind == 'puffer jacket' else {'kind': kind})})}  # how it was built, for the ledger
    if style:
        bake['build']['options']['style'] = dict(style)
    if detail:
        bake['build']['options']['detail'] = True
    if shoulders:
        bake['build']['options']['shoulders'] = True
    if seated:
        bake['build']['options']['seated'] = True
        bake['build']['overlay'] = overlay
        bake['build']['donor'] = record['donor']
    (output / 'bake.json').write_text(json.dumps(bake, indent=1) + '\n', encoding='utf-8', newline='\n')
    return record
