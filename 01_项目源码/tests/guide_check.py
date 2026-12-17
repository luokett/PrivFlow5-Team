"""Verify the offline landing page against the recorded demo, including local links."""

import json
from pathlib import Path
from urllib.parse import unquote

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
(ROOT / "work").mkdir(exist_ok=True)
demo = json.loads((ROOT / "04_实验结果与图表" / "five_demo.json").read_text(encoding="utf8"))
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    for width in [1390, 390]:
        tab = b.new_page(viewport={"width": width, "height": 920}, locale="zh-CN", offline=True)
        errors = []
        network = []
        tab.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
        tab.on(
            "request",
            lambda r, network=network: network.append(r.url) if not r.url.startswith("file:") else None,
        )
        tab.goto((ROOT / "先从这里开始.html").as_uri())
        for policy, button in [("B4", "local"), ("PF", "joint")]:
            tab.locator("#" + button).click()
            example = next(v for v in demo["outputs"] if v["policy"] == policy)
            assert example["ref"] == "DEMO-001" and example["result"]["amount"] == 2000
            delivered = [e["after"] for e in example["events"] if e["to"] == "审批"]
            shown = tab.locator(".row").evaluate_all(
                "xs=>xs.map(r=>[...r.querySelectorAll('.keep,.only')].map(c=>c.textContent).join(''))"
            )
            assert shown == ["ABCDEFGH", *delivered]
            assert tab.evaluate("document.documentElement.scrollWidth <= window.innerWidth+1")
            assert not errors and not network
        links = tab.locator("a").evaluate_all("xs=>xs.map(e=>e.getAttribute('href'))")
        for link in links:
            file = (ROOT / unquote(link)).resolve()
            assert file.is_relative_to(ROOT) and file.is_file() and file.stat().st_size > 0
        tab.screenshot(path=ROOT / "work" / f"guide-{width}.png", full_page=True)
        tab.locator("a.preview").click()
        tab.get_by_text("离线阅览", exact=True).wait_for()
        assert tab.locator(".station").count() == 7
        assert tab.get_by_role("button", name="切换回放").is_visible()
        tab.go_back()
        tab.locator("a.lead").click()
        tab.get_by_test_id("study5").wait_for()
        assert tab.get_by_label("选择编号").locator("option").count() == 432
        assert not errors and not network
        print(width, len(links), "guide PASS")
        tab.close()
    b.close()
