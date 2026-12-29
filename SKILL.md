---
name: novel-writer
description: >-
  通用小说三槽插拔式写作引擎（作品大卡槽 + 情节框架槽 + 文风卡片槽）。
  当用户进行长篇小说创作、续写、改写、世界观管理、大卡自动拆槽或可视化工作流编排时激活。
  支持单文件作品大卡自动拆入卡槽、按幕动态切换文风切片与情节框架，彻底消除大段文风提示词的串味与 AI 腔。
---

# NovelFlow · 通用小说三槽插拔式写作 Skill

本技能放弃臃肿、易冲突的静态“大段文风提示词”，采用 **【单文件作品大卡自动拆槽】 + 【情节框架槽】 + 【文风卡片槽】** 三槽解耦架构，实现“换作品只需换一张大卡，换文风只需切一张卡片，永不重构旧文档”。

---

## 第一步：全局硬底线（极薄，不与任何文风冲突）

1. **现代/语境真实用词**：日常物品与表述必须符合作品时代与真实人类口语（现代都市用外卖/打包盒/饭盒，严禁误用`食盒`等古风怪词），严禁 AI 旁白套话（如`这念头刚冒出来，我自己先觉得荒唐`）。
2. **严禁大纲直出与打破第四面墙**：
   - 绝对禁止正文中出现“第几章”等章回编号；
   - 严禁把作者大纲、聊天讨论或后台设定分析直接写进台词或旁白；要么直接不写，要么还原成正常人物反应与自然场景。
3. **角色发言“三重 IF”与未知人物“留白 IF”**：详见 `frameworks/dialogue-if.md`，凡角色开口必过三关，未明说人设一律留白或沿用前文规律。

---

## 第二步：自动拆卡与三槽装配工作流

### 1. 自动拆入作品大卡（单文件管理）
当用户提供或指定一本作品的单文件大卡（`works/<作品名>.md`）时，运行内置引擎自动按 `<!-- @SLOT:... -->` 标签拆入运行卡槽：

```bash
python3 scripts/slot_engine.py unpack works/<作品名>.md
```

大卡内含 6 个标准槽位：
- `META`：作品总纲与绝对红线
- `TIMELINE`：连贯剧情脉络与当前进度
- `WORLD`：世界观设定与后台暗设（严禁提前剧透项）
- `CHARACTERS`：人物档案、性格规律、说话边界与留白项
- `ANCHORS`：本书专属定稿原文切片与私有禁词表
- `ROADMAP`：后续推进路线与伏笔

### 2. 按幕装配三槽（只加载本幕需要的卡片，物理隔离防串味）
根据当前这一幕的需要，从 **底槽（文风卡）** 与 **中槽（情节框架）** 中选取对应卡片，用脚本一键拼装出干净上下文（或按需只读取对应 `.md`）：

```bash
python3 scripts/slot_engine.py assemble \
  --work <作品名> \
  --slots META,TIMELINE,CHARACTERS,ANCHORS \
  --styles daily-fast \
  --frameworks dialogue-if,anti-ai-audit
```

### 3. 写完反向打包回单文件大卡
更新完剧情进度或新增角色设定后，可一键反向合回用户的单文件大卡：

```bash
python3 scripts/slot_engine.py pack <作品名> --out works/<作品名>.md
```

---

## 第三步：三槽卡片索引

### 底槽：跨作品通用文风卡片（`styles/`）
| 卡片 ID | 适用场景 | 文件 |
| :--- | :--- | :--- |
| `daily-fast` | 日常快读（以静制动短句、极简神态、少比喻） | `styles/daily-fast.md` |
| `sensory-pain` | 痛觉、伤势与高密度生理写实 | `styles/sensory-pain.md` |
| `consciousness` | 意识流与深层自我动摇内省 | `styles/consciousness.md` |
| `third-person` | 第三人称客观镜头、配角视角与暗线侧写 | `styles/third-person.md` |
| `forum-street` | 论坛体、街头常态与都市/异域风貌展开 | `styles/forum-street.md` |

### 中槽：跨作品情节框架与校验经验（`frameworks/`）
| 卡片 ID | 适用场景 | 文件 |
| :--- | :--- | :--- |
| `dialogue-if` | **常驻必选**：发言三重 IF + 未知人物留白 IF | `frameworks/dialogue-if.md` |
| `anti-ai-audit` | **出稿必查**：AI 怪词黑名单与正反例扫雷清单 | `frameworks/anti-ai-audit.md` |
| `multi-thread` | 单章多线交错推进与自然转场框架 | `frameworks/multi-thread.md` |
| `world-immersion` | 新城区/异世界风貌优先展开框架 | `frameworks/world-immersion.md` |
| `friction-bond` | 规则碰撞、博弈互动与克制情感推进框架 | `frameworks/friction-bond.md` |

---

## 第四步：人类可视化调试工作台（ComfyUI LoRA 风格）

本仓库内置可视化卡片工作台 `studio/index.html`（直接用浏览器打开即可离线使用，或运行 `python3 scripts/serve_studio.py` 联动本地目录读写）：
- 像 ComfyUI LoRA 管理器一样浏览、开关、调节权重与编辑每一张文风卡、情节框架与人物卡；
- 支持拖入单文件作品大卡自动拆槽、分幕编排本章节使用的卡片组合，并一键导出装配后的 Agent 指令或反向导出更新后的大卡 `.md`。
