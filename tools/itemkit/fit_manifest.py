"""Measure a weapon's fit from its closed working shell and write the fresh fitting manifest.

This is the toolkit form of the wave-1 `auto_fit.py` driver. It measures the landmarks along the long axis, the
similarity to the native hand, the two part joins and the thin-section probes; it never approves anything:

- bladed families (swords, knives): pommel | usable grip | guard | blade. One-hand designs are sized from the usable
  grip, extended into the pommel so the whole weapon matches the stock carrier's length; two-hand designs are sized
  uniformly from the approved midpoint grip depth unless an overall length is chosen.
- hafted families (club, axes, polearms): butt | grip | haft | head. The design is scaled uniformly to the stock
  carrier's length (or a chosen one) and the hand sits at the same fraction of the length as on the stock carrier.
  One-hand hafts keep a round handle (usable-length-round); two-hand hafts use the two-hand uniform route.
- a route with `section='uniform'` (the staff) keeps its shaft's own section: one transverse scale meets the approved
  grip depth (midpoint-depth-uniform). The per-axis hilt calibration is refused on any route that is not grip-bound
  when it would flatten the section by more than 10%.

`measure()` has no side effects (a measure-only pass, and the numbers a fit preview shows); `write()` copies the
inputs into the handoff and writes the manifest. A grip that departs from the approved section needs a review bound
to the fit worker's own measurement digest: run the worker's measure-only pass (`run_itemkit.py measure-fit`) on the
candidate manifest and pass its digest back in `overrides['departureDigest']`.
"""
import hashlib
import json
import shutil
from pathlib import Path
import numpy as np
from tools.headkit.common import ROOT, require
from .autofit import _runs, clear_cut, grip_start_for_length
from .geometry import transform
from .routes import HAFTED_FAMILIES, ROUTES
from . import straightness as st

STANDARD = ROOT/'docs/items/weapon-grip-standard-v1.json'
LANDMARKS = ('pommelEnd', 'gripStart', 'gripEnd', 'bladeStart')
PROBE_SAMPLE_FRACTION = .05      # a thickness probe's sample tolerance, as a fraction of its section (2.5 mm at least)
# Processing settings the Vibro Sword needed before it passed (fit-v5, 2026-11-05): plain reduction moved the part joins.
PROCESSING = {'cageExtrusion': .006, 'maxRayDistance': .012, 'uvPackingPaddings': [8, 12, 16], 'constrainedReduction': True,
              'uvCoordinateScale': 1000, 'missCorrection': {'method': 'nearest-finished-donor', 'maximumDistance': .003,
                                                            'minimumNormalAlignment': .5}}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def gltf_to_blender(positions):
    """The fit frame: the glTF importer maps (x, y, z) to (x, -z, y)."""
    g = np.asarray(positions, float); return np.c_[g[:, 0], -g[:, 2], g[:, 1]]


def stock_length(native):
    """Overall length of the stock carrier from its measured part bounds (or the contract's measured span)."""
    if 'stockSpan' in native: return float(native['stockSpan'][1] - native['stockSpan'][0])
    if 'dimensions' not in native: return None
    dims = native['dimensions']; return float(dims['t']['meshes'][0]['bounds'][1][1] - dims['b']['meshes'][0]['bounds'][0][1])


def _frame(b):
    mean, U = st.principal_frame(b); q = (b - mean) @ U
    return mean, U, q


def _oriented(q, U, flip):
    if flip: q = q * [-1, -1, 1]; U = U * [-1, -1, 1]
    if U[2, 1] < 0: q = q * [1, -1, -1]; U = U * [1, -1, -1]         # the width axis follows Blender +Z
    require(abs(np.linalg.det(U) - 1) < 1e-9, 'Right-handed fit frame required')
    return q, U


AXES = {'+x': (1, 0, 0), '-x': (-1, 0, 0), '+y': (0, 1, 0), '-y': (0, -1, 0), '+z': (0, 0, 1), '-z': (0, 0, -1)}


def _gltf_point(p):
    """A fit-frame (Blender) point back in the working shell's own glTF axes, rounded for the review."""
    return [round(float(p[0]), 4), round(float(p[2]), 4), round(float(-p[1]), 4)]


