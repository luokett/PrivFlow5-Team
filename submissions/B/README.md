# B · 共享记忆与权限审计

[任务 #2](https://github.com/mengbanfu/PrivFlow5-Team/issues/2)　·　[阅读任务书](../../07_组员独立任务包/B_记忆与审计/任务书与报告提纲.md)　·　[如何 Fork 和提交](../../CONTRIBUTING.md)

从自己 Fork 的根目录运行 `python tools/start.py B`。已有文件保持原样。只把本人的合成材料和脱敏成果放入本目录，保留此 README。

| 阶段 | 要交的内容 |
|---|---|
| 首次判断 | `公开字段人工判定表.csv`、`五角色盲审.csv`。使用 CSV UTF-8（逗号分隔），保留原始编号和列名 |
| 独立实现 | Python 测试、`权限测试记录.csv`（至少 20 条）、`权限矩阵.csv`、`未决复核.csv`（6 条） |
| 运行证据 | `交付说明.txt`、`运行记录.txt`、至少 1 张脱敏截图（PNG、JPG 或 WebP） |

把参考测试骨架复制到本目录并另取文件名。用例须同时包含允许和拒绝。矩阵覆盖主体、任务、用途、有效状态和读写转发范围。记录真实差异和失败，尚未交叉复核时可在意见列填待复核。

在仓库根目录运行 `python tools/check.py B --blind` 检查两张人工表。完成后运行 `python tools/check.py B` 核对交付格式。工具不评判业务结论或代码实现。用自己的 `codex/member-b` 分支向上游 main 发起一个 PR，正文写 `Closes #2`。
