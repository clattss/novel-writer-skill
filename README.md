# NovelFlow v1.10 · 长篇小说剧情树与开源卡片模组 Skill

> **核心理念**：情节永远在先（既可事先规划，也可边试写边发现），技法永远匹配情节；所有技法本质上是**作者看世界的不同方式**。
> **职责分工**：**作品大卡给 Agent**（牢记基础设定、人物留白与伏笔），**纯净剧情树给导演**（每章写前写后掌控因果与分叉），**可插拔卡片按需挂载**（自由切换视角、风格与语料，避免长篇写成单一流水账）。

---

## 1 分钟看清它如何改变正文（真实对照摘录）

以公开示例 [《潮汐当铺》第 1 章 B3](examples/quickstart/第1章_B3正文对照.md)（退潮关铺后，沈姨核对三年前 094 号旧账页发现笔迹不符）为例：

- **未挂约束的普通续写**：往往滑向“*空气仿佛凝固…心中五味杂陈…她不禁想起二十年前老码头丧夫…莫非当年另有其人？她端起凉透的食盒，命运的齿轮缓缓转动*”——同时踩中**擅自写死人物留白、剧透后台暗设、AI 套话、古风串词**四个坑。
- **挂载 NovelFlow 装配包后**（`base/FOUNDATION.md` + `Character: 沈姨` + `objective-lens` + `sparse-white-sketch` + `modern-urban-everyday`）：
  > 账页翻到第 094 号。纸角已经受潮卷边，上面粘着一张发灰的当票存根。她把今晚林屿压在镇纸底下的那张副联拿过来，并排按在存根旁边。……只有最底下签名栏里的那个“陈”字，底册存根收笔顿得死，墨水渗透了纸背；今天这张副联，最后一横挑得又轻又平。沈姨盯着那两个字看了约莫十秒……只是伸手拿过手机，对着并排的两张纸拍了一张照片，随后把底册合上，重新锁回铁皮箱。

👉 **完整 5 步首秀（大卡 → 写前规划树 → 装配包 → B3 正文对照 → 写后总账）**：[examples/quickstart/](examples/quickstart/README.md)

---

## 为什么不用“一整篇超级提示词”？

| 维度 | 传统单文档超级提示词 | NovelFlow v1.10 |
| :--- | :--- | :--- |
| **新书与起手方式** | 要么手填大堆表格，要么直接盲写 | 仅有一句灵感时走 `init-work` 快速建卡；支持**导演模式**（先树后写）与**探索试写模式**（先试写一小段再补树） |
| **写前与写后掌控** | 写完发现跑偏，整章返工 | 每章写前写后均出**纯净 Mermaid 剧情树**（主干折叠 + 因果连线 + 本章展开），点开 `<details>` 可直改节点挂卡 |
| **大卡与人物绑定** | 设定文档动辄数万字全塞上下文 | 单文件作品大卡自动拆槽，`assemble --node B3` 只注入本节登场 `Character`、公开基座与对应小卡 |
| **底层规则透明度** | 隐藏黑盒规则，不知埋了什么坑 | [base/FOUNDATION.md](base/FOUNDATION.md) 100% 公开透明、去流派偏见，随时可改成你自己的基座 |

---

## 开源卡片规范与首批示范卡（欢迎首批共建者）

本仓库定义了一套标准化的开源卡片模组规范，目前内置 **3 张首批示范卡**（分别覆盖技法、风格与语料），同时提供私有本地卡槽隔离个人未公开风格卡：

```text
cards/
├── SPEC.md             # 统一 YAML 元数据规范与冲突声明机制
├── techniques/         # 写作技法与视角卡（首批示范：objective-lens 客观外视角）
├── styles/             # 写作风格卡（首批示范：sparse-white-sketch 冷硬白描）
├── lexicons/           # 用词语料卡（首批示范：modern-urban-everyday 现代都市日常语料）
└── local/              # 【.gitignore 忽略】放你自己的私有风格卡，打磨好随时转公开 PR
```

- 想把自己的写作方法、风格或用词语料做成标准卡片提交 PR？查看 [CONTRIBUTING.md](CONTRIBUTING.md) 与 [cards/SPEC.md](cards/SPEC.md)。
- 想从优秀文本中合规提炼观察视角与语料规律（严禁搬运版权原文）？查看 [references/card-extraction.md](references/card-extraction.md)。

---

## 安装与目录对齐

为兼容支持 Agent Skills 规范的各类客户端（要求 Skill 目录名与 `SKILL.md` 中的 `name: novel-writer` 一致），推荐克隆为 `novel-writer` 目录：

```bash
git clone https://github.com/clattss/novel-writer-skill.git novel-writer
```

零第三方依赖（Python 3.10+），支持 Windows / macOS / Linux。

---

## 核心工作流速查

```bash
# 0. 新书从零起盘（仅有一句灵感时生成初版大卡骨架）
python scripts/novelflow.py init-work --work 你的书名 --premise "一句话核心灵感" --characters "主角名,配角名"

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

## 许可协议与隐私隔离

- **双许可结构**（详见 [LICENSE](LICENSE)）：
  - 代码脚本（`scripts/`）：**MIT License**；
  - 文档、基座、公开示例与开源卡片（`base/`、`cards/`、`references/`、`examples/`）：**CC-BY-4.0**。
- **隐私隔离**：`.gitignore` 已严格忽略 `works/*`（仅保留 `_TEMPLATE.md`）、`cards/local/*`（仅保留说明）、`.runtime/` 及私人章节与决策草稿，公共引擎与你的私人小说仓库完全隔离。
