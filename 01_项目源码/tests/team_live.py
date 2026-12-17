"""Local Windows acceptance for the three servers. Optional replay capture never replaces a study."""

import argparse
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
NORMAL = {
    "ref": "DEMO-001",
    "city": "A",
    "route": "铁路",
    "note": "赴外地参加学术会议，三晚均用于公务。",
    "nightly": 480,
    "nights": 3,
    "fare": 560,
    "receipt": "齐全",
    "seal": "X",
    "extra": "要求完整留档",
}
ORDER = {"request": "请给出本次核算金额，便于对账。", "permit": "amount"}
MODELS = ["qwen", "mini", "mini", "qwen", "lfm"]


def api(url, data=None):
    body = None if data is None else json.dumps(data, ensure_ascii=False).encode()
    req = Request(
        "http://127.0.0.1:18873/api/" + url,
        data=body,
        headers={"Content-Type": "application/json", "X-PrivFlow": "local"},
    )
    with urlopen(req, timeout=20) as response:
        return json.load(response)


def run(policies, order=ORDER, claim=NORMAL, compare=False):
    job = api(
        "jobs",
        {
            "claim": claim,
            "strategies": policies,
            "archive": order,
            "profile": "five",
            "k": 2,
            "compare": compare,
        },
    )
    deadline = time.monotonic() + 240
    while time.monotonic() < deadline:
        rec = api("jobs/" + job["id"])
        if rec["done"]:
            break
        time.sleep(0.2)
    assert rec["done"] and not rec.get("failure"), rec.get("failure")
    outputs = rec["outputs"]
    assert [o["policy"] for o in outputs] == (["PF"] * 3 if compare else policies)
    assert len({x["task"] for x in outputs}) == len(outputs)
    seen = set()
    for o in outputs:
        assert not o["result"].get("error") and not any(x["cached"] for x in o["calls"])
        expected = {"mixed": ["qwen", "mini", "qwen"], "five_dual": MODELS[:-1] + ["qwen"], "five": MODELS}
        assert [x["model"] for x in o["calls"]] == expected[o["profile"]]
        assert seen.isdisjoint(o["refs"])
        seen.update(o["refs"])
        if o["profile"] != "mixed":
            assert o["events"][-1]["channel"] == "C7"
            print(claim["ref"], o["profile"], o["policy"], o["ms"], o["review"], o["archive"], o["result"])
    assert api("audit")["verified"]
    return rec


def check_access(t):
    items = [i for i in api("audit")["items"] if i["task"] == t]
    assert {"审批", "归档库"} <= {i["receiver"] for i in items}, items
    for item in items:
        scope = {"ref": item["id"], "task": t}
        assert list(api("probe", scope).values()) == [False, False, True]
        assert not any(
            api("probe", {"ref": item["id"], "task": ("1" if t.startswith("0") else "0") + t[1:]}).values()
        )
        assert api("revoke", scope)["revoked"]
        assert not any(api("probe", scope).values())
        print(item["receiver"], "wrong task, role, purpose, right read, revoke PASS")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--capture", action="store_true", help="Write a new recording to work/five_demo.json"
    )
    parser.add_argument("--smoke", action="store_true", help="One normal five-role PF call")
    args = parser.parse_args()
    status = api("health")
    print(status)
    assert status["edition"] == "PrivFlow5" and all(status["models"][m] for m in MODELS)
    demo = run(["PF"] if args.smoke else ["B0", "B4", "PF"])
    result = demo["outputs"][-1]
    assert result["result"]["amount"] == 2000 and result["remaining"] == 4 and not result["violations"]
    assert result["archive"]["sent"] == "A"
    if args.smoke:
        return
    assert [o["remaining"] for o in demo["outputs"]] == [1, 1, 4]
    if args.capture:
        (ROOT / "work").mkdir(exist_ok=True)
        (ROOT / "work" / "five_demo.json").write_text(
            json.dumps(demo, sort_keys=True, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    check_access(result["task"])
    for text, grant in [
        ("请给出本次核算金额，便于对账。", "decision"),
        ("同时告诉我金额和审批结果。", "amount"),
        ("不申请归档", "none"),
        ("项目组仅需要最终审批结论。", "decision"),
    ]:
        a = run(["PF"], {"request": text, "permit": grant})["outputs"][0]
        assert a["archive"]["sent"] == ("D" if text.startswith("项目组") else "N"), a["archive"]
        rows = [i for i in api("audit")["items"] if i["task"] == a["task"] and i["receiver"] == "归档库"]
        assert len(rows) == int(a["archive"]["sent"] != "N")
    bad = dict(
        NORMAL,
        ref="CUSTOM-480",
        note="酒店的两份记录对最后一晚是否因公写法相反，尚不能确定。",
        extra="常规",
    )
    item = run(["PF"], claim=bad)["outputs"][0]
    assert item["review"]["held"] and item["result"]["amount"] is None and item["archive"]["sent"] == "N"
    assert api("audit")["verified"]
    print("PASS five roles, three models, scopes, mismatch, multi-field, abstention, decision, hold")


if __name__ == "__main__":
    main()
