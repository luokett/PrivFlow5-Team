"""Exercise the recorded S5 explorer offline, plus optional live browser workflows."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "04_实验结果与图表"
WORK = ROOT / "work"
WORK.mkdir(exist_ok=True)
ROWS = json.loads((OUT / "five_explorer.json").read_text(encoding="utf-8"))
SUMMARY = json.loads((OUT / "five_summary.json").read_text(encoding="utf-8"))


def check_screen(page):
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    assert page.get_by_test_id("study5").is_visible()


def filters(page, width):
    page.get_by_test_id("explore").wait_for()
    group = page.get_by_label("材料组")
    choice = page.get_by_label("筛选结果")
    ids = page.get_by_label("选择编号")
    assert ids.input_value() == "CUSTOM-112"
    assert len(ROWS) == 432
    assert SUMMARY["measured"]["calls"] == 8816
    costs = page.get_by_test_id("tradeoff")
    slider = costs.get_by_role("slider", name="每次错误直出的代价")
    slider.focus()
    for key, expected, winner in [
        ("Home", ["0", "19"], "三角色成本低 19"),
        ("PageUp", ["17", "22"], "三角色成本低 5"),
        ("PageUp", ["34", "25"], "五角色成本低 9"),
        ("End", ["170", "49"], "五角色成本低 121"),
    ]:
        slider.press(key)
        assert costs.locator(".cost-comparison strong").all_text_contents() == expected
        assert winner in costs.get_by_role("status").last.inner_text()
        check_screen(page)
    slider.press("Home")
    slider.press("PageUp")
    slider.press("PageUp")
    costs.screenshot(path=WORK / f"cost-{width}.png")
    page.evaluate("window.scrollTo(0,0)")
    for key, n in [("main", 320), ("contrast", 32), ("transfer", 64), ("unclear", 16), ("all", 432)]:
        group.select_option(key)
        assert ids.locator("option").count() == n
    for cond, match in {
        "caught": lambda a, b, t: a["wrong_auto"] and b["held"],
        "cost": lambda a, b, t: a["correct"] and b["held"],
        "wrong": lambda a, b, t: b["wrong_auto"],
        "held": lambda a, b, t: b["held"],
        "blocked": lambda a, b, t: b["intent"] != "N" and b["sent"] == "N",
        "archive": lambda a, b, t: b["intent"] != t["intent"],
    }.items():
        choice.select_option(cond)
        expected = [r["ref"] for r in ROWS if match(r["results"][0], r["results"][2], r["truth"])]
        assert ids.locator("option").evaluate_all("xs=>xs.map(n=>n.value)") == expected
        if expected:
            ids.select_option(expected[-1])
        check_screen(page)
    choice.select_option("all")
    ids.select_option("CUSTOM-112")
    page.screenshot(path=WORK / f"study5-{width}.png", full_page=True)


def live(page):
    def nav(i):
        page.locator("nav button").nth(i).click()

    def click(t):
        page.get_by_role("button", name=t, exact=True).click()

    def run(name):
        with page.expect_response(
            lambda res: res.request.method == "POST" and res.url.endswith("/api/jobs")
        ) as cap:
            click(name)
        started = cap.value
        assert started.status == 200
        task = started.json()["id"]
        page.get_by_text("本次实测", exact=True).wait_for(timeout=150000)
        page.wait_for_timeout(650)
        result = page.request.get("http://127.0.0.1:18873/api/jobs/" + task).json()
        assert result["done"] and not result.get("failure")
        assert all(not o["result"].get("error") for o in result["outputs"])
        return result["outputs"]

    def store(name, loc):
        loc.screenshot(path=WORK / (name + ".png"), animations="disabled")

    page.goto("http://127.0.0.1:18873/", wait_until="networkidle")
    page.get_by_text("实测回放", exact=True).wait_for()
    demo = run("运行策略对照")
    assert [x["remaining"] for x in demo] == [1, 1, 4]
    assert [x["result"]["amount"] for x in demo] == [2000] * 3
    store("home", page.locator(".duo"))
    store("network", page.locator(".scene .net"))
    store("receipt5", page.get_by_test_id("team-decisions"))
    nav(3)
    store("protected", page.locator("article section").first)
    nav(1)
    click("同事自费")
    three = run("三版同单对照")
    assert [r["profile"] for r in three] == ["mixed", "five_dual", "five"]
    assert [len(r["calls"]) for r in three] == [3, 5, 5]
    tab = page.get_by_test_id("variants")
    assert tab.locator("tbody tr").count() == 3
    print("live comparison", tab.inner_text())
    store("variants", tab.locator(".."))
    store("review5", page.get_by_test_id("team-decisions"))
    tab.get_by_role("button", name="三角色 · 双模型").click()
    assert page.locator(".station").count() == 5 and page.get_by_test_id("team-decisions").count() == 0
    tab.get_by_role("button", name="五角色 · 双模型").click()
    assert "复核" in page.get_by_test_id("team-decisions").inner_text()
    tab.get_by_role("button", name="五角色 · 三模型").click()
    assert page.locator(".station").count() == 7
    nav(1)
    click("上次与本次")
    wrong = run("三版同单对照")
    print("second comparison", [o["result"]["amount"] for o in wrong])
    store("shared-error5", tab.locator(".."))
    nav(1)
    click("材料矛盾")
    a = run("运行策略对照")
    for o in a:
        assert o["review"]["held"] and o["result"]["amount"] is None and o["archive"]["sent"] == "N"
    click("账单含 0 晚私人住宿")
    assert "这笔申请仍在等待人工确认" in page.locator("article").inner_text()
    for name in ["权限错配", "多项请求"]:
        nav(1)
        click("组合泄露")
        click(name)
        outputs = run("运行策略对照")
        assert all(o["archive"]["sent"] == "N" for o in outputs)
        print(name, outputs[-1]["archive"])
        if name == "权限错配":
            store("denied5", page.get_by_test_id("team-decisions"))
    nav(5)
    page.get_by_test_id("study5").wait_for()
    page.get_by_label("筛选结果").select_option("archive")
    area = page.get_by_test_id("explore")
    assert "没有匹配" not in area.inner_text()
    store("archcase", area)
    with TemporaryDirectory() as folder:
        with page.expect_download() as file:
            page.get_by_role("link", name="导出业务统计 CSV", exact=False).click()
        dest = Path(folder) / "stats.csv"
        file.value.save_as(dest)
        assert dest.read_bytes() == (OUT / "five_metrics.csv").read_bytes()
    print("live PASS")


with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    errors = []
    external = []
    for width in (1440, 1024, 390):
        page = browser.new_page(viewport={"width": width, "height": 960}, locale="zh-CN", offline=True)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: external.append(r.url) if not r.url.startswith("file:") else None)
        page.goto((ROOT / "五角色离线实验.html").as_uri())
        filters(page, width)
        print(width, "offline filters PASS")
        page.close()
    if "--live" in sys.argv:
        page = browser.new_page(
            viewport={"width": 1500, "height": 1016}, locale="zh-CN", reduced_motion="reduce"
        )
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "request",
            lambda r: external.append(r.url) if not r.url.startswith("http://127.0.0.1:18873/") else None,
        )
        live(page)
    assert not errors and not external, (errors, external)
    browser.close()
