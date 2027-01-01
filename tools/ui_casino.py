"""카지노 화면 확인. python tools/ui_casino.py [--public] [캡처를 저장할 폴더]
짓기, 시설 정보, 섯다 한 자리, 규칙 책, 연락하기, 컵 찾기를 여러 화면 크기에서 눌러 본다. 테스트 주소만 쓴다. --public이면 공개판을 본다."""
import json, sys, threading, time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = "--public" in sys.argv
PAGE = "" if PUBLIC else "dev/"
SHOTS = next((Path(arg) for arg in sys.argv[1:] if arg != "--public"), None)
SIZES = [(1180, 820), (1280, 800), (1024, 768), (1024, 600), (960, 600), (1920, 1080), (1366, 1024)]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def shot(page, name):
    if SHOTS:
        SHOTS.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SHOTS / f"{name}.png"))


def open_game(browser, url, size, *, touch=True, guests=("solpangu", "yeoul", "dor", "bami"), motion="no-preference", **extra):
    ctx = browser.new_context(viewport=dict(zip(("width", "height"), size)), screen=dict(zip(("width", "height"), size)), has_touch=touch, is_mobile=touch,
                              locale="ko-KR", reduced_motion=motion, service_workers="block")
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "ERR_" not in m.text else None)
    outside = []
    page.on("request", lambda r: outside.append(r.url) if "supabase" in r.url else None)
    # 게임 안의 값은 밖에서 보이지 않으므로 시험할 때만 꺼내 볼 창구를 단다.
    def expose(route):
        html = (ROOT / PAGE / "index.html").read_text(encoding="utf-8")
        at = html.rindex("</script>")
        tail = html[:at].rstrip()
        hook = """window.T={get state(){return state},get run(){return [advRun,advGame]},set speed(v){casinoSpeed=v},normalize,finish:won=>finishGambler(won,advRun,0)};"""
        end = tail.rindex("})();") if tail.endswith("})();") else len(tail)
        route.fulfill(body=tail[:end] + "\n" + hook + "\n" + tail[end:] + html[at:], content_type="text/html; charset=utf-8")

    page.route(lambda u: u.split("?")[0] == url + PAGE, expose)
    page.goto(url + "dev/version.json")
    page.evaluate("""([extra,guests,open])=>{
      const ids=['dodoring','bami','haeba','puru','dor','solpangu','yeoul','todok','eunaeng','soongi','kamo','dulian'],hour=3600000;
      const settings='test:claude:moonlight-inn-v1:'+(open?'public:':'dev:');
      localStorage.setItem(settings+'confirmed-release',open?'999.0':'999.0/999.0');
      for(const key of ['music','effect'])localStorage.setItem(settings+key+'-volume','0');
      localStorage.setItem('test:claude:'+(open?'':'dev:')+'moonlight-inn-v1',JSON.stringify({
        v:1,season:1,innkeeper:'솔잎',inn:8,gold:30000,boardBuilt:true,battleGuideDone:true,crewSpotSeen:true,hotSpringLevel:3,saunaLevel:2,
        restaurantBuilt:true,restaurantLevel:2,farmLevel:1,yardGuide:'read',minigameGuides:{bowls:true},attendance:{},
        examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3,5],heroes:{},parties:[],openingCue:'',dodoringLetter:'read',nextGuest:1e12,lastSeen:Date.now(),
        discovered:ids,...extra,guests:guests.map((id,i)=>({id:i+1,characterId:id,name:id,left:3*hour,total:4*hour,kind:'lodging',room:i})),
        guestWorld:{introduced:ids,bagUnlocked:true,guestbookGuide:'read',itemGuide:'read',merchantGuide:'read',preferenceGuide:'read',items:{twig:3,pebble:3,rope:2},...extra.guestWorld}
      }));
    }""", [extra, list(guests), PUBLIC])
    page.goto(url + PAGE + ("?test=claude" if PUBLIC else "?t=13:00&test=claude"))
    expect(page.locator("#test-profile")).to_have_text("테스트 · Claude")
    expect(page.locator("#loading")).to_be_hidden(timeout=40000)
    return ctx, page, errors, outside


