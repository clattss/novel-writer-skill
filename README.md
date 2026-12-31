# NovelFlow v1.10 · 长篇小说创作 Skill 与剧情树引擎

一套**全程在 Agent 内一体化运转**的长篇小说创作系统。核心理念：**情节永远在先，技法永远匹配情节；基础设定装在大卡里喂给 Agent，纯净剧情分叉树画给作者掌控全局。**

> 本版本为 **v1.10** 全新基线版本：彻底移除脱离 Agent 的外部网页工作台与僵化旧小卡，改由**公开透明可改写的底层基座 + 单文件作品大卡 + 写前/写后联动剧情树 + 本地可折叠规划单**组成完整闭环。

---

## 目录结构

```text
.
├── base/
│   └── FOUNDATION.md      # 公开透明、可自由改写的 Skill 底层基座（零暗箱、零埋坑）
├── works/
│   └── _TEMPLATE.md       # 单文件作品大卡标准模板（世界观/红线/Character/脉络/伏笔/锚点）
├── styles/
│   └── _TEMPLATE.md       # 可插拔 Style（视角/笔法/节奏密度）小卡模板
├── frameworks/
│   └── _TEMPLATE.md       # 可插拔 Framework（叙事结构/氛围/关系博弈）小卡模板
├── scripts/
│   └── novelflow.py       # 零依赖 Python 引擎（拆槽/规划单/树图/装配/脱壳/扫雷/回写）
├── SKILL.md               # Agent 协作协议（v1.10）
└── .gitignore             # 严格隔离所有私人小说大卡、正文与本地运行时文件
```

---

## 核心特性

1. **公开透明的底层基座（`base/FOUNDATION.md`）**
   - 所有默认写作底线、防越权规则、角色发言三重 IF、出稿扫雷词表全部明文写出，使用者可逐条审阅，也可以直接修改变成自己的专属 Skill。
   - 底层基座默认在后台常驻生效，不塞进剧情树刷屏。
2. **大卡给 Agent，树图给导演**
   - **作品大卡（`works/`）**：一本书维护一个单文件大卡，内置世界观、红线、人物设定（`Character`）、连贯脉络与活跃伏笔，拆槽后直接挂载喂给 Agent，防止跨章失忆吃书。
   - **写前 / 写后双树图**：每章写前与写后均生成「主干折叠 + 因果连线 + 本章展开」的纯净 Mermaid 剧情分叉树（只看情节因果与伏笔影响），同时自动维护一份「全书完整总树.md」随时检索。
   - **可折叠节点直连修改**：本地章节规划单使用原生 `<details>` 折叠每个情节挂了什么 `Character` / `Style` / `Framework` 与拍法；你在编辑器里点开改完保存，Agent 立即读取同一文件执行。
3. **摄影指导 + 双节奏 + 一键脱壳与扫雷**
   - 自动记录近期章节用过的视角与节奏，避免长篇写成单一流水账，按情节主动建议切换拍法；
   - 支持逐节探索推进与整章直出 + 单节局部重拍；
   - 审稿版清晰标出每节拍法切换，定稿用 `strip` 一键脱壳为纯净正文，并用 `audit` 自动扫雷。

---

## 双仓库隐私隔离

本公共仓库已通过 `.gitignore` 严格忽略所有私人作品文件（`works/*` 中仅追踪 `works/_TEMPLATE.md`，并忽略 `.runtime/` 及私人章节/决策草稿）：
- 本地使用时，直接把你的私人作品大卡放进 `works/` 即可拆槽运行；
- 推送本公共仓库时不会泄露任何私人小说设定与正文。

---

## 快速上手（零外部依赖，支持 Windows / macOS / Linux）

```bash
# 1) 查看当前基座、小卡与作品
python scripts/novelflow.py list

# 2) 把单文件作品大卡拆入运行卡槽（自动提取全部 Character 小卡与活跃伏笔）
python scripts/novelflow.py unpack works/你的书名_作品大卡.md --work 你的书名

# 3) 生成本章可折叠规划单（内含纯净写前剧情树骨架 + 各节点可展开挂卡区）
python scripts/novelflow.py plan-init --work 你的书名 --chapter 第1章

# 4) 按规划单（或指定单个节点局部重拍）精准装配 Agent 上下文
python scripts/novelflow.py assemble --work 你的书名 --plan .runtime/works/你的书名/plans/第1章.md
python scripts/novelflow.py assemble --work 你的书名 --plan .runtime/works/你的书名/plans/第1章.md --node B2

# 5) 审稿版一键脱壳成纯净定稿正文 + 自动扫雷
python scripts/novelflow.py strip draft.md --out clean.md
python scripts/novelflow.py audit clean.md --work 你的书名

# 6) 写后记录本章落笔状态并刷新全书剧情树，必要时反向打包回单文件大卡
python scripts/novelflow.py record --work 你的书名 --chapter 第1章 --summary "本章实际推进摘要" --perspective "第一人称" --add-thread "新埋伏笔名"
python scripts/novelflow.py tree --work 你的书名 --chapter 第1章
python scripts/novelflow.py pack 你的书名 --out works/你的书名_作品大卡.md
```
