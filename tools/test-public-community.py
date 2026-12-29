"""Two isolated game clients. Intercept every request, including WebSockets, before visiting the Pages URL."""
import json
import mimetypes
import shutil
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://coconutsmd.github.io/moonlight-inn/"
BASE = "https://lodmotaofgilftewczta.supabase.co/"
RPC = "/rest/v1/rpc/moryang_community"
KEY = "moonlight-inn-v1"


class Room:
    def __init__(self):
        self.rows, self.peers, self.calls, self.names = [], {}, [], {}
        self.revision = self.joins = 0
        self.seen = set()
        self.unauthorized = self.drop = self.slow = False
        self.errors = []

    def signal(self):
        self.revision += 1
        for peer in list(self.peers.values()):
            peer.send(json.dumps(dict(event="postgres_changes", topic="realtime:moryang-public-inn", payload={})))

    def remove(self):
        self.rows.pop()
        self.signal()

    def exchange(self, user, args):
        if "p_text" in args:
            assert set(args) == {"p_expected", "p_text", "p_nonce"}
            if self.names.get(user) != args["p_expected"]:
                return {"status": "renamed"}
            if self.slow:
                return {"status": "slow"}
            if args["p_nonce"] not in self.seen:
                self.seen.add(args["p_nonce"])
                self.rows.append(dict(id=len(self.seen), innkeeper=self.names[user], body=args["p_text"]))
                self.signal()
        data = dict(status="ok", revision=self.revision)
        if args.get("p_seen") != self.revision:
            data["messages"] = self.rows[-60:]
        return data

    def serve(self, route, user):
        req = route.request
        path = urlsplit(req.url).path
        if req.url.startswith(SITE):
            file = ROOT / path.removeprefix("/moonlight-inn/")
            if file.is_dir():
                file /= "index.html"
            if file.is_file() and file.resolve().is_relative_to(ROOT):
                return route.fulfill(path=file, content_type=mimetypes.guess_type(file)[0] or "application/octet-stream")
            return route.fulfill(status=404)
        if not req.url.startswith(BASE):
            return route.abort()
        self.calls.append((user, path))
        if path.startswith("/auth/v1/"):
            return route.fulfill(json={"user": {"id": user}, "access_token": user + "-access",
                                       "refresh_token": user + "-refresh", "expires_in": 3600})
        if path == "/rest/v1/moryang_dev_saves":
            save = req.post_data_json["save_data"]
            assert "moonChat" not in save and "p_nonce" not in save and "p_text" not in save
            self.names[user] = save["innkeeper"]
            return route.fulfill(status=201, body="")
        if path != RPC:
            return route.fulfill(json=[])
        assert req.headers["authorization"] == "Bearer " + user + "-access"
        if self.unauthorized:
            self.unauthorized = False
            return route.fulfill(status=401, body="")
        data = self.exchange(user, req.post_data_json)
        if self.drop and "p_text" in req.post_data_json:
            self.drop = False
            return route.abort("failed")
        return route.fulfill(json=data)

    def socket(self, peer, user):
        def receive(raw):
            frame = json.loads(raw)
            if frame["event"] == "phx_join":
                assert frame["payload"]["access_token"] == user + "-access"
                assert frame["payload"]["config"]["postgres_changes"] == [
                    {"event": "UPDATE", "schema": "public", "table": "moryang_chat_signal"}]
                assert frame["topic"] == "realtime:moryang-public-inn"
                self.peers[user] = peer
                self.joins += 1
            peer.send(json.dumps(dict(topic=frame["topic"], ref=frame["ref"], event="phx_reply",
                                      payload=dict(status="ok", response={"postgres_changes": [{"id": 1}]}))))
        peer.on_message(receive)

    def open(self, browser, user, nick, touch=False):
        size = dict(width=1000 if touch else 1366, height=750 if touch else 820)
        ctx = browser.new_context(service_workers="block", viewport=size, screen=size, has_touch=touch,
                                  is_mobile=touch, locale="ko-KR", timezone_id="Asia/Seoul")
        ctx.route("**/*", lambda route: self.serve(route, user))
        ctx.route_web_socket("**/*", lambda sock: self.socket(sock, user))
        page = ctx.new_page()
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        page.set_default_timeout(15000)
        page.clock.set_fixed_time(datetime(2026, 12, 29, 8, 25, tzinfo=timezone.utc))
        page.goto(SITE + "version.json")
        page.evaluate("""([key,nick])=>{
            const ids=['dodoring','bami','haeba','puru','dor','solpangu','bosong'];
            localStorage.setItem(key+':public:confirmed-release','999.0');
            localStorage.setItem(key, JSON.stringify({v:1,season:1,innkeeper:nick,inn:8,gold:32450,boardBuilt:true,battleGuideDone:true,
              examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5],innTickets:12,
              christmasGift2026:'seen',updateGift18:'seen',updateGift18Books:'seen',yardGuide:'read',
              hotSpringLevel:3,saunaLevel:3,restaurantBuilt:true,restaurantLevel:2,farmLevel:1,
              keeper:{lv:42,exp:1420,expScale:2},discovered:ids,heroes:{},parties:[],
              guests:ids.map((characterId,i)=>({id:i+1,characterId,total:7200000,left:7097000-i*700000,seed:i})),
              openingCue:'',dodoringLetter:'read',nextGuest:1e12,lastSeen:Date.now(),
              guestWorld:{introduced:ids,guestbookGuide:'read',bagUnlocked:true,itemGuide:'read',merchantGuide:'read',preferenceGuide:'read'}
            }))
        }""", [KEY, nick])
        page.goto(SITE)
        expect(page.locator("#loading")).to_be_hidden(timeout=90000)
        expect(page.locator("#moonChat")).to_be_visible()
        page.evaluate("document.fonts.ready")
        return page