def oriented_overrides(overrides, U, hafted, side):
    """`bladeToward` (the blade or head end's direction in the working shell's glTF axes, e.g. "+y") as the
    bladeAtLowEnd / headAtLowEnd the landmark readers take. Those two name an end of the principal frame's long axis,
    whose sign the eigensolver chooses: a reviewer cannot tell which end is "low" from the shell, and the wave-7
    AZ-150's first fit (2026-12-08) put the hand on the control box at the wrong end. The landmarks still count from
    the pommel (or butt) end, so bladeToward also fixes where they start."""
    toward = overrides.get('bladeToward')
    if toward is None: return overrides
    low = 'headAtLowEnd' if hafted else 'bladeAtLowEnd'
    require(not side, 'bladeToward is for a fit along the long axis; a side grip keeps its reviewed bladeAtLowEnd')
    require(low not in overrides, f'Give bladeToward or {low}, not both')
    require(isinstance(toward, str) and toward in AXES, f"bladeToward is one of {', '.join(AXES)}: the blade end's direction in the working shell's glTF axes")
    along = float(U[:, 0] @ gltf_to_blender(np.array([AXES[toward]], float))[0])
    require(abs(along) >= .7, f'bladeToward {toward} is {np.degrees(np.arccos(min(1, abs(along)))):.0f} degrees off the long axis: '
                              'name the axis the weapon lies along')
    return {**overrides, low: along < 0}