def fits(page, selector, least=44):
    """눌러야 하는 것은 화면 안에 있고 44px보다 작지 않으며 글자가 넘치지 않는다."""
    bad = page.evaluate("""([sel,least])=>[...document.querySelectorAll(sel)].filter(b=>b.offsetParent).map(b=>{
      const r=b.getBoundingClientRect(),t=[...b.querySelectorAll('b')].map(x=>x.getBoundingClientRect());
      return {name:b.textContent.trim()||b.getAttribute('aria-label'),w:Math.round(r.width*10)/10,h:Math.round(r.height*10)/10,
        out:r.left<-1||r.top<-1||r.right>innerWidth+1||r.bottom>innerHeight+1,spill:t.some(x=>x.left<r.left+2||x.right>r.right-2)};
    }).filter(b=>b.w<least-.5||b.h<least-.5||b.out||b.spill)""", [selector, least])
    assert not bad, bad


def cards_clear(page):
    """손님의 패는 얼굴을 가리지 않고, 내 패는 판 아래 가운데에 있다."""
    # 로컬에서 첫 베팅이 열릴 때 모든 패 그림이 준비되어 있어야 한다.
    page.wait_for_function("""()=>[...document.querySelectorAll('.cz-g .cz-c')].every(c=>{
      const img=c.querySelector('img');
      return img&&img.complete&&img.naturalWidth>0;
    })""", timeout=5000)
    bad = page.evaluate("""()=>{
      const hit=(a,b)=>a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1,rect=e=>e.getBoundingClientRect();
      const faces=[...document.querySelectorAll('.cz-fr')].map(rect),out=[];
        for(const c of document.querySelectorAll('.cz-g .cz-c')){
          const img=c.querySelector('img'),down=c.classList.contains('cz-down');
          if(c.querySelectorAll('img').length!==1||down!==img.src.includes('/back.webp')
            ||getComputedStyle(c,'::after').backgroundImage.includes('back.webp'))out.push('앞뒷면 겹침');
          if(getComputedStyle(img).objectFit!=='contain'||img.offsetHeight>c.clientHeight||img.offsetWidth>c.clientWidth)out.push('패 잘림');
        }
      for(const c of document.querySelectorAll('.cz-seat .cz-c'))if(faces.some(f=>hit(f,rect(c))))out.push('손님 패');
      const hand=document.querySelector('.cz-hand');
      if(hand){const h=rect(hand),p=rect(document.querySelector('.cz-pad'));if(Math.abs(h.left+h.right-p.left-p.right)>4||h.top<p.top+p.height/2)out.push('내 패');}
      return out;}""")
    assert not bad, bad


def check_pick(page):
    """두 패의 모서리까지 누를 수 있고, 아래의 손패가 중복으로 보이지 않는다."""
    cards = page.locator('.cz-pick button')
    expect(cards).to_have_count(2)
    expect(page.locator('.cz-mine .cz-hand')).to_be_hidden()
    fits(page, ".cz-pick button, .cz-open button")
    for index in (1, 0):
        cards.nth(index).tap()
        expect(cards.nth(index)).to_have_class("on")
        page.wait_for_function("()=>[...document.querySelectorAll('.cz-pick button')].every(b=>!b.getAnimations().length)")
        bad = cards.evaluate_all("""buttons=>buttons.flatMap((button,i)=>{
          const r=button.getBoundingClientRect(),out=[];
          for(const x of [.06,.5,.94])for(const y of [.06,.5,.94]){
            const top=document.elementFromPoint(r.left+r.width*x,r.top+r.height*y);
            if(!button.contains(top))out.push([i,x,y,top?.className]);
          }
          return out;
        })""")
        assert not bad, ("선택 패 가림", bad)


def no_gambler(page):
    """카지노 화면에는 도박꾼이 나오지 않는다. 컵 그림만 함께 쓴다."""
    seen = page.evaluate("()=>[...document.querySelectorAll('.cz img')].map(i=>i.getAttribute('src')).filter(s=>s.includes('gambler')&&!s.includes('/cup.webp'))")
    assert not seen, seen


