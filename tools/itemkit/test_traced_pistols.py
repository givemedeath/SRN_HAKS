"""Recreated pistols: the cut of a picture's outline along a gun's areas, and that every gun's areas make sense."""
import json
import re
import unittest
from pathlib import Path

import numpy as np

from tools.itemkit import procgun
from tools.itemkit import traced_pistols as T

REPO = Path(__file__).resolve().parents[2]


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
            self.assertEqual(items[d['item']]['blueprints'], [procgun.names(d['item'], d['part'])['blueprint']], gun)
            self.assertTrue((REPO / f'srn_weapon/wbwsl_b_{d["part"]:03d}.mdl').is_file(), gun)

    def test_the_moving_parts_fit_in_each_other(self):
        for gun, d in T.PISTOLS.items():
            k = d['length'] / 1900; slide, housing, body, grip = d['half']; travel = d.get('stroke', T.STROKE) / k; xs = [x for x, _ in d['slide']]
            self.assertGreater(slide, body, gun); self.assertTrue(12 <= grip <= 18, gun); self.assertEqual(bool(housing), 'housing' in d, gun)
            self.assertTrue(('port' in d) != ('gap' in d), gun); behind = min(x for x, _ in d['port']) if 'port' in d else d['gap'][0]
            self.assertGreater(behind - travel, min(xs), f'{gun}: the bright chamber would stick out of the closed slide')
            self.assertTrue(.20 < d['length'] < .40 and .03 <= travel * k <= .04, gun)

    def test_the_chamber_floor_stays_above_the_trigger(self):
        for gun, d in T.PISTOLS.items():
            low = d['gap'][2] if 'gap' in d else d.get('floorRow', max(y for _, y in d['slide']) - 4); opening = min(y for _, y in d['trigger'])
            self.assertLess(low, opening + 12, f'{gun}: the dark floor under the chamber would hang into the trigger guard')

    def test_only_the_needler_fires_gas(self):
        self.assertEqual({gun: d['fires'] for gun, d in T.PISTOLS.items() if 'fires' in d}, {'tiffani': 'gas'})      # as published in weapon wave 13

    def test_the_seat_is_the_frame_tails_height_over_the_hand(self):
        gun = {'length': .19, 'slide': [(20, 100), (900, 200)], 'grip': [(120, 300), (400, 900)], 'hand': (250, 700)}; area = np.zeros((1000, 1900), bool)      # .1 mm a pixel
        area[100:300, 20:1500] = True; area[300:900, 240:500] = True; self.assertAlmostEqual(T.seat(gun, area), (700 - 299) * 1e-4, delta=.0002)
        self.assertAlmostEqual(T.seat({**gun, 'hand': (250, 800)}, area), (800 - 299) * 1e-4, delta=.0002, msg='a lower origin lifts the gun in the hand')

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


if __name__ == '__main__': unittest.main()
