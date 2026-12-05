"""One generated outfit baked into the parts a body wears: fitted, split, laid out, coloured, tinted and written.

The stages are the kit's own (`repose`, `split`, `texture`, `export`). This module is the order they run in, and
what each face the split made is drawn as (`roles`): which are a closing's, a cap's, a pad's, which are shaded as
the cloth round them, and which lie in an armhole's shadow. Those choices were made on the first worn outfit,
siteguard-male, in the game client (docs/armorkit/pilot-corpsec.md), and the functions that carry them out only
say what "the caller" flags; this is that caller.

`bake` reads the generated colours and relief into every part, which takes minutes; `store` and `stored` keep its
result, so `tints` and `write` can be run again on it. `gates` checks what was written. `bake` can also keep what it
gives the split (`keep_split`), so that the split alone runs again on it in seconds with the code as it stands
(`resplit`), for work on the cut.
"""
import functools
import hashlib
import importlib
import inspect
import json
import shutil
import sys
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from tools.headkit import gltf
from tools.robes import mesh_ops

from . import bodyskin, brief, export, measure, reduce, registry, repose, seams, split, texture
from . import ends as shaping  # `ends` here is the seam gate
from .registry import require

LEFTOVER = split.LEFT_JOINTS  # the joints an under part's end is the leftover of the cut at: all of them (user, 2026-11-25)
ADDED = (split.CLOSING, split.CAP, split.WALL, split.PADDED, split.KEPT)  # what the split made: it has no surface of its own on the generated outfit
DOMED = (split.CAP, split.PADDED, split.KEPT)  # of those, what rounds a surface on past its edge and is not creased there (`export.added_normals`)
UNDER = {'legl': (split.CAP, split.WALL), 'legr': (split.CAP, split.WALL), 'pelvis': (split.CLOSING,),
         'chest': (split.CLOSING,), 'handl': (split.CAP,), 'handr': (split.CAP,)}  # shaded as the cloth round them (`texture.under`)
ARMHOLE = ('bicepl', 'bicepr')  # the parts closed at a shoulder: their closings lie in the armhole's shadow
SLOTS = ('chest', 'pelvis', 'shoulder', 'bicep', 'forearm', 'hand', 'thigh', 'shin', 'foot')  # the slots a generated outfit fills
TUCKED = ('shoulder',)  # the joints whose closings are brought in under the part beside them (`tucked`): where a sleeve is cut from the torso
TUCK = 0.002  # metres under that part's surface
WORKERS = 4  # processes at most that a bake's parts are reduced, laid out and tinted in side by side (`worked`): the machine is shared
ANKLE_TUCK = 0.25  # a foot's cap starts this share inside its rim: as wide as a boot's shaft, it came out through the front of the trousers above it
ELSEWHERE = 0.01  # of a part's own surface in the colour of a material its slot does not wear: reported from here
BUDGET = {'chest': 16000, 'slot': 5800, 'outfit': 80000, 'texture': 1024}  # doubled 2026-11-25 (user); triangles a chest, another part and a whole outfit may have; texels a side
# (user decision 2026-11-13: the outfit raised from 30,000 to 40,000 for rounded ends; a chest and eleven parts at
# their budgets come to 39,900)
EDGED = ('shin', 'forearm')  # slots whose one closing lies inside what is worn at its end (a boot, a glove) and is drawn as that (`texture.tint_maps`)
HIGHLIGHTS = {'leather': 0.3}  # by kind: the share of its drawn highlights a material keeps (`texture.tint_maps`)
END_BAND = 0.02  # metres: a part over its budget keeps every vertex this near a joint's plane, where its end is measured
SKIN_ROUNDS = 3  # a part sharing its slot with the body's skin is reduced again at most this often, as the skin beside it is counted anew
WHOLE = 'no holes or detached pieces'  # the gate `surface` answers, on the generated outfit as the bake is given it
SEAM = 'seam contract: each end against its tier\'s overlap and envelope'  # the gate `ends` answers, on a body the contract measured
HIDDEN = 'seam contract: every end closed and domed, what closes it hidden at rest and in the design bend'  # the gate `hidden` answers
NOT_BUILT = (SEAM, HIDDEN, 'clearance: no body surface showing at rest',
             WHOLE)  # gates of docs/armorkit/plan.md that `gates` does not check: WHOLE but on a fresh bake, SEAM and HIDDEN but on a measured body
LID_SUNK = 0.05  # metres under the neck's plane the faces that close a collar's rim run down to (`collared`)
COLLAR_GRAIN = 0.003  # metres: a face of the chest is read at points this far apart to tell whether it enters the neck (`collared`)
COLLAR_STEPS = 48  # and at no more than this many along its longest edge
COLLAR_HUG = 0.01  # metres: a face of a collar with its three corners over the neck's plane and nearer the neck than this is cut (`collared`)
COLLAR_TEETH = 8  # times at most the rim left round the neck is read for teeth, and they are taken
UNCUT = {('neck', 'c')}  # the joints the bake leaves whole (`cut`): the neck stays on the chest as its collar
ON_PLANE = 1e-4  # metres: a point this near a joint's plane lies on it, wherever the reduction moved it along the plane
OPEN_LEAST = 0.01  # metres: a part is open on a plane when this much edge or more lies there on one face only. Less is a
# slit where a closing along another cut meets the plane: 6 mm of the chest of Facility Security female at the waist, under its hem
DOME_SLACK = 0.001  # metres: a dome may stand this much farther past its rim than the contract's `domeMost`
CENTRED = 0.015  # metres: the most a chest's vest may lie off the torso bone across (`centred`)
HIDDEN_STEP = 0.003  # a surface is sampled this densely to tell how far a point stands outside it
HIDDEN_NEAR = 0.05  # and only within this of the points measured
HINGES = {'elbow': 1.0, 'knee': -1.0}  # the way along body +Y a hinge's under part swings (`hidden`): a forearm forward, a shin back
THROUGH = 0.001  # metres: the body's own skin kept beside the outfit may stand this far out through it, no farther (`through`)
FACING = 1e-5  # square metres: a part may hold this much of faces the client shows a hole at, no more (`facing`): 0.1 cm²
MIDDLE = 1e-5  # metres: vertices this close stand at one place for a part's middle (`within`)
FACING_PASSES = 8  # times at most a part's faces are read and turned out (`faced_out`): it ends with the first read that finds none
INSIDE = 0.005  # an over end is measured this far inside its joint plane, clear of the cut that made it
REACH = 2.0  # a part's section at a joint counts this many of the heaviest tier's widest envelope radius from the centre, no farther
STEP = 0.003  # an under end's surface is sampled this densely to tell how far past its plane it runs
AXIS = 0.015  # past the plane, what lies this near the joint's axis closes the end in every direction: a cap's pole
ROOM_SLACK = 0.005  # at a torso opening an end may stop this much shorter of the torso over its joint than the split stops it:
# the split reads the torso before its lids, layout and reduction
HOLE = 0.005  # an opening of the generated outfit this long round or longer, at the body's size, is a hole
DEBRIS = 0.001  # square metres: a separate piece of the generated outfit smaller than this that touches nothing else is debris
TOUCH = 0.002  # a piece of the generated outfit this near the rest of it touches it
SWEPT = 0.001  # square metres: crumbs of debris of this much together or less are dropped from the outfit before it is baked (`swept`)
POINT = split.POINT  # metres: two corners of a triangle this near are one point, and the model compiler drops the triangle
KEYS = ('v', 'f', 'uv', 'n', 'rgb', 'covered', 'relief', 'closing', 'cap', 'padded', 'added', 'domed', 'src', 'trimmed')  # what `store` keeps of a part
OPTIONAL = ('pad',)  # and what it keeps when a part has it: parts kept before it existed have none
KEPT, KEPT_KIND = 'baked.json', 'srn-armorkit-baked-parts'  # the list of the parts `store` kept, and its kind
SPLIT_KIND = 'srn-armorkit-split-inputs'  # what `keep_split` writes: what a bake gave the split
WORN_KIND = 'srn-armorkit-split-parts'  # what `keep_parts` writes: the parts the split made, unbaked


def roles(name, made):
    """What the faces of part `name` are drawn as, from what made each (`split.split`, `made`): flags per face.

    `added` are the faces the split made, `domed` those of them that are not creased at their rim. Of the
    added faces, `under` are shaded as the cloth they lie under, vertex by vertex (`texture.under`): a
    thigh's cap and its wall toward the other leg, the pelvis's lids, of which a stride shows a hand's
    breadth, and the chest's closings round each arm, which a lifted arm shows: drawn from their rims, they
    were fans of streaks in the pad's and the sleeve's colours (the Site Guard with its arms up, in the
    client). So is a glove's cap, which a bare forearm shows at the cuff and a bent wrist shows more of:
    drawn flat, it was a pale band round the wrist (Facility Security, in the client). `closing`, `cap` and `padded` are `texture.tint_maps`' flags of the same names for the rest: a
    thigh's wall goes with its cap where it is not `under`.

    An upper arm's cap is none of these and is drawn as it was read, its rim's colours carried to its pole.
    That is how siteguard-male was baked when its armpits were looked at in the client, and it was not what
    was meant: the cap was to be flagged as a closing and darkened with the closings (`ARMHOLE`), and a later
    line of the bake script took it out of them again. The closings alone, darkened, turned the pale strip in
    front of the armpit into a crease, so this is kept as it was seen until the other is tried in the client.

    It was tried on Facility Security's Human pair (2026-11-14): the cap at the shoulder drawn with the
    closings, in the armhole's shadow. Neither body looked different for it with its arms up, and it is not
    kept. The panel a lifted arm shows in the female's armpit, pale and streaked dark, is not the sleeve's
    cap but the chest's closing round the arm (`under`): shaded vertex by vertex as the cloth it lies
    under, it is the vest's shade on one face and the shirt's on the next. The user accepted it as it is
    (2026-11-14, docs/armorkit/plan.md)."""
    made = np.asarray(made, int)
    under = UNDER.get(name, ())
    flat = [kind for kind in (split.CAP, split.WALL, split.PADDED) if kind not in under and not (kind == split.CAP and name in ARMHOLE)]
    return {'added': np.isin(made, ADDED), 'domed': np.isin(made, DOMED), 'under': np.isin(made, under),
            'closing': (made == split.CLOSING) & (split.CLOSING not in under), 'cap': np.isin(made, flat), 'padded': made == split.PADDED}


def to_field(points):
    """Points in the bodies' axes, back in the generated mesh's (`repose.load` turns them the other way)."""
    points = np.asarray(points, float)
    return np.stack([-points[:, 0], points[:, 2], points[:, 1]], axis=1)


def surface(vertices, faces):
    """What the generated outfit, at the body's size, holds of holes and detached pieces: {`holes`: the length
    round each opening of `HOLE` or more, longest first; `debris`: the area of each separate piece smaller than
    `DEBRIS` that stands farther than `TOUCH` from the rest, largest first; `pieces`: how many separate pieces
    it is}. Vertices at one position are one point.

    It is measured on the outfit as it was generated, before it is cut: every opening the cut leaves is made
    on purpose, an over part open on its joint plane with the under part standing in it. A generated outfit is
    one closed surface (a bake drops its crumbs first, `swept`): the Site Guard's first exports had openings up to 9 cm round and dozens of pieces, and
    the one worn has none. A separate piece is not a fault in itself (knee pads 0.6 cm off the trousers, the
    gloves beyond a bare forearm); a small one standing off the rest is: a crumb of 2 to 6 cm² floated in four
    exports of seven, three times in one place by a thigh."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    weld = mesh_ops.weld_ids(vertices, split.WELD)
    edges = np.sort(np.concatenate([weld[faces][:, [0, 1]], weld[faces][:, [1, 2]], weld[faces][:, [2, 0]]]), axis=1)
    edges = edges[edges[:, 0] != edges[:, 1]]
    found, count = np.unique(edges, axis=0, return_counts=True)
    rim = found[count == 1]
    holes = []
    if len(rim):
        at = np.zeros(weld.max() + 1, int)
        at[weld] = np.arange(len(vertices))
        loop = np.asarray(mesh_ops.union_find(int(weld.max()) + 1, rim.tolist()))[rim[:, 0]]
        length = np.linalg.norm(vertices[at[rim[:, 0]]] - vertices[at[rim[:, 1]]], axis=1)
        holes = sorted((float(length[loop == label].sum()) for label in np.unique(loop)), reverse=True)
    _, debris, pieces = loose(vertices, faces)
    return {'holes': [hole for hole in holes if hole >= HOLE], 'debris': debris, 'pieces': pieces}


def loose(vertices, faces):
    """(flags, areas, pieces): per face of a generated outfit at the body's size, whether it is of a crumb of
    debris, a separate piece smaller than `DEBRIS` that stands farther than `TOUCH` from the rest; the area of
    each crumb, largest first; and how many separate pieces the outfit is, vertices at one position being one
    point (`surface`)."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    piece = np.asarray(mesh_ops.union_find(len(faces), split.beside(vertices, faces).tolist()))
    corners = vertices[faces]
    area = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1) / 2
    labels, of = np.unique(piece, return_inverse=True)
    sizes = np.bincount(of.reshape(-1), weights=area)
    flags, debris = np.zeros(len(faces), bool), []

    def sampled(chosen):  # points on the chosen faces no more than `TOUCH` apart
        used, inside = np.unique(faces[chosen], return_inverse=True)
        return measure.surface_points(vertices[used], inside.reshape(-1, 3), TOUCH)

    for label in np.flatnonzero(sizes < DEBRIS):
        mine = of.reshape(-1) == label
        points = sampled(mine)
        low, high = points.min(axis=0) - 2 * TOUCH, points.max(axis=0) + 2 * TOUCH
        near = ~mine & (corners.max(axis=1) >= low).all(axis=1) & (corners.min(axis=1) <= high).all(axis=1)  # the rest's faces round it
        if near.any() and texture.nearest(points, sampled(near), rows=32)[1].min() <= TOUCH:
            continue
        flags |= mine
        debris.append(float(sizes[label]))
    return flags, sorted(debris, reverse=True), int(len(labels))


