"""Copy a clean, offline PrivFlow demo to a *new* directory. Does not access any user credentials."""

import os
import shutil
import sys
from pathlib import Path

from prepare import ASSETS, sha

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SKIP = {
    "__pycache__",
    ".pytest_cache",
    ".hypothesis",
    ".ruff_cache",
    "node_modules",
    "runtime",
    "work",
    ".venv",
    ".git",
}
BLOCKED = {
    ".pyc",
    ".db",
    ".sqlite",
    ".sqlite3",
    ".dpapi",
    ".log",
    ".part",
    ".env",
    ".key",
    ".pem",
    ".pfx",
    ".p12",
    ".exe",
    ".dll",
    ".bak",
    ".tmp",
    ".wal",
    ".shm",
}


def portable(path):
    if path.name.startswith((".", "~", "$")) or path.name.lower() in SKIP:
        return False
    # A Windows junction is not necessarily identified by is_symlink in Python 3.11.
    return not (path.is_symlink() or getattr(path.lstat(), "st_file_attributes", 0) & 0x400)


def files():
    # Only include public setup helpers and blank submission instructions.
    for name in ("tools/start.py", "tools/check.py", "submissions/A/README.md", "submissions/B/README.md"):
        item = ROOT / name
        if item.is_file() and item.resolve().is_relative_to(ROOT) and portable(item):
            yield item
    for f in ROOT.iterdir():
        if not portable(f):
            continue
        if f.is_file() and f.suffix.lower() in {".md", ".html", ".bat"}:
            yield f
        elif f.is_dir() and f.name.startswith(tuple(f"{n:02}_" for n in range(1, 10))):
            for parent, dirs, names in os.walk(f):
                directory = Path(parent)
                dirs[:] = [d for d in dirs if portable(directory / d)]
                for name in names:
                    item = directory / name
                    if (
                        not portable(item)
                        or not item.is_file()
                        or item.suffix.lower() in BLOCKED
                    ):
                        continue
                    if name.lower().endswith(("-wal", "-shm", "-journal")):
                        continue
                    if directory.name == "models" and name not in {
                        a[0] for a in ASSETS
                    }:
                        continue
                    if (
                        directory.name == "wheels"
                        and name != "verified.txt"
                        and item.suffix != ".whl"
                    ):
                        continue
                    yield item


def check_assets():
    for name, url, digest in ASSETS:
        if (
            not (HERE / "models" / name).is_file()
            or sha(HERE / "models" / name) != digest
        ):
            raise ValueError("缺失或校验失败 " + name + "，应先执行首次准备")
    wheel = HERE / "wheels"
    index = wheel / "verified.txt"
    if not index.exists():
        raise FileNotFoundError("当前为精简包。请使用带 wheels 和权重的本机完整版本。")
    expected = set()
    for entry in index.read_text(encoding="utf-8-sig").splitlines():
        digest, name = entry.split(maxsplit=1)
        if Path(name).name != name or not name.endswith(".whl") or name in expected:
            raise ValueError("安装包清单项异常 " + name)
        expected.add(name)
        if not portable(wheel / name) or sha(wheel / name) != digest.lower():
            raise ValueError("安装包校验失败 " + name)
    if not expected or expected != {f.name for f in wheel.glob("*.whl")}:
        raise ValueError("离线安装包集合与已验证清单不同，请检查 wheels 目录")


def main():
    if len(sys.argv) != 2:
        raise SystemExit("用法　python 复制离线副本.py 新的目标文件夹")
    dry = sys.argv[1] == "--check"
    if not dry:
        destination = Path(sys.argv[1]).expanduser().resolve()
        if destination.exists() or ROOT == destination or ROOT in destination.parents:
            raise SystemExit("请选择项目之外的新目录，不覆盖已有目录。")
    check_assets()
    chosen = list(files())
    manifest = ROOT / "SHA256SUMS.txt"
    if manifest.is_file() and portable(manifest):
        chosen.append(manifest)
    size = sum(f.stat().st_size for f in chosen)
    print("待复制", len(chosen), "个文件", size, "字节。")
    if dry:
        return
    existing = next(p for p in destination.parents if p.exists())
    if shutil.disk_usage(existing).free < size + 128 * 1024**2:
        raise OSError("目标盘空间不足")
    destination.mkdir(parents=True, exist_ok=False)
    for i, src in enumerate(chosen, 1):
        dst = destination / src.relative_to(ROOT)
        dst.parent.mkdir(exist_ok=True, parents=True)
        shutil.copy2(src, dst)
        if sha(src) != sha(dst):
            raise OSError("复制后校验失败 " + dst.name)
        if i % 30 == 0 or src.stat().st_size > 100000000:
            print(i, len(chosen), src.name, flush=True)
    print("复制及校验完成。请在目标电脑运行首次准备.bat。")


if __name__ == "__main__":
    main()
