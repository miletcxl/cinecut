# -*- coding: utf-8 -*-
"""CineCut Publish Helper: compute visual stats & simulate Bilibili/Xiaohongshu feeds with real UI overlays."""
import argparse
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont


def calc_stats(im: Image.Image) -> dict:
    arr = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    hsv = cv2.cvtColor((arr * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32) / 255.0
    return {
        "brightness": float(np.mean(lum)),
        "contrast": float(np.std(lum)),
        "dark_pct": float(np.mean(lum < 0.22) * 100.0),
        "saturation": float(np.mean(hsv[:, :, 1])),
    }


def draw_bili_overlay(card: Image.Image, duration: str, is_mobile: bool) -> Image.Image:
    im = card.convert("RGBA")
    w, h = im.size
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Bottom gradient strip as Bilibili renders on feed cards
    bar_h = int(h * (0.16 if is_mobile else 0.15))
    for i in range(bar_h):
        a = int(165 * (i / max(1, bar_h)) ** 1.4)
        d.line([(0, h - bar_h + i), (w, h - bar_h + i)], fill=(0, 0, 0, a))

    try:
        ft = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", max(12, int(h * 0.055)))
    except Exception:
        ft = ImageFont.load_default()

    pad = max(8, int(w * 0.025))
    # Bottom-left play/danmaku stats
    d.text((pad, h - pad - ft.size - 2), "播 1.8万   弹 126", fill=(255, 255, 255, 235), font=ft)
    # Bottom-right duration badge
    bb = ft.getbbox(duration)
    dw = (bb[2] - bb[0]) if bb else 45
    d.rounded_rectangle([w - pad - dw - 12, h - pad - ft.size - 6, w - pad, h - pad + 2], radius=4, fill=(0, 0, 0, 160))
    d.text((w - pad - dw - 6, h - pad - ft.size - 3), duration, fill=(255, 255, 255, 245), font=ft)
    return Image.alpha_composite(im, ov).convert("RGB")


def draw_xhs_overlay(card: Image.Image) -> Image.Image:
    im = card.convert("RGBA")
    w, h = im.size
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # Top-right small play icon as Xiaohongshu video card
    r = max(12, int(w * 0.045))
    cx, cy = w - r - 12, r + 12
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(0, 0, 0, 130), outline=(255, 255, 255, 200), width=2)
    tri = [(cx - r * 0.28, cy - r * 0.42), (cx - r * 0.28, cy + r * 0.42), (cx + r * 0.45, cy)]
    d.polygon(tri, fill=(255, 255, 255, 235))
    return Image.alpha_composite(im, ov).convert("RGB")


def fit_box(im: Image.Image, w: int, h: int) -> Image.Image:
    sw, sh = im.size
    sc = max(w / sw, h / sh)
    nw, nh = int(round(sw * sc)), int(round(sh * sc))
    r = im.resize((nw, nh), Image.LANCZOS)
    x0, y0 = (nw - w) // 2, (nh - h) // 2
    return r.crop((x0, y0, x0 + w, y0 + h))