def swept(vertices, faces, scale=1.0):
    """(vertices, faces, dropped): a generated outfit without its crumbs of debris (`loose`, read at `scale`,
    the outfit's to the body's size), and the area of each dropped at that size, largest first. Only the
    vertices the faces left use are kept. Crumbs of more than `SWEPT` together are left in, for the gate to
    fail (`gates`): that much loose is no crumb, and the export is looked at.

    A crumb floats in most exports (`surface`), and a bake used to fail on one after twenty minutes with
    nothing to be done about it but a new export, of the five a model may have: Facility Security male's
    third held a piece of 2.5 cm² and two specks (2026-11-14). A crumb touches nothing, so nothing shows where
    it was; what is dropped is in the bake's record (`surface`, `dropped`)."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int)
    flags, areas, _ = loose(vertices * scale, faces)
    if not flags.any() or sum(areas) > SWEPT:
        return vertices, faces, []
    used, kept = np.unique(faces[~flags], return_inverse=True)
    return vertices[used], kept.reshape(-1, 3), areas


def ends(parts, bones, body, tier, contract=None, drawn=()):
    """How each end of a baked outfit meets the seam contract (docs/armorkit/seam-contract.md) at tier `tier` on
    body `body`: (report, failures), or None when the contract has no rings of that body.

    At each joint plane, for the parts of both its slots: the under end's section at the plane must lie inside
    the tier's envelope in all 16 directions, the envelope read straight from one direction's radius to the next
    (`seams.standoff`), and in each direction it is found in the end must run past the
    plane, into the over part, by the tier's minimum overlap; the over end's section `INSIDE` short of the
    plane must stand at least as far out as the envelope in each direction it is found in, which also tells it
    is open. The chest at the neck and shoulders and the pelvis at the hips are not measured: the plane cuts the
    torso wall there, not a tube (`measure.TORSO_OPENINGS`), and an under end there is asked to run into the
    torso no deeper than the torso first crosses the joint's axis, less `split.SEAT_GAP` and `ROOM_SLACK`
    (`split.room`): the Human female's shoulder stands less far over her shoulder joint than the contract's
    overlap, even bare. A part with no face at its plane does not reach
    its joint and fails, unless it shares its slot with the body's skin: the body's own part ends there then.
    Only the outfit's faces are measured, never the body's skin beside them.

    The report holds per joint and side the part at each end, the tier it meets (the least an under end fits,
    the greatest an over end opens to; None for none), and in metres how far the under end stands outside
    the envelope at most (`outside`, negative inside) and runs past the plane at least (`past`, against
    `overlap`), and how far the over end stands inside it at most (`inside`, negative outside)."""
    contract = seams.load_contract() if contract is None else contract
    if any(body not in contract['joints'][joint]['bodies'] for joint in seams.JOINTS):
        return None
    report, failures = {}, []
    for joint, spec in seams.JOINTS.items():
        report[joint] = {}
        if joint in drawn:  # cut as the outfit is drawn there, to no envelope: nothing of the contract's to meet (`bake`'s `drawn`)
            continue
        for side in seams.sides(joint):
            letter, paired = ('l', None) if side == 'c' else (side, side)
            point, normal = seams.plane(bones, joint, letter)
            envelope = {t: np.array(seams.envelope(contract, joint, body, t, paired)) for t in registry.TIERS}
            offset = {t: contract['tierOffsets'][str(t)] for t in registry.TIERS}
            here = seams.at(tier, joint)
            ring = envelope[0] - offset[0]
            overlap = {t: seams.overlap(contract, joint, body, t) for t in registry.TIERS}
            limit = REACH * envelope[registry.TIERS[-1]].max()
            row = {}
            under, over = (split.token(spec[key], letter) for key in ('under', 'over'))
            deepest = split.room(*_outfit(parts[over])[:2], point, normal) if joint in measure.TORSO_OPENINGS and over in parts else None
            if deepest is not None:  # an end runs into a torso no deeper than the torso stands over the joint (`split.seat_end`)
                overlap = {t: min(depth, deepest - split.SEAT_GAP - ROOM_SLACK) for t, depth in overlap.items()}
            if under in parts:
                vertices, faces, shared = _outfit(parts[under])
                widest = seams.standoff(seams.section(vertices, faces, point, normal), ring, limit=limit)[0]
                # the end is what the part is open on at the plane before the split closed it, not what else of it the plane
                # passes through: a heavy boot's toe box, 11.7 cm outside the envelope before its shaft (`shaping.opening`)
                skin_of = np.asarray(parts[under].get('skin', np.zeros(len(parts[under]['f']), bool)), bool)  # nor the body's skin beside it
                own = np.asarray(parts[under]['f'])[~_added(parts[under]) & ~skin_of] if 'added' in parts[under] or 'made' in parts[under] else None
                opened = None if own is None else shaping.opening(vertices, own, mesh_ops.weld_ids(vertices, split.WELD), point, normal)
                if opened is not None:
                    turns = np.arange(len(ring)) * 2 * np.pi / len(ring)
                    widest = np.minimum(widest, shaping._around(opened, turns) - ring)
                found = ~np.isnan(widest)
                if found.any():
                    past = _past(*_outfit(parts[under], pads=True)[:2], point, normal, limit)[found]  # a pad's cap runs past the plane too
                    fits = [t for t in registry.TIERS if (widest[found] <= offset[t]).all() and (past >= overlap[t]).all()]
                    outside = widest[found] - offset[here]
                    row['under'] = {'part': under, 'tier': fits[0] if fits else None, 'outside': round(float(outside.max()), 4),
                                    'past': round(float(past.min()), 4), 'overlap': round(float(overlap[here]), 4)}
                    if (outside > 0).any():
                        failures.append(f'{under} at the {joint}: up to {outside.max() * 100:.1f} cm outside the tier {here} envelope, '
                                        f'in {int((outside > 0).sum())} of {seams.DIRECTIONS} directions')
                    if (past < overlap[here]).any():
                        failures.append(f'{under} at the {joint}: {past.min() * 100:.1f} cm past the plane, short of the tier {here} '
                                        f'overlap of {overlap[here] * 100:.1f} cm')
                elif not shared:
                    row['under'] = {'part': under, 'tier': None}
                    failures.append(f'{under} does not reach the {joint} plane')
            if over in parts and joint not in measure.TORSO_OPENINGS:
                vertices, faces, shared = _outfit(parts[over], own=True)
                nearest = seams.standoff(seams.section(vertices, faces, point - INSIDE * normal, normal), ring, limit=limit)[1]
                found = ~np.isnan(nearest)
                if found.any():
                    opens = [t for t in registry.TIERS if (nearest[found] >= offset[t]).all()]
                    inside = offset[here] - nearest[found]
                    row['over'] = {'part': over, 'tier': opens[-1] if opens else None, 'inside': round(float(inside.max()), 4)}
                    if (inside > 0).any():
                        failures.append(f'{over} at the {joint}: up to {inside.max() * 100:.1f} cm inside the tier {here} envelope, '
                                        f'in {int((inside > 0).sum())} of {seams.DIRECTIONS} directions')
                elif not shared:
                    row['over'] = {'part': over, 'tier': None}
                    failures.append(f'{over} does not reach the {joint} plane')
            report[joint][side] = row
    return report, failures


def _collapsed(vertices, faces):
    """How many of the triangles `faces` have two corners within `POINT` of each other."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int).reshape(-1, 3)
    sides = [np.linalg.norm(vertices[faces[:, i]] - vertices[faces[:, (i + 1) % 3]], axis=1) for i in range(3)]
    return int((np.min(sides, axis=0) < POINT).sum()) if len(faces) else 0


def _outfit(part, pads=False, own=False):
    """(vertices, faces, shared) of the outfit's faces of a part: the body's skin beside them left out, and with
    `pads` false a pad over the joint (`pad`) too; with `own`, what the split added as well (`added`): an over
    end is its own surface, and the dome on from its rim (`split.lid`) is none of it."""
    keep = np.ones(len(part['f']), bool)
    for key in ('skin',) + (() if pads else ('pad',)) + (('added',) if own else ()):
        if key in part:
            keep &= ~np.asarray(part[key], bool)
    return part['v'], part['f'][keep], 'skin' in part


def _past(vertices, faces, point, normal, limit):
    """Per direction about a joint, how far a part runs past the plane against its normal, within `limit` of the centre.
    What lies within `AXIS` of the axis counts in every direction: a cap closes on one pole there, and the faces
    round it fall in whichever direction their points happen to lie."""
    height = (np.asarray(vertices, float) - point) @ normal
    faces = faces[height[faces].min(axis=1) < 0]
    depth = np.zeros(seams.DIRECTIONS)
    if not len(faces):
        return depth
    used, inside = np.unique(faces, return_inverse=True)
    points = measure.surface_points(np.asarray(vertices, float)[used], inside.reshape(-1, 3), STEP) - point
    height = points @ normal
    u, v = seams.frame(normal)
    flat = np.stack([points @ u, points @ v], axis=1)
    radius = np.linalg.norm(flat, axis=1)
    keep = (height < 0) & (radius <= limit)
    np.maximum.at(depth, seams.sectors(flat[keep]), -height[keep])
    pole = keep & (radius <= AXIS)
    return np.maximum(depth, -height[pole].min()) if pole.any() else depth


def hidden(parts, bones, body, contract=None, skin=None, left=()):
    """How what the split added to an outfit meets the seam contract's `ends` (version 3) on body `body`:
    (report, failures), or None when the contract has no rings of that body. At each joint the bake cuts (not
    `UNCUT`):

    * Closed. No part is open on the joint's plane but where a pad's half lies on it (`pad`): left open, an
      over end showed the part's inside once a bend turned the under part out of it.
    * Domed. Past the over part's rim, what closes it stands farther past the plane than the rim does on
      average, and no more than the contract's `domeMost` (and `DOME_SLACK`) farther than the rim's farthest
      point: a dome 15 cm past the hip plane, its rim 8 cm, hung below the seat as bulk (Facility Security, 2026-11-13).
    * Hidden at rest. Each point the split added to the under end off the outfit's own surface lies inside another
      of the outfit's parts or no more than the contract's `rest` outside one, and under a slot the brief leaves to
      the body (`left`) inside the body's own skin (`skin`, its parts as `measure.body` reads them, the whole body
      as one): without `skin`, that is not measured. A pad's faces are a plate's and are not measured. Nor is an
      over end's dome here: an over end is at least as wide as the envelope and an under end inside it, so the
      dome's first rings stand out over the under end by contract, as the open end and the flat lid did.
    * Hidden in the bend. Turned about the joint by the contract's design bend (`_turns`), each point of the under
      end past the plane and farther from the joint than the end's own ring on the plane lies inside the over
      part or no more than `bent` outside it. A point within that ring turns within it: a rounded end shows as
      a rounded joint.

    A point belongs to the joint of its part whose centre is nearest it. The report holds per joint and side the
    `over` and `under` parts and, in metres, each part's edge left open on the plane (`open`), how far the over
    part's dome rises past its rim's mean (`rise`) and past its farthest point (`past`), and how far what was
    added stands outside at most as the body stands (`rest`) and turned (`bent`), None where nothing was measured."""
    contract = seams.load_contract() if contract is None else contract
    if any(body not in contract['joints'][joint]['bodies'] for joint in seams.JOINTS):
        return None
    rule, left = contract.get('ends', seams.ENDS), set(left)
    keys = [(joint, side) for joint in seams.JOINTS for side in seams.sides(joint) if (joint, side) not in UNCUT]
    planes, slots, report, failures = {}, {}, {}, []
    for joint, side in keys:
        letter = 'l' if side == 'c' else side
        point, normal = seams.plane(bones, joint, letter)
        widest = np.max(seams.envelope(contract, joint, body, registry.TIERS[-1], None if side == 'c' else side))
        planes[(joint, side)] = (np.asarray(point, float), seams.unit(normal), REACH * float(widest))
        slots[(joint, side)] = tuple(split.token(seams.JOINTS[joint][key], letter) for key in ('over', 'under'))
        report.setdefault(joint, {})[side] = {'over': slots[(joint, side)][0], 'under': slots[(joint, side)][1], 'open': {},
                                              'rise': None, 'past': None, 'rest': None, 'bent': None}
    row = lambda key: report[key[0]][key[1]]
    worse = lambda key, field, value: row(key).update({field: round(max(value, row(key)[field] or 0.0), 4)})
    data = {}
    for name, part in parts.items():
        v, f = np.asarray(part['v'], float), np.asarray(part['f'], int)
        flag = lambda key: np.asarray(part.get(key, np.zeros(len(f), bool)), bool)
        mine = [key for key in keys if name in slots[key]]
        centres = np.array([planes[key][0] for key in mine]).reshape(-1, 3)
        nearest = np.linalg.norm(v[:, None] - centres[None], axis=2).argmin(axis=1) if mine else np.zeros(len(v), int)
        data[name] = {'v': v, 'f': f, 'skin': flag('skin'), 'pad': flag('pad'), 'added': _added(part) & ~flag('skin'), 'joints': mine, 'nearest': nearest}
    others = lambda name: [(data[other]['v'], data[other]['f']) for other in data if other != name]
    body_skin = [tuple(np.asarray(x) for x in mesh) for mesh in (skin or {}).values()]
    for name, part in data.items():  # closed
        v, f = part['v'], part['f']
        loose, face = _open_edges(v, f)
        loose = loose[~(part['pad'] | part['skin'])[face]]  # a pad's half is left open; the body's skin joins by matched rings
        for key in part['joints']:
            point, normal, limit = planes[key]
            along = (v - point) @ normal
            on = (np.abs(along) < ON_PLANE) & (np.linalg.norm(v - point - along[:, None] * normal, axis=1) <= limit)
            edges = loose[on[loose].all(axis=1)]
            length = float(np.linalg.norm(v[edges[:, 0]] - v[edges[:, 1]], axis=1).sum())
            row(key)['open'][name] = round(length, 4)
            if length >= OPEN_LEAST:
                failures.append(f'{name} at the {key[0]}: open on its plane, {length * 100:.1f} cm of edge')
    for key in keys:  # domed
        over = slots[key][0]
        if over not in data:
            continue
        part = data[over]
        v, f, point, normal = part['v'], part['f'], planes[key][0], planes[key][1]
        along = (v - point) @ normal
        here = part['nearest'] == part['joints'].index(key)
        closing, own = _used(v, f, part['added'] & ~part['pad']), _used(v, f, ~part['added'] & ~part['skin'])
        shut = closing & here
        rim = shut & own & (along > -ON_PLANE)
        if not rim.any():
            continue  # nothing the split added closes the part here: no end to dome
        top = float(along[shut].max())  # a flat lid's lies on the plane, and fails as not domed
        rise, past = top - float(along[rim].mean()), top - float(along[rim].max())
        row(key).update(rise=round(rise, 4), past=round(past, 4))
        if rise <= ON_PLANE:
            failures.append(f'{over} at the {key[0]}: not domed, what closes it stands no farther past the plane than its rim')
        if past > rule['domeMost'] + DOME_SLACK:
            failures.append(f'{over} at the {key[0]}: its dome stands {past * 100:.1f} cm past its rim, over the contract\'s {rule["domeMost"] * 100:.1f} cm')
    for name, part in data.items():  # hidden at rest
        v, f = part['v'], part['f']
        added, own = _used(v, f, part['added'] & ~part['pad']), _used(v, f, ~part['added'])
        for index, key in enumerate(part['joints']):
            over, under = slots[key]
            if name != under or (over not in data and over not in left):
                continue  # an over end's dome stands over the under part's narrower end by contract, and `domed` bounds it;
                # with nothing over an under end, nothing hides it
            meshes = body_skin if over in left else others(name)
            points = v[added & ~own & (part['nearest'] == index)]
            if not len(points) or not meshes:
                continue
            outside = ~_inside(points, meshes)
            if outside.any():
                far = _off(points[outside], meshes).max()
                worse(key, 'rest', far)
                if far > rule['rest']:
                    failures.append(f'{name} at the {key[0]}: what the split added stands up to {far * 100:.1f} cm outside the outfit as the body stands')
            else:
                worse(key, 'rest', 0.0)
    for key in keys:  # hidden in the bend
        over, under = slots[key]
        if over not in data or under not in data:
            continue
        point, normal, limit = planes[key]
        part = data[under]
        used = np.unique(part['f'][~part['skin'] & ~part['pad']])
        x = part['v'][used]
        along = (x - point) @ normal
        radial = np.linalg.norm(x - point - along[:, None] * normal, axis=1)
        ring = (np.abs(along) < 1e-3) & (radial <= limit)
        if not ring.any():
            continue
        end = x[(along < -ON_PLANE) & (radial <= limit) & (np.linalg.norm(x - point, axis=1) > radial[ring].max() + rule['bent'])]
        worse(key, 'bent', 0.0)
        middle = (bones['lbicep_g'][:3, 3] + bones['rbicep_g'][:3, 3]) / 2
        bend = float(contract['joints'][key[0]]['bodies'][body]['bend'][contract['designBend']])
        mesh, worst = [(data[over]['v'], data[over]['f'])], None
        for turn in (_turns(key[0], normal, bend, point - middle) if len(end) else ()):
            moved = point + (end - point) @ turn.T
            outside = ~_inside(moved, mesh)
            far = float(_off(moved[outside], mesh).max()) if outside.any() else 0.0
            if far > row(key)['bent']:
                worse(key, 'bent', far)
                worst = turn
        if row(key)['bent'] > rule['bent']:
            failures.append(f'{under} at the {key[0]}: turned {_way(worst, normal)} by {_degrees(worst):.0f} degrees of the design bend\'s '
                            f'{bend:.0f}, its end stands up to {row(key)["bent"] * 100:.1f} cm outside {over}')
    return report, failures


