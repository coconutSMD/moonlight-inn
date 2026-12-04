"""Local browser regressions. Run with Python Playwright and an installed Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import shutil

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
PUBLIC_KEY = "moonlight-inn-v1"
DEV_KEY = "dev:" + PUBLIC_KEY


class Server(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        # Mount the repository at the same project path used by GitHub Pages.
        if path.startswith("/moonlight-inn/"):
            path = path.removeprefix("/moonlight-inn")
        return super().translate_path(path)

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
    }))""", DEV_KEY)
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
    deadline = second.evaluate("key => JSON.parse(localStorage.getItem(key)).boardBuildEnd", DEV_KEY)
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
    assert page.evaluate("key => JSON.parse(localStorage.getItem(key)).boardBuildEnd", DEV_KEY) == deadline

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
    page.evaluate("k=>localStorage.setItem(k, JSON.stringify({v:1, heroes:{}, parties:[]}))", PUBLIC_KEY)
    page.goto(public)
    assert page.evaluate("k=>localStorage.getItem(k)", PUBLIC_KEY) is None
    old.close()


def check_affinity_notice(browser, public):
    ctx = browser.new_context(locale="ko-KR")
    page = ctx.new_page()
    page.goto(public + "manifest.webmanifest")
    page.evaluate("""k => localStorage.setItem(k, JSON.stringify({
        v:1, heroes:{}, parties:[], inn:2, openingCue:'', lastSeen:Date.now(), nextGuest:1e9,
        discovered:['dodoring','bami'], guestWorld:{introduced:['dodoring','bami']},
        seen:{도도링:30,바미:51}, affinity:{dodoring:2,bami:3}, dodoringLetter:'read',
        affinityNotices:[{guestId:'dodoring',hearts:2,afterVisit:30},{guestId:'bami',hearts:3,afterVisit:50}]
    }))""", DEV_KEY)
    page.goto(public + "dev/")
    notice = page.get_by_role("dialog", name="친밀도가 올랐어요!")
    expect(notice.get_by_role("heading", name="바미")).to_be_visible()
    page.reload()
    expect(notice.get_by_role("img", name="친밀도 3 / 5")).to_be_visible()
    notice.get_by_role("button", name="확인").press("Enter")
    assert page.evaluate("k=>JSON.parse(localStorage.getItem(k)).affinityNotices", DEV_KEY) == [
        {"guestId": "dodoring", "hearts": 2, "afterVisit": 30}]
    page.reload()
    expect(page.locator("[data-tab=inn]")).to_be_visible()
    expect(notice).to_have_count(0)
    ctx.close()


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Server, directory=ROOT)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        public = f"http://127.0.0.1:{server.server_port}/moonlight-inn/"
        for locks in (True, False):
            check(browser, public, locks=locks)
        check_affinity_notice(browser, public)
        browser.close()
        server.shutdown()
    print("두 창 저장·개발판/공개판 기록 분리·확인창 키보드·친밀도 알림 복원 검사 통과")
