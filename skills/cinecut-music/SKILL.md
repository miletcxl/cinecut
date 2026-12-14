---
name: cinecut-music
description: >-
  Diagnose narration acoustics, design radio-grade voice polish, curate tasteful
  music beds (City Pop, K-Pop/J-Pop instrumentals, NYC Jazz, Dream Pop, Solo
  Piano), and run broadcast-standard mixing (-16 LUFS, vocal-pocket EQ, sidechain
  ducking, takeover silence automation). Use when user says "cinecut:music",
  "cinecut-music", asks to fix voice sound, choose BGM, or mix video audio.
---

# CineCut: Music（干声精修、高品味配乐与广播级混音）

把“干巴巴的屋里录音 + 乱糊的免版权音乐”变成**深夜电台 × 暗色美术馆**电影听感。

干声诊断指标、成熟剪刀手品味歌单与版权避坑规则见：[references/taste_playlist_and_mix.md](./references/taste_playlist_and_mix.md)。

## 5 步执行流程

1. **先体检干声，绝不盲目套滤镜**
   - 运行体检命令测响度（`LUFS`，衡量人耳实际听感响不响的国际标准，B 站舒适值约 `-16 LUFS`）、峰值与 `220–500Hz` 小房间盒感占比：

```bash
python ~/.agents/skills/cinecut-music/scripts/mix_broadcast_audio.py inspect --input "<原始干声.wav>"
```

   - 若多段录音或补录存在音色断层（例如头尾齿音偏亮、中频发闷），先拉平频谱差异，**严禁直接大降调变声**。
2. **先出 35 秒 A/B/C/D 盲听样片拍板**
   - 选片头前 35 秒输出 3–4 档音色/曲风对比样片（自然微暖 / SM7B 电台沉稳 / 微沉半格 / 不同曲风），让创作者亲耳拍板后再全片套用，**禁止不试听直接全片盲混**。
3. **高品味配乐排布（重在克制与留白）**
   - **黄金 15–25 秒法则**：名曲优先用前奏/纯伴奏（Instrumental）铺在片头、章节过门和片尾年表；口播底乐绝不放带原唱人声的副歌抢台词。
   - **年代与情绪对齐**：每幕根据时代与题材切换风格；遇到**电影原片接管、悬念笑点、特殊声音巧思（如冰箱嗡鸣、VHS 急停）**，底乐必须 **100% 抽净留白**。
4. **一键执行广播级自动化混音**
   - 按 JSON 配置表跑自动化混音脚本（内置 `7.5kHz` 黑胶感低通 + `350–3200Hz` `-3dB` 人声避让槽 + 侧链闪避 `-4.5dB` 防字缝抽吸 + 双遍 `-16.0 LUFS / -1.0 dBTP` 归一化 + 零采样飘移锁死）：

```bash
python ~/.agents/skills/cinecut-music/scripts/mix_broadcast_audio.py mix --voice "<人声主轨.wav>" --plan "<mix_plan.json>" --output "<成品混音.wav>" --qa-dir "<耳审切片目录>"
```

5. **强制亲耳抽检关键转场**
   - 脚本会自动在每个音乐切换点、原片接管点和包袱静音点切出 15–20 秒 `.mp3`，逐段听审确认无爆音、无底乐抢词、无拼接咔哒声。

## 验收清单

- [ ] 原始干声文件 100% 只读未改动
- [ ] 全片综合响度落在 `-16.0 ± 0.5 LUFS`，真峰值 `≤ -1.0 dBTP`
- [ ] 成品混音采样点数与目标视频时长误差 `= 0ms`（绝不越播越音画不同步）
- [ ] 每一处原片接管与声音包袱均完成底乐抽空与顺滑淡入淡出
- [ ] 商业曲目若涉及激励/商单，已提前通过前奏/纯伴奏截取或私密稿自测版权识别
