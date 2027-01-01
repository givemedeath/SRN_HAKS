"""The client checks' layouts are worked out from each model's size; the client itself is not started here."""
import math
import unittest
from unittest import mock

import numpy as np

from tools.armorkit.client_fixture import field, gff_float

from . import checks, prop_fixture

MODELS = {'ek_desk': {'placeable': {'label': 'Check'}, 'lit': [{'box': [[0, 0, 0], [1, 1, 1]]}]}, 'ek_crate': {'placeable': {'label': 'Check'}},
          'ek_sign': {'placeable': {'label': 'Check'}, 'lit': [{'box': [[0, 0, 0], [1, 1, 1]]}], 'lift': 3.0}, 'ek_hall': {'tiles': {}, 'lit': [{'box': [[0, 0, 0], [1, 1, 1]]}]}}
SIZES = {'ek_desk': [2.0, 1.0, 1.1], 'ek_crate': [1.0, 1.0, 1.0], 'ek_sign': [1.5, 0.2, 1.0]}


def door(x, y, bearing=-math.pi):
    return {'X': gff_float(x), 'Y': gff_float(y), 'Bearing': gff_float(bearing), 'Tag': field('cexostring', 'Door'),
            'LinkedTo': field('cexostring', ''), 'LinkedToFlags': field('byte', 0), 'Appearance': field('dword', 58)}


