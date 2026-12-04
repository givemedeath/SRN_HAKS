"""Build the burst shot sounds in `srn_sound` from the single-shot WAVs.

Each burst is the single shot repeated at the round times of its clip in `combat_clip_pilot.BURSTS`, so the sound and
the clip's kicks and muzzle flashes share one timing. The source shots stay near full scale for most of their first
200 ms, so rounds cut only at the next onset ran together and a burst sounded like one long shot (EA23 sitting r1,
2026-12-03). Every round but the last now keeps its first HOLD seconds, fades out over the rest of its share of the gap
to the next round and is silent for the last GAP of it, so each round is heard on its own (`--envelope` checks it).
Only the last keeps its full echo. Each round after the first gets a small fixed pitch and level change, so the burst
doesn't sound like one sample looped.
The mix is clipped at the single shot's peak and written in its format (22,050 Hz, 8-bit, mono).

    python tools/itemkit/burst_sounds.py            # writes the WAVs into srn_sound
    python tools/itemkit/burst_sounds.py --check    # fails if a shipped WAV differs from a rebuild
    python tools/itemkit/burst_sounds.py --envelope # fails if a shipped burst's rounds run together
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
          'fire_supp_b3': ('fire_sup_pst_smg', 'fire_pstb'), 'fire_hvp_b10': ('fire_hvy_pistol', 'fire_pstt'),
          'fire_ltp_d3': ('fire_lt_pistol', 'fire_dpstb'), 'fire_hvp_d3': ('fire_hvy_pistol', 'fire_dpstb'),
          'fire_supp_d3': ('fire_sup_pst_smg', 'fire_dpstb'),
          'fire_smg_b3': ('fire_smg', 'fire_smgb'), 'fire_smg_b10': ('fire_smg', 'fire_smgt'),
          'fire_sups_b3': ('fire_sup_pst_smg', 'fire_smgb'), 'fire_sups_b10': ('fire_sup_pst_smg', 'fire_smgt')}
# A cut round holds full level for HOLD seconds after its onset (or through the shot's peak, if later), then fades
# with a raised cosine to silence GAP of the burst's closest round spacing before the next onset (60 ms apart: 12 ms
# held, 27 ms fade, 21 ms silent).
HOLD, GAP = .012, .35
PITCH, LEVEL = .03, .1  # largest per-round pitch ratio and level changes, either way; LEVEL only turns rounds down
ONSET = .25  # a shot starts at its first sample this far up to its peak
# Envelope check: RMS over WINDOW seconds; a round is heard when the level reaches HIGH of the burst's peak, and a
# separate round needs the level to fall at least DIP below the rounds' peaks between them, and to start REFRACTORY
# seconds or more after the last. The source shots dip briefly about 20 ms after their crack, which is one shot, not
# two; the closest rounds are 60 ms apart.
REFRACTORY = .03
WINDOW, HIGH, DIP = .004, .5, .4
HOP = .001  # envelope step, seconds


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


def held(shot, rate):
    """Seconds a cut round keeps full level after its onset: HOLD, or through the shot's own peak if that is later
    (the suppressed shots peak about 27 ms after their onset)."""
    return max(HOLD, (int(np.argmax(np.abs(shot))) - onset(shot)) / rate + .002)


def burst(shot, rate, times, seed):
    """The shot laid at each round time; the first round's onset stays where it is in the single shot."""
    rng = np.random.default_rng(seed)
    start = onset(shot)
    # Room for the longest voice: a round pitched down by PITCH lasts len / (1 - PITCH) samples.
    length = start + int(round(times[-1] * rate)) + int(len(shot) / (1 - PITCH)) + 2
    mix = np.zeros(length)
    # Every cut round lasts as long as in the burst's closest pair, so a longer gap (between the dual guns) doesn't let
    # a round's own body swell up again before it fades.
    shortest = min((b - a for a, b in zip(times, times[1:])), default=0.)
    hold = held(shot, rate)
    for index, time in enumerate(times):
        ratio = 1. if index == 0 else 1. + rng.uniform(-PITCH, PITCH)
        gain = 1. if index == 0 else 1. - rng.uniform(0., LEVEL)
        # Resample around the onset so every round's transient lands on its round time.
        positions = np.arange(int((len(shot) - 1) / ratio)) * ratio
        voice = np.interp(positions, np.arange(len(shot)), shot) * gain
        voice_start = start - int(round(start / ratio))
        if index + 1 < len(times):
            spacing = shortest
            cut = int(round(start / ratio + hold / ratio * rate))
            fade = int(round((spacing * (1. - GAP) - hold / ratio) * rate))
            if fade < 1:
                raise ValueError(f'rounds {spacing * 1000:.0f} ms apart leave no room to fade after a '
                                 f'{hold * 1000:.0f} ms hold')
            gain_curve = np.ones(len(voice))
            gain_curve[cut:cut + fade] = .5 + .5 * np.cos(np.linspace(0., np.pi, len(gain_curve[cut:cut + fade])))
            gain_curve[cut + fade:] = 0.
            voice = voice * gain_curve
        offset = voice_start + int(round(time * rate))
        mix[offset:offset + len(voice)] += voice
    last = np.flatnonzero(np.abs(mix) >= 1. / 256.)
    if not len(last):
        raise ValueError('the single shot is silent')
    peak = np.abs(shot).max()
    return np.clip(mix[:last[-1] + 1], -peak, peak)


