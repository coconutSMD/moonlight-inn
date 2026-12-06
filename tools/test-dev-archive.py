"""Run the game at its Pages URL with local files and a simulated Supabase service."""
import json
import mimetypes
from pathlib import Path
import shutil
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://coconutsmd.github.io/moonlight-inn/"
SUPABASE = "https://lodmotaofgilftewczta.supabase.co/"
SAVE = "dev:moonlight-inn-v1"
AUTH = SAVE + ":supabase-session"


def check(browser):
    context = browser.new_context()
    calls, uploads = [], []
    available = False
    issued = 0

    def serve(route):
        nonlocal issued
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
                if path.endswith("/signup"):
                    issued += 1
                user = "test-device" if issued == 1 else "public-device"
                token = "new-access" if path.endswith("/token") else "first-access"
                route.fulfill(json={"user": {"id": user}, "access_token": token,
                                    "refresh_token": "device-refresh", "expires_in": 3600})
            elif path == "/rest/v1/moryang_dev_saves":
                uploads.append((route.request.headers["authorization"], route.request.post_data_json))
                route.fulfill(status=201, body="")
            else:
                raise AssertionError(path)
        else:
            route.abort()

    context.route("**/*", serve)
    page = context.new_page()
    page.goto(SITE + "dev/")
    page.get_by_role("button", name="튜토리얼 건너뛰기").click()
    page.get_by_role("alertdialog").get_by_role("button", name="건너뛰기", exact=True).click()
    page.get_by_role("textbox", name="주인장").fill("솔잎")
    page.get_by_role("button", name="서명하기").click()
    local = json.loads(page.evaluate("key=>localStorage.getItem(key)", SAVE))
    assert local["innkeeper"] == "솔잎" and calls and not uploads

    available = True
    with page.expect_response(lambda r: r.url.startswith(SUPABASE + "rest/")):
        page.reload()
    token, first = uploads[-1]
    assert token == "Bearer first-access" and first["save_data"]["innkeeper"] == "솔잎"
    assert first["user_id"] == "test-device" and first["device"] == "computer"
    assert first["save_data"]["archiveEdition"] == "dev"
    assert "first-access" not in json.dumps(first)
    # Reopen an existing, expired anonymous session. Preserve both its user and save ordering.
    page.goto(SITE + "dev/manifest.webmanifest")
    page.evaluate("""key=>{
      const session=JSON.parse(localStorage.getItem(key));session.expires_at=1;
      localStorage.setItem(key,JSON.stringify(session));
    }""", AUTH)
    signup_count = calls.count("/auth/v1/signup")
    with page.expect_response(lambda r: r.url.startswith(SUPABASE + "rest/")):
        page.goto(SITE + "dev/")
    token, refreshed = uploads[-1]
    assert calls.count("/auth/v1/signup") == signup_count and "/auth/v1/token" in calls
    assert token == "Bearer new-access" and refreshed["user_id"] == first["user_id"]
    assert refreshed["revision"] > first["revision"] and refreshed["play_seconds"] >= first["play_seconds"]

    # A public player on the same GitHub Pages origin must not use the developer account.
    page.goto(SITE + "manifest.webmanifest")
    public = context.new_page()
    with public.expect_response(lambda r: r.url.startswith(SUPABASE + "rest/")):
        public.goto(SITE)
    expect(public.locator("#tabs button").first).to_be_attached()
    first_public = uploads[-1][1]
    assert first_public["user_id"] == "public-device"
    assert first_public["save_data"]["innkeeper"] == ""
    assert first_public["save_data"]["archiveEdition"] == "public"
    assert first_public["save_data"]["archiveVersion"] == public.locator("#app-version").text_content()[1:]
    public_signups = calls.count("/auth/v1/signup")
    with public.expect_response(lambda r: r.url.startswith(SUPABASE + "rest/")):
        public.reload()
    assert uploads[-1][1]["user_id"] == "public-device"
    assert calls.count("/auth/v1/signup") == public_signups
    context.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        check(browser)
        browser.close()
    print("개발판 오프라인 저장·동일 계정 업로드·토큰 갱신·공개판 분리 검사 통과")
