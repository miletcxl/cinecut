---
name: cinecut-sub
description: >-
  Audit SRT subtitle drop-off sync against voice waveforms (prevent premature
  cuts), protect burned-in bilingual movie dialogue from double-subtitling, and
  generate 4K native Style C vector ASS subtitles (SourceHanSerifSC Bold with
  restrained antique-gold keyword highlights and centered hairline). Use when
  user says "cinecut:sub", "cinecut-sub", asks to style, calibrate, or burn
  subtitles.
---

# CineCut: Sub（字幕落音校准与 4K 杂志级样式 C 烧录）

管好决定观众阅读舒适度的三件事：**不抢跑切句、不和原片双语叠字、4K 下像电影画册一样高级好读**。

样式 C 精确像素参数与关键词高亮品味法则见：[references/style_c_typography.md](./references/style_c_typography.md)。

## 4 步执行流程

1. **先做波形落音体检（消灭“话还没说完字就切了”）**
   - 拿着干声主轨 WAV 和初版 SRT 运行体检，抓出所有**切在响度 `> -36 dBFS` 尾音里的抢跑行**、以及跨幕接缝行：

```bash
python ~/.agents/skills/cinecut-sub/scripts/srt_to_style_c_ass.py audit --srt "<全片字幕.srt>" --voice "<人声主轨.wav>"
```

   - **落音校准铁律**：只动确实切在声音里的异常边界（往后推到真正静音谷 `< -42 dBFS` 落音 + `160ms` 处，或贴齐下一句张口前），**不要破坏原本已经踩准静音谷的好边界**。
2. **剔除原片双语接管段，防叠字**
   - 凡是画面已经自带原片双语台词的接管段，在烧录用 SRT（`防叠字成片版.srt`）中必须让位清空，只在纯文字存档版（`完整文字存档.srt`）保留。
   - 同时核对每一条字幕均**不跨分幕接缝（Act Seam）**，确保后续分幕并行 4K 烧录零丢失。
3. **生成 4K 原生矢量样式 C 字幕（`.ass`）**
   - 自动给片名《》、专名、关键数字/品牌加暗金高亮（**每行最多亮 2 个词，克制才高级**），超长行自动按字体实测宽度微缩字号防换行错乱：

```bash
python ~/.agents/skills/cinecut-sub/scripts/srt_to_style_c_ass.py build --srt "<防叠字成片版.srt>" --output "<4K样式C.ass>" --keywords "<可选高亮词表.json>"
```

   - 若要分幕并行 4K 渲染，传 `--split-manifest "<acts_manifest.json>"` 同步生成各幕本地时间轴 `.ass`。
4. **抽帧实看 3 类极限场景**
   - 在烧录前先抽 3 帧测试图肉眼检查：① 最长一句是否单行不贴边；② 带右下角电影出处角标时字幕顶部是否高于安全线不压角标；③ 原片双语接管时刻是否 0 叠字。

## 验收清单

- [ ] 波形体检无明显抢跑/提前切句（重点盯句尾带尾音和连句切点）
- [ ] 全片 0 条字幕跨越分幕接缝，原片双语时刻 0 叠字
- [ ] 单行暗金高亮词 `≤ 2` 处，全片高亮句比例克制在 `45%–65%`
- [ ] 4K 下底部安全线严守 `pos_y=2054`（视觉顶 `≥ 2000px`），不撞底部角标
