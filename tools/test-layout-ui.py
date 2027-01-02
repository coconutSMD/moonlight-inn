"""Check mobile gestures, collection grids, guest profiles and scrolling update news."""
from datetime import datetime, timedelta, timezone
from functools import cache, partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
import json
import math
import re
import shutil
from threading import Thread

from PIL import Image
from playwright.sync_api import expect, sync_playwright

from ui_fixtures import advance_until_visible, clear_fixture_database, open_fixture_storage, open_settings_page


GUEST_COUNT = 26


class QuietServer(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def asset_url(path):
    return re.compile("^" + re.escape(path) + r"\?h=[0-9a-f]{8}$")


def check_innkeeper_sign(browser, url):
    ctx = browser.new_context(has_touch=True, is_mobile=True, locale="ko-KR")
    page = ctx.new_page()
    open_fixture_storage(page, url)
    page.evaluate("""() => localStorage.setItem('moonlight-inn-v1', JSON.stringify({
        v:1, season:1, inn:1, gold:0, heroes:{}, parties:[], openingCue:'', dodoringLetter:'staying',
        discovered:['dodoring'], guestWorld:{guestbookGuide:'read',introduced:['dodoring']}, nextGuest:1e9, lastSeen:Date.now()
    }))""")
    page.goto(url)
    form = page.locator("form[data-innkeeper]")
    field = form.get_by_role("textbox", name="주인장")
    sign = form.get_by_role("button", name="서명하기")
    expect(sign).to_be_disabled()
    nickname = "가나다라마바사아자차"
    field.fill(nickname)
    page.evaluate("document.fonts.ready")
    for width, height in [(1280, 960), (844, 390), (390, 844), (320, 568)]:
        page.set_viewport_size({"width": width, "height": height})
        assert form.evaluate("""paper => {
            const bounds = paper.getBoundingClientRect();
            return [...paper.querySelectorAll('input, button')].every(control => {
                const r = control.getBoundingClientRect();
                return r.left >= bounds.left + 16 && r.right <= bounds.right - 16 && r.height >= 44;
            });
        }"""), (width, height)
    expect(page.locator("#device-gate.rotate")).to_be_visible()
    page.set_viewport_size({"width": 1280, "height": 960})
    sign.tap()
    expect(form).to_have_count(0)
    page.reload()
    expect(form).to_have_count(0)
    assert page.evaluate("JSON.parse(localStorage.getItem('moonlight-inn-v1')).innkeeper") == nickname
    ctx.close()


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
    expect(page.get_by_role("img", name="3성 외형 미발견")).to_be_visible()


def check_board(page, entries):
    grid = page.locator(".catalog-display").get_by_role("list")
    expect(grid.get_by_role("listitem")).to_have_count(entries)
    bag = page.locator(".bag-board").count() > 0
    columns = 10
    for width, height, rows in [(1000, 750, 6), (1024, 600, 6), (568, 320, 3)]:
        page.set_viewport_size({"width": width, "height": height})
        cells = grid.locator("li:visible")
        if page.locator(".collection-page").count():
            # The cell size sets the columns. Blank cells fill the visible sheet in complete rows.
            page.wait_for_function("""grid=>{
                const album=grid.parentElement, last=grid.lastElementChild.getBoundingClientRect();
                const board=album.parentElement.getBoundingClientRect(), view=document.querySelector('#view').getBoundingClientRect();
                const cols=getComputedStyle(grid).gridTemplateColumns.split(' ').length;
                return grid.children.length%cols===0 && last.bottom>=album.getBoundingClientRect().bottom-12
                    && view.width-board.width<30 && view.height-board.height<30;
            }""", arg=grid.element_handle())
            columns = grid.evaluate("el => getComputedStyle(el).gridTemplateColumns.split(' ').length")
            assert 32 <= cells.first.bounding_box()["width"] <= 84, (width, height)
        elif bag:
            # 가방은 너비에 따라 열 수가 바뀐다. 실제 물건과 빈칸이 모두 온전한 줄을 이뤄야 한다.
            page.wait_for_function("""grid=>{
                const style=getComputedStyle(grid), cols=style.gridTemplateColumns.split(' ').length;
                const row=parseFloat(style.gridTemplateRows),gap=parseFloat(style.rowGap),a=getComputedStyle(grid.parentNode);
                const height=parseFloat(a.maxHeight)-parseFloat(a.paddingTop)-parseFloat(a.paddingBottom);
                const used=grid.querySelectorAll('li:not([aria-hidden])').length;
                return cols<=10 && cols>1 && grid.children.length===cols*Math.max(1,Math.ceil(used/cols),Math.floor((height+gap)/(row+gap)));
            }""",arg=grid.element_handle())
            columns=grid.evaluate("el=>getComputedStyle(el).gridTemplateColumns.split(' ').length")
        else:
            expect(cells).to_have_count(columns * rows)
        assert cells.evaluate_all("""(els, cols) => {
            const boxes = els.map(el => el.getBoundingClientRect());
            return (boxes.length===cols||boxes[cols].top > boxes[cols-1].bottom) && boxes.every((box, i) =>
                Math.abs(box.width - box.height) < 1 &&
                Math.abs(box.left - boxes[i % cols].left) < 1 &&
                Math.abs(box.top - boxes[i - i % cols].top) < 1);
        }""", columns)


def check_window_pictures(browser, url):
    """A slow shop image must not hold up startup or trap the user in the shop."""
    ctx = browser.new_context(viewport={"width": 960, "height": 600}, has_touch=True,
                              is_mobile=True, locale="ko-KR", service_workers="block")
    page = ctx.new_page()
    page.goto(url + "dev/version.json")
    page.evaluate("""() => {
        const ids=['dodoring','bami','haeba','puru','dor'];
        localStorage.setItem('moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
        localStorage.setItem('moonlight-inn-v1:dev:music-volume','0');
        localStorage.setItem('dev:moonlight-inn-v1',JSON.stringify({
            v:1,season:1,inn:3,gold:1500,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3],innkeeper:'솔잎',boardBuilt:true,openingCue:'',
            dodoringLetter:'read',heroes:{},parties:[],nextGuest:1e12,lastSeen:Date.now(),discovered:ids,
            costume:{tickets:1},merchant:{firstVisitAt:Date.now()-60000},
            guestWorld:{items:{twig:2},introduced:ids,merchantGuide:'read',guestbookGuide:'read',itemGuide:'read'}
        }));
    }""")
    panel = re.compile(r"/img/shop/feature/(?:pearl-reader|reading-cafe)\.webp\?h=")
    atlas = re.compile(r"/img/village/map\.webp\?h=")
    held, requests, errors = [], [], []
    page.route(panel, lambda route: held.append(route))
    page.on("request", lambda request: requests.append(request.url))
    page.on("pageerror", lambda error: errors.append(str(error)))
    with page.expect_request(panel):
        page.goto(url + "dev/", wait_until="domcontentloaded")
    expect(page.locator("#loading")).to_be_hidden(timeout=20000)
    page.wait_for_function("""() => ['village/frame','village/notices','items/twig','guests/dodoring/front']
        .every(path => performance.getEntriesByType('resource').some(e => e.name.includes('/img/'+path+'.webp?h=')))""")
    assert held and not any(atlas.search(path) or "phaser.min.js" in path for path in requests)
    shop = page.locator('#tabs [data-tab="shop"]')
    inn = page.locator('#tabs [data-tab="inn"]')
    shop.tap()
    expect(page.locator("#view.art-wait")).to_have_count(1)
    inn.tap()
    expect(page.locator("#view.art-wait")).to_have_count(0)
    for route in held:
        route.continue_()
    page.unroute(panel)
    shop.tap()
    expect(page.locator(".draw-panel")).to_be_visible()
    assert page.locator(".draw-panel").evaluate("image => image.naturalWidth > 0")
    inn.tap()
    with page.expect_request(atlas):
        page.locator(".village-board").tap()
    expect(page.locator(".board-notices")).to_be_visible()
    expect(page.locator(".board-requests")).to_be_disabled()
    expect(page.locator(".board-requests")).to_contain_text("잠김")
    assert not errors, errors
    ctx.close()


def check_village_requests(browser, url, captures=None):
    """A day of village requests persists, spends once and expires at KST midnight."""
    source = (Path(__file__).resolve().parents[1] / "dev/index.html").read_text(encoding="utf-8")
    catalog_source = source.split('const REQUEST_CATALOG=', 1)[1].split('\n];', 1)[0]
    catalog = json.loads(re.sub(r'/\*.*?\*/', '', catalog_source) + ']')
    cards = {card['id']: card for card in catalog}
    guest_names = dict(re.findall(r"\{id:'([^']+)',name:'([^']+)',village:", source))
    size = {"width": 1280, "height": 800}
    ctx = browser.new_context(viewport=size, screen=size, has_touch=True, is_mobile=True, locale="ko-KR",
                              reduced_motion="reduce")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.clock.install()
    midnight = datetime(2026, 12, 15, tzinfo=timezone(timedelta(hours=9)))
    page.clock.set_fixed_time(midnight - timedelta(minutes=1))
    page.goto(url + "dev/version.json")
    page.evaluate("""() => {
        const ids=['dodoring','bami','haeba','puru','dor','namuna','jinuk','bosong','yeoul','beoseo','danhong','solpangu'];
        const common=['twig','pebble','leaf','leather','rope','bone','gravel'];
        const items=Object.fromEntries([...common,...common.map(k=>k+':희귀'),'wolf-tooth','broken-arrow',
            'worn-glove','wild-mushroom','slime-jelly','spider-silk','bat-wing'].map(k=>[k,30]));
        localStorage.setItem('moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
        localStorage.setItem('dev:moonlight-inn-v1',JSON.stringify({
            v:1,season:1,innkeeper:'솔잎',inn:4,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3],boardBuilt:true,hotSpringLevel:2,
            heroes:{},parties:[],guests:[],gold:4500,openingCue:'',dodoringLetter:'read',
            nextGuest:1e12,lastSeen:Date.now(),discovered:ids,
            guestWorld:{introduced:ids,guestbookGuide:'read',merchantGuide:'read',itemGuide:'read',preferenceGuide:'read',items}
        }));
    }""")
    page.goto(url + "dev/?t=13:00")
    page.set_default_timeout(6500)

    def stored():
        return page.evaluate("JSON.parse(localStorage.getItem('dev:moonlight-inn-v1'))")

    def capture(name):
        if captures:
            page.evaluate("document.fonts.ready")
            expect(page.locator("#toast.show")).to_have_count(0)
            page.screenshot(path=str(captures / ("requests-" + name + ".png")))

    def enter(first=False):
        expect(page.locator("#loading")).to_be_hidden(timeout=25000)
        page.locator(".village-board").tap()
        expect(page.locator(".board-requests")).to_be_enabled()
        note, spot = page.locator("#book-guide-note"), page.locator("#upgrade-guide")
        if first:
            expect(spot).to_have_attribute("data-step", "request-notice")
            expect(note).to_be_hidden()
            page.locator('[data-id="map"]').first.evaluate("el=>el.click()")
            expect(page.locator(".board-notices")).to_be_visible()
            expect(note).to_contain_text("의뢰 시스템이 해금되었어요!")
            capture("guide")
            note.tap()
            expect(spot.locator(".upgrade-hand")).to_be_visible()
            expect(spot).to_have_attribute("data-step", "request-tap")
        else:
            expect(spot).to_be_hidden()
        page.locator(".board-requests").tap()
        if first:
            expect(note).to_contain_text("이곳은 마을 손님들이 부탁을 붙여 두는 곳이에요!")
            note.tap()
            expect(note).to_be_hidden()
            page.locator(".request-slip").first.evaluate("el=>el.click()")
            expect(detail).to_be_hidden()
            expect(note).to_contain_text("필요한 재료를 건네주면 골드로 사례해 줘요.")
            capture("guide-slips")
            note.tap()
            expect(note).to_contain_text("의뢰서는 매일 0시에 새로 붙어요.")
            note.tap()
            expect(spot).to_be_hidden()
            assert stored()["requestGuideSeen"]
        if not first and page.locator(".request-slip:not(:has(.request-stamp))").count():
            expect(page.locator(".request-slip:not(:has(.request-stamp))").first).to_have_attribute("aria-pressed", "true")
            expect(detail).to_be_visible()
            expect(give).to_be_visible()
            return
        expect(page.locator(".request-slip[aria-pressed=false]")).to_have_count(6)
        expect(detail).to_be_hidden()
        expect(give).to_have_count(0)

    slips = page.locator(".request-slip")
    detail = page.locator(".request-detail")
    timer = page.locator(".request-reset")
    message = page.locator(".request-message")
    give = page.locator('[data-act="request-give"]')
    confirm = page.locator('[data-act="request-confirm"]')
    dismiss = page.locator('[data-act="request-dismiss"]')
    enter(first=True)
    expect(page.locator(".request-left")).to_have_text("남은 의뢰 6/6")
    expect(timer).to_have_text("초기화까지 00:01:00")
    clock = timer.locator("img")
    expect(clock).to_be_visible()
    expect(clock).to_have_js_property("complete", True)
    assert clock.evaluate("img => img.naturalWidth > 0")
    capture("initial")
    page.clock.set_fixed_time(midnight - timedelta(seconds=59))
    expect(timer).to_have_text("초기화까지 00:00:59")
    expect(detail).to_be_hidden()
    board = stored()["requests"]
    assert all(set(slot) == {"id", "solved"} for slot in board["cards"])
    today = [cards[c["id"]] for c in board["cards"]]
    longest = max(range(6), key=lambda i: len(today[i]["materials"]))
    slips.nth(longest).tap()
    expect(page.locator(".request-slip[aria-pressed=true]")).to_have_count(1)
    expect(page.locator(".request-copy p")).to_have_text(today[longest]["story"])
    expect(give).to_have_text("건네주기")
    expect(detail.locator(".request-shortage")).to_be_hidden()
    capture("board")
    for w,h in [(960,600),(1000,750),(844,390),(390,844),(1280,800)]:
        page.set_viewport_size({"width":w,"height":h})
        if h>w:
            expect(page.locator("#device-gate.rotate")).to_be_visible()
            assert page.evaluate("document.body.scrollWidth<=innerWidth")
            continue
        expect(page.locator("#device-gate")).to_be_hidden()
        assert page.evaluate("document.body.scrollWidth<=innerWidth")
        expect(give).to_be_in_viewport(ratio=1)
        expect(detail.locator(".request-heading img")).to_be_in_viewport(ratio=1)
        assert detail.evaluate("""el => {
            const box=selector=>el.querySelector(selector).getBoundingClientRect();
            const reward=box('.request-reward'), button=box('button');
            return Math.abs(reward.right-box('footer').right)<1 &&
                (reward.bottom+2<=button.top || reward.left>=button.right) &&
                el.querySelector('.request-copy').scrollWidth<=el.querySelector('.request-copy').clientWidth;
        }"""), (w,h)
        assert page.locator(".request-panel").evaluate("""el => {
            const rect=el.getBoundingClientRect();
            const timer=el.querySelector('[role=timer]').getBoundingClientRect();
            if(Math.abs((timer.left+timer.right-rect.left-rect.right)/2)>1)return false;
            return el.scrollWidth<=el.clientWidth && [...el.querySelectorAll('button')].every(b=>{
                const r=b.getBoundingClientRect();
                return r.top>=rect.top && r.bottom<=rect.bottom+1 && r.height>=44 && b.scrollWidth<=b.clientWidth+1;
            }) && (innerHeight<501 || rect.top>=document.querySelector('#top').getBoundingClientRect().bottom &&
                rect.bottom<=document.querySelector('#tabs').getBoundingClientRect().top);
        }"""), (w,h)
    give.tap()
    expect(message).to_contain_text("골드를 받을까요?")
    assert abs(confirm.bounding_box()["width"]-dismiss.bounding_box()["width"])<1
    capture("confirm")
    dismiss.tap()
    assert stored()["requests"] == board and stored()["gold"] == 4500
    coins = 4500
    stock = stored()["guestWorld"]["items"]
    grade_colors = {}
    for n,index in enumerate([longest]+[i for i in range(6) if i!=longest]):
        card = today[index]
        slips.nth(index).tap()
        author = slips.nth(index).locator(".request-author")
        name = guest_names[card["guestId"]]
        expect(author).not_to_contain_text(name)
        materials = author.locator(".request-material")
        expect(materials).to_have_text([str(m["amount"]) for m in card["materials"]])
        for i, material in enumerate(card["materials"]):
            icon = materials.nth(i).locator("img")
            expect(icon).to_be_visible()
            expect(icon).to_have_attribute("src", detail.locator("li img").nth(i).get_attribute("src"))
            background = materials.nth(i).evaluate("el => getComputedStyle(el).backgroundImage")
            assert background.startswith("linear-gradient(")
            expect(detail.locator("li > span").nth(i)).to_have_css("background-image", background)
            expect(materials.nth(i)).to_have_attribute("aria-label", re.compile(rf' {material["amount"]}개$'))
        portrait = author.locator(":scope > img").get_attribute("src")
        expect(detail.locator(".request-heading img")).to_have_attribute("src", portrait)
        expect(detail.locator("h3")).to_have_text(card["title"])
        expect(detail.locator(".request-byline")).to_have_text(f'[{card["grade"]}] 의뢰자 {name}')
        expect(author.locator(".request-coins")).to_have_text(f'{card["gold"]:,}')
        expect(detail.locator(".request-reward")).to_have_text(f'보상 {card["gold"]:,}골드')
        color = detail.locator(".request-grade").evaluate("el => getComputedStyle(el).color")
        expect(detail.locator("h3")).to_have_css("color", color)
        expect(slips.nth(index).locator(":scope > b")).to_have_css("color", color)
        assert grade_colors.setdefault(card["grade"], color) == color
        assert len(set(grade_colors.values())) == len(grade_colors)
        give.tap()
        expect(message.locator("h3")).to_have_css("color", color)
        confirm.tap()
        expect(message).to_contain_text(f'{card["gold"]:,}골드를 받았어요.')
        expect(message.locator("h3")).to_have_css("color", color)
        if n==0:
            capture("success")
        dismiss.tap()
        coins += card["gold"]
        for material in card["materials"]:
            stock[material["id"]] -= material["amount"]
            if not stock[material["id"]]:
                del stock[material["id"]]
        board["cards"][index]["solved"] = True
        current = stored()
        assert current["gold"] == coins and current["guestWorld"]["items"] == stock
        assert current["requests"] == board
        expect(slips.locator(".request-stamp")).to_have_count(n+1)
        expect(page.locator(".request-left")).to_have_text(f"남은 의뢰 {5-n}/6")
        expect(give).to_have_count(0)
        if n==0:
            capture("stamp")
            page.reload()
            enter()
            expect(message).to_have_count(0)
            assert stored()["requests"] == board
            page.locator(".request-back").tap()
            expect(page.locator(".board-requests")).to_be_focused()
            page.locator(".inn-close").tap()
            page.locator('#top [data-act="settings"]').tap()
            expect(page.locator("#code")).to_be_hidden()
            open_settings_page(page, "save")
            page.locator(".backup-codes summary").tap()
            page.locator('[data-act="export"]').tap()
            code = page.locator("#code").input_value()
            page.locator('.sheet [data-act="close"]').first.tap()
            enter()
    expect(page.locator(".request-finished")).to_have_text("오늘 의뢰를 모두 해결했어요. 내일 0시에 새 의뢰서가 붙어요.")
    capture("finished")
    page.locator(".request-panel .inn-close").tap()
    page.locator('#top [data-act="settings"]').tap()
    open_settings_page(page, "save")
    page.locator(".backup-codes summary").tap()
    page.locator("#import").fill(code)
    page.locator('[data-act="import"]').tap()
    page.locator("#record-yes").tap()
    expect(page.locator("#record-confirm")).to_be_hidden()
    enter()
    expect(slips.locator(".request-stamp")).to_have_count(1)
    expect(message).to_have_count(0)
    restored = stored()
    for i,card in enumerate(board["cards"]):
        card["solved"] = i==longest
    assert restored["requests"] == board
    slips.nth((longest+1)%6).tap()
    give.tap()
    page.clock.set_fixed_time(midnight)
    expect(timer).to_have_text("초기화까지 00:00:00")
    expect(give).to_be_disabled()
    confirm.tap()
    expect(page.locator(".board-requests")).to_be_visible()
    assert stored()["requests"] == board and stored()["gold"] == restored["gold"]
    page.locator(".board-requests").tap()
    expect(slips).to_have_count(6)
    expect(timer).to_have_text("초기화까지 24:00:00")
    expect(detail).to_be_visible()
    expect(slips.first).to_have_attribute("aria-pressed", "true")
    expect(slips.locator(".request-stamp")).to_have_count(0)
    expect(message).to_have_count(0)
    tomorrow = stored()
    assert tomorrow["requests"]["day"] == board["day"]+1
    assert not errors, errors
    ctx.close()

    # Open the same day with an empty bag on desktop. An unavailable hand-in must be inert.
    ctx = browser.new_context(viewport=size, locale="ko-KR")
    page = ctx.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.clock.install()
    page.clock.set_fixed_time(midnight)
    page.goto(url + "dev/version.json")
    tomorrow["guestWorld"]["items"] = {}
    page.evaluate("""record => {
        localStorage.setItem('moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
        localStorage.setItem('dev:moonlight-inn-v1',JSON.stringify(record));
    }""", tomorrow)
    page.goto(url + "dev/?t=13:00")
    expect(page.locator("#loading")).to_be_hidden(timeout=25000)
    page.locator(".village-board").click()
    page.locator(".board-requests").click()
    expect(page.locator(".request-detail")).to_be_visible()
    page.locator(".request-slip").first.click()
    empty = page.get_by_role("button", name="건네주기", exact=True)
    expect(empty).to_be_disabled()
    expect(empty).to_have_text("건네주기")
    expect(page.locator(".request-shortage")).to_be_visible()
    expect(page.locator(".request-shortage")).to_have_text("재료가 모자라요")
    expect(page.locator(".request-copy li.missing")).to_have_count(len(cards[tomorrow["requests"]["cards"][0]["id"]]["materials"]))
    capture("empty")
    assert stored()["requests"] == tomorrow["requests"] and stored()["gold"] == tomorrow["gold"]
    assert not errors, errors
    ctx.close()


def check_world_map(browser, url):
    """The fixed full-screen map fits all revealed terrain and labels without panning."""
    for touch, level in [(True, 2), (False, 5)]:
        ctx = browser.new_context(viewport={"width": 1000, "height": 750}, locale="ko-KR",
                                  is_mobile=touch, has_touch=touch)
        page = ctx.new_page()
        # Seed a fresh browser before the first game load, so no previous save can compete.
        page.goto(url + "dev/version.json")
        page.evaluate("""inn=>{
            const ids=['dodoring','bami'];
            if(inn>=5)ids.push('haeba','puru','dor','namuna','jinuk','bosong','yeoul','beoseo','danhong','chamusae','soongi');
            localStorage.setItem('moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
            localStorage.setItem('dev:moonlight-inn-v1',JSON.stringify({
                v:1,season:1,inn,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5].filter(n=>n<=inn),innkeeper:'주인장',boardBuilt:true,requestGuideSeen:true,openingCue:'',dodoringLetter:'read',
                heroes:{},parties:[],guests:[],gold:1500,nextGuest:1e12,lastSeen:Date.now(),discovered:ids,
                merchant:{firstVisitAt:Date.now()-300000},
                guestWorld:{items:{},introduced:ids,merchantGuide:'read',guestbookGuide:'read',itemGuide:'read'}
            }));
        }""", level)
        page.goto(url + "dev/")
        expect(page.locator("#loading")).to_be_hidden()
        page.locator('button[data-act="village-board"]:visible').click()
        launch = page.get_by_role("button", name="지도", exact=True)
        launch.tap() if touch else launch.click()
        atlas = page.locator(".board-map")
        labels = ["모량여관", "네이처 마을", "숲 입구"]
        expect(atlas.locator(".atlas-mark")).to_have_text(labels + (["애니모을"] if level >= 5 else []))
        page.wait_for_function("""()=>document.querySelector('.board-map canvas')
            .getContext('2d').getImageData(0,0,1,1).data[3]===255""")
        # The center of Animoeul should be either untouched fog or the original village.
        layer = "world_base.png" if level >= 5 else "fog_initial.png"
        with Image.open(Path(__file__).resolve().parents[1] / "art/notice/atlas" / layer) as source:
            expected = list(source.getpixel((910, 476)))
        assert atlas.locator("canvas").evaluate("""map=>
            Array.from(map.getContext('2d').getImageData(455,238,1,1).data)""") == expected
        dialog = page.get_by_role("dialog", name="세계지도")
        expect(dialog.get_by_role("button")).to_have_count(1)
        expect(dialog.get_by_text("세계지도", exact=True)).to_have_count(0)
        back = dialog.get_by_role("button", name="게시판으로 돌아가기")
        expect(back).to_have_text("×")
        expect(back).to_be_focused()
        expect(page.locator("[data-zoom]")).to_have_count(0)
        page.evaluate("document.fonts.ready")
        sizes = [(1000, 750), (1280, 800), (1600, 640)]
        if not touch:
            sizes.extend([(320, 640), (2200, 560)])
        for width, height in sizes:
            page.set_viewport_size({"width": width, "height": height})
            assert back.evaluate("""button=>{
                const r=button.getBoundingClientRect();
                return r.width>=44 && r.height>=44 && r.top>=0 && r.top<30 &&
                    r.right<=innerWidth && r.right>innerWidth-30;
            }"""), (width, height)
            assert atlas.evaluate("""el=>{
                const v=el.getBoundingClientRect(),canvas=el.querySelector('canvas'),art=canvas.getBoundingClientRect();
                const marks=[...el.querySelectorAll('.atlas-mark')].map(m=>m.getBoundingClientRect());
                const top=el.querySelector('[data-place="animoeul"]')?140:330;
                // The cloud margins may extend past the viewport, but the roads and villages must fit.
                return canvas.width===1672 && canvas.height===940 && Math.abs(art.width/art.height-1672/940)<0.001 &&
                    !v.x && !v.y && v.width===innerWidth && v.height===innerHeight &&
                    art.x+art.width*310/1672>=0 && art.x+art.width*1500/1672<=v.width &&
                    art.y+art.height*top/940>=0 && art.y+art.height*590/940<=v.height &&
                    marks.every((m,i)=>m.left>=0 && m.top>=0 && m.right<=v.width && m.bottom<=v.height &&
                        marks.slice(0,i).every(r=>r.right<=m.left || r.left>=m.right || r.top>=m.bottom || r.bottom<=m.top));
            }"""), (width, height, level)
        before = atlas.locator("canvas").bounding_box()
        page.mouse.move(width // 2, height // 2)
        page.mouse.down()
        page.mouse.move(width // 2 - 150, height // 2 - 80, steps=6)
        page.mouse.up()
        page.mouse.wheel(250, 300)
        page.evaluate("new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
        assert atlas.locator("canvas").bounding_box() == before
        back.tap() if touch else back.click()
        expect(page.get_by_role("dialog", name="마을 게시판")).to_be_visible()
        expect(launch).to_be_focused()
        board = page.locator(".board-notices")
        for width, height in ([(1280, 800), (1024, 600)] if touch else [(1000, 750), (844, 390)]):
            page.set_viewport_size({"width": width, "height": height})
            expect(board).to_be_in_viewport(ratio=1)
            # The compass, quill and backpack are clickable even far from their labels.
            assert board.evaluate("""el=>{
                const rect=el.getBoundingClientRect(), sheet=el.closest('.sheet'), frame=sheet.getBoundingClientRect();
                const hit=(x,y)=>document.elementFromPoint(rect.x+rect.width*x,rect.y+rect.height*y);
                const singleLine=e=>{
                    const r=document.createRange();r.selectNodeContents(e);
                    return r.getClientRects().length===1 && e.scrollWidth<=e.clientWidth+1;
                };
                // The lantern frame has its own thickness. Only the board inside keeps the 704x466 design.
                return Math.abs(sheet.clientHeight-el.offsetWidth*466/704)<2 && Math.abs(rect.height-rect.width*9/16)<1 &&
                    rect.left>=frame.left+sheet.clientLeft && rect.right<=frame.right-sheet.clientLeft &&
                    frame.left>=0 && frame.right<=innerWidth && frame.top>=0 && frame.bottom<=innerHeight &&
                    [...sheet.querySelectorAll('h2,.notice-plaque,small')].every(singleLine) &&
                    sheet.scrollHeight<=sheet.clientHeight+1 &&
                    sheet.scrollWidth<=sheet.clientWidth && [...el.children].every(e=>e.clientHeight>=44) &&
                    el.children[0].contains(hit(.10,.79)) && el.children[1].contains(hit(.92,.14)) &&
                    el.children[2].contains(hit(.61,.75));
            }"""), (width, height)
        launch.tap() if touch else launch.click()
        back.tap() if touch else back.click()
        close = page.get_by_role("dialog", name="마을 게시판").get_by_role("button", name="닫기")
        close.tap() if touch else close.click()
        expect(page.get_by_role("dialog")).to_have_count(0)
        expect(page.locator('button[data-act="village-board"]:visible')).to_be_focused()
        ctx.close()


def check_catalog_covers(page):
    """All three volumes fit above the menu and open by touch."""
    shelf = page.get_by_role("navigation", name="도감 선택")
    covers = shelf.get_by_role("button")
    expect(covers).to_have_text(["손님", "아이템", "요리"])
    expect(shelf.locator('[data-id="items"][data-unread]')).to_have_count(1)
    page.evaluate("document.fonts.ready")
    assert covers.evaluate_all("""buttons => {
        const view = document.querySelector('#view').getBoundingClientRect();
        const mast = document.querySelector('.book-mast').getBoundingClientRect();
        const boxes = buttons.map(b=>b.getBoundingClientRect());
        return boxes.every((r,i)=>r.width>=44 && r.height>=44 && r.top>mast.bottom &&
            r.left>=view.left && r.right<=view.right && r.bottom<=view.bottom &&
            Math.abs(r.bottom-boxes[0].bottom)<1 && (!i || r.left>boxes[i-1].right));
    }""")
    for name in ("아이템", "요리", "손님"):
        button = shelf.get_by_role("button", name=name, exact=True)
        for key in ("Enter", "Space", "Control+Space"):
            button.press(key)
            expect(shelf).to_be_visible()
        button.tap()
        expect(page.locator("#book-title")).to_have_text(name + " 도감")
        page.keyboard.press("Escape")
        expect(page.locator("#book-title")).to_have_text(name + " 도감")
        page.get_by_role("button", name="도감 선택으로 돌아가기").tap()
        expect(button).to_be_visible()


def check_guest_card_order(browser, url):
    """Undiscovered guests keep their question marks. Only extra grid cells stay blank."""
    ctx = browser.new_context(viewport={"width": 1000, "height": 750}, locale="ko-KR",
                              has_touch=True, is_mobile=True, reduced_motion="reduce")
    page = ctx.new_page()
    page.goto(url + "dev/version.json")
    slots = ["dodoring", "bami", None, "haeba", None, "dor", None, "danhong",
             None, "bosong", None, None, "solpangu", None, None, None, None, None, None, "chamusae"] + [None] * (GUEST_COUNT - 20)
    page.evaluate("""ids => {
        localStorage.setItem('test:codex:moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
        localStorage.setItem('test:codex:dev:moonlight-inn-v1',JSON.stringify({
            v:1,season:1,innkeeper:'솔잎',inn:5,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5],boardBuilt:true,hotSpringLevel:2,
            heroes:{},parties:[],guests:[],gold:1000,openingCue:'',dodoringLetter:'read',
            nextGuest:1e12,lastSeen:Date.now(),discovered:ids,
            guestJournals:{haeba:{recent:['숲길 청소','숲 주변 감시 초소 확인하기','오래된 늑대 굴 근처 살펴보기']
                .map(name=>({name,durationMs:5400000,rarity:'일반',xp:400,items:{twig:2,pebble:1,gold:350},gift:'twig'}))}},
            guestWorld:{introduced:ids,guestbookGuide:'read',merchantGuide:'read',itemGuide:'read',
                        items:{twig:1},readCatalog:{items:[]}}
        }));
    }""", [key for key in reversed(slots) if key])
    page.goto(url + "dev/?test=codex")
    gallery = page.locator(".field-guide")
    def verify_slots():
        expect(gallery.locator(".field-open")).to_have_count(8)
        expect(gallery.locator('.field-unknown use[href="#book-unknown"]')).to_have_count(slots.count(None))
        expect(gallery.locator(".catalog-slot :is(button, img, [data-id])")).to_have_count(0)
        assert gallery.evaluate("""(grid, count) => [...grid.children].slice(0,count).map(cell=>{
            if(cell.matches('.catalog-slot[aria-hidden=true]') && cell.querySelector('.field-unknown'))return null;
            return cell.querySelector('.field-open').dataset.id;
        })""", len(slots)) == slots
        assert gallery.evaluate("""(grid, count) => [...grid.children].slice(count).every(cell =>
            cell.matches('.catalog-slot[aria-hidden=true]:empty'))""", len(slots))
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for attempt, (width, height) in enumerate([(1280, 800), (1000, 750), (960, 600)]):
        if attempt:
            page.reload()
        expect(page.locator("#loading")).to_be_hidden(timeout=20000)
        expect(page).to_have_title(re.compile(r"^\[테스트 · Codex\] 모량여관 개발판"))
        expect(page.locator("#test-profile")).to_have_text("테스트 · Codex")
        expect(page.locator("#test-profile")).to_have_css("background-color", "rgb(140, 41, 35)")
        page.locator('#tabs [data-tab="guide"]').tap()
        check_catalog_covers(page)
        page.locator('[data-act="guide-open"][data-id="guests"]').tap()
        verify_slots()
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_function("""width => {
            const grid = document.querySelector('.field-guide');
            const columns = getComputedStyle(grid).gridTemplateColumns.split(' ').length;
            return innerWidth === width && grid.children.length % columns === 0;
        }""", arg=width)
        verify_slots()
    # Cards keep their natural size. On a short tablet the list scrolls, the open book fits.
    assert gallery.locator("..").evaluate("""album =>
        getComputedStyle(album).overflowY === 'auto' && album.scrollHeight > album.clientHeight
    """)
    gallery.locator('[data-id="haeba"]').tap()
    expect(page.locator(".book-left .book-portrait")).to_be_visible()
    expect(page.locator(".book-right .book-travel li")).to_have_count(3)
    expect(page.locator(".book-right .book-tastes")).to_be_visible()
    expect(page.locator(".book-right .book-sections")).to_be_visible()
    page.evaluate("document.fonts.ready")
    # A full travel log uses smaller type within the same spread as a short entry.
    notes = page.locator(".book-panels")
    assert notes.evaluate("el => el.scrollHeight <= el.clientHeight + 1 && el.scrollWidth <= el.clientWidth")
    busy_size = page.locator(".book-intro").evaluate("el => parseFloat(getComputedStyle(el).fontSize)")
    original = page.locator(".book-binding").bounding_box()
    for section in ("notes", "bonds", "notes"):
        page.locator(f'.book-sections [data-id="{section}"]').tap()
        expect(page.locator(".book-right .book-intro" if section == "notes" else ".book-right .book-facts")).to_be_visible()
        assert page.locator(".book-binding").bounding_box() == original
        assert page.locator(".guest-records").evaluate("""book => {
            const box = book.getBoundingClientRect(), view = document.querySelector('#view').getBoundingClientRect();
            const scale = box.width / book.offsetWidth;
            return scale < 1 && Math.abs(scale - box.height / book.offsetHeight) < .001
                && box.top >= view.top - 1 && box.bottom <= view.bottom + 1
                && box.left >= view.left - 1 && box.right <= view.right + 1;
        }"""), section
        assert page.locator(".book-content").evaluate("""book =>
            book.scrollHeight <= book.clientHeight + 1 && book.scrollWidth <= book.clientWidth + 1
        """), section
    for key in ("ArrowRight", "ArrowLeft", "Escape"):
        page.keyboard.press(key)
        expect(page.locator(".book-folio b")).to_have_text("004")
    for step, number in [(-1, "002"), (1, "004"), (1, "006")]:
        page.locator(f'.book-flip[data-step="{step}"]').tap()
        expect(page.locator(".book-folio b")).to_have_text(number)
        assert page.locator(".book-binding").bounding_box() == original
        if number == "006":
            assert page.locator(".book-intro").evaluate("el => parseFloat(getComputedStyle(el).fontSize)") > busy_size
    page.get_by_role("button", name="애니모을 책갈피").tap()
    expect(page.locator(".book-folio b")).to_have_text("020")
    expect(page.locator(".book-name h2")).to_have_text("차무새")
    page.locator('.book-sections [data-id="bonds"]').tap()
    expect(page.locator(".book-facts dt")).to_have_text(["모험가 등급", "고유 유물", "고유 스킬"])
    expect(page.locator(".book-facts dd")).to_have_text(["E", "잠김", re.compile("^쪼기")])
    expect(page.locator(".skill-icon").get_by_role("img", name="일반 등급")).to_be_visible()
    page.locator('[data-act="book-close"]').tap()
    expect(gallery.locator('[data-id="chamusae"]')).to_be_in_viewport()
    verify_slots()
    ctx.close()


def check_guest_skill(browser, url, captures=None):
    """An existing guest gets the skill in the information tab without needing another visit."""
    ids = ['dodoring','bami','haeba','puru','dor','solpangu','soongi','chamusae','mogu','todok','miyo']
    ctx, page, _ = open_ticket_page(browser, url, hotSpringLevel=2, discovered=ids,
                                    seen={'두더진': 1}, guestWorld={'introduced': ids})
    page.set_viewport_size({"width": 1000, "height": 750})
    page.locator('#tabs [data-tab="guide"]').tap()
    page.locator('[data-act="guide-open"][data-id="guests"]').tap()
    page.locator('.field-open[data-id="mogu"]').tap()
    skill = page.locator(".book-skill")
    expect(skill).to_be_hidden()
    page.locator('.book-sections [data-id="bonds"]').tap()
    def check_skill(name, icon, description, value):
        expect(skill).to_be_visible()
        expect(skill.locator(".book-skill-title")).to_have_text(name)
        expect(skill.locator("use")).to_have_attribute("href", "#book-icon-" + icon)
        frame = skill.get_by_role("img", name="일반 등급")
        expect(frame).to_be_visible()
        expect(frame).to_have_css("border-top-style", "solid")
        assert frame.evaluate("""el => {
            const box=el.getBoundingClientRect(), icon=el.parentElement.querySelector('svg').getBoundingClientRect();
            return box.left<icon.left && box.top<icon.top && box.right>icon.right && box.bottom>icon.bottom;
        }""")
        expect(skill.locator("p")).to_have_text(description)
        expect(skill.locator(".book-skill-value")).to_have_text(value)
        expect(skill.locator(".book-skill-value")).to_have_css("color", "rgb(169, 64, 0)")
        page.evaluate("document.fonts.ready")
        for width, height in [(1000,750),(1280,800),(960,600)]:
            page.set_viewport_size({"width":width, "height":height})
            expect(skill).to_be_in_viewport(ratio=1)
            assert skill.locator(".book-skill-title").evaluate("""title =>
                title.scrollWidth<=title.clientWidth+1 && title.offsetHeight===title.querySelector(".skill-icon").offsetHeight
            """)
            page.wait_for_function("""() => {
                const tab=document.querySelector('.book-skill'), b=tab.getBoundingClientRect();
                const frame=document.querySelector('#view').getBoundingClientRect();
                return b.bottom<=frame.bottom+1 && b.right<=frame.right+1 &&
                    tab.scrollWidth<=tab.clientWidth+1 && document.documentElement.scrollWidth<=innerWidth;
            }""")
            if captures:
                page.screenshot(path=captures / f"{icon}-skill-{width}.png")

    check_skill("빵 먹자!", "bread", "같은 팀 1명에게 자신이 만든 빵을 건네주어 체력을 (15) 회복시켜 준다.", "(15)")
    page.locator('.book-flip[data-step="-1"]').tap()
    expect(page.locator(".book-name h2")).to_have_text("차무새")
    check_skill("쪼기", "peck",
                "차무새가 강한 부리로 상대의 이마를 3번 연속 쫀다. 한 번에 (80)의 피해를 입힌다.", "(80)")
    page.locator('.book-flip[data-step="-1"]').tap()
    expect(page.locator(".book-name h2")).to_have_text("숭이")
    check_skill("단검 휘두르기", "wooden-sword",
                "작은 목검으로 있는 힘껏 내리쳐 (200)의 피해를 입힌다. 치명타가 발생할 수 있다.", "(200)")
    page.locator('.book-flip[data-step="-1"]').tap()
    expect(page.locator(".book-name h2")).to_have_text("굴이")
    expect(page.locator(".book-folio b")).to_have_text("018")
    expect(page.locator(".book-facts dd")).to_have_text(["F", "잠김"])
    expect(skill).to_have_count(0)
    page.locator('.book-flip[data-step="-1"]').tap()
    expect(page.locator(".book-name h2")).to_have_text("미연")
    expect(page.locator(".book-folio b")).to_have_text("014")
    expect(page.locator(".book-village")).to_contain_text("네이처 마을")
    check_skill("미끌미끌", "slippery", "황금 잎을 타고 미끄러져 자신의 모험 시간을 (50초) 줄인다.", "(50초)")
    page.locator('.book-flip[data-step="-1"]').tap()
    expect(page.locator(".book-name h2")).to_have_text("솔팡우")
    check_skill("단단해지는 갑옷", "pine-armor",
                "솔팡우가 마음을 굳게 먹고 갑옷을 고쳐 입는다. 다음에 받는 피해가 1회에 한해 (30%) 감소한다.", "(30%)")
    # Simulate a future longer description. Keep the icon inside its frame and the last line reachable.
    skill.locator("p").evaluate("p => p.textContent = p.textContent.repeat(12)")
    page.set_viewport_size(dict(width=1000, height=750))
    page.wait_for_function("""() => {
        const icon = document.querySelector('.skill-icon'), body = document.querySelector('.book-panels');
        return icon.offsetWidth < 60 && body.scrollHeight > body.clientHeight;
    }""")
    assert page.locator('.book-panels').evaluate("""body => {
        body.scrollTop = body.scrollHeight;
        return body.scrollWidth <= body.clientWidth + 1 &&
            body.querySelector('.book-skill p').getBoundingClientRect().bottom <= body.getBoundingClientRect().bottom + 1;
    }""")
    page.locator('.book-sections [data-id="notes"]').tap()
    page.locator('.book-sections [data-id="bonds"]').tap()
    expect(skill.locator(".skill-icon")).to_have_css("width", "60px")
    ctx.close()


def check_window_art(element, name, prop="border-image-source"):
    """Check the rendered frame or control, including dialogs with their own styles."""
    expect(element).to_have_css(prop, re.compile(r"windows-f/" + re.escape(name) + r"\.webp\?h="))


def check_facility_info(page, name, level, labels, *, status=None):
    """Open information from the active facility's header and return to it."""
    expect(page.locator('#world [data-act="facility-info"]')).to_have_count(0)
    root = page.locator("#layer :is(header, .mk .top, .mm-head)")
    button = root.get_by_role("button", name=name + " 정보 보기", exact=True)
    check_window_art(button, "info", "background-image")
    button.click()
    panel = page.locator("#facility-popup")
    expect(panel).to_have_accessible_name(name + " 정보")
    check_window_art(panel, "frame-lantern")
    expect(panel.locator(".inn-current .inn-name")).to_have_text(f"{name} {level}레벨")
    stats = panel.locator(".inn-next .inn-stats")
    expect(stats.locator("dt")).to_have_text(labels)
    expect(stats.locator("dt > :is(svg, img)")).to_have_count(len(labels))
    if status:
        expect(stats.locator("[data-farm-status]")).to_contain_text(status)
        expect(panel).not_to_contain_text("옥수수")
    assert panel.evaluate("""el => {
        const rect = el.getBoundingClientRect();
        return rect.left >= 0 && rect.right <= innerWidth && rect.top >= 0 && rect.bottom <= innerHeight &&
               el.scrollHeight <= el.clientHeight && el.scrollWidth <= el.clientWidth;
    }""")
    panel.get_by_role("button", name="닫기").click()
    expect(panel).to_be_hidden()
    expect(button).to_be_visible()


def open_ticket_page(browser, url, *, capture=False, realtime=False, public=False, **extra):
    size = {"width": 960, "height": 600}
    ctx = browser.new_context(viewport=size, screen=size, has_touch=True, is_mobile=True,
                              locale="ko-KR", reduced_motion="reduce", service_workers="block",
                              device_scale_factor=2 if capture else 1)
    page = ctx.new_page()
    start = datetime(2026, 12, 20, 4, tzinfo=timezone.utc)
    # Keep Phaser's real clock for captures and timed battle transitions.
    if not (capture or realtime):
        page.clock.install()
        page.clock.set_fixed_time(start)
    page.goto(url + "dev/version.json")
    page.evaluate("""([extra,edition]) => {
        const ids=extra.discovered??['dodoring','bami','haeba','puru','dor','solpangu'];
        localStorage.setItem('test:codex:moonlight-inn-v1:'+(edition||'public:')+'confirmed-release',edition?'999.0/999.0':'999.0');
        localStorage.setItem('test:codex:'+edition+'moonlight-inn-v1', JSON.stringify({
            v:1,season:1,innkeeper:'솔잎',inn:6,gold:4500,boardBuilt:true,battleGuideDone:true,crewSpotSeen:true,...extra,
            christmasGift2026:'seen',examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5],
            heroes:{},parties:[],guests:[],openingCue:'',dodoringLetter:'read',nextGuest:1e12,lastSeen:Date.now(),
            discovered:ids,guestWorld:{introduced:ids,guestbookGuide:'read',itemGuide:'read',merchantGuide:'read',preferenceGuide:'read',...extra.guestWorld}
        }));
    }""", [extra, "" if public else "dev:"])
    page.goto(url + ("?test=codex" if public else "dev/?t=13:00&test=codex"))
    expect(page).to_have_title(re.compile(r"^\[테스트 · Codex\] 모량여관" + ("$" if public else " 개발판")))
    badge = page.locator("#test-profile")
    expect(badge).to_be_visible()
    expect(badge).to_have_text("테스트 · Codex")
    expect(badge).to_have_css("background-color", "rgb(140, 41, 35)")
    expect(page.locator("#loading")).to_be_hidden(timeout=30000)
    return ctx, page, start


def open_gambler(browser, url, *, capture=False, guide=False, size=(1280, 850), **extra):
    """An eight-level inn on the gambler's first visit, with his window open. He only visits the public edition."""
    ctx, page, start = open_ticket_page(browser, url, capture=capture, public=True, **{
        "inn": 8, "gold": 9000, "hotSpringLevel": 3, "saunaLevel": 1, "restaurantBuilt": True, "restaurantLevel": 2,
        "yardGuide": "read", "guestWorld": {"bagUnlocked": True}, "minigameGuides": {} if guide else {"bowls": True}, **extra})
    page.set_viewport_size(dict(zip(("width", "height"), size)))
    page.locator(".gambler-actor:enabled").tap()
    expect(page.locator(".gm-bubble p")).not_to_be_empty()
    return ctx, page, start


def check_board_adventure_levels(browser, url):
    ctx, page, start = open_ticket_page(browser, url, inn=2, buildEnd=5000)
    page.locator('.village-board').tap()
    expect(page.locator('.board-requests')).to_be_disabled()
    page.locator('[data-act="adventure"]').tap()
    challenge = page.locator('[data-act=adv-challenge]')
    expect(challenge).to_be_disabled()
    expect(challenge.locator('.adv-grade-name')).to_have_text('챌린지')
    expect(challenge.locator('small')).to_have_text('잠김')
    check_window_art(challenge, 'button-disabled')
    grades = page.locator('.adv-grades .adv-grade')
    expect(grades.locator('.adv-grade-name')).to_have_text(['일반', '희귀', '레어', '고급'])
    expect(grades.locator('small')).to_have_text(['3', '5', '잠김', '잠김'])
    for i in (0, 1):
        grades.nth(i).tap()
        expect(grades.nth(i)).to_have_attribute('aria-checked', 'true')
    for i in (2, 3):
        locked = grades.nth(i)
        expect(locked).to_be_disabled()
        check_window_art(locked, 'button-disabled')
        locked.dispatch_event('click')
        expect(grades.nth(1)).to_have_attribute('aria-checked', 'true')
    page.clock.set_fixed_time(start + timedelta(seconds=5))
    expect(grades.locator('small')).to_have_text(['3', '5', '7', '9'])
    expect(challenge).to_be_enabled()
    expect(challenge.locator('small')).to_have_text('10')
    expect(grades.nth(1)).to_have_attribute('aria-checked', 'true')
    # 글자 자체의 중심을 검사해 배경이 없는 아이콘이 빈칸을 차지해도 잡는다.
    assert page.locator('.adv-select').evaluate('''panel => {
        const box = sel => panel.querySelector(sel).getBoundingClientRect();
        const mid = r => r.left + r.width / 2;
        const first = box('.adv-grade'), row = box('.adv-grades'), hero = box('[data-act=adv-challenge]');
        const go = box('.adv-go'), text = document.createRange();
        text.selectNodeContents(panel.querySelector('.adv-go'));
        return hero.top > row.bottom && hero.bottom < go.top &&
            Math.abs(first.width - hero.width) < 1 && Math.abs(first.height - hero.height) < 1 &&
            Math.abs(mid(hero) - mid(row)) < 1 && Math.abs(mid(go) - mid(row)) < 1 &&
            Math.abs(mid(text.getBoundingClientRect()) - mid(go)) < 1;
    }''')
    challenge.tap()
    expect(page.locator('.challenge-card')).to_have_count(6)
    page.get_by_role('button', name='뒤로', exact=True).tap()
    expect(grades.nth(1)).to_have_attribute('aria-checked', 'true')
    for i in (2, 3):
        grades.nth(i).tap()
        expect(grades.nth(i)).to_have_attribute('aria-checked', 'true')
    page.locator('.adv-go').tap()
    expect(page.locator('.adv-pop .adv-cost')).to_have_text('9')
    ctx.close()


def open_adventure_game(browser, url, game, *, grade="일반", capture=False, guide=False, motion="no-preference"):
    """Use the same test profile and initial deal for guide captures and layout checks."""
    ctx, page, _ = open_ticket_page(browser, url, inn=3, guestWorld={"bagUnlocked": True},
                                    keeper={"lv": 40, "hp": 80, "expScale": 2},
                                    minigameGuides={game: not guide}, capture=capture)
    if capture:
        page.set_viewport_size({"width": 1280, "height": 850})
    page.emulate_media(reduced_motion=motion)
    page.locator(".village-board").tap()
    page.locator('[data-act="adventure"]').tap()
    page.locator(f'.adv-grade[data-grade="{grade}"]').tap()
    page.locator(".adv-go").tap()
    page.evaluate("""roll => {
        const random=Math.random;
        let rolls=2, seed=229;
        Math.random=()=>rolls-- > 0 ? roll : (seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296;
        try {document.querySelector('[data-act=adv-play]').click()} finally {Math.random=random}
    }""", {"sweep": .1, "dance": .25, "cards": .4, "shisen": .6, "archery": .75, "kart": .95}[game])
    return ctx, page


def check_dance_headroom(browser, url):
    """The bunny ears reach the top of their frame, so the jump must lift the whole canvas instead of cropping them."""
    outfit = {"ornament": "costume-041", "hair": "costume-042"}
    ctx, page, _ = open_ticket_page(browser, url, inn=3, guestWorld={"bagUnlocked": True},
                                    keeper={"lv": 40, "hp": 80, "expScale": 2}, minigameGuides={"dance": True},
                                    costume={"owned": list(outfit.values()), "equipped": outfit})
    page.emulate_media(reduced_motion="no-preference")
    page.locator(".village-board").tap()
    page.locator('[data-act="adventure"]').tap()
    page.locator('.adv-grade[data-grade="일반"]').tap()
    page.locator(".adv-go").tap()
    # The third roll and later deal the jump as the first move.
    page.evaluate("""() => {
        const random=Math.random;
        let rolls=2;
        Math.random=()=>rolls-- > 0 ? .3 : .98;
        try {document.querySelector('[data-act=adv-play]').click()} finally {Math.random=random}
    }""")
    expect(page.locator(".player.lit")).to_be_visible(timeout=15000)
    page.evaluate("""() => {
        const canvas=document.querySelector('.player canvas'),stage=document.querySelector('.dance-stage');
        const rest=canvas.getBoundingClientRect().top,seen=window.danceJump={cropped:0,lift:0,room:1e9};
        const look=()=>{
            const top=canvas.getBoundingClientRect().top,row=canvas.getContext('2d').getImageData(0,0,canvas.width,1).data;
            if(row.some((v,i)=>i%4===3&&v>90))seen.cropped++;
            seen.lift=Math.max(seen.lift,(rest-top)/canvas.offsetHeight);
            seen.room=Math.min(seen.room,top-stage.getBoundingClientRect().top);
            if(canvas.isConnected)requestAnimationFrame(look);
        };
        look();
    }""")
    page.locator(".dance-keys button").nth(3).tap()
    expect(page.locator(".player canvas")).to_have_attribute("data-pose", "4")
    page.wait_for_function("() => danceJump.lift > .04", timeout=8000)
    jump = page.evaluate("danceJump")
    assert not jump["cropped"] and jump["room"] >= 0, jump
    # Crisp sizes draw the figure up to 15% larger. The highest frame of the jump must still fit in every window.
    for width, height in ((1366, 1024), (1138, 712), (800, 550), (1920, 1080)):
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_timeout(150)
        room = page.evaluate("""() => {
            const canvas=document.querySelector('.player canvas'),stage=document.querySelector('.dance-stage');
            canvas.style.transform='';
            const figure=canvas.getBoundingClientRect();
            return figure.top-figure.height*29/512-stage.getBoundingClientRect().top;
        }""")
        assert room >= 0, (width, height, room)
    ctx.close()


def check_record_position(page):
    """Center the record group in the space between the actual progress and controls."""
    if page.locator(".adv-play > .kart").count() and page.viewport_size["width"] >= 960:
        # The kart keeps its road view tall: lap, time, records and buttons share one row without touching.
        row = page.locator(".adv-head").evaluate("""head => {
            const parts = ['.adv-goal', '.adv-time', '.adv-leader', '.adv-best', '.adv-help', '.adv-giveup']
                .map(sel => head.querySelector(sel)?.getBoundingClientRect()).filter(Boolean);
            const mid = r => (r.top + r.bottom) / 2, box = head.getBoundingClientRect();
            const name = head.querySelector('.adv-leader bdi').getBoundingClientRect(),
                  time = head.querySelector('.adv-leader b').getBoundingClientRect();
            return {fits: head.scrollWidth <= head.clientWidth,
                apart: parts.every((r, i) => !i || r.left - parts[i-1].right >= 6),
                level: parts.every(r => Math.abs(mid(r) - mid(parts[0])) < 2),
                name: name.right < time.left, low: box.height <= innerHeight * .085};
        }""")
        assert all(row.values()), row
        return
    assert page.locator(".adv-hud").evaluate("""hud => {
        const rect = sel => hud.querySelector(sel).getBoundingClientRect();
        const records = rect('.adv-records'), left = records.left - rect('.adv-goal').right;
        const right = Math.min(rect('.adv-help').left,
            hud.querySelector('.adv-lives')?.getBoundingClientRect().left ?? Infinity) - records.right;
        const name = rect('.adv-leader bdi'), time = rect('.adv-leader b');
        const size = sel => parseFloat(getComputedStyle(hud.querySelector(sel)).fontSize);
        return hud.scrollWidth <= hud.clientWidth && left > 0 && right > 0 && Math.abs(left - right) < 1 &&
            records.left <= name.left + 1 && name.right < time.left &&
            Math.abs(name.top + name.bottom - time.top - time.bottom) < 1 &&
            size('.adv-leader bdi') > size('.adv-leader [data-place]') &&
            (!hud.querySelector('.adv-best') ||
                (rect('.adv-best').left - rect('.adv-leader').right >= 24 &&
                 Math.abs(time.bottom - rect('.adv-best b').bottom) < 1));
    }""")


# Hidden guide pages share the same grid cell and must also fit after a resize.
GUIDE_FITS = """() => {
    const pop = document.querySelector('.adv-guide-pop'), r = pop.getBoundingClientRect(),
          field = pop.parentElement.getBoundingClientRect(), head = document.querySelector('.adv-head');
    // Resizing can leave the previous scaled sheet intact until the next layout.
    const sheet = head.closest('.sheet').getBoundingClientRect();
    return Math.abs(sheet.width - innerWidth) < .05 &&
      Math.abs(sheet.top - document.querySelector('#top').getBoundingClientRect().bottom) < 1 &&
      Math.abs(sheet.bottom - document.querySelector('#tabs').getBoundingClientRect().top) < 1 &&
      head.clientWidth >= head.scrollWidth && r.top >= field.top && r.bottom <= field.bottom &&
      [...pop.querySelectorAll('h3, p, button, figure, .adv-guide-shot')].every(el => {
        const b = el.getBoundingClientRect();
        return b.top >= r.top+12 && b.bottom <= r.bottom-12 &&
               b.left >= r.left+12 && b.right <= r.right-12 &&
               (el.tagName !== 'BUTTON' || b.height >= 44);
      });
}"""


def check_play_fill(page):
    """The running minigame takes everything between the settings row and the menu, and nothing shines through its edges."""
    page.wait_for_function("""() => {
        const rect = sel => document.querySelector(sel).getBoundingClientRect();
        const box = rect('#layer .sheet'), top = rect('#top'), tabs = rect('#tabs');
        const near = (a, b) => Math.abs(a - b) < .05;
        return top.height && tabs.height && near(box.left, 0) && near(box.right, innerWidth) &&
            near(box.top, top.bottom) && near(box.bottom, tabs.top) &&
            document.documentElement.scrollWidth <= innerWidth;
    }""", timeout=4000)
    room = page.evaluate("""() => [0, document.querySelector('#top').getBoundingClientRect().bottom, innerWidth,
        document.querySelector('#tabs').getBoundingClientRect().top].map(v => Math.round(v * devicePixelRatio))""")

    def edges(color):
        page.evaluate("""color => {
            document.documentElement.style.background = color;
            for (const id of ['app', 'world']) document.getElementById(id).style.visibility = color && 'hidden';
        }""", color)
        if not color:
            return None
        x1, y1, x2, y2 = room
        image = Image.open(BytesIO(page.screenshot())).convert("RGB")
        return [image.crop(part).tobytes() for part in
                ((x1, y1, x2, y1 + 1), (x1, y2 - 1, x2, y2), (x1, y1, x1 + 1, y2), (x2 - 1, y1, x2, y2))]

    # The scene behind the edges may still be painting its first picture.
    same = any(edges("#f0f") == edges("#0f0") for _ in range(4))
    edges("")
    assert same, page.viewport_size


def check_play_window(browser, url):
    """Every screen size plays edge to edge with both menus in view. Extra width must not spread the sweeping objects."""
    ctx, page = open_adventure_game(browser, url, "sweep")
    expect(page.locator(".adv-step")).to_have_text(re.compile("남은"), timeout=15000)
    page.locator('[data-act="adv-quit"]').tap()
    for width, height in ((1194, 834), (1080, 810), (1366, 1024), (1024, 600), (960, 600), (800, 550), (1366, 768),
                          (1920, 1080), (1920, 950), (3440, 1440)):
        page.set_viewport_size({"width": width, "height": height})
        check_play_fill(page)
        # The band shows the title once it has room, and the field never gets smaller than the space that is there.
        fits = page.evaluate("""() => {
            const hud = document.querySelector('.adv-hud'), name = document.querySelector('.adv-game');
            const field = document.querySelector('.adv-field').getBoundingClientRect();
            const room = document.querySelector('#tabs').getBoundingClientRect().top - document.querySelector('#top').getBoundingClientRect().bottom;
            return [hud.scrollWidth <= hud.clientWidth, name.offsetHeight > 0, name.textContent, Math.abs(field.width - innerWidth) < .05, field.height / room];
        }""")
        assert fits[:4] == [True, width >= 960, "숲길 청소", True], (width, height, fits)
        assert fits[4] > (.8 if height > 700 else .7 if height > 550 else .65), (width, height, fits)
    # The quit window closes and the round goes on in the wide window.
    page.set_viewport_size({"width": 1920, "height": 950})
    page.locator('[data-act="adv-quit-yes"]').tap()
    expect(page.locator('[data-act="adv-retry"]')).to_be_visible()
    page.evaluate("""() => {
        const random = Math.random;
        let rolls = 2;
        Math.random = () => rolls-- > 0 ? .1 : random();
        try {document.querySelector('[data-act=adv-retry]').click()} finally {Math.random = random}
    }""")
    stage = page.locator(".sw-stage[data-objects]")
    expect(stage).to_be_visible(timeout=15000)
    wide, high = stage.evaluate("el => [el.clientWidth, el.clientHeight]")
    objects = json.loads(stage.get_attribute("data-objects"))
    assert wide > 1200 and all(abs(x - wide / 2) <= 439 - 35 and abs(y - high / 2) <= high / 2 - 35 for _, x, y in objects), (wide, objects)
    # The ground stays behind the result, and the choice of grades gets its frame back.
    page.locator('[data-act="adv-quit"]').tap()
    page.locator('[data-act="adv-quit-yes"]').tap()
    expect(page.locator(".adv-field.ground")).to_be_visible()
    expect(page.locator(".adv-field canvas")).to_have_count(0)
    page.locator('[data-act="adv-leave"]').tap()
    expect(page.locator(".adv-grades")).to_be_visible()
    expect(page.locator(".adv-crest")).to_be_visible()
    box = page.locator("#layer .sheet").bounding_box()
    assert box["x"] > 200 and box["y"] > 60, box
    ctx.close()


def check_adventure_guides(browser, url):
    """The timer stays still under help. All three pages must stay inside the play field."""
    games = {"sweep": ("라운드 1/5", "7초"), "dance": ("라운드 1/3", "15초"),
             "cards": ("짝 0/3", "5초"), "shisen": ("짝 0/12", "50초"),
             "archery": ("점수 0/15", "15초")}
    for game, (progress, time) in games.items():
        ctx, page = open_adventure_game(browser, url, game, guide=True)
        guide = page.locator(".adv-guide-pop")
        expect(guide).to_be_visible()
        expect(page.locator(".adv-round")).to_have_text(progress)
        expect(page.locator(".adv-time span")).to_have_text(time)
        leaders = {"sweep": "20.12초", "dance": "19.86초", "cards": "6.35초", "shisen": "27.42초",
                   "archery": "45점"}
        expect(page.locator(".adv-leader bdi")).to_have_text("별밤지기")
        expect(page.locator(".adv-leader b")).to_have_text(leaders[game])
        expect(page.locator(".adv-best")).to_have_count(0)
        expect(page.locator(".adv-head")).not_to_contain_text(re.compile("기억해요|외워요|따라 해요|Round"))
        page.evaluate("document.fonts.ready")
        for width, height in ((1183, 842), (1000, 750), (960, 600), (800, 550)):
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_function(GUIDE_FITS, timeout=4000)
            check_record_position(page)
        for i in range(1, 4):
            active = guide.locator(".adv-guide-page.on")
            expect(active.locator(".adv-guide-count")).to_have_text(f"{i} / 3")
            expect(page.locator(".adv-time span")).to_have_text(time)
            active.locator(".adv-start").tap()
        expect(guide).to_have_count(0)
        expect(page.locator(".adv-time span")).not_to_have_text(time, timeout=15000)
        ctx.close()


def check_shisen_shuffle(browser, url):
    """Matched tiles must disappear after a blocked board is reshuffled."""
    for motion in ("no-preference", "reduce"):
        ctx, page = open_adventure_game(browser, url, "shisen", motion=motion)
        tiles = page.locator(".ss-tile")
        expect(page.locator(".shisen.ready")).to_be_visible()
        # Leave the two diagonals in cells 10, 11, 16, 17. The game reshuffles them.
        for a, b in [(0, 1), (2, 7), (3, 9), (4, 5), (6, 8),
                     (12, 14), (15, 18), (19, 21), (13, 23), (20, 22)]:
            tiles.nth(a).tap()
            tiles.nth(b).tap()
        progress = page.locator(".adv-round")
        expect(progress).to_have_text("짝 10/12")
        expect(page.locator(".ss-tile:visible")).to_have_count(4)
        for remaining in (1, 0):
            label = page.locator(".ss-tile:enabled").first.get_attribute("aria-label")
            pair = page.get_by_role("button", name=label, exact=True)
            pair.nth(0).tap()
            pair.nth(1).tap()
            expect(progress).to_have_text(f"짝 {12 - remaining}/12")
            expect(page.locator(".ss-tile:visible")).to_have_count(remaining * 2)
        expect(page.locator(".adv-result-ok")).to_have_text("모험 성공!")
        expect(page.locator(".adv-record")).to_have_count(0)
        expect(page.locator(".adv-best,.adv-crown,.adv-pb-cup")).to_have_count(0)
        expect(page.locator(".adv-leader b")).to_have_text("27.42초")
        assert page.evaluate("""() => Object.keys(JSON.parse(localStorage.getItem(
            'test:codex:dev:moonlight-inn-v1')).challengeRecords).length""") == 0
        ctx.close()


def check_challenge_shisen(browser, url):
    """Both hero boards have 30 pairs and room for the connection line."""
    # 10글자 닉네임이 1위일 때도 이름과 두 시간이 한 줄에 들어가야 한다.
    name = "한여름밤의달빛여관장"
    # Only a very low window still lays the five rows down to four.
    for width, height, columns in ((1183, 842, 12), (800, 550, 12), (960, 440, 15)):
        ctx, page, _ = open_ticket_page(
            browser, url, inn=3, minigameGuides={"shisen": True}, guestWorld={"bagUnlocked": True},
            innkeeper=name, challengeRecords={"shisen": {"bestCs": 2477, "lastCs": 2477}},
        )
        page.set_viewport_size({"width": width, "height": height})
        page.locator(".village-board").tap()
        page.locator('[data-act="adventure"]').tap()
        page.locator('[data-act="adv-challenge"]').tap()
        page.locator(".challenge-card[data-id=shisen]").tap()
        page.locator(".adv-go").tap()
        page.locator('[data-act="adv-play"]').tap()
        expect(page.locator(".shisen.ready")).to_be_visible()
        expect(page.locator(".adv-round")).to_have_text("짝 0/30")
        expect(page.locator(".adv-time span")).to_have_text("60초")
        expect(page.locator(".adv-leader bdi")).to_have_text(name)
        expect(page.locator(".adv-leader b")).to_have_text("24.77초")
        check_record_position(page)
        tiles = page.locator(".ss-tile")
        expect(tiles).to_have_count(60)
        assert tiles.evaluate_all("""(tiles, cols) => {
            const field = tiles[0].closest('.shisen').getBoundingClientRect();
            const boxes = tiles.map(t => t.getBoundingClientRect());
            return boxes.filter(b => b.top === boxes[0].top).length === cols &&
                new Set(tiles.map(t => t.querySelector('img').src)).size === 20 &&
                boxes.every(b => b.height >= 44 && b.left > field.left && b.right < field.right &&
                    b.top > field.top && b.bottom < field.bottom);
        }""", columns)
        ctx.close()


def archery_state(page):
    """Read the sight and the wind the way a player sees them. Positions use the target radius as 1."""
    return page.evaluate("""() => {
        const field = document.querySelector('.archery'), h = field.clientHeight, hd = field.classList.contains('hd');
        // The 3D stage looks at a target of radius .92 from 6.17 away through a 24 degree lens (archery-scene.js aimCam).
        const far = 6.17 * Math.max(1, 1.5 * h / field.clientWidth);
        const r = hd ? h / 2 / Math.tan(Math.PI / 15) / far * .92 : h * 84 / 240, middle = hd ? h / 2 - r * .033 : h * 112 / 240;
        const [x, y] = document.querySelector('.ar-sight').style.transform.match(/-?[\\d.]+/g).map(Number);
        const wind = document.querySelector('.ar-wind'), turn = parseFloat(wind.style.getPropertyValue('--turn')) * Math.PI / 180;
        return {x: (x - field.clientWidth / 2) / r, y: (y - middle) / r, turn, near: hd ? .024 : .025,
                speed: parseFloat(wind.querySelector('span').textContent), phase: field.dataset.phase};
    }""")


def aim_archery(page, x=0, y=0, *, wind=True):
    """Hold the stick with the mouse until the arrow would land at (x, y) after the wind pushes it.
    Without wind, the sight itself goes to (x, y)."""
    page.wait_for_selector(".archery[data-phase=aim]")
    box = page.locator(".ar-stick").bounding_box()
    cx, cy, reach = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, box["width"] * .3
    page.mouse.move(cx, cy)
    page.mouse.down()
    for _ in range(300):
        now = archery_state(page)
        push = now["speed"] * .1 if wind else 0
        dx = x - push * math.cos(now["turn"]) - now["x"]
        dy = y - push * math.sin(now["turn"]) - now["y"]
        far = math.hypot(dx, dy)
        if far < now["near"] or now["phase"] != "aim":
            break
        power = min(1, max(.2, far * 2.2)) / far
        page.mouse.move(cx + dx * power * reach, cy + dy * power * reach)
    page.mouse.up()
    assert far < now["near"], now


def check_archery(browser, url):
    """The stick moves the sight freely, the wind bends the arrow, and Space, the button and the timer all shoot."""
    ctx, page = open_adventure_game(browser, url, "archery")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    # The keeper draws the bow first. Shooting is locked until the target appears.
    expect(page.locator('.archery[data-phase=draw]')).to_be_visible()
    expect(page.locator(".ar-fire")).to_be_hidden()
    page.keyboard.press("Space")
    page.wait_for_selector(".archery[data-phase=aim]")
    expect(page.locator(".ar-wind span")).to_have_text(re.compile(r"^(?:[1-9]\.\d|10\.0) m/s$"))
    for width, height in ((1366, 1024), (1183, 842), (800, 550), (960, 600)):
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_timeout(120)
        assert page.evaluate("""() => {
            const box = s => document.querySelector(s).getBoundingClientRect();
            const f = box('.archery'), parts = ['.ar-wind', '.ar-fire', '.ar-stick'].map(box);
            const [wind, fire, stick] = parts, r = f.height * 84 / 240, mid = f.left + f.width / 2;
            return document.documentElement.scrollWidth <= innerWidth && fire.height >= 44 &&
                parts.every(b => b.left >= f.left && b.right <= f.right && b.top >= f.top && b.bottom <= f.bottom) &&
                fire.right < mid && fire.top > f.top + f.height / 2 && wind.bottom < fire.top &&
                wind.right < mid - r && stick.left > mid && stick.top > f.top + f.height / 2;
        }""")
    # Any direction works, and a small push is slower than a full one.
    box = page.locator(".ar-stick").bounding_box()
    cx, cy, reach = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, box["width"] * .3
    for angle in (.5, 2.2, 3.9, 5.5):
        # Start in the middle. An edge stops the sight, and leaning against a strong wind ends close to one.
        aim_archery(page, wind=False)
        moved = []
        for power in (.4, 1):
            before = archery_state(page)
            page.mouse.move(cx, cy)
            page.mouse.down()
            page.mouse.move(cx + math.cos(angle) * reach * power, cy + math.sin(angle) * reach * power)
            page.wait_for_timeout(180)
            page.mouse.up()
            page.wait_for_timeout(40)
            after = archery_state(page)
            dx, dy = after["x"] - before["x"], after["y"] - before["y"]
            assert abs(math.remainder(math.atan2(dy, dx) - angle, math.tau)) < .12, (angle, dx, dy)
            moved.append(math.hypot(dx, dy))
        assert moved[1] > moved[0] * 2, moved
        rest = archery_state(page)
        page.wait_for_timeout(120)
        assert archery_state(page) == rest, "the sight must stop when the stick is released"
    # Help freezes the timer and hides the wind and the sight. Space must not shoot behind it.
    page.locator('[data-act="adv-quit"]').tap()
    left = page.locator(".adv-timer i").evaluate("e => e.style.getPropertyValue('--t')")
    page.keyboard.press("Space")
    page.wait_for_timeout(400)
    expect(page.locator(".ar-wind")).to_be_hidden()
    assert left == page.locator(".adv-timer i").evaluate("e => e.style.getPropertyValue('--t')")
    assert archery_state(page)["phase"] == "aim"
    page.locator('[data-act="adv-quit-no"]').tap()
    # Space with the mouse, then the button while another finger still holds the stick.
    aim_archery(page)
    first = archery_state(page)
    page.keyboard.press("Space")
    expect(page.locator(".adv-round")).to_have_text("점수 10/15")
    expect(page.locator(".ar-score")).to_have_text("10점")
    page.wait_for_selector(".archery[data-phase=aim]")
    second = archery_state(page)
    assert (first["turn"], first["speed"]) != (second["turn"], second["speed"]), "the wind changes for every arrow"
    # Hit the side the wind blows to. The other side lies out of reach in a strong wind.
    aim_archery(page, math.copysign(.55, math.cos(second["turn"])))
    touch = ctx.new_cdp_session(page)
    fire = page.locator(".ar-fire").bounding_box()
    fingers = [{"x": cx, "y": cy, "id": 1}]
    touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": fingers})
    fingers.append({"x": fire["x"] + fire["width"] / 2, "y": fire["y"] + fire["height"] / 2, "id": 2})
    touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": fingers})
    expect(page.locator(".adv-round")).to_have_text("점수 15/15")
    touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    # Reaching the goal early does not end the round. All five arrows are shot.
    for shot in range(3, 6):
        expect(page.locator(".adv-pop")).to_have_count(0)
        aim_archery(page)
        page.keyboard.press("Space")
        expect(page.locator(".adv-round")).to_have_text(f"점수 {15 + (shot - 2) * 10}/15")
        expect(page.locator(".adv-step")).to_have_text(f"화살 {shot}/5")
    expect(page.locator(".adv-result-ok")).to_have_text("모험 성공!")
    assert not errors, errors
    ctx.close()

    # With no input the arrow leaves by itself when the time runs out.
    ctx, page = open_adventure_game(browser, url, "archery", grade="고급", motion="reduce")
    page.wait_for_selector(".archery[data-phase=aim]")
    expect(page.locator(".adv-round")).to_have_text("점수 0/35")
    page.wait_for_selector(".archery[data-phase=show]", timeout=14000)
    ctx.close()


class SoftGpu:
    """Lets software WebGL draw the 3D archery stage in few pixels, so that checks and captures run without a graphics card.
    Set window.__dpr and resize the window for a sharp frame."""
    def __init__(self, browser):
        self.browser = browser

    def new_context(self, **options):
        ctx = self.browser.new_context(**options)
        ctx.add_init_script("""
            const get = HTMLCanvasElement.prototype.getContext, read = WebGL2RenderingContext.prototype.getParameter;
            HTMLCanvasElement.prototype.getContext = function (type, options) {
                if (options) delete options.failIfMajorPerformanceCaveat;
                return get.call(this, type, options);
            };
            WebGL2RenderingContext.prototype.getParameter = function (name) {
                return name === 0x9246 ? 'GPU' : read.call(this, name);
            };
            window.__dpr = .16;
            Object.defineProperty(window, 'devicePixelRatio', {get: () => window.__dpr});""")
        # Software drawing is slow. Keep the 3D stage anyway instead of switching to the pixel stage.
        guard = "if(slow>36){"
        def serve(route):
            html = (Path(__file__).resolve().parents[1] / "dev/index.html").read_text(encoding="utf-8")
            assert html.count(guard) == 1, "the slow frame guard in playArchery changed"
            route.fulfill(body=html.replace(guard, "if(false){"), content_type="text/html; charset=utf-8")
        ctx.route("**/dev/?*", serve)
        return ctx


def check_archery_scene(browser, url):
    """The 3D forest opens where WebGL works, follows the same rules, and hands over to the pixel stage when it breaks."""
    ctx, page = open_adventure_game(SoftGpu(browser), url, "archery")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.wait_for_selector(".archery.hd.ready[data-phase=draw]", timeout=20000)
    expect(page.locator(".ar-scene")).to_be_hidden()
    expect(page.locator(".ar-view")).to_have_count(1)
    # The five-second draw must not jump ahead or shoot on touch or Space.
    page.wait_for_timeout(1200)
    page.locator(".archery").tap(position={"x": 400, "y": 120})
    page.keyboard.press("Space")
    page.wait_for_timeout(1350)
    expect(page.locator(".archery")).to_have_attribute("data-phase", "draw")
    page.wait_for_selector(".archery[data-phase=aim]", timeout=20000)
    expect(page.locator(".adv-step")).to_have_text("화살 1/5")
    # The sight follows the stick on the projected target.
    centre = """() => {const b = document.querySelector('.ar-sight').getBoundingClientRect(), f = document.querySelector('.archery').getBoundingClientRect();
        return [b.left + b.width / 2 - f.left, b.top + b.height / 2 - f.top, f.width, f.height]}"""
    before = page.evaluate(centre)
    box = page.locator(".ar-stick").bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + (-1 if before[0] > before[2] / 2 else 1) * box["width"] * .3, y)
    page.wait_for_timeout(500)
    page.mouse.up()
    page.wait_for_timeout(300)
    after = page.evaluate(centre)
    assert abs(after[0] - before[0]) > 8 and 0 < after[0] < after[2] and 0 < after[1] < after[3], (before, after)
    aim_archery(page)
    page.keyboard.press("Space")
    page.wait_for_selector(".archery[data-phase=show]", timeout=20000)
    expect(page.locator(".ar-score")).to_have_text("10점")
    expect(page.locator(".archery.hd .ar-view")).to_be_visible()
    # Losing the graphics context must not lose the round: the next arrow continues on the pixel stage.
    score = page.locator(".adv-round").text_content()
    page.locator(".ar-view").evaluate("e => e.dispatchEvent(new Event('webglcontextlost'))")
    page.wait_for_selector(".archery[data-phase=aim]:not(.hd)", timeout=20000)
    expect(page.locator(".ar-scene")).to_be_visible()
    expect(page.locator(".ar-view")).to_have_count(0)
    expect(page.locator(".adv-round")).to_have_text(score)
    aim_archery(page)
    page.keyboard.press("Space")
    expect(page.locator(".ar-score")).to_have_text("10점")
    assert not errors, errors
    ctx.close()


def play_bowls(page, picks, wait=0):
    """Drive a paused clock. Each pick is right, wrong or timeout, made wait ms after the bowls stop."""
    for pick in picks:
        for _ in range(200):
            if page.locator(".adv-field.bowls").get_attribute("data-phase") == "pick":
                break
            page.clock.run_for(100)
        else:
            raise AssertionError("bowls never stopped")
        if pick == "timeout":
            page.clock.run_for(10000)
            continue
        page.clock.run_for(wait)
        page.evaluate("""right => {
            const home = document.querySelector('.bw-guest').style.transform;
            [...document.querySelectorAll('.bw-bowl')].find(el => (el.style.transform === home) === right)
                .dispatchEvent(new PointerEvent('pointerdown', {bubbles: true, cancelable: true}));
        }""", pick == "right")


# 공개판 1.10부터 도박꾼이 오지 않아 아래 세 검사는 돌리지 않는다. 컵 찾기는 tools/ui_casino.py가 본다.
def check_gambler(browser, url):
    """Every ending of a bet, including leaving at an awkward moment, pays exactly what the rules say."""
    key = "test:codex:moonlight-inn-v1"
    saved = lambda page: page.evaluate("k => { const s = JSON.parse(localStorage.getItem(k)); return [s.gold, s.gambler.run]; }", key)
    act = lambda page, name: page.locator(f'#layer [data-act="{name}"]').tap()
    for case, picks, gold in (("lose", ["wrong"], 8500), ("timeout", ["timeout"], 8500), ("take", ["right"], 9500),
                              ("sweep", ["right"] * 3, 12500), ("greed", ["right", "wrong"], 8500), ("quit", [], 8500),
                              ("reload in play", [], 9000), ("reload after a miss", ["wrong"], 8500),
                              ("reload with a pot", ["right"], 9500), ("leave the guide", [], 9000)):
        ctx, page, start = open_gambler(browser, url, guide=case == "leave the guide")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        act(page, "gambler-start")
        expect(page.locator(".adv-field.bowls.ready")).to_have_count(1)
        assert saved(page)[0] == 8500, case
        expect(page.locator("#layer .inn-close")).to_be_hidden()  # only the give-up button leaves a game
        if case == "leave the guide":
            expect(page.locator("#layer .adv-guide")).to_be_visible()
        else:
            page.clock.pause_at(start + timedelta(seconds=1))
            page.clock.run_for(400)
        for n, pick in enumerate(picks):
            play_bowls(page, [pick])
            if case.startswith("reload after"):
                break
            page.clock.run_for(2500)
            if n + 1 < len(picks):
                act(page, "gambler-next")
                expect(page.locator(".adv-field.bowls.ready")).to_have_count(1)
        if case == "take":
            act(page, "gambler-take")
        elif case in ("quit", "leave the guide"):
            act(page, "adv-quit")
            act(page, "adv-quit-yes")
            page.clock.run_for(2500)
        elif case.startswith("reload"):
            page.clock.resume()
            page.reload()
            expect(page.locator("#loading")).to_be_hidden(timeout=30000)
        assert saved(page) == [gold, None], (case, saved(page))
        if case in ("lose", "timeout", "sweep", "greed", "quit"):
            act(page, "gambler-home")
        if case.startswith("reload"):
            page.locator(".gambler-actor:enabled").tap()
        # One bet per visit, except when the first round never began.
        go = page.locator(".gm .gm-go")
        if case == "leave the guide":
            expect(go).to_be_enabled()
        else:
            expect(go).to_be_disabled()
            expect(go).to_have_text("다음 방문에 또 만나요")
        assert not errors, (case, errors)
        ctx.close()


def check_gambler_motion(browser, url, shots=None):
    """He walks in from the left, turns to the front, waves his cards now and then, and turns back to leave."""
    ctx, page, start = open_ticket_page(browser, url, public=True, inn=8, gold=9000, hotSpringLevel=3, saunaLevel=1, restaurantBuilt=True,
                                        restaurantLevel=2, yardGuide="read", guestWorld={"bagUnlocked": True})
    page.set_viewport_size({"width": 1180, "height": 820})
    page.locator(".gambler-actor:enabled").wait_for()
    page.emulate_media(reduced_motion="no-preference")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    first = page.evaluate("JSON.parse(localStorage.getItem('test:codex:moonlight-inn-v1')).gambler.firstVisitAt")
    visit = first + 3 * 3600000

    # Dates stay fixed while timers run, so each sample shows one exact moment of the visit.
    def moment(ms):
        page.clock.set_fixed_time((visit + ms) / 1000)
        page.clock.run_for(1100)
        page.wait_for_timeout(80)

    moment(-500)
    expect(page.locator(".gambler-actor")).to_be_hidden()
    # A walk lasts whole steps plus half a step.
    walk = 1200
    moment(walk + 10)
    while page.locator(".gambler-actor").is_disabled():
        walk += 800
        assert walk < 20000
        moment(walk + 10)

    def at(ms, name):
        moment(ms)
        got = page.evaluate("""() => {
            const a = document.querySelector('.gambler-actor'), s = a.firstElementChild, r = a.getBoundingClientRect();
            return {hidden: a.hidden, sheet: (s.dataset.sheet || '').split('/').pop().split('.')[0], x: r.left, open: !a.disabled,
                eyes: getComputedStyle(s, '::after').animationName, pose: getComputedStyle(s).backgroundPosition, invite: a.hasAttribute('data-invite')};
        }""")
        if shots:
            page.screenshot(path=f"{shots}-{name}.png")
        return got
    steps = [at(walk * .3, "walk"), at(walk * .6, "walk2")]
    turn = [at(walk - 330, "turn"), at(walk - 100, "turn2")]
    rest = at(walk + 500, "idle")
    wave = [at(walk + 12960 + 300, "invite"), at(walk + 12960 + 800, "invite2")]
    again = at(walk + 12960 + 1600 + 400, "idle2")
    assert [s["sheet"] for s in steps + turn] == ["side-right"] * 2 + ["arrive-right"] * 2, (steps, turn)
    assert steps[0]["x"] < steps[1]["x"] < turn[0]["x"] == turn[1]["x"] == rest["x"] and not steps[0]["open"]
    assert all(s["sheet"] == "idle" and s["open"] and s["eyes"] == "bath-blink" and not s["invite"] for s in (rest, again)), (rest, again)
    assert all(s["sheet"] == "invite" and s["open"] and s["eyes"] == "none" for s in wave) and wave[0]["pose"] != wave[1]["pose"], wave
    stay = 30 * 60000
    away = [at(stay + 200, "leave"), at(stay + walk * .4, "away"), at(stay + walk * .7, "away2")]
    assert [s["sheet"] for s in away] == ["depart-left", "side-left", "side-left"], away
    assert rest["x"] == away[0]["x"] > away[1]["x"] > away[2]["x"] and not any(s["open"] for s in away), away
    assert at(stay + walk + 1500, "gone")["hidden"]
    assert not errors, errors
    ctx.close()


def check_gambler_window(browser, url):
    """He stands left of the restaurant, leans over his window, and leaves on time."""
    ctx, page, start = open_gambler(browser, url, gold=499)
    expect(page.locator(".gm .gm-go")).to_be_disabled()
    expect(page.locator(".gm .gm-go")).to_have_text("골드가 모자라요")
    expect(page.locator(".gm-slot")).to_have_count(1)
    expect(page.locator(".gm-slot")).to_have_text("컵 찾기")
    assert page.locator(".gm-slot img").evaluate("i => i.decode().then(() => i.naturalWidth > 0 && i.src.includes('minigames/bowls/guide'))")
    expect(page.locator(".gm-slot[aria-checked=true]")).to_have_attribute("data-id", "bowls")
    expect(page.locator(".gm-back, .gm [data-act*=back]")).to_have_count(0)
    line = page.locator(".gm-bubble p").inner_text()
    page.locator(".gm-bubble").tap()
    expect(page.locator(".gm-bubble p")).not_to_have_text(line)
    for width, height in ((1366, 1024), (1180, 820), (1280, 720), (1024, 600), (960, 540), (1920, 1080)):
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_timeout(150)
        bad = page.evaluate("""() => {
            const box = q => document.querySelector(q).getBoundingClientRect(), bad = [];
            const top = box('#top').bottom, tabs = box('#tabs').top, frame = box('.adv-body');
            const lean = box('.gm-lean>img'), bubble = box('.gm-bubble'), text = box('.gm-bubble p');
            if (lean.top < top - 1) bad.push('head under the top bar ' + lean.top + ' ' + top);
            if (box('#layer .adv').bottom > tabs + 1) bad.push('window over the tabs');
            if (bubble.top < top - 1 || bubble.right > innerWidth || text.height > bubble.height || text.width > bubble.width) bad.push('bubble');
            if (lean.right - lean.width * .12 > bubble.left + 1 && lean.width > bubble.left - lean.left + 40) bad.push('bubble over the gambler');
            const body = document.querySelector('.adv-body');
            if (body.scrollHeight > body.clientHeight + 1) bad.push('scroll ' + body.scrollHeight + '/' + body.clientHeight);
            for (const b of document.querySelectorAll('.gm button')) {
                const r = b.getBoundingClientRect();
                // The check mark hangs over the slot's corner on purpose.
                if (r.width < 43.5 || r.height < 43.5 || r.bottom > frame.bottom + 1 || r.top < frame.top - 1 || (!b.matches('.gm-slot') && b.scrollWidth > b.clientWidth + 1)) bad.push(b.className + JSON.stringify(r));
            }
            const hit = (a, b) => a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1;
            const parts = [...document.querySelectorAll('#layer .inn-close,.gm-bubble,.gm>.gm-info,.gm .gm-slot,.gm .gm-go,.gm .gm-stake')].map(e => e.getBoundingClientRect());
            parts.forEach((a, i) => parts.slice(i + 1).forEach(b => { if (hit(a, b)) bad.push('overlap'); }));
            // Placed as in the delivered 1600x1080 layout: the slot and start centred, hands over the frame.
            const adv = box('#layer .adv'), slots = [...document.querySelectorAll('.gm-slot')].map(e => e.getBoundingClientRect()), go = box('.gm-go');
            const mid = r => (r.left + r.right) / 2, near = (a, b) => Math.abs(a - b) < 1.5;
            if (slots.length !== 1 || !near(mid(slots[0]), mid(adv)) || !near(mid(go), mid(adv))) bad.push('layout');
            if (!near(adv.width / adv.height, 1376 / 694) && Math.abs(adv.width / adv.height - 1376 / 694) > .01) bad.push('stretched window');
            if (lean.top >= adv.top || lean.bottom <= adv.top) bad.push('leaning');
            const fee = document.querySelector('.gm-stake b');
            if (fee.getClientRects().length !== 1 || fee.offsetHeight > parseFloat(getComputedStyle(fee).fontSize) * 1.3 || fee.getBoundingClientRect().right > box('.gm-stake').right) bad.push('fee');
            const yard = box('.yard-arrow');
            if (['#gambler-leaves', '#keeper-hud'].some(q => hit(yard, box(q)))) bad.push('yard arrow');
            const him = box('.gambler-actor'), food = box('.restaurant'), sign = box('#gambler-leaves');
            const man = box('.gambler-actor .guest-sprite');
            if (man.left < 50 || food.left - man.right < 15 || food.left - sign.right < 15 || sign.left < 30) bad.push('place');
            // His sign is the same single line as the merchant's.
            const leaves = document.querySelector('#gambler-leaves span');
            if (sign.width < 107 || leaves.getBoundingClientRect().height > 24) bad.push('sign');
            return bad;
        }""")
        assert not bad, (width, height, bad)
        page.locator('#layer [data-act="gambler-rules"]').tap()
        page.wait_for_timeout(100)
        assert page.locator(".adv-body").evaluate("b => { const p = b.querySelector('.adv-pop').getBoundingClientRect(), r = b.getBoundingClientRect(); return p.top >= r.top - 1 && p.bottom <= r.bottom + 1; }"), (width, height)
        page.locator('#layer [data-act="gambler-rules-close"]').tap()
    # The window closes when his half hour ends; he returns three hours after he first came.
    page.clock.set_fixed_time(start + timedelta(minutes=31))
    expect(page.locator("#layer")).to_be_hidden(timeout=5000)
    expect(page.locator(".gambler-actor")).to_be_hidden()
    timer = page.locator("#gambler-return")
    expect(timer).to_be_visible()
    page.clock.set_fixed_time(start + timedelta(minutes=70))
    expect(page.locator("#merchant-return")).to_be_visible(timeout=5000)
    page.wait_for_timeout(1200)
    assert page.evaluate("""() => {
        const [a, b, c] = ['#gambler-return', '#merchant-return', '#event-dock'].map(q => document.querySelector(q).getBoundingClientRect());
        return a.right <= b.left && c.top >= Math.max(a.bottom, b.bottom);
    }""")
    page.clock.set_fixed_time(start + timedelta(minutes=181))
    expect(page.locator(".gambler-actor:enabled")).to_be_visible(timeout=5000)
    expect(timer).to_be_hidden()
    ctx.close()
    ctx, page, _ = open_ticket_page(browser, url, inn=7, yardGuide="read", restaurantBuilt=True, guestWorld={"bagUnlocked": True})
    page.wait_for_timeout(1200)
    expect(page.locator(".gambler-actor")).to_be_hidden()
    ctx.close()


def check_challenge_archery(browser, url):
    """The best score leads. Time only breaks ties and is never shown. The preview leader has 45 points."""
    storage = "test:codex:dev:moonlight-inn-v1"
    for previous, shots, result in ((None, (10, 10, 10, 10, 10), "winner"),
                                    (91234, (10, 8, 8, 8, 8), "personal"),
                                    (89999, (8, 8, 8, 8, 10), "same score")):
        saved = {} if previous is None else {"archery": {"bestCs": previous, "lastCs": previous}}
        before = {None: "—", 91234: "41점", 89999: "42점"}[previous]
        ctx, page, _ = open_ticket_page(browser, url, inn=3, minigameGuides={"archery": True},
                                        guestWorld={"bagUnlocked": True}, challengeRecords=saved)
        page.locator(".village-board").tap()
        page.locator('[data-act="adventure"]').tap()
        page.locator('[data-act="adv-challenge"]').tap()
        for width, height in ((1183, 842), (800, 550)):
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_timeout(100)
            assert page.locator(".challenge-games").evaluate("""box => {
                const body = document.querySelector('.adv-body'), go = document.querySelector('.adv-go').getBoundingClientRect();
                const cards = [...box.children], tops = new Set(cards.map(c => c.getBoundingClientRect().top));
                return tops.size === 1 && body.scrollHeight <= body.clientHeight && go.bottom <= body.getBoundingClientRect().bottom &&
                    cards.every(c => c.scrollWidth <= c.clientWidth && c.querySelector('b').getClientRects().length === 1);
            }""")
        card = page.locator(".challenge-card[data-id=archery]")
        expect(card.locator("strong")).to_have_text(before)
        card.tap()
        page.locator(".adv-go").tap()
        page.locator('[data-act="adv-play"]').tap()
        expect(page.locator(".adv-leader b")).to_have_text("45점")
        expect(page.locator(".adv-best b")).to_have_text(before)
        total = 0
        for points in shots:
            aim_archery(page, (10 - points) / 10 + (.05 if points < 10 else 0))
            page.keyboard.press("Space")
            total += points
            expect(page.locator(".adv-round")).to_have_text(f"점수 {total}/40")
        title = {"winner": "랭킹 1위 달성!", "personal": "최고기록 달성!", "same score": "챌린지 성공!"}[result]
        expect(page.locator(".adv-result-ok")).to_have_text(title)
        pop = page.locator(".adv-pop")
        expect(pop).to_contain_text(f"{total}점")
        expect(pop).not_to_contain_text(re.compile(r"\d초|시간|첫 기록"))
        expect(page.locator(".adv-best b")).to_have_text(f"{total}점")
        expect(page.locator(".adv-leader b")).to_have_text("50점" if result == "winner" else "45점")
        if result == "personal":
            expect(page.locator(".adv-previous")).to_have_text("이전 기록 41점")
        if result == "same score":
            expect(page.locator(".adv-record")).to_have_text("점수42점내 최고 기록42점")
        best = page.evaluate("key => JSON.parse(localStorage.getItem(key)).challengeRecords.archery.bestCs", storage)
        assert (50 - total) * 10000 + 1000 < best < (50 - total) * 10000 + 9999, best
        assert previous is None or best < previous
        ctx.close()


def check_select_margins(browser, url):
    """The grade and hero challenge windows hug their content: even gaps above and below, and no scrolling."""
    ctx, page, _ = open_ticket_page(browser, url, inn=3, minigameGuides={"cards": True}, guestWorld={"bagUnlocked": True})
    page.locator(".village-board").tap()
    page.locator('[data-act="adventure"]').tap()
    for name in ("grade", "challenge"):
        if name == "challenge":
            page.locator('[data-act="adv-challenge"]').tap()
        for width, height in ((1366, 1024), (1180, 820), (1280, 720), (1024, 600), (960, 540), (1920, 1080)):
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_timeout(150)
            top, bottom, scroll = page.evaluate("""() => {
                const b = document.querySelector('.adv-body'), r = b.getBoundingClientRect();
                const kids = [...b.querySelector('.adv-select').children].map(e => e.getBoundingClientRect());
                return [Math.min(...kids.map(k => k.top)) - r.top, r.bottom - Math.max(...kids.map(k => k.bottom)), b.scrollHeight - b.clientHeight];
            }""")
            assert abs(top - bottom) <= 2 and 5 <= top <= 60 and scroll <= 0, (name, width, height, top, bottom, scroll)
    ctx.close()


class KartGpu(SoftGpu):
    """Also exposes the running race as window.kart."""
    def new_context(self, **options):
        ctx = super().new_context(**options)
        ctx.add_init_script("""
            let make;
            Object.defineProperty(window, 'createKartGame', {set(f) {make = f;}, get() {return make && (o => window.kart = make(o));}});""")
        return ctx


# Moves the race on without drawing. The driver uses drifts and boosters.
KART_AHEAD = """left => {
    const race = kart.state.race, track = Race.buildTrack(), driver = Race.newPilot(1);
    kart.robot(1);
    while (race.kart.prog < track.length * 2 - left) {
        const input = Race.pilot(track, race.kart, driver);
        if (race.time < 0) input.gasTap = race.time > -.1;
        Race.stepRace(race, input, 1 / 120);
        race.kart.events = race.kart.events.filter(name => name === 'lap');
    }
}"""


def check_ipad_kart_banner(browser, url):
    """Clear the iPad status blur once, including when the road fills the whole screen."""
    class IPadKart(KartGpu):
        def new_context(self, **options):
            ctx = super().new_context(**options)
            ctx.add_init_script("""
                Object.defineProperty(navigator, 'platform', {value: 'MacIntel'});
                Object.defineProperty(navigator, 'maxTouchPoints', {value: 5});""")
            return ctx

    ctx, page = open_adventure_game(IPadKart(browser), url, "kart", guide=True)
    try:
        page.set_viewport_size({"width": 1280, "height": 960})
        page.wait_for_function("""() => {
            const top = s => document.querySelector(s).getBoundingClientRect().top;
            return top('.kart') >= 56 && Math.abs(top('.adv-head') - top('.kart')) < 1;
        }""")
        page.add_style_tag(content="#layer { --play-top: 0px; --play-bottom: 0px }")
        session = ctx.new_cdp_session(page)
        for width, height, inset in ((1280, 960, 0), (1366, 1024, 32)):
            session.send("Emulation.setSafeAreaInsetsOverride", {"insets": {"top": inset}})
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_function("""gap => {
                const top = s => document.querySelector(s).getBoundingClientRect().top;
                return top('.kart') === 0 && Math.abs(top('.adv-head') - gap) < 1
                    && top('.adv-help') >= gap && top('.adv-giveup') >= gap;
            }""", arg=max(28, inset) + 28)
            check_record_position(page)
    finally:
        ctx.close()


def check_kart_guide(browser, url):
    """The kart has one guide for the pad and one for the keyboard. The player picks one and the game remembers it."""
    ctx, page = open_adventure_game(KartGpu(browser), url, "kart", guide=True)
    guide, ways = page.locator(".adv-guide-pop"), page.locator(".adv-guide-ways button")
    expect(guide).to_be_visible()
    expect(page.locator(".adv-round")).to_have_text("바퀴 1/2")
    expect(page.locator(".adv-time span")).to_have_text("100초")
    expect(page.locator(".adv-leader b")).to_have_text("47.90초")
    expect(ways).to_have_text(["패드", "컴퓨터"])
    # A tablet starts with the pad.
    expect(ways.nth(0)).to_have_attribute("aria-pressed", "true")
    page.evaluate("document.fonts.ready")
    # Give 3D initialization its own budget before timing layout after a resize.
    page.wait_for_function("() => window.kart?.state.mode === 'film'", timeout=30000)
    active = guide.locator(".adv-guide-page.on")
    for turn, way in enumerate(("pad", "key")):
        ways.nth(turn).tap()
        expect(ways.nth(turn)).to_have_attribute("aria-pressed", "true")
        expect(ways.nth(1 - turn)).to_have_attribute("aria-pressed", "false")
        for width, height in ((1183, 842), (1000, 750), (960, 600)):
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_function(GUIDE_FITS, timeout=4000)
            check_record_position(page)
        for i in range(1, 3):
            expect(active).to_have_count(1)
            expect(active.locator(".adv-guide-count")).to_have_text(f"{i} / 2")
            expect(active.locator("img")).to_have_attribute("src", re.compile(rf"/guide-{way}-{i}\.webp"))
            if i < 2:
                active.locator(".adv-start").tap()
        # The other way opens at the same page.
        ways.nth(1 - turn).tap()
        expect(active.locator(".adv-guide-count")).to_have_text("2 / 2")
        ways.nth(turn).tap()
        active.locator(".adv-back").tap()
    page.wait_for_function("() => window.kart?.state.mode === 'film'", timeout=30000)
    state = "() => [kart.state.paused, kart.state.touch, kart.state.film]"
    assert page.evaluate(state) == [True, False, 0], "the race waits behind the guide and follows the chosen way"
    for _ in range(2):
        active.locator(".adv-start").tap()
    expect(guide).to_have_count(0)
    page.wait_for_function("() => kart.state.film > 0", timeout=15000)
    # Switching to touch brings the pad back without cutting the film short.
    page.locator(".adv-field").tap()
    page.mouse.click(400, 300)
    for key in ("Enter", "ArrowUp", "Space"):
        page.keyboard.press(key)
    assert page.evaluate("() => [kart.state.mode, kart.state.touch]") == ["film", True]
    page.wait_for_function("() => kart.state.mode === 'race'", timeout=60000)
    assert page.evaluate("() => kart.state.film >= kart.state.view.filmLength")
    page.locator(".adv-help").tap()
    expect(ways.nth(1)).to_have_attribute("aria-pressed", "true")
    ways.nth(0).tap()
    page.reload()
    assert page.evaluate("localStorage.getItem('test:codex:dev:moonlight-inn-v1:guide-way')") == "pad"
    ctx.close()


def check_kart_keys(browser, url):
    """The driving keys are picked in the settings, stay on this device, and both the race and the guide follow them."""
    ctx, page, _ = open_ticket_page(KartGpu(browser), url, inn=3, guestWorld={"bagUnlocked": True},
                                    keeper={"lv": 40, "hp": 80, "expScale": 2})
    saved = "test:codex:dev:moonlight-inn-v1:kart-keys"
    key = lambda name: page.locator(f'.kart-key-list [data-id="{name}"]')
    reset, waiting = page.locator('[data-act="kart-keys-reset"]'), page.locator('.kart-key-list [aria-pressed="true"]')

    def open_keys():
        page.locator('#top [data-act="settings"]').tap()
        open_settings_page(page, "kart")

    def pick(name, code):
        key(name).tap()
        expect(waiting).to_have_count(1)
        page.keyboard.press(code)

    open_keys()
    expect(key("drift").locator("kbd")).to_have_text(["Shift", "Z"])
    expect(reset).to_be_disabled()
    # Escape, another place or the same button stops waiting. The window stays open and nothing changes.
    for stop in (lambda: page.keyboard.press("Escape"), lambda: page.locator("#settings-title").click(), lambda: key("gas").tap()):
        key("gas").tap()
        expect(key("gas")).to_have_text("키를 누르세요")
        stop()
        expect(waiting).to_have_count(0)
        expect(page.locator("#settings-title")).to_be_visible()
    # A key the browser needs is refused and the button keeps waiting. Reset works with a single tap meanwhile.
    pick("rescue", "q")
    pick("gas", "F8")
    expect(waiting).to_have_count(1)
    reset.tap()
    expect(waiting).to_have_count(0)
    expect(key("rescue")).to_have_text("R")
    # Ctrl+W closes the window, so W takes Ctrl away. Space and Enter must not press the button again.
    pick("gas", "w")
    expect(page.locator("#toast")).to_contain_text("Ctrl은 뺐어요")
    expect(key("boost").locator("kbd")).to_have_text(["Space"])
    for name, code in (("left", "a"), ("right", "d"), ("drift", "Space"), ("boost", "Enter"), ("rescue", "Backspace")):
        pick(name, code)
        expect(waiting).to_have_count(0)
    for width, height in ((1280, 800), (1000, 750), (844, 390)):
        page.set_viewport_size({"width": width, "height": height})
        assert page.evaluate("""() => {
            const body = document.querySelector('.settings-body'), keys = [...document.querySelectorAll('.kart-key-list button')];
            return body.scrollWidth <= body.clientWidth && keys.every(b => b.scrollWidth <= b.clientWidth && b.getBoundingClientRect().height >= 43.5);
        }"""), (width, height)
    page.set_viewport_size({"width": 1000, "height": 750})
    page.evaluate("localStorage.setItem('test:codex:dev:moonlight-inn-v1:guide-way', 'key')")
    page.reload()
    open_keys()
    expect(page.locator(".kart-key-list kbd")).to_have_text(["W", "→", "A", "D", "Space", "Enter", "Backspace"])
    page.locator("#layer .inn-close").first.tap()

    def race():
        page.locator(".village-board").tap()
        page.locator('[data-act="adventure"]').tap()
        page.locator('.adv-grade[data-grade="일반"]').tap()
        page.locator(".adv-go").tap()
        page.evaluate("""() => {
            const random = Math.random;
            let rolls = 2;
            Math.random = () => rolls-- > 0 ? .95 : random();
            try {document.querySelector('[data-act=adv-play]').click()} finally {Math.random = random}
        }""")

    race()
    expect(page.locator(".adv-guide-page.on kbd")).to_have_text(["W", "→", "A", "D", "Space", "Enter", "W", "Backspace"])
    page.wait_for_function("() => window.kart?.state.mode === 'race'", timeout=30000)
    for _ in range(2):
        page.locator(".adv-guide-page.on .adv-start").tap()
    page.wait_for_function("() => kart.state.race.time > .2", timeout=20000)
    # The old keys do nothing. Only the new ones drive.
    page.keyboard.down("ArrowUp")
    page.wait_for_timeout(500)
    assert page.evaluate("() => kart.state.race.kart.v") == 0
    page.keyboard.up("ArrowUp")
    page.keyboard.down("w")
    page.wait_for_function("() => kart.state.race.kart.v > 15", timeout=15000)
    page.keyboard.down("d")
    page.wait_for_function("() => kart.state.race.kart.steer < 0", timeout=5000)
    page.keyboard.down("Space")
    page.wait_for_function("() => kart.state.race.kart.drifting", timeout=8000)
    page.keyboard.up("Space")
    page.keyboard.up("d")
    page.evaluate("() => {kart.state.race.kart.slots = 1;}")
    page.keyboard.press("Enter")
    page.wait_for_function("() => kart.state.race.kart.boost > 0", timeout=5000)
    page.keyboard.up("w")
    # The longest names still fit the guide.
    page.evaluate("""key => localStorage.setItem(key, JSON.stringify({gas: ['ControlRight'], brake: ['ArrowDown'], left: ['NumpadEnter'],
        right: ['ShiftRight'], drift: ['ShiftLeft'], boost: ['ControlLeft'], rescue: ['Backspace']}))""", saved)
    page.reload()
    page.evaluate("key => {if (!localStorage.getItem(key).includes('NumpadEnter')) throw new Error('keys were rewritten');}", saved)
    race()
    page.locator(".adv-help").tap()
    for width, height in ((1183, 842), (1000, 750), (960, 600)):
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_function(GUIDE_FITS, timeout=4000)
        assert page.evaluate("""() => {
            const pop = document.querySelector('.adv-guide-pop').getBoundingClientRect();
            return [...document.querySelectorAll('.adv-guide-page.on .adv-guide-keys :is(kbd,p)')].every(e => {
                const r = e.getBoundingClientRect();
                return r.left >= pop.left && r.right <= pop.right;
            });
        }"""), (width, height)
    ctx.close()


def check_settings_pages(browser, url):
    """One page shows at a time, the window keeps its size, and every button stays large enough and readable."""
    ctx, page, _ = open_ticket_page(browser, url, inn=3, guestWorld={"bagUnlocked": True}, keeper={"lv": 40, "hp": 80, "expScale": 2})
    page.locator('#top [data-act="settings"]').tap()
    tabs, pages = page.locator(".settings-tabs [role=tab]"), page.locator(".settings-body [role=tabpanel]:visible")
    expect(tabs).to_have_text(["소리와 화면", "카트 조작", "저장과 백업", "개발판 도구"])
    expect(pages).to_have_count(1)
    expect(page.locator("#music-volume")).to_be_visible()
    for width, height in ((1280, 800), (1180, 820), (1024, 600), (960, 600)):
        page.set_viewport_size({"width": width, "height": height})
        sizes = set()
        for name in ("look", "kart", "save", "dev"):
            page.locator(f"#settings-tab-{name}").tap()
            expect(pages).to_have_count(1)
            expect(page.locator(f"#settings-tab-{name}")).to_have_attribute("aria-selected", "true")
            sizes.add(tuple(page.evaluate("""() => {
                const view = document.querySelector('.settings-view'), body = view.querySelector('.settings-body'), sheet = view.closest('.sheet');
                const shown = [...view.querySelectorAll('button')].filter(b => b.offsetParent);
                if (body.scrollWidth > body.clientWidth || body.scrollTop) throw new Error('the page does not start at its top or spills over');
                for (const b of shown) if (b.getBoundingClientRect().height < 43.5 || b.scrollWidth > b.clientWidth + 1) throw new Error(b.textContent);
                return [sheet.offsetWidth, sheet.offsetHeight];
            }""")))
        assert len(sizes) == 1, sizes
        # The pages people use most need no scrolling on a tablet.
        for name in ("look", "kart"):
            page.locator(f"#settings-tab-{name}").tap()
            assert page.locator(".settings-body").evaluate("e => e.scrollHeight <= e.clientHeight + 1"), (name, width, height)
    # The last page opens again until the game is reloaded.
    page.locator("#settings-tab-save").tap()
    page.locator("#layer .inn-close").first.tap()
    page.locator('#top [data-act="settings"]').tap()
    expect(page.locator(".backup-codes")).to_be_visible()
    ctx.close()


def check_kart_pads(browser, url):
    """The pad buttons are dragged and resized in the settings. The race puts them exactly where the editor showed them."""
    ctx, page, _ = open_ticket_page(KartGpu(browser), url, inn=3, guestWorld={"bagUnlocked": True},
                                    keeper={"lv": 40, "hp": 80, "expScale": 2}, minigameGuides={"kart": True})
    saved = "test:codex:dev:moonlight-inn-v1:kart-pads"
    page.emulate_media(reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    stored = lambda: json.loads(page.evaluate("key => localStorage.getItem(key)", saved) or "null")
    act = lambda name: page.locator(f'[data-pad="{name}"]')
    names = ("wheel", "drift", "boost", "quick", "back")
    # Where each button sits, in hundredths of the shorter side of the field.
    SPOTS = """([scope, names]) => {
        const field = document.querySelector(scope + ' .adv-field.kart').getBoundingClientRect(), unit = Math.min(field.height, field.width / 2) / 100;
        return Object.fromEntries(names.map(name => {
            const r = document.querySelector(scope + ' .kt-pads .kt-' + name).getBoundingClientRect();
            return [name, [(r.left - field.left) / unit, (field.bottom - r.bottom) / unit, r.width / unit, r.height / unit]];
        }));
    }"""
    spots = lambda scope: page.evaluate(SPOTS, [scope, names])
    near = lambda a, b, slack=.6: all(abs(x - y) <= slack for name in names for x, y in zip(a[name], b[name]))

    def open_pads():
        page.locator('#top [data-act="settings"]').tap()
        open_settings_page(page, "kart")
        # A tablet lists its own controls first.
        expect(page.locator("#settings-kart h3")).to_have_text(["패드", "키보드"])
        page.locator('[data-act="kart-pads"]').tap()
        expect(page.locator("#kart-pads .kt-drift")).to_be_visible(timeout=30000)

    def drag(name, dx, dy):
        box = page.locator(f"#kart-pads .kt-pads .kt-{name}").bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + dx / 2, y + dy / 2)
        page.mouse.move(x + dx, y + dy)
        page.mouse.up()

    def race():
        page.locator(".village-board").tap()
        page.locator('[data-act="adventure"]').tap()
        page.locator('.adv-grade[data-grade="일반"]').tap()
        page.locator(".adv-go").tap()
        page.evaluate("""() => {
            const random = Math.random;
            let rolls = 2;
            Math.random = () => rolls-- > 0 ? .95 : random();
            try {document.querySelector('[data-act=adv-play]').click()} finally {Math.random = random}
        }""")
        page.wait_for_function("() => window.kart?.state.mode === 'race' && kart.state.race.time > .8", timeout=60000)

    def leave_race():
        page.locator('[data-act="adv-quit"]').tap()
        page.locator('[data-act="adv-quit-yes"]').tap()
        page.locator('[data-act="adv-leave"]').tap()
        page.locator("#layer .inn-close").first.tap()

    page.set_viewport_size({"width": 1180, "height": 820})
    open_pads()
    first = spots("#kart-pads")
    expect(act("reset")).to_be_disabled()
    # A shaky tap only picks the button.
    drag("wheel", 2, 2)
    expect(page.locator("#pad-name")).to_have_text("방향")
    expect(act("reset")).to_be_disabled()
    assert spots("#kart-pads") == first
    # Nothing leaves the field, however far the finger goes. The bar above stays free too.
    for name in names:
        for dx, dy in ((-3000, -3000), (3000, 3000)):
            drag(name, dx, dy)
            assert page.evaluate("""name => {
                const field = document.querySelector('.pad-field').getBoundingClientRect(), bar = document.querySelector('.pad-bar').getBoundingClientRect();
                const r = document.querySelector('#kart-pads .kt-pads .kt-' + name).getBoundingClientRect();
                return r.left >= field.left - 1 && r.right <= field.right + 1 && r.top >= bar.bottom - 1 && r.bottom <= field.bottom + 1;
            }""", name), (name, dx)
    # Cancel throws everything away.
    act("cancel").tap()
    expect(page.locator("#kart-pads")).to_be_hidden()
    expect(page.locator("#settings-kart")).to_be_visible()
    assert stored() is None
    page.locator("#layer .inn-close").first.tap()
    race()
    assert near(spots("#layer"), first), (spots("#layer"), first)
    leave_race()
    # Mirrored for the left hand, then a smaller booster and a larger drift button further in.
    open_pads()
    act("flip").tap()
    flipped = spots("#kart-pads")
    width = page.evaluate("() => {const f = document.querySelector('.pad-field').getBoundingClientRect(); return f.width / Math.min(f.height, f.width / 2) * 100;}")
    assert all(abs(flipped[n][0] + flipped[n][2] + first[n][0] - width) < .6 for n in names), (flipped, first)
    drag("drift", 60, -40)
    expect(page.locator("#pad-name")).to_have_text("드리프트")
    page.locator("#pad-size").fill("130")
    expect(page.locator("#pad-level")).to_have_text("130%")
    drag("boost", 0, -30)
    page.locator("#pad-size").fill("70")
    moved = spots("#kart-pads")
    assert abs(moved["drift"][2] - first["drift"][2] * 1.3) < .4 and abs(moved["boost"][2] - first["boost"][2] * .7) < .4, (moved, first)
    act("save").tap()
    assert set(stored()) == set(names) and stored()["drift"]["size"] == 130
    page.reload()
    open_pads()
    assert near(spots("#kart-pads"), moved)
    act("cancel").tap()
    page.locator("#layer .inn-close").first.tap()
    # The race follows, also in another window size, and the buttons work at their new places.
    race()
    assert near(spots("#layer"), moved), (spots("#layer"), moved)
    touch, fingers = ctx.new_cdp_session(page), []
    for name, selector in enumerate((".kt-left", ".kt-drift"), 1):
        b = page.locator("#layer " + selector).bounding_box()
        fingers.append({"id": name, "x": b["x"] + b["width"] / 2, "y": b["y"] + b["height"] / 2})
        touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": fingers})
    page.wait_for_function("() => kart.state.race.kart.drifting", timeout=8000)
    touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    for w, h in ((1024, 600), (1366, 1024), (1280, 800)):
        page.set_viewport_size({"width": w, "height": h})
        page.wait_for_timeout(300)
        assert page.evaluate("""names => {
            const field = document.querySelector('#layer .adv-field.kart').getBoundingClientRect();
            return names.every(name => {
                const r = document.querySelector('#layer .kt-' + name).getBoundingClientRect();
                return r.left >= field.left - 1 && r.right <= field.right + 1 && r.top >= field.top && r.bottom <= field.bottom + 1 && r.width >= 43;
            });
        }""", names), (w, h)
    # The start button comes up where the drift button is, inside the field.
    page.evaluate("() => {kart.state.race.time = -.5;}")
    page.wait_for_function("() => !document.querySelector('#layer .kt-turbo').hidden", timeout=5000)
    page.wait_for_timeout(400)
    assert page.evaluate("""() => {
        const field = document.querySelector('#layer .adv-field.kart').getBoundingClientRect(), r = document.querySelector('#layer .kt-turbo').getBoundingClientRect();
        return r.left >= field.left - 1 && r.right <= field.left + field.width / 2 && r.bottom <= field.bottom + 1;
    }""")
    leave_race()
    open_pads()
    act("reset").tap()
    assert near(spots("#kart-pads"), first)
    expect(act("reset")).to_be_disabled()
    act("save").tap()
    assert stored() == {} and not errors, errors
    ctx.close()


def check_kart(browser, url):
    """Pads, keys, help, the finish and running out of time all follow the shared mini-game frame."""
    ctx, page = open_adventure_game(KartGpu(browser), url, "kart")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.wait_for_function("() => window.kart?.state.mode === 'film'", timeout=30000)
    page.wait_for_function("() => kart.state.mode === 'race'", timeout=60000)
    page.wait_for_function("() => kart.state.race.time > 1", timeout=30000)
    for selector in (".kt-left", ".kt-right", ".kt-drift", ".kt-boost", ".kt-quick", ".kt-back", ".kt-sound"):
        box = page.evaluate("""selector => {
            const field = document.querySelector('.adv-field').getBoundingClientRect(), b = document.querySelector(selector).getBoundingClientRect();
            return [b.width, b.height, b.left >= field.left && b.right <= field.right && b.top >= field.top && b.bottom <= field.bottom];
        }""", selector)
        assert min(box[:2]) >= 44 and box[2], (selector, box)
    # The running clock only edits its letters. Swapping nodes would restyle the whole page in every frame.
    swaps, clock = page.evaluate("""async () => {
        let nodes = 0;
        const seen = new MutationObserver(list => nodes += list.length), from = kart.state.race.time;
        seen.observe(document.querySelector('.adv-play'), {childList: true, subtree: true});
        await new Promise(ok => setTimeout(ok, 1500));
        seen.disconnect();
        return [nodes, kart.state.race.time - from];
    }""")
    assert clock > .3 and swaps <= 2, (swaps, clock)
    assert page.locator("#world").evaluate("node => getComputedStyle(node).visibility") == "hidden"
    # Two fingers: the drift ends by itself after its button is released, even while the arrow stays down.
    # A gauge beside the kart shows how deep it slides, and only while it slides.
    touch, fingers = ctx.new_cdp_session(page), {}
    def finger(kind, name, selector=None):
        if selector:
            b = page.locator(selector).bounding_box()
            fingers[name] = {"id": name, "x": b["x"] + b["width"] / 2, "y": b["y"] + b["height"] / 2}
            points = list(fingers.values())
        else:
            points = [fingers.pop(name)]  # An ending touch names the finger that leaves, not the ones that stay.
        touch.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})
    finger("touchStart", 1, ".kt-left")
    finger("touchStart", 2, ".kt-drift")
    page.wait_for_function("() => kart.state.race.kart.drifting", timeout=5000)
    page.wait_for_timeout(250)
    assert page.evaluate("() => kart.state.race.kart.drifting && kart.state.touch && document.querySelector('.kt-lean').classList.contains('on')")
    finger("touchEnd", 2)
    page.wait_for_function("() => !document.querySelector('.kt-drift').classList.contains('down')", timeout=5000)
    assert page.evaluate("() => !!document.querySelector('.kt-left.down')")
    page.wait_for_function("() => !kart.state.race.kart.drifting && !document.querySelector('.kt-lean').classList.contains('on')", timeout=5000)
    # Help stops the race, releases the buttons and starts again where it stopped.
    page.locator(".adv-help").evaluate("button => button.click()")
    expect(page.locator(".adv-guide-pop")).to_be_visible()
    held = page.evaluate("() => [kart.state.paused, kart.state.race.time, document.querySelectorAll('.kt .down').length]")
    assert held[0] and held[2] == 0
    finger("touchEnd", 1)
    page.wait_for_timeout(400)
    assert page.evaluate("() => kart.state.race.time") == held[1]
    for _ in range(2):
        page.locator(".adv-guide-page.on .adv-start").tap()
    page.wait_for_function("time => kart.state.race.time > time", arg=held[1], timeout=5000)
    # Keys take over from the pad. The space bar must not press a button of the window.
    page.keyboard.down("ArrowUp")
    page.wait_for_function("() => !kart.state.touch && kart.state.race.kart.v > 5", timeout=8000)
    page.evaluate("() => {kart.state.race.kart.slots = 1; document.querySelector('.adv-giveup').focus();}")
    page.keyboard.press("Space")
    page.wait_for_function("() => kart.state.race.kart.boost > 0", timeout=5000)
    expect(page.locator(".adv-quit-confirm")).to_have_count(0)
    page.keyboard.up("ArrowUp")
    # Two laps within the limit.
    page.evaluate(KART_AHEAD, 25)
    expect(page.locator(".adv-round")).to_have_text("바퀴 2/2", timeout=8000)
    expect(page.locator(".adv-result-ok")).to_have_text("모험 성공!", timeout=30000)
    expect(page.locator(".kt-end")).to_be_visible()
    # The finish time stays in view beside the window.
    assert page.evaluate("""() => {
        const pop = document.querySelector('.adv-pop').getBoundingClientRect(), time = document.querySelector('.kt-total').getBoundingClientRect();
        return pop.top >= time.bottom || pop.right <= time.left;
    }""")
    page.locator('[data-act="adv-leave"]').tap()
    expect(page.locator(".adv-grades")).to_be_visible()
    page.wait_for_function("() => kart.state.mode === ''", timeout=5000)  # the scene rests once the field is gone
    assert not errors, errors
    ctx.close()

    # The race ends when the time is up, and the window looks like every other failure.
    ctx, page = open_adventure_game(KartGpu(browser), url, "kart", motion="reduce")
    page.wait_for_function("() => window.kart?.state.mode === 'race'", timeout=30000)  # no film with reduced motion
    page.evaluate("() => {kart.state.race.time = 99.5;}")
    expect(page.locator(".adv-result-fail")).to_have_text("모험 실패", timeout=20000)
    expect(page.locator(".adv-time span")).to_have_text("0초")
    ctx.close()


# Records the loading bar of the kart race and how long the page stands still while the scene is being built.
KART_LOADING = """
    window.loading = {steps: [], words: [], longest: 0};
    new PerformanceObserver(list => {for (const e of list.getEntries()) if (document.querySelector('.kart-load:not(.gone)')) loading.longest = Math.max(loading.longest, e.duration);})
        .observe({entryTypes: ['longtask']});
    new MutationObserver(() => {
        const box = document.querySelector('.kart-load:not(.gone)');
        if (!box) return;
        const step = Number(box.getAttribute('aria-valuenow')), word = box.querySelector('.loading-text').textContent;
        if (step !== loading.steps.at(-1)) loading.steps.push(step);
        if (word !== loading.words.at(-1)) loading.words.push(word);
    }).observe(document, {subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['aria-valuenow']});
"""


# A normal adventure rolls its game anew, so the roll is held at the kart race.
KART_AGAIN = """act => {
    const random = Math.random; let rolls = 2; Math.random = () => rolls-- > 0 ? .95 : random();
    try {document.querySelector(`[data-act=${act}]`).click();} finally {Math.random = random;}
}"""


class KartLoading(KartGpu):
    def new_context(self, **options):
        ctx = super().new_context(**options)
        ctx.add_init_script(KART_LOADING)
        return ctx


def check_kart_loading(browser, url):
    """The scene is built in small steps behind a filling bar, so the guide and the buttons answer all the while."""
    ctx, page = open_adventure_game(KartLoading(browser), url, "kart", guide=True)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    load, ways = page.locator(".kart-load"), page.locator(".adv-guide-ways button")
    expect(load).to_be_visible()
    # Picking a set of keys must work long before the scene is ready.
    for i in (1, 0, 1):
        ways.nth(i).tap(timeout=5000)
        expect(ways.nth(i)).to_have_attribute("aria-pressed", "true", timeout=1000)
        expect(page.locator(".adv-guide-page.on")).to_have_attribute("data-way", "key" if i else "pad", timeout=1000)
    expect(load).to_be_visible()
    # Closing the guide shows the bar itself: small bold words of the inn above it.
    page.locator(".adv-guide-page.on .adv-start").tap()
    page.locator(".adv-guide-page.on .adv-start").tap()
    expect(page.locator(".adv-guide-pop")).to_have_count(0)
    expect(load).to_be_visible()
    look = load.evaluate("""e => {
        const word = e.querySelector('.loading-text'), bar = e.querySelector('.loading-bar'), css = getComputedStyle(word), field = e.parentNode.getBoundingClientRect();
        const w = word.getBoundingClientRect(), b = bar.getBoundingClientRect(), all = e.getBoundingClientRect();
        return {font: css.fontFamily, weight: Number(css.fontWeight), size: parseFloat(css.fontSize), above: w.bottom <= b.top + 1,
            inside: b.left >= field.left && b.right <= field.right && b.bottom <= field.bottom, covers: Math.abs(all.width - field.width) < 1 && Math.abs(all.height - field.height) < 1};
    }""")
    assert look["font"].startswith("Paperlogy") and look["weight"] >= 700 and look["size"] <= 22, look
    assert look["above"] and look["inside"] and look["covers"], look
    page.wait_for_function("() => window.kart?.state.mode === 'film'", timeout=40000)
    expect(load).to_be_hidden()
    seen = page.evaluate("loading")
    assert seen["steps"] == sorted(seen["steps"]) and len(seen["steps"]) > 12 and seen["steps"][-1] >= 95, seen
    assert {"트랙 청소중", "카트 닦는중"} <= set(seen["words"]) and len(seen["words"]) == len(set(seen["words"])) >= 4, seen
    assert seen["longest"] < 1500, seen
    # The finished scene is kept, so the next race opens without a bar.
    page.evaluate("() => {loading.steps.length = 0;}")
    page.locator('[data-act="adv-quit"]').tap()
    page.locator('[data-act="adv-quit-yes"]').tap()
    page.locator('[data-act="adv-retry"]').wait_for()
    page.evaluate(KART_AGAIN, "adv-retry")
    page.wait_for_function("() => kart.state.mode === 'race'", timeout=20000)
    assert page.evaluate("loading.steps") == []
    # Losing the graphics memory brings the bar back instead of a frozen picture.
    page.wait_for_function("() => kart.state.race.time > .2", timeout=20000)
    page.locator(".kt-view").evaluate("e => e.dispatchEvent(new Event('webglcontextlost'))")
    expect(load).to_be_visible(timeout=5000)
    held = page.evaluate("() => kart.state.race.time")
    expect(load).to_be_hidden(timeout=40000)
    page.wait_for_function("time => kart.state.race.time > time + .2", arg=held, timeout=20000)
    assert not errors, errors
    ctx.close()

    # Giving up while the scene is being built must not throw the scene away under the next race.
    ctx, page = open_adventure_game(KartLoading(browser), url, "kart")
    # The kept scene is thrown away 45 seconds after the last race. The test clock replaces the timers, so they are watched from here.
    page.evaluate("""() => {
        const later = setTimeout, forget = clearTimeout; loading.drops = new Set();
        window.setTimeout = (f, ms, ...rest) => {const id = later(f, ms, ...rest); if (ms === 45000) loading.drops.add(id); return id;};
        window.clearTimeout = id => {loading.drops.delete(id); forget(id);};
    }""")
    page.on("pageerror", lambda error: errors.append(str(error)))
    expect(page.locator(".kart-load")).to_be_visible()
    page.locator('[data-act="adv-quit"]').tap()
    page.locator('[data-act="adv-quit-yes"]').tap()
    page.locator('.adv-result-fail, .adv-grades').first.wait_for()
    if page.locator('[data-act="adv-leave"]').count():
        page.locator('[data-act="adv-leave"]').tap()
    page.locator(".adv-go").tap()
    page.evaluate(KART_AGAIN, "adv-play")
    page.wait_for_function("() => window.kart?.state.mode === 'race'", timeout=40000)
    page.wait_for_function("() => kart.state.race.time > .5", timeout=30000)
    assert page.evaluate("loading.drops.size") == 0
    assert not errors, errors
    ctx.close()


def check_challenge_kart(browser, url):
    """The best time wins the hero challenge. A retry starts at the signal with the ghost of the best race."""
    ctx, page, _ = open_ticket_page(KartGpu(browser), url, inn=3, minigameGuides={"kart": True}, guestWorld={"bagUnlocked": True},
                                    keeper={"lv": 40, "hp": 80, "expScale": 2}, challengeRecords={"kart": {"bestCs": 5012, "lastCs": 5012}})
    page.locator(".village-board").tap()
    page.locator('[data-act="adventure"]').tap()
    page.locator('[data-act="adv-challenge"]').tap()
    card = page.locator(".challenge-card[data-id=kart]")
    expect(card.locator("strong")).to_have_text("50.12초")
    card.tap()
    page.locator(".adv-go").tap()
    page.locator('[data-act="adv-play"]').tap()
    expect(page.locator(".adv-best b")).to_have_text("50.12초")
    expect(page.locator(".adv-time span")).to_have_text("52초")
    page.wait_for_function("() => window.kart?.state.mode", timeout=30000)
    page.wait_for_function("() => kart.state.mode === 'race'", timeout=60000)
    page.evaluate(KART_AHEAD, 25)
    expect(page.locator(".adv-result-ok")).to_have_text("랭킹 1위 달성!", timeout=30000)
    best = page.evaluate("() => JSON.parse(localStorage.getItem('test:codex:dev:moonlight-inn-v1')).challengeRecords.kart.bestCs")
    assert 4000 < best < 4790, best
    expect(page.locator(".adv-champion b")).to_have_text(f"{best / 100:.2f}초")
    page.get_by_role("button", name="보상 보기", exact=True).tap()
    expect(page.locator(".adv-result-ok")).to_have_text("챌린지 성공!")
    page.locator('[data-act="adv-retry"]').tap()
    page.wait_for_function("() => kart.state.mode === 'race' && kart.state.race.time < 0", timeout=15000)
    expect(page.locator(".kt-end")).to_be_hidden()
    expect(page.locator(".adv-best b")).to_have_text(f"{best / 100:.2f}초")
    page.wait_for_function("() => kart.state.race.time > .2", timeout=20000)
    expect(page.locator(".kt-ghost")).to_be_visible()
    # Losing the graphics memory builds the scene again and keeps the race.
    page.locator(".kt-view").evaluate("e => e.dispatchEvent(new Event('webglcontextlost'))")
    page.wait_for_function("time => kart.state.race.time > time + .2", arg=page.evaluate("() => kart.state.race.time"), timeout=30000)
    page.locator('[data-act="adv-quit"]').tap()
    page.locator('[data-act="adv-quit-yes"]').tap()
    expect(page.locator(".adv-result-fail")).to_be_visible()
    ctx.close()


def check_sound_settings(browser, url):
    """일반 메뉴에서는 소리가 나지 않고 미니게임을 떠나면 예약음도 멈춘다."""
    ctx, page, _ = open_ticket_page(browser, url, inn=3, minigameGuides={"shisen": True},
                                    guestWorld={"bagUnlocked": True}, keeper={"lv": 40, "hp": 80, "expScale": 2})
    try:
        settings = page.locator('#top [data-act=settings]')
        music, effects = page.locator('#music-volume'), page.locator('#effect-volume')
        page.evaluate("""() => {
            window.sounds = [];
            window.voices = new Set();
            const start = AudioBufferSourceNode.prototype.start;
            AudioBufferSourceNode.prototype.start = function(...args) {
                sounds.push(Boolean(document.querySelector('[data-adventure-playing]')));
                voices.add(this);
                this.addEventListener('ended', () => voices.delete(this));
                return start.apply(this, args);
            };
        }""")
        settings.tap()
        expect(music).to_have_value("35")
        expect(effects).to_have_value("35")
        music.fill('0')
        effects.fill('49')
        expect(music).to_have_value("0")
        page.locator('#layer .inn-close').first.tap()
        page.locator('.village-board').tap()
        page.locator('[data-act=adventure]').tap()
        page.locator('.adv-go').tap()
        page.wait_for_timeout(300)
        assert page.evaluate("sounds.length") == 0
        page.evaluate("""() => {
            const random = Math.random;
            let rolls = 2;
            Math.random = () => rolls-- > 0 ? .6 : random();
            try {document.querySelector('[data-act=adv-play]').click()} finally {Math.random=random}
        }""")
        expect(page.locator('.shisen.ready')).to_be_visible(timeout=15000)
        page.wait_for_function('() => sounds.length > 0')
        page.locator('[data-act=adv-quit]').tap()
        page.locator('[data-act=adv-quit-yes]').tap()
        page.locator('[data-act=adv-leave]').tap()
        expect(page.locator('.adv-grades')).to_be_visible()
        page.wait_for_function('() => voices.size === 0')
        page.locator('#layer .inn-close').first.tap()
        page.locator('#tabs [data-tab=shop]').tap()
        page.wait_for_timeout(350)
        assert page.evaluate('sounds.every(Boolean)')
        page.reload()
        settings.tap()
        expect(music).to_have_value("0")
        expect(effects).to_have_value("49")
    finally:
        ctx.close()


def check_minigame_music(browser, url):
    """The inn music rests while a minigame is open. The battle songs play instead, and the inn song goes on afterwards."""
    ctx, page, _ = open_ticket_page(browser, url, inn=3, guestWorld={"bagUnlocked": True}, minigameGuides={"sweep": True},
                                    keeper={"lv": 40, "hp": 80, "expScale": 2})
    page.evaluate("""() => {
        window.playing = new Set();
        const play = HTMLMediaElement.prototype.play, pause = HTMLMediaElement.prototype.pause;
        const song = e => new URL(e.src).pathname.split('/').pop();
        Object.defineProperty(HTMLMediaElement.prototype, 'paused', {get() {return !playing.has(song(this));}});
        HTMLMediaElement.prototype.play = function () {playing.add(song(this)); return Promise.resolve();};
        HTMLMediaElement.prototype.pause = function () {playing.delete(song(this));};
    }""")
    songs = lambda: page.evaluate("[...playing]")
    page.locator(".village-board").tap()
    page.locator('[data-act="adventure"]').tap()
    page.locator('.adv-grade[data-grade="일반"]').tap()
    page.locator(".adv-go").tap()
    inn = songs()
    assert len(inn) == 1 and inn[0].startswith("inn-theme"), inn
    page.locator('[data-act="adv-play"]').tap()
    expect(page.locator("[data-adventure-playing]")).to_have_count(1)
    battle = songs()
    assert len(battle) == 1 and battle[0].startswith("battle-"), battle
    page.locator('[data-act="adv-quit"]').tap()
    assert songs() == battle
    page.locator('[data-act="adv-quit-yes"]').tap()
    page.locator('.adv-result-fail, .adv-grades').first.wait_for()
    if page.locator('[data-act="adv-leave"]').count():
        page.locator('[data-act="adv-leave"]').tap()
    expect(page.locator(".adv-grades")).to_be_visible()
    assert songs() == inn, songs()
    ctx.close()


def check_challenge(browser, url):
    # 미리보기 1위는 6.35초다. 첫 판의 1위도 개인 기록 창보다 우선한다.
    for previous, result in ((4500, "winner"), (4500, "personal"), (250, "slower"),
                             (None, "first"), (None, "winner")):
        saved = {} if previous is None else {"cards": {"bestCs": previous, "lastCs": 4590}}
        before = "—" if previous is None else f"{previous / 100:.2f}초"
        ctx, page, start = open_ticket_page(
            browser, url, inn=3, minigameGuides={"cards": True},
            guestWorld={"bagUnlocked": True}, challengeRecords=saved,
        )
        page.locator(".village-board").tap()
        page.locator('[data-act="adventure"]').tap()
        page.locator('[data-act="adv-challenge"]').tap()
        expect(page.locator(".challenge-card")).to_have_count(6)
        expect(page.locator('[data-act="challenge-rank"]')).to_have_count(0)
        card = page.locator(".challenge-card[data-id=cards]")
        expect(card.locator("strong")).to_have_text(before)
        card.tap()
        page.locator(".adv-go").tap()
        expect(page.locator(".adv-cost")).to_have_text("10")
        expect(page.locator(".adv-pop-row b")).to_have_text("+300")
        page.locator('[data-act="adv-play"]').tap()
        expect(page.locator(".adv-round")).to_have_text("짝 0/8")
        expect(page.locator(".adv-best b")).to_have_text(before)
        leader = page.locator(".adv-leader")
        expect(leader.locator("bdi")).to_have_text("솔잎" if previous is not None and previous < 635 else "별밤지기")
        expect(leader.locator("b")).to_have_text(f"{min(previous or 635, 635) / 100:.2f}초")
        check_record_position(page)
        cards = page.locator(".cd-control")
        expect(cards.first).to_have_attribute("aria-label", re.compile(", "), timeout=15000)
        names = cards.evaluate_all("bs=>bs.map(b=>b.getAttribute('aria-label').split(', ')[1])")
        assert len(names) == 24
        page.locator(".adv-help").tap()
        # 카드가 덮일 때까지 테스트 시계로 진행해 장치의 렌더링 속도가 1위 판정에 영향을 주지 않게 한다.
        page.clock.pause_at(start + timedelta(seconds=1))
        page.clock.fast_forward(60000)
        for _ in range(3):
            page.locator(".adv-guide-page.on .adv-start").tap()
        page.clock.run_for(3000)
        expect(cards.first).to_have_attribute("aria-disabled", "false", timeout=15000)
        if result in ("personal", "first"):
            page.clock.fast_forward(4500)
        pairs = {}
        for index, name in enumerate(names):
            pairs.setdefault(name, []).append(index)
        assert len(pairs) == 12 and all(len(pair) == 2 for pair in pairs.values())
        order = list(pairs.values())
        click_pairs = "(buttons, pairs) => pairs.flat().forEach(i => buttons[i].click())"
        cards.evaluate_all(click_pairs, order[:7])
        expect(page.locator(".adv-round")).to_have_text("짝 7/8")
        expect(page.locator(".adv-field.cards")).to_have_attribute("data-phase", "play")
        cards.evaluate_all(click_pairs, order[7:8])
        page.clock.resume()
        title = {"winner": "랭킹 1위 달성!", "personal": "최고기록 달성!"}.get(result, "챌린지 성공!")
        expect(page.locator(".adv-result-ok")).to_have_text(title)
        expect(page.locator(".adv-pb-cup")).to_have_count(int(result == "personal"))
        expect(page.locator(".adv-crown")).to_have_count(int(result == "winner"))
        expect(page.locator(".adv-pb-sparks")).to_have_count(0)  # 동작 줄이기
        def saved_result():
            return page.evaluate("""() => {
                const {challengeRecords, keeper, guestWorld, gold} = JSON.parse(
                    localStorage.getItem('test:codex:dev:moonlight-inn-v1'));
                return [challengeRecords.cards, keeper.exp, keeper.lv, keeper.hp, guestWorld.items, gold];
            }""")
        saved = saved_result()
        score = saved[0]
        assert 270 <= score["lastCs"] < 4500  # 암기 2.8초 포함, 설명서 60초 제외
        assert score["bestCs"] == min(score["lastCs"], previous or score["lastCs"])
        expect(page.locator(".adv-best b")).to_have_text(f"{score['bestCs'] / 100:.2f}초")
        clock = f"{score['lastCs'] / 100:.2f}초"
        if result in ("winner", "personal"):
            expect(page.locator(".adv-pop-rows,.adv-result-actions")).to_have_count(0)
            if result == "winner":
                expect(page.locator(".adv-champion bdi")).to_have_text("솔잎")
                expect(page.locator(".adv-champion b")).to_have_text(clock)
                expect(leader.locator("bdi")).to_have_text("솔잎")
            else:
                expect(page.locator(".adv-record b")).to_have_text(clock)
                expect(page.locator(".adv-previous")).to_contain_text(before)
            page.get_by_role("button", name="보상 보기", exact=True).tap()
            assert saved_result() == saved
            expect(page.locator(".adv-record,.adv-rewards,.adv-podium,.adv-pb-cup")).to_have_count(0)
        else:
            expect(page.locator(".adv-rewards")).to_have_count(0)
            expect(page.locator(".adv-record b").first).to_have_text(clock)
            if result == "first":
                expect(page.locator(".adv-record strong")).to_have_text("첫 기록!")
        expect(page.locator(".adv-result-ok")).to_have_text("챌린지 성공!")
        expect(page.locator(".adv-pop-rows .adv-pop-row b").first).to_have_text("+300")
        expect(page.locator('[data-act="adv-retry"]')).to_be_visible()
        expect(page.locator('[data-act="challenge-rank"]')).to_have_count(0)
        page.locator('[data-act="adv-leave"]').tap()
        page.locator(".adv .inn-close").tap()
        page.get_by_role("button", name="랭킹", exact=True).tap()
        expect(page.locator("#ranking-title")).to_have_text("이달의 여관 주인")
        expect(page.get_by_role("button", name="챌린지", exact=True)).to_have_count(0)
        expect(page.locator(".ranking-panel select,.rank-personal,.rank-score")).to_have_count(0)
        expect(page.locator(".rank-columns span")).to_have_text(
            ["순위", "주인장", "플레이어 레벨", "여관 레벨"]
        )
        ctx.close()


def check_inn_five_price(browser, url):
    for gold in (3499, 3500):
        ctx, page, _ = open_ticket_page(browser, url, inn=4, gold=gold)
        page.get_by_role('button', name='여관 정보와 업그레이드').tap()
        expect(page.locator('.inn-next [data-need="gold"]')).to_have_attribute('data-v', '3500')
        expect(page.locator('.inn-next .materials-table')).to_contain_text(f'{gold:,} / 3,500')
        upgrade = page.locator('.inn-start')
        if gold < 3500:
            expect(upgrade).to_be_disabled()
            check_window_art(upgrade, 'button-disabled')
        else:
            upgrade.tap()
            expect(upgrade).to_be_hidden()
            page.wait_for_function("""() => {
                const saved = JSON.parse(localStorage.getItem('test:codex:dev:moonlight-inn-v1'));
                return saved.gold === 0 && saved.buildEnd > saved.t;
            }""")
        ctx.close()


def check_farm_recipe_book(browser, url):
    ctx, page, start = open_ticket_page(
        browser, url, inn=7, yardGuide='read', restaurantBuilt=True, restaurantLevel=1, farmBuildEnd=5000,
        guestWorld={'bagUnlocked': True, 'items': {'recipe-book:레어': 1, 'recipe-book:일반': 1},
                    'recipes': ['mushroom-pudding', 'fried-bat-wings', 'bone-soup']})
    page.locator('#tabs [data-tab="bag"]').tap()
    use = page.locator('[data-act="read-recipe-book"]')
    page.locator('.bag-board [data-id="recipe-book:일반"]').tap()
    use.tap()
    expect(page.locator('#bag-item-title')).to_have_text('버섯 꼬치 레시피')
    page.locator('.bag-detail [data-act="close"]').tap()
    book = page.locator('.bag-board [data-id="recipe-book:레어"]')
    book.tap()
    expect(use).to_be_disabled()
    check_window_art(use, 'button-disabled')
    expect(page.locator('.bag-book-odds')).to_have_text('농장을 완공하면 사용할 수 있어요.')
    page.clock.set_fixed_time(start + timedelta(seconds=5))
    expect(use).to_be_enabled()
    expect(page.locator('.bag-book-odds')).to_be_hidden()
    use.tap()
    expect(page.locator('.bag-detail')).to_contain_text('새 레시피를 배웠어요.')
    expect(book).to_have_count(0)
    ctx.close()


def check_ipad_menus(browser, url):
    """Keep controls clear of the iPad status blur and balance the bottom menu."""
    ctx, page, _ = open_ticket_page(browser, url)
    page.set_viewport_size(dict(width=1366, height=1024))
    page.evaluate("document.documentElement.classList.add('ipad')")
    session = ctx.new_cdp_session(page)
    session.send("Emulation.setSafeAreaInsetsOverride", {"insets": {"top": 32, "bottom": 20}})
    page.wait_for_function("""() => {
        const box = s => document.querySelector(s).getBoundingClientRect();
        const tabs = box('#tabs'), button = box('#tabs button');
        return ['.news-button', '#top [data-act=settings]'].every(s => box(s).top >= 56 && box(s).height >= 44)
            && button.height >= 44 && box('#tabs button i').bottom <= innerHeight - 20
            && Math.abs((button.top - tabs.top) - (tabs.bottom - button.bottom)) <= 1;
    }""")
    for action in ("update-news", "settings"):
        page.locator(f'#top [data-act="{action}"]').tap()
        dialog = page.get_by_role("dialog")
        expect(dialog).to_be_visible()
        assert dialog.evaluate("""el => {
            const r = el.getBoundingClientRect();
            return r.top >= document.querySelector('#top').getBoundingClientRect().bottom &&
                r.bottom <= document.querySelector('#tabs').getBoundingClientRect().top;
        }""")
        dialog.get_by_role("button", name="닫기", exact=True).tap()
    ctx.close()


def check_keeper_hud(browser, url):
    """Keep the home card inside the wood and fill the two tracks by their inner widths."""
    ctx, page, _ = open_ticket_page(browser, url, innkeeper="가나다라마바사아자차",
                                    keeper=dict(lv=18, hpUps="2"*11+"1"*6, hp=19, exp=1175, expScale=2))
    hud = page.locator("#keeper-hud")
    expect(hud.locator(".kh-xp-value.hp")).to_have_text("19 / 38")
    expect(hud.locator(".kh-xp-value.xp")).to_have_text("1,175 / 1,425")
    expect(hud.locator(".kh-hp-timer")).to_be_visible()
    page.evaluate("document.fonts.ready")
    for w, h in [(1280, 800), (1000, 750), (960, 600), (800, 550)]:
        page.set_viewport_size({"width": w, "height": h})
        assert hud.locator(".kh-panel").evaluate("""panel => {
            const rect = el => el.getBoundingClientRect();
            const {left, top} = rect(panel), x = left + panel.clientLeft, y = top + panel.clientTop;
            const nodes = panel.querySelectorAll('.kh-frame,.kh-badge,.kh-name,.kh-xp-label,.kh-hp-timer,.kh-xp-value,.kh-track');
            const parts = [...nodes].map(rect);
            if (!parts.every(r => r.width > 0 && r.left > x && r.top > y &&
                r.right < x + panel.clientWidth && r.bottom < y + panel.clientHeight)) return false;
            if (parts.some((a,i) => parts.slice(i+1).some(b => a.left < b.right && b.left < a.right &&
                a.top < b.bottom && b.top < a.bottom))) return false;
            return [...panel.querySelectorAll('.kh-meter')].every((bar,i) => {
                const fill = rect(bar.querySelector('.kh-fill'));
                const width = bar.clientWidth - 2*parseFloat(getComputedStyle(bar).paddingLeft);
                return Math.abs(fill.width - width * [19/38,1175/1425][i]) < .1;
            });
        }"""), (w, h)
    hud.tap()
    expect(page.locator("#keeper-title")).to_have_text("내 정보")
    # 주소가 잘못되면 그림 로드에 성공해도 투명한 캔버스만 남을 수 있다.
    for selector in (".kh-portrait img", ".keeper-figure img"):
        image = page.locator(selector)
        expect(image).to_have_attribute("src", re.compile("^data:image/"))
        assert image.evaluate("""async img => {
            await img.decode();
            const ctx = document.createElement('canvas').getContext('2d');
            ctx.drawImage(img, 0, 0, 32, 32);
            return ctx.getImageData(0, 0, 32, 32).data.some((value, i) => i % 4 === 3 && value > 0);
        }"""), selector
    ctx.close()


def check_yard_guide(browser, url):
    """An existing level-seven save starts at the lantern and resumes at the welcome window."""
    ctx, page, _ = open_ticket_page(browser, url, inn=7, farmLevel=1)
    arrow = page.get_by_role("button", name="뒷마당으로 이동")
    guide = page.locator('#upgrade-guide[data-step="yard"]')
    copy = page.locator("#yard-guide-copy")
    saved = "JSON.parse(localStorage.getItem('test:codex:dev:moonlight-inn-v1')).yardGuide"
    expect(guide.locator(".upgrade-hand")).to_be_visible()
    expect(arrow).to_be_focused()
    expect(page.locator("#tabs")).to_have_attribute("inert", "")
    for w, h in [(1000, 750), (960, 600)]:
        page.set_viewport_size(dict(width=w, height=h))
        page.wait_for_function("""() => {
            const button=document.querySelector('.yard-arrow').getBoundingClientRect();
            const spot=document.querySelector('.upgrade-spot').getBoundingClientRect();
            return ['x','y','width','height'].every(key=>Math.abs(button[key]-spot[key])<1);
        }""")
    arrow.tap()
    expect(guide).to_be_hidden()
    expect(page.locator("body.in-yard .yard-owner")).to_be_visible()
    expect(page.locator("#system-title")).to_have_text("이곳은 뒷마당 입니다!")
    expect(copy).to_have_text("오로지 주인님과 직원들만 들어올 수 있는 개인 공간이에요!")
    expect(copy).to_have_css("word-break", "keep-all")
    assert copy.evaluate("""el => {
        const range=document.createRange();
        return [...el.textContent.matchAll(/[^ ]+/g)].every(match=>{
            range.setStart(el.firstChild,match.index);
            range.setEnd(el.firstChild,match.index+match[0].length);
            return range.getClientRects().length===1;
        });
    }""")
    assert page.evaluate(saved) == "welcome"
    page.reload()
    expect(page.locator("#loading")).to_be_hidden(timeout=30000)
    expect(page.locator("#test-profile")).to_have_text("테스트 · Codex")
    expect(page.locator("body.in-yard #yard-guide-copy")).to_be_visible()
    expect(guide).to_be_hidden()
    page.get_by_role("button", name="확인", exact=True).tap()
    assert page.evaluate(saved) == "read"
    page.get_by_role("button", name="여관으로 돌아가기").tap()
    arrow.tap()
    expect(page.locator("#layer")).to_be_hidden()
    page.reload()
    expect(page.locator("#loading")).to_be_hidden(timeout=30000)
    expect(arrow).to_be_visible()
    expect(guide).to_be_hidden()
    expect(page.locator("#layer")).to_be_hidden()
    ctx.close()


def check_lantern_ticket(browser, url):
    """Requote an open dialog at two hours, then cancel and spend the one ticket on HP."""
    ctx, page, start = open_ticket_page(browser, url, innTickets=1, keeper={"hp": 3}, buildEnd=7201000)
    page.locator("#world .inn").tap()
    page.locator('.time-use[data-job="inn"]').tap()
    dialog = page.locator('#time-confirm')
    use = dialog.locator('[data-act="ticket-use"]')
    expect(dialog.locator('#time-title')).to_have_text('여관 즉시 완료')
    check_window_art(dialog, "frame-lantern")
    expect(dialog.locator('.lf-have')).to_have_text('1장 부족')
    expect(use).to_have_text('2장 사용')
    check_window_art(use, "button-disabled")
    expect(use).to_be_disabled()
    page.clock.set_fixed_time(start + timedelta(seconds=1))
    expect(dialog.locator('#lf-before')).to_have_text('2시간')
    check_window_art(use, "button-gold")
    expect(use).to_have_text('1장 사용')
    expect(use).to_be_enabled()
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    page.locator("#layer .inn-close").tap()
    page.locator("#keeper-hud").tap()
    assert page.locator('#layer .sheet').evaluate("el => el.scrollHeight <= el.clientHeight")
    hp = page.locator('.time-use[data-job="hp"]')

    def check_keeper_buttons():
        assert hp.evaluate("""button => {
            const heal = button.getBoundingClientRect();
            const closet = button.parentElement.querySelector('.keeper-closet').getBoundingClientRect();
            const price = button.querySelector('.lf-price').getBoundingClientRect();
            return heal.top === closet.top && heal.right < closet.left &&
                Math.abs(heal.width - closet.width) < 1 && heal.height === closet.height &&
                heal.height >= 44 && price.right <= heal.right - 12;
        }""")

    check_keeper_buttons()
    check_window_art(hp, "button-gold")
    hp.tap()
    expect(dialog.locator('#lf-before')).to_have_text('3 / 10')
    expect(dialog.locator('#lf-after')).to_have_text('10 / 10')
    use.tap()
    expect(hp).to_be_disabled()
    check_keeper_buttons()
    saved = page.evaluate("JSON.parse(localStorage.getItem('test:codex:dev:moonlight-inn-v1'))")
    assert (saved["innTickets"], saved["keeper"]["hp"], saved["inn"]) == (0, 10, 6)
    ctx.close()


def check_wardrobe_grid(browser, url):
    ctx, page, _ = open_ticket_page(browser, url, costume={
        "owned": ["costume-019", "costume-020", "costume-010"], "equipped": {"back": "costume-020"}})
    page.locator("#keeper-hud").tap()
    page.locator(".keeper-closet").tap()
    tabs = page.locator(".wardrobe-categories button")
    assert tabs.evaluate_all("""tabs => tabs.length === 10 && tabs.every(tab =>
        tab.getBoundingClientRect().width >= 44 && tab.getBoundingClientRect().height >= 44 &&
        getComputedStyle(tab).borderImageSource === 'none' &&
        getComputedStyle(tab, '::before').backgroundImage !== 'none')""")
    for category, grade in [('back', '희귀'), ('accessory', '영웅')]:
        page.locator(f'.wardrobe-categories [data-id="{category}"]').tap()
        if category == 'back':
            common = page.locator('.wardrobe-slot [data-item-bg="일반"]')
            assert common.evaluate("""el => parseFloat(getComputedStyle(el, '::after').borderWidth) >= 2""")
        tile = page.locator(f'.wardrobe-slot [data-item-bg="{grade}"]')
        # 아이콘을 찾지 못했을 때 대신 뜨는 공용 상자는 통과시키지 않는다.
        assert tile.locator("img.costume-icon").evaluate("async img => { await img.decode(); return img.naturalWidth > 0; }")
        assert tile.evaluate("""tile => {
            const frame = tile.querySelector('.grade-frame'), style = getComputedStyle(frame);
            const edge = frame.getBoundingClientRect(), cell = tile.closest('li').getBoundingClientRect();
            return style.borderImageSource !== 'none' && parseFloat(style.borderImageWidth) >= .25 * cell.width &&
                ['left','right','top','bottom'].every(side => Math.abs(edge[side] - cell[side]) < 1);
        }""")
    ctx.close()


def check_wardrobe_fit(browser, url):
    """옷장과 홈의 확대율, 얼굴 외곽, 회전 후 복원을 실제 합성 결과로 확인한다."""
    outfit = dict(accessory=51, hair=42, ornament=41, face=31, top=8, bottom=17, shoes=49)
    ctx, page, _ = open_ticket_page(browser, url, costume={
        "owned": [f"costume-{n:03}" for n in range(1, 62)],
        "equipped": {slot: f"costume-{n:03}" for slot, n in outfit.items()}})
    portrait = page.locator(".kh-portrait img")
    preview = page.locator(".wardrobe-preview img")

    def geometry(img):
        expect(img).to_have_attribute("src", re.compile("^data:image/"))
        return img.evaluate("""async img => {
            await img.decode();
            const {x,y,width,height}=img.getBoundingClientRect();
            return [x,y,width,height,img.naturalWidth,img.naturalHeight];
        }""")

    def silhouette():
        return preview.evaluate("""img=>{
            const c=document.createElement('canvas'),g=c.getContext('2d');
            c.width=c.height=img.naturalWidth;
            g.drawImage(img,0,0);
            g.globalCompositeOperation='source-in';
            g.fillRect(0,0,c.width,c.height);
            return c.toDataURL();
        }""")

    hud = geometry(portrait)
    page.locator("#keeper-hud").tap()
    page.locator(".keeper-closet").tap()
    size = geometry(preview)

    def pick(category, number):
        page.locator(f'.wardrobe-categories [data-id="{category}"]').tap()
        before = preview.get_attribute("src")
        page.locator(f'.wardrobe-slot[data-id="costume-{number:03}"]').tap()
        expect(preview).not_to_have_attribute("src", before)
        assert geometry(preview) == size, number

    pick("gloves", 50)
    pick("accessory", 46)
    first = preview.get_attribute("src")
    for _ in range(8):
        before = preview.get_attribute("src")
        page.locator('.wardrobe-facing [data-step="1"]').tap()
        expect(preview).not_to_have_attribute("src", before)
        assert geometry(preview) == size
    assert preview.get_attribute("src") == first
    pick("accessory", 52)
    pick("accessory", 53)
    pick("effect", 56)
    shape = silhouette()
    for n in (28, 47, 54, 58, 31):
        pick("face", n)
        assert silhouette() == shape, n
    # 손장식 유무에 따라 홈 초상화가 작아지던 경우
    pick("accessory", 10)
    old = portrait.get_attribute("src")
    page.locator('[data-act="wardrobe-apply"]').tap()
    expect(portrait).not_to_have_attribute("src", old)
    assert geometry(portrait) == hud
    ctx.close()


def check_seed_tab_unlock(browser, url):
    """The seed group appears on completion, even with the shop already open."""
    ctx, page, start = open_ticket_page(browser, url, inn=7, yardGuide="read", farmBuildEnd=5000)
    page.locator('#tabs [data-tab="shop"]').tap()
    menu = page.locator('.shop2-tabs')
    seed = menu.locator('[data-id="seed"]')
    expect(menu.locator('p')).to_have_text(['뽑기', '구매', '교환'])
    expect(menu.locator('[data-id="ticket"]')).to_have_text("티켓 구매")
    expect(menu.locator('[data-id="cash"]')).to_have_text("티켓 사용")
    expect(seed).to_have_count(0)
    menu.locator('[data-id="ticket"]').tap()
    page.clock.set_fixed_time(start + timedelta(seconds=5))
    expect(menu.locator('p')).to_have_text(['뽑기', '구매', '교환'])
    expect(menu.locator('[data-id="ticket"]')).to_have_attribute('aria-current', 'page')
    # The completion notice waits until the player is back at the inn.
    notice = page.locator('[data-build-notice="farm"]')
    expect(notice).to_have_count(0)
    page.locator('#tabs [data-tab="inn"]').tap()
    expect(notice).to_be_visible()
    page.get_by_role("button", name="확인", exact=True).tap()
    page.locator('#tabs [data-tab="shop"]').tap()
    seed.tap()
    expect(page.locator('[data-act="seed-buy"]')).to_have_count(4)
    ctx.close()


# 지원하는 가로 화면: 작은 태블릿부터 아이패드·갤럭시 탭, 노트북, 큰 모니터, 옆으로 긴 모니터까지.
SHOP_SIZES = [(960, 600), (1024, 600), (1024, 768), (1080, 810), (1133, 744), (1180, 820), (1205, 753), (1210, 834),
              (1280, 680), (1280, 800), (1366, 768), (1366, 1024), (1440, 900), (1536, 864), (1920, 1080), (2560, 1080),
              (2560, 1440), (3440, 1440)]


def check_shop_fit(browser, url):
    """상점은 어느 화면에서나 위 줄과 아래 메뉴 사이를 꽉 채우고, 칸과 버튼이 줄 맞고 겹치지 않는다."""
    # 농장까지 지은 여관이라 왼쪽 메뉴가 가장 길다.
    ctx, page, _ = open_ticket_page(browser, url, inn=7, yardGuide="read", farmLevel=1, gold=99999999,
                                    innTickets=9999, costume={"tickets": 999, "pieces": 9999})
    page.locator('#tabs [data-tab="shop"]').tap()
    for width, height in SHOP_SIZES:
        page.set_viewport_size(dict(width=width, height=height))
        for tab in ('costume', 'staff', 'seed', 'ticket', 'cash', 'piece'):
            page.locator(f'[data-act="shop-tab"][data-id="{tab}"]').tap()
            page.wait_for_function("() => [...document.querySelectorAll('.shop2 img')].every(img => img.complete)")
            wrong = page.evaluate("""() => {
                const R=e=>e.getBoundingClientRect(), q=s=>document.querySelector(s), all=s=>[...document.querySelectorAll(s)];
                const near=(a,b,t=1)=>Math.abs(a-b)<=t, bad=[], ok=(pass,name)=>{if(!pass)bad.push(name);};
                const view=q('#view'), V=R(view), shop=R(q('.shop2')), top=R(q('.shop2-top')), nav=R(q('#tabs'));
                const menu=R(q('.shop2-tabs')), main=R(q('.shop2-main')), buttons=all('.shop2-tabs button').map(R);
                ok(document.documentElement.scrollWidth<=innerWidth && view.scrollHeight<=view.clientHeight+1, '넘침');
                ok(near(menu.top,main.top) && near(menu.bottom,main.bottom), '메뉴판과 진열판 높이');
                ok(near(shop.left-V.left,V.right-shop.right,2) && near(top.left,menu.left,2) && near(top.right,main.right,2), '좌우 줄');
                ok(main.bottom<=nav.top && nav.top-main.bottom<=10, '아래 여백');
                ok(all('.shop2 button').every(b=>R(b).height>=43.5 && R(b).width>=43.5), '버튼 크기');
                ok(buttons.every(r=>near(r.width,buttons[0].width) && near(r.height,buttons[0].height)) &&
                    buttons.at(-1).bottom<=menu.bottom-8, '메뉴 버튼');
                const cells=all('.shop2-grid>*').map(el=>{
                    const r=R(el), m=parseFloat(getComputedStyle(el).marginTop)||0;
                    return {left:r.left-m,top:r.top-m,right:r.right+m,bottom:r.bottom+m};
                });
                if(cells.length){
                    ok(cells.length===6 && cells.every(c=>near(c.right-c.left,cells[0].right-cells[0].left) &&
                        near(c.bottom-c.top,cells[0].bottom-cells[0].top)), '여섯 칸');
                    ok(near(cells[0].left-main.left,main.right-cells[2].right,1.5) &&
                        near(cells[0].top-main.top,main.bottom-cells[5].bottom,1.5), '칸 바깥 여백');
                    for(const card of all('.shop2-card')){
                        const box=R(card), [title,art,buy]=['h3','.shop2-card-art','.shop2-buy'].map(s=>R(card.querySelector(s)));
                        const middle=r=>(r.left+r.right)/2;
                        ok(title.top>=box.top+6 && title.bottom<=art.top+1 && art.bottom<=buy.top+1 && buy.bottom<=box.bottom-6, '카드 안 겹침');
                        ok(near(middle(art),middle(box)) && near(middle(buy),middle(box)) && near(art.width,art.height), '카드 가운데');
                    }
                }
                const stage=q('.shop2-gacha');
                if(stage){
                    const box=R(stage), panel=q('.draw-panel'), art=R(panel), name=R(q('.draw-name')), pulls=all('.shop2-pull').map(R);
                    ok(art.left<=box.left+.5 && art.right>=box.right-.5 && art.top<=box.top+.5 && art.bottom>=box.bottom-.5, '배경이 덮음');
                    ok(near(art.width/art.height,panel.naturalWidth/panel.naturalHeight,.01), '배경 비율');
                    ok(name.left>=box.left && name.bottom<=box.bottom && name.right<=box.right && name.bottom<=pulls[0].top-3, '이름 글씨');
                    ok(pulls.every(p=>p.right<=box.right && p.bottom<=box.bottom && near(p.width,pulls[0].width) && p.top===pulls[0].top), '뽑기 버튼');
                    ok(all('.shop2-pull').every(button=>{
                        const b=R(button);
                        return [...button.children].every(child=>{
                            const r=R(child);
                            return r.top>b.top && r.bottom<b.bottom && r.width<b.width*.75;
                        });
                    }), '뽑기 횟수와 비용이 별 장식 안에 들어감');
                    const hero=q('.draw-hero canvas');
                    if(hero){
                        const r=R(hero);
                        if(q('.draw-stand')){
                            const rank=R(q('.draw-rank'));
                            ok(r.top>=box.top && r.left>=box.left && r.right<=box.right && r.bottom<=rank.top,
                               '착용 마네킹과 등급 간격');
                            ok(near(r.left+r.width/2,name.left+name.width/2,2) && rank.bottom<=name.top, '이름 중앙 위에 착용 마네킹');
                        }else{
                            ok(r.top>=box.top && r.bottom<=pulls[0].top+r.height*.2 && name.left>=r.right-r.width*.2, '주인공 자리');
                        }
                    }
                }
                return bad;
            }""")
            assert not wrong, (width, height, tab, wrong)
    ctx.close()


def staff_grade_colors(page):
    """공통 아이템 색상표에서 직원 다섯 등급의 밝은 색을 읽는다."""
    return page.evaluate("""() => {
        const sample=document.createElement('span'), colors={};
        sample.hidden=true;
        sample.style.color='var(--item-shine)';
        document.body.append(sample);
        for(const grade of ['일반','고급','영웅','전설','레전드']){
            sample.dataset.itemBg=grade;
            colors[grade]=getComputedStyle(sample).color;
        }
        sample.remove();
        return colors;
    }""")


def check_staff_page(browser, url):
    """직원은 독립 탭이고 전투 준비에서만 편성 창을 쓴다."""
    # 첫 의뢰 완수하기에서 편성 창을 연다.
    source = (Path(__file__).resolve().parents[1] / 'dev/index.html').read_text(encoding='utf-8')
    f_sites = source.split('const BATTLE_SITES=[', 1)[1].split('].map(', 1)[0]
    cleared = {key: 5 for key in re.findall(r"^  \['([^']+)'", f_sites, re.M)}
    assert len(cleared) == 18
    battle = dict(site='first-commission', stage=1, phase='ready', cleared=cleared,
                  board=[None]*70, queue=[], pendingChests=[], mana=30, regenAt=0, turnSummons=0,
                  hp=0, shield=0, used=0, foe=None, skills=[], offer='', doping=0, focus=0, reward=None,
                  crew=['wizard'])
    ctx, page, _ = open_ticket_page(browser, url, inn=8, yardGuide='read', realtime=True, battle=battle,
                                   staff={'wizard': {}, 'idol': {}, 'dusk': {}}, farmLevel=1)
    staff = page.locator('#tabs [data-tab=staff]')
    expect(page.locator('.lodging-header')).to_be_visible()
    expect(page.locator('[data-act=staff-book]')).to_have_count(0)
    staff.tap()
    book = page.locator('#view .team-book')
    expect(staff).to_have_attribute('aria-current', 'page')
    expect(page.locator('#layer')).to_be_hidden()
    expect(book).to_have_accessible_name('직원')
    expect(book.locator('.team-top, .team-count, .team-tabs, #team-title')).to_have_count(0)
    assert book.evaluate('''book => {
      const content = book.querySelector('.team-content').getBoundingClientRect();
      const box = book.getBoundingClientRect(), css = getComputedStyle(book);
      return Math.abs(content.top - box.top - parseFloat(css.paddingTop)) < 1
          && Math.abs(box.bottom - content.bottom - parseFloat(css.paddingBottom)) < 1;
    }''')
    expect(book.locator('[data-act=close]')).to_have_count(0)
    expect(book.locator('.team-list button')).to_have_count(3)
    expect(book.locator('.staff-strip .staff-turn')).to_have_count(2)
    expect(book.locator('.staff-group h3')).to_have_text(['생활 스킬', '전투 스킬'])
    expect(book.locator('.staff-identity .crew-name')).to_have_text('볼드모트')
    book.locator('[data-staff=prev]').tap()
    expect(book.locator('[data-staff=pick-wizard]')).to_have_attribute('aria-pressed', 'true')
    book.locator('[data-staff=next]').tap()
    expect(book.locator('.staff-identity .crew-name')).to_have_text('볼드모트')
    expect(book.locator('.staff-work')).to_have_count(0)
    expect(book.locator('.staff-work button, .staff-places, .staff-auto')).to_have_count(0)
    assert book.locator('.team-page').evaluate('e=>e.scrollHeight<=e.clientHeight+1 && e.scrollWidth<=e.clientWidth+1')
    book.locator('[data-staff=pick-idol]').tap()
    expect(book.locator('.staff-group').first.locator('button')).to_have_count(1)
    expect(book.locator('.staff-group').last.locator('button')).to_have_count(2)
    evolve = book.get_by_role('button', name='2성 진화', exact=True)
    expect(evolve).to_be_disabled()
    expect(evolve.locator('.evolve-stars .crew-star')).to_have_count(2)
    expect(book.locator('.staff-upgrade')).to_have_text('2성 진화')
    book.locator('[data-staff=skill-0]').tap()
    expect(book.locator('.crew-dialog')).to_be_visible()
    page.keyboard.press('ArrowRight')
    expect(book.locator('.crew-dialog')).to_be_visible()
    expect(book.locator('[data-staff=pick-idol]')).to_have_attribute('aria-pressed', 'true')
    book.locator('[data-staff=hide]').tap()
    expect(book.locator('.crew-name')).to_have_text('아이돌')
    marks = book.get_by_role('group', name='직원 등급')
    for grade in ('영웅', '전설'):
        expect(marks.get_by_role('button', name=grade, exact=True)).to_be_disabled()
    marks.get_by_role('button', name='고급').tap()
    expect(book.locator('.team-list button')).to_have_count(1)
    expect(book.locator('.staff-turn')).to_have_count(0)
    # 화면이 실제로 그린 동료 칸과 초상화, 이름의 영역을 비교한다.
    if not page.evaluate("!!window.Phaser"):
        page.add_script_tag(url=url + 'dev/lib/phaser.min.js?v=3.90.0')
    page.evaluate("""() => {
        Phaser.Game = class extends Phaser.Game {
            constructor(config) { super(config); window.partyGame = this; }
        };
    }""")
    page.locator('#tabs [data-tab=battle]').tap()
    expect(book).to_have_count(0)
    controls = page.locator('div.battle-access')
    controls.get_by_text('전투 준비', exact=True).first.evaluate('b=>b.click()', timeout=30000)
    expect(controls.get_by_text('편성', exact=True)).to_be_enabled()
    # 화면에 그려진 버튼의 활성 색을 확인하고 그 자리를 직접 터치한다.
    x, y = page.evaluate("""() => {
        const scene = window.partyGame.scene.getScene('Battle');
        const plate = scene.buttons.find(b => b.action === 'party').plate;
        if (!plate.texture.key.startsWith('f-gold-')) throw Error('편성 버튼 활성 색');
        const box = window.partyGame.canvas.getBoundingClientRect();
        return [box.left + plate.x * box.width / scene.W, box.top + plate.y * box.height / scene.H];
    }""")
    page.touchscreen.tap(x, y)
    party = page.locator('#layer .sheet:has(>.team-book)')
    expect(party.locator('#team-title')).to_have_text('동료 편성')
    expect(party.locator('.staff-marks')).to_have_count(0)
    expect(party.locator('.team-list .party-pick')).to_have_count(3)
    expect(party.locator('.team-count')).to_have_text('3 / 22명')
    expect(party.locator('header .inn-close')).to_have_count(1)
    expect(party.locator('.team-tabs, .crew-side, [data-staff=crew], [data-staff=evolve], progress')).to_have_count(0)
    assert party.evaluate('''el => {
        const list = el.querySelector('.team-list'), page = el.querySelector('.team-page');
        const a = list.getBoundingClientRect(), b = page.getBoundingClientRect();
        const card = page.querySelector('.crew-card').getBoundingClientRect();
        const art = page.querySelector('.crew-art').getBoundingClientRect();
        return Math.abs(a.width-b.width) < 1 && Math.abs(a.top-b.top) < 1 && Math.abs(a.bottom-b.bottom) < 1
            && Math.abs(card.width-b.width) < 7 && Math.abs(card.height-b.height) < 9
            && Math.abs(art.width-art.height) < 1 && art.left >= card.left && art.right <= card.right
            && list.scrollWidth <= list.clientWidth+1 && page.scrollWidth <= page.clientWidth+1
            && page.scrollHeight <= page.clientHeight+1;
    }''')
    idol = party.locator('.party-entry:has([data-staff=pick-idol])')
    expect(idol.locator('.crew-stars + strong')).to_have_text('아이돌')
    expect(idol.locator('.crew-star')).to_have_count(3)
    expect(idol.locator('.crew-star.lit')).to_have_count(1)
    expect(idol.locator('small').first).to_have_text(re.compile(r'^Lv\.\d+$'))
    expect(idol).not_to_contain_text('성 · Lv.')
    expect(idol.locator('.shift-skill')).to_have_count(1)
    expect(idol.locator('.shift-skill b')).to_have_text('응원가')
    expect(idol.locator('.shift-skill')).to_contain_text('5턴마다')
    expect(idol.locator('.shift-skill-icon img')).to_be_visible()
    expect(idol.locator('strong')).to_have_css('color', staff_grade_colors(page)['고급'])
    expect(party.locator('.crew-card')).to_be_visible()
    expect(party.locator('.staff-profile')).to_have_count(0)
    party.locator('[data-staff=pick-idol]').tap()
    expect(party.locator('.crew-name')).to_have_text('아이돌')
    badge = party.locator('.crew-grade')
    expect(badge).to_have_text('고급')
    expect(badge).to_have_css('color', staff_grade_colors(page)['고급'])
    expect(badge).to_have_css('box-shadow', 'none')
    # 등급마다 글씨와 팻말 속을 함께 바꾸고, 캐릭터 선택만으로는 편성이 바뀌지 않는다.
    inlay = "el => getComputedStyle(el, '::before').backgroundImage"
    purple = badge.evaluate(inlay)
    assert purple != 'none'
    party.locator('[data-staff=pick-dusk]').tap()
    expect(badge).to_have_text('레전드')
    assert badge.evaluate(inlay) != purple
    expect(party.locator('[data-staff=crew-dusk]')).to_have_text('편성')
    party.locator('[data-staff=pick-idol]').tap()
    party.locator('.crew-skill.crew-locked').last.tap()
    expect(party.locator('.crew-dialog')).to_be_visible()
    party.locator('[data-staff=hide]').tap()
    party.locator('[data-staff=crew-idol]').tap()
    expect(party.locator('[data-staff=crew-dusk]')).to_be_disabled()
    expect(party.locator('[data-staff=crew-idol]')).to_have_text('해제')
    party.locator('[data-staff=crew-idol]').tap()
    expect(party.locator('[data-staff=crew-dusk]')).to_be_enabled()
    # 다른 직원을 살펴보는 중에도 누른 줄의 직원만 동행한다.
    party.locator('[data-staff=pick-dusk]').tap()
    party.locator('[data-staff=crew-idol]').tap()
    expect(party.locator('.crew-name')).to_have_text('아이돌')
    expect(party.locator('[data-staff=crew-idol]')).to_have_text('해제')
    party.locator('[data-act=close]').tap()
    expect(page.locator('#layer')).to_be_hidden()
    expect(page.locator('#tabs [data-tab=battle]')).to_have_attribute('aria-current', 'page')
    expect(controls.get_by_text('편성', exact=True).first).to_be_enabled()
    assert page.evaluate("JSON.parse(localStorage.getItem('test:codex:dev:moonlight-inn-v1')).battle.crew") == ['wizard', 'idol']
    layout = page.evaluate("""() => {
        const scene = window.partyGame.scene.getScene('Battle'), parts = scene.children.list;
        const images = key => parts.filter(o => o.texture?.key?.startsWith(key + '-'));
        const [bar] = images('prepParty'), box = bar.getBounds(), unit = box.height / 96;
        const bounds = o => {
            const b = o.getBounds();
            return [(b.centerX - box.left) / unit, (b.top - box.top) / unit,
                    (b.bottom - box.top) / unit, b.width / unit, b.height / unit];
        };
        const crew = [['wizard', '늙은 마법사'], ['idol', '아이돌']].map(([id, name]) => {
            const [face] = images(id + '-face'), [bg] = images('partyScene-' + id);
            const label = parts.find(o => o.text === name);
            return [bounds(face), bounds(bg), bounds(label), parts.indexOf(bg) < parts.indexOf(face)];
        });
        return {size:[bar.width, bar.height], bottom:(scene.H - 8 - box.top) / unit,
                empty:images('partyVacant').length, locks:images('partyLocked').map(bounds), scenes:images('partyScene').length, crew};
    }""")
    # 두 명을 채우면 나머지 세 칸에는 자물쇠만 보인다.
    assert layout['size'] == [448 * 8, 96 * 8] and layout['scenes'] == 2, layout
    assert layout['empty'] == 0 and len(layout['locks']) == 3, layout
    for i, (x, *_) in enumerate(layout['locks'], start=2):
        assert abs(x - (56 + 84 * i)) <= 1, layout
    for i, (face, bg, label, behind) in enumerate(layout['crew']):
        assert behind and all(abs(b[0] - (56 + 84 * i)) <= 1 for b in (face, bg, label)), layout
        assert abs(face[3] - face[4]) < .1 and face[3] <= bg[3] <= 70.1, layout
        assert 12 <= bg[1] <= face[1] < face[2] <= bg[2] <= 81.1, layout
        assert 96 <= label[1] < label[2] <= layout['bottom'] and label[3] < 84, layout

    controls.get_by_text('전투', exact=True).evaluate('b=>b.click()')
    for staff_id, name, skill in [('wizard', '늙은 마법사', '깜빡한 주문'), ('idol', '아이돌', '응원가')]:
        expect(controls.get_by_role('button', name=name+' 전투 스킬')).to_be_enabled()
        x, y = page.evaluate("""id => {
            const scene = partyGame.scene.getScene('Battle'), pic = scene.allySlots.get(id).pic;
            const rect = partyGame.canvas.getBoundingClientRect();
            return [rect.left + pic.x * rect.width / scene.W, rect.top + pic.y * rect.height / scene.H];
        }""", staff_id)
        page.touchscreen.tap(x, y)
        tip = page.get_by_role('tooltip')
        expect(page.locator('#layer')).to_be_hidden()
        expect(tip.locator('strong')).to_have_text(name)
        expect(tip.locator('.shift-skill b')).to_have_text([skill])
        tip.locator('strong').tap()
        expect(tip).to_be_visible()
        page.touchscreen.tap(x, y)
        expect(tip).to_have_count(0)
        page.touchscreen.tap(x, y)
        expect(tip).to_be_visible()
        page.touchscreen.tap(300, 300)
        expect(tip).to_have_count(0)
    expect(controls.get_by_text('턴 넘기기', exact=True)).to_be_enabled()
    ctx.close()


def check_staff_navigation(browser, url):
    """명단 양끝의 화살표로 한 칸씩 넘기며 첫 직원과 마지막 직원도 가운데에 놓인다."""
    staff = {k: {} for k in ('knight', 'wizard', 'h001', 'novice', 'ghost', 'punk', 'fan', 'granny')}
    ctx, page, _ = open_ticket_page(browser, url, inn=8, staff=staff, yardGuide='read')
    page.locator('#tabs [data-tab=staff]').tap()
    book = page.locator('#view .team-book')
    cards = book.locator('.team-list button')
    expect(cards).to_have_count(8)
    expect(book.locator('[data-staff=up], [data-staff=down]')).to_have_count(0)
    prev = book.locator('[data-staff=rail-prev]')
    next_btn = book.locator('[data-staff=rail-next]')
    expect(prev).to_be_visible()
    expect(next_btn).to_be_visible()

    def selected(i):
        card = cards.nth(i)
        expect(card).to_have_attribute('aria-pressed', 'true')
        expect(card).to_be_in_viewport()
        expect(book.locator('.crew-name')).to_have_text(card.get_attribute('aria-label').split(', ')[0])
        assert card.evaluate('''el => {
            const box = el.getBoundingClientRect(), area = el.closest('.staff-strip').getBoundingClientRect();
            return Math.abs(box.left + box.right - area.left - area.right) < 1;
        }''')

    selected(0)
    prev.tap()
    selected(7)
    next_btn.tap()
    selected(0)
    cards.nth(2).tap()
    selected(2)
    cards.first.tap()
    selected(0)
    cards.first.focus()
    page.keyboard.press('ArrowLeft')
    selected(7)
    expect(cards.last).to_be_focused()
    page.keyboard.press('Shift+ArrowRight')
    selected(7)
    page.keyboard.press('ArrowRight')
    selected(0)

    touch = ctx.new_cdp_session(page)
    box = book.locator('.staff-scene').bounding_box()
    x, y = box['x'] + box['width']/2, box['y'] + box['height']*.45

    def swipe(dx, dy=0):
        for kind, points in [('touchStart', [dict(x=x, y=y)]), ('touchMove', [dict(x=x+dx, y=y+dy)]),
                             ('touchEnd', [])]:
            touch.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': points})

    swipe(-110)
    selected(1)
    swipe(-20)
    selected(1)
    swipe(40, 90)
    selected(1)
    swipe(110)
    selected(0)
    page.locator('.top-action[data-act=settings]').tap()
    expect(page.locator('#layer')).to_be_visible()
    page.keyboard.press('ArrowRight')
    selected(0)
    ctx.close()


def check_staff_grade_marks(browser, url):
    """책갈피는 보유 직원만 거르고 명단 이동과 진화 후에도 선택한 등급을 유지한다."""
    staff = {key: {} for key in ('wizard', 'idol', 'hacker', 'hero1', 'bloom')}
    staff['dusk'] = dict(place='농장', pieces=120)
    ctx, page, _ = open_ticket_page(browser, url, inn=8, yardGuide='read', staff=staff, farmLevel=1)
    page.locator('#tabs [data-tab=staff]').tap()
    book = page.locator('#view .team-book')
    marks = book.get_by_role('group', name='직원 등급')
    expect(marks.locator('button')).to_have_text(['전체', '일반', '고급', '영웅', '전설', '레전드'])
    cards = book.locator('.team-list button')

    def check_visual_order():
        order = cards.evaluate_all("""els=>els.sort((a,b)=>
            a.getBoundingClientRect().left-b.getBoundingClientRect().left).map(el=>el.dataset.staff)""")
        assert order == ['pick-dusk', 'pick-bloom', 'pick-hero1', 'pick-hacker', 'pick-idol', 'pick-wizard'], order

    check_visual_order()

    def choose(grade, count):
        mark = marks.get_by_role('button', name=grade, exact=True)
        mark.tap()
        expect(mark).to_have_attribute('aria-pressed', 'true')
        expect(cards).to_have_count(count)
        if grade != '전체':
            expect(book.locator('.staff-identity .crew-grade')).to_have_text(grade)
            assert all(grade in label.split(', ') for label in cards.evaluate_all('els=>els.map(e=>e.ariaLabel)'))

    for grade in ('일반', '영웅', '전설'):
        choose(grade, 1)
    choose('고급', 2)
    book.locator('[data-staff=rail-next]').tap()
    expect(book.locator('[data-staff=pick-idol]')).to_have_attribute('aria-pressed', 'true')
    choose('전체', 6)
    check_visual_order()
    expect(book.locator('[data-staff=pick-idol]')).to_have_attribute('aria-pressed', 'true')
    choose('레전드', 1)
    expect(book.locator('.staff-work')).to_have_text('농장 근무중...')
    expect(book.locator('.staff-strip em')).to_have_count(0)
    expect(book.locator('.staff-strip')).not_to_contain_text('농장')
    expect(book.locator('[data-staff=pick-dusk]')).not_to_have_accessible_name(re.compile('농장'))
    for width, height in [(800, 500), (800, 501), (960, 600), (1280, 800)]:
        page.set_viewport_size(dict(width=width, height=height))
        assert book.evaluate("""el=>{
            const box=selector=>el.querySelector(selector).getBoundingClientRect();
            const room=el.querySelector('.team-page'), row=box('.staff-marks');
            const range=document.createRange(), work=box('.staff-work');
            const label=el.querySelector('.staff-work span'), dot=getComputedStyle(label,'::before');
            range.selectNodeContents(label);
            const text=range.getBoundingClientRect();
            return room.scrollHeight<=room.clientHeight+1 && room.scrollWidth<=room.clientWidth+1
                && dot.backgroundColor==='rgb(114, 243, 177)' && parseFloat(dot.width)>0
                && range.getClientRects().length===1 && Math.abs(text.x+text.width/2-work.x-work.width/2)<1
                && Math.abs(text.y+text.height/2-work.y-work.height/2)<2
                && box('.staff-work').bottom<=box('.staff-upgrade button').top
                && box('.staff-upgrade button').bottom<=row.top && row.bottom<=box('.staff-strip').top
                && [...el.querySelectorAll('.staff-marks button')].every(b=>
                    b.offsetHeight>=44 && b.offsetWidth>=44 && b.scrollWidth<=b.clientWidth+1);
        }"""), (width, height)
    book.locator('[data-staff=evolve]').tap()
    expect(book.locator('.staff-rank .crew-star.lit')).to_have_count(2)
    expect(marks.locator('[aria-pressed=true]')).to_have_text('레전드')
    expect(cards).to_have_count(1)
    ctx.close()


def check_staff_facilities(browser, url):
    """시설에서만 배치·이동·해제하고, 직원 탭과 재접속 후에도 같은 상태를 본다."""
    ctx, page, _ = open_ticket_page(browser, url, inn=8, yardGuide='read',
                                   staff={k: {'star': 2 if k in ('bloom', 'dusk', 'hero3') else 1}
                                          for k in ('idol', 'wizard', 'h001', 'dusk', 'bloom', 'hero1', 'hero3', 'hunter')},
                                   farmLevel=1, restaurantBuilt=True, restaurantLevel=2,
                                   hotSpringLevel=3, saunaLevel=2)
    colors = staff_grade_colors(page)
    modal = page.locator('#facility-popup')
    opener = page.locator('#layer .shift-open')

    def open_shift(site):
        page.locator('#tabs [data-tab=inn]').tap()
        if site == 'farm':
            page.locator('[data-act=yard-switch]').tap()
        page.locator(f'#world [data-act="{site}"]').tap()
        expect(page.locator('#layer header .shift-open, #layer .top .shift-open, #layer .mm-head .shift-open')).to_have_count(0)
        expect(opener).to_have_count(1)
        expect(opener).to_have_text('직원 배치')
        expect(opener).to_have_class(re.compile(r'\bprimary\b'))
        page.evaluate('document.fonts.ready')
        button = opener.bounding_box()
        assert button['height'] >= 44 and 110 <= button['width'] <= 128
        assert opener.evaluate('''el => {
            const style = getComputedStyle(el), icon = getComputedStyle(el, '::before');
            return style.fontSize === '16px' && icon.width === '18px' && icon.height === '18px'
                && style.paddingInlineStart === '16px' && style.paddingInlineEnd === '16px'
                && el.scrollWidth <= el.clientWidth + 1;
        }''')
        if site in ('hot-spring', 'sauna'):
            expect(page.locator('#layer .inn-stats + .shift-open')).to_have_count(1)
            duration = page.locator('#layer .inn-stats > div:last-child dt')
            expect(duration).to_have_text('이용 시간')
            label = duration.bounding_box()
            assert abs(button['x'] - label['x']) <= 1 and button['width'] >= label['width']
            assert button['y'] >= label['y'] + label['height']
        elif site == 'restaurant':
            expect(page.locator('.rh-facility .rh-stat + .shift-open')).to_have_count(1)
        else:
            expect(page.locator('.mm-footer .mm-summary + .shift-open')).to_have_count(1)
        opener.tap()
        expect(modal).to_be_visible()
        assert modal.evaluate('e=>e.scrollWidth<=e.clientWidth+1')
        assert modal.evaluate('''e=>{
            const box=e.getBoundingClientRect();
            return box.top>=document.querySelector('#top').getBoundingClientRect().bottom-1
                && box.bottom<=document.querySelector('#tabs').getBoundingClientRect().top+1;
        }''')

        assert modal.locator('.shift-row').evaluate_all("""rows=>rows.every(row=>{
            const [face,name,skills,button]=Array.from(row.children,c=>c.getBoundingClientRect());
            const icons=row.querySelectorAll('.shift-skill img');
            return icons.length && name.right<=skills.left && skills.right<=button.left
                && row.scrollWidth<=row.clientWidth+1 && button.height>=44;
        })""")

    def close_shift():
        modal.locator('[data-act=facility-close]').tap()
        expect(modal).to_have_count(0)
        page.locator('#layer .cross,#layer .inn-close,#layer .mm-close').first.tap()
        expect(page.locator('#layer')).to_be_hidden()

    def shift(key):
        return modal.locator(f'[data-shift="{key}"]')

    def skills(key):
        return shift('place-' + key).locator('..').locator('.shift-skill')

    def name_color(key, grade):
        expect(shift('place-' + key).locator('..').locator('strong')).to_have_css('color', colors[grade])

    def status(key, place):
        page.locator('#tabs [data-tab=staff]').tap()
        card = page.locator(f'[data-staff=pick-{key}]')
        grade = card.get_attribute('aria-label').split(', ')[1]
        page.get_by_role('group', name='직원 등급').get_by_role('button', name=grade, exact=True).tap()
        card.tap()
        if place:
            expect(page.locator('.staff-work')).to_have_text(place + ' 근무중...')
        else:
            expect(page.locator('.staff-work')).to_have_count(0)

    open_shift('restaurant')
    expect(shift('place-dusk')).to_have_count(0)
    name_color('wizard', '일반')
    name_color('hero1', '영웅')
    name_color('bloom', '전설')
    expect(skills('idol')).to_contain_text('요리 판매가 2% 증가')
    expect(skills('hunter')).to_contain_text('고기 요리 판매가 3% 증가')
    expect(skills('bloom').locator('b')).to_have_text(['MSG 추가', '자연의 맛'])
    expect(skills('hero1').locator('b')).to_have_text(['맛보기 담당'])
    shift('place-idol').tap()
    expect(modal.locator('.shift-row')).to_have_count(1)
    expect(shift('place-wizard')).to_have_count(0)
    expect(shift('place-idol')).to_have_text('해제')
    name_color('idol', '고급')
    expect(modal.locator('.shift-tools h3')).to_have_text('근무 중 1 / 1명')
    shift('auto').tap()
    expect(shift('toggle')).to_be_disabled()
    shift('back').tap()
    close_shift()
    status('idol', '식당')
    open_shift('sauna')
    expect(shift('auto')).to_have_count(0)
    expect(shift('place-idol')).to_have_text('이동')
    expect(shift('place-idol').locator('..').locator('.crew-stars + strong')).to_have_text('아이돌')
    expect(skills('idol')).to_contain_text('이용료 10분당 2골드 증가')
    expect(skills('idol')).not_to_contain_text('판매가')
    shift('place-idol').tap()
    close_shift()
    status('idol', '찜질방')
    open_shift('restaurant')
    expect(modal.locator('.shift-tools h3')).to_have_text('근무 중 0 / 1명')
    shift('place-bloom').tap()
    shift('auto').tap()
    expect(modal.locator('.shift-tools h3')).to_have_text('자동 요리 설정')
    shift('toggle').tap()
    expect(shift('toggle')).to_have_attribute('aria-pressed', 'true')
    close_shift()
    open_shift('hot-spring')
    expect(shift('auto')).to_have_count(0)
    expect(shift('place-hero1')).to_have_count(0)
    expect(skills('hero3').locator('b')).to_have_text(['조약돌 지압탕'])
    shift('place-h001').tap()
    expect(skills('h001')).to_contain_text('이용료 10분당 1골드 증가')
    expect(opener).to_have_text('직원 배치')
    expect(shift('place-h001')).to_have_text('해제')
    expect(shift('place-hero3')).to_have_count(0)
    shift('place-h001').tap()
    expect(shift('place-hero3')).to_have_text('배치')
    expect(shift('place-hero1')).to_have_count(0)
    shift('place-h001').tap()
    close_shift()
    status('h001', '온천')
    open_shift('farm')
    name_color('dusk', '레전드')
    expect(skills('hero3').locator('b')).to_have_text(['이상한 거 찾았다'])
    expect(skills('bloom').locator('b')).to_have_text(['파종', '영양제 살포'])
    expect(skills('dusk')).to_contain_text(['밤에 심은 작물의 생산량 3배', '밤에 심은 작물의 성장 시간 30% 감소'])
    expect(skills('hunter')).to_contain_text('작물 성장 시간 6% 감소')
    expect(skills('hunter')).not_to_contain_text('판매가')
    shift('place-dusk').tap()
    shift('auto').tap()
    expect(modal.locator('.shift-tools h3')).to_have_text('자동 심기 설정')
    shift('toggle').tap()
    shift('grade-희귀').tap()
    shift('item-seed:일반').tap()
    close_shift()
    page.reload()
    expect(page.locator('#test-profile')).to_have_text('테스트 · Codex')
    expect(page.locator('#loading')).to_be_hidden(timeout=30000)
    status('dusk', '농장')
    open_shift('farm')
    shift('auto').tap()
    expect(shift('toggle')).to_have_attribute('aria-pressed', 'true')
    expect(shift('grade-희귀')).to_have_attribute('aria-pressed', 'true')
    expect(shift('item-seed:일반')).to_have_attribute('aria-pressed', 'false')
    shift('back').tap()
    expect(skills('dusk')).to_contain_text(['밤에 심은 작물의 생산량 3배', '밤에 심은 작물의 성장 시간 30% 감소'])
    shift('place-dusk').tap()
    close_shift()
    status('dusk', None)
    ctx.close()


def check_staff_looks(browser, url):
    """직원 정보에서 성급별 초상화와 대기·시설별 근무 동작을 확인한다."""
    staff = {'knight': ['농장'], 'wizard': ['식당'],
             'h001': ['온천'], 'novice': ['찜질방'], 'ghost': ['농장'],
             'punk': ['식당'], 'fan': ['찜질방'], 'granny': ['온천'], 'hunter': ['식당', '농장'],
             'wolf': ['온천', '찜질방'], 'chemist': ['농장', '온천'],
             'pirate': ['식당'], 'bear': ['찜질방'], 'trainer': ['식당', '농장'],
             'hacker': ['온천', '찜질방'], 'idol': ['식당', '찜질방'],
             'hero1': ['식당', '온천'], 'hero2': ['농장', '찜질방'],
             'hero3': ['농장', '온천'], 'hero4': ['식당', '찜질방'],
             'bloom': ['식당', '농장'], 'dusk': ['농장']}
    poses = {'식당': 'restaurant', '농장': 'farm', '온천': 'onsen', '찜질방': 'sauna'}

    def change_place(member, place):
        # 시설에서 배치를 바꾸고 직원 탭으로 돌아와 같은 직원을 다시 선택한다.
        page.evaluate('''([member, site]) => {
            const click = selector => document.querySelector(selector).click();
            click('#tabs [data-tab=inn]');
            if (site === 'farm') click('[data-act=yard-switch]');
            click('#world [data-act=' + site + ']');
            click('#layer .shift-open');
            click('#facility-popup [data-shift="place-' + member + '"]');
            click('[data-act=facility-close]');
            click('#layer .mm-close, #layer .cross, #layer .inn-close');
            click('#tabs [data-tab=staff]');
            click('[data-staff="pick-' + member + '"]');
        }''', [member, 'hot-spring' if place == '온천' else poses[place]])

    ctx, page, _ = open_ticket_page(browser, url, inn=8, yardGuide='read', farmLevel=1, restaurantBuilt=True,
                                    restaurantLevel=2, hotSpringLevel=3, saunaLevel=2,
                                    staff={key: {'pieces': 120, 'star': 1} for key in staff})
    # 실제로 그린 원본 좌표가 한 칸을 벗어나거나, 첫 프레임에 멈추는 경우를 잡는다.
    page.evaluate("""() => {
        const draw = CanvasRenderingContext2D.prototype.drawImage;
        CanvasRenderingContext2D.prototype.drawImage = function(image, ...args) {
            const c = this.canvas;
            if (c.classList.contains('crew-art')) {
                const [x,y,w,h,dx,dy,dw,dh] = args;
                if (image.naturalWidth !== 2560 || image.naturalHeight !== 1536 ||
                    !image.src.endsWith(c.dataset.sheet) || x%256 || y%256 || x<0 || y<0 ||
                    x>=2560 || y>=1536 || dx!==0 || dy!==0 ||
                    ![w,h,dw,dh,c.width,c.height].every(n=>n===256)) c.dataset.invalid = 'true';
                c.frames ??= new Set();
                c.frames.add(x + ',' + y);
            }
            return draw.call(this, image, ...args);
        };
    }""")

    def check_motion(key, pose, star):
        expect(art).to_have_attribute('data-sheet', asset_url(f'img/staff-info/{key}_{pose}_{star}star.webp'))
        page.wait_for_function("() => document.querySelector('.crew-art')?.frames?.size >= 2", timeout=8000)
        assert not art.get_attribute('data-invalid'), (key, pose, star)

    # 기본 테스트 환경은 동작을 줄이므로 근무 모션 검사에서만 재생을 켠다.
    page.emulate_media(reduced_motion='no-preference')
    page.locator('#tabs [data-tab="staff"]').tap()
    art = page.locator('.crew-art')
    strip = page.locator('.staff-strip')
    expect(strip.locator('img')).to_have_count(22)
    # 이동 중에는 명단만 움직이고 가운데 금테와 양쪽 화살표는 그대로다.
    for direction, target, sign in [('next', 'bloom', 1), ('prev', 'dusk', -1)]:
        assert strip.evaluate('''(strip, [direction, target, sign]) => {
            const arrow = () => strip.querySelector('[data-staff=rail-' + direction + ']');
            const x = arrow().getBoundingClientRect().x;
            arrow().click();
            const belt = document.querySelector('.staff-belt');
            const movement = belt.getAnimations()[0];
            movement.pause();
            const card = belt.querySelector('[aria-pressed=true]');
            const center = el => {const b = el.getBoundingClientRect(); return b.left + b.width / 2};
            const frame = center(belt.parentElement);
            movement.currentTime = 0;
            const start = center(card);
            movement.currentTime = movement.effect.getTiming().duration / 2;
            const mid = center(card);
            movement.finish();
            return card.dataset.staff === 'pick-' + target && sign * (start-mid) > 0 && sign * (mid-frame) > 0
                && Math.abs(center(card) - frame) < .5 && x === document.querySelector('[data-staff=rail-' + direction + ']').getBoundingClientRect().x;
        }''', [direction, target, sign])
    colors = staff_grade_colors(page)
    scene = page.locator('.staff-scene')
    expect(scene).to_have_css('background-image', 'none')
    # 오른쪽 두 판의 나뭇결과 금테가 같고 위아래 선이 전신 칸과 이어진다.
    assert page.locator('.staff-profile').evaluate('''profile => {
        const box = selector => profile.querySelector(selector).getBoundingClientRect();
        const scene = box('.staff-scene'), stats = box('.staff-stats');
        const details = box('.staff-details');
        const upper = getComputedStyle(profile.querySelector('.staff-stats'));
        const lower = getComputedStyle(profile.querySelector('.staff-details'));
        const label = box('.staff-level .crew-line'), bar = box('.staff-level progress');
        return Math.abs(stats.top - scene.top) < .5 && Math.abs(stats.left - scene.right) < .5
            && Math.abs(details.top - stats.bottom) < .5 && Math.abs(details.bottom - scene.bottom) < .5
            && details.left === stats.left && details.right === stats.right
            && upper.backgroundImage !== 'none' && upper.backgroundImage === lower.backgroundImage
            && upper.boxShadow !== 'none' && upper.boxShadow === lower.boxShadow
            && label.bottom < bar.top && bar.bottom < stats.bottom
            && Math.abs(bar.left - label.left) < .5 && Math.abs(bar.right - label.right) < .5;
    }''')
    # 작은 화면에서도 별과 조각 바는 떨어져 있고 아이콘이 첫 조각을 덮지 않는다.
    assert scene.evaluate('''scene => {
        const box = selector => scene.querySelector(selector).getBoundingClientRect();
        const bar = box('.staff-shards .staff-track');
        const icon = box('.staff-shards .currency-icon');
        return bar.top - box('.staff-rank .crew-stars').bottom >= 10
            && bar.left - icon.right >= 6 && bar.left - icon.right <= 10
            && icon.left >= scene.getBoundingClientRect().left
            && Math.max(bar.bottom, icon.bottom) <= scene.getBoundingClientRect().bottom;
    }''')
    shard = scene.locator('.staff-shards img')
    expect(shard).to_have_js_property('naturalWidth', 256)
    expect(shard).to_have_js_property('naturalHeight', 256)
    badge = scene.locator('.staff-identity .crew-grade')
    # 등급색은 글자에만 쓰고, 나무패 바깥으로 색 줄이 비치지 않게 한다.
    expect(badge).to_have_css('box-shadow', 'none')
    for key, places in staff.items():
        card = page.locator(f'[data-staff="pick-{key}"]')
        # 22명 중 현재 화면 밖의 직원까지 순회한다.
        card.evaluate('b => b.click()')
        expect(card).to_be_in_viewport()
        color = colors[badge.text_content()]
        expect(badge).to_have_css('color', color)
        expect(card).to_have_css('border-left-color', color)
        assert badge.evaluate('''el => {
            const badge = el.getBoundingClientRect();
            const name = el.parentElement.querySelector('.crew-name').getBoundingClientRect();
            return el.scrollWidth <= el.clientWidth && badge.right < name.left
                && name.right <= el.parentElement.getBoundingClientRect().right + 1;
        }'''), key
        for star in (1, 2, 3):
            if star > 1:
                evolve = page.get_by_role('button', name=f'{star}성 진화', exact=True)
                expect(evolve.locator('.evolve-stars .crew-star')).to_have_count(star)
                evolve.tap()
            if star == 3:
                expect(page.locator('.staff-upgrade .crew-last')).to_have_text('최종 진화')
                expect(page.locator('.staff-upgrade button')).to_have_count(0)
            upgrade = page.locator('.staff-upgrade')
            expect(upgrade).to_have_text('최종 진화' if star == 3 else f'{star+1}성 진화')
            assert upgrade.evaluate('''row => {
                const outer = row.getBoundingClientRect(), inner = row.firstElementChild.getBoundingClientRect();
                return Math.abs((outer.left + outer.right - inner.left - inner.right) / 2) < .5;
            }'''), (key, star)
            expect(page.locator('.staff-rank .crew-star.lit')).to_have_count(star)
            expect(shard).to_have_attribute('src', asset_url('img/shop/icon-piece.webp'))
            expect(page.locator('.staff-shards .staff-meter')).to_have_attribute('data-need', str([20, 100, 0][star-1]))
            expect(card.locator('img')).to_have_attribute('src', asset_url(f'img/staff-info/{key}_portrait_{star}star.webp'))
            check_motion(key, 'idle', star)
            unlock_at_two = {'hero1': '온천', 'hero2': '찜질방', 'hero3': '농장', 'hero4': '찜질방'}
            available = [place for place in places if star >= 2 or unlock_at_two.get(key) != place]
            for place in available:
                change_place(key, place)
                expect(page.locator('.staff-work')).to_have_text(place + ' 근무중...')
                check_motion(key, poses[place], star)
            change_place(key, available[-1])
            expect(page.locator('.staff-work')).to_have_count(0)
            expect(art).to_have_attribute('data-sheet', asset_url(f'img/staff-info/{key}_idle_{star}star.webp'))
    ctx.close()


def check_staff_draw(browser, url):
    """직원 뽑기의 기본 해금과 티켓 조건, 실제 명단 추첨과 중복 조각을 확인한다."""
    def open_staff(**extra):
        opened = open_ticket_page(browser, url, **extra)
        page = opened[1]
        page.locator('#tabs [data-tab="shop"]').tap()
        for tab in ('costume', 'staff'):
            page.locator(f'[data-act="shop-tab"][data-id="{tab}"]').tap()
            pane = page.locator(f'.shop2-gacha[data-id="{tab}"]')
            expect(pane.locator('.shop2-pull')).to_have_count(2)
            expect(pane.locator('[data-act="staff-book"], [data-act="wardrobe"]')).to_have_count(0)
        return opened[0], page

    def enable_motion(page):
        page.emulate_media(reduced_motion='no-preference')
        # 브라우저가 환경설정 변경을 게임에 전달한 뒤 뽑기를 누른다.
        page.wait_for_function("!matchMedia('(prefers-reduced-motion: reduce)').matches")

    def watch_warmup(page):
        page.evaluate("""() => {
            const counts = window.staffWarmup = {painted:0, visible:0};
            const original = CanvasRenderingContext2D.prototype.setTransform;
            CanvasRenderingContext2D.prototype.setTransform = function(...args) {
                const canvas = this.canvas;
                if (canvas.closest('.staff-show[data-state="loading"]')) {
                    counts.painted++;
                    if (canvas.getClientRects().length && getComputedStyle(canvas).visibility === 'visible') counts.visible++;
                }
                return original.apply(this, args);
            };
        }""")

    def check_first_scene(page):
        counts = page.evaluate('window.staffWarmup')
        assert counts['painted'] > 1 and counts['visible'] == 0, counts
        expect(page.locator('.staff-show canvas')).to_be_visible()

    def shard_styles(bars):
        # 직원 탭과 뽑기에서 빈 바·진화 가능·최고 성급 모두 같은 결정 무늬와 색을 쓴다.
        return bars.evaluate_all('''bars => bars.map(bar => {
            const fill = bar.querySelector('i'), track = getComputedStyle(bar);
            return [track.backgroundImage, track.color, getComputedStyle(fill).backgroundImage,
                    getComputedStyle(fill, '::before').backgroundImage];
        })''')

    def saved(page):
        return page.evaluate("JSON.parse(localStorage.getItem('test:codex:dev:moonlight-inn-v1'))")

    ctx, page = open_staff(innTickets=2, inn=8, staffTrial=False, yardGuide="read")
    expect(page.locator('#tabs [data-tab="staff"]')).to_be_enabled()
    expect(page.locator('#tabs [data-tab="staff"]')).to_have_text("직원")
    expect(page.locator('[data-act="staff-draw"][data-i="1"]')).to_be_enabled()
    expect(page.locator('[data-act="staff-draw"][data-i="10"]')).to_be_disabled()
    expect(page.locator('.draw-name')).to_have_text('볼드모트')
    colors = staff_grade_colors(page)
    expect(page.locator('.draw-rank')).to_have_css('color', colors['레전드'])
    expect(page.locator('.staff-summon .draw-panel')).to_have_attribute('src', asset_url('img/shop/feature/dusk-summon.webp'))
    expect(page.locator('.draw-stand canvas')).to_have_attribute('data-src', asset_url('img/staff-info/dusk_stand_1star.webp'))
    # 동작 줄이기에서는 영상 파일을 요청하지 않는다. 재생을 막아도 배경과 뽑기 버튼은 그대로 쓴다.
    movie = page.locator('.staff-summon video')
    assert movie.evaluate("v => !v.src && v.paused && v.loop && v.muted && v.playsInline")
    page.route('**/dusk-summon.mp4*', lambda route: route.abort())
    enable_motion(page)
    expect(movie).to_have_attribute('src', asset_url('img/shop/feature/dusk-summon.mp4'))
    page.wait_for_function("() => document.querySelector('.staff-summon video').error !== null")
    expect(movie).to_have_css('opacity', '0')
    assert page.locator('.staff-summon .draw-panel').evaluate("img => img.naturalWidth === 1920")
    page.locator('[data-act="staff-rates"]').tap()
    expect(page.locator('.costume-rates tbody tr')).to_have_text(['일반70%', '고급20.5%', '영웅7%', '전설1.5%', '레전드1%'])
    ctx.close()

    ctx, page = open_staff(innTickets=2, inn=3, yardGuide='read')
    page.locator('#tabs [data-tab="staff"]').tap()
    expect(page.locator('#view .team-book')).to_have_accessible_name('직원')
    expect(page.locator('#layer')).to_be_hidden()
    page.locator('#tabs [data-tab="shop"]').tap()
    expect(page.locator('#tabs [data-tab="shop"]')).to_have_attribute('aria-current', 'page')
    draw = page.locator('[data-act="staff-draw"][data-i="1"]')
    dialog = page.get_by_role('dialog', name='뽑기 결과')
    show, skip = dialog.locator('.staff-show'), dialog.get_by_role('button', name='건너뛰기', exact=True)
    # 첫 번째는 동작 줄이기라 바로 결과가 나오고, 두 번째는 연출을 보다가 건너뛴다.
    singles = []
    for left, pieces in ((1, 0), (0, 10)):
        if pieces:
            enable_motion(page)
            watch_warmup(page)
        expect(draw).to_be_enabled()
        draw.evaluate("b => { const r=Math.random; Math.random=()=>0; try{b.click();}finally{Math.random=r;} }")
        # 결과는 연출보다 먼저 저장한다.
        assert (saved(page)["innTickets"], saved(page)["staff"]["knight"]["pieces"]) == (left, pieces)
        if pieces:
            expect(show).to_have_attribute('data-state', 'playing', timeout=15000)
            check_first_scene(page)
            expect(dialog.locator('.staff-card')).to_be_hidden()
            assert show.evaluate("e => e.offsetWidth === innerWidth && e.offsetHeight === innerHeight")
            skip.tap()
        expect(show).to_have_attribute('data-state', 'result', timeout=15000)
        expect(skip).to_be_hidden()
        expect(dialog.locator('.staff-grade')).to_have_text('일반등급')
        expect(dialog.locator('.staff-grade b')).to_have_css('color', colors['일반'])
        expect(dialog.locator('.draw-name')).to_have_text(re.compile(r'^버려진\s*기사$'))
        expect(dialog.locator('.draw-name')).to_have_css('font-family', re.compile('^InnDisplay'))
        expect(dialog.locator('.staff-pieces')).to_have_text(['조각 +10'] if pieces else [])
        if pieces:
            # 조각은 무대에 쏟아졌다가 하나씩 모이고, 다 모이면 숫자가 전체 개수와 같다.
            expect(dialog.locator('.staff-pieces img')).to_have_attribute('src', asset_url('img/shop/icon-piece.webp'))
            expect(dialog.locator('.staff-pieces.counting')).to_have_count(1)
            expect(dialog.locator('.staff-pieces:not(.counting) b[data-got="10"]')).to_have_count(1, timeout=8000)
        expect(dialog.locator('.staff-track')).to_have_text(f'{pieces} / 20')
        singles.extend(shard_styles(dialog.locator('.staff-track')))
        page.wait_for_timeout(1200 if pieces else 200)
        dialog.get_by_role('button', name='확인', exact=True).tap()
        expect(dialog).to_have_count(0)
        expect(page.locator('[data-shop-balance="innTickets"]')).to_have_text(str(left))
    expect(draw).to_be_disabled()
    page.locator('#tabs [data-tab="staff"]').tap()
    profile = shard_styles(page.locator('.staff-shards .staff-track'))
    assert len(profile) == 1 and 'conic-gradient' in profile[0][3]
    assert singles == profile * 2
    ctx.close()

    # 동작 줄이기에서는 바로 열 칸을 보여 준다. 같은 직원도 그때까지 얻은 조각 수를 표시한다.
    ctx, page = open_staff(inn=8, innTickets=10, yardGuide='read', staff={
        'knight': {'pieces': 90, 'star': 2}, 'hunter': {'pieces': 90, 'star': 2}, 'ghost': {'star': 3}})
    ten = page.locator('[data-act="staff-draw"][data-i="10"]')
    expect(ten).to_be_enabled()
    ten.evaluate('''b => {
        const rolls=[0,.01,.81,.1,0,.19,.94,.3,0,.01,0,.30,0,.55,.98,.53,.01,.19,.9998,.1];
        const r=Math.random; Math.random=()=>rolls.length?rolls.shift():r();
        try{b.click();}finally{Math.random=r;}
    }''')
    cards = page.locator('.staff-award li')
    expect(cards).to_have_count(10)
    expect(cards.locator('img[alt$="신규"]')).to_have_count(5)
    expect(cards.locator('img[src*="knight_stand_1star.webp"]')).to_have_count(2)
    expect(cards.locator('img[src*="wizard_stand_1star.webp"]')).to_have_count(2)
    expect(cards.locator('img[src*="h001_stand_1star.webp"]')).to_have_count(1)
    expect(cards.locator('img[src*="hunter_stand_1star.webp"]')).to_have_count(1)
    expect(cards.locator('.staff-gain img[src*="img/shop/icon-piece.webp"]')).to_have_count(5)
    for key in ('bloom', 'dusk'):
        expect(cards.locator(f'img[src*="{key}_stand_1star.webp"]')).to_have_count(1)
    expect(cards.locator('img[src*="portrait"]')).to_have_count(0)
    expect(cards.locator('.staff-rarity, .staff-fresh')).to_have_count(0)
    expect(cards.first.locator('strong')).to_have_css('font-family', re.compile('^InnDisplay'))
    expect(cards.locator('.staff-gain')).to_have_text(['+10'] * 5)
    expect(cards.locator('.staff-track')).to_have_text([
        '100 / 100', '100 / 100', '0 / 20', '0 / 20', '110 / 100', '0 / 20', '10개', '0 / 20', '10 / 20', '0 / 20'])
    expect(cards.locator('.staff-meter[data-ready="true"]')).to_have_count(3)
    expect(cards.nth(6).locator('small')).to_have_text('최고 성급')
    assert shard_styles(cards.locator('.staff-track')) == profile * 10
    expect(page.locator('.staff-award-actions')).to_have_text('확인')
    assert cards.evaluate_all('''(items, colors) => {
        const box=items[0].closest('.sheet'), sheet=getComputedStyle(box);
        const gains=box.querySelectorAll('.staff-gain');
        // 빈 칸과 가득 찬 칸 모두 수량이 바 안의 같은 위치에 있어야 한다.
        const centered=items.every(li=>{
            const bar=li.querySelector('.staff-track'), r=bar.getBoundingClientRect();
            const fill=bar.querySelector('i').getBoundingClientRect(), label=bar.querySelector('span').getBoundingClientRect();
            const sparkle=getComputedStyle(bar, '::before'), meter=bar.parentElement.dataset;
            const lit=meter.ready==='true' || meter.need==='0';
            const room=fill.right-label.right;
            return (sparkle.content!=='none')===lit && (!lit || parseFloat(sparkle.width)<room) &&
                label.top>=fill.top-1 && label.bottom<=fill.bottom+1 &&
                Math.abs((label.left+label.right)-(r.left+r.right))<=2;
        });
        const glows=items.map(li=>getComputedStyle(li.querySelector('.staff-prize'),'::before').backgroundImage);
        return centered && sheet.borderImageSource==='none' && sheet.backgroundImage==='none' &&
            sheet.backgroundColor==='rgba(0, 0, 0, 0)' && box.scrollWidth<=box.clientWidth+1 &&
            [...gains].every(el=>getComputedStyle(el).backgroundColor==='rgba(0, 0, 0, 0)') &&
            glows.every((g,i)=>{
                const grade=items[i].querySelector('.staff-prize>img').alt.split(' ')[0];
                return g.includes('radial-gradient') && g.includes(colors[grade]);
            }) && new Set(glows).size===5;
    }''', colors)
    page.locator('.staff-award-actions button').tap()
    expect(ten).to_be_disabled()
    assert saved(page)['innTickets'] == 0 and saved(page)['staff']['knight']['pieces'] == 110
    ctx.close()

    # 10회는 공통 연출을 한 번만 보여 주고 바로 열 칸으로 넘어간다. 이미 받은 직원과 조각은 그대로다.
    ctx, page = open_staff(inn=8, innTickets=10, yardGuide='read')
    enable_motion(page)
    watch_warmup(page)
    page.locator('[data-act="staff-draw"][data-i="10"]').evaluate(
        "b => {const r=Math.random;Math.random=()=>0;try{b.click();}finally{Math.random=r;}}")
    expect(page.locator('.staff-show')).to_have_attribute('data-state', 'playing', timeout=15000)
    check_first_scene(page)
    assert saved(page)['innTickets'] == 0 and saved(page)['staff']['knight']['pieces'] == 90
    page.locator('.staff-skip').tap()
    expect(page.locator('.staff-new')).to_be_visible()
    expect(page.locator('.staff-next')).to_have_text('결과 보기')
    # 첫 직원의 이름표를 보여 준 뒤 열 칸의 결과로 자동 전환된다.
    expect(page.locator('.staff-award li .staff-track b')).to_have_text([str(10*i) for i in range(10)], timeout=15000)
    page.locator('.staff-award-actions button').tap()
    page.reload()
    expect(page.locator('#test-profile')).to_be_visible()
    assert saved(page)['innTickets'] == 0 and saved(page)['staff']['knight']['pieces'] == 90
    ctx.close()

    # 레전드가 둘이면 뽑힌 순서대로 둘 다 나온 뒤에 결과로 간다. 전체 건너뛰기는 어디서든 결과로 간다.
    ctx, page = open_staff(inn=8, innTickets=20, yardGuide='read')
    enable_motion(page)
    ten = page.locator('[data-act="staff-draw"][data-i="10"]')
    pull = '''b => {
        const rolls=[0,0,.9999,0,0,0,.94,0,.9999,0];
        const r=Math.random; Math.random=()=>rolls.length?rolls.shift():0;
        try{b.click();}finally{Math.random=r;}
    }'''
    ten.evaluate(pull)
    for more, gain in (('다음', []), ('결과 보기', ['조각 +10'])):
        expect(page.locator('.staff-show')).to_have_attribute('data-state', 'playing', timeout=15000)
        page.locator('.staff-skip').tap()
        # 자동으로 다음 카드로 넘어가기 전에 카드 찾기와 색상 확인을 한 번에 한다.
        result = page.wait_for_function("""() => {
            const el = document.querySelector('.staff-show[data-state=result] .staff-card');
            if (!el) return false;
            const grade = el.querySelector('.staff-grade'), next = el.querySelector('.staff-next');
            const info = [grade.textContent, getComputedStyle(grade.querySelector('b')).color,
                el.querySelector('.draw-name').textContent, [...el.querySelectorAll('.staff-pieces')].map(e=>e.textContent),
                next.textContent];
            next.click();
            return info;
        }""").json_value()
        assert result == ['레전드등급', colors['레전드'], '볼드모트', gain, more], result
    expect(page.locator('.staff-award li')).to_have_count(10)
    page.locator('.staff-award-actions button').tap()
    ten.evaluate(pull)
    expect(page.locator('.staff-show')).to_have_attribute('data-state', 'playing', timeout=15000)
    page.locator('.staff-skip-all').tap()
    expect(page.locator('.staff-award li')).to_have_count(10)
    ctx.close()

    # 티켓을 받으면 바로 뽑을 수 있다.
    ctx, page, _ = open_ticket_page(browser, url, innTickets=0)
    page.locator('#tabs [data-tab="shop"]').tap()
    page.locator('[data-act="shop-tab"][data-id="staff"]').tap()
    expect(page.locator('.draw-name')).to_have_text('볼드모트')
    draw = page.locator('[data-act="staff-draw"][data-i="1"]')
    expect(draw).to_be_disabled()
    page.locator('[data-act="settings"]').first.tap()
    open_settings_page(page, "dev")
    page.locator('[data-act="dev-inn-tickets"]').tap()
    expect(page.locator('#dev-inn-tickets')).to_have_text('10')
    expect(draw).to_be_enabled()
    expect(page.locator('[data-act="dev-staff"]')).to_have_count(0)
    assert saved(page)['innTickets'] == 10
    # 레전드 확정 뽑기를 켜면 가장 흔한 숫자가 나와도 레전드다. 티켓은 평소처럼 쓴다.
    legend = page.locator('[data-act="dev-staff-legend"]')
    expect(legend).to_have_attribute('aria-checked', 'false')
    legend.tap()
    expect(legend).to_have_attribute('aria-checked', 'true')
    page.locator('#layer .inn-close').tap()
    expect(draw).to_be_enabled()
    draw.evaluate("b => {const r=Math.random;Math.random=()=>0;try{b.click();}finally{Math.random=r;}}")
    now = saved(page)
    assert (now['innTickets'], list(now['staff']), now['staffLegend']) == (9, ['dusk'], True)
    ctx.close()


def check_shop_grade_labels(browser, url):
    ctx, page, _ = open_ticket_page(browser, url, inn=7, yardGuide="read", farmLevel=1,
                                    gold=150, innTickets=0, costume={"tickets": 1, "pieces": 8})
    page.locator('#tabs [data-tab="shop"]').tap()
    # 뽑기는 1회와 여러 회의 전용 그림을 유지하고, 비용이 부족할 때만 회색으로 표시한다.
    for tab, costs in [('costume', (1, 5)), ('staff', (1, 10))]:
        page.locator(f'[data-act="shop-tab"][data-id="{tab}"]').tap()
        for cost, skin in zip(costs, ('one', 'multi')):
            pull = page.locator(f'[data-act="{tab}-draw"][data-i="{cost}"]')
            enough = tab == 'costume' and cost == 1
            expect(pull).to_be_enabled(enabled=enough)
            expect(pull).to_have_css('background-image', re.compile(rf'/draw/ready/star-{skin}\.webp\?h=[0-9a-f]{{8}}'))
            expect(pull).to_have_css('border-image-source', 'none')
            expect(pull).to_have_css('filter', re.compile('drop-shadow' if enough else 'grayscale'))

    # 일반 구매 버튼은 금색과 회색을 구분한다.
    def check_prices(can_afford):
        buttons = page.locator('.shop2-buy')
        expect(buttons).to_have_count(len(can_afford))
        for i, enough in enumerate(can_afford):
            button = buttons.nth(i)
            expect(button).to_be_enabled(enabled=enough)
            check_window_art(button, 'button-gold' if enough else 'button-disabled')

    for tab in ('ticket', 'cash', 'piece', 'seed'):
        page.locator(f'[data-act="shop-tab"][data-id="{tab}"]').tap()
        check_prices({'ticket': [False]*5, 'cash': [False, False], 'piece': [False, False],
                      'seed': [True, True, False, False]}[tab])
        assert page.locator('.shop2-tabs').evaluate("""menu => {
            const groups = Array.from(menu.children, g => g.getBoundingClientRect());
            return groups[0].top - menu.getBoundingClientRect().top <= 28 &&
                groups.every((r,i) => !i || (r.top >= groups[i-1].bottom && r.top - groups[i-1].bottom <= 20));
        }""")
        assert page.locator('.shop2-wallet, .shop2-wallet > span, .shop2-card-art').evaluate_all(
            """nodes => nodes.every(node => {
                const style = getComputedStyle(node);
                return style.backgroundImage === 'none' && style.borderWidth === '0px' && style.boxShadow === 'none';
            })""")
        expect(page.locator('.shop2-exchange img[data-item-bg]')).to_have_count(0)
    titles = page.locator('.shop2-card h3')
    expect(titles).to_have_text([grade + ' 미지의 씨앗' for grade in ('일반', '희귀', '레어', '고급')])
    assert titles.evaluate_all("""titles => titles.every(title => {
        const grade = title.textContent.split(' ')[0];
        const word = title.querySelector('[data-grade-fragment]');
        if (word) return word.textContent === grade && !!word.style.color;
        return Array.from(CSS.highlights.values()).some(mark => Array.from(mark).some(r =>
            r.startContainer === title.firstChild && r.startOffset === 0 && r.endOffset === grade.length));
    })""")
    ctx.close()


def check_piece_ticket(browser, url, captures=None):
    """두 상품은 모두 조각 10개가 들고 9개가 남으면 둘 다 잠긴다."""
    ctx, page, _ = open_ticket_page(browser, url, innTickets=2, costume={"tickets": 0, "pieces": 19})
    page.locator('#tabs [data-tab="shop"]').tap()
    page.locator('[data-act="shop-tab"][data-id="piece"]').tap()
    shelf = page.locator('.shop2-exchange[data-id="piece"]')
    expect(shelf.locator('h3')).to_have_text(['코스튬 뽑기권', '여관 티켓'])
    buy = page.locator('[data-act="piece-ticket"]')
    draw = shelf.locator('[data-act="costume-exchange"]')
    shard = asset_url('img/shop/icon-piece.webp')
    expect(page.locator('.shop2-wallet img[src*="icon-piece"]')).to_have_attribute('src', shard)
    for button, name in [(buy, '여관 티켓'), (draw, '코스튬 뽑기권')]:
        expect(button.locator('img')).to_have_attribute('src', shard)
        expect(button).to_have_text('×10')
        expect(button).to_have_accessible_name(f'{name} 1장 교환, 마법의 조각 10개')
        expect(button).to_be_enabled()
    for width, height in [(1000, 750), (1280, 800), (960, 600)]:
        page.set_viewport_size({"width": width, "height": height})
        expect(buy).to_be_in_viewport(ratio=1)
        assert buy.evaluate("b => b.offsetHeight >= 44 && document.documentElement.scrollWidth <= innerWidth")
    if captures:
        page.screenshot(path=captures / 'piece-before.png')
    wallet = page.locator('.shop2-top [data-shop-balance="innTickets"]')
    pieces = page.locator('.shop2-top [data-shop-balance="pieces"]')
    draw.tap()
    expect(page.locator('#exchange-confirm-title')).to_have_text('코스튬 뽑기권 1장 교환')
    expect(page.locator('[data-act="costume-confirm"] img')).to_have_attribute('src', shard)
    expect(page.locator('.shop-receipt')).to_have_text('보유 0장 → 1장')
    page.locator('#layer .sheet [data-act="close"]').tap()
    buy.tap()
    expect(page.locator('#exchange-confirm-title')).to_have_text('여관 티켓 1장 교환')
    expect(page.locator('[data-act="piece-ticket-confirm"] img')).to_have_attribute('src', shard)
    expect(page.locator('.shop-receipt')).to_have_text('보유 2장 → 3장')
    page.locator('#layer button[data-act="close"]').first.tap()
    expect(wallet).to_have_text('2')
    expect(pieces).to_have_text('19')
    buy.tap()
    page.locator('[data-act="piece-ticket-confirm"]').tap()
    expect(wallet).to_have_text('3')
    expect(pieces).to_have_text('9')
    expect(buy).to_be_disabled()
    expect(draw).to_be_disabled()
    if captures:
        page.screenshot(path=captures / 'piece-after.png')
    saved = page.evaluate("JSON.parse(localStorage.getItem('test:codex:dev:moonlight-inn-v1'))")
    assert (saved['innTickets'], saved['costume']['pieces'], saved['costume']['tickets']) == (3, 9, 0)
    ctx.close()


def check_dev_battle_start(browser, url):
    """옛 저장에 전투 안내 완료 기록이 없어도 첫 E등급에서 동료 편성을 연다."""
    ctx, page, _ = open_ticket_page(browser, url, battleGuideDone=False, staff={'pirate': {}})
    expect(page.locator('#upgrade-guide[data-battle]')).to_be_hidden()
    saved = page.evaluate("JSON.parse(localStorage.getItem('test:codex:dev:moonlight-inn-v1'))")
    assert saved['battleGuideDone'] and saved['battle']['site'] == 'sort-loot'
    assert list(saved['battle']['cleared'].values()) == [5] * 18
    page.locator('#tabs [data-tab=battle]').tap()
    for label in ('전투 준비', '편성'):
        control = page.locator('div.battle-access').get_by_text(label, exact=True).first
        expect(control).to_be_enabled(timeout=30000)
        control.evaluate('b=>b.click()')
    expect(page.locator('#team-title')).to_have_text('동료 편성')
    expect(page.locator('[data-staff=crew-pirate]')).to_be_enabled()
    ctx.close()


def check_crew_spot(browser, url):
    """동료 자리가 열린 첫 전투 준비에서 편성 버튼만 한 번 비추고 설명은 붙이지 않는다."""
    ctx, page, _ = open_ticket_page(browser, url, realtime=True, crewSpotSeen=False, staff={'pirate': {}})
    spot = page.locator('#upgrade-guide')
    controls = page.locator('div.battle-access')

    def seen():
        return page.evaluate("JSON.parse(localStorage.getItem('test:codex:dev:moonlight-inn-v1')).crewSpotSeen===true")

    def prepare():
        button = controls.get_by_text('전투 준비', exact=True).first
        expect(button).to_be_enabled(timeout=30000)
        button.evaluate('b=>b.click()')

    def center():
        box = page.evaluate("""() => {
            const g=document.querySelector('#upgrade-guide'),r=g.getBoundingClientRect(),v=k=>parseFloat(g.style.getPropertyValue(k));
            return {x:r.left+v('--x')+v('--w')/2,y:r.top+v('--y')+v('--h')/2,w:v('--w'),h:v('--h')};
        }""")
        assert box['w'] >= 40 and box['h'] >= 20, box
        return box

    page.locator('#tabs [data-tab=battle]').tap()
    expect(controls.get_by_text('전투 준비', exact=True).first).to_be_enabled(timeout=30000)
    expect(spot).to_be_hidden()
    prepare()
    expect(spot).to_be_visible()
    assert not page.evaluate("[...document.querySelectorAll('#upgrade-guide *')].some(e=>e.innerText?.trim()&&e.offsetWidth)")
    assert not seen()
    # 나갔다 오면 누를 때까지 다시 비춘다.
    page.locator('#tabs [data-tab=staff]').evaluate('b=>b.click()')
    expect(spot).to_be_hidden()
    page.locator('#tabs [data-tab=battle]').tap()
    prepare()
    expect(spot).to_be_visible()
    box = center()
    page.touchscreen.tap(box['x'], box['y'])
    expect(page.locator('#team-title')).to_have_text('동료 편성')
    expect(spot).to_be_hidden()
    assert seen()
    page.reload()
    expect(page.locator("#loading")).to_be_hidden(timeout=30000)
    page.locator('#tabs [data-tab=battle]').tap()
    prepare()
    expect(controls.get_by_text('편성', exact=True)).to_be_enabled()
    page.wait_for_timeout(500)
    expect(spot).to_be_hidden()
    ctx.close()


def check_battle_touch_release(browser, url):
    """창 위에서 끝난 터치를 놓쳐도 창을 닫으면 전투 화면을 바로 누를 수 있다."""
    now = int(datetime.now(timezone.utc).timestamp() * 1000)
    battle = dict(site="sort-loot", stage=1, phase="player", cleared={}, board=[None]*70,
                  queue=[], pendingChests=[], mana=0, regenAt=now, turnSummons=4,
                  hp=10, shield=0, used=0, foe={"name": "뿔토끼", "hp": 230}, skills=[], offer="",
                  doping=0, focus=0, reward=None)
    ctx, page, _ = open_ticket_page(browser, url, realtime=True, innTickets=2, battle=battle)
    if not page.evaluate('!!window.Phaser'):
        page.add_script_tag(url=page.evaluate("new URL('lib/phaser.min.js?v=3.90.0', document.baseURI).href"))
    page.evaluate("""() => {
        Phaser.Game = class extends Phaser.Game {
            constructor(config) { super(config); window.touchGame = this; }
        };
    }""")
    page.locator('#tabs [data-tab=battle]').tap()
    button = page.locator('div.battle-access').get_by_text('이어하기', exact=True).first
    expect(button).to_be_enabled(timeout=30000)
    button.evaluate('b=>b.click()')
    expect(page.locator('button[aria-label^="소환,"]')).to_be_enabled(timeout=30000)
    page.wait_for_timeout(1200)

    # 아이패드처럼 터치마다 새 번호를 쓴다. 막히지 않은 touchend 뒤에만 click이 온다.
    def tap(x, y):
        page.evaluate("""async ([x,y]) => {
            const id=window.touchCount=(window.touchCount||1000)+1,el=document.elementFromPoint(x,y);
            const touch=new Touch({identifier:id,target:el,clientX:x,clientY:y,pageX:x,pageY:y});
            const fire=(name,on)=>el.dispatchEvent(new TouchEvent(name,{bubbles:true,cancelable:true,
                touches:on?[touch]:[],targetTouches:on?[touch]:[],changedTouches:[touch]}));
            fire('touchstart',true);await new Promise(done=>setTimeout(done,40));
            if(fire('touchend',false)&&el.isConnected&&el.tagName!=='CANVAS')(el.closest('button')||el).click();
            await new Promise(done=>setTimeout(done,80));
        }""", [x, y])

    # 화면에 그려진 소환 버튼의 자리.
    summon = page.evaluate("""() => {
        const scene=window.touchGame.scene.getScene('Battle'),b=scene.buttons.find(b=>b.action==='summon');
        const box=window.touchGame.canvas.getBoundingClientRect();
        return [box.left+b.x*box.width/scene.W,box.top+b.y*box.height/scene.H];
    }""")
    dialog = page.locator('#time-confirm')
    tap(*summon)
    expect(dialog).to_be_visible()
    for _ in range(4):
        tap(*summon)
    expect(dialog).to_be_visible()
    page.wait_for_timeout(500)
    cancel = dialog.locator('.lf-cancel').bounding_box()
    tap(cancel['x'] + cancel['width']/2, cancel['y'] + cancel['height']/2)
    expect(dialog).to_have_count(0)
    page.wait_for_timeout(500)
    tap(*summon)
    expect(dialog).to_be_visible()
    ctx.close()


def check_battle_badge_restore(browser, url):
    """서로 다른 순서로 얻은 효과를 저장하고 이어 갈 때 배지만 같은 순서로 그린다."""
    ctx, page, _ = open_ticket_page(browser, url, realtime=True, inn=6, keeper={'lv': 80})
    controls = page.locator('div.battle-access')
    key = 'test:codex:dev:moonlight-inn-v1'

    def open_battle():
        if not page.evaluate('!!window.Phaser'):
            page.add_script_tag(url=page.evaluate("new URL('lib/phaser.min.js?v=3.90.0', document.baseURI).href"))
        page.evaluate("""() => {
            Phaser.Game = class extends Phaser.Game {
                constructor(config) { super(config); window.badgeGame = this; }
            };
        }""")
        page.locator('#tabs [data-tab=battle]').tap()
        page.wait_for_function('() => !!window.badgeGame?.scene.keys.Battle?.b')

    def command(label):
        controls.get_by_text(label, exact=True).first.evaluate('button => button.click()', timeout=30000)

    try:
        open_battle()
        command('전투 준비')
        command('전투')
        page.wait_for_function('() => !!badgeGame.scene.keys.Battle.hero?.active')
        page.evaluate("""() => {
            const scene = badgeGame.scene.keys.Battle;
            scene.b.focus = 70; scene.stats();
            scene.b.doping = 15; scene.stats();
            scene.command('summon');
        }""")
        page.wait_for_function("key => JSON.parse(localStorage.getItem(key)).battle.focus === 70", arg=key)
        order = ['badge-focused', 'badge-doped']
        assert page.evaluate("key => JSON.parse(localStorage.getItem(key + ':badge-order'))[1]", key) == order
        page.reload()
        expect(page.locator('#test-profile')).to_have_text('테스트 · Codex')
        expect(page.locator('#loading')).to_be_hidden(timeout=30000)
        open_battle()
        command('이어하기')
        page.wait_for_function("""() => {
            const scene = badgeGame.scene.keys.Battle;
            const active = scene.children.list.flatMap(layer => layer.list || [])
                .filter(o => o.active && o.visible && o.texture?.key.startsWith('staff-fx/'))
                .sort((a, b) => a.x - b.x);
            return active.map(o => o.texture.key).join() === 'staff-fx/badge-focused_star1,staff-fx/badge-doped_star1';
        }""")
    finally:
        ctx.close()


def check_battle_chain(browser, url):
    """승리 확인 뒤 같은 모험지의 다음 적과 바로 싸우고, 보스 보상과 증강은 기다린다."""
    key = 'test:codex:dev:moonlight-inn-v1'
    for place, stage, foe, motion in [
        ('sort-loot', 1, '뿔토끼', True),
        ('deliver-food', 2, '뿔토끼', False),
        ('sort-loot', 3, '뿔토끼', True),
        ('first-commission', 4, '드래곤을 섬기는 코볼트', False),
        ('sort-loot', 5, '보물 상자 미믹', False),
    ]:
        board = [None]*70
        board[7] = {'id': 'helm', 'level': 2}
        battle = dict(site=place, stage=stage, phase='player', cleared={place: stage-1},
                      board=board, queue=[{'id': 'sword', 'level': 7}], pendingChests=[], mana=9,
                      regenAt=int(datetime.now().timestamp()*1000), turnSummons=4, hp=45, shield=0,
                      used=0, foe={'name': foe, 'hp': 1}, skills=[], offer='', doping=0, focus=0, reward=None)
        ctx, page, _ = open_ticket_page(browser, url, realtime=True, inn=8, keeper={'lv': 54}, battle=battle,
                                        guestWorld={'bagUnlocked': True}, yardGuide='read')
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        def saved():
            return page.evaluate('k=>JSON.parse(localStorage.getItem(k))', key)
        def cmd(label):
            page.locator('div.battle-access').get_by_text(label, exact=True).first.evaluate('b=>b.click()', timeout=30000)
        if motion:
            page.emulate_media(reduced_motion='no-preference')
        page.locator('#tabs [data-tab=battle]').tap()
        cmd('이어하기')
        cmd('턴 넘기기')
        summary = page.locator('span.battle-access')
        expect(summary).to_contain_text('모험지 완료!' if stage == 5 else '스테이지 클리어!', timeout=15000)
        won = saved()
        assert won['battle']['phase'] == 'won' and won['battle']['cleared'][place] == stage
        if page.locator('#luck-notice[open]').count():
            page.locator('#luck-notice button').tap()
        if stage == 5:
            page.wait_for_timeout(2600)
            assert saved()['battle']['phase'] == 'won'
            cmd('확인')
            expect(page.locator('div.battle-access').get_by_text('배우기', exact=True)).to_be_attached()
            assert saved()['battle']['phase'] == 'choice'
            cmd('건너뛰기')
            assert saved()['battle']['site'] == 'deliver-food' and saved()['battle']['phase'] == 'ready'
        else:
            if stage == 1:
                page.locator('#top [data-act=settings]').evaluate('b=>b.click()')
                expect(page.locator('#layer')).to_be_visible()
                page.wait_for_timeout(2300)
                assert saved()['battle']['phase'] == 'won'
                page.locator('#layer .inn-close').tap()
            if stage == 2:
                page.reload()
                expect(page).to_have_title(re.compile(r'^\[테스트 · Codex\] 모량여관 개발판'))
                expect(page.locator('#test-profile')).to_have_text('테스트 · Codex')
                expect(page.locator('#loading')).to_be_hidden(timeout=30000)
                page.locator('#tabs [data-tab=battle]').tap()
                cmd('이어하기')
            if stage == 3:
                cmd('다음')
            if stage == 4:
                page.wait_for_function("k=>JSON.parse(localStorage.getItem(k)).dragonIntroSeen", arg=key, timeout=15000)
                if page.locator('.dragon-intro button').count():
                    page.set_viewport_size({'width': 1000, 'height': 750})
                    page.locator('.dragon-intro button').click()
            expect(summary).to_contain_text(f'스테이지 {stage+1}/5', timeout=15000)
            expect(page.locator('button[aria-label^="소환,"]')).to_be_enabled(timeout=12000)
            after = saved()
            b = after['battle']
            assert (b['phase'], b['site'], b['stage']) == ('player', place, stage+1)
            assert b['foe']['hp'] > 0 and b['turnSummons'] == 0 and b['reward'] is None
            assert after['gold'] == won['gold']
            for name in ('board', 'hp', 'mana', 'cleared'):
                assert b[name] == won['battle'][name], name
        assert not errors, (place, errors)
        ctx.close()


def check_e_boss_entry(browser, url):
    """추가 보상이 있는 E 모험지는 기존 전투 준비 화면에서 바로 보스전에 들어간다."""
    start = datetime(2026, 12, 20, 4, tzinfo=timezone.utc)
    for place, title, reward in [
        ("guild-recruiting", "모험가 길드 모집하기", "희귀 레시피북"),
        ("post-guild-requests", "길드 게시판에 의뢰서 붙이기", "씨앗(희귀)"),
        ("count-guild-stock", "길드 창고 재고 세기", "씨앗(레어)"),
        ("night-watch-camp", "야영지 밤 보초 서기", "여관 티켓 1장"),
        ("first-commission", "첫 의뢰 완수하기", "코스튬 뽑기권 1장"),
    ]:
        battle = dict(site=place, stage=5, phase="ready", cleared={"drive-wolves-from-gate": 5, place: 4},
                      board=[None]*70, queue=[], pendingChests=[], mana=30, regenAt=int(start.timestamp()*1000),
                      turnSummons=0, hp=85, shield=0, used=0, foe=None, skills=[], offer="",
                      doping=0, focus=0, reward=None)
        ctx, page, _ = open_ticket_page(browser, url, inn=8, keeper={"lv":54}, battle=battle, yardGuide="read")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.locator('#tabs [data-tab="battle"]').tap()
        def command(name):
            page.locator('div.battle-access').get_by_text(name, exact=True).first.evaluate("b=>b.click()", timeout=60000)
        command("전투 준비")
        assert not errors, (title, errors)
        summary = page.locator('span.battle-access')
        expect(summary).to_contain_text(title)
        expect(summary).to_contain_text(reward)
        expect(page.locator('div.battle-access button').filter(has_text="전투 정보")).to_have_count(0)
        if place == "first-commission":
            expect(summary).to_contain_text("체력 1250")
        command("전투")
        if place == "first-commission":
            page.locator(".dragon-intro button").or_(page.locator('button[aria-label^="소환,"]')).first.wait_for(state="attached")
            if page.locator(".dragon-intro button").count():
                page.locator(".dragon-intro button").click()
        expect(page.locator('.battle-access button').filter(has_text="소환").first).to_be_attached(timeout=15000)
        expect(page.locator('button[aria-label="소환, 이번 턴 20회 중 0회 사용"]')).to_be_attached()
        saved = page.evaluate("JSON.parse(localStorage.getItem('test:codex:dev:moonlight-inn-v1'))")
        assert saved['battle']['site'] == place and saved['battle']['phase'] == 'player'
        assert saved['battle']['cleared'][place] == 4 and saved['gold'] == 4500
        if place == 'first-commission':
            assert saved['dragonIntroSeen']
        assert not errors, (title, errors)
        ctx.close()


def check_shop_and_battle_tickets(browser, url):
    """Spend the same inn-ticket balance from the shop and both mana shortcuts."""
    start = datetime(2026, 12, 20, 4, tzinfo=timezone.utc)
    battle = dict(site="sort-loot", stage=1, phase="player", cleared={}, board=[None]*70,
                  queue=[], pendingChests=[], mana=0, regenAt=int(start.timestamp()*1000), turnSummons=4,
                  hp=10, shield=0, used=0, foe={"name": "뿔토끼", "hp": 230}, skills=[], offer="",
                  doping=0, focus=0, reward=None)
    ctx, page, start = open_ticket_page(browser, url, innTickets=2, battle=battle)
    dialog = page.locator('#time-confirm')
    use = dialog.locator('.lf-use')

    def saved():
        return page.evaluate("JSON.parse(localStorage.getItem('test:codex:dev:moonlight-inn-v1'))")

    def command(label):
        # The canvas and keyboard controls dispatch the same command.
        page.locator('.battle-access button').filter(has_text=label).first.evaluate("el => el.click()", timeout=30000)

    page.locator('#tabs [data-tab="shop"]').tap()
    # 나무 단추의 양쪽 장식을 피해 아이콘과 글자를 놓는다.
    assert page.locator('.shop2-tabs button').evaluate_all("""buttons => buttons.length>0 && buttons.every(b => {
        const box=b.getBoundingClientRect(), icon=getComputedStyle(b,'::before'), label=new Range();
        label.selectNodeContents(b.firstChild);
        return parseFloat(getComputedStyle(b).paddingLeft)>=14 && parseFloat(icon.height)<=box.height-16
            && label.getBoundingClientRect().right<=box.right-10;
    })""")
    page.locator('[data-act="shop-tab"][data-id="cash"]').tap()
    page.locator('[data-act="costume-exchange"]').tap()
    expect(dialog).to_have_accessible_name('코스튬 뽑기권 교환')
    check_window_art(dialog, "frame-lantern")
    check_window_art(use, "button-gold")
    expect(dialog.locator('#lf-before')).to_have_text('0장')
    expect(dialog.locator('#lf-after')).to_have_text('1장')
    use.tap()
    assert saved()["innTickets"] == 1 and saved()["costume"]["tickets"] == 1

    page.locator('#tabs [data-tab="battle"]').tap()
    page.locator('.battle-access button').filter(has_text='전체 보기').first.wait_for(state='attached', timeout=30000)
    canvas = page.locator('.battle-stage canvas')
    assert canvas.evaluate("""canvas => {
        const top = document.querySelector('#top').getBoundingClientRect();
        const stage = canvas.getBoundingClientRect();
        return top.height <= 54 && stage.top >= top.bottom + 10 &&
            stage.bottom <= document.querySelector('#tabs').getBoundingClientRect().top &&
            [...document.querySelectorAll('#top .top-action')].every(b => b.offsetHeight >= 44);
    }""")
    # 전투창의 윗테 바로 아래에서 실제 버튼을 눌러 그림과 터치 영역이 함께 이동했는지 확인한다.
    canvas.tap(position={"x": canvas.bounding_box()["width"] - 65, "y": 25})
    expect(page.locator('span.battle-access')).to_contain_text('모험 전체 보기')
    # 창을 줄이고 다시 키워도 실제 캔버스와 등급 단추의 터치 위치가 함께 바뀐다.
    for w, h, grade, x in [(873, 518, "희귀", 276), (844, 390, "고급", 416),
                           (1280, 800, "일반", 240), (960, 600, "전체", 135)]:
        page.set_viewport_size(dict(width=w, height=h))
        page.wait_for_function("""() => {
            const c = document.querySelector('.battle-stage canvas');
            return c.width === c.clientWidth && c.height === c.clientHeight;
        }""")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        canvas.tap(position={"x": x, "y": 74})
        expect(page.locator('.battle-access [aria-pressed="true"]')).to_have_text(grade)
    canvas.tap(position={"x": 42, "y": 24})
    command('이어하기')
    command('소환')
    expect(dialog).to_have_accessible_name('마력 충전')
    check_window_art(dialog, "frame-lantern")
    expect(dialog.locator('#lf-before')).to_have_text('0 / 30')
    expect(dialog.locator('#lf-after')).to_have_text('30 / 30')
    check_window_art(use, "button-gold")
    dialog.locator('.lf-cancel').tap()
    assert saved()["innTickets"] == 1 and saved()["battle"]["mana"] == 0
    command('마력 충전')
    page.clock.set_fixed_time(start + timedelta(minutes=5))
    expect(dialog.locator('#lf-before')).to_have_text('1 / 30')
    use.tap()
    expect(dialog).to_have_count(0)
    data = saved()
    assert data["innTickets"] == 0 and data["battle"]["mana"] == 30
    assert data["battle"]["turnSummons"] == 4
    command('소환')
    command('마력 충전')
    expect(dialog.locator('.lf-have')).to_have_text('1장 부족')
    expect(use).to_be_disabled()
    page.clock.set_fixed_time(start + timedelta(minutes=10))
    expect(dialog).to_have_count(0)
    expect(page.locator('.battle-access button').filter(has_text='마력 충전')).to_be_hidden()
    ctx.close()


def check_build_signs(browser, url):
    """New sites and building upgrades share the same ground line even after a camera resize."""
    for level, stage in ((1, "upgrading"), (0, "building")):
        ctx, page, _ = open_ticket_page(browser, url, inn=8, yardGuide="read", boardBuilt=False,
                                       boardBuildEnd=360000, hotSpringLevel=2, restaurantBuilt=bool(level),
                                       restaurantLevel=level, restaurantBuildEnd=1800000,
                                       saunaLevel=level, saunaBuildEnd=1800000)
        for w, h in ((1000, 750), (1280, 800)):
            page.set_viewport_size({"width": w, "height": h})
            # The board is being built on the same strip of grass.
            for job in ("restaurant", "sauna"):
                sign = page.locator(f'.{job}[data-stage="{stage}"] .build-sign')
                expect(sign).to_be_visible()
                dy = sign.evaluate("""el => el.getBoundingClientRect().bottom -
                    document.querySelector('.village-board .build-sign').getBoundingClientRect().bottom""")
                assert abs(dy) < 1, (job, stage, w, h, dy)
                sign.locator("strong").tap()
                expect(page.locator(f'#layer progress[data-build="{job}"]')).to_be_visible()
                page.locator("#layer .inn-close").tap()
        ctx.close()


def check_restaurant_hearth(browser, url):
    """Finish station one during recipe selection, then use a ticket on station two."""
    size = {"width": 1000, "height": 750}
    ctx = browser.new_context(viewport=size, screen=size, has_touch=True, is_mobile=True,
                              locale="ko-KR", reduced_motion="reduce", service_workers="block")
    page = ctx.new_page()
    page.clock.install()
    start = datetime(2026, 12, 20, 4, tzinfo=timezone.utc)
    page.clock.set_fixed_time(start)
    page.goto(url + "dev/version.json")
    page.evaluate("""() => {
        const ids=['dodoring','bami','haeba','puru','dor','solpangu'];
        localStorage.setItem('test:codex:moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
        localStorage.setItem('test:codex:dev:moonlight-inn-v1',JSON.stringify({
            v:1,season:1,innkeeper:'솔잎',inn:7,yardGuide:'read',gold:4500,innTickets:3,restaurantBuilt:true,restaurantLevel:2,
            examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5],battleGuideDone:true,
            heroes:{},parties:[],guests:[],openingCue:'',dodoringLetter:'read',nextGuest:1e12,lastSeen:Date.now(),
            cookingRecipe:'slime-pudding',cookingEnd:4000,discovered:ids,
            preparedDishes:{'bone-soup':4,'tomato-mushroom-stew':7},
            guestWorld:{introduced:ids,bagUnlocked:true,guestbookGuide:'read',merchantGuide:'read',
              itemGuide:'read',preferenceGuide:'read',recipes:['slime-pudding','braised-radish'],
              items:{twig:2,'crop:무':1}}
        }));
    }""")
    page.goto(url + "dev/?t=13:00&test=codex")
    expect(page).to_have_title(re.compile(r"^\[테스트 · Codex\] 모량여관 개발판"))
    badge = page.locator("#test-profile")
    expect(badge).to_be_visible()
    expect(badge).to_have_text("테스트 · Codex")
    expect(badge).to_have_css("background-color", "rgb(140, 41, 35)")
    expect(page.locator("#loading")).to_be_hidden(timeout=30000)
    labels = ["이용 중", "기본 식사 시간", "조리대", "진열대"]
    expect(page.locator('#world [data-act="facility-info"]')).to_have_count(0)
    page.locator(".restaurant").tap()
    expect(page.locator("#restaurant-title")).to_have_text("화덕 주방")
    check_window_art(page.locator(".mk.rh .shell"), "frame-lantern")
    check_facility_info(page, "식당", 2, labels)
    expect(page.locator(".rh-station")).to_have_count(2)
    shelf = page.locator(".rh-plate-slot")
    expect(shelf).to_have_count(2)
    expect(shelf.locator(".rh-plate-label")).to_have_text(["뼈다귀 스프", "토마토 버섯 스튜"])
    # The opaque bottom of each dish rests inside the plate, clear of the front rim.
    assert shelf.evaluate_all("""async slots => {
        for (const slot of slots) {
            const dish=slot.querySelector('.dish'), plate=slot.querySelector('.plate');
            await Promise.all([dish.decode(),plate.decode()]);
            const canvas=document.createElement('canvas');
            const w=canvas.width=dish.naturalWidth, h=canvas.height=dish.naturalHeight;
            const ctx=canvas.getContext('2d');
            ctx.drawImage(dish,0,0);
            const data=ctx.getImageData(0,0,w,h).data;
            let i=data.length-1;
            while (i>=0 && data[i]<=64) i-=4;
            const box=dish.getBoundingClientRect(), base=plate.getBoundingClientRect();
            const bottom=box.top + box.height*(1+Math.floor(i/(w*4)))/h;
            if (!(bottom > base.top+.42*base.height && bottom < base.top+.56*base.height)) return false;
        }
        return true;
    }""")
    expect(page.locator(".rh-stock-summary h2")).to_have_text("진열대")
    expect(page.locator(".rh-station header")).to_have_text(["조리대 1", "조리대 2"])
    expect(page.locator(".rh-work-heading,.rh-idle-info,.work .rh-manage,.rh-select img")).to_have_count(0)
    expect(page.locator(".rh-select")).to_have_text("요리 선택")
    side = page.locator(".mk .side")
    expect(side.locator(".rh-facility .rh-stat b")).to_have_text(["2명"])
    expect(side.locator(".rh-upgrade")).to_be_disabled()
    expect(side.locator(".rh-upgrade small")).to_have_text("잠김")
    expect(side.locator(".rh-employee, [data-act=staff-book]")).to_have_count(0)
    manage = side.get_by_role("button", name="요리 관리", exact=True)
    expect(manage.locator("img,svg")).to_have_count(0)
    expect(side.locator(".rh-facility + .rh-upgrade + .rh-manage + .rh-sales:last-child")).to_be_visible()
    # The building and the sales summary have a natural height, even on a tall screen.
    page.set_viewport_size({"width": 1600, "height": 1100})
    assert side.evaluate("""el => {
        const sales=el.querySelector('.rh-sales'), portrait=el.querySelector('.rh-portrait');
        return sales.offsetHeight < 145 && portrait.offsetHeight < 200 &&
            Array.from(el.querySelectorAll('button')).every(b => b.getBoundingClientRect().height >= 44);
    }""")
    page.set_viewport_size(size)
    expect(page.locator('inn-hearth[data-level="2"][data-state="busy"] canvas')).to_have_count(2)
    expect(page.locator('inn-hearth[data-level="2"][data-state="idle"] canvas')).to_have_count(1)
    page.wait_for_function("""() => Array.from(document.querySelectorAll('inn-hearth canvas:first-child'))
        .every(c => c.getContext('2d').getImageData(c.width / 2, c.height / 2, 1, 1).data[3] > 0)""")
    page.locator('[data-kitchen="recipes"][data-id="1"]').tap()
    dialog = page.locator(".mk .veil")
    check_window_art(dialog.locator(".rh-dialog"), "frame-lantern")
    expect(dialog.locator('[data-kitchen="cook"]')).to_be_disabled()
    dialog.locator('[data-kitchen="filter"][data-id="채소류"]').tap()
    page.clock.set_fixed_time(start + timedelta(seconds=6))
    expect(page.locator(".rh-station.ready")).to_have_count(1)
    expect(page.locator('inn-hearth[data-state="ready"] + .rh-ready-dish')).to_have_count(1)
    expect(dialog.locator("#kitchen-dialog-title")).to_contain_text("조리대 2")
    dialog.locator('[data-kitchen="cook"][data-id="braised-radish"]').tap()
    expect(page.locator('inn-hearth[data-recipe="braised-radish"][data-state="busy"] canvas')).to_have_count(2)
    page.locator('.time-use[data-job="cooking2"]').tap()
    expect(page.locator('#time-title')).to_have_text('조리대 2 즉시 완료')
    expect(page.locator('#lf-after')).to_have_text('조리 완료')
    expect(page.locator('#time-confirm [data-act="ticket-use"]')).to_have_text('1장 사용')
    page.locator('[data-act="ticket-use"]').tap()
    expect(dialog.locator(".rh-result-body h3")).to_have_text("무 조림")
    expect(dialog.locator('[data-kitchen="enhance"]')).to_contain_text("200 G")
    expect(dialog.locator(".rh-result-paper")).to_contain_text("50%")
    # A full display still allows the second station to cook and store another dish.
    expect(dialog.locator('[data-kitchen="collect"]')).to_have_text("보관하기")
    dialog.locator('[data-kitchen="collect"]').tap()
    expect(dialog).to_be_hidden()
    # Management includes the newly stored dish and returns from details without editing the display.
    manage.tap()
    check_window_art(dialog.locator(".rh-manage-modal"), "frame-lantern")
    expect(dialog.locator(".rh-food-grid .dish")).to_have_count(3)
    expect(dialog.locator(".rh-on-shelf")).to_have_count(2)
    stored = dialog.locator('[data-kitchen="detail"][data-id="braised-radish"]')
    expect(stored.locator(".rh-food-count")).to_have_text("×1")
    stored.tap()
    expect(dialog.locator("#kitchen-dialog-title")).to_have_text("무 조림")
    dialog.locator('[data-kitchen="back"]').tap()
    expect(dialog.locator("#kitchen-dialog-title")).to_have_text("요리 관리")
    dialog.locator('[data-kitchen="back"]').tap()
    expect(shelf.locator(".rh-plate-label")).to_have_text(["뼈다귀 스프", "토마토 버섯 스튜"])
    shelf.first.tap()
    check_window_art(dialog.locator(".rh-display-modal"), "frame-lantern")
    expect(dialog.locator(".rh-offer strong")).to_have_text("뼈다귀 스프")
    expect(dialog.locator(".rh-food-grid .dish")).to_have_count(3)
    expect(dialog.locator(".rh-food-grid")).not_to_contain_text("무 조림")
    radish = dialog.locator('[data-kitchen="choose"][data-id="braised-radish"]')
    radish.tap()
    expect(dialog.locator(".rh-offer strong")).to_have_text(["뼈다귀 스프", "무 조림"])
    expect(dialog.locator(".rh-display-facts dt")).to_have_text(["판매가", "남은 수량", "등급"])
    expect(dialog.locator(".rh-display-facts .rh-arrow")).to_have_count(3)
    expect(dialog.locator(".rh-display-facts")).to_contain_text("4개→1개")
    dialog.locator('[data-kitchen="choose"][data-id=""]').tap()
    expect(dialog.locator(".rh-offer strong")).to_have_text("뼈다귀 스프")
    radish.tap()
    dialog.get_by_role("button", name="교체하기").tap()
    expect(shelf.locator(".rh-plate-label")).to_have_text(["무 조림", "토마토 버섯 스튜"])
    shelf.last.tap()
    dialog.get_by_role("button", name="진열 해제").tap()
    expect(shelf.last).to_have_accessible_name("진열대 2 · 빈 접시")
    shelf.last.tap()
    dialog.locator('[data-kitchen="choose"][data-id="bone-soup"]').tap()
    dialog.get_by_role("button", name="진열하기").tap()
    expect(shelf.locator(".rh-plate-label")).to_have_text(["무 조림", "뼈다귀 스프"])
    page.locator('[data-kitchen="result"][data-id="0"]').tap()
    expect(dialog.locator(".rh-result-body h3")).to_have_text("슬라임 푸딩")
    save = page.evaluate("JSON.parse(localStorage.getItem('test:codex:dev:moonlight-inn-v1'))")
    assert save["preparedDishes"] == {"bone-soup": 4, "tomato-mushroom-stew": 7, "braised-radish": 1}
    assert save["dishDisplay"] == ["braised-radish", "bone-soup"]
    assert (save["gold"], save["innTickets"], save["cookingRecipe"]) == (4400, 2, "slime-pudding")

    # With reduced motion, success keeps its golden result. Only an unprotected
    # failure shows the rain cloud and the change in quantity.
    def enhance(roll):
        dialog.locator('[data-kitchen="enhance"]').evaluate("""(button, roll) => {
            const random = Math.random;
            try { Math.random = () => roll; button.click(); }
            finally { Math.random = random; }
        }""", roll)

    enhance(0)
    expect(dialog.locator(".enhance-stage.win .enhance-qty")).to_have_text("×2")
    enhance(0.99)
    expect(dialog.locator(".rh-result-body [role=status]")).to_contain_text("강화 실패")
    expect(dialog.locator(".rh-result-body [role=status] b")).to_have_text("2개 → 1개")
    expect(dialog.locator(".enhance-qty,#luck-notice[open]")).to_have_count(0)
    expect(dialog.locator('[data-kitchen="collect"]')).to_have_text("보관하기")
    assert dialog.locator(".enhance-stage.lose canvas").evaluate("""canvas => {
        const w = canvas.width, h = canvas.height, scale = Math.min(w/334, h/210);
        const face = canvas.getContext('2d').getImageData(w/2 + 80*scale, h/2 - 34*scale,
                                                           24*scale, 16*scale).data;
        return face.some((value, i) => i%4===0 && value===176 && face[i+1]===182 && face[i+2]===212);
    }""")
    dialog.locator('[data-kitchen="collect"]').tap()
    save = page.evaluate("JSON.parse(localStorage.getItem('test:codex:dev:moonlight-inn-v1'))")
    assert save["preparedDishes"]["slime-pudding"] == 1
    assert save["dishDisplay"] == ["braised-radish", "bone-soup"]
    ctx.close()


def check_item_backgrounds(browser, url):
    """The same seed art uses eight different backgrounds, consistent across bag, detail and farm."""
    grades = "일반 희귀 레어 고급 영웅 전설 유니크 레전드".split()
    size = {"width": 1280, "height": 800}
    ctx = browser.new_context(viewport=size, screen=size, has_touch=True, is_mobile=True, locale="ko-KR",
                              reduced_motion="reduce", service_workers="block")
    page = ctx.new_page()
    page.goto(url + "dev/version.json")
    page.evaluate("""grades => {
        const items = Object.fromEntries(grades.map(grade => ['seed:'+grade, 1]));
        const ids = ['dodoring','bami','haeba','puru','dor','solpangu'];
        localStorage.setItem('test:codex:moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
        localStorage.setItem('test:codex:dev:moonlight-inn-v1', JSON.stringify({
            v:1,season:1,innkeeper:'솔잎',inn:7,yardGuide:'read',gold:4500,innTickets:3,farmLevel:1,hotSpringLevel:3,boardBuilt:true,restaurantBuilt:true,
            examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5],battleGuideDone:true,
            heroes:{},parties:[],guests:[],openingCue:'',dodoringLetter:'read',nextGuest:1e12,lastSeen:Date.now(),
            discovered:ids,guestWorld:{introduced:ids,bagUnlocked:true,
                guestbookGuide:'read',itemGuide:'read',merchantGuide:'read',preferenceGuide:'read',items}
        }));
    }""", grades)
    page.goto(url + "dev/?t=13:00&test=codex")
    expect(page).to_have_title(re.compile(r"^\[테스트 · Codex\] 모량여관 개발판"))
    badge = page.locator("#test-profile")
    expect(badge).to_be_visible()
    expect(badge).to_have_text("테스트 · Codex")
    expect(badge).to_have_css("background-color", "rgb(140, 41, 35)")
    expect(page.locator("#loading")).to_be_hidden(timeout=30000)
    expect(page.locator("[data-tab=bag]")).to_be_enabled()
    assert page.locator('#event-dock .dock-button').evaluate_all("""buttons => buttons.length===2 && buttons.every(b => {
        const css=getComputedStyle(b);
        return css.backgroundImage==='none' && css.backgroundColor==='rgba(0, 0, 0, 0)' && css.boxShadow==='none';
    })""")
    assert page.locator('#tabs button:enabled').evaluate_all("""buttons => buttons.every(b => {
        const box=b.getBoundingClientRect(), icon=b.querySelector('i').getBoundingClientRect();
        return icon.top>=box.top+7 && icon.bottom<=box.bottom-7;
    })""")
    page.locator("[data-tab=bag]").tap()
    assert page.locator('.bag-board .book-cover').evaluate("""el => {
        const frame=el.getBoundingClientRect(), album=el.querySelector('.catalog-album').getBoundingClientRect();
        return album.left>=frame.left+8 && album.right<=frame.right-8 && album.bottom<=frame.bottom-8;
    }""")
    check_board(page, len(grades))
    page.set_viewport_size(size)
    page.wait_for_function("""()=>{
        const grid=document.querySelector('.bag-board .catalog-grid');
        return grid.children.length % getComputedStyle(grid).gridTemplateColumns.split(' ').length === 0;
    }""")
    expect(page.locator(".bag-board .catalog-slot:not([aria-hidden])")).to_have_count(len(grades))
    assert page.locator(".bag-board .catalog-album").evaluate("""album =>
        album.scrollWidth === album.clientWidth && album.scrollHeight === album.clientHeight""")
    expect(page.locator(".bag-board .catalog-slot[aria-hidden=true][data-item-bg]")).to_have_count(0)

    def bag_background(box, grade):
        frame = box.locator(".grade-frame")
        if grade == "일반":
            expect(frame).to_have_count(0)
            return box.evaluate("el => getComputedStyle(el).backgroundImage")
        expect(frame).to_have_attribute("aria-label", grade + " 등급")
        expect(box).to_have_css("background-image", "none")
        # The paper behind the item must show through the transparent margins of the frame.
        shot = box.screenshot(scale="css", style=".bag-board .catalog-album,.bag-detail{background:#f0f!important}")
        with Image.open(BytesIO(shot)) as picture:
            w, h = picture.size
            for point in [(1, h//2), (w-2, h//2), (w//2, 1), (w//2, h-2)]:
                r, g, b = picture.getpixel(point)[:3]
                assert r > 240 and g < 15 and b > 240, (point, picture.size, (r, g, b))
        return frame.evaluate("el => getComputedStyle(el).backgroundImage")

    backgrounds = {}
    for grade in grades:
        seed = page.locator(f'.bag-board [data-id="seed:{grade}"]')
        tile = page.locator(f'.bag-board .catalog-slot:has([data-id="seed:{grade}"])')
        expect(tile).to_have_attribute("data-item-bg", grade)
        color = bag_background(tile, grade)
        assert color.startswith("linear-gradient(") and color not in backgrounds.values()
        backgrounds[grade] = color
        seed.tap()
        assert bag_background(page.locator(".bag-detail-art"), grade) == color
        page.locator(".bag-detail [data-act=close]").tap()
    page.locator("[data-tab=inn]").tap()
    expect(page.locator('#world [data-act="facility-info"]')).to_have_count(0)
    page.locator(".hot-spring").tap()
    spring = page.get_by_role("dialog", name="온천 정보", exact=True)
    expect(spring.locator(".inn-current")).to_have_text("온천 3레벨")
    expect(spring.locator(".inn-stats dt")).to_have_text(["이용 중", "이용료", "이용 시간"])
    spring.get_by_role("button", name="닫기").tap()
    page.get_by_role("button", name="여관 정보와 업그레이드").tap()
    panel = page.get_by_role("dialog", name="여관 정보", exact=True)
    expect(panel.locator(".inn-current")).to_have_text("여관 7레벨")
    expect(panel.locator(".inn-benefits")).to_contain_text("8레벨 업그레이드")
    expect(panel.locator(".inn-benefits")).to_contain_text("찜질방")
    expect(panel.locator(".inn-bill")).to_contain_text("6시간")
    stats = panel.locator(".inn-benefits .inn-stats")
    expect(stats.locator("dt")).to_have_text(["객실", "10분당 숙박비", "숙박 시간"])
    expect(stats.locator("dt > :is(svg, img)")).to_have_count(3)
    expect(stats.locator("dd")).to_have_text(["6개 → 7개", "10골드 → 11골드", "30분~4시간 → 30분~5시간"])
    assert panel.evaluate("el => el.scrollHeight <= el.clientHeight && el.scrollWidth <= el.clientWidth")
    panel.get_by_role("button", name="닫기").tap()
    rooms = page.locator(".room-count").inner_text()
    arrow = page.locator("[data-act=yard-switch]")
    expect(arrow).to_have_accessible_name("뒷마당으로 이동")
    expect(arrow).to_have_css("background-image", re.compile(r"lantern-nav/left-normal\.webp\?h="))
    expect(arrow).to_have_css("width", "48px")
    expect(arrow).to_have_css("height", "54px")
    arrow.tap()
    expect(arrow).to_have_accessible_name("여관으로 돌아가기")
    expect(arrow).to_have_css("background-image", re.compile(r"lantern-nav/right-normal\.webp\?h="))
    expect(arrow).to_be_focused()
    arrow.tap()
    expect(arrow).to_have_accessible_name("뒷마당으로 이동")
    expect(arrow).to_be_focused()
    arrow.tap()
    expect(page.locator("#lodging-title")).to_have_text("손님 현황")
    expect(page.locator(".room-count")).to_have_text(rooms)
    expect(page.locator(".guest-register")).to_be_visible()
    farm_labels = ["밭", "시간대", "밭 상태"]

    def check_yard_harvest(ready):
        assert page.locator(".farm-site").evaluate("""(farm, ready) => {
            const icon = getComputedStyle(farm, '::after').backgroundImage;
            return !farm.innerText.trim() && (ready ? icon.includes('farm/meadow/basket.webp?h=') : icon === 'none');
        }""", ready)

    check_yard_harvest(False)
    expect(page.locator('#world [data-act="facility-info"]')).to_have_count(0)
    page.locator(".farm-site").tap()
    check_window_art(page.locator("#layer .sheet:has(>.mm-farm)"), "frame-lantern")
    check_facility_info(page, "농장", 1, farm_labels, status="빈 밭")
    expect(page.locator(".mm-field.empty")).to_have_count(1)
    plus = page.locator(".mm-field .mm-plus")
    expect(plus).to_have_css("background-image", re.compile(r"plot-lantern/normal\.webp\?h="))
    expect(plus).to_have_css("width", "48px")
    expect(plus).to_have_css("height", "48px")
    expect(page.locator('[data-mm="harvest"]')).to_be_disabled()
    summary = page.locator(".mm-summary")
    expect(summary).to_have_text("0/1")
    expect(summary.locator("img")).to_have_count(1)
    expect(page.locator('[data-mm="sow"]')).to_have_count(0)
    header = page.locator(".mm-head")
    expect(header.locator("h2")).to_have_text("농장")
    expect(header.locator(".mm-tickets,.mm-period,.mm-bag,[data-mm=bag]")).to_have_count(0)
    expect(header.locator("button")).to_have_count(2)
    assert header.evaluate("""head => {
        const close = head.querySelector('.mm-close').getBoundingClientRect(), box = head.getBoundingClientRect();
        return close.right <= box.right && close.right > box.right - 64 && close.bottom <= box.bottom;
    }""")
    box = plus.bounding_box()
    page.touchscreen.tap(box["x"] + box["width"]/2, box["y"] + box["height"]/2)
    expect(plus).to_be_visible()
    expect(page.locator(".mm-seed-head")).to_contain_text("씨앗 보관함")
    expect(page.locator(".mm-plant input")).to_have_count(0)
    expect(page.locator(".mm-apply button")).to_have_text(["밭에 심기", "돌아가기"])
    assert page.locator(".mm-seed small").evaluate_all(
        "times => times.length === 8 && times.every(t => parseFloat(getComputedStyle(t).fontSize) >= 14)")
    for grade, color in backgrounds.items():
        icon = page.locator(f'.mm-seeds [data-id="seed:{grade}"] .seed-icon')
        expect(icon).to_have_css("background-image", color)
        expect(icon.locator(".grade-frame")).to_have_count(0 if grade == "일반" else 1)
    seed = page.locator('.mm-seeds [data-id="seed:레어"]')
    page.locator('.mm-seeds [data-id="seed:유니크"]').tap()
    seed.tap()
    expect(plus).to_have_count(0)
    expect(page.locator(".mm-seed[aria-pressed=true]")).to_have_attribute("data-id", "seed:레어")
    expect(page.locator(".mm-planned-label,.mm-assigned,[data-mm=clear]")).to_have_count(0)
    expect(page.locator(".mm-apply button")).to_have_text(["밭에 심기", "돌아가기"])
    page.locator('[data-mm="cancel"]').tap()
    expect(plus).to_be_visible()
    expect(summary).to_have_text("0/1")
    page.locator(".mm-field.empty").tap()
    expect(seed.locator("b")).to_have_text("1")
    expect(page.locator('[data-mm="plant"]')).to_be_disabled()
    seed.tap()
    check_facility_info(page, "농장", 1, farm_labels, status="빈 밭")
    expect(seed).to_have_attribute("aria-pressed", "true")
    page.locator('[data-mm="plant"]').tap()
    expect(page.locator(".mm-field.growing")).to_be_visible()
    expect(page.locator(".mm-field .mm-time")).to_be_visible()
    check_yard_harvest(False)
    expect(summary).to_have_text("1/1")
    expect(plus).to_have_count(0)
    check_facility_info(page, "농장", 1, farm_labels, status="성장 중")
    expect(page.locator('[data-mm="harvest"]')).to_be_disabled()
    page.locator(".mm-field").tap()
    expect(page.locator(".mm-plot-name")).to_contain_text("미지의 씨앗")
    expect(page.locator(".mm-plot-status")).to_have_text("성장 중")

    def check_farm_actions():
        assert page.locator("dialog.mm-pop[open] .mm-pop-actions").evaluate("""footer => {
            const box = footer.getBoundingClientRect();
            const top = box.top + footer.clientTop;
            return [...footer.children].every(button => {
                const r = button.getBoundingClientRect();
                return r.top > top && Math.abs((r.top - top) - (box.bottom - r.bottom)) <= 1;
            });
        }""")

    check_farm_actions()
    # Neither the farm nor its nested dialogs should reveal a harvest icon or name early.
    def check_hidden_crop():
        for selector in (".farm-site", "#view", "#layer"):
            html = page.locator(selector).inner_html()
            assert "옥수수" not in html and "img/items/crops/corn.webp" not in html

    check_hidden_crop()
    ticket = page.locator('[data-plot-action="ticket"]')
    ticket.tap()
    confirm = page.locator('#time-confirm')
    expect(confirm.locator('#time-title')).to_have_text('1번 밭 즉시 완료')
    expect(confirm.locator('#lf-after')).to_have_text('수확 가능')
    expect(confirm.locator('.lf-count')).to_have_text('3장')
    expect(confirm.locator('[data-act="ticket-use"]')).to_have_text('2장 사용')
    check_hidden_crop()
    confirm.locator('[data-act="ticket-cancel"]').tap()
    expect(page.locator("#r-innTickets")).to_have_text("3")
    ticket.tap()
    confirm.locator('[data-act="ticket-use"]').tap()
    expect(page.locator(".mm-plot-status")).to_have_text("수확 가능")
    check_farm_actions()
    expect(page.locator(".mm-plot-percent")).to_have_text("100%")
    expect(page.locator("#r-innTickets")).to_have_text("1")
    expect(page.locator(".mm-field .mm-crop")).to_have_attribute("data-growth", "3")
    check_yard_harvest(True)
    # 키가 가장 큰 옥수수는 칸의 위에서 9px 지점까지 자란다. 바구니 꼬리까지 간격을 둔다.
    for width, height in [(844, 390), (1280, 800)]:
        page.set_viewport_size(dict(width=width, height=height))
        assert page.locator(".mm-field.ready").evaluate("""field => {
            const basket = field.querySelector('.mm-bubble').getBoundingClientRect();
            const corn = field.querySelector('.mm-crop').getBoundingClientRect();
            return basket.top >= field.getBoundingClientRect().top && basket.bottom + 8 <= corn.top + 9;
        }"""), (width, height)
    expect(summary).to_have_text("1/1")
    expect(plus).to_have_count(0)
    check_hidden_crop()
    page.locator('[data-plot-action="harvest"]').tap()
    if page.locator("#luck-notice").is_visible():
        page.locator("#luck-notice button").tap()
    expect(page.locator(".mm-reward-pop")).to_contain_text("옥수수")
    check_farm_actions()
    expect(page.locator(".mm-result-slot img")).to_have_attribute("src", asset_url("img/items/crops/corn.webp"))
    received = page.locator(".mm-result-slot b").inner_text()
    page.locator(".mm-reward-pop button").tap()
    expect(page.locator(".mm-field.empty")).to_have_count(1)
    check_yard_harvest(False)
    expect(summary).to_have_text("0/1")
    expect(plus).to_be_visible()
    expect(page.locator('[data-mm="harvest"]')).to_be_disabled()
    expect(header.locator("h2")).to_have_text("농장")
    expect(header.locator("button")).to_have_count(2)
    page.locator(".mm-field").tap()
    expect(seed).to_be_disabled()
    page.locator('[data-mm="cancel"]').tap()
    header.locator(".mm-close").tap()
    page.locator("[data-tab=bag]").tap()
    expect(page.locator(".bag-stack").filter(has_text="옥수수")).to_have_text("옥수수" + received)
    ctx.close()


def check_public_small_layout(browser, url):
    """공개판의 좁은 가로 화면에서 8레벨 여관, 네 자리 수량, 요리 등급을 확인한다."""
    ctx = browser.new_context(viewport={"width": 768, "height": 600}, locale="ko-KR",
                              has_touch=True, is_mobile=True, reduced_motion="reduce", service_workers="block")
    ctx.route("https://**/*", lambda route: route.abort())
    page = ctx.new_page()
    page.goto(url + "version.json")
    page.evaluate("""() => {
        const ids=['dodoring','bami','haeba','puru','dor','namuna','jinuk','bosong','yeoul','beoseo',
                   'danhong','chamusae','soongi','solpangu','eunaeng','mogu','todok','miyo','dulian',
                   'sleepy-duck','hamtori','jweri'];
        const key='test:codex:moonlight-inn-v1', now=Date.now();
        localStorage.setItem(key+':public:confirmed-release','999.0');
        localStorage.setItem(key, JSON.stringify({
            v:1,season:1,innkeeper:'솔잎',inn:8,gold:1000,heroes:{},parties:[],guests:[],discovered:ids,
            openingCue:'',dodoringLetter:'read',christmasGift2026:'seen',yardGuide:'read',requestGuideSeen:true,
            nextGuest:1e12,lastSeen:now,battleGuideDone:true,boardBuilt:true,restaurantBuilt:true,restaurantLevel:2,
            hotSpringLevel:3,saunaLevel:2,farmLevel:1,merchant:{firstVisitAt:now-60000},gambler:{firstVisitAt:now-60000},
            guestWorld:{introduced:ids,guestbookGuide:'read',itemGuide:'read',merchantGuide:'read',
                preferenceGuide:'read',bagUnlocked:true,items:{twig:1234},
                recipes:['slime-pudding','tomato-soup','grilled-corn','strawberry-skewers',
                         'melon-shaved-ice','watermelon-punch','wheat-porridge','popcorn']}
        }));
    }""")
    page.goto(url + "?test=codex")
    expect(page).to_have_title("[테스트 · Codex] 모량여관")
    expect(page.locator('#test-profile')).to_be_visible()
    expect(page.locator('#test-profile')).to_have_text("테스트 · Codex")
    expect(page.locator('#test-profile')).to_have_css("background-color", "rgb(140, 41, 35)")
    expect(page.locator('#loading')).to_be_hidden(timeout=30000)
    staff = page.locator('#tabs [data-tab=staff]')
    expect(staff).to_be_disabled()
    expect(staff).to_have_text("???")
    expect(staff).to_have_accessible_name("???")
    expect(page.locator('#tabs [data-tab=relic]')).to_have_count(0)
    page.locator('#top [data-act=settings]').tap()
    expect(page.locator('.backup-codes textarea').first).to_be_hidden()
    for width, height in [(699, 600), (700, 600), (800, 500), (800, 501)]:
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_function("""() => {
            const box = sel => document.querySelector(sel).getBoundingClientRect(), sheet = box('#layer .sheet');
            return sheet.top >= box('#top').bottom + 7 && sheet.bottom <= box('#tabs').top - 7;
        }""", timeout=5000)
    page.locator('#layer .sheet [data-act=close]').first.tap()
    for width in (768, 800):
        page.set_viewport_size({"width": width, "height": 600})
        page.wait_for_function("""() => {
            const inn=document.querySelector('#world .inn'), r=inn.getBoundingClientRect();
            const x=r.left+r.width/2, y=r.top+r.height/2;
            return r.height>=55.9 && Math.abs(x-innerWidth/2)<0.5 && inn.contains(document.elementFromPoint(x,y));
        }""", timeout=5000)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator('#tabs [data-tab=bag]').tap()
    count = page.locator('.bag-count.long').first
    expect(count).to_be_visible()
    assert count.evaluate("e=>parseFloat(getComputedStyle(e).fontSize)>=12 && e.scrollWidth<=e.clientWidth+1")
    assert page.locator('.bag-stack .book-reward-label').evaluate_all("""labels => labels.length > 0 &&
        labels.every(e => parseFloat(getComputedStyle(e).fontSize) >= 12 && e.scrollWidth <= e.clientWidth+1)""")
    page.locator('#tabs [data-tab=guide]').tap()
    page.locator('[data-act=guide-open][data-id=recipes]').tap()
    page.locator('[data-act=check-entry][data-id=slime-pudding]').tap()
    marks = page.locator('.book-marks button')
    expect(marks).to_have_count(9)
    assert marks.evaluate_all("buttons=>buttons.every(b=>b.getBoundingClientRect().height>=44)")
    expect(page.locator('.book-binding[data-more-below]')).to_be_visible()
    marks.last.scroll_into_view_if_needed()
    marks.last.tap()
    expect(page.locator('.book-binding[data-more-above]')).to_be_visible()
    expect(page.locator('.book-binding[data-more-below]')).to_have_count(0)
    expect(page.locator('.book-mark[aria-pressed=true]')).to_have_text("레전드")
    expect(page.locator('.book-name h2').first).to_have_text("팝콘")
    ctx.close()


def check_item_book(browser, url):
    """Browse discovered materials and learned dishes, including spent and already read entries."""
    ctx = browser.new_context(viewport={"width": 1000, "height": 750}, locale="ko-KR",
                              has_touch=True, is_mobile=True, reduced_motion="reduce", service_workers="block")
    ctx.route("https://**/*", lambda route: route.abort())
    page = ctx.new_page()
    page.goto(url + "dev/version.json")
    page.evaluate("""() => {
        const ids=['dodoring','bami','haeba','puru','dor','namuna','jinuk'];
        localStorage.setItem('test:codex:moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
        localStorage.setItem('test:codex:dev:moonlight-inn-v1', JSON.stringify({
            v:1,season:1,innkeeper:'솔잎',inn:3,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3],boardBuilt:true,
            heroes:{},parties:[],guests:[],gold:1000,openingCue:'',dodoringLetter:'read',
            nextGuest:1e12,lastSeen:Date.now(),discovered:ids,
            guestWorld:{introduced:ids,guestbookGuide:'read',itemGuide:'read',merchantGuide:'read',
                recipes:['bone-soup','slime-pudding'],items:{twig:9,'twig:희귀':2},
                discoveredItems:['twig:희귀','slime-jelly','twig'],readCatalog:{items:['twig'],recipes:['slime-pudding']}}
        }));
    }""")
    page.goto(url + "dev/?test=codex")
    expect(page).to_have_title(re.compile(r"^\[테스트 · Codex\] 모량여관 개발판"))
    expect(page.locator('#test-profile')).to_have_text("테스트 · Codex")
    expect(page.locator('#test-profile')).to_have_css("background-color", "rgb(140, 41, 35)")
    expect(page.locator('#loading')).to_be_hidden(timeout=30000)
    slots = page.locator('.collection-page .catalog-grid > .catalog-slot')
    hidden = slots.and_(page.locator('.undiscovered[aria-hidden=true]:empty:not([data-item-bg])'))
    page.locator('[data-tab=guide]').tap()
    page.locator('[data-act=guide-open][data-id=items]').tap()
    tiles = page.locator('.catalog-slot [data-group=items]')
    expect(tiles).to_have_count(3)
    expect(hidden).to_have_count(39)
    for index, item in [(0, 'twig'), (7, 'slime-jelly'), (21, 'twig:희귀')]:
        expect(slots.nth(index).locator('[data-group=items]')).to_have_attribute('data-id', item)
    expect(page.locator('[data-group=items][data-unread]')).to_have_count(2)
    tiles.first.tap()
    spread = page.locator('.item-records .book-spread')
    expect(spread).to_have_accessible_name('나뭇가지 상세 도감')
    left_page = spread.locator('.book-left')
    stock = re.compile(r"보유\s*수량|[0-9]+개")
    expect(left_page).not_to_contain_text(stock)
    right_page = spread.locator('.book-right')
    twig_description = '여관 입구부터 모험지 곳곳에 떨어져 있는 나뭇가지이다. 어딘가 많이 쓰일 것 같다.'
    expect(right_page).to_have_text(twig_description)
    prev, next_page = page.locator('.book-flip').all()
    expect(prev).to_be_disabled()
    page.evaluate('document.fonts.ready')
    for w, h in [(1280, 800), (1000, 750), (844, 390), (960, 600)]:
        page.set_viewport_size(dict(width=w, height=h))
        page.wait_for_function("""() => {
          const c=document.querySelector('.book-content'), view=document.querySelector('#view').getBoundingClientRect();
          const r=document.querySelector('.item-records').getBoundingClientRect();
          const intro=document.querySelector('.item-records .book-right .book-intro');
          const text=intro.getBoundingClientRect(), paper=intro.parentElement.getBoundingClientRect();
          return getComputedStyle(intro).textAlign==='center' &&
            Math.abs(text.left+text.right-paper.left-paper.right)<2 &&
            Math.abs(text.top+text.bottom-paper.top-paper.bottom)<2 &&
            r.bottom<=view.bottom+1 && r.top>=view.top-1 && r.width<=view.width+1 &&
            c.scrollHeight<=c.clientHeight+1 && c.scrollWidth<=c.clientWidth+1;
        }""")
    position = spread.bounding_box()
    next_page.tap()
    expect(spread.locator('.book-name h2')).to_have_text('슬라임 젤리')
    expect(left_page).not_to_contain_text(stock)
    expect(right_page).to_have_text('물컹물컹한 촉감이고 의외로 점도가 있어서 쏟아지지 않는다.')
    page.get_by_role("button", name="희귀 책갈피").tap()
    expect(page.locator(".book-count")).to_have_text("1 / 1")
    expect(spread).to_have_accessible_name('희귀 나뭇가지 상세 도감')
    expect(left_page).not_to_contain_text(stock)
    expect(right_page).to_have_text(twig_description)
    assert spread.bounding_box() == position
    expect(prev).to_be_disabled()
    expect(next_page).to_be_disabled()
    page.get_by_role("button", name="아이템 목록으로 돌아가기").tap()
    expect(tiles.last).to_be_in_viewport()
    expect(page.locator('[data-group=items][data-unread]')).to_have_count(0)
    tiles.last.tap()
    expect(spread.locator('.item-grade')).to_have_text('[희귀]')
    expect(page.locator(".book-count")).to_have_text("3 / 3")
    page.get_by_role("button", name="일반 책갈피").tap()
    expect(page.locator(".book-count")).to_have_text("1 / 2")
    expect(left_page.locator('.item-grade')).to_have_text('[일반]')
    expect(left_page.locator('.book-name h2')).to_have_text('나뭇가지')

    # The two learned dishes keep their own numbers even when the middle recipes are missing.
    page.get_by_role("button", name="아이템 목록으로 돌아가기").tap()
    page.get_by_role("button", name="도감 선택으로 돌아가기").tap()
    recipes = page.locator('[data-act=guide-open][data-id=recipes]')
    expect(recipes).to_have_accessible_description("새 소식")
    recipes.tap()
    dishes = page.locator('.catalog-slot [data-group=recipes]')
    expect(dishes).to_have_count(2)
    expect(hidden).to_have_count(48)
    expect(slots.nth(0).locator('[data-group=recipes]')).to_have_attribute('data-id', 'slime-pudding')
    expect(slots.nth(3).locator('[data-group=recipes]')).to_have_attribute('data-id', 'bone-soup')
    expect(dishes.first).not_to_have_attribute("data-unread", "")
    expect(dishes.last).to_have_accessible_description("새 소식")
    dishes.first.tap()
    expect(spread).to_have_accessible_name('슬라임 푸딩 상세 도감')
    expect(left_page.locator('.book-village')).to_have_text('간식')
    expect(left_page.locator('.item-grade')).to_have_text('[일반]')
    expect(left_page).not_to_contain_text(stock)
    expect(right_page).to_have_text('슬라임으로 만든 푸딩. 입에서 살살 녹고 아주 부드럽다. 의외로 맛은 포도 맛이다.')
    expect(page.locator('.book-category')).to_have_text('전체 요리')
    expect(page.locator('.book-count')).to_have_text('1 / 2')
    expect(page.get_by_role('button', name='희귀 책갈피')).to_be_disabled()
    assert spread.bounding_box() == position
    next_page.tap()
    expect(spread).to_have_accessible_name('뼈다귀 스프 상세 도감')
    expect(left_page.locator('.book-folio b')).to_have_text('004')
    expect(left_page.locator('.book-village')).to_have_text('고기류')
    expect(left_page.locator('.item-illustration img')).to_have_attribute('src', asset_url('img/restaurant/order-tickets/bone-soup.webp'))
    expect(right_page).to_have_text('고운 뼈다귀를 우려서 걸쭉하게 만든 스프이다. 그럭저럭 든든하다.')
    expect(next_page).to_be_disabled()
    page.get_by_role('button', name='요리 목록으로 돌아가기').tap()
    expect(dishes.last).to_be_in_viewport()
    expect(page.locator('[data-group=recipes][data-unread]')).to_have_count(0)
    dishes.last.tap()
    expect(page.locator('.book-count')).to_have_text('2 / 2')
    page.get_by_role('button', name='일반 책갈피').tap()
    expect(page.locator('.book-count')).to_have_text('1 / 2')
    expect(spread).to_have_accessible_name('슬라임 푸딩 상세 도감')
    # A longer name and description can shrink independently on a smaller screen.
    left_page.locator(".book-name h2").evaluate("h => h.textContent = h.textContent.repeat(3)")
    right_page.locator(".book-intro").evaluate("p => p.textContent = p.textContent.repeat(10)")
    page.set_viewport_size(dict(width=1000, height=750))
    page.wait_for_function("""() => {
        const name = document.querySelector('.book-name h2'), desc = document.querySelector('.book-intro');
        return parseFloat(getComputedStyle(name).fontSize) < 24 && name.scrollWidth <= name.clientWidth + 1 &&
            parseFloat(getComputedStyle(desc).fontSize) < 17 && desc.scrollWidth <= desc.clientWidth + 1;
    }""")
    next_page.tap()
    expect(left_page.locator('.book-name h2')).to_have_text('뼈다귀 스프')
    assert right_page.locator('.book-intro').evaluate("p => parseFloat(getComputedStyle(p).fontSize) > 17")
    ctx.close()


def check(browser, url):
    ctx = browser.new_context(viewport={"width": 1000, "height": 750}, locale="ko-KR",
                              has_touch=True, is_mobile=True, reduced_motion="reduce")
    ctx.route("https://fonts.googleapis.com/**", lambda route: route.abort())
    page = ctx.new_page()
    open_fixture_storage(page, url + "dev/")
    materials = {"twig": "나뭇가지", "pebble": "돌", "leaf": "나뭇잎", "leather": "가죽",
                 "bone": "뼈다귀", "gravel": "자갈돌", "rope": "밧줄"}
    stock = dict.fromkeys(materials, 1)
    stock.update(twig=3, leaf=2)
    page.evaluate("""items => localStorage.setItem('dev:moonlight-inn-v1', JSON.stringify({
        v:1, innkeeper:'솔잎', inn:2,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2], gold:99500, heroes:{}, parties:[], lastSeen:Date.now(), openingCue:'',
        discovered:['dodoring','bami'], guestWorld:{guestbookGuide:'read',introduced:['dodoring','bami'],items,readNews:'1.0'},
        boardBuilt:true, dodoringLetter:'read', nextGuest:1e9
    }))""", stock)
    page.goto(url + "dev/")
    expect(page.locator("#tabs [data-unread]")).to_have_count(0)
    expect(page.locator('#tabs [data-tab=staff]')).to_have_accessible_name("직원")
    expect(page.locator('#tabs [data-tab=staff]')).to_be_enabled()
    page.locator('[data-tab=bag]').tap()
    check_board(page, len(materials))
    for item, name in materials.items():
        stack = page.locator(f'.bag-stack[title^="{name} ("]')
        expect(stack).to_have_text(f"{name}{stock[item]}개")
        expect(stack.locator("img")).to_have_attribute("src", asset_url(f"img/items/{item}.webp"))
    page.set_viewport_size({"width": 1024, "height": 600})
    assert page.locator(".bag-stack .book-reward-label").evaluate_all(
        "names => names.every(name => name.scrollWidth <= name.clientWidth + 1)")
    page.locator('[data-tab=guide]').tap()
    for label, count in [("아이템", len(materials)), ("요리", 0)]:
        page.get_by_role("button", name=label, exact=True).tap()
        check_board(page, count)
        expect(page.locator(".catalog-slot img")).to_have_count(count)
        if label == "아이템":
            for item, name in materials.items():
                expect(page.get_by_role("img", name=name, exact=True)).to_have_attribute("src", asset_url(f"img/items/{item}.webp"))
        expect(page.locator(".catalog-grid")).to_have_text("")
        page.get_by_role("button", name="도감 선택으로 돌아가기").tap()
    guests = page.get_by_role("button", name="손님", exact=True)
    guests.tap()
    gallery = page.get_by_role("list", name="손님 명함")
    expect(gallery).not_to_contain_text("???")
    assert all(name not in gallery.inner_html() for name in ["해바", "haeba", "푸루", "puru", "도르"])
    cards = gallery.get_by_role("listitem")
    expect(cards).to_have_count(2)
    for card, name in zip(cards.all(), ["도도링", "바미"]):
        expect(card.get_by_role("heading")).to_have_text(name)
        expect(card.get_by_role("img", name="진화 단계 1성, 최대 3성")).to_be_visible()
        expect(card.get_by_role("img", name="친밀도 하트 5개 중 1개")).to_be_visible()
    columns = {}
    for width, height in [(1000, 750), (1024, 600), (1280, 800)]:
        page.set_viewport_size({"width": width, "height": height})
        columns[width] = gallery.evaluate("el => getComputedStyle(el).gridTemplateColumns.split(' ').length")
        page.wait_for_function("""([grid,unknown])=>{
            const children=[...grid.children], first=children[0].getBoundingClientRect();
            const cols=getComputedStyle(grid).gridTemplateColumns.split(' ').length;
            return children.length%cols===0 && children.every(el=>{
                const box=el.getBoundingClientRect();
                return Math.abs(box.width-first.width)<1 && Math.abs(box.height-first.height)<1;
            }) && grid.querySelectorAll('.field-unknown').length===unknown;
        }""", arg=[gallery.element_handle(), GUEST_COUNT - 2])
        assert cards.evaluate_all("""els => {
            const [first, second] = els.map(el => el.getBoundingClientRect());
            const scroller = document.querySelector('#view'), view = scroller.getBoundingClientRect();
            return first.right < second.left && Math.abs(first.top - second.top) < 1 &&
                first.top >= view.top && second.bottom <= view.bottom + 1 &&
                scroller.scrollWidth === scroller.clientWidth;
        }""")
    assert 1 < columns[1000] <= columns[1024] < columns[1280]
    expect(gallery.get_by_role("button", name="도감 선택으로 돌아가기")).to_have_count(0)
    page.get_by_role("button", name="도감 선택으로 돌아가기").tap()
    expect(guests).to_be_visible()
    guests.tap()
    bami = cards.last.get_by_role("button", name="바미 상세 도감 열기")
    bami.tap()
    expect(page.locator(".book-name")).to_contain_text("바미")
    expect(page.locator(".book-count")).to_have_text("2 / 2")
    info = page.get_by_role("button", name="정보", exact=True)
    info.tap()
    expect(info).to_have_attribute("aria-pressed", "true")
    expect(page.locator(".book-facts dt")).to_have_text(["모험가 등급", "고유 유물"])
    expect(page.locator(".book-facts dd")).to_have_text(["F", "잠김"])
    # Every undiscovered preference shows a single question mark.
    expect(page.locator(".book-tastes dd span")).to_have_text(["?"] * 6)
    expect(page.get_by_text("고유 스킬", exact=True)).to_have_count(0)
    page.get_by_role("button", name="손님 수첩").tap()
    card_list = page.get_by_role("button", name="명함 목록으로 돌아가기")
    expect(page.get_by_role("button", name="손님 목록", exact=True)).to_have_count(0)
    card_list.tap()
    expect(bami).to_be_in_viewport()
    page.get_by_role("button", name="도도링 상세 도감 열기").tap()
    expect(page.locator(".book-name")).to_contain_text("도도링")
    page.evaluate("document.fonts.ready")
    page.set_viewport_size({"width": 1024, "height": 600})
    assert page.locator(".book-page-head").evaluate("""head => {
        const label = head.querySelector('.book-village > span:last-child');
        const range = document.createRange();
        range.selectNodeContents(label);
        const lines = range.getClientRects();
        return lines.length === 1 && lines[0].right <= head.getBoundingClientRect().right;
    }""")
    assert page.locator(".book-marks").evaluate("""nav => {
        // Bookmarks tuck under the cover's edge, but stay clear of the page and keep their label outside.
        const book = nav.parentElement, cover = book.querySelector('.book-cover').getBoundingClientRect();
        const paper = book.querySelector('.book-paper').getBoundingClientRect();
        return [...nav.querySelectorAll('button')].every(button => {
            const tab = button.getBoundingClientRect(), label = document.createRange();
            label.selectNodeContents(button);
            const text = label.getBoundingClientRect();
            return tab.left >= paper.right && tab.right <= innerWidth && tab.height >= 44 &&
                text.left >= cover.right && text.right <= tab.right;
        });
    }""")
    page.get_by_role("button", name="네이처 마을 책갈피").tap()
    expect(page.locator(".book-category")).to_have_text("네이처 마을")
    page.get_by_role("button", name="전체 손님 책갈피").tap()
    page.set_viewport_size({"width": 1000, "height": 750})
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
    expect(bami).to_be_in_viewport()

    page.locator('[data-tab=inn]').tap()
    page.locator(".village-board").tap()
    board = page.get_by_role("dialog", name="마을 게시판")
    expect(board.locator(".board-notices button:enabled")).to_have_text(["지도", "모험"])
    expect(board.locator(".board-requests")).to_be_disabled()
    expect(board.get_by_text("???", exact=True)).to_have_count(0)
    expect(board).not_to_contain_text("뉴스")
    expect(board).not_to_contain_text("예정 서비스")
    map_button = board.get_by_role("button", name="지도", exact=True)
    map_button.tap()
    page.get_by_role("dialog", name="세계지도").get_by_role("button", name="게시판으로 돌아가기").tap()
    expect(map_button).to_be_focused()
    board.get_by_role("button", name="닫기", exact=True).tap()
    expect(page.locator(".village-board")).to_be_focused()

    news = page.locator("#top").get_by_role("button", name="업데이트 뉴스", exact=True)
    expect(news).to_have_accessible_description("새 소식")
    news.tap()
    dialog = page.get_by_role("dialog", name="업데이트 뉴스", exact=True)
    expect(dialog.get_by_role("button", name="게시판으로 돌아가기")).to_have_count(0)
    paper = dialog.get_by_role("region", name="업데이트 내역")
    # A balance-only build can ship without a new issue.
    source = (Path(__file__).resolve().parents[1] / "dev/index.html").read_text(encoding="utf-8")
    expect(page.locator("#app-version")).to_have_text("v" + re.search(r"DEV_VERSION='([^']+)'", source)[1])
    version = "v" + re.search(r"const DEV_NEWS=\[\s*\{v:'([^']+)'", source)[1]
    latest = paper.locator("article").first
    expect(latest.get_by_role("heading", level=3)).to_have_text(
        re.compile(r"^" + re.escape(version) + r" / \d{4}\.\d{2}\.\d{2} / \d{2}:\d{2}$"))
    # Only the five newest issues stay on the board, newest first.
    expect(paper.locator("article")).to_have_count(5)
    issues = paper.locator("article").evaluate_all("""els => els.map(el => [
        el.querySelector('h3').textContent.split(' / ').slice(1).join(' '), el.querySelectorAll('h4').length])""")
    assert issues == sorted(issues, key=lambda issue: issue[0], reverse=True) and all(titles for _, titles in issues), issues
    paper.evaluate("el => el.scrollTop = el.scrollHeight")
    page.wait_for_function("""el => el.scrollTop > 0 && el.scrollTop + el.clientHeight >= el.scrollHeight - 2""",
                           arg=paper.element_handle())
    dialog.get_by_role("button", name="닫기", exact=True).tap()
    expect(news).not_to_have_attribute("data-unread", "")
    expect(news).to_be_focused()
    news.tap()
    page.keyboard.press("Escape")
    expect(dialog).to_be_visible()
    dialog.get_by_role("button", name="닫기", exact=True).tap()
    expect(news).to_be_focused()

    shop = page.locator('#tabs button').last
    expect(shop).to_have_attribute("data-tab", "shop")
    expect(shop).to_have_accessible_name("상점 잠김")
    expect(shop).to_be_disabled()
    expect(shop.locator("i, img")).to_have_count(0)
    shop.tap(force=True)
    shop.click(force=True)
    expect(page.locator('#tabs [data-tab="inn"]')).to_have_attribute("aria-current", "page")
    expect(page.locator(".shop-page")).to_have_count(0)
    shop.evaluate("button => button.focus()")
    expect(shop).not_to_be_focused()
    handbook = page.locator('#tabs [data-tab="guide"]')
    handbook.tap()
    settings = page.locator('#top').get_by_role("button", name="설정", exact=True)
    settings.tap()
    dialog = page.get_by_role("dialog", name="설정", exact=True)
    expect(dialog.get_by_role("button", name="닫기")).to_be_focused()
    open_settings_page(dialog, "save")
    dialog.locator(".backup-codes summary").tap()
    backup = dialog.get_by_label("불러올 코드")
    backup.fill("백업 코드")
    backup.press("Control+a")
    assert backup.evaluate("el => el.selectionEnd - el.selectionStart === el.value.length")
    assert backup.evaluate("""el => el.dispatchEvent(new MouseEvent('contextmenu',
        {bubbles:true, cancelable:true}))""")
    dialog.get_by_role("button", name="코드로 불러오기").tap()
    expect(backup).to_have_value("백업 코드")
    dialog.get_by_role("button", name="닫기").tap()
    expect(settings).to_be_focused()
    expect(handbook).to_have_attribute("aria-current", "page")
    for width, height in [(1000, 750), (1280, 800), (1024, 600), (1180, 820)]:
        page.set_viewport_size({"width": width, "height": height})
        expect(news.get_by_text("업데이트 뉴스", exact=True)).to_be_visible()
        expect(settings.get_by_text("설정", exact=True)).to_be_visible()
        assert news.evaluate("""button => {
            const b = button.getBoundingClientRect(), gold = document.querySelector('#res').getBoundingClientRect();
            const header = button.closest('header').getBoundingClientRect();
            const s = document.querySelector('#top [data-act="settings"]').getBoundingClientRect();
            return [b,s].every(r=>r.width>=44 && r.height>=44) && b.left>gold.right &&
                b.right<s.left && b.top===s.top && s.right<=header.right && header.right-s.right<=25 &&
                b.top<gold.bottom && b.bottom>gold.top && document.body.scrollWidth<=innerWidth;
        }"""), (width, height)
        expect(shop).to_have_accessible_name("상점 잠김")
    ctx.close()

    early = browser.new_context(locale="ko-KR", has_touch=True)
    page = early.new_page()
    open_fixture_storage(page, url + "dev/")
    page.evaluate("""() => localStorage.setItem('dev:moonlight-inn-v1', JSON.stringify({
        v:1, innkeeper:'솔잎', inn:1, gold:0, heroes:{}, parties:[], openingCue:'', discovered:['dodoring'],
        guestWorld:{guestbookGuide:'read',introduced:['dodoring']}, seen:{도도링:2}, dodoringLetter:'read', lastSeen:Date.now()
    }))""")
    page.goto(url + "dev/")
    news = page.locator("#top").get_by_role("button", name="업데이트 뉴스", exact=True)
    news.tap()
    page.get_by_role("dialog", name="업데이트 뉴스").get_by_role("button", name="닫기", exact=True).tap()
    expect(news).to_be_focused()
    expect(page.locator('#tabs [data-tab=staff]')).to_be_enabled()
    for tab, label in [("bag", "가방 잠김"), ("battle", "전투 잠김"), ("shop", "상점 잠김")]:
        locked = page.locator(f'#tabs [data-tab={tab}]')
        expect(locked).to_have_accessible_name(label)
        expect(locked).to_be_disabled()
    page.locator('[data-tab=guide]').tap()
    page.get_by_role("button", name="손님", exact=True).tap()
    gallery = page.get_by_role("list", name="손님 명함")
    expect(gallery.get_by_role("listitem")).to_have_count(1)
    expect(gallery.locator(".field-unknown")).to_have_count(GUEST_COUNT - 1)
    expect(gallery.get_by_role("heading")).to_have_text("도도링")
    expect(gallery.get_by_role("button", name="바미 상세 도감 열기")).to_have_count(0)
    assert all(name not in gallery.inner_html() for name in ["바미", "bami", "해바", "haeba", "푸루", "puru", "도르", "나무나"])
    early.close()


def check_relic_lock(browser, url):
    """A previously unlocked relic stays saved without opening its tab or flagging the guide."""
    collector = browser.new_context(locale="ko-KR", has_touch=True, reduced_motion="reduce", service_workers="block")
    collector.route("https://**/*", lambda route: route.abort())
    page = collector.new_page()
    key = 'test:codex:dev:moonlight-inn-v1'
    page.goto(url + 'dev/version.json')
    page.evaluate("""key => {
        localStorage.setItem('test:codex:moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
        localStorage.setItem(key,JSON.stringify({
            v:1,season:1,innkeeper:'솔잎',inn:2,gold:1000,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2],
            heroes:{},parties:[],guests:[],openingCue:'',discovered:['dodoring','bami'],
            guestWorld:{guestbookGuide:'read',introduced:['dodoring','bami'],relicsUnlocked:true,
                relics:{dodoring:2},unread:{relics:['dodoring'],bonds:['dodoring']}},
            seen:{도도링:71,바미:1},affinity:{dodoring:4},affinityNotices:[],nextGuest:1e9,
            dodoringLetter:'read',lastSeen:Date.now()
        }));
    }""", key)
    page.goto(url + 'dev/?test=codex')
    staff = page.locator('#tabs [data-tab=staff]')
    guide = page.locator('#tabs [data-tab=guide]')
    for attempt in range(2):
        if attempt:
            page.reload()
        expect(page).to_have_title(re.compile(r"^\[테스트 · Codex\] 모량여관 개발판"))
        expect(page.locator('#test-profile')).to_have_text('테스트 · Codex')
        expect(page.locator('#test-profile')).to_have_css('background-color', 'rgb(140, 41, 35)')
        expect(page.locator('#loading')).to_be_hidden(timeout=30000)
        expect(staff).to_be_enabled()
        expect(staff).to_have_accessible_name('직원')
        expect(staff).not_to_have_attribute('data-unread', '')
        expect(guide).not_to_have_attribute('data-unread', '')
        staff.tap()
        expect(page.locator('#view .team-book')).to_have_accessible_name('직원')
        expect(page.locator('#view .team-empty')).to_be_visible()
        expect(staff).to_have_attribute('aria-current', 'page')
        expect(page.locator('#layer')).to_be_hidden()
        page.locator('#tabs [data-tab=inn]').tap()
        expect(page.locator('#tabs [data-tab=inn]')).to_have_attribute('aria-current', 'page')
        expect(page.locator('.relic-collection')).to_have_count(0)
        expect(page.locator('#tabs [data-tab=bag]')).to_be_disabled()
        expect(page.locator('#tabs [data-tab=shop]')).to_be_disabled()
        guide.tap()
        page.locator('[data-act=guide-open][data-id=guests]').tap()
        page.get_by_role('button', name='도도링 상세 도감 열기').tap()
        page.locator('.book-sections [data-id=bonds]').tap()
        expect(page.locator('.book-facts dd').nth(1)).to_have_text('잠김')
        expect(page.locator('.book-owned-relic')).to_have_count(0)
    saved = page.evaluate('k=>JSON.parse(localStorage.getItem(k))', key)
    assert saved['guestWorld']['relics'] == {'dodoring': 2}
    assert saved['affinity']['dodoring'] == 4
    collector.close()


def check_haeba_debut(browser, url):
    ctx = browser.new_context(locale="ko-KR", has_touch=True, viewport={"width": 1000, "height": 750})
    page = ctx.new_page()
    now = datetime(2026, 12, 3, 10, tzinfo=timezone.utc)
    page.clock.install(time=now)
    page.clock.pause_at(now + timedelta(seconds=1))
    open_fixture_storage(page, url + "dev/")
    page.evaluate("""() => localStorage.setItem('dev:moonlight-inn-v1', JSON.stringify({
        v:1, innkeeper:'솔잎', inn:2,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2], gold:70, heroes:{}, parties:[], openingCue:'', discovered:['dodoring','bami'],
        guestWorld:{guestbookGuide:'read',introduced:['dodoring','bami']}, seen:{도도링:1,바미:1},
        guests:['dodoring','bami'].map(characterId=>({characterId,total:10800000,left:10800000,roomRate:6})),
        boardBuildEnd:1000, nextGuest:5000, dodoringLetter:'read', lastSeen:Date.now()
    }))""")
    page.goto(url + "dev/?t=10:00")
    page.locator("#loading.done").wait_for(state="attached")
    scene = page.get_by_role("region", name="해바와의 첫 만남")
    speech = page.locator("#opening .opening-speech")
    line = speech.locator(".opening-line")
    page.clock.run_for(1500)
    expect(page.locator(".village-board")).to_have_attribute("data-stage", "built")
    expect(page.locator(".room-count b")).to_have_text("2 / 2")
    expect(scene).to_be_hidden()
    page.clock.run_for(4000)
    completed = page.get_by_role("dialog", name="마을 게시판 건설 완료!")
    expect(completed).to_contain_text("세계지도 열람")
    expect(scene).to_be_hidden()
    completed.get_by_role("button", name="확인").tap()
    expect(scene).to_be_visible()
    expect(scene.locator(".guest-sprite")).to_have_attribute("data-sheet", asset_url("img/guests/haeba/side-left.webp"))
    for _ in range(35):
        if speech.is_visible():
            break
        page.clock.run_for(500)
    expect(line).to_have_text("안녕하세요. 이런 곳에 여관이 있네요?")
    board = page.locator(".board-finished").bounding_box()
    actor = scene.locator(".opening-actor").bounding_box()
    assert board["x"] < actor["x"] + actor["width"] / 2 < board["x"] + board["width"]
    speech.tap()
    expect(line).to_have_text("저는 정원사 해바입니다.")
    speech.tap()
    expect(line).to_have_text("이 근처에서 씨앗을 모으고, 직접 키운 식물도 팔아요.")
    speech.tap()
    page.clock.run_for(900)
    expect(speech).to_be_hidden()
    expect(scene.get_by_role("img", name="해바 · 미소")).to_be_visible()
    page.clock.run_for(1300)
    expect(line).to_have_text("여관 주변에 꽃을 심고 싶으시면 말씀해 주세요.")
    page.reload()
    expect(line).to_have_text("여관 주변에 꽃을 심고 싶으시면 말씀해 주세요.")
    speech.tap()
    expect(line).to_have_text("아주 예쁜 꽃으로 골라 드릴게요.")
    speech.tap()
    page.clock.run_for(850)
    expect(scene.locator(".guest-sprite")).to_have_attribute("data-sheet", asset_url("img/guests/haeba/side-right.webp"))
    assert page.evaluate("!JSON.parse(localStorage.getItem('dev:moonlight-inn-v1')).discovered.includes('haeba')")
    for _ in range(35):
        if not scene.is_visible():
            break
        page.clock.run_for(500)
    notice = page.get_by_role("dialog")
    expect(notice.get_by_role("heading", name="해바", exact=True)).to_be_visible()
    expect(notice.get_by_role("img", name="해바 증명사진")).to_be_visible()
    notice.get_by_role("button", name="확인").tap()
    page.reload()
    saved = page.evaluate("JSON.parse(localStorage.getItem('dev:moonlight-inn-v1'))")
    assert saved["seen"]["해바"] == 1 and saved["discovered"].count("haeba") == 1
    assert saved["gold"] == 70 and saved["guestJournals"]["haeba"]["trip"]["leftMs"] > 0
    assert [stay["characterId"] for stay in saved["guests"]] == ["dodoring", "bami"]
    expect(scene).to_be_hidden()
    ctx.close()


def check_puru_debut(browser, url):
    ctx = browser.new_context(locale="ko-KR", has_touch=True, viewport={"width": 1000, "height": 750})
    ctx.add_init_script("Math.random = () => 0.99")
    page = ctx.new_page()
    now = datetime(2026, 12, 4, 10, tzinfo=timezone.utc)
    page.clock.install(time=now)
    page.clock.pause_at(now + timedelta(seconds=1))
    open_fixture_storage(page, url + "dev/")
    page.evaluate("""() => localStorage.setItem('dev:moonlight-inn-v1', JSON.stringify({
        v:1, innkeeper:'솔잎', inn:1, gold:0, buildEnd:1000, heroes:{}, parties:[], openingCue:'', discovered:['dodoring'],
        guestWorld:{guestbookGuide:'read',introduced:['dodoring'],bagUnlocked:true,itemGuide:'read'}, seen:{도도링:1}, nextGuest:5000,
        dodoringLetter:'read', lastSeen:Date.now()
    }))""")
    page.goto(url + "dev/?t=15:00")
    page.locator("#loading.done").wait_for(state="attached")
    scene = page.get_by_role("region", name="푸루와의 첫 만남")
    speech = scene.locator(".opening-speech")
    line = speech.locator(".opening-line")
    actor = scene.locator(".opening-actor")
    notice = page.get_by_role("dialog")
    page.clock.run_for(2000)
    expect(page.get_by_role("region", name="바미와의 첫 만남")).to_be_visible()
    expect(notice).to_have_count(0)
    expect(scene).to_be_hidden()
    page.get_by_role("button", name="장면 건너뛰기", exact=True).tap()
    page.get_by_role("alertdialog", name="장면을 건너뛸까요?").get_by_role("button", name="건너뛰기", exact=True).tap()
    expect(notice).to_have_accessible_name("여관 2레벨 업그레이드 완료!")
    expect(notice).to_contain_text("5골드 → 6골드")
    expect(notice).to_contain_text("마을 게시판 건설 해금")
    expect(notice).to_contain_text("게시판 일반·희귀 모험 해금")
    notice.get_by_role("button", name="확인").tap()
    expect(notice).to_have_accessible_name("웰컴 이벤트")
    expect(notice).to_contain_text("애플북")
    expect(page.get_by_role("region", name="바미와의 첫 만남")).to_be_hidden()
    notice.get_by_role("button", name="확인").tap()
    expect(notice).to_have_accessible_name("운영자 선물")
    notice.get_by_role("button", name="받기").tap()
    page.clock.run_for(6000)
    expect(notice.get_by_role("heading", name="바미", exact=True)).to_be_visible()
    notice.get_by_role("button", name="확인").tap()
    page.clock.run_for(15000)
    expect(line).to_have_text("약초가 여기…")
    assert actor.bounding_box()["x"] >= 1000
    speech.tap()
    page.clock.run_for(1500)
    expect(actor.locator(".guest-sprite")).to_have_attribute("data-sheet", asset_url("img/guests/puru/side-left.webp"))
    first_x = actor.bounding_box()["x"]
    page.clock.run_for(500)
    assert actor.bounding_box()["x"] < first_x
    for _ in range(36):
        if speech.is_visible():
            break
        page.clock.run_for(500)
    expect(line).to_have_text("아닛!")
    speech.tap()
    expect(line).to_have_text("나를 위한 쉼터가 여기 있었다니!")
    page.reload()
    expect(line).to_have_text("나를 위한 쉼터가 여기 있었다니!")
    expect(scene.get_by_role("button", name="장면 건너뛰기", exact=True)).to_be_visible()
    assert page.evaluate("!JSON.parse(localStorage.getItem('dev:moonlight-inn-v1')).discovered.includes('puru')")
    speech.tap()
    page.clock.run_for(1000)
    expect(speech).to_be_hidden()
    expect(scene.get_by_role("img", name="푸루 · 미소")).to_be_visible()
    page.clock.run_for(1200)
    expect(line).to_have_text("운명이야…")
    for width, height in [(1000,750),(1280,800),(844,390),(390,844)]:
        page.set_viewport_size({"width":width,"height":height})
        page.clock.run_for(64)
        expect(line).to_be_in_viewport()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.set_viewport_size({"width":1000,"height":750})
    speech.tap()
    page.clock.run_for(900)
    expect(actor.locator(".guest-sprite")).to_have_attribute("data-sheet", asset_url("img/guests/puru/side-left.webp"))
    page.clock.run_for(6000)
    expect(notice.get_by_role("heading", name="푸루", exact=True)).to_be_visible()
    notice.get_by_role("button", name="확인").tap()
    page.reload()
    expect(scene).to_be_hidden()
    expect(page.locator(".room-count b")).to_have_text("1 / 2")
    expect(page.locator(".guest-name", has_text="푸루")).to_be_visible()
    saved = page.evaluate("JSON.parse(localStorage.getItem('dev:moonlight-inn-v1'))")
    assert saved["seen"]["푸루"] == saved["discovered"].count("puru") == 1
    assert saved["guestJournals"]["puru"]["trip"] is None
    page.locator('[data-tab=guide]').tap()
    page.get_by_role("button", name="손님", exact=True).tap()
    gallery = page.get_by_role("list", name="손님 명함")
    expect(gallery.get_by_role("heading")).to_have_text(["도도링", "바미", "푸루"])
    expect(gallery.get_by_role("listitem")).to_have_count(3)
    expect(gallery.locator(".field-unknown")).to_have_count(GUEST_COUNT - 3)
    ctx.close()


def check_dor_debut(browser, url, captures=None):
    ctx = browser.new_context(locale="ko-KR", has_touch=True, viewport={"width": 1000, "height": 750})
    ctx.add_init_script("Math.random = () => .99")  # The ordinary draw would favor Namuna.
    page = ctx.new_page()
    now = datetime(2026, 12, 5, 10, tzinfo=timezone.utc)
    page.clock.install(time=now)
    page.clock.pause_at(now + timedelta(seconds=1))
    open_fixture_storage(page, url + "dev/")
    page.evaluate("""() => {
        const ids=['dodoring','bami','haeba','puru'];
        localStorage.setItem('dev:moonlight-inn-v1',JSON.stringify({
            v:1,innkeeper:'솔잎',inn:2,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2],buildEnd:1000,boardBuilt:true,gold:300,nextGuest:5000,heroes:{},parties:[],
            openingCue:'',dodoringLetter:'read',discovered:ids,guestWorld:{guestbookGuide:'read',introduced:ids},
            seen:{도도링:1,바미:1,해바:1,푸루:1},lastSeen:Date.now()
        }));
    }""")
    page.goto(url + "dev/?t=16:30")
    scene = page.get_by_role("region", name="도르와의 첫 만남")
    spring = page.locator(".hot-spring")
    actor = scene.locator(".opening-actor")
    sprite = actor.locator(".guest-sprite")
    speech = scene.locator(".opening-speech")
    line = speech.locator(".opening-line")
    gift = scene.get_by_role("group", name="도르가 건네는 온천 재료")
    guide = page.locator("#upgrade-guide")
    def saved():
        return page.evaluate("JSON.parse(localStorage.getItem('dev:moonlight-inn-v1'))")

    page.clock.run_for(1500)
    expect(spring).to_have_accessible_name("온천 건설")
    expect(scene).to_be_hidden()
    page.clock.run_for(4100)
    expect(scene).to_be_hidden()
    page.get_by_role("dialog", name="여관 3레벨 업그레이드 완료!").get_by_role("button", name="확인").tap()
    page.clock.run_for(500)
    # 도르가 완공 안내 중 도착했으면 첫 만남을 마친 뒤 선물 창을 연다.
    expect(page.get_by_role("dialog", name="웰컴 이벤트")).to_have_count(0)
    assert saved()["shopWelcomePending"] and saved()["costume"]["tickets"] == 1
    expect(sprite).to_have_attribute("data-sheet", asset_url("img/guests/dor/side-left.webp"))
    entry_x = actor.bounding_box()["x"]
    page.clock.run_for(400)
    assert actor.bounding_box()["x"] < entry_x
    for _ in range(20):
        if speech.is_visible():
            break
        page.clock.run_for(500)
    expect(line).to_have_text("요즘 일이 무척 고되군.")
    speech.tap()
    expect(line).to_have_text("어디서 잠깐 쉬었다 가면 좋겠는데.")
    speech.tap()
    page.clock.run_for(650)
    expect(line).to_have_text("아니, 이런 곳에 여관이 있었나?")
    expect(sprite).to_have_attribute("data-sheet", re.compile("depart-left"))
    for width, height in [(1280,800),(844,390),(390,844),(1000,750)]:
        page.set_viewport_size({"width":width,"height":height})
        page.clock.run_for(100)
        expect(line).to_be_in_viewport()
        site, guest = spring.bounding_box(), actor.bounding_box()
        assert site["x"] < guest["x"] + guest["width"]/2 < site["x"] + site["width"]
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if captures:
        page.screenshot(path=captures / "moryang-dor-first-meeting.png")
    speech.tap()
    page.clock.run_for(800)
    expect(sprite).to_have_attribute("data-sheet", asset_url("img/guests/dor/front.webp"))
    for text in ["정말 고맙군.", "이런 길목엔 쉬어 갈 데가 하나쯤 있어야지.", "앞으로 잘 부탁하네."]:
        expect(line).to_have_text(text)
        speech.tap()
    page.clock.run_for(900)
    expect(speech).to_be_hidden()
    page.clock.run_for(1300)
    expect(line).to_have_text("참, 여관을 꾸리는 데 이 자재가 요긴하겠군.")
    assert saved()["guestWorld"]["items"] == {}
    speech.tap()
    expect(gift.locator(".opening-material")).to_have_text(["돌2개","나뭇가지2개"])
    assert saved()["guestWorld"]["items"] == {"pebble":2,"twig":2}
    page.reload()
    expect(gift).to_be_visible()
    for width, height in [(390,844),(844,390),(1280,800),(1000,750)]:
        page.set_viewport_size({"width":width,"height":height})
        page.clock.run_for(64)
        expect(gift).to_be_in_viewport()
    expect(guide).to_be_hidden()
    assert "dor" not in saved()["discovered"]
    page.clock.run_for(1850)
    if captures:
        page.screenshot(path=captures / "moryang-dor-first-materials.png")
    page.clock.run_for(1000)
    expect(line).to_have_text("필요한 데 쓰게. 또 들르겠네.")
    speech.tap()
    page.clock.run_for(750)
    expect(sprite).to_have_attribute("data-sheet", asset_url("img/guests/dor/side-right.webp"))
    exit_x = actor.bounding_box()["x"]
    page.clock.run_for(300)
    assert actor.bounding_box()["x"] > exit_x
    page.clock.run_for(7000)
    notice = page.get_by_role("dialog")
    expect(notice).to_have_accessible_name("웰컴 이벤트")
    expect(notice.locator(".welcome-gift")).to_have_text("코스튬 뽑기권 1장")
    notice.get_by_role("button", name="확인").tap()
    assert not saved()["shopWelcomePending"] and saved()["costume"]["tickets"] == 1
    expect(notice.get_by_role("heading", name="도르", exact=True)).to_be_visible()
    expect(notice.get_by_role("img", name="도르 증명사진")).to_be_visible()
    expect(notice).not_to_contain_text("undefined")
    expect(guide).to_be_hidden()
    state = saved()
    assert state["seen"]["도르"] == state["discovered"].count("dor") == 1 and state["gold"] == 300
    assert state["guestJournals"]["dor"]["trip"]["pendingLoot"]["rank"] == "F"
    notice.get_by_role("button", name="확인").tap()
    expect(guide).to_have_attribute("data-step", "bag")
    page.locator('#tabs [data-tab="bag"]').tap()
    for name in ["돌", "나뭇가지"]:
        expect(page.locator(".bag-stack").filter(has_text=name)).to_have_text(name+"2개")
    ctx.close()


def check_instant_guest_notice(page, tab):
    notice = page.get_by_role("dialog", name="새로운 손님이 등장했어요!")
    expect(notice).to_be_visible()
    expect(page.locator('.guest-walk[data-arriving]')).to_have_count(0)
    expect(page.locator("#opening")).to_be_hidden()
    expect(page.locator("#tabs")).to_be_visible()
    expect(page.locator(f'#tabs [data-tab="{tab}"]')).to_have_attribute("aria-current", "page")
    return notice


def check_level7_visit(browser, url, guest_id, captures=None, *, public=False):
    """Only the new guest is waiting when an existing level 7 inn reopens."""
    reflect, lightning, thrust = "360", "360", "90"
    name, number, intro, skill_name, description = {
        "dulian": ("둘이안", "016", "네이처 마을의 대장장이.", "가시 방패", f"다음에 받는 피해를 1번 (30%) 줄이고, 때린 몬스터에게 ({reflect})의 피해를 되돌려 준다."),
        "jweri": ("줴리", "022", "애니모을의 보급관.", "보급 상자", "수레에서 비상식량을 꺼내 주인의 체력을 15 회복한다."),
        "sleepy-duck": ("덕철이", "023", "잠꾸러기 마법사", "번개 창", f"일직선으로 번개를 쏘아 ({lightning})의 데미지를 입힌다."),
        "hamtori": ("햄토리", "024", "애니모을의 날쌘 펜서.", "질풍 찌르기", f"눈에 안 보이게 4번 찌른다. 한 번에 {thrust}의 피해."),
    }[guest_id]
    size = {"width": 1000, "height": 750}
    ctx = browser.new_context(viewport=size, screen=size, has_touch=True, is_mobile=True, locale="ko-KR",
                              reduced_motion="reduce", service_workers="block")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    now = datetime(2026, 12, 20, 5, tzinfo=timezone.utc)
    page.clock.install()
    page.clock.set_fixed_time(now)
    base = url if public else url + "dev/"
    page.goto(base + "version.json")
    page.evaluate("""([guest, edition]) => {
        const ids=['dodoring','bami','haeba','puru','dor','namuna','jinuk','bosong','yeoul','beoseo',
                   'danhong','chamusae','soongi','solpangu','eunaeng','mogu','todok','miyo','dulian',
                   'sleepy-duck','hamtori','jweri'].filter(id=>id!==guest);
        const trip={id:'observe-ants',name:'개미 관찰하기',durationMs:900000,leftMs:900000,xp:150,items:{}};
        const guestJournals=Object.fromEntries(ids.map(id=>[id,{trip}]));
        const key=edition==='public'?'test:codex:moonlight-inn-v1':'test:codex:dev:moonlight-inn-v1';
        localStorage.setItem('test:codex:moonlight-inn-v1:'+edition+':confirmed-release',edition==='public'?'999.0':'999.0/999.0');
        localStorage.setItem(key, JSON.stringify({
            v:1,season:1,innkeeper:'솔잎',inn:7,yardGuide:'read',gold:1000,examGiftClaimed:true,examGiftMaterialsClaimed:true,
            updateGift18:'seen',christmasGift2026:'seen',battleGuideDone:true,welcomeLevels:[2,3,5],boardBuilt:true,guestJournals,
            heroes:{},parties:[],guests:[],openingCue:'',dodoringLetter:'read',discovered:ids,
            nextGuest:2000,lastSeen:Date.now(),guestWorld:{introduced:ids,guestbookGuide:'read',
            merchantGuide:'read',preferenceGuide:'read',itemGuide:'read'}
        }));
    }""", [guest_id, "public" if public else "dev"])
    page.goto(base + ("?test=codex" if public else "?t=14:00&test=codex"))
    expect(page).to_have_title("[테스트 · Codex] 모량여관" + ("" if public else " 개발판"))
    badge = page.locator("#test-profile")
    expect(badge).to_be_visible()
    expect(badge).to_have_text("테스트 · Codex")
    expect(badge).to_have_css("background-color", "rgb(140, 41, 35)")
    expect(page.locator("#loading")).to_be_hidden(timeout=30000)
    page.clock.set_fixed_time(now + timedelta(seconds=4))
    notice = check_instant_guest_notice(page, "inn")
    expect(notice.get_by_role("heading", name=name)).to_be_visible()
    expect(notice.get_by_alt_text(name + " 증명사진")).to_have_attribute("src", asset_url(f"img/guests/{guest_id}/portrait.webp"))
    expect(notice).to_contain_text(intro)
    page.evaluate("document.fonts.ready")
    if captures:
        page.screenshot(path=captures / f"{guest_id}-first-visit.png")
    notice.get_by_role("button", name="확인").tap()
    page.locator('#tabs [data-tab="guide"]').tap()
    page.locator('[data-act="guide-open"][data-id="guests"]').tap()
    page.locator(f'.field-open[data-id="{guest_id}"]').tap()
    expect(page.locator(".book-name h2")).to_have_text(name)
    expect(page.locator(".book-village")).to_contain_text("네이처 마을" if guest_id == "dulian" else "애니모을")
    expect(page.locator(".book-folio b")).to_have_text(number)
    expect(page.locator(".book-intro")).to_contain_text(intro)
    if guest_id == "jweri":
        expect(page.locator(".book-intro p").last).to_have_text("아 줴줴리야~")
        assert page.locator(".book-panels").evaluate("el => el.scrollWidth <= el.clientWidth + 1")
    page.locator('.book-sections [data-id="bonds"]').tap()
    skill = page.locator(".book-skill")
    expect(page.locator(".book-facts dd").first).to_have_text("E" if guest_id == "jweri" else "D")
    expect(skill.locator(".book-skill-title")).to_have_text(skill_name)
    expect(skill.get_by_role("img", name="일반 등급")).to_be_visible()
    expect(skill.locator("p")).to_have_text(description)
    if guest_id == "sleepy-duck":
        expect(skill.locator("use")).to_have_attribute("href", "#book-icon-lightning-spear")
        expect(skill.locator(".book-skill-value")).to_have_text(f"({lightning})")
    elif guest_id == "dulian":
        expect(skill.locator("use")).to_have_attribute("href", "#book-icon-thorn-shield")
    elif guest_id == "jweri":
        expect(skill.locator("use")).to_have_attribute("href", "#book-icon-supply-box")
    elif guest_id == "hamtori":
        expect(skill.locator("use")).to_have_attribute("href", "#book-icon-gale-thrust")
    for w, h in [(1000,750),(1280,800),(960,600),(844,390)]:
        page.set_viewport_size({"width":w,"height":h})
        expect(skill).to_be_in_viewport(ratio=1)
        assert skill.evaluate("e=>e.scrollWidth<=e.clientWidth+1 && document.documentElement.scrollWidth<=innerWidth")
        if captures:
            page.screenshot(path=captures / f"{guest_id}-skill-{w}.png")
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    ctx.close()


def check_jinuk_visit(browser, url, captures=None):
    ctx = browser.new_context(viewport={"width": 1000, "height": 750}, has_touch=True, locale="ko-KR")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    now = datetime(2026, 12, 6, 4, tzinfo=timezone.utc)
    page.clock.install(time=now)
    page.clock.pause_at(now + timedelta(seconds=1))
    open_fixture_storage(page, url + "dev/")
    key = "dev:moonlight-inn-v1"
    page.evaluate("""key => {
        const ids=['dodoring','bami','haeba','puru','dor','namuna'];
        localStorage.setItem(key, JSON.stringify({v:1,innkeeper:'솔잎',inn:3,gold:1200,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3],boardBuilt:true,hotSpringLevel:1,
            heroes:{},parties:[],openingCue:'',dodoringLetter:'read',discovered:ids,nextGuest:2000,lastSeen:Date.now(),
            guestWorld:{guestbookGuide:'read',introduced:ids,preferenceGuide:'read'}}));
    }""", key)
    page.goto(url + "dev/?t=13:00")
    page.locator("#loading.done").wait_for(state="attached")
    # An open dialog finishes first. The guest notice must be visible on the same tick it closes.
    page.clock.run_for(600)
    page.locator('#top [data-act="settings"]').tap()
    page.clock.run_for(2500)
    expect(page.locator("#settings-title")).to_be_visible()
    expect(page.locator(".guest-walk[data-arriving]")).to_have_count(0)
    page.locator('#layer button[data-act="close"]').tap()
    notice = check_instant_guest_notice(page, "inn")
    expect(notice.get_by_role("heading", name="지눅")).to_be_visible()
    expect(page.locator("#tabs")).to_be_visible()
    expect(notice).to_contain_text("온천 냄새")
    expect(notice.get_by_alt_text("지눅 증명사진")).to_have_attribute("src", asset_url("img/guests/jinuk/portrait.webp"))
    expect(page.locator(".spring-basin .guest-service")).to_have_count(0)
    page.reload()
    page.locator("#loading.done").wait_for(state="attached")
    page.clock.run_for(600)
    expect(notice).to_be_visible()
    if captures:
        page.screenshot(path=captures / "모량여관-지눅-새손님.png")
    notice.get_by_role("button", name="확인").tap()
    bather = page.locator(".spring-basin .guest-service")
    expect(bather.locator(".guest-sprite")).to_have_attribute("data-sheet", asset_url("img/hot-spring/soak-jinuk.webp"))
    expect(bather.get_by_role("img", name="지눅 · 기쁨")).to_be_visible()
    expect(page.locator(".room-count")).to_contain_text("1 / 3")
    if captures:
        page.screenshot(path=captures / "모량여관-지눅-온천.png")
    page.reload()
    expect(notice).to_be_hidden()
    expect(bather).to_be_visible()
    saved = page.evaluate("key => JSON.parse(localStorage.getItem(key))", key)
    assert saved["seen"]["지눅"] == 1 and saved["guestJournals"]["jinuk"]["known"] == ["service:hot-spring"]
    assert not errors, errors
    ctx.close()


def check_namuna_visit(browser, url, captures=None):
    intro = "단골마다 좋아하는 차를 기억한다. 가끔은 찻잔에게도 오늘은 어떤 손님과 함께하고 싶은지 물어본다."
    for spring in (False, True):
        ctx = browser.new_context(viewport={"width": 1000, "height": 750}, has_touch=True, locale="ko-KR")
        ctx.add_init_script("Math.random = () => .99")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        now = datetime(2026, 12, 6, 3, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.clock.pause_at(now + timedelta(seconds=1))
        open_fixture_storage(page, url + "dev/")
        key = "dev:moonlight-inn-v1"
        page.evaluate("""([key,spring]) => {
            const ids=['dodoring','bami','haeba','puru','dor'];
            if(spring)ids.push('jinuk');
            const residents=spring?ids.slice(0,2):[];
            const guests=residents.map((characterId,i)=>({id:i+1,characterId,total:7200000,left:7200000,
                roomRate:7,extraRolls:1,wantsService:false}));
            localStorage.setItem(key,JSON.stringify({v:1,innkeeper:'솔잎',inn:3,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3],boardBuilt:true,hotSpringLevel:Number(spring),quickTimers:!spring,
                gold:1200,heroes:{},parties:[],guests,discovered:ids,guestWorld:{guestbookGuide:'read',introduced:ids},openingCue:'',
                dodoringLetter:'read',nextGuest:2000,lastSeen:Date.now()}));
        }""", [key, spring])
        page.goto(url + "dev/?t=14:30")
        page.locator("#loading.done").wait_for(state="attached")
        if not spring:
            page.clock.run_for(600)
            page.locator('#tabs [data-tab="guide"]').tap()
            expect(page.locator('#tabs [data-tab="guide"]')).to_have_attribute("aria-current", "page")
        # nextGuest is 2 seconds. Another tab keeps the notice waiting until the player is back at the inn.
        page.clock.run_for(2500 if not spring else 3100)
        if not spring:
            assert page.evaluate("key=>JSON.parse(localStorage.getItem(key)).newGuestNotice", key) == "namuna"
            expect(page.locator("#layer")).to_be_hidden()
            expect(page.locator('#tabs [data-tab="guide"]')).to_have_attribute("aria-current", "page")
            page.locator('#tabs [data-tab="inn"]').tap()
        notice = check_instant_guest_notice(page, "inn")
        expect(notice).to_contain_text(intro)
        photo = notice.get_by_alt_text("나무나 증명사진")
        expect(photo).to_have_attribute("src", asset_url("img/guests/namuna/portrait.webp"))
        expect(page.locator(".guest-service")).to_have_count(0)
        if spring:
            page.reload()
            page.locator("#loading.done").wait_for(state="attached")
            page.clock.run_for(600)
            check_instant_guest_notice(page, "inn")
        for width, height in [(1280,800),(844,390),(390,844),(1000,750)]:
            page.set_viewport_size({"width":width,"height":height})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            expect(notice.get_by_role("button", name="확인")).to_be_in_viewport()
        if captures and spring:
            page.screenshot(path=captures / "나무나-새손님.png")
        notice.get_by_role("button", name="확인").tap()
        expect(notice).to_be_hidden()
        assert page.evaluate("""() => ['#app','#world','#keeper-hud','#event-dock'].every(s=>!document.querySelector(s).inert)""")
        page.clock.run_for(2000)
        card = page.locator("article.guest").filter(has=page.get_by_role("heading", name="나무나", exact=True))
        expect(card.locator(".guest-portrait")).to_have_css("background-image", re.compile(r"namuna/portrait\.webp"))
        expect(page.locator(".room-count")).to_contain_text("3 / 3" if spring else "1 / 3")
        if spring:
            expect(page.locator('.guest-service .guest-sprite')).to_have_attribute("data-sheet",asset_url("img/hot-spring/soak-namuna.webp"))
            expect(card).to_contain_text("온천")
            if captures:
                page.screenshot(path=captures / "나무나-온천.png")
        else:
            expect(card.locator(".activity-label")).to_have_text("찻잔 손잡이에 목도리 둘러 주는 중")
            if captures:
                page.screenshot(path=captures / "나무나-숙박.png")
        page.reload()
        expect(notice).to_be_hidden()
        saved = page.evaluate("key=>JSON.parse(localStorage.getItem(key))", key)
        assert saved["seen"]["나무나"] == 1 and saved["discovered"].count("namuna") == 1
        page.locator('[data-tab="guide"]').tap()
        page.get_by_role("button", name="손님", exact=True).tap()
        entry = page.get_by_role("article", name="나무나")
        expect(entry.locator(".field-character img")).to_have_attribute("src",asset_url("img/guests/namuna/portrait.webp"))
        entry.get_by_role("button", name="나무나 상세 도감 열기").tap()
        expect(page.locator(".book-name")).to_contain_text("나무나")
        expect(page.locator(".book-intro")).to_have_text(intro)
        expect(page.locator(".book-form-art img")).to_have_attribute("src",asset_url("img/guests/namuna/front.webp"))
        if captures and spring:
            page.screenshot(path=captures / "나무나-도감.png")
        assert not errors, errors
        ctx.close()


def expect_inn_windows(page, level, occupancy):
    for lighting in ("day", "moon"):
        sheet = page.locator(".inn .tent." + lighting)
        expect(sheet).to_have_css("background-image", re.compile(re.escape(f"img/tent-{level}-{occupancy}-{lighting}.webp")))


def check_inn_seven(browser, url):
    """The wider inn and both previews show one full frame, including across checkout."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR",
                              reduced_motion="reduce", service_workers="block")
    ctx.route("https://**/*", lambda route: route.abort())
    page = ctx.new_page()
    start = datetime.now(timezone.utc)
    page.clock.install()
    page.clock.set_fixed_time(start)
    page.goto(url + "dev/version.json")
    page.evaluate("""() => {
        const ids=['dodoring','bami','haeba','puru','dor','namuna','solpangu','chamusae'];
        localStorage.setItem('test:codex:moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
        localStorage.setItem('test:codex:dev:moonlight-inn-v1', JSON.stringify({
            v:1,season:1,innkeeper:'솔잎',inn:6,t:100,buildEnd:3100,gold:4500,boardBuilt:true,hotSpringLevel:2,
            examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5],battleGuideDone:true,
            heroes:{},parties:[],openingCue:'',dodoringLetter:'read',nextGuest:1e12,lastSeen:Date.now(),
            guests:[{id:1,characterId:'bami',total:3600000,left:12000,roomRate:9,extraRolls:1,wantsService:false}],
            discovered:ids,guestWorld:{introduced:ids,guestbookGuide:'read',itemGuide:'read',merchantGuide:'read',preferenceGuide:'read'}
        }));
    }""")
    page.goto(url + "dev/?t=22:00&test=codex")
    expect(page).to_have_title(re.compile(r"^\[테스트 · Codex\] 모량여관 개발판"))
    badge = page.locator("#test-profile")
    expect(badge).to_be_visible()
    expect(badge).to_have_text("테스트 · Codex")
    expect(badge).to_have_css("background-color", "rgb(140, 41, 35)")
    expect(page.locator("#loading")).to_be_hidden(timeout=30000)
    expect_inn_windows(page, 6, "occupied")
    arrow = page.locator('[data-act="yard-switch"]')
    expect(arrow).to_have_count(0)
    page.locator("#world .inn").click()
    check_facility_info(page, "여관", 6, ["객실", "10분당 숙박비", "숙박 시간"])
    page.locator("#layer .inn-close").click()
    page.locator("#world .hot-spring").click()
    check_facility_info(page, "온천", 2, ["이용 중", "이용료", "이용 시간"])
    page.locator("#layer .inn-close").click()
    page.clock.set_fixed_time(start + timedelta(seconds=5))
    expect_inn_windows(page, 7, "occupied")
    expect(page.locator(".inn .tent.moon")).to_have_css("background-size", "400px 3072px")
    for selector, state in [(".completion-art", "empty"), (".inn-portrait", "occupied")]:
        preview = page.locator(selector)
        expect(preview).to_have_css("background-image", re.compile(f"tent-7-{state}-day\\.webp"))
        box = preview.bounding_box()
        assert abs(box["width"] * 256 / 400 - box["height"]) < 1
        if selector == ".completion-art":
            expect(page.locator("#upgrade-guide")).to_be_hidden()
        page.locator('#layer [data-act="close"]:visible').last.click()
        if selector == ".completion-art":
            expect(page.locator('#upgrade-guide[data-step="yard"]')).to_be_visible()
            expect(arrow).to_be_focused()
            arrow.click()
            expect(page.locator("body.in-yard #yard-guide-copy")).to_be_visible()
            page.get_by_role("button", name="확인", exact=True).click()
            expect(arrow).to_have_accessible_name("여관으로 돌아가기")
            arrow.click()
            page.locator("#world .inn").click()
    page.clock.set_fixed_time(start + timedelta(seconds=13))
    expect_inn_windows(page, 7, "empty")
    ctx.close()


def check_inn_windows(page, url, level):
    open_fixture_storage(page, url + "dev/")
    page.evaluate("""level => {
        const ids=['dodoring','bami','haeba','puru','dor','namuna'];
        localStorage.setItem('dev:moonlight-inn-v1', JSON.stringify({
            v:1, innkeeper:'솔잎', inn:level,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5].filter(n=>n<=level), gold:0, boardBuilt:true, hotSpringLevel:1, heroes:{}, parties:[], openingCue:'',
            dodoringLetter:'read', discovered:ids, seen:{도도링:2,바미:2,해바:2},
            guestWorld:{guestbookGuide:'read',introduced:ids,merchantGuide:'read',waiting:[{id:'bami',kind:'room'}]},
            guestJournals:{bami:{trip:{id:'observe-ants',name:'개미 관찰하기',durationMs:900000,leftMs:0,items:{},xp:0}}},
            nextGuest:1e9, lastSeen:Date.now()
        }));
    }""", level)
    page.goto(url + "dev/?t=23:00")
    page.locator("#loading.done").wait_for(state="attached")
    expect_inn_windows(page, level, "empty")
    expect(page.locator(".inn .moon")).to_have_css("opacity", "1")
    page.evaluate("Math.random = () => 0.2")
    page.clock.run_for(1000)
    expect(page.locator(".room-count")).to_contain_text(f"1 / {level}")
    expect_inn_windows(page, level, "occupied")
    page.reload()
    page.locator("#loading.done").wait_for(state="attached")
    expect_inn_windows(page, level, "occupied")
    stay = page.evaluate("JSON.parse(localStorage.getItem('dev:moonlight-inn-v1')).guests[0]")
    page.clock.fast_forward(stay["left"]-2000)
    page.clock.run_for(3000)
    expect(page.locator(".room-count")).to_contain_text(f"0 / {level}")
    expect_inn_windows(page, level, "empty")


def check_lesson_layout(page):
    for width, height in [(1000,750),(1280,800),(844,390),(390,844),(320,568),(568,320)]:
        page.set_viewport_size({"width":width,"height":height})
        if height > width:
            expect(page.locator("#device-gate.rotate")).to_be_visible()
            continue
        page.wait_for_function("""() => {
            const sheet = document.querySelector('.lesson-guide .sheet');
            const rect = sheet.getBoundingClientRect();
            const visible = el => {
                const b = el.getBoundingClientRect();
                return b.top >= rect.top && b.bottom <= rect.bottom+1 && b.left >= rect.left && b.right <= rect.right+1;
            };
            return document.body.scrollWidth<=innerWidth && rect.top>=0 && rect.bottom<=innerHeight+1 &&
                [...sheet.querySelectorAll('img')].every(img=>img.complete && img.naturalWidth && visible(img)) &&
                [...sheet.querySelectorAll('figcaption')].every(el=>visible(el) && getComputedStyle(el).wordBreak==='keep-all') &&
                visible(sheet.querySelector('.lesson-next'));
        }""")
    page.set_viewport_size({"width":1000,"height":750})


def check_first_item(browser, url):
    ctx = browser.new_context(viewport={"width":1000,"height":750}, has_touch=True,
                              locale="ko-KR", reduced_motion="reduce")
    ctx.route("https://fonts.googleapis.com/**", lambda route: route.abort())
    ctx.add_init_script("Math.random = () => 0.1")
    page = ctx.new_page()
    now = datetime(2026, 12, 5, 10, tzinfo=timezone.utc)
    page.clock.install(time=now)
    page.clock.pause_at(now + timedelta(seconds=1))
    open_fixture_storage(page, url + "dev/")
    key = "dev:moonlight-inn-v1"
    page.evaluate("""key => localStorage.setItem(key, JSON.stringify({
        v:1, innkeeper:'솔잎', inn:2,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2], gold:165, heroes:{}, parties:[], lastSeen:Date.now(), openingCue:'',
        nextGuest:3500, dodoringLetter:'read', seen:{도도링:31,바미:1,푸루:1}, affinity:{dodoring:2}, affinityNotices:[],
        discovered:['dodoring','bami','puru'], guestWorld:{guestbookGuide:'read',introduced:['dodoring','bami','puru'],
            notesWithoutTrips:true,unread:{notes:['dodoring']}},
        guestJournals:{dodoring:{known:['affinity:2'],items:{twig:1},trip:{id:'clean-forest-path',placeId:'clean-forest-path',
            name:'숲길 청소',rarity:'일반',durationMs:900000,leftMs:0,xp:150,items:{twig:1},
            itemNames:{twig:'나뭇가지'},itemGrades:{twig:'일반'}}}}
    }))""", key)
    page.goto(url + "dev/?t=10:00")
    bag = page.locator('#tabs [data-tab="bag"]')
    guide = page.get_by_role("dialog", name="아이템 안내")
    spotlight = page.locator("#upgrade-guide")
    expect(bag).to_be_disabled()
    page.get_by_role("button", name="업데이트 뉴스").tap()
    page.clock.run_for(16000)
    news = page.get_by_role("dialog", name="업데이트 뉴스")
    expect(news).to_be_visible()
    expect(spotlight).to_be_hidden()
    news.get_by_role("button", name="닫기").tap()
    gift = page.get_by_role("dialog", name="선물을 받았어요!")
    expect(gift).to_contain_text("나뭇가지 1개")
    gift.get_by_role("button", name="확인").tap()
    expect(spotlight).to_have_attribute("data-step", "bag")
    expect(bag).to_be_focused()
    page.reload()
    expect(spotlight).to_be_visible()
    expect(bag).to_be_focused()
    for width, height in [(1280,800),(844,390),(390,844),(320,568),(1000,750)]:
        page.set_viewport_size({"width":width,"height":height})
        page.clock.run_for(48)
        if height > width:
            expect(page.locator("#device-gate.rotate")).to_be_visible()
            continue
        expect(page.locator("#device-gate")).to_be_hidden()
        page.wait_for_function("""() => {
            const bag=document.querySelector('#tabs [data-tab="bag"]');
            const a=bag.getBoundingClientRect(), b=document.querySelector('.upgrade-spot').getBoundingClientRect();
            return ['top','left','width','height'].every(k=>Math.abs(a[k]-b[k])<1) &&
                bag.contains(document.elementFromPoint(a.x+a.width/2,a.y+a.height/2)) &&
                [...document.querySelectorAll('#tabs button')].every(el=>el===bag||el.inert);
        }""")
        box = page.locator('#tabs [data-tab="guide"]').bounding_box()
        page.touchscreen.tap(box["x"] + box["width"]/2, box["y"] + box["height"]/2)
        page.keyboard.press("Escape")
        expect(spotlight).to_have_attribute("data-step", "bag")
        expect(bag).to_be_enabled()
        expect(page.locator('#tabs [data-tab="inn"]')).to_have_attribute("aria-current", "page")

    bag.tap()
    expect(bag).to_have_attribute("aria-current", "page")
    expect(page.locator(".bag-stack")).to_have_text("나뭇가지1개")
    expect(page.locator(".bag-stack img")).to_have_attribute("src", asset_url("img/items/twig.webp"))
    expect(guide.locator("figure")).to_have_count(2)
    expect(guide).to_contain_text("가끔 아이템을 나눠 줘요!")
    expect(guide).to_contain_text("업그레이드 재료로 쓸 수 있어요!")
    page.keyboard.press("Escape")
    expect(guide).to_be_visible()
    check_lesson_layout(page)
    guide.get_by_role("button", name="넘기기", exact=False).tap()
    expect(guide).to_contain_text("나중에 상점이 열리면 아이템을 팔 수도 있어요!")
    check_lesson_layout(page)
    page.reload()
    expect(bag).to_have_attribute("aria-current", "page")
    expect(guide.get_by_role("button", name="확인")).to_be_visible()
    guide.get_by_role("button", name="이전").tap()
    expect(guide.locator("figure")).to_have_count(2)
    guide.get_by_role("button", name="넘기기", exact=False).tap()
    guide.get_by_role("button", name="확인").tap()
    expect(guide).to_have_count(0)
    expect(bag).to_be_focused()
    book_tab = page.locator('#tabs [data-tab="guide"]')
    expect(bag).to_have_accessible_description("새 소식")
    stack = page.get_by_role("button", name="나뭇가지 1개", exact=True)
    expect(stack).to_have_accessible_description("새 소식")
    stack.tap()
    detail = page.get_by_role("dialog", name="나뭇가지")
    expect(detail.locator(".bag-detail-grade")).to_have_text("[일반]")
    expect(detail).to_have_accessible_description("여관 입구부터 모험지 곳곳에 떨어져 있는 나뭇가지이다. 어딘가 많이 쓰일 것 같다.")
    expect(detail.get_by_role("button", name="닫기")).to_be_focused()
    detail.get_by_role("button", name="닫기").tap()
    expect(stack).to_be_focused()
    stack.tap()
    detail.get_by_role("button", name="닫기").tap()
    expect(bag).not_to_have_attribute("data-unread", "")
    expect(book_tab).to_have_accessible_description("새 소식")
    book_tab.tap()
    items = page.get_by_role("button", name="아이템", exact=True)
    expect(items).to_have_accessible_description("새 소식")
    expect(page.get_by_role("button", name="요리", exact=True)).not_to_have_attribute("data-unread", "")
    items.tap()
    expect(page.locator(".catalog-slot img")).to_have_count(1)
    expect(page.get_by_role("img", name="나뭇가지")).to_have_attribute("src", asset_url("img/items/twig.webp"))
    page.get_by_role("button", name="나뭇가지 상세 도감 열기").tap()
    expect(page.locator(".item-records .book-name h2")).to_have_text("나뭇가지")
    expect(page.get_by_role("button", name="희귀 책갈피")).to_be_disabled()
    page.get_by_role("button", name="아이템 목록으로 돌아가기").tap()
    page.get_by_role("button", name="도감 선택으로 돌아가기").tap()
    expect(items).not_to_have_attribute("data-unread", "")
    guests = page.get_by_role("button", name="손님", exact=True)
    expect(guests).to_have_accessible_description("새 소식")
    guests.tap()
    page.get_by_role("button", name="도도링 상세 도감 열기").tap()
    expect(book_tab).not_to_have_attribute("data-unread", "")
    for row in [".book-trip-result", ".book-trip-gift"]:
        expect(page.locator(row + " img")).to_have_attribute("src", asset_url("img/items/twig.webp"))
    page.reload()
    bag.tap()
    expect(page.locator("#tabs [data-unread]")).to_have_count(0)
    expect(guide).to_have_count(0)
    expect(spotlight).to_be_hidden()
    expect(page.locator(".bag-stack")).to_have_text("나뭇가지1개")
    ctx.close()


def check_preference_guide(page):
    guide = page.get_by_role("dialog", name="손님의 선호도")
    expect(guide).to_be_visible()
    figures = guide.locator("figure")
    expect(figures).to_have_count(2)
    expect(figures.first).to_contain_text("직접 경험하면 도감에 기록돼요")
    check_lesson_layout(page)
    guide.get_by_role("button", name="넘기기", exact=False).tap()
    expect(figures.last).to_contain_text("그것만 남으면 그대로 이용해요")
    page.reload()
    expect(guide.get_by_role("button", name="확인")).to_be_visible()
    guide.get_by_role("button", name="이전").tap()
    expect(figures.first).to_contain_text("직접 경험하면 도감에 기록돼요")
    guide.get_by_role("button", name="넘기기", exact=False).tap()
    guide.get_by_role("button", name="확인").tap()
    page.reload()
    expect(guide).to_have_count(0)
    page.locator('[data-tab=guide]').tap()
    page.get_by_role("button", name="손님", exact=True).tap()
    page.get_by_role("button", name="해바 상세 도감 열기").tap()
    expect(page.locator(".book-tastes dd > span")).to_have_text(["?", "?", "?", "온천", "?", "?"])
    page.locator('[data-tab=inn]').tap()


def check_visit_bills(browser, url, captures=None):
    for level in (2, 4):
        ctx = browser.new_context(viewport={"width": 1000, "height": 750}, locale="ko-KR", has_touch=True)
        page = ctx.new_page()
        now = datetime(2026, 12, 6, 4, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.clock.pause_at(now + timedelta(seconds=1))
        open_fixture_storage(page, url + "dev/")
        page.evaluate("""level => {
            const m=60000, ids=['dodoring','bami','haeba','puru','dor','namuna'];
            function room(id,characterId,elapsed,total) {
                return {id,characterId,seed:0,total,left:total-elapsed,roomRate:level===2?6:8,
                    extraRolls:1,wantsService:false};
            }
            function waiting(id,characterId,fees) {
                return {id,characterId,kind:'service',total:15*m,left:0,extraRolls:1,
                    wantsService:true,serviceFees:fees,lastService:'hot-spring'};
            }
            const stays=[room(1,'dodoring',(level===2?38:158)*m,240*m),room(2,'bami',20*m,level===2?20*m+2000:90*m)];
            if(level===4){
                stays[1].serviceFees=5;
                stays[1].service={id:'hot-spring',started:10*m,until:35*m,ratePerBlock:5};
                stays.push(room(3,'haeba',5*m,60*m),waiting(4,'dor',5),waiting(5,'puru',0));
            }
            const known=level===4?ids:['dodoring','bami','puru'];
            localStorage.setItem('dev:moonlight-inn-v1',JSON.stringify({
                v:1,innkeeper:'솔잎',inn:level,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5].filter(n=>n<=level),gold:996,heroes:{},parties:[],openingCue:'',dodoringLetter:'read',
                boardBuilt:level===4,hotSpringLevel:level===4?1:0,discovered:known,
                guestWorld:{guestbookGuide:'read',introduced:known,merchantGuide:'read',preferenceGuide:'read'},
                seen:{도도링:12,바미:8,푸루:2,해바:4,도르:3,나무나:1},
                guests:stays,nextGuest:1e9,lastSeen:Date.now()
            }));
        }""", level)
        page.goto(url + "dev/?t=15:00")
        panel = page.locator(".lodging-panel")
        cards = panel.locator(".guest")
        slots = panel.locator(".register-slot")
        expect(slots).to_have_count(2 if level == 2 else 5)
        if level == 4:
            # An old save keeps both admitted service guests and counts them in the total.
            expect(slots.nth(3).locator(".guest-name")).to_have_text("도르")
            expect(slots.nth(4).locator(".guest-name")).to_have_text("푸루")
        expect(cards).to_have_count(2 if level == 2 else 5)
        expect(panel.locator(".room-count b")).to_have_text("2 / 2" if level == 2 else "5 / 4")
        expect(panel.get_by_role("img", name="숙박 중")).to_have_count(2 if level == 2 else 3)
        page.evaluate("document.fonts.ready")
        bami = cards.filter(has=page.get_by_role("heading", name="바미", exact=True))
        total = bami.locator(".guest-heading .fee-value")
        expect(cards.locator("button")).to_have_count(0)
        expect(cards.locator(".guest-name + .guest-fee img")).to_have_count(cards.count())
        expect(bami.locator(".guest-fee img")).to_have_attribute("src", asset_url("img/currency/oak-leaf-coin.webp"))
        expect(cards.first.locator(".fee-value")).to_have_text("24" if level == 2 else "128")
        expect(cards.first.locator(".stay-value")).to_have_text("38분" if level == 2 else "2시간 38분")
        expect(total).to_have_text("12" if level == 2 else "26")
        if level == 4:
            waiting = cards.filter(has_text="서비스 자리 기다리는 중")
            expect(waiting.locator(".guest-bed")).to_have_count(0)
            expect(waiting.locator(".fee-value")).to_have_text(["5", "0"])
        bami.locator(".guest-name").tap()
        expect(page.get_by_role("dialog")).to_have_count(0)
        page.clock.run_for(1000)
        expect(total).to_have_text("18" if level == 2 else "39")
        expect(page.locator("#r-gold")).to_have_text("996")
        for hidden in ["퇴실까지", "남은 시간", "남은 이용 시간"]:
            expect(panel).not_to_contain_text(hidden)
        if level == 2:
            if captures:
                page.set_viewport_size({"width":390,"height":844})
                panel.screenshot(path=captures / "모량여관-손님이름옆-예상요금-휴대폰.png")
            page.clock.run_for(1000)
            expect(bami).to_have_count(0)
            expect(slots).to_have_count(2)
            expect(slots.nth(1)).to_be_empty()
            expect(page.locator("#r-gold")).to_have_text("1,014")
        else:
            expect(waiting.locator(".fee-value")).to_have_text(["5", "0"])
            if captures:
                panel.screenshot(path=captures / "모량여관-손님이름옆-예상요금-태블릿.png")
            for w,h in [(1280,800),(844,390),(768,1024),(675,900),(640,768),(568,320),(390,844),(320,568),(1000,750)]:
                page.set_viewport_size({"width":w,"height":h})
                page.clock.run_for(32)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                # Let the camera's ResizeObserver position the soil panel after rotation.
                panel.evaluate("""p=>new Promise(resolve=>{
                    const observer=new ResizeObserver(()=>{observer.disconnect();resolve()});
                    observer.observe(document.body);
                })""")
                assert panel.evaluate("""p=>{
                    const frame=p.querySelector('.guest-register'), grid=p.querySelector('.guests');
                    const row=parseFloat(getComputedStyle(grid).gridAutoRows);
                    const gap=document.querySelector('#tabs').getBoundingClientRect().top-p.getBoundingClientRect().bottom;
                    return row>0 && Math.abs(row*2-frame.clientHeight)<=1 && gap>=0 && gap<=5
                        && getComputedStyle(grid).backgroundImage.includes('room-slot-cover.webp');
                }"""), (w,h)
                if w >= 768:
                    assert panel.locator(".guests").evaluate("g => getComputedStyle(g).gridTemplateColumns.split(' ').length >= 6")
                if w == 390:
                    register = panel.locator(".guest-register")
                    assert register.evaluate("el=>el.scrollHeight>el.clientHeight")
                    cards.last.scroll_into_view_if_needed()
                    assert register.evaluate("el=>el.scrollTop>0 && el.scrollWidth===el.clientWidth")
                    expect(cards.last).to_be_in_viewport(ratio=0.99)
                assert cards.evaluate_all("""cards => cards.every(card => {
                    const name=document.createRange(); name.selectNodeContents(card.querySelector('h3'));
                    const n=name.getBoundingClientRect(), f=card.querySelector('.guest-fee').getBoundingClientRect();
                    return name.getClientRects().length===1 && n.right<=f.left && n.top<f.bottom && n.bottom>f.top &&
                        f.right <= card.getBoundingClientRect().right-1 && card.scrollWidth<=card.clientWidth+1;
                })"""), (w,h)
            page.reload()
            expect(total).to_have_text("39")
        ctx.close()


def check_first_guest_timing(browser, url):
    ctx = browser.new_context(viewport={"width":1000,"height":750}, locale="ko-KR")
    page = ctx.new_page()
    # The opening starts as the loading screen finishes, anywhere between two steps of the paused clock.
    page.add_init_script("""addEventListener('DOMContentLoaded', () => {
        const box = document.querySelector('#loading');
        new MutationObserver(() => {
            if (box.classList.contains('done')) window.openedAt ??= performance.now();
        }).observe(box, {attributes: true, attributeFilter: ['class']});
    })""")
    now = datetime(2026, 12, 6, 4, tzinfo=timezone.utc)
    page.clock.install(time=now)
    page.clock.pause_at(now + timedelta(seconds=1))
    page.goto(url + "dev/")
    # 로딩 화면이 끝난 뒤부터 첫 손님을 기다린다.
    for _ in range(300):
        if page.locator("#loading.done").count():
            break
        page.clock.run_for(100)
    actor = page.locator("#opening .opening-actor")
    page.clock.run_for(50)
    page.clock.fast_forward(4700)  # A delayed frame still counts toward the opening wait.
    waited = page.evaluate("Math.round(performance.now() - openedAt)")
    page.clock.run_for(4950 - waited)
    expect(actor).to_be_hidden()
    page.clock.run_for(150)
    expect(actor).to_be_visible()
    box = actor.bounding_box()
    # The leftmost opaque pixels in the first walking frame start at x=42 in its 256px cell.
    first_pixel = box["x"] + box["width"] * 42 / 256
    assert 970 < first_pixel < 1000
    page.clock.run_for(400)
    assert actor.bounding_box()["x"] < box["x"]
    expect(page.locator(".opening-speech")).to_be_hidden()
    page.clock.run_for(7500)
    expect(page.locator(".opening-line")).to_contain_text("텐트")
    ctx.close()


def check_dodoring_evolution(browser, url, captures=None):
    lines = {
        2: ("주인님, 제 기사가 마을 신문 1면에 실렸어요!", "이제 신입 기자 딱지는 뗐답니다.",
            "새 모자도 장만했어요. 어때요, 좀 기자 같아 보여요?"),
        3: ("주인님, 저 이번에 편집장이 됐어요!", "처음 이 텐트 앞에서 만났던 날 기억나세요? 그날 쓴 기사가 제 첫 특종이었어요.",
            "앞으로도 우리 여관 소식은 제가 제일 먼저 쓸게요!"),
    }
    for target, purpose in [(2, "room"), (2, "service"), (3, "room"), (3, "service")]:
        before = "dodoring" if target == 2 else "dodoring-2"
        after = f"dodoring-{target}"
        ctx = browser.new_context(viewport={"width": 1000, "height": 750}, locale="ko-KR", has_touch=True)
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        now = datetime(2026, 12, 6, 4, tzinfo=timezone.utc)
        page.clock.install(time=now)
        page.clock.pause_at(now + timedelta(seconds=1))
        page.goto(url + "dev/version.json")
        page.evaluate("""([kind,target]) => {
            const ids=['dodoring','bami','haeba','puru','dor','namuna'];
            const trip={id:'observe-ants', name:'개미 관찰하기', rarity:'일반',
                durationMs:900000, leftMs:0, xp:150, items:{}};
            localStorage.setItem('test:codex:moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
            localStorage.setItem('test:codex:dev:moonlight-inn-v1', JSON.stringify({
                v:1, season:1, innkeeper:'솔잎', inn:5,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5], gold:1000, heroes:{}, parties:[], boardBuilt:true, hotSpringLevel:1,
                openingCue:'', dodoringLetter:'read', discovered:ids, seen:{도도링:target===2?20:71},
                evolution:{dodoring:target-1}, affinity:{dodoring:target===2?1:4},
                guestWorld:{guestbookGuide:'read',introduced:ids, preferenceGuide:'read', merchantGuide:'read', waiting:[{id:'dodoring',kind,misses:20}]},
                guestGrowthSeed:12345,guestJournals:{dodoring:{xp:target===2?3465:235721,trip,known:target===2?[]:['affinity:2']}},
                nextGuest:1000, lastSeen:Date.now()
            }));
        }""", [purpose, target])
        page.goto(url + "dev/?t=15:00&test=codex")
        expect(page).to_have_title(re.compile(r"^\[테스트 · Codex\] 모량여관 개발판"))
        expect(page.locator("#test-profile")).to_have_text("테스트 · Codex")
        expect(page.locator("#test-profile")).to_have_css("background-color", "rgb(140, 41, 35)")
        page.locator("#loading.done").wait_for(state="attached")
        page.clock.run_for(1450)
        scene = page.get_by_role("region", name=f"도도링 {target}성 진화")
        actor = scene.locator(".guest-sprite")
        speech = scene.locator(".opening-speech")
        line = speech.locator(".opening-line")
        light = scene.locator(".evolution-light")
        dialog = page.get_by_role("dialog", name="진화했어요!")
        def capture(name):
            if captures and purpose == "room":
                page.screenshot(path=captures / f"{after}-evolution-{name}.png")
        expect(actor).to_have_attribute("data-sheet", asset_url(f"img/guests/{before}/side-left.webp"))
        advance_until_visible(page, speech)
        expect(line).to_have_text(lines[target][0])
        expect(actor).to_have_attribute("data-sheet", asset_url(f"img/guests/{before}/front.webp"))
        capture("intro")
        speech.tap()
        expect(line).to_have_text(lines[target][1])
        if purpose == "room":
            page.reload()
            expect(line).to_have_text(lines[target][1])
            page.clock.run_for(550)
        speech.tap()
        expect(line).to_have_text(lines[target][2])
        expect(light).to_be_hidden()
        capture("last-line")
        speech.tap()
        expect(speech).to_be_hidden()
        page.clock.run_for(640)
        expect(light).to_be_visible()
        assert light.evaluate("el=>el.getContext('2d').getImageData(96,96,1,1).data[3]>0")
        capture("glow")
        page.clock.run_for(250)
        expect(actor).to_have_attribute("data-sheet", asset_url(f"img/guests/{after}/turn-left.webp"))
        page.clock.run_for(550)
        expect(light).to_be_hidden()
        expect(actor).to_have_attribute("data-sheet", asset_url(f"img/guests/{after}/look-around.webp"))
        advance_until_visible(page, scene.get_by_role("img", name="도도링 · 미소"))
        capture("smile")
        advance_until_visible(page, dialog)
        capture("result")
        for index, folder in enumerate([before, after]):
            stage = target - 1 + index
            expect(dialog.get_by_role("img", name=f"도도링 {stage}성")).to_have_attribute("src", asset_url(f"img/guests/{folder}/front.webp"))
            expect(dialog.locator(".evolution-result > div").nth(index).locator(".evolution-star.filled")).to_have_count(stage)
        if purpose == "room":
            page.reload()
            expect(dialog).to_be_visible()
        dialog.get_by_role("button", name="확인").tap()
        page.clock.run_for(500)
        saved = page.evaluate("JSON.parse(localStorage.getItem('test:codex:dev:moonlight-inn-v1'))")
        assert (saved["seen"]["도도링"], saved["evolution"]["dodoring"], saved["dodoringEvolutionCue"]) == (21 if target == 2 else 72, target, "")
        if target == 3:
            expect(page.locator(".guest-portrait")).to_have_attribute("style", re.compile(r"dodoring-3/portrait\.webp"))
        if purpose == "service":
            bath = page.locator(".spring-basin .guest-service")
            expect(bath.locator(".guest-sprite")).to_have_attribute("data-sheet", asset_url(f"img/hot-spring/soak-{after}.webp"))
            expect(bath.locator(".bath-blink")).to_have_attribute("data-sheet", asset_url(f"img/guests/{after}/soak-blink.webp"))
            if captures:
                page.screenshot(path=captures / f"{after}-bath.png")
        page.locator("[data-tab=guide]").tap()
        page.get_by_role("button", name="손님", exact=True).tap()
        page.get_by_role("button", name="도도링 상세 도감 열기").tap()
        portrait = page.locator(".book-form-art img")
        expect(portrait).to_have_attribute("src", asset_url(f"img/guests/{after}/front.webp"))
        expect(page.locator(".book-intro p").first).to_have_text("마을 신문 편집장." if target == 3 else "용감한 신입 기자.")
        if captures and purpose == "room":
            portrait.evaluate("img => img.decode()")
            page.screenshot(path=captures / f"{after}-book.png")
        page.locator('.book-form-arrow[data-step="-1"]').tap()
        expect(portrait).to_have_attribute("src", asset_url(f"img/guests/{before}/front.webp"))
        page.locator('.book-form-arrow[data-step="1"]').tap()
        if target == 2:
            page.locator('.book-form-arrow[data-step="1"]').tap()
            expect(portrait).to_have_count(0)
            expect(page.get_by_role("img", name="3성 외형 미발견")).to_be_visible()
        else:
            expect(page.locator('.book-form-arrow[data-step="1"]')).to_be_disabled()
        assert not errors, errors
        ctx.close()


def check_starlight(browser, url):
    """A real return queues the common scene, which survives reload until confirmed."""
    ctx = browser.new_context(viewport={"width": 1000, "height": 750}, locale="ko-KR", has_touch=True)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    now = datetime(2026, 12, 6, 4, tzinfo=timezone.utc)
    page.clock.install(time=now)
    page.clock.pause_at(now + timedelta(seconds=1))
    page.goto(url + "dev/version.json")
    page.evaluate("""() => {
        const ids=['dodoring','bami','haeba','puru','dor','namuna'];
        const trip={id:'observe-ants',name:'개미 관찰하기',rarity:'일반',durationMs:900000,leftMs:0,xp:150,items:{}};
        localStorage.setItem('test:codex:moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
        localStorage.setItem('test:codex:dev:moonlight-inn-v1',JSON.stringify({
          v:1,season:1,innkeeper:'솔잎',gold:1000,inn:5,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5],
          openingCue:'',dodoringLetter:'read',heroes:{},parties:[],discovered:ids,seen:{바미:31},affinityNotices:[],affinity:{bami:2},
          guestWorld:{introduced:ids,guestbookGuide:'read',merchantGuide:'read',waiting:[{id:'bami',kind:'room',misses:20}]},
          guestGrowthSeed:12345,guestJournals:{bami:{xp:35613,trip}},nextGuest:1000,lastSeen:Date.now()
        }));
    }""")
    page.goto(url + "dev/?t=15:00&test=codex")
    expect(page).to_have_title(re.compile(r"^\[테스트 · Codex\] 모량여관 개발판"))
    expect(page.locator("#test-profile")).to_have_text("테스트 · Codex")
    expect(page.locator("#test-profile")).to_have_css("background-color", "rgb(140, 41, 35)")
    page.locator("#loading.done").wait_for(state="attached")
    page.clock.run_for(550)
    stage = page.locator(".starlight-stage")
    expect(stage).to_have_count(0)
    saved = "JSON.parse(localStorage.getItem('test:codex:dev:moonlight-inn-v1'))"
    assert page.evaluate(saved)["evolution"]["bami"] == 1
    for _ in range(20):
        if stage.is_visible():
            break
        page.clock.fast_forward(1000)
    expect(stage).to_be_visible()
    expect(page.locator(".starlight-placeholder")).to_be_hidden()
    expect(page.locator("#starlight-title")).to_have_text("바미의 진화")
    state = page.evaluate(saved)
    assert (state["seen"]["바미"], state["evolution"]["bami"]) == (32, 2)
    assert state["starlightNotices"] == [{"guestId":"bami", "target":2}]
    page.get_by_role("button", name="건너뛰기", exact=True).tap()
    expect(page.locator("#starlight-title")).to_have_text("바미 2성 진화 완료")
    page.emulate_media(reduced_motion="reduce")
    page.reload()
    page.locator("#loading.done").wait_for(state="attached")
    page.clock.run_for(600)
    expect(page.locator("#starlight-title")).to_have_text("바미 2성 진화 완료")
    page.get_by_role("button", name="확인", exact=True).tap()
    expect(stage).to_have_count(0)
    assert page.evaluate(saved)["starlightNotices"] == []
    assert not errors, errors
    ctx.close()


def check_bami_forms(browser, url, captures=None):
    """Keep a previously earned form during the stay without a new evolution scene."""
    for stage, service in [(2, "hot-spring"), (3, "restaurant")]:
        ctx = browser.new_context(viewport={"width": 1000, "height": 750}, locale="ko-KR", has_touch=True)
        page = ctx.new_page()
        page.goto(url + "dev/version.json")
        page.evaluate("""([stage,service])=>{
            const ids=['dodoring','bami','haeba','puru','dor','namuna','solpangu'];
            const stay={id:1,characterId:'bami',total:3600000,left:3300000,roomRate:8,
                extraRolls:1,wantsService:false,service:{id:service,started:180000,until:780000}};
            localStorage.setItem('test:codex:moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
            localStorage.setItem('test:codex:dev:moonlight-inn-v1',JSON.stringify({
                v:1,season:1,innkeeper:'솔잎',inn:5,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5],boardBuilt:true,
                hotSpringLevel:2,restaurantBuilt:true,heroes:{},parties:[],guests:[stay],gold:4500,
                openingCue:'',dodoringLetter:'read',nextGuest:1e12,lastSeen:Date.now(),discovered:ids,
                guestWorld:{introduced:ids,guestbookGuide:'read',merchantGuide:'read',preferenceGuide:'read'},
                guestGrowthSeed:12345,guestJournals:{bami:{xp:stage===2?35613:227080}},affinity:{bami:stage===2?2:4},evolution:{bami:stage},
                seen:{바미:stage===2?31:71}
            }));
        }""", [stage, service])
        page.goto(url + "dev/?t=15:00&test=codex")
        expect(page).to_have_title(re.compile(r"^\[테스트 · Codex\] 모량여관 개발판"))
        expect(page.locator("#test-profile")).to_have_text("테스트 · Codex")
        expect(page.locator("#test-profile")).to_have_css("background-color", "rgb(140, 41, 35)")
        expect(page.locator("#loading")).to_be_hidden(timeout=20000)
        folder = f"img/guests/bami-{stage}"
        expect(page.locator(".guest-portrait")).to_have_attribute("style", re.compile(folder + r"/portrait\.webp"))
        actor = page.locator('.guest-service[data-character="bami"]')
        sheet = "hot-spring/soak-" if service == "hot-spring" else "restaurant/dining/"
        expect(actor.locator(".guest-sprite")).to_have_attribute("data-sheet", asset_url(f"img/{sheet}bami-{stage}.webp"))
        if service == "hot-spring":
            expect(actor.locator(".bath-blink")).to_have_attribute("data-sheet", asset_url(folder + "/soak-blink.webp"))
        if captures:
            page.screenshot(path=captures / f"bami-{stage}-inn.png")
        page.locator('#tabs [data-tab="guide"]').tap()
        page.get_by_role("button", name="손님", exact=True).tap()
        card = page.locator('.field-entry[aria-label="바미"]')
        expect(card.locator(".field-character img")).to_have_attribute("src", asset_url(folder + "/front.webp"))
        card.locator(".field-open").tap()
        artwork = page.locator(".book-form-art img")
        expect(artwork).to_have_attribute("src", asset_url(folder + "/front.webp"))
        if captures:
            page.evaluate("document.fonts.ready")
            artwork.evaluate("img => img.decode()")
            page.screenshot(path=captures / f"bami-{stage}.png")
        if stage == 2:
            page.locator('.book-form-arrow[data-step="1"]').tap()
            expect(page.get_by_role("img", name="3성 외형 미발견")).to_be_visible()
            expect(artwork).to_have_count(0)
        for name in ("bami-2", "bami"):
            page.locator('.book-form-arrow[data-step="-1"]').tap()
            expect(artwork).to_have_attribute("src", asset_url(f"img/guests/{name}/front.webp"))
        ctx.close()


@cache
def spring_rock_rows(level):
    art = Path(__file__).resolve().parents[1] / "dev/img/hot-spring"
    name, frames = ("level1-hot-spring.webp", 1) if level == 1 else ("stone-steps-flow.webp", 24)
    with Image.open(art / name) as sheet:
        alpha = sheet.getchannel("A")
    width, height = alpha.width, alpha.height // frames
    sides, front = height, 0
    for frame in range(frames):
        bank = alpha.crop((0, frame * height, width, (frame + 1) * height))
        for x in (width // 20, width * 95 // 100):
            sides = min(sides, bank.crop((x, 0, x + 1, height)).getbbox()[3])
        front = max(front, bank.getbbox()[3])
    return sides, front, height


def check_bank_on_turf(page, level):
    assert page.locator(".spring-basin").evaluate("""(el,[sides,front,height])=>{
        const r=el.getBoundingClientRect(),cam=el.closest('.cam').getBoundingClientRect();
        const scale=cam.height/800, turf=cam.top+592*scale, hud=document.querySelector('#view').getBoundingClientRect();
        const y=row=>r.top+r.height*row/height;
        return y(sides)>=turf-0.5 && y(front)<=hud.top-10*scale+0.5;
    }""", spring_rock_rows(level)), (page.viewport_size, level)


def check_spring_upgrade(browser, url, captures=None):
    ctx = browser.new_context(viewport={"width":1000,"height":750}, device_scale_factor=2, has_touch=True, locale="ko-KR")
    ctx.add_init_script("Math.random = () => 0.9")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    now = datetime(2026, 12, 6, 12, tzinfo=timezone.utc)
    page.clock.install(time=now)
    page.clock.pause_at(now + timedelta(seconds=1))
    game_url = url + "dev/"
    open_fixture_storage(page, game_url)
    key = "dev:moonlight-inn-v1"
    pool = page.locator(".hot-spring")
    panel = page.get_by_role("dialog")

    def open_pool(inn, gold):
        page.goto(game_url + "manifest.webmanifest")
        clear_fixture_database(page, game_url)
        page.evaluate("""([key, inn, gold]) => {
            const ids=['dodoring','bami','haeba','puru','dor','namuna','jinuk'], m=60000;
            if(inn>=4)ids.push('bosong','yeoul','beoseo','danhong');
            const trip={id:'observe-ants',name:'개미 관찰하기',rarity:'일반',durationMs:15*m,leftMs:0,xp:150,items:{}};
            localStorage.setItem(key, JSON.stringify({v:1,season:1,heroes:{},parties:[],innkeeper:'솔잎',inn,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5].filter(n=>n<=inn),gold,hotSpringLevel:1,
                boardBuilt:true,openingCue:'',dodoringLetter:'read',discovered:ids,seen:{바미:3,지눅:2},nextGuest:88*m,
                guestJournals:{bami:{trip},jinuk:{trip}},lastSeen:Date.now(),
                guestWorld:{guestbookGuide:'read',merchantGuide:'read',preferenceGuide:'read',introduced:ids}}));
        }""", [key, inn, gold])
        page.goto(game_url + "?t=13:00")
        pool.tap()

    open_pool(3, 1000)
    check_bank_on_turf(page, 1)
    lock = panel.get_by_role("region", name="업그레이드")
    expect(lock).to_have_text("잠김")
    expect(panel.locator("[data-act=build-spring], [data-need]")).to_have_count(0)
    expect(panel.locator("#spring-occupancy")).to_have_text("0 / 1")
    for w, h in [(1000,750), (1280,800), (1024,600), (1180,820)]:
        page.set_viewport_size({"width":w,"height":h})
        page.evaluate("document.fonts.ready")
        assert lock.evaluate("""el=>{
            const r=el.getBoundingClientRect(), icon=el.querySelector('[aria-hidden]').getBoundingClientRect();
            return r.left>=0 && r.right<=innerWidth && r.bottom<=innerHeight && r.top>=0 && icon.width>=48 && icon.height>=48;
        }"""), (w,h)
        if captures and w in (1000,1024):
            page.screenshot(path=captures / f"moryang-spring-locked-{w}.png")
    page.set_viewport_size({"width":1000,"height":750})
    lock.tap()
    expect(lock).to_be_visible()
    expect(page.locator("#r-gold")).to_have_text("1,000")

    upgrade = panel.get_by_role("button", name=re.compile("2레벨 업그레이드"))
    materials = panel.locator(".materials-table tbody")
    gold = materials.locator("[data-need=gold]")
    open_pool(4, 999)
    expect(lock).to_have_count(0)
    expect(upgrade).to_be_disabled()
    expect(materials.get_by_role("cell", name="999 / 1,000")).to_be_visible()
    expect(gold).to_have_class("no")
    open_pool(4, 1000)
    expect(upgrade).to_be_enabled()
    expect(materials.get_by_role("row")).to_have_count(1)
    expect(materials.get_by_role("cell", name="1,000 / 1,000")).to_be_visible()
    expect(gold).to_have_class("ok")
    expect(panel).to_contain_text("1시간 30분")
    expect(panel).to_contain_text("1명 → 2명")
    page.evaluate("document.fonts.ready")
    if captures:
        page.screenshot(path=captures / "moryang-spring2-upgrade.png")
    upgrade.tap()
    expect(page.locator("#r-gold")).to_have_text("0")
    expect(pool).to_have_accessible_name("온천 업그레이드 중")
    # The sign must paint above the water even where it overlaps the basin.
    assert pool.evaluate("""el=>{
        const sign=el.querySelector('.build-sign'), basin=el.querySelector('.spring-basin');
        const bank=basin.getBoundingClientRect(), rear=bank.top+bank.height*148/256;
        const bar=sign.querySelector('progress').getBoundingClientRect();
        const events=basin.style.pointerEvents;
        basin.style.pointerEvents='auto';
        const top=document.elementFromPoint(bar.left+bar.width/2,bar.top+bar.height/2);
        basin.style.pointerEvents=events;
        return sign.contains(top) && sign.getBoundingClientRect().bottom>=rear && bar.bottom<=rear;
    }""")
    page.clock.fast_forward(45*60000)
    expect(pool.locator("progress")).to_have_js_property("value", 0.5)
    page.goto(game_url + "manifest.webmanifest")
    page.clock.fast_forward(44*60000)
    page.goto(game_url + "?t=13:00")
    expect(pool).to_have_attribute("data-level", "1")
    pool.locator(".build-sign strong").tap()
    expect(panel.locator("#spring-panel-time")).to_have_text("1분")
    # 공사 중에는 마을 게시판 건설 창과 같은 공사 창(남은 시간 막대)이 열린다.
    expect(panel).to_have_accessible_name("온천 업그레이드")
    expect(panel.locator("progress.build-bar")).to_have_count(1)
    page.clock.fast_forward(60000)
    scene = page.get_by_role("region", name="솔팡우와의 첫 만남")
    expect(scene).to_be_hidden()
    expect(panel.locator(".board-build-status")).to_have_text("공사 완료")
    panel.get_by_role("button", name="닫기", exact=True).tap()
    expect(scene).to_be_visible()
    expect(panel).to_have_count(0)
    scene.get_by_role("button", name="장면 건너뛰기").tap()
    page.get_by_role("alertdialog").get_by_role("button", name="건너뛰기", exact=True).tap()
    expect(panel).to_have_accessible_name("온천 2레벨 업그레이드 완료!")
    expect(panel.locator(".completion-stats dd")).to_have_text(["1명 → 2명", "5골드 → 6골드"])
    expect(panel.locator(".completion-art")).to_have_attribute("src", asset_url("img/hot-spring/stone-steps.webp"))
    if captures:
        page.screenshot(path=captures / "moryang-spring2-complete.png")
    panel.get_by_role("button", name="확인").tap()
    expect(panel.get_by_role("heading", name="솔팡우", exact=True)).to_be_visible()
    panel.get_by_role("button", name="확인").tap()
    page.clock.run_for(14000)
    bath = pool.locator(".spring-basin")
    expect(bath.locator(".guest-service")).to_have_count(2)
    expect(bath.locator("[data-character=bami]")).to_be_visible()
    expect(bath.locator("[data-character=jinuk]")).to_be_visible()
    assert bath.evaluate("el=>getComputedStyle(el,'::before').animationName") == "spring-flow"
    if captures:
        page.screenshot(path=captures / "moryang-spring2-bathing.png")
        bath.screenshot(path=captures / "moryang-spring2-seats.png")
    for w, h in [(1000,750), (1280,800), (1024,600), (1180,820)]:
        page.set_viewport_size({"width":w, "height":h})
        page.clock.run_for(64)
        check_bank_on_turf(page, 2)
        assert bath.evaluate("""el=>{
            const r=el.getBoundingClientRect(), b=[...el.querySelectorAll('.guest-service')].map(s=>s.getBoundingClientRect());
            const inn=document.querySelector('#world .inn').getBoundingClientRect();
            return r.left>inn.right && r.right<=innerWidth+1 && b[0].right<b[1].left
                && b.every(g=>g.left>=r.left && g.right<=r.right && Math.abs(g.top+g.height*172/256-r.top-r.height*.6)<1)
                && document.body.scrollWidth<=innerWidth;
        }"""), (w,h)
    page.set_viewport_size({"width":1000,"height":750})
    page.reload()
    pool.tap()
    expect(panel.locator("#spring-occupancy")).to_contain_text("2 / 2")
    expect(panel).to_contain_text("10분당 6골드")
    expect(panel.locator("[data-act=build-spring]")).to_have_count(0)
    # 개발판은 여관 7레벨에 온천 3레벨을 연다.
    expect(lock).to_contain_text("잠김")
    assert not errors, errors
    ctx.close()


def check_hot_spring(browser, url):
    ctx = browser.new_context(viewport={"width": 1000, "height": 750}, has_touch=True,
                              locale="ko-KR", reduced_motion="reduce")
    ctx.route("https://fonts.googleapis.com/**", lambda route: route.abort())
    ctx.add_init_script("Math.random = () => 0.9")
    page = ctx.new_page()
    now = datetime(2026, 12, 3, 12, tzinfo=timezone.utc)
    page.clock.install(time=now)
    page.clock.pause_at(now + timedelta(seconds=1))
    open_fixture_storage(page, url + "dev/")
    page.evaluate("""() => {
        const ids=['dodoring','bami','haeba','puru','dor','namuna','jinuk'];
        localStorage.setItem('dev:moonlight-inn-v1',JSON.stringify({
            v:1, innkeeper:'솔잎', inn:2,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2], gold:1700, wood:0, ore:0, heroes:{}, parties:[], boardBuilt:true,
            openingCue:'', dodoringLetter:'read', discovered:ids, seen:{도도링:2,바미:2,해바:1},
            guestWorld:{guestbookGuide:'read',introduced:ids,items:{pebble:2,twig:2},bagUnlocked:true,itemGuide:'read'}, nextGuest:2415000, lastSeen:Date.now(),
            guestJournals:{haeba:{trip:{id:'observe-ants',name:'개미 관찰하기',durationMs:2410000,leftMs:2410000,items:{},xp:0}}}
        }));
    }""")
    page.goto(url + "dev/?t=12:00")
    page.locator('[data-tab=guide]').tap()
    page.get_by_role("button", name="손님", exact=True).tap()
    page.get_by_role("button", name="해바 상세 도감 열기").tap()
    expect(page.locator(".book-tastes dd > span")).to_have_text(["?"] * 6)
    page.locator('[data-tab=inn]').tap()
    spring = page.locator(".hot-spring")
    expect(spring).to_be_hidden()
    page.get_by_role("button", name="여관 정보와 업그레이드").tap()
    panel = page.get_by_role("dialog")
    expect(panel.locator(".inn-bill")).to_contain_text("소요 시간 10분")
    unlocks = panel.locator(".inn-benefits li")
    expect(unlocks).to_have_text(["온천 건설 가능", "게시판 레어·고급 모험 가능", "상점·코스튬 뽑기 이용 가능", "새로운 손님 해금"])
    upgraded_rooms = panel.get_by_text("3개", exact=True)
    for prop in ("font-family", "font-size", "font-weight", "color"):
        value = upgraded_rooms.evaluate("(el, prop) => getComputedStyle(el).getPropertyValue(prop)", prop)
        for unlock in unlocks.all():
            expect(unlock).to_have_css(prop, value)
    expect(panel.locator(".inn-benefits .inn-current")).to_have_text("여관 2레벨")
    expect(panel.locator(".inn-benefits h3")).to_have_text("3레벨 업그레이드")
    expect(panel.locator(".inn-next .inn-start")).to_be_visible()
    assert panel.evaluate("el => el.scrollHeight <= el.clientHeight && el.scrollWidth <= el.clientWidth")
    expect(panel.locator(".inn-details")).to_contain_text("2개 → 3개")
    expect(panel.locator(".inn-details > div").filter(has_text="10분당 숙박비").locator("dd")).to_have_text("6골드 → 7골드")
    expect(panel.locator(".inn-details")).not_to_contain_text("시간당 요금")
    expect(panel.locator(".inn-benefits .inn-stats dt")).to_have_text(["객실", "10분당 숙박비", "숙박 시간"])
    expect(panel.locator(".inn-details")).to_contain_text("30분~1시간 30분 → 30분~2시간")
    expect(panel.locator(".materials-table tbody td")).to_have_text(["골드", "1,700 / 1,000"])
    panel.get_by_role("button", name="업그레이드", exact=True).tap()
    expect(page.locator("#build-countdown")).to_contain_text("10분")
    page.clock.fast_forward(5 * 60000)
    page.reload()
    page.locator("#loading.done").wait_for(state="attached")
    expect(spring).to_be_hidden()
    expect(page.locator("#build-countdown")).to_contain_text("5분")
    shop = page.locator('#tabs [data-tab="shop"]')
    expect(shop).to_be_disabled()
    page.clock.fast_forward(5 * 60000)
    expect(spring).to_have_accessible_name("온천 건설")
    expect(shop).to_be_enabled()
    expect(shop).to_have_text("상점")
    inn = page.get_by_role("button", name="여관 정보와 업그레이드")
    expect_inn_windows(page, 3, "empty")
    expect(panel).to_have_accessible_name("여관 3레벨 업그레이드 완료!")
    expect(panel.locator(".completion-stats dd")).to_have_text(["2개 → 3개", "6골드 → 7골드", "30분~1시간 30분 → 30분~2시간"])
    expect(panel.locator(".completion-unlocks li")).to_have_text(["온천 건설 해금", "게시판 레어·고급 모험 해금", "상점·코스튬 뽑기 해금", "새로운 손님 해금"])
    panel.get_by_role("button", name="확인").tap()
    expect(panel).to_have_accessible_name("웰컴 이벤트")
    expect(panel.locator(".welcome-gift")).to_have_text("코스튬 뽑기권 1장")
    panel.get_by_role("button", name="확인").tap()
    inn.tap()
    expect(panel.locator(".inn-current")).to_have_text("여관 3레벨")
    expect(panel.locator(".inn-benefits .inn-stats dd")).to_have_text(
        ["3개 → 4개", "7골드 → 8골드", "30분~2시간 → 30분~2시간 30분"])
    portrait = panel.locator(".inn-portrait")
    assert "img/tent-3-empty-day.webp" in portrait.evaluate("el => getComputedStyle(el).backgroundImage")
    panel.get_by_role("button", name="닫기").tap()
    spring.tap()
    build = panel.get_by_role("button", name="건설하기", exact=False)
    materials = panel.locator(".materials-table tbody")
    expect(materials.get_by_role("row")).to_have_count(3)
    expect(materials.get_by_role("row").filter(has_text="골드").get_by_role("cell", name="700 / 700")).to_be_visible()
    for item, name in [("pebble", "돌"), ("twig", "나뭇가지")]:
        row = materials.get_by_role("row").filter(has_text=name)
        expect(row.get_by_role("cell", name="2 / 2")).to_be_visible()
        expect(row.locator("img")).to_have_attribute("src", asset_url(f"img/items/{item}.webp"))
    build.tap()
    expect(spring).to_have_accessible_name("온천 공사 중")
    expect(page.locator("#spring-countdown")).to_contain_text("30분")
    page.clock.fast_forward(15*60000)
    page.reload()
    page.locator('[data-tab=bag]').tap()
    expect(page.locator(".bag-stack")).to_have_count(0)
    page.locator('[data-tab=guide]').tap()
    page.get_by_role("button", name="아이템", exact=True).tap()
    expect(page.locator(".catalog-slot img")).to_have_count(2)
    for name, item in [("나뭇가지", "twig"), ("돌", "pebble")]:
        expect(page.get_by_role("img", name=name)).to_have_attribute("src", asset_url(f"img/items/{item}.webp"))
    page.locator('[data-tab=inn]').tap()
    spring.tap()
    expect(panel.locator("#spring-panel-time")).to_have_text("15분")
    page.clock.fast_forward(15*60000)
    expect(panel.locator(".board-build-status")).to_have_text("공사 완료")
    panel.get_by_role("button", name="닫기", exact=True).tap()
    expect(panel).to_have_accessible_name("온천 1레벨 건설 완료!")
    expect(panel.locator(".completion-stats dd")).to_have_text(["1명", "10분 ~ 1시간", "5골드"])
    panel.get_by_role("button", name="확인").tap()
    spring.tap()
    expect(panel).to_have_accessible_name("온천 정보")
    expect(panel.locator("#spring-occupancy")).to_have_text("0 / 1")
    expect(panel).to_contain_text("10분당 5골드")
    panel.get_by_role("button", name="닫기").tap()
    page.clock.run_for(16000)
    expect(page.locator(".guest-walk[data-arriving]")).to_have_count(1)
    page.clock.run_for(14000)
    bather = spring.locator(".guest-sprite")
    expect(bather).to_have_attribute("data-sheet", asset_url("img/hot-spring/soak-haeba.webp"))
    expect(page.locator(".room-count")).to_contain_text("1 / 3")
    expect(page.locator(".activity-label")).to_have_text("온천욕 중")
    expect(spring.locator(".mood-bubble")).to_have_attribute("aria-label","해바 · 불만")
    check_preference_guide(page)
    expect_inn_windows(page, 3, "empty")
    for width, height in [(1000,750), (1280,800), (844,390), (390,844), (320,568)]:
        page.set_viewport_size({"width":width,"height":height})
        page.clock.run_for(64)
        expect(bather).to_be_in_viewport()
        page.wait_for_function("""() => {
            const box = sel => document.querySelector(sel).getBoundingClientRect();
            const b=box('.village-board'), i=box('.inn'), s=box('.hot-spring'), g=box('.spring-basin .guest-sprite');
            const pool=box('.spring-basin'), rippleY=g.top+g.height*179/256;
            const scale=box('.cam').height/800, guestWidth=64*74/98*scale;
            return b.x>=0 && b.right<i.x+i.width/2 && i.x+i.width/2<s.x && s.right<=innerWidth+1
                && Math.abs(g.width-guestWidth)<1 && Math.abs(rippleY-(pool.top+pool.height*168/256))<1
                && g.left>=s.left && g.right<=s.right+1 && document.body.scrollWidth<=innerWidth;
        }""")
    page.set_viewport_size({"width": 1000, "height": 750})
    page.reload()
    page.locator("#loading.done").wait_for(state="attached")
    expect(bather).to_have_attribute("data-sheet", asset_url("img/hot-spring/soak-haeba.webp"))
    saved = page.evaluate("JSON.parse(localStorage.getItem('dev:moonlight-inn-v1'))")
    assert saved["gold"] == 0 and saved["guestWorld"]["items"] == {} and saved["hotSpringLevel"] == 1
    stay = next(guest for guest in saved["guests"] if guest["characterId"] == "haeba")
    page.clock.fast_forward(stay["left"]-2000)
    page.clock.run_for(3000)
    leaving = page.locator(f'.guest-walk[data-departing="{stay["id"]}"]')
    # Walk sheets finish decoding asynchronously while the test clock is paused.
    for _ in range(40):
        if leaving.is_visible():
            break
        page.wait_for_timeout(25)
        page.clock.run_for(32)
    expect(leaving).to_be_visible()
    start_x = leaving.evaluate("el => parseFloat(el.style.translate)")
    assert start_x >= spring.evaluate("el => parseFloat(el.style.left)")
    page.clock.run_for(1000)  # 180 ms fade, then a 540 ms turn before walking.
    assert leaving.evaluate("el => parseFloat(el.style.translate)") > start_x
    expect(page.locator("#r-gold")).to_have_text("30")
    page.clock.run_for(8000)
    expect(leaving).to_have_count(0)
    for level in (3, 4):
        check_inn_windows(page, url, level)
    ctx.close()


def check_inn_center(browser, url):
    ctx = browser.new_context(reduced_motion="reduce")
    ctx.route("https://**/*", lambda route: route.abort())
    page = ctx.new_page()
    for level in range(1, 6):
        open_fixture_storage(page, url + "dev/")
        page.evaluate("""level => {
            const ids=['dodoring','bami','haeba','puru','dor','namuna','jinuk','bosong','yeoul','beoseo','danhong','solpangu','chamusae','soongi','eunaeng'];
            localStorage.setItem('dev:moonlight-inn-v1',JSON.stringify({
                v:1,innkeeper:'솔잎',inn:level,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5].filter(n=>n<=level),boardBuilt:level>=2,hotSpringLevel:level>=4?2:level===3?1:0,
                restaurantBuilt:level>=5,merchant:{firstVisitAt:Date.now()-300000},gold:1000,heroes:{},parties:[],
                guests:[],openingCue:'',dodoringLetter:'read',nextGuest:1e12,lastSeen:Date.now(),
                discovered:ids,guestWorld:{introduced:ids,merchantGuide:'read',guestbookGuide:'read',preferenceGuide:'read'}
            }));
        }""", level)
        page.goto(url + "dev/?t=12:00")
        expect(page.locator("#loading")).to_be_hidden(timeout=30000)
        for w,h in [(1000,750),(1280,800),(844,390),(390,844),(320,568)]:
            page.set_viewport_size({"width":w,"height":h})
            page.wait_for_function("""() => {
                const box=document.querySelector('#world .inn').getBoundingClientRect();
                return box.width>0 && Math.abs(box.left+box.width/2-innerWidth/2)<0.5;
            }""")
            if level >= 4:
                timer = page.locator('#merchant-leaves')
                expect(timer).to_be_visible()
                assert timer.bounding_box()["height"] >= 43.9
            if w == 320 and level in (4, 5):
                assert page.locator('#view').bounding_box()["y"] < 210
                assert page.locator('#world .inn').bounding_box()["width"] >= (88 if level == 4 else 64)
            if level >= 3:
                check_bank_on_turf(page, 1 if level == 3 else 2)
            visible=page.locator('.merchant-leaves:visible, .world-site:visible, #world .inn')
            spans=visible.evaluate_all("""els=>els.map(el=>{
                const r=el.getBoundingClientRect();return [r.left,r.right];
            }).sort((a,b)=>a[0]-b[0])""")
            # Leave space at both edges when the restaurant joins the other facilities.
            margin=w*0.04 if level>=5 and w>=960 else 0
            assert spans[0][0]>=margin and spans[-1][1]<=w-margin+0.1,(level,w,spans)
            assert all(a[1]<=b[0]+0.1 for a,b in zip(spans,spans[1:])),(level,w,spans)
    ctx.close()


def check_market_targets(page):
    shop = page.get_by_role("dialog", name="방랑 상인 상점")
    board = page.get_by_role("dialog", name="마을 게시판")
    for w, h in [(1000,750), (1280,800), (960,600)]:
        old_box = page.locator(".village-board").bounding_box()
        page.set_viewport_size({"width":w, "height":h})
        page.clock.run_for(80)
        page.wait_for_function("""old => {
            const b=document.querySelector('.village-board').getBoundingClientRect();
            return Math.abs(b.x-old.x)>1 || Math.abs(b.y-old.y)>1;
        }""", arg=old_box)
        targets = page.evaluate("""() => {
            const box = sel => document.querySelector(sel).getBoundingClientRect();
            const m=box('.merchant-actor:not(.gambler-actor)'), b=box('.village-board'), inn=box('#world .inn'), timer=box('#merchant-leaves');
            const clock=box('#merchant-leaves img'), label=box('#merchant-leaves span'), hud=box('#keeper-hud');
            const center=m.left+m.width/2, half=Math.max(44,m.width)/2, y=Math.min(m.bottom,b.bottom)-8;
            const left=Math.min(center-half,timer.left), right=Math.max(center+half,timer.right);
            const gap=(right+b.left)/2, innGap=(b.right+inn.left)/2;
            const action=x=>document.elementFromPoint(x,y)?.closest('[data-act]')?.dataset.act;
            const minGap=innerWidth<=430&&innerWidth<innerHeight?7.9:12;
            return {fits: left>=0 && right+minGap<=b.left && b.right+minGap<=inn.left && box('.hot-spring').right<=innerWidth,
                    readable: (hud.bottom<=timer.top || hud.right<=timer.left) &&
                              timer.height>=43.9 && clock.width>0 && timer.left<clock.left && clock.right<=label.left &&
                              label.right<timer.right && label.height<=clock.height,
                    departure:[timer.left+timer.width/2,timer.top+3],
                    shop:[center+half-2,y], board:[b.left+2,y], gap:[gap,y], innGap:[innGap,y], inn:[inn.left+2,y],
                    actions:[action(center+half-2),action(gap)||null,action(b.left+2),action(innGap)||null,action(inn.left+2)]};
        }""")
        assert targets["fits"] and targets["readable"], (w,h,targets)
        assert targets["actions"] == ["merchant-shop",None,"village-board",None,"inn-panel"], (w,h,targets)
        page.touchscreen.tap(*targets["shop"])
        expect(shop).to_be_visible()
        assert shop.evaluate("""sheet=>{
            const buy=sheet.querySelector('.merchant-buy').getBoundingClientRect();
            const box=sheet.getBoundingClientRect();
            return sheet.scrollHeight<=sheet.clientHeight+1 && buy.height>=44 &&
                buy.bottom<=box.bottom && box.bottom<=document.querySelector('#tabs').getBoundingClientRect().top;
        }"""), (w, h)
        shop.get_by_role("button", name="닫기", exact=True).tap()
        page.touchscreen.tap(*targets["departure"])
        expect(shop).to_be_visible()
        shop.get_by_role("button", name="닫기", exact=True).tap()
        page.touchscreen.tap(*targets["gap"])
        expect(page.locator("#layer")).to_be_hidden()
        page.touchscreen.tap(*targets["board"])
        expect(board).to_be_visible()
        board.get_by_role("button", name="닫기", exact=True).tap()
        page.touchscreen.tap(*targets["innGap"])
        expect(page.locator("#layer")).to_be_hidden()
        page.touchscreen.tap(*targets["inn"])
        inn = page.get_by_role("dialog", name="여관 정보")
        expect(inn).to_be_visible()
        inn.get_by_role("button", name="닫기", exact=True).tap()


def check_adventure_frame(browser, url):
    """Keep the modal opaque before, during and after painting the minigame on a tablet."""
    for game in ("cards", "sweep", "dance"):
        ctx = browser.new_context(viewport={"width": 1280, "height": 960}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR", service_workers="block")
        ctx.route("https://**/*", lambda route: route.abort())
        page = ctx.new_page()
        errors, pending = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        # Hold the two images that used to leave the inn visible behind the controls.
        asset_pattern = re.compile(r"/img/(windows-f/frame-plain|adventure/parchment)\.webp\?")
        def delay_or_fail(route):
            if game == "cards":
                pending.append(route)
            else:
                route.abort()

        page.route(asset_pattern, delay_or_fail)
        accent_requests = []
        page.on("request", lambda req: accent_requests.append(req.url)
                if "/fonts/GmarketSansTTFMedium.woff2" in req.url else None)
        page.goto(url + "dev/manifest.webmanifest")
        page.evaluate("""() => {
            const ids=['dodoring','bami','haeba','puru','dor','namuna','jinuk'];
            localStorage.setItem('moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
            localStorage.setItem('dev:moonlight-inn-v1',JSON.stringify({
                v:1,season:1,inn:3,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3],innkeeper:'솔잎',boardBuilt:true,gold:500,heroes:{},parties:[],guests:[],
                costume:{owned:['costume-004','costume-012'],equipped:{accessory:'costume-004',bottom:'costume-012'}},
                openingCue:'',dodoringLetter:'read',discovered:ids,nextGuest:1e12,lastSeen:Date.now(),
                guestWorld:{guestbookGuide:'read',itemGuide:'read',introduced:ids}
            }));
        }""")
        # The held frame also borders the menus, so the page never reaches its load event here.
        page.goto(url + "dev/?t=17:08", wait_until="domcontentloaded")
        expect(page.locator("#loading")).to_be_hidden(timeout=30000)

        def tap(action):
            page.locator(f'[data-act="{action}"]:visible').tap()

        def colors():
            # Read painted pixels, not just computed styles. The old rules could look correct in CSS.
            box = page.locator("[data-adventure]").bounding_box()
            x, y, w, h = (round(box[k]) for k in ("x", "y", "width", "height"))
            image = Image.open(BytesIO(page.screenshot(scale="css"))).convert("RGB")
            return (image.getpixel((x+12, y+h//2)), image.getpixel((x+w-12, y+h//2)),
                    image.getpixel((x+w//2, y+66)))

        def opaque_colors():
            # Whatever stands behind the window must not change its pixels.
            painted = colors()
            page.evaluate("""() => {
                document.documentElement.style.background = '#f0f';
                for (const id of ['app', 'world']) document.getElementById(id).style.visibility = 'hidden';
            }""")
            assert colors() == painted, (game, painted)
            page.evaluate("""() => {
                document.documentElement.style.background = '';
                for (const id of ['app', 'world']) document.getElementById(id).style.visibility = '';
            }""")
            return painted

        assert not accent_requests, accent_requests
        tap("village-board")
        tap("adventure")
        expect(page.locator(".adv-go")).to_be_visible()
        page.evaluate("document.fonts.ready")
        assert len(accent_requests) == 1, accent_requests
        assert page.evaluate("document.fonts.check('500 20px InnDisplay', '일반 모험 +150')")
        expect(page.locator(".adv-grade-name").first).to_have_css("font-family", re.compile(r"^InnDisplay\b"))
        # Before the pictures arrive, the walnut board and the plain paper color fill the window.
        fallback = opaque_colors()
        assert fallback[2] == (241, 211, 166), fallback
        if game == "cards":
            assert len(pending) >= 2
            for route in pending:
                route.continue_()
            page.unroute(asset_pattern)
            page.wait_for_function("""() => ['windows-f/frame-plain','adventure/parchment'].every(name =>
                performance.getEntriesByType('resource').some(e => e.name.includes('/img/'+name+'.webp?')))""")
        ready = opaque_colors()
        if game == "cards":
            assert ready[:2] != fallback[:2] and ready[2] != fallback[2], ready
        else:
            assert ready == fallback
        tap("adv-go")
        assert colors()[:2] == ready[:2]
        brief = page.locator(".adv-pop")
        for selector in ("h3", ".adv-pop-row b", ".adv-cost"):
            expect(brief.locator(selector)).to_have_css("font-family", re.compile(r"^InnDisplay\b"))
        expect(brief.locator(".adv-pop-row")).to_have_text("성공 경험치+150")
        expect(brief).not_to_contain_text("얻을 수 있는 보상")
        expect(brief.locator("ul, .book-reward")).to_have_count(0)
        expect(brief.locator(".adv-cost")).to_have_text("3")
        if game == "cards":
            page.wait_for_function("() => !!window.Phaser")
            page.evaluate("""() => {
                Phaser.Game = class extends Phaser.Game {
                    constructor(config) { super(config); window.cardGame = this; }
                };
            }""")
        # Pick a predictable game for this one start. Other randomness stays untouched.
        # The first two rolls pick the place and the game. The rest deal the board as before shisen was added.
        page.evaluate("""([game, deal]) => {
            const random=Math.random,rolls=[game,game];
            Math.random=()=>rolls.length?rolls.shift():deal;
            try {document.querySelector('[data-act=adv-play]').click()} finally {Math.random=random}
        }""", {"sweep": [0.1, 0.2], "dance": [0.3, 0.5], "cards": [0.4, 0.8]}[game])
        expect(page.locator("#layer .adv-guide")).to_have_attribute("data-guide", game)
        guide_next = page.locator("#layer .adv-guide-page.on .adv-start")
        guide_next.tap()
        if game == "sweep":
            # Tap Next and Start in quick succession at the same spot over a ready scene.
            expect(page.locator(".adv-step")).to_be_empty()
            box = guide_next.bounding_box()
            for _ in range(2):
                page.touchscreen.tap(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        else:
            guide_next.tap()
            tap("adv-guide-done")
        expect(page.locator(".adv-field canvas").first).to_be_visible(timeout=15000)
        if game == "sweep":
            stage = page.locator(".sw-stage[data-objects]")
            targets = [(x, y) for kind, x, y in json.loads(stage.get_attribute("data-objects")) if kind != "sprout"]
            left = page.locator(".adv-step")
            expect(left).to_have_text(f"남은 {len(targets)}")
            # The whole window grows on a large screen, and the object positions do not include that.
            canvas = stage.locator("canvas")
            scale = canvas.bounding_box()["width"] / stage.evaluate("el => el.clientWidth")
            x, y = max(targets, key=sum)
            canvas.tap(position={"x": x * scale, "y": y * scale})
            expect(left).to_have_text(f"남은 {len(targets) - 1}", timeout=1500)
        if game == "dance":
            keys = page.locator(".dance-keys button")
            boxes = [button.bounding_box() for button in keys.all()]
            assert len(boxes) == 4 and min(box["height"] for box in boxes) >= 44
            for dim in ("y", "width", "height"):
                assert max(box[dim] for box in boxes) - min(box[dim] for box in boxes) < 1
            expect(page.locator(".coach.lit")).to_be_visible()
            expect(page.locator(".dance-keys button:disabled")).to_have_count(4)
            expect(page.locator(".adv-time span")).to_have_text("15초")
            expect(page.locator(".player.lit")).to_be_visible(timeout=8000)
            expect(page.locator(".dance-keys button:enabled")).to_have_count(4)
            # The fixed roll deals pose 3, then pose 2. First check the matching pose, then a mistake.
            keys.nth(2).tap()
            expect(page.locator(".player canvas")).to_have_attribute("data-pose", "3")
            # Pose 3 bends the knees. Wait until the figure settles, then check that both cuffs clear the feet.
            page.wait_for_function("""() => {
                const look = document.querySelector('.player canvas').toDataURL(), now = performance.now();
                if (look !== window.danceLook) [window.danceLook, window.danceSince] = [look, now];
                return now - window.danceSince > 200;
            }""")
            # Rows of bare foot under each hem, measured on a 128-row figure at any drawing size.
            exposed = page.locator(".player canvas").evaluate("""canvas => {
                const ctx = canvas.getContext('2d'), unit = canvas.width/128, wide = Math.round(8*unit);
                return [55,72].map(x => {
                    const pixels = ctx.getImageData((x-4)*unit, 0, wide, canvas.height).data;
                    let hem = -1, sole = -1;
                    for (let i=0; i<pixels.length; i+=4) {
                        if (pixels[i+3] < 128) continue;
                        sole = Math.floor(i/4/wide);
                        if (pixels[i+2] > pixels[i]+10) hem = sole; // blue fabric above peach feet
                    }
                    return (sole-hem)/unit;
                });
            }""")
            assert all(3 <= rows <= 5 for rows in exposed) and abs(exposed[0]-exposed[1]) <= .5, exposed
            keys.first.tap()
            expect(page.locator(".adv-lives .on")).to_have_count(2)
            expect(page.locator(".dance-keys button:disabled")).to_have_count(4)
            expect(page.locator(".coach.lit")).to_be_visible()
            expect(page.locator(".player.lit")).to_be_visible(timeout=8000)
            keys.nth(2).tap()
            keys.nth(1).tap()
            expect(page.locator(".adv-round")).to_have_text("라운드 2/3")
            expect(page.locator(".adv-time span")).to_have_text("13초")
        if game == "cards":
            cards = page.locator(".cd-control")
            first = cards.first
            expect(first).to_have_attribute("aria-label", re.compile(", "))
            names = cards.evaluate_all("buttons => buttons.map(b => b.getAttribute('aria-label').split(', ')[1])")
            partner = names.index(names[0], 1)
            expect(first).to_have_attribute("aria-disabled", "false", timeout=15000)
            for key in ("ArrowRight", "ArrowDown", "Enter", "Space"):
                first.press(key)
                expect(first).to_be_focused()
                expect(first).to_have_attribute("aria-disabled", "false")
            # Match during the flip at a fixed frame, independent of the browser's frame rate.
            page.wait_for_function("() => !cardGame.scene.scenes[0].tweens.getTweens().length")
            page.evaluate("cardGame.loop.sleep()")
            first.tap()
            expect(first).to_have_attribute("aria-disabled", "true")
            widths = cards.nth(partner).evaluate("""button => {
                const scene = cardGame.scene.scenes[0], tm = scene.tweens;
                const boxes = scene.children.list.filter(c => c.type === 'Container');
                const delta = tm.getDelta;
                try {
                    tm.getDelta = () => 1000 / 60;
                    for (let i = 0; i < 9; i++) tm.step();
                    button.click();
                    for (let i = 0; i < 60; i++) tm.step();
                    return boxes.map(c => c.scaleX);
                } finally {
                    tm.getDelta = delta;
                    cardGame.loop.wake();
                }
            }""")
            expect(page.locator(".adv-round")).to_have_text("짝 1/3")
            assert widths == [1] * len(names), widths
            # Leave one life, then open help during the final mismatch's 750 ms reveal.
            a, b = [names.index(name) for name in dict.fromkeys(names) if name != names[0]][:2]
            lives = page.locator(".adv-lives")
            for left in (2, 1):
                cards.nth(a).tap()
                cards.nth(b).tap()
                expect(lives).to_have_attribute("aria-label", f"기회 {left} / 3")
            cards.evaluate_all("""(buttons, pair) => {
                for (const index of pair) buttons[index].click();
                document.querySelector('[data-act="adv-help"]').click();
            }""", [a, b])
            guide = page.locator("#layer .adv-guide")
            expect(guide).to_be_visible()
            page.wait_for_timeout(1100)
            expect(lives).to_have_attribute("aria-label", "기회 1 / 3")
            for _ in range(3):
                guide_next.tap()
            expect(guide).to_have_count(0)
            # The rest of the reveal runs on the game clock, which falls behind on a busy machine.
            expect(lives).to_have_attribute("aria-label", "기회 0 / 3", timeout=15000)
            expect(page.locator(".adv-result-fail")).to_be_visible()
        # The game takes the whole space between the two menus. Its last picture is still when a window is open.
        if game != "cards":
            tap("adv-quit")
        check_play_fill(page)
        if game != "cards":
            tap("adv-quit-yes")
        tap("adv-leave")
        assert colors() == ready
        assert not errors, errors
        ctx.close()


def check_merchant(browser, url):
    ctx = browser.new_context(locale="ko-KR", timezone_id="Asia/Seoul", has_touch=True,
                              viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
    ctx.route("https://fonts.googleapis.com/**", lambda route: route.abort())
    page = ctx.new_page()
    # An afternoon introduction also opens the first shop immediately after the guide.
    now = datetime(2026, 12, 5, 6, 37, tzinfo=timezone.utc)
    page.clock.install(time=now - timedelta(seconds=1))
    page.clock.pause_at(now)
    open_fixture_storage(page, url + "dev/")
    page.evaluate("""() => {
        const ids=['dodoring','bami','haeba','puru','dor'];
        localStorage.setItem('moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
        localStorage.setItem('dev:moonlight-inn-v1', JSON.stringify({
            v:1, innkeeper:'솔잎', inn:4,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3], gold:1000, innTickets:1234, merchant:{purchases:8}, boardBuilt:true, requestGuideSeen:true, heroes:{}, parties:[], openingCue:'',
            gangdamCue:'walk-in', discovered:ids, guestWorld:{guestbookGuide:'read',introduced:ids,bagUnlocked:true,itemGuide:'read'},
            dodoringLetter:'read', nextGuest:1e9, lastSeen:Date.now()
        }));
    }""")
    page.goto(url + "dev/")
    scene = page.get_by_role("region", name="강담과의 첫 만남")
    speech = scene.locator(".opening-speech")
    timer = page.locator("#merchant-return")
    expect(scene).to_be_visible()
    expect(timer).to_be_hidden()
    page.clock.run_for(3000)
    expect(speech).to_contain_text("이런 곳에 여관이?!")
    page.reload()
    expect(speech).to_contain_text("이런 곳에 여관이?!")
    speech.tap()
    advance_until_visible(page, speech.filter(has_text="드디어 용사들이"))
    expect(speech).to_contain_text("드디어 용사들이")
    speech.tap()
    expect(speech).to_contain_text("방랑 상인 강담입니다")
    speech.tap()
    page.clock.run_for(2200)
    for line in ["모험가들에게서", "여관을 꾸리는 데", "네 시간 뒤에"]:
        expect(speech).to_contain_text(line)
        speech.tap()
    guide = page.get_by_role("dialog", name="방랑 상인 안내")
    expect(guide.locator("img")).to_have_count(2)
    expect(guide).to_contain_text("1시간 머물고, 떠난 뒤 4시간")
    expect(timer).to_be_hidden()
    guide.get_by_role("button", name="넘기기").tap()
    page.reload()
    expect(guide).to_contain_text("2 / 2")
    guide.get_by_role("button", name="확인").tap()
    trader = page.get_by_role("button", name="방랑 상인 강담의 상점")
    sprite = page.locator(".merchant-actor:not(.gambler-actor) .guest-sprite")
    expect(sprite).to_have_attribute("data-sheet", asset_url("img/guests/gangdam/idle.webp"))
    expect(page.locator('#tabs [data-tab=shop]')).to_be_enabled()
    departure = trader.locator("#merchant-leaves")
    expect(trader.get_by_text("상점", exact=True)).to_have_count(0)
    expect(departure).to_be_visible()
    expect(departure).to_contain_text("1시간 후 출발")
    expect(departure.locator("img")).to_have_attribute("src", asset_url("img/away/time.webp"))
    check_market_targets(page)
    trader.tap()
    shop = page.get_by_role("dialog", name="방랑 상인 상점")
    meter = shop.get_by_role("progressbar", name="강담 상점 구매 횟수")
    expect(shop.locator(".merchant-xp-label")).to_contain_text("구매 횟수")
    expect(shop).not_to_contain_text("경험치")
    offers = shop.locator("[data-act=merchant-select]")
    buy = shop.locator("[data-act=merchant-buy]")
    expect(offers).to_have_count(3)
    wallet_coin = page.locator('#res .chip[title="골드"] .currency-icon')
    expect(wallet_coin).to_have_attribute("src", asset_url("img/currency/oak-leaf-coin.webp"))
    expect(page.locator('#res .chip[title="여관 티켓"] .currency-icon')).to_have_attribute("src", asset_url("img/currency/inn-voucher.webp"))
    expect(page.locator("#r-innTickets")).to_have_text("1,234")
    coins = shop.locator(".currency-icon")
    expect(coins).to_have_count(offers.count() + 2)
    assert coins.evaluate_all("coins => coins.every(coin => coin.currentSrc === document.querySelector('#res .currency-icon').currentSrc && coin.naturalWidth > 0)")
    expect(shop.locator(".merchant-offer[aria-pressed=true]")).to_have_count(1)
    expect(shop.locator("[data-item-bg]")).to_have_count(0)
    expect(meter).to_have_attribute("aria-valuenow", "8")
    expect(meter).to_have_attribute("aria-valuemax", "10")
    expect(meter).to_have_attribute("aria-valuetext", "10회 중 8회")
    expect(shop.locator(".merchant-shelf")).not_to_contain_text("급 모험")
    expect(shop.locator(".merchant-shelf")).not_to_contain_text("일반")
    expect(offers.locator(".merchant-tag-name span")).to_have_text(["×5"] * 3)
    item = offers.first.get_attribute("data-id")
    offers.first.tap()
    expect(buy).to_have_attribute("data-id", item)
    expect(shop.locator(".merchant-product")).to_have_text(offers.first.locator("strong").inner_text())
    expect(shop.locator("[data-wallet]")).to_have_text("1,000")
    expect(meter).to_have_attribute("aria-valuenow", "8")
    buy.tap()
    product = offers.first.locator("strong").inner_text() + " 5개 구매"
    confirm = shop.get_by_role("alertdialog", name=product, exact=True)
    expect(confirm).to_be_visible()
    expect(buy).to_have_text("500")
    expect(buy.locator("img")).to_have_attribute("src", asset_url("img/currency/oak-leaf-coin.webp"))
    assert confirm.inner_text().split() == product.split() + ["취소", "500"]
    expect(confirm.locator("img")).to_have_attribute("src", asset_url("img/currency/oak-leaf-coin.webp"))
    expect(confirm).to_have_accessible_description(offers.first.get_attribute("aria-label"))
    cancel = confirm.get_by_role("button", name="취소")
    purchase = confirm.get_by_role("button", name="구매")
    left, right = cancel.bounding_box(), purchase.bounding_box()
    assert left["y"] == right["y"] and left["width"] == right["width"] and left["height"] == right["height"] >= 44
    cancel.tap()
    expect(confirm).to_be_hidden()
    expect(buy).to_be_focused()
    expect(shop.locator("[data-wallet]")).to_have_text("1,000")
    buy.tap()
    purchase.tap()
    expect(shop.locator("[data-wallet]")).to_have_text("500")
    expect(meter).to_have_attribute("aria-valuenow", "9")
    expect(offers.first).to_contain_text("품절")
    expect(shop.locator("[data-remaining]")).to_have_text("0묶음")
    expect(buy).to_be_disabled()
    assert page.evaluate("id=>JSON.parse(localStorage.getItem('dev:moonlight-inn-v1')).guestWorld.items[id]", item) == 5
    page.reload()
    trader.tap()
    expect(shop.locator(".merchant-offer[data-sold]")).to_have_attribute("data-id", item)
    expect(shop.locator("[data-merchant-xp]")).to_have_text("9 / 10")
    offers.nth(1).tap()
    buy.tap()
    shop.get_by_role("alertdialog").get_by_role("button", name="구매", exact=True).tap()
    expect(shop.locator("[data-merchant-level]")).to_have_text("Lv. 2")
    expect(sprite).to_have_attribute("data-sheet", asset_url("img/guests/gangdam/idle.webp"))
    expect(shop.locator("[data-merchant-xp]")).to_have_text("0 / 20")
    expect(meter).to_have_attribute("aria-valuenow", "0")
    expect(meter).to_have_attribute("aria-valuemax", "20")
    expect(meter).to_have_attribute("aria-valuetext", "20회 중 0회")
    expect(shop.locator(".merchant-offer[data-sold]")).to_have_count(2)
    expect(shop.locator("[data-wallet]")).to_have_text("0")
    offers.last.tap()
    expect(shop.locator("[data-remaining]")).to_have_text("1묶음")
    expect(buy).to_be_disabled()
    visit = page.evaluate("JSON.parse(localStorage.getItem('dev:moonlight-inn-v1')).merchant.firstVisitAt")
    assert visit > 0
    def advance_to(timestamp):
        page.clock.fast_forward(timestamp - page.evaluate("Date.now()"))
        page.clock.run_for(1000)

    advance_to(visit + 59 * 60000)
    expect(shop).to_be_visible()
    expect(timer).to_be_hidden()
    expect(departure).to_contain_text("초 후 출발")
    advance_to(visit + 3600000)
    expect(shop).to_have_count(0)
    expect(page.locator(".merchant-actor:not(.gambler-actor)")).to_have_attribute("data-phase", "departing")
    expect(sprite).to_have_attribute("data-sheet", asset_url("img/guests/gangdam/side-right.webp"))
    expect(departure).to_be_hidden()
    expect(timer).to_contain_text("강담 방문까지")
    page.clock.fast_forward(30000)
    expect(trader).to_be_hidden()
    expect(timer).to_contain_text("3시간 59분")
    page.reload()
    expect(timer).to_contain_text("3시간 59분")
    attendance = page.get_by_role("button", name="출석 체크")
    expect(attendance).to_be_visible()
    before = attendance.bounding_box()
    timer_box = timer.bounding_box()
    assert before["y"] >= timer_box["y"] + timer_box["height"]
    page.locator('#tabs [data-tab="guide"]').tap()
    expect(timer).to_be_hidden()
    expect(attendance).to_be_hidden()
    page.locator('#tabs [data-tab="inn"]').tap()
    expect(timer).to_be_visible()
    # The clock is paused. The icon must already be below the timer before the next tick.
    assert attendance.bounding_box() == before
    page.clock.run_for(1000)
    assert attendance.bounding_box() == before
    advance_to(visit + 5 * 3600000 - 10000)
    expect(timer.locator("strong")).to_contain_text("초")
    expect(trader).to_be_hidden()
    advance_to(visit + 5 * 3600000)
    expect(trader).to_have_attribute("data-phase", "arriving")
    expect(sprite).to_have_attribute("data-sheet", asset_url("img/guests/gangdam-2/side-left.webp"))
    expect(trader).to_be_disabled()
    expect(timer).to_be_hidden()
    advance_until_visible(page, departure)
    expect(departure).to_be_visible()
    expect(sprite).to_have_attribute("data-sheet", asset_url("img/guests/gangdam-2/idle.webp"))
    page.reload()
    expect(sprite).to_have_attribute("data-sheet", asset_url("img/guests/gangdam-2/idle.webp"))
    trader.tap()
    expect(offers).to_have_count(4)
    expect(shop.locator("[data-merchant-xp]")).to_have_text("0 / 20")
    expect(shop.locator(".merchant-offer[data-sold]")).to_have_count(0)
    for offer in offers.all():
        offer.tap()
        expect(offer.locator(".merchant-tag-name span")).to_have_text("×5")
        expect(shop.locator(".merchant-product")).to_have_text(offer.locator("strong").inner_text())
    ctx.close()


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietServer, directory=root)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        url = f"http://127.0.0.1:{server.server_port}/"
        check_window_pictures(browser, url)
        check_village_requests(browser, url)
        check_world_map(browser, url)
        check_guest_card_order(browser, url)
        check_guest_skill(browser, url)
        for guest in ("sleepy-duck", "dulian", "hamtori", "jweri"):
            check_level7_visit(browser, url, guest)
            check_level7_visit(browser, url, guest, public=True)
        check_board_adventure_levels(browser, url)
        check_play_window(browser, url)
        check_adventure_guides(browser, url)
        check_shisen_shuffle(browser, url)
        check_challenge_shisen(browser, url)
        check_archery(browser, url)
        check_archery_scene(browser, url)
        check_challenge_archery(browser, url)
        check_select_margins(browser, url)
        check_kart_guide(browser, url)
        check_kart_loading(browser, url)
        check_kart(browser, url)
        check_kart_keys(browser, url)
        check_kart_pads(browser, url)
        check_settings_pages(browser, url)
        check_minigame_music(browser, url)
        check_sound_settings(browser, url)
        check_challenge_kart(browser, url)
        check_challenge(browser, url)
        check_inn_five_price(browser, url)
        check_farm_recipe_book(browser, url)
        check_ipad_menus(browser, url)
        check_ipad_kart_banner(browser, url)
        check_keeper_hud(browser, url)
        check_yard_guide(browser, url)
        check_lantern_ticket(browser, url)
        check_wardrobe_grid(browser, url)
        check_wardrobe_fit(browser, url)
        check_seed_tab_unlock(browser, url)
        check_shop_grade_labels(browser, url)
        check_shop_fit(browser, url)
        check_staff_draw(browser, url)
        check_staff_page(browser, url)
        check_staff_navigation(browser, url)
        check_staff_grade_marks(browser, url)
        check_staff_facilities(browser, url)
        check_staff_looks(browser, url)
        check_piece_ticket(browser, url)
        check_dev_battle_start(browser, url)
        check_crew_spot(browser, url)
        check_battle_touch_release(browser, url)
        check_battle_badge_restore(browser, url)
        check_battle_chain(browser, url)
        check_e_boss_entry(browser, url)
        check_shop_and_battle_tickets(browser, url)
        check_build_signs(browser, url)
        check_restaurant_hearth(browser, url)
        check_item_backgrounds(browser, url)
        check_relic_lock(browser, url)
        check_inn_seven(browser, url)
        check_public_small_layout(browser, url)
        check_item_book(browser, url)
        check_innkeeper_sign(browser, url)
        check(browser, url)
        check_first_item(browser, url)
        check_haeba_debut(browser, url)
        check_puru_debut(browser, url)
        check_dor_debut(browser, url)
        check_namuna_visit(browser, url)
        check_jinuk_visit(browser, url)
        check_hot_spring(browser, url)
        check_spring_upgrade(browser, url)
        check_dodoring_evolution(browser, url)
        check_starlight(browser, url)
        check_bami_forms(browser, url)
        check_visit_bills(browser, url)
        check_first_guest_timing(browser, url)
        check_inn_center(browser, url)
        check_adventure_frame(browser, url)
        check_dance_headroom(browser, url)
        check_merchant(browser, url)
        browser.close()
        server.shutdown()
    print("모바일 터치·도감과 가방·첫 아이템 튜토리얼·뉴스 스크롤·해바·푸루·도르의 첫 만남·도도링 2성 진화·온천 건설과 입욕·방랑 상인 영업·저장 복원 검사 통과")