def bladed_landmarks(q, U, overrides):
    N = st.SLICES; centres, mid, extent, wide, _ = st._sections(q)
    known = ~np.isnan(extent[:, 0]); depth = np.where(known, extent.min(1), 0)
    guard = max(_runs(wide), key=len) if wide.any() else None
    # A side grip (sideGrip) measures across the weapon: its reviewed landmarks are the only reading.
    found = guard is not None and 5 < guard[0] and guard[-1] < N - 6 and not overrides.get('sideGrip')
    # A wide head just short of the end (the wave-4 Pole Arm's axe head on its staff) reads as a cross-guard with the
    # blade on the wrong side. Reviewed landmarks that put the blade on the other side win over that reading.
    if found and 'bladeAtLowEnd' in overrides and bool(overrides['bladeAtLowEnd']) != (guard[0] > N - 1 - guard[-1]):
        found = False
    if found:
        flip = guard[0] > N - 1 - guard[-1]; method = 'cross-guard'          # more length below the guard: blade at the low end
    elif 'bladeAtLowEnd' in overrides:
        require(all(k in overrides for k in LANDMARKS), 'override-ends needs every landmark')
        flip = bool(overrides['bladeAtLowEnd']); method = 'override-ends'
    else:
        thin = depth < .5 * np.percentile(depth[known], 75); flip = max(_runs(thin), key=len).mean() < N / 2; method = 'thin-blade'
    q, U = _oriented(q, U, flip)
    if overrides.get('sideGrip') and overrides.get('alignGripAxis'):
        q, U = _align_grip_axis(q, U, float(overrides['gripStart']), float(overrides['gripEnd']))
    centres, mid, extent, wide, _ = st._sections(q)
    known = ~np.isnan(extent[:, 0]); width = np.where(known, extent.max(1), 0); depth = np.where(known, extent.min(1), 0)
    if method == 'cross-guard':
        core = np.nan_to_num(extent.max(1)) > 2 * np.nanmedian(extent.max(1)); g0, g1 = np.flatnonzero(core)[[0, -1]]
    elif method == 'override-ends':
        g0 = int(overrides['gripEnd'] * N); g1 = int(overrides['bladeStart'] * N) - 1
    else:
        thin = depth < .5 * np.percentile(depth[known], 75); blade = max(_runs(thin), key=len); handle = np.arange(0, blade[0])
        body = np.median(depth[handle[len(handle) // 5: -len(handle) // 5]])     # a guard ring is thicker than the handle
        g1 = blade[0] - 1; window = np.arange(max(0, g1 - N // 10), g1 + 1); ring = window[depth[window] > 1.25 * body]
        g0 = int(ring[0]) if len(ring) else g1
    handle = np.arange(0, g0); require(len(handle) >= 12, 'Handle too short to measure')
    gw = np.median(width[handle[len(handle) // 4: -len(handle) // 4]])
    bulge = np.flatnonzero(width[:len(handle) // 2] > 1.1 * gw)                # pommel: the last clearly wider butt slice
    p1 = max(int(bulge[-1]) + 1 if len(bulge) else 0, int(round(.04 * len(handle))))
    marks = {'pommelEnd': p1 / N, 'gripStart': p1 / N, 'gripEnd': float(g0 / N), 'bladeStart': float((g1 + 1) / N)}
    if not overrides.get('sideGrip'): q, U = _blade_broad_face(q, U, extent, float(overrides.get('bladeStart', marks['bladeStart'])))
    return method, q, U, marks


BROAD_FACE_RATIO = .8


def _align_grip_axis(q, U, start, end):
    """Turn a side-grip frame so its long axis follows the reviewed grip's own centreline.

    The principal frame is fitted to the whole weapon, so a long body pulls the axis off a side handle (the wave-5
    Tonfa's by about 3.5 degrees): the hand would close at a slant across the handle. Only the band between the
    reviewed grip landmarks is read, so it must hold nothing but the grip."""
    low, length = q[:, 0].min(), np.ptp(q[:, 0]); fit = st.centreline(q, low + start * length, low + end * length)
    require(fit is not None, 'Too few grip sections to align the grip axis')
    R = st.centreline_frame(fit[0])
    return q @ R, U @ R


def _grip_across(q, at, marks, fraction):
    """(width, depth) centre of a side grip that shares its band with the rest of the weapon (the katar's crossbar lies
    beside its blade): the grip at `fraction` of the long body, from the low end of the fit frame's width axis, read
    from the surface within 5% of the length of it. The frame is the one after turnAboutAxis, which reverses that axis
    (the wave-5 Katar's 0.26 became 0.74 when turned)."""
    require(0 < fraction < 1, 'gripAcross is a fraction of the long body')
    band = (q[:, 0] >= at(marks['gripStart'])) & (q[:, 0] <= at(marks['gripEnd']))
    low, high = q[:, 1].min(), q[:, 1].max(); c = low + fraction * (high - low)
    near = band & (np.abs(q[:, 1] - c) < .05 * (high - low)); require(near.sum() >= 20, 'No grip surface at gripAcross')
    lo, hi = np.percentile(q[near, 1:], [1, 99], axis=0)
    return (lo + hi) / 2


def _blade_broad_face(q, U, extent, blade_start):
    """Turn the frame a quarter about the long axis when the blade's (or a hafted head's) broad face lies on the depth axis.

    The principal frame's width axis is the shape's larger transverse spread. A handle much thicker than it is tall
    outweighs a long flat blade (the wave-3 Vibro Knife, 2026-11-13): the blade then came out a quarter-turn round in
    the hand and the grip standard's width went across the handle's thickness. A round or square blade or head (a bat,
    a baton, a staff) is left alone."""
    N = st.SLICES; blade = np.arange(int(blade_start * N), N); blade = blade[~np.isnan(extent[blade, 0])]
    if len(blade) < 5 or np.median(extent[blade, 0]) >= BROAD_FACE_RATIO * np.median(extent[blade, 1]): return q, U
    q = np.column_stack([q[:, 0], q[:, 2], -q[:, 1]]); U = np.column_stack([U[:, 0], U[:, 2], -U[:, 1]])
    return _oriented(q, U, False)


def hafted_landmarks(q, U, overrides):
    """Butt | grip | haft | head of a club, axe or polearm. The head is the end with the widest sections."""
    N = st.SLICES; centres, mid, extent, wide, _ = st._sections(q)
    width = np.nan_to_num(extent.max(1)); quarter = N // 4
    flip = bool(overrides['headAtLowEnd']) if 'headAtLowEnd' in overrides else \
        np.percentile(width[:quarter], 90) > np.percentile(width[-quarter:], 90)
    q, U = _oriented(q, U, flip); centres, mid, extent, wide, _ = st._sections(q); width = np.nan_to_num(extent.max(1))
    shaft = float(np.median(width[int(.2 * N):int(.6 * N)])); require(shaft > 0, 'No haft section found')
    head = np.flatnonzero(width > 1.6 * shaft); head = head[head > N // 2]
    head_start = int(head[0]) if len(head) else int(.6 * N)                  # a club thickens gradually: 60% by default
    bulge = np.flatnonzero(width[:N // 6] > 1.25 * shaft)                       # a butt knob or cap wider than the haft
    butt = int(bulge[-1]) + 1 if len(bulge) else 0
    marks = {'pommelEnd': butt / N, 'gripStart': butt / N, 'gripEnd': head_start / N, 'bladeStart': head_start / N}
    # A flat head (an axe blade, a cleaver) gets the same check as a blade: a haft thicker than the head is tall can
    # turn the principal frame a quarter round. A round head or a round tapering club is left alone; a flat one (a
    # paddle) turns like a flat head.
    q, U = _blade_broad_face(q, U, extent, float(overrides.get('bladeStart', marks['bladeStart'])))
    return 'hafted-head' if len(head) else 'hafted-taper', q, U, marks


def measure(manifest, family, working, overrides=None, standard=None, *, profile_dir=None):
    """Every fit number for one design, without writing anything.

    `working` is the closed working shell (glTF positions and faces). Returns a dict with the landmarks, the
    similarity `matrix`, `gripEndpoints`, `joinY`, `thicknessProbes`, the grip report and the native length.
    """
    from .grip import GripDeparture, calibration, one_hand_round, side_grip_uniform, transverse_uniform, two_hand_uniform
    overrides = dict(overrides or {}); standard = standard or json.loads(STANDARD.read_text(encoding='utf-8'))
    name = family['family']; route = ROUTES[name]; native = family['native']
    origin = np.array(native['gripOrigin'], float); grip_length = float(native['gripLength'])
    b = gltf_to_blender(working['positions']); faces = np.asarray(working['faces'])
    mean, U, q = _frame(b); N = st.SLICES
    hafted = name in HAFTED_FAMILIES
    side = overrides.get('sideGrip', False); require(type(side) is bool, 'sideGrip must be true or false')
    require(type(overrides.get('alignGripAxis', False)) is bool, 'alignGripAxis must be true or false')
    # Both only act on a side grip: anywhere else they would be recorded in the fit notes and silently do nothing.
    require(side or not (overrides.get('alignGripAxis') or 'gripAcross' in overrides), 'alignGripAxis and gripAcross apply to a side grip')
    # Refused here, before the landmarks are read: read first, a plain fit with reverseGrip was refused for its landmarks
    # instead wherever the frame's arbitrary sign put the blade at the other end (a CI runner, 2026-11-15).
    reverse = overrides.get('reverseGrip', False); require(type(reverse) is bool, 'reverseGrip must be true or false')
    require(side or not reverse, 'reverseGrip applies to a side grip')
    if side:
        # A grip across the weapon (a katar's crossbar, a tonfa's side handle): the frame's width axis, the larger
        # transverse spread, becomes the grip axis and the long body lies across the hand (user, 2026-11-14: "Fist on
        # crossbar", "By the side handle"). Nothing along that axis can be found automatically.
        require(not hafted and route.hold != 'two', 'A side grip is a one-hand bladed fit')
        require('bladeAtLowEnd' in overrides and all(k in overrides for k in LANDMARKS) and 'targetLength' in overrides,
                'A side grip needs bladeAtLowEnd, every landmark (reviewed along the grip axis) and the chosen targetLength')
        q = np.column_stack([q[:, 1], q[:, 0], -q[:, 2]]); U = np.column_stack([U[:, 1], U[:, 0], -U[:, 2]])
    given = dict(overrides); overrides = oriented_overrides(overrides, U, hafted, side)
    method, q, U, marks = (hafted_landmarks if hafted else bladed_landmarks)(q, U, overrides)
    # The weapon's two ends in the shell's own axes, for checking the orientation; a side grip's frame runs along its grip.
    ends = {'pommel': _gltf_point(b[np.argmin(q[:, 0])]), 'blade': _gltf_point(b[np.argmax(q[:, 0])])} if not side else None
    # Landmarks count along the frame the landmark step leaves: aligning a side grip's axis (alignGripAxis) changes its
    # extent, and the length from before would put the far probes past the end (the shortened wave-5 Tonfa).
    L = float(np.ptp(q[:, 0]))
    require(type(overrides.get('turnAboutAxis', False)) is bool, 'turnAboutAxis must be true or false')
    if overrides.get('turnAboutAxis'):        # the frame's width sign is arbitrary: a reviewed half-turn about the long axis
        q = q * [1, -1, -1]; U = U * [1, -1, -1]   # swaps the edge/blade side and keeps the frame right-handed
    centres, mid, extent, wide, _ = st._sections(q); t0 = float(q[:, 0].min()); known = ~np.isnan(extent[:, 0])
    auto = dict(marks); two_hand = route.hold == 'two'
    uniform_section = route.section == 'uniform' and not two_hand and not (hafted or overrides.get('uniform'))
    require('sectionBasis' not in overrides or uniform_section, 'sectionBasis applies only to a section="uniform" fit')
    require('roundBasis' not in overrides or (not two_hand and not overrides.get('sideGrip') and (hafted or overrides.get('uniform'))),
            'roundBasis applies only to a round one-hand fit (uniform, or a one-hand haft)')
    target = float(overrides['targetLength']) if 'targetLength' in overrides else stock_length(native)
    require(target or (two_hand and not hafted), 'The contract has no measured stock length: give targetLength')
    if hafted:
        # Scale to the overall length, then put the hand at the stock carrier's own fraction of its length.
        require(stock_length(native) or 'gripCentre' in overrides,
                'A hafted fit places the hand by the stock carrier: the contract needs stockSpan or dimensions, or give gripCentre')
        s = target / L
        if 'gripCentre' in overrides: centre_fraction = float(overrides['gripCentre'])
        else:
            lo = native['stockSpan'][0] if 'stockSpan' in native else native['dimensions']['b']['meshes'][0]['bounds'][0][1]
            centre_fraction = (origin[1] - lo) / stock_length(native)
        half = grip_length / (s * L) / 2
        centre_fraction = min(max(centre_fraction, marks['pommelEnd'] + half), marks['bladeStart'] - half) \
            if marks['bladeStart'] - marks['pommelEnd'] > 2 * half else (marks['pommelEnd'] + marks['bladeStart']) / 2
        marks.update(gripStart=centre_fraction - half, gripEnd=centre_fraction + half)
    elif not two_hand and not side and overrides.get('sizeToLength', True):
        marks['gripStart'] = grip_start_for_length({**marks, **{k: float(v) for k, v in overrides.items() if k in marks}},
                                                   grip_length, target)
    marks.update({k: float(v) for k, v in overrides.items() if k in LANDMARKS})
    at = lambda f: t0 + f * L
    grip = (centres >= at(marks['gripStart'])) & (centres <= at(marks['gripEnd'])) & known
    require(grip.any(), 'No surface in the measured grip span')
    centre = np.median(mid[grip], axis=0) if not (side and 'gripAcross' in overrides) else \
        _grip_across(q, at, marks, float(overrides['gripAcross']))
    src = lambda f, c=centre: mean + U @ np.array([at(f), c[0], c[1]])
    A, B = src(marks['gripStart']), src(marks['gripEnd']); usable = float(np.linalg.norm(B - A))
    # A round one-hand grip may take a chosen overall length instead of the hand's usable length (the wave-4 Sai, whose
    # handle fills the standard hand only at 0.76 m; user, 2026-11-13: "Make the Sai shorter"). The hand stays centred on
    # the reviewed handle; a handle shorter than the hand is a departure the round fit always binds to a review.
    chosen_round = (not hafted and not two_hand and overrides.get('uniform') and 'targetLength' in overrides
                    and overrides.get('sizeToLength') is False)
    s = target / L if chosen_round else grip_length / usable if not hafted else s
    if side: s = target / float(np.ptp(q[:, 1]))     # the chosen length is the body's, which lies across the grip
    Rn = np.array([np.cross(U[:, 0], U[:, 1]), U[:, 0], U[:, 1]]); require(abs(np.linalg.det(Rn) - 1) < 1e-9, 'Rotation required')
    rule_length = None
    if two_hand and not hafted:
        from .grip import section_dimensions
        centre_src = (A + B) / 2; R4 = np.eye(4); R4[:3, :3] = Rn
        s = standard['targetMidpointSection']['depth'] / section_dimensions(transform(b, R4), faces, float((Rn @ centre_src)[1]))[0]
        rule_length = float(L * s)
        if 'targetLength' in overrides: s = float(overrides['targetLength']) / L
        half = grip_length / s / 2; A, B = centre_src - U[:, 0] * half, centre_src + U[:, 0] * half
    M = np.eye(4); M[:3, :3] = s * Rn; M[:3, 3] = origin - s * Rn @ ((A + B) / 2)
    if reverse:
        # The body at the little-finger end of the fist, the reviewed pommel past the thumb (a tonfa; user, 2026-11-14:
        # "Tonfa is ... not facing the right direction"): a half-turn about the body's own axis (native Z) through the
        # grip origin. It keeps the body pointing the same way along the forearm, which turnAboutAxis would reverse.
        H = np.diag([-1., -1., 1., 1.]); H[:2, 3] = 2 * origin[:2]; M = H @ M
    authority, departure, report = None, None, None
    chosen_length = hafted or 'targetLength' in overrides
    review = lambda: ({'decision': 'approved', 'measurementDigest': overrides['departureDigest'], 'notes': departure_notes,
                       **({'depthDepartureApproved': True} if two_hand and chosen_length else {})}
                      if overrides.get('departureDigest') else ({'depthDepartureApproved': True} if two_hand and chosen_length else None))
    departure_notes = ''
    raised = False
    try:
        if side:
            authority = 'side-grip-uniform'; F, report = side_grip_uniform(b, faces, M, origin, standard, review(), [A, B])
        elif two_hand:
            authority = 'midpoint-depth-two-hand'; F, report = two_hand_uniform(b, faces, M, [A, B], origin, standard, review())
        elif hafted or overrides.get('uniform'):
            authority = 'usable-length-round'
            F, report = one_hand_round(b, faces, M, origin, standard, review(), [A, B] if chosen_round else None,
                                       overrides.get('roundBasis', 'visibleFaceWidth'))
        elif uniform_section:
            authority = 'midpoint-depth-uniform'
            F, report = transverse_uniform(b, faces, M, origin, standard, review(), overrides.get('sectionBasis', 'depth'))
        else:
            F, report = calibration(b, faces, M, origin, standard)
            sx, _, sz = report['transverseScale']; flatten = max(sx, sz) / min(sx, sz) - 1
            require(route.grip_bound or flatten <= .1,
                    f'The per-axis hilt calibration would flatten this {name} by {flatten * 100:.0f}% '
                    f'(scales {sx:.3f} and {sz:.3f}); give the route section="uniform" or a reviewed grip rule')
    except GripDeparture as exc:
        report = exc.report; F = np.array(report.get('fitMatrix', M.tolist())); raised = True
    pending = raised          # a departure the fit worker will refuse until a review binds its own measurement digest
    fb = transform(b, F)
    joins = [float(transform(src(max(marks['gripStart'], marks['pommelEnd']) - .0015 / (s * L))[None], F)[0, 1]),
             float(transform(src(marks['gripEnd'] + .0015 / (s * L))[None], F)[0, 1])]
    if reverse: joins = joins[::-1]          # the pommel end now lies above the grip: the body is the low part
    nudge = overrides.get('joinNudge', [0, 0]); require(len(nudge) == 2 and max(map(abs, nudge)) <= .0005, 'Join nudge too large')
    cleared = [clear_cut(fb[:, 1], y) for y in joins]
    joins = [cleared[0][0] + nudge[0], cleared[1][0] + nudge[1]]
    require(joins[0] < joins[1], 'Part joins out of order')
    probes = []
    for k, f in enumerate((.15, .4, .65, .85)):
        fs = marks['bladeStart'] + f * (1 - marks['bladeStart']); ts = at(fs); j = int(np.clip((ts - t0) / L * N, 0, N - 1))
        c = mid[j]; half_width = np.nanmax(extent[j]) / 2; station = np.abs(q[:, 0] - ts) < .004 * L
        # Widen the band beside the centre line until it holds a surface: how many vertices of a coarse round shell
        # fall in a narrow band depends on how the mesh happens to be rotated about its long axis.
        for band in (.12, .25, .4):
            cand = np.flatnonzero(station & (np.abs(q[:, 1] - c[0]) < band * half_width))
            if len(cand) > 10: break
        require(len(cand) > 10, f'No surface for the thickness probe at {f}')
        lo_i = cand[np.argmin(q[cand, 2])]
        near = cand[(np.abs(q[cand, 0] - q[lo_i, 0]) < .003 * L) & (np.abs(q[cand, 1] - q[lo_i, 1]) < .003 * L)]
        hi_i = near[np.argmax(q[near, 2])]
        if q[hi_i, 2] - q[lo_i, 2] < .2 * np.nanmin(extent[j]):          # sparse thick shaft: nearest vertex on the far side
            top = cand[q[cand, 2] > c[1]]
            # A narrow band with no vertex past the section centre (a thin rapier blade, 2026-11-13) looks in the widest
            # band for the far side (never out at the edge, where a diagonal would overstate the section); only a band
            # with no far-side vertex at all keeps the near pair.
            if not len(top): top = np.flatnonzero(station & (np.abs(q[:, 1] - c[0]) < .4 * half_width) & (q[:, 2] > c[1]))
            if len(top): hi_i = top[np.argmin(np.hypot(q[top, 0] - q[lo_i, 0], q[top, 1] - q[lo_i, 1]))]
        pts = [b[lo_i].tolist(), b[hi_i].tolist()]; fit = transform(np.array(pts), F); t = float(np.linalg.norm(fit[1] - fit[0]))
        require(t > .0008, f'Section thinner than 0.8 mm at station {k}')
        # The sample tolerance follows the section: 2.5 mm protects a thin edge, but a coarse shadow of a thick round
        # collar (the wave-1 Spear's 11 cm, 2026-11-12) is several millimetres off its surface without thinning at all.
        probes.append({'name': f'blade-section-{k}', 'sourcePoints': pts, 'points': fit.tolist(), 'measuredThickness': t,
                       'minimum': t / 2, 'maximumSampleError': max(.0025, PROBE_SAMPLE_FRACTION * t)})
    return {'family': name, 'method': method, 'automaticLandmarks': auto, 'overrides': given, 'landmarks': marks, **({'ends': ends} if ends else {}),
            **({'bladeAtLowEnd' if not hafted else 'headAtLowEnd': overrides['bladeAtLowEnd' if not hafted else 'headAtLowEnd']}
               if 'bladeToward' in given else {}),
            'gripEndpoints': [A.tolist(), B.tolist()], 'gripAxisPoint': np.asarray(centre).tolist(), 'matrix': M.tolist(), 'fitMatrix': np.asarray(F).tolist(), 'scale': float(s),
            'usableSourceLength': usable, 'joinY': joins, 'joinClearance': [c[1] for c in cleared], 'thicknessProbes': probes,
            'sizingAuthority': authority, 'gripReport': report, 'departurePending': bool(pending), 'chosenLength': bool(chosen_round),
            'nativeLength': float(np.ptp(fb[:, 1])), 'stockLength': stock_length(native), 'targetLength': target,
            **({'sideGrip': True, 'bodyLength': float(np.ptp(fb[:, 2]))} if side else {}),
            'depthRuleLength': rule_length, 'fittedBounds': [fb.min(0).round(4).tolist(), fb.max(0).round(4).tolist()]}


def write(handoff, design, src, dst, working_path, donor_path, overrides=None, *, notes_authority=None, measured=None):
    """Measure and write `<design>.<dst>.asset.json` with the working shell and textured donor copied into the handoff.

    The textured donor and working mesh approvals are not written here: they record a person's review of those exact
    files. A grip departure is bound only when `overrides['departureDigest']` carries the fit worker's measurement.
    """
    from tools.headkit.gltf import mesh
    handoff = Path(handoff); m = json.loads((handoff/f'{design}.{src}.asset.json').read_text(encoding='utf-8'))
    family = json.loads((handoff/m['familyProfile']['path']).read_text(encoding='utf-8'))
    out = handoff/f'{design}.{dst}.asset.json'; require(not out.exists(), 'Manifest exists: '+out.name)
    # A grip departure is an approval: it is bound only with the user's own words.
    require(not (overrides or {}).get('departureDigest') or notes_authority or (overrides or {}).get('uniformAuthority'),
            "Binding a grip departure needs the user's own words (notes_authority or uniformAuthority)")
    # `measured`: this caller's own measure() of the same shell and overrides, so it is not taken twice.
    data = measured if measured is not None else measure(m, family, mesh(working_path), overrides)
    # Only the manifest pins these files and it does not exist yet, so a failed earlier write's copies are replaced.
    gen = handoff/'generated'/design/dst; gen.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(donor_path, gen/'textured-donor.glb'); shutil.copyfile(working_path, gen/'working-shell.glb')
    if not (handoff/'weapon-grip-standard-v1.json').exists(): shutil.copyfile(STANDARD, handoff/'weapon-grip-standard-v1.json')
    record = {k: v for k, v in data.items() if k not in ('gripReport',)}
    record.update(working=sha(working_path), donor=sha(donor_path))
    (gen/'fit-data.json').write_text(json.dumps(record, indent=1), encoding='utf-8')
    rel = lambda p: {'path': p.relative_to(handoff).as_posix(), 'sha256': sha(p)}
    inputs = m['inputs']; inputs['texturedDonor'] = rel(gen/'textured-donor.glb'); inputs['workingMesh'] = rel(gen/'working-shell.glb')
    inputs['gripStandard'] = rel(handoff/'weapon-grip-standard-v1.json'); inputs.pop('exportSource', None); m['approval'].pop('exportGeometry', None)
    marks = json.dumps(data['landmarks']); over = json.dumps(overrides or {})
    m['fit'] = {'gripEndpoints': data['gripEndpoints'], 'matrix': data['matrix'], 'reviewed': True, 'sourceSha256': inputs['texturedDonor']['sha256'],
                'notes': f"Automatic fit ({data['method']}, tools/itemkit/fit_manifest.py): "
                         f"{'side grip (across the long body)' if (overrides or {}).get('sideGrip') else 'long axis'} to native +Y, scale {data['scale']:.5f}, "
                         f"native length {data['nativeLength']:.3f} m (stock carrier {data['stockLength'] or 0:.3f} m). "
                         f"Landmarks {marks}; overrides {over}."}
    if data['sizingAuthority']: m['fit']['sizingAuthority'] = data['sizingAuthority']
    if data.get('chosenLength'): m['fit']['chosenLength'] = True          # the worker samples the reviewed handle (grip.melee_fit)
    if (overrides or {}).get('sectionBasis'): m['fit']['sectionBasis'] = overrides['sectionBasis']
    if (overrides or {}).get('roundBasis'): m['fit']['roundBasis'] = overrides['roundBasis']
    if (overrides or {}).get('sideGrip'): m['fit']['sideGrip'] = True        # the worker measures only the grip's own outline
    report = data['gripReport'] or {}
    if overrides and overrides.get('departureDigest'):
        d = report.get('midpointRelativeDifferences', {})
        m['fit']['gripDeparture'] = {'decision': 'approved', 'measurementDigest': overrides['departureDigest'],
                                     'notes': (f"{notes_authority or overrides.get('uniformAuthority')}. Measured by the fit worker: "
                                               f"against the approved midpoint section this grip is {d.get('depth', 0) * 100:+.1f}% in depth and "
                                               f"{d.get('visibleFaceWidth', 0) * 100:+.1f}% in face width. Bound so the fit can run; the visual "
                                               "hand-fit review on both Human bodies is still required.")}
        if data['sizingAuthority'] == 'midpoint-depth-two-hand' and (ROUTES[family['family']].shape == 'hafted' or 'targetLength' in overrides):
            m['fit']['gripDeparture']['depthDepartureApproved'] = True
    m.setdefault('processing', {}).update({'joinY': data['joinY'], 'thicknessProbes': data['thicknessProbes'], **PROCESSING})
    out.write_text(json.dumps(m, indent=2), encoding='utf-8')
    return out, data
