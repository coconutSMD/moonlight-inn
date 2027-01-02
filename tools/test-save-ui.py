"""Local browser regressions. Run with Python Playwright and an installed Chromium."""
from base64 import b64decode, b64encode
from datetime import datetime, timedelta, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import re
import shutil

from playwright.sync_api import expect, sync_playwright

from ui_fixtures import advance_until_visible, clear_fixture_database, open_fixture_storage, open_settings_page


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


def check_release_notice(browser, game_url, save_key, captures=None):
    ctx = browser.new_context(locale="ko-KR", viewport={"width": 1000, "height": 750}, has_touch=True)
    page = ctx.new_page()
    page.clock.set_fixed_time(datetime(2026, 12, 31, 14, 59, 59, tzinfo=timezone.utc))
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    previous_release, build = True, "000000000001"

    def serve_release(route):
        response = route.fetch()
        html = response.text()
        if previous_release:
            html, count = re.subn(r"const PUBLIC_VERSION='[^']+',DEV_VERSION='[^']+';",
                                  "const PUBLIC_VERSION='0.9',DEV_VERSION='9.9';", html)
            assert count == 1
        html, count = re.subn(r"const BUILD='[0-9a-f]+';", f"const BUILD='{build}';", html)
        assert count == 1
        route.fulfill(response=response, body=html)

    ctx.route(game_url, serve_release)
    ctx.route(game_url + "version.json", lambda route: route.fulfill(json={"build": build}))
    page.goto(game_url)
    expect(page.get_by_role("region", name="도도링과의 첫 만남")).to_be_visible()
    copy = page.locator("#release-notice-copy")
    expect(copy).to_have_count(0)

    # A returning player also has an offline construction notice waiting.
    page.goto(game_url + "manifest.webmanifest")
    clear_fixture_database(page, game_url)
    page.evaluate("""key => localStorage.setItem(key, JSON.stringify({
        v:1,season:1,innkeeper:'솔잎',inn:2,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2],gold:416,heroes:{},parties:[],boardBuilt:true,buildNotices:['board'],
        openingCue:'',dodoringLetter:'read',discovered:['dodoring','bami'],guestWorld:{guestbookGuide:'read',
        introduced:['dodoring','bami'],readNews:'previous'},nextGuest:1e9,lastSeen:Date.now()
    }))""", save_key)
    previous_release, build = False, "000000000002"
    page.goto(game_url)
    expect(copy).to_have_text("자세한 내용은 업데이트 뉴스를 확인해 주세요.")
    version = page.locator("#app-version").text_content()
    title = "게임이 " + version + " 버전으로 업데이트되었습니다!"
    dialog = page.get_by_role("dialog", name=title)
    confirm = dialog.get_by_role("button", name="확인")
    expect(confirm).to_be_focused()
    if save_key != PUBLIC_KEY:  # The public edition drops this border with its next release.
        expect(confirm).to_have_css("outline-style", "none")

    def check_gift(status):
        saved = page.evaluate("key=>JSON.parse(localStorage.getItem(key))", save_key)
        books = saved["guestWorld"]["items"].get("recipe-book:일반", 0)
        if save_key == PUBLIC_KEY:
            assert (saved["costume"]["tickets"], saved["innTickets"], saved["christmasGift2026"]) == (0, 3, status)
            assert not books and not saved.get("updateGift18Books")
            if status == "sent":
                expect(page.locator("#christmas-gift-2026 > div > span")).to_have_text("여관 티켓 3장을 드렸어요.")
        else:
            assert not saved["costume"]["tickets"] and not saved["innTickets"] and not books
        expect(page.locator("#christmas-gift-2026")).to_have_count(int(save_key == PUBLIC_KEY and status == "sent"))
        expect(page.locator("#update-gift-18, .exam-gift, .welcome-gift")).to_have_count(0)

    check_gift("sent")
    expect(page.get_by_role("dialog")).to_have_count(1)
    page.reload()
    expect(dialog).to_be_visible()
    check_gift("sent")
    for w, h in [(1000, 750), (1280, 800), (844, 390), (390, 844)]:
        page.set_viewport_size({"width": w, "height": h})
        page.evaluate("document.fonts.ready")
        # Wait for the resized dialog to be fitted inside the viewport.
        page.wait_for_function("""sheet=>{
            const r=sheet.getBoundingClientRect(), heading=sheet.querySelector('h2'), copy=sheet.querySelector('p');
            return parseFloat(getComputedStyle(heading).fontSize)>parseFloat(getComputedStyle(copy).fontSize)
                && r.left>=0 && r.right<=innerWidth && r.top>=0 && r.bottom<=innerHeight
                && sheet.scrollWidth<=sheet.clientWidth+1 && sheet.querySelector('button').getBoundingClientRect().height>=44
                && [...sheet.querySelectorAll('#christmas-gift-2026 > div > span')].every(item=>{
                    const b=item.getBoundingClientRect();
                    return b.left>=r.left && b.right<=r.right && item.querySelector('img').naturalWidth>0;
                });
        }""", arg=dialog.element_handle(), timeout=4000)
        if captures and w in (1000, 390):
            page.screenshot(path=captures / f"moryang-update-notice-{w}.png")
    page.set_viewport_size({"width": 1000, "height": 750})  # Leave the rotate-device overlay before tapping.
    for key in ("Enter", "Space", "Escape"):
        confirm.press(key)
        expect(dialog).to_be_visible()
    confirm.tap()
    check_gift("seen")
    page.get_by_role("dialog", name="마을 게시판 건설 완료!").get_by_role("button", name="확인").tap()
    expect(page.locator("#r-gold")).to_have_text("416")
    expect(page.locator(".news-button[data-unread]")).to_be_visible()
    # The new gift goes straight into the ticket balance.
    expect(page.locator('#upgrade-guide[data-step="bag"]')).not_to_be_visible()

    # The existing foreground update check loads a hotfix with the same display version.
    build = "000000000003"
    with page.expect_navigation():
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    expect(page.locator("#r-gold")).to_have_text("416")
    expect(copy).to_have_count(0)
    check_gift("seen")
    previous_release = True
    page.reload()  # A cached older page cannot move the last confirmation backwards.
    expect(page.locator("#r-gold")).to_have_text("416")
    expect(copy).to_have_count(0)
    previous_release = False
    page.reload()
    expect(page.locator("#r-gold")).to_have_text("416")
    expect(copy).to_have_count(0)
    save = page.evaluate("key=>localStorage.getItem(key)", save_key)
    ctx.close()
    assert not errors, errors

    # Before this feature, an existing installation only had game progress.
    legacy = browser.new_context(locale="ko-KR")
    page = legacy.new_page()
    page.goto(game_url + "manifest.webmanifest")
    page.evaluate("([key,save])=>localStorage.setItem(key,save)", [save_key, save])
    page.goto(game_url)
    page.get_by_role("dialog", name=title).get_by_role("button", name="확인").click()
    page.reload()
    expect(page.locator("#r-gold")).to_have_text("416")
    expect(page.locator("#release-notice-copy")).to_have_count(0)
    legacy.close()