def check_build(browser, url):
    ctx, page, errors, _ = open_game(browser, url, (1180, 820))
    shot(page, "world-before")
    page.locator(".world-site.casino").tap()
    expect(page.locator("#casino-panel-title")).to_have_text("카지노 건설")
    shot(page, "build")
    page.locator('[data-act="build-casino"]').tap()
    expect(page.locator(".world-site.casino")).to_have_attribute("data-stage", "building")
    page.locator(".world-site.casino").tap()
    expect(page.locator("#casino-panel-time")).to_be_visible()
    shot(page, "building")
    page.locator("#layer .inn-close").tap()
    page.evaluate("()=>{T.state.casinoBuildEnd=T.state.t+1500;}")
    expect(page.locator('[data-build-notice="casino:1"]')).to_be_visible(timeout=8000)
    shot(page, "complete")
    page.get_by_role("button", name="확인").tap()
    expect(page.locator(".world-site.casino")).to_have_attribute("data-stage", "built")
    page.wait_for_timeout(400)
    shot(page, "world-built")
    assert page.locator(".gambler-actor").is_hidden()
    assert not errors, errors
    ctx.close()


def enter(page):
    page.locator(".world-site.casino").tap() if page.context.browser and page.evaluate("()=>'ontouchstart' in window") else page.locator(".world-site.casino").click()
    expect(page.locator(".cz-title")).to_have_text("카지노")


def check_home(browser, url, size):
    ctx, page, errors, _ = open_game(browser, url, size, casinoLevel=1)
    tag = "x".join(map(str, size))
    shot(page, f"world-{tag}")
    enter(page)
    page.wait_for_timeout(300)
    fits(page, ".cz button")
    expect(page.locator(".cz-door h2")).to_have_text(["섯다", "컵 찾기"])
    expect(page.locator(".cz-roster")).to_have_count(3)
    expect(page.locator(".cz-live")).to_contain_text("판돈")
    expect(page.locator(".cz-go button")).to_have_text(["다음 판 참가참가비 500", "시작참가비 500"])
    assert page.locator(".cz .cz-purse").count() == 0
    no_gambler(page)
    shot(page, f"home-{tag}")
    page.locator('[data-cz="info"]').tap()
    expect(page.locator("#facility-popup")).to_contain_text("8골드")
    expect(page.locator("#facility-popup")).not_to_contain_text("잠김")
    page.wait_for_timeout(200)
    shot(page, f"info-{tag}")
    page.locator("#facility-popup .inn-close").tap()
    page.locator('[data-cz="seotda"]').tap()
    page.evaluate("()=>{T.speed=3}")
    turn = page.locator('.cz-acts [data-id="die"]:enabled')
    expect(turn).to_be_visible(timeout=30000)
    fits(page, ".cz button")
    expect(page.locator(".cz-hint>span")).to_have_count(9)
    expect(page.locator(".cz-hint .possible").first).to_be_visible()
    expect(page.locator(".cz-hint b")).to_have_count(0)
    page.locator(".cz-fold").tap()
    expect(page.locator(".cz-hint")).to_be_hidden()
    expect(page.locator(".cz-fold")).to_have_text("족보")
    page.locator(".cz-fold").tap()
    expect(page.locator(".cz-hint")).to_be_visible()
    cards_clear(page)
    no_gambler(page)
    # 도박판은 놀이 화면을 가득 채운다: 너비 거의 전부, 높이는 버튼 한 줄만 빼고 전부.
    pad = page.evaluate("()=>{const r=q=>document.querySelector(q).getBoundingClientRect(),p=r('.cz-pad'),c=r('.cz');return [p.width/c.width,p.height/c.height]}")
    assert pad[0] > .97 and pad[1] > .83, pad
    shot(page, f"bet-{tag}")
    page.locator('[data-cz="talk"]').tap()
    fits(page, ".cz-list button")
    shot(page, f"talk-{tag}")
    page.locator('.cz-list [data-id="1"]').tap()
    expect(page.locator(".cz-say.bl")).to_have_text("쫄리나?")
    page.locator('[data-cz="book"]').tap()
    fits(page, ".cz-book button")
    shot(page, f"book-{tag}")
    # 규칙을 읽는 동안 시간이 멈춘다.
    ring = page.locator(".cz-seat.bl .cz-left")
    was = ring.get_attribute("stroke-dashoffset")
    page.wait_for_timeout(700)
    assert ring.get_attribute("stroke-dashoffset") == was
    page.locator('.cz-tabs [data-id="1"]').tap()
    expect(page.locator(".cz-combo")).to_have_count(29)
    expect(page.locator(".cz-combo.current")).to_have_count(0)
    expect(page.locator(".cz-rank.special strong")).to_have_text(["알리", "독사", "구삥", "장삥", "장사", "세륙"])
    shot(page, f"rank-{tag}")
    page.locator('[data-cz="book-close"]').tap()
    page.locator('.cz [data-cz="leave"]').tap()
    expect(page.locator(".cz-pop")).to_contain_text("골드를 잃어요")
    fits(page, ".cz-pop button")
    shot(page, f"ask-{tag}")
    page.locator('[data-cz="stay"]').tap()
    for _ in range(12):
        if page.locator('[data-cz="open"], [data-cz="next"]').count():
            break
        for act in ("check", "call"):
            b = page.locator(f'.cz-acts [data-id="{act}"]:enabled')
            if b.count():
                b.tap(timeout=2000)
                break
        page.locator('.cz-acts [data-id="die"]:enabled, [data-cz="open"], [data-cz="next"]').first.wait_for(timeout=40000)
    if page.locator('[data-cz="open"]').count():
        page.evaluate("T.speed=0")
        check_pick(page)
        shot(page, f"pick-{tag}")
        page.locator('[data-cz="open"]').tap()
        page.evaluate("T.speed=1")
        expect(page.locator(".cz-hand .face")).to_have_count(2)
        expect(page.locator(".cz-hand")).to_be_visible()
        cards_clear(page)
        expect(page.locator(".cz-hint .current")).to_have_count(1)
        expect(page.locator(".cz-hint .possible")).to_have_count(0)
        current = page.locator(".cz-hint .current").inner_text()
        page.locator(".cz-fold").tap()
        expect(page.locator(".cz-fold")).to_have_text(current)
        page.locator(".cz-fold").tap()
        page.locator(".cz-hint").tap()
        expect(page.locator(".cz-tabs .on")).to_have_text("족보")
        expect(page.locator(".cz-combo.current strong")).to_have_text(page.locator(".cz-hint b").inner_text())
        images = "els=>els.map(img=>img.src)"
        assert page.locator(".cz-combo.current img").evaluate_all(images) == page.locator(".cz-hand img").evaluate_all(images)
        page.locator('[data-cz="book-close"]').tap()
    assert not errors, errors
    ctx.close()