def through(parts, bones):
    """(report, failures): for each part that holds the body's own skin beside the outfit's (`bodyskin.worn`),
    how far that skin stands out through the rest of the part, everything the client draws over it (a
    sleeve's cloth, and the dome closing its end) from outside, each of its vertices read along the ray square
    out from the part's bone (`bones`, the rig) through it (`measure.beyond`, `facing`): its most, in metres,
    0 where none of it does. More than `THROUGH` fails, and so does skin the part covers with faces turned in
    alone, which the client does not draw. The male's sleeves carried to the Human female lay up to 1.6 cm
    inside her arm by the skin kept below their hems, which the user saw through them with her arms raised;
    held clear of it by the sleeve's cloth alone, her arm still stood up to 9 mm through the dome carried
    from the male's armpit; held clear of every face over it, it stood 1.2 cm out of those turned out, which
    a gate counting the faces turned in passed, and the user saw it in the same place each time
    (2026-11-13)."""
    report, failures = {}, []
    for name, part in parts.items():
        if 'skin' not in part:
            continue
        v, f, kept = np.asarray(part['v'], float), np.asarray(part['f'], int), np.asarray(part['skin'], bool)
        cloth = f[~kept]
        if not len(cloth) or not kept.any():
            continue
        start, end = split.bone_line(bones, name)
        skin, axis = v[np.unique(f[kept])], seams.unit(end - start)
        drawn = cloth
        cloth = cloth[measure.round_limb(v, cloth, axis, np.asarray(part['added'], bool)[~kept] if 'added' in part else None)]  # no wall across the limb
        if not len(cloth):  # nothing drawn round the limb: nothing for the skin to stand out through
            report[name] = 0.0
            continue
        outside, _, crossed = measure.beyond(skin, start, axis, v, cloth, facing=True)
        most = max(float(np.nanmax(outside)) if np.isfinite(outside).any() else 0.0, 0.0)
        report[name] = round(most, 4)
        if most > THROUGH:
            failures.append(f'{name}: the body\'s own skin beside it stands up to {most * 100:.1f} cm out through the outfit over it')
        behind = np.flatnonzero(np.isnan(outside) & (crossed >= 0))
        if len(behind) and len(drawn) > len(cloth):
            # Skin whose ray leaves the outfit by a wall across the limb last stands below a hem, in the open, and
            # is covered by nothing: the arm under the hems of Street Casual's second sleeves (2026-11-25).
            last = measure.beyond(skin[behind], start, axis, v, drawn, facing=True)[2]
            behind = behind[measure.round_limb(v, drawn[last], axis)]
        hidden = len(behind)
        if hidden:
            failures.append(f'{name}: {hidden} points of the body\'s own skin beside it are covered only by faces turned in, which the client does not draw')
    return report, failures


def centred(parts, bones, own):
    """(report, failures): how far the chest's vest lies off the torso bone across (`recentre.off_middle`, its half
    bands' mirror centres from a quarter to two thirds of the way from the waist to the neck), on the body whose own
    parts are `own`; more than `CENTRED` fails. None for an outfit with no chest. The Human female's Facility Security
    chest was posed with the median of every generated vertex on the spine, and her vest sat 2 to 3 cm off the
    midline on all ten female bodies; nothing failed, and the user saw the print off the vest's middle in the client
    (2026-12-04). A design drawn off the middle on purpose (a sash, a holster on the chest) would fail here too."""
    if 'chest' not in parts or 'chest' not in own:
        return None
    from . import recentre
    v, f = _outfit(parts['chest'], pads=True)[:2]
    off, found = recentre.off_middle(v, f, bones, own['chest'])
    report = {'off': None if np.isnan(off) else round(off, 4),
              'halves': {f'{band:.2f}': [None if np.isnan(value) else round(value, 4) for value in pair] for band, pair in found.items()}}
    failures = [] if not abs(off) > CENTRED else [f'chest: its vest lies {off * 100:+.1f} cm across from the torso bone, more than {CENTRED * 100:.1f} cm off the midline']
    return report, failures


def within(bones, name, vertices, faces):
    """Per face of part `name`, the point the part lies round there (`measure.seen_through`): the nearest of
    its bone (`split.bone_line`) to the face's middle, or for a part with a bone of one end (the pelvis, a
    hand, a foot), or on a rig without its bone, the middle of the places its faces' vertices stand at, each
    place counted once (`MIDDLE`). Counted per vertex, the middle moved with the copies a texture layout makes
    of the vertices along its charts' edges: the female's own pelvis had its faces turned out round one middle
    before the layout and was read by the gate round another 0.8 cm from it, which failed it on two faces
    lying edge on to both (2026-11-14)."""
    vertices, faces = np.asarray(vertices, float), np.asarray(faces, int).reshape(-1, 3)
    slot = next(slot for slot, spec in registry.SLOTS.items() if name in spec['tokens'])
    line = [bone and bone.format(name[-1]) for bone in split.BONE_ENDS.get(slot, (None, None))]
    if None in line or not set(line) <= set(bones) or not len(faces):
        used = vertices[np.unique(faces)] if len(faces) else np.zeros((1, 3))
        first = np.unique(mesh_ops.weld_ids(used, MIDDLE), return_index=True)[1]  # one vertex per place, as it stands
        return np.tile(used[first].mean(axis=0), (len(faces), 1))
    start, end = split.bone_line(bones, name)
    axis = end - start
    share = np.clip((vertices[faces].mean(axis=1) - start) @ axis / max(float(axis @ axis), 1e-12), 0.0, 1.0)
    return start + share[:, None] * axis


def _enters(vertices, faces, solid, grain):
    """Of `faces`, which enter the closed surface `solid` ((vertices, faces)): a point of the face inside it, of
    points `grain` apart at the most over the face and along its edges. Only faces whose box reaches the
    solid's are read."""
    v, f = np.asarray(vertices, float), np.asarray(faces, int)
    out = np.zeros(len(f), bool)
    if not len(f):
        return out
    corners = v[f]
    near = np.flatnonzero((corners.max(axis=1) >= solid[0].min(axis=0)).all(axis=1) & (corners.min(axis=1) <= solid[0].max(axis=0)).all(axis=1))
    longest = np.linalg.norm(corners[near] - np.roll(corners[near], 1, axis=1), axis=2).max(axis=1) if len(near) else np.zeros(0)
    steps = np.clip(np.ceil(longest / grain).astype(int), 1, COLLAR_STEPS)
    for count in np.unique(steps):
        which = near[steps == count]
        i, j = np.meshgrid(np.arange(count + 1), np.arange(count + 1), indexing='ij')
        keep = i + j <= count
        a, b = i[keep] / count, j[keep] / count
        weights = np.stack([1 - a - b, a, b], axis=1)  # every point of the grid, the corners and the edges with it
        points = np.einsum('pk,fkx->fpx', weights, v[f[which]])
        inside = np.abs(measure.winding(points.reshape(-1, 3), *solid)) >= 0.5
        out[which] = inside.reshape(len(which), -1).any(axis=1)
    return out


def collared(part, neck, point, normal, sunk=LID_SUNK, grain=COLLAR_GRAIN, hug=COLLAR_HUG):
    """(part, how many faces were taken): the chest `part` without those of its own faces that enter the body's
    own `neck` ((vertices, faces)) anywhere (`_enters`, at points `grain` apart) or lie along it, their three
    corners over the neck's plane and nearer than `hug` outside it, and with a face in their
    place from each edge they left open, the rim they closed, down to a new vertex on the neck's axis `sunk`
    under its plane (`point`, unit `normal` toward the head), or half or a quarter as deep where the neck
    holds no more. An edge is read by where its ends lie, so that a seam of the texture through what is
    taken opens none. The new vertex has the middle of the edge's two places on the texture, of their
    normals and of their places on the generated mesh, and the face is flagged as the one that held the
    edge was. A pad's faces and the body's skin beside the cloth are left. A chest nothing of which enters
    the neck comes back as it is.

    A generated outfit is a solid, and what closes its collar is a lid of a few faces as long as the neck is
    wide, corner to corner of the rim (Street Casual on the Human male, the typed trial: 34 faces up to
    12.6 cm long). A first form made each three round its sunk middle: 68 faces more, the chest 67 over its
    budget of triangles; a fan takes about as many faces as the lid had. But the lid was not all that showed.
    A neck leans forward as it rises, the collar drawn for no neck is a roll of cloth in folds one over
    another, and the front of the neck stood through the folds: each fold met the leaning skin on a line of
    its own, a step in from the one under it, and the client showed a flat flap with a notched edge before
    the neck, the same with the lid taken by its faces' middles (typed-6 against typed-8, client,
    2026-11-26), and the same again with the faces that have a corner in the neck taken, or with every
    vertex moved out of it: a face with its three corners outside the neck still crosses the corner of one
    that is a diamond. So every face that enters the neck is taken. Before the neck, too, the collar rose
    2.5 cm up the neck within 7 mm of it, a band of cloth on the skin, plain and flat, whose top met the
    leaning skin in a ragged line (typed-9, client, 2026-11-26). The user chose to cut it back to the
    ribbing: what lies over the neck's plane and along the neck goes with the lid, and the collar ends
    where its roll stands away from the neck. With them, `COLLAR_TEETH` times at
    the most, each face left with two of its edges on the rim: folds cut where they met the neck leave a
    rim in teeth, and the teeth stood before the neck as the flap had. What is left stands clear of the
    neck, the fan falls from that rim into it all round, and the skin meets the fan alone, on one line."""
    v, f = np.asarray(part['v'], float), np.asarray(part['f'], int)
    own = ~np.asarray(part.get('pad', np.zeros(len(f), bool)), bool) & ~np.asarray(part.get('skin', np.zeros(len(f), bool)), bool)
    point, normal = np.asarray(point, float), seams.unit(np.asarray(normal, float))
    neck = (np.asarray(neck[0], float), np.asarray(neck[1], int))
    from .publish import outside
    lid = np.zeros(len(f), bool)
    used = np.unique(f[own])
    along = np.zeros(len(v), bool)
    along[used] = ((v[used] - point) @ normal > 0) & (outside(v[used], neck, near=2 * hug) < hug)
    lid[own] = _enters(v, f[own], neck, grain) | along[f[own]].all(axis=1)
    if not lid.any():
        return part, 0
    for depth in (sunk, sunk / 2, sunk / 4):
        pole = point - depth * normal
        if abs(float(measure.winding(pole[None], *neck)[0])) >= 0.5:
            break
    else:
        return part, 0  # nothing of the neck under its plane to run a face down into
    place = np.unique(np.round(v / split.POINT).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)
    sides = np.unique(np.sort(place[np.stack([f, np.roll(f, -1, axis=1)], axis=2)], axis=2).reshape(-1, 2), axis=0, return_inverse=True)[1].reshape(-1, 3)
    for _ in range(COLLAR_TEETH):  # a face left with two of its three edges on the rim is a tooth of it
        open_ = np.zeros(int(sides.max()) + 1, bool)
        open_[sides[lid].ravel()] = True
        teeth = own & ~lid & (open_[sides].sum(axis=1) >= 2)
        if not teeth.any():
            break
        lid |= teeth
    held = np.flatnonzero(lid)
    ends_ = np.stack([f[held][:, [0, 1, 2]], f[held][:, [1, 2, 0]]], axis=2).reshape(-1, 2)  # each face's three edges, in its winding
    of = np.repeat(held, 3)
    _, first, count = np.unique(np.sort(place[ends_], axis=1), axis=0, return_inverse=True, return_counts=True)
    rim = (count[first.reshape(-1)] == 1) & (place[ends_[:, 0]] != place[ends_[:, 1]])
    ends_, of = ends_[rim], of[rim]
    fresh = len(v) + np.arange(len(ends_))
    out = dict(part)
    out['v'] = np.concatenate([v, np.repeat(pole[None], len(ends_), axis=0)]).astype(np.asarray(part['v']).dtype)
    for key in ('uv', 'src'):
        out[key] = np.concatenate([np.asarray(part[key], float), np.asarray(part[key], float)[ends_].mean(axis=1)])
    mean = np.asarray(part['n'], float)[ends_].sum(axis=1) + 1e-9 * normal
    out['n'] = np.concatenate([np.asarray(part['n'], float), mean / np.linalg.norm(mean, axis=1, keepdims=True)])
    out['f'] = np.concatenate([f[~lid], np.stack([ends_[:, 0], ends_[:, 1], fresh], axis=1)])
    for key in ('added', 'domed', 'trimmed', 'pad', 'skin'):
        if key in part:
            flags = np.asarray(part[key])
            out[key] = np.concatenate([flags[~lid], flags[of]])
    return out, int(lid.sum())


def faced_out(name, vertices, faces, normals, bones):
    """(faces, normals, turned): part `name`'s faces with each the client would show a hole at
    (`measure.seen_through`) turned out, the normal of a vertex only such faces use turned with them, and
    how many were turned. It is read until none is found, `FACING_PASSES` times at most: a face turned out
    may bare another, and a face once turned out is not found again. A vertex's normal is turned once every
    face that uses it has been, in whichever reads: turned only with the faces of one read, the corner two
    faces shared kept its normal when one of them was bared by the other. A part's faces are turned as the
    client sees them and not as their neighbours are wound: the split winds a closing to be seen from
    outside, against the lining it closes, and made one way with its neighbours it would face into the part."""
    faces, normals = np.asarray(faces, int).copy(), np.asarray(normals, float).copy()
    turned, flipped = np.zeros(len(faces), bool), np.zeros(len(normals), bool)
    for _ in range(FACING_PASSES):
        seen = measure.seen_through(vertices, faces, within(bones, name, vertices, faces))
        if not seen.any():
            break
        faces[seen] = faces[seen][:, ::-1]
        turned |= seen
        alone = np.setdiff1d(np.unique(faces[turned]), np.unique(faces[~turned]))
        alone = alone[~flipped[alone]]
        normals[alone], flipped[alone] = -normals[alone], True
    return faces, normals, int(turned.sum())