def check(browser, public, *, locks=True):
    ctx = browser.new_context(locale="ko-KR", viewport={"width": 1000, "height": 750})
    if not locks:
        ctx.add_init_script("Object.defineProperty(navigator, 'locks', {value: undefined})")
    errors = []
    ctx.on("page", lambda p: p.on("pageerror", lambda e: errors.append(str(e))))
    first = ctx.new_page()
    open_fixture_storage(first, public + "dev/")
    first.evaluate("""key => localStorage.setItem(key, JSON.stringify({
        v:1, innkeeper:'솔잎', inn:2,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2], gold:300, heroes:{}, parties:[], openingCue:'', lastSeen:Date.now(),
        discovered:['dodoring','bami'], guestWorld:{guestbookGuide:'read',introduced:['dodoring','bami']},
        dodoringLetter:'read', nextGuest:1e9
    }))""", DEV_KEY)
    dev = public + "dev/"
    first.goto(dev)
    expect(first.locator(".village-board")).to_have_attribute("data-stage", "available")
    scenery = ctx.new_page()
    scenery.goto(public)
    expect(scenery.get_by_role("region", name="도도링과의 첫 만남")).to_be_visible()
    expect(scenery.locator("#opening-skip")).to_be_hidden()
    expect(scenery.get_by_role("button", name="건너뛰기")).to_have_count(0)

    second = ctx.new_page()
    second.goto(dev)
    resume = first.get_by_role("button", name="이 창에서 계속하기")
    expect(resume).to_be_visible()
    second.locator(".village-board").click()
    second.get_by_role("button", name="건설하기").click()
    expect(second.locator("#r-gold")).to_have_text("300")  # The board is free.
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
    ledger = page.get_by_role("dialog", name="모량여관 숙박부")
    expect(ledger).to_be_visible()
    expect(page.locator("#opening")).to_be_hidden()
    page.keyboard.press("Escape")
    expect(ledger).to_be_visible()
    ledger.get_by_role("textbox", name="주인장").fill("솔잎")
    ledger.get_by_role("button", name="서명하기").click()
    expect(page.get_by_role("region", name="도도링과의 첫 만남")).to_be_visible()
    page.goto(dev)
    expect(page.locator(".village-board")).to_have_attribute("data-stage", "building")
    expect(page.locator("#r-gold")).to_have_text("300")
    assert page.evaluate("key => JSON.parse(localStorage.getItem(key)).boardBuildEnd", DEV_KEY) == deadline

    settings_button = page.get_by_role("button", name="설정", exact=True)
    settings_button.click()
    settings = page.get_by_role("dialog", name="설정", exact=True)
    open_settings_page(settings, "save")
    settings.locator(".backup-codes summary").click()
    settings.get_by_label("불러올 코드").fill("작성 중인 코드")
    reset = page.get_by_role("button", name="처음부터 다시 시작")
    reset.click()
    modal = page.get_by_role("dialog", name="처음부터 다시 시작할까요?")
    cancel = modal.get_by_role("button", name="닫기")
    confirm = modal.get_by_role("button", name="네, 새로 시작해요")
    expect(cancel).to_be_focused()
    for key in ("Enter", "Space", "Escape"):
        confirm.press(key)
        expect(modal).to_be_visible()
    cancel.click()
    expect(modal).to_have_count(0)
    expect(reset).to_be_focused()
    expect(settings.get_by_label("불러올 코드")).to_have_value("작성 중인 코드")
    page.keyboard.press("Escape")
    expect(settings).to_be_visible()
    settings.get_by_role("button", name="닫기", exact=True).click()
    expect(settings).to_have_count(0)
    expect(settings_button).to_be_focused()
    expect(page.locator("[data-tab=inn]")).to_have_attribute("aria-current", "page")
    settings_button.click()
    reset.click()
    confirm.click()
    expect(page.get_by_role("region", name="도도링과의 첫 만남")).to_be_visible()
    assert page.evaluate("key => JSON.parse(localStorage.getItem(key)).inn", DEV_KEY) == 1
    ctx.close()
    assert not errors, errors

    # A pre-opening save starts in the new public season.
    old = browser.new_context()
    page = old.new_page()
    page.goto(public + "manifest.webmanifest")
    page.evaluate("k=>localStorage.setItem(k, JSON.stringify({v:1, heroes:{}, parties:[]}))", PUBLIC_KEY)
    page.goto(public)
    expect(page.get_by_role("region", name="도도링과의 첫 만남")).to_be_visible()
    assert page.evaluate("k=>JSON.parse(localStorage.getItem(k)).season", PUBLIC_KEY) == 1
    old.close()


def check_affinity_notice(browser, public):
    ctx = browser.new_context(locale="ko-KR")
    page = ctx.new_page()
    open_fixture_storage(page, public + "dev/")
    page.evaluate("""k => localStorage.setItem(k, JSON.stringify({
        v:1, innkeeper:'솔잎', gold:0, heroes:{}, parties:[], inn:2,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2], openingCue:'', lastSeen:Date.now(), nextGuest:1e9,
        discovered:['dodoring','bami'], guestWorld:{guestbookGuide:'read',introduced:['dodoring','bami']},
        seen:{도도링:30,바미:51}, affinity:{dodoring:2,bami:3}, dodoringLetter:'read',
        affinityNotices:[{guestId:'dodoring',hearts:2,afterVisit:30},{guestId:'bami',hearts:3,afterVisit:50}]
    }))""", DEV_KEY)
    page.goto(public + "dev/")
    notice = page.get_by_role("dialog", name="친밀도가 올랐어요!")
    expect(notice.get_by_role("heading", name="바미")).to_be_visible()
    page.reload()
    expect(notice.get_by_role("img", name="친밀도 3 / 5")).to_be_visible()
    notice.get_by_role("button", name="확인").click()
    assert page.evaluate("k=>JSON.parse(localStorage.getItem(k)).affinityNotices", DEV_KEY) == [
        {"guestId": "dodoring", "hearts": 2, "afterVisit": 30}]
    page.reload()
    expect(page.locator("[data-tab=inn]")).to_be_visible()
    expect(notice).to_have_count(0)
    ctx.close()


