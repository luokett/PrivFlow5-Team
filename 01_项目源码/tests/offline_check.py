import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

R = Path(__file__).resolve().parents[2]
(R / "work").mkdir(exist_ok=True)
preview = "--preview" in sys.argv
file = R / ("work/preview.html" if preview else "离线查看实验.html")
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    for width in [1420, 390]:
        page = browser.new_page(viewport={"width": width, "height": 930}, locale="zh-CN", offline=True)
        net = []
        errors = []
        page.on("pageerror", lambda ex, errors=errors: errors.append(str(ex)))
        page.on(
            "request", lambda req, net=net: net.append(req.url) if not req.url.startswith("file:") else None
        )
        page.goto(file.as_uri(), wait_until="load")
        assert not errors, errors

        def snap(i, page=page, width=width):
            assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth+1")
            page.screenshot(path=R / "work" / f"off{width}-{i}.png")

        def tab(i, page=page):
            page.locator("nav button").nth(i).click()

        assert "320 / 320" in page.locator("#headline").inner_text()
        snap(0)
        page.locator("#one").click()
        assert page.locator("#claim option").count() == 51
        assert page.locator("#bills tbody tr").count() == 13
        snap(1)
        page.locator("#next").click()
        page.locator("#model2").select_option("qwen")
        page.locator("#subset").select_option(index=2)
        assert "没有符合" in page.locator("#ticket").inner_text()
        page.locator("#subset").select_option(index=0)
        assert page.locator("#claim option").count() == 320
        tab(2)
        assert "定位到 C" in page.locator("#sidetext").inner_text()
        snap(2)
        page.locator("#route").select_option("客运")
        assert "已能避免" in page.locator("#sidetext").inner_text()
        for prior in ["ABCDEFGH", "EFGH", "AE", "ACD"]:
            if page.locator('#belief option[value="' + prior + '"]').count():
                page.locator("#belief").select_option(prior)
                assert page.locator("#side tbody tr").count() == 7
        tab(3)
        page.locator("#model3").select_option("mini")
        assert "30 / 32" in page.locator("#semstats").inner_text()
        snap(3)
        tab(4)
        if not preview:
            assert page.locator("#pub tbody tr").count() == 7
            assert page.locator("#full tbody tr").count() == 8
            links = page.locator("footer a").evaluate_all("xs=>xs.map(x=>x.getAttribute('href'))")
            for entry in links:
                assert (R / entry).exists(), entry
            snap(4)
            tab(5)
            assert "66.7%" in page.locator("#riskHighlight").inner_text()
            assert page.locator("#riskMain tbody tr").count() == 4
            assert page.locator("#riskParts tbody tr").count() == 5
            page.locator("#riskD").select_option("1")
            assert "100.0%" in page.locator("#riskHighlight").inner_text()
            page.locator("#riskN").select_option("4")
            assert "50.0%" in page.locator("#riskHighlight").inner_text()
            assert "k = 4" in page.locator("#riskMain .pick").inner_text()
            page.locator("#riskReset").click()
            assert "66.7%" in page.locator("#riskHighlight").inner_text()
            snap(5)
        print(width, "errors", errors, "external", net)
        assert not errors and not net
        page.close()
    browser.close()