class CheckTests(unittest.TestCase):
    def test_another_sessions_client_is_waited_for_and_never_closed(self):
        answers, slept = [[4242], [4242], []], []
        checks.wait_for_clients(running=lambda: answers.pop(0), sleep=slept.append)
        self.assertEqual((answers, slept), ([], [10, 10]))
        with self.assertRaisesRegex(ValueError, 'still running after 0 minutes'):
            checks.wait_for_clients(0.0, running=lambda: [4242], sleep=slept.append)

    def test_props_stand_in_a_row_each_seen_from_three_sides_with_figures_for_scale(self):
        props, shots, people = checks.row_of_props(MODELS, SIZES, ['ek_desk', 'ek_crate', 'ek_sign'])
        self.assertEqual([(one['model'], one['position'], one['static']) for one in props],
                         [('ek_desk', [13.0, 40.0], False), ('ek_crate', [20.5, 40.0], True), ('ek_sign', [27.75, 40.0], False)])  # six metres between them; a lit prop is reached by script
        self.assertEqual([shot['label'] for shot in shots[:3]], ['ek_desk-front', 'ek_desk-back', 'ek_desk-side'])
        self.assertEqual((shots[0]['stand'], shots[1]['stand'], shots[2]['stand']), ([13.0, 38.3], [13.0, 41.7], [15.2, 40.0]))
        self.assertEqual((shots[0]['distance'], shots[6]['distance']), (3.5, 6.0))  # the sign hangs three metres up: seen from further off
        self.assertEqual((shots[0]['height'], shots[6]['height']), (1.0, 3.5))  # aimed at the prop's middle, never lower than a man's waist
        self.assertEqual((len(shots), len(people)), (9, 6)); self.assertEqual(people[0]['position'], [14.8, 39.2])
        laid = {**MODELS, 'ek_crate': {**MODELS['ek_crate'], 'underfoot': True}}  # one walked across has a figure in its middle, feet in it
        self.assertEqual([one['position'] for one in checks.row_of_props(laid, SIZES, ['ek_crate'])[2]][2:], [[12.5, 40.0]])
        with self.assertRaisesRegex(ValueError, 'No such model'):
            checks.row_of_props(MODELS, SIZES, ['ek_other'])
        with self.assertRaisesRegex(ValueError, 'look at fewer at a time'):
            checks.row_of_props(MODELS, SIZES, ['ek_desk'] * 10)

    def test_lit_props_are_seen_lit_put_out_by_script_and_on_again(self):
        tags = {'ek_desk': 'GetObjectByTag("t_p0")', 'ek_sign': 'GetObjectByTag("t_p1")'}
        props, shots, people = checks.rows_of_lights(MODELS, SIZES, tags, {'ek_sign'})
        self.assertEqual([one['model'] for one in props], ['ek_desk', 'ek_sign'])  # a lit tile group is no prop; a prop that is not lit has no lights
        self.assertEqual([shot['label'] for shot in shots], ['row0-lit', 'row0-out', 'row0-on-again']); self.assertNotIn('run', shots[0])
        self.assertEqual(shots[1]['run'], 'ReplaceObjectTexture(GetObjectByTag("t_p0"),"ek_desk","ek_desk_o");ReplaceObjectTexture(GetObjectByTag("t_p1"),"ek_sign","ek_sign_o");'
                                          'ReplaceObjectTexture(GetObjectByTag("t_p1"),"ek_sign_h","ek_off");')  # only a model with a halo sheet has one put out
        self.assertEqual(shots[2]['run'].count('ReplaceObjectTexture'), 3); self.assertNotIn('_o"', shots[2]['run'])
        # A fire barrel has no lit parts of its own: its fire and its light go out, and no picture of it is swapped.
        barrel = {'ek_fire': {'source': 'b', 'height': 1.0, 'fire': [{'at': [0, 0, 0.9], 'width': 0.4}], 'placeable': {'label': 'B', 'sound': 28, 'light': {'colour': 31, 'at': [0, 0, 0.9]}}}}
        self.assertEqual(checks.lit_props({**MODELS, **barrel})[-1], 'ek_fire')
        _, shots, _ = checks.rows_of_lights(barrel, {'ek_fire': [0.7, 0.7, 0.9]}, {'ek_fire': 'oFire'}, set())
        self.assertEqual(shots[1]['run'], 'AssignCommand(oFire,PlayAnimation(ANIMATION_PLACEABLE_DEACTIVATE));')  # one animation puts out the fire and the light, both nodes of the model
        self.assertFalse(any('light' in prop for prop in checks.rows_of_lights(barrel, {'ek_fire': [0.7, 0.7, 0.9]}, {'ek_fire': 'oFire'}, set())[0]))  # the fixture's table casts none: the model does
        many = {f'ek_l{index}': MODELS['ek_desk'] for index in range(7)}; sizes = {name: [1.0, 1.0, 1.0] for name in many}
        props, shots, _ = checks.rows_of_lights(many, sizes, {name: 'OBJECT_SELF' for name in many}, set())
        self.assertEqual(sorted({one['position'][1] for one in props}), [46.0, 62.0]); self.assertEqual(len(shots), 6)  # five to a row
        self.assertEqual([shot['label'] for shot in shots if 'run' in shot], ['row0-out', 'row0-on-again'])  # the script runs once, before the first row's shot
        with self.assertRaisesRegex(ValueError, 'no lit props'):
            checks.rows_of_lights({'ek_crate': MODELS['ek_crate']}, SIZES, {}, set())
        crowd = {f'ek_l{index}': MODELS['ek_desk'] for index in range(21)}
        with self.assertRaisesRegex(ValueError, 'four rows at most'):
            checks.rows_of_lights(crowd, {name: [1.0, 1.0, 1.0] for name in crowd}, {name: 'OBJECT_SELF' for name in crowd}, set())
        # Wide props stand fewer to a row: a row ends where its view does.
        wide = {name: [12.0, 1.0, 3.0] for name in many}
        props, shots, _ = checks.rows_of_lights(many, wide, {name: 'OBJECT_SELF' for name in many}, set())
        self.assertEqual([sum(one['position'][1] == y for one in props) for y in (62.0, 46.0, 30.0, 14.0)], [2, 2, 2, 1]); self.assertEqual(len(shots), 12)
        self.assertLessEqual(max(one['position'][0] + 6.0 for one in props), checks.ROW_END)

    def test_late_views_are_taken_again_and_a_scene_change_whole(self):
        """The power station's day check was refused three times running by a few late views (2026-11-17)."""
        views = [{'label': one} for one in ('front', 'door', 'east-above')]; tail = [{'label': one} for one in ('out', 'out-behind', 'lit-again')]
        self.assertEqual(checks.retaken(views, []), [])
        self.assertEqual(checks.retaken(views, ['east-above', 'front', 'w2']), [views[0], views[2]])  # in their order; a walker's shot is no view
        self.assertEqual(checks.retaken(views, ['out-behind'], tail), tail)  # the lights go out before they are seen from behind
        self.assertEqual(checks.retaken(views, ['door'], tail), [views[1]])
        self.assertEqual((checks.retake_name('sbday1'), checks.retake_name('abcdefghijk'), checks.retake_name('abcdefghijr')), ('sbday1r', 'abcdefghijr', 'abcdefghijs'))
        # The folder they are taken again in is looked for before the client is run, not after its first run.
        import tempfile
        from pathlib import Path
        base = Path(tempfile.mkdtemp()); (base / 'fixtures' / 'sbday1r').mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, 'taken again in'):
            checks.group('game', base, base, 'sbday1', base / 'none.json', base, 'ek_x', next(iter(checks.FILL)))

    def test_models_that_show_one_set_of_pictures_are_held_to_it_whichever_is_converted(self):
        """The bar (review, 2026-12-08): the 1 m straight built and converted again alone left five pieces showing a picture not theirs."""
        import contextlib, io, tempfile
        from argparse import Namespace
        from pathlib import Path
        from . import __main__ as command, convert, local
        models = {'ek_a': {'source': 'bar/a', 'height': 1.1}, 'ek_b': {'source': 'bar/b', 'height': 1.1, 'skin': 'ek_a'}}
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(convert, 'load_models', return_value=models), mock.patch.object(command, '_crunch', return_value=None), \
                mock.patch.object(convert, 'placeable', return_value={'blankPanels': []}), mock.patch.object(convert, 'compile_placeable', return_value=[]):
            def paint(name, shade):
                (Path(folder) / 'bar' / name).mkdir(parents=True, exist_ok=True)
                for key in local.MAPS:
                    (Path(folder) / 'bar' / name / f'texture_0_{key}.png').write_bytes(bytes([shade]))
            def run(name, out):
                with contextlib.redirect_stdout(io.StringIO()):
                    command.command_game(Namespace(models='set.json', root=folder, output=str(Path(folder) / out), model=[name]))
            paint('b', 1)
            with self.assertRaisesRegex(ValueError, 'ek_b shows the pictures of ek_a .skin., which is not built'):
                run('ek_b', 'one')
            paint('a', 1); run('ek_b', 'two'); run('ek_a', 'two')
            paint('a', 2)  # the one that holds the pictures, built again with another paint
            for name in ('ek_a', 'ek_b'):
                with self.assertRaisesRegex(ValueError, 'show one set of pictures .skin. and their own differ'):
                    run(name, 'three')
            paint('b', 2); run('ek_a', 'four'); run('ek_b', 'four')
            (Path(folder) / 'bar' / 'b' / 'texture_0_normal.png').unlink(); run('ek_a', 'five')  # one not built yet is held to it when it is converted

    def test_a_see_through_picture_is_converted_only_where_its_build_says_it_was_cut(self):
        """The converter keeps a picture's own see-through texels, for the gaps cut between a built prop's bars; a
        generator's picture with an alpha channel would ship with holes unasked (review, 2026-12-17)."""
        import json, tempfile
        from pathlib import Path
        from PIL import Image
        from . import __main__ as command
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder); maps = {'base_color': folder / 'texture_0_base_color.png'}
            command._cut_as_built('ek_a', folder, {}); command._cut_as_built('ek_a', folder, maps)  # no picture yet: the converter says so itself
            maps['base_color'].write_bytes(b'no picture'); command._cut_as_built('ek_a', folder, maps)  # nor one a reader knows
            Image.new('RGB', (8, 8), (90, 90, 90)).save(maps['base_color']); command._cut_as_built('ek_a', folder, maps)
            Image.new('RGBA', (8, 8), (90, 90, 90, 255)).save(maps['base_color']); command._cut_as_built('ek_a', folder, maps)  # an alpha channel that hides nothing
            holed = Image.new('RGBA', (8, 8), (90, 90, 90, 255)); holed.putpixel((3, 3), (0, 0, 0, 0)); holed.save(maps['base_color'])
            with self.assertRaisesRegex(ValueError, 'see-through in places'):
                command._cut_as_built('ek_a', folder, maps)
            (folder / 'built.json').write_text(json.dumps({'kind': 'envkit-blocks'}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'see-through in places'):
                command._cut_as_built('ek_a', folder, maps)
            (folder / 'built.json').write_text(json.dumps({'kind': 'envkit-blocks', 'open': ['front']}), encoding='utf-8'); command._cut_as_built('ek_a', folder, maps)

    def test_a_slab_left_a_block_is_noted_until_its_set_says_which_it_is(self):
        """The Talismonger ritual circle (2026-12-04) was packed as a block: `envkit game` says so beside its report."""
        import contextlib, io, json, tempfile
        from argparse import Namespace
        from pathlib import Path
        from . import __main__ as command, convert
        models = {'ek_a': {'source': 'local/a', 'height': 0.2}, 'ek_b': {'source': 'local/b', 'height': 0.2, 'underfoot': False}}
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(convert, 'load_models', return_value=models),                 mock.patch.object(command, '_generated', return_value=(Path(folder), {})), mock.patch.object(command, '_crunch', return_value=None),                 mock.patch.object(convert, 'placeable', return_value={'blankPanels': [], 'blocksLow': 0.2}), mock.patch.object(convert, 'compile_placeable', return_value=[]),                 contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as noted:
            command.command_game(Namespace(models='set.json', root=folder, output=str(Path(folder) / 'out'), model=[]))
            self.assertEqual(json.loads((Path(folder) / 'out' / 'ek_b' / 'report.json').read_text(encoding='utf-8'))['set'], convert.stated(models['ek_b']))  # what was converted
        self.assertEqual(noted.getvalue().count('note: '), 1)  # the one whose set says nothing; ek_b is stated a block
        self.assertIn('note: ek_a is a slab 0.2 metres high', noted.getvalue())

    def test_a_check_refuses_a_mode_it_does_not_run(self):
        from argparse import Namespace
        from . import __main__ as command
        asked = dict(game='game', repo='.', models='set.json', root='root', name='ekt1', built=['built'], model=['ek_desk'], tileset=None, second_storey='0')
        with self.assertRaisesRegex(ValueError, 'check props has no --mode near: day or night'):
            command.command_check(Namespace(kind='props', mode='near', **asked))
        with self.assertRaisesRegex(ValueError, 'check lights has no --mode near: night'):  # the lights check is the night check
            command.command_check(Namespace(kind='lights', mode='near', **asked))
        with mock.patch.object(checks, 'lights', return_value={}) as lights, mock.patch.object(checks, 'props', return_value={}) as props, mock.patch('builtins.print'):
            command.command_check(Namespace(kind='lights', mode='night', **asked)); command.command_check(Namespace(kind='lights', mode=None, **asked))
            command.command_check(Namespace(kind='props', mode=None, **asked)); command.command_check(Namespace(kind='props', mode='night', **asked))
        self.assertEqual(lights.call_count, 2); self.assertEqual([call.kwargs['night'] for call in props.call_args_list], [False, True])

    def test_a_tile_group_is_seen_from_its_front_its_door_and_along_its_sides(self):
        shots = checks.group_shots(3, 2, [1.0, 9.0], 'day')
        self.assertEqual([shot['label'] for shot in shots], ['east-slant', 'east-square', 'east-far-slant', 'nw-corner', 'west-slant', 'south-run', 'north-run', 'se-corner',
                                                             'front', 'door', 'east-above'])
        front, at_door = shots[8], shots[9]
        self.assertEqual((front['stand'], front['distance']), ([45.0, 50.0], 37.5))  # the group's middle is at (45, 40): south-west tile (3, 3), 30 m by 20 m
        self.assertEqual(at_door['stand'], [46.0, 51.2])
        for shot in shots[:8]:  # the slanting views stand inside the group's edge
            self.assertTrue(30.0 < shot['stand'][0] < 60.0 and 30.0 < shot['stand'][1] < 50.0, shot)
        self.assertNotIn('door', [shot['label'] for shot in checks.group_shots(3, 2, None, 'night')])
        near = checks.group_shots(3, 2, [1.0, 9.0], 'near')
        self.assertEqual([shot['label'] for shot in near], ['near-door', 'near-front', 'near-side', 'far', 'behind', 'behind-side'])
        self.assertIn('SetCutsceneMode(pc,FALSE)', near[0]['run']); self.assertFalse(any('run' in shot for shot in near[1:]))  # the player is freed once: upper storeys hide only outside cutscene mode
        doorless = checks.group_shots(2, 2, None, 'near'); self.assertEqual(doorless[0]['label'], 'near-front'); self.assertIn('run', doorless[0])
        east = checks.group_shots(3, 2, [1.0, 9.0], 'day', facing=0.0)[9]  # a door that opens east is seen from the east
        self.assertEqual((east['stand'], east['facing']), ([48.2, 49.0], 180.0))

    def test_a_groups_door_is_found_where_the_tiles_put_it_not_where_the_model_did(self):
        # The Saeder-Krupp yard: 3 by 3, its door on the north middle tile. The game set had it at (2.78, 3.68) on the
        # model, whose origin lay 7 metres from the middle of the tiles, cut about the fence far out in front.
        tiles = [{'column': column, 'row': row, 'doors': []} for row in range(3) for column in range(3)]
        tiles[7]['doors'] = [{'type': 58, 'x': 1.31, 'y': 0.74, 'z': 0.55, 'orientation': 180.0}]
        self.assertEqual([round(value, 2) for value in checks.laid_door({'columns': 3, 'rows': 3, 'tiles': tiles})], [1.31, 10.74])
        self.assertIsNone(checks.laid_door({'columns': 2, 'rows': 2, 'tiles': tiles[:4]}))

    def test_walkers_set_out_from_the_far_corners_for_the_door_round_the_group_and_into_its_yard(self):
        # The Saeder-Krupp yard, 3 by 3 from tile (3, 3), its door on the north middle tile and opening north; a target
        # south of the building and a yard with few ways in, each from the group's south-west corner.
        walkers = checks.walk_plan(3, 3, [1.31, 10.74], 90.0, {'south': (15.0, 4.0), 'pocket': (10.0, 6.0)})
        self.assertEqual(walkers, [{'label': 'door', 'start': [5.0, 5.0], 'target': [46.31, 56.94]},  # 1.2 m out of the door, as the yard's walker was sent
                                   {'label': 'south', 'start': [85.0, 85.0], 'target': [45.0, 34.0]},
                                   {'label': 'pocket', 'start': [83.5, 85.0], 'target': [40.0, 36.0]},  # the same far corner, a step along it
                                   {'label': 'pocket-near', 'start': [40.0, 25.0], 'target': [40.0, 36.0]}])  # and from the next tile out, south of it
        self.assertEqual([one['label'] for one in checks.walk_plan(2, 2, None, 90.0, {})], [])
        shots = checks.walk_shots(3, 3, walkers, 'skwalk')
        self.assertEqual([shot['label'] for shot in shots], ['go', 'w1', 'w2', 'w3', 'w4', 'w5', 'w6', 'at-door', 'at-south', 'at-pocket', 'at-pocket-near'])
        self.assertEqual((shots[0]['run'].count('ActionMoveToLocation('), shots[0]['run'].count('EffectCutsceneGhost()')), (4, 4)); self.assertIn('Vector(46.310,56.940,0.0)', shots[0]['run'])
        self.assertIn('GetObjectByTag("skwalk_h3")', shots[6]['run']); self.assertIn('walker=3 stage=6', shots[6]['run'])  # tagged as the fixture tags its people
        prop_fixture.enter_script(shots, hold=checks.WALK_HOLD)  # each shot's script is one line
        lines = ['ENVKIT enter shots=11', 'ENVKIT walker=0 stage=0 x=  5.000 y=  5.000', 'ENVKIT walker=0 stage=6 x= 46.100 y= 56.800',
                 'ENVKIT walker=1 stage=6 x= 50.000 y= 34.000', 'ENVKIT shot=6 target=w6 valid=1']
        found = checks.walks(lines, walkers[:2])
        self.assertEqual([(one['stage'], one['at'], one['short']) for one in found], [(6, [46.1, 56.8], 0.25), (6, [50.0, 34.0], 5.0)])
        with self.assertRaisesRegex(ValueError, 'never placed walker pocket'):
            checks.walks(lines, walkers[:3])
        # The depot's walker from the next tile stopped against the bay yard's fence, half a metre from a target just inside
        # it (2026-11-13): near enough by distance, but across the fence, so not arrived. A group one tile square at (30, 30).
        blocked = np.zeros((40, 40), bool); blocked[17, 8:] = True  # a fence a quarter metre thick, 4.25 m up, from 2 m east on
        self.assertTrue(checks.walled(blocked, (35.125, 34.125), (35.125, 34.625), (30.0, 30.0)))
        self.assertFalse(checks.walled(blocked, (35.125, 34.125), (35.125, 34.625), (40.0, 30.0)))  # the same line, the fence a tile away
        self.assertFalse(checks.walled(blocked, (35.125, 35.0), (35.125, 35.625), (30.0, 30.0)))  # both inside the yard
        self.assertFalse(checks.walled(blocked, (31.0, 34.125), (31.0, 34.625), (30.0, 30.0)))  # west of the fence's end
        self.assertFalse(checks.walled(blocked, (35.125, 34.625), (35.125, 34.625), (30.0, 30.0)))  # on its target
        # A walker stopped on the walk faces' edge, its point a hair into the fence's closed rim, beside its target (review, 2026-11-14)
        edge = blocked.copy(); edge[:] = False; edge[17, 20] = True
        self.assertFalse(checks.walled(edge, (35.125, 34.499), (35.625, 34.6), (30.0, 30.0)))

    def test_a_groups_lights_are_put_out_for_everyone_and_on_again(self):
        shots = checks.blackout_shots(3, 3, [('ek_sk_yard', False), ('ek_sk_yardp1', True)])
        self.assertEqual([shot['label'] for shot in shots], ['out', 'out-behind', 'lit-again'])
        self.assertEqual(shots[0]['run'], 'SetTextureOverride("ek_sk_yard_i","ek_sk_yard_o",pc);SetTextureOverride("ek_sk_yardp1_i","ek_sk_yardp1_o",pc);'
                                          'SetTextureOverride("ek_sk_yardp1_h","ek_off",pc);')
        self.assertIn('SetTextureOverride("ek_sk_yard_i","",pc);', shots[2]['run']); self.assertNotIn('run', shots[1])
        self.assertEqual((shots[0]['stand'], shots[0]['facing'], shots[1]['stand'], shots[1]['facing']), ([45.0, 37.5], 90, [45.0, 55.5], 270))
        self.assertEqual(checks.blackout_shots(3, 3, []), [])

    def test_a_walker_is_sent_into_a_prop_round_what_blocks(self):
        # The reception alcoves (user, 2026-12-16: "send a walker through a slot in the client to test it"): the
        # Aztechnology alcove's counter, back wall and end walls as its game set states them, the right-hand end wall
        # starting a metre behind the counter. As stood in the check, the prop's front is to the south.
        shapes = [[[-1.67, 0.8], [1.67, 0.8], [1.67, 1.5], [-1.67, 1.5]], [[-1.647, -1.5], [1.647, -1.5], [1.647, -1.2], [-1.647, -1.2]],
                  [[1.397, -1.2], [1.647, -1.2], [1.647, 0.8], [1.397, 0.8]], [[-1.647, -1.2], [-1.397, -1.2], [-1.397, -0.2], [-1.647, -0.2]]]
        walkers, laid = checks.prop_walkers([40.0, 40.0], [3.34, 3.0, 2.8], shapes, {'in': (0.0, 0.0)})
        self.assertEqual(walkers, [{'label': 'in', 'start': [38.33, 35.5], 'target': [40.0, 40.0]}])  # before the left end of its front
        self.assertEqual(laid[3], [[41.647, 41.2], [41.397, 41.2], [41.397, 40.2], [41.647, 40.2]])  # the short end wall is on the right
        with self.assertRaisesRegex(ValueError, 'lies in what blocks'):
            checks.prop_walkers([40.0, 40.0], [3.34, 3.0, 2.8], shapes, {'counter': (0.0, -1.0)})
        with self.assertRaisesRegex(ValueError, 'needs a place to send a walker'):
            checks.prop_walkers([40.0, 40.0], [3.34, 3.0, 2.8], shapes, {})
        shots = checks.prop_walk_shots([40.0, 40.0], [3.34, 3.0, 2.8], walkers, 'ekwalk')
        self.assertEqual([shot['label'] for shot in shots], ['go', 'w1', 'w2', 'w3', 'w4', 'at-in-right', 'at-in-left'])
        self.assertIn('Vector(40.000,40.000,0.0),0.0),FALSE)', shots[0]['run']); self.assertIn('Trail("ekwalk_h0",0,0);', shots[0]['run'])
        self.assertGreaterEqual((len(shots) - 3) * prop_fixture.HOLD, checks.PROP_STEP * checks.PROP_STEPS)  # the views of the target come when the log has ended
        script = prop_fixture.enter_script(shots, functions=checks.TRAIL)
        self.assertTrue(script.startswith('void Trail(string tag,int walker,int step) {')); self.assertIn('ENVKIT walker=', script)
        self.assertTrue(prop_fixture.enter_script(shots).startswith('void Shot('))
        # In by the slot: round the right end of the counter, as the client's walker went (b3w00, 2026-12-16, by the back).
        way = [(38.33, 35.5), (42.4, 37.0), (42.4, 39.7), (41.0, 39.7), (40.0, 40.0)]
        lines = ['ENVKIT enter shots=7', *(f'ENVKIT walker=0 stage={index} x={x:7.3f} y={y:7.3f}' for index, (x, y) in enumerate(way)), 'ENVKIT shot=1 target=w1 valid=1']
        self.assertEqual(checks.trails(lines, 1), [way])
        walks, problems = checks.prop_walked(walkers, [way], laid)
        self.assertEqual(problems, []); self.assertEqual((walks[0]['short'], walks[0]['round']), (0.0, True)); self.assertGreater(walks[0]['walked'], 8.0)
        # Stopped against the counter, the target a step beyond it: near, and not arrived.
        _, problems = checks.prop_walked([{**walkers[0], 'target': [40.0, 39.4]}], [[(38.33, 35.5), (40.0, 38.3)]], laid)
        self.assertEqual(problems, ['in stopped 1.1 m short of [40.0, 39.4] with something in the way between'])
        # Straight through the counter: the prop does not block as its set says.
        _, problems = checks.prop_walked(walkers, [[(38.33, 35.5), (39.2, 38.0), (40.0, 40.0)]], laid)
        self.assertEqual(problems, ['in walked through what the game set says blocks'])
        with self.assertRaisesRegex(ValueError, 'never placed walker in'):
            checks.prop_walked(walkers, checks.trails(lines[:1], 1), laid)

    def test_a_walk_check_refused_for_its_targets_leaves_its_name_free(self):
        # Review, 2026-12-17: the targets were looked at after the check's folders were made, so the next try under the
        # same name was refused as used before.
        import json
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as scratch:
            scratch = Path(scratch); (scratch / 'game' / 'ek_desk').mkdir(parents=True)
            (scratch / 'game' / 'ek_desk' / 'report.json').write_text(json.dumps({'size': [3.34, 3.0, 2.8]}), encoding='utf-8')
            models = {'ek_desk': {**MODELS['ek_desk'], 'blocks': [[[-1.67, 0.8], [1.67, 0.8], [1.67, 1.5], [-1.67, 1.5]]]}}
            with mock.patch.object(checks.convert, 'load_models', return_value=models):
                for targets, told in (({}, 'needs a place to send a walker'), ({'counter': (0.0, -1.0)}, 'lies in what blocks')):
                    with self.assertRaisesRegex(ValueError, told):
                        checks.prop_walk(None, scratch, scratch, 'ekwalk', 'set.json', scratch / 'game', 'ek_desk', targets)
                with self.assertRaisesRegex(ValueError, 'No converted model'):
                    checks.prop_walk(None, scratch, scratch, 'ekwalk', 'set.json', scratch / 'none', 'ek_desk', {'in': (0.0, 0.0)})
            self.assertFalse((scratch / 'fixtures').exists())

    def test_a_check_refused_before_its_fixture_is_built_gives_its_name_back(self):
        # Review, 2026-12-17: a model mistyped left `<name>-resources` behind, and the next try under the same name
        # was refused as used before.
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as scratch:
            scratch = Path(scratch); fixtures = scratch / 'fixtures'
            with mock.patch.object(checks.convert, 'load_models', return_value=MODELS):
                with self.assertRaisesRegex(ValueError, 'No converted model'):
                    checks.props(None, scratch, scratch, 'ekrow', 'set.json', scratch / 'none', ['ek_desk'])
                self.assertFalse((fixtures / 'ekrow-resources').exists())
                # A name used before keeps what it holds: the folder was not this try's.
                (fixtures / 'ekold-resources').mkdir(parents=True)
                with self.assertRaisesRegex(ValueError, 'ekold was used before'):
                    checks.props(None, scratch, scratch, 'ekold', 'set.json', scratch / 'none', ['ek_desk'])
                self.assertTrue((fixtures / 'ekold-resources').is_dir())

                # Once the fixture's own folder is there the name is spent, refused or not.
                def built(*_):
                    (fixtures / 'ekrun').mkdir(); raise ValueError('refused late')
                with mock.patch.object(checks, 'stage', side_effect=built), self.assertRaisesRegex(ValueError, 'refused late'):
                    checks.props(None, scratch, scratch, 'ekrun', 'set.json', scratch / 'none', ['ek_desk'])
                self.assertTrue((fixtures / 'ekrun-resources').is_dir())

    def test_the_figure_for_scale_holds_no_shield(self):
        """The cabinets' side views (user, 2026-12-16): the stock mercenary's tower shield hid the prop beside them."""
        worn = [{'__struct_id': 16, 'EquippedRes': {'type': 'resref', 'value': 'nw_wblml001'}},
                {'__struct_id': 32, 'EquippedRes': {'type': 'resref', 'value': 'nw_ashto001'}}]
        template = {'__data_type': 'UTC ', 'ScriptSpawn': {'type': 'resref', 'value': 'x'}, 'Equip_ItemList': {'type': 'list', 'value': worn}}
        made = prop_fixture.person(template, 'a_h0', [1.0, 2.0])
        self.assertEqual([one['__struct_id'] for one in made['Equip_ItemList']['value']], [16])
        self.assertEqual(len(template['Equip_ItemList']['value']), 2)  # the template is left as read
        prop_fixture.person({'__data_type': 'UTC '}, 'a_h1', [1.0, 2.0])  # one that wears nothing

    def test_a_capture_made_after_its_shot_has_passed_is_refused_not_mislabelled(self):
        """The rail freight depot (2026-11-13): the client stalled for twenty seconds on the sixth shot, and the last view
        was captured five times under five names."""
        import tempfile
        from pathlib import Path
        self.assertIsNone(prop_fixture.late(100, 103.0, 6.0)); self.assertEqual(prop_fixture.late(100, 123.0, 6.0), 23.0)
        # The next view comes hold - LINE_DELAY after the line: at its own hold a capture is late (review, 2026-11-14).
        self.assertEqual(prop_fixture.late(100, 106.0, 6.0), 6.0); self.assertAlmostEqual(prop_fixture.late(100, 104.6, 6.0), 4.6)
        # The default hold leaves room for the settle, a poll and the stamp's whole second.
        self.assertIsNone(prop_fixture.late(100, 100 + 1.5 + prop_fixture.client.POLL + 1.0, prop_fixture.HOLD))
        # A grab retried after showing a minimised window is timed when the retry starts (review, 2026-11-14).
        with mock.patch.object(prop_fixture.client, 'capture', side_effect=[OSError, 'shot.png']), mock.patch.object(prop_fixture.client, 'window', return_value=1), \
                mock.patch('ctypes.WinDLL', create=True), mock.patch.object(prop_fixture.time, 'sleep'), mock.patch.object(prop_fixture, 'clock', side_effect=[104.4, 105.1]),                 mock.patch.object(prop_fixture, 'covered', return_value=None):
            self.assertEqual(prop_fixture.grab(1, 'shot.png'), ('shot.png', 105.1))
        # A window left over the client's is what the grab reads: Happenstance's checks filed 79 pictures of the desktop
        # app as their props (2026-12-04). The client is put on top before each grab, and a covered one is refused.
        own = (7, (100, 100, 1700, 1000))
        self.assertIsNone(prop_fixture.covered(1, probe=lambda x, y: 7, own=own))
        self.assertEqual(prop_fixture.covered(1, probe=lambda x, y: 9 if x > 900 else 7, own=own), '9')
        with mock.patch.object(prop_fixture.client, 'capture', return_value='shot.png'), mock.patch.object(prop_fixture, 'uncover') as raised,                 mock.patch.object(prop_fixture, 'covered', return_value='Claude'), self.assertRaisesRegex(ValueError, 'covers the client'):
            prop_fixture.grab(1, 'shot.png')
        raised.assert_called_once_with(1)
        # A client that opened behind the program in use drew nothing: a second run filed plain white windows.
        from PIL import Image
        with tempfile.TemporaryDirectory() as scratch:
            white = Path(scratch) / 'white.png'; Image.new('RGB', (160, 90), (255, 255, 255)).save(white)
            drawn = Path(scratch) / 'drawn.png'; picture = Image.new('RGB', (160, 90), (20, 30, 40)); picture.paste((200, 180, 90), (40, 20, 120, 70)); picture.save(drawn)
            self.assertTrue(prop_fixture.blank(white)); self.assertFalse(prop_fixture.blank(drawn)); self.assertFalse(prop_fixture.blank('shot.png'))
            # A dark room is a real frame: a lit doorway in it is enough.
            dark = Path(scratch) / 'dark.png'; picture = Image.new('RGB', (1600, 900), (4, 4, 5)); picture.paste((60, 50, 30), (800, 400, 860, 520)); picture.save(dark)
            self.assertFalse(prop_fixture.blank(dark))
            # The white windows were not quite even: off-white pixels at the window's rounded bottom corners (54 of them).
            window = Path(scratch) / 'window.png'; picture = Image.new('RGB', (1600, 900), (255, 255, 255))
            picture.paste((120, 120, 120), (0, 891, 6, 900)); picture.paste((120, 120, 120), (1594, 891, 1600, 900)); picture.save(window)
            self.assertTrue(prop_fixture.blank(window))
            with mock.patch.object(prop_fixture.client, 'capture', return_value=white), mock.patch.object(prop_fixture, 'uncover'),                     mock.patch.object(prop_fixture, 'covered', return_value=None), self.assertRaisesRegex(ValueError, 'one flat colour'):
                prop_fixture.grab(1, white)
            # A refused capture is moved aside, not left under its shot's name.
            self.assertEqual((white.exists(), (Path(scratch) / 'white-refused.png').exists()), (False, True))
            with mock.patch.object(prop_fixture.client, 'capture', return_value=drawn), mock.patch.object(prop_fixture, 'uncover'),                     mock.patch.object(prop_fixture, 'covered', return_value='Claude'), self.assertRaisesRegex(ValueError, 'covers the client'):
                prop_fixture.grab(1, drawn)
            self.assertEqual((drawn.exists(), (Path(scratch) / 'drawn-refused.png').exists()), (False, True))
        self.assertIsNone(prop_fixture.late(86399, 3.0, 6.0)); self.assertIsNone(prop_fixture.late(None, 500.0, 6.0))  # past midnight; no stamp
        with tempfile.TemporaryDirectory() as scratch:
            user = Path(scratch) / 'user'; (user / 'logs').mkdir(parents=True); captures = Path(scratch) / 'captures'; captures.mkdir()
            record = {'userDirectory': str(user), 'module': 'ekx.mod', 'start': 1.0, 'hold': 6.0, 'shots': ['a', 'b']}

            def shoot(pid, path, tries):
                Path(path).write_bytes(b'png'); return path

            def go(stamps, **said):
                (user / 'logs' / 'nwclientLog1.txt').write_text(''.join(f'[Fri Nov 13 {stamp}] {line}' + chr(10) for stamp, line in zip(
                    stamps, ['ENVKIT shot=0 target=a valid=1', 'ENVKIT shot=1 target=b valid=1', 'ENVKIT done'])), encoding='cp1252')
                process = mock.Mock(pid=7); process.poll.return_value = None
                with mock.patch.object(prop_fixture.client, 'start', return_value=process), mock.patch.object(prop_fixture.client, 'stop'), \
                        mock.patch.object(prop_fixture.client, 'capture', side_effect=shoot), mock.patch.object(prop_fixture.time, 'sleep'), \
                        mock.patch.object(prop_fixture, 'clock', return_value=13 * 3600 + 58 * 60 + 25.0):
                    return prop_fixture.run('game', record, captures, **said)
            self.assertEqual(len(go(['13:58:21', '13:58:23', '13:58:24'])['captures']), 2)
            for path in captures.iterdir():
                path.unlink()
            with self.assertRaisesRegex(ValueError, r'show a later view: a \(25 s\)'):
                go(['13:58:00', '13:58:22', '13:58:24'])
            self.assertEqual(sorted(path.name for path in captures.iterdir()), ['shot-00-a-late.png', 'shot-01-b.png'])
            told = go(['13:58:00', '13:58:22', '13:58:24'], late_ok=True)  # a caller that takes them again is told which
            self.assertEqual((told['late'], len(told['captures'])), (['a'], 1))


    def test_a_check_area_holds_the_group_with_ground_all_round(self):
        """The rail freight depot, 8 by 8 (2026-11-13), did not fit the area of 9 tiles that held the 3 by 3 groups."""
        self.assertEqual([checks.area_size(3, 3), checks.area_size(2, 3), checks.area_size(8, 8), checks.area_size(8, 5)], [9, 9, 14, 14])
        for columns, rows in ((1, 1), (3, 3), (8, 8), (12, 7)):
            size = checks.area_size(columns, rows)
            self.assertLessEqual(max(columns, rows) + checks.MARGIN + 1, size)  # as the check requires
            self.assertGreaterEqual(size - max(columns, rows) - checks.MARGIN, checks.MARGIN)  # ground beyond the far side too
        # A walker from a far corner has as long to arrive for each metre of a larger area.
        self.assertEqual(checks.walk_hold(9), checks.WALK_HOLD); self.assertAlmostEqual(checks.walk_hold(14) / 14, checks.WALK_HOLD / 9)

    def test_a_walk_check_needs_the_walk_picture_of_its_build(self):
        import json
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as scratch:
            built = Path(scratch) / 'tiles1' / 'ek_yard'; built.mkdir(parents=True)
            (built / 'report.json').write_text(json.dumps({'columns': 1, 'rows': 1, 'tiles': []}), encoding='utf-8')
            with mock.patch.object(checks.convert, 'load_models', return_value={'ek_yard': {'tiles': {'ground': 'pavement'}}}):
                with self.assertRaisesRegex(ValueError, 'has no walk.png, which picks where walkers go: build the group again'):
                    checks.group('game', scratch, scratch, 'ekwalk', 'set.json', Path(scratch) / 'tiles1', 'ek_yard', 'dgt04', 'walk')
        from argparse import Namespace
        from . import __main__ as command
        asked = dict(game='game', repo='.', models='set.json', root='root', name='ekt1', built=['built'], model=['ek_yard'], tileset='dgt04', second_storey='0')
        with mock.patch.object(checks, 'group', return_value={}) as group, mock.patch('builtins.print'):
            command.command_check(Namespace(kind='group', mode='walk', target=['bay=22,23.5', 'apron=23.0,11'], **asked))
        self.assertEqual((group.call_args.args[-1], group.call_args.kwargs['targets']), ('walk', {'bay': (22.0, 23.5), 'apron': (23.0, 11.0)}))
        # A target must lie on ground with room to stand on in walk.png: one in a wall or off the group is a typo, not a lost way.
        roomy = np.zeros((40, 40), bool); roomy[:, :20] = True
        checks.own_targets(roomy, {'yard': (4.9, 9.9)}, {})
        for wrong in ({'wall': (5.1, 2.0)}, {'off': (-0.1, 2.0)}, {'beyond': (2.0, 10.0)}):
            with self.assertRaisesRegex(ValueError, 'not on ground with room to stand on in walk.png'):
                checks.own_targets(roomy, wrong, {})
        # Nor may it take a label the check gives: `pocket` brings a second walker of its own even where walk.png finds none.
        for label, chosen in (('north', {'north': (1.0, 1.0)}), ('door', {}), ('pocket', {}), ('pocket-near', {})):
            with self.assertRaisesRegex(ValueError, 'takes a label of its own: ' + label):
                checks.own_targets(roomy, {label: (4.9, 9.9)}, chosen)
        with self.assertRaisesRegex(ValueError, 'A --target is a place a walk check sends a walker'):  # not dropped from another check
            command.command_check(Namespace(kind='props', mode='day', target=['bay=1,2'], **asked))
        for wrong in (['bay=22'], ['Bay=1,2'], ['bay=1,2', 'bay=3,4'], ['bay=x,2'], ['bay=inf,2'], ['bay=1,nan']):
            with self.assertRaisesRegex(ValueError, 'A target is label=x,y'):
                command.command_check(Namespace(kind='group', mode='walk', target=wrong, **asked))
        with self.assertRaisesRegex(ValueError, 'give them with --mode walk'):
            checks.group('game', '.', '.', 'ekwalk', 'set.json', 'built', 'ek_yard', 'dgt04', 'day', targets={'bay': (1.0, 2.0)})

    def test_a_group_is_laid_with_the_packs_tiles_only_where_the_pack_holds_this_build(self):
        text = '[TILE0]\r\nModel=tdg01_a01_01\r\n[TILE1]\r\nModel=ek_hall_t00\r\nWalkMesh=msb01\r\n[TILE1DOOR0]\r\nType=58\r\n[TILE2]\r\nModel=ek_hall_t01\r\n[TILE3]\r\nModel=ek_shop_t00\r\n'
        tiles = [{'model': 'ek_hall_t00', 'column': 0, 'row': 0}, {'model': 'ek_hall_t01', 'column': 1, 'row': 0}]
        self.assertEqual(checks.laid_tiles(text, 'dgt04', 'ek_hall', tiles, 3, 3), {(3, 3): 1, (4, 3): 2})
        with self.assertRaisesRegex(ValueError, 'install the group first'):
            checks.laid_tiles(text, 'dgt04', 'ek_yard', tiles, 3, 3)
        with self.assertRaisesRegex(ValueError, 'another build of ek_hall: its tile 3 is ek_shop_t00, not ek_hall_t02'):  # built again as three tiles, not installed again
            checks.laid_tiles(text, 'dgt04', 'ek_hall', [*tiles, {'model': 'ek_hall_t02', 'column': 2, 'row': 0}], 3, 3)
        with self.assertRaisesRegex(ValueError, 'its tile 3 is None'):
            checks.laid_tiles(text.split('[TILE3]')[0], 'dgt04', 'ek_hall', [*tiles, {'model': 'ek_hall_t02', 'column': 2, 'row': 0}], 3, 3)

    def test_doors_are_chained_through_waypoints_in_front_of_them(self):
        walk = [('ektdg_a', door(45.0, 50.0)), ('ektdg_a', door(20.0, 30.0, bearing=-math.pi / 2)), ('ektud_a', door(40.0, 40.0))]
        waypoints = checks.chained(walk)
        self.assertEqual({area: len(found) for area, found in waypoints.items()}, {'ektdg_a': 2, 'ektud_a': 1})
        first, second = waypoints['ektdg_a']
        self.assertEqual((round(first['XPosition']['value'], 3), round(first['YPosition']['value'], 3)), (45.0, 53.5))  # a door whose bearing is -pi looks out north
        self.assertEqual((round(first['XOrientation']['value'], 3), round(first['YOrientation']['value'], 3)), (0.0, -1.0))  # the waypoint faces the door
        self.assertEqual((round(second['XPosition']['value'], 3), round(second['YPosition']['value'], 3)), (16.5, 30.0))
        self.assertEqual([(one['Tag']['value'], one['LinkedTo']['value'], one['LinkedToFlags']['value']) for _, one in walk],
                         [('ek_d1', 'ek_w2', 2), ('ek_d2', 'ek_w3', 2), ('ek_d3', 'ek_w1', 2)])  # the last leads back to the first
        self.assertEqual(walk[0][1]['Appearance']['value'], 58)  # nothing else of a door is changed
        with self.assertRaisesRegex(ValueError, 'two at least'):
            checks.chained(walk[:1])

    def test_a_model_is_staged_with_the_pictures_of_the_model_it_shows(self):
        """A bar piece with a `skin` (2026-12-08) has a material naming another piece's maps: alone it is drawn in its 16-pixel stand-in."""
        import json, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as scratch:
            built, pack = Path(scratch) / 'built', Path(scratch) / 'pack'; pack.mkdir()
            material = '\n'.join(['renderhint NormalAndSpecMapped', '', 'texture0 ek_a', 'texture1 ek_a_n', 'texture2 ek_a_s', 'texture3 ek_a_r', 'texture4 null', 'texture5 ek_b_i', ''])
            for name, files in (('ek_a', ('ek_a.dds', 'ek_a_n.dds', 'ek_a_s.dds', 'ek_a_r.dds')), ('ek_b', ('ek_b.dds', 'ek_b_i.dds', 'ek_b.mtr'))):
                (built / name / 'source').mkdir(parents=True); (built / name / 'compiled').mkdir()
                for file in (built / name / 'compiled' / f'{name}.mdl', pack / f'{name}.mdl', *((folder / one) for one in files for folder in (built / name / 'source', pack))):
                    file.write_text(material if file.suffix == '.mtr' else file.name, encoding='cp1252')
                (built / name / 'report.json').write_text(json.dumps({'size': [1, 1, 1]}), encoding='utf-8')
            wanted = ['ek_a.dds', 'ek_a_n.dds', 'ek_a_r.dds', 'ek_a_s.dds', 'ek_b.dds', 'ek_b.mdl', 'ek_b.mtr', 'ek_b_i.dds']
            checks.stage(built, 'ek_b', Path(scratch) / 'one'); self.assertEqual(sorted(path.name for path in (Path(scratch) / 'one').iterdir()), wanted)
            checks.from_pack(pack, 'ek_b', Path(scratch) / 'two'); self.assertEqual(sorted(path.name for path in (Path(scratch) / 'two').iterdir()), wanted)
            (pack / 'ek_a_n.dds').unlink()
            with self.assertRaisesRegex(ValueError, 'ek_b.mtr names ek_a_n'):
                checks.from_pack(pack, 'ek_b', Path(scratch) / 'three')

    def test_a_model_from_the_pack_brings_the_shaders_its_materials_name(self):
        """The Spiritech console's moving screen (2026-12-15) names a shader of another pack: without it the client drew the
        console solid magenta. The shader's own includes come too, once each though they include one another; the game's
        shaders are left to the game, and a folder that is no pack is not read."""
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as scratch:
            repo, out = Path(scratch) / 'repo', Path(scratch) / 'out'; pack, other, stray = repo / 'srn_envprop', repo / 'srn_placeable', repo / 'output'
            for folder in (pack, other, stray):
                folder.mkdir(parents=True)
            (pack / 'ek_c.mdl').write_text('model', encoding='cp1252'); (pack / 'ek_c.dds').write_text('picture', encoding='cp1252')
            (pack / 'ek_c.mtr').write_text('texture0 ek_c\ncustomshaderVS vslit_sm_nm\ncustomshaderFS srn_screenp_fs\n', encoding='cp1252')
            (other / 'srn_screenp_fs.shd').write_bytes('// moved \u00c1 little\n#include "inc_standard"\n#include "srn_screen"\nvoid main() {}\n'.encode('utf-8'))  # no cp1252 text
            (other / 'srn_screen.shd').write_text('#include "srn_screenp_fs"\nfloat moved;\n', encoding='cp1252')
            (stray / 'srn_screen.shd').write_text('float left_behind;\n', encoding='cp1252')
            checks.from_pack(pack, 'ek_c', out / 'one')
            self.assertEqual(sorted(path.name for path in (out / 'one').iterdir()), ['ek_c.dds', 'ek_c.mdl', 'ek_c.mtr', 'srn_screen.shd', 'srn_screenp_fs.shd'])
            self.assertIn('float moved', (out / 'one' / 'srn_screen.shd').read_text(encoding='cp1252'))
            (out / 'all').mkdir(); (out / 'all' / 'pavement.mtr').write_text('customshaderFS srn_screen\n', encoding='cp1252')
            checks._shaders(out / 'all', '', repo)  # a group check's ground: every material staged
            self.assertEqual(sorted(path.name for path in (out / 'all').iterdir()), ['pavement.mtr', 'srn_screen.shd', 'srn_screenp_fs.shd'])
            (pack / 'srn_screen.shd').write_text('float another;\n', encoding='cp1252')
            with self.assertRaisesRegex(ValueError, 'srn_screenp_fs.shd names the shader srn_screen, and the packs hold copies that differ: srn_envprop, srn_placeable'):
                checks.from_pack(pack, 'ek_c', out / 'two')
            (pack / 'srn_screen.shd').unlink(); (other / 'srn_screen.shd').unlink()
            with self.assertRaisesRegex(ValueError, 'srn_screenp_fs.shd names the shader srn_screen, and no pack holds srn_screen.shd'):
                checks.from_pack(pack, 'ek_c', out / 'three')

    def test_the_group_and_lights_checks_bring_the_shaders_of_everything_they_stage(self):
        """Not the scale prop's or the lit props' alone: the ground's, the build's shared files' and the dark halo's
        materials too, and what a shader the build holds itself includes."""
        import json
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as scratch:
            repo, base, built = Path(scratch) / 'repo', Path(scratch) / 'base', Path(scratch) / 'tiles1'; pack, other = repo / 'srn_envprop', repo / 'srn_placeable'
            for folder in (pack, other, built / 'ek_yard' / 'shared', built / 'ek_yard' / 'source', built / 'ek_c'):
                folder.mkdir(parents=True)
            for model in ('ek_ss_vending', 'ek_c'):
                (pack / f'{model}.mdl').write_text('model', encoding='cp1252')
            (pack / 'ek_off.mtr').write_text('customshaderFS srn_dark_fs\n', encoding='cp1252')
            for name, text in (('srn_dark_fs', 'void main() {}\n'), ('srn_ground_fs', 'void main() {}\n'), ('srn_screen', 'float moved;\n')):
                (other / f'{name}.shd').write_text(text, encoding='cp1252')
            (built / 'ek_yard' / 'report.json').write_text(json.dumps({'columns': 1, 'rows': 1, 'tiles': []}), encoding='utf-8')
            (built / 'ek_yard' / 'shared' / 'ek_yard.mtr').write_bytes('// the y\u00c1rd\ncustomshaderFS srn_own_fs\n'.encode('utf-8'))  # no cp1252 text
            (built / 'ek_yard' / 'shared' / 'srn_own_fs.shd').write_text('#include "srn_screen"\nvoid main() {}\n', encoding='cp1252')
            (built / 'ek_c' / 'report.json').write_text(json.dumps({'size': [1.0, 1.0, 1.0]}), encoding='utf-8')

            def ground(repo, tileset, resources):
                (resources / 'pavement.mtr').write_text('customshaderFS srn_ground_fs\n', encoding='cp1252'); return ''
            staged = lambda name: sorted(path.name for path in (base / 'fixtures' / f'{name}-resources').glob('*.shd'))
            with mock.patch.object(checks.convert, 'load_models', return_value={'ek_yard': {'tiles': {'ground': 'pavement'}}, 'ek_c': {}}), mock.patch.object(checks.fixture, 'build'), \
                    mock.patch.object(checks, '_run', return_value={'captures': [], 'late': []}), mock.patch.object(checks, '_ground', ground), \
                    mock.patch.object(checks, 'laid_tiles', return_value={}), mock.patch.object(checks, 'lit_props', return_value=['ek_c']):
                checks.group('game', repo, base, 'ekgrp1', 'set.json', built, 'ek_yard', 'dgt04')
                self.assertEqual(staged('ekgrp1'), ['srn_ground_fs.shd', 'srn_own_fs.shd', 'srn_screen.shd'])
                checks.lights('game', repo, base, 'eklit1', 'set.json', [built])
                self.assertEqual(staged('eklit1'), ['srn_dark_fs.shd'])
                (repo / 'srn_envbuild').mkdir(); (pack / 'ek_c.mdl').rename(repo / 'srn_envbuild' / 'ek_c.mdl')  # a building's placeable, in the second pack: the dark halo is still the first's
                checks.lights('game', repo, base, 'eklit2', 'set.json', [built]); self.assertEqual(staged('eklit2'), ['srn_dark_fs.shd'])
                self.assertTrue((base / 'fixtures' / 'eklit2-resources' / 'ek_c.mdl').is_file())

    def test_the_watch_logs_where_the_player_is_and_the_stages_are_read_back(self):
        script = checks.watch_script(3, 270.0, 20, 8.0)
        self.assertIn('Probe("ek_d1"); Probe("ek_d2"); Probe("ek_d3");', script); self.assertIn('if(n>=20)', script)
        self.assertIn('JumpToLocation(GetLocation(GetWaypointByTag("ek_w1")))', script)  # the first door's waypoint, in whichever area it is
        ready, main = script.split('void Ready(')[1].split('void main()'); script.encode('ascii')
        self.assertLess(ready.index('if(!GetIsObjectValid(GetArea(pc))) { DelayCommand(0.5,Ready(pc)); return; }'), ready.index('DelayCommand(8.0,Place(pc));'))
        self.assertIn('Ready(pc);', main); self.assertNotIn('Place(', main)        # counted from the loaded area
        prefix = prop_fixture.LOG_PREFIX
        lines = [f'{prefix} enter', f'{prefix} probe=ek_d1 valid=1 doorarea=ektdg_a target=ek_w2 targetarea=ektdg_a z= 0.000',
                 f'{prefix} watch=0 area=ektdg_a x= 45.000 y= 53.500 z=  0.000', f'{prefix} watch=1 area=ektdg_a x= 45.100 y= 53.400 z=  0.000',
                 f'{prefix} watch=2 area= x=  0.000 y=  0.000 z=  0.000',  # between areas the player is nowhere
                 f'{prefix} watch=3 area=ektud_a x= 40.000 y= 43.500 z=  0.000', f'{prefix} done']
        self.assertEqual(checks.stages(lines), [(0, 'ektdg_a', 45.0, 53.5), (3, 'ektud_a', 40.0, 43.5)])
        # A walk that did not run, did not end, or has a door that leads nowhere is no result.
        self.assertEqual(checks.walked(lines, 1), {'probes': [{'door': 'ek_d1', 'target': 'ek_w2', 'area': 'ektdg_a'}], 'stages': checks.stages(lines)})
        for told, count, said in (([], 1, 'never ran its entry script'), (lines[:-1], 1, 'did not finish'), (lines, 2, '2 doors were to be probed and 1 were'),
                                  ([lines[0], f'{prefix} probe=ek_d1 valid=1 doorarea=ektdg_a target= targetarea= z= 0.000', lines[-1]], 1, 'ek_d1 leads nowhere'),
                                  ([lines[0], f'{prefix} probe=ek_d1 valid=0 doorarea= target= targetarea= z= 0.000', lines[-1]], 1, 'ek_d1 leads nowhere')):
            with self.assertRaisesRegex(ValueError, said):
                checks.walked(told, count)

    def test_the_check_ground_brings_the_maps_its_restyled_materials_name(self):
        """dgt04's restyle (2026-11-19) made pavement a material whose maps have names of their own: the check area drew it without them."""
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as scratch:
            repo = Path(scratch); pack, common, resources = repo / 'srn_t_dgt04', repo / 'srn_t_common', repo / 'resources'
            for folder in (pack, common, repo / 'srn_envprop', resources):
                folder.mkdir()
            fill = checks.FILL['dgt04']
            (pack / 'dgt04.set').write_bytes(f'[TILE{fill}]\r\nModel=t_plain\r\nImageMap2D=MI_plain\r\n'.encode('cp1252')); (pack / 'dgt04palstd.itp').write_bytes(b'ITP ')
            (pack / 't_plain.mdl').write_text('node trimesh ground\n  bitmap kerb\nendnode\n', encoding='cp1252'); (pack / 'mi_plain.tga').write_bytes(b'tga')
            (common / 'pavement.mtr').write_text('texture0 pavement\ntexture1 pavement_n\ntexture2 null\ntexture3 pv_r\n', encoding='ascii')
            (common / 'kerb.mtr').write_text('texture0 kerb\ntexture1 kerb_n\n', encoding='ascii')
            for name in ('pavement.dds', 'pavement_n.dds', 'pv_r.dds', 'kerb.dds', 'kerb_n.dds', 'unused_n.dds'):
                (common / name).write_bytes(b'dds')
            checks._ground(repo, 'dgt04', resources)
            self.assertEqual(sorted(path.name for path in resources.iterdir()), ['dgt04.set', 'dgt04palstd.itp', 'kerb.dds', 'kerb.mtr', 'kerb_n.dds', 'mi_plain.tga',
                                                                               'pavement.dds', 'pavement.mtr', 'pavement_n.dds', 'pv_r.dds', 't_plain.mdl'])
            # Compiled into the pack, its ASCII kept in sources/ (2026-11-20): its bitmaps are read from the source.
            (repo / 'sources' / 'srn_t_dgt04').mkdir(parents=True); (pack / 't_plain.mdl').replace(repo / 'sources' / 'srn_t_dgt04' / 't_plain.mdl')
            (pack / 't_plain.mdl').write_bytes(b'\0\0\0\0binary bitmap kerb'); again = repo / 'again'; again.mkdir()
            checks._ground(repo, 'dgt04', again)
            self.assertIn('kerb_n.dds', [path.name for path in again.iterdir()]); self.assertEqual((again / 't_plain.mdl').read_bytes()[:4], b'\0\0\0\0')

    def test_a_check_is_built_into_fresh_folders_and_reads_a_set_file_whatever_its_line_endings(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as scratch:
            base = Path(scratch); resources = checks._fresh(base, 'ekt1'); self.assertTrue(resources.is_dir())
            with self.assertRaisesRegex(ValueError, 'ekt1 was used before'):  # before anything is copied over the earlier run
                checks._fresh(base, 'ekt1')
            (base / 'fixtures' / 'ekt2').mkdir()
            with self.assertRaisesRegex(ValueError, 'ekt2 was used before'):
                checks._fresh(base, 'ekt2')
        for ending in ('\r\n', '\n'):
            text = ending.join(['[TILE0]', 'Model=tdg01_a01_01', 'ImageMap2D=MI_dg_a01', '[TILE1]', 'Model=ek_hall_t00', '[TILE1DOOR0]', 'Type=58', ''])
            self.assertEqual((checks._tile_field(text, 0, 'Model'), checks._tile_field(text, 0, 'ImageMap2D'), checks._tile_field(text, 1, 'Model')), ('tdg01_a01_01', 'MI_dg_a01', 'ek_hall_t00'))
            self.assertIsNone(checks._tile_field(text, 1, 'ImageMap2D')); self.assertIsNone(checks._tile_field(text, 2, 'Model'))  # not the door section's, and no such tile


if __name__ == '__main__':
    unittest.main()