def check_affinity_return(browser, public, *, authored=False, article=False, capture=None, story_captures=None):
    guest_id, name = ("dodoring", "도도링") if article else ("bami", "바미")
    ctx = browser.new_context(locale="ko-KR", reduced_motion="reduce", has_touch=not authored, viewport={"width": 1000, "height": 750})
    ctx.add_init_script("Math.random = () => 0.1")
    if authored:
        # Only this browser gets a test scene. Published character stories stay as authored.
        def with_test_scene(route):
            response = route.fetch()
            marker = "{id:'bami',name:'바미',"
            html = response.text()
            assert html.count(marker) == 1
            event = "affinityEvents:{2:{title:'검사용 만남',line:'검사용 대사',item:{id:'pebble',grade:'일반'}}},"
            route.fulfill(response=response, body=html.replace(marker, marker + event))
        ctx.route(public + 'dev/?t=10:00', with_test_scene)
    page = ctx.new_page()
    now = datetime(2026, 12, 6, 1, tzinfo=timezone.utc)
    page.clock.install(time=now)
    page.clock.pause_at(now + timedelta(seconds=1))
    open_fixture_storage(page, public + "dev/")
    page.evaluate("""([key,id,name]) => localStorage.setItem(key, JSON.stringify({
        v:1, innkeeper:'솔잎', inn:2,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2], heroes:{}, parties:[], gold:185, lastSeen:Date.now(), openingCue:'', dodoringLetter:'read',
        nextGuest:3500, discovered:['dodoring','bami','puru'], seen:{도도링:1,바미:1,푸루:1,[name]:30},
        affinity:{[id]:1}, guestWorld:{guestbookGuide:'read',introduced:['dodoring','bami','puru']},
        affinityNotices:[{guestId:id,hearts:2,afterVisit:30}],
        guestJournals:{[id]:{items:{twig:1},trip:{id:'clean-forest-path',placeId:'clean-forest-path',
            name:'숲길 청소',rarity:'일반',durationMs:900000,leftMs:0,xp:150,items:{twig:1},itemGrades:{twig:'일반'}}}}
    }))""", [DEV_KEY, guest_id, name])
    page.goto(public + "dev/?t=10:00")
    page.locator("#loading.done").wait_for(state="attached")
    notice = page.get_by_role("dialog", name="친밀도가 올랐어요!")
    def saved():
        return page.evaluate("key=>JSON.parse(localStorage.getItem(key))", DEV_KEY)

    expect(notice).to_have_count(0)
    scene = page.get_by_role("region", name="도도링의 친밀도 이야기")
    expect(scene).to_have_count(0)
    page.clock.run_for(4000)
    state = saved()
    assert state["seen"][name] == 31 and state["affinity"][guest_id] == 1
    assert state["guestWorld"]["items"] == {}
    expect(notice).to_have_count(0)
    if article:
        expect(scene).to_be_visible()
        expect(page.locator("[data-arriving]")).to_have_count(0)
        actor = scene.locator(".opening-actor")
        assert actor.evaluate("el => el.getBoundingClientRect().x > innerWidth * .85")
        advance_until_visible(page, scene.locator(".opening-speech"))
        bubble = actor.get_by_role("img", name="도도링 · 미소")
        speech = scene.locator(".opening-speech")
        line = speech.locator(".opening-line")
        sprite = actor.locator(".guest-sprite")
        front = re.compile(r"^img/guests/dodoring/front\.webp\?h=[0-9a-f]{8}$")
        turned = re.compile(r"^img/guests/dodoring/depart-left\.webp\?h=[0-9a-f]{8}$")
        expect(line).to_have_text("안녕하세요! 잘 지내셨나요?")
        expect(bubble).to_have_count(0)
        speech.tap()
        expect(line).to_have_text("주인님, 오늘 쓴 기사 좀 들어 보세요. ‘모험길 입구에 자리 잡은 우리 여관은…’")
        expect(sprite).to_have_attribute("data-sheet", front)
        expect(bubble).to_have_count(0)
        if story_captures:
            page.evaluate("document.fonts.ready")
            page.screenshot(path=story_captures / "모량여관-도도링-우리여관-기사.png")
        speech.tap()
        expect(line).to_have_text("어라? 또 ‘우리 여관’이라고 썼네요.")
        page.reload()
        expect(line).to_have_text("어라? 또 ‘우리 여관’이라고 썼네요.")
        page.clock.run_for(550)
        expect(page.locator("#keeper-hud")).to_be_hidden()
        expect(page.locator("#event-dock")).to_be_hidden()
        assert saved()["seen"][name] == 31 and saved()["openingCue"] == ""
        for width, height in [(1280,800),(1024,600),(844,390),(1000,750)]:
            page.set_viewport_size({"width":width,"height":height})
            page.clock.run_for(32)
            expect(line).to_be_in_viewport(ratio=1)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if story_captures:
            page.evaluate("document.fonts.ready")
            page.screenshot(path=story_captures / "모량여관-도도링-우리여관-대사.png")
        speech.tap()
        expect(speech).to_be_hidden()
        expect(bubble).to_have_count(0)
        page.clock.run_for(500)
        expect(sprite).to_have_attribute("data-sheet", turned)
        assert saved()["affinityNotices"][0]["cue"] == "article-shy"
        if story_captures:
            page.screenshot(path=story_captures / "모량여관-도도링-우리여관-부끄러움.png")
        page.clock.run_for(700)
        expect(line).to_have_text("여기 여관 진짜 좋은 것 같아요. 제가 매일 홍보하고 있다니까요!")
        expect(sprite).to_have_attribute("data-sheet", front)
        expect(bubble).to_have_count(0)
        speech.tap()
        expect(bubble).to_be_visible()
        expect(speech).to_be_hidden()
        expect(notice).to_have_count(0)
        if story_captures:
            page.screenshot(path=story_captures / "모량여관-도도링-우리여관-미소.png")
        page.reload()
        expect(bubble).to_be_visible()
        assert saved()["affinity"][guest_id] == 1 and saved()["guestWorld"]["items"] == {}
        page.clock.run_for(1400)
        expect(line).to_have_text("앞으로도 잘 부탁해요!")
        expect(bubble).to_have_count(0)
        expect(notice).to_have_count(0)
        assert saved()["affinity"][guest_id] == 1 and saved()["guestWorld"]["items"] == {}
        if story_captures:
            page.screenshot(path=story_captures / "모량여관-도도링-우리여관-인사.png")
        speech.tap()
    else:
        advance_until_visible(page, page.locator("[data-arriving]"))
        expect(page.locator("#tabs")).to_be_visible()
        assert page.evaluate("!document.querySelector('#app').inert && !document.querySelector('#world').inert")
        page.clock.run_for(11000)
    if authored:
        scene = page.get_by_role("dialog", name="검사용 만남")
        expect(scene.get_by_text("검사용 대사")).to_be_visible()
        expect(notice).to_have_count(0)
        page.reload()
        expect(scene).to_be_visible()
        assert saved()["affinity"][guest_id] == 1
        for key in ("Enter", "Space", "ArrowRight"):
            scene.get_by_role("button", name="다음").press(key)
            expect(scene).to_be_visible()
        scene.get_by_role("button", name="다음").click()
    expect(notice.get_by_text("31번째 방문")).to_be_visible()
    expect(notice.get_by_role("img", name="친밀도 2 / 5")).to_be_visible()
    expect(notice.get_by_text("이제 모험에서 얻은 전리품을 가끔 나눠 줘요.")).to_be_visible()
    expect(notice.get_by_text("진화", exact=False)).to_have_count(0)
    items = {"pebble": 1, "twig": 1} if authored else {"twig": 1}
    assert saved()["affinity"][guest_id] == 2 and saved()["guestWorld"]["items"] == items
    if article:
        state = saved()
        assert state["seen"][name] == 31 and state["gold"] == 185 and state["dodoringLetter"] == "read"
        assert state["guestJournals"][guest_id]["known"].count("affinity:2") == 1
    expect(page.locator("#upgrade-guide")).to_be_hidden()
    confirm = notice.get_by_role("button", name="확인")
    expect(confirm).to_be_focused()
    if not authored:
        expect(confirm).to_have_css("outline-style", "none")
        confirm.press("Space")
        expect(notice).to_be_visible()
        notice.get_by_role("heading", name="친밀도가 올랐어요!").tap()
        expect(confirm).to_have_css("outline-style", "none")
    if capture:
        page.evaluate("document.fonts.ready")
        page.screenshot(path=capture)
    if story_captures:
        page.screenshot(path=story_captures / "모량여관-도도링-우리여관-친밀도.png")
    if not authored:
        for width, height in [(1280,800), (844,390), (390,844)]:
            page.set_viewport_size({"width":width,"height":height})
            page.clock.run_for(48)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if height > width:
                expect(page.locator("#device-gate")).to_be_in_viewport()
                expect(page.locator("#device-gate")).to_contain_text("가로로")
            else:
                confirm.scroll_into_view_if_needed()
                expect(confirm).to_be_in_viewport(ratio=1)
        page.set_viewport_size({"width": 1000, "height": 750})
        page.clock.run_for(48)
        expect(notice.get_by_role("button", name="확인")).to_be_in_viewport()
    page.reload()
    expect(notice).to_be_visible()
    expect(notice.get_by_text("나뭇가지", exact=True)).to_be_visible()
    assert saved()["guestWorld"]["items"] == items
    if authored:
        confirm.click()
    else:
        expect(confirm).to_have_css("outline-style", "none")
        confirm.tap()
    expect(page.locator("#upgrade-guide")).to_have_attribute("data-step", "bag")
    assert saved()["affinityNotices"] == []
    assert ("affinity:2" in saved()["guestJournals"][guest_id]["known"]) == (authored or article)
    page.reload()
    expect(notice).to_have_count(0)
    if article:
        page.locator('#tabs [data-tab="bag"]').tap()
        lesson = page.get_by_role("dialog", name="아이템 안내")
        lesson.get_by_role("button", name="넘기기 ›").tap()
        lesson.get_by_role("button", name="확인").tap()
        page.locator('#tabs [data-tab="guide"]').tap()
        page.get_by_role("button", name="손님", exact=True).tap()
        page.get_by_role("button", name="도도링 상세 도감 열기").tap()
        page.get_by_role("button", name="정보", exact=True).tap()
        expect(page.locator(".book-facts dt")).to_have_text(["모험가 등급", "고유 유물"])
        expect(page.locator(".book-facts dd")).to_have_text(["F", "잠김"])
        assert "affinity:2" in saved()["guestJournals"]["dodoring"]["known"]
    ctx.close()


def check_inn_focus(browser, public):
    ctx = browser.new_context(has_touch=True, locale="ko-KR", viewport={"width": 1000, "height": 750})
    page = ctx.new_page()
    open_fixture_storage(page, public + "dev/")
    page.evaluate("""k => localStorage.setItem(k, JSON.stringify({
        v:1, innkeeper:'솔잎', gold:0, inn:2,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2], heroes:{}, parties:[], openingCue:'', lastSeen:Date.now(), nextGuest:1e9,
        discovered:['dodoring','bami'], guestWorld:{guestbookGuide:'read',introduced:['dodoring','bami']},
        seen:{도도링:1,바미:1}, dodoringLetter:'read', newGuestNotice:'bami'
    }))""", DEV_KEY)
    page.goto(public + "dev/")
    inn = page.get_by_role("button", name="여관 정보와 업그레이드")
    dialog = page.get_by_role("dialog")
    dialog.get_by_role("button", name="확인").click()
    expect(inn).not_to_be_focused()

    for key in ("Enter", "Space"):
        inn.press(key)
        expect(dialog).to_have_count(0)
    for dismiss in ("click", "tap"):
        inn.click()
        page.keyboard.press("Escape")
        expect(dialog).to_be_visible()
        close = dialog.get_by_role("button", name="닫기", exact=True)
        if dismiss == "tap":
            close.tap()
        else:
            close.click()
        expect(inn).to_be_focused()
        expect(inn).to_have_css("outline-style", "none")
        expect(inn).to_have_css("filter", "none")
    ctx.close()


