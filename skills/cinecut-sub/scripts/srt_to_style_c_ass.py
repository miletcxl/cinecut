# -*- coding: utf-8 -*-
"""CineCut Sub Helper: audit SRT voice-tail sync and generate 4K native Style C vector ASS subtitles."""
import argparse
import json
import re
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import ImageFont

DEFAULT_FONT = Path.home() / "AppData/Local/Microsoft/Windows/Fonts/SourceHanSerifSC-Bold.otf"

DEFAULT_PATTERNS = [
    r"《[^》]+》",
    r"(?:19|20)\d{2}\s*年(?:\s*\d{1,2}\s*月(?:\s*\d{1,2}\s*日)?)?",
    r"\d+(?:\.\d+)?\s*(?:亿美元|万美元|亿元|万元|亿|万|倍|分|座|天|年)",
    r"[A-Z][A-Za-z0-9]{1,}(?:\s+[A-Z][A-Za-z0-9]+)*",
]


def parse_srt(path: Path) -> list[tuple[int, float, float, str]]:
    raw = path.read_text(encoding="utf-8-sig").strip()
    out = []
    for block in re.split(r"\r?\n\r?\n", raw):
        ls = block.splitlines()
        if len(ls) < 3 or "-->" not in ls[1]:
            continue
        idx = int(ls[0].strip())

        def pts(s: str) -> float:
            hh, mm, rest = s.strip().split(":")
            ss, ms = rest.replace(".", ",").split(",")
            return int(hh) * 3600 + int(mm) * 60 + int(ss) + int(ms) / 1000.0

        a, b = [pts(x) for x in ls[1].split("-->")]
        txt = " ".join(ls[2:]).strip()
        out.append((idx, a, b, txt))
    return out


