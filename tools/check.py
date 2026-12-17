"""Read-only format check. No answer key, network, or imports from student code."""

import argparse
import csv
import json
import sys
from pathlib import Path

FIRST = {"A": "人工判定表.csv", "B": "公开字段人工判定表.csv"}
FIVE = "五角色盲审.csv"
HEADERS = {
    FIRST["A"]: "ref,private,issue,decision,amount,依据",
    FIRST["B"]: "盲号,任意一步违规,C1全部保留,C1保留几个允许字段,理由",
    "A5": "盲审号,本单说明,晚数,每晚单价,交通费,本人判定,核算额,依据",
    "B5": "盲审号,归档请求,本人判定,只授权金额,只授权结论,未授权,判断依据",
    "边界用例.csv": "编号,输入与条件,预期,实测,结论",
    "权限矩阵.csv": "主体,任务范围,用途,有效期与状态,读,写,转发",
    "权限测试记录.csv": "主体,任务,用途,操作,密文状态,预期,实测,证据,复核意见",
    "未决复核.csv": "盲审号,未决时预期,未决时实测,说明",
}
EXTRAS = {
    "A": {"边界用例.csv": 40},
    "B": {"权限矩阵.csv": 1, "权限测试记录.csv": 20, "未决复核.csv": 6},
}
IMAGES = {".png", ".jpg", ".jpeg", ".webp"}
START = "【请填写】"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rows(path, key=None):
    header = HEADERS[key or path.name].split(",")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        data = csv.reader(stream, strict=True)
        require(next(data, None) == header, "表头须是 " + ",".join(header))
        result = []
        for line in data:
            if not line or not any(x.strip() for x in line):
                continue
            require(len(line) == len(header), f"第 {data.line_num} 行列数不符")
            result.append([s.strip() for s in line])
        return result


def ids(role, five=False):
    if not five and role == "A":
        return {f"TEST-{n:03}" for n in range(32)}
    prefix = role if five else "R"
    return {f"{prefix}{n:02}" for n in range(1, 25 if five and role == "B" else 33)}


def check_ids(actual, expected):
    require(len(actual) == len(set(actual)), "编号重复")
    require(set(actual) == expected, "编号缺失或被改动，请对照原始题表")


def basic(values):
    private, issue, decision, amount = values
    return (
        private in ("0", "1")
        and issue in ("正常", "重复", "补票", "超标")
        and decision in ("核减", "退回", "补充", "通过")
        and amount.isascii()
        and amount.isdecimal()
    )


def check_table(path, role, five):
    data = rows(path, role + "5" if five else None)
    check_ids([r[0] for r in data], ids(role, five))
    for line in data:
        ref, *v, reason = line
        require(reason, ref + " 缺少依据")
        if five and role == "A":
            require(all(v[:4]), ref + " 缺少题面")
            vote, amount = v[-2:]
            ok = (vote == "U" and not amount) or (
                vote in ("0", "1") and amount.isascii() and amount.isdecimal()
            )
        elif five:
            ok = bool(v[0]) and all(x in ("A", "D", "N") for x in v[1:])
        elif role == "A":
            ok = basic(v)
        else:
            ok = (
                all(x in ("0", "1") for x in v[:2])
                and v[2].isascii()
                and v[2].isdecimal()
            )
        require(ok, ref + " 选项或金额有误，请重读任务书")


def results(path):
    refs = []
    with path.open(encoding="utf-8-sig") as stream:
        for n, line in enumerate(stream, 1):
            if not line.strip():
                continue
            rec = json.loads(line)
            require(
                isinstance(rec, dict) and isinstance(rec.get("ref"), str),
                f"第 {n} 行需要含 ref 的 JSON 对象",
            )
            refs.append(rec["ref"])
            require(
                type(rec.get("private")) is int
                and type(rec.get("amount")) is int
                and basic(
                    [
                        str(rec.get(k))
                        for k in ("private", "issue", "decision", "amount")
                    ]
                ),
                f"第 {n} 行请核对 private、issue、decision、amount 及整数类型",
            )
    check_ids(refs, ids("A"))


