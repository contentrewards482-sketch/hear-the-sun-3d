#!/usr/bin/env python3
"""
Creates the 49.5-second soundtrack for the Blender 3D remake of
"The Horse Who Would Be Consul": bundled Brian narration on the original
timeline plus a synthesised comedic Roman score, horse neighs/snorts and
hoof foley. Requires numpy and ffmpeg; writes blender/soundtrack.wav.
"""

import os
import subprocess
import wave

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
SR = 48000
DURATION = 49.5
N = int(SR * DURATION)
OUT = os.path.join(ROOT, "soundtrack.wav")

CUE_STARTS = [0.15, 5.58, 7.55, 13.95, 19.95, 26.85, 30.35, 36.85, 45.25]

SCENES = [0.0, 7.4, 13.8, 19.75, 26.65, 30.15, 36.65, 49.5]


def decode_mp3(path):
    raw = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    )
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def trim(x):
    thresh = 0.004
    nz = np.where(np.abs(x) > thresh)[0]
    if len(nz) == 0:
        return x
    first = max(0, nz[0] - int(0.035 * SR))
    last = min(len(x) - 1, nz[-1] + int(0.035 * SR))
    return x[first:last + 1]


def add(buf, start, x, gain=1.0):
    i0 = int(start * SR)
    if i0 >= len(buf):
        return
    i1 = min(len(buf), i0 + len(x))
    buf[i0:i1] += x[: i1 - i0] * gain


def env_adsr(n, a=0.01, d=0.1, s=0.7, r=0.2):
    a_n = max(1, int(a * SR))
    d_n = max(1, int(d * SR))
    r_n = max(1, int(r * SR))
    if a_n + d_n + r_n > n:
        scale = n / float(a_n + d_n + r_n)
        a_n, d_n, r_n = max(1, int(a_n * scale)), max(1, int(d_n * scale)), max(1, int(r_n * scale))
    s_n = max(0, n - a_n - d_n - r_n)
    e = np.concatenate([
        np.linspace(0, 1, a_n, endpoint=False),
        np.linspace(1, s, d_n, endpoint=False),
        np.full(s_n, s),
        np.linspace(s, 0, r_n),
    ])
    return e[:n] if len(e) >= n else np.pad(e, (0, n - len(e)))


def tone(freq, dur, kind="sine", vol=0.1, attack=0.01, release=0.2, vibrato=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    phase = 2 * np.pi * freq * t
    if vibrato:
        phase += vibrato * np.sin(2 * np.pi * 5.5 * t)
    if kind == "saw":
        wave_ = 2 * ((freq * t) % 1) - 1
    elif kind == "tri":
        wave_ = 2 * np.abs(2 * ((phase / (2 * np.pi)) % 1) - 1) - 1
    else:
        wave_ = np.sin(phase)
    return wave_ * env_adsr(n, attack, 0.05, 0.75, release) * vol


def brass_stab(freq, dur=0.7, vol=0.11):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = (2 * ((freq * t) % 1) - 1) * 0.6 + np.sin(2 * np.pi * freq * t) * 0.5 + np.sin(2 * np.pi * freq * 1.5 * t) * 0.2
    return x * env_adsr(n, 0.05, 0.12, 0.65, 0.35) * vol


def hit(freq=58, vol=0.28, dur=0.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    sweep = np.exp(-t * 7.0)
    x = np.sin(2 * np.pi * (freq + (freq * 0.5) * sweep) * t) * np.exp(-t * 6) * 1.0
    noise = np.random.default_rng(int(freq * 100)).standard_normal(n) * np.exp(-t * 26) * 0.25
    return (x + noise) * vol


def cymbal(vol=0.08, dur=1.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = np.random.default_rng(7).standard_normal(n)
    noise = np.diff(noise, prepend=0)  # high-pass-ish
    return noise * np.exp(-t * 3.4) * vol


def pluck(freq, dur=0.35, vol=0.06):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 2 * t)) * np.exp(-t * 7.5) * vol


def pad_chord(freqs, dur, vol=0.045):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for i, f in enumerate(freqs):
        x += np.sin(2 * np.pi * f * t + i) + 0.25 * np.sin(2 * np.pi * f * 2 * t + i * 0.5)
    x /= max(1, len(freqs))
    return x * env_adsr(n, min(0.9, dur * 0.3), 0.2, 0.75, min(1.0, dur * 0.3)) * vol


def noise_sweep(dur, vol=0.05, low=False):
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = np.random.default_rng(13).standard_normal(n)
    smooth = np.convolve(noise, np.ones(18) / 18, mode="same") if low else np.convolve(noise, np.ones(4) / 4, mode="same")
    return smooth * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2 * vol


def neigh(dur=0.85, vol=0.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 760 + 520 * np.exp(-((t - 0.14) ** 2) / 0.006) - 300 * np.clip((t - 0.3) / 0.5, 0, 1)
    f *= 1 + 0.06 * np.sin(2 * np.pi * 24 * t) * np.exp(-t * 1.5)
    ph = np.cumsum(2 * np.pi * f / SR)
    x = 2 * ((ph / (2 * np.pi)) % 1) - 1
    x = x - np.convolve(x, np.ones(30) / 30, mode="same") * 0.6
    e = env_adsr(n, 0.04, 0.06, 0.8, 0.25)
    flutter = 0.62 + 0.38 * np.sin(2 * np.pi * (24 - 10 * t) * t)
    return x * e * flutter * vol


def snort(vol=0.14):
    n = int(0.28 * SR)
    t = np.arange(n) / SR
    nz = np.random.default_rng(21).standard_normal(n)
    nz = np.convolve(nz, np.ones(28) / 28, mode="same")
    return nz * np.exp(-((t - 0.07) ** 2) / 0.003) * vol


def hoof(vol=0.16):
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 150 * t) * np.exp(-t * 32) + np.random.default_rng(3).standard_normal(n) * np.exp(-t * 46) * 0.25) * vol


