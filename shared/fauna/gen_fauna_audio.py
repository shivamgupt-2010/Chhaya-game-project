#!/usr/bin/env python3
"""CHHAYA — Cross-Kingdom Spatial Fauna Audio Synthesizer (44.1 kHz, 16-bit WAV, 0 clipping).

Generates clean procedural bird calls, animal barks/cries, wing whooshes, fish splashes,
and seamless ambient loops for ALL 4 kingdoms (Dharagarh, Jalmandal, Agnikund, Vayushikhar).
"""
import math
import os
import struct
import wave
import numpy as np

SR = 44100
OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "audio"))
os.makedirs(OUT, exist_ok=True)


def save_wav(name: str, sig: np.ndarray, norm=0.82):
    peak = float(np.max(np.abs(sig)))
    if peak > 1e-6:
        sig = sig / peak * norm
    pcm = np.clip(sig * 32767.0, -32768, 32767).astype(np.int16)
    p = os.path.join(OUT, name)
    with wave.open(p, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"AUDIO OK: {name:34s} ({len(pcm)/SR:.2f}s, {os.path.getsize(p)/1024:.1f} KB)")


def env_ad(n, a_frac=0.08, d_frac=0.8):
    t = np.linspace(0, 1, n)
    a = np.clip(t / max(a_frac, 1e-4), 0, 1)
    d = np.clip((1 - t) / max(d_frac, 1e-4), 0, 1) ** 1.5
    return a * d


def fm_chirp(dur, f0, f1, mod_f=12.0, mod_a=45.0):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = f0 + (f1 - f0) * (t / dur) + mod_a * np.sin(2 * np.pi * mod_f * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + 0.25 * np.sin(2 * ph)) * env_ad(len(t), 0.10, 0.72)


def bandpass_noise(n, f_lo, f_hi, seed=1):
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 1, n)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    mask = np.clip((freqs - f_lo) / 80.0, 0, 1) * np.clip((f_hi - freqs) / 200.0, 0, 1)
    return np.fft.irfft(spec * mask, n)


