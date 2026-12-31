---
name: novel-writer
description: >-
  长篇小说创作协议与模块化卡片引擎（NovelFlow）：透明可改写的通用底层基座 + 单文件作品大卡（基础设定/Character/伏笔账本）
  + 纯净剧情分叉树与可折叠规划单 + 开源可插拔技法/风格/语料卡片模组。
  当用户进行长篇小说构思、续写、局部重拍、剧情树梳理、设定拆槽、从参考文本提炼写作卡片或确定性扫雷检查时激活。
metadata:
  version: "1.10"
  author: clattss
---

# NovelFlow · Agent 写作工作协议

本协议约束 Agent 在长篇小说协作中的执行顺序、权限边界与交付物。
详细 CLI 参数与树图语法见 [references/cli-and-tree.md](references/cli-and-tree.md)；从参考文本提炼新卡片的流程见 [references/card-extraction.md](references/card-extraction.md)。

---

## 一、适用边界与铁律

1. **三层隔离**：
   - `base/FOUNDATION.md`：公开透明的跨流派底层基座，默认常驻加载，**绝不塞进剧情树节点里刷屏**（仅在树旁单行标注 `Base: base/FOUNDATION.md`）。
   - `works/<作品名>_作品大卡.md`：单本书的基础设定源（世界观、红线、`Character`、脉络、伏笔、锚点），供 Agent 挂载读取。
   - `cards/{techniques,styles,lexicons,local}/`：按情节按需插拔的技法、风格与语料卡片（面向人类展示用中英结合标签：`Character` / `Technique` / `Style` / `Lexicon` + 中文名）。
2. **核心顺序**：情节永远在先，技法永远匹配情节；严禁为了套卡片扭曲剧情，严禁擅自写死大卡留白或提前剧透后台暗设。
3. **诚实边界**：`novelflow.py audit` 是**确定性检查 / 扫雷辅助**（规则禁词、元叙事编号、审稿标残留、比喻密度统计），不替代语义级人工/Agent 审稿；`strip` 仅按约定标记清除审稿标，不改写正文。

---

## 二、首次接入与每章标准流程

### 阶段 0：挂载作品大卡（首次开书或大卡更新后）
运行 `unpack` 拆解作品大卡并初始化状态账本与 `Character` 小卡：
```bash
python scripts/novelflow.py unpack works/<作品名>_作品大卡.md --work <作品ID>
```

### 阶段 1：写前规划（必须先拍板再动笔）
1. **双入口兼容**：若用户只给模糊灵感，先简短聊清本章核心事件与人物处境；若已给完整细纲，直接进入拍法匹配。
2. **摄影指导（防长篇变流水账）**：查看 `state.json` 中近期章节的视角与手法历史，顺着本章情节匹配 `Technique` / `Style` / `Lexicon` 卡片。若连续章节手法趋同或某段换视角更出彩，**主动给出 2 个不同拍法**供作者拍板。
3. **必须交付两件套**：
   - 对话内输出**「写前纯净剧情树」（Mermaid）**：采用「主干折叠 + 因果连线 + 本章展开」单图，树内**只展示情节因果与伏笔/设定影响**。
   - 生成/更新本地可折叠规划单（`plan-init`），每个情节节点用 `<details>` 折叠其 `Character` / `Technique` / `Style` / `Lexicon` 与拍法备注；用户可在编辑器直接修改并保存，Agent 立即读取同一文件。

### 阶段 2：写中执行（精准装配 + 双节奏 + 审稿标分离）
1. **装配上下文**：运行 `assemble --work <作品ID> --plan <规划单> [--node B2]`，自动加载 `base/FOUNDATION.md` + 大卡设定 + 登场 `Character`（自动去重）+ 节点挂卡（自动检测 `conflicts_with` 冲突）+ 近期视角历史。
2. **双节奏切换**：灵感探索章可**逐节推进**（写完一节即审即调）；细纲明确章可**整章直出**，某节质感不对再用 `--node` 单独**局部重拍**。
3. **审稿版与净稿版分离**：审稿态在每节边界附带约定审稿标（见 `references/cli-and-tree.md`），让作者直观看到切换点；作者确认定稿后用 `strip` 一键清除审稿标输出纯净正文。

### 阶段 3：写后收束（确定性检查 + 写后树 + 回写）
1. 运行 `audit <定稿.md> --work <作品ID>` 做确定性扫雷辅助，并由 Agent 结合 `base/FOUNDATION.md` 人工复核三重 IF 与留白边界。
2. 运行 `record` 记录本章实际落笔摘要、视角、已用卡片与伏笔增删，再运行 `tree` 输出**「写后实际落笔树」**并同步刷新 `全书完整总树.md`。
3. 本章有重要进度、伏笔或人物状态变更时，用 `pack` 写回单文件作品大卡。

---

## 三、扩展模式：从参考文本提炼卡片

当用户贴出参考段落并要求「提炼技法/风格/语料卡」时，按 [references/card-extraction.md](references/card-extraction.md) 执行：仅提炼可复用的观察方式、结构规律与词汇特征并配**原创短例**，严禁照搬受版权保护的长段原文；产出后运行 `validate-cards` 校验格式，默认写入 `cards/local/`（用户确认开源后再移入对应公共目录）。
