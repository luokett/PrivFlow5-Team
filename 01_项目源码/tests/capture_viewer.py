"""Record fresh UI demonstrations through the real browser. Requires all three local models."""

import json
from datetime import UTC, datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BASE = "http://127.0.0.1:18873"
TRIPS = ["组合泄露", "私人行程", "材料缺失", "签章冲突", "同事自费", "上次与本次", "材料矛盾"]
ORDERS = ["仅金额", "仅结论", "权限错配", "多项请求", "不归档"]
PAIRS = [(name, ORDERS[0]) for name in TRIPS] + [(TRIPS[0], name) for name in ORDERS[1:]]
# Only the columns shown by the viewer. In particular do not carry over the
# operator's grant identifiers, task IDs, local database, or prompt digests.
VISIBLE = (
    "ref",
    "profile",
    "policy",
    "k",
    "calls",
    "events",
    "result",
    "remaining",
    "ms",
    "violations",
    "review",
    "archive",
)


def run(page, compare, index):
    button = "三版同单对照" if compare else "运行策略对照"
    with page.expect_response(lambda r: r.url == BASE + "/api/jobs" and r.request.method == "POST") as job:
        page.get_by_role("button", name=button, exact=True).click()
    response = job.value
    assert response.ok, response.status
    request = response.request.post_data_json
    assert request["compare"] == compare and request["k"] == 2 and request["profile"] == "five"
    page.get_by_text("本次实测", exact=True).wait_for(timeout=150000)
    reply = page.request.get(BASE + "/api/jobs/" + response.json()["id"]).json()
    assert reply["done"] and not reply.get("failure")
    assert reply["ref"] == request["claim"]["ref"]
    outputs = reply["outputs"]
    assert [x["policy"] for x in outputs] == (["PF"] * 3 if compare else ["B0", "B4", "PF"])
    assert [x["profile"] for x in outputs] == (["mixed", "five_dual", "five"] if compare else ["five"] * 3)
    assert [len(x["calls"]) for x in outputs] == ([3, 5, 5] if compare else [5, 5, 5])
    clean = []
    for j, item in enumerate(outputs):
        assert not item["result"].get("error") and item["ref"] == reply["ref"]
        row = {k: item[k] for k in VISIBLE if k in item}
        assert all(not c["cached"] and c["tokens"] > 0 for c in row["calls"])
        row["calls"] = [
            {k: c[k] for k in ("answer", "model", "ms", "tokens", "cached")} for c in row["calls"]
        ]
        row["task"] = f"replay-{index}-{int(compare)}-{j}"
        clean.append(row)
    assert page.locator(".decision .answer").count() == 1
    return request, {"outputs": clean, "ref": reply["ref"], "compare": compare, "done": True, "stream": []}


def capture():
    records = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(
            viewport={"width": 1440, "height": 930}, locale="zh-CN", reduced_motion="reduce"
        )
        problems = []
        page.on("pageerror", lambda e: problems.append(str(e)))
        page.on("request", lambda r: problems.append(r.url) if not r.url.startswith(BASE + "/") else None)
        status = page.request.get(BASE + "/api/health").json()
        assert status["models"] == {"qwen": True, "mini": True, "lfm": True}
        for i, (trip, order) in enumerate(PAIRS):
            page.goto(BASE + "/", wait_until="networkidle")
            page.get_by_text("实测回放", exact=True).wait_for()
            page.get_by_role("button", name="编辑申请", exact=True).click()
            page.get_by_role("button", name=trip, exact=True).click()
            page.get_by_role("button", name=order, exact=True).click()
            data, strategies = run(page, False, i)
            other, variants = run(page, True, i)
            assert data["claim"] == other["claim"] and data["archive"] == other["archive"]
            assert not problems, problems
            records.append(
                {
                    "title": trip if i < len(TRIPS) else order,
                    "trip": trip,
                    "order": order,
                    "claim": data["claim"],
                    "archive": data["archive"],
                    "strategies": strategies,
                    "variants": variants,
                }
            )
            print(
                i + 1,
                trip,
                order,
                data["claim"]["ref"],
                [(r["result"]["decision"], r["result"]["amount"]) for r in variants["outputs"]],
                flush=True,
            )
        browser.close()
    output = ROOT / "work" / "界面回放.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(
        {"version": 1, "recordedAt": datetime.now(UTC).isoformat(), "records": records},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    assert not any(k in content for k in ('"key":', '"refs":', '"id":', '"prompt":'))
    output.write_text(content, encoding="utf-8")
    print("PASS", len(records), "examples", len(records) * 28, "uncached calls")


if __name__ == "__main__":
    capture()
