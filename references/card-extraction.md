# 从参考文本提炼写作卡片（Card Extraction）工作流

本指南帮助作者将自己过往的满意稿件，或从各类优秀作品中观察到的写作方法、视角切入与词汇质感，提炼为标准、合规、可复用的 NovelFlow 卡片模组。

---

## 一、版权与合规红线（社区共享铁律）

1. **只提炼“方法、观察方式与语料规律”，严禁搬运受版权保护的长段原文**。
2. 卡片中的示例句必须为**全新原创短例**（或作者本人拥有完整版权的自有片段）。
3. 卡片命名描述的是技法/风格本身（如「冷硬白描」「冷峻外视角」），不冒用他人作品或作者名义做侵权标注；若受某类传统流派启发，可在备注中客观提及流派特征。

---

## 二、Agent 提炼 4 步法

当用户提供一段参考文本并要求制卡时，按以下步骤执行：

1. **判断模组归属（先分类，绝不混写）**：
   - 关注“镜头在哪、谁在看、信息怎么藏露、多线怎么切” → 归入 `cards/techniques/`（`kind: technique`）；
   - 关注“句子长短、描写密度、感官颗粒度、情绪温度” → 归入 `cards/styles/`（`kind: style`）；
   - 关注“特定时代/地域/行业的真实称谓、口语高频词、跨时代避雷词” → 归入 `cards/lexicons/`（`kind: lexicon`）。
2. **拆解“看世界的角度”，拒绝机械公式**：
   - 用一句话概括该文本观察世界的核心姿势；
   - 提炼 3~4 条可操作、无演戏感的拍法要点；
   - 写明 1~2 条最容易“模仿翻车”的禁忌（防模板味）。
3. **补齐标准 YAML Frontmatter**：
   - 严格遵循 [cards/SPEC.md](../cards/SPEC.md) 填写 `id / name / kind / tags / author / license / compatible_with / conflicts_with / summary`。
   - 如果是 `lexicon` 语料卡且含需要确定性扫雷辅助的避雷词，用 `<!-- @LEXICON_BANNED:START -->` 包裹，便于 `novelflow.py audit` 自动联动。
4. **落盘与校验**：
   - 私人自用风格卡默认先写入 `cards/local/<id>.md`（已被 `.gitignore` 保护）；
   - 准备分享给开源社区时，移入 `cards/{techniques,styles,lexicons}/<id>.md` 并执行：
     ```bash
     python scripts/novelflow.py validate-cards
     ```
