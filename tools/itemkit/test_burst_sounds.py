import unittest
import unittest.mock
import wave

import numpy as np

from tools.itemkit import burst_sounds as sounds
from tools.itemkit import combat_clip_pilot as pilot


class BurstSounds(unittest.TestCase):
    def test_resrefs_fit_and_every_burst_clip_has_a_sound(self):
        self.assertTrue(all(len(name) <= 16 for name in sounds.SOUNDS))
        self.assertEqual({stem for _, stem in sounds.SOUNDS.values()},
                         {stem for stem in pilot.BURSTS if stem != 'fire_smgs'})

    def test_round_times_follow_the_clips(self):
        self.assertEqual(len(sounds.rounds('fire_rflt')), 10)
        self.assertEqual(len(sounds.rounds('fire_dpstb')), 6)
        self.assertEqual([round(t, 3) for t in sounds.rounds('fire_pstb')], [0., .06, .12])
        self.assertAlmostEqual(sounds.rounds('fire_dpstb')[3], .23)

    def test_shipped_wavs_match_a_rebuild_in_the_source_format(self):
        self.assertEqual(sounds.main(['--check']), 0)
        for name, (base, _) in sounds.SOUNDS.items():
            with wave.open(str(sounds.PACK / f'{name}.wav')) as out, \
                    wave.open(str(sounds.PACK / f'{base}.wav')) as source:
                self.assertEqual(out.getparams()[:3], source.getparams()[:3])

    def test_every_round_is_as_loud_as_the_single_shot(self):
        for name, (base, stem) in sounds.SOUNDS.items():
            shot, rate = sounds.read(sounds.PACK / f'{base}.wav')
            burst, _ = sounds.read(sounds.PACK / f'{name}.wav')
            start, times = sounds.onset(shot), sounds.rounds(stem)
            for time, end in zip(times, [*times[1:], times[-1] + .05]):
                window = burst[start + int(time * rate):start + int(end * rate)]
                self.assertGreater(np.abs(window).max(), .85 * np.abs(shot).max(), (name, time))


    def test_rounds_pitched_all_the_way_down_still_fit(self):
        class Lowest:
            def __init__(self, seed):
                pass

            def uniform(self, low, high):
                return low

        shot, rate = sounds.read(sounds.PACK / 'fire_hvy_pistol.wav')
        with unittest.mock.patch.object(sounds.np.random, 'default_rng', Lowest):
            self.assertGreater(len(sounds.burst(shot, rate, sounds.rounds('fire_rflt'), 0)), len(shot))

    def test_every_shipped_burst_has_one_onset_per_round_with_deep_dips(self):
        report = sounds.envelope_report()
        for name, found in report.items():
            self.assertTrue(found['ok'], (name, found))
        self.assertEqual(sounds.main(['--envelope']), 0)

    def test_rounds_that_run_together_fail_the_envelope_check(self):
        rate = 22050
        rng = np.random.default_rng(0)
        times = sounds.rounds('fire_smgb')
        # Three loud noise bursts that overlap with no gap: one long shot.
        run = rng.uniform(-.9, .9, int((times[-1] + .2) * rate))
        found = sounds.separation(run, rate, until=times[-1] + sounds.REFRACTORY)
        self.assertNotEqual(len(found['onsets']), len(times))
        gated = run.copy()
        for time in times:
            gated[int((time + .035) * rate):int((time + .0625) * rate)] = 0.
        found = sounds.separation(gated, rate, until=times[-1] + sounds.REFRACTORY)
        self.assertEqual(len(found['onsets']), 3)
        self.assertTrue(all(depth >= sounds.DIP for depth in found['depths']))

    def test_a_round_fades_to_silence_before_the_next(self):
        shot, rate = sounds.read(sounds.PACK / 'fire_aslt_rifle.wav')
        times = sounds.rounds('fire_rflb')
        mix = sounds.burst(shot, rate, times, 0)
        start = sounds.onset(shot)
        for time in times[1:]:
            silent = mix[start + int((time - .8 * sounds.GAP * .08) * rate):start + int(time * rate) - 2]
            self.assertLess(np.abs(silent).max(), 1. / 128., time)

    def test_a_burst_shorter_than_the_window_has_no_onsets(self):
        self.assertEqual(sounds.separation(np.zeros(50), 22050)['onsets'], [])

    def test_envelope_and_check_together_run_both(self):
        self.assertEqual(sounds.main(['--check', '--envelope']), 0)
        with unittest.mock.patch.object(sounds, 'envelope_report', lambda folder: {'x': {
                'ok': False, 'onsets': [0.], 'rounds': 3, 'depths': []}}):
            self.assertEqual(sounds.main(['--check', '--envelope']), 1)

    def test_a_silent_shot_is_named_not_an_index_error(self):
        with self.assertRaisesRegex(ValueError, 'silent'):
            sounds.burst(np.zeros(100), 22050, [0., .06], 0)

if __name__ == '__main__':
    unittest.main()
