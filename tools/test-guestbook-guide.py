"""Play the level-two guestbook tour on new and returning saves."""
import argparse
from datetime import datetime, timedelta, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from ui_fixtures import clear_fixture_database, open_fixture_storage


class GameServer(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def play(browser, url, width, height, level, captures):
    ctx = browser.new_context(viewport={"width": width, "height": height}, has_touch=True,
                              is_mobile=True, locale="ko-KR", reduced_motion="reduce")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    now = datetime(2026, 12, 6, 2, tzinfo=timezone.utc)
    page.clock.install(time=now)
    page.clock.pause_at(now + timedelta(seconds=1))
    open_fixture_storage(page, url + "dev/")
    key = "dev:moonlight-inn-v1"
    page.evaluate("""([key,inn])=>{
        const ids=inn===1?['dodoring']:['dodoring','bami','puru'];
        localStorage.setItem(key,JSON.stringify({v:1,inn,gold:0,innkeeper:'솔잎',heroes:{},parties:[],discovered:ids,
            openingCue:'',dodoringLetter:'read',guestWorld:inn>=2?{introduced:ids,bagUnlocked:true,itemGuide:'read'}:{introduced:ids},buildEnd:inn===1?1000:0,
            nextGuest:1e9,lastSeen:Date.now()}));
    }""", [key, level])
    page.goto(url + "dev/?t=12:00")
    page.locator("#loading.done").wait_for(state="attached")
    page.evaluate("document.fonts.ready")

    def stored_step():
        return page.evaluate("k=>JSON.parse(localStorage.getItem(k)).guestWorld.guestbookGuide", key)

    def capture(name):
        if captures and width == 1000:
            page.screenshot(path=captures / (name + ".png"))

    def tap_center(selector):
        rect = page.locator(selector).bounding_box()
        page.touchscreen.tap(rect["x"] + rect["width"] / 2, rect["y"] + rect["height"] / 2)

    def claim_exam_gift():
        gift = page.get_by_role("dialog", name="운영자 선물")
        expect(gift).to_be_visible()
        gold = page.evaluate("k=>JSON.parse(localStorage.getItem(k)).gold", key)
        gift.get_by_role("button", name="받기", exact=True).tap()
        assert page.evaluate("k=>JSON.parse(localStorage.getItem(k)).gold", key) == gold + 1000

    if level == 1:
        expect(page.get_by_role("dialog", name="운영자 선물")).to_have_count(0)
        expect(page.locator(".guestbook-lesson")).to_have_count(0)
        page.clock.run_for(1000)
        bami = page.get_by_role("region", name="바미와의 첫 만남")
        expect(bami).to_be_visible()
        expect(page.get_by_role("dialog")).to_have_count(0)
        assert page.evaluate("k=>JSON.parse(localStorage.getItem(k)).costume.owned", key) == ['costume-010']
        page.reload()
        expect(bami).to_be_visible()
        expect(page.get_by_role("dialog")).to_have_count(0)
        bami.get_by_role("button", name="장면 건너뛰기").tap()
        page.get_by_role("alertdialog").get_by_role("button", name="건너뛰기", exact=True).tap()
        complete = page.get_by_role("dialog", name="여관 2레벨 업그레이드 완료!")
        expect(complete).not_to_contain_text("애플북")
        complete.get_by_role("button", name="확인").tap()
        welcome = page.get_by_role("dialog", name="웰컴 이벤트")
        expect(welcome.locator('.welcome-gift > [data-item-grade="영웅"]:last-child')).to_have_text("애플북")
        expect(welcome.locator('.grade-frame')).to_have_attribute('aria-label', '영웅 등급')
        assert page.evaluate("k=>JSON.parse(localStorage.getItem(k)).costume.owned", key) == ['costume-010']
        page.reload()
        expect(welcome).to_be_visible()
        confirm = welcome.get_by_role("button", name="확인")
        page.evaluate("document.fonts.ready")
        assert confirm.evaluate("""button=>{
            const range=document.createRange();
            range.selectNodeContents(button);
            const text=range.getBoundingClientRect(), box=button.getBoundingClientRect();
            const style=getComputedStyle(button);
            return box.height>=44 && style.borderImageSource.includes('/img/windows-f/button-')
                && Math.abs(text.left+text.width/2-box.left-box.width/2)<=1
                && Math.abs(text.top+text.height/2-box.top-box.height/2)<=1
                && text.width<button.clientWidth && text.height<button.clientHeight;
        }""")
        confirm.tap()
        assert not page.evaluate("k=>JSON.parse(localStorage.getItem(k)).welcomeGiftPending", key)
        claim_exam_gift()
        guest = page.get_by_role("dialog", name="새로운 손님이 등장했어요!")
        expect(guest.get_by_role("heading", name="바미", exact=True)).to_be_visible()
        guest.get_by_role("button", name="확인").tap()
    else:
        # Returning saves must see all missed gifts before the guide starts.
        welcome = page.get_by_role("dialog", name="웰컴 이벤트")
        for label in (["애플북", "코스튬 뽑기권 1장"] if level == 3 else ["애플북"]):
            expect(welcome.locator(".welcome-gift")).to_have_text(label)
            welcome.get_by_role("button", name="확인").tap()
        expect(welcome).to_have_count(0)
        claim_exam_gift()
    assert page.evaluate("k=>JSON.parse(localStorage.getItem(k)).costume.owned", key) == ['costume-010']
    intro = page.get_by_role("dialog", name="여관 주인 안내")
    lesson = page.locator(".guestbook-lesson")
    expect(lesson).to_have_text("이제부터 당신은 여관 주인입니다.")
    expect(intro.get_by_role("button", name="다음")).to_have_css("outline-style", "none")
    page.keyboard.press("Escape")
    tap_center('#top [data-act="settings"]')
    expect(intro).to_be_visible()
    capture("guestbook-level2-intro")
    intro.get_by_role("button", name="다음").tap()
    expect(lesson).to_have_text("모험가들은 각자 자신의 모험을 떠났다가 쉬러 오거나 자러 옵니다.")
    capture("guestbook-level2-visits")
    if level == 3:
        page.reload()
        expect(lesson).to_have_text("모험가들은 각자 자신의 모험을 떠났다가 쉬러 오거나 자러 옵니다.")
    intro.get_by_role("button", name="다음").tap()
    expect(lesson).to_have_text("모험가들은 자아를 가지고 있어서 스스로 모험이 끝난 뒤 여관에 들를지 말지를 선택합니다.")
    expect(lesson).to_have_css("word-break", "keep-all")
    if captures and width == 390:
        page.screenshot(path=captures / "guestbook-level2-phone-copy.png")
    intro.get_by_role("button", name="다음").tap()
    spot = page.locator("#upgrade-guide")
    expect(spot).to_have_attribute("data-step", "catalog")
    expect(spot.locator("img")).to_be_visible()
    tap_center('#top [data-act="settings"]')
    assert stored_step() == "catalog"
    page.keyboard.press("Enter")
    assert stored_step() == "catalog"
    page.locator('#tabs [data-tab="guide"]').tap()
    expect(spot).to_have_attribute("data-step", "card")
    expect(spot.locator("img")).to_be_visible()
    if level != 1:
        page.reload()
        expect(spot).to_have_attribute("data-step", "card")
        tap_center('.field-open[data-id="bami"]')
        expect(page.locator(".book-spread")).to_have_count(0)
    capture("guestbook-level2-dodoring-card")
    page.locator('.field-open[data-id="dodoring"]').tap()
    expect(page.locator(".book-name h2")).to_have_text("도도링")

    note = page.locator("#book-guide-note")
    copy = note.locator("#book-guide-copy")

    def check_note(target):
        assert note.evaluate("""(note, selector) => {
            const box = note.getBoundingClientRect(), field = document.querySelector('.upgrade-spot').getBoundingClientRect();
            return box.width > 0 && box.height >= 44 && box.left >= 0 && box.right <= innerWidth
                && box.top >= 0 && box.bottom <= innerHeight && (box.right <= field.left || box.left >= field.right
                || box.top >= field.bottom || box.bottom <= field.top);
        }""", target), (width, height, target, stored_step())

    for step, target in [("village", ".book-village"), ("level", ".book-level"), ("affinity", ".book-hearts"),
                         ("tastes", ".book-tastes"), ("travel", ".book-travel")]:
        expect(spot).to_have_attribute("data-step", step)
        expect(spot).to_be_visible()
        expect(spot.locator("img")).to_be_hidden()
        if level == 3 and step == "level":
            page.clock.run_for(1500)
            page.reload()
            expect(spot).to_have_attribute("data-step", step)
        if level == 2 and step == "village" and width == 1000:
            page.evaluate("dispatchEvent(new PageTransitionEvent('pagehide', {persisted:true}))")
            page.clock.run_for(4000)
            assert stored_step() == step
            page.evaluate("dispatchEvent(new PageTransitionEvent('pageshow', {persisted:true}))")
            page.wait_for_function("async()=> (await navigator.locks.query()).held.some(lock=>lock.name.endsWith(':active-window'))")
        # The light tracks the real detail, including when the phone scrolls the book to it.
        assert page.locator(target).evaluate("""el=>{
            const field=el.getBoundingClientRect(), clip=el.closest('.book-content').getBoundingClientRect();
            const light=document.querySelector('.upgrade-spot').getBoundingClientRect();
            return Math.abs(field.left-light.left)<=1 && Math.abs(Math.max(field.top,clip.top)-light.top)<=1
                && light.width>0 && light.height>0 && light.bottom<=clip.bottom+1;
        }"""), (width, height, step)
        expect(note).to_be_visible()
        expect(note).to_be_enabled()
        expect(note).to_be_focused()
        expect(note.locator("#book-guide-next")).to_be_visible()
        expect(note).to_have_css("outline-style", "none")
        check_note(target)
        if step == "village":
            expect(copy).to_have_text("모험가가 태어난 마을이에요. 마을마다 만나는 종족이 달라요.")
            capture("guestbook-village-callout")
            if captures and width == 390:
                page.screenshot(path=captures / "guestbook-village-phone.png")
        tap_center(target)
        tap_center('#top [data-act="settings"]')
        page.keyboard.press("ArrowRight")
        assert stored_step() == step
        expect(page.locator(".guestbook-lesson")).to_have_count(0)
        if step == "affinity":
            capture("guestbook-level2-affinity")
        if step == "tastes":
            expect(copy).to_have_text("모험가마다 선호도가 다릅니다. 선호도는 솔잎님께 돈을 더 벌 수 있는 힌트입니다.")
            # Reload an older save from the reading phase of this same page.
            page.goto(url + "dev/manifest.webmanifest")
            clear_fixture_database(page, url + "dev/")
            page.evaluate("""key=>{
                const save=JSON.parse(localStorage.getItem(key));
                save.guestWorld.guestbookGuide='tastes-text';
                localStorage.setItem(key, JSON.stringify(save));
            }""", key)
            page.goto(url + "dev/")
            expect(spot).to_have_attribute("data-step", "tastes")
            expect(copy).to_contain_text("솔잎님께")
            expect(note).to_be_enabled()
        if step == "level":
            expect(copy).to_contain_text("더 높은 모험을 떠날 수도 있습니다.")
        if step == "affinity":
            expect(copy).to_have_text("모험가가 꾸준히 찾아오면 함께한 기간과 방문 횟수에 따라 친밀도가 올라갑니다.")
            note.press("Enter")
            assert stored_step() == "affinity"
            note.tap()
            assert stored_step() == "affinity-benefits"
            expect(copy).to_have_text("친밀도가 올라가면 모험가는 모험에서 얻은 아이템을 주거나 숙박하면서 다른 서비스를 이용할 확률이 올라갑니다.")
            expect(spot).to_have_attribute("data-step","affinity-benefits")
            check_note(target)
            if width == 390:
                # At least one natural line end must fall between two Hangul syllables within a word.
                assert copy.evaluate("""p=>{
                    const node=p.firstChild, range=document.createRange();
                    let lastTop=null;
                    for(let i=0;i<node.length;i++){
                        range.setStart(node,i);range.setEnd(node,i+1);
                        const top=range.getBoundingClientRect().top;
                        if(top!==lastTop&&/^[가-힣]{2}$/.test(node.data.slice(i-1,i+1)))return true;
                        lastTop=top;
                    }
                    return false;
                }""")
            if level == 3:
                page.reload()
                expect(copy).to_contain_text("숙박하면서")
        if step == "travel":
            expect(copy).to_contain_text("최근 모험가의 행적지입니다.")
        page.get_by_role("button", name="완료" if step == "travel" else "다음", exact=True).tap()
    assert stored_step() == "read"
    page.reload()
    expect(spot).to_be_hidden()
    expect(page.locator(".guestbook-lesson")).to_have_count(0)
    if level == 1:
        expect(bami).to_be_hidden()
        expect(page.get_by_role("dialog")).to_have_count(0)
        assert page.evaluate("k=>JSON.parse(localStorage.getItem(k)).seen['바미']", key) == 1
    else:
        page.locator('#tabs [data-tab="guide"]').tap()
        page.get_by_role("button", name="손님", exact=True).tap()
        page.locator('.field-open[data-id="dodoring"]').tap()
        expect(page.locator(".book-intro p").first).to_have_css("word-break", "keep-all")
        expect(page.locator(".book-tastes dd span")).to_have_text(["?"] * 6)
        page.get_by_role("button", name="다음 진화 외형").tap()
        expect(page.get_by_role("img", name="2성 외형 미발견")).to_be_visible()
        page.get_by_role("button", name="정보", exact=True).tap()
        expect(page.locator(".book-facts dt")).to_have_text(["모험가 등급", "고유 유물"])
        expect(page.locator(".book-facts dd")).to_have_text(["F", "?"])
        capture("guestbook-level2-info")
        if captures and width == 844:
            page.screenshot(path=captures / "guestbook-level2-phone.png")
        for button in page.locator(".book-flip").all():
            assert button.evaluate("""b=>{
                const r=b.getBoundingClientRect(), tabs=document.querySelector('#tabs').getBoundingClientRect();
                // The book shrinks to fit low screens, so measure the part that really answers a touch.
                let touch=0;
                for(let y=r.top-20;y<r.bottom+20;y+=.5)if(b.contains(document.elementFromPoint(r.x+r.width/2,y)))touch+=.5;
                return touch>=44 && r.left>=0 && r.right<=innerWidth && r.bottom<=tabs.top
                    && b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
            }"""), (width, height)
        assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
        page.get_by_role("button", name="다음 장").tap()
        expect(page.locator(".book-name h2")).to_have_text("바미")
        page.get_by_role("button", name="이전 장").tap()
        expect(page.locator(".book-name h2")).to_have_text("도도링")
    assert not errors, errors
    ctx.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--capture-dir", type=Path)
    capture_dir = parser.parse_args().capture_dir
    if capture_dir:
        capture_dir.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[1]
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(GameServer, directory=root)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for w, h, level in [(1000, 750, 2), (1280, 800, 1), (1024, 600, 3), (1180, 820, 2)]:
            play(browser, f"http://127.0.0.1:{server.server_port}/", w, h, level, capture_dir)
        for w,h in [(844,390),(390,844),(820,1180)]:
            ctx = browser.new_context(viewport={"width": w, "height": h}, has_touch=True, is_mobile=True)
            page = ctx.new_page()
            page.goto(f"http://127.0.0.1:{server.server_port}/dev/")
            expect(page.locator("#device-gate")).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if min(w,h) < 600:
                assert not page.evaluate("localStorage.getItem('dev:moonlight-inn-v1')")
            else:
                expect(page.locator("#device-gate")).to_have_class("rotate")
            ctx.close()
        browser.close()
        server.shutdown()
    print("가로 태블릿 2레벨 완공·기존 저장·다섯 스포트라이트의 즉시 넘기기·재접속·도감 정보와 하단 버튼 검사 통과")
