# NovelFlow 开源卡片模组规范（Card Spec v1.10）

NovelFlow 将可插拔写作卡片分为 **3 类开源共享模组** 与 **1 个作者私有目录**，每一张卡片都是独立、轻量的 Markdown 文件，可像插件一样自由组合与提交 PR 共享。

---

## 一、目录与类型约定

| 目录 | `kind` 值 | 定位 | 是否入库开源 |
| :--- | :--- | :--- | :--- |
| `cards/techniques/` | `technique` | **写作技法与视角卡**：镜头距离、视角切换、信息差、时间结构、多线组织与人物博弈 | 是 |
| `cards/styles/` | `style` | **写作风格卡**：句式节奏、描写密度、感官颗粒度、情绪温度与叙事腔调 | 是 |
| `cards/lexicons/` | `lexicon` | **用词语料卡**：特定时代/地域/行业的真实用词表、高频口语与跨时代避雷词 | 是 |
| `cards/local/` | 任意 | **作者私有风格卡槽**：放你暂不公开的个人风格卡、测试卡（已被 `.gitignore` 忽略） | 否（本地私有） |

---

## 二、必填 YAML Frontmatter 规范

每张卡片顶部**必须**包含标准 YAML 头，文件名必须为 `<id>.md`（小写英文、数字、连字符）：

```yaml
---
id: sparse-white-sketch
name: 冷硬白描
kind: style
tags: [白描, 快节奏, 克制]
author: "@your-handle"
license: CC-BY-4.0
compatible_with: [现代都市, 悬疑, 现实向]
conflicts_with: [华丽抒情]
summary: 少比喻、靠动作与物象推进节奏，以短句截断留白。
---
```

字段说明：
- `id`（必填）：全局唯一标识，仅允许 `a-z0-9-`，必须与文件名 `<id>.md` 一致。
- `name`（必填）：简洁直观的中文展示名（用于中英双标展示，如 `Style · 冷硬白描`）。
- `kind`（必填）：`technique` | `style` | `lexicon`，公开卡片须与所在目录一致。
- `tags`（必填）：至少 1 个中文/英文检索标签，供 `novelflow.py list --tag` 筛选。
- `author`（必填）：贡献者署名的 GitHub ID 或笔名。
- `license`（必填）：推荐 `CC-BY-4.0` 或 `MIT`。
- `compatible_with`（选填）：适用题材或搭配建议。
- `conflicts_with`（选填）：互斥卡片 `id` 或风格名；同时挂载时 `novelflow.py assemble` 会自动提示冲突。
- `summary`（必填）：一句话说明这张卡的观察角度或核心用途。

---

## 三、正文编写原则（反模板味）

1. **讲清楚“怎么看世界”，不要写死板的机械公式**；
2. **控制在 200~600 字以内**：卡片是精准的镜头滤镜，不是动辄三千字的论文；
3. **写明 1~2 条“最容易写歪的禁忌”**：帮 Agent 避开生硬模仿与演戏感；
4. **语料卡（`lexicon`）联动确定性检查**：若需让 `novelflow.py audit` 自动扫描该题材的避雷词，在卡片正文中用如下区块包裹即可：
   ```markdown
   <!-- @LEXICON_BANNED:START -->
   - 食盒
   - 银两
   <!-- @LEXICON_BANNED:END -->
   ```

---

## 四、本地自动校验

新增或修改卡片后，运行校验命令确保通过再提 PR：

```bash
python scripts/novelflow.py validate-cards
```
