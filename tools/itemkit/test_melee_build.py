"""The code-built melee weapons: closed shapes, a light closed shadow, whole parts, pictures where the outline is."""
from collections import Counter
from pathlib import Path
import re
import tempfile
import unittest

import numpy as np
from PIL import Image

from tools.itemkit import melee_build, melee_native
from tools.itemkit.melee_shapes import PICTURES, Weapon, chosen
from tools.itemkit.melee_swords import SWORDS


def open_edges(tris):
    """How many directed edges have no partner running the other way: none on a closed solid."""
    key = np.unique(np.round(np.asarray(tris).reshape(-1, 3) / 2e-6).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1, 3)
    edges = Counter((int(t[i]), int(t[(i + 1) % 3])) for t in key for i in range(3)); return sum(edges[b, a] != n for (a, b), n in edges.items())


def drawing(folder, size=(700, 100)):
    """A plain bar as a picture and its mask."""
    mask = np.zeros(size[::-1], np.uint8); mask[30:70, 20:680] = 255
    picture = np.zeros((*mask.shape, 3), np.uint8); picture[mask > 0] = (90, 120, 150); Image.fromarray(picture).save(Path(folder) / 'bar.png'); Image.fromarray(mask).save(Path(folder) / 'bar-mask.png')
    return Weapon('bar', folder)


class Shapes(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(); self.addCleanup(self.folder.cleanup); self.bar = drawing(self.folder.name); self.bar.swatch('steel', (120, 120, 120))

    def finished(self, **more):
        return self.bar.finish(metres=.01, origin=(20, 50), **more)[0]

    def test_every_kind_of_shape_is_closed_and_faces_outwards(self):
        makes = {'loft': lambda w: w.loft([(30, 50, 15, None, 10), (200, 50, 18, None, 12)], 'a', cap='steel'), 'box': lambda w: w.loft([(30, 50, 15, None, 10), (200, 50, 18, None, 12)], 'a', shape='box', cap='steel', edge='steel'),
                 'sheet': lambda w: w.sheet([[(x, 32, 0.), (x, 50, 6.), (x, 68, 0.)] for x in (30, 150, 300)], 'a'), 'tube': lambda w: w.tube([(40, 40, 0), (120, 60, 10), (200, 45, 0)], 5, 'a'), 'ring': lambda w: w.tube([(40, 40, 0), (80, 60, 0), (120, 40, 0), (80, 34, 0)], 3, 'a', closed=True),
                 'frame': lambda w: w.frame([(40, 35), (120, 35), (120, 65), (40, 65)], 4, 5, 'a'), 'ball': lambda w: w.ball(80, 50, 0, 15, 'a'), 'disc': lambda w: w.disc(100, 110, 32, 68, 'a', 'steel'), 'link': lambda w: w.link(100, 50, 0, 0, 40, 24, 4, 'a')}
        for name, make in makes.items():
            with self.subTest(name):
                self.bar.p, self.bar.t, self.bar.group = [], [], []; make(self.bar); p = self.finished()['p']
                self.assertEqual(open_edges(p), 0); self.assertGreater(np.einsum('ij,ij->i', p[:, 0], np.cross(p[:, 1], p[:, 2])).sum(), 0)

    def test_the_hand_is_the_origin_and_the_grip_may_be_at_either_end(self):
        self.bar.loft([(20, 50, 15, None, 10), (380, 50, 15, None, 10)], 'a')
        self.assertAlmostEqual(self.finished()['p'][..., 1].min(), 0, 6); self.assertAlmostEqual(self.finished()['p'][..., 1].max(), 3.6, 6); self.assertAlmostEqual(self.finished(left=True)['p'][..., 1].min(), -3.6, 6)

    def test_the_texture_stays_within_a_published_weapon_s_memory(self):
        picture, _ = self.bar.texture(); w, h = picture.size; self.assertLessEqual(w * h, 2 ** 20); self.assertEqual((w & (w - 1), h & (h - 1)), (0, 0))

    def test_an_outline_keeps_only_the_columns_that_bend(self):
        at = np.arange(0, 101.); self.assertEqual(chosen(at, np.where(at < 50, 0., at - 50)), [0, 50, 100])

    def test_more_plain_material_than_the_picture_has_room_for_is_refused(self):
        self.bar.swatch('dark', (20, 20, 20))
        with self.assertRaisesRegex(ValueError, 'beside each other'): self.bar.texture()

    def test_a_mask_of_another_size_is_refused(self):
        Image.new('L', (10, 10)).save(Path(self.folder.name) / 'bar-mask.png')
        with self.assertRaisesRegex(ValueError, 'differ in size'): Weapon('bar', self.folder.name)


class Native(unittest.TestCase):
    def test_a_shape_named_twice_or_never_is_refused(self):
        for parts in ((['a'], ['b'], ['a']), (['a'], ['b'], []), (['a'], ['b'], ['c'])):
            with self.assertRaises(ValueError): melee_native.split(['a', 'b'], parts)

    def test_a_shadow_that_cannot_be_light_enough_is_refused(self):
        box = melee_native.hull(np.array([(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)], float)); self.assertEqual(open_edges(box), 0)
        with self.assertRaisesRegex(ValueError, 'shadow needs'): melee_native.shadow([box + (i, 0, 0) for i in range(40)], 300)

    def test_nothing_is_written_over_and_unknown_names_are_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'x').write_text('')
            with self.assertRaises(FileExistsError): melee_build.build(folder, ['katana'], ascii_only=True)
            with self.assertRaisesRegex(ValueError, 'No weapon'): melee_build.build(Path(folder) / 'new', ['spoon'], ascii_only=True)
            with self.assertRaisesRegex(ValueError, '--blender'): melee_build.build(Path(folder) / 'new', ['katana'])
            self.assertFalse((Path(folder) / 'new').exists())


