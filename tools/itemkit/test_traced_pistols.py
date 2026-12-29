"""Recreated pistols: the cut of a picture's outline along a gun's areas, and that every gun's areas make sense."""
import json
import re
import unittest
from pathlib import Path

import numpy as np

from tools.itemkit import procgun
from tools.itemkit import traced_pistols as T

REPO = Path(__file__).resolve().parents[2]
ALL = T.PISTOLS | T.CATALOG; SLIDES = {gun: d for gun, d in ALL.items() if 'slide' in d}; WHEELS = {gun: d for gun, d in ALL.items() if 'cylinder' in d}; STILL = {gun: d for gun, d in ALL.items() if 'areas' in d}


def inside(points, x, y):
    found = False
    for (xa, ya), (xb, yb) in zip(points, points[1:] + points[:1]):
        if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya) + xa: found = not found
    return found


class Outlines(unittest.TestCase):
    def test_a_ring_has_one_outline_and_one_hole_of_its_size(self):
        area = np.zeros((300, 400), bool); area[50:250, 60:340] = True; area[100:200, 120:280] = False
        outer, holes = T.outline(area); self.assertEqual((len(outer), len(holes)), (1, 1))
        self.assertAlmostEqual(T.signed(np.array(outer[0])), 200 * 280, delta=400); self.assertAlmostEqual(-T.signed(np.array(holes[0])), 100 * 160, delta=400)

    def test_a_hook_that_turns_back_keeps_its_shape(self):
        area = np.zeros((300, 400), bool); area[40:260, 40:80] = True; area[220:260, 40:360] = True; area[120:260, 320:360] = True
        size = sum(T.signed(np.array(p)) for p in T.outline(area)[0]); self.assertAlmostEqual(size, area.sum(), delta=area.sum() * .02)

    def test_the_grips_ribs_are_averaged_out(self):
        area = np.zeros((600, 500), bool)
        for y in range(600): area[y, 100 + 12 * (y // 15 % 2):300] = True
        rows = T.spans(area); backs = [back for _, back, _ in rows]; self.assertLess(np.ptp(backs[2:-2]), 1); self.assertLess(np.ptp(backs), 7); self.assertEqual(rows[-1][0], 599)


class Guns(unittest.TestCase):
    def test_every_gun_is_a_published_one_under_its_own_part_number(self):
        items = {i['id']: i for i in json.loads((REPO / 'docs/items/approved-weapons-v1.json').read_text(encoding='utf-8'))['items']}
        self.assertEqual(len({d['part'] for d in T.PISTOLS.values()}), len(T.PISTOLS))
        for gun, d in T.PISTOLS.items():
            parts = (d['part'], *d.get('also', ())); self.assertEqual(items[d['item']]['blueprints'], [procgun.names(d['item'], part)['blueprint'] for part in parts], gun)
            for part in parts: self.assertTrue((REPO / f'srn_weapon/{procgun.resref(part)}.mdl').is_file(), gun)

    def test_a_catalogue_gun_is_published_under_its_part_or_the_part_is_free(self):
        items = {i['id'] for i in json.loads((REPO / 'docs/items/approved-weapons-v1.json').read_text(encoding='utf-8'))['items']}; self.assertFalse({*T.CATALOG} & {*T.PISTOLS, *T.LONG})
        parts = [d['part'] for d in ALL.values()]; self.assertEqual(len(parts), len(set(parts)))
        for gun, d in T.CATALOG.items():
            self.assertEqual(d['item'] in items, (REPO / f'srn_weapon/{procgun.resref(d["part"])}.mdl').is_file(), f'{gun}: its part is not free, or it is published under another')
            cross = lambda row: [xa + (xb - xa) * (row - ya) / (yb - ya) for (xa, ya), (xb, yb) in zip(d['grip'], d['grip'][1:] + d['grip'][:1]) if (ya > row) != (yb > row)]; high = min(y for _, y in d['grip'])
            wide = min(max(xs) - min(xs) for xs in (cross((d['hand'][1] + high) / 2), cross(d['hand'][1])))      # halfway up, or in the palm: a bird's-head grip leans so far that its neck is cut lengthwise
            self.assertTrue(.050 < wide * d['length'] / 1900 < .090, f'{gun}: the grip is not as deep as a published one')      # those are 54 to 90 mm

    def test_the_moving_parts_fit_in_each_other(self):
        self.assertEqual(sorted([*SLIDES, *WHEELS, *STILL]), sorted(ALL), 'one kind each')
        for gun, d in SLIDES.items():
            k = d['length'] / 1900; slide, housing, body, grip = d['half']; travel = d.get('stroke', T.STROKE) / k; xs = [x for x, _ in d['slide']]
            self.assertGreater(slide, body, gun); self.assertTrue(12 <= grip <= 18, gun); self.assertEqual(bool(housing), 'housing' in d, gun)
            self.assertTrue(('port' in d) != ('gap' in d), gun); behind = min(x for x, _ in d['port']) if 'port' in d else d['gap'][0]
            self.assertGreater(behind - travel, min(xs), f'{gun}: the bright chamber would stick out of the closed slide')
            stock = any(key == 'stock' for key, *_ in d.get('extras', [])); self.assertTrue(.18 < d['length'] < (.45 if stock else .40) and .03 <= travel * k <= .04, gun)

    def test_the_chamber_floor_stays_above_the_trigger(self):
        for gun, d in SLIDES.items():
            low = d['gap'][2] if 'gap' in d else d.get('floorRow', max(y for _, y in d['slide']) - 4); opening = min(y for _, y in d['trigger'])
            self.assertLess(low, opening + 12, f'{gun}: the dark floor under the chamber would hang into the trigger guard')

    def test_a_cylinder_fits_its_window_and_a_chamber_lies_behind_the_barrel(self):
        for gun, d in WHEELS.items():
            k = d['length'] / 1900; a, b, row, radius, *_ = d['cylinder']; columns, rows = zip(*d['window']); barrel, body, grip = d['half']
            self.assertTrue(min(columns) < a < b < max(columns) and min(rows) <= row - radius and row + radius <= max(rows), gun); self.assertTrue(.020 < radius * k < .031, gun); self.assertGreater(radius * k, body / 1000, f'{gun}: the cylinder stands out of the frame')
            self.assertAlmostEqual((row - d['bore']) / radius, .55, delta=.21, msg=f'{gun}: the upper chamber and the barrel'); self.assertTrue(a < d['flutes'][0] < b and d['flutes'][1] < radius / 3, gun); self.assertTrue(12 <= grip <= 18 and 12 <= body <= 18, gun)
            self.assertLess(min(columns), d['housing'][0][0], gun); face = d['face']; self.assertTrue(min(rows) < face[0] - radius / 2 and face[0] + radius / 2 < max(rows) and a - 1 <= face[1] < face[2] <= b, f'{gun}: a sixth reads the picture beside the cylinder')

    def test_every_gun_fires_what_the_published_one_did(self):
        self.assertEqual({gun: d['fires'] for gun, d in SLIDES.items() if 'fires' in d}, {'tiffani': 'gas', 'gyrojet': 'flash only'})      # weapon wave 13; a gyrojet's rocket takes its case along
        self.assertEqual({d.get('fires') for d in WHEELS.values()}, {'flash only'}); self.assertEqual({gun: d['fires'] for gun, d in STILL.items() if 'fires' in d}, {'retiarius': 'gas', 'squirt': 'jet', 'pulsar': 'shock', 'shocker': 'shock', 'sting': 'flash only', 'palm': 'flash only', 'fubuki': 'flash only', 'safeguard': 'shock', 'protector': 'shock', 'inducer': 'wave', 'redline': 'laser', 'mgl6': 'flash only', 'flare': 'flare', 'grapple': 'gas', 'blazer': 'flame', 'f3a': 'flame'}); self.assertEqual({gun for gun, d in STILL.items() if d.get('clips') == 'fire_smg'}, {'ingram', 'mp5', 'ppsk4', 'warrior10'})
        self.assertTrue(all(d.get('fires', 'flash') in procgun.FIRES for d in T.PISTOLS.values()))

    def test_what_moves_uncovers_the_chrome_and_hides_it_at_rest(self):
        for gun, d in STILL.items():
            k = d['length'] / 1900; travel = d['stroke'] / k; stock = any(key == 'butt' for key, *_ in d['areas']); self.assertTrue(.005 < abs(d['stroke']) <= .036 and .12 < d['length'] < (.56 if stock else .45), gun); self.assertTrue(12 <= d['half'][1] <= 18, gun)
            moving = [[x for x, _ in points] for _, part, _, points, *_ in d['areas'] if part in ('slide', 'barrel')] + [[x for x, _ in rings] for part, _, rings, *_ in d.get('tubes', []) if part in ('slide', 'barrel')]; self.assertTrue(moving, gun)
            for (a, b), *_ in d['chrome']:
                over = [xs for xs in moving if min(xs) - 130 <= a and b <= max(xs) + 20]; self.assertTrue(over, f'{gun}: nothing that moves covers the chrome at {a} to {b}')
                self.assertTrue(any(max(xs) - travel < b if travel > 0 else min(xs) - travel > a for xs in over), f'{gun}: the chrome at {a} to {b} stays covered')
            self.assertEqual('barrelBack' in d, any(part == 'barrel' for part, *_ in d.get('tubes', [])), gun); self.assertEqual(d.get('clips') == 'fire_smg', 'pitch' in d, 'the hip-fire clips point the hand up')
            keys = [key for key, *_ in d['areas']]; self.assertEqual(len(keys), len(set(keys)), gun); self.assertLessEqual({*d.get('hollows', {})}, {*keys, 'body'}, gun)

    def test_a_bolts_way_back_stays_inside_the_housing(self):
        for gun, d in {**STILL, **T.CATALOG_LONG}.items():
            if 'slide bolt' not in d.get('hollows', {}): continue
            housing = 'body' if 'body' in d['hollows'] else 'receiver'; wall = d['half'][0] if housing == 'body' else next(half for key, _, half, *_ in d['areas'] if key == housing)      # a wooden stock's receiver is a part of its own
            (a, b), rows, half = d['hollows'][housing][0][:3]; points = next(p for key, _, _, p, *_ in d['areas'] if key == 'slide bolt'); travel = d['stroke'] / (d['length'] / 1900); left, right = min(x for x, _ in points), max(x for x, _ in points)
            self.assertTrue(a < left - travel and right < b and rows[0] < min(y for _, y in points) and max(y for _, y in points) < rows[1] and half < wall, gun)

    def test_a_strip_left_beside_a_magazine_is_named(self):
        body = np.zeros((900, 1900), bool); body[100:400, 100:1800] = True; self.assertEqual(T.slivers(body), []); body[400:800, 700:712] = True; (x0, y0, x1, y1), = T.slivers(body); self.assertEqual((x0, x1), (700, 712)); self.assertTrue(395 < y0 < 405 and y1 == 800)

    def test_a_round_tank_is_measured_row_by_row_and_not_cut_as_a_plate(self):
        d = T.CATALOG['blazer']; area = np.zeros((1200, 1900), bool); area[60:330, 0:1890] = True; area[262:1160, 0:345] = True; area[240:750, 480:830] = True
        found, _ = T.trace('blazer', area); self.assertNotIn('tank', found['plates']); rows = found['rounds']['tank']; self.assertGreater(len(rows), 10); self.assertTrue(all(front - back < 360 for _, back, front in rows)); self.assertLess(2 * rows[len(rows) // 2][2] * d['length'] / 1900 / 2, .085)

    def test_a_drawn_still_gun_is_cut_into_all_its_parts(self):
        from PIL import Image, ImageDraw
        d = T.PISTOLS['ingram']; im = Image.new('1', (1900, 1118)); pen = ImageDraw.Draw(im)
        for points in (*(points for _, _, _, points, *_ in d['areas']), d['guard'], d['grip'], [(240, 95), (950, 95), (950, 312), (240, 312)], [(930, 111), (1899, 111), (1899, 315), (930, 315)]): pen.polygon([tuple(p) for p in points], fill=1)
        pen.rectangle([538, 337, 682, 436], fill=0); pen.polygon([tuple(p) for p in d['trigger']], fill=1); found, taken = T.trace('ingram', np.asarray(im))
        self.assertEqual({key for key, *_ in d['areas']} | {'body', 'guard', 'trigger'}, set(found['plates'])); self.assertFalse(taken['body'][213, 1000:].any(), 'the silencer is a round piece'); self.assertTrue(taken['body'][110, 690], 'the strap lies over the body')
        self.assertTrue(any(inside(hole, 690, 200) for hole in found['plates']['body']['holes']), 'a window behind the strap'); self.assertEqual(found['knobs'][0][-1], 'slide strap'); boxes = found['strips']; self.assertTrue(boxes)
        for a, b, top, low in boxes: self.assertTrue(np.asarray(im)[top:low, a:b].mean() > .9)

    def test_a_revolvers_and_a_still_guns_seat_is_the_pictures_tail(self):
        for gun, d in (WHEELS | STILL).items(): self.assertTrue(T.SEAT[0] <= T.seat(d, None) <= T.SEAT[1], gun)

    def test_a_drawn_revolver_is_cut_into_all_its_parts(self):
        d = T.PISTOLS['asp']; area = np.zeros((1443, 1900), bool); area[40:560, 300:1870] = True; area[480:1440, 10:640] = True; area[560:900, 700:1330] = True; area[600:880, 780:1210] = False; area[600:860, 860:940] = True
        found, taken = T.trace('asp', area); self.assertLessEqual({'body', 'guard', 'trigger', 'hammer', 'housing', 'tang'}, set(found['plates'])); self.assertNotIn('window', found['plates'])
        body = found['plates']['body']; self.assertEqual(sum(inside(p, 1000, 300) for p in body['outer']), sum(inside(p, 1000, 300) for p in body['holes']), 'the frame has a window for the cylinder'); self.assertFalse((taken['window'] & taken['body']).any()); self.assertEqual(found['cylinder'], d['cylinder'])
        self.assertTrue(any(inside(p, 540, 400) for p in found['plates']['hammer']['outer']), 'the hammer reaches to its pin inside the frame')

    def test_the_seat_is_the_frame_tails_height_over_the_hand(self):
        gun = {'length': .19, 'slide': [(20, 100), (900, 200)], 'grip': [(120, 300), (400, 900)], 'hand': (250, 700)}; area = np.zeros((1000, 1900), bool)      # .1 mm a pixel
        area[100:300, 20:1500] = True; area[300:900, 240:500] = True; self.assertAlmostEqual(T.seat(gun, area), (700 - 299) * 1e-4, delta=.0002)
        self.assertAlmostEqual(T.seat({**gun, 'hand': (250, 800)}, area), (800 - 299) * 1e-4, delta=.0002, msg='a lower origin lifts the gun in the hand')

    def test_the_seat_of_a_short_tail_or_behind_a_stock_is_the_tails_too(self):
        gun = {'length': .19, 'slide': [(60, 100), (900, 200)], 'grip': [(120, 300), (400, 900)], 'hand': (250, 700)}; area = np.zeros((1000, 1900), bool); area[100:300, 60:1500] = True; area[300:900, 100:500] = True      # a tail of 4 mm
        self.assertAlmostEqual(T.seat(gun, area), (700 - 299) * 1e-4, delta=.0002); far = {**gun, 'slide': [(560, 100), (1400, 200)], 'grip': [(620, 300), (900, 900)], 'hand': (750, 700)}
        area = np.zeros((1000, 1900), bool); area[100:300, 520:1800] = True; area[300:900, 740:1000] = True; stock = [(0, 90), (520, 90), (520, 600), (0, 600)]; area[100:600, 0:520] = True
        self.assertAlmostEqual(T.seat({**far, 'extras': [('stock', .011, stock)]}, area), (700 - 299) * 1e-4, delta=.0002)

    def test_a_knob_on_a_sight_and_a_named_slide_piece_belong_to_the_slide(self):
        area = np.ones((1338, 1900), bool); area[530:690, 820:1000] = False      # the trigger's opening
        found, _ = T.trace('fn57', area); drum = next(k for k in found['knobs'] if k[:2] == (308, 74)); self.assertEqual(found['sights'][int(drum[-1][6:])][0], 'slide')
        area = np.ones((1207, 1900), bool); area[500:660, 890:1070] = False
        found, _ = T.trace('security', area); self.assertIn('slide rod', found['plates'])

    def test_a_drawn_gun_is_cut_into_all_its_parts(self):
        from PIL import Image, ImageDraw
        d = T.PISTOLS['government']; im = Image.new('1', (1900, 1161)); pen = ImageDraw.Draw(im)
        for key in ('slide', 'guard', 'grip', 'floor'): pen.polygon([tuple(p) for p in d[key]], fill=1)
        pen.rectangle([40, 300, 1690, 430], fill=1); pen.rectangle([1800, 90, 1899, 235], fill=1); pen.rounded_rectangle([636, 378, 987, 557], 60, fill=0); pen.polygon([tuple(p) for p in d['trigger']], fill=1)
        found, taken = T.trace('government', np.asarray(im)); self.assertEqual({'slide', 'trigger', 'hood', 'guard', 'floor', 'body', 'sight 0', 'sight 1'} - set(found['plates']), {'sight 0', 'sight 1'} - set(found['plates']))
        self.assertEqual(len(found['plates']['guard']['outer']), 1); hole = max(found['plates']['guard']['holes'], key=len); self.assertTrue(inside(hole, 900, 460)); self.assertTrue(inside(hole, 745, 500), 'the trigger moves in the opening')
        self.assertEqual([on for *_, on in found['knobs']], ['grip', 'guard']); self.assertFalse((taken['slide'] & taken['body']).any()); self.assertLess(found['grip'][0][0], found['grip'][-1][0])


class Dip(unittest.TestCase):
    """The Colt's and the Elite's slides fall away before the muzzle; the hollow under them came out of the top as a black slit."""
    def test_a_level_slide_has_none(self): self.assertIsNone(T.dip(self.gun, [(100, 60), (1900, 60), (1900, 300), (100, 300)], 1850))

    def test_the_hollow_goes_down_where_the_top_does(self):
        column, row = T.dip(self.gun, [(100, 60), (1700, 60), (1860, 100), (1860, 300), (100, 300)], 1850); self.assertTrue(1700 < column < 1760, column); self.assertAlmostEqual(row, 97.5, delta=1)

    def test_it_never_cuts_into_the_barrel(self):
        row = T.dip(self.gun, [(100, 60), (1600, 60), (1650, 180), (1860, 190), (1860, 300), (100, 300)], 1850)[1]; k = self.gun['length'] / 1900; self.assertLess(row + self.gun['wall'] / k, self.gun['bore'] - self.gun['barrel'][0])

    gun = {'top': 60, 'wall': .002, 'length': .2, 'bore': 220, 'barrel': (70, 1100, 1897)}

if __name__ == '__main__': unittest.main()