def facing(parts, bones):
    """(report, failures): per part, the area in square metres of its outfit's faces the client would show a
    hole at (`measure.seen_through`): turned in, bare behind and with nothing close under them. The body's
    own skin beside the outfit is not read, nor counted as what is under a face: skin seen through cloth is
    a hole too. More than `FACING` on a part fails. A bake and a refit turn such faces out (`faced_out`); this
    is what they left, and what parts kept before they did still hold."""
    report, failures = {}, []
    for name, part in parts.items():
        v, f = np.asarray(part['v'], float), np.asarray(part['f'], int)
        f = f[~np.asarray(part.get('skin', np.zeros(len(f), bool)), bool)]
        seen = measure.seen_through(v, f, within(bones, name, v, f))
        corners = v[f[seen]]
        area = float(np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1).sum() / 2)
        report[name] = round(area, 6)
        if area > FACING:
            failures.append(f'{name}: {int(seen.sum())} faces of {area * 1e4:.1f} cm² turned in with nothing behind them, where the client shows a hole')
    return report, failures


def _used(vertices, faces, which):
    """Per vertex, whether a face in `which` uses it or a copy of it at the same point: a baked part is laid out,
    its vertices doubled where the texture's islands meet, so a rim point a cap uses may be a copy of the one
    the outfit's own faces use."""
    weld = mesh_ops.weld_ids(vertices)
    return np.isin(weld, weld[faces[which].ravel()])


def _added(part):
    """Per face of a part, whether the split added it: its `added` flags, or else from what made each face (`made`)."""
    return np.asarray(part['added'], bool) if 'added' in part else np.isin(part['made'], ADDED)


def _open_edges(vertices, faces):
    """(edges, face): the edges of `faces` on one face only, vertices within `split.WELD` of each other being one
    point, as pairs of vertex numbers, and the face each is on."""
    weld = mesh_ops.weld_ids(vertices, split.WELD)
    edges = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    face = np.tile(np.arange(len(faces)), 3)
    key = np.sort(weld[edges], axis=1)
    real = key[:, 0] != key[:, 1]
    edges, face, key = edges[real], face[real], key[real]
    if not len(edges):
        return edges.reshape(0, 2), face
    _, inverse, count = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    single = count[inverse.reshape(-1)] == 1
    return edges[single], face[single]


def _inside(points, meshes):
    """Per point, whether it lies inside one of the closed surfaces `meshes`, (vertices, faces) each: its winding
    number about that surface half a turn or more (`measure.winding`). A surface is asked only about the points
    within its bounds."""
    points, found = np.asarray(points, float), np.zeros(len(points), bool)
    for vertices, faces in meshes:
        vertices = np.asarray(vertices, float)
        low, high = vertices.min(axis=0), vertices.max(axis=0)
        near = ~found & (points >= low).all(axis=1) & (points <= high).all(axis=1)
        if near.any():
            found[near] = np.abs(measure.winding(points[near], vertices, faces)) >= 0.5
    return found


def _off(points, meshes, step=HIDDEN_STEP, near=HIDDEN_NEAR):
    """Per point, how far it stands from the nearest of the surfaces `meshes`, read at points `step` apart within
    `near` of the points; `near` itself where none of them comes that near."""
    points = np.asarray(points, float)
    low, high = points.min(axis=0) - near, points.max(axis=0) + near
    samples = []
    for vertices, faces in meshes:
        corners = np.asarray(vertices, float)[np.asarray(faces, int)]
        close = (corners.max(axis=1) >= low).all(axis=1) & (corners.min(axis=1) <= high).all(axis=1)
        if close.any():
            used, inside = np.unique(np.asarray(faces, int)[close], return_inverse=True)
            samples.append(measure.surface_points(np.asarray(vertices, float)[used], inside.reshape(-1, 3), step))
    if not samples:
        return np.full(len(points), near)
    return np.minimum(texture.nearest(points, np.concatenate(samples))[1], near)


def _way(turn, normal):
    """Which way of the body's (+X its left, +Y its front, +Z up) a turn swings a limb along `normal` most."""
    normal = np.asarray(normal, float)
    turned = turn @ normal
    swing = turned - (turned @ normal) * normal
    axis = int(np.argmax(np.abs(swing)))
    return ('right', 'left', 'back', 'forward', 'down', 'up')[2 * axis + int(swing[axis] > 0)]


def _degrees(turn):
    """How far a turn turns, in degrees."""
    return float(np.degrees(np.arccos(np.clip((np.trace(turn) - 1) / 2, -1.0, 1.0))))


def _turns(joint, normal, bend, out):
    """The turns of an under part about its joint that `hidden` holds its end to, as matrices, by `bend` degrees:
    an upper arm's and a thigh's as the split holds them inside the torso (`split.swung`; `out`, the way from the
    torso to the joint, for an arm); a hinge's (`HINGES`) the one way it bends, by half and all of it; any other
    forward, back and to either side by half and all of it."""
    if joint in ('shoulder', 'hip'):
        return split.swung(normal, bend, out if joint == 'shoulder' else None)
    forward = seams.unit(np.array((0.0, 1.0, 0.0)) - normal[1] * normal)
    across = np.cross(normal, forward)  # turned about this by a positive angle, the under part swings forward
    ways = [(across, HINGES[joint])] if joint in HINGES else [(axis, sign) for axis in (across, forward) for sign in (1.0, -1.0)]
    return [split.rotation(axis, sign * share * bend) for axis, sign in ways for share in (0.5, 1.0)]


def stages(say, clock=time.perf_counter):
    """(mark, seconds): `mark(stage)` says how long the stage just done took, counted from the mark before it
    (or from now), and adds it to `seconds`, {stage: seconds}. A bake takes half an hour and said nothing of
    where it went (user request 2026-11-15)."""
    seconds, last = {}, [clock()]

    def mark(stage):
        now = clock()
        seconds[stage] = round(seconds.get(stage, 0.0) + now - last[0], 1)
        last[0] = now
        say(f'time: {stage} {seconds[stage]:.1f} s')
    return mark, seconds


def worked(jobs, work, workers=1, cache=None, keys=None):
    """(results, fresh): `work(job)` of each of `jobs`, in their order, and the numbers of those worked now.

    `work` is a function of this module and a job what it takes, both of them what a process can be handed:
    with more than one of `workers`, the jobs are worked side by side in that many processes at most, one
    part of an outfit each. A bake of Street Casual took 21 minutes, 16 of them reducing, laying out and
    tinting its ten parts one after another on one core (2026-11-25). A result is a dictionary of arrays.
    With `cache`, a folder, and a key per job (`digest` of all the job is worked from), a result is kept
    there under its key and read instead of worked when it is met again: a change to the cut at the ankles
    leaves most parts of an outfit as they were. A file is written under another name and renamed, and one
    that cannot be read is worked again (`drawn`)."""
    jobs = list(jobs)
    results, todo = [None] * len(jobs), []
    for number in range(len(jobs)):
        path = None if cache is None else Path(cache) / (keys[number] + '.npz')
        if path is not None and path.is_file():
            try:
                with np.load(path) as kept:
                    results[number] = {key: kept[key] for key in kept.files}
                continue
            except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile):
                pass
        todo.append(number)
    if workers > 1 and len(todo) > 1:
        with ProcessPoolExecutor(max_workers=min(workers, len(todo))) as pool:
            fresh = list(pool.map(work, [jobs[number] for number in todo]))
    else:
        fresh = [work(jobs[number]) for number in todo]
    for number, result in zip(todo, fresh):
        results[number] = result
        if cache is not None:
            path = Path(cache) / (keys[number] + '.npz')
            path.parent.mkdir(parents=True, exist_ok=True)
            scratch = path.with_name(f'{keys[number]}.{time.time_ns()}.part')
            with open(scratch, 'wb') as handle:
                np.savez_compressed(handle, **result)
            try:
                scratch.replace(path)
            except OSError:
                scratch.unlink(missing_ok=True)
                if not path.is_file():
                    raise
    return results, set(todo)


def _written(*sources):
    """One name for how something is worked: the text of the modules and functions it is worked by. A cache
    keyed with it finds nothing once any of them has changed."""
    return hashlib.sha256(''.join(Path(source.__file__).read_text(encoding='utf-8') if inspect.ismodule(source) else inspect.getsource(source)
                                  for source in sources).encode()).hexdigest()


def _file(path):
    """A file as a cache's key names it: where it is, how long and when written."""
    found = Path(path).resolve()
    return [str(found), found.stat().st_size, found.stat().st_mtime_ns]


_READERS = {}  # per process: the colour and fine-surface readers of the files a bake reads, opened once


def _colours(path):
    """`read(points)` of a saved colour field (`texture.open_field`), opened once a process."""
    if ('colours', str(path)) not in _READERS:
        field, levels = texture.open_field(path)
        _READERS[('colours', str(path))] = lambda points: texture.read_field(field, levels, points)
    return _READERS[('colours', str(path))]


def _fine(path):
    """`read(points)` of the directions of a generator's high-detail mesh (`texture.normal_field`), read once a process."""
    if ('fine', str(path)) not in _READERS:
        raw_v, raw_f = gltf.positions(path)
        field, levels = texture.normal_field(np.asarray(raw_v), np.asarray(raw_f))
        _READERS[('fine', str(path))] = lambda points: texture.read_field(field, levels, points)
    return _READERS[('fine', str(path))]


def _library(xatlas):
    """The layout library: itself, or loaded from the folder a job names it by (a process is handed no library)."""
    if not isinstance(xatlas, str):
        return xatlas
    if xatlas not in sys.path:
        sys.path.insert(0, xatlas)
    return importlib.import_module('xatlas')


def _laid(job):
    """One part laid out and its maps read (`bake`), as `worked` works it: the layout (`mapping`, `f`, `uv`,
    `size`), its colours and relief per texel and the texels of what the split made."""
    read, read_fine = _colours(job['colours']), _fine(job['raw'])
    pv, pc = job['v'], job['c']
    unit = lambda rows: rows / np.maximum(np.linalg.norm(rows, axis=1, keepdims=True), 1e-12)
    mapping, pf, uv, size = texture.laid_out(_library(job['xatlas']), pv, job['f'], int(job['limit']))
    pv, pc = pv[mapping], pc[mapping]
    rgb, covered, missed = texture.colour_map(uv, pf, pc[:, 3:6], read, size)
    if job['under'].any():
        mine = texture.face_texels(uv, pf, job['under'], size) & covered
        rgb[mine] = texture.soft_map(uv, pf, pc[:, 3:6], read, size)[mine]
    relief, _, lost = texture.normal_map(uv, pf, pc[:, 3:6], unit(pc[:, 6:9]), pv, read_fine, size, added=job['added'])
    return {'mapping': np.asarray(mapping), 'f': np.asarray(pf), 'uv': np.asarray(uv), 'size': np.array(size), 'rgb': rgb, 'covered': covered,
            'relief': relief, 'missed': np.array(missed), 'lost': np.array(lost),
            **{key: texture.face_texels(uv, pf, job[key], size) for key in ('closing', 'cap', 'padded')}}


def _tinted(job):
    """One part's tint texture (`tints`), as `worked` works it: `shades` and `layers`."""
    part, size = job['part'], len(job['part']['rgb'])
    wear = (job['amount'], job['kinds'], *texture.wear_fields(part['uv'], part['f'], part['src'], size, job['span'])) if job['amount'] else None
    shades, layers = texture.tint_maps(
        part['rgb'], part['covered'], job['found'], job['channel'], relief=part['relief'],
        charts=texture.chart_map(part['uv'], part['f'], size), closing=part['closing'], second=job['twice'],
        cap=part['cap'], padded=part['padded'], lit=job['lit'], trim=job['trim'],
        shadow=part['closing'] if job['armhole'] else None, speck=job['speck'], sharpen=texture.SHARPEN, among=job['among'], wear=wear,
        edged=job['edged'], highlights=job['highlights'])
    return {'shades': shades, 'layers': layers}


def _reduced_job(job):
    """One part brought under its budget (`within_budget`), as `worked` works it: no skin of the body's beside it."""
    pv, faces, pc, made, origins, before = _reduced(job['name'], job['v'], job['f'], job['c'], job['made'], job['origins'], job['joints'],
                                                    {tuple(key.split('|')): radius for key, radius in job['radii'].items()}, int(job['budget']), None)
    return {'v': pv, 'f': faces, 'c': pc, 'made': made, 'origins': origins, 'before': np.array(before)}


