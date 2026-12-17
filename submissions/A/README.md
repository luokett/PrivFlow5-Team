# A · 差旅业务与独立核算

[任务 #1](https://github.com/mengbanfu/PrivFlow5-Team/issues/1)　·　[阅读任务书](../../07_组员独立任务包/A_业务与数据/任务书与报告提纲.md)　·　[如何 Fork 和提交](../../CONTRIBUTING.md)

从自己 Fork 的根目录运行 `python tools/start.py A`。已有文件保持原样。只把本人的合成材料和脱敏成果放入本目录，保留此 README。

| 阶段 | 要交的内容 |
|---|---|
| 首次判断 | `人工判定表.csv`、`五角色盲审.csv`。使用 CSV UTF-8（逗号分隔），保留原始编号和列名 |
| 独立实现 | Python 源码、`核算结果.jsonl`、`边界用例.csv`（至少 40 条） |
| 运行证据 | `交付说明.txt`、`运行记录.txt`、至少 3 张脱敏截图（PNG、JPG 或 WebP） |

读取 `07_组员独立任务包/A_业务与数据/复核题.jsonl`。一次输出 32 行，每行一个 JSON 对象。结构示例为 `{"ref":"DEMO-100","private":1,"issue":"正常","decision":"核减","amount":1520}`。实际用原题编号，逐项说明自己的计算与人工判断有何差异。

在仓库根目录运行 `python tools/check.py A --blind` 检查两张人工表。完成后运行 `python tools/check.py A` 核对交付格式。工具不评判业务结论或代码实现。用自己的 `codex/member-a` 分支向上游 main 发起一个 PR，正文写 `Closes #1`。
