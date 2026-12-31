---
name: novel-writer
version: "1.10"
description: >-
  NovelFlow v1.10 长篇小说创作引擎：透明可改写的底层基座 + 单文件作品大卡（供 Agent 挂载基础设定/人物/脉络）
  + 纯净剧情分叉树与可折叠节点规划（供人类导演把控因果与伏笔）+ 摄影指导式多视角技法匹配。
  当用户进行长篇小说构思、续写、局部重拍、剧情树梳理、设定拆槽或出稿扫雷时激活。
---

# NovelFlow v1.10 · 长篇小说创作协议

本 Skill 遵循 **「情节永远在先，技法匹配情节；大卡喂给 Agent，树图交给导演」** 的一体化协作架构，全程在 Agent 对话与本地工作区内闭环完成，不依赖外部独立网页工作台。

---

## 一、三层职责边界（严禁混杂）

1. **底层基座 · `base/FOUNDATION.md`（公开透明、可自由修改）**
   - 存放所有全局常驻底线（第一性原理、防越权、三重 IF + 留白 IF、去 AI 腔与扫雷基线）。
   - **永远默认生效**，但**绝不塞进剧情分叉树的节点里刷屏**；仅在树图旁标注一行 `Base: base/FOUNDATION.md`。
2. **作品大卡 · `works/<作品名>_作品大卡.md`（给 Agent 使用的基础设定源）**
   - 集中承载该作品的世界观、红线、人物档案（`Character`）、连贯剧情脉络、活跃伏笔（`THREADS`）、定稿原文锚点与私有禁词。
   - 写作前必须先用引擎拆槽并挂载，确保 Agent 严格绑定人物设定与前文事实，绝不失忆吃书。
3. **可插拔技法小卡 · `styles/` 与 `frameworks/`（按情节按需匹配）**
   - 所有小卡代表「作者看世界的不同方式」（视角距离 / 节奏密度 / 信息结构 / 社会切面 / 人物暗流）。
   - 面向人类展示时统一采用**中英结合标签**（如 `Character` / `Style` / `Framework` + 直观中文名）。

---

## 二、标准创作闭环（每章严格执行）

### 阶段 0：挂载大卡（首次开书或更新大卡后）
```bash
python scripts/novelflow.py unpack works/<作品名>_作品大卡.md --work <作品ID>
```
将大卡自动拆为独立设定槽位、独立 `Character` 小卡，并初始化/同步该作品的活态状态账本（章节历史、活跃伏笔、近期视角/手法记录）。

---

### 阶段 1：写前规划 —— 摄影指导 + 写前纯净剧情树（必须先拍板再写）

1. **双入口兼容**：
   - 若用户只给了一两句模糊灵感 → 先简短对齐本章核心事件与人物处境，把情节长实；
   - 若用户已给出完整细纲 → 直接顺着情节进入拍法匹配。
2. **摄影指导（防长篇变流水账）**：
   - 读取作品近期章节的视角与手法历史；
   - 顺着本章情节自动匹配视角、节奏与可插拔小卡；
   - **一旦检测到连续章节写法趋同，或某桥段换个视角/切入手法会更出彩，主动给出 2 个不同拍法**供用户挑选。
3. **输出两件套（给人看、可直改）**：
   - **对话内「写前纯净剧情树」（Mermaid）**：采用「主干折叠 + 因果连线 + 本章展开」单图——无关旧章折叠，只拉出跟本章有因果关系的旧伏笔连线，树内**只呈现情节因果与伏笔/设定影响**，旁注一行基座状态。
   - **本地可折叠章节规划单（`<details>` Markdown）**：用 `plan-init` 生成或更新 `.runtime/works/<作品ID>/plans/<章名>.md`，每个情节节点默认折叠，点开可查看并直接修改该节的 `Character` / `Style` / `Framework` / 拍法备注；用户改完保存或口头改一句，Agent 立刻读取同一文件生效。

---

### 阶段 2：写中执行 —— 精准装配 + 双节奏推进 + 审稿标分离

1. **精准装配上下文（把大卡设定 + 基座 + 节点小卡喂给 Agent）**：
   ```bash
   # 装配整章或单个节点（支持局部重拍单个节点 B2）
   python scripts/novelflow.py assemble --work <作品ID> --plan <规划单路径> [--node B2]
   ```
   引擎自动合并 `base/FOUNDATION.md` + 作品基础设定 + 登场 `Character` 小卡（自动去重，不重复塞整张人物表）+ 该节匹配的 `Style`/`Framework` 小卡 + 近期视角历史。
2. **双节奏随时切换**：
   - **逐节推进**：适合灵感探索章，写完一个情节节点即交付查看、按需微调下一节分叉与拍法；
   - **整章直出 + 局部重拍**：适合细纲明确章，一次连贯写出整章，哪一节质感不对再单独重拍该节点（`--node`），不破坏前后衔接。
3. **审稿版与定稿净版分离**：
   - 审稿阶段在每节边界附带轻量切换标（如 `<!-- @BEAT:B1 | Character: ... | Style: ... -->` 与可见审稿折叠条），让作者一眼看清拍法切换；
   - 确认定稿时运行脱壳命令一键输出纯净零标注正文：
     ```bash
     python scripts/novelflow.py strip <审稿稿.md> --out <定稿净版.md>
     ```

---

### 阶段 3：写后收束 —— 自动扫雷 + 写后实际落笔树 + 账本回写

1. **出稿自动扫雷**：
   ```bash
   python scripts/novelflow.py audit <定稿净版.md> --work <作品ID>
   ```
   自动核验基座禁词、本书私有禁词、元叙事编号泄漏、残留审稿标与密集比喻。
2. **强制输出「写后实际落笔树」并同步状态**：
   - 运行 `record` 记录本章实际摘要、所用视角/手法、新埋伏笔与已收伏笔；
   - 运行 `tree` 刷新并向用户展示**写后实际落笔树**，同时自动更新仓库内的「全书完整总树.md」；
   - 若本章有重要进度、伏笔或人物状态变动，同步更新运行时槽位并用 `pack` 写回单文件作品大卡：
     ```bash
     python scripts/novelflow.py pack <作品ID> --out works/<作品名>_作品大卡.md
     ```

---

## 三、CLI 命令速查

```bash
python scripts/novelflow.py list                                   # 查看基座、小卡与作品列表
python scripts/novelflow.py unpack works/书名_作品大卡.md          # 拆解大卡并初始化状态账本
python scripts/novelflow.py plan-init --work 书名 --chapter 第1章  # 生成可折叠章节规划单
python scripts/novelflow.py assemble --work 书名 --plan <规划单>   # 按规划单装配 Agent 上下文
python scripts/novelflow.py strip <草稿.md> --out <净稿.md>        # 审稿标注一键脱壳为纯净正文
python scripts/novelflow.py audit <正文.md> --work 书名            # 自动出稿扫雷检查
python scripts/novelflow.py record --work 书名 --chapter 第1章 ... # 记录写后状态与伏笔变更
python scripts/novelflow.py tree --work 书名                       # 生成本章联动树与全书完整总树
python scripts/novelflow.py pack 书名 --out works/书名_作品大卡.md # 反向写回单文件作品大卡
```
