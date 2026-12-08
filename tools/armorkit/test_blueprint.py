"""An outfit's toolset blueprint: its parts in the word fields, its colours, each part's own colours."""
import copy
import json
import unittest
from pathlib import Path

from . import blueprint, registry

LOOK = Path(__file__).resolve().parents[2] / 'docs' / 'armorkit' / 'looks' / 'street-vendor.json'


class BlueprintTests(unittest.TestCase):
    def setUp(self):
        self.look = blueprint.load(LOOK)

    def test_the_parts_go_in_the_word_fields_the_old_bytes_zero(self):
        fields = blueprint.fields(self.look, self.look['blueprints'][0])
        self.assertEqual(fields['xArmorPart_Torso'], ('word', 4020))
        self.assertEqual(fields['xArmorPart_Pelvi'], ('word', 4020))
        self.assertEqual((fields['xArmorPart_LFArm'], fields['xArmorPart_RHand']), (('word', 4020), ('word', 4020)))
        self.assertEqual(fields['ArmorPart_Torso'], ('byte', 0))
        every = [name for row in registry.SLOTS.values() for name in row['fields']]
        self.assertTrue(all(name in fields for name in every))
        variant = blueprint.fields(self.look, self.look['blueprints'][1])  # the dirty apron rides the belt slot; the cap keeps the neck
        self.assertEqual((variant['xArmorPart_Belt'], variant['xArmorPart_Neck']), (('word', 4021), ('word', 4020)))

    def test_each_part_wears_its_own_colours_on_both_sides(self):
        fields = blueprint.fields(self.look, self.look['blueprints'][0])
        self.assertEqual(fields['Cloth1Color'], ('byte', self.look['colours']['cloth1']))
        self.assertEqual(fields['Metal2Color'], ('byte', self.look['colours']['metal2']))
        # the chest is model 7; cloth 2 is channel 3
        self.assertEqual(fields['APart_7_Col_3'], ('byte', self.look['partColours']['chest']['cloth2']))
        # both feet (models 1 and 0) take the foot's colours, leather 2 being channel 1
        self.assertEqual(fields['APart_0_Col_1'], fields['APart_1_Col_1'])
        self.assertEqual(fields['APart_0_Col_1'], ('byte', self.look['partColours']['foot']['leather2']))
        self.assertNotIn('APart_7_Col_5', fields)  # the chest has no second metal: the outfit's colour holds

    def test_a_blueprints_own_part_colours_go_over_the_looks(self):
        splash = next(entry for entry in self.look['blueprints'] if entry['resref'] == 'srn_vendor4023')
        fields = blueprint.fields(self.look, splash)
        self.assertEqual(fields['APart_8_Col_2'], ('byte', splash['partColours']['belt']['cloth1']))  # the belt is model 8, cloth 1 channel 2
        self.assertNotEqual(splash['partColours']['belt']['cloth1'], self.look['partColours']['belt']['cloth1'])
        self.assertEqual(blueprint.fields(self.look, self.look['blueprints'][0])['APart_8_Col_2'], ('byte', self.look['partColours']['belt']['cloth1']))
        broken = copy.deepcopy(self.look)
        next(entry for entry in broken['blueprints'] if entry['resref'] == 'srn_vendor4023')['partColours']['belt']['cloth1'] = 176
        with self.assertRaises(ValueError):
            blueprint.validate(broken)

    def test_a_look_that_cannot_be_written_is_refused(self):
        for change in (lambda look: look['colours'].pop('metal2'), lambda look: look['partColours'].update({'cape': {'cloth1': 1}}),
                       lambda look: look['partColours']['chest'].update({'silk': 1}), lambda look: look['colours'].update({'cloth1': 176}),
                       lambda look: look['blueprints'][0]['parts'].pop('robe'), lambda look: look['blueprints'][1].update({'resref': 'srn_vendor4020'}),
                       lambda look: look['blueprints'][0].update({'resref': 'A_Name_Far_Too_Long_For_It'})):
            broken = copy.deepcopy(self.look)
            change(broken)
            with self.assertRaises(ValueError):
                blueprint.validate(broken)

    def test_a_fixture_builds_the_blueprint_from_the_stock_clothing(self):
        built = blueprint.fixture_blueprints(self.look)
        self.assertEqual(set(built), {'srn_vendor4020', 'srn_vendor4021', 'srn_vendor4022', 'srn_vendor4023', 'srn_vendorjkt', 'srn_vendorjko'})
        self.assertEqual(built['srn_vendor4020']['template'], blueprint.STOCK)
        self.assertEqual(built['srn_vendor4020']['fields']['xArmorPart_Belt'], ['word', 4020])
        self.assertEqual(built['srn_vendorjkt']['fields']['xArmorPart_Robe'], ['word', 4020])  # the puffer jacket, over the apron alone
        self.assertEqual(built['srn_vendorjkt']['fields']['xArmorPart_Belt'], ['word', 4022])
        self.assertEqual(built['srn_vendorjko']['fields']['xArmorPart_Robe'], ['word', 4021])  # worn open
        json.dumps(built)


if __name__ == '__main__':
    unittest.main()
