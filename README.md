# NovelFlow v1.10 · 开源长篇小说卡片模组与剧情树 Skill

> **核心理念**：情节永远在先，技法永远匹配情节。所有技法本质上是**作者看世界的不同方式**。
> **架构分工**：**作品大卡给 Agent**（牢记设定与人物不吃书），**纯净剧情树给导演**（每章写前写后掌控因果与伏笔），**开源卡片模组按需插拔**（随时切换视角、风格与语料，告别长篇单一流水账）。

---

## 5 分钟看懂前后差别：传统长提示词 vs NovelFlow

| 维度 | 传统单文档“超级提示词” | NovelFlow v1.10 |
| :--- | :--- | :--- |
| **写前掌控** | 直接把大纲丢给 AI 开盲盒，写歪了整章返工 | 每章写前必出**纯净 Mermaid 剧情分叉树**（只看情节因果与伏笔），点开 `<details>` 节点可直改拍法 |
| **长篇防流水账** | 越写越同质化，全书同一种腔调和视角 | 摄影指导追踪近期视角/卡片历史，按情节自动建议切换 `Technique` / `Style` / `Lexicon` |
| **大卡与人物绑定** | 设定文档动辄数万字全塞上下文，规则互相打架 | 单文件作品大卡自动拆槽，`assemble --node B3` 只注入本节登场 `Character` 与对应卡片 |
| **底层规则透明度** | 隐藏提示词黑盒，不知道给作者埋了什么坑 | `base/FOUNDATION.md` 100% 公开透明、去流派偏见，随时可改成你自己的基座 |
| **开源生态扩展** | 提示词绑死个人习惯，他人无法复用 | `cards/{techniques,styles,lexicons}` 标准化模组，欢迎社区作者 PR 共享；`cards/local/` 保护私有风格卡 |

👉 **直接看真实生成的完整首秀示例**：[examples/quickstart/](examples/quickstart/README.md)（含微型作品大卡、写前可折叠规划树、真实装配输出与写后总账）。

---

## 开源卡片模组社区（欢迎 PR 投稿！）

NovelFlow 鼓励不同题材与流派的作者共建开源写作卡片模组库，同时也支持你把个人私房风格卡留在本地隔离使用：

```text
cards/
├── SPEC.md             # 统一 YAML 元数据规范与冲突声明机制
├── techniques/         # 写作技法与视角卡（如 objective-lens 客观外视角）
├── styles/             # 写作风格卡（如 sparse-white-sketch 冷硬白描）
├── lexicons/           # 用词语料卡（如 modern-urban-everyday 现代都市日常语料）
└── local/              # 【.gitignore 忽略】放你自己的私有风格卡，打磨好随时转公开 PR
```

- 想知道怎么把你自己的写作方法、风格或用词语料做成标准卡片并提 PR？查看 [CONTRIBUTING.md](CONTRIBUTING.md) 与 [cards/SPEC.md](cards/SPEC.md)。
- 想从优秀文本中合规提炼观察视角与语料规律（严禁搬运版权原文）？查看 [references/card-extraction.md](references/card-extraction.md)。

---

## 安装与目录对齐

为兼容支持 Agent Skills 规范的各类客户端（要求 Skill 目录名与 `SKILL.md` 中的 `name: novel-writer` 一致），推荐克隆为 `novel-writer` 目录：

```bash
git clone https://github.com/clattss/novel-writer-skill.git novel-writer
```

零第三方依赖（仅需 Python 3.10+），支持 Windows / macOS / Linux。

---

## 核心工作流速查

```bash
# 1. 校验 SKILL.md 元数据与全部开源/本地卡片规范
python scripts/novelflow.py validate-cards

# 2. 查看公开基座、开源卡片与私有本地卡（支持按标签筛选）
python scripts/novelflow.py list [--tag 现代]

# 3. 拆解单文件作品大卡（基础设定槽 + 独立 Character 小卡 + 伏笔账本）
python scripts/novelflow.py unpack works/你的书名_作品大卡.md --work 你的书名

# 4. 生成写前纯净剧情树与 <details> 可折叠节点规划单（编辑器直接改完保存即生效）
python scripts/novelflow.py plan-init --work 你的书名 --chapter 第1章

# 5. 按规划单（或指定单节 --node B2 局部重拍）装配给 Agent
python scripts/novelflow.py assemble --work 你的书名 --plan .runtime/works/你的书名/plans/第1章.md --node B2

# 6. 按约定标记清除审稿标（strip）+ 确定性检查 / 扫雷辅助（audit，非语义级替代）
python scripts/novelflow.py strip draft.md --out clean.md
python scripts/novelflow.py audit clean.md --work 你的书名 --plan .runtime/works/你的书名/plans/第1章.md

# 7. 写后记录本章实际落笔状态、刷新全书总树，必要时反向打包回单文件大卡
python scripts/novelflow.py record --work 你的书名 --chapter 第1章 --summary "实际推进摘要" --perspective "第一人称"
python scripts/novelflow.py tree --work 你的书名 --chapter 第1章
python scripts/novelflow.py pack 你的书名 --out works/你的书名_作品大卡.md
```

> **工具能力边界说明**：`audit` 属于**确定性检查 / 扫雷辅助**（规则禁词匹配、元叙事编号检查、审稿标残留与比喻密度统计），不替代人类或 Agent 的语义级审美判断；`strip` 仅按约定格式删除审稿标，不改写正文。

---

## 仓库目录结构与隐私隔离

```text
.
├── SKILL.md               # 纯粹的 Agent 写作工作协议（符合 Agent Skills frontmatter 规范）
├── base/FOUNDATION.md     # 公开透明、去流派偏见的通用底层基座
├── cards/                 # 开源卡片模组库（techniques / styles / lexicons）+ 私有 local/
├── references/            # 下沉操作参考（CLI 与树图细则、合规提炼制卡流程）
├── examples/quickstart/   # 5 分钟快速上手完整脱敏示例
├── works/_TEMPLATE.md     # 单文件作品大卡标准模板（私人作品大卡已被 .gitignore 忽略）
├── scripts/novelflow.py   # 零依赖引擎脚本
└── CONTRIBUTING.md        # 开源卡片社区投稿指南
```

`.gitignore` 已严格忽略 `works/*`（仅保留 `_TEMPLATE.md`）、`cards/local/*`（仅保留说明）、`.runtime/` 及私人章节与决策草稿，可放心将公共引擎与你的私人小说仓库完全隔离。