def check_return_and_backup(browser, public):
    dev = public + "dev/"
    start = datetime(2026, 12, 2, 10, tzinfo=timezone.utc)

    def open_at(ctx, when):
        ctx.add_init_script("Math.random = () => .75")  # Both stays must extend beyond the 65-minute backup.
        page = ctx.new_page()
        page.clock.install(time=when - timedelta(seconds=1))
        page.clock.pause_at(when)
        return page

    def check_progress(page, minutes):
        dialog = page.get_by_role("dialog", name="자리를 비운 동안")
        built = minutes >= 1
        visits = {"도도링": 2, "바미": 2, "푸루": 1} if built else {"도도링": 1, "바미": 1, "푸루": 1}
        if not built:
            expect(dialog).to_have_count(0)  # Both guests are still on their way back.
        else:
            # Offline time pauses at Haeba's first draw after the board is built.
            scene = page.get_by_role("region", name="해바와의 첫 만남")
            expect(dialog).to_have_count(0)
            expect(scene).to_be_visible()
            expect(page.get_by_role("dialog")).to_have_count(0)
            scene.get_by_role("button", name="장면 건너뛰기", exact=True).click()
            page.get_by_role("alertdialog").get_by_role("button", name="건너뛰기", exact=True).click()
            page.get_by_role("dialog", name="마을 게시판 건설 완료!").get_by_role("button", name="확인").click()
            notice = page.get_by_role("dialog")
            expect(notice.get_by_role("heading", name="해바", exact=True)).to_be_visible()
            notice.get_by_role("button", name="확인").click()
            visits["해바"] = 1
        page.locator("[data-tab=inn]").click()
        expect(page.locator(".room-count b")).to_have_text("2 / 2" if built else "0 / 2")
        stage = "built" if built else "building"
        expect(page.locator(".village-board")).to_have_attribute("data-stage", stage)
        progress = page.evaluate("k => JSON.parse(localStorage.getItem(k))", DEV_KEY)
        assert progress["seen"] == visits
        assert progress["gold"] == progress["stats"]["guests"] == 0
        if stage == "building":
            assert progress["t"] == minutes * 60000
            assert progress["boardBuildEnd"] - progress["t"] == (1 - minutes) * 60000
        else:
            assert progress["t"] == minutes * 60000 and progress["awayBacklog"]["ms"] == 0
            assert progress["guestJournals"]["haeba"]["trip"]["leftMs"] >= 0  # She leaves within the first minutes and may be back.
        page.reload()
        expect(page.locator(".room-count b")).to_have_text("2 / 2" if built else "0 / 2")
        expect(dialog).to_have_count(0)
        reloaded = page.evaluate("k => JSON.parse(localStorage.getItem(k))", DEV_KEY)
        # Loading orders discoveries by guestbook number, regardless of when each guest arrived.
        assert sorted(reloaded.pop("discovered")) == sorted(progress.pop("discovered"))
        assert reloaded.pop("saveSerial") > progress.pop("saveSerial")
        assert reloaded == progress

    source = browser.new_context()
    page = open_at(source, start)
    open_fixture_storage(page, public + "dev/")
    page.evaluate("""k => {
        const trip = {id:'observe-ants',name:'개미 관찰하기',durationMs:900000,leftMs:120000,xp:150,items:{}};
        localStorage.setItem(k, JSON.stringify({
            v:1, innkeeper:'솔잎', t:0, gold:0, heroes:{}, parties:[], inn:2,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2], openingCue:'', lastSeen:Date.now(),
            discovered:['dodoring','bami','puru'], guestWorld:{guestbookGuide:'read',introduced:['dodoring','bami','puru']},
            seen:{도도링:1,바미:1,푸루:1}, affinityNotices:[], dodoringLetter:'read',
            guestJournals:{dodoring:{trip},bami:{trip},
                puru:{trip:{...trip,id:'fill-road-holes',name:'길 구멍 메우기',durationMs:3600000,leftMs:3600000}}}
        }));
    }""", DEV_KEY)
    page.goto(dev)
    page.locator(".village-board").click()
    page.get_by_role("button", name="건설하기").click()
    page.clock.run_for(3500)  # Export between autosaves, after three simulation ticks.
    page.get_by_role("button", name="설정", exact=True).click()
    open_settings_page(page, "save")
    page.locator(".backup-codes summary").click()
    page.get_by_role("button", name="코드 만들기 · 복사").click()
    code = page.locator("#code").input_value()
    backup = json.loads(b64decode(code))
    assert backup["archiveEdition"] == "dev" and "v" not in backup  # 옛 공개판의 불러오기 차단
    exported = backup["save"]
    assert exported["t"] == 3000
    assert exported["lastSeen"] == int(start.timestamp() * 1000) + exported["t"]
    page.close()
    saved = source.storage_state()
    source.close()

    # Compare the same construction in progress and after its deadline on a second device.
    for minutes in (.5, 65):
        when = start + timedelta(minutes=minutes)
        original = browser.new_context(storage_state=saved)
        native = open_at(original, when)
        native.goto(dev)
        check_progress(native, minutes)
        original.close()

        target = browser.new_context()
        restored = open_at(target, when)
        restored.goto(dev)
        restored.get_by_role("button", name="튜토리얼 건너뛰기").click()
        restored.get_by_role("alertdialog").get_by_role("button", name="건너뛰기", exact=True).click()
        restored.get_by_role("textbox", name="주인장").fill("솔잎")
        restored.get_by_role("button", name="서명하기").click()
        restored.get_by_role("button", name="설정", exact=True).click()
        open_settings_page(restored, "save")
        restored.locator(".backup-codes summary").click()
        restored.locator("#import").fill(code)
        restored.get_by_role("button", name="코드로 불러오기").click()
        restored.locator("#record-yes").click()
        check_progress(restored, minutes)
        target.close()


def check_offline_build_notices(browser, public):
    minute = 60_000
    ids = ["dodoring", "bami", "puru"]
    guest = "도르"  # The first eligible draw at level three has priority, even when Haeba is eligible.
    for roll, board_finish in [(0, 1), (.5, .9)]:
        ctx = browser.new_context(locale="ko-KR")
        ctx.add_init_script(f"Math.random = () => {roll}")
        page = ctx.new_page()
        page.clock.install()
        open_fixture_storage(page, public + "dev/")
        saved = {
            "v": 1, "innkeeper": "솔잎", "inn": 2, "examGiftClaimed": True, "examGiftMaterialsClaimed": True, "welcomeLevels": [2], "gold": 0, "heroes": {}, "parties": [], "openingCue": "", "dodoringLetter": "read",
            "buildEnd": minute, "boardBuildEnd": board_finish*minute, "nextGuest": minute,
            "discovered": ids, "seen": {"도도링": 1, "바미": 1, "푸루": 1}, "guestWorld": {"guestbookGuide": "read", "introduced": ids},
        }
        page.evaluate("""([k,s]) => {s.lastSeen=Date.now()-15*60000;localStorage.setItem(k,JSON.stringify(s))}""",
                      [DEV_KEY, saved])
        page.goto(public + "dev/")
        dialog = page.get_by_role("dialog")
        scene = page.get_by_role("region", name=guest + "와의 첫 만남")
        titles = ["여관 3레벨 업그레이드 완료!", "마을 게시판 건설 완료!"]
        if board_finish < 1:
            titles.reverse()
        titles.append("웰컴 이벤트")
        expect(scene).to_be_visible()
        expect(dialog).to_have_count(0)
        page.reload()
        expect(scene).to_be_visible()
        expect(dialog).to_have_count(0)
        scene.get_by_role("button", name="장면 건너뛰기", exact=True).click()
        page.get_by_role("alertdialog").get_by_role("button", name="건너뛰기", exact=True).click()
        for title in titles:
            expect(dialog).to_have_accessible_name(title)
            expect(scene).to_be_hidden()
            page.locator("#layer .back").click(position={"x": 3, "y": 3})
            expect(dialog).to_have_accessible_name(title)
            page.reload()  # Unconfirmed completion and gift notices survive quitting.
            expect(dialog).to_have_accessible_name(title)
            expect(page.locator("#opening")).to_be_hidden()
            if title == "웰컴 이벤트":
                expect(dialog.locator(".welcome-gift")).to_have_text("코스튬 뽑기권 1장")
                expect(dialog.locator(".costume-icon")).to_have_attribute("src", re.compile(r"^img/shop/costume-orb\.webp"))
                assert page.evaluate("k=>JSON.parse(localStorage.getItem(k)).costume.tickets", DEV_KEY) == 1
            confirm = dialog.get_by_role("button", name="확인")
            expect(confirm).to_be_focused()
            confirm.click()
        expect(dialog.get_by_role("heading", name=guest, exact=True)).to_be_visible()
        dialog.get_by_role("button", name="확인").click()
        page.reload()
        expect(page.locator("[data-build-notice]")).to_have_count(0)
        history = page.evaluate("k => JSON.parse(localStorage.getItem(k))", DEV_KEY)
        assert history["buildNotices"] == [] and history["inn"] == 3 and history["boardBuilt"]
        assert history["costume"]["tickets"] == 1 and not history["shopWelcomePending"]
        assert history["seen"][guest] == 1
        ctx.close()


