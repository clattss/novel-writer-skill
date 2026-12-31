# 私有本地卡片目录（`cards/local/`）

本目录专门用于存放你**个人私有、暂不打算公开**的写作风格卡、技法卡或语料卡。

- 除本 `README.md` 外，`.gitignore` 已自动忽略本目录下的所有 `.md` 文件，推送公开仓库时**绝不会泄露**你的私有卡片。
- `scripts/novelflow.py` 会自动扫描本目录，你可以像使用公共卡片一样在章节规划单或 `--styles` / `--techniques` / `--lexicons` 中直接挂载它们。
- 哪天你把某张私房卡片打磨成熟、愿意分享给开源社区时，只需将其移入 `cards/techniques/`、`cards/styles/` 或 `cards/lexicons/`，跑一遍 `python scripts/novelflow.py validate-cards` 即可提 PR。
