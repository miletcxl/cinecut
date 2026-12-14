# -*- coding: utf-8 -*-
"""CineCut Music Helper: voice acoustic inspection + broadcast-grade sidechain mixing (-16 LUFS)."""
import argparse
import json
import math
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

SR = 48000


def decode_stereo_48k(path: Path) -> np.ndarray:
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(path),
        "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "pipe:1",
    ])
    return np.frombuffer(raw, dtype=np.float32).reshape((-1, 2)).copy()


def decode_music_segment(path: Path, src_t0: float, dur_s: float, target_rms_db: float) -> np.ndarray:
    full = decode_stereo_48k(path)
    n_want = int(round(dur_s * SR))
    s0 = int(round(src_t0 * SR)) % max(1, len(full) - SR)
    chunk = full[s0:]
    if len(chunk) < n_want:
        xf = min(int(2.5 * SR), max(1, len(full) // 4))
        out = chunk.copy()
        while len(out) < n_want:
            nxt = full[int(4.0 * SR):] if len(full) > 8 * SR else full
            if len(out) >= xf and len(nxt) >= xf:
                w = np.linspace(0.0, 1.0, xf, dtype=np.float32)[:, None]
                blended = out[-xf:] * (1.0 - w) + nxt[:xf] * w
                out = np.concatenate([out[:-xf], blended, nxt[xf:]], axis=0)
            else:
                out = np.concatenate([out, nxt], axis=0)
        seg = out[:n_want]
    else:
        seg = chunk[:n_want].copy()

    rms = float(np.sqrt(np.mean(seg ** 2)) + 1e-9)
    seg *= (10.0 ** (target_rms_db / 20.0)) / rms
    return seg.astype(np.float32)


def apply_narration_eq(bgm: np.ndarray, lowpass_hz: float = 7500.0) -> np.ndarray:
    out = bgm
    if lowpass_hz > 0:
        sos_lp = butter(2, min(lowpass_hz, SR * 0.45), btype="lowpass", fs=SR, output="sos")
        out = sosfilt(sos_lp, out, axis=0).astype(np.float32)
    # Gentle -3.1 dB vocal pocket across 350-3200 Hz
    sos_bp = butter(2, [350.0, 3200.0], btype="bandpass", fs=SR, output="sos")
    mid = sosfilt(sos_bp, out, axis=0).astype(np.float32)
    return (out - 0.30 * mid).astype(np.float32)


def apply_fade(seg: np.ndarray, fi_s: float, fo_s: float) -> np.ndarray:
    n = len(seg)
    ni = min(n, int(round(fi_s * SR)))
    no = min(n, int(round(fo_s * SR)))
    if ni > 1:
        w = 0.5 - 0.5 * np.cos(np.linspace(0.0, math.pi, ni, dtype=np.float32))
        seg[:ni] *= w[:, None]
    if no > 1:
        w = 0.5 + 0.5 * np.cos(np.linspace(0.0, math.pi, no, dtype=np.float32))
        seg[-no:] *= w[:, None]
    return seg


def build_voice_duck_envelope(voice: np.ndarray, total_n: int, speech_duck_db: float = -4.5) -> np.ndarray:
    hop = int(0.020 * SR)  # 20ms
    mono = 0.5 * (voice[:, 0] + voice[:, 1])
    n_hops = (total_n + hop - 1) // hop
    if len(mono) < n_hops * hop:
        mono = np.pad(mono, (0, n_hops * hop - len(mono)))
    frames = mono[:n_hops * hop].reshape((n_hops, hop))
    rms_db = 20.0 * np.log10(np.sqrt(np.mean(frames ** 2, axis=1) + 1e-12))

    active = (rms_db > -36.0).astype(np.float32)
    hang = np.zeros_like(active)
    cnt = 0
    for i in range(n_hops):
        if active[i] > 0.5:
            cnt = 13  # ~260ms hangover to avoid word-gap pumping
            hang[i] = 1.0
        elif cnt > 0:
            cnt -= 1
            hang[i] = 1.0

    duck_lin = 10.0 ** (speech_duck_db / 20.0)
    target = np.where(hang > 0.5, duck_lin, 1.0).astype(np.float32)
    env_h = np.ones(n_hops, dtype=np.float32)
    cur = 1.0
    for i in range(n_hops):
        t = float(target[i])
        alpha = 0.12 if t < cur else 0.026  # ~180ms attack / ~780ms release
        cur += alpha * (t - cur)
        env_h[i] = cur

    env = np.repeat(env_h, hop)[:total_n]
    return env.astype(np.float32)


def apply_mute_zone(mask: np.ndarray, t0: float, t1: float, fo_s: float, fi_s: float):
    s0 = max(0, min(len(mask), int(round(t0 * SR))))
    s1 = max(0, min(len(mask), int(round(t1 * SR))))
    fo = int(round(fo_s * SR))
    fi = int(round(fi_s * SR))

    r0_a = max(0, s0 - fo)
    if s0 > r0_a:
        w = 0.5 + 0.5 * np.cos(np.linspace(0.0, math.pi, s0 - r0_a, dtype=np.float32))
        mask[r0_a:s0] = np.minimum(mask[r0_a:s0], w)
    mask[s0:s1] = 0.0
    r1_b = min(len(mask), s1 + fi)
    if r1_b > s1:
        w = 0.5 - 0.5 * np.cos(np.linspace(0.0, math.pi, r1_b - s1, dtype=np.float32))
        mask[s1:r1_b] = np.minimum(mask[s1:r1_b], w)


def cmd_inspect(args):
    src = Path(args.input)
    aud = decode_stereo_48k(src)
    mono = 0.5 * (aud[:, 0] + aud[:, 1])
    dur = len(mono) / SR
    peak_db = 20.0 * math.log10(float(np.max(np.abs(mono)) + 1e-12))
    rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(mono ** 2)) + 1e-12))

    # Boxiness check: energy ratio of 220-500 Hz vs 80-8000 Hz
    sos_box = butter(2, [220.0, 500.0], btype="bandpass", fs=SR, output="sos")
    sos_all = butter(2, [80.0, 8000.0], btype="bandpass", fs=SR, output="sos")
    e_box = float(np.mean(sosfilt(sos_box, mono) ** 2) + 1e-12)
    e_all = float(np.mean(sosfilt(sos_all, mono) ** 2) + 1e-12)
    box_pct = 100.0 * e_box / e_all

    p = subprocess.run([
        "ffmpeg", "-v", "info", "-i", str(src),
        "-af", "loudnorm=I=-16.0:TP=-1.0:LRA=9.0:print_format=json", "-f", "null", "-",
    ], capture_output=True, text=True, check=True)
    js = json.loads(p.stderr[p.stderr.rfind("{"):p.stderr.rfind("}") + 1])

    print(f"=== Acoustic Inspection: {src.name} ===")
    print(f"  Duration       : {dur:.3f} s ({dur/60:.2f} min)")
    print(f"  Integrated LUFS: {js['input_i']} LUFS (target -16.0)")
    print(f"  True Peak      : {js['input_tp']} dBTP (limit -1.0)")
    print(f"  Loudness Range : {js['input_lra']} LU")
    print(f"  Sample Peak/RMS: {peak_db:.2f} / {rms_db:.2f} dBFS")
    print(f"  220-500Hz Box  : {box_pct:.1f}% {'(room boxiness high -> cut 2-3dB)' if box_pct > 38 else '(healthy)'}")


