"""Firearm allocation and surgical private-override regressions."""
import copy
import unittest
import numpy as np

from . import firearms as f
from .contracts import model_names
from .fixture import blueprint
from .firearm_native import placeholder_geometry, placeholder_ascii, variant_blueprint


TABLE = (b'2DA V2.0\r\n\r\n// keep this byte-for-byte\r\n'
         b'label ItemClass ModelType MinRange MaxRange WeaponWield AmmunitionType\r\n'
         b'1 longsword WSwLs 2 10 100 **** ****\r\n'
         b'61\tsling\tWBwSl   0  0 50 10 3\r\n'
         b'62 other thing 0 0 100 7 1\r\n')


class FirearmTests(unittest.TestCase):
    def test_longarm_raw_addresses_support_eighty_distinct_complete_assemblies(self):
        occupied={'wbwxh_t_011.mdl','iwbwxh_b_012.dds','sr_ar_013.mtr'}
        values=[]
        for i in range(80):
            a=f.longarm_plan(None,occupied,'sr_ar',f'ar{i}')
            v=a['variants'][0];values.append(a['appearanceByte'])
            self.assertEqual(a['baseItem'],6)
            self.assertEqual(v['utiParts'],{'ModelPart1':15,'ModelPart2':15,'ModelPart3':a['appearanceByte']})
            counts={p:{'visible':4,'shadow':0} for p in f.PART_FIELDS};counts['t']={'visible':9992,'shadow':500}
            self.assertTrue(f.validate_assembly(a,v,counts))
            self.assertEqual(variant_blueprint(a,v,counts,'AK')['BaseItem']['value'],6)
            self.assertEqual(len(a['resources']),4 if i else 8)     # the first one writes the shared pair
            self.assertFalse(set(a['resources'])&occupied)
            occupied.update(a['resources'])
        self.assertEqual(len(set(values)),80)
        self.assertTrue(any(n>100 for n in values))

    def test_longarm_explicit_address_collisions_and_mixed_parts_reject(self):
        for n in [0,10,20,256,True]:
            with self.assertRaises(ValueError): f.longarm_plan(n,[],'sr_a','sr_a')
        for suffix in ['wbwxh_t_025.mdl','iwbwxh_t_025.dds','sr_a_025.txi','sr_a_5.uti']:
            with self.assertRaisesRegex(ValueError,'collision'): f.longarm_plan(25,[suffix],'sr_a','sr_a')
        # only bottom and middle parts hide at 015: the AK-98's own top part can be rebuilt there
        self.assertEqual(f.longarm_plan(15,[],'sr_a','sr_a')['variants'][0]['models']['t'],'wbwxh_t_015')
        for half in ['wbwxh_b_015.mdl','iwbwxh_m_015.dds']:
            with self.assertRaisesRegex(ValueError,'Placeholder'): f.longarm_plan(25,[half],'sr_a','sr_a')
        # other guns' hidden parts at the number do not matter: only the top part is the gun
        self.assertEqual(f.longarm_plan(25,['wbwxh_b_025.mdl','wbwxh_m_025.mdl'],'sr_a','sr_a')['appearanceByte'],25)
        a=f.longarm_plan(25,[],'sr_a','sr_a');v=a['variants'][0]
        v['models']['b']='wbwxh_b_011'
        counts={p:{'visible':4,'shadow':0} for p in f.PART_FIELDS}
        with self.assertRaisesRegex(ValueError,'Mixed'): f.validate_assembly(a,v,counts)

    def test_longarm_packages_with_private_placeholders_still_validate(self):
        a=f.longarm_plan(25,[],'sr_a','sr_a');v=a['variants'][0];del a['placeholderNumber']
        counts={p:{'visible':4,'shadow':0} for p in f.PART_FIELDS}
        with self.assertRaisesRegex(ValueError,'Mixed'): f.validate_assembly(a,v,counts)
        for p in 'bm':
            v['models'][p]=f'wbwxh_{p}_025';v['icons'][p]='i'+v['models'][p];v['utiParts'][f.PART_FIELDS[p]]=25
        self.assertTrue(f.validate_assembly(a,v,counts))

    def test_longarm_effective_identity_and_dimensions_are_verified(self):
        table=(b'2DA V2.0\n\nlabel ItemClass ModelType MinRange MaxRange InvSlotWidth InvSlotHeight\n'
               b'6 heavycrossbow WBwXh 2 10 100 2 4\n')
        self.assertEqual(f.longarm_row(table)[0],'6')
        for old,new in [(b'WBwXh',b'WBwSl'),(b' 2 10',b' 0 10'),(b'2 4',b'1 2'),(b'6 heavy',b'5 heavy')]:
            with self.assertRaises(ValueError): f.longarm_row(table.replace(old,new))

    SHARED = tuple(f'{n}.{e}' for p in 'bmt' for n, e in ((f'wbwsl_{p}_011', 'mdl'), (f'iwbwsl_{p}_011', 'tga')))

    def allocation(self, occupied=(), colours=(1, 2), subtype='pistol'):
        return f.plan(subtype, colours, occupied, 'sr_pt', 'sr_pt')

    def test_pistol_and_reserved_slots(self):
        for subtype, slot in f.SLOTS.items():
            result = self.allocation(subtype=subtype)
            self.assertEqual(result['slot'], slot)
            self.assertEqual(result['modelIndex'], 2)
            self.assertEqual(len(result['variants']), 2)
            for variant in result['variants']:
                c = variant['colour']
                self.assertEqual(variant['utiParts'], {
                    field: 20+c if p == slot else 11 for p, field in f.PART_FIELDS.items()})
                self.assertEqual(variant['models'][slot], f'wbwsl_{slot}_02{c}')

    def test_all_colour_resources_unique_and_placeholders_complete(self):
        a = self.allocation()
        self.assertEqual(a['placeholders'], ['wbwsl_m_011', 'wbwsl_t_011'])
        self.assertEqual(len(a['resources']), len(set(a['resources'])))
        self.assertEqual(len(a['resources']), 12)
        self.assertNotEqual(a['variants'][0]['models']['b'], a['variants'][1]['models']['b'])

    def test_other_colours_of_a_shape_stay_free_and_orphan_icons_take_their_number(self):
        self.assertEqual(self.allocation(['IWBWSL_B_024.TGA', 'wbwsl_b_029.mdl'])['modelIndex'], 2)
        result = self.allocation(['IWBWSL_B_021.TGA', 'wbwsl_b_032.mdl', 'iwbwsl_b_042.dds', 'iwbwsl_b_051.mdl'])
        self.assertEqual(result['modelIndex'], 6)

    def test_automatic_number_is_the_lowest_free_one_behind_the_shipped_pair(self):
        shipped = [*self.SHARED, 'wbwsl_b_012.mdl', 'iwbwsl_b_013.tga', 'sr_pt_014.mtr']
        a = self.allocation(shipped, colours=None); v, = a['variants']
        self.assertEqual(v['utiParts'], {'ModelPart1': 15, 'ModelPart2': 11, 'ModelPart3': 11})
        self.assertEqual((a['colours'], a['placeholders']), ([5], []))
        self.assertEqual(a['resources'], ['iwbwsl_b_015.tga', 'sr_pt_015.tga', 'sr_pt_5.uti', 'wbwsl_b_015.mdl'])
        counts = {'b': {'visible': 100, 'shadow': 50}, 'm': {'visible': 4, 'shadow': 0}, 't': {'visible': 4, 'shadow': 0}}
        self.assertTrue(f.validate_assembly(a, v, counts))

    def test_automatic_number_skips_a_taken_blueprint_name(self):
        a = self.allocation([*self.SHARED, 'sr_pt_2.uti'], colours=None)
        self.assertEqual(a['variants'][0]['utiParts']['ModelPart1'], 13)
        with self.assertRaisesRegex(ValueError, 'No collision-free'):
            self.allocation([*self.SHARED, *(f'sr_pt_{c}.uti' for c in range(1, 10))], colours=None)

    def test_every_colour_of_every_shape_takes_a_gun(self):
        # 11..255 without x0 numbers, less the placeholder number itself
        occupied = set(self.SHARED); numbers = []
        for _ in range(220):
            a = self.allocation(occupied, colours=None); v, = a['variants']
            numbers.append(v['utiParts']['ModelPart1']); occupied.add(v['models']['b'] + '.mdl')
        self.assertEqual(numbers, [n for n in range(12, 256) if n % 10])
        with self.assertRaisesRegex(ValueError, 'No collision-free'): self.allocation(occupied, colours=None)

    def test_the_placeholder_number_never_takes_a_gun(self):
        for subtype, slot in f.SLOTS.items():
            self.assertEqual(self.allocation(subtype=subtype, colours=None)['variants'][0]['models'][slot], f'wbwsl_{slot}_012')

    def test_hidden_parts_cannot_point_at_another_number(self):
        for a in (self.allocation(colours=[9]), f.longarm_plan(25, [], 'sr_a', 'sr_a')):
            v, = a['variants']; counts = {q: {'visible': 4, 'shadow': 0} for q in f.PART_FIELDS}
            self.assertTrue(f.validate_assembly(a, v, counts))
            a['placeholderNumber'] = 65
            for q in f.PART_FIELDS:
                if q != a['slot']:
                    v['models'][q] = f"{a['itemClass']}_{q}_065"; v['icons'][q] = 'i' + v['models'][q]; v['utiParts'][f.PART_FIELDS[q]] = 65
            with self.assertRaisesRegex(ValueError, 'shared placeholder pair'): f.validate_assembly(a, v, counts)

    def test_packages_planned_with_their_own_placeholders_still_validate(self):
        a = self.allocation(colours=[9]); del a['placeholderNumber']; v, = a['variants']
        counts = {p: {'visible': 4, 'shadow': 0} for p in f.PART_FIELDS}
        with self.assertRaisesRegex(ValueError, 'Mixed'): f.validate_assembly(a, v, counts)
        for p in 'mt':
            v['models'][p] = f'wbwsl_{p}_019'; v['icons'][p] = 'i' + v['models'][p]; v['utiParts'][f.PART_FIELDS[p]] = 19
        self.assertTrue(f.validate_assembly(a, v, counts))

    def test_slot_reservations_do_not_consume_other_slots(self):
        self.assertEqual(self.allocation(['wbwsl_t_021.mdl'])['modelIndex'], 2)

    def test_placeholder_collisions_fail(self):
        for name in ['wbwsl_t_011.mdl', 'iwbwsl_m_011.dds', 'iwbwsl_t_011.tga']:
            with self.assertRaisesRegex(ValueError, 'Placeholder'): self.allocation([name])

    def test_the_shared_pair_is_written_once_then_relied_on(self):
        first = self.allocation(colours=[9])
        self.assertEqual(first['placeholders'], ['wbwsl_m_011', 'wbwsl_t_011'])
        self.assertTrue({'wbwsl_m_011.mdl', 'iwbwsl_m_011.tga'} <= set(first['resources']))
        shipped = [*first['resources'], 'wbwsl_b_089.mdl']
        a = f.plan('pistol', [9], shipped, 'sr_tm', 'sr_tm')
        self.assertEqual((a['modelIndex'], a['placeholders']), (2, []))
        self.assertEqual(a['variants'][0]['models'], {'b': 'wbwsl_b_029', 'm': 'wbwsl_m_011', 't': 'wbwsl_t_011'})
        self.assertFalse(set(a['resources']) & set(shipped))
        for lost in ('wbwsl_m_011.mdl', 'iwbwsl_t_011.tga'):      # half a pair is neither shared nor rewritten
            with self.assertRaisesRegex(ValueError, 'Placeholder resource collision'):
                f.plan('pistol', [9], [n for n in shipped if n != lost], 'sr_tm', 'sr_tm')

    def test_blueprint_collision_fails(self):
        with self.assertRaisesRegex(ValueError, 'Blueprint resource collision'): self.allocation(['sr_pt_2.uti'])

    def test_occupied_texture_or_material_skips_to_next_free_index(self):
        for name in ['sr_pt_021.mtr', 'sr_pt_022.txi', 'sr_pt_021.dds', 'SR_PT_022.TGA']:
            with self.subTest(name=name):
                a = self.allocation([name]); self.assertEqual(a['modelIndex'], 3)
                self.assertEqual([v['texture'] for v in a['variants']], ['sr_pt_031', 'sr_pt_032'])
        with self.assertRaisesRegex(ValueError, 'No collision-free'):
            self.allocation([f'sr_pt_{i:02d}1.tga' for i in range(1, 26)])

    def test_no_identity_aliasing(self):
        with self.assertRaises(ValueError): f.plan('pistol', [1, 2], [], 'this_resref_is_too_long', 'item')
        with self.assertRaises(ValueError): f.plan('pistol', [1, 2], [], '../bad', 'item')

    def test_bad_colours_rejected(self):
        for colours in [[], [1, 1], [0], [10], [True], [1, 3], ['1']]:
            with self.subTest(colours=colours), self.assertRaises(ValueError): self.allocation(colours=colours)

    def test_exhaustion_and_byte_limit(self):
        occupied = [f'wbwsl_b_{i*10+1:03d}.mdl' for i in range(2, 26)]     # 011 is the placeholder number
        with self.assertRaisesRegex(ValueError, 'No collision-free'): self.allocation(occupied)
        occupied.pop()
        self.assertEqual(self.allocation(occupied)['modelIndex'], 25)
        with self.assertRaisesRegex(ValueError, 'No collision-free'):      # 256 is past the byte
            self.allocation([f'wbwsl_b_{i*10+6:03d}.mdl' for i in range(1, 25)], colours=[6])

    def test_private_override_changes_only_model_type_when_range_sufficient(self):
        output, evidence = f.private_override(TABLE, self.allocation())
        self.assertEqual(output, TABLE.replace(b'WBwSl   0', b'WBwSl   2'))
        self.assertEqual(evidence['changes'], {'ModelType': {'before': '0', 'after': '2'}})

    def test_range_extended_only_as_required(self):
        a = self.allocation([f'iwbwsl_b_0{i}1.tga' for i in (2, 3, 4)])
        output, evidence = f.private_override(TABLE, a)
        self.assertEqual(output, TABLE.replace(b'WBwSl   0  0 50', b'WBwSl   2  0 52'))
        self.assertEqual(evidence['changes']['MaxRange']['after'], '52')
        self.assertTrue(evidence['unrelatedBytesPreserved'])
        same, second = f.private_override(output, a)
        self.assertEqual(same, output)
        self.assertEqual(second['changes'], {})

    def test_bom_default_and_missing_final_newline_preserved(self):
        source = b'\xef\xbb\xbf'+TABLE.replace(b'\r\n\r\n', b'\r\nDEFAULT: ****\r\n', 1).rstrip(b'\r\n')
        result, _ = f.private_override(source, self.allocation())
        self.assertEqual(result, source.replace(b'WBwSl   0', b'WBwSl   2'))

    def test_wrong_native_identity_fails(self):
        for source in [TABLE.replace(b'61\t', b'60\t'), TABLE.replace(b'WBwSl', b'Foo'),
                       TABLE.replace(b'WBwSl   0', b'WBwSl   1'), TABLE.replace(b'0 50 10', b'0 256 10')]:
            with self.assertRaises(ValueError): f.private_override(source, self.allocation())

    def test_complete_budget_and_exact_assembly(self):
        a = self.allocation(); v = a['variants'][0]
        counts = {'b': {'visible': 37492, 'shadow': 500},     # the 37500 firearm cap of 2026-11-17
                  'm': {'visible': 4, 'shadow': 0}, 't': {'visible': 4, 'shadow': 0}}
        self.assertTrue(f.validate_assembly(a, v, counts))
        counts['b']['visible'] += 1
        with self.assertRaisesRegex(ValueError, 'Complete'): f.validate_assembly(a, v, counts)
        counts['b']['visible'] -= 1
        counts['t']['shadow'] = 4
        with self.assertRaisesRegex(ValueError, 'Placeholder'): f.validate_assembly(a, v, counts)
        counts['t']['shadow'] = 0
        mixed = copy.deepcopy(v); mixed['models']['b'] = 'wbwsl_b_031'
        with self.assertRaisesRegex(ValueError, 'Undeclared'): f.validate_assembly(a, mixed, counts)
        v['models']['b'] = 'wbwsl_b_031'
        with self.assertRaisesRegex(ValueError, 'Mixed'): f.validate_assembly(a, v, counts)

    def test_legacy_melee_naming_and_blueprint_unchanged(self):
        profile = {'family': 'longsword', 'nativePackaging': 'enabled', 'native': {'itemClass': 'wswls'}}
        self.assertEqual(model_names(profile, 10), {p: f'wswls_{p}_101' for p in ('b', 'm', 't')})
        item = blueprint(1, {'modelIndex': 10, 'colourIndex': 1})
        self.assertEqual([item['ModelPart'+str(i)]['value'] for i in (1, 2, 3)], [101]*3)

    def test_placeholder_is_tiny_valid_and_never_rendered_or_shadowed(self):
        geometry = placeholder_geometry()
        text = placeholder_ascii('wbwsl_t_011', geometry)
        self.assertIn('  render 0\n  shadow 0\n', text)
        self.assertEqual(text.count('node trimesh'), 1)
        self.assertIn('  faces 4', text)
        for radius in (0, -.001, .01, float('nan')):
            with self.assertRaises(ValueError): placeholder_geometry(radius=radius)
        geometry['positions'] *= 10
        with self.assertRaisesRegex(ValueError, 'size'): placeholder_ascii('wbwsl_t_011', geometry)

    def test_placeholder_rejects_degenerate_geometry_and_nonunit_normals(self):
        geometry = placeholder_geometry(); geometry['positions'][:] = 0
        with self.assertRaisesRegex(ValueError, 'Closed'): placeholder_ascii('wbwsl_t_011', geometry)
        geometry = placeholder_geometry(); geometry['normals'] *= 2
        with self.assertRaisesRegex(ValueError, 'Unit'): placeholder_ascii('wbwsl_t_011', geometry)

    def test_pistol_blueprint_maps_bottom_middle_top_independently(self):
        allocation = self.allocation()
        counts = {p: {'visible': 4, 'shadow': 0} for p in ('b', 'm', 't')}
        for variant in allocation['variants']:
            result = variant_blueprint(allocation, variant, counts, 'Synthetic '+str(variant['colour']))
            self.assertEqual(result['BaseItem']['value'], 61)
            self.assertEqual(result['ModelPart1']['value'], 20+variant['colour'])
            self.assertEqual(result['ModelPart2']['value'], 11)
            self.assertEqual(result['ModelPart3']['value'], 11)
            self.assertEqual(result['TemplateResRef']['value'], variant['blueprint'])


if __name__ == '__main__': unittest.main()
