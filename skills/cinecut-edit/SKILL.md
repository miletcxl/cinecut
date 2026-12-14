---
name: cinecut-edit
description: >-
  Structure long-form film edits with a 4-gear visual pacing gearbox, dark
  museum-grade programmatic motion cards, zero-repeat & zero-spoiler rules, and
  parallel Intel QSV 4K de-grained mastering. Use when user says "cinecut:edit",
  "cinecut-edit", asks to plan storyboards, pace rough cuts, build visual cards,
  or render a crisp 4K video master.
---

# CineCut: Edit（四档节奏剪辑、动效库与 4K QSV 母版渲染）

彻底治好视频论文的三大通病：**乱切碎镜看得头晕、无实拍素材硬塞违和空镜、压成 1080p 发雾掉清晰度**。

四档节奏变速箱与 7 类暗色美术馆动效库详表见：[references/pacing_and_vfx_library.md](./references/pacing_and_vfx_library.md)。

## 5 步执行流程

1. **先定节奏档位，再写分镜施工表**
   - 切忌全片均长 2–3 秒乱切！正片主力放在 **讲故事档（`4–8s`）** 和 **解说动效档（`6–12s`）**；**快切档（`1.2–2.5s`）** 仅用于片头钩子或包袱，且连切最多 3 刀就回稳；高光片段交给 **原片接管档（`3.5–12s` 原速原声）**。
2. **严守 2 条剪辑红线**
   - **同幕零重复**：任何母片片段登记进台账后，同幕绝不复用（改裁剪/变速/错开 1 秒也不算新镜头）。
   - **声画强锚定 + 绝不提前剧透**：反转人名、片名、Logo 必须在旁白念到关键词前后 `±0.3s` 内才亮出，绝不提前 5 秒抢跑剧透；静音盲看也能看懂此刻在讲什么。
3. **无实拍或短素材太短时，调用 7 类暗色美术馆动效**
   - 统一底色深炭黑 `#0D0D0F`、保留电影原画幅 + `1px` 细灰框、暖米白字、唯一点缀暗金 `#C6AE82`，按 `24fps` 遵循**“动一次、停一下”**，绝不做花哨综艺花字。
   - **治 1–2 秒短素材不够长的绝招**：用 **C 暗房接触印样（Contact Sheet）**，同屏摆 2–3 格干净短镜，播完一格定格成胶片照片再挪焦点到下一格，彻底告别鬼畜循环和掉帧慢放。
4. **分幕增量粗剪与锁定**
   - 按 `00_片头 → 01_序幕 → 02_第一幕 → ... → 尾声` 分幕出粗剪；每一幕跑完 `cinecut:review` 并修完 P0 缺陷后即锁定，再推进下一幕。
5. **真 4K 去颗粒清晰化 + Intel QSV 并行封装**
   - 关掉厚重人为噪点颗粒（实测加噪点会吃码率、让画面发雾），改用轻锐化 + 影院暗角 + Lanczos 4K 缩放；**把矢量 ASS 字幕烧在 4K 缩放之后**（清晰度拉满且不被暗角压黑）：

```bash
python ~/.agents/skills/cinecut-edit/scripts/render_4k_qsv.py --manifest "<acts_manifest.json>" --audio "<广播级混音.wav>" --output "<4K成片终版.mp4>"
```

## 验收清单

- [ ] 全片帧率锁死 `24fps`、`video_track_timescale=24000`、色彩标签锁定 `bt709`
- [ ] `ffprobe` 实测每幕 4K 编码帧数与源分幕帧数 100% 严格一致
- [ ] 静音抽查每幕画面：无提前剧透、无画风违和空镜、无重复镜头、无硬切黑帧
- [ ] 成片总时长与混音 WAV 精准对齐，支持 `+faststart` 网络秒播
