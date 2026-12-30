"""The pictures a sheet's work is judged by without the game: references beside their crops, and models square on."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

from . import view
from .test_convert import WALL, glb


class ViewTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(); self.addCleanup(self.folder.cleanup); self.root = Path(self.folder.name)
        source = self.root / 'meshy' / 'wall'; source.mkdir(parents=True); glb(source / 'model.glb', **WALL)
        Image.new('RGB', (64, 64), (200, 180, 160)).save(source / 'texture_0_base_color.png')
        self.models = {'ek_wall': {'source': 'meshy/wall', 'height': 2.0, 'lit': [{'box': [[-0.6, -0.1, 1.0], [0.6, 0.1, 2.1]]}],
                                   'paint': [{'box': [[-0.6, -0.1, -0.1], [0.6, 0.1, 0.5]], 'colour': [10, 20, 30]}]},
                       'ek_plain': {'source': 'meshy/wall', 'height': 2.0}}

    def test_references_are_shown_beside_the_crops_they_were_drawn_from(self):
        run = self.root / 'run'; (run / 'crops').mkdir(parents=True)
        for name in ('desk', 'yard-gate'):
            Image.new('RGB', (40, 30), (255, 0, 0)).save(run / 'crops' / f'{name}.png'); Image.new('RGB', (90, 110), (0, 0, 255)).save(run / f'{name}-s101-b0.png')
        self.assertEqual(view.contact(run, self.root / 'out' / 'contact.png', columns=2), 2)
        with Image.open(self.root / 'out' / 'contact.png') as page:
            self.assertEqual(page.size[0] % 2, 0); colours = {colour for _, colour in page.convert('RGB').getcolors(1 << 20)}
        self.assertTrue({(255, 0, 0), (0, 0, 255)} <= colours)
        with self.assertRaisesRegex(ValueError, 'No references'):
            view.contact(self.root / 'meshy', self.root / 'out' / 'none.png')
        with self.assertRaisesRegex(ValueError, 'one column at least'):
            view.contact(run, self.root / 'out' / 'contact.png', columns=0)
        Image.new('RGB', (90, 110), (0, 0, 255)).save(run / 'gate-s101-b0.png')  # drawn in this run from a crop made in another
        with self.assertRaisesRegex(ValueError, 'gate-s101-b0.png has no crop beside it'):
            view.contact(run, self.root / 'out' / 'contact.png')

    def test_a_view_is_asked_for_by_name_sides_scale_and_grid(self):
        from .__main__ import _views
        self.assertEqual(_views('ek_wall'), ('ek_wall', [0], None, None)); self.assertEqual(_views('ek_wall:02:300:0.25'), ('ek_wall', [0, 2], 300, 0.25))
        self.assertEqual(_views('ek_wall::300'), ('ek_wall', [0], 300, None))
        for text in ('ek_wall:front', 'ek_wall:4', 'ek_wall:0:300:0', 'ek_wall:0:0', 'ek_wall:0:big', ':0', 'ek_wall:0:300:0.25:9'):
            with self.assertRaisesRegex(ValueError, 'A view'):
                _views(text)

    def test_a_dark_twin_of_a_lit_part_is_told(self):
        import numpy as np
        # A block 2 m wide and 1 m deep: a row of texels along its front wall (y 0.5) and one along its back (y -0.5).
        across = np.linspace(-0.95, 0.95, 40); where = np.zeros((2, 40, 3)); where[..., 0] = across; where[0, :, 1], where[1, :, 1] = 0.5, -0.5; where[..., 2] = 1.0
        covered = np.ones((2, 40), bool); window = {'part': 'window', 'box': [[-0.9, 0.4, 0.5], [0.9, 0.6, 1.5]]}; lamp = {'part': 'lamp', 'box': [[-0.9, 0.4, 0.5], [-0.5, 0.6, 1.5]]}
        front = np.zeros((2, 40), bool); front[0] = np.abs(across) < 0.9
        (told,) = view._mirrors(where, covered, [window], front)  # the front windows are lit, the same glass on the back wall is not
        self.assertEqual((told['part'], told['across'], told['box'], told['lit']), ('window', 'y', [[-0.9, -0.6, 0.5], [0.9, -0.4, 1.5]], 0)); self.assertEqual(told['held'], int(front.sum()))
        both = front.copy(); both[1] = front[0]; self.assertEqual(view._mirrors(where, covered, [window], both), [])  # lit on both walls
        left = np.zeros((2, 40), bool); left[0] = (across > -0.9) & (across < -0.5)
        self.assertEqual([(told['part'], told['across']) for told in view._mirrors(where, covered, [lamp], left)], [('lamp', 'x'), ('lamp', 'y')])  # one door's lamp: its twin on the other door, and the wall behind
        self.assertEqual(view._mirrors(where, covered, [lamp], np.zeros((2, 40), bool)), [])  # a part that lights nothing has no twin to miss

    def test_how_far_a_lit_part_stands_behind_its_halo_card_is_told(self):
        """A window's glow hung on the card of the sign above it, three quarters of a metre out (the Iron Sight Arms
        shop, 2026-11-14), and thirteen lit parts of the older sets still stand 0.3 metres or more behind theirs."""
        import numpy as np
        across = np.linspace(-0.5, 0.5, 20); where = np.zeros((1, 20, 3)); where[..., 0] = across; where[..., 1] = 0.5; where[..., 2] = 1.0  # a window on the front wall
        toward = np.zeros_like(where); toward[..., 1] = 1.0; shining = np.ones((1, 20), bool)
        card = lambda front, low=-1.0, high=1.0, foot=0.5, top=1.5: [((high, front, foot), (0, 1)), ((low, front, foot), (1, 1)), ((low, front, top), (1, 0)), ((high, front, top), (0, 0))]
        self.assertEqual(view._stand_off([card(0.54)], where, toward, shining), 0.0)  # its own card, 4 cm in front of it
        self.assertEqual(view._stand_off([card(1.29), card(0.54, foot=3.0, top=4.0)], where, toward, shining), 0.75)  # the sign's card, standing over it: its own is elsewhere
        self.assertEqual(view._stand_off([card(1.29), card(0.64)], where, toward, shining), 0.1)  # the nearest of two
        self.assertIsNone(view._stand_off([], where, toward, shining)); self.assertIsNone(view._stand_off([card(0.54)], where, toward, np.zeros((1, 20), bool)))
        back = [((-1.0, -0.54, 0.5), (0, 1)), ((1.0, -0.54, 0.5), (1, 1)), ((1.0, -0.54, 1.5), (1, 0)), ((-1.0, -0.54, 1.5), (0, 0))]  # a card of the back wall, and one behind the glass
        self.assertIsNone(view._stand_off([back, card(0.3)], where, toward, shining))
        # Drawn with `lit`, a model with a halo tells it for each lit part.
        self.models['ek_wall']['halo'] = {'reach': 0.2, 'strength': 0.5}
        (told,) = view.elevations(self.models, self.root, 'ek_wall', self.root / 'lit', fine=128, lit=True)['litParts']
        self.assertEqual(told['standOff'], 0.0)
        # A part that states none has no card in the game, and none here: with it left out, nothing is left to spread.
        self.models['ek_wall']['lit'] = [{**one, 'halo': False} for one in self.models['ek_wall']['lit']]
        with mock.patch.object(view.glow, 'halo', wraps=view.glow.halo) as spread:
            (told,) = view.elevations(self.models, self.root, 'ek_wall', self.root / 'lit', fine=128, lit=True)['litParts']
        self.assertIsNone(told['standOff']); self.assertGreater(told['lit'], 0); self.assertEqual(float(spread.call_args.args[0].max()), 0.0)

    def test_a_game_set_model_is_drawn_as_it_will_ship(self):
        told = view.elevations(self.models, self.root, 'ek_wall', self.root / 'views', fine=128)
        self.assertEqual(told['bounds'], [[-0.5, 0.0, 0.0], [0.5, 0.0, 2.0]]); self.assertEqual([Path(path).name for path in told['pictures']], ['ek_wall-side0.png'])
        with self.assertRaisesRegex(ValueError, 'Nothing of ek_wall faces side 2'):  # the wall is one face, seen from the front alone
            view.elevations(self.models, self.root, 'ek_wall', self.root / 'views', sides=(2,), fine=128)
        with Image.open(told['pictures'][0]) as front:
            colours = {colour for _, colour in front.convert('RGB').getcolors(1 << 20)}
        self.assertIn((10, 20, 30), colours); self.assertIn((200, 180, 160), colours)  # the set's paint and the picture as generated
        lit = view.elevations(self.models, self.root, 'ek_wall', self.root / 'lit', fine=128, lit=True)
        self.assertGreater(lit['litShare'], 0.3); self.assertLess(lit['litShare'], 0.7)  # the upper half is lit
        (part,) = lit['litParts']; self.assertEqual(part['part'], None); self.assertGreater(part['held'], 0); self.assertEqual(part['lit'], part['held'])  # what its box holds, it lights
        self.assertEqual((part['side'], part['planes'], part['behind']), (0, [[0.0, 1.0]], 0.0))  # all of its light faces front and stands at the wall's one depth, none on a back
        dark = {**self.models['ek_wall'], 'paint': [{'box': [[-0.6, -0.1, -0.1], [0.6, 0.1, 2.1]], 'colour': [0, 0, 0]}], 'lit': [{'part': 'sign', 'box': [[-0.6, -0.1, 1.0], [0.6, 0.1, 2.1]]}]}
        (part,) = view.elevations({'ek_wall': dark}, self.root, 'ek_wall', self.root / 'dark', fine=128, lit=True)['litParts']
        self.assertEqual((part['part'], part['lit']), ('sign', 0)); self.assertGreater(part['held'], 0)  # a box on a part with nothing to light is told
        self.assertEqual((part['side'], part['planes']), (None, []))
        self.assertEqual(lit['mirrors'], [])  # a wall of one face has nothing across from its lit half
        with self.assertRaisesRegex(ValueError, 'states no lit parts'):
            view.elevations(self.models, self.root, 'ek_plain', self.root / 'lit', lit=True)
        with self.assertRaisesRegex(ValueError, 'No such model'):
            view.elevations(self.models, self.root, 'ek_other', self.root / 'views')
        with self.assertRaisesRegex(ValueError, 'A side is'):
            view.elevations(self.models, self.root, 'ek_plain', self.root / 'views', sides=(4,), fine=128)

    def test_light_behind_is_on_a_back_that_stands_behind_and_not_on_the_back_of_the_same_face(self):
        """The Talismonger door (2026-12-15): its sigil's box ran through to the stone behind; mended, its two-sided leaf still read as lit behind."""
        spots = lambda y, way, count: (np.column_stack([np.linspace(-0.3, 0.3, count), np.full(count, y), np.full(count, 1.5)]), np.tile(way, (count, 1)))
        leaf = [spots(0.14, [0.0, 1.0, 0.0], 100), spots(0.14, [0.0, -1.0, 0.0], 110)]  # a leaf with a back to each face, at one depth
        stood = lambda parts: view._stood(np.vstack([where for where, _ in parts]), np.vstack([toward for _, toward in parts]).astype(float), np.ones(sum(len(where) for where, _ in parts), bool))
        self.assertEqual(stood(leaf)['behind'], 0.0)
        self.assertEqual(stood([*leaf, spots(-0.3, [0.0, -1.0, 0.0], 50)])['behind'], 0.19)  # and the stone behind it, lit by a box that runs through: 50 texels of 260, though most of the light faces the back
        self.assertEqual(stood([spots(0.14, [0.0, 1.0, 0.0], 100), spots(-0.3, [0.0, -1.0, 0.0], 25)])['behind'], 0.2)  # a one-sided front and its back wall
        self.assertEqual(stood([spots(0.0, [0.0, 0.0, 1.0], 100)])['behind'], 0.0)  # a circle on a floor faces no side
        relief = [*leaf, spots(0.25, [0.0, 1.0, 0.0], 30), spots(0.25, [0.0, -1.0, 0.0], 30)]  # the leaf with relief on it 11 cm proud, two-sided too
        self.assertEqual(stood(relief)['behind'], 0.0)  # its backs stand behind the relief's front and are still no light behind
        self.assertEqual([stood([spots(half, [0.0, 1.0, 0.0], 100), spots(-half, [0.0, -1.0, 0.0], 100)])['behind'] for half in (0.03, 0.015)], [0.5, 0.0])  # a sheet 6 cm thick, lit through, has a back; one of 3 cm is not told from a leaf

    def test_a_model_is_drawn_from_a_stated_eye(self):
        self.assertEqual([value if isinstance(value, (str, float)) else value.tolist() for value in view.eye('front=0,-4,1,0,0,1')], ['front', [0.0, -4.0, 1.0], [0.0, 0.0, 1.0], 50.0, 14.0])
        self.assertEqual(view.eye('a-1=0,-4,1,0,0,1,60,3')[3:], (60.0, 3.0)); self.assertEqual(view.eye('a=0,-4,1,0,0,1,60')[3:], (60.0, 14.0))
        for text in ('front', 'front=0,-4,1', '=0,-4,1,0,0,1', 'front=0,-4,1,0,0,x', 'front=0,0,1,0,0,1', 'front=0,-4,1,0,0,1,0', 'front=0,-4,1,0,0,1,50,0', 'front=0,-4,1,0,0,1,50,3,9'):
            with self.assertRaisesRegex(ValueError, 'An eye'):
                view.eye(text)
        told = view.perspective(self.models, self.root, 'ek_wall', self.root / 'eyes', [view.eye('front=0,4,1,0,0,1')], size=(160, 100))
        self.assertEqual(([Path(path).name for path in told['pictures']], told['faces']), (['ek_wall-eye-front.png'], {'front': 2}))  # named apart from ek_wall-side0.png
        with Image.open(told['pictures'][0]) as picture:
            self.assertEqual(picture.size, (160, 100)); colours = {colour for _, colour in picture.convert('RGB').getcolors(1 << 20)}
        self.assertTrue({(10, 20, 30), (200, 180, 160), (40, 44, 52)} <= colours)  # the set's paint, the picture as generated, and nothing behind them
        for said, eyes in (('Nothing of ek_wall is seen from the eye away', ['away=0,4,1,0,8,1']), ('Nothing of ek_wall is seen from the eye behind', ['behind=0,-4,1,0,0,1']), ('looks straight up or down', ['down=0,0,9,0,0,1']), ('Give an eye', [])):
            with self.assertRaisesRegex(ValueError, said):
                view.perspective(self.models, self.root, 'ek_wall', self.root / 'eyes', [view.eye(text) for text in eyes], size=(160, 100))
        with self.assertRaisesRegex(ValueError, 'No such model'):
            view.perspective(self.models, self.root, 'ek_other', self.root / 'eyes', [view.eye('front=0,-4,1,0,0,1')])
        # Close to the wall and looking along it, a corner of each face is behind the eye: the faces are cut there, not dropped.
        along = view.perspective(self.models, self.root, 'ek_wall', self.root / 'eyes', [view.eye('along=0,0.2,1,0.4,0,1')], size=(160, 100))
        with Image.open(along['pictures'][0]) as picture:
            colours = {colour for _, colour in picture.convert('RGB').getcolors(1 << 20)}
        self.assertEqual(along['faces'], {'along': 2}); self.assertIn((200, 180, 160), colours)
        import numpy as np
        cut = view._in_front(np.array([[0.0, 0.0, 1.0, 0.0, 0.0], [1.0, 0.0, 1.0, 1.0, 0.0], [0.0, 0.0, -1.0, 0.0, 1.0]]))  # one corner behind: a quad, as two triangles
        self.assertEqual(len(cut), 2); self.assertTrue(all((triangle[:, 2] >= view.NEAR - 1e-9).all() for triangle in cut))
        self.assertEqual(view._in_front(np.array([[0.0, 0.0, -1.0, 0, 0], [1.0, 0.0, -1.0, 0, 0], [0.0, 1.0, -2.0, 0, 0]])), [])  # all of it behind
        # A tile group is drawn with the models placed in it, each with its own picture (2026-11-12).
        other = self.root / 'meshy' / 'blue'; other.mkdir(parents=True); glb(other / 'model.glb', **WALL)
        Image.new('RGB', (64, 64), (0, 0, 255)).save(other / 'texture_0_base_color.png')
        group = {**self.models, 'ek_blue': {'source': 'meshy/blue', 'height': 2.0},
                 'ek_yard': {'source': 'meshy/wall', 'height': 2.0, 'tiles': {'parts': [{'model': 'ek_blue', 'at': [1.5, 0.0, 0.0]}]}}}
        both = view.perspective(group, self.root, 'ek_yard', self.root / 'eyes', [view.eye('front=0.75,6,1,0.75,0,1')], size=(160, 100))
        with Image.open(both['pictures'][0]) as picture:
            colours = {colour for _, colour in picture.convert('RGB').getcolors(1 << 20)}
        self.assertEqual(both['faces'], {'front': 4}); self.assertTrue({(200, 180, 160), (0, 0, 255)} <= colours)

    def test_a_view_from_an_eye_measures_off_what_it_shows(self):
        import math
        # Level with its target 4 m off, through 50 degrees 100 pixels high: 26.8 pixels to the metre on the wall's plane.
        told = view.perspective(self.models, self.root, 'ek_wall', self.root / 'grid', [view.eye('front=0,4,1,0,0,1')], size=(160, 100), grid=0.5)
        self.assertEqual(told['pixelsPerMetre'], {'front': round(50 / math.tan(math.radians(25)) / 4, 3)})
        with Image.open(told['pictures'][0]) as picture:
            picture = picture.convert('RGB')
            # x 0 runs down the middle and z 1 across it, each a whole metre; x 0.5 lies left of the middle, seen from +y.
            self.assertEqual((picture.getpixel((80, 95)), picture.getpixel((5, 50)), picture.getpixel((67, 95))), ((0, 255, 0), (0, 255, 0), (0, 110, 0)))
        self.assertNotIn('pixelsPerMetre', view.perspective(self.models, self.root, 'ek_wall', self.root / 'plain', [view.eye('front=0,4,1,0,0,1')], size=(160, 100)))
        with self.assertRaisesRegex(ValueError, "level with its target: give high its target's height"):
            view.perspective(self.models, self.root, 'ek_wall', self.root / 'grid', [view.eye('front=0,4,1,0,0,1'), view.eye('high=0,4,2,0,0,1')], size=(160, 100), grid=0.5)
        with self.assertRaisesRegex(ValueError, 'more than nothing apart'):
            view.perspective(self.models, self.root, 'ek_wall', self.root / 'grid', [view.eye('front=0,4,1,0,0,1')], size=(160, 100), grid=0.0)

    def test_a_model_is_drawn_from_eyes_set_by_its_own_size(self):
        told = view.perspective(self.models, self.root, 'ek_wall', self.root / 'close', view.around, size=(160, 100))
        self.assertEqual(told['size'], [1.0, 0.0, 2.0])  # the wall as it stands, told for the sheet's label
        # The wall is one face seen from the front: the eye behind it sees nothing of it, as in the game.
        self.assertEqual([Path(path).name for path in told['pictures']], ['ek_wall-eye-front-left.png', 'ek_wall-eye-front-right.png', 'ek_wall-eye-above.png', 'ek_wall-eye-below.png'])
        with self.assertRaisesRegex(ValueError, 'no measuring grid'):
            view.perspective(self.models, self.root, 'ek_wall', self.root / 'close', view.around, grid=0.5)

    def test_many_models_are_put_on_one_page(self):
        for name, size in (('wide', (100, 50)), ('square', (50, 50)), ('tall', (100, 100))):
            Image.new('RGB', size, (0, 0, 200)).save(self.root / f'{name}.png')
        page = self.root / 'page' / 'all.png'
        self.assertEqual(view.page([('a', [self.root / 'wide.png', self.root / 'square.png']), ('b', [self.root / 'tall.png'])], page, high=50), 2)
        with Image.open(page) as picture:
            self.assertEqual(picture.size, (2 * (100 + 10 + 50 + 20), 50 + 16 + 10))  # two models to a row, each as wide as the widest
        view.page([('a', [self.root / 'wide.png', self.root / 'square.png'])], page, high=50, widest=80, columns=1)
        with Image.open(page) as picture:
            self.assertEqual(picture.size, (100, 76))  # too wide together: drawn narrower, 50 and 25 pixels and the gap
        for drawn in ([], [('a', [])]):
            with self.assertRaisesRegex(ValueError, 'one picture at least'):
                view.page(drawn, page)

    def test_a_generated_model_is_drawn_before_any_game_set_states_it(self):
        told = view.raw(self.root / 'meshy' / 'wall', 3.0, self.root / 'raw', sides=(0,), fine=128)
        self.assertEqual(told['bounds'][1][2], 3.0); self.assertTrue(Path(told['pictures'][0]).is_file()); self.assertEqual(Path(told['pictures'][0]).name, 'wall-side0.png')
        from argparse import Namespace
        from . import __main__ as command
        asked = dict(models=None, source=[str(self.root / 'meshy' / 'wall')], height=[3.0], output=str(self.root / 'raw2'), root=None, eye=[], grid=None, page=None)
        for more in (dict(model=['0'], lit=True), dict(model=['0', '2'], lit=False), dict(model=['0'], lit=False, root='root'), dict(model=['0'], lit=False, eye=['front=0,-4,1,0,0,1']),
                     dict(model=['0'], lit=False, grid=0.5)):
            with self.assertRaisesRegex(ValueError, 'has no set to give it lit boxes'):  # what it would ignore is refused
                command.command_view(Namespace(**{**asked, **more}))
        with self.assertRaisesRegex(ValueError, 'give a --height in metres for each --source'):
            command.command_view(Namespace(**{**asked, 'source': [*asked['source'], str(self.root / 'meshy' / 'wall')], 'model': ['0'], 'lit': False}))
        # Several generated models at their own heights, each from the front (a wall shows nothing else), and one page of them all.
        other = self.root / 'meshy' / 'blue'; other.mkdir(parents=True); glb(other / 'model.glb', **WALL)
        Image.new('RGB', (64, 64), (0, 0, 255)).save(other / 'texture_0_base_color.png')
        from unittest import mock
        with mock.patch('builtins.print') as said:
            command.command_view(Namespace(**{**asked, 'source': [*asked['source'], str(other)], 'height': [3.0, 1.5], 'model': ['0'], 'lit': False,
                                              'page': str(self.root / 'raw2' / 'all.png')}))
        import json
        told = [json.loads(call.args[0]) for call in said.call_args_list]
        self.assertEqual([(Path(one['source']).name, one['bounds'][1][2]) for one in told[:2]], [('wall', 3.0), ('blue', 1.5)]); self.assertEqual(told[2]['models'], 2)
        self.assertEqual(sorted(path.name for path in (self.root / 'raw2').iterdir()), ['all.png', 'blue-side0.png', 'wall-side0.png'])
        with self.assertRaisesRegex(ValueError, '--closeup draws a model of a game set'):  # never passed over: the page would hold square-on views a model to a row
            command.command_view(Namespace(**{**asked, 'model': ['0'], 'lit': False, 'closeup': True}))
        with self.assertRaisesRegex(ValueError, '--grid is for --eye views'):
            command.command_view(Namespace(**{**asked, 'models': 'set.json', 'source': [], 'height': [], 'root': 'root', 'model': ['ek_wall'], 'lit': False, 'grid': 0.5}))


