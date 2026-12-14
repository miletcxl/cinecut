---
name: cinecut-publish
description: >-
  Research real platform breakout covers, write non-clickbait titles respecting
  Bilibili/Xiaohongshu length limits, design independent multi-ratio covers
  (16:9, 4:3, 3:4) with UI-badge safe-zone feed simulations, and prepare
  platform-compliant descriptions, tags, and 48h post-launch checks. Use when
  user says "cinecut:publish", "cinecut-publish", asks for video titles, covers,
  posting copy, tags, or launch strategy.
---

# CineCut: Publish（竞品调研、去营销号标题与跨平台封面发布）

解决深度长视频最容易翻车的最后一公里：**好片子配错封面/标题没人点、拿横图硬裁竖图被平台角标挡字、或踩外站/字数红线**。

B 站与小红书实测视觉规律、字数红线及发后 48h 体检表见：[references/platform_cover_and_copy.md](./references/platform_cover_and_copy.md)。

## 5 步执行流程

1. **先看同类真实数据，绝不拍脑袋做封面**
   - 区分**新人极少投稿爆款**（通常更亮、暗部约 `18%–40%`、靠强情绪主角脸拦路人）vs **成熟大 UP**（有个人招牌滤镜，才压得住 `80%` 纯黑底）。
   - 新人冷启动铁律：**别一片死黑只扔一个 Logo**；全图控 2–3 种强色、左上角留极简频道短线刊头、封面只放 **4–6 个大字** 补画面意思，绝不把标题整句复制粘贴到封面上。
2. **去营销号标题工坊（按平台硬上限分写）**
   - **B 站**：前 **14–16 字** 决定手机首页生死，总字数 `26–32 字`，频道名【系列名】放**最末尾**；拒绝“震惊 / 掀翻 / 炸裂”等廉价词，用具体反差或讨论感提问。
   - **小红书**：硬上限 **20 字**（超 1 字直接发不出），用痛点共鸣或反差短句。
3. **多比例独立排版，严禁硬裁**
   - **B 站**：独立做 `1920×1080`（16:9 PC 端）与 `1600×1200`（4:3 手机双列），核心文字与主体彻底避开**右下角时长条（`22%×15%`）**与**左下角播放数条（`42%×11%`）**。
   - **小红书**：优先做 `1242×1660`（3:4 竖版，手机双列占位面积最大），并善用平台**「PK 封面」**跑两套方案自动 AB 测试；若发连滑图文，第 2–3 页放互动问答反转拉滑完率。
4. **上传前必跑信息流缩略图实测（含 UI 遮挡 + 180px 极限缩图）**

```bash
python ~/.agents/skills/cinecut-publish/scripts/preview_platform_feed.py --cover-16x9 "<16x9.jpg>" --cover-4x3 "<4x3.jpg>" --cover-3x4 "<3x4.jpg>" --title "<视频标题>" --duration "25:45" --output "<信息流模拟总览.png>"
```

5. **跨平台差异化发布包 + 发后 48 小时纪律**
   - **B 站**：核对传的是 **4K 终版**而非旧留底；简介写清开篇钩子 + 精确章节时间轴 + `中文名 - 英文名 (年份)` 片单与配乐清单；填满 10 个标签。
   - **小红书**：正文用**痛点共鸣开头**（300–450 字清爽分段），**0 外站引流词**防限流；选 6–8 个精准垂类标签。
   - **发后 48 小时**：先不盲目花钱推流，立刻发置顶互动评论 + 4–5 条克制引导弹幕；48h 后看真实点击率（CTR）和前 30 秒留存，决定换备用封面还是小额定向相似 UP 主粉丝测试。

## 验收清单

- [ ] 封面已跑过模拟信息流与 `180px` 极限小图测试，0 UI 角标遮挡、0 抠图啃边
- [ ] B 站 16:9 与 4:3 分开上传、确认选中 4K 终版 MP4（核对文件大小）
- [ ] 小红书标题 `≤ 20 字`、正文 0 违禁外站词、已开启「PK 封面」或备好 3:4 竖版封面
- [ ] 发片后 10 分钟内完成置顶互动评论与首轮引导弹幕