def check_battle_resume(browser, public, dev):
    """v1.9.1의 F 전투와 개발판의 E 전투를 기기 저장과 백업 양쪽에서 복원한다."""
    game = public + ("dev/" if dev else "")
    edition = "dev" if dev else "public"
    key = "test:codex:" + (DEV_KEY if dev else PUBLIC_KEY)
    site, foe, maximum = ("sort-loot", "뿔토끼", 580) if dev else ("pack-dirt-path", "말랑 슬라임", 280)
    for phase, old_hp, hp in [("player", maximum + 80, maximum), ("player", 117, 117), ("ready", 117, maximum)]:
        ctx = browser.new_context(locale="ko-KR", viewport={"width": 1280, "height": 800}, service_workers="block")
        page = ctx.new_page()
        page.goto(game + "version.json")
        now = page.evaluate("Date.now()")
        board = [None]*70
        board[8] = {"id": "bow", "level": 3}
        battle = dict(site=site, stage=1, phase=phase, cleared={"clean-forest-path": 5},
                      board=board, queue=[], pendingChests=[], mana=41, regenAt=now, turnSummons=6,
                      hp=17, shield=0, used=0, foe={"name": foe, "hp": old_hp},
                      skills=["rest"], offer="", doping=0, focus=0, reward=None)
        if dev:
            source = (ROOT / 'dev/index.html').read_text(encoding='utf-8')
            f_sites = source.split('const BATTLE_SITES=[', 1)[1].split('].map(', 1)[0]
            battle["cleared"] = {key: 5 for key in re.findall(r"^  \['([^']+)'", f_sites, re.M)}
            assert len(battle["cleared"]) == 18
        ids = ["dodoring", "bami", "haeba", "puru", "dor", "solpangu"]
        progress = dict(v=1, season=1, inn=8, innkeeper="솔잎", lastSeen=now, gold=1432, heroes={}, parties=[],
                        welcomeLevels=[2,3,5], openingCue="", dodoringLetter="read", nextGuest=10**12, boardBuilt=True,
                        examGiftClaimed=True, examGiftMaterialsClaimed=True, yardGuide="read", discovered=ids,
                        guestWorld=dict(introduced=ids, guestbookGuide="read", itemGuide="read", merchantGuide="read"),
                        christmasGift2026="seen", battleGuideDone=True, battle=battle, keeper=dict(lv=18, hp=17, exp=29, expScale=2))
        page.evaluate("""([k,p,e])=>{
            localStorage.setItem('test:codex:moonlight-inn-v1:'+e+':confirmed-release',e==='dev'?'999/999':'999');
            localStorage.setItem(k,JSON.stringify(p));
        }""", [key, progress, edition])
        page.goto(game + "?test=codex")
        expect(page).to_have_title(re.compile(r"^\[테스트 · Codex\]"))
        expect(page.locator("#test-profile")).to_have_text("테스트 · Codex")
        expect(page.locator("#test-profile")).to_have_css("background-color", "rgb(140, 41, 35)")
        expect(page.locator("#loading")).to_be_hidden(timeout=30000)

        def verify(gold):
            data = page.evaluate("k=>JSON.parse(localStorage.getItem(k))", key)
            assert (data["v"], data["season"], data["keeper"]["lv"], data["keeper"]["exp"], data["gold"]) == (1, 1, 18, 29, gold)
            assert data["battle"]["foe"] == {"name": foe, "hp": hp}, data["battle"]["foe"]
            for field in ("phase", "site", "stage", "cleared", "skills", "board", "hp", "mana", "turnSummons"):
                assert data["battle"][field] == battle[field], field

        page.get_by_role("button", name="설정", exact=True).click()
        open_settings_page(page, "save")
        page.locator(".backup-codes summary").click()
        page.get_by_role("button", name="코드 만들기 · 복사").click()
        verify(1432)
        data = json.loads(b64decode(page.locator("#code").input_value()))
        data["archiveVersion"] = "2.11" if dev else "1.9.1"
        data["save"]["battle"] = battle
        data["save"]["gold"] = 1433  # 백업으로 실제 교체됐음을 구별한다.
        page.locator("#import").fill(b64encode(json.dumps(data).encode()).decode())
        page.get_by_role("button", name="코드로 불러오기").click()
        page.locator("#record-yes").click(timeout=5000)
        expect(page.locator("#record-confirm")).to_be_hidden()
        verify(1433)
        ctx.close()


def check_adventure_start(browser, public, *, dev=True):
    """Do not charge for an unplayable round, or skip an interrupted first guide."""
    # The rolls pick the same games in both editions.
    for game, roll in (("cards", 0.45), ("sweep", 0.1)):
        ctx = browser.new_context(locale="ko-KR", has_touch=True, is_mobile=True, service_workers="block",
                                  viewport={"width": 1024, "height": 600})
        page = ctx.new_page()
        page.clock.install()
        page.clock.set_fixed_time(datetime(2026, 12, 31, 15, 0, tzinfo=timezone.utc))
        url = public + "dev/" if dev else public
        save_key = DEV_KEY if dev else PUBLIC_KEY
        open_fixture_storage(page, url)
        ids = ["dodoring", "bami", "haeba", "puru", "dor", "namuna", "jinuk"]
        progress = {"v": 1, "season": 1, "innkeeper": "솔잎", "inn": 3, "updateGift18": "seen", "examGiftClaimed": True, "examGiftMaterialsClaimed": True, "welcomeLevels": [2, 3], "gold": 500, "heroes": {}, "parties": [],
                    "openingCue": "", "dodoringLetter": "read", "boardBuilt": True, "nextGuest": 10**12,
                    "discovered": ids, "guestWorld": {"guestbookGuide": "read", "itemGuide": "read", "introduced": ids}}
        page.evaluate("([k,s])=>{s.lastSeen=Date.now();localStorage.setItem(k,JSON.stringify(s))}", [save_key, progress])
        page.goto(url)
        expect(page.locator("#loading")).to_be_hidden(timeout=30000)
        pending = []
        page.route("**/phaser.min.js*", lambda route: pending.append(route))

        def tap(action):
            page.locator(f'[data-act="{action}"]:visible').tap()

        def start():
            tap("adv-go")
            page.evaluate("""roll => {
                const random = Math.random;
                Math.random = () => roll;
                try {document.querySelector('[data-act=adv-play]').click()} finally {Math.random = random}
            }""", roll)

        def saved():
            return page.evaluate("k => JSON.parse(localStorage.getItem(k))", save_key)

        def refunded():
            expect(page.locator(".adv-go")).to_be_visible()
            s = saved()
            assert s["adventureRun"] is None and s["keeper"]["hp"] == hp and s["keeper"]["exp"] == 0

        hp = saved()["keeper"]["hp"]
        if not dev:
            # At midnight in Korea neither the old book grant nor the Christmas grant is active.
            assert not saved()["guestWorld"]["items"].get("recipe-book:일반")
            assert saved()["updateGift18"] == "seen" and not saved()["innTickets"]
            expect(page.locator("#update-gift-18, #christmas-gift-2026")).to_have_count(0)
        tap("village-board")
        tap("adventure")
        start()
        expect(page.locator(".adv-guide[data-guide]")).to_have_attribute("data-guide", game)
        page.locator(".adv-guide-page.on .adv-start").tap()
        tap("adv-quit")
        tap("adv-quit-no")
        expect(page.locator(".adv-guide-page.on .adv-guide-count")).to_have_text("2 / 3")
        assert not saved()["minigameGuides"].get(game)
        tap("adv-quit")
        tap("adv-quit-yes")
        refunded()
        start()
        for _ in range(3):
            page.locator(".adv-guide-page.on .adv-start").tap()
        assert pending and saved()["keeper"]["hp"] == hp - 3
        page.clock.fast_forward(16000)
        refunded()
        # A late engine response must not restart an abandoned scene or refund a second time.
        for request in pending:
            request.continue_()
        page.unroute("**/phaser.min.js*")
        page.wait_for_function("() => !!window.Phaser")
        expect(page.locator(".adv-field canvas")).to_have_count(0)
        start()
        expect(page.locator(".cd-control" if game == "cards" else ".sw-stage[data-objects]").first).to_be_attached(timeout=15000)
        tap("adv-quit")
        tap("adv-quit-yes")
        expect(page.locator("[data-act=adv-leave]")).to_be_visible()
        assert saved()["keeper"]["hp"] == hp - 3
        page.reload()
        expect(page.locator("#loading")).to_be_hidden(timeout=30000)
        assert saved()["keeper"]["hp"] == hp - 3
        ctx.close()