class CloseUpTests(unittest.TestCase):
    def test_five_eyes_stand_about_a_model_by_its_own_size(self):
        eyes = view.around([-1.0, -0.5, 0.0], [1.0, 0.5, 1.0])
        self.assertEqual([label for label, *_ in eyes], ['front-left', 'front-right', 'back', 'above', 'below'])
        for label, at, target, fov, reach in eyes:
            self.assertEqual(target.tolist(), [0.0, 0.0, 0.5]); self.assertGreaterEqual(at[2], 0.15)  # each looks at its middle, none from under the ground
            self.assertGreater(np.linalg.norm(at - target), 2.0)  # its longest side away at least
        self.assertGreater(eyes[0][1][1], 0); self.assertLess(eyes[2][1][1], 0)  # the kit's front is +y: the first from in front, the third from behind
        small = view.around([0.0, 0.0, 2.0], [0.2, 0.1, 2.3])  # a wall lamp at its height: the eyes come in with it
        self.assertLess(np.linalg.norm(small[0][1] - small[0][2]), 0.8)
        # A crate, as deep and tall as it is wide, and a long bar: every corner is inside each eye's upright field.
        for low, high in (([0.0, 0.0, 0.0], [1.0, 1.0, 1.0]), ([-2.0, -0.3, 0.0], [2.0, 0.3, 1.1]), ([0.0, 0.0, 0.0], [0.4, 0.4, 2.4])):
            corners = np.array([[x, y, z] for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])])
            for label, at, target, fov, reach in view.around(low, high):
                ahead = (target - at) / np.linalg.norm(target - at); rel = corners - at
                angles = np.degrees(np.arccos((rel @ ahead) / np.linalg.norm(rel, axis=1)))
                self.assertLess(angles.max(), fov / 2, (label, low, high)); self.assertGreater(reach, np.linalg.norm(rel, axis=1).max())


if __name__ == '__main__':
    unittest.main()
