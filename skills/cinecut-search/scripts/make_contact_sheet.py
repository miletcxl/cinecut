# -*- coding: utf-8 -*-
"""Generate timecoded contact sheets for visual inspection and cut clean 24fps movie clips."""
import argparse
import math
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def probe_duration(video_path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1", str(video_path),
    ], text=True).strip()
    return float(out)


def fmt_tc(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h:02d}:{m:02d}:{s:05.2f}" if h > 0 else f"{m:02d}:{s:05.2f}"


def cmd_sheet(args):
    src = Path(args.input)
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    dur = probe_duration(src)
    t0 = max(0.0, args.start)
    t1 = dur if args.end <= 0 else min(dur, args.end)
    span = max(0.1, t1 - t0)

    if args.count > 0:
        times = [t0 + span * (i + 0.5) / args.count for i in range(args.count)]
    else:
        step = max(0.2, args.interval)
        n = min(args.max_frames, max(1, int(math.floor(span / step)) + 1))
        times = [t0 + i * step for i in range(n) if t0 + i * step < t1]

    cols = max(1, args.cols)
    rows = math.ceil(len(times) / cols)
    tw = args.thumb_w
    th = int(round(tw * 9 / 16))
    pad = 10
    header_h = 44

    board = Image.new("RGB", (cols * (tw + pad) + pad, header_h + rows * (th + pad) + pad), (16, 17, 20))
    draw = ImageDraw.Draw(board)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 18)
        font_h = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 20)
    except Exception:
        font = ImageFont.load_default()
        font_h = font

    draw.text((pad, 10), f"{src.name}  |  dur={fmt_tc(dur)}  |  {len(times)} frames", fill=(235, 198, 122), font=font_h)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for idx, t in enumerate(times):
            jpg = tmp_dir / f"f_{idx:04d}.jpg"
            subprocess.run([
                "ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(src),
                "-frames:v", "1", "-q:v", "3", str(jpg),
            ], check=True)
            if not jpg.exists():
                continue
            im = Image.open(jpg).convert("RGB")
            im.thumbnail((tw, th), Image.LANCZOS)
            r, c = divmod(idx, cols)
            x = pad + c * (tw + pad)
            y = header_h + pad + r * (th + pad)
            ox = x + (tw - im.width) // 2
            oy = y + (th - im.height) // 2
            board.paste(im, (ox, oy))
            label = f"#{idx + 1:02d} {fmt_tc(t)}"
            draw.rectangle([x + 4, y + th - 26, x + 150, y + th - 4], fill=(0, 0, 0))
            draw.text((x + 8, y + th - 24), label, fill=(255, 240, 200), font=font)

    board.save(out_path)
    print(f"[SHEET OK] {out_path} ({len(times)} frames, {cols}x{rows})")


def cmd_clip(args):
    src = Path(args.input)
    dst = Path(args.output)
    dst.parent.mkdir(parents=True, exist_ok=True)

    vf_parts = [f"fps={args.fps}"]
    if args.crop_bottom > 0:
        vf_parts.append(f"crop=iw:ih-{args.crop_bottom}:0:0")
    if args.scale_1080:
        vf_parts.append("scale=1920:1080:force_original_aspect_ratio=decrease:flags=lanczos,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=#0D0D0F")

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-ss", str(args.start), "-i", str(src),
        "-t", f"{args.duration:.3f}",
        "-vf", ",".join(vf_parts),
        "-c:v", "libx264", "-crf", str(args.crf), "-preset", "medium", "-pix_fmt", "yuv420p",
    ]
    if args.keep_audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
    else:
        cmd += ["-an"]
    cmd += ["-movflags", "+faststart", str(dst)]

    subprocess.run(cmd, check=True)
    print(f"[CLIP OK] {dst} ({dst.stat().st_size / 1024 / 1024:.2f} MB)")


def main():
    p = argparse.ArgumentParser(description="CineCut Search Helper: generate contact sheets and cut clean clips.")
    sub = p.add_subparsers(dest="cmd", required=True)

    ps = sub.add_parser("sheet", help="Generate a timecoded contact sheet for visual frame selection")
    ps.add_argument("--input", required=True, help="Input video file")
    ps.add_argument("--output", required=True, help="Output PNG contact sheet")
    ps.add_argument("--start", type=float, default=0.0, help="Start time in seconds")
    ps.add_argument("--end", type=float, default=0.0, help="End time in seconds (0 = full video)")
    ps.add_argument("--interval", type=float, default=4.0, help="Seconds between frames")
    ps.add_argument("--count", type=int, default=0, help="Fixed number of evenly spaced frames (overrides interval)")
    ps.add_argument("--max-frames", type=int, default=60, help="Cap frames per sheet")
    ps.add_argument("--cols", type=int, default=5, help="Columns in contact sheet")
    ps.add_argument("--thumb-w", type=int, default=360, help="Thumbnail width in pixels")
    ps.set_defaults(func=cmd_sheet)

    pc = sub.add_parser("clip", help="Cut a clean standardized clip from a source video")
    pc.add_argument("--input", required=True, help="Input source video")
    pc.add_argument("--output", required=True, help="Output MP4 clip")
    pc.add_argument("--start", required=True, help="Start timestamp (e.g. 00:01:23.5 or 83.5)")
    pc.add_argument("--duration", type=float, required=True, help="Clip duration in seconds")
    pc.add_argument("--fps", type=int, default=24, help="Output frame rate (default 24)")
    pc.add_argument("--crf", type=int, default=16, help="x264 quality CRF (default 16)")
    pc.add_argument("--crop-bottom", type=int, default=0, help="Crop bottom N pixels to remove subtitle residue")
    pc.add_argument("--scale-1080", action="store_true", help="Pad/fit cleanly inside 1920x1080 dark canvas")
    pc.add_argument("--keep-audio", action="store_true", help="Keep original audio (for original-clip takeovers)")
    pc.set_defaults(func=cmd_clip)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
