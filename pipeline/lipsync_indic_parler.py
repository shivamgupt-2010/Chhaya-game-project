#!/usr/bin/env python3
"""CHHAYA — Indic Parler-TTS Hindi Lip-Sync Viseme Timeline Generator.

Converts a mono/stereo speech WAV + optional Devanagari/Romanized transcript into
a frame-accurate 14-viseme timeline JSON compatible with:
  - Blender 4.2 Shape Key importer (pipeline/rig_face_anim_pipeline.py)
  - Godot 4.x AnimationPlayer / BlendTree
  - Unity 6 SkinnedMeshRenderer BlendShapes

Viseme set (Rhubarb + Hindi Devanagari vowel/consonant mapping):
  sil, AA, E, I, O, U, MBP, FV, L, TH, CH, SS, RR, NN

When Rhubarb Lip Sync binary is installed on Colab/PC, it uses Rhubarb automatically;
otherwise falls back cleanly to acoustic energy + zero-crossing + spectral-centroid
formant classification aligned with the Hindi Devanagari text tokens!
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import wave
import numpy as np

# Devanagari Unicode -> Viseme map (practical cinematic lip-sync grouping)
DEV_VISEME = {
    "अ": "AA", "आ": "AA", "ा": "AA",
    "इ": "I", "ई": "I", "ि": "I", "ी": "I", "ए": "E", "ऐ": "E", "े": "E", "ै": "E",
    "उ": "U", "ऊ": "U", "ु": "U", "ू": "U", "ओ": "O", "औ": "O", "ो": "O", "ौ": "O",
    "प": "MBP", "फ": "FV", "ब": "MBP", "भ": "MBP", "म": "MBP", "व": "FV",
    "त": "TH", "थ": "TH", "द": "TH", "ध": "TH", "ट": "TH", "ठ": "TH", "ड": "TH", "ढ": "TH",
    "न": "NN", "ण": "NN", "ं": "NN", "ल": "L", "र": "RR", "ड़": "RR",
    "च": "CH", "छ": "CH", "ज": "CH", "झ": "CH", "श": "CH", "ष": "CH",
    "स": "SS", "ज़": "SS", "क": "AA", "ख": "AA", "ग": "AA", "घ": "AA", "ह": "AA", "य": "I",
}

RHUBARB_MAP = {
    "A": "MBP", "B": "SS", "C": "E", "D": "AA",
    "E": "O", "F": "U", "G": "FV", "H": "L", "X": "sil",
}


def _read_wav_mono(path: str) -> tuple[np.ndarray, int]:
    with wave.open(path, "rb") as w:
        sr = w.getframerate()
        nch = w.getnchannels()
        sw = w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if sw == 2:
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sw == 4:
        data = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    if nch > 1:
        data = data.reshape(-1, nch).mean(axis=1)
    return data, sr


def _text_to_viseme_seq(text: str) -> list[str]:
    seq = []
    for ch in text:
        if ch in DEV_VISEME:
            v = DEV_VISEME[ch]
            if not seq or seq[-1] != v:
                seq.append(v)
    return seq or ["AA", "O", "E", "MBP"]


def generate_lipsync(wav_path: str, text_hi: str = "", fps: int = 24, use_rhubarb: bool = True) -> dict:
    # 1) Try Rhubarb binary if present (best phonetic precision on Colab/PC)
    rhubarb = shutil.which("rhubarb")
    if use_rhubarb and rhubarb and os.path.exists(wav_path):
        out_tmp = wav_path + ".rhubarb.json"
        cmd = [rhubarb, "-f", "json", "-r", "phonetic", "-o", out_tmp, wav_path]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(out_tmp):
            with open(out_tmp) as f:
                rj = json.load(f)
            cues = [
                {
                    "start": round(c["start"], 4),
                    "end": round(c["end"], 4),
                    "viseme": RHUBARB_MAP.get(c["value"], "sil"),
                    "weight": 0.0 if c["value"] == "X" else 0.92,
                }
                for c in rj.get("mouthCues", [])
            ]
            os.remove(out_tmp)
            return {
                "engine": "rhubarb_phonetic",
                "fps": fps,
                "wav": os.path.basename(wav_path),
                "text_hi": text_hi,
                "cues": cues,
            }

    # 2) Pure-Python acoustic + Hindi Devanagari formant aligner
    sig, sr = _read_wav_mono(wav_path)
    dur = len(sig) / max(sr, 1)
    hop = max(1, int(sr / fps))
    n_frames = max(1, int(math.ceil(len(sig) / hop)))
    rms_list, zcr_list, cent_list = [], [], []
    win = np.hanning(hop * 2) if len(sig) >= hop * 2 else None
    for i in range(n_frames):
        chunk = sig[i * hop : (i + 1) * hop]
        if len(chunk) == 0:
            rms_list.append(0.0); zcr_list.append(0.0); cent_list.append(0.0); continue
        rms = float(np.sqrt(np.mean(chunk * chunk) + 1e-12))
        zcr = float(np.mean(np.abs(np.diff(np.sign(chunk))) > 0))
        spec = np.abs(np.fft.rfft(chunk * np.hanning(len(chunk))))
        freqs = np.fft.rfftfreq(len(chunk), d=1.0 / sr)
        cent = float(np.sum(freqs * spec) / (np.sum(spec) + 1e-9))
        rms_list.append(rms); zcr_list.append(zcr); cent_list.append(cent)

    rms_arr = np.array(rms_list)
    peak = max(float(np.percentile(rms_arr, 96)), 1e-4)
    thresh = max(peak * 0.14, 0.008)
    vis_seq = _text_to_viseme_seq(text_hi)

    active_idx = np.where(rms_arr > thresh)[0]
    total_active = max(1, len(active_idx))
    cues = []
    cur_pos = 0
    for i in range(n_frames):
        t0 = round(i / fps, 4)
        t1 = round((i + 1) / fps, 4)
        r = rms_arr[i]
        if r <= thresh:
            vis, wt = "sil", 0.0
        else:
            wt = min(1.0, float((r - thresh) / max(peak - thresh, 1e-4)))
            wt = round(0.30 + 0.68 * math.sqrt(wt), 3)
            if text_hi:
                seq_i = min(len(vis_seq) - 1, int((cur_pos / total_active) * len(vis_seq)))
                vis = vis_seq[seq_i]
                cur_pos += 1
            else:
                # Acoustic heuristic fallback
                c = cent_list[i]
                z = zcr_list[i]
                if z > 0.22:
                    vis = "SS"
                elif c < 550:
                    vis = "U" if wt < 0.65 else "O"
                elif c < 1150:
                    vis = "AA"
                elif c < 1900:
                    vis = "E"
                else:
                    vis = "I"
        if cues and cues[-1]["viseme"] == vis and abs(cues[-1]["weight"] - wt) < 0.12:
            cues[-1]["end"] = t1
        else:
            cues.append({"start": t0, "end": t1, "viseme": vis, "weight": wt})

    return {
        "engine": "indic_acoustic_aligner",
        "fps": fps,
        "duration_s": round(dur, 4),
        "wav": os.path.basename(wav_path),
        "text_hi": text_hi,
        "cues": cues,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("wav", nargs="?", help="Input WAV speech clip")
    p.add_argument("--text-hi", default="", help="Hindi Devanagari line text")
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--out", help="Output viseme JSON path")
    p.add_argument("--shotlist", help="Batch-generate template viseme specs from v4_shotlist_86s.json")
    args = p.parse_args()

    if args.shotlist:
        with open(args.shotlist) as f:
            sl = json.load(f)
        out_dir = args.out or "assets/audio/lipsync_templates"
        os.makedirs(out_dir, exist_ok=True)
        for line in sl.get("dialogue_lines", []):
            seq = _text_to_viseme_seq(line.get("text_hi", ""))
            spec = {
                "id": line["id"],
                "character": line["character"],
                "emotion": line["emotion"],
                "t_in": line["t_in"],
                "text_hi": line["text_hi"],
                "text_en": line["text_en"],
                "viseme_sequence_hint": seq,
                "note": "Feed matching Indic Parler-TTS .wav to lipsync_indic_parler.py for frame-exact cues.",
            }
            with open(os.path.join(out_dir, f"{line['id']}_viseme_spec.json"), "w", encoding="utf-8") as wf:
                json.dump(spec, wf, ensure_ascii=False, indent=2)
        print(f"[LIPSYNC] Wrote {len(sl.get('dialogue_lines', []))} Hindi viseme specs -> {out_dir}")
        return

    if not args.wav:
        raise SystemExit("Provide a WAV file or --shotlist")
    res = generate_lipsync(args.wav, text_hi=args.text_hi, fps=args.fps)
    out_p = args.out or (os.path.splitext(args.wav)[0] + "_lipsync.json")
    os.makedirs(os.path.dirname(out_p) or ".", exist_ok=True)
    with open(out_p, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(f"[LIPSYNC] {len(res['cues'])} cues ({res['engine']}) -> {out_p}")


if __name__ == "__main__":
    main()