def bake(document, mesh, colours, raw, body_pack, xatlas, body='pmh0', tier=2, say=lambda *_: None, body_textures=None, capture=None,
         mark=None, workers=1, cache=None, resume=None, drawn=()):
    """(parts, bones, whole): a generated outfit as the parts body `body` wears, each with its maps, and what
    it holds of holes and detached pieces (`surface`, at the body's size).

    `document` is the outfit's brief (`brief.load`), `mesh` its exported mesh, `colours` its saved colour
    field and `raw` the generator's own high-detail mesh, whose relief the normal maps are read from.
    `body_pack` is the folder of the body's models, `xatlas` the loaded layout library, `tier` the seam tier
    the outfit is cut at. `parts` maps a part's token to its laid-out mesh (`v`, `f`, `uv`, `n`), its colours
    and relief per texel (`rgb`, `covered`, `relief`), the texels `tint_maps` is told about (`closing`, `cap`,
    `padded`), flags per face (`added`, `domed`), the brief's material of each face that is no plate's
    (`trimmed`, -1 elsewhere) and where each vertex lies on the generated mesh (`src`). `bones` is the body's
    rig. `say` is told how each stage went.

    A slot the brief leaves to the body (`bare`) gets no part: what the outfit has there, a glove's cuff
    past the wrist, is cut off on the joint's plane. In a slot the brief shares with the body's skin
    (`skin`) the part also holds the body's own part where the outfit shows it, with its textures
    (`bodyskin.worn`); `body_textures` is the folder of the body's material files and maps. With `capture`, a file
    path, what the split is given is kept there too (`keep_split`). `mark` is the caller's count of its stages
    (`stages`): given, this bake's stages are added to it, and are in the record `run` writes.

    The parts are reduced and laid out side by side in `workers` processes, and with `cache`, a folder, each
    part's reduction and maps are kept there and read again while nothing they are made from has changed
    (`worked`). With `resume`, the file an earlier bake of this mesh on this body at this tier kept what it
    gave the split in (`capture`), the mesh is not read, fitted or measured again and `mesh` may be None:
    the bake goes on from the split, as the code now cuts it. What was measured for the split then is not
    measured again: a bake after a change to the fit or to what is measured takes the mesh.

    At the joints `drawn` names, the outfit is cut on the plane and its two ends are left as it is drawn
    there, brought to no envelope. A heavy boot is as long again before the ankle as the envelope is wide:
    brought to it at any tier, Street Casual's boots were moved by 9 cm and more at the plane, a collar round
    the ankle with the closing's colour showing under it (user, 2026-11-25: cut where it fits the rig). The
    two parts fit each other as they were drawn, and no other set's part at that joint."""
    count = len(document['materials'])
    require(not document.get('skin') or body_textures is not None, "An outfit that shows the body's skin on a part needs the folder of the body's textures")
    mark = stages(say)[0] if mark is None else mark
    if resume is not None:
        given = kept_split(resume)
        require('bake' in given, f'{resume} was kept by a bake that could not be gone on from: bake the mesh once more with --capture')
        require(given['body'] == body and given['tier'] == tier,
                f"{resume} was kept for {given['body']} at tier {given['tier']}, not {body} at tier {tier}")
        kept = given.pop('bake')
        mats, metals, brief_of, whole = np.asarray(kept['mats']), list(kept['metals']), np.asarray(kept['brief_of']), kept['whole']
        tones = np.asarray(kept['tones'])
        bones, guards, contract = given['bones'], given['guards'], seams.load_contract()
        v, f, columns = given['vertices'], given['faces'], given['columns']
        read = _colours(colours)
        mark('read the kept split inputs')
    else:
        bones, skin = measure.body(body_pack, body)
        source, faces = repose.load(mesh)
        held = repose.solidity(source, faces)
        require(held >= repose.SOLID, f'{mesh} is a hollow shell, not a solid (it holds {held:.3f} of a ball with its surface, a solid outfit about 0.25): '
                'export it again with a lower --fill, which closes larger openings')
        source, faces, crumbs = swept(source, faces, repose.outfit_joints(source, faces, repose.body_joints(bones, skin))[1]['scale'])
        if crumbs:
            say('debris dropped, cm²:', [round(area * 1e4, 2) for area in crumbs])
        read = _colours(colours)
        as_read, shown = texture.mesh_materials(to_field(source), faces, read, count, faint=brief.faint(document))
        as_read, on_mesh = np.asarray(as_read), brief.worn(document, shown)
        metals = [k for k, material in enumerate(on_mesh) if material['kind'] == 'metal']
        kinds = np.asarray(texture.trimmed(source, faces, as_read, metals))  # a line of metal too narrow for a plate goes to what it lies on
        say('trims', int((kinds != as_read).sum()), 'faces')
        tones = shown['tones']
        mark('read the mesh and its materials')
        listed = [material['name'] for material in document['materials']]
        brief_of = np.array([listed.index(material['name']) for material in on_mesh] + [-1])
        carried = repose.onto_body(source, faces, bones, skin, materials=kinds, padded=''.join(document.get('pads', [])))
        whole = {**surface(source * carried['scale'], faces), 'dropped': crumbs}
        say('surface', whole)
        mark('fit to the body')
        v, f, source = carried['vertices'], carried['faces'], carried['source']
        in_field = to_field(source)
        contract = seams.load_contract()
        joints = {name: matrix[:3, 3] for name, matrix in bones.items()}
        keys = [(joint, side) for joint in seams.JOINTS for side in seams.sides(joint)]
        radii = {key: float(np.max(seams.envelope(contract, key[0], body, tier, None if key[1] == 'c' else key[1]))) for key in keys}
        # the seat stays on the pelvis, cut where the body's own pelvis ends, and each thigh ends just inside its envelope
        seat = {('hip', side): {'reach': measure.seat(skin, *seams.plane(bones, 'hip', side), side), 'briefs': True,
                                'ring': np.asarray(seams.envelope(contract, 'hip', body, tier, side), float) - shaping.MARGIN,
                                'bend': float(contract['joints']['hip']['bodies'][body]['bend'][contract['designBend']])} for side in 'lr'}
        # the upper arm leaves the chest where the body's own does, and ends just inside its envelope
        arms = {('shoulder', side): {'line': measure.armhole(skin, *seams.plane(bones, 'shoulder', side), side),
                                     'ring': np.asarray(seams.envelope(contract, 'shoulder', body, tier, side), float) - shaping.MARGIN,
                                     'bend': float(contract['joints']['shoulder']['bodies'][body]['bend'][contract['designBend']])} for side in 'lr'}
        overlaps = {key: float(seams.overlap(contract, key[0], body, tier)) + (shaping.DEEPER if key[0] in shaping.TUBES or key in seat or key in arms else 0.0)
                    for key in keys}
        # the posed normals, and the positions and normals on the generated mesh, ride through the cut
        columns = np.concatenate([export.vertex_normals(v, f), in_field, export.vertex_normals(in_field, f)], axis=1)
        mats, read_as = kinds[carried['origin']], as_read[carried['origin']]
        guards = {(joint, side): flags for joint in split.GUARDS for side in 'lr'
                  for flags in [split.guard(v, f, mats, joints, joint, side, read=read_as)] if flags is not None}
        say('pads', {key: int(flags.sum()) for key, flags in guards.items()})
        given = {'vertices': v, 'faces': f, 'columns': columns, 'joints': joints, 'radii': radii, 'overlaps': overlaps,
                 'reaches': split.reaches(v, f, joints, radii, sleeves=carried['sleeves']), 'sleeves': carried['sleeves'], 'guards': guards,
                 'seat': seat, 'arms': arms, 'bones': bones, 'body': body, 'tier': tier, 'left': sorted(left_to_body(document)),
                 'shared': sorted(shared_with_body(document))}
        if capture is not None:  # with what the bake itself goes on from past the split (`resume`)
            keep_split({**given, 'bake': {'mats': mats, 'metals': metals, 'brief_of': brief_of, 'whole': whole, 'tones': np.asarray(tones)}}, capture)
            say('split inputs kept in', capture)
        mark('measure the split')
    given['drawn'] = sorted(drawn)
    result, made, origins = cut(given, contract)
    mark('split')
    own_part = functools.lru_cache(maxsize=None)(lambda name: bodyskin.body_part(body_pack, body_textures, body, name, bones))  # read once a bake
    beside = {name: lambda pv, pf, slot=slot, name=name: skin_beside(own_part(name), bones, slot, name, pv, pf)
              for slot in document.get('skin', []) for name in registry.SLOTS[slot]['tokens'] if name in result}
    result = within_budget(result, made, origins, given['joints'], given['radii'], beside, left_to_body(document), say, workers, cache)
    mark('reduce')
    unit = lambda rows: rows / np.maximum(np.linalg.norm(rows, axis=1, keepdims=True), 1e-12)
    seen_at = None  # the material the outfit shows at each of its vertices, read once
    parts, jobs, rest = {}, [], {}
    left = left_to_body(document)
    # a process is handed the folder the layout library is in, not the library: one that names none is worked here
    where = str(Path(xatlas.__file__).parent) if workers > 1 and getattr(xatlas, '__file__', None) else None
    for name, (pv, pf, pc) in result.items():
        if name in left:  # the body's: what the outfit has there is cut off on the joint's plane, and no map is made of it
            say(f'{name}: left to the body, {len(pf)} faces of the outfit cut off')
            continue
        pf, turned_n, turned = faced_out(name, pv, pf, pc[:, :3], bones)  # before the layout, the maps and the body's skin beside it
        if turned:
            lone = (turned_n != pc[:, :3]).any(axis=1)  # a vertex only faces turned out use: its normals turn with them
            pc = np.concatenate([turned_n, pc[:, 3:6], np.where(lone[:, None], -pc[:, 6:9], pc[:, 6:9])], axis=1)
            say(f'{name}: {turned} faces turned out, which the client would have shown a hole at')
        role = roles(name, made[name])
        pad = pad_flags(made[name], origins[name], guards)  # the seam gate leaves a pad over a joint out
        of_face = np.where(origins[name] >= 0, mats[np.maximum(origins[name], 0)], -1)  # per face: its material, -1 for what the split made
        bare = (of_face >= 0) & ~np.isin(of_face, metals)  # a face that is no plate's shows no plate
        if role['under'].any():  # the cloth of the part's commonest material, where the outfit shows that colour
            if seen_at is None:
                seen_at = texture.labels(np.asarray(read(columns[:, 3:6])[0], float)[:, :3], tones)
            main = np.bincount(of_face[of_face >= 0]).argmax()
            cloth = np.zeros(len(v), bool)
            cloth[f[mats == main]] = True
            only, near = texture.under(pv, pf, made[name], v, cloth & (seen_at == main), kind=UNDER[name])
            pc = pc.copy()
            pc[only, 3:9] = columns[near, 3:9]
        # a part that shares its texture with the body's skin gets a quarter of it (`bodyskin.worn`): laid out larger, its maps would be halved again
        jobs.append({'v': pv, 'f': pf, 'c': pc, 'limit': BUDGET['texture'] // (2 if name in shared_with_body(document) else 1),
                     **{key: role[key] for key in ('under', 'added', 'closing', 'cap', 'padded')}})
        rest[name] = (role, pad, bare, of_face)
    how = _written(texture, gltf, _laid, _colours, _fine, _library) if cache is not None and jobs else None
    library = Path(xatlas.__file__).parent.name if getattr(xatlas, '__file__', None) else getattr(xatlas, '__name__', type(xatlas).__name__)
    keys = [digest(how, job, _file(colours), _file(raw), library) for job in jobs] if cache is not None else None
    laid, fresh = worked([{**job, 'colours': str(colours), 'raw': str(raw), 'xatlas': where or xatlas} for job in jobs], _laid, workers if where else 1,
                         None if cache is None else Path(cache) / 'layout', keys)
    for number, (name, (role, pad, bare, of_face)) in enumerate(rest.items()):
        job, got = jobs[number], laid[number]
        mapping, size = got['mapping'], int(got['size'])
        pv, pc = job['v'][mapping], job['c'][mapping]
        parts[name] = {'v': pv, 'f': got['f'], 'uv': got['uv'], 'n': unit(pc[:, :3]), 'rgb': got['rgb'], 'covered': got['covered'], 'relief': got['relief'],
                       **{key: got[key] for key in ('closing', 'cap', 'padded')},
                       'added': role['added'], 'domed': role['domed'], 'src': pc[:, 3:6], 'trimmed': np.where(bare, brief_of[of_face], -1), 'pad': pad}
        say(f"{name}: {size} px, {len(got['f'])} faces, covered {got['covered'].mean():.0%}, no colour {int(got['missed'])}, no normal {int(got['lost'])}"
            + ('' if cache is None else ', laid out now' if number in fresh else ', read from the cache'))
    mark('lay out, colour and relief')
    # what the torso wears over a sleeve is drawn as the sleeve's cloth, with the sleeve's closings
    if 'chest' in parts:
        first = texture.materials(np.concatenate([part['rgb'][part['covered']] for part in parts.values()]), len(brief.baked(document)),
                                  faint=brief.faint(document))
        chest = parts['chest']
        seen = np.where(chest['covered'], texture.labels(chest['rgb'].reshape(-1, 3), first['tones']).reshape(chest['covered'].shape), -1)
        others = texture.edge_materials(seen, texture.face_texels(chest['uv'], chest['f'], made['chest'] == split.CLOSING, len(chest['rgb'])))
        for name in ARMHOLE:
            if name in parts:
                part, size = parts[name], len(parts[name]['rgb'])
                shows = texture.face_materials(part['uv'], part['f'], part['rgb'], part['covered'], first, size)
                over = texture.overlaid(part['v'], part['f'], shows, made[name] == split.CLOSING, others)
                part['closing'] = texture.face_texels(part['uv'], part['f'], (made[name] == split.CLOSING) | over, size)
    parts = skinned(parts, document, body_pack, body_textures, body, bones, say, own_part)
    parts = tucked(parts, bones, say=say)
    mark("sleeve closings and the body's skin")
    return parts, bones, whole


def cut(given, contract=None):
    """The split as a bake runs it, on what `bake` gives it (`keep_split`): (parts, made, origins) as `split.split`
    returns them and fills them in. Each end at a tube joint is shaped to the contract (`ends.shaper`), the hips
    are cut on the body's seat and the shoulders on its armhole, and the neck is left whole. An end under a
    slot the brief leaves to the body lies on the body's skin and is shaped skin-tight (`ends.BARE`), its cap
    stepping in under the skin at the plane (`ends.TUCK`)."""
    contract = seams.load_contract() if contract is None else contract
    made, origins = {}, {}
    bare = bare_joints(given)
    result = split.split(given['vertices'], given['faces'], given['columns'], given['joints'], given['radii'], given['overlaps'],
                         reaches=given['reaches'], whole=UNCUT, made=made, sleeves=given['sleeves'], guards=given['guards'],
                         origins=origins, shape=shaping.shaper(given['bones'], contract, given['body'], given['tier'], given['guards'],
                                               joints=tuple(joint for joint in shaping.TUBES if joint not in given.get('drawn', ())), bare=bare),
                         deep=shaping.TUBES, seat=given['seat'], arms=given['arms'], tucks={**{('ankle', side): ANKLE_TUCK for side in 'lr'}, **{key: shaping.TUCK for key in bare}}, kept=tuple(given.get('kept', LEFTOVER)),
                         ends=contract.get('ends'))
    return result, made, origins


def bare_joints(given):
    """The (joint, side) pairs of the shaped joints (`ends.TUBES`) whose over slot the brief leaves to the body
    (`given['left']`): an end under one lies on the body's own skin."""
    left = set(given.get('left', ()))
    return {(joint, side) for joint in shaping.TUBES for side in seams.sides(joint)
            if split.token(seams.JOINTS[joint]['over'], 'l' if side == 'c' else side) in left}


def skin_beside(own, bones, slot, name, vertices, faces):
    """How many faces of the body's own part `name` (`own`, `bodyskin.body_part`) `bodyskin.worn` keeps beside
    an outfit's part (`vertices`, `faces`) in a slot the brief shares with the body's skin."""
    start, end = split.bone_line(bones, name)
    return int(bodyskin.shown(own['v'], own['f'], vertices, faces, start, end).sum())


def welded(points, faces, which):
    """`faces` with the vertices at one place (`POINT`) made one, the first of them, and the faces that leaves
    with two corners at one point dropped: (faces, which), `which` cut down alike."""
    group = mesh_ops.weld_ids(points, POINT)
    first = np.full(int(group.max()) + 1, len(points))
    np.minimum.at(first, group, np.arange(len(points)))
    faces = first[group][np.asarray(faces, int)]
    whole = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 2] != faces[:, 0])
    return faces[whole], np.asarray(which)[whole]


def within_budget(result, made, origins, joints, radii, beside=None, left=(), say=lambda *_: None, workers=1, cache=None):
    """The split's parts (`cut`), each part over its triangle budget (`BUDGET`) brought under it (`reduce`).

    `made` and `origins` are the split's flags per face of each part and are cut down to the faces kept.
    Nothing the split made (closings, caps, walls, gussets) loses a vertex, nor the outfit within `END_BAND`
    of a joint's plane, where the seam contract measures its ends; inside a cap a vertex may go where the
    rest cannot reach the budget, but none on the cap's rim. `beside[name](vertices, faces)` counts the body's
    own faces a part in a slot shared with the body's skin will hold (`skin_beside`): they count against its
    budget, and the part is reduced again until the two fit. Parts in `left` (the body's) are not reduced.
    Facility Security, exported at 17,000 faces, was worn at 29,396 triangles, within the whole outfit's
    budget, with seven parts over theirs: the legs carry the cargo pockets, straps and guards (2026-11-13).

    A part still over its budget then (one cut from a dense mesh, whose closings and caps are as dense as its
    rims) is reduced as a whole, what the split made too: a point on a joint's plane goes only along its line
    on the plane, its rim or where its cap meets it, so its ends stay on their planes (`reduce`'s `lines`). Its
    vertices at one place are made one first (`welded`): a lid's fan has a middle vertex per point of its line.
    The ring of an under end on its plane loses no point in any pass, a cap's included: where the ring is
    dented, a chord left by a point taken out stands outside the curve, and the end's section, which the seam
    contract measures there, stood up to a millimetre outside the envelope (Facility Security with domes,
    2026-11-13). A reduced part keeps no triangle with two corners at one point.

    The parts with none of the body's skin beside them are reduced side by side in `workers` processes, and with
    `cache`, a folder, kept there and read again while nothing they are reduced from has changed (`worked`)."""
    beside, out = beside or {}, {}
    budget_of = lambda name: BUDGET['chest'] if name == 'chest' else BUDGET['slot']
    alone = [name for name, (pv, pf, pc) in result.items() if name not in left and name not in beside and len(pf) > budget_of(name)]
    jobs = [{'name': name, 'v': result[name][0], 'f': result[name][1], 'c': result[name][2], 'made': made[name], 'origins': origins[name],
             'joints': joints, 'radii': {'|'.join(key): radius for key, radius in radii.items()}, 'budget': budget_of(name)} for name in alone]
    how = _written(reduce, split, seams, _reduced, _reduced_job, welded) if cache is not None and jobs else None
    done, _ = worked(jobs, _reduced_job, workers, None if cache is None else Path(cache) / 'reduce',
                     [digest(how, job) for job in jobs] if cache is not None else None)
    done = dict(zip(alone, done))
    for name, (pv, pf, pc) in result.items():
        count = beside.get(name)
        held = 0 if name in left or count is None else count(pv, pf)  # the body's faces beside the part as it stands, counted anew as it is cut down
        if name in left or len(pf) + held <= budget_of(name):
            out[name] = (pv, pf, pc)
            continue
        if name in done:
            kept, faces, columns, made[name], origins[name], before = (done[name][key] for key in ('v', 'f', 'c', 'made', 'origins', 'before'))
            before = int(before)
        else:
            kept, faces, columns, made[name], origins[name], before = _reduced(name, pv, pf, pc, made[name], origins[name], joints, radii, budget_of(name), count)
        out[name] = (kept, faces, columns)
        say(f'{name}: reduced from {before} to {len(faces)} faces for its budget of {budget_of(name)}')
    return out


