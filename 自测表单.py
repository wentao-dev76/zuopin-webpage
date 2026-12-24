# -*- coding: utf-8 -*-
"""用 Playwright 真跑一遍作品网页的表单校验，并拍真实视口截图。

跑法（在 作品网页 目录下）：
    .venv\\Scripts\\python.exe 自测表单.py

它验证四件事：
1. 空表提交 -> 姓名/留言都报错，焦点落在第一个出错的字段
2. 只填姓名 -> 留言报错，焦点落在留言框
3. 都填对 -> 状态行出现成功文案，错误清空
4. 全程无 JS 报错

顺带产出两张真实视口截图（Edge 无头做不到 390 宽）：
    自测截图\\表单-报错.png   1440x900 的表单区
    自测截图\\手机-390.png    390x844 整屏
"""

from pathlib import Path

from playwright.sync_api import sync_playwright

here = Path(__file__).parent
url = (here / "index.html").resolve().as_uri()
out = here / "自测截图"
out.mkdir(exist_ok=True)

log = []


def check(name, ok, detail=""):
    log.append((name, ok, detail))
    print(("通过  " if ok else "不通过") + f"  {name}" + (f"  [{detail}]" if detail else ""))


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 900})

    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

    page.goto(url)
    page.wait_for_load_state("networkidle")

    check("页面能打开", page.title() != "", page.title())
    check("表单在页面上", page.locator("#contact-form").count() == 1)

    # ---- 1. 空表提交 ----
    page.locator("#contact-form button[type=submit]").click()
    page.wait_for_timeout(300)
    name_err = page.locator("#name-error").inner_text().strip()
    msg_err = page.locator("#message-error").inner_text().strip()
    check("空提交：姓名报错", name_err != "", name_err)
    check("空提交：留言报错", msg_err != "", msg_err)
    check("空提交：焦点落在姓名", page.evaluate("document.activeElement.id") == "contact-name",
          page.evaluate("document.activeElement.id"))
    check("空提交：姓名标了 aria-invalid", page.get_attribute("#contact-name", "aria-invalid") in ("true", "1", ""),
          str(page.get_attribute("#contact-name", "aria-invalid")))
    page.locator("#contact-form").screenshot(path=str(out / "表单-报错.png"))

    # ---- 2. 只填姓名 ----
    page.fill("#contact-name", "小何")
    page.locator("#contact-form button[type=submit]").click()
    page.wait_for_timeout(300)
    check("只填姓名：姓名错误清空", page.locator("#name-error").inner_text().strip() == "")
    check("只填姓名：留言仍报错", page.locator("#message-error").inner_text().strip() != "",
          page.locator("#message-error").inner_text().strip())
    check("只填姓名：焦点落在留言", page.evaluate("document.activeElement.id") == "contact-message",
          page.evaluate("document.activeElement.id"))

    # ---- 3. 都填对 ----
    page.fill("#contact-message", "想求购《概率论与数理统计》第四版")
    page.locator("#contact-form button[type=submit]").click()
    page.wait_for_timeout(400)
    status = page.locator("#form-status").inner_text().strip()
    check("填对：出现状态文案", status != "", status)
    check("填对：两个错误都清空",
          page.locator("#name-error").inner_text().strip() == "" and page.locator("#message-error").inner_text().strip() == "")

    # ---- 4. JS 报错 ----
    check("全程无 JS 报错", len(errors) == 0, "; ".join(errors)[:200])

    # ---- 5. 真实 390 视口截图（Edge 无头做不到） ----
    m = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    m.goto(url)
    m.wait_for_load_state("networkidle")
    m.screenshot(path=str(out / "手机-390.png"))
    overflow = m.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    check("390 视口无横向溢出", overflow <= 0, f"溢出 {overflow}px")

    browser.close()

bad = [x for x in log if not x[1]]
print("\n小计：通过 %d 项 / 不通过 %d 项" % (len(log) - len(bad), len(bad)))
print("截图目录：", out)