def check_spectating(browser, url):
    """입구의 두 손님이 치는 동안 나가도 무료이고, 다음 판에만 참가비를 낸다."""
    ctx, page, errors, outside = open_game(browser, url, (1024, 768), casinoLevel=1, guests=("solpangu", "yeoul"))
    enter(page)
    page.evaluate("T.speed=0")
    expect(page.locator(".cz-live")).to_contain_text("플레이 중 2명")
    before = page.evaluate("()=>[T.state.gold,T.state.casino.hands]")
    names = page.locator(".cz-roster>span:not(.cz-av)").all_text_contents()
    for attempt in range(2):
        page.locator('[data-cz="seotda"]').tap()
        expect(page.locator(".cz-observing")).to_be_visible()
        expect(page.locator(".cz-hint")).to_be_hidden()
        expect(page.locator(".cz-seat:not(.bl,.cz-away) .cz-nick")).to_have_text(names)
        expect(page.locator(".cz-hand,.cz-acts,.cz-pick")).to_have_count(0)
        expect(page.locator(".cz-talk")).to_be_hidden()
        assert page.evaluate("()=>[T.state.gold,T.state.casino.hands]") == before
        if attempt == 0:
            pot = page.locator(".cz-price [data-money]").inner_text()
            page.locator('.cz [data-cz="leave"]').tap()
            expect(page.locator(".cz-live")).to_contain_text(pot)
            assert page.evaluate("()=>[T.state.gold,T.state.casino.hands]") == before
    page.evaluate("T.speed=6")
    expect(page.locator('.cz-acts [data-id="die"]:enabled')).to_be_visible(timeout=30000)
    assert page.evaluate("()=>[T.state.gold,T.state.casino.hands]") == [before[0]-500, before[1]]
    expect(page.locator(".cz-hand .face")).to_have_count(1)
    assert not errors and not outside, (errors, outside)
    ctx.close()


