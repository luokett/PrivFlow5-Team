"""Prepare one student's writable files from the public templates. Never replace existing work."""

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AREAS = {"A": "A_业务与数据", "B": "B_记忆与审计"}


def prepare(role, root=ROOT):
    source = root / "07_组员独立任务包" / AREAS[role]
    dest = root / "submissions" / role
    if not (source / "模板").is_dir() or not dest.is_dir():
        raise ValueError("请保留仓库目录结构，在完整仓库内执行。")
    if dest.resolve() != root / "submissions" / role or dest.is_symlink():
        raise ValueError("请使用仓库中的普通提交目录。")
    templates = sorted(path for path in (source / "模板").iterdir() if path.is_file())
    if not templates:
        raise ValueError("找不到任务模板。")
    for template in templates:
        target = dest / template.name
        try:
            with target.open("xb") as output:
                output.write(template.read_bytes())
            print("已创建", target.relative_to(root))
        except FileExistsError:
            print("已保留", target.relative_to(root))
    print(
        "请阅读",
        (source / "任务书与报告提纲.md").relative_to(root),
        "和五角色补充任务.md",
    )
    print(
        "结果写入", dest.relative_to(root), "。提交前运行 python tools/check.py", role
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="初始化独立任务，已有文件不会被覆盖")
    cli.add_argument("role", choices=tuple(AREAS), type=str.upper)
    prepare(cli.parse_args().role)