def _reduced(name, pv, pf, pc, made, origins, joints, radii, budget, count):
    """One part over its triangle budget brought under it (`within_budget`): (vertices, faces, columns, made,
    origins, the faces it had). `count(vertices, faces)` counts the body's own faces beside it, or is None."""
    count = count or (lambda *_: 0)
    held = count(pv, pf)
    own = np.zeros(len(pv), bool)
    own[pf[made == split.OWN].ravel()] = True
    added = np.zeros(len(pv), bool)
    added[pf[made != split.OWN].ravel()] = True
    capped = np.zeros(len(pv), bool)
    ended = np.isin(made, (split.CAP, split.KEPT))  # a cap, or the leftover an end is made of (`split.kept_end`)
    capped[pf[ended].ravel()] = True
    capped &= ~own & ~np.isin(np.arange(len(pv)), pf[~ended & (made != split.OWN)].ravel())
    planes = split.planes(joints)
    near, lines, ring = np.zeros(len(pv), bool), np.zeros(len(pv), np.int64), np.zeros(len(pv), bool)
    for bit, (key, (point, normal)) in enumerate(planes.items()):
        unit = seams.unit(normal)
        along = (pv - point) @ unit
        inside = np.linalg.norm((pv - point) - along[:, None] * unit, axis=1) < 2 * radii[key]
        near |= (np.abs(along) < END_BAND) & inside
        on_plane = (np.abs(along) < split.WELD) & inside
        # an under end's ring on its plane stays whole: where the ring is dented, a point taken out along it left a
        # chord standing outside the curve, and the end's section up to a millimetre outside the seam contract's
        # envelope (Facility Security with domes, 2026-11-13); an over end is measured inside its plane
        if split.token(seams.JOINTS[key[0]]['under'], 'l' if key[1] == 'c' else key[1]) == name:
            ring |= on_plane
        else:
            lines |= np.where(on_plane, np.int64(1) << bit, np.int64(0))
    before, kept, faces, which = len(pf), np.arange(len(pv)), pf, np.arange(len(pf))
    for locked, on in (((added & ~capped) | (near & ~capped) | ring, None), ((added & ~capped) | (near & own) | ring, None), (ring, lines)):
        if on is not None:  # the split builds one vertex per point of a line where its closings meet: made one, they reduce
            faces, which = welded(pv[kept], faces, which)
        for _ in range(SKIN_ROUNDS):
            if len(faces) + held <= budget:
                break
            again, faces, inner = reduce.reduce(pv[kept], faces, budget - held, locked[kept], None if on is None else on[kept])
            kept, which = kept[again], which[inner]
            held = count(pv[kept], faces)
        if len(faces) + held <= budget:
            break
    corners = pv[kept][faces]
    whole = np.linalg.norm(corners - np.roll(corners, 1, axis=1), axis=2).min(axis=1) >= POINT  # no area: the compiler drops it
    faces, which = faces[whole], which[whole]
    return pv[kept], faces, pc[kept], made[which], origins[which], before


def pad_flags(made, origins, guards):
    """Per face of a part, whether it is a pad over a joint: what the split carried round under one (`PADDED`)
    and the faces cut from a pad's own (`guards`, flags per face of the mesh split). The seam gate leaves
    them out."""
    pad = np.asarray(made) == split.PADDED
    for flags in guards.values():
        pad |= (np.asarray(origins) >= 0) & np.asarray(flags, bool)[np.maximum(origins, 0)]
    return pad


def keep_split(given, path):
    """Write what a bake gave the split (`cut`) to `path`, one .npz file with no pickled objects in it."""
    arrays = {}
    skeleton = _flat(given, arrays)
    np.savez_compressed(path, kind=np.array(SPLIT_KIND), skeleton=np.array(json.dumps(skeleton)), **arrays)
    return path


def kept_split(path):
    """What `keep_split` wrote, as it was given."""
    with np.load(path, allow_pickle=False) as data:
        require('kind' in data and str(data['kind']) == SPLIT_KIND, f'{path} holds no split inputs kept by a bake')
        return _unflat(json.loads(str(data['skeleton'])), data)


def resplit(capture, contract=None, body_pack=None, workers=1, cache=None):
    """The split run again with the code as it stands on what a bake kept (`keep_split`), in seconds where the bake
    takes minutes: (parts, report). `parts` maps each part a bake would bake (none the brief leaves to the body)
    to its `v`, `f`, `made` (what made each face: `split.OWN`, `split.CLOSING` and so on) and `pad` (`pad_flags`).
    The report holds the seconds the split took, the triangles of each part, those with two corners at one
    point (`gates`), and the seam contract's measure of every end (`ends`, `seams`) and of what closes it
    (`hidden`, with the seconds that took) with their `failures`; given `body_pack`, the folder of the body's
    models, what an end next to a slot left to the body added is measured against the body's skin too. Nothing
    is laid out, coloured or written: the gates of a written outfit are `run`'s."""
    given = kept_split(capture)
    given.pop('bake', None)  # what a bake goes on from past the split (`bake`'s `resume`)
    began = time.monotonic()
    result, made, origins = cut(given, contract)
    left, shared = set(given.get('left', ())), set(given.get('shared', ()))
    result = within_budget(result, made, origins, given.get('joints'), given.get('radii'), left=left, workers=workers, cache=cache)  # the body's skin beside a part is not counted here
    seconds = time.monotonic() - began
    parts = {name: {'v': pv, 'f': faced_out(name, pv, pf, np.zeros((len(pv), 3)), given['bones'])[0], 'made': made[name],
                    'pad': pad_flags(made[name], origins[name], given['guards'])}
             for name, (pv, pf, _) in result.items() if name not in left}
    for name in shared & set(parts):  # a part that shares its slot with the body's skin ends where the body's part does (`ends`)
        parts[name]['skin'] = np.zeros(len(parts[name]['f']), bool)
    collapsed = {name: _collapsed(part['v'], part['f']) for name, part in parts.items()}
    failures = [f'{name}: {count} triangles with two corners at one point, which the model compiler drops' for name, count in collapsed.items() if count]
    joined = ends(parts, given['bones'], given['body'], given['tier'], contract, given.get('drawn', ()))
    began = time.monotonic()
    skin = None if body_pack is None else measure.body(body_pack, given['body'])[1]
    covered = hidden(parts, given['bones'], given['body'], contract, skin, left)
    faced = facing(parts, given['bones'])
    report = {'seconds': round(seconds, 2), 'triangles': {name: int(len(part['f'])) for name, part in parts.items()},
              'collapsed': {name: count for name, count in collapsed.items() if count},
              'seams': None if joined is None else joined[0], 'hidden': None if covered is None else covered[0],
              'hiddenSeconds': round(time.monotonic() - began, 2), 'facing': faced[0],
              'failures': failures + ([] if joined is None else joined[1]) + ([] if covered is None else covered[1]) + faced[1]}
    return parts, report


def keep_parts(parts, path):
    """Write the parts `resplit` made to one .npz file: `<part>__v`, `<part>__f`, `<part>__made` and `<part>__pad`."""
    np.savez_compressed(path, kind=np.array(WORN_KIND), **{f'{name}__{key}': part[key] for name, part in parts.items()
                                                           for key in ('v', 'f', 'made', 'pad')})
    return path


def _flat(value, arrays):
    """`value` as JSON, its arrays put in `arrays` under names of their own; tuples, sets and keys that are not
    strings are kept as what they were."""
    if isinstance(value, np.ndarray):
        name = f'a{len(arrays)}'
        arrays[name] = value
        return {'array': name}
    if isinstance(value, dict):
        return {'dict': [[_flat(key, arrays), _flat(item, arrays)] for key, item in value.items()]}
    if isinstance(value, (list, tuple, set, frozenset)):
        kind = 'list' if isinstance(value, list) else 'tuple' if isinstance(value, tuple) else 'set'
        return {kind: [_flat(item, arrays) for item in (sorted(value, key=repr) if kind == 'set' else value)]}
    if isinstance(value, np.generic):
        value = value.item()
    require(value is None or isinstance(value, (bool, int, float, str)), f'Split inputs hold a {type(value).__name__}, which is not kept')
    return {'value': value}


def _unflat(skeleton, arrays):
    (kind, value), = skeleton.items()
    if kind == 'array':
        return np.asarray(arrays[value])
    if kind == 'dict':
        return {_unflat(key, arrays): _unflat(item, arrays) for key, item in value}
    if kind in ('list', 'tuple', 'set'):
        items = [_unflat(item, arrays) for item in value]
        return items if kind == 'list' else tuple(items) if kind == 'tuple' else set(items)
    return value


def left_to_body(document):
    """The parts of the slots the brief leaves to the body (`bare`): `bake` makes none of them."""
    return {name for slot in document.get('bare', []) for name in registry.SLOTS[slot]['tokens']}


def shared_with_body(document):
    """The parts of the slots the brief shares with the body's skin (`skin`)."""
    return {name for slot in document.get('skin', []) for name in registry.SLOTS[slot]['tokens']}


def over_own_skin(part, name, bones, most=None):
    """(part, moved): `part`, holding the body's own skin beside the outfit's (`bodyskin.worn`), with the outfit
    pushed out over that skin where the skin stands out through it by more than the gate lets it (`through`,
    `THROUGH`), as a refit pushes a sleeve out over another body's arm (`refit.over_skin`), and how far it
    moved at most, in metres: 0 for a part that passes as it is, which is left as it is. Nothing within
    `END_BAND` of either end of the part's bone moves, where the seam contract measures its ends: pushed out
    whole, the sleeves stood up to 4 mm outside the shoulder's envelope. Faces the push bared from behind are
    turned out (`faced_out`). A loose short sleeve hangs off the arm on its outside and lies against it on
    the side toward the torso, where the cut from the torso leaves it: the arm kept beside Street Casual's
    sleeves stood 1.7 and 2.4 cm out through them under the armpit (2026-11-24)."""
    if not through({name: part}, bones)[1]:
        return part, 0.0
    from . import refit  # refit reads this module
    start, end = split.bone_line(bones, name)
    v, axis = np.asarray(part['v'], float), seams.unit(end - start)
    along = (v - start) @ axis
    held = refit.over_skin(part, start, end, fixed=(along < END_BAND) | (along > float((end - start) @ axis) - END_BAND), most=refit.OVER_MOST if most is None else most)
    cloth = ~np.asarray(held['skin'], bool)
    faces, normals = np.asarray(held['f'], int).copy(), held['n']
    faces[cloth], normals, _ = faced_out(name, held['v'], faces[cloth], normals, bones)
    return {**held, 'f': faces.astype(np.asarray(part['f']).dtype), 'n': normals}, float(np.linalg.norm(np.asarray(held['v'], float) - v, axis=1).max())


def tucked(parts, bones, contract=None, joints=TUCKED, say=lambda *_: None):
    """`parts` with the closings at `joints` brought in under the part beside them, where they stood out past it
    as the body stands; a part with none that did is the one given.

    A closing is a fan across a cut, from the cut's line to its middle, rounded out toward the joint. Round
    a close sleeve the line is all but flat and the fan lies inside the two parts it parts. A loose sleeve's
    cut runs through the folds the shirt hangs in before the armpit, the fan bridges them, and the chest's
    lid over its armhole stood 2.1 cm out in front of Street Casual's left sleeve, in plain sight; the
    sleeve's own, toward the torso, 1.1 cm off the chest's side, which failed `hidden` (2026-11-25).

    At each of the joints, a vertex only what the split added uses (not a pad's, not the body's skin) that
    lies outside every other part and more than half the contract's `rest` from the nearest of them is set
    `TUCK` under that nearest surface, read as `hidden` reads it. In the part under the joint that is every
    such vertex, the ones `hidden` measures as the body stands; in the part over it only those of its flat
    closings, since its dome stands out over the under part by contract. The line itself, the outfit's own
    edge, stays. What closes a part keeps closing it: its faces now run from the edge in under the other
    part, as cloth that is sewn to it would."""
    rule = (seams.load_contract() if contract is None else contract).get('ends', seams.ENDS)
    parts = dict(parts)
    planes = {(joint, side): np.asarray(seams.plane(bones, joint, 'l' if side == 'c' else side)[0], float)
              for joint in seams.JOINTS for side in seams.sides(joint) if (joint, side) not in UNCUT}
    slots = {key: tuple(split.token(seams.JOINTS[key[0]][end], 'l' if key[1] == 'c' else key[1]) for end in ('over', 'under')) for key in planes}
    for key in (key for key in planes if key[0] in joints and all(name in parts for name in slots[key])):
        for under, name in enumerate(slots[key]):
            part = parts[name]
            v, f = np.asarray(part['v'], float), np.asarray(part['f'], int)
            flag = lambda field: np.asarray(part.get(field, np.zeros(len(f), bool)), bool)
            flat = _added(part) & ~flag('pad') & ~flag('skin') & (~flag('domed') | bool(under))
            mine = [other for other in planes if name in slots[other]]
            here = np.linalg.norm(v[:, None] - np.array([planes[other] for other in mine])[None], axis=2).argmin(axis=1) == mine.index(key)
            which = np.flatnonzero(_used(v, f, flat) & ~_used(v, f, ~flat) & here)
            others = [(np.asarray(parts[other]['v'], float), np.asarray(parts[other]['f'], int)) for other in parts if other != name]
            if not len(which) or not others:
                continue
            which = which[~_inside(v[which], others)]
            if not len(which):
                continue
            low, high = v[which].min(axis=0) - HIDDEN_NEAR, v[which].max(axis=0) + HIDDEN_NEAR
            samples = []
            for vertices, faces in others:
                corners = vertices[faces]
                close = (corners.max(axis=1) >= low).all(axis=1) & (corners.min(axis=1) <= high).all(axis=1)
                if close.any():
                    used, inside = np.unique(faces[close], return_inverse=True)
                    samples.append(measure.surface_points(vertices[used], inside.reshape(-1, 3), HIDDEN_STEP))
            if not samples:
                continue
            samples = np.concatenate(samples)
            index, far = texture.nearest(v[which], samples)
            out = (far > rule['rest'] / 2) & (far < HIDDEN_NEAR)  # farther than that from every part, nothing is near to go under
            if not out.any():
                continue
            to = samples[index[out]]
            before, v = v, v.copy()
            v[which[out]] = to + TUCK * (to - v[which[out]]) / far[out, None]
            # Two points brought to one place leave a triangle with two corners at one point, which the model compiler
            # drops (three of an upper arm's, 2026-11-25): the corners of such a triangle go a share of the way back to
            # where they were, a larger one until none is left, and all of it at the last.
            for share in (0.05, 0.1, 0.2, 0.4, 1.0):
                corners = v[f]
                thin = np.linalg.norm(corners - np.roll(corners, 1, axis=1), axis=2).min(axis=1) < 2 * POINT
                back = np.intersect1d(np.unique(f[thin]), which[out])
                if not len(back):
                    break
                v[back] = v[back] + share * (before[back] - v[back])
            parts[name] = {**part, 'v': v.astype(np.asarray(part['v']).dtype)}
            say(f'{name} at the {key[0]}: {int(out.sum())} points of what closes it brought in under the outfit beside it, from up to {far[out].max() * 100:.1f} cm outside')
    return parts