def cmd_mix(args):
    voice_path = Path(args.voice)
    plan_path = Path(args.plan)
    out_wav = Path(args.output)
    out_wav.parent.mkdir(parents=True, exist_ok=True)

    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    base_dir = Path(args.base_dir) if args.base_dir else plan_path.parent

    voice = decode_stereo_48k(voice_path)
    total_n = len(voice)
    bgm_nar = np.zeros_like(voice)
    bgm_bloom = np.zeros_like(voice)

    for cue in plan.get("cues", []):
        f = Path(cue["file"])
        if not f.is_absolute():
            f = base_dir / f
        t0, t1 = float(cue["tl_start_s"]), float(cue["tl_end_s"])
        dur = max(0.1, t1 - t0)
        seg = decode_music_segment(f, float(cue.get("src_start_s", 0.0)), dur, float(cue.get("rms_db", -22.0)))
        seg = apply_fade(seg, float(cue.get("fade_in_s", 1.0)), float(cue.get("fade_out_s", 1.2)))
        s0 = max(0, int(round(t0 * SR)))
        s1 = min(total_n, s0 + len(seg))
        if s1 <= s0:
            continue
        if cue.get("mode", "narration") == "bloom":
            bgm_bloom[s0:s1] += seg[:s1 - s0]
        else:
            bgm_nar[s0:s1] += seg[:s1 - s0]

    bgm_nar = apply_narration_eq(bgm_nar, float(plan.get("lowpass_hz", 7500.0)))

    mute_mask = np.ones(total_n, dtype=np.float32)
    for mz in plan.get("mute_zones", []):
        apply_mute_zone(
            mute_mask,
            float(mz["start_s"]), float(mz["end_s"]),
            float(mz.get("fade_out_s", 0.55)), float(mz.get("fade_in_s", 0.75)),
        )

    duck_env = build_voice_duck_envelope(voice, total_n, float(plan.get("speech_duck_db", -4.5)))
    mixed = voice + bgm_nar * (mute_mask * duck_env)[:, None] + bgm_bloom

    lock_intro_s = float(plan.get("lock_intro_s", 0.0))
    if lock_intro_s > 0:
        n_lock = min(total_n, int(round(lock_intro_s * SR)))
        mixed[:n_lock] = voice[:n_lock]

    pk = float(np.max(np.abs(mixed)) + 1e-9)
    if pk > 0.94:
        mixed *= (0.94 / pk)

    raw_tmp = out_wav.with_suffix(".raw_pre_norm.wav")
    sf.write(str(raw_tmp), mixed, SR, subtype="PCM_24")

    p1 = subprocess.run([
        "ffmpeg", "-v", "info", "-i", str(raw_tmp),
        "-af", f"loudnorm=I={args.target_lufs}:TP=-1.0:LRA=9.0:print_format=json", "-f", "null", "-",
    ], capture_output=True, text=True, check=True)
    st = json.loads(p1.stderr[p1.stderr.rfind("{"):p1.stderr.rfind("}") + 1])

    ln = (
        f"loudnorm=I={args.target_lufs}:TP=-1.0:LRA=9.0:linear=true:"
        f"measured_I={st['input_i']}:measured_LRA={st['input_lra']}:"
        f"measured_TP={st['input_tp']}:measured_thresh={st['input_thresh']}:"
        f"offset={st['target_offset']}"
    )
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_tmp),
        "-af", ln, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(out_wav),
    ], check=True)
    raw_tmp.unlink(missing_ok=True)

    # Lock exact sample count to voice stem (0.000ms drift)
    fin, _ = sf.read(str(out_wav), dtype="float32")
    if len(fin) >= total_n:
        fin = fin[:total_n]
    else:
        fin = np.pad(fin, ((0, total_n - len(fin)), (0, 0)))
    sf.write(str(out_wav), fin, SR, subtype="PCM_24")
    print(f"[MIX OK] {out_wav} | {len(fin)/SR:.3f}s | target={args.target_lufs} LUFS")

    if args.qa_dir and plan.get("qa_checks"):
        qa_dir = Path(args.qa_dir)
        qa_dir.mkdir(parents=True, exist_ok=True)
        for ck in plan["qa_checks"]:
            dst = qa_dir / ck["name"]
            subprocess.run([
                "ffmpeg", "-y", "-v", "error", "-ss", f"{float(ck['start_s']):.2f}",
                "-t", f"{float(ck.get('duration_s', 18.0)):.2f}",
                "-i", str(out_wav), "-c:a", "libmp3lame", "-b:a", "192k", str(dst),
            ], check=True)
        print(f"[QA AUDIO OK] Extracted {len(plan['qa_checks'])} ear-check clips to {qa_dir}")


def main():
    p = argparse.ArgumentParser(description="CineCut Music Helper: inspect voice acoustics and render broadcast mixes.")
    sub = p.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("inspect", help="Measure LUFS, true peak, RMS, and 220-500Hz boxiness on an audio track")
    pi.add_argument("--input", required=True, help="Audio or video file to inspect")
    pi.set_defaults(func=cmd_inspect)

    pm = sub.add_parser("mix", help="Run full vocal-pocket EQ + sidechain ducking + -16 LUFS broadcast mix")
    pm.add_argument("--voice", required=True, help="Master voice/takeover stem WAV or MP4")
    pm.add_argument("--plan", required=True, help="JSON mix plan (cues, mute_zones, qa_checks)")
    pm.add_argument("--output", required=True, help="Output 24-bit 48kHz broadcast WAV")
    pm.add_argument("--base-dir", default="", help="Optional root folder for relative music paths in plan")
    pm.add_argument("--target-lufs", type=float, default=-16.0, help="Target integrated loudness (default -16.0)")
    pm.add_argument("--qa-dir", default="", help="Optional folder to export short MP3 ear-verification clips")
    pm.set_defaults(func=cmd_mix)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
