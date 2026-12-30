"""Run with Python Playwright and Chromium. Only local, isolated Codex saves are used."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import os
import re
import shutil

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
KEY = "test:codex:dev:moonlight-inn-v1"


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def capture(page, name):
    folder = os.getenv("CAPTURES")
    if folder:
        page.screenshot(path=Path(folder) / (name + ".png"))


def check(browser, base, case):
    context = browser.new_context(locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block",
                                  has_touch=True, viewport={"width": 1000, "height": 750})
    context.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(10000)
    page.clock.install()
    page.goto(base + "dev/version.json")
    page.evaluate("""([key,scenario])=>{
      const ids=['dodoring','bami','haeba','puru','dor','solpangu'];
      const s={v:1,season:1,innkeeper:'솔잎',inn:7,heroes:{},parties:[],gold:25639,innTickets:2,
        t:100000,nextGuest:1e10,lastSeen:Date.now(),openingCue:'',discovered:ids,dodoringLetter:'read',
        guestWorld:{introduced:ids,bagUnlocked:true,guestbookGuide:'read',merchantGuide:'read',
          itemGuide:'read',preferenceGuide:'read',items:{twig:3}},examGiftClaimed:true,
        examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5],yardGuide:'read',battleGuideDone:true,
        hotSpringLevel:2,hotSpringBuildEnd:130000,restaurantBuilt:true,restaurantLevel:2};
      if(scenario==='debut'){
        Object.assign(s,{inn:3,buildEnd:130000,hotSpringLevel:1,hotSpringBuildEnd:0,
          restaurantBuilt:false,restaurantLevel:0});
        s.guestWorld.merchantGuide='';
      }else if(scenario==='kitchen'){
        s.boardBuildEnd=145000;
        s.guestWorld.recipes=['slime-pudding','mushroom-pudding','fried-bat-wings','bone-soup'];
        s.guestWorld.items={twig:4,bone:6,'slime-jelly':3,leaf:5};
      }else if(scenario==='yard'){
        s.farmLevel=1;
      }
      localStorage.setItem(key,JSON.stringify(s));
      localStorage.setItem('test:codex:moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
    }""", [KEY, case])
    page.goto(base + "dev/?test=codex")
    expect(page).to_have_title(re.compile("테스트 · Codex"))
    expect(page.locator("#test-profile")).to_have_text("테스트 · Codex")
    expect(page.locator("#test-profile")).to_have_css("background-color", "rgb(140, 41, 35)")
    expect(page.locator("#loading")).to_be_hidden(timeout=40000)
    layer = page.locator("#layer")
    notice = layer.locator("[data-build-notice]")
    expect(layer).to_be_hidden()

    def tap(selector):
        page.locator(selector).tap()

    def saved():
        return page.evaluate("key=>JSON.parse(localStorage.getItem(key))", KEY)

    if case == "kitchen":
        tap('#world [data-act="restaurant"]')
        expect(page.locator("#restaurant-title")).to_be_visible()
    elif case == "yard":
        tap(".yard-arrow")
    elif case == "construction":
        tap('#world [data-act="hot-spring"]')
    else:
        tap('#tabs [data-tab="bag"]')
    # Advance in foreground increments so we exercise real work timers, not offline replay.
    # Loading and opening the window already advance the game clock. Stop between
    # the spring (130000) and board (145000) deadlines in every browser.
    for _ in range(8):
        # The mirror updates on work completion or every tenth tick. Include time
        # since its last write so the same interval is never advanced twice.
        elapsed = page.evaluate("""key => {
            const s = JSON.parse(localStorage.getItem(key));
            return s.t + Math.max(0, Date.now() - s.lastSeen);
        }""", KEY)
        remaining = 135000 - elapsed
        if remaining <= 0:
            break
        page.clock.fast_forward(min(9000, max(1000, int(remaining))))
    assert not errors, errors
    if case == "debut":
        assert saved()["inn"] == 4 and saved()["gangdamCue"]
        expect(page.locator("#opening")).to_be_hidden()
        expect(page.locator('#tabs [data-tab="bag"]')).to_have_attribute("aria-current", "page")
        tap('#tabs [data-tab="guide"]')
        page.clock.fast_forward(2000)
        expect(layer).to_be_hidden()
        tap('#tabs [data-tab="inn"]')
        expect(page.get_by_role("region", name="강담과의 첫 만남")).to_be_visible()
        page.get_by_role("button", name="장면 건너뛰기").tap()
        tap('#skip-confirm [data-skip="ok"]')
        expect(notice).to_have_attribute("data-build-notice", "inn:4")
    else:
        expected = ["spring:3", "board"] if case == "kitchen" else ["spring:3"]
        assert saved()["buildNotices"] == expected[:1], saved()["buildNotices"]
        expect(notice).to_have_count(0)
        if case == "kitchen":
            expect(page.locator("#restaurant-title")).to_be_visible()
            tap(".mk .rh-select >> nth=0")
            expect(page.locator("#kitchen-dialog-title")).to_be_visible()
            tap('[data-kitchen="recipe"][data-id="bone-soup"]')
            page.clock.fast_forward(11000)
            assert saved()["buildNotices"] == expected
            cook = '[data-kitchen="cook"][data-id="bone-soup"]'
            expect(page.locator(cook)).to_be_enabled()
            capture(page, "kitchen")
            tap(cook)
            assert saved()["cookingRecipe"] == "bone-soup"
            expect(page.locator("#restaurant-title")).to_be_visible()
            tap(".mk .top .cross")
        elif case == "yard":
            expect(layer).to_be_hidden()
            expect(page.locator(".yard-arrow")).to_have_accessible_name("여관으로 돌아가기")
            tap(".yard-arrow")
        elif case == "construction":
            expect(layer.locator(".board-build-status")).to_have_text("공사 완료")
            expect(layer.locator(".time-use")).to_be_hidden()
            tap("#layer .inn-close")
        else:
            expect(layer).to_be_hidden()
            tap('#tabs [data-tab="shop"]')
            tap('#top [data-act="settings"]')
            tap("#layer .inn-close")
            page.clock.fast_forward(2000)
            expect(layer).to_be_hidden()
            tap('#tabs [data-tab="inn"]')
        for key in expected:
            expect(notice).to_have_attribute("data-build-notice", key)
            if case == "kitchen" and key == expected[0]:
                capture(page, "home")
            tap('#layer button[data-act="close"]')
        page.clock.fast_forward(2000)
        if case == "kitchen":
            assert saved()["cookingEnd"] > saved()["t"]
        assert saved()["buildNotices"] == []
        expect(notice).to_have_count(0)
    assert not errors, errors
    assert page.evaluate("document.scrollingElement.scrollWidth<=innerWidth")
    print(case, "OK", flush=True)
    context.close()


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=ROOT)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for name in ("kitchen", "debut", "tabs", "yard", "construction"):
            check(browser, f"http://127.0.0.1:{server.server_port}/", name)
        browser.close()
        server.shutdown()