def skinned(parts, document, body_pack, body_textures, body, bones, say=lambda *_: None, own_part=None, most=None):
    """The baked parts with the body's own part beside the outfit's in each slot the brief shares with the
    body's skin (`skin`, `bodyskin.worn`). `own_part(name)`, if given, is the body's part as already read;
    `most(name)`, if given, how far its outfit may be pushed out over that skin (`over_own_skin`): a refit's
    to a wider body, more than a Human's."""
    parts = dict(parts)
    for slot in document.get('skin', []):
        for name in registry.SLOTS[slot]['tokens']:
            if name in parts:
                own = own_part(name) if own_part else bodyskin.body_part(body_pack, body_textures, body, name, bones)
                start, end = split.bone_line(bones, name)
                parts[name], moved = over_own_skin(bodyskin.worn(parts[name], own, start, end, BUDGET['texture']), name, bones, most(name) if most else None)
                if moved:
                    say(f'{name}: pushed out up to {moved * 100:.1f} cm over the body\'s own skin beside it')
                say(f'{name}: {int(parts[name]["skin"].sum())} of the body\'s {len(own["f"])} faces beside the outfit\'s, {len(parts[name]["rgb"])} px')
    return parts


def store(parts, folder, document=None, tier=None, drawn=None):
    """Keep `bake`'s parts in `folder`, a file per part, for `stored`.

    The parts are listed in `baked.json`, written last: a folder used again for an outfit with fewer parts
    still holds the files of the parts it no longer has, and read by what lies in it, a second tint gave
    the new outfit the old one's shoulder pads. The list is taken away first, so a store that stops halfway
    leaves nothing `stored` would read. With it are the slots `document`, the brief the parts were baked
    from, leaves to the body and shares with its skin (`declared`): the parts alone do not show a slot left
    to the body that the brief no longer leaves, since that slot has no part either way. `tier` is the tier the
    parts' ends were cut at, one or a mapping by joint (`seams.at`), and is listed with them: a refit shapes the
    ends for another body at that tier. Left unsaid it was tier 2 for every refit, and Street Casual, cut at
    tier 3 with its shoulders and waist at 1, came to the Human female 1.2 cm outside the envelope all round
    the waist (2026-11-25). `drawn` names the joints the outfit was cut at as drawn, to no envelope (`bake`), and
    is listed likewise where a tier is: a refit shaped those ends to the other body's envelope all the same, and
    Street Casual's boots came to the Human female with their shafts drawn in to a peak (user, 2026-11-26)."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / KEPT).unlink(missing_ok=True)
    for name, part in parts.items():
        np.savez(folder / (name + '.npz'), **{key: part[key] for key in KEYS + tuple(key for key in OPTIONAL + bodyskin.KEYS if key in part)})
    slots = {key: sorted((document or {}).get(key, [])) for key in ('bare', 'skin')}
    (folder / KEPT).write_text(json.dumps({'schemaVersion': 1, 'kind': KEPT_KIND, 'parts': list(parts), **slots, **({} if tier is None else {'tier': tier, 'drawn': sorted(drawn or ())})}, indent=1) + '\n',
                               encoding='utf-8', newline='\n')


def listing(folder):
    """The list `store` wrote in `folder`, checked: its `parts`, and its `bare` and `skin` slots, none for parts
    kept before the list held them."""
    folder = Path(folder)
    require((folder / KEPT).is_file(), f'{folder} holds no baked parts: it has no {KEPT}')
    listed = json.loads((folder / KEPT).read_text(encoding='utf-8'))
    named = lambda value: isinstance(value, list) and all(isinstance(name, str) for name in value)
    require(isinstance(listed, dict) and listed.get('kind') == KEPT_KIND and listed.get('schemaVersion') == 1
            and named(listed.get('parts')) and listed['parts'] and all(named(listed.get(key, [])) for key in ('bare', 'skin')),
            f'{folder / KEPT} is no list of baked parts')
    tier = listed.get('tier')
    require(tier is None or tier in registry.TIERS or (isinstance(tier, dict) and 'default' in tier and set(tier) <= {'default', *seams.JOINTS}
                                                       and all(value in registry.TIERS for value in tier.values())),
            f'{folder / KEPT} names no tier the parts were cut at: {tier}')
    require(named(listed.get('drawn', [])) and set(listed.get('drawn', [])) <= set(seams.JOINTS), f'{folder / KEPT} names joints cut as drawn that are none')
    return {'parts': listed['parts'], **{key: listed.get(key, []) for key in ('bare', 'skin')},
            **({} if tier is None else {'tier': tier, 'drawn': sorted(listed.get('drawn', []))})}


def declared(folder):
    """{'bare': slots, 'skin': slots}: what the brief the parts in `folder` were baked from left to the body and
    shared with its skin (`store`)."""
    listed = listing(folder)
    return {key: set(listed[key]) for key in ('bare', 'skin')}


def stored(folder, names=None):
    """The parts `store` last kept in `folder`: those its list names, and no other file there; with `names`,
    only those of them, each of which it must hold."""
    folder = Path(folder)
    listed = listing(folder)
    names = listed['parts'] if names is None else list(names)
    require(set(names) <= set(listed['parts']), f'{folder} holds no {", ".join(sorted(set(names) - set(listed["parts"])))}: '
                                                 f'it holds {", ".join(sorted(listed["parts"]))}')
    require(all((folder / (name + '.npz')).is_file() for name in names), f'{folder} lacks a part its {KEPT} lists')
    parts = {name: dict(np.load(folder / (name + '.npz'))) for name in names}
    require(all(set(KEYS) <= set(part) for part in parts.values()), f'{folder} holds a file that is no baked part')
    return parts


def _fits(parts, document):
    """Whether `parts` fill the slots `document` gives the outfit: none in a slot it leaves to the body, and a
    part holding the body's skin exactly in the slots it shares with the skin."""
    return not left_to_body(document) & set(parts) and \
        {name for name, part in parts.items() if 'skin' in part} == shared_with_body(document) & set(parts)


def combine(sources, folder, document):
    """{part: the folder it came from}: one outfit's parts, kept apart in several folders (`store`), kept
    together in `folder` with the slots `document`, the brief the outfit is tinted by, leaves to the body and
    shares with its skin, for `bake --kept` to tint, write and gate as one. `sources` holds (folder, [part])
    pairs; each part comes from the folder that names it, and once. The Human female's Facility Security was
    her own chest and the male's other parts carried to her (`refit`), two folders tinted as one outfit
    (2026-11-14). `folder` is a fresh one: kept parts are not written over. Each source must have been kept
    for the brief's own slots (`declared`), as `bake --kept` asks of one folder: a part's ends are shaped by
    the slots left to the body when it was baked, and its folder's slots are not written over the brief's."""
    folder, parts, origin = Path(folder), {}, {}
    slots = {key: set(document.get(key, [])) for key in ('bare', 'skin')}
    require(not folder.exists() or (folder.is_dir() and not any(folder.iterdir())), f'{folder} is not an empty folder: parts are combined into a fresh one')
    for source, names in sources:
        require(names, f'Name the parts to take from {source}')
        require(declared(source) == slots, f"{source} holds parts baked for other slots left to the body or shared with its skin than the brief's: bake or refit them for it")
        for name in names:
            require(name not in origin, f'{name} is named from {origin.get(name)} and from {source}: take each part from one folder, once')
            origin[name] = str(Path(source))
        parts.update(stored(source, names))
    require(_fits(parts, document), "The parts named are baked for other slots left to the body or shared with its skin than the brief's")
    cut = [(found['tier'], found['drawn']) for found in (listing(source) for source, _ in sources) if 'tier' in found]  # none listed: kept before tiers were
    require(all(tier == cut[0] for tier in cut), f'The folders hold parts cut at different tiers or drawn joints ({cut}): refit them at one (`refit --tier`, `--tier-at`, `--as-drawn`)')
    store(parts, folder, document, *(cut[0] if cut else ()))
    return origin


def digest(*given):
    """One name for all of `given`, for `tints`' cache: arrays by their type, shape and bytes, dictionaries by
    their sorted items, lists and tuples item by item, anything else as it prints."""
    total = hashlib.sha256()

    def feed(value):
        if isinstance(value, dict):
            total.update(b'{')
            for key in sorted(value, key=repr):
                feed(key), feed(value[key])
            total.update(b'}')
        elif isinstance(value, (list, tuple)):
            total.update(b'[')
            for item in value:
                feed(item)
            total.update(b']')
        elif isinstance(value, np.ndarray):
            total.update(f'<{value.dtype} {value.shape}>'.encode())
            total.update(np.ascontiguousarray(value).tobytes())
        else:
            total.update(repr(value).encode() + b';')
    feed(given)
    return total.hexdigest()


def drawn(cache, key, draw):
    """(shades, layers) of one part: read from the folder `cache` under `key` where it holds them, else
    drawn (`draw()`) and, with a cache, kept there. A file is written under another name and renamed, so
    that bakes running side by side never read half of one; one that cannot be read is drawn and written again, and a rename
    refused because another bake has kept the same file and it is being read leaves that one in place."""
    if cache is None:
        return draw()
    path = Path(cache) / (key + '.npz')
    if path.is_file():
        try:
            with np.load(path) as held:
                return held['shades'], held['layers']
        except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile):
            pass  # a file cut short or damaged is drawn again and written over, not left to stop every bake that meets it
    shades, layers = draw()
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = path.with_name(f'{key}.{time.time_ns()}.part')  # np.savez adds .npz to a name without it
    with open(scratch, 'wb') as handle:
        np.savez_compressed(handle, shades=shades, layers=layers)
    try:
        scratch.replace(path)
    except OSError:  # Windows refuses the rename while a bake beside this one reads the file another has just kept there
        scratch.unlink(missing_ok=True)
        if not path.is_file():
            raise
    return shades, layers


def tints(parts, document, speck=texture.SPECK, cache=None, say=lambda *_: None, workers=1):
    """({part: (shades, layers)}, record): the tint texture of every part of a baked outfit, for `export.tint`.

    The materials are found over the whole outfit and told which of the brief's each is (`brief.worn`); a
    material's garments are told apart by where they are worn (`texture.worn_second`), and what the split
    made is drawn at the outfit's lit shades (`texture.lit_shades`). `record` holds the materials as found,
    in the order of the texels' numbers, their channels and lit shades, the colour the brief suggests each is
    worn in where it gives one (`suggested`), and how worn the outfit was drawn (`wear`) where it was: a brief
    with `wear` has its own surface mottled, scuffed on its raised edges and darkened in its creases
    (`texture.wear_fields`, `texture.tint_maps`), in patches read on the generated outfit, so they run on from
    part to part of one generation and are the same on every body the outfit is carried to.

    A part is tinted in the materials its slot wears and no other, where the brief's materials list their
    `slots` (`brief.on`, `texture.tint_maps`' `among`). Where `ELSEWHERE` or more of a part's own surface has the
    colour of a material its slot leaves out, the part is named with that share in the material's record
    (`elsewhere`) and said: a tab the image added, or a slot missing from the list (the flaps of Street
    Casual's hip pockets were drawn as shirt until the pelvis was listed, 2026-11-25).

    The parts are taken in the order of their names, whatever order they are given in: the materials are
    found on a sample of the texels as they come, and a fresh bake and its stored parts tinted again would
    else differ by a shade here and there.

    `cache` names a folder that keeps each part's texture under a name made of everything it is drawn from
    (`digest`: the part's maps and layout, the outfit's materials and lit shades, the wear, the layers' numbers
    and the texture module's own text, so a change to how textures are drawn finds nothing). A part met again with all of
    that the same is read instead of drawn. An outfit carried to another body (`refit`) keeps its maps, so
    of Facility Security's 12 parts 10 are the same textures on all the bodies of a gender, and drawing
    them is most of what a bake of kept parts takes (155 of 221 s, 2026-11-15). The parts the cache does not
    hold are drawn side by side in `workers` processes (`worked`)."""
    count, parts = len(brief.baked(document)), {name: parts[name] for name in sorted(parts)}
    size = lambda part: len(part['rgb'])
    found = texture.materials(np.concatenate([part['rgb'][part['covered']] for part in parts.values()]), count, faint=brief.faint(document))
    worn = brief.worn(document, found, cut=True)  # the brief's material for each the colours show: its kind is the brief's to say
    kinds = [material['kind'] for material in worn]  # what each is: how it wears
    tints = [brief.tinted(material) for material in worn]  # and the kind whose channels it is tinted on, another's where the brief says so
    channel = brief.channels(worn)  # two channels per material: its garments are told apart by where they are worn, or the one it names
    slot_of = {token: slot for slot in SLOTS for token in registry.SLOTS[slot]['tokens']}
    own = {name: ~part['added'] & ~part.get('skin', np.zeros(len(part['f']), bool)) for name, part in parts.items()}  # the outfit's own surface: not the split's, not the body's
    start = np.cumsum([0] + [len(part['src']) for part in parts.values()])
    seen = {name: texture.face_materials(part['uv'], part['f'], part['rgb'], part['covered'], found, size(part)) for name, part in parts.items()}
    second = texture.worn_second(np.concatenate([part['src'] for part in parts.values()]),
                                 np.concatenate([part['f'][own[name]] + start[i] for i, (name, part) in enumerate(parts.items())]),
                                 np.concatenate([seen[name][own[name]] for name in parts]),
                                 np.concatenate([[slot_of[name]] * int(own[name].sum()) for name in parts]), tints)
    at = np.cumsum([0] + [int(own[name].sum()) for name in parts])
    listed = [material['name'] for material in document['materials']]
    here = {listed.index(material['name']): k for k, material in enumerate(worn)}  # the brief's material, as the texels number it
    lit = texture.lit_shades(np.concatenate([part['rgb'][part['covered'] & ~part['closing'] & ~part['cap']] for part in parts.values()]), found)
    written = hashlib.sha256(Path(texture.__file__).read_bytes()).hexdigest() if cache is not None else None  # how textures are drawn
    amount = float(document.get('wear', 0))
    span = float(np.ptp(np.concatenate([part['src'] for part in parts.values()]), axis=0).max()) if amount else None  # the outfit's height, as generated
    tinted, elsewhere, jobs, keys = {}, {}, {}, {}
    for i, (name, part) in enumerate(parts.items()):
        rows = np.zeros((len(part['f']), count), bool)
        rows[own[name]] = second[at[i]:at[i + 1]]
        twice = texture.face_texels(part['uv'], part['f'], texture.added_second(part['v'], part['f'], part['added'], rows), size(part))
        trim = np.full(part['covered'].shape, -1)
        for material in (material for material in np.unique(part['trimmed'][part['trimmed'] >= 0]) if int(material) in here):  # none of an unworn material's
            trim[texture.face_texels(part['uv'], part['f'], part['trimmed'] == material, size(part))] = here[int(material)]
        among = np.array([brief.on(material, slot_of[name]) for material in worn])  # the materials worn on this part's slot
        require(among.any(), f'{name}: no material of the brief is worn on the {slot_of[name]}; the slots of its materials leave it out')
        if not among.all():  # what the colours alone would have read there: a slot left out of a list by mistake shows here
            surface = part['covered'] & ~part['closing'] & ~part['cap']
            read = np.bincount(texture.labels(part['rgb'][surface], found['tones']), minlength=count) / max(int(surface.sum()), 1)
            for k in np.flatnonzero(~among & (read >= ELSEWHERE)):
                elsewhere.setdefault(worn[k]['name'], {})[name] = round(float(read[k]), 3)
                say(f'{name}: {read[k]:.0%} of it has the colour of {worn[k]["name"]}, which is not worn on the {slot_of[name]} and is drawn as what is')
        jobs[name] = {'part': {key: part[key] for key in ('rgb', 'covered', 'relief', 'uv', 'f', 'src', 'closing', 'cap', 'padded')}, 'found': found,
                      'channel': channel, 'twice': twice, 'lit': lit, 'trim': trim, 'armhole': name in ARMHOLE, 'speck': speck, 'among': among,
                      'amount': amount, 'kinds': kinds, 'span': span, 'edged': slot_of[name] in EDGED,
                      'highlights': [HIGHLIGHTS.get(material['kind']) for material in worn]}
        keys[name] = None if cache is None else digest(
            written, export.LAYERS, part['rgb'], part['covered'], found, channel, part['relief'], part['uv'], part['f'], part['closing'], twice,
            part['cap'], part['padded'], lit, trim, name in ARMHOLE, speck, texture.SHARPEN, amount, kinds, part['src'] if amount else None, span, among, jobs[name]['edged'], jobs[name]['highlights'])
    missing = [name for name in parts if cache is None or not (Path(cache) / (keys[name] + '.npz')).is_file()]
    ahead = dict(zip(missing, worked([jobs[name] for name in missing], _tinted, workers)[0])) if workers > 1 and len(missing) > 1 else {}
    for name, part in parts.items():
        fresh = []  # whether it was drawn: `drawn` reads it where the cache holds it whole

        def drawing(name=name, fresh=fresh):
            fresh.append(True)
            made = ahead[name] if name in ahead else _tinted(jobs[name])
            return made['shades'], made['layers']
        tinted[name] = drawn(cache, keys[name], drawing)
        if cache is not None:
            say(f'{name}: texture {"kept in" if fresh else "read from"} the cache')
        tinted[name] = bodyskin.tinted(part, tinted[name])  # the body's skin keeps its own shade and layer
    record = {'materials': [{'name': material['name'], 'kind': material['kind'], 'channels': list(channel[k]),
                             'colour': np.round(found['colours'][k] * 255).astype(int).tolist(), 'lit': round(float(lit[k]), 1),
                             **({'tint': material['tint']} if 'tint' in material else {}),
                             **({'elsewhere': elsewhere[material['name']]} if material['name'] in elsewhere else {}),
                             **({'suggested': material['suggested']} if 'suggested' in material else {})}
                            for k, material in enumerate(worn)], **({'wear': amount} if amount else {})}
    return tinted, record


