# CLI 命令、剧情树规范与审稿标参考

本文档为 [SKILL.md](../SKILL.md) 的下沉操作参考，供 Agent 执行命令与生成格式化产物时查阅。

---

## 一、CLI 命令完整清单（`scripts/novelflow.py`）

```bash
# 0. 新书从零初始化（仅有一句灵感时生成初版大卡骨架）
python scripts/novelflow.py init-work --work <书名> [--premise "一句话核心灵感"] [--pov "第一人称"] [--characters "主角名,配角名"]

# 1. 查看基座、开源卡片模组、私有卡片与已挂载作品（支持按标签过滤）
python scripts/novelflow.py list [--tag 第一人称]

# 2. 校验 cards/ 下全部卡片的 YAML 元数据、目录分类与命名规范（社区 PR 必跑）
python scripts/novelflow.py validate-cards

# 3. 拆解单文件作品大卡（提取基础设定槽、Character 小卡、伏笔账本并生成全书总树）
python scripts/novelflow.py unpack works/<书名>_作品大卡.md --work <作品ID>

# 4. 生成本章写前纯净剧情树与 <details> 可折叠节点规划单
python scripts/novelflow.py plan-init --work <作品ID> --chapter 第1章 [--out <路径>]

# 5. 按规划单刷新本章联动剧情树（主干折叠 + 因果连线 + 本章展开）并同步全书总树
python scripts/novelflow.py tree --work <作品ID> [--chapter 第1章] [--plan <规划单>] [--out <路径>]

# 6. 精准装配 Agent 上下文（支持 --node 局部重拍单个情节节点，自动检测卡片冲突）
python scripts/novelflow.py assemble --work <作品ID> --plan <规划单> [--node B2] [--out <路径>]
# 也可脱离规划单手工装配：
python scripts/novelflow.py assemble --work <作品ID> --characters 主角名 --techniques objective-lens --styles sparse-white-sketch --lexicons modern-urban-everyday

# 7. 审稿版按约定标记清除审稿标（脱壳成纯净定稿正文）
python scripts/novelflow.py strip <审稿稿.md> --out <定稿净版.md>

# 8. 确定性检查 / 扫雷辅助（汇总基座禁词 + 语料卡禁词 + 大卡私有禁词 + 元叙事/残留标/比喻密度）
python scripts/novelflow.py audit <正文.md> --work <作品ID> [--plan <规划单>] [--lexicons modern-urban-everyday]

# 9. 写后记录本章实际摘要、视角、已用卡片与伏笔流转，自动同步全书总树与大卡槽位
python scripts/novelflow.py record --work <作品ID> --chapter 第1章 \
  --summary "本章实际发生摘要" \
  --perspective "第一人称" \
  --techniques objective-lens --styles sparse-white-sketch --lexicons modern-urban-everyday \
  --add-thread "新埋伏笔" --resolve-thread "已收伏笔" --plan <规划单>

# 10. 将更新后的运行时槽位反向写回单文件作品大卡
python scripts/novelflow.py pack <作品ID> --out works/<书名>_作品大卡.md
```

---

## 二、纯净剧情分叉树规范

- **树内禁放噪音**：Mermaid 节点里**只写情节因果与伏笔/设定影响**，绝不把 `base/FOUNDATION.md` 或冗长的卡片参数塞进树节点。
- **视野控制（「主干折叠 + 因果连线 + 本章展开」）**：
  - 超过 2 章时，早期无关章节折叠为单节点 `TRUNK`；
  - 仅拉出与本章有因果牵动的旧伏笔节点并用虚线箭头 `-.因果牵动.->` 连入具体节拍；
  - 本章各节点在 `subgraph CUR` 内展开，新埋分支用 `-.埋入/分叉.->` 标出；
  - 仓库内另由引擎自动维护 `.runtime/works/<作品ID>/全书完整总树.md` 供随时检索。

---

## 三、可折叠节点规划单格式（直连修改）

规划单每个情节节点使用标准 HTML `<details>` 块，作者可直接在编辑器中展开修改并保存，`assemble --plan` 与 `tree --plan` 会直接解析：

```markdown
<details>
<summary><b>B1 · 节点标题（点开展开 / 修改拍法）</b></summary>

- **Plot 情节**：该节具体发生的事件与人物处境变化
- **Upstream 承接伏笔/前因**：旧伏笔名（无则填“无”）
- **Spawns 触发伏笔/后果**：新分支或后果（无则填“无”）
- **Character**：主角名、配角名
- **Technique**：objective-lens
- **Style**：sparse-white-sketch
- **Lexicon**：modern-urban-everyday
- **Direction 拍法备注**：视角、镜头距离、节奏或导演批注

</details>
```

---

## 四、审稿标注约定（供 `strip` 确定性剥离）

审稿阶段如需显式标出每节边界与挂卡变化，必须严格使用以下两类约定格式，定稿时运行 `strip` 即可无损清除：

```markdown
<!-- @BEAT:B1 | Character: 角色A | Technique: objective-lens | Style: sparse-white-sketch -->
> [审稿标 | B1 · 节点标题 | Technique: 客观外视角 | Style: 冷硬白描]
```
