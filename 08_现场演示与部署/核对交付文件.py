"""Check the published file list offline. No imports from the application, no changes to files."""

import re
from hashlib import file_digest
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]


def verify(root=ROOT):
    root = root.resolve()
    manifest = root / "SHA256SUMS.txt"
    seen = set()
    errors = []
    for i, line in enumerate(manifest.read_text(encoding="utf-8-sig").splitlines(), 1):
        match = re.fullmatch(r"([a-f0-9]{64})  (.+)", line)
        if not match:
            raise ValueError(f"清单第 {i} 行格式有误")
        expected, name = match.groups()
        rel = PurePosixPath(name)
        if (
            rel.is_absolute()
            or ".." in rel.parts
            or name != rel.as_posix()
            or "\\" in name
            or ":" in name
            or name.casefold() in seen
        ):
            raise ValueError(f"清单第 {i} 行路径有误或重复")
        seen.add(name.casefold())
        f = root.joinpath(*rel.parts)
        if not f.resolve().is_relative_to(root) or f.is_symlink():
            raise ValueError(f"清单第 {i} 行路径指向目录外或链接")
        if not f.is_file():
            errors.append(f"缺失　{name}")
            continue
        with f.open("rb") as source:
            actual = file_digest(source, "sha256").hexdigest()
        if actual != expected:
            errors.append(f"有修改　{name}")
    if not seen:
        raise ValueError("清单为空")
    if errors:
        raise ValueError("\n".join(errors))
    return len(seen)


if __name__ == "__main__":
    try:
        count = verify()
    except (ValueError, OSError) as exc:
        raise SystemExit("交付文件未通过核验\n" + str(exc)) from None
    print(f"与交付清单一致，共 {count} 个文件。额外文件及模型资源不在此检查范围。")
