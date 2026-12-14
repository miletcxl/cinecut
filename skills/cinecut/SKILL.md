---
name: cinecut
description: >-
  End-to-end orchestration workflow for cinema essays and long-form film videos
  (script, no-VPN footage search, voice & music mixing, paced editing & 4K QSV
  mastering, magazine-style subtitles, blind multi-perspective review, and
  Bilibili/Xiaohongshu cover & publishing). Use when user says "cinecut",
  "启动 cinecut", starts a new video episode, or wants to run the full film
  editing pipeline.
---

# CineCut 总控工作流

CineCut 是一套面向**影视深度长视频 / 视频论文（Video Essay）**的 7 阶段稳定流水线。平时可以单独点名任意子技能，开新的一期时从这里按顺序推进。

## 新建一集（Quick Start）

先运行初始化脚本，一键生成标准目录树和单集进度台账（`episode_state.json`）：

```bash
python ~/.agents/skills/cinecut/scripts/init_episode.py --root "<项目根目录>" --episode "EP02_示例主题"
```

标准目录结构：
- `01_文案与资料/`：定稿文案、史实核查表、分镜施工表
- `02_原始干声_只读勿改/`：原始录音文件（**永远只读，禁止覆盖**）
- `03_成品音频与字幕/`：精修人声、混音 WAV、SRT 与 4K ASS 字幕
- `04_电影素材与BGM/`：官方预告、自备正片、精选切片、配乐库
- `05_剪映导出与样片/`：分幕粗剪、4K 终版、双平台封面成品

## 7 阶段路由表

按当前卡在哪一步，只加载对应的子技能（保持上下文干净）：

| 阶段 | 口令 / Skill | 核心输入 → 核心产出 |
|---|---|---|
| 1. 文案与史实 | `cinecut:script` (`cinecut-script`) | 选题想法 → 反流水账定稿文案 + 留白标注 + 史实核对表 |
| 2. 素材与抽帧 | `cinecut:search` (`cinecut-search`) | 定稿文案 → 免 VPN 素材 + 联系表选帧 + 零重复镜头台账 |
| 3. 声学与配乐 | `cinecut:music` (`cinecut-music`) | 原始干声 + 配乐 → 盲听定音色 + 侧链闪避 `-16 LUFS` 终混音轨 |
| 4. 节奏与 4K 渲染 | `cinecut:edit` (`cinecut-edit`) | 分镜切片 + 音轨 → 四档变速粗剪 + 7 类动效 + 4K QSV 去颗粒母版 |
| 5. 字幕与烧录 | `cinecut:sub` (`cinecut-sub`) | 音频 + SRT → 落音精校（不抢跑/不叠字）+ 4K 矢量样式 C 暗金字幕 |
| 6. 独立盲审 | `cinecut:review` (`cinecut-review`) | 粗剪或 4K 成片 → 信息隔离真看真听体检 + P0/P1/P2 清单 + 三视角打分 |
| 7. 封面与发布 | `cinecut:publish` (`cinecut-publish`) | 4K 成片 + 候选剧照 → 竞品调研 + 去营销号标题 + B站/小红书独立多比例封面与发布包 |

## 全程不可逾越的 5 条红线

1. **原始干声永不覆盖**：所有降噪/修音/补录拼接只输出到 `03_成品音频与字幕/`。
2. **肉眼看图、亲耳听音**：绝不盲信爬虫下回来的图或纯代码日志；关键画面必抽联系表肉眼核对，关键转场必切 15–20 秒音频实听。
3. **零重复镜头 + 绝不提前剧透**：同一母片片段同幕内绝不复用第二次；关键词/反转画面严格卡在旁白念到前后 `±0.3s` 才出现。
4. **分幕增量验证，先锁定再合大盘**：每完成一幕先做小范围审查并锁定，不要等到 25 分钟全拼完才发现前两分钟翻车。
5. **发布前必须走盲审**：最终成片在上传平台前，必须通过 `cinecut:review` 独立隔离盲审确认无叠字、无抢跑、无爆音。
