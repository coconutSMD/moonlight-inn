"""Check mobile gestures, collection grids, guest profiles and scrolling board news."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
from threading import Thread

from playwright.sync_api import expect, sync_playwright


class QuietServer(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check_touch_interactions(page):
    text = page.locator(".book-intro p").first
    text.scroll_into_view_if_needed()
    page.evaluate("""() => {
        window.tapEnds = [];
        document.addEventListener('touchend', e => tapEnds.push(e.defaultPrevented));
    }""")
    x, y = text.evaluate("""el => {
        const range = document.createRange();
        range.setStart(el.firstChild, 0); range.setEnd(el.firstChild, 1);
        const r = range.getBoundingClientRect();
        return [r.x + r.width / 2, r.y + r.height / 2];
    }""")
    for _ in range(2):
        page.touchscreen.tap(x, y)
    # Some WebKit versions never send dblclick. The second touch must suppress native zoom itself.
    assert page.evaluate("tapEnds.slice(-2)") == [False, True]
    assert page.evaluate("visualViewport.scale") == 1

    session = page.context.new_cdp_session(page)
    for target in [text, page.locator(".book-form-art img")]:
        target.scroll_into_view_if_needed()
        box = target.bounding_box()
        session.send("Input.synthesizeTapGesture", {
            "x": x if target is text else box["x"] + box["width"] / 2,
            "y": y if target is text else box["y"] + box["height"] / 2,
            "duration": 800, "gestureSourceType": "touch",
        })
        assert page.evaluate("getSelection().isCollapsed")
        assert target.evaluate("""el => !el.dispatchEvent(new MouseEvent('contextmenu',
            {bubbles:true, cancelable:true}))""")
    session.detach()

    # Each of two rapid taps on an actual button must still activate it exactly once.
    forward = page.get_by_role("button", name="다음 진화 외형")
    forward.scroll_into_view_if_needed()
    forward.evaluate("el => { window.formTaps = 0; el.addEventListener('click', () => formTaps++); }")
    box = forward.bounding_box()
    for _ in range(2):
        page.touchscreen.tap(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    expect(forward).to_be_disabled()
    assert page.evaluate("formTaps") == 2


def check_board(page, entries):
    grid = page.locator(".catalog-display").get_by_role("list")
    expect(grid.get_by_role("listitem")).to_have_count(entries)
    for width, height, rows in [(1000, 750, 5), (568, 320, 3)]:
        page.set_viewport_size({"width": width, "height": height})
        cells = grid.locator("li:visible")
        expect(cells).to_have_count(8 * rows)
        assert cells.evaluate_all("""els => {
            const boxes = els.map(el => el.getBoundingClientRect());
            return boxes[8].top > boxes[7].bottom && boxes.every((box, i) =>
                Math.abs(box.width - box.height) < 1 &&
                Math.abs(box.left - boxes[i % 8].left) < 1 &&
                Math.abs(box.top - boxes[i - i % 8].top) < 1);
        }""")


def check(browser, url):
    ctx = browser.new_context(viewport={"width": 568, "height": 320}, locale="ko-KR",
                              has_touch=True, is_mobile=True, reduced_motion="reduce")
    ctx.route("https://fonts.googleapis.com/**", lambda route: route.abort())
    page = ctx.new_page()
    page.goto(url + "manifest.webmanifest")
    page.evaluate("""() => localStorage.setItem('moonlight-inn-v1', JSON.stringify({
        v:1, inn:2, gold:300, heroes:{}, parties:[], lastSeen:Date.now(), openingCue:'',
        discovered:['dodoring','bami'], guestWorld:{introduced:['dodoring','bami'],items:{twig:3,leaf:2}},
        boardBuilt:true, dodoringLetter:'read'
    }))""")
    page.goto(url + "dev/")
    expect(page.locator('#tabs [data-tab=relic]')).to_have_text("???")
    expect(page.locator('#tabs [data-tab=relic]')).to_be_disabled()
    page.locator('[data-tab=bag]').tap()
    check_board(page, 2)
    expect(page.locator(".bag-stack").first).to_contain_text("나뭇가지3개")
    expect(page.locator(".bag-stack").last).to_contain_text("나뭇잎2개")
    page.set_viewport_size({"width": 320, "height": 568})
    assert page.locator(".bag-stack .book-reward-label").evaluate_all(
        "names => names.every(name => name.scrollWidth <= name.clientWidth + 1)")
    page.locator('[data-tab=guide]').tap()
    for label in ["아이템", "요리"]:
        page.get_by_role("button", name=label, exact=True).tap()
        check_board(page, 0)
        expect(page.locator(".catalog-slot img")).to_have_count(0)
        page.get_by_role("button", name="도감 선택으로 돌아가기").tap()
    guests = page.get_by_role("button", name="손님", exact=True)
    guests.tap()
    gallery = page.get_by_role("list", name="손님 명함")
    cards = gallery.get_by_role("listitem")
    expect(cards).to_have_count(2)
    for card, name in zip(cards.all(), ["도도링", "바미"]):
        expect(card.get_by_role("heading")).to_have_text(name)
        expect(card.get_by_role("img", name="진화 단계 1성, 최대 3성")).to_be_visible()
        expect(card.get_by_role("img", name="친밀도 하트 5개 중 1개")).to_be_visible()
    columns = {}
    for width, height in [(1000, 750), (390, 844), (568, 320)]:
        page.set_viewport_size({"width": width, "height": height})
        columns[width] = gallery.evaluate("el => getComputedStyle(el).gridTemplateColumns.split(' ').length")
        assert cards.evaluate_all("""els => {
            const [first, second] = els.map(el => el.getBoundingClientRect());
            const scroller = document.querySelector('#view'), view = scroller.getBoundingClientRect();
            return first.right < second.left && Math.abs(first.top - second.top) < 1 &&
                first.top >= view.top && second.bottom <= view.bottom + 1 &&
                scroller.scrollWidth === scroller.clientWidth;
        }""")
    assert 2 == columns[390] < columns[568] < columns[1000]
    cards.first.get_by_role("button", name="도감 선택으로 돌아가기").tap()
    expect(guests).to_be_focused()
    guests.tap()
    bami = cards.last.get_by_role("button", name="바미 상세 도감 열기")
    bami.tap()
    expect(page.locator(".book-name")).to_contain_text("바미")
    bonds = page.get_by_role("button", name="인연 기록")
    bonds.tap()
    expect(bonds).to_have_attribute("aria-pressed", "true")
    expect(page.locator(".book-facts").first).to_contain_text("여관을 2레벨로 업그레이드")
    expect(page.locator(".book-bond-events dd")).to_have_text(["???"] * 4)
    expect(page.get_by_text("고유 스킬", exact=True)).to_have_count(0)
    page.get_by_role("button", name="손님 수첩").tap()
    card_list = page.get_by_role("button", name="명함 목록으로 돌아가기")
    expect(page.get_by_role("button", name="손님 목록", exact=True)).to_have_count(0)
    card_list.tap()
    expect(bami).to_be_focused()
    page.get_by_role("button", name="도도링 상세 도감 열기").tap()
    expect(page.locator(".book-name")).to_contain_text("도도링")
    page.evaluate("document.fonts.ready")
    assert page.locator("#view").evaluate("""view => {
        const v = view.getBoundingClientRect();
        return ['.book-name', '.book-hearts', '.book-intro'].every(selector => {
            const box = view.querySelector(selector).getBoundingClientRect();
            return box.width > 0 && box.top >= v.top && box.bottom <= v.bottom;
        });
    }""")
    check_touch_interactions(page)
    page.get_by_role("button", name="다음 장", exact=True).tap()
    expect(page.locator(".book-name")).to_contain_text("바미")
    page.get_by_role("button", name="이전 장", exact=True).tap()
    expect(page.locator(".book-name")).to_contain_text("도도링")
    page.get_by_role("button", name="네이처 마을 책갈피").tap()
    page.get_by_role("button", name="다음 장", exact=True).tap()
    card_list.tap()
    expect(bami).to_be_focused()

    page.locator('[data-tab=inn]').tap()
    page.locator(".village-board").tap()
    news = page.get_by_role("button", name="업데이트 뉴스", exact=True)
    news.tap()
    paper = page.get_by_role("region", name="업데이트 내역")
    paper.press("Control+End")
    page.wait_for_function("""() => {
        const el = document.querySelector('.board-paper');
        return el.scrollTop > 0 && el.scrollTop + el.clientHeight >= el.scrollHeight - 2;
    }""")
    for name in ["게시판으로 돌아가기", "닫기"]:
        button = page.get_by_role("dialog").get_by_role("button", name=name, exact=True)
        assert button.evaluate("""b => {
            const r = b.getBoundingClientRect();
            return b.contains(document.elementFromPoint(r.x+r.width/2, r.y+r.height/2));
        }""")
    page.get_by_role("button", name="게시판으로 돌아가기").tap()
    expect(news).to_be_focused()
    news.tap()
    page.get_by_role("dialog").get_by_role("button", name="닫기", exact=True).tap()
    expect(page.locator(".village-board")).to_be_focused()

    page.locator('[data-tab=settings]').tap()
    backup = page.locator("#import")
    backup.fill("백업 코드")
    backup.press("Control+a")
    assert backup.evaluate("el => el.selectionEnd - el.selectionStart === el.value.length")
    assert backup.evaluate("""el => el.dispatchEvent(new MouseEvent('contextmenu',
        {bubbles:true, cancelable:true}))""")
    ctx.close()

    early = browser.new_context(locale="ko-KR", has_touch=True)
    page = early.new_page()
    page.goto(url + "manifest.webmanifest")
    page.evaluate("""() => localStorage.setItem('moonlight-inn-v1', JSON.stringify({
        v:1, inn:1, heroes:{}, parties:[], openingCue:'', discovered:['dodoring'],
        guestWorld:{introduced:['dodoring']}, seen:{도도링:2}, dodoringLetter:'read', lastSeen:Date.now()
    }))""")
    page.goto(url + "dev/")
    for tab in ["bag", "relic"]:
        locked = page.locator(f'#tabs [data-tab={tab}]')
        expect(locked).to_have_accessible_name("???")
        expect(locked).to_be_disabled()
    page.locator('[data-tab=guide]').tap()
    page.get_by_role("button", name="손님", exact=True).tap()
    gallery = page.get_by_role("list", name="손님 명함")
    expect(gallery.get_by_label("아직 만나지 않은 손님")).to_have_text("???")
    expect(gallery.get_by_role("button", name="바미 상세 도감 열기")).to_have_count(0)
    assert "바미" not in gallery.inner_html() and "bami" not in gallery.inner_html()
    early.close()

    # Returning players who earned a relic before tabs were gated can open it without owning any bag items.
    collector = browser.new_context(locale="ko-KR", has_touch=True)
    page = collector.new_page()
    page.goto(url + "manifest.webmanifest")
    page.evaluate("""() => localStorage.setItem('moonlight-inn-v1', JSON.stringify({
        v:1, inn:2, heroes:{}, parties:[], openingCue:'', discovered:['dodoring','bami'],
        guestWorld:{introduced:['dodoring','bami']}, seen:{도도링:70,바미:1}, affinity:{dodoring:4},
        affinityNotices:[], nextGuest:1e9, dodoringLetter:'read', lastSeen:Date.now()
    }))""")
    page.goto(url + "dev/")
    expect(page.locator('#tabs [data-tab=bag]')).to_be_disabled()
    relics = page.get_by_role("button", name="유물", exact=True)
    relics.tap()
    expect(relics).to_have_attribute("aria-current", "page")
    expect(page.get_by_role("heading", name="유물", exact=True)).to_be_visible()
    owned = page.get_by_title("도도링의 유물 · 2성")
    expect(owned.locator(".relic-art img")).to_be_visible()
    expect(owned.get_by_role("img", name="유물 2성")).to_have_text("★★☆")
    expect(page.locator(".relic-unfound")).to_have_text("???")
    assert "바미" not in page.locator(".relic-collection").inner_html()
    page.reload()
    expect(relics).to_be_enabled()
    expect(page.locator('#tabs [data-tab=bag]')).to_be_disabled()
    collector.close()


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietServer, directory=root)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        check(browser, f"http://127.0.0.1:{server.server_port}/")
        browser.close()
        server.shutdown()
    print("모바일 터치·손님 카드와 상세 도감·아이템/요리/가방 격자·뉴스 스크롤 검사 통과")