def check(browser, room, output=None):
    a = room.open(browser, "pc", "솔잎")
    b = room.open(browser, "pad", "유자차", True)
    print("Two clients loaded", room.joins, room.errors)
    assert room.joins == 2 and not room.errors
    assert a.locator("#moonLog div").count() == 0
    for page in (a,b):
        bar = page.locator("#moonChat")
        rect = bar.bounding_box()
        assert rect["width"] == 384 and rect["height"] == 36
        assert rect["x"] + 384 < page.locator('[data-act="attendance"]').bounding_box()["x"]
        if page is b:
            page.locator("#moonToggle").tap()
        else:
            page.locator("#moonToggle").click()
        page.wait_for_timeout(300)
        assert all(bar.bounding_box()[k] == rect[k] for k in ("x","y","width"))
        expect(page.locator("#moonCaption")).to_have_text("자영업 커뮤니티")
    def post(page, msg):
        field = page.locator("#moonInput")
        field.fill(msg)
        if page is b:
            page.locator("#moonSend").tap()
        else:
            field.press("Enter")
        expect(field).to_have_value("")
    post(a,"다들 여관 몇 레벨이세요?")
    expect(b.locator("#moonText")).to_have_text("다들 여관 몇 레벨이세요?", timeout=2500)
    expect(b.locator("#moonName")).to_have_text("솔잎")
    post(b,"오늘 드디어 8레벨 됐어요!")
    expect(a.locator("#moonName")).to_have_text("유자차", timeout=2500)
    a.keyboard.press("Escape")
    expect(a.locator("#moonBody")).to_be_hidden()
    assert a.locator("#moonChat").evaluate("e=>!e.classList.contains('open')")
    if output:
        a.wait_for_timeout(300)
        a.screenshot(path=output / "closed.png")
    a.locator("#moonToggle").click()
    a.wait_for_timeout(300)
    if output:
        a.mouse.move(300,400)
        a.screenshot(path=output / "open.png")
        b.screenshot(path=output / "touch.png")
    print("Bidirectional transmission, tap, Enter and collapsed preview OK")
    room.remove()
    for page in (a,b):
        expect(page.locator("#moonLog div")).to_have_count(1, timeout=2500)
        expect(page.locator("#moonName")).to_have_text("솔잎")
    room.unauthorized = True
    a.locator("#moonToggle").click()
    a.locator("#moonToggle").click()
    a.wait_for_timeout(700)
    assert ("pc","/auth/v1/token") in room.calls
    b.touchscreen.tap(385,205)
    expect(b.locator("#moonBody")).to_be_hidden()
    before = room.joins
    room.peers.pop("pad").close(code=1001, reason="test")
    b.wait_for_timeout(3200)
    assert room.joins > before
    print("Moderation deletion, token refresh and reconnect OK")
    field = a.locator("#moonInput")
    field.fill("한글")
    assert field.evaluate("e=>e.dispatchEvent(new Event('selectstart',{bubbles:true,cancelable:true}))")
    field.dispatch_event("compositionstart")
    a.locator("#moonWrite").evaluate("form=>form.requestSubmit()")
    field.dispatch_event("compositionend")
    expect(field).to_have_value("한글")
    field.fill("   ")
    a.locator("#moonInput").press("Enter")
    assert len(room.rows)==1
    room.slow=True
    a.locator("#moonInput").fill("메시지 보존")
    a.locator("#moonInput").press("Enter")
    expect(a.locator("#toast")).to_contain_text("2초")
    expect(a.locator("#moonInput")).to_have_value("메시지 보존")
    room.slow=False
    room.drop=True
    msg='<b>글자 그대로</b> & "따옴표"'
    a.locator("#moonInput").fill(msg)
    a.locator("#moonInput").press("Enter")
    expect(a.locator("#toast")).to_contain_text("연결")
    expect(a.locator("#moonInput")).to_have_value(msg)
    post(a,msg)
    expect(b.locator("#moonText")).to_have_text(msg, timeout=2500)
    assert len(room.rows)==2 and b.locator("#moonText *").count()==0
    b.reload()
    expect(b.locator("#moonText")).to_have_text(msg,timeout=45000)
    assert b.locator("#moonLog span b").count()==0
    print("Blank input, offline retry, duplicate prevention, plain text and reload OK")
    for i in range(68):
        room.rows.append(dict(id=1000+i,innkeeper="마을손님",body=str(i)))
    room.signal()
    expect(a.locator("#moonLog div")).to_have_count(60)
    a.locator("#moonLog").evaluate("e=>e.scrollTop=250")
    room.rows.append(dict(id=1100,innkeeper="마을손님",body="가"*100))
    room.signal()
    expect(a.locator("#moonText")).to_have_text("가"*100)
    assert 210<a.locator("#moonLog").evaluate("e=>e.scrollTop")<260
    assert a.locator("#moonText").evaluate("e=>e.scrollWidth>e.clientWidth")
    assert a.locator("#moonLog").evaluate("e=>e.scrollWidth===e.clientWidth")
    for width,height in [(1280,800),(1000,750),(844,390),(390,844)]:
        a.set_viewport_size(dict(width=width,height=height))
        a.wait_for_timeout(200)
        assert a.evaluate("document.documentElement.scrollWidth<=innerWidth")
        if width>height:
            assert a.locator("#moonChat").bounding_box()["y"]+a.locator("#moonChat").bounding_box()["height"]<height
    # An unavailable WebSocket must not prevent reading or sending.
    a.add_init_script("window.WebSocket = undefined")
    a.set_viewport_size(dict(width=1280,height=800))
    a.reload()
    expect(a.locator("#moonChat")).to_be_visible(timeout=45000)
    a.locator("#moonToggle").click()
    expect(a.locator("#moonText")).to_have_text("가"*100)
    a.wait_for_timeout(360)
    room.rows.append(dict(id=1200,innkeeper="마을손님",body="서버 재확인"))
    room.revision += 1
    expect(a.locator("#moonText")).to_have_text("서버 재확인",timeout=6500)
    post(a, "다시 연결")
    expect(b.locator("#moonText")).to_have_text("다시 연결", timeout=3000)
    assert not room.errors, room.errors
    a.context.close()
    b.context.close()
    print("60 rows, IME, long lines, scroll anchor, layout and fallback OK")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        check(browser, Room())
        browser.close()