def main():
    # 1. Golden Eagle / Lammergeier piercing cry
    eagle = np.concatenate([fm_chirp(0.95, 2900, 1850, 9.0, 80.0), np.zeros(int(SR * 0.15)), fm_chirp(0.65, 2600, 1700, 11.0, 65.0)])
    save_wav("call_eagle_cry.wav", eagle)

    # 2. Mountain Crow / Ember Raven double caw
    caw1 = bandpass_noise(int(SR * 0.34), 650, 2100, 3) * (0.5 + 0.5 * np.sin(2 * np.pi * 48 * np.linspace(0, 0.34, int(SR * 0.34)))) * env_ad(int(SR * 0.34), 0.15, 0.65)
    caw2 = bandpass_noise(int(SR * 0.30), 620, 1950, 4) * (0.5 + 0.5 * np.sin(2 * np.pi * 44 * np.linspace(0, 0.30, int(SR * 0.30)))) * env_ad(int(SR * 0.30), 0.15, 0.65)
    save_wav("call_crow_caw.wav", np.concatenate([caw1, np.zeros(int(SR * 0.18)), caw2]))

    # 3. Himalayan Monal vivid whistle-trill
    monal = np.concatenate([fm_chirp(0.42, 1650, 2750, 22, 110), np.zeros(int(SR * 0.08)), fm_chirp(0.55, 2400, 1900, 28, 160)])
    save_wav("call_monal_whistle.wav", monal)

    # 4. Painted Crane resonant trumpet
    t = np.linspace(0, 1.1, int(SR * 1.1), endpoint=False)
    crane = (np.sin(2 * np.pi * 620 * t) + 0.55 * np.sin(2 * np.pi * 1240 * t) + 0.25 * np.sin(2 * np.pi * 1860 * t)) * (0.7 + 0.3 * np.sin(2 * np.pi * 18 * t)) * env_ad(len(t), 0.08, 0.78)
    save_wav("call_crane_trumpet.wav", crane)

    # 5. Kingfisher sharp chatter
    parts = []
    for k in range(5):
        parts.append(fm_chirp(0.11, 3400 - k * 140, 2750 - k * 120, 16, 60))
        parts.append(np.zeros(int(SR * 0.06)))
    save_wav("call_kingfisher.wav", np.concatenate(parts))

    # 6. Barking Deer alert bark
    t = np.linspace(0, 0.28, int(SR * 0.28), endpoint=False)
    bark = (np.sin(2 * np.pi * (380 - 140 * t / 0.28) * t) + 0.4 * bandpass_noise(len(t), 300, 1400, 9)) * env_ad(len(t), 0.06, 0.78)
    save_wav("call_deer_bark.wav", bark)

    # 7. Yak deep grunt
    t = np.linspace(0, 0.65, int(SR * 0.65), endpoint=False)
    yak = (np.sin(2 * np.pi * 108 * t) + 0.5 * np.sin(2 * np.pi * 216 * t) + 0.35 * bandpass_noise(len(t), 90, 420, 12)) * env_ad(len(t), 0.14, 0.65)
    save_wav("call_yak_grunt.wav", yak)

    # 8. Distant Snow Leopard / Wolf night howl
    t = np.linspace(0, 2.2, int(SR * 2.2), endpoint=False)
    f = 280 + 180 * np.sin(np.pi * t / 2.2) ** 0.7
    howl = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(len(t), 0.25, 0.55)
    save_wav("call_mountain_howl.wav", howl, norm=0.65)

    # 9. Wing-flap startled whoosh
    w_len = int(SR * 0.16)
    flaps = []
    for _ in range(4):
        flaps.append(bandpass_noise(w_len, 220, 1600, 21) * env_ad(w_len, 0.18, 0.75))
        flaps.append(np.zeros(int(SR * 0.05)))
    save_wav("sfx_wing_whoosh.wav", np.concatenate(flaps), norm=0.72)

    # 10. Fish / turtle water plop
    t = np.linspace(0, 0.22, int(SR * 0.22), endpoint=False)
    plop = np.sin(2 * np.pi * (420 + 680 * (t / 0.22)) * t) * env_ad(len(t), 0.08, 0.85) + 0.25 * bandpass_noise(len(t), 500, 3200, 33) * env_ad(len(t), 0.05, 0.72)
    save_wav("sfx_water_plop.wav", plop, norm=0.68)

    # 11. Seamless 6s Day Songbirds Loop (all temperate kingdoms!)
    rng = np.random.default_rng(77)
    day = np.zeros(SR * 6, dtype=np.float64)
    for _ in range(14):
        st = int(rng.uniform(0.1, 5.1) * SR)
        f0 = float(rng.uniform(1900, 4200))
        ch = fm_chirp(float(rng.uniform(0.14, 0.34)), f0, f0 * float(rng.uniform(0.75, 1.32)), 18, 95) * float(rng.uniform(0.35, 0.85))
        day[st:min(len(day), st + len(ch))] += ch[:len(day) - st]
    save_wav("amb_birds_day_loop.wav", day, norm=0.58)

    # 12. Seamless 6s Dusk Crickets & Monsoon Frogs Loop (all kingdoms!)
    t6 = np.linspace(0, 6.0, SR * 6, endpoint=False)
    crickets = np.sin(2 * np.pi * 4320 * t6) * (np.maximum(0.0, np.sin(2 * np.pi * 3.5 * t6)) ** 4) * (0.6 + 0.4 * np.sin(2 * np.pi * 1.0 * t6))
    frogs = np.zeros_like(t6)
    for _ in range(7):
        st = int(rng.uniform(0.2, 5.2) * SR)
        fn = int(SR * 0.26)
        tt = np.linspace(0, 0.26, fn, endpoint=False)
        fr = (np.sin(2 * np.pi * float(rng.uniform(180, 290)) * tt) * (0.5 + 0.5 * np.sin(2 * np.pi * 24 * tt))) * env_ad(fn, 0.12, 0.72)
        frogs[st:min(len(frogs), st + fn)] += fr[:len(frogs) - st] * 0.75
    save_wav("amb_frogs_crickets_night.wav", crickets * 0.35 + frogs * 0.65, norm=0.60)
    print("=== ALL 12 FAUNA AUDIO FILES READY ===")


if __name__ == "__main__":
    main()
