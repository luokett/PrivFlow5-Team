"""Exercise the optional bill review; the applicant's correction never changes a model record."""

from pathlib import Path

from playwright.sync_api import sync_playwright

R = Path(__file__).resolve().parents[2]
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    page = b.new_page(viewport={"width": 1440, "height": 982}, locale="zh-CN")
    errors = []
    network = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda req: network.append(req.url) if req.method == "POST" else None)
    page.goto("http://127.0.0.1:18873/")
    page.get_by_text("实测回放", exact=True).wait_for()
    page.get_by_role("button", name="编辑申请").click()
    page.get_by_role("button", name="上次与本次", exact=True).click()
    page.locator(".config .ant-select").first.click()
    page.locator(".ant-select-item-option").get_by_text("三角色 · 双模型", exact=True).click()
    page.get_by_role("button", name="运行策略对照").click()
    page.get_by_text("本次实测", exact=True).wait_for(timeout=120000)
    area = page.locator("section").filter(has=page.get_by_text("账单复核", exact=True))
    area.get_by_role("button", name="账单含 0 晚私人住宿").click()
    area.get_by_text("1,250 元", exact=False).wait_for()
    original = page.locator(".decision .answer").inner_text()
    discrepancy = "晚数与模型不一致" in area.inner_text()
    if discrepancy:
        assert "350 元" in area.inner_text()
        assert "900" in original
    assert len(network) == 1
    area.screenshot(path=R / "work" / "review.png")
    print("actual", original, "mismatch", discrepancy, "non-overwrite", len(network))
    page.get_by_text("撤销试算", exact=True).click()
    assert "1,250 元" not in area.inner_text()
    assert original == page.locator(".decision .answer").inner_text()
    assert not errors
    b.close()
