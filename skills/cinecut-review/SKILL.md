---
name: cinecut-review
description: >-
  Run strict information-isolated blind video reviews (frame contact sheets, 4K
  subtitle crops, audio ear-check clips, P0/P1/P2 rough-cut defect lists, and
  3-perspective final scoring across general viewer, cinephile, and cold passerby).
  Use when user says "cinecut:review", "cinecut-review", asks to QA a rough cut,
  check sync/subtitles, or run an independent blind review.
---

# CineCut: Review（信息隔离独立盲审与质检返工）

自己剪完片子最容易“灯下黑”。本技能用**严格隔离的只读证据包 + 独立评审视角**，专抓叠字、抢跑、重播、闷场和穿帮。

分幕排雷模板与三视角盲审 Prompt 见：[references/blind_review_templates.md](./references/blind_review_templates.md)。

## 4 步执行流程

1. **先用脚本一键生成只读质检包（真看帧、真听音）**
   - 把所有抽帧联系表、4K 底部字幕 100% 局部放大图、分段音频切片与 `ffprobe / ebur128` 指标全部输出到临时隔离目录（不污染项目文件夹）：

```bash
python ~/.agents/skills/cinecut-review/scripts/extract_qa_bundle.py --video "<待审成片.mp4>" --out-dir "<Temp隔离目录>" --interval 12.0 --audio-segments 6
```

2. **分场景选评审模式**
   - **分幕粗剪审查（按幕锁定前必跑）**：重点按 **P0（必须立刻返工）/ P1（建议优化）/ P2（锦上添花）** 输出精确到秒的缺陷表：
     - **P0 致命伤**：字幕双语叠字、提前 3–5 秒剧透、同幕重复镜头、画风违和假替身空镜、音画明显脱节/爆音/拼接黑帧。
   - **终版三视角盲审（全片 4K 导出后发片前必跑）**：派给**另一个独立模型或干净只读子代理**，严格禁止其读取项目里的任何历史稿件、复盘或台账，只给成片路径与 [references/blind_review_templates.md](./references/blind_review_templates.md) 里的三视角评测指令：
     1. **普通影视区观众**（顺不顺、眼累不累、会不会三连）；
     2. **资深影迷**（审美格调、镜头与配乐品味、史实严谨度）；
     3. **首页纯路人**（前 15 秒 / 35 秒 / 3 分钟留存，具体在哪一秒最可能划走）。
3. **强制实证原则**
   - 任何评分和吐槽**必须附具体时间码与看到/听到的实证**；严禁客套吹捧或空洞黑话。
4. **闭环返工与复验**
   - 只修真实存在的 P0 与高价值 P1，不为了“改动而改动”；修完后只针对改动时间窗重新抽帧/切音复验通过，即锁定交付下一环。

## 验收清单

- [ ] 盲审员全程只读成片，0 接触历史稿件、台账或作者意图说明
- [ ] 所有临时抽帧/音频切片仅写在 `Temp` 目录，项目文件零污染
- [ ] 技术硬指标已实测核对（分辨率、24fps、总时长、`-16 LUFS` 响度、无破音）
- [ ] P0 缺陷已 100% 清零并经局部抽帧/音频复验确认
