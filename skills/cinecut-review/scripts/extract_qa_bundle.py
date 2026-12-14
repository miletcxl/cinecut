# -*- coding: utf-8 -*-
"""CineCut Review Helper: extract isolated QA bundle (contact sheets, 4K bottom-sub crops, audio clips, tech stats)."""
import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def probe_video_info(video: Path) -> dict:
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(video),
    ], text=True)
    return json.loads(raw)


def measure_ebur128(video: Path) -> dict:
    p = subprocess.run([
        "ffmpeg", "-hide_banner", "-i", str(video), "-vn",
        "-filter:a", "ebur128=peak=true", "-f", "null", "-",
    ], capture_output=True, text=True)
    summary = {}
    for ln in p.stderr.splitlines()[-15:]:
        s = ln.strip()
        if s.startswith("I:"):
            summary["integrated_lufs"] = s
        elif s.startswith("LRA:"):
            summary["lra"] = s
        elif s.startswith("Peak:") or s.startswith("True peak:"):
            summary["peak"] = s
    return summary


def fmt_tc(sec: float) -> str:
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h:02d}:{m:02d}:{s:04.1f}" if h > 0 else f"{m:02d}:{s:04.1f}"


def main():
    p = argparse.ArgumentParser(description="CineCut Review Helper: build an isolated read-only QA bundle.")
    p.add_argument("--video", required=True, help="Target MP4 video to audit")
    p.add_argument("--out-dir", required=True, help="Isolated Temp directory for QA artifacts")
    p.add_argument("--interval", type=float, default=15.0, help="Frame sampling interval in seconds (default 15)")
    p.add_argument("--per-sheet", type=int, default=25, help="Frames per contact sheet (default 25 = 5x5)")
    p.add_argument("--audio-segments", type=int, default=6, help="Number of evenly spaced 20s MP3 ear-check clips")
    args = p.parse_args()

    video = Path(args.video)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sub_dir = out_dir / "subtitle_crops_100pct"
    aud_dir = out_dir / "audio_checks"
    sub_dir.mkdir(exist_ok=True)
    aud_dir.mkdir(exist_ok=True)

    info = probe_video_info(video)
    dur = float(info["format"]["duration"])
    v_stream = next((s for s in info["streams"] if s["codec_type"] == "video"), {})
    a_stream = next((s for s in info["streams"] if s["codec_type"] == "audio"), {})
    ebur = measure_ebur128(video)

    tech = {
        "file": str(video),
        "size_mb": round(video.stat().st_size / 1024 / 1024, 2),
        "duration_s": round(dur, 3),
        "width": v_stream.get("width"),
        "height": v_stream.get("height"),
        "fps": v_stream.get("r_frame_rate"),
        "vcodec": v_stream.get("codec_name"),
        "acodec": a_stream.get("codec_name"),
        "sample_rate": a_stream.get("sample_rate"),
        "ebur128": ebur,
    }
    (out_dir / "tech_report.json").write_text(json.dumps(tech, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[TECH]", json.dumps(tech, ensure_ascii=False))

    # 1. Contact sheets across entire video
    times = [t for t in [i * args.interval for i in range(int(dur // args.interval) + 1)] if t < dur - 0.5]
    if not times:
        times = [0.5]
    cols = 5
    tw, th, pad, hdr = 360, 202, 10, 42
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 18)
        font_h = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 20)
    except Exception:
        font = font_h = ImageFont.load_default()

    with tempfile.TemporaryDirectory() as tmp:
        tmp_p = Path(tmp)
        n_sheets = math.ceil(len(times) / args.per_sheet)
        for s_idx in range(n_sheets):
            chunk = times[s_idx * args.per_sheet:(s_idx + 1) * args.per_sheet]
            rows = math.ceil(len(chunk) / cols)
            board = Image.new("RGB", (cols * (tw + pad) + pad, hdr + rows * (th + pad) + pad), (15, 16, 19))
            d = ImageDraw.Draw(board)
            d.text((pad, 10), f"QA Sheet {s_idx+1}/{n_sheets} | {fmt_tc(chunk[0])} - {fmt_tc(chunk[-1])}", fill=(235, 198, 122), font=font_h)
            for i, t in enumerate(chunk):
                jpg = tmp_p / f"s{s_idx}_{i}.jpg"
                subprocess.run([
                    "ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video),
                    "-frames:v", "1", "-q:v", "3", str(jpg),
                ], check=True)
                if not jpg.exists():
                    continue
                im = Image.open(jpg).convert("RGB")
                # Save 5 native-res bottom subtitle crops evenly across video for sharpness/overlap inspection
                global_i = s_idx * args.per_sheet + i
                if global_i % max(1, len(times) // 5) == 0:
                    w0, h0 = im.size
                    crop = im.crop((0, int(h0 * 0.72), w0, h0))
                    crop.save(sub_dir / f"sub_crop_{int(t):04d}s.jpg", quality=92)
                im.thumbnail((tw, th), Image.LANCZOS)
                r, c = divmod(i, cols)
                x, y = pad + c * (tw + pad), hdr + pad + r * (th + pad)
                board.paste(im, (x + (tw - im.width) // 2, y + (th - im.height) // 2))
                d.rectangle([x + 4, y + th - 26, x + 115, y + th - 4], fill=(0, 0, 0))
                d.text((x + 8, y + th - 24), fmt_tc(t), fill=(255, 240, 200), font=font)
            sheet_p = out_dir / f"qa_sheet_{s_idx+1:02d}.png"
            board.save(sheet_p)
            print(f"[SHEET] {sheet_p.name} ({len(chunk)} frames)")

    # 2. Evenly spaced 20s MP3 audio checkpoints
    n_aud = max(1, args.audio_segments)
    for k in range(n_aud):
        st = max(0.0, dur * (k + 0.3) / n_aud - 5.0)
        seg_dur = min(20.0, max(2.0, dur - st))
        dst = aud_dir / f"aud_{k+1:02d}_{int(st):04d}s.mp3"
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-ss", f"{st:.2f}", "-t", f"{seg_dur:.2f}",
            "-i", str(video), "-vn", "-c:a", "libmp3lame", "-b:a", "192k", str(dst),
        ], check=True)
    print(f"[QA BUNDLE READY] {out_dir}")


if __name__ == "__main__":
    main()