def fmt_ass_time(sec: float) -> str:
    cs = int(round(max(0.0, sec) * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, c = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def esc_ass(s: str) -> str:
    return s.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}")


def span_priority(s: str, extra_high: set[str]) -> int:
    if s.startswith("《"):
        return 100
    if s.startswith("“"):
        return 90
    if s in extra_high:
        return 85
    if "·" in s:
        return 70
    return 50


def find_spans(idx: int, text: str, regex: re.Pattern, overrides: dict, extra_high: set[str]) -> list[tuple[int, int]]:
    key = str(idx)
    if key in overrides:
        spans = []
        for kw in overrides[key]:
            pos = text.find(kw)
            if pos >= 0:
                spans.append((pos, pos + len(kw)))
        return sorted(spans)

    spans = [(m.start(), m.end()) for m in regex.finditer(text)]
    if len(spans) > 2:
        ranked = sorted(spans, key=lambda sp: (span_priority(text[sp[0]:sp[1]], extra_high), sp[1] - sp[0]), reverse=True)
        spans = sorted(ranked[:2])
    return spans


def style_text(text: str, spans: list[tuple[int, int]], is_shadow: bool) -> str:
    if is_shadow or not spans:
        return esc_ass(text)
    GOLD = r"{\1c&H007AC6EB&}"
    BASE = r"{\1c&H00ECF3F6&}"
    parts, cur = [], 0
    for a, b in spans:
        if a > cur:
            parts.append(esc_ass(text[cur:a]))
        parts.append(GOLD + esc_ass(text[a:b]) + BASE)
        cur = b
    if cur < len(text):
        parts.append(esc_ass(text[cur:]))
    return "".join(parts)


def generate_ass(
    entries: list[tuple[int, float, float, str]],
    out_path: Path,
    font_path: Path,
    regex: re.Pattern,
    overrides: dict,
    extra_high: set[str],
    t_offset: float = 0.0,
    t_limit: float | None = None,
    ass_fs_base: int = 156,
    tracking_4k: float = 6.0,
    pos_y_4k: int = 2054,
    line_y_4k: int = 2132,
) -> tuple[int, int, int]:
    ft_cache = {}

    def measure_w(txt: str, fs: int) -> float:
        px = max(20, int(round(fs * 0.67)))
        if px not in ft_cache:
            ft_cache[px] = ImageFont.truetype(str(font_path), px) if font_path.exists() else ImageFont.load_default()
        ft = ft_cache[px]
        return sum(ft.getlength(ch) for ch in txt) + tracking_4k * max(0, len(txt) - 1)

    lines = [
        "[Script Info]",
        "Title: CineCut Style C 4K Subtitles",
        "ScriptType: v4.00+",
        "PlayResX: 3840",
        "PlayResY: 2160",
        "ScaledBorderAndShadow: yes",
        "WrapStyle: 2",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: C_Shadow,Source Han Serif SC,{ass_fs_base},&H12000000,&H12000000,&H20000000,&H00000000,-1,0,0,0,100,100,{tracking_4k:.1f},0,1,6.0,0,5,120,120,0,1",
        f"Style: C_Text,Source Han Serif SC,{ass_fs_base},&H00ECF3F6,&H00ECF3F6,&H640E0C0C,&H00000000,-1,0,0,0,100,100,{tracking_4k:.1f},0,1,2.0,0,5,120,120,0,1",
        "Style: C_Rule,Arial,20,&H447AC6EB,&H447AC6EB,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,8,0,0,0,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    n_tot = n_hi = n_shr = 0
    max_w = 3480.0
    for idx, a, b, txt in entries:
        if t_limit is not None and (b <= t_offset + 0.005 or a >= t_limit - 0.005):
            continue
        la = max(0.0, a - t_offset)
        lb = max(la + 0.05, (min(b, t_limit) if t_limit is not None else b) - t_offset)
        st, ed = fmt_ass_time(la), fmt_ass_time(lb)

        fs = ass_fs_base
        w_est = measure_w(txt, fs)
        if w_est > max_w:
            fs = max(112, int(round(ass_fs_base * (max_w / w_est))))
            w_est = measure_w(txt, fs)
            n_shr += 1

        spans = find_spans(idx, txt, regex, overrides, extra_high)
        if spans:
            n_hi += 1
        n_tot += 1

        fs_tag = f"\\fs{fs}" if fs != ass_fs_base else ""
        sh_txt = style_text(txt, spans, is_shadow=True)
        fg_txt = style_text(txt, spans, is_shadow=False)

        rule_w = int(min(1300, max(220, round(w_est * 0.42))))
        lines.append(f"Dialogue: 0,{st},{ed},C_Rule,,0,0,0,,{{\\an8\\pos(1920,{line_y_4k})\\p1}}m 0 0 l {rule_w} 0 {rule_w} 4 0 4{{\\p0}}")
        lines.append(f"Dialogue: 1,{st},{ed},C_Shadow,,0,0,0,,{{\\an5\\pos(1920,{pos_y_4k + 5})\\blur5{fs_tag}}}{sh_txt}")
        lines.append(f"Dialogue: 2,{st},{ed},C_Text,,0,0,0,,{{\\an5\\pos(1920,{pos_y_4k}){fs_tag}}}{fg_txt}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
    return n_tot, n_hi, n_shr


def cmd_audit(args):
    entries = parse_srt(Path(args.srt))
    aud, sr = sf.read(str(Path(args.voice)), dtype="float32")
    mono = aud.mean(axis=1) if aud.ndim > 1 else aud
    hop = sr // 100  # 10ms
    n_win = len(mono) // hop
    db = 20.0 * np.log10(np.sqrt(np.mean(mono[:n_win * hop].reshape(n_win, hop) ** 2, axis=1) + 1e-12))

    def db_at(t: float) -> float:
        return float(db[max(0, min(n_win - 1, int(round(t * 100))))])

    suspects = []
    for i, (idx, a, b, txt) in enumerate(entries):
        nxt_a = entries[i + 1][1] if i + 1 < len(entries) else b + 5.0
        end_db = db_at(b)
        after_db = db_at(b + 0.04)
        # If voice is still loud (> threshold) right at subtitle cut, flag as premature cut candidate
        if end_db > args.loud_db and after_db > args.loud_db - 2.0:
            suspects.append((idx, b, end_db, nxt_a - b, txt))

    print(f"=== SRT Sync Audit: {len(entries)} lines, {len(suspects)} possible premature cuts (>{args.loud_db:.1f} dBFS) ===")
    for idx, b, edb, gap, txt in suspects[:args.max_show]:
        print(f"  #{idx:04d} @ {b:7.2f}s | end={edb:5.1f} dBFS | gap={gap:4.2f}s | {txt}")


def cmd_build(args):
    entries = parse_srt(Path(args.srt))
    patterns = list(DEFAULT_PATTERNS)
    overrides = {}
    extra_high = set()
    if args.keywords:
        cfg = json.loads(Path(args.keywords).read_text(encoding="utf-8"))
        patterns = cfg.get("patterns", []) + patterns
        overrides = cfg.get("line_overrides", {})
        extra_high = set(cfg.get("high_priority", []))

    regex = re.compile("|".join(patterns))
    font_p = Path(args.font)
    n_tot, n_hi, n_shr = generate_ass(entries, Path(args.output), font_p, regex, overrides, extra_high)
    print(f"[ASS OK] {args.output} | {n_tot} lines | {n_hi} gold-highlighted ({100*n_hi/max(1,n_tot):.1f}%) | {n_shr} auto-fitted")

    if args.split_manifest:
        m = json.loads(Path(args.split_manifest).read_text(encoding="utf-8"))
        out_dir = Path(args.output).parent / "ass_acts"
        out_dir.mkdir(parents=True, exist_ok=True)
        for act in m.get("acts", []):
            if "start_s" in act and "end_s" in act:
                dst = out_dir / f"{act['tag']}_4k_styleC.ass"
                c, _, _ = generate_ass(
                    entries, dst, font_p, regex, overrides, extra_high,
                    t_offset=float(act["start_s"]), t_limit=float(act["end_s"]),
                )
                print(f"  [ACT ASS] {dst.name} ({c} lines)")


def main():
    p = argparse.ArgumentParser(description="CineCut Sub Helper: audit voice drop-off sync and generate 4K Style C ASS.")
    sub = p.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("audit", help="Scan SRT cut boundaries against voice WAV to catch premature cuts")
    pa.add_argument("--srt", required=True, help="Input SRT file")
    pa.add_argument("--voice", required=True, help="Clean voice stem WAV")
    pa.add_argument("--loud-db", type=float, default=-34.0, help="Threshold dBFS indicating active speech at cut (default -34)")
    pa.add_argument("--max-show", type=int, default=40, help="Max suspect lines to display")
    pa.set_defaults(func=cmd_audit)

    pb = sub.add_parser("build", help="Convert SRT into 4K native Style C vector ASS subtitle")
    pb.add_argument("--srt", required=True, help="Clean burned-in-ready SRT (no double bilingual lines)")
    pb.add_argument("--output", required=True, help="Output 4K ASS path")
    pb.add_argument("--keywords", default="", help="Optional JSON with patterns, high_priority, and line_overrides")
    pb.add_argument("--font", default=str(DEFAULT_FONT), help="Path to SourceHanSerifSC-Bold.otf")
    pb.add_argument("--split-manifest", default="", help="Optional JSON manifest with act start_s/end_s to export per-act ASS")
    pb.set_defaults(func=cmd_build)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
