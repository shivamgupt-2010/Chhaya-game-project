#!/usr/bin/env python3
"""Generate 6 seamless, non-clipping 16-bit 44.1kHz WAV soundscapes for Dharagarh V2.

Zero paid assets, zero copyrighted samples — 100% project-owned procedural synthesis:
  - amb_temperate_forest.wav   (gentle wind + broadleaf canopy rustle + distant birdsong)
  - amb_river_gorge.wav        (flowing river rush + low stone rumble)
  - amb_waterfall_eternal.wav  (deep 153m waterfall roar + misty high spray)
  - amb_rain_gentle.wav        (cool temperate rain bed + soft droplet plinks)
  - amb_interior_reverb.wav    (stone temple/cave resonant hum + random water drips)
  - sfx_brazier_fire.wav       (warm crackle loop for torches/Yajna altar)
"""
import os
import wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100


def seamless_loop(sig, xfade_s=1.0):
    xf = int(xfade_s * SR)
    out = sig.copy()
    fade = np.linspace(0.0, 1.0, xf, dtype=np.float32)
    head = out[:xf]
    tail = out[-xf:]
    out[:xf] = head * fade + tail * (1.0 - fade)
    out = out[:-xf]
    peak = float(np.max(np.abs(out))) + 1e-6
    return out / peak


def bp_noise(n, lo, hi, rng):
    w = rng.standard_normal(n).astype(np.float32)
    sos = butter(3, [lo / (SR * 0.5), hi / (SR * 0.5)], btype="band", output="sos")
    return sosfilt(sos, w).astype(np.float32)


def lp_noise(n, hi, rng):
    w = rng.standard_normal(n).astype(np.float32)
    sos = butter(3, hi / (SR * 0.5), btype="low", output="sos")
    return sosfilt(sos, w).astype(np.float32)


def save_wav(path, sig, gain=0.65):
    x = np.clip(sig * gain, -0.99, 0.99)
    pcm = (x * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"WAV OK: {os.path.basename(path):28s} {len(pcm)/SR:4.1f}s ({os.path.getsize(path)/1024:.0f} KB)")


def main():
    out = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "assets", "v2", "audio"))
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(42)
    dur = 9.0  # 8.0 s after 1 s crossfade
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR

    # 1. Temperate forest wind + rustle + subtle distant birdsong
    lfo = 0.55 + 0.45 * np.sin(2 * np.pi * t / 4.0) * np.sin(2 * np.pi * t / 7.3 + 0.5)
    wind = lp_noise(n, 420, rng) * (0.65 + 0.35 * lfo)
    rustle = bp_noise(n, 900, 4200, rng) * (0.28 * lfo)
    forest = wind + rustle
    for bt in (1.2, 3.8, 5.9, 7.1):
        i0 = int(bt * SR)
        bl = int(0.18 * SR)
        if i0 + bl < n:
            tt = np.arange(bl, dtype=np.float32) / SR
            f0 = rng.uniform(2100, 3400)
            chirp = np.sin(2 * np.pi * (f0 * tt + 450 * tt * tt)) * np.sin(np.pi * tt / 0.18) ** 2
            forest[i0:i0 + bl] += chirp * 0.08
    save_wav(os.path.join(out, "amb_temperate_forest.wav"), seamless_loop(forest), 0.58)

    # 2. River gorge flow
    riv = lp_noise(n, 320, rng) * 0.62 + bp_noise(n, 450, 2600, rng) * 0.38
    mod = 0.84 + 0.16 * np.sin(2 * np.pi * t * 0.7)
    save_wav(os.path.join(out, "amb_river_gorge.wav"), seamless_loop(riv * mod), 0.62)

    # 3. Eternal Falls roar + misty spray
    roar = lp_noise(n, 180, rng) * 0.82 + bp_noise(n, 220, 1400, rng) * 0.48 + bp_noise(n, 2200, 6800, rng) * 0.22
    save_wav(os.path.join(out, "amb_waterfall_eternal.wav"), seamless_loop(roar), 0.72)

    # 4. Cool temperate rain + droplet plinks
    rain = bp_noise(n, 600, 7500, rng) * 0.55 + lp_noise(n, 380, rng) * 0.25
    for _ in range(140):
        i0 = int(rng.integers(0, n - 4000))
        dl = int(rng.uniform(0.015, 0.05) * SR)
        tt = np.arange(dl, dtype=np.float32) / SR
        f0 = rng.uniform(900, 2800)
        drop = np.sin(2 * np.pi * f0 * tt) * np.exp(-tt * 95.0)
        rain[i0:i0 + dl] += drop * rng.uniform(0.05, 0.18)
    save_wav(os.path.join(out, "amb_rain_gentle.wav"), seamless_loop(rain), 0.55)

    # 5. Interior stone resonance + occasional cave water drips
    hum = np.sin(2 * np.pi * 64.0 * t) * 0.18 + np.sin(2 * np.pi * 96.3 * t) * 0.10
    hum += lp_noise(n, 140, rng) * 0.55
    for dt in (0.9, 2.7, 4.6, 6.2, 7.6):
        i0 = int(dt * SR)
        dl = int(0.16 * SR)
        if i0 + dl < n:
            tt = np.arange(dl, dtype=np.float32) / SR
            f0 = rng.uniform(1100, 1750)
            drip = np.sin(2 * np.pi * (f0 + 480 * tt) * tt) * np.exp(-tt * 28.0)
            hum[i0:i0 + dl] += drip * 0.35
    save_wav(os.path.join(out, "amb_interior_reverb.wav"), seamless_loop(hum), 0.55)

    # 6. Brazier fire crackle
    fire = lp_noise(n, 260, rng) * 0.55 + bp_noise(n, 1200, 5200, rng) * 0.15
    for _ in range(95):
        i0 = int(rng.integers(0, n - 1200))
        cl = int(rng.uniform(0.004, 0.018) * SR)
        pop = rng.standard_normal(cl).astype(np.float32) * np.exp(-np.linspace(0, 5, cl))
        fire[i0:i0 + cl] += pop * rng.uniform(0.25, 0.85)
    save_wav(os.path.join(out, "sfx_brazier_fire.wav"), seamless_loop(fire), 0.52)


if __name__ == "__main__":
    main()
