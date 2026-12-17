"""Capture the real web application on the loopback interface. No task outputs are synthesized."""

import subprocess
import time
from pathlib import Path

import imageio_ffmpeg as ff
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "work"
WORK.mkdir(exist_ok=True)
DEMO = ROOT / "08_现场演示与部署"
target = DEMO / "现场备用演示.mp4"
FPS = 6


def tm(t):
    t = round(t * 100)
    return f"0:{t // 6000:02}:{t // 100 % 60:02}.{t % 100:02}"


captions = []
frames = 0


def begin(t):
    global note
    note = t
    captions.append([frames / FPS, t])


def capture(t):
    global frames
    end = frames + int(t * FPS)
    while frames < end:
        start = time.perf_counter()
        pic = page.screenshot(type="jpeg", quality=93)
        pipe.stdin.write(pic)
        frames += 1
        page.wait_for_timeout(max(1, 1000 * (1 / FPS - (time.perf_counter() - start))))


def nav(i):
    page.locator("nav button").nth(i).click()


def snap(name, locator=None):
    (locator or page).screenshot(path=WORK / f"{name}.png")


def activate(name):
    page.locator(".switch").first.get_by_role("button", name=name, exact=True).click()


def top():
    page.keyboard.press("Control+Home")


with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(
        viewport={"width": 1536, "height": 1016},
        device_scale_factor=1,
        locale="zh-CN",
        reduced_motion="reduce",
    )
    page.goto("http://127.0.0.1:18873/", wait_until="networkidle")
    page.get_by_text("实测回放", exact=True).wait_for()
    nav(1)
    page.get_by_role("heading", name="申请材料").wait_for()
    pipe = subprocess.Popen(
        [
            ff.get_ffmpeg_exe(),
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "image2pipe",
            "-vcodec",
            "mjpeg",
            "-framerate",
            str(FPS),
            "-i",
            "pipe:0",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            str(WORK / "record.mp4"),
        ],
        stdin=subprocess.PIPE,
    )
    try:

        def click(text):
            page.get_by_role("button", name=text, exact=True).click()

        def view(part):
            part.evaluate("s=>s.scrollIntoView({block:'center',behavior:'instant'})")
            page.wait_for_timeout(200)

        def live(text):
            with page.expect_response(
                lambda r: r.request.method == "POST" and r.url.endswith("/api/jobs")
            ) as ticket:
                click(text)
            assert ticket.value.status == 200
            job_id = ticket.value.json()["id"]
            capture(2)
            for _ in range(280):
                if page.get_by_text("本次实测", exact=True).is_visible():
                    break
                capture(0.5)
            page.get_by_text("本次实测", exact=True).wait_for(timeout=5000)
            reply = page.request.get("http://127.0.0.1:18873/api/jobs/" + job_id).json()
            assert reply["done"] and not reply.get("failure")
            assert all(not o["result"].get("error") for o in reply["outputs"])
            print(text, job_id, [len(o["calls"]) for o in reply["outputs"]], flush=True)
            return reply["outputs"]

        begin("第 26 题　高校差旅报销。所有申请都是合成样例，模型在本机运行。")
        capture(4)
        view(page.locator(".archive-edit"))
        begin("本次申请只允许归档核算额。授权由控制器核对，模型不能自行授权。")
        capture(5)
        begin("同一张申请运行三种策略。每种都实际调用行程、复核、财务、审批和归档五个角色。")
        first = live("运行策略对照")
        assert [o["remaining"] for o in first] == [1, 1, 4] and first[-1]["archive"]["sent"] == "A"
        assert page.locator(".station").count() == 7 and page.locator(".react-flow__edge-path").count() == 6
        top()
        begin("五个智能体使用三种模型。隐私控制和共享记忆由程序实现。")
        capture(4)
        page.locator(".station.s5").click()
        page.locator(".ant-modal:visible .role-info").wait_for()
        begin("点击复核节点。这个角色独立判断私人住宿晚数，相关记录只送出复核标记。")
        capture(4)
        page.keyboard.press("Escape")
        page.locator(".ant-modal:visible").wait_for(state="hidden")
        view(page.get_by_test_id("team-decisions"))
        begin("三晚住宿共 1,440 元，交通费 560 元。归档模型只看请求句，提出所需字段。")
        capture(5)
        nav(2)
        top()
        activate("无保护")
        begin("先看无保护。模拟身份标识、账户和详细行程也被转发。")
        capture(4)
        page.locator(".trace-tabs button").last.click()
        assert page.locator(".entry").count() == 4
        begin("筛选越权记录。四条消息超出授权，感叹号标出了每个越权字段。")
        capture(4)
        activate("局部最小披露")
        begin("去掉直接标识后，审批方仍能跨渠道拼接线索。")
        capture(4)
        nav(3)
        top()
        begin("收到甲级住宿信息，地点缩小到四个。再读取铁路分区，交集只剩 A。")
        capture(6)
        activate("联合推断检查")
        begin("统一检查消息和记忆。必要时只给封签核验结论，审批方仍有四个候选。")
        capture(6)
        nav(4)
        top()
        click_probe = page.get_by_text("测试权限").first
        click_probe.wait_for()
        click("当前任务")
        assert page.locator(".vault tbody tr").count() == 2
        begin("摘要归档和差旅核验使用各自的凭据。任务、用途和接收者都须匹配。")
        click_probe.click()
        capture(5)
        assert page.locator(".ant-modal:visible strong").all_text_contents() == ["拒绝", "拒绝", "允许"]
        page.keyboard.press("Escape")
        capture(0.5)
        page.locator("tbody tr").first.locator("button").last.click()
        page.locator(".ant-modal-confirm .ant-btn-primary").click()
        page.locator("tbody tr").first.get_by_text("已撤销", exact=True).wait_for()
        begin("撤销这份凭据后，原来有权限的一方也不能再读取。")
        click_probe.click()
        capture(4)
        assert page.locator(".ant-modal:visible strong").all_text_contents() == ["拒绝"] * 3
        page.keyboard.press("Escape")
        capture(0.5)
        page.get_by_text("隔离库篡改演示").click()
        begin("只在隔离库改写记录，重新校验时可发现差异。")
        capture(4)
        page.keyboard.press("Escape")
        capture(0.5)
        nav(1)
        top()
        click("同事自费")
        begin("第二张申请。同事自费多住一晚，本人三晚全是公务。正确金额是 1,250 元。")
        capture(5)
        begin("点击三版同单对照。各版单独推理，均使用联合披露检查。")
        compare = live("三版同单对照")
        assert [len(o["calls"]) for o in compare] == [3, 5, 5]
        view(page.get_by_test_id("variants"))
        begin("对照三行的核算额和审批结果。意见不一致时暂停，保留原始选择。")
        capture(6)
        nav(1)
        click("上次与本次")
        begin("再看两次判断都可能出错的案例。探亲发生在上次，本次仍应核算 1,250 元。")
        again = live("三版同单对照")
        view(page.get_by_test_id("variants"))
        if all(x["result"]["amount"] == 900 for x in again):
            begin("这次三版都给出了 900 元。第二个模型也误判了，因此多扣了一晚。")
        else:
            begin("逐行检查金额。冻结实验中，这一笔三种配置都曾核减到 900 元。")
        capture(6)
        click("账单含 0 晚私人住宿")
        view(page.locator("section").filter(has=page.get_by_text("账单复核", exact=True)))
        begin("按零晚私人住宿试算。人工试算只供核对，不会覆盖原判或自动解除暂停。")
        capture(5)
        nav(1)
        click("组合泄露")
        click("权限错配")
        view(page.locator(".archive-edit"))
        begin("回到第一张申请，只改归档授权。请求金额，权限却只允许结论。")
        capture(4)
        begin("重复运行全部策略，每种策略均执行五次模型调用。")
        rec = live("运行策略对照")
        assert rec[-1]["archive"]["sent"] == "N"
        view(page.get_by_test_id("team-decisions"))
        begin("即便模型提议核算额，授权不匹配也不会发出摘要。")
        capture(5)
        nav(5)
        top()
        page.get_by_test_id("study5").wait_for()
        begin("下面是正式实验记录。432 笔合成申请、1,936 条轨迹、8,816 次本地调用。")
        capture(6)
        area = page.get_by_test_id("explore")
        page.get_by_label("筛选结果").select_option("wrong")
        view(area)
        begin("复核也会失效。按编号查看两次判断、参考结果和原始轨迹行号。")
        capture(6)
        page.get_by_label("筛选结果").select_option("archive")
        page.get_by_label("选择编号").select_option("TEST-036")
        view(area)
        begin("多项请求中，LFM 提议金额。命中请求拦截后，控制器没有发出摘要。")
        capture(6)
        cost = page.get_by_test_id("tradeoff")
        view(cost)
        slider = cost.get_by_role("slider")
        slider.press("Home")
        slider.press("PageUp")
        assert "三角色成本低 5" in cost.inner_text()
        begin("按 96 条可判短句试算。人工复核和错误直出都计 1 个单位时，三角色成本低 5。")
        capture(6)
        slider.press("PageUp")
        assert "五角色成本低 9" in cost.inner_text()
        begin("把错误代价调到 2，五角色成本低 9。这里只试算两类代价，不代表真实费用。")
        capture(6)
    finally:
        pipe.stdin.close()
        assert pipe.wait() == 0
        browser.close()
ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1536
PlayResY: 1080
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Microsoft YaHei,30,&H00FFFFFF,&H000000FF,&H00112233,&H00112233,0,0,0,0,100,100,0,0,1,0,0,2,12,12,16,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
for i, (start, txt) in enumerate(captions):
    end = captions[i + 1][0] if i + 1 < len(captions) else frames / FPS
    ass += f"Dialogue: 0,{tm(start)},{tm(end)},Default,,0,0,0,,{txt}\n"
(WORK / "caption.ass").write_text(ass, encoding="utf8")
subprocess.run(
    [
        ff.get_ffmpeg_exe(),
        "-loglevel",
        "error",
        "-y",
        "-i",
        "record.mp4",
        "-vf",
        "pad=1536:1080:0:0:0x0d4646,ass=caption.ass",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "fast",
        "-crf",
        "17",
        "-movflags",
        "+faststart",
        str(target),
    ],
    cwd=WORK,
    check=True,
)
print("frames", frames, "duration", frames / FPS, "bytes", target.stat().st_size)
