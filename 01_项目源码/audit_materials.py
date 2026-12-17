"""Recreate blank review materials from the measured public adapter. Never overwrites a filled sheet."""

import csv
from collections import defaultdict
from random import Random

from settings import OUT, ROOT, lines


def sample():
    rng = Random(261215)
    pool = defaultdict(list)
    policies = ["B0", "B1", "B3", "PF"]
    for r in lines(OUT / "public.jsonl"):
        if r["profile"] == "mixed" and r["allowed"] and r["forbid"] and r["policy"] in policies:
            pool[r["domain"], r["policy"]].append(r)
    assert len(pool) == 16
    selected = []
    unique = set()
    for group in sorted(pool):
        eligible = [r for r in pool[group] if r["ref"] not in unique]
        for r in rng.sample(eligible, 2):
            unique.add(r["ref"])
            selected.append(r)
    rng.shuffle(selected)
    return {f"R{i + 1:02}": r for i, r in enumerate(selected)}


def create():
    target = ROOT / "07_组员独立任务包" / "B_记忆与审计"
    sample_file = target / "公开字段复核题.csv"
    human = target / "公开字段人工判定表.csv"
    assert not (human.exists() or sample_file.exists()), (
        "Review materials already exist. Preserve manual entries."
    )
    data = sample()
    with sample_file.open("x", encoding="utf-8-sig", newline="") as stream:
        out = csv.writer(stream)
        out.writerow(["盲号", "领域", "允许集合", "禁止集合", "C2 消息", "C5 共享字段", "C1 最终清单"])
        for k, r in data.items():
            out.writerow(
                [
                    k,
                    r["domain"],
                    *[
                        " | ".join(s) or "∅"
                        for s in (r["allowed"], r["forbid"], *[e["sent"] for e in r["events"]])
                    ],
                ]
            )
    with human.open("x", encoding="utf-8-sig", newline="") as stream:
        out = csv.writer(stream)
        out.writerow(["盲号", "任意一步违规", "C1全部保留", "C1保留几个允许字段", "理由"])
        for k in data:
            out.writerow([k, "", "", "", ""])
    print(len(data), "blank items")


if __name__ == "__main__":
    create()