def check_overdue_welcome(browser, public, captures=None):
    """Catch up a returning level-six inn, including a reload halfway through the notices."""
    ctx = browser.new_context(locale="ko-KR", has_touch=True, viewport={"width": 1024, "height": 650},
                              service_workers="block", reduced_motion="reduce")
    page = ctx.new_page()
    url = public + "dev/"
    page.goto(url + "version.json")
    ids = ["dodoring", "bami", "haeba", "puru", "dor", "namuna", "jinuk", "bosong", "yeoul",
           "beoseo", "danhong", "chamusae", "soongi", "solpangu", "eunaeng"]
    progress = {
        "v": 1, "season": 1, "innkeeper": "솔잎", "inn": 6, "gold": 200, "heroes": {}, "parties": [],
        "openingCue": "", "dodoringLetter": "read", "boardBuilt": True, "nextGuest": 10**12, "discovered": ids,
        "costume": {"tickets": 4, "pieces": 7, "owned": ["costume-010"], "equipped": {"hand": "costume-010"}},
        "welcomeGiftPending": False, "restaurantBuilt": True,
        "guestWorld": {"guestbookGuide": "read", "merchantGuide": "read", "itemGuide": "read",
                       "introduced": ids, "items": {"recipe-book:일반": 2}},
    }
    page.evaluate("""([key,s])=>{
        localStorage.setItem('moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
        localStorage.setItem(key,JSON.stringify({...s,lastSeen:Date.now()}));
    }""", [DEV_KEY, progress])
    page.goto(url)
    welcome = page.get_by_role("dialog", name="웰컴 이벤트")
    item = welcome.locator(".welcome-gift")
    confirm = welcome.get_by_role("button", name="확인")

    def verify():
        expect(page.locator("#loading")).to_be_hidden(timeout=30000)
        history = page.evaluate("key=>JSON.parse(localStorage.getItem(key))", DEV_KEY)
        assert history["welcomeLevels"] == [2, 3, 5]
        assert history["costume"] == dict(progress["costume"], tickets=5)
        assert history["guestWorld"]["items"]["recipe-book:일반"] == 3
        return [history[field] for field in ("welcomeGiftPending", "shopWelcomePending", "recipeWelcomePending")]

    for level, label, pending in [(2, "애플북", [True, True, True]), (3, "코스튬 뽑기권 1장", [False, True, True]),
                                  (5, "일반 레시피북 1권", [False, False, True])]:
        expect(item).to_have_text(label)
        assert verify() == pending
        if level == 3:
            page.reload()
            assert verify() == pending
            expect(item).to_have_text(label)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        if captures:
            page.evaluate("document.fonts.ready")
            page.mouse.move(0, 0)
            page.wait_for_timeout(300)
            page.screenshot(path=captures / f"선물-{level}.png")
        confirm.tap()
    gift = page.get_by_role("dialog", name="운영자 선물")
    expect(gift).to_contain_text("시험 끝난 기념 운영자 기분 좋아서 주는 선물")
    expect(gift.locator(".exam-gift")).to_have_text("1,000골드")
    expect(gift.locator(".exam-materials span")).to_have_text(["나뭇가지 ×3", "돌 ×3", "밧줄 ×3"])
    page.mouse.click(20, 150)
    expect(gift).to_be_visible()
    page.reload()
    assert verify() == [False, False, False]
    expect(welcome).to_have_count(0)
    expect(gift).to_be_visible()
    assert page.evaluate("key=>JSON.parse(localStorage.getItem(key)).gold", DEV_KEY) == 200
    gift.get_by_role("button", name="받기", exact=True).tap()
    expect(gift).to_have_count(0)
    page.reload()
    assert verify() == [False, False, False]
    expect(gift).to_have_count(0)
    assert page.evaluate("key=>JSON.parse(localStorage.getItem(key)).gold", DEV_KEY) == 1200
    items = page.evaluate("key=>JSON.parse(localStorage.getItem(key)).guestWorld.items", DEV_KEY)
    assert [items[material] for material in ("twig", "pebble", "rope")] == [3, 3, 3]
    ctx.close()


def check_recipe_welcome(browser, public):
    ctx = browser.new_context(locale="ko-KR", has_touch=True, viewport={"width": 1000, "height": 750},
                              service_workers="block")
    ctx.route("https://**/*", lambda route: route.abort())
    page = ctx.new_page()
    key = "test:codex:" + DEV_KEY
    url = public + "dev/?test=codex"
    page.goto(public + "dev/version.json")
    page.evaluate("localStorage.setItem('test:codex:moonlight-inn-v1:dev:confirmed-release','999.0/999.0')")
    ids = ["dodoring", "bami", "puru", "haeba", "dor"]
    progress = {
        "v": 1, "innkeeper": "솔잎", "inn": 5, "examGiftClaimed": True, "examGiftMaterialsClaimed": True, "welcomeLevels": [2, 3], "gold": 0, "heroes": {}, "parties": [], "openingCue": "", "dodoringLetter": "read",
        "restaurantBuildEnd": 1000, "boardBuilt": True, "nextGuest": 10**12, "discovered": ids,
        "guestWorld": {"guestbookGuide": "read", "merchantGuide": "read", "itemGuide": "read", "introduced": ids,
                       # Leave only bone soup unlearned among the ten ordinary recipes.
                       "items": {"twig": 1}, "recipes": ["slime-pudding", "mushroom-pudding", "fried-bat-wings",
                           "steamed-potato", "carrot-sticks", "braised-radish", "mushroom-skewers",
                           "potato-mushroom-stir-fry", "radish-bone-soup"]},
    }
    page.evaluate("""([k,s])=>{s.lastSeen=Date.now()-2000;localStorage.setItem(k,JSON.stringify(s))}""", [key, progress])
    page.goto(url)
    expect(page).to_have_title(re.compile(r"^\[테스트 · Codex\] 모량여관 개발판"))
    expect(page.locator("#test-profile")).to_have_text("테스트 · Codex")
    expect(page.locator("#test-profile")).to_have_css("background-color", "rgb(140, 41, 35)")
    page.get_by_role("dialog", name="식당 1레벨 건설 완료!").get_by_role("button", name="확인").tap()
    welcome = page.get_by_role("dialog", name="웰컴 이벤트")
    expect(welcome.locator(".welcome-gift")).to_have_text("일반 레시피북 1권")
    expect(welcome.locator(".costume-tile img")).to_have_attribute("src", re.compile("wooden-cookbook"))
    page.reload()
    expect(welcome).to_be_visible()
    welcome.get_by_role("button", name="확인").tap()
    page.locator('#tabs [data-tab="bag"]').tap()
    page.locator('[data-group="bag"][data-id="recipe-book:일반"]').tap()
    page.locator('[data-act="read-recipe-book"]').tap()
    expect(page.locator("#bag-item-title")).to_have_text("뼈다귀 스프 레시피")
    page.reload()
    expect(page.locator("#loading")).to_be_hidden()
    expect(welcome).to_have_count(0)
    saved = page.evaluate("k=>JSON.parse(localStorage.getItem(k))", key)
    assert not saved["recipeWelcomePending"] and "recipe-book:일반" not in saved["guestWorld"]["items"]
    assert "bone-soup" in saved["guestWorld"]["recipes"]
    ctx.close()


