"""A brief says what an outfit is made of before its image is made, and the bake is sorted by it."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from . import brief, texture

SITEGUARD = Path(__file__).with_name('briefs') / 'corpsec-siteguard-male.json'
GREY, TAN, BLUE, SAGE = [128, 128, 128], [196, 160, 110], [150, 180, 220], [150, 190, 150]
PINNED_2 = '60743c77617114b4797affd2331e951dd21be749d28bca46f17c842504f8294a'  # construction version 2, never edited
PINNED_3 = '483b80a220815801bac2080b803692360c87a681a4d5523ed5b321c143916f90'  # and version 3


def document(*materials):
    rows = materials or (('fabric', 'cloth', GREY), ('gear', 'leather', TAN), ('plates', 'metal', BLUE))
    return {'schemaVersion': 1, 'kind': brief.KIND, 'model': 'test-outfit', 'pads': [], 'construction': max(brief.CONSTRUCTIONS),
            'materials': [{'name': name, 'kind': kind, 'colour': colour, 'look': name.upper() + ' look', 'wears': f'the {name} things.'}
                          for name, kind, colour in rows],
            'prompt': 'An outfit.\n\n' + brief.MARK + '\n\n' + brief.BUILT + '\n\nPlain white background.'}


def shown(*colours):
    return {'colours': np.array(colours, float) / 255}


class BriefTests(unittest.TestCase):
    def test_a_brief_lists_its_materials_with_their_kinds(self):
        given = document()
        self.assertIs(brief.validate(given), given)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'brief.json'
            path.write_text(json.dumps(given), encoding='utf-8')
            self.assertEqual(brief.load(path), given)
        changes = (lambda d: d.update(kind='something else'), lambda d: d.update(schemaVersion=2), lambda d: d.pop('materials'),
                   lambda d: d.update(model=' '), lambda d: d.update(extra=1), lambda d: d.update(materials=[]),
                   lambda d: d.update(prompt='no place for the colours'), lambda d: d.update(prompt=brief.MARK * 2),
                   lambda d: d.update(pads=['l', 'x']), lambda d: d.update(pads=['l', 'l']), lambda d: d.update(pads='lr'),
                   lambda d: d['materials'][0].update(kind='silk'), lambda d: d['materials'][0].pop('kind'),
                   lambda d: d['materials'][0].update(colour=[128, 128]), lambda d: d['materials'][0].update(colour=[128, 128, 256]),
                   lambda d: d['materials'][0].update(colour=[0.5, 0.5, 0.5]), lambda d: d['materials'][0].update(shown='grey'),
                   lambda d: d['materials'][0].update(look=''), lambda d: d['materials'][0].update(wears=''),
                   lambda d: d['materials'][0].update(note='x'), lambda d: d['materials'][1].update(name='fabric'))
        for change in changes:
            broken = copy.deepcopy(given)
            change(broken)
            with self.assertRaises(ValueError):
                brief.validate(broken)
        with self.assertRaises(ValueError):
            brief.validate([given])

    def test_a_kind_has_two_channels_and_so_at_most_two_materials(self):
        two = document(('shirt', 'cloth', GREY), ('trousers', 'cloth', BLUE), ('gear', 'leather', TAN))
        self.assertEqual(texture.channels([material['kind'] for material in brief.validate(two)['materials']]),
                         [('cloth1', 'cloth1'), ('cloth2', 'cloth2'), ('leather1', 'leather2')])
        with self.assertRaises(ValueError):
            brief.validate(document(('a', 'cloth', GREY), ('b', 'cloth', BLUE), ('c', 'cloth', TAN)))
        # a third cloth tinted on a kind the outfit has no use for: it stays cloth, and takes that kind's channels
        three = document(('jacket', 'cloth', GREY), ('trousers', 'cloth', BLUE), ('shirt', 'cloth', TAN))
        three['materials'][2]['tint'] = 'leather'
        self.assertEqual([brief.tinted(material) for material in brief.validate(three)['materials']], ['cloth', 'cloth', 'leather'])
        self.assertEqual(texture.channels([brief.tinted(material) for material in three['materials']]),
                         [('cloth1', 'cloth1'), ('cloth2', 'cloth2'), ('leather1', 'leather2')])
        self.assertEqual(brief.composed(three), brief.composed({**three, 'materials': [{k: v for k, v in m.items() if k != 'tint'} for m in three['materials']]}))
        for wrong in ('cloth', 'silk', 1):  # its own kind, no kind
            with self.assertRaises(ValueError):
                brief.validate({**three, 'materials': three['materials'][:2] + [{**three['materials'][2], 'tint': wrong}]})
        self.assertEqual(brief.channels(three['materials']), [('cloth1', 'cloth1'), ('cloth2', 'cloth2'), ('leather1', 'leather2')])
        # named channels: the reference image's colours say what is tinted where, the same on every outfit of a convention
        named = [{**m, 'channel': n} for m, n in zip(three['materials'], (2, 1, 2))]
        self.assertEqual(brief.channels(brief.validate({**three, 'materials': named})['materials']),
                         [('cloth2', 'cloth2'), ('cloth1', 'cloth1'), ('leather2', 'leather2')])
        for channels in ((1, 1, 2), (1, None, 2), (3, 1, 2)):  # two on one channel, one of a kind unnamed, no such channel
            with self.assertRaises(ValueError):
                brief.validate({**three, 'materials': [{**m, **({} if n is None else {'channel': n})} for m, n in zip(three['materials'], channels)]})
        crowded = document(('a', 'cloth', GREY), ('b', 'leather', BLUE), ('c', 'leather', TAN), ('d', 'cloth', [200, 90, 90]))
        crowded['materials'][3]['tint'] = 'leather'
        with self.assertRaises(ValueError):  # three tinted on leather
            brief.validate(crowded)
        crowded['materials'][2]['unworn'] = True  # gloves cut off with the bare hands take no channel
        brief.validate(crowded)
        for key, value in (('channel', 1), ('tint', 'cloth')):
            with self.assertRaisesRegex(ValueError, 'names no channel, tint or slots'):
                brief.validate({**crowded, 'materials': crowded['materials'][:2] + [{**crowded['materials'][2], key: value}] + crowded['materials'][3:]})

    def test_a_material_may_list_the_slots_it_is_worn_on(self):
        given = document(('shirt', 'cloth', GREY), ('boots', 'leather', TAN))
        self.assertTrue(all(brief.on(given['materials'][1], slot) for slot in brief.SLOTS))  # anywhere, unless it says
        boots = lambda slots: {**given, 'materials': [given['materials'][0], {**given['materials'][1], 'slots': slots}]}
        worn = brief.validate(boots(['shin', 'foot']))['materials'][1]
        self.assertEqual([slot for slot in brief.SLOTS if brief.on(worn, slot)], ['shin', 'foot'])
        for wrong in ([], ['foot', 'foot'], ['toe'], 'foot'):
            with self.assertRaisesRegex(ValueError, 'slots lists the slots'):
                brief.validate(boots(wrong))
        from . import bake
        self.assertEqual(brief.SLOTS, bake.SLOTS)

    def test_the_metal_channels_are_for_metal_and_for_what_is_marked_shiny(self):
        given = document(('shirt', 'cloth', GREY), ('coat', 'leather', BLUE), ('plates', 'metal', TAN))
        brief.validate(given)
        with_coat = lambda **how: {**given, 'materials': [given['materials'][0], {**given['materials'][1], **how}, given['materials'][2]]}
        with self.assertRaisesRegex(ValueError, 'for metal and for what is shiny'):  # a T-shirt on metal 1 came out glossy in the client
            brief.validate(with_coat(tint='metal'))
        shiny = brief.validate(with_coat(tint='metal', shiny=True))  # patent leather says so itself
        self.assertEqual(brief.channels(shiny['materials']), [('cloth1', 'cloth2'), ('metal1', 'metal1'), ('metal2', 'metal2')])
        for wrong in (with_coat(shiny=True), with_coat(tint='cloth', shiny=True), with_coat(tint='metal', shiny=False)):
            with self.assertRaises(ValueError):
                brief.validate(wrong)
        for path in sorted(SITEGUARD.parent.glob('*.json')):  # no brief of the kit's own tints a dull material on metal
            for material in brief.load(path)['materials']:
                self.assertTrue(brief.tinted(material) != 'metal' or material['kind'] == 'metal' or material.get('shiny'), path.name)
        with self.assertRaises(ValueError):  # seven materials: the game has six channels
            brief.validate(document(*[(str(k), texture.KINDS[k % 3], [30 * k, 200 - 20 * k, 90]) for k in range(7)]))

    def test_the_image_prompt_is_written_from_the_materials(self):
        given = document()
        text = brief.prompt(given)
        self.assertEqual(text, 'An outfit.\n\nThree clearly different colours, each one flat and matte:\n1. FABRIC look: the fabric things.\n'
                               '2. GEAR look: the gear things.\n3. PLATES look: the plates things.\n\n'
                               + brief.CONSTRUCTIONS[given['construction']] + '\n\nPlain white background.')
        self.assertNotIn(brief.MARK, text)
        self.assertNotIn(brief.BUILT, text)
        self.assertTrue(brief.colours(document(('fabric', 'cloth', GREY))).startswith('One colour, flat and matte:\n1. FABRIC look'))
        self.assertTrue(brief.colours(document(*[(str(k), texture.KINDS[k % 3], GREY) for k in range(6)])).startswith('Six clearly'))
        with self.assertRaises(ValueError):  # a brief that does not hold up is not prompted from
            brief.prompt({**given, 'materials': []})

    def test_a_brief_names_the_construction_paragraph_its_prompt_holds(self):
        given = document()
        plain = {key: value for key, value in given.items() if key != 'construction'}  # as briefs were before the rules
        plain['prompt'] = plain['prompt'].replace(brief.BUILT + '\n\n', '')
        self.assertEqual(brief.composed(brief.validate(plain)), 'An outfit.\n\n' + brief.colours(plain) + '\n\nPlain white background.')
        for wrong in ({**given, 'construction': 0}, {**given, 'construction': True}, {**given, 'construction': '1'},
                      {**given, 'prompt': plain['prompt']}, {**plain, 'prompt': given['prompt']},  # the paragraph named and not placed, placed and not named
                      {**given, 'prompt': given['prompt'] + brief.BUILT}):
            with self.assertRaises(ValueError):
                brief.validate(wrong)
        text = brief.CONSTRUCTIONS[1]
        for said in ('one solid, simple shape', 'at most one guard', 'below the shoulder', 'round the middle', 'ends well short of the armpits'):
            self.assertIn(said, text)
        # a sealed folder's prompt is written from this paragraph, so it is never edited: a change is a new version
        self.assertEqual(hashlib.sha256(text.encode('utf-8')).hexdigest(), 'cec94d401f7e9ec5cde8db9d626737b5453282f4959cc7b0f0d6c10785a92990')

    def test_the_second_construction_draws_no_shoulder_pads(self):
        first, second = (brief.CONSTRUCTIONS[version].split('\n') for version in (1, 2))
        changed = [k for k in range(len(first)) if first[k] != second[k]]
        self.assertEqual((len(second), changed), (len(first), [3]))  # only the shoulder rule
        self.assertTrue(second[3].startswith('3. Nothing is worn on the shoulders: no shoulder pad, pauldron or guard'))
        self.assertNotIn('shoulder guard sits', brief.CONSTRUCTIONS[2])
        self.assertTrue(all(version >= brief.PADLESS for version in brief.CONSTRUCTIONS if version > 2))
        self.assertEqual(hashlib.sha256(brief.CONSTRUCTIONS[2].encode('utf-8')).hexdigest(), PINNED_2)
        # a brief drawn to it lists no pads; one drawn before, or before the rules, may
        with self.assertRaises(ValueError) as refused:
            brief.validate({**document(), 'pads': ['l', 'r']})
        self.assertIn('no shoulder pads', str(refused.exception))
        earlier = {**document(), 'pads': ['l', 'r'], 'construction': 1}
        self.assertEqual(brief.validate(earlier)['pads'], ['l', 'r'])
        with self.assertRaises(ValueError):  # and seals no new folder
            with tempfile.TemporaryDirectory() as folder:
                brief.seal(earlier, Path(folder) / 'new')

    def test_no_material_but_the_garments_own_is_put_on_a_robes_upper_arms_or_shoulders(self):
        robe = lambda: {**{key: value for key, value in document().items() if key not in ('pads', 'construction')}, 'accessory': 'robe',
                        'prompt': 'A jacket.\n\n' + brief.MARK + '\n\nPlain white background.'}
        with tempfile.TemporaryDirectory() as folder:
            outfit = document()
            outfit['materials'][1]['wears'] = 'the vest with its shoulder straps.'  # an outfit's parts are rigid: not held to it
            self.assertTrue(brief.seal(outfit, Path(folder) / 'outfit'))
            self.assertTrue(brief.seal(robe(), Path(folder) / 'plain'))
            garment = robe()
            garment['materials'][0]['wears'] = 'the jacket, its shoulders and long sleeves.'  # the garment's own channel may
            self.assertTrue(brief.seal(garment, Path(folder) / 'own'))
            for said in ('a broad band round each upper sleeve.', 'stripes over the Shoulders.', 'an armband.', 'patches on the biceps.'):
                banded = robe()
                banded['materials'][1]['wears'] = said
                with self.assertRaisesRegex(ValueError, 'one channel'):
                    brief.seal(banded, Path(folder) / 'banded')
                self.assertFalse((Path(folder) / 'banded').exists())
            unworn = robe()
            unworn['materials'][1].update(unworn=True, wears='a band round each upper sleeve, drawn and cut off.')
            unworn['materials'][1].pop('channel', None)
            self.assertTrue(brief.seal(unworn, Path(folder) / 'unworn'))
            street = brief.load(Path(brief.__file__).with_name('briefs') / 'street-casual-jacket.json')  # the jacket that taught it
            with self.assertRaisesRegex(ValueError, 'panels: the upper arms'):
                brief.seal(street, Path(folder) / 'street')

    def test_the_third_construction_names_no_piece_or_place_to_forbid_it(self):
        # two images drawn to version 2 put guards on the forearms and straps round the thighs: what it named
        text = brief.CONSTRUCTIONS[3]
        self.assertEqual(max(brief.CONSTRUCTIONS), 3)
        self.assertEqual(len(text.split('\n')), len(brief.CONSTRUCTIONS[2].split('\n')))  # the same five rules
        for named in ('elbow', 'forearm', 'upper arm', 'thigh', 'shin', 'knee', 'wrist', 'ankle', 'hip', 'pauldron', 'shoulder pad', 'vest', 'carrier',
                      'no ', 'not ', 'nothing', 'never'):
            self.assertNotIn(named, text.lower())
        for said in ('one solid, simple shape', 'single one-piece shell', 'plain, smooth cloth', 'round the middle of a limb', 'well short of the armpits'):
            self.assertIn(said, text)
        self.assertEqual(hashlib.sha256(text.encode('utf-8')).hexdigest(), PINNED_3)
        self.assertEqual(brief.load(SITEGUARD.with_name('corpsec-facility-male.json'))['construction'], 3)

    def test_a_brief_names_the_slots_it_leaves_to_the_body_and_those_it_shares_with_its_skin(self):
        given = {**document(), 'bare': ['forearm'], 'skin': ['bicep']}
        self.assertEqual(brief.validate(given), given)
        self.assertEqual(brief.composed(given), brief.composed(document()))  # a fact for the bake: the prompt's words are the prompt's
        self.assertEqual(set(brief.BARE), {'chest', 'pelvis', 'bicep', 'forearm', 'hand', 'thigh', 'shin', 'foot'})  # any slot an outfit fills
        for bare in (['hand'], ['forearm', 'hand'], ['shin', 'foot'], ['chest', 'bicep', 'forearm', 'hand'], ['pelvis', 'thigh'], ['thigh']):
            self.assertEqual(brief.validate({**document(), 'bare': bare})['bare'], bare)
        for wrong in ({'skin': ['forearm']}, {'bare': 'forearm'}, {'bare': ['forearm', 'forearm']}, {'skin': [1]}, {'skin': ['chest']},
                      {'bare': ['shoulder']}, {'skin': ['hand']}, {'bare': ['bicep'], 'skin': ['bicep']},
                      {'bare': ['chest']}, {'bare': ['pelvis', 'shin']}):  # a torso slot left with its limb kept
            with self.assertRaises(ValueError):
                brief.validate({**document(), **wrong})

    def test_materials_drawn_too_alike_are_not_prompted_for(self):
        # the first outfit's cloth and plates: a neutral grey and a pale blue-grey
        alike = document(('fabric', 'cloth', GREY), ('gear', 'leather', TAN), ('plates', 'metal', [170, 180, 190]))
        with self.assertRaises(ValueError) as refused:
            brief.prompt(alike)
        self.assertIn('fabric and plates', str(refused.exception))
        brief.validate(alike)  # it still describes an outfit that exists
        brief.prompt(document(('fabric', 'cloth', GREY), ('gear', 'leather', TAN), ('plates', 'metal', BLUE), ('trim', 'metal', SAGE)))

    def test_the_outfits_materials_are_matched_to_the_briefs(self):
        given = document()
        names = lambda found: [material['name'] for material in brief.worn(given, found)]
        self.assertEqual(names(shown(TAN, BLUE, GREY)), ['gear', 'plates', 'fabric'])
        # every material a little warmer and darker than asked for: still each its own
        cast = lambda colour: [int(colour[0] * 0.85 + 6), int(colour[1] * 0.82), int(colour[2] * 0.7)]
        self.assertEqual(names(shown(cast(GREY), cast(BLUE), cast(TAN))), ['fabric', 'plates', 'gear'])
        self.assertEqual([material['kind'] for material in brief.worn(given, shown(BLUE, TAN, GREY))], ['metal', 'leather', 'cloth'])
        with self.assertRaises(ValueError):  # the outfit shows two materials, the brief lists three
            brief.worn(given, shown(TAN, GREY))
        # two materials the outfit shows half way between two of the brief's: which is which cannot be told
        between = [(a + b) // 2 for a, b in zip(GREY, BLUE)]
        with self.assertRaises(ValueError) as refused:
            brief.worn(given, shown(between, between, TAN))
        self.assertIn('shown', str(refused.exception))
        # recorded as shown, they are matched by that
        drifted = copy.deepcopy(given)
        drifted['materials'][0]['shown'], drifted['materials'][2]['shown'] = [100, 110, 100], [160, 150, 170]
        self.assertEqual([material['name'] for material in brief.worn(drifted, shown([158, 149, 168], TAN, [102, 111, 99]))], ['plates', 'gear', 'fabric'])
        self.assertEqual(brief.worn(document(('fabric', 'cloth', GREY)), shown(TAN))[0]['name'], 'fabric')  # one material is that one

    def test_the_first_outfits_brief_holds_and_sorts_its_materials(self):
        given = brief.load(SITEGUARD)
        self.assertEqual([(material['name'], material['kind']) for material in given['materials']],
                         [('fabric', 'cloth'), ('gear', 'leather'), ('plates', 'metal')])
        self.assertEqual(given['pads'], ['l', 'r'])
        # as its bake found them: fabric, gear, plates, and in another order
        found = shown([95, 89, 77], [135, 102, 65], [138, 140, 143])
        self.assertEqual([material['kind'] for material in brief.worn(given, found)], ['cloth', 'leather', 'metal'])
        self.assertEqual([material['name'] for material in brief.worn(given, shown([140, 143, 145], [95, 89, 77], [136, 103, 66]))],
                         ['plates', 'fabric', 'gear'])
        # its cloth and plates were asked for too alike: the same colours are not asked for again
        with self.assertRaises(ValueError):
            brief.prompt(given)
        self.assertIn('MEDIUM NEUTRAL GREY cloth', brief.colours(given))

    def test_the_first_outfits_second_brief_asks_for_colours_that_can_be_told_apart(self):
        first, second = brief.load(SITEGUARD), brief.load(SITEGUARD.with_name('corpsec-siteguard-male-2.json'))
        self.assertEqual(second['model'], first['model'])
        self.assertEqual([(material['name'], material['kind']) for material in second['materials']],
                         [(material['name'], material['kind']) for material in first['materials']])
        self.assertEqual(second['pads'], first['pads'])
        self.assertIn('BRIGHT LIGHT SKY BLUE hard plastic', brief.prompt(second))  # written: no two materials are drawn too alike

    def test_a_material_drawn_but_cut_off_with_a_bare_slot_is_not_among_the_baked_outfits(self):
        given = document(('fabric', 'cloth', GREY), ('gloves', 'leather', TAN), ('plates', 'metal', BLUE))
        given['materials'][1]['unworn'] = True
        brief.validate(given)
        self.assertEqual([material['name'] for material in brief.baked(given)], ['fabric', 'plates'])
        names = lambda found, **how: [material['name'] for material in brief.worn(given, found, **how)]
        self.assertEqual(names(shown(TAN, BLUE, GREY)), ['gloves', 'plates', 'fabric'])  # the whole mesh shows the gloves
        self.assertEqual(names(shown(BLUE, GREY), cut=True), ['plates', 'fabric'])  # the parts cut from it do not
        with self.assertRaisesRegex(ValueError, 'shows 2 materials and its brief lists 3'):
            brief.worn(given, shown(BLUE, GREY))
        given['materials'][1]['unworn'] = False
        with self.assertRaisesRegex(ValueError, 'unworn is true or left out'):
            brief.validate(given)

    def test_a_brief_may_say_how_worn_it_is_drawn_and_what_colours_its_concept_wears(self):
        given = document()
        given['wear'] = 0.35
        given['materials'][0]['suggested'] = [40, 48, 70]
        self.assertIs(brief.validate(given), given)
        self.assertNotIn('suggested', brief.prompt(given))  # neither reaches the image: it is drawn light, flat and clean
        self.assertEqual(brief.prompt(given), brief.prompt(document()))
        for change in (lambda d: d.update(wear=1.5), lambda d: d.update(wear=-0.1), lambda d: d.update(wear='some'), lambda d: d.update(wear=True),
                       lambda d: d['materials'][0].update(suggested=[40, 48]), lambda d: d['materials'][0].update(suggested=[0.2, 0.2, 0.3]),
                       lambda d: d['materials'][0].update(suggested='navy')):
            broken = copy.deepcopy(given)
            change(broken)
            with self.assertRaises(ValueError):
                brief.validate(broken)
        for whole in (0, 1):
            brief.validate({**given, 'wear': whole})


if __name__ == '__main__':
    unittest.main()
