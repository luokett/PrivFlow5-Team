"""Simulate service errors only in this browser tab. No synthetic result enters the evidence tables."""

import sys

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1400, "height": 880}, locale="zh-CN")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:18873/")
    page.get_by_text("实测回放", exact=True).wait_for()
    saved = page.locator(".decision").inner_text()
    run = page.get_by_role("button", name="运行策略对照")
    if "--live" in sys.argv:
        run.click()
        page.get_by_text("本次实测", exact=True).wait_for(timeout=150000)
    before = page.locator(".decision").inner_text()
    page.route("**/api/jobs", lambda r: r.fulfill(status=503, json={"detail": "模拟模型不可用"}))
    run.click()
    page.get_by_text("新申请未启动。模拟模型不可用", exact=False).wait_for()
    label = "前次实测" if "--live" in sys.argv else "实测回放"
    page.get_by_text(label, exact=True).wait_for()
    assert page.locator(".decision").inner_text() == before
    assert page.get_by_text("本次实测", exact=True).count() == 0
    page.get_by_role("button", name="查看实测回放").click()
    page.locator(".run-error").wait_for(state="hidden")
    page.get_by_text("实测回放", exact=True).wait_for()
    page.unroute("**/api/jobs")
    page.route("**/api/jobs", lambda r: r.fulfill(status=200, json={"id": "synthetic-interruption"}))
    page.route("**/api/jobs/synthetic-interruption", lambda r: r.abort())
    run.click()
    page.get_by_text("结果不完整", exact=True).wait_for()
    assert page.locator(".decision .answer").count() == 0
    page.get_by_role("button", name="查看实测回放").click()
    page.get_by_text("实测回放", exact=True).wait_for()
    assert page.locator(".decision").inner_text() == saved
    assert not errors, errors
    print("PASS: rejected submission, interrupted polling, explicit replay recovery.", label)
    browser.close()
