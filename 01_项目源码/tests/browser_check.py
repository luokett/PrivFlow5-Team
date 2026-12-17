"""Browser acceptance test against the working local deployment, including optional real execution."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[2]
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    page = b.new_page(viewport={"width": 1440, "height": 930}, locale="zh-CN")
    errors = []
    page.on("response", lambda r: print("bad resource", r.status, r.url[:100]) if r.status >= 400 else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "console",
        lambda e: errors.append(e.text[:150]) if e.type == "error" and "favicon" not in e.text else None,
    )
    page.goto("http://127.0.0.1:18873/", wait_until="domcontentloaded")
    page.get_by_role("heading", name="差旅隐私工作台").wait_for()

    def nav(i):
        page.locator("nav button").nth(i).click()

    def snap(i):
        page.wait_for_timeout(550)
        if i in (0, "m0"):
            print(
                "graph",
                i,
                page.locator(".station").count(),
                page.locator(".react-flow__edge-path").count(),
                flush=True,
            )
            page.wait_for_function(
                """() => {
                const box = document.querySelector('.net')?.getBoundingClientRect();
                const nodes = [...document.querySelectorAll('.station')];
                const links = [...document.querySelectorAll('.react-flow__edge-path')];
                return box && nodes.length === 7 && links.length === 6 &&
                  links.every(el => el.getTotalLength() > 0) && nodes.every(n => {
                    const r = n.getBoundingClientRect();
                    return r.width > 40 && r.height > 20 && r.left >= box.left &&
                      r.right <= box.right && r.top >= box.top && r.bottom <= box.bottom &&
                      getComputedStyle(n).visibility === 'visible';
                  });
                }""",
                timeout=6000,
            )
            page.locator(".station.s4").click()
            page.locator(".ant-modal:visible .ant-modal-confirm-title", has_text="角色与权限").wait_for()
            page.locator(".ant-modal:visible .ant-btn-primary").click()
            page.locator(".ant-modal:visible").wait_for(state="hidden")
        page.screenshot(path=root / "work" / f"page{i}.png", full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth+1")

    if "--live" in sys.argv:
        page.get_by_role("button", name="运行策略对照").click()
        page.get_by_text("本次实测", exact=True).wait_for(timeout=150000)
        assert page.locator("tr.focus").count() == 1
        page.get_by_text("本次未命中泄露规则").wait_for()
    for i in range(6):
        nav(i)
        if i == 2:
            with TemporaryDirectory() as folder:
                with page.expect_download() as captured:
                    page.get_by_role("button", name="导出本批审计摘要").click()
                destination = Path(folder) / "audit.json"
                captured.value.save_as(destination)
                receipt = json.loads(destination.read_text(encoding="utf-8"))
            assert receipt["source"] == ("本次实测" if "--live" in sys.argv else "实测回放")
            assert set(receipt) == {"version", "source", "notice", "policies", "exportedAt"}
            assert [r["policy"] for r in receipt["policies"]] == ["B0", "B4", "PF"]
            assert [r["minCandidates"] for r in receipt["policies"]] == [1, 1, 4]
            for r in receipt["policies"]:
                assert set(r) == {
                    "policy",
                    "profile",
                    "k",
                    "completed",
                    "elapsedMs",
                    "minCandidates",
                    "calls",
                    "events",
                }
                assert r["completed"] and r["profile"] == "five" and len(r["calls"]) == 5
                assert [c["model"] for c in r["calls"]] == ["qwen", "mini", "mini", "qwen", "lfm"]
                for call in r["calls"]:
                    assert set(call) == {"role", "model", "tokens", "cached", "ms"}
                for event in r["events"]:
                    assert set(event) == {
                        "src",
                        "to",
                        "channel",
                        "action",
                        "fields",
                        "forbidden",
                        "beforeCount",
                        "afterCount",
                    }
                    assert 1 <= event["afterCount"] <= event["beforeCount"] <= 8
        if i == 3:
            page.get_by_text("审批方还知道其他线索，会怎样？", exact=True).wait_for()
            assert "就能确定 C" in page.locator("article").inner_text()
            assert page.locator("tr.focus").last.inner_text().count("ABC") >= 1
            page.get_by_text("还原反例", exact=True).click()
            risk = page.get_by_test_id("risk")
            page.locator("article .ant-select").nth(1).click()
            page.locator(".ant-select-item-option").get_by_text("民航", exact=True).click()
            risk.get_by_text("66.7% · 超出一半", exact=True).wait_for()
            risk.get_by_role("button", name="试用建议阈值 k = 3").click()
            risk.get_by_text("40% · 达标", exact=True).wait_for()
            risk.locator(".ant-select").first.click()
            page.locator(".ant-select-item-option").get_by_text("至多 1 个", exact=True).click()
            risk.get_by_role("button", name="试用建议阈值 k = 4").click()
            risk.get_by_text("50% · 达标", exact=True).wait_for()
            if "--results" in sys.argv:
                assert risk.locator("tbody tr").count() == 4
                assert "k = 4" in risk.locator("tr.focus").inner_text()
                page.locator(".ant-select-dropdown:visible").first.wait_for(state="hidden")
                risk.screenshot(path=root / "work" / "risk-app.png")
            page.get_by_role("heading", name="地点推断过程").scroll_into_view_if_needed()
        if i == 4:
            page.get_by_role("heading", name="共享记忆", exact=True).wait_for()
        if i == 5:
            page.get_by_test_id("study5").wait_for()
            assert page.get_by_label("选择编号").locator("option").count() == 432
            page.get_by_role("button", name="原版三角色实验").click()
            page.get_by_text("组合推断专项测试").wait_for()
        if i == 5 and "--results" in sys.argv:
            page.get_by_text("导出统计 CSV").wait_for()
            page.get_by_text("不复用决策时的实测耗时").wait_for()
            page.get_by_text("AgentLeak 三方字段选择实验").wait_for()
            page.locator("canvas").first.wait_for()
            for k, v in [("Q", "全 Qwen3"), ("M", "全 Ministral"), ("D", "双模型协作")]:
                page.locator("article .ant-select").first.click()
                page.locator(".ant-select-item-option").get_by_text(v, exact=True).click()
                page.wait_for_timeout(850)
                page.locator("article section").first.screenshot(
                    path=root / "work" / ("realplot" + k + ".png")
                )
        snap(i)
        if i == 4:
            page.get_by_text("隔离库篡改演示").click()
            page.get_by_text("改写前通过", exact=False).wait_for()
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
            if "--live" in sys.argv:
                page.get_by_text("测试权限").first.click()
                page.get_by_text("允许", exact=True).wait_for()
                page.keyboard.press("Escape")
                page.wait_for_timeout(300)
                page.locator("tbody tr").first.locator("button").last.click()
                page.locator(".ant-modal-confirm .ant-btn-primary").click()
                page.locator("tbody tr").first.get_by_text("已撤销", exact=True).wait_for()
                page.get_by_text("测试权限").first.click()
                page.locator(
                    ".ant-modal:visible .ant-modal-confirm-title", has_text="读取权限实测"
                ).wait_for()
                assert page.locator(".ant-modal:visible strong").all_text_contents() == [
                    "拒绝",
                    "拒绝",
                    "拒绝",
                ]
                page.keyboard.press("Escape")
    page.set_viewport_size({"width": 390, "height": 844})
    for i in (0, 1, 2, 3, 4, 5):
        nav(i)
        snap("m" + str(i))
        if i == 5 and "--results" in sys.argv:
            page.locator("article section").first.screenshot(path=root / "work" / "realplotMobile.png")
    print("browser-check", errors[:5])
    b.close()
    assert not errors
