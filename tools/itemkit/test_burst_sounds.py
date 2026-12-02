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

    def test_a_silent_shot_is_named_not_an_index_error(self):
        with self.assertRaisesRegex(ValueError, 'silent'):
            sounds.burst(np.zeros(100), 22050, [0., .06], 0)

if __name__ == '__main__':
    unittest.main()
