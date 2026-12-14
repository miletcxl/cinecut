# -*- coding: utf-8 -*-
"""Initialize a standardized CineCut episode folder structure and state tracker."""
import argparse
import json
from datetime import datetime
from pathlib import Path

SUBDIRS = [
    "01_文案与资料",
    "02_原始干声_只读勿改",
    "03_成品音频与字幕",
    "04_电影素材与BGM/00_用户自备正片_放入此处",
    "04_电影素材与BGM/00_包装卡片与过门",
    "04_电影素材与BGM/01_配乐与音效_免版权",
    "04_电影素材与BGM/02_精选配乐曲库",
    "04_电影素材与BGM/03_官方海报与史料",
    "05_剪映导出与样片/00_音色与配乐盲听样片",
    "05_剪映导出与样片/视频封面成品",
    "05_剪映导出与样片/小红书图文成品",
]


def init_episode(root: Path, episode: str, dry_run: bool = False) -> Path:
    ep_dir = root / episode
    state_path = ep_dir / "01_文案与资料" / "episode_state.json"
    ledger_path = ep_dir / "01_文案与资料" / "clip_usage_ledger.csv"

    if dry_run:
        print(f"[DRY RUN] Would create episode at: {ep_dir}")
        for rel in SUBDIRS:
            print(f"  + {ep_dir / rel}")
        print(f"  + {state_path}")
        print(f"  + {ledger_path}")
        return ep_dir

    for rel in SUBDIRS:
        (ep_dir / rel).mkdir(parents=True, exist_ok=True)

    if not state_path.exists():
        state = {
            "episode": episode,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "stages": {
                "script": "pending",
                "search": "pending",
                "music": "pending",
                "edit": "pending",
                "sub": "pending",
                "review": "pending",
                "publish": "pending",
            },
            "locked_acts": [],
            "notes": [],
        }
        state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    if not ledger_path.exists():
        ledger_path.write_text(
            "act,shot_id,source_file,src_in_s,src_out_s,timeline_in_s,timeline_out_s,srt_idx,note\n",
            encoding="utf-8-sig",
        )

    print(f"[OK] CineCut episode initialized: {ep_dir}")
    print(f"     State file : {state_path}")
    print(f"     Clip ledger: {ledger_path}")
    return ep_dir


def main():
    parser = argparse.ArgumentParser(description="Initialize a standardized CineCut episode workspace.")
    parser.add_argument("--root", required=True, help="Parent project root folder (e.g., D:/video/channel)")
    parser.add_argument("--episode", required=True, help="Episode directory name (e.g., EP02_NEON)")
    parser.add_argument("--dry-run", action="store_true", help="Print planned paths without creating files")
    args = parser.parse_args()
    init_episode(Path(args.root), args.episode, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