def main():
    p = argparse.ArgumentParser(description="CineCut Publish Helper: inspect cover metrics & render Bilibili/XHS feed mockup.")
    p.add_argument("--cover-16x9", default="", help="Path to 16:9 cover image (Bilibili PC)")
    p.add_argument("--cover-4x3", default="", help="Path to 4:3 cover image (Bilibili mobile)")
    p.add_argument("--cover-3x4", default="", help="Path to 3:4 cover image (Xiaohongshu)")
    p.add_argument("--title", default="示例视频标题", help="Video title shown under feed cards")
    p.add_argument("--duration", default="25:45", help="Duration badge text (default 25:45)")
    p.add_argument("--output", required=True, help="Output preview PNG path")
    args = p.parse_args()

    loaded = {}
    for k, fp in [("16:9", args.cover_16x9), ("4:3", args.cover_4x3), ("3:4", args.cover_3x4)]:
        if fp:
            im = Image.open(fp).convert("RGB")
            st = calc_stats(im)
            loaded[k] = (im, st)
            warn = " [WARN: dark > 55%]" if st["dark_pct"] > 55 else ""
            print(f"[STATS {k}] lum={st['brightness']:.3f} | std={st['contrast']:.3f} | dark={st['dark_pct']:.1f}% | sat={st['saturation']:.3f}{warn}")

    if not loaded:
        raise SystemExit("Please provide at least one of --cover-16x9, --cover-4x3, or --cover-3x4")

    fallback = next(iter(loaded.values()))[0]
    im16 = loaded.get("16:9", (fallback, None))[0]
    im43 = loaded.get("4:3", (fallback, None))[0]
    im34 = loaded.get("3:4", (fallback, None))[0]

    W, H = 1600, 1020
    board = Image.new("RGB", (W, H), (242, 243, 245))
    d = ImageDraw.Draw(board)
    try:
        f_hdr = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 26)
        f_ttl = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 20)
        f_sub = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 16)
    except Exception:
        f_hdr = f_ttl = f_sub = ImageFont.load_default()

    d.rectangle([0, 0, W, 64], fill=(22, 23, 27))
    d.text((32, 16), "CineCut Publish · 跨平台信息流与安全区实测模拟（含真实角标与 180px 极限缩图）", fill=(235, 198, 122), font=f_hdr)

    # 1. Bilibili PC 16:9 (left-top)
    d.text((36, 86), "1. B 站 PC 推荐位（16:9 + 角标遮挡实测）", fill=(30, 30, 34), font=f_ttl)
    c16 = draw_bili_overlay(fit_box(im16, 560, 315), args.duration, is_mobile=False)
    board.paste(c16, (36, 122))
    d.text((36, 448), args.title[:28], fill=(24, 25, 28), font=f_ttl)

    # 2. Bilibili Mobile 4:3 + 180px extreme small test (left-bottom)
    d.text((36, 514), "2. B 站手机双列（4:3）", fill=(30, 30, 34), font=f_ttl)
    c43 = draw_bili_overlay(fit_box(im43, 340, 255), args.duration, is_mobile=True)
    board.paste(c43, (36, 550))
    d.text((36, 816), args.title[:16], fill=(24, 25, 28), font=f_sub)

    d.text((416, 514), "3. 180px 极限缩略图检验", fill=(30, 30, 34), font=f_ttl)
    c_tiny = draw_bili_overlay(fit_box(im43, 180, 135), args.duration, is_mobile=True)
    board.paste(c_tiny, (416, 550))
    d.text((416, 700), "缩到 180px 仍清晰才算过关", fill=(90, 92, 98), font=f_sub)

    # 3. Xiaohongshu 3:4 feed card (right)
    d.text((660, 86), "4. 小红书手机双列瀑布流（3:4 竖版推荐）", fill=(30, 30, 34), font=f_ttl)
    c34 = draw_xhs_overlay(fit_box(im34, 420, 560))
    board.paste(c34, (660, 122))
    d.text((660, 696), args.title[:20], fill=(24, 25, 28), font=f_ttl)

    # Right-side stats summary card
    sx = 1130
    d.rounded_rectangle([sx, 122, W - 36, 682], radius=12, fill=(255, 255, 255), outline=(215, 218, 224), width=2)
    d.text((sx + 24, 146), "画面视觉指标自检", fill=(22, 23, 27), font=f_hdr)
    yy = 200
    for k, (_, st) in loaded.items():
        d.text((sx + 24, yy), f"[{k}]", fill=(184, 139, 56), font=f_ttl)
        d.text((sx + 24, yy + 30), f"亮度: {st['brightness']:.2f}  |  对比度: {st['contrast']:.2f}", fill=(45, 47, 52), font=f_sub)
        d.text((sx + 24, yy + 56), f"暗部占比: {st['dark_pct']:.1f}%  |  饱和度: {st['saturation']:.2f}", fill=(45, 47, 52), font=f_sub)
        yy += 108

    d.text((sx + 24, 540), "新号安全参考线：", fill=(22, 23, 27), font=f_ttl)
    d.text((sx + 24, 574), "· 暗部占比建议 18%–45%", fill=(75, 78, 84), font=f_sub)
    d.text((sx + 24, 602), "· 右下时长/左下播放 0 遮挡", fill=(75, 78, 84), font=f_sub)
    d.text((sx + 24, 630), "· 180px 缩图主标一眼可读", fill=(75, 78, 84), font=f_sub)

    out_p = Path(args.output)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    board.save(out_p)
    print(f"[PREVIEW OK] {out_p}")


if __name__ == "__main__":
    main()
