"""Local browser regressions. Run with Python Playwright and an installed Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import shutil

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
KEY = "moonlight-inn-v1"


class Server(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check(browser, public, *, locks=True):
    ctx = browser.new_context(locale="ko-KR", viewport={"width": 1000, "height": 750})
    if not locks:
        ctx.add_init_script("Object.defineProperty(navigator, 'locks', {value: undefined})")
    errors = []
    ctx.on("page", lambda p: p.on("pageerror", lambda e: errors.append(str(e))))
    first = ctx.new_page()
    first.goto(public + "manifest.webmanifest")
    first.evaluate("""key => localStorage.setItem(key, JSON.stringify({
        v:1, inn:2, gold:300, heroes:{}, parties:[], openingCue:'', lastSeen:Date.now(),
        discovered:['dodoring','bami'], guestWorld:{introduced:['dodoring','bami']},
        dodoringLetter:'read'
    }))""", KEY)
    dev = public + "dev/"
    first.goto(dev)
    expect(first.locator(".village-board")).to_have_attribute("data-stage", "available")
    scenery = ctx.new_page()
    scenery.goto(public)
    expect(scenery.locator(".dodoring")).to_be_visible()

    second = ctx.new_page()
    second.goto(dev)
    resume = first.get_by_role("button", name="이 창에서 계속하기")
    expect(resume).to_be_visible()
    second.locator(".village-board").click()
    second.get_by_role("button", name="건설하기").click()
    expect(second.locator("#r-gold")).to_have_text("0")
    deadline = second.evaluate("key => JSON.parse(localStorage.getItem(key)).boardBuildEnd", KEY)
    assert deadline > 0

    # Hand control back once, then close the current player first and the stale one last.
    resume.click()
    expect(first.locator(".village-board")).to_have_attribute("data-stage", "building")
    expect(second.get_by_role("button", name="이 창에서 계속하기")).to_be_visible()
    first.close()
    second.close()
    scenery.close()

    page = ctx.new_page()
    page.goto(public)
    expect(page.locator(".dodoring")).to_be_visible()
    page.goto(dev)
    expect(page.locator(".village-board")).to_have_attribute("data-stage", "building")
    expect(page.locator("#r-gold")).to_have_text("0")
    assert page.evaluate("key => JSON.parse(localStorage.getItem(key)).boardBuildEnd", KEY) == deadline

    page.locator("[data-tab=settings]").click()
    reset = page.get_by_role("button", name="처음부터 다시 시작")
    reset.click()
    modal = page.get_by_role("dialog", name="처음부터 다시 시작할까요?")
    cancel = modal.get_by_role("button", name="닫기")
    confirm = modal.get_by_role("button", name="네, 새로 시작해요")
    expect(cancel).to_be_focused()
    for _ in range(2):
        page.keyboard.press("Tab")
        expect(confirm).to_be_focused()
        page.keyboard.press("Shift+Tab")
        expect(cancel).to_be_focused()
    cancel.press("Enter")
    expect(modal).to_have_count(0)
    expect(reset).to_be_focused()
    expect(page.locator("[data-tab=settings]")).to_have_attribute("aria-current", "page")
    ctx.close()
    assert not errors, errors

    # Pre-scenery public saves still follow the public edition's original reset rule.
    old = browser.new_context()
    page = old.new_page()
    page.goto(public + "manifest.webmanifest")
    page.evaluate("k=>localStorage.setItem(k, JSON.stringify({v:1, heroes:{}, parties:[]}))", KEY)
    page.goto(public)
    assert page.evaluate("k=>localStorage.getItem(k)", KEY) is None
    old.close()


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Server, directory=ROOT)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for locks in (True, False):
            check(browser, f"http://127.0.0.1:{server.server_port}/", locks=locks)
        browser.close()
        server.shutdown()
    print("두 창 저장·개발판/공개판 기록 분리·확인창 키보드 검사 통과")
