"""Railway track is built to gauge, low enough to walk across, and seamless along its length."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from . import convert, local, tile, track, trackkit


class TrackTest(unittest.TestCase):
    def test_a_piece_is_built_to_gauge_and_lies_low(self):
        vertices, normals, uvs, faces = track.mesh()
        np.testing.assert_allclose(vertices.min(0), [-track.LENGTH / 2, -track.BED_BASE, 0.0], atol=1e-9)
        np.testing.assert_allclose(vertices.max(0), [track.LENGTH / 2, track.BED_BASE, track.HEIGHT], atol=1e-9)
        self.assertLess(track.HEIGHT, tile.KNEE)  # under the knee, so it closes no walk cell where it is laid
        heads = vertices[np.isclose(vertices[:, 2], track.HEIGHT)][:, 1]  # the rail tops
        self.assertAlmostEqual(heads[heads > 0].min() - heads[heads < 0].max(), track.GAUGE)
        np.testing.assert_allclose(np.diff(track.sleepers()), track.PITCH)
        self.assertAlmostEqual(track.sleepers()[0] + track.LENGTH / 2, track.PITCH / 2)  # so pieces laid end to end keep the pitch
        corner = vertices[faces]; turn = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
        self.assertTrue((np.einsum('ij,ij->i', turn, normals[faces[:, 0]]) > 0).all())  # each face wound to face its normal
        self.assertTrue((normals[:, 2] > -1e-9).all())  # and none looks down
        self.assertTrue((uvs >= 0).all() and (uvs <= 1).all())

    def test_every_piece_is_wound_to_be_seen_from_outside(self):
        """A built piece does not go through `convert.turn_faces`, which a generated model does; so each is wound to need
        none of its faces turned (review, 2026-11-14)."""
        for build in (track.mesh, track.merge_mesh, track.crane_mesh):
            vertices, normals, uvs, faces = build()
            self.assertEqual(convert.turn_faces(vertices, faces)[1], 0, build.__name__)
            self.assertEqual(convert.turn_normals(vertices, normals, faces)[1], 0, build.__name__)  # and shaded by its winding

    def test_a_merge_brings_the_next_rows_track_into_the_through_track(self):
        """User, 2026-11-13: "can you make the tracks merge" at both ends of the depot."""
        vertices, normals, uvs, faces = track.merge_mesh()
        offset, length = track.MERGE_OFFSET, track.MERGE_LENGTH
        np.testing.assert_allclose(vertices.min(0), [-length / 2, -track.BED_BASE, 0.0], atol=1e-9)
        np.testing.assert_allclose(vertices.max(0), [length / 2, offset + track.BED_BASE, track.HEIGHT], atol=1e-9)
        heads = np.unique(vertices[np.isclose(vertices[:, 0], length / 2) & np.isclose(vertices[:, 2], track.HEIGHT), 1].round(6))
        middle = track.rails()[1]; expected = [side * middle + edge * track.HEAD / 2 for side in (-1, 1) for edge in (-1, 1)]
        np.testing.assert_allclose(heads, sorted(expected + [offset + one for one in expected]), atol=1e-6)  # both tracks to gauge where it ends
        pieces, angle = track.merging(); line = track.path((-length / 2 + track.LEAD, 0.0), 0.0, pieces)
        turns = np.diff([sample[3] for sample in line]) / np.diff([sample[0] for sample in line])
        self.assertLessEqual(np.abs(turns).max(), 1 / track.MERGE_RADIUS + 1e-6)  # no curve tighter than the radius
        self.assertAlmostEqual(max(sample[3] for sample in line), angle); self.assertLess(np.degrees(angle), 30)
        self.assertAlmostEqual(line[-1][1], length / 2); self.assertAlmostEqual(line[-1][2], offset); self.assertAlmostEqual(line[-1][3], 0.0)
        corner = vertices[faces]; turn = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
        self.assertTrue((np.einsum('ij,ij->i', turn, normals[faces[:, 0]]) > 0).all())
        self.assertTrue((normals[:, 2] > -1e-9).all()); self.assertTrue((uvs >= 0).all() and (uvs <= 1).all())
        # One sleeper never stands in another: their tops, drawn on a two-centimetre grid, cover no cell twice.
        tops = faces[np.isclose(vertices[faces][:, :, 2], track.SLEEPER_TOP).all(1) & (normals[faces[:, 0], 2] > 0.99)]
        cell = 0.02; covered = np.zeros((int(length / cell) + 1, int((offset + 4) / cell) + 1), int); area = 0.0
        for triangle in vertices[tops][:, :, :2]:
            low, high = np.floor(triangle.min(0) / cell).astype(int), np.ceil(triangle.max(0) / cell).astype(int)
            xs, ys = np.meshgrid(np.arange(low[0], high[0]) + 0.5, np.arange(low[1], high[1]) + 0.5, indexing='ij'); spots = np.stack([xs, ys], -1) * cell
            a, b, c = triangle; d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            w0 = ((b[1] - c[1]) * (spots[..., 0] - c[0]) + (c[0] - b[0]) * (spots[..., 1] - c[1])) / d
            w1 = ((c[1] - a[1]) * (spots[..., 0] - c[0]) + (a[0] - c[0]) * (spots[..., 1] - c[1])) / d
            inside = (w0 >= 0) & (w1 >= 0) & (w0 + w1 < 1)  # half-open, so a shared edge is drawn once
            covered[(xs[inside] - 0.5 + length / 2 / cell).astype(int), (ys[inside] - 0.5 + 2 / cell).astype(int)] += 1
            area += abs(d) / 2
        self.assertLessEqual((covered > 1).sum() * cell ** 2, 0.002 * area)

    def test_a_merge_too_narrow_for_its_rails_to_draw_clear_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'never draws its rails clear'):
            track.merge_mesh(offset=0.05)

    def test_a_crane_runway_is_a_pair_of_rails_on_a_beam_low_enough_to_walk_across(self):
        """User, 2026-11-13: "i think we need to add the crane tracks, we'll need those as a prop anyway"."""
        vertices, normals, uvs, faces = track.crane_mesh()
        np.testing.assert_allclose(vertices.min(0), [-track.LENGTH / 2, -track.CRANE_BEAM / 2, 0.0], atol=1e-9)
        np.testing.assert_allclose(vertices.max(0), [track.LENGTH / 2, track.CRANE_BEAM / 2, track.CRANE_HEIGHT], atol=1e-9)
        self.assertLess(track.CRANE_HEIGHT, tile.KNEE)
        heads = np.unique(vertices[np.isclose(vertices[:, 2], track.CRANE_HEIGHT), 1].round(6))
        np.testing.assert_allclose(heads, sorted(middle + edge * track.CRANE_HEAD / 2 for middle in track.crane_rails() for edge in (-1, 1)))
        self.assertAlmostEqual(track.crane_rails()[1] - track.crane_rails()[0], track.CRANE_GAUGE)
        self.assertAlmostEqual(track.CRANE_HEIGHT, 0.23)  # the height of the rails the depot's crane came back standing on
        np.testing.assert_allclose(np.diff(track.crane_clips()), track.CRANE_CLIP)
        self.assertAlmostEqual(track.crane_clips()[0] + track.LENGTH / 2, track.CRANE_CLIP / 2)  # so pieces laid end to end keep the pitch
        corner = vertices[faces]; turn = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
        self.assertTrue((np.einsum('ij,ij->i', turn, normals[faces[:, 0]]) > 0).all())
        self.assertTrue((normals[:, 2] > -1e-9).all()); self.assertTrue((uvs >= 0).all() and (uvs <= 1).all())
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch) / 'crane'; record = track.build(folder, 0, 'crane')
            self.assertEqual((record['piece'], record['height'], record['width']), ('crane', track.CRANE_HEIGHT, track.CRANE_BEAM))
            made = convert.shape(folder / 'model.glb', {kind: folder / f'texture_0_{kind}.png' for kind in local.MAPS}, height=track.CRANE_HEIGHT)
            self.assertAlmostEqual(made['scale'], 1.0, places=6); self.assertEqual((made['facesTurned'], made['repaired'], made['turned']), (0, 0, 0))
            colour = np.asarray(Image.open(folder / 'texture_0_base_color.png'), float); top, bottom = track.BANDS['concrete']; part = colour[top:bottom]
            self.assertLess(np.abs(part[:, 0] - part[:, -1]).mean(), 1.5 * np.abs(np.diff(part, axis=1)).mean() + 1)  # the beam's top seamless too

    def test_its_maps_are_seamless_along_the_track_and_it_converts_as_it_was_built(self):
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch) / 'piece'; record = track.build(folder, 3)
            self.assertEqual(sorted(record['files']), ['model.glb', *sorted(f'texture_0_{kind}.png' for kind in local.MAPS)])
            self.assertEqual(json.loads((folder / 'track.json').read_text(encoding='utf-8')), record)
            with self.assertRaisesRegex(ValueError, 'fresh folder'):
                track.build(folder, 3)
            colour = np.asarray(Image.open(folder / 'texture_0_base_color.png'), float)
            for band in ('ballast', 'railTop', 'railSide', 'railFoot'):  # the bands that run along the track
                top, bottom = track.BANDS[band]; part = colour[top:bottom]
                seam = np.abs(part[:, 0] - part[:, -1]).mean(); step = np.abs(np.diff(part, axis=1)).mean()
                self.assertLess(seam, 1.5 * step + 1, band)  # from the last column to the first no more than from one to the next
            made = convert.shape(folder / 'model.glb', {kind: folder / f'texture_0_{kind}.png' for kind in local.MAPS}, height=track.HEIGHT)
            self.assertAlmostEqual(made['scale'], 1.0, places=6); self.assertEqual(made['angles'], (0.0, 0.0, 0.0))
            self.assertEqual((made['facesTurned'], made['repaired'], made['turned']), (0, 0, 0))
            np.testing.assert_allclose(made['vertices'], track.mesh()[0], atol=1e-5)  # along x, as it was built


class LooseTrackTest(unittest.TestCase):
    """The pieces a builder lays (user, 2026-12-24: "we'll need the track pieces")."""

    def test_every_piece_is_wound_and_stands_on_the_ground(self):
        for name, build in trackkit.PIECES.items():
            with self.subTest(name):
                vertices, normals, uvs, faces = build(); corner = vertices[faces]; turn = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
                self.assertTrue((np.einsum('ij,ij->i', turn, normals[faces[:, 0]]) > 0).all()); self.assertAlmostEqual(vertices[:, 2].min(), 0.0)
                self.assertTrue((uvs >= 0).all() and (uvs <= 1).all())
                np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1.0, atol=1e-9)

    def ends(self, name, x=0.0, y=0.0, turn=0.0):
        """{(x, y, way out in degrees)} of every open end of a piece laid at x, y and turned: where a rail's end face closes its track."""
        vertices, normals, _, faces = trackkit.PIECES[name](); high = track.HEIGHT; found = {}
        for face in faces:
            points = vertices[face]; way = normals[face[0]]
            if abs(way[2]) < 1e-9 and np.isclose(points[:, 2].max(), high) and np.isclose(points[:, 2].min(), high - track.HEAD_DEPTH):
                across = np.ptp(points @ [-way[1], way[0], 0.0])
                if np.isclose(across, track.HEAD, atol=1e-6):  # the head's cross-section, not a long side of it
                    found.setdefault((round(float(points[0] @ way), 4), int(round(np.degrees(np.arctan2(way[1], way[0]))))), []).append(points[:, :2])
        spots = set(); a = np.radians(turn); spin = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        for (_, way), points in found.items():
            left = np.array([-np.sin(np.radians(way)), np.cos(np.radians(way))]); lateral = np.concatenate(points) @ left; heads = np.unique(lateral.round(4))
            for low in heads:  # a pair of rails to gauge: two heads whose outer edges are the gauge and two heads apart
                if np.isclose(heads, low + track.GAUGE + 2 * track.HEAD, atol=2e-4).any():
                    middle = low + track.GAUGE / 2 + track.HEAD; depth = float(points[0][0] @ [np.cos(np.radians(way)), np.sin(np.radians(way))])
                    spot = spin @ (middle * left + depth * np.array([np.cos(np.radians(way)), np.sin(np.radians(way))])) + [x, y]
                    spots.add((round(float(spot[0]), 2) + 0.0, round(float(spot[1]), 2) + 0.0, int(round(way + turn)) % 360))
        return spots

    def test_each_arm_ends_five_metres_from_the_pieces_place(self):
        self.assertEqual(self.ends('loose'), {(-5.0, 0.0, 180), (5.0, 0.0, 0)})
        self.assertEqual(self.ends('parallel'), {(x, y, way) for x, way in ((-5.0, 180), (5.0, 0)) for y in (-2.5, 2.5)})
        self.assertEqual(self.ends('service'), self.ends('loose')); self.assertEqual(self.ends('buffer'), {(-2.5, 0.0, 180), (2.5, 0.0, 0)})
        self.assertEqual(self.ends('curve'), {(-5.0, 0.0, 180), (4.33, 2.5, 30)})
        self.assertTrue({(-5.0, 0.0, 180), (5.0, 0.0, 0), (2.5, 4.33, 60), (-2.5, -4.33, 240)} <= self.ends('crossing'))

    def test_a_switch_and_a_curve_make_a_passing_loop_on_the_grid(self):
        opposite = lambda spots: {(x, y, (way + 180) % 360) for x, y, way in spots}
        for name, side, near, _ in (('switch-left', 1, 180, 0), ('switch-right', -1, 330, 0)):
            leg = {spot for spot in self.ends(name) if spot[1]}; self.assertEqual(len(leg), 1, name)
            bend = self.ends('curve', 10.0, side * trackkit.OFFSET, near)
            self.assertTrue(leg <= opposite(bend), (name, leg, bend)); self.assertIn((15.0, side * trackkit.OFFSET, 0), bend)
        # The loop's other end: the other switch turned about, its curve turned the other way.
        self.assertTrue({spot for spot in self.ends('switch-right', 40.0, 0.0, 180) if spot[1]} <= opposite(self.ends('curve', 30.0, 5.0, 150)))
        self.assertIn((25.0, 5.0, 180), self.ends('curve', 30.0, 5.0, 150))

    def test_only_what_stands_above_the_knee_blocks_and_the_rest_is_walked_across(self):
        models = convert.load_models(Path(track.__file__).with_name('sets') / 'rail-track-game.json'); self.assertEqual({model['source'] for model in models.values()}, {f'{name}-s0' for name in trackkit.PIECES})
        for name, model in models.items():
            with self.subTest(name):
                vertices, _, _, faces = trackkit.PIECES[model['source'][:-3]](); by = np.array((model.get('move') or [{'by': [0, 0, 0]}])[0]['by'], float)
                np.testing.assert_allclose(by[:2], (vertices.min(0) + vertices.max(0))[:2] / 2, atol=2e-5)  # the converter's middle, put back on the grid
                self.assertAlmostEqual(model['height'], vertices[:, 2].max(), places=5); self.assertIs(model['underfoot'], True)
                stands = convert.standing_in(vertices, faces, convert.UNDERFOOT_MOST, convert.OVERHEAD); self.assertEqual('blocks' in model, bool(len(stands)))
                if len(stands):
                    self.assertEqual(len(convert.outside(stands, [convert.hull(block) for block in model['blocks']], convert.BLOCK_SLACK)), 0)
                for block in model.get('blocks', []):  # and none of it on the track of a piece that is not its end
                    self.assertTrue(name == 'ek_rt_buffer' or min(abs(y) for _, y in block) > track.BED_TOP)

    def test_what_stands_clear_of_the_ground_is_closed_underneath(self):
        # A signal's head and the buffer beam were see-through to a player who looks up (review of PR 318, 2026-12-24).
        for name, build in trackkit.PIECES.items():
            with self.subTest(name):
                vertices, _, _, faces = build(); _, spot = np.unique(vertices.round(6), axis=0, return_inverse=True); spot = spot.reshape(-1); group = np.arange(spot.max() + 1)
                while True:  # the parts: faces that share a corner's place
                    least = group[spot[faces]].min(1); was = group.copy(); np.minimum.at(group, spot[faces].reshape(-1), np.repeat(least, 3))
                    if (group == was).all():
                        break
                part = group[spot[faces[:, 0]]]; corner = vertices[faces]; up = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])[:, 2] / 2; raised = 0
                for one in np.unique(part[corner[:, :, 2].min(1) > trackkit.KNEE]):
                    if corner[part == one][:, :, 2].min() > trackkit.KNEE:
                        raised += 1; self.assertAlmostEqual(float(up[part == one].sum()), 0.0, places=6, msg=str(corner[part == one].mean((0, 1)).round(2)))  # as much looks down as up
                self.assertEqual(raised > 0, name in ('switch-left', 'switch-right', 'buffer', 'service'))

    def test_a_car_clears_the_loading_gauge(self):
        vertices, _, _, faces = trackkit.service(); beside = 1.75; high = 4.91  # the yard's locomotive and boxcar are 4.6 metres high and stand on the rails
        middle = vertices[faces].mean(1); inside = (np.abs(middle[:, 1]) < beside) & (middle[:, 2] > track.HEIGHT + 0.02) & (middle[:, 2] < high)
        self.assertFalse(inside.any())

    def test_the_pieces_on_ballast_share_one_picture_and_every_lit_paint_is_bright(self):
        maps = {kind: trackkit.maps(kind) for kind in ('loose', 'service')}; plain = track.maps(0)
        for name, picture in maps['loose'].items():  # the paints and weeds lie where the depot's track shows nothing
            for band in track.BANDS:
                if band != 'concrete':
                    top, bottom = track.BANDS[band]; np.testing.assert_array_equal(picture[top:bottom], plain[name][top:bottom])
        top, bottom = track.BANDS['concrete']
        for index, paint in enumerate(trackkit.PAINTS):
            bright = maps['service']['base_color'][top:bottom, index * trackkit.SLOT:(index + 1) * trackkit.SLOT].max(-1).mean(); self.assertEqual(bright > 0.9, paint in ('green', 'signal', 'lamp'), paint)


if __name__ == '__main__':
    unittest.main()