class Weapons(unittest.TestCase):
    """FACES: the nine approved swords (user, 2026-12-31: "Approve all nine"). LENGTH: each weapon's longest side in metres."""
    FACES = {'katana': 2208, 'vibro': 6076, 'nodachi': 1470, 'claymore': 2042, 'sword': 1594, 'mono': 2046, 'rapier': 3378, 'cougarshort': 2622, 'cougarsword': 2742}
    # A few cm more than melee_build.SIZE where a grip was stretched for the fist.
    LENGTH = {'katana': .98, 'vibro': .7, 'nodachi': 1.35, 'claymore': 1.3, 'sword': .964, 'mono': .82, 'rapier': 1.035, 'cougarshort': .68, 'cougarsword': 1.08,
              'knife': .33, 'ceramic': .317, 'survival': .334, 'vibroknife': .34, 'cougarknife': .4, 'victorinox': .449, 'kris': .479, 'sai': .519, 'katar': .475,
              'mace': .64, 'club': .62, 'bat': .84, 'baton': .55, 'stunbaton': .54, 'az150': .62, 'taserclub': .62, 'tonfa': .54, 'rattan': .64,
              'tomahawk': .48, 'combataxe': .9, 'macauitl': .92, 'polearm': 1.8, 'spear': 1.95, 'staff': 1.7, 'stunstaff': 1.75, 'telestaff': 1.75}

    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory(); cls.addClassCleanup(cls.folder.cleanup); cls.out = Path(cls.folder.name) / 'out'; cls.told = melee_build.build(cls.out, ascii_only=True)

    def test_every_weapon_has_its_size_and_closed_shapes(self):
        self.assertEqual(set(SWORDS), set(self.FACES)); self.assertEqual(set(melee_build.WEAPONS), set(self.LENGTH))
        for name in melee_build.WEAPONS:
            with self.subTest(name), np.load(self.out / f'mesh/{name}.npz') as made:
                p = made['p']; self.assertEqual(len(p), self.FACES.get(name, len(p))); self.assertLess(len(p), 6500); self.assertAlmostEqual(np.ptp(p.reshape(-1, 3), 0).max(), self.LENGTH[name], 2)
                grip = p[made['shape'] == 'grip'] if 'grip' in made['shape'] else p; self.assertTrue((grip.reshape(-1, 3).min(0) < 0).all() and (grip.reshape(-1, 3).max(0) > 0).all())      # the hand holds the grip
                self.assertTrue(np.isfinite(made['uv']).all()); self.assertGreaterEqual(made['uv'].min(), -.001); self.assertLessEqual(made['uv'].max(), 1.001)
                for piece in melee_native.pieces(p, made['shape']): self.assertEqual(open_edges(piece), 0)

    def test_every_guard_clears_the_fist_and_every_grip_fills_it(self):
        """Found in the game on 2026-12-31: copied from the published models one by one, the guards began 1 to 19 cm above the hand."""
        low, high = melee_build.FIST; loose = set(melee_build.WEAPONS) - set(melee_build.HOLD); self.assertEqual(loose, {'rapier', 'katar', 'bat', 'rattan'})
        for name, told in melee_build.WEAPONS.items():
            with self.subTest(name), np.load(self.out / f'mesh/{name}.npz') as made:
                p, back = made['p'], made['p'][..., 1].min(); self.assertLess(back, -.2 if told['models'][0][0] == 'wswgs' else low - .01)      # the left fist's middle is up to .15 behind
                shape, start = melee_build.HOLD.get(name, (None, None))
                if shape in ('guard', 'hub', 'box', 'collar'):
                    first = p[made['shape'] == shape][..., 1].min(); self.assertAlmostEqual(first, start, 5); self.assertGreaterEqual(first, high - 1e-6); self.assertLess(first, high + .025)

    def test_no_weapon_is_much_longer_than_a_real_one(self):
        """User, 2026-12-31: "size and scaling still needs review and adjustments. many look too large". Only a grip stretched for the fist adds to SIZE."""
        self.assertEqual(set(melee_build.SIZE), set(melee_build.WEAPONS))
        for name, told in melee_build.WEAPONS.items():
            with self.subTest(name):
                self.assertLessEqual(self.LENGTH[name], melee_build.SIZE[name] + .025); prefix = told['models'][0][0]; self.assertLessEqual(self.LENGTH[name], {'wswdg': .68, 'wswgs': 1.36, 'wdbqs': 1.96}.get(prefix, 1.08))

    def test_a_pole_reaches_both_hands_and_its_head_clears_the_left_one(self):
        """Measured in the stock pole stance on 2026-12-31: the left hand is .63 to .73 m towards the tip. A staff's grip lies under both."""
        for name, told in melee_build.WEAPONS.items():
            if told['models'][0][0] != 'wdbqs': continue
            with self.subTest(name), np.load(self.out / f'mesh/{name}.npz') as made:
                p, shape = made['p'], made['shape']; self.assertLess(p[..., 1].min(), -.2)
                first = min((p[shape == s][..., 1].min() for s in ('head', 'blade', 'hub', 'block') if (shape == s).any()), default=1.); self.assertGreater(first, .73 + .066)
                if name in ('stunstaff', 'telestaff'): grip = p[shape == 'grip'][..., 1]; self.assertLess(grip.min(), -.03); self.assertGreater(grip.max(), .72)

    def test_an_axe_s_blade_points_the_way_the_published_one_did(self):
        for name, blade in (('tomahawk', 'head'), ('combataxe', 'blade'), ('polearm', 'blade')):
            with self.subTest(name), np.load(self.out / f'mesh/{name}.npz') as made: self.assertLess(made['p'][made['shape'] == blade][..., 2].min(), -.14)

    def test_no_part_floats(self):
        """Found on the size sheet on 2026-12-31: the claymore's pommel hung 9 mm behind its grip, the vibro sword's blade 2 mm before its guard."""
        for name in melee_build.WEAPONS:
            with self.subTest(name), np.load(self.out / f'mesh/{name}.npz') as made:
                boxes = [(q.reshape(-1, 3).min(0), q.reshape(-1, 3).max(0)) for q in melee_native.pieces(made['p'], made['shape'])]; joined, rest = [boxes[0]], boxes[1:]
                while near := [b for b in rest if any((b[0] <= high + 1e-6).all() and (low <= b[1] + 1e-6).all() for low, high in joined)]: joined += near; rest = [b for b in rest if not any(b is n for n in near)]
                self.assertEqual(len(rest), 0)

    def test_a_slow_taper_has_no_stairs(self):
        """Seen on the club's sheet on 2026-12-31: the outline's one-pixel steps stood out as a staircase along the shaft."""
        for name, shape, a, b in (('club', 'shaft', .08, .89), ('bat', 'barrel', -.01, .83), ('baton', 'thick', .02, .99), ('staff', 'grip', -.01, 1.01)):      # which part of the shape, along it
            with self.subTest(name), np.load(self.out / f'mesh/{name}.npz') as made:
                p = made['p'][made['shape'] == shape].reshape(-1, 3); at = np.unique(p[:, 1].round(5)); low, long = at[0], np.ptp(at); at = at[(at > low + a * long) & (at < low + b * long)]; self.assertGreaterEqual(len(at), 2)
                wide = [np.ptp(p[abs(p[:, 1] - y) < 2e-5][:, 2]) for y in at]; self.assertLess(np.abs(np.diff(np.diff(wide) / np.diff(at))).max(initial=0), .07)

    def test_a_katar_s_blade_points_down_from_the_fist(self):
        with np.load(self.out / 'mesh/katar.npz') as made: blade = made['p'][made['shape'] == 'blade']; self.assertLess(blade[..., 2].min(), -.30); self.assertLess(blade[..., 2].max(), 0)

    def test_the_models_carry_a_hidden_shadow_and_the_published_names(self):
        for told in melee_build.WEAPONS.values():
            for prefix, number in told['models']:
                for slot in 'bmt':
                    name = f'{prefix}_{slot}_{number}'
                    with self.subTest(name):
                        self.assertTrue((melee_build.REPO / f'srn_weapon/{name}.mdl').is_file()); text = (self.out / f'ascii/{name}.mdl').read_text(encoding='ascii')
                        seen, dark = re.findall(r'(?ms)^node trimesh \S+(.*?)^endnode', text); self.assertIn(f'bitmap {told["texture"]}\n  render 1\n  shadow 0', seen); self.assertIn('bitmap null\n  render 0\n  shadow 1', dark)
                        self.assertLessEqual(int(re.search(r'faces (\d+)', dark)[1]), melee_native.FACES)
                        icon, old = (Image.open(folder / f'i{name}.tga').convert('RGBA') for folder in (self.out / 'resources', melee_build.REPO / 'srn_weapon')); self.assertEqual(icon.size, old.size); self.assertIsNotNone(icon.getchannel('A').getbbox())

    def test_a_package_carries_every_model_and_the_published_blueprint(self):
        from tools.itemkit import publish
        for name in ('cougarshort', 'katana', 'az150'):
            told = melee_build.WEAPONS[name]
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                out = Path(folder); (out / 'resources').mkdir()
                for f in (self.out / 'resources').iterdir(): (out / 'resources' / f.name).write_bytes(f.read_bytes())
                for f in (self.out / 'ascii').iterdir(): (out / 'resources' / f.name).write_bytes(b'\0\0\0\0' + f.read_bytes())       # stands for the compiled one
                stock = {f'wswls_{s}_091.mdl' for s in 'bmt'}       # the base game's: the published AZ-150 already takes them, and the new one says so too
                package, = publish.plan(melee_build.REPO, [(told['item'], melee_build.package(name, out))], stock, replace=True)[0]; self.assertEqual(set(package.replaces_stock), stock if name == 'az150' else set())
                self.assertEqual(len(package.files), 6 * len(told['models']) + 2); self.assertEqual(package.files[f'{package.blueprint}.uti'][0], (melee_build.REPO / f'srn_weapon/{package.blueprint}.uti').read_bytes())
        with self.assertRaisesRegex(ValueError, 'leave --ascii out'), tempfile.TemporaryDirectory() as folder: melee_build.build(Path(folder) / 'new', ['katana'], ascii_only=True, packages=True)

    def test_every_weapon_has_its_picture_and_mask(self):
        self.assertEqual({p.name for p in PICTURES.glob('*.png')}, {n for name in melee_build.WEAPONS for n in (f'{name}.png', f'{name}-mask.png')})


if __name__ == '__main__': unittest.main()
