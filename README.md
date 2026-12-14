# CineCut

**一套面向影视深度长视频与视频论文（Video Essay）的 Agent Skills 全流程工作流。**  
An end-to-end suite of modular Agent Skills for long-form cinema essays & film video production — from anti-encyclopedia scripting and no-VPN footage sourcing to broadcast mixing, paced 4K QSV mastering, magazine-grade subtitles, blind multi-perspective QA, and cross-platform publishing.

---

## 为什么做这套技能？

把一条 20–30 分钟的影视深度长视频做到 4K 电影杂志质感，最容易踩的坑全在细节里：文案写成百科流水账、爬虫下错图、同镜头反复重播、干声像闷在纸盒里、音乐抢人声、字幕抢跑或与原片双语叠字、自己剪完“灯下黑”看不出硬伤、最后横图硬裁竖图被平台角标挡住大字。

**CineCut** 把一整套真实实战踩坑沉淀下来的方法论、实测参数表与通用 Python 自动化脚本，拆成了 **1 个总控入口 + 7 个独立专项 Skill**——平时可以按需单点召唤某一环（省上下文），开新的一期也能从头串到尾跑完整个闭环。

```mermaid
flowchart LR
    A["cinecut<br/>总控建集"] --> B["cinecut:script<br/>文案与史实"]
    B --> C["cinecut:search<br/>免VPN搜片与抽帧"]
    C --> D["cinecut:music<br/>干声精修与混音"]
    D --> E["cinecut:edit<br/>四档节奏与4K渲染"]
    E --> F["cinecut:sub<br/>落音校准与样式C字幕"]
    F --> G["cinecut:review<br/>隔离盲审与三视角打分"]
    G -->|P0返工| E
    G -->|通过| H["cinecut:publish<br/>多比例封面与跨平台发布"]
```

---

## 模块一览（1 总控 + 7 专项）

| Skill 目录 | 触发口令 | 解决什么问题 | 内置工具脚本 |
|---|---|---|---|
| [`skills/cinecut`](./skills/cinecut/SKILL.md) | `cinecut` / `启动 cinecut` | 一键建单集标准目录树、状态台账与全程 5 条红线调度 | `init_episode.py` |
| [`skills/cinecut-script`](./skills/cinecut-script/SKILL.md) | `cinecut:script` | 反百科人物弧光四步法、防 AI 味清单、原片留白标注、史实核查与合规分寸 | — |
| [`skills/cinecut-search`](./skills/cinecut-search/SKILL.md) | `cinecut:search` | 36 站免 VPN 直连白名单、时间码联系表选帧、肉眼验图防错图、零重复镜头台账 | `make_contact_sheet.py` |
| [`skills/cinecut-music`](./skills/cinecut-music/SKILL.md) | `cinecut:music` | 干声盒感体检、35s 盲听定音色、City Pop/K-Pop/爵士选曲、人声避让槽 + 侧链闪避 + `-16 LUFS` 终混 | `mix_broadcast_audio.py` |
| [`skills/cinecut-edit`](./skills/cinecut-edit/SKILL.md) | `cinecut:edit` | 四档视觉节奏变速箱、7 类暗色美术馆动效库、同幕零重复/不剧透红线、Intel QSV 并行 4K 去颗粒母版 | `render_4k_qsv.py` |
| [`skills/cinecut-sub`](./skills/cinecut-sub/SKILL.md) | `cinecut:sub` | 干声波形落音体检（消灭提前切句）、原片双语防叠字、4K 矢量样式 C（思源宋体 + 克制暗金关键词） | `srt_to_style_c_ass.py` |
| [`skills/cinecut-review`](./skills/cinecut-review/SKILL.md) | `cinecut:review` | 严格只读信息隔离盲审：分幕 P0/P1/P2 排雷 + 成片三视角打分（普通观众 / 资深影迷 / 首页路人） | `extract_qa_bundle.py` |
| [`skills/cinecut-publish`](./skills/cinecut-publish/SKILL.md) | `cinecut:publish` | 竞品封面量化调研、去营销号标题、B 站 `16:9+4:3` 与小红书 `3:4` 独立排版安全区模拟、发后 48h 体检 | `preview_platform_feed.py` |

---

## 快速安装

### 方式一：使用 `skills` CLI 一键安装（推荐）

```bash
npx skills add miletcxl/cinecut
```

### 方式二：手动克隆到全局 Skills 目录

适用于 Antigravity / Claude Code / Codex / Orca 等支持 `~/.agents/skills/` 发现机制的 Agent 环境：

```bash
git clone https://github.com/miletcxl/cinecut.git
# macOS / Linux
cp -r cinecut/skills/* ~/.agents/skills/

# Windows (PowerShell)
Copy-Item -Recurse -Force .\cinecut\skills\* "$env:USERPROFILE\.agents\skills\"
```

### 脚本运行环境依赖

文档与方法论零依赖即可生效；如需直接运行 7 个辅助 Python 脚本，需准备：
- **FFmpeg**（确保 `ffmpeg` 与 `ffprobe` 在系统 `PATH` 中；4K 硬件加速需支持 Intel `h264_qsv`，无核显可传 `--encoder libx264`）
- **Python 3.10+** 及基础音视频库：

```bash
pip install -r requirements.txt
```

- 推荐安装开源字体 **思源宋体（Source Han Serif SC）** 以获得最佳 4K 样式 C 字幕与封面杂志排版效果。

---

## 对话使用示例

安装后，在任意对话中直接用自然语言或口令唤起对应模块：

- **开新的一期**：`启动 cinecut，在 D:\video\MyChannel 下新建 EP02_NEON`
- **抽帧选干净镜头**：`用 cinecut:search 给这三部正片生成联系表，挑无字特写并登记镜头台账`
- **修干声与配乐混音**：`用 cinecut:music 体检原始干声，出 35 秒盲听样片后按 -16 LUFS 混音`
- **字幕校准与 4K 烧录**：`用 cinecut:sub 查一下抢跑切句，生成 4K 样式 C 暗金字幕`
- **发片前独立盲审**：`用 cinecut:review 对成片生成隔离质检包，并跑一轮三视角盲审`
- **双平台封面与发布**：`用 cinecut:publish 出 B 站 16:9/4:3 和小红书 3:4 独立封面，跑 180px 缩略图安全区自检`

---

## License

[MIT](./LICENSE)
