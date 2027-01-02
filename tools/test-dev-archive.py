"""Run the game at its Pages URL with local files and a simulated Supabase service."""
from base64 import b64decode
import json
import mimetypes
import re
from pathlib import Path
import shutil
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from ui_fixtures import open_settings_page

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://coconutsmd.github.io/moonlight-inn/"
SUPABASE = "https://lodmotaofgilftewczta.supabase.co/"
SAVE = "dev:moonlight-inn-v1"
PUBLIC_SAVE = "moonlight-inn-v1"
AUTH = PUBLIC_SAVE + ":supabase-session"


def check(browser):
    # Keep all network traffic under the test's route handler on both engines.
    context = browser.new_context(service_workers="block")
    calls, uploads = [], []
    available = False

    def local_socket(socket):
        def reply(raw):
            frame = json.loads(raw)
            assert frame["event"] in ("phx_join", "heartbeat")
            calls.append(frame["event"])
            socket.send(json.dumps({"event": "phx_reply", "topic": frame["topic"], "ref": frame["ref"],
                                    "payload": {"status": "ok", "response": {"postgres_changes": [{"id": 1}]}}}))
        socket.on_message(reply)

    def serve(route):
        url = route.request.url
        if url.startswith(SITE):
            name = urlsplit(url).path.removeprefix("/moonlight-inn/")
            file = ROOT / name
            if file.is_dir():
                file = file / "index.html"
            if file.is_file():
                route.fulfill(path=file, content_type=mimetypes.guess_type(file)[0] or "application/octet-stream")
            else:
                route.fulfill(status=404)
        elif url.startswith(SUPABASE):
            path = urlsplit(url).path
            calls.append(path)
            if not available:
                route.abort("internetdisconnected")
            elif path.startswith("/auth/v1/"):
                user = "tablet" if "iPad" in route.request.headers["user-agent"] else "public-device"
                token = "new-access" if path.endswith("/token") else "first-access"
                route.fulfill(json={"user": {"id": user}, "access_token": token,
                                    "refresh_token": "device-refresh", "expires_in": 3600})
            elif path == "/rest/v1/moryang_dev_saves":
                uploads.append((route.request.headers["authorization"], route.request.post_data_json))
                route.fulfill(status=201, body="")
            elif path == "/rest/v1/rpc/moryang_community":
                route.fulfill(json={"status": "ok", "revision": 0, "messages": []})
            elif path == "/rest/v1/rpc/moryang_rankings":
                route.fulfill(json=[])
            elif path == "/rest/v1/rpc/moryang_minigame_rankings":
                assert route.request.headers["authorization"].startswith("Bearer ")
                query = route.request.post_data_json
                assert set(query) == {"game_id"}
                rows = [{"position": 1, "innkeeper": "구름", "best_cs": 1250,
                         "is_me": False, "tied": False, "outfit": {}}]
                assert urlsplit(url).query
                if "position=eq.1&limit=1" in url:
                    assert "is_me" not in url
                    assert query == {"game_id": "cards"}
                else:
                    assert "or=(position.eq.1,is_me.eq.true)" in url
                    assert query == {"game_id": "cards"}
                    # Only acknowledge the tie once this victory has been uploaded.
                    cs = uploads[-1][1]["save_data"].get("challengeRecords", {}).get("cards", {}).get("bestCs")
                    if cs and cs < 1250:
                        rows[0].update(best_cs=cs, tied=True)
                        rows.append({"position": 1, "innkeeper": "솔잎", "best_cs": cs, "is_me": True, "tied": True})
                    else:
                        rows.append({"position": 2, "innkeeper": "솔잎", "best_cs": 1372, "is_me": True, "tied": False})
                route.fulfill(json=rows if query == {"game_id": "cards"} else [])
            else:
                raise AssertionError(path)
        else:
            route.abort()

    context.route("**/*", serve)
    context.route_web_socket("**/*", local_socket)
    page = context.new_page()
    # Even an existing developer session must stay local through sign-in and pagehide.
    page.goto(SITE + "dev/version.json")
    page.evaluate("""k=>localStorage.setItem(k+':supabase-session',JSON.stringify({
        userId:'old-dev',access_token:'old-access',refresh_token:'old-refresh',expires_at:1
    }))""", SAVE)
    page.goto(SITE + "dev/")
    page.get_by_role("button", name="튜토리얼 건너뛰기").click()
    page.get_by_role("alertdialog").get_by_role("button", name="건너뛰기", exact=True).click()
    page.get_by_role("textbox", name="주인장").fill("솔잎")
    page.get_by_role("button", name="서명하기").click()
    page.goto(SITE + "dev/index.html")
    page.locator("#loading").wait_for(state="hidden")
    page.goto(SITE + "version.json")
    local = json.loads(page.evaluate("key=>localStorage.getItem(key)", SAVE))
    assert local["innkeeper"] == "솔잎" and not calls
    assert page.evaluate("k=>localStorage.getItem(k+':archive-clock')", SAVE) is None

    # Public play still works offline, retries, then renews the same account.
    with page.expect_event("requestfailed", predicate=lambda req: req.url.startswith(SUPABASE), timeout=45000):
        page.goto(SITE)
    assert page.evaluate("key=>JSON.parse(localStorage.getItem(key)).innkeeper", PUBLIC_SAVE) == ""
    assert calls and not uploads
    available = True
    with page.expect_response(lambda r: r.url.startswith(SUPABASE + "rest/v1/moryang_dev_saves")):
        page.reload()
    token, first = uploads[-1]
    assert token == "Bearer first-access" and first["save_data"]["innkeeper"] == ""
    assert first["user_id"] == "public-device" and first["device"] == "computer"
    assert first["save_data"]["archiveEdition"] == "public"
    assert first["save_data"]["archiveVersion"] == page.locator("#app-version").text_content()[1:]
    assert "playEvents" not in first["save_data"]
    assert "first-access" not in json.dumps(first)
    assert re.fullmatch(r"[0-9a-f]{32}", first["save_data"]["playerId"])
    # Reopen an existing, expired anonymous session. Preserve both its user and save ordering.
    page.goto(SITE + "manifest.webmanifest")
    page.evaluate("""key=>{
      const session=JSON.parse(localStorage.getItem(key));session.expires_at=1;
      localStorage.setItem(key,JSON.stringify(session));
    }""", AUTH)
    signup_count = calls.count("/auth/v1/signup")
    with page.expect_response(lambda r: r.url.startswith(SUPABASE + "rest/v1/moryang_dev_saves")):
        page.goto(SITE + "index.html")
    token, refreshed = uploads[-1]
    assert calls.count("/auth/v1/signup") == signup_count and "/auth/v1/token" in calls
    assert token == "Bearer new-access" and refreshed["user_id"] == first["user_id"]
    assert refreshed["save_data"]["playerId"] == first["save_data"]["playerId"]
    assert refreshed["revision"] > first["revision"] and refreshed["play_seconds"] >= first["play_seconds"]

    context.close()

    # Exercise the same origin with all requests intercepted, including pagehide saves.
    context = browser.new_context(service_workers="block", locale="ko-KR")
    context.route("**/*", serve)
    context.route_web_socket("**/*", local_socket)
    calls.clear()
    page = context.new_page()
    page.set_default_timeout(30000)
    for query in ("test=", "test=1", "test=codex&test=claude"):
        page.goto(SITE + "?" + query)
        expect(page.locator("#loading")).to_contain_text("테스트 주소를 확인")
        assert page.evaluate("localStorage.length") == 0

    fixture = """([key,gold])=>localStorage.setItem(key,JSON.stringify({
      v:1,season:1,innkeeper:'테스트',inn:2,examGiftClaimed:true,examGiftMaterialsClaimed:true,
      welcomeLevels:[2],gold,heroes:{},parties:[],nextGuest:1e9,openingCue:'',dodoringLetter:'read',
      discovered:['dodoring','bami'],lastSeen:Date.now(),guestWorld:{guestbookGuide:'read',introduced:['dodoring','bami']}
    }))"""
    page.evaluate(fixture, [PUBLIC_SAVE, 777])
    page.evaluate(fixture, [SAVE, 888])
    backups = {}
    profiles = [(path, who, label) for path in ("", "dev/")
                for who, label in (("owner", "운영자"), ("codex", "Codex"), ("claude", "Claude"))]
    for gold, (path, who, label) in enumerate(profiles, 101):
        key = f"test:{who}:" + (SAVE if path else PUBLIC_SAVE)
        page.evaluate(fixture, [key, gold])
        page.goto(SITE + path + "?test=" + who)
        expect(page.locator("#test-profile")).to_have_text("테스트 · " + label)
        expect(page.locator("#r-gold")).to_have_text(str(gold))
        page.locator('#layer:has(#release-notice-copy) button[data-act="close"]').click()
        if path == "dev/":
            page.get_by_role("button", name="랭킹", exact=True).click()
            steps = page.locator(".rank-step")
            expect(steps).to_have_count(3)
            for i, place in enumerate([2, 1, 2]):
                expect(steps.nth(i)).to_have_attribute("alt", "1위" if place == 1 else "공동 2위")
                assert f"podium-rank{place}.webp" in steps.nth(i).get_attribute("src")
            page.wait_for_function("""() => [...document.querySelectorAll('.rank-step')]
              .every(img => img.naturalWidth === 768 && img.naturalHeight === 576)""")
            expect(page.locator(".rank-row strong").nth(3)).to_have_text("4위")
            expect(page.locator(".rank-columns span")).to_have_text(
                ["순위", "주인장", "플레이어 레벨", "여관 레벨"]
            )
            page.wait_for_function("""() => Array.from(document.querySelectorAll('.rank-look img'))
              .filter(i => i.naturalWidth && i.src.startsWith('data:')).length === 3""")
            expect(page.locator(".ranking-panel select,.rank-personal,.rank-score")).to_have_count(0)
            page.locator(".rank-header .inn-close").click()
        page.locator('[data-act="settings"]').click()
        open_settings_page(page, "save")
        page.locator(".backup-codes summary").click()
        page.locator('[data-act="export"]').click()
        code = page.locator("#code").input_value()
        edition = "dev" if path else "public"
        assert json.loads(b64decode(code))["archiveEdition"] == f"test:{who}:{edition}"
        for previous in backups.values():
            page.locator("#import").fill(previous)
            page.locator('[data-act="import"]').click()
            expect(page.locator("#record-confirm")).not_to_be_visible()
        backups[key] = code
        page.locator("#import").fill(code)
        page.locator('[data-act="import"]').click()
        expect(page.locator("#record-confirm")).to_be_visible()
        page.goto(SITE + "version.json")
        page.evaluate("key=>localStorage.removeItem(key)", key)

    # With mirrors removed each profile must recover only its own IndexedDB record.
    for gold, (path, who, _) in enumerate(profiles, 101):
        page.goto(SITE + path + "?test=" + who)
        expect(page.locator("#r-gold")).to_have_text(str(gold))
    page.goto(SITE + "version.json")
    assert page.evaluate("Object.keys(localStorage).every(k=>!k.includes(':play-events:'))")
    assert not calls, calls
    assert page.evaluate("Object.keys(localStorage).every(k=>!k.endsWith(':supabase-session'))")
    assert page.evaluate("keys=>keys.map(k=>JSON.parse(localStorage.getItem(k)).gold)", [PUBLIC_SAVE, SAVE]) == [777, 888]
    with page.expect_response(lambda r: r.url.startswith(SUPABASE + "rest/v1/moryang_dev_saves")):
        page.goto(SITE)
    expect(page.locator("#test-profile")).to_be_hidden()
    expect(page.locator("#r-gold")).to_have_text("777")
    page.locator('#layer:has(#release-notice-copy) button[data-act="close"]').click()
    page.get_by_role("button", name="랭킹", exact=True).click()
    expect(page.locator(".rank-note")).to_have_text("아직 등록된 주인장이 없어요.")
    expect(page.locator(".ranking-panel select,.rank-personal,.rank-score")).to_have_count(0)
    assert "/rest/v1/rpc/moryang_minigame_rankings" not in calls
    page.locator(".rank-header .inn-close").click()
    page.locator('[data-act="settings"]').click()
    open_settings_page(page, "save")
    page.locator(".backup-codes summary").click()
    page.locator("#import").fill(next(iter(backups.values())))
    page.locator('[data-act="import"]').click()
    expect(page.locator("#record-confirm")).not_to_be_visible()
    # Two independent browsers with the same name. Only restoring a backup shares the key.
    page.locator('[data-act="export"]').click()
    code = page.locator("#code").input_value()
    backup = json.loads(b64decode(code))
    key = backup["save"]["playerId"]
    assert key == uploads[-1][1]["save_data"]["playerId"]
    assert all(word not in json.dumps(backup) for word in ("first-access", "device-refresh", "public-device", "playEvents"))
    context.close()

    tablet = browser.new_context(service_workers="block", locale="ko-KR", user_agent="Mozilla/5.0 (iPad)")
    tablet.route("**/*", serve)
    tablet.route_web_socket("**/*", local_socket)
    page = tablet.new_page()
    page.goto(SITE + "version.json")
    page.evaluate(fixture, [PUBLIC_SAVE, 333])
    with page.expect_response(lambda r: r.url.startswith(SUPABASE + "rest/v1/moryang_dev_saves")):
        page.goto(SITE)
    before = uploads[-1][1]
    assert any(e["kind"]=="session" and e["reason"]=="open" for e in before["save_data"]["playEvents"])
    assert before["user_id"] == "tablet" and before["device"] == "iPad"
    assert before["save_data"]["innkeeper"] == backup["save"]["innkeeper"]
    assert before["save_data"]["playerId"] != key
    page.locator('#layer:has(#release-notice-copy) button[data-act="close"]').click()
    page.locator('[data-act="settings"]').click()
    open_settings_page(page, "save")
    page.locator(".backup-codes summary").click()
    page.locator("#import").fill(code)
    page.locator('[data-act="import"]').click()
    with page.expect_response(lambda r: r.url.startswith(SUPABASE + "rest/v1/moryang_dev_saves") and
                              r.request.post_data_json["save_data"].get("playerId") == key):
        page.locator("#record-yes").click()
    restored = uploads[-1][1]
    assert restored["user_id"] == "tablet" and restored["revision"] > before["revision"]
    assert restored["save_data"]["gold"] == 777
    page.reload()
    expect(page.locator("#r-gold")).to_have_text("777")
    assert page.evaluate("k=>JSON.parse(localStorage.getItem(k)).playerId", PUBLIC_SAVE) == key
    tablet.close()

    # A restored backup can be slower than the best kept separately on the server.
    context = browser.new_context(service_workers="block", locale="ko-KR")
    context.route("**/*", serve)
    context.route_web_socket("**/*", local_socket)
    page = context.new_page()
    page.goto(SITE + "version.json")
    page.evaluate(fixture, [PUBLIC_SAVE, 777])
    page.evaluate("""key=>{
      const save=JSON.parse(localStorage.getItem(key));
      Object.assign(save,{innkeeper:"솔잎",inn:3,boardBuilt:true,welcomeLevels:[2,3],
        christmasGift2026:"seen",updateGift18:"seen",updateGift18Books:"seen",minigameGuides:{cards:true},
        keeper:{lv:21,hp:40,expScale:2},challengeRecords:{cards:{bestCs:1590,lastCs:1590}}});
      save.guestWorld.bagUnlocked=true;
      localStorage.setItem(key,JSON.stringify(save));
      localStorage.setItem(key+":public:confirmed-release","999.0");
    }""", PUBLIC_SAVE)
    page.goto(SITE)
    expect(page.locator("#loading")).to_be_hidden(timeout=30000)
    page.locator(".village-board").click()
    page.locator('[data-act="adventure"]').click()
    # A faster ordinary clear must neither sync the restored PB nor replace it.
    page.locator(".adv-go").click()
    page.evaluate("""()=>{
      const random=Math.random;
      let rolls=2;
      Math.random=()=>rolls-- > 0 ? .4 : random();
      try { document.querySelector('[data-act=adv-play]').click(); } finally { Math.random=random; }
    }""")
    expect(page.locator(".adv-leader bdi")).to_have_text("구름")
    expect(page.locator(".adv-leader b")).to_have_text("12.50초")
    expect(page.locator(".adv-best")).to_have_count(0)
    cards = page.locator(".cd-control")
    expect(cards.first).to_have_attribute("aria-label", re.compile(", "))
    names = cards.evaluate_all("bs=>bs.map(b=>b.getAttribute('aria-label').split(', ')[1])")
    expect(cards.first).to_have_attribute("aria-disabled", "false")
    cards.evaluate_all("""(buttons,names)=>{
        for(const name of [...new Set(names)].slice(0,3)){
            buttons[names.indexOf(name)].click();
            buttons[names.lastIndexOf(name)].click();
        }
    }""", names)
    expect(page.locator(".adv-result-ok")).to_have_text("모험 성공!")
    expect(page.locator(".adv-record,.adv-crown,.adv-pb-cup")).to_have_count(0)
    page.locator('[data-act="adv-leave"]').click()
    page.locator('[data-act="adv-challenge"]').click()
    page.locator(".challenge-card[data-id=cards]").click()
    page.locator(".adv-go").click()
    page.locator('[data-act="adv-play"]').click()
    expect(page.locator(".adv-leader bdi")).to_have_text("구름")
    expect(page.locator(".adv-leader b")).to_have_text("12.50초")
    expect(page.locator(".adv-best b")).to_have_text("13.72초")
    cards = page.locator(".cd-control")
    expect(cards.first).to_have_attribute("aria-label", re.compile(", "))
    names = cards.evaluate_all("bs=>bs.map(b=>b.getAttribute('aria-label').split(', ')[1])")
    expect(cards.first).to_have_attribute("aria-disabled", "false")
    cards.evaluate_all("""(buttons,names)=>{
        for(const name of [...new Set(names)].slice(0,8)){
            buttons[names.indexOf(name)].click();
            buttons[names.lastIndexOf(name)].click();
        }
    }""", names)
    expect(page.locator(".adv-crown")).to_have_text("공동 1위 달성!")
    expect(page.locator(".adv-leader [data-place]")).to_have_text("공동 1위")
    expect(page.locator(".adv-pb-cup,.adv-pop-rows")).to_have_count(0)
    current = uploads[-1][1]["save_data"]["playerId"]
    rounds = {e["id"]: (e["game"], e["grade"], e["reason"], e["amount"])
              for _, body in uploads if body["save_data"].get("playerId") == current
              for e in body["save_data"].get("playEvents", []) if e["kind"] == "mini"}
    assert list(rounds.values()) == [("cards", "일반", "win", 150), ("cards", "영웅", "win", 300)], rounds
    cs = uploads[-1][1]["save_data"]["challengeRecords"]["cards"]["bestCs"]
    expect(page.locator(".adv-champion b")).to_have_text(f"{cs / 100:.2f}초")
    page.get_by_role("button", name="보상 보기").click()
    expect(page.locator(".adv-pop-rows .adv-pop-row b").first).to_have_text("+300")
    expect(page.locator(".adv-crown,.adv-pb-cup")).to_have_count(0)
    context.close()


if __name__ == "__main__":
    expect.set_options(timeout=30000)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        check(browser)
        browser.close()
    print("공개판 인증·업로드 정상, 개발판 및 테스트 주소 6개 Supabase 요청 0건과 저장·백업 분리 검사 통과")