def play_hands(browser, url, hands):
    """평범하게 눌러 여러 판을 끝까지 친다. 돈이 새지 않고, 연출이 멈추지 않는지 본다."""
    ctx, page, errors, outside = open_game(browser, url, (1180, 820), casinoLevel=1, gold=200000)
    enter(page)
    page.locator('[data-cz="seotda"]').tap()
    page.evaluate("""()=>{T.speed=20;window.lines=new Set();window.moves=0;
      new MutationObserver(()=>{for(const b of document.querySelectorAll('.cz-say'))lines.add(b.textContent)}).observe(document.querySelector('.cz-fx'),{childList:true});
      setInterval(()=>{if(T.state.gold<5000)T.state.gold=200000; // 올인을 되풀이하다 파산하면 다시 채운다.
        const q=s=>[...document.querySelectorAll('.cz '+s)].filter(b=>!b.disabled);
        const open=q('[data-cz=open]')[0],next=q('[data-cz=next]')[0],acts=q('[data-cz=act]'),phone=q('.cz-pop [data-cz=phone]')[0],chat=q('[data-cz=chat]')[0],send=q('[data-cz=send]')[0],arrive=q('[data-cz=arrive]')[0];
        const b=arrive||send||chat||phone||open||next||(acts.length&&(Math.random()<.2?acts[Math.random()*acts.length|0]:acts.find(a=>a.dataset.id==='check')||acts.find(a=>a.dataset.id==='call')));
        if(b){moves++;b.click();}},40)}""")
    saw_duel = False
    # 느린 컴퓨터에서도 멈춘 것만 잡는다: 40초 동안 다음 판으로 넘어가지 않으면 실패.
    last, moved = -1, time.time()
    while time.time() < moved + 40:
        done = page.evaluate("()=>T.state.casino.hands")
        if done != last:
            last, moved = done, time.time()
        if not saw_duel and page.locator(".cz-duel").count():
            saw_duel = True
            shot(page, "duel")
        if done >= hands:
            break
        page.wait_for_timeout(100)
    assert done >= hands, f"{done}판에서 멈췄다"
    got = page.evaluate("()=>({purses:T.state.casino.purses,gold:T.state.gold,lines:lines.size,moves})")
    assert not errors, errors
    assert not outside, outside
    print("자동으로 친 판", done, "대사", got["lines"], "가지", "남은 골드", int(got["gold"]), "한 장 승부", saw_duel)
    # 저장하고 다시 열어도 손님 돈이 이어진다.
    kept = page.evaluate("()=>JSON.parse(JSON.stringify(T.normalize(JSON.parse(JSON.stringify(T.state))).casino))")
    assert kept["purses"] == page.evaluate("()=>T.state.casino.purses")
    ctx.close()


def check_money(browser, url):
    """판돈은 오르고 내 골드는 줄면서 숫자가 이어져 바뀌고, 끝에는 저장된 값과 같다. 동작 줄이기에서는 바로 바뀐다."""
    for motion in ("no-preference", "reduce"):
        ctx, page, errors, _ = open_game(browser, url, (1180, 820), casinoLevel=1, motion=motion)
        enter(page)
        page.locator('[data-cz="seotda"]').tap()
        page.evaluate("()=>{T.speed=4}")
        expect(page.locator('.cz-acts [data-id="half"]:enabled')).to_be_visible(timeout=30000)
        page.evaluate("""()=>{T.speed=1;window.seen=[[],[]];const f=()=>{
          [document.querySelector('.cz-pot [data-money]'),document.querySelector('.cz-seat.bl .cz-purse')].forEach((e,i)=>{const n=Number(e.textContent.replace(/[^0-9]/g,''));if(seen[i].at(-1)!==n)seen[i].push(n)});
          window.raf=requestAnimationFrame(f)};f()}""")
        page.locator('.cz-acts [data-id="half"]').tap()
        page.wait_for_timeout(1500)
        pot, mine = page.evaluate("()=>{cancelAnimationFrame(raf);return seen}")
        assert pot[-1] > pot[0] and pot == sorted(pot), pot
        assert mine[-1] == page.evaluate("()=>Math.floor(T.state.gold)"), mine
        assert (len(pot) > 8 and len(mine) > 8) if motion == "no-preference" else (len(pot) <= 4 and len(mine) <= 4), (len(pot), len(mine))
        assert not errors, errors
        ctx.close()


