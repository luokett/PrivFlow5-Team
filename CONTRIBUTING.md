# 组员如何开始与提交

本仓库可公开 Clone。**要贡献代码，请先 [Fork 到自己的 GitHub 账号](https://github.com/mengbanfu/PrivFlow5-Team/fork)，再 Clone 自己的副本**。两人各交一个 Pull Request（PR），组长在上游复核合并。无需邀请或共享账号。

| 组员 | 独立工作 | 交付与入口 |
|---|---|---|
| A | 32 笔差旅单、32 条住宿说明、独立核算程序、至少 40 条边界样例 | [任务 #1](https://github.com/mengbanfu/PrivFlow5-Team/issues/1) · [交付清单](submissions/A/README.md) |
| B | 32 条字段记录、24 条归档意图 × 3 个权限、6 条未决复核、至少 20 个临时库测试 | [任务 #2](https://github.com/mengbanfu/PrivFlow5-Team/issues/2) · [交付清单](submissions/B/README.md) |

**仓库、Fork 和 PR 的内容均可公开查看。** 只使用模拟数据。不要上传学号、姓名、真实票据、私人目录、密钥、数据库、环境、模型、整个 ZIP 或课程报告。先提交独立判断，再对照项目中的标签和运行记录。项目公开，因此两组练习按独立复核记录，不主张参与者无法查阅参考结果。

## 1　获取代码

在 GitHub 点 Fork，选择自己的账号，保留仓库名，选择只复制默认分支，然后点 Create fork。在自己仓库的绿色 Code 按钮下复制 HTTPS 地址。下面以 Windows PowerShell 为例，把「你的用户名」换成自己的账号。

~~~powershell
git clone https://github.com/你的用户名/PrivFlow5-Team.git
cd PrivFlow5-Team
git remote -v
python --version
~~~

确认 origin 指向自己的账号。建议 Python 3.11。尚未注册 GitHub，可以从 [上游下载 ZIP](https://github.com/mengbanfu/PrivFlow5-Team/archive/refs/heads/main.zip) 后先离线完成任务，再用本页末尾的网页方法提交。若已直接克隆上游，先创建自己的 Fork，再运行 `git remote rename origin upstream` 和 `git remote add origin https://github.com/你的用户名/PrivFlow5-Team.git`。已有 upstream 时先检查 `git remote -v`，不重复添加。

## 2　只做自己那一组

### A · 差旅核算

~~~powershell
git switch -c codex/member-a
python tools/start.py A
~~~

看[任务书](07_组员独立任务包/A_业务与数据/任务书与报告提纲.md)、[模拟制度](07_组员独立任务包/A_业务与数据/模拟制度.md)和[补充要求](07_组员独立任务包/A_业务与数据/五角色补充任务.md)。输入在 `07_组员独立任务包/A_业务与数据`，代码与结果保存至 `submissions/A`。用标准库独立实现，不调用项目的核算函数，不把人工表、参考标签或已存模型输出作为程序输入。

~~~powershell
python tools/check.py A --blind
git add -- submissions/A/人工判定表.csv submissions/A/五角色盲审.csv
git commit -m "A 独立完成费用与住宿初判"
~~~

### B · 权限审计

~~~powershell
git switch -c codex/member-b
python tools/start.py B
python -m venv .venv-b
.\.venv-b\Scripts\python.exe -m pip install --only-binary=:all: --require-hashes -r 07_组员独立任务包/B_记忆与审计/requirements-win311.txt
.\.venv-b\Scripts\python.exe 07_组员独立任务包/B_记忆与审计/权限自检.py
.\.venv-b\Scripts\python.exe 07_组员独立任务包/B_记忆与审计/测试骨架.py
~~~

锁定的最小依赖适用 Windows x64、Python 3.11。没有安装网络时可以用组长另发的 B 包。看[任务书](07_组员独立任务包/B_记忆与审计/任务书与报告提纲.md)与[补充要求](07_组员独立任务包/B_记忆与审计/五角色补充任务.md)。把测试骨架复制到 `submissions/B`，另取新文件名，独立编写测试。保留临时库，不能改工作台数据库。执行自己的脚本时仍用 `.venv-b\Scripts\python.exe`。参考示例不计入本人测试。

~~~powershell
python tools/check.py B --blind
git add -- submissions/B/公开字段人工判定表.csv submissions/B/五角色盲审.csv
git commit -m "B 独立完成字段与归档初判"
~~~

## 3　推送到自己的 Fork

第一次保存人工表后即可执行 `git push -u origin HEAD`，保留原始版。程序及实验完成后，按下方流程提交第二次。**B 组员将以下 A 替换为 B**。先看 `git status`，确认结果符合交付清单，再执行后面的命令。

~~~powershell
python tools/check.py A
git status --short
git add -- submissions/A
git diff --cached --stat
git commit -m "A 补交独立实现、用例与实测记录"
git push -u origin HEAD
~~~

如果当前分支之前已建，使用 `git switch codex/member-a` 或 `git switch codex/member-b` 回去继续。需要修正时保留原始提交，再追加新提交。不要强推。

## 4　向组长交一个 PR

1. 打开自己 Fork 的仓库，选刚才推送的分支。点 Compare & pull request。也可在[上游新建 PR](https://github.com/mengbanfu/PrivFlow5-Team/compare) 点 compare across forks。
2. **base repository** 选 `mengbanfu/PrivFlow5-Team`，**base** 选 `main`。**head repository** 选自己的 Fork，**compare** 选本人工作分支。
3. 检查 Files changed 只涉及自己的目录。按模板说明实现、命令、实测和差异。A 在正文写 `Closes #1`，B 写 `Closes #2`，然后点 Create pull request。
4. A 请 B 复算一笔票据异常，B 向 A 演示一次授权及撤销。复核意见写在该 PR 下。修改继续推同一分支，原 PR 会跟着更新。组长验收后合并。

**不熟 Git 的网页办法**　Fork 后在自己的仓库打开 `submissions/A` 或 `submissions/B`，在自己的分支选 Add file → Upload files，拖入本人提交区里的文件，分两次提交。若在自己 Fork 的 main 完成，发 PR 时 compare 也选自己的 main。无需上传整个项目。个人课程报告按老师要求另外提交。

[GitHub 的 Fork 说明](https://docs.github.com/en/pull-requests/how-tos/work-with-forks/fork-a-repo) · [从 Fork 发 PR](https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/creating-a-pull-request-from-a-fork)