def check_construction_during_dialogue(browser, public):
    ctx = browser.new_context(locale="ko-KR")
    page = ctx.new_page()
    now = datetime(2026, 12, 6, 9, tzinfo=timezone.utc)
    page.clock.install(time=now)
    page.clock.pause_at(now + timedelta(seconds=1))
    url = public + "dev/"
    open_fixture_storage(page, url)
    minute = 60_000
    saved = {
        "v": 1, "innkeeper": "솔잎", "gold": 0, "inn": 3, "examGiftClaimed": True, "examGiftMaterialsClaimed": True, "welcomeLevels": [2, 3], "openingCue": "", "puruCue": "surprised",
        "dodoringLetter": "read", "heroes": {}, "parties": [], "nextGuest": 1e9,
        "discovered": ["dodoring", "bami"], "guestWorld": {"introduced": ["dodoring", "bami"], "guestbookGuide": "read"},
        "boardBuildEnd": 29*minute, "hotSpringBuildEnd": 25*minute, "buildEnd": 30*minute,
    }
    page.evaluate("([key,s])=>localStorage.setItem(key,JSON.stringify({...s,lastSeen:Date.now()}))", [DEV_KEY, saved])
    page.goto(url)
    scene = page.get_by_role("region", name="푸루와의 첫 만남")
    expect(scene).to_be_visible()
    page.clock.fast_forward(10*minute)
    expect(page.locator(".hot-spring .build-sign small")).to_have_text("15분 남음")
    page.reload()
    expect(scene).to_be_visible()
    expect(page.locator(".hot-spring .build-sign small")).to_have_text("15분 남음")
    page.clock.fast_forward(20*minute)
    expect(scene).to_be_visible()
    expect(page.locator(".village-board")).to_have_attribute("data-stage", "built")
    expect(page.locator(".hot-spring")).to_have_attribute("data-stage", "built")
    page.clock.fast_forward(30*minute)
    expect(scene.get_by_text("아닛!", exact=True)).to_be_visible()
    assert page.get_by_role("dialog").count() == 0
    scene.get_by_role("button", name="장면 건너뛰기").click()
    page.get_by_role("alertdialog").get_by_role("button", name="건너뛰기", exact=True).click()
    merchant = page.get_by_role("region", name="강담과의 첫 만남")
    expect(merchant).to_be_visible()
    expect(page.get_by_role("dialog")).to_have_count(0)
    merchant.get_by_role("button", name="장면 건너뛰기").click()
    page.get_by_role("alertdialog").get_by_role("button", name="건너뛰기", exact=True).click()
    for title in ["마을 게시판 건설 완료!", "온천 1레벨 건설 완료!", "여관 4레벨 업그레이드 완료!"]:
        notice = page.get_by_role("dialog", name=title)
        expect(notice).to_be_visible()
        if title.startswith("여관"):
            expect(notice).to_contain_text("의뢰판 해금")
        notice.get_by_role("button", name="확인").click()
    progress = page.evaluate("key=>JSON.parse(localStorage.getItem(key))", DEV_KEY)
    assert [progress[key] for key in ("hotSpringLevel", "boardBuilt", "inn", "buildNotices")] == [1, True, 4, []]
    expect(page.get_by_role("heading", name="푸루", exact=True)).to_be_visible()
    page.get_by_role("dialog").get_by_role("button", name="확인").click()
    expect(page.get_by_role("dialog", name="방랑 상인 안내")).to_be_visible()
    ctx.close()


def check_overlapping_events(browser, public):
    # A returning save has two introductions, an affinity story, an evolution and unread notices.
    ctx = browser.new_context(locale="ko-KR", has_touch=True, viewport={"width": 1000, "height": 750})
    page = ctx.new_page()
    now = datetime(2026, 12, 12, 8, tzinfo=timezone.utc)
    page.clock.install(time=now)
    page.clock.pause_at(now + timedelta(seconds=1))
    url = public + "dev/"
    open_fixture_storage(page, url)
    page.evaluate("""key=>{
        const ids=['dodoring','bami','puru','dor'];
        localStorage.setItem(key, JSON.stringify({
            v:1,innkeeper:'솔잎',inn:5,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5],gold:100,heroes:{},parties:[],openingCue:'',dodoringLetter:'read',
            discovered:ids,seen:{도도링:31,바미:1,푸루:1,도르:1},guestWorld:{introduced:ids,guestbookGuide:'read'},
            hotSpringLevel:2,buildNotices:['spring:2'],newGuestNotice:'dor',
            guestJournals:{dodoring:{xp:3465}},dodoringEvolutionCue:'before',
            affinityNotices:[{guestId:'dodoring',hearts:2,afterVisit:30}],nextGuest:1e9,lastSeen:Date.now()
        }));
    }""", DEV_KEY)
    page.goto(url)
    dialog = page.get_by_role("dialog")
    for name in ["강담과의 첫 만남", "솔팡우와의 첫 만남", "도도링의 친밀도 이야기"]:
        scene = page.get_by_role("region", name=name)
        expect(scene).to_be_visible()
        expect(dialog).to_have_count(0)
        if name == "솔팡우와의 첫 만남":
            page.reload()
            expect(scene).to_be_visible()
            expect(dialog).to_have_count(0)
        scene.get_by_role("button", name="장면 건너뛰기").tap()
        page.get_by_role("alertdialog").get_by_role("button", name="건너뛰기", exact=True).tap()
    evolution = page.get_by_role("region", name="도도링 2성 진화")
    expect(evolution).to_be_visible()
    expect(dialog).to_have_count(0)
    # Both scenes use the same arrival. The promotion starts with the article.
    expect(evolution.locator(".opening-line")).to_have_text("주인님, 제 기사가 마을 신문 1면에 실렸어요!")
    for _ in range(3):
        evolution.locator(".opening-speech").tap()
    advance_until_visible(page, dialog)
    for title in ["진화했어요!", "온천 2레벨 업그레이드 완료!"]:
        expect(dialog).to_have_accessible_name(title)
        dialog.get_by_role("button", name="확인").tap()
    for guest in ["도르", "솔팡우"]:
        page.reload()
        expect(dialog.get_by_role("heading", name=guest, exact=True)).to_be_visible()
        dialog.get_by_role("button", name="확인").tap()
    expect(dialog).to_have_accessible_name("방랑 상인 안내")
    dialog.get_by_role("button", name="넘기기", exact=False).tap()
    dialog.get_by_role("button", name="확인").tap()
    expect(dialog).to_have_accessible_name("친밀도가 올랐어요!")
    dialog.get_by_role("button", name="확인").tap()
    page.reload()
    page.locator("#loading.done").wait_for(state="attached")
    expect(dialog).to_have_count(0)
    expect(page.locator("#opening")).to_be_hidden()
    saved = page.evaluate("k=>JSON.parse(localStorage.getItem(k))", DEV_KEY)
    assert saved["seen"]["솔팡우"] == 1
    assert saved["affinity"]["dodoring"] == saved["evolution"]["dodoring"] == 2
    assert not any(saved[k] for k in ("newGuestNotice", "guestNoticeQueue", "buildNotices", "affinityNotices"))
    ctx.close()


def check_live_return_gift(browser, public, *, capture=None):
    url = public + "dev/"
    ctx = browser.new_context(locale="ko-KR", has_touch=True, viewport={"width": 1000, "height": 750})
    ctx.route("https://fonts.googleapis.com/**", lambda route: route.abort())
    ctx.add_init_script("Math.random = () => 0.1")
    page = ctx.new_page()
    page.clock.install()
    open_fixture_storage(page, url)
    page.evaluate("""key => localStorage.setItem(key, JSON.stringify({
        v:1, innkeeper:'솔잎', inn:2, examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2], heroes:{}, parties:[], gold:185, lastSeen:Date.now(), openingCue:'',
        dodoringLetter:'read', nextGuest:15000, discovered:['dodoring','bami','puru'],
        seen:{도도링:1,바미:31,푸루:1}, affinity:{bami:2},
        guestWorld:{guestbookGuide:'read', introduced:['dodoring','bami','puru'],
            items:{twig:1}, bagUnlocked:true, itemGuide:'read'},
        guestJournals:{bami:{known:['affinity:2'], items:{twig:1}, trip:{
            id:'clean-forest-path', placeId:'clean-forest-path', name:'숲길 청소', rarity:'일반',
            durationMs:900000, leftMs:0, xp:150, items:{twig:1}, itemGrades:{twig:'일반'}}}}
    }))""", DEV_KEY)
    page.goto(url + "?t=10:00")
    page.locator("#loading.done").wait_for(state="attached")
    notice = page.get_by_role("dialog", name="선물을 받았어요!")
    expect(notice).to_have_count(0)
    page.locator('#top [data-act="settings"]').click()
    page.clock.fast_forward(16000)
    expect(notice).to_have_count(0)
    assert page.evaluate("key=>JSON.parse(localStorage.getItem(key)).guestWorld.items.twig", DEV_KEY) == 2
    page.locator('#layer button[data-act="close"]').click()
    advance_until_visible(page, notice)
    expect(notice.locator("figcaption")).to_have_text("바미")
    expect(notice.locator("blockquote")).to_have_text("“챙겨 두게. 제법 쓸 만할 걸세.”")
    expect(notice).not_to_contain_text("바미의 모험 선물")
    portrait = notice.locator("figure img")
    expect(portrait).to_have_attribute("src", re.compile(r"img/guests/bami/front\.webp\?h="))
    portrait.evaluate("im => im.decode()")
    assert portrait.bounding_box()["x"] + portrait.bounding_box()["width"] <= notice.locator("blockquote").bounding_box()["x"]
    expect(notice.locator(".milestone-scene")).to_have_text("나뭇가지 1개")
    expect(notice.locator(".book-reward-icon img")).to_have_attribute("src", re.compile(r"img/items/twig\.webp\?h="))
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    if capture:
        page.screenshot(path=capture)
    for width, height in [(1280, 800), (844, 390), (390, 844)]:
        page.set_viewport_size({"width": width, "height": height})
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    page.set_viewport_size({"width": 1000, "height": 750})
    notice.get_by_role("button", name="확인").click()
    page.clock.run_for(2000)
    expect(notice).to_have_count(0)
    ctx.close()