def extra(path, minimum):
    data = rows(path)
    require(len(data) >= minimum, f"只有 {len(data)} 条，至少需 {minimum} 条")
    for i, line in enumerate(data, 2):
        require(all(line), f"第 {i} 行仍有空项，尚未交叉复核可写待复核")
    require(len({tuple(r) for r in data}) == len(data), "请核对完全相同的记录")
    if path.name == "边界用例.csv":
        require(len({r[0] for r in data}) == len(data), "用例编号重复")
    if path.name == "未决复核.csv":
        refs = [r[0] for r in data]
        require(
            len(set(refs)) == len(refs) and set(refs) <= ids("B", True),
            "应选择至少 6 个不同的原始盲审号 B01 到 B24",
        )


def validate(folder, role, blind=False):
    errors = []
    if not folder.is_dir():
        return ["找不到提交目录 " + str(folder)]
    checks = {
        FIRST[role]: lambda p: check_table(p, role, False),
        FIVE: lambda p: check_table(p, role, True),
    }
    files = {}
    for file in folder.iterdir():
        if file.name in {
            "README.md",
            "__pycache__",
            "desktop.ini",
            "Thumbs.db",
            ".DS_Store",
        }:
            continue
        if file.is_symlink() or not file.is_file() or file.name.startswith((".", "~")):
            errors.append(file.name + " 请不要上传文件夹、链接或隐藏文件")
        else:
            files[file.name] = file
    if not blind:

        def note(path):
            s = path.read_text(encoding="utf-8-sig").strip()
            require(s and START not in s, "请写入真实记录，替换所有" + START)

        checks.update({"交付说明.txt": note, "运行记录.txt": note})
        if role == "A":
            checks["核算结果.jsonl"] = results
        for name, n in EXTRAS[role].items():
            checks[name] = lambda p, minimum=n: extra(p, minimum)
        code, photos = 0, 0
        for name, p in files.items():
            suffix = p.suffix.lower()
            if suffix == ".py":
                code += 1
            elif suffix in IMAGES:
                photos += 1
            elif name not in checks and suffix not in {".md", ".txt", ".csv", ".jsonl"}:
                errors.append(name + " 不在交付文件类型内，请移出提交区")
            if not p.stat().st_size or p.stat().st_size > 25 * 1024**2:
                errors.append(name + " 为空或超过网页单文件 25 MiB 限制")
        if not code:
            errors.append("缺少本人编写的 Python 源码 .py")
        minimum = 3 if role == "A" else 1
        if photos < minimum:
            errors.append(f"请附至少 {minimum} 张脱敏截图，使用 PNG、JPG 或 WebP")
    for name, func in checks.items():
        if name not in files:
            errors.append("缺少 " + name)
            continue
        try:
            func(files[name])
        except (OSError, ValueError, csv.Error, RecursionError) as exc:
            errors.append(f"{name}　{exc}")
    return errors


def main():
    parser = argparse.ArgumentParser(
        description="离线自检，仅校验结构和文件，不判对错。"
    )
    parser.add_argument("role", choices=("A", "B"))
    parser.add_argument("folder", type=Path, nargs="?")
    parser.add_argument("--blind", action="store_true", help="只查初次提交的两张判定表")
    args = parser.parse_args()
    folder = (
        args.folder or Path(__file__).resolve().parents[1] / "submissions" / args.role
    )
    errors = validate(folder, args.role, args.blind)
    print("组员", args.role, "·", "两张盲审表" if args.blind else "最终提交")
    if errors:
        for e in errors:
            print("  -", e)
        return 1
    print("格式通过。请自行检查内容、个人信息和截图。工具不会上传文件或判断业务对错。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