def envelope(samples, rate, window=WINDOW, hop=HOP):
    """RMS level over `window` seconds every `hop` seconds, scaled to its own peak."""
    size, step = max(1, int(round(window * rate))), max(1, int(round(hop * rate)))
    samples = np.pad(samples, (0, max(0, size - len(samples))))
    power = np.concatenate([[0.], np.cumsum(samples ** 2)])
    starts = np.arange(0, max(1, len(samples) - size + 1), step)
    level = np.sqrt((power[starts + size] - power[starts]) / size)
    return level / level.max() if level.max() else level


def separation(samples, rate, until=None, dip=DIP, high=HIGH, refractory=REFRACTORY, hop=HOP):
    """Rounds heard in a burst: an onset is the level reaching `high` of the burst's peak, and the next onset counts
    only after the level has fallen `dip` below that round's peak. Only onsets before `until` seconds count. Returns
    the onsets (s), each round's peak and the depth of each dip between consecutive rounds, as a fraction below the
    lower of their peaks."""
    level = envelope(samples, rate, hop=hop)
    level = level[:int(round(until / hop))] if until is not None else level
    onsets, peaks, armed = [], [], True
    for index, value in enumerate(level):
        if armed and value >= high:
            armed = False
            if not onsets or (index - onsets[-1]) * hop >= refractory:
                onsets.append(index)
                peaks.append(value)
                continue
        if not armed:
            # A rise inside the refractory time is part of the same round.
            peaks[-1] = max(peaks[-1], value)
            armed = value <= (1. - dip) * peaks[-1]
    depths = [1. - level[a:b].min() / min(peaks[k], peaks[k + 1])
              for k, (a, b) in enumerate(zip(onsets, onsets[1:]))]
    return {'onsets': [round(i * hop, 3) for i in onsets], 'peaks': [round(float(v), 3) for v in peaks],
            'depths': [round(float(v), 3) for v in depths]}


def envelope_report(names=None, folder=PACK):
    """{resref: separation plus 'rounds' expected and 'ok'} for each shipped burst WAV.

    Onsets are counted up to REFRACTORY after the last round's onset in the clip, or up to its hold if that is longer
    (a slow-rising shot). What follows is the last round's body and echo, the single shot unchanged, which swells and
    fades on its own."""
    report = {}
    for name in names or SOUNDS:
        base, stem = SOUNDS[name]
        samples, rate = read(Path(folder) / f'{name}.wav')
        shot, _ = read(PACK / f'{base}.wav')
        times = rounds(stem)
        until = onset(shot) / rate + times[-1] + max(REFRACTORY, held(shot, rate))
        found = separation(samples, rate, until)
        expected = len(times)
        found['rounds'] = expected
        found['ok'] = len(found['onsets']) == expected and all(d >= DIP for d in found['depths'])
        report[name] = found
    return report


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
    parser.add_argument('--envelope', action='store_true',
                        help='check that each shipped burst WAV has one distinct onset per round, with dips between')
    parser.add_argument('--sounds', default=str(PACK), help='folder of burst WAVs for --envelope (default srn_sound)')
    args = parser.parse_args(argv)
    separated = True
    if args.envelope:
        report = envelope_report(folder=args.sounds)
        for name, found in report.items():
            print(f"{'OK ' if found['ok'] else 'RED'} {name:14} {len(found['onsets']):2} of {found['rounds']:2} onsets"
                  f"  shallowest dip {min(found['depths'], default=1.):.0%}  at {found['onsets']}")
        separated = all(f['ok'] for f in report.values())
        print('GREEN' if separated else 'RED')
        if not args.check:
            return 0 if separated else 1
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
    return 0 if separated else 1


if __name__ == '__main__':
    sys.exit(main())
