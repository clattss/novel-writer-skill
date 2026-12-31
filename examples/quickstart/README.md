# 5 分钟快速上手示例（《潮汐当铺》）

本目录放了一套完全脱敏的微型公开演示，展示 NovelFlow 从大卡拆槽到实际正文落笔的完整链路：

1. **[潮汐当铺_作品大卡.md](潮汐当铺_作品大卡.md)**：单文件作品大卡（基础设定、`Character` 档案与初始伏笔，喂给 Agent）。
2. **[第1章_写前规划.md](第1章_写前规划.md)**：写前纯净剧情分叉树（给人看因果）+ `<details>` 可折叠节点（点开可直改挂载的 `Character` / `Technique` / `Style` / `Lexicon`）。
3. **[第1章_写前装配样例.md](第1章_写前装配样例.md)**：针对节点 `B3`（单节装配/局部重拍）由 `novelflow.py assemble` 实际生成的 Agent 上下文包。
4. **[第1章_B3正文对照.md](第1章_B3正文对照.md)**：同一情节（B3）在**普通续写** vs **挂载装配包（客观外视角 + 冷硬白描 + 现代语料）**下的真实正文对照与约束拆解。
5. **[第1章_写后树与总账.md](第1章_写后树与总账.md)**：写完第 1 章后由 `novelflow.py record` + `tree` 实际生成的写后联动树与全书总账。

### 在本地亲手复现

```bash
# 1. 拆解示例大卡
python scripts/novelflow.py unpack examples/quickstart/潮汐当铺_作品大卡.md --work quickstart_demo

# 2. 按节点 B3 生成精准写前装配包（自动注入沈姨 Character 卡 + 3 张示范卡）
python scripts/novelflow.py assemble --work quickstart_demo --plan examples/quickstart/第1章_写前规划.md --node B3

# 3. 写后记录本章落笔状态并刷新全书剧情树与伏笔账本
python scripts/novelflow.py record --work quickstart_demo --chapter 第1章 \
  --summary "陌生雨衣客持三年前094号死当副联上门，关铺后沈姨核账发现笔迹不符" \
  --perspective "第一人称主线 + 第三人称客观结尾" \
  --add-thread "094号副联签名不符" \
  --plan examples/quickstart/第1章_写前规划.md

python scripts/novelflow.py tree --work quickstart_demo
```