def check_call(browser, url):
    """상대가 모자라면 연락해서 부르고, 빈자리에는 두 판 뒤 도착한다."""
    ctx, page, errors, _ = open_game(browser, url, (1024, 600), casinoLevel=1, guests=("solpangu",))
    enter(page)
    page.locator('[data-cz="seotda"]').tap()
    expect(page.locator(".cz-pop")).to_contain_text("연락해 볼까요")
    fits(page, ".cz-pop button")
    shot(page, "call-ask")
    page.locator('.cz-pop [data-cz="phone"]').tap()
    fits(page, ".cz-phone header button")
    names = page.locator(".cz-contacts button").all_text_contents()
    assert "솔팡우" not in names and "카모" in names, names
    shot(page, "call-list")
    page.locator('.cz-contacts [data-id="kamo"]').tap()
    fits(page, ".cz-phone button")
    page.locator('[data-cz="send"]').tap()
    expect(page.locator('[data-cz="arrive"]')).to_have_text("바로 도착", timeout=5000)
    shot(page, "call-chat")
    page.locator('[data-cz="arrive"]').tap()
    expect(page.locator(".cz-seat:not(.cz-away)")).to_have_count(3)
    page.locator('.cz-away [data-cz="phone"]').tap()
    page.locator('.cz-contacts [data-id="todok"]').tap()
    page.locator('[data-cz="send"]').tap()
    expect(page.locator('[data-cz="arrive"]')).to_have_text("두 판 뒤 도착", timeout=5000)
    page.locator('[data-cz="arrive"]').tap()
    expect(page.locator(".cz-away")).to_contain_text("두 판 뒤 도착")
    page.wait_for_timeout(400)
    fits(page, ".cz button")
    shot(page, "call-wait")
    # 판 도중에 나가면 낸 돈은 사라지고 카지노 입구로 돌아온다.
    page.evaluate("()=>{T.speed=5}")
    expect(page.locator('.cz-acts [data-id="die"]:enabled')).to_be_visible(timeout=30000)
    page.locator('.cz [data-cz="leave"]').first.tap()
    page.locator('[data-cz="quit"]').tap()
    expect(page.locator(".cz-title")).to_be_visible()
    assert page.evaluate("()=>[...T.run,T.state.casino.hands]") == [None, None, 0]
    assert page.evaluate("()=>T.state.gold") <= 29500 + 50
    page.locator('.cz [data-cz="leave"]').tap()
    expect(page.locator("#layer")).to_be_hidden()
    assert page.evaluate("()=>document.querySelector('#app').inert") is False
    assert not errors, errors
    ctx.close()


def check_bowls(browser, url):
    ctx, page, errors, _ = open_game(browser, url, (1180, 820), casinoLevel=1)
    enter(page)
    for won in (False, True):
        before = page.evaluate("()=>T.state.gold")
        page.locator('[data-cz="bowls"]').tap()
        page.wait_for_timeout(500)
        assert before - 520 <= page.evaluate("()=>T.state.gold") <= before - 480
        shot(page, "bowls")
        page.evaluate("won=>T.finish(won)", won)
        if won:
            page.get_by_role("button", name="받고 끝내기").tap()
        else:
            page.get_by_role("button", name="확인").tap()
        expect(page.locator(".cz-title")).to_be_visible()
    page.locator('.cz [data-cz="leave"]').tap()
    expect(page.locator("#layer")).to_be_hidden()
    assert not errors, errors
    ctx.close()


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", args=["--mute-audio"])
        check_build(browser, url)
        print("짓기 OK")
        check_spectating(browser, url)
        print("관전과 다음 판 참가 OK")
        for size in SIZES:
            check_home(browser, url, size)
            print(size, "OK")
        check_money(browser, url)
        print("돈이 오르는 모습 OK")
        check_call(browser, url)
        print("연락하기 OK")
        check_bowls(browser, url)
        print("컵 찾기 OK")
        play_hands(browser, url, 60)
        browser.close()
    print("casino UI OK")


if __name__ == "__main__":
    main()