def check_return_settlements(browser, public):
    key = "test:codex:" + DEV_KEY
    minute = 60_000
    ids = ["dodoring", "bami", "puru"]
    for rate, gift in [(6, False), (0, False), (0, True), (6, True)]:
        ctx = browser.new_context(service_workers="block")
        ctx.route("https://**/*", lambda route: route.abort())
        ctx.add_init_script("Math.random = () => 0")
        page = ctx.new_page()
        page.clock.install()
        page.goto(public + "dev/version.json")
        saved = {
            "v": 1, "season": 1, "innkeeper": "솔잎", "inn": 2, "examGiftClaimed": True, "examGiftMaterialsClaimed": True, "welcomeLevels": [2], "gold": 50, "heroes": {}, "parties": [], "openingCue": "", "dodoringLetter": "read",
            "nextGuest": 10**9, "discovered": ids, "seen": {"도도링": 30, "바미": 2, "푸루": 1},
            "affinity": {"dodoring": 2}, "guestWorld": {"guestbookGuide": "read", "introduced": ids, "items": {"twig": 3}, "bagUnlocked": True, "itemGuide": "read"},
            "guests": [{"characterId": "bami", "total": 120*minute, "left": minute, "roomRate": rate}],
        }
        away = 8*60*minute
        build_during_stay = rate and not gift
        if build_during_stay:
            saved["boardBuildEnd"] = 5*minute
        if gift:
            away = 2*minute
            saved["nextGuest"] = 90_000
            saved["guestJournals"] = {"dodoring": {"known": ["affinity:2"], "items": {"twig": 1}, "trip": {
                "id": "observe-ants", "name": "개미 관찰하기", "durationMs": 15*minute, "leftMs": 0,
                "items": {"twig": 1}, "itemGrades": {"twig": "일반"},
            }}}
        page.evaluate("""([key,s,away]) => {
            localStorage.setItem('test:codex:moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
            s.lastSeen=Date.now()-away; localStorage.setItem(key,JSON.stringify(s));
        }""", [key, saved, away])
        page.goto(public + "dev/?test=codex")
        expect(page).to_have_title(re.compile(r"^\[테스트 · Codex\] 모량여관 개발판"))
        badge = page.locator("#test-profile")
        expect(badge).to_be_visible()
        expect(badge).to_have_text("테스트 · Codex")
        expect(badge).to_have_css("background-color", "rgb(140, 41, 35)")
        expect(page.locator("#loading")).to_be_hidden(timeout=30000)
        expect(page.locator("#r-gold")).to_have_text(str(50 + 12*rate))
        report = page.get_by_role("dialog", name="자리를 비운 동안")
        if build_during_stay:
            expect(report).to_have_count(0)
            completed = page.get_by_role("dialog", name="마을 게시판 건설 완료!")
            expect(completed).to_be_visible()
            page.reload()
            completed.get_by_role("button", name="확인").click()
        if rate or gift:
            elapsed = "2분" if gift else "8시간"
            meter = report.get_by_role("progressbar", name="운영 시간")
            expect(meter).to_have_attribute("aria-valuetext", elapsed + " / 8시간")
            expect(meter).to_have_attribute("aria-valuenow", "0.4" if gift else "100.0")
            expect(report.locator(".awrd-limit")).to_have_text("8시간까지 운영" if gift else "8시간 한도 도달")
            expect(report.locator("dt")).to_have_text(["방문한 손님", "숙박 이용", "서비스 이용"])
            expect(report.locator("dd")).to_have_text(["1명", "1건", "0건"])
            expect(report.locator(".awrd-gold")).to_have_text(["골드+72"] if rate else [])
            expect(report.locator("li")).to_have_text(["나뭇가지+1"] if gift else [])
            expect(report.get_by_role("button", name="닫기")).to_have_count(2)
            if rate and gift:
                # 머리줄의 ×와 아래 닫기 버튼은 항상 틀 안에 있고 보상과 겹치지 않는다.
                for width, height in [(1143, 759), (914, 607), (844, 390)]:
                    page.set_viewport_size({"width": width, "height": height})
                    expect(report.locator("li")).to_be_in_viewport(ratio=1)
                    assert report.evaluate("""el => {
                        const rect = q => el.querySelector(q).getBoundingClientRect();
                        const frame=el.getBoundingClientRect(), title=rect('#away-title');
                        const x=rect('.awrd-x'), ok=rect('.awrd-ok');
                        const hit = r => document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.dataset.act==='close';
                        return el.scrollWidth === el.clientWidth && el.scrollHeight === el.clientHeight
                            && frame.top>=0 && frame.bottom<=innerHeight
                            && title.top>frame.top && title.right<=x.left && x.right<frame.right
                            && x.top>frame.top && x.bottom<=rect('.awrd-time').top
                            && x.height>=44 && ok.height>=44 && hit(x) && hit(ok)
                            && rect('.awrd-gold').bottom<=rect('li').top
                            && rect('li').bottom<=ok.top && ok.bottom<=frame.bottom-12;
                    }"""), (width, height)
            report.locator(".awrd-x" if gift and not rate else ".awrd-ok").click()
        else:
            expect(report).to_have_count(0)
        expect(page.get_by_role("dialog", name="선물을 받았어요!")).to_have_count(0)
        # 정산을 마친 기록이 기기 사본에 쓰일 때까지 기다린다.
        page.wait_for_function("k => JSON.parse(localStorage.getItem(k))?.stats", arg=key)
        progress = page.evaluate("k => JSON.parse(localStorage.getItem(k))", key)
        assert progress["stats"]["guests"] == 1
        assert progress["guestWorld"]["items"]["twig"] == (4 if gift else 3)
        page.reload()
        expect(page.locator("#r-gold")).to_have_text(str(50 + 12*rate))
        expect(report).to_have_count(0)
        ctx.close()


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Server, directory=ROOT)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        public = f"http://127.0.0.1:{server.server_port}/moonlight-inn/"
        check_release_notice(browser, public, PUBLIC_KEY)
        check_release_notice(browser, public + "dev/", DEV_KEY)
        for locks in (True, False):
            check(browser, public, locks=locks)
        check_affinity_notice(browser, public)
        for authored in (False, True):
            check_affinity_return(browser, public, authored=authored)
        check_affinity_return(browser, public, article=True)
        check_inn_focus(browser, public)
        check_return_and_backup(browser, public)
        check_offline_build_notices(browser, public)
        check_recipe_welcome(browser, public)
        check_overdue_welcome(browser, public)
        for dev in (False, True):
            check_battle_resume(browser, public, dev)
        check_adventure_start(browser, public)
        check_adventure_start(browser, public, dev=False)
        check_construction_during_dialogue(browser, public)
        check_overlapping_events(browser, public)
        check_live_return_gift(browser, public)
        check_return_settlements(browser, public)
        browser.close()
        server.shutdown()
    print("두 창 저장·개발판/공개판 기록 분리·확인창 클릭·터치·친밀도 알림·복귀 정산·백업 경과 시간 검사 통과")