def main():
    rng_seed = 1
    voice = np.zeros(N)
    for i, start in enumerate(CUE_STARTS):
        path = os.path.join(REPO, "vendor", "narration", "incitatus", "cue-%02d.mp3" % (i + 1))
        if not os.path.exists(path):
            print("Missing narration clip:", path)
            continue
        clip = trim(decode_mp3(path))
        add(voice, start, clip, 1.0)
        print("cue %d @ %.2fs, %.2fs" % (i + 1, start, len(clip) / SR))
    peak = np.max(np.abs(voice)) or 1.0
    voice = voice / peak * 0.86

    music = np.zeros(N)
    sfx = np.zeros(N)

    # --- score: dark Senate pads, sunny stable plucks, imperial finale
    add(music, 0.15, pad_chord([73.42, 110.0, 146.83], 5.6, 0.07))
    add(music, 0.5, brass_stab(146.83, 0.5, 0.1))
    add(music, 1.15, brass_stab(174.61, 0.45, 0.09))
    add(music, 5.4, hit(54, 0.32))
    add(sfx, 5.42, cymbal(0.08, 1.4))
    add(sfx, 5.42, noise_sweep(0.55, 0.1, low=True))

    # courtyard
    add(music, 7.5, pad_chord([174.61, 220.0, 261.63, 349.23], 2.2, 0.085))
    add(sfx, 7.42, hit(60, 0.28))
    add(sfx, 7.5, cymbal(0.06, 1.2))
    for i, f in enumerate([174.61, 220.0, 261.63, 349.23, 440.0, 523.25]):
        add(music, 7.85 + i * 0.34, pluck(f, 0.35, 0.075))
    add(sfx, 8.7, snort(0.1))
    add(sfx, 11.8, snort(0.08))

    # palace stable
    add(music, 13.95, pad_chord([146.83, 220.0, 293.66], 4.6, 0.06))
    for i, f in enumerate([293.66, 220.0, 246.94, 293.66, 329.63, 246.94, 220.0, 293.66, 329.63, 440.0]):
        add(music, 14.3 + i * 0.45, pluck(f * 0.5, 0.4, 0.08))
    add(sfx, 14.95, snort(0.08))
    add(sfx, 18.2, snort(0.08))

    # royal treatment fast cuts
    cut2, cut3 = 21.25, 23.35
    add(sfx, 19.78, hit(64, 0.28))
    add(sfx, 19.8, cymbal(0.05, 0.6))
    add(music, 19.95, pad_chord([146.83, 185.0, 220.0], 1.15, 0.07))
    for i, f in enumerate([523.25, 659.25, 783.99, 1046.5, 1318.51]):
        add(music, 20.05 + i * 0.09, pluck(f, 0.3, 0.06))
    add(sfx, 21.15, noise_sweep(0.16, 0.06, low=True))
    add(sfx, cut2, hit(68, 0.28))
    add(sfx, cut2 + 0.02, cymbal(0.05, 0.7))
    add(music, cut2 + 0.02, pad_chord([174.61, 220.0, 261.63, 329.63], 1.85, 0.075))
    for i, f in enumerate([880.0, 1108.73, 1318.51]):
        add(music, cut2 + 0.22 + i * 0.13, pluck(f, 0.5, 0.065))
    add(sfx, cut3, hit(62, 0.3))
    add(sfx, cut3 + 0.02, cymbal(0.06, 1.0))
    add(music, cut3 + 0.04, pad_chord([174.61, 220.0, 261.63, 349.23], 2.4, 0.075))
    add(sfx, 25.62, hit(86, 0.2))
    add(sfx, 25.88, cymbal(0.05, 0.7))

    # senators react
    add(sfx, 26.7, noise_sweep(0.22, 0.12, low=True))
    add(sfx, 28.85, hit(80, 0.16))
    add(sfx, 29.1, tone(174.61, 0.22, "tri", 0.09))
    add(sfx, 29.34, tone(155.56, 0.24, "tri", 0.085))
    add(sfx, 29.6, tone(130.81, 0.5, "tri", 0.08))

    # imagined Senate session + neigh
    add(music, 30.25, pad_chord([73.42, 110.0, 146.83], 3.8, 0.065))
    for i, f in enumerate([110.0, 146.83, 110.0, 164.81, 110.0, 146.83, 123.47, 164.81, 110.0]):
        add(music, 30.5 + i * 0.39, pluck(f, 0.4, 0.085))
    add(sfx, 31.6, snort(0.08))
    add(sfx, 33.4, noise_sweep(0.85, 0.075))
    neigh_t = 34.26
    add(sfx, neigh_t, neigh(0.9, 0.42))
    add(sfx, neigh_t + 0.02, hit(56, 0.34))
    add(sfx, neigh_t + 0.04, cymbal(0.075, 1.25))
    add(sfx, neigh_t + 0.18, noise_sweep(0.5, 0.065))
    for i in range(6):
        add(sfx, neigh_t + 0.55 + i * 0.17, hoof(0.11))
    add(sfx, neigh_t + 1.35, snort(0.075))

    # history parchment
    add(music, 36.85, pad_chord([73.42, 110.0, 146.83, 174.61], 7.4, 0.07))
    add(music, 37.2, tone(146.83, 0.8, "tri", 0.075))
    add(music, 38.1, tone(174.61, 0.7, "tri", 0.065))
    for t in (38.2, 40.0, 41.8):
        add(sfx, t, hit(60, 0.14))
    add(music, 40.0, pad_chord([87.31, 130.81, 174.61], 2.6, 0.06))
    add(sfx, 43.85, noise_sweep(0.85, 0.075))

    # finale — D-major imperial fanfare
    title_t, tag_t = 44.95, 46.6
    add(sfx, title_t, hit(55, 0.36))
    add(sfx, title_t, cymbal(0.085, 1.7))
    for i, f in enumerate([146.83, 185.0, 220.0, 293.66]):
        add(music, title_t + 0.02, brass_stab(f, 1.7, 0.15))
    add(music, title_t + 0.1, pad_chord([146.83, 185.0, 220.0, 293.66, 369.99], 2.5, 0.085))
    for i, f in enumerate([587.33, 659.25, 739.99, 880.0, 987.77, 1174.66]):
        add(music, title_t + 0.35 + i * 0.05, pluck(f, 0.45, 0.065))
    add(sfx, tag_t, hit(57, 0.34))
    add(sfx, tag_t + 0.15, hit(82, 0.2))
    add(sfx, tag_t, cymbal(0.08, 1.8))
    for f in (130.81, 196.0, 261.63, 392.0):
        add(music, tag_t + 0.02, brass_stab(f, 1.15, 0.14))
    add(music, tag_t + 0.55, pad_chord([65.41, 130.81, 196.0, 261.63], 1.5, 0.06))

    # gentle duck under narration: apply simple envelope
    env = np.ones(N)
    win = int(0.25 * SR)
    for start in CUE_STARTS:
        a = max(0, int((start + 0.25) * SR))
        b = min(N, int((start + 3.6) * SR))
        env[a:b] = 0.78
    for i in range(1, len(env)):
        env[i] = env[i] * 0.985 + env[i - 1] * 0.015
    mix = voice + (music + sfx) * env * 0.72
    mix = np.tanh(mix * 1.15) * 0.92

    left = mix
    right = np.roll(mix, int(0.006 * SR)) * 0.985 + mix * 0.015
    stereo = np.stack([left, right], axis=1)
    pcm = np.clip(stereo, -1.0, 1.0)
    pcm = (pcm * 32767.0).astype(np.int16)
    with wave.open(OUT, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print("Wrote", OUT, "%.1fs" % (len(pcm) / SR))


if __name__ == "__main__":
    main()
