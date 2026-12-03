"""Check collection grids, the landscape guest profile and scrolling board news."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
from threading import Thread

from playwright.sync_api import expect, sync_playwright


class QuietServer(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check(browser, url):
    ctx = browser.new_context(viewport={"width": 568, "height": 320}, locale="ko-KR",
                              has_touch=True, reduced_motion="reduce")
    ctx.route("https://fonts.googleapis.com/**", lambda route: route.abort())
    page = ctx.new_page()
    page.goto(url + "manifest.webmanifest")
    page.evaluate("""() => localStorage.setItem('moonlight-inn-v1', JSON.stringify({
        v:1, inn:2, gold:300, heroes:{}, parties:[], lastSeen:Date.now(), openingCue:'',
        discovered:['dodoring','bami'], guestWorld:{introduced:['dodoring','bami']},
        boardBuilt:true, dodoringLetter:'read'
    }))""")
    page.goto(url + "dev/")
    page.locator('[data-tab=guide]').tap()
    for label in ["아이템", "요리"]:
        page.get_by_role("button", name=label, exact=True).tap()
        expect(page.locator(".catalog-album")).to_be_empty()
        page.get_by_role("button", name="도감 선택으로 돌아가기").tap()
    page.get_by_role("button", name="손님", exact=True).tap()
    grid = page.get_by_role("list", name="등록된 손님")
    for width, height, rows in [(1000, 750, 5), (568, 320, 3)]:
        page.set_viewport_size({"width": width, "height": height})
        cells = grid.locator("li:visible")
        expect(cells).to_have_count(8 * rows)
        expect(grid.get_by_role("button")).to_have_count(2)
        assert cells.evaluate_all("""els => {
            const boxes = els.map(el => el.getBoundingClientRect());
            return boxes[8].top > boxes[7].bottom && boxes.every((box, i) =>
                Math.abs(box.width - box.height) < 1 &&
                Math.abs(box.left - boxes[i % 8].left) < 1 &&
                Math.abs(box.top - boxes[i - i % 8].top) < 1);
        }""")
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
    page.get_by_role("button", name="다음 장", exact=True).tap()
    expect(page.locator(".book-name")).to_contain_text("바미")
    page.get_by_role("button", name="이전 장", exact=True).tap()
    expect(page.locator(".book-name")).to_contain_text("도도링")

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
    ctx.close()


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietServer, directory=root)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        check(browser, f"http://127.0.0.1:{server.server_port}/")
        browser.close()
        server.shutdown()
    print("도감 진열판·휴대폰 가로 상세 도감·뉴스 스크롤·닫기 검사 통과")