def write(folder, parts, tinted, bones, body, number):
    """Write every part of a baked outfit as number `number` on `body`: {part: model name}.

    `<folder>/ascii` gets the models as ASCII and their tint textures, `<folder>/resources` the tint textures
    again, the normal maps and the material files that bind them: what a pack takes, once the
    models are compiled into it (`export.compile_models`)."""
    ascii_dir, resources = Path(folder) / 'ascii', Path(folder) / 'resources'
    for made in (ascii_dir, resources):
        made.mkdir(parents=True, exist_ok=True)
    models = {}
    for name, part in parts.items():
        # closings and caps are lit as surfaces of their own
        v, f, n, uv = export.added_normals(part['v'], part['f'], part['added'], part['n'], part['uv'], domed=part['domed'])
        models[name] = export.write_part(ascii_dir, body, name, number, (v, f, uv, n), bones, tinted[name])
        if 'skin_at' in part:  # the body's normal map is already at half its size or less, and its roughness is a map
            texture.write_relief(resources, models[name], part['relief'], rough=part['skin_rough'] / 255)
        else:
            texture.write_relief(resources, models[name], part['relief'])
        shutil.copyfile(ascii_dir / (models[name] + '.plt'), resources / (models[name] + '.plt'))
    return models


def gates(parts, models, resources, packs=(), whole=None, joined=None, covered=None, skin=None, faced=None, middle=None):
    """The automatic gates of docs/armorkit/plan.md that can be checked on one written outfit: a report.

    Budgets: the triangles of each part, the chest's own and the whole outfit's, and the texels a side of
    each texture (`BUDGET`), and no triangle with two corners at one point (`POINT`). Names: no model of the outfit is one a pack in `packs` already holds (their
    length is checked as they are made, `registry.model_name`). Texture closure: every model has its tint
    texture and its material file in `resources`, and the map the material file names is there. `failures`
    lists what did not pass, `notBuilt` the gates of the plan this does not check yet: a pass here is not
    the plan's. With `whole`, what `surface` found on the generated outfit, a hole of `HOLE` or more round
    and a crumb of debris fail too, and the report holds it as `surface`; parts tinted again from a kept
    folder come without it, and that gate stays under `notBuilt`. With `joined`, what `ends` found, each end
    that misses the seam contract fails, and the report holds it as `seams`; on a body the contract has no
    rings of, that gate stays under `notBuilt`. So it is with `covered`, what `hidden` found, as `hidden`.
    With `skin`, what `through` found, the body's skin standing out through the outfit beside it fails too,
    and the report holds it as `through`; with `faced`, what `facing` found, a part with faces the client
    shows a hole at, as `facing`; with `middle`, what `centred` found, a chest off the midline, as `centred`."""
    resources, failures = Path(resources), []
    faces = {name: int(len(part['f'])) for name, part in parts.items()}
    for name, number in faces.items():
        limit = BUDGET['chest'] if name == 'chest' else BUDGET['slot']
        if number > limit:
            failures.append(f'{name}: {number} triangles, over the budget of {limit}')
    if sum(faces.values()) > BUDGET['outfit']:
        failures.append(f'the outfit: {sum(faces.values())} triangles, over the budget of {BUDGET["outfit"]}')
    for name, part in parts.items():
        if len(part['rgb']) > BUDGET['texture']:
            failures.append(f'{name}: a texture of {len(part["rgb"])} texels a side, over the budget of {BUDGET["texture"]}')
        collapsed = _collapsed(*_outfit(part, pads=True)[:2])  # the outfit's faces: the body's skin beside them is the body's
        if collapsed:  # the seam gate would still measure them, though nothing of them shows or compiles
            failures.append(f'{name}: {collapsed} triangles with two corners at one point, which the model compiler drops')
    for name, model in models.items():
        for pack in packs:
            if (Path(pack) / (model + '.mdl')).exists():
                failures.append(f'{model}: {pack} holds a model of that name')
        if not (resources / (model + '.plt')).is_file():
            failures.append(f'{model}: no tint texture')
        material = resources / (model + '.mtr')
        if not material.is_file():
            failures.append(f'{model}: no material file')
        else:
            named = [line.split()[1] for line in material.read_text(encoding='ascii').splitlines() if line.startswith('texture') and len(line.split()) > 1]
            failures += [f'{model}: its material file names {image}, which is not there' for image in named if not (resources / (image + '.tga')).is_file()]
    if whole is not None:
        failures += [f'the generated outfit: an opening {hole * 100:.1f} cm round' for hole in whole['holes']]
        failures += [f'the generated outfit: a piece of {piece * 1e4:.1f} cm² standing apart from the rest' for piece in whole['debris']]
    if joined is not None:
        failures += joined[1]
    if covered is not None:
        failures += covered[1]
    if skin is not None:
        failures += skin[1]
    if faced is not None:
        failures += faced[1]
    if middle is not None:
        failures += middle[1]
    checked = {WHOLE: whole is not None, SEAM: joined is not None, HIDDEN: covered is not None}
    return {'passed': not failures, 'failures': failures, 'triangles': {**faces, 'outfit': sum(faces.values())},
            'texels': {name: int(len(part['rgb'])) for name, part in parts.items()},
            **({} if whole is None else {'surface': whole}), **({} if joined is None else {'seams': joined[0]}),
            **({} if covered is None else {'hidden': covered[0]}), **({} if skin is None else {'through': skin[0]}),
            **({} if faced is None else {'facing': faced[0]}), **({} if middle is None else {'centred': middle[0]}), 'notBuilt': [gate for gate in NOT_BUILT if not checked.get(gate)]}


def run(document, output, body_pack, number, *, mesh=None, colours=None, raw=None, xatlas=None, kept=None, body='pmh0', tier=2,
        packs=(), game=None, resources=(), say=lambda *_: None, body_textures=None, capture=None, tint_cache=None, workers=1, cache=None,
        resume=None, drawn=()):
    """Bake one outfit into `output` and check it: the record, also written as `<output>/bake.json`.

    With `mesh`, `colours`, `raw` and `xatlas` the outfit is baked (`bake`) and, where `kept` names a folder,
    stored there; without them the parts stored in `kept` are tinted and written again, if they were baked
    with the slots the brief leaves to the body or shares with its skin. `body_textures` is
    the folder of the body's material files and maps, for a brief that shows the body's skin. `packs` are the pack
    folders a model's name may not clash with. With `game`, the game's install folder, the models are
    compiled into `<output>/resources` (`export.compile_models`, with `resources` to look animations up in):
    the models of this run and no other. An output folder used before still holds the models written then,
    under another number or for parts the outfit no longer has, and they are neither in the record nor gated.
    `capture`, with a fresh bake, is the file what the split is given is kept in (`keep_split`, `resplit`).
    `tint_cache` is a folder `tints` keeps each part's texture in and reads it from when nothing it is drawn
    from has changed. `workers` are the processes the parts are worked in side by side and `cache` the folder a
    part's reduction, maps and, with no `tint_cache`, texture are kept in between bakes (`worked`). With
    `resume`, a file an earlier bake kept with `capture`, the bake goes on from the split and takes no `mesh`
    (`bake`)."""
    fresh = [colours, raw, xatlas] if resume is not None else [mesh, colours, raw, xatlas]
    require(resume is None or mesh is None, 'A bake that goes on from kept split inputs reads no mesh: give one or the other')
    require(capture is None or mesh is not None, 'Split inputs are kept from a fresh bake: parts tinted again are split already')
    require(all(given is not None for given in fresh) or (kept is not None and resume is None and all(given is None for given in fresh)),
            'Bake an outfit from its mesh, colour field, raw mesh and the layout library, or tint the parts kept in a folder again')
    tint_cache = tint_cache if tint_cache is not None or cache is None else Path(cache) / 'tint'
    mark, seconds = stages(say)
    own = None
    if mesh is not None or resume is not None:
        parts, bones, whole = bake(document, mesh, colours, raw, body_pack, xatlas, body, tier, say, body_textures, capture, mark=mark,
                                   workers=workers, cache=cache, resume=resume, drawn=drawn)
        if kept is not None:
            store(parts, kept, document, tier, drawn)
            mark('keep the parts')
    else:
        parts, whole = stored(kept), None
        require(listing(kept).get('tier') in (None, tier), f"{kept} holds parts cut at tier {listing(kept).get('tier')}: the gates were asked for tier {tier}")
        require(listing(kept).get('drawn') in (None, sorted(drawn)), f"{kept} holds parts cut as drawn at {listing(kept).get('drawn')}: the gates were asked for {sorted(drawn)}")
        require(declared(kept) == {key: set(document.get(key, [])) for key in ('bare', 'skin')} and _fits(parts, document),
                f"{kept} holds parts baked for other slots left to the body or shared with its skin than the brief's: bake the outfit again")
        bones, own = measure.body(body_pack, body)
        mark('read the kept parts')
    if own is None and 'chest' in parts:  # read once: the gates read it again below
        own = measure.body(body_pack, body)[1]
    neck = own.get('neck') if 'chest' in parts else None
    collar = None
    if neck is not None:  # on the parts as they are written, not as they are kept: a chest carried to another body meets another neck
        parts = dict(parts)
        before = len(parts['chest']['f'])
        parts['chest'], taken = collared(parts['chest'], neck[:2], *seams.plane(bones, 'neck', 'c'))
        if taken:
            collar = {'taken': taken, 'fan': len(parts['chest']['f']) - before + taken}
            say(f"chest: {taken} faces that entered the neck taken, {collar['fan']} from their rim down into it")
        # and lifted over what of the neck comes through it below the collar, as the publication reads it: a refit lifts
        # a carried chest so, and the cut after it bared the Troll Large male's neck 2 mm through his shirt (2026-11-26)
        from . import refit  # refit reads this module
        lifted = refit.over_neck(parts['chest'], neck[:2], *seams.plane(bones, 'neck', 'c'))
        if lifted is not parts['chest']:
            moved = round(float(np.linalg.norm(np.asarray(lifted['v'], float) - np.asarray(parts['chest']['v'], float), axis=1).max()), 4)
            collar = {**(collar or {}), 'lifted': moved}
            say(f'chest: lifted up to {moved * 100:.1f} cm over the neck that came through it below the collar')
            parts['chest'] = lifted
        mark('collar')
    tinted, record = tints(parts, document, cache=tint_cache, say=say, workers=workers)
    mark('tint')
    models = write(output, parts, tinted, bones, body, number)
    mark('write')
    own = measure.body(body_pack, body)[1] if own is None else own
    covered = hidden(parts, bones, body, skin=own, left=left_to_body(document))
    record = {'model': document['model'], 'body': body, 'tier': tier, **({'asDrawn': sorted(drawn)} if drawn else {}), 'number': number, 'models': models, **record,
              'gates': gates(parts, models, Path(output) / 'resources', packs, whole, ends(parts, bones, body, tier, drawn=drawn), covered, through(parts, bones),
                             facing(parts, bones), centred(parts, bones, own))}
    mark('gates')
    if game is not None:
        compiled = export.compile_models(sorted(Path(output) / 'ascii' / (model + '.mdl') for model in models.values()),
                                         Path(output) / 'resources', game=game, resources=list(resources))
        record['compiled'] = len(compiled)
        mark('compile')
    if collar is not None:
        record['collar'] = collar
    record['seconds'] = seconds
    if resume is not None:
        record['resumed'] = str(resume)
    (Path(output) / 'bake.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8', newline='\n')
    return record
