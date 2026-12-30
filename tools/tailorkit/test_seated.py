import unittest
import tempfile
from pathlib import Path

import numpy as np

from tools.armorkit import robe
from tools.phenomorpher.phenomorpher.engine import anim_library
from tools.tailorkit import coat_production as production, jacket, seated


class SeatedTest(unittest.TestCase):
    def test_production_scope_and_pins(self):
        base = production.base
        self.assertEqual(production.LOCKS['v1'], (production.LOCK, base.LOCK))  # as reviewed in the client: never rewritten
        self.assertEqual(production.LOCKS['v2'][1], base.LOCKS['v2'])
        for version, (path, under) in production.LOCKS.items():
            with self.subTest(version):
                lock = base.read(path)
                self.assertEqual(lock['baselineSha256'], production.publish.sha(under))
                bodies = base.bodies_of(base.read(under))  # v1's and v2's three, v3's twenty
                self.assertEqual(set(lock['resources']), set(bodies))
                self.assertEqual(set(lock['overlays']), {f'tk_lap1_{body}.mdl' for body in bodies})
                for body, job in production.jobs_of(base.read(under)):
                    self.assertEqual(set(lock['resources'][body]), set(base.OVER))
                    self.assertEqual(set(lock['resources'][body][job]), {body + '_robe' + job[4:] + ext
                                     for ext in ('.mdl', '.mtr', '.plt', 'n.tga', 'r.tga')})
        self.assertNotEqual(base.read(production.LOCK)['resources'], base.read(production.LOCKS['v2'][0])['resources'])
        self.assertEqual(base.read(production.LOCKS['v2'][0])['parents'], {name: production.publish.sha(production.BODY_PACK / name)
                                                                         for name in base.read(production.LOCK)['parents']})
        current = base.read(production.LOCKS['v3'][0])['parents']  # every body's coat clips, as the bodies' pack holds them
        self.assertEqual(current, {name: production.publish.sha(production.BODY_PACK / name) for name in current})
        for body, job in production.JOBS:
            number = int(job[4:])
            seated.check_cut(body, number, 'blazer' if number == 5010 else 'puffer jacket',
                             base.OUTFITS[base.OVER[job]], number != 4020, ('parts', 5010 if number == 5010 else 4020))
        for body, number, opened in [('pmx0', 4020, False), ('pmh0', 4021, False), ('pfh0', 5010, True), ('pmh0', 4010, False)]:
            with self.assertRaises(ValueError):
                seated.check_cut(body, number, 'puffer jacket', 'street-vendor', opened, ('parts', 4020))
        # every body of the registry sits, each on the fit of the reviewed body of its kind (user, 2026-12-29)
        for body in production.publish.registry.BODIES:
            seated.check_cut(body, 4020, 'puffer jacket', 'street-vendor', False, ('parts', 4020))
            self.assertEqual((seated.tucked(body), seated.broad(body)), (body[1] == 'f', body in ('pmg0', 'pmg2')))
            self.assertEqual(set(seated.helpers(body)), set(seated.PARENTS) | (set(seated.HEM) if body[1] == 'f' else set()))
        self.assertEqual(set(seated.helpers(None)), set(seated.PARENTS))
        with self.assertRaisesRegex(ValueError, '--detail'):
            jacket.write(None, 'unused', 'pack', 'pmh0', 4020, 'donor', folders=['stock'], seated=True)

    def test_a_stage_verified_against_the_other_reference_says_which_to_pass(self):
        import json
        from argparse import Namespace
        for built, asked in (('v1', 'v2'), ('v2', 'v1')):
            with self.subTest(built), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                frozen = {'kit': {}, 'inputs': {path.relative_to(production.base.ROOT).as_posix(): production.publish.sha(path)
                                                for path in production.LOCKS[built]}}
                (root / 'inputs.json').write_text(json.dumps(frozen), encoding='utf-8')
                (root / 'production.json').write_text(json.dumps({'snapshot': frozen, 'receipts': {}}), encoding='utf-8')
                # a bare KeyError before: the default became v2, and a saved v1 stage names only v1's lock (review of PR 321)
                with self.assertRaisesRegex(ValueError, f'built against {built}.*--reference {built}'):
                    production.run(Namespace(root=root, reference=asked, build=False))

    def test_stage_requires_all_overlay_and_parent_bytes_and_nothing_else(self):
        with tempfile.TemporaryDirectory() as tmp:
            stage = Path(tmp) / 'body-overlays'
            stage.mkdir()
            path = stage / 'layer.mdl'
            path.write_bytes(b'approved')
            lock = {'overlays': {path.name: production.publish.sha(path)}, 'parents': {}}
            production.check_stage(Path(tmp), lock, [])
            path.write_bytes(b'drift')
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                production.check_stage(Path(tmp), lock, [])
            path.rename(stage / 'other.mdl')
            with self.assertRaisesRegex(ValueError, 'unexpected.*\nmissing'):
                production.check_stage(Path(tmp), lock, [])

    def setUp(self):
        root = np.eye(4)
        root[2, 3] = robe.WAIST_HEIGHT
        self.frames = {k: root.copy() for k in ('rootdummy', 'torso_g', 'pelvis_g', 'lbicep_g')}
        self.bones = ['torso_g', 'pelvis_g', 'lbicep_g']
        self.points = root[:3, 3] + np.array([[0., .15, -.17], [0., .15, -.21], [0., .15, -.03],
                                             [0., -.20, -.2], [0., .18, .3], [0., .15, -.15]])
        self.weights = np.array([[1., 0., 0.], [1., 0., 0.], [.43789, .56211, 0.],
                                 [0., 1., 0.], [1., 0., 0.], [0., 0., 1.]])
        self.detail = {'scale': 1., 'pieces': {'slider': {'firstVertex': 0, 'vertices': 1},
                                               'pull': {'firstVertex': 1, 'vertices': 1}}}

    def test_parent_motion_preserved_without_a_seat_key(self):
        names, skin, rest = seated.binding(self.points, self.bones, self.weights, self.frames, self.detail)
        self.assertEqual(names, self.bones + list(seated.PARENTS))
        np.testing.assert_array_equal(skin[0], skin[1])
        np.testing.assert_array_equal(skin[3:, :3], self.weights[3:])
        self.assertFalse(skin[3:, 3:].any())
        self.assertTrue((skin[2] > 0).sum() == 4)
        np.testing.assert_allclose(skin.sum(1), 1.)
        moved = {k: f.copy() for k, f in self.frames.items()}
        moved['torso_g'][0, 3] += .09
        moved['pelvis_g'][:3, :3] = [[0., -1., 0.], [1., 0., 0.], [0., 0., 1.]]
        moved.update({k: moved[parent] for k, parent in seated.PARENTS.items()})
        np.testing.assert_allclose(robe.deform(self.points, names, skin, rest, moved),
                                   robe.deform(self.points, self.bones, self.weights, self.frames, moved), atol=1e-12)

    def test_female_tuck_is_mirrored_and_stays_on_the_hem(self):
        points = self.frames['rootdummy'][:3, 3] + np.array([
            [-.26, .01, -.24], [.26, .01, -.24], [0., .16, -.24], [.26, .01, -.08], [.26, .01, -.06]])
        skin = np.array([[1., 0., 0.], [1., 0., 0.], [0., 1., 0.], [0., 1., 0.], [0., 1., 0.]])
        for cut in (5010, 4020, 4021):
            names, weights, rest = seated.binding(points, self.bones, skin, self.frames, {'scale': .99, 'pieces': {}},
                                                  body='pfh0', number=cut)
            helper = weights[:, [names.index(k) for k in seated.HEM]]
            self.assertGreater(helper[0, 0], 0.)
            self.assertEqual(helper[0, 0], helper[1, 1])
            self.assertFalse(helper[[2, 4]].any())
            if cut == 5010:
                self.assertGreater(helper[3, 3], 0.)
                self.assertLess(helper[3, 3], helper[1, 1])
            else:
                self.assertFalse(helper[3].any())
            np.testing.assert_allclose(weights.sum(1), 1.)
            np.testing.assert_allclose(robe.deform(points, names, weights, rest, rest), points)

    def test_troll_changes_the_blazer_waist_only(self):
        points = self.frames['rootdummy'][:3, 3] + np.array([[.22, .03, 0.], [.22, .03, -.23], [.10, .17, 0.]])
        def fractions(body, cut):
            _, weights, _ = seated.binding(points, self.bones, self.weights[:3], self.frames,
                                            {'scale': 1., 'pieces': {}}, body=body, number=cut)
            return weights[:, 3:]
        base = fractions('pmh0', 5010)
        blazer = fractions('pmg0', 5010)
        self.assertLess(blazer[0, 0], base[0, 0])
        np.testing.assert_array_equal(blazer[1:], base[1:])
        np.testing.assert_array_equal(fractions('pmg0', 4021), base)

    def test_no_silent_truncation_or_second_binding(self):
        with self.assertRaisesRegex(ValueError, 'already'):
            seated.binding(self.points, self.bones + list(seated.PARENTS), self.weights, self.frames, self.detail)
        weights = self.weights.copy()
        weights[2] = [.45, .45, .1]
        with self.assertRaisesRegex(ValueError, 'limits'):
            seated.binding(self.points, self.bones, weights, self.frames, self.detail)

    def test_layer_only_keys_seated_clips_and_round_trips_model_root(self):
        body, owner = 'pfh0', 'srn_fa_coat'
        nodes = {body: {'parent': None}, 'rootdummy': {'parent': body},
                 'torso_g': {'parent': 'rootdummy'}, 'pelvis_g': {'parent': 'rootdummy'}}
        clip = {'length': 1.2, 'animroot': owner, 'nodes': {}, 'events': [(0.1, 'snd_footstep')]}
        plays = {'supermodel': 'srn_fa_h0_coat', 'body': ({body: {'nodes': nodes}}, {}),
                 'clips': {key: (owner, clip) for key in ('sit', 'sitdown', 'walk')}}
        name, text = seated.overlay(body, plays, self.frames)
        parsed = anim_library.ascii_model(text)
        self.assertEqual(parsed['parent'], plays['supermodel'])
        self.assertEqual(set(parsed['clips']), {'sit', 'sitdown'})
        down, held = (parsed['clips'][k] for k in ('sitdown', 'sit'))
        self.assertEqual(down['animroot'], name)
        self.assertEqual(down['events'], [[.1, 'snd_footstep']])
        self.assertEqual(clip['nodes'], {})
        self.assertEqual(clip['animroot'], owner)
        plays['clips']['sit'] = ('srn_fa_h0_coat', {**clip, 'animroot': 'a_fa'})  # a carrier's stock root
        stock = anim_library.ascii_model(seated.overlay(body, plays, self.frames)[1])
        self.assertEqual({c['animroot'] for c in stock['clips'].values()}, {name})
        for helper, (parent, side) in seated.HEM.items():
            self.assertEqual(parsed['nodes'][helper]['parent'], parent)
            track = down['nodes'][helper]['controls'][8]['values']
            self.assertTrue((track[1:, 0] * side < 0.).all())
            self.assertFalse(track[0].any() or track[:, 1:].any())
            np.testing.assert_array_equal(held['nodes'][helper]['controls'][8]['values'][0], track[-1])
        for helper, parent in seated.PARENTS.items():
            self.assertEqual(parsed['nodes'][helper]['parent'], parent)
            track = down['nodes'][helper]['controls'][8]
            self.assertTrue((np.diff(track['times']) > 0).all())
            self.assertEqual(track['times'][-1], down['length'])
            np.testing.assert_array_equal(track['values'][0], np.zeros(3))
            self.assertGreater(track['values'][-1, 2], 0.)
            for row in held['nodes'][helper]['controls'][8]['values']:
                np.testing.assert_array_equal(row, track['values'][-1])
