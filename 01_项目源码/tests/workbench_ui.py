"""Check the portable workbench against saved records and optionally check the live local UI."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "work"
WORK.mkdir(exist_ok=True)
BASE = "http://127.0.0.1:18873/"
VIEW = (ROOT / "离线工作台.html").as_uri()
RECORDS = json.loads((ROOT / "08_现场演示与部署" / "界面回放.json").read_text("utf8"))["records"]


def click(area, name):
    area.get_by_role("button", name=name, exact=True).click()


def nav(page, n):
    page.locator("nav button").nth(n).click()
    assert page.locator("nav [aria-current=page]").count() == 1
    assert page.locator("h1").is_visible()


def frame(page):
    page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")


def view(page, name):
    frame(page)
    page.screenshot(path=WORK / (name + ".png"), animations="disabled")


def fit(page, width, tab):
    frame(page)
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (width, tab)
    anchors = page.evaluate("""() => [...document.querySelectorAll(
      'h1,.page-title,.node-text,.station,.letters,.amount,.toolbar,nav button,.stamp,.case-pick button,.index-links,button.policy-button'
    )].filter(e=>e.clientWidth&&(e.scrollWidth>e.clientWidth+2||e.scrollHeight>e.clientHeight+2)).map(e=>e.textContent)""")
    assert not anchors, (width, tab, anchors)
    if tab == 0:
        page.wait_for_function("""() => {
          const box=document.querySelector('.net').getBoundingClientRect()
          const nodes=[...document.querySelectorAll('.station')]
          if (nodes.length!==7) return false
          return nodes.every(n=>{
             const r=n.getBoundingClientRect();
             return r.left>=box.left && r.right<=box.right && r.top>=box.top && r.bottom<=box.bottom
              && r.width>65 && r.height>43 && getComputedStyle(n).pointerEvents==='auto'
          }) && [...document.querySelectorAll('.react-flow__edge-path')].filter(p=>p.getTotalLength()>0).length===6
        }""")
        if width < 800:
            assert page.locator(".compare-scroll").evaluate("s=>s.scrollWidth<=s.clientWidth+1")
        assert page.locator(".decision .answer").is_visible()


def compare(page):
    for i, case in enumerate(RECORDS):
        for kind in ["strategies", "variants"]:
            click(page, "切换回放")
            overlay = page.locator(".ant-drawer:visible")
            section = overlay.get_by_role("group", name="回放类型")
            click(section, "策略对照" if kind == "strategies" else "三版同单对照")
            click(overlay.locator(".case-pick"), case["title"])
            click(overlay, "载入回放")
            overlay.wait_for(state="hidden")
            expected = case[kind]["outputs"]
            assert case["claim"]["ref"] in page.locator(".claim-id").inner_text()
            assert page.get_by_text("实测回放", exact=True).is_visible()
            assert page.locator(".comparison tbody tr").count() == 3
            assert page.locator(".comparison .focus").count() == 1
            for j, item in enumerate(expected):
                row = page.locator(".comparison tbody tr").nth(j)
                row.get_by_role("button").click()
                assert "focus" in row.get_attribute("class")
                assert page.locator(".station").count() == (5 if item["profile"] == "mixed" else 7)
                result = item["result"]
                assert page.locator(".stamp").inner_text() == result["decision"]
                actual = page.locator(".answer strong").inner_text().replace("\n", "").replace(" ", "")
                assert actual == ("—" if result["amount"] is None else f"¥{result['amount']:,}.00"), actual
                last = [e for e in item["events"] if e["to"] == "审批"][-1]["after"]
                assert (
                    "".join(page.locator(".setFoot .letters span:not(.gone)").all_text_contents()) == last
                )
                assert f"{len(item['calls'])} 次" in page.locator(".usage").inner_text()
            if i == 4 and kind == "variants":
                page.evaluate("window.scrollTo(0,0)")
                view(page, "viewer-hold")
        print("checked", case["title"], flush=True)
    assert len(RECORDS) == 11


def export_data(page, name, filename):
    with page.expect_download() as download:
        page.get_by_text(name, exact=False).first.click()
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / filename
        download.value.save_as(path)
        assert path.read_bytes() == (ROOT / "04_实验结果与图表" / filename).read_bytes(), filename


def interactions(page):
    click(page, "查看申请详情")
    drawer = page.locator(".ant-drawer:visible")
    assert "2,000" in drawer.inner_text()
    page.keyboard.press("Escape")
    drawer.wait_for(state="hidden")
    click(page, "收起导航")
    assert page.locator(".narrow").count() == 1
    fit(page, 1440, 0)
    click(page, "展开导航")
    page.locator(".station.s5").focus()
    page.keyboard.press("Enter")
    modal = page.locator(".ant-modal:visible")
    modal.wait_for()
    assert "复核智能体" in modal.inner_text() and "Ministral 3B" in modal.inner_text()
    view(page, "ui-role")
    page.keyboard.press("Escape")
    modal.wait_for(state="hidden")
    click(page, "使用指引")
    click_target = drawer.locator(".guide-link").nth(2)
    click_target.click()
    drawer.wait_for(state="hidden")
    assert page.url.endswith("#messages")
    click(page.locator(".message-log .switch"), "无保护")
    page.locator(".trace-tabs button").last.click()
    assert page.locator(".entry").count() == 4
    assert page.locator(".field-list .flagged").count() == 13
    click(page.locator(".message-log .switch"), "联合推断检查")
    page.locator(".trace-tabs button").last.click()
    assert page.locator(".entry").count() == 0 and page.locator(".empty-trace").is_visible()
    page.go_back()
    page.locator(".decision").wait_for()
    page.go_forward()
    page.locator(".message-log").wait_for()
    nav(page, 3)
    click(page.locator(".inference"), "局部最小披露")
    assert page.locator(".trail-line .single").inner_text() == "A"
    click(page.locator(".inference"), "联合推断检查")
    assert page.locator(".trail-line .single").count() == 0
    nav(page, 1)
    click(page, "同事自费")
    assert "1,250" in page.locator(".estimate").inner_text()
    click(page, "回放三版同单对照")
    assert "人工复核" in page.locator(".decision").inner_text()
    nav(page, 1)
    click(page, "恢复示例")
    page.get_by_label("合成行程说明", exact=True).fill("合成的自定义申请")
    assert page.get_by_role("button", name="回放策略对照").count() == 0
    click(page, "返回总览")
    assert page.locator(".run-error").is_visible()
    assert "人工复核" in page.locator(".decision").inner_text()
    nav(page, 4)
    assert page.locator(".offline-state").is_visible()
    assert page.get_by_text("测试权限", exact=True).count() == 0
    nav(page, 5)
    click(page, "逐笔回查")
    assert page.get_by_label("选择编号").locator("option").count() == 432
    assert abs(page.locator("#study-examples").bounding_box()["y"]) < 104
    export_data(page, "导出业务统计 CSV", "five_metrics.csv")
    click(page, "原版三角色实验")
    page.locator("canvas").first.wait_for()
    for label, name in [
        ("导出统计 CSV", "metrics.csv"),
        ("完整结果 JSON", "summary.json"),
        ("导出 JSON", "composition.json"),
    ]:
        export_data(page, label, name)
    print("PASS drawer, keyboard, history, filters, custom draft, all four offline exports", flush=True)


def open_page(browser, live, errors, requests):
    page = browser.new_page(
        viewport={"width": 1440, "height": 930}, locale="zh-CN", reduced_motion="reduce", offline=not live
    )
    page.set_default_timeout(6500)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda e: errors.append(e.text[:180]) if e.type == "error" else None)
    page.on(
        "request",
        lambda r: (
            requests.append(r.url[:180])
            if not (r.url.startswith(BASE) if live else r.url == VIEW)
            else None
        ),
    )
    page.goto(BASE if live else VIEW, wait_until="networkidle")
    page.get_by_text("实测回放", exact=True).wait_for()
    return page


def responsive(page):
    widths = [
        (1440, 930),
        (1920, 1080),
        (1366, 768),
        (1280, 800),
        (1201, 870),
        (1024, 768),
        (960, 930),
        (768, 1024),
        (540, 900),
        (390, 844),
        (360, 800),
        (320, 740),
    ]
    for w, h in widths:
        page.set_viewport_size({"width": w, "height": h})
        for tab in range(6):
            nav(page, tab)
            if tab == 5:
                page.get_by_test_id("study5").wait_for()
            fit(page, w, tab)
            if (tab == 0 and w in (1440, 1366, 1024, 390)) or (w == 390 and tab == 1):
                view(page, f"ui-width-{w}-{tab}")
        print("responsive", w, "PASS", flush=True)


def live_check(page):
    for mode in ("reduce", "no-preference", "reduce"):
        page.emulate_media(reduced_motion=mode)
        frame(page)
        click(page, "查看本机模型服务")
        page.locator(".services").wait_for()
        assert page.locator(".service").count() == 3
        click(page, "刷新状态")
        page.locator(".service-state").click()
        page.locator(".services").wait_for(state="hidden")
    if page.get_by_role("button", name="全屏展示").count():
        click(page, "全屏展示")
        page.get_by_role("button", name="退出全屏").wait_for()
        click(page, "退出全屏")
        page.get_by_role("button", name="全屏展示").wait_for()
    nav(page, 4)
    page.locator(".vault").wait_for()
    check = page.get_by_label("搜索授权")
    check.fill("no-such-case")
    assert page.locator(".vault .empty-trace").is_visible()
    click(page, "清除筛选")
    if page.locator(".vault tbody tr").count():
        prefix = page.locator(".vault code").first.inner_text()
        check.fill(prefix)
        assert page.locator(".vault code").count() > 0
        assert all(v == prefix for v in page.locator(".vault code").all_text_contents())
        check.fill("")
    for idx, key in enumerate(["valid", "expired", "revoked"], 1):
        page.locator(".vault .switch button").nth(idx).click()
        assert page.locator(".grant:not(." + key + ")").count() == 0
    page.get_by_label("筛选审计动作").select_option("write")
    assert all(t == "写入" for t in page.locator(".chain tbody td:nth-child(3)").all_text_contents())
    print("PASS service, grant and audit filters")


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        errors = []
        requests = []
        tab = open_page(browser, False, errors, requests)
        view(tab, "ui-viewer")
        assert tab.get_by_text("离线阅览", exact=True).is_visible()
        assert tab.get_by_role("button", name="运行策略对照").count() == 0
        interactions(tab)
        tab.close()
        tab = open_page(browser, False, errors, requests)
        compare(tab)
        tab.close()
        tab = open_page(browser, False, errors, requests)
        responsive(tab)
        tab.close()
        if "--live" in sys.argv:
            tab = open_page(browser, True, errors, requests)
            live_check(tab)
            tab.close()
        assert not errors and not requests, (errors, requests)
        print(
            "PASS 22 recorded batches, 66 rows, 12 viewport sizes, no external requests or browser errors"
        )
        browser.close()


if __name__ == "__main__":
    main()
