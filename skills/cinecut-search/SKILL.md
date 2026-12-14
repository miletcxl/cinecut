---
name: cinecut-search
description: >-
  Source copyright-safe stock footage, official trailers, clean stills, and exact
  movie clips without VPN; generate timecoded contact sheets for eye-level and
  clean-frame selection; enforce visual verification and a zero-reuse clip ledger.
  Use when user says "cinecut:search", "cinecut-search", asks to find footage,
  posters, movie stills, or extract clean clips from films.
---

# CineCut: Search（免 VPN 素材搜集、精准抽帧与零重复台账）

解决长视频素材的三大噩梦：**找片靠蒙、爬虫下错图、同镜头反复重播**。

免 VPN 36 站实测白名单与死站避坑表见：[references/sites_no_vpn.md](./references/sites_no_vpn.md)。

## 4 步标准化流程

1. **按需求直奔免 VPN 实测白名单**
   - 查台词对应时间点：`33台词`、`找台词`、`PlayPhrase.me`；
   - 官方预告与高清海报/剧照：`Bilibili` 官方号、`豆瓣电影`、`MovieStillsDB`；
   - 免版权空镜（B-Roll）与音效：`Mixkit Video`、`Coverr`、`Freesound`；
   - **长镜头 / 无字特写最优解**：优先使用用户放在 `04_电影素材与BGM/00_用户自备正片_放入此处/` 的正版高清片源自行定位裁切，画质与无字纯净度远胜预告片。
2. **先抽联系表，再肉眼选帧（绝不盲切）**
   - 使用自带脚本批量把候选视频抽成带精确 `HH:MM:SS` 时间码的联系表（Contact Sheet，就是把视频每隔几秒截一张缩略图拼成大图）：

```bash
python ~/.agents/skills/cinecut-search/scripts/make_contact_sheet.py sheet --input "<电影或预告.mp4>" --output "<联系表.png>" --interval 4.0 --cols 5
```

   - **必须亲自打开图片肉眼看**，确认：无外挂硬字幕、无电视台/UP 主水印、无底部残字、人物眼神/表情和旁白情绪吻合、画面构图安全无血腥。
3. **精确裁切并登记“零重复镜头台账”**
   - 确定入出点后用同一脚本无损感精切成 24fps 统一规格片段：

```bash
python ~/.agents/skills/cinecut-search/scripts/make_contact_sheet.py clip --input "<母片.mp4>" --start 00:12:34.5 --duration 6.5 --output "<切片.mp4>"
```

   - 立刻把 `source_file, src_in_s, src_out_s, srt_idx` 记入 `01_文案与资料/clip_usage_ledger.csv`。
4. **图片与海报铁律：下完必看，绝不盲用**
   - 搜索引擎/自动脚本抓回的海报和周边图**极易混入错图**（例如搜 `Substance` 下成化学教材、搜 `Hoodie` 下成拼音表或低分辨率带水印图）。
   - **每一张要进正片或封面的外部图片，必须先实际查看图像内容与像素尺寸**，确认无误再入库。

## 验收清单

- [ ] 脚本访问国内直连站时显式清空代理环境变量（`ProxyHandler({})`），0 字节浪费代理流量
- [ ] 所有精选切片均经联系表肉眼确认：无水印、无双语残字、无开头/结尾黑帧
- [ ] 所有海报/史料照片均与事件年份对齐（讲 2012 年的真人不用 2024 年的近照或演员剧照冒充）
- [ ] `clip_usage_ledger.csv` 已登记全部切片，同幕内 0 重复区间
