# PrivFlow 5 · 组内提交

网络安全综合设计第 26 题　|　高校差旅报销中的多智能体隐私保护

**先从组长领取自己的 ZIP，解压后打开 `00_先打开我.html`。** 两份任务均可离线完成，不用安装大模型。仓库只收成员的独立成果。原始题包、参考判定、完整实验和组长报告由组长保管。

| 分工 | 本人任务 | 选对分支后上传 | 完成后提交评审 |
|---|---|---|---|
| A · 业务与数据 | [32 笔核算、32 条住宿判定、40 条以上边界样例](https://github.com/mengbanfu/PrivFlow5-Team/issues/1) | [进入 A 目录](https://github.com/mengbanfu/PrivFlow5-Team/tree/codex/member-a/submissions/A) | [发起 A 的 PR](https://github.com/mengbanfu/PrivFlow5-Team/compare/main...codex/member-a?expand=1) |
| B · 记忆与审计 | [32 条字段复核、72 项授权判断、20 个以上独立测试](https://github.com/mengbanfu/PrivFlow5-Team/issues/2) | [进入 B 目录](https://github.com/mengbanfu/PrivFlow5-Team/tree/codex/member-b/submissions/B) | [发起 B 的 PR](https://github.com/mengbanfu/PrivFlow5-Team/compare/main...codex/member-b?expand=1) |

## 用浏览器交作业

1. 把 GitHub 用户名发给组长并接受邀请。只看自己那一行，先完成两张人工表，运行包内的「检查盲审」。表格用 UTF-8 CSV，保留原编号和列名。
2. 点上表中自己的目录，核对左上角分支为 `codex/member-a` 或 `codex/member-b`。点 **Add file → Upload files**，拖入两张填好的表，写清本次工作并提交到当前个人分支。没有收到邀请时可先在本地保留原始版本。
3. 做完程序、用例和记录后运行「检查最终提交」。仍在同一目录上传「提交区」中的新增或修改文件。不要套一层文件夹。检查脱敏，勿传整个 ZIP、题包、依赖、模型、密钥、数据库、个人身份信息或真实票据。
4. 点上表最右侧链接，确认 **base 是 main，compare 是本人分支**，填好模板，创建一个 Pull Request（PR）。A 在正文写 `Closes #1`，B 写 `Closes #2`。已有 PR 时继续往原分支提交，PR 会更新。
5. 组长复核并合并。按老师要求另交各自的课程报告，保留独立工作记录和原始截图。答辩按实际贡献说明分工。

**协作约定**　A、B 分支对本仓库协作者互相可见。独立完成后再交换结果。请勿改动他人目录或直接提交到 `main`。遇到 404 先确认登录账号与邀请状态。对照页没有差异时，检查文件是否已提交到本人分支。

## 交叉验收

A 解释一笔费用与审批动作有分歧的案例，B 复算。B 现场演示有效授权与撤销，A 验证一次越权读取被拒。两人在各自 PR 补充复核意见和仍未解决的问题。组长核验后填写实际工作量。

[提交格式检查](tools/check.py)只检查文件、编号和填写格式，不执行同学的代码，不评价业务对错。手动检查下载的分支可在仓库根目录运行 `python tools/check.py A` 或 `python tools/check.py B`。任务模板与检查工具使用 AI 辅助整理。
