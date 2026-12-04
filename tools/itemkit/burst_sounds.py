"""Build the burst shot sounds in `srn_sound` from the single-shot WAVs.

Each burst is the single shot repeated at the round times of its clip in `combat_clip_pilot.BURSTS`, so the sound and
the clip's kicks and muzzle flashes share one timing. Every round but the last fades out in a few milliseconds as the
next round starts, and only the last keeps its full echo. The source shots are limited at full scale for most of their
first 200 ms, so overlapping them would only clip: the crossfade keeps each round as loud as the single shot. Each
round after the first gets a small fixed pitch and level change, so the burst doesn't sound like one sample looped.
The mix is clipped at the single shot's peak and written in its format (22,050 Hz, 8-bit, mono).

    python tools/itemkit/burst_sounds.py            # writes the WAVs into srn_sound
    python tools/itemkit/burst_sounds.py --check    # fails if a shipped WAV differs from a rebuild
"""
import argparse
import hashlib
import io
from pathlib import Path
import sys
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.itemkit import combat_clip_pilot as pilot

PACK = ROOT / 'srn_sound'
# Output resref: (single-shot resref, burst clip stem). Resrefs stay within NWN's 16 characters.
SOUNDS = {'fire_ar_b3': ('fire_aslt_rifle', 'fire_rflb'), 'fire_ar_b10': ('fire_aslt_rifle', 'fire_rflt'),
          'fire_supr_b3': ('fire_sup_rifle', 'fire_rflb'), 'fire_supr_b10': ('fire_sup_rifle', 'fire_rflt'),
          'fire_ltp_b3': ('fire_lt_pistol', 'fire_pstb'), 'fire_hvp_b3': ('fire_hvy_pistol', 'fire_pstb'),
          'fire_supp_b3': ('fire_sup_pst_smg', 'fire_pstb'),
          'fire_ltp_d3': ('fire_lt_pistol', 'fire_dpstb'), 'fire_hvp_d3': ('fire_hvy_pistol', 'fire_dpstb'),
          'fire_supp_d3': ('fire_sup_pst_smg', 'fire_dpstb'),
          'fire_smg_b3': ('fire_smg', 'fire_smgb'), 'fire_smg_b10': ('fire_smg', 'fire_smgt'),
          'fire_sups_b3': ('fire_sup_pst_smg', 'fire_smgb'), 'fire_sups_b10': ('fire_sup_pst_smg', 'fire_smgt')}
# A cut round starts fading LEAD seconds before the next round's onset and is silent FADE seconds later.
LEAD, FADE = .002, .008
PITCH, LEVEL = .03, .1  # largest per-round pitch ratio and level changes, either way; LEVEL only turns rounds down
ONSET = .25  # a shot starts at its first sample this far up to its peak


def read(path):
    with wave.open(str(path)) as source:
        if (source.getnchannels(), source.getsampwidth()) != (1, 1):
            raise ValueError(f'{path.name}: expected 8-bit mono')
        rate = source.getframerate()
        samples = np.frombuffer(source.readframes(source.getnframes()), np.uint8)
    return (samples.astype(float) - 128.) / 128., rate


def encode(samples, rate):
    buffer = io.BytesIO()
    with wave.open(buffer, 'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(1)
        out.setframerate(rate)
        out.writeframes(np.clip(np.round(samples * 128. + 128.), 0, 255).astype(np.uint8).tobytes())
    return buffer.getvalue()


def rounds(stem):
    """Round times in seconds from the first round, both hands in order for the dual clip."""
    kicks = pilot.BURSTS[stem]['kicks']
    times = sorted(t for hand in kicks for t in hand) if isinstance(kicks[0], tuple) else sorted(kicks)
    return [t - times[0] for t in times]


def onset(shot):
    return int(np.argmax(np.abs(shot) >= ONSET * np.abs(shot).max()))


def burst(shot, rate, times, seed):
    """The shot laid at each round time; the first round's onset stays where it is in the single shot."""
    rng = np.random.default_rng(seed)
    start = onset(shot)
    # Room for the longest voice: a round pitched down by PITCH lasts len / (1 - PITCH) samples.
    length = start + int(round(times[-1] * rate)) + int(len(shot) / (1 - PITCH)) + 2
    mix = np.zeros(length)
    for index, time in enumerate(times):
        ratio = 1. if index == 0 else 1. + rng.uniform(-PITCH, PITCH)
        gain = 1. if index == 0 else 1. - rng.uniform(0., LEVEL)
        # Resample around the onset so every round's transient lands on its round time.
        positions = np.arange(int((len(shot) - 1) / ratio)) * ratio
        voice = np.interp(positions, np.arange(len(shot)), shot) * gain
        voice_start = start - int(round(start / ratio))
        if index + 1 < len(times):
            cut = int(round(start / ratio + (times[index + 1] - time - LEAD) * rate))
            fade = int(round(FADE * rate))
            envelope = np.ones(len(voice))
            envelope[cut:cut + fade] = .5 + .5 * np.cos(np.linspace(0., np.pi, len(envelope[cut:cut + fade])))
            envelope[cut + fade:] = 0.
            voice = voice * envelope
        offset = voice_start + int(round(time * rate))
        mix[offset:offset + len(voice)] += voice
    last = np.flatnonzero(np.abs(mix) >= 1. / 256.)
    if not len(last):
        raise ValueError('the single shot is silent')
    peak = np.abs(shot).max()
    return np.clip(mix[:last[-1] + 1], -peak, peak)


def build():
    built = {}
    for name, (base, stem) in SOUNDS.items():
        shot, rate = read(PACK / f'{base}.wav')
        seed = int.from_bytes(hashlib.sha256(name.encode()).digest()[:4], 'little')
        try:
            built[name] = encode(burst(shot, rate, rounds(stem), seed), rate)
        except ValueError as error:
            raise ValueError(f'{name} from {base}.wav: {error}') from None
    return built


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true', help='compare with the shipped WAVs instead of writing')
    args = parser.parse_args(argv)
    built = build()
    # Burst WAVs in the pack that SOUNDS no longer names would still ship.
    stale = sorted(path.stem for pattern in ('fire_*_b3.wav', 'fire_*_b10.wav', 'fire_*_d3.wav')
                   for path in PACK.glob(pattern) if path.stem not in built)
    if stale and not args.check:
        print('not built by this script, remove from srn_sound: ' + ', '.join(stale))
        return 1
    for name, data in built.items():
        path = PACK / f'{name}.wav'
        if args.check:
            if not path.exists() or path.read_bytes() != data:
                stale.append(name)
            continue
        path.write_bytes(data)
        with wave.open(io.BytesIO(data)) as written:
            seconds = written.getnframes() / written.getframerate()
        print(f'{name}.wav  {seconds:.2f} s  {hashlib.sha256(data).hexdigest()}')
    if stale:
        print('stale, missing or unlisted: ' + ', '.join(stale))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
