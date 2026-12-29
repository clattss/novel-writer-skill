# NovelFlow · 通用小说三槽写作 Skill 与可视化卡片工作台

一套兼顾 **Agent 精准执行** 与 **人类可视化调试** 的模块化小说创作引擎，采用 **ComfyUI LoRA 管理器 + 工作流** 思路设计。

## 为什么做这套系统？
- **告别臃肿静态提示词**：不同章节、甚至同一章不同场景需要不同文风，把所有要求塞进一份大文档必然互相打架、AI 腔反复回潮。
- **三槽物理隔离**：
  1. **顶槽 · 作品大卡（`works/`）**：一本书 = 1 个单文件大卡片，内置 `scripts/slot_engine.py` 按 `<!-- @SLOT:... -->` 标签**自动拆入运行卡槽**，写完可反向打包回单文件。
  2. **中槽 · 情节框架（`frameworks/`）**：沉淀跨作品复用的写作经验与质检门槛（三重 `IF`、留白 `IF`、出稿扫雷、多线交错、风貌展开）。
  3. **底槽 · 文风卡片（`styles/`）**：按幕动态切换的独立文风模块，随时加卡不重构旧文档。
- **人类可视化调试工作台（`studio/index.html`）**：像 ComfyUI LoRA 管理器一样浏览、开关、调节权重、编辑卡片，编排本章每一幕使用的文风/人物/框架组合，并一键导出给 Agent 的精准装配包。

## 双仓库隐私隔离方案
本公共仓库已通过 `.gitignore` 严格忽略所有私人作品文件（`works/*` 中仅追踪 `works/_TEMPLATE.md`）：
- 将你的私人小说仓库（存放 `xxx_作品大卡.md`、设定文档与正文）单独建为 **Private 仓库**；
- 本地使用时，只需把你的单文件大卡放进 `works/` 即可直接拆槽或拖进工作台，推送本公共仓库时**绝对不会泄露任何私人小说设定**。

## 快速开始

### 1. 直接打开可视化工作台（零依赖）
- **纯浏览器离线打开**：直接双击打开 `studio/index.html`，支持拖入/导入任意单文件大卡 `.md` 自动拆槽、调卡、编排章节工作流与导出。
- **桌面端联动本地文件读写**：
  ```bash
  python3 scripts/serve_studio.py --port 8765
  # 浏览器访问 http://127.0.0.1:8765
  ```

### 2. 命令行自动拆卡与按幕装配
```bash
# 1) 把单文件作品大卡自动拆入卡槽（并自动抽出所有人物小卡）
python3 scripts/slot_engine.py unpack works/你的作品_作品大卡.md

# 2) 按当前这一幕的需求装配三槽上下文
python3 scripts/slot_engine.py assemble \
  --work 你的作品 \
  --slots META,TIMELINE,ANCHORS \
  --characters 主角名,配角名 \
  --styles daily-fast \
  --frameworks dialogue-if,anti-ai-audit

# 3) 改完小卡后反向打包回单文件大卡
python3 scripts/slot_engine.py pack 你的作品 --out works/你的作品_作品大卡.md
```
