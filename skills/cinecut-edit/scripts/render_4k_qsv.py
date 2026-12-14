# -*- coding: utf-8 -*-
"""CineCut Edit Helper: Parallel 4K UHD de-grained rendering (Intel QSV / x264) + lossless concat + audio mux."""
import argparse
import json
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def ff_esc(p: Path) -> str:
    return str(p).replace("\\", "/").replace(":", r"\:")


def probe_frames_and_dur(p: Path) -> tuple[int, float]:
    nf = int(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
        "-show_entries", "stream=nb_read_packets", "-of", "default=nw=1:nk=1", str(p),
    ], text=True).strip())
    dur = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1", str(p),
    ], text=True).strip())
    return nf, dur


def encode_one_act(act: dict, base_dir: Path, work_dir: Path, fonts_dir: Path, encoder: str, quality: int, fps: int) -> tuple[str, Path, int]:
    tag = act["tag"]
    src = Path(act["src_mp4"])
    if not src.is_absolute():
        src = base_dir / src
    assert src.exists(), f"Missing act video: {src}"

    nf, dur = probe_frames_and_dur(src)
    dst = work_dir / f"{tag}_4k.mp4"

    if dst.exists() and dst.stat().st_size > 1_000_000:
        cur_nf, _ = probe_frames_and_dur(dst)
        if cur_nf == nf:
            print(f"[CACHE] {tag:14s} | {nf:5d}f | {dst.stat().st_size/1024/1024:7.1f} MB", flush=True)
            return tag, dst, nf

    t0 = time.perf_counter()
    flts = [f"fps={fps}"]
    if not act.get("lock_grade", False):
        flts.append("unsharp=3:3:0.40:3:3:0.0")
        flts.append("vignette=angle=PI/7:eval=init")
        flts.append("eq=contrast=1.015:saturation=1.02")
    if float(act.get("fade_in", 0.0)) > 0:
        flts.append(f"fade=t=in:st=0:d={float(act['fade_in']):.3f}:color=#0E0E0F")
    if float(act.get("fade_out", 0.0)) > 0:
        fo = float(act["fade_out"])
        flts.append(f"fade=t=out:st={max(0.0, dur - fo):.3f}:d={fo:.3f}:color=#0E0E0F")

    flts.append("scale=3840:2160:flags=lanczos")

    if act.get("ass_path"):
        ass_p = Path(act["ass_path"])
        if not ass_p.is_absolute():
            ass_p = base_dir / ass_p
        assert ass_p.exists(), f"Missing ASS subtitle: {ass_p}"
        flts.append(f"ass='{ff_esc(ass_p)}':fontsdir='{ff_esc(fonts_dir)}'")

    if encoder == "h264_qsv":
        flts.append("format=nv12")
        enc_args = [
            "-c:v", "h264_qsv", "-preset", "medium", "-global_quality", str(quality),
            "-look_ahead", "0", "-profile:v", "high", "-level:v", "5.1", "-g", str(fps * 2), "-bf", "2",
        ]
    else:
        flts.append("format=yuv420p")
        enc_args = [
            "-c:v", "libx264", "-preset", "medium", "-crf", str(quality),
            "-profile:v", "high", "-level:v", "5.1", "-g", str(fps * 2), "-bf", "2",
        ]

    cmd = [
        "ffmpeg", "-y", "-v", "error", "-i", str(src),
        "-vf", ",".join(flts), "-an",
        *enc_args,
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
        "-video_track_timescale", str(fps * 1000), "-r", str(fps), "-movflags", "+faststart", str(dst),
    ]
    subprocess.run(cmd, check=True)

    out_nf, _ = probe_frames_and_dur(dst)
    assert out_nf == nf, f"Frame mismatch on {tag}: {out_nf} != {nf}"
    dt = time.perf_counter() - t0
    sz_mb = dst.stat().st_size / 1024 / 1024
    print(f"[DONE]  {tag:14s} | {out_nf:5d}f ({dur:6.2f}s) | {sz_mb:7.1f} MB | {dt:5.1f}s ({dur/max(dt,0.1):.2f}x)", flush=True)
    return tag, dst, out_nf


def main():
    p = argparse.ArgumentParser(description="CineCut Edit Helper: parallel 4K QSV/x264 act renderer & lossless master muxer.")
    p.add_argument("--manifest", required=True, help="JSON manifest listing acts, ass_path, and grade flags")
    p.add_argument("--audio", required=True, help="Broadcast-normalized master WAV audio")
    p.add_argument("--output", required=True, help="Final 4K UHD MP4 path")
    p.add_argument("--work-dir", default="", help="Cache folder for per-act 4K encodes (default: <output_dir>/_4k_cache)")
    p.add_argument("--encoder", choices=["h264_qsv", "libx264"], default="h264_qsv", help="Video encoder (default h264_qsv)")
    p.add_argument("--quality", type=int, default=14, help="QSV global_quality or x264 CRF (default 14)")
    p.add_argument("--workers", type=int, default=2, help="Parallel act encode workers (default 2)")
    p.add_argument("--fps", type=int, default=24, help="Locked frame rate (default 24)")
    args = p.parse_args()

    manifest_path = Path(args.manifest)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    base_dir = manifest_path.parent
    default_fonts = Path.home() / "AppData/Local/Microsoft/Windows/Fonts"
    fonts_dir = Path(manifest.get("fonts_dir", str(default_fonts)))
    out_mp4 = Path(args.output)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    work_dir = Path(args.work_dir) if args.work_dir else (out_mp4.parent / "_4k_cache")
    work_dir.mkdir(parents=True, exist_ok=True)

    acts = manifest["acts"]
    done_map = {}
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futs = [ex.submit(encode_one_act, a, base_dir, work_dir, fonts_dir, args.encoder, args.quality, args.fps) for a in acts]
        for fut in futs:
            tag, dst, nf = fut.result()
            done_map[tag] = (dst, nf)

    ordered = [done_map[a["tag"]][0] for a in acts]
    total_frames = sum(done_map[a["tag"]][1] for a in acts)
    concat_txt = work_dir / "concat_4k.txt"
    concat_txt.write_text("\n".join(f"file '{f.as_posix()}'" for f in ordered), encoding="utf-8")

    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-i", str(Path(args.audio)),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
        "-movflags", "+faststart", str(out_mp4),
    ], check=True)

    final_nf, final_dur = probe_frames_and_dur(out_mp4)
    assert final_nf == total_frames, f"Final concat frame mismatch: {final_nf} != {total_frames}"
    print(f"[MASTER 4K OK] {out_mp4} | {final_nf}f ({final_dur:.3f}s) | {out_mp4.stat().st_size/1024/1024:.1f} MB")


if __name__ == "__main__":
    main()
