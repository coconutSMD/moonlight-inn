"""Run with Playwright and Chromium. All storage and network traffic stay in a fresh local context."""
import re
import json
from base64 import b64decode, b64encode
from copy import deepcopy
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
KEY = "dev:moonlight-inn-v1"


class Local(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


# Database edits in this test are made on a static page after the game has released its lock.
def database(page, script):
    return page.evaluate("""key => new Promise((resolve,reject)=>{
        const q=indexedDB.open(key+':records');
        q.onerror=()=>reject(q.error);
        q.onsuccess=()=>{
          const db=q.result,tx=db.transaction('saves','readwrite'),table=tx.objectStore('saves');
          const history=table.get('history'),slots=[0,1,2].map(i=>table.get('backup-'+i)),current=table.get(key);
          let answer;
          current.onsuccess=()=>{
            const s=JSON.parse(current.result),rows=history.result;
            const gold=row=>JSON.parse(slots[row.slot].result).gold;
            """ + script + """
          };
          tx.oncomplete=()=>{db.close();resolve(answer);};
          tx.onabort=()=>reject(tx.error);
        };
    })""", KEY)


def check(browser, url):
    ctx = browser.new_context(locale='ko-KR', viewport={'width': 1000, 'height': 750})
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.set_default_timeout(10000)
    idle = url+'version.json'
    page.goto(idle)
    page.evaluate("""key=>{
        localStorage.setItem('moonlight-inn-v1','public sentinel');
        localStorage.setItem('moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
        localStorage.setItem('moonlight-inn-v1:dev:music-volume','0');
        localStorage.setItem(key,JSON.stringify({
          v:1,season:1,innkeeper:'솔잎',inn:2,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2],gold:1234,heroes:{},parties:[],nextGuest:1e9,
          openingCue:'',dodoringLetter:'read',discovered:['dodoring','bami'],lastSeen:Date.now(),
          guestWorld:{guestbookGuide:'read',introduced:['dodoring','bami']}
        }));
    }""", KEY)

    def open_game(gold):
        page.goto(url)
        page.locator('#loading').wait_for(state='hidden')
        expect(page.locator('#r-gold')).to_have_text(f'{gold:,}' if gold<10000 else f'{gold/10000:.1f}만')
        assert page.evaluate("localStorage.getItem('moonlight-inn-v1')") == 'public sentinel'

    def click(action):
        page.locator(f'button[data-act="{action}"]:visible').first.click()

    open_game(1234)
    click('settings')
    page.locator('.backup-codes summary').click()
    click('export')
    envelope = json.loads(b64decode(page.locator('#code').input_value()))
    assert envelope['archiveEdition'] == 'dev' and 'v' not in envelope
    backup = envelope['save']

    def preview(data, allowed):
        page.locator('#import').fill(b64encode(json.dumps(data).encode()).decode())
        click('import')
        assert page.locator('#record-confirm').is_visible() == allowed
        if allowed:
            page.locator('#record-cancel').click()
        expect(page.locator('#r-gold')).to_have_text('1,234')

    preview(envelope, True)
    legacy = deepcopy(envelope)
    del legacy['save']['costume']
    del legacy['save']['innTickets']
    preview(legacy, True)
    for invalid in [dict(pieces=-1), dict(equipped={'hat':'demo-crown'}), dict(tickets=0.1),
                    dict(owned=['demo-unknown']), dict(owned=['demo-crown'], equipped={'top':'demo-crown'})]:
        broken = deepcopy(envelope)
        broken['save']['costume'].update(invalid)
        preview(broken, False)
    preview(dict(backup, archiveEdition='dev'), True)  # v1.13
    preview(backup, True)  # older developer code
    preview({k:v for k,v in backup.items() if k not in ('quickTimers','quickWorkBase')}, False)
    preview(dict(envelope, archiveEdition='public'), False)
    for patch in [dict(inn=7, farmLevel=1), dict(inn=7, farmBuildEnd=1000), dict(inn=6, buildEnd=1), dict(inn=8, buildEnd=1), dict(inn=9, farmLevel=1, farmBuildEnd=1)]:
        preview(dict(envelope, save={**backup, **patch}), True)
    for patch in [dict(guestWorld={}), dict(guestJournals={}), dict(inn=10), dict(restaurantBuilt=True,restaurantLevel=1),
                  dict(inn=6,farmLevel=1), dict(inn=7,farmLevel=1,farmBuildEnd=1), dict(inn=7,farmPlot={}),
                  dict(hotSpringLevel=2), dict(inn=9,buildEnd=1), dict(farmPlot2={}), dict(inn=9,farmLevel=2,farmBuildEnd=1), dict(gold=-1), dict(innTickets=-1), dict(innTickets=0.5)]:
        preview(dict(envelope, save={**backup, **patch}), False)
    for key in ['items','discoveredItems','introduced','readCatalog','recipes']:
        damaged = deepcopy(envelope)
        del damaged['save']['guestWorld'][key]
        preview(damaged, False)
    damaged = deepcopy(envelope)
    damaged['save']['guestWorld']['items']['twig'] = -1
    preview(damaged, False)
    print('OK backup edition, guest world, levels, missing inventory or catalog and legacy imports')
    click('light-art')
    click('dev-gold')
    page.goto(idle)
    assert database(page, 'answer=[s.v,s.gold,rows.length,gold(rows[0])];') == [1,11234,1,1234]
    # Advance only the time of the last checkpoint to exercise rotation without a ten-minute wait.
    for gold in (11234,21234,31234):
        database(page, "rows[0].at-=601000;table.put(rows,'history');")
        page.evaluate("key=>localStorage.removeItem(key)", KEY)
        open_game(gold)
        expect(page.locator('html')).to_have_class(re.compile('light-art'))
        click('settings')
        click('dev-gold')
        page.goto(idle)
    assert database(page, 'answer=rows.map(gold);') == [31234,21234,11234]
    open_game(41234)
    click('settings')
    click('review-save')
    expect(page.locator('#record-current')).to_contain_text('41,234')
    expect(page.locator('#record-next')).to_contain_text('31,234')
    page.locator('#record-cancel').click()
    expect(page.locator('#r-gold')).to_have_text('4.1만')
    click('review-save')
    page.locator('#record-yes').click()
    expect(page.locator('#r-gold')).to_have_text('3.1만')
    page.goto(idle)
    assert database(page, 'answer=gold(rows[0]);') == 41234
    print('OK migration, three slots, restore preview, cancellation, undo, edition isolation')

    # An unknown future field is preserved even beyond the localStorage quota.
    database(page, "s.testData='a'.repeat(6*1024*1024);table.put(JSON.stringify(s),key);")
    open_game(31234)
    click('settings')
    click('dev-gold')
    page.goto(idle)
    assert database(page, 'answer=[s.gold,s.testData.length];') == [41234,6*1024*1024]
    open_game(41234)
    click('settings')
    with page.expect_download() as download:
        click('export-file')
    saved_file = download.value.path()
    assert saved_file.stat().st_size > 6*1024*1024
    page.locator('#record-file').set_input_files(str(saved_file))
    expect(page.locator('#record-next')).to_contain_text('41,234')
    page.locator('#record-yes').click()
    page.locator('#record-confirm').wait_for(state='hidden')
    page.goto(idle)
    assert database(page, 'answer=s.testData.length;') == 6*1024*1024
    print('OK 6 MiB record, reload, export and reimport by file')

    database(page, "table.put('{bad',key);")
    page.goto(url)
    expect(page.locator('#system-title')).to_have_text('여관을 열지 못했어요')
    click('review-save')
    page.locator('#record-yes').click()
    expect(page.locator('#r-gold')).to_have_text('4.1만')
    page.locator('#loading').wait_for(state='hidden')
    click('settings')
    page.evaluate("""key=>{
        const put=IDBObjectStore.prototype.put,set=Storage.prototype.setItem;
        const quota=()=>{throw new DOMException('test','QuotaExceededError')};
        IDBObjectStore.prototype.put=quota;
        Storage.prototype.setItem=function(k,v){if(k===key)quota();return set.call(this,k,v)};
        window.allowSaving=()=>{IDBObjectStore.prototype.put=put;Storage.prototype.setItem=set};
    }""", KEY)
    click('dev-gold')
    expect(page.locator('#save-error')).to_be_visible()
    page.keyboard.press('Escape')
    expect(page.locator('#save-error')).to_be_visible()
    page.evaluate('allowSaving()')
    page.locator('#save-retry').click()
    expect(page.locator('#save-error')).to_be_hidden()
    page.goto(idle)
    assert database(page, 'answer=s.gold;') == 51234
    print('OK damaged primary, recovery, simulated full disk and retry')
    # When the browser temporarily blocks IndexedDB, an existing small mirror still works.
    page.goto(idle)
    page.evaluate("""key=>{
        const legacy={v:1,season:1,innkeeper:'솔잎',inn:2,examGiftClaimed:true,examGiftMaterialsClaimed:true,gold:2310,heroes:{},parties:[],
          nextGuest:1e9,openingCue:'',dodoringLetter:'read',lastSeen:Date.now(),
          discovered:['dodoring','bami'],guestWorld:{guestbookGuide:'read',introduced:['dodoring','bami']}};
        localStorage.setItem(key,JSON.stringify(legacy));
        localStorage.setItem(key+':db-only','0');
    }""", KEY)
    page.add_init_script("Object.defineProperty(window,'indexedDB',{value:undefined})")
    open_game(2310)
    expect(page.locator('.welcome-gift')).to_have_text('애플북')
    click('close')
    click('settings')
    expect(page.locator('#saved-slots')).to_contain_text('자동 백업을 쓸 수 없어요')
    click('dev-gold')
    page.goto(idle)
    open_game(12310)
    print('OK small save with IndexedDB unavailable')
    # The level-two gift in a legacy save opens the closet before the shop.
    expect(page.locator('#tabs [data-tab="shop"]')).to_be_disabled()
    click('keeper')
    click('wardrobe')
    page.locator('[data-act="wardrobe-category"][data-id="accessory"]').click()
    expect(page.locator('.wardrobe-slot')).to_have_count(1)
    expect(page.locator('.wardrobe-slot')).to_have_attribute('data-id', 'costume-010')
    expect(page.locator('.wardrobe-slot')).to_have_attribute('aria-pressed', 'false')
    click('close')
    click('settings')
    expect(page.locator('.dev-controls')).not_to_contain_text('도도링 진화 장면')
    page.locator('.backup-codes summary').click()
    grant = page.get_by_role('button', name='코스튬 모두 받기')
    click('export')
    grant.click()
    expect(page.locator('#code')).to_have_value('')
    expect(page.locator('#dev-costume-count')).to_have_text('61 / 61')
    expect(grant).to_be_disabled()
    click('export')
    awarded = json.loads(b64decode(page.locator('#code').input_value()))['save']
    assert awarded['costume'] == dict(owned=['costume-010']+[f'costume-{n:03d}' for n in range(1, 62) if n != 10],
                                      equipped={}, tickets=0, pieces=0)
    assert awarded['inn'] == 2 and awarded['gold'] == 12310
    tickets = page.get_by_role('button', name='뽑기권 10장 받기')
    assert tickets.evaluate("""button=>{
        const gold=button.previousElementSibling, a=gold.getBoundingClientRect(), b=button.getBoundingClientRect();
        return gold.dataset.act==='dev-gold' && a.right<=b.left && a.top===b.top &&
            a.width===b.width && a.height===b.height && b.height>=44;
    }""")
    for total in (10, 20):
        tickets.click()
        expect(page.locator('#dev-draw-balance')).to_have_text(f'뽑기권 {total}장')
        expect(page.locator('#code')).to_have_value('')
    click('export')
    credited = json.loads(b64decode(page.locator('#code').input_value()))['save']
    assert credited['costume'] == dict(awarded['costume'], tickets=20)
    assert credited['gold'] == awarded['gold'] and credited['innTickets'] == awarded['innTickets']
    click('close')
    click('keeper')
    click('wardrobe')
    page.locator('[data-act="wardrobe-category"][data-id="bottom"]').click()
    expect(page.locator('.wardrobe-slot')).to_have_count(10)
    expect(page.locator('.wardrobe-slot[data-id="costume-060"]')).to_have_accessible_name('빛바랜 청바지 · 영웅 · 하의')
    page.locator('.wardrobe-slot[data-id="costume-003"]').click()
    page.locator('[data-act="wardrobe-category"][data-id="accessory"]').click()
    fringe = page.locator('.wardrobe-slot[data-id="costume-023"]')
    expect(fringe).to_have_accessible_name('블랙 시스루 숏컷 · 일반 · 장식')
    expect(fringe.locator('.costume-icon')).to_have_attribute('src', re.compile('023-black-fringe/icon'))
    page.locator('.wardrobe-slot[data-id="costume-004"]').click()
    fringe.click()
    expect(page.locator('.wardrobe .proposed')).to_contain_text('블랙 시스루 숏컷')
    bob = page.locator('.wardrobe-slot[data-id="costume-024"]')
    expect(bob).to_have_accessible_name('블랙 시스루 단발 · 일반 · 장식')
    expect(bob.locator('.costume-icon')).to_have_attribute('src', re.compile('024-black-bob/icon'))
    bob.click()
    expect(fringe).to_have_attribute('aria-pressed', 'false')
    expect(bob).to_have_attribute('aria-pressed', 'true')
    expect(page.locator('.wardrobe .proposed')).to_contain_text('블랙 시스루 단발')
    click('wardrobe-apply')
    open_game(12310)
    assert page.evaluate('key=>JSON.parse(localStorage.getItem(key)).costume.equipped', KEY) == {
        'bottom':'costume-003', 'accessory':'costume-004', 'hair':'costume-024'}
    click('settings')
    expect(grant).to_be_disabled()
    expect(page.locator('#dev-draw-balance')).to_have_text('뽑기권 20장')
    print('OK all costumes before shop unlock, export, equip and reload')
    assert not errors, errors
    ctx.close()


def check_costume(browser, url):
    """Move old tickets, draw, dress up and restore the same clothes from a code."""
    ctx = browser.new_context(locale='ko-KR', viewport={'width': 1024, 'height': 600}, has_touch=True)
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.set_default_timeout(12000)
    page.goto(url+'version.json')
    page.evaluate("""key=>{
        const ids=['dodoring','bami','haeba','puru','dor','namuna','jinuk','bosong','yeoul','beoseo','danhong','chamusae','soongi'];
        localStorage.setItem('moonlight-inn-v1:dev:confirmed-release','999.0/999.0');
        localStorage.setItem('moonlight-inn-v1:dev:music-volume','0');
        localStorage.setItem(key,JSON.stringify({
          v:1,season:1,inn:3,examGiftClaimed:true,examGiftMaterialsClaimed:true,welcomeLevels:[2,3],innkeeper:'솔잎',openingCue:'',dodoringLetter:'read',nextGuest:1e12,
          heroes:{},parties:[],guests:[],gold:50000,lastSeen:Date.now(),discovered:ids,boardBuilt:true,
          costume:{tickets:0,pieces:5,owned:['demo-forest'],equipped:{hat:'demo-forest'}},
          merchant:{firstVisitAt:Date.now()-300000},guestWorld:{items:{'costume-gacha-ticket':5},
          introduced:ids,merchantGuide:'read',guestbookGuide:'read',itemGuide:'read',preferenceGuide:'read'}
        }));
    }""", KEY)
    page.goto(url)
    expect(page.locator('#loading')).to_be_hidden()

    def click(action):
        page.locator(f'button[data-act="{action}"]:visible').last.click()

    def wardrobe():
        return page.evaluate('key=>JSON.parse(localStorage.getItem(key)).costume', KEY)

    page.locator('#tabs [data-tab="shop"]').click()
    # Pieces and gold cannot pay for a cash offer.
    page.locator('[data-act="shop-tab"][data-id="cash"]').tap()
    expect(page.locator('[data-act="costume-exchange"]')).to_be_disabled()
    expect(page.locator('[data-act="rename-exchange"]')).to_be_disabled()
    # Buying inn tickets must not spend or grant costume draws.
    page.locator('[data-act="shop-tab"][data-id="ticket"]').tap()
    wallet = page.locator('[data-shop-balance="gold"],[data-shop-balance="innTickets"]')
    draws = page.locator('[data-shop-balance="tickets"]')
    pieces = page.locator('[data-shop-balance="pieces"]')
    expect(page.locator('#r-gold')).to_be_hidden()
    expect(draws).to_have_text('5')
    expect(pieces).to_have_text('5')
    offers = page.locator('[data-act="ticket-buy"]')
    expect(wallet).to_have_text(['50,000', '0'])
    expect(offers).to_have_text(['5,000', '25,000', '50,000', '150,000', '250,000'])
    expect(offers.locator('img.currency-icon')).to_have_count(5)
    expect(offers.nth(3)).to_be_disabled()
    offers.nth(2).tap()
    expect(page.locator('#ticket-confirm-title')).to_have_text('여관 티켓 10장 구매')
    expect(page.locator('[data-act="ticket-confirm"]')).to_have_text('50,000')
    expect(page.locator('[data-act="ticket-confirm"] img')).to_have_attribute('src', re.compile('oak-leaf-coin'))
    click('close')
    expect(wallet).to_have_text(['50,000', '0'])
    offers.nth(2).tap()
    click('ticket-confirm')
    expect(wallet).to_have_text(['0', '10'])
    expect(offers.first).to_be_disabled()

    # Changing the tab must not move the sign, balances or menu, and every tab uses a shelf of the same size.
    def shop_layout(tab):
        page.locator(f'[data-act="shop-tab"][data-id="{tab}"]').tap()
        return page.locator('.shop2').evaluate("""shop=>{
            const fixed=shop.querySelectorAll('.shop2-main, #shop-title, [data-shop-balance="gold"], [data-shop-balance="innTickets"], .shop2-tabs, .shop2-tabs button');
            return Array.from(fixed,el=>{
                const {left,top,width,height}=el.getBoundingClientRect();
                return [left,top,width,height];
            });
        }""")

    # Every goods tab uses the same three by two shelf down to the foot of the shop. Goods come first and empty places follow.
    def check_shelf(goods):
        assert page.locator('.shop2-main').evaluate("""(main,goods)=>{
            const box=main.getBoundingClientRect(), view=main.closest('#view').getBoundingClientRect();
            const grid=main.querySelector('.shop2-grid').getBoundingClientRect(), cells=[...main.querySelectorAll('.shop2-grid>*')];
            const top=grid.top-box.top, bottom=box.bottom-grid.bottom;
            const left=grid.left-box.left, right=box.right-grid.right;
            return cells.length===6 && cells.every((el,i)=>el.matches(i<goods?'article':'.shop2-empty')) &&
                box.bottom<=view.bottom && view.bottom-box.bottom<=5 &&
                Math.min(top,bottom,left,right)>=14 && Math.abs(left-right)<1 && Math.abs(top-bottom)<1 &&
                [...main.querySelectorAll('article img:not(.currency-icon)')].every(img=>{
                    const slot=img.parentElement.getBoundingClientRect(), icon=img.getBoundingClientRect();
                    return Math.abs(slot.width-slot.height)<1 && getComputedStyle(img).objectFit==='contain' &&
                        icon.top>slot.top && icon.bottom<slot.bottom && icon.left>slot.left && icon.right<slot.right;
                });
        }""", goods)

    # The draw artwork is centred inside the shelf's wooden rim and leaves only the rim above and below.
    def check_stage():
        assert page.locator('.shop2-gacha').evaluate("""el=>{
            const box=el.closest('.shop2-main').getBoundingClientRect(), art=el.getBoundingClientRect();
            const left=art.left-box.left, right=box.right-art.right;
            return Math.abs(left-right)<1 && left>=9 &&
                [art.top-box.top, box.bottom-art.bottom].every(gap=>gap>=9 && gap<13);
        }""")

    def check_exchange(tab, price, icon):
        shelf = page.locator(f'.shop2-exchange[data-id="{tab}"]')
        names = ['코스튬 뽑기권', '닉네임 변경권' if tab == 'cash' else '여관 티켓']
        expect(shelf.locator('article')).to_have_count(len(names))
        expect(shelf.locator('h3')).to_have_text(names)
        expect(shelf.locator('.shop2-qty')).to_have_text(['×1'] * len(names))
        if tab == 'cash':
            rename = shelf.locator('[data-act="rename-exchange"]')
            expect(rename).to_have_text('×1')
            expect(rename.locator('img')).to_have_attribute('src', re.compile('inn-voucher'))
        else:
            ticket = shelf.locator('[data-act="piece-ticket"]')
            expect(ticket).to_have_text(price)
            expect(ticket.locator('img')).to_have_attribute('src', re.compile('icon-piece'))
        expect(shelf.locator('p')).to_have_count(0)
        button = shelf.locator('[data-act="costume-exchange"]')
        expect(button).to_have_text(price)
        expect(button.locator('img')).to_have_attribute('src', re.compile(icon))
        expect(page.locator('.shop2-top [data-shop-balance="tickets"]')).to_have_text('5')
        expect(page.locator('.shop2-top [data-shop-balance="pieces"]')).to_have_text('5')
        assert page.locator('.shop2-top').evaluate('''header=>{
            const bar=header.querySelector('.shop2-wallet').getBoundingClientRect();
            const r=header.getBoundingClientRect();
            return Math.abs(bar.right-r.right)<1 && bar.height<=r.height &&
                [...header.querySelectorAll('b')].every(b=>b.getBoundingClientRect().top<bar.top+18);
        }''')
        return button

    for width, height in [(1920, 1080), (1280, 680), (1024, 600)]:
        page.set_viewport_size(dict(width=width, height=height))
        reference = shop_layout('ticket')
        check_shelf(5)
        assert shop_layout('cash') == reference
        check_shelf(2)
        expect(check_exchange('cash', '×1', 'inn-voucher')).to_be_enabled()
        assert shop_layout('piece') == reference
        check_shelf(2)
        expect(check_exchange('piece', '×10', 'icon-piece')).to_be_disabled()
        assert shop_layout('costume') == reference
        check_stage()
    expect(draws).to_have_text('5')
    expect(pieces).to_have_text('5')
    expect(page.locator('.shop2-pull')).to_have_text(['1회 뽑기×1', '5+1회 뽑기×5'])
    expect(page.locator('.shop2-pull img.currency-icon')).to_have_count(2)
    expect(page.locator('.shop2-pull strong')).to_have_text(['1회 뽑기', '5+1회 뽑기'])
    # The controls stay over the artwork, including on short landscape screens.
    stage = page.locator('.shop2-gacha')
    expect(stage.locator('.draw-panel')).to_have_attribute('src', re.compile(r'/shop/feature/reading-cafe\.webp\?h='))
    # 주인공은 뽑을 수 있는 의상 가운데 가장 높은 등급의 가장 새것이다. 새 의상을 넣어도 시험을 고치지 않는다.
    grades = '일반 희귀 레어 고급 영웅 전설 유니크 레전드'.split()
    drawn = [(grades.index(grade), int(number), name) for number, name, grade in re.findall(
        r"\{id:'costume-\d+',number:(\d+),[^\n]*?name:'([^']+)',grade:'([^']+)'",
        (ROOT / 'dev/index.html').read_text(encoding='utf-8')) if name != '애플북']
    expect(stage.locator('.draw-name')).to_have_text(re.compile(r'\s*'.join(max(drawn)[2].split())))
    # 납작한 의상도 화면에 보이는 크기보다 크게 그려 두어 흐려지지 않는다.
    page.wait_for_function("""() => {
        const canvas=document.querySelector('.draw-hero canvas');
        return canvas.width!==300 && Math.min(canvas.clientWidth/canvas.width,canvas.clientHeight/canvas.height)*devicePixelRatio<=1;
    }""")
    assert stage.evaluate("""el=>{
        const r=el.getBoundingClientRect(), view=document.querySelector('#view').getBoundingClientRect();
        const [a,b]=[...el.querySelectorAll('.shop2-pull')].map(btn=>btn.getBoundingClientRect());
        return r.top>=view.top && r.bottom<=view.bottom+1 &&
            a.right<b.left && Math.abs(a.width-b.width)<1 && a.top===b.top &&
            [...el.querySelectorAll('button')].every(btn=>{
                const p=btn.getBoundingClientRect();
                return p.height>=44 && p.bottom<=r.bottom && p.left>=r.left && p.right<=r.right;
            });
    }""")
    expect(stage.locator('.costume-samples, .shop2-pool, [data-act=wardrobe], [data-act=costume-preview]')).to_have_count(0)
    click('costume-rates')
    expect(page.locator('.wardrobe-back')).to_have_count(0)
    expect(page.locator('.costume-rates tbody tr')).to_have_count(6)
    expect(page.locator('.costume-rates tbody tr > *')).to_have_text([
        '일반', '40.2%', '1개', '희귀', '28.4%', '2개', '레어', '17.2%', '3개', '고급', '9.1%', '5개', '영웅', '3%', '8개', '전설', '2%', '10개'])
    click('close')
    assert wardrobe() == dict(tickets=5, pieces=5, owned=['costume-010'], equipped={})

    def open_wardrobe():
        page.locator('#tabs [data-tab="inn"]').tap()
        click('keeper')
        click('wardrobe')

    folders = ('001-white-tee', '002-black-shorts', '003-olive-skirt', '004-peach-paint')
    icon, shorts_icon, skirt_icon, paint_icon = [re.compile('/'+folder+r'/icon\.webp\?h=') for folder in folders]
    open_wardrobe()
    panel = page.locator('.wardrobe')
    comparison = panel.locator('.wardrobe-comparison')
    current = comparison.locator('.worn')
    proposed = comparison.locator('.proposed')

    def expect_empty_comparison():
        expect(comparison).to_be_visible()
        expect(comparison).to_be_empty()
        expect(comparison.locator('*')).to_have_count(0)

    expect_empty_comparison()
    reset = panel.locator('[data-act="wardrobe-clear"]')
    apply = panel.locator('[data-act="wardrobe-apply"]')
    stats = comparison.locator('[data-stat]')
    colors = """rows=>rows.map(row=>['dt','dd','b','em'].map(tag=>getComputedStyle(row.querySelector(tag)).color))"""

    def check_box_frames(root):
        # The visible stroke starts 40 source pixels inside each grade image (10px art saved at 4x).
        assert root.locator('.costume-tile > .grade-frame').evaluate_all("""frames=>frames.length>0 && frames.every(frame=>{
            const css=getComputedStyle(frame), rect=frame.getBoundingClientRect();
            const box=frame.parentElement.getBoundingClientRect();
            const margin=40*parseFloat(css.borderImageWidth)/parseFloat(css.borderImageSlice);
            return Math.abs(parseFloat(css.borderImageOutset)-margin)<.5 &&
                ['left','top','right','bottom'].every(side=>Math.abs(rect[side]-box[side])<.5);
        })""")

    def check_stat_change(kind, amounts, totals):
        expect(comparison.locator('em.' + kind)).to_have_text(amounts)
        expect(comparison.locator('dd b')).to_have_text(totals)
        expect(stats).to_have_count(len(amounts))
        for label, current_value, result, delta in stats.evaluate_all(colors):
            assert label == result == delta and label != current_value
            red, green, blue = map(int, re.findall(r'\d+', delta))
            assert green > max(red, blue) if kind == 'gain' else red > max(green, blue)

    def inspect_piece(name, grade, bonuses=(), labels=None):
        saved = wardrobe()
        source = comparison.get_by_role('button', name=name + ' 정보', exact=True)
        source.tap()
        info = comparison.locator('.wardrobe-info')
        expect(info.locator('.wardrobe-caption')).to_have_text(f'{name} [{grade}]')
        expect(info.locator('.wardrobe-description')).to_have_count(0)
        expect(info.locator('dd')).to_have_text(list(bonuses))
        if bonuses:
            check_box_frames(info)
            expect(info.locator('dt')).to_have_text(labels or ['공격력', '최대 체력', '운'][:len(bonuses)])
            expect(info.locator('.gain')).to_have_text(list(bonuses))
            assert stats.evaluate_all("""rows=>rows.every((row,i)=>
                !i||rows[i-1].getBoundingClientRect().bottom<=row.getBoundingClientRect().top+.5)""")
        info.get_by_role('button', name='착용 비교로 돌아가기').tap()
        expect(source).to_be_focused()
        assert wardrobe() == saved

    back = panel.get_by_role('button', name='내 정보로 돌아가기')
    assert back.evaluate("""button=>{
        const box=button.getBoundingClientRect(), header=button.closest('header');
        const title=header.querySelector('h2').getBoundingClientRect();
        const close=header.querySelector('.inn-close').getBoundingClientRect();
        return box.width>=44 && box.height>=44 && box.top===close.top &&
            box.right<=title.left && title.right<=close.left;
    }""")
    categories = panel.get_by_role('group', name='의상 분류')
    labels = ['모자', '얼굴', '상의', '하의', '신발', '장갑', '등', '배경', '장식', '효과']
    bookmarks = categories.locator('button')
    assert bookmarks.evaluate_all("tabs=>tabs.map(b=>b.getAttribute('aria-label'))") == labels
    assert bookmarks.evaluate_all("""tabs=>{
        const grid=document.querySelector('.wardrobe-grid').getBoundingClientRect();
        return new Set(tabs.map(b=>b.querySelector('path').getAttribute('d'))).size===tabs.length &&
            tabs.every(b=>{
                const rect=b.getBoundingClientRect();
                return !b.textContent.trim() && b.title===b.getAttribute('aria-label') &&
                    b.querySelector('svg').getBoundingClientRect().width>0 && rect.height>=44 &&
                    (rect.bottom===grid.top || [0,4,52].some(gap=>Math.abs(grid.top-rect.bottom-gap)<1));
            });
    }""")
    active = categories.locator('[aria-pressed="true"]')
    grid = panel.locator('.wardrobe-grid')

    def expect_hats():
        expect(active).to_have_accessible_name('모자')
        expect(grid.locator('button')).to_have_count(0)

    def choose(name):
        categories.get_by_role('button', name=name, exact=True).tap()
        expect(active).to_have_accessible_name(name)

    # Both buttons use the shared wooden face, which turns grey while there is nothing to restore or apply.
    def check_actions():
        for button in (reset, apply):
            face = 'wood' if button.is_enabled() else 'disabled'
            expect(button).to_have_css('border-image-source', re.compile(rf'/windows-f/button-{face}\.webp\?h='))
            expect(button).to_have_css('background-image', 'none')

    expect_hats()
    choose('상의')
    expect(panel).not_to_contain_text('흰 티')
    expect(panel).not_to_contain_text('전체 보기')
    expect(grid.locator('li[aria-hidden="true"]')).to_have_count(20)
    expect(grid.locator('button')).to_have_count(0)
    expect(panel.locator('[data-act="wardrobe-apply"]')).to_be_disabled()
    expect(panel.locator('[data-act="wardrobe-clear"]')).to_be_disabled()
    actions = panel.locator('.wardrobe-preview .costume-actions button')
    expect(actions).to_have_text(['기본 모습', '적용'])
    assert actions.evaluate_all("""buttons=>{
        const [a,b]=buttons.map(el=>el.getBoundingClientRect());
        const preview=buttons[0].closest('.wardrobe-preview');
        const portrait=preview.querySelector('.keeper-figure').getBoundingClientRect();
        return a.top>=portrait.bottom && a.right<=b.left && b.right<=preview.getBoundingClientRect().right+1 &&
            a.top===b.top && Math.abs(a.width-b.width)<1 && a.height===b.height && a.height>=44 &&
            buttons.every(el=>el.clientWidth+1>=el.scrollWidth && el.clientHeight+1>=el.scrollHeight);
    }""")
    check_actions()
    back.tap()
    expect(page.locator('#keeper-title')).to_have_text('내 정보')
    expect(page.locator('.keeper-closet')).to_be_focused()
    click('close')

    page.locator('#tabs [data-tab="shop"]').tap()

    def draw(cost, numbers, *, skip=False, reduced=False):
        page.wait_for_function('!!window.Phaser')
        # Track the actual Phaser instances across consecutive draws and reloads.
        page.evaluate('''()=>{
            if(window.drawGames!==undefined)return;
            window.drawGames=0;
            Phaser.Game=class extends Phaser.Game {
                constructor(config){
                    super(config);
                    window.drawGames++;
                    // Keep the last painted frame when the new-outfit dialog replaces the canvas.
                    window.drawFrame=null;
                    this.events.on('postrender',()=>{
                        const cv=this.canvas;
                        if(window.drawFrame || (cv.isConnected && !cv.closest('[data-reveal=result]')))return;
                        const frame=window.drawFrame=cv.cloneNode();
                        frame.getContext('2d').drawImage(cv,0,0);
                    });
                    this.events.once('destroy',()=>window.drawGames--);
                }
            };
        }''')
        page.emulate_media(reduced_motion='reduce' if reduced else 'no-preference')
        button = page.locator(f'[data-act="costume-draw"][data-i="{cost}"]')
        expect(button).to_be_enabled()
        before = wardrobe()
        button.evaluate("""(btn,numbers)=>{
            const random=Math.random;
            const rolls=numbers.flatMap(n=>n==='퍼'?[.6,1.5/6]:n==='스트링'?[.6,.5/6]:[0,(n-.5)/28]);
            try{Math.random=()=>rolls.shift()??random();btn.click();}finally{Math.random=random;}
        }""", numbers)
        result = page.locator('.costume-results')
        award = page.get_by_role('dialog', name='코스튬 획득')
        paid = wardrobe()
        fresh = [key for key in paid['owned'] if key not in before['owned']]
        rare_duplicates = sum(numbers.count(key) - int(item in fresh)
                              for key, item in [('스트링', 'costume-020'), ('퍼', 'costume-022')])
        assert paid['pieces']-before['pieces'] == len(numbers)-len(fresh)+rare_duplicates
        assert paid['tickets'] == before['tickets']-cost
        expect(result.locator('[data-act=wardrobe], .costume-tile')).to_have_count(0)
        if not reduced:
            expect(result).to_have_attribute('data-reveal', 'playing')
            expect(award).to_have_count(0)
            assert result.evaluate("""el=>{
                const box=el.getBoundingClientRect(), stage=document.querySelector('.shop2-gacha').getBoundingClientRect();
                // The scene covers the whole display panel.
                return ['left','top','width','height'].every(k=>Math.abs(box[k]-stage[k])<1);
            }""")
            page.keyboard.press('Escape')
            expect(result).to_be_visible()
            if skip:
                result.get_by_role('button', name='건너뛰기').tap()
        if fresh:
            expect(award).to_be_visible(timeout=11000)
            expect(result).to_have_count(0)
            expect(award.locator('.costume-icon')).to_have_count(len(fresh))
            expect(award.locator('li')).to_have_count(len(fresh))
            expect(award).not_to_contain_text('조각')
            page.wait_for_function('window.drawGames===0')
            assert award.evaluate("""panel=>{
                return panel.scrollHeight<=panel.clientHeight+1 && [...panel.querySelectorAll('li')].every(cell=>{
                    const img=cell.querySelector('img.costume-icon'), label=cell.lastElementChild;
                    return img.naturalWidth>0 && img.checkVisibility({opacityProperty:true}) &&
                        label.checkVisibility({opacityProperty:true}) && label.textContent.trim() &&
                        label.offsetWidth<=cell.offsetWidth+1;
                });
            }""")
        else:
            expect(result).to_have_attribute('data-reveal', 'result', timeout=11000)
            expect(award).to_have_count(0)
            expect(result.locator('.draw-skip,.costume-icon')).to_have_count(0)
            expect(result.locator('.costume-prizes .is-duplicate')).to_have_count(len(numbers))
            # 중복 변환 마지막 장면은 한 칸과 여섯 칸 각각에 맞는 크기로 그린다.
            shard = result.locator('.costume-prizes img').first
            edge = 144 if cost == 5 else 252
            expect(shard).to_have_js_property('naturalWidth', edge)
            expect(shard).to_have_js_property('naturalHeight', edge)
            assert page.evaluate('window.drawGames') == 1
            expect(result.locator('.draw-stage canvas')).to_have_count(1)
        assert wardrobe() == paid
        assert page.evaluate("""()=>{
            const cv=window.drawFrame;
            const data=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data;
            return Math.min(cv.width/816,cv.height/558)===1 && !data[3] && data.some((v,i)=>i%4===3&&v>0);
        }""")

    def dismiss_rewards():
        page.wait_for_timeout(170)  # A tap that skipped the animation cannot also dismiss the result.
        page.locator('.draw-action, .sheet:has(.costume-award) [data-act="close"]').tap()
        expect(page.locator('.costume-results, .costume-award')).to_have_count(0)
        page.wait_for_function('window.drawGames===0')

    # The first tee goes into the closet and five duplicates earn a piece each.
    draw(5, [1]*6)
    # Inspect the actual six drawings too. Only the five converted gems have blue facets.
    # The shadows of the redrawn white tee are up to 22 levels bluer than red; the facets go far beyond 30.
    assert page.evaluate("""()=>{
        const canvas=window.drawFrame;
        const ctx=canvas.getContext('2d');
        return Array.from({length:6},(_,i)=>{
            // The scene may be wider or taller than 816x558; the prizes stay centred in it.
            const x=(canvas.width-816)/2+184+(i%3)*224, y=(canvas.height-558)/2+171+Math.floor(i/3)*216;
            const pixels=ctx.getImageData(x-85,y-85,170,170).data;
            let blue=0, opaque=0;
            for(let p=0;p<pixels.length;p+=4){
                if(pixels[p+3]<200)continue;
                opaque++;
                if(pixels[p+2]>pixels[p]+30)blue++;
            }
            return opaque>1000 && (i===0 ? blue===0 : blue>opaque*.1);
        }).every(Boolean);
    }""")
    expect(page.locator('.costume-award li')).to_have_text('흰 티')
    assert wardrobe() == dict(tickets=0, pieces=10, owned=['costume-010','costume-001'], equipped={})
    dismiss_rewards()
    open_wardrobe()
    expect_hats()
    for name in labels:
        choose(name)
        expect(grid.locator('button')).to_have_count(1 if name in ('상의', '장식') else 0)
    choose('상의')
    expect(page.locator('.wardrobe-slot')).to_have_count(1)
    expect(page.locator('.wardrobe-slot .costume-icon')).to_have_attribute('src', icon)
    slot = panel.locator('.wardrobe-slot')
    PREVIEW = '.wardrobe .wardrobe-preview img'
    preview = page.locator(PREVIEW)

    poses = ('front-right', 'right', 'back-right', 'back', 'back-left', 'left', 'front-left', 'front')
    facings = ('앞오른쪽', '오른쪽', '뒤오른쪽', '뒷면', '뒤왼쪽', '왼쪽', '앞왼쪽', '정면')

    def expect_look(image, *worn, pose='front-right', paint=False):
        """Compare the game canvas with the original drawings, listed from the innermost layer.

        The redrawn keeper (art/player/base3/dots) shows only while every worn piece has been redrawn.
        One older piece brings back the older body and clothes (art/player/hd) for the whole figure.
        """
        layers = [[f'base3/dots/{name}/stand-{pose}.webp', 0, 0] for name in ('light' if paint else 'charcoal', *worn)]
        fresh = all((ROOT / 'art/player' / path).is_file() for path, _, _ in layers)
        if fresh:
            # The hands hang in front of trousers and skirts, and a top trims what would stick out from under it.
            redrawn = json.loads((ROOT / 'art/player/base3/wear.json').read_text(encoding='utf-8'))
            slots = {redrawn[name]['slot']: number for number, name in enumerate(worn, 1)}
            parts = '../../dev/img/innkeeper'
            arms = [f"{parts}/{'light' if paint else 'charcoal'}/arms-{pose}.webp", 0, 0]
            if 'bottom' in slots and redrawn[worn[slots['bottom'] - 1]].get('high'):
                # A high waist goes over the top. Only the sleeves come back in front of it.
                bottom = layers[slots['bottom']]
                rest = [bottom, arms]
                if 'top' in slots:
                    top = layers[slots['top']][0]
                    rest += [[top, 0, 0, f"{parts}/{worn[slots['bottom'] - 1]}/waist-{pose}.webp", bottom[0]],
                             [top, 0, 0, f"{parts}/{worn[slots['top'] - 1]}/trunk-{pose}.webp"]]
                layers = [layers[0], *rest]
            elif 'bottom' in slots:
                trim = f"{parts}/{worn[slots['top'] - 1]}/cut-{pose}.webp" if 'top' in slots else ''
                if trim and (ROOT / 'art/player' / trim).is_file():
                    layers[slots['bottom']].append(trim)
                layers.insert(slots['bottom'] + 1, arms)
        else:
            cell = (poses.index(pose) + 1) % 8  # The sheets start from the front, four to a row.
            layers = [[f'hd/{name}/standing.png', cell % 4 * 256, cell // 4 * 256]
                      for name in ('004-peach-paint' if paint else '000-body', *worn)]
        compare = """async ([image,layers,fresh])=>{
            const img=document.querySelector(image), side=img.naturalWidth, dots=fresh?512:256;
            if(!img.complete || !side || img.naturalHeight!==side)return false;
            // Every dot of the older 256px drawing becomes a square of whole pixels.
            // The redrawn 512px one is resized smoothly to the exact size it has on the screen.
            if(!fresh && side%256)return false;
            if(fresh && Math.abs(side-img.getBoundingClientRect().height*devicePixelRatio)>1)return false;
            const flat=document.createElement('canvas'), pen=flat.getContext('2d');
            flat.width=flat.height=dots;
            const canvas=document.createElement('canvas');
            canvas.width=canvas.height=side;
            const ctx=canvas.getContext('2d',{willReadFrequently:true});
            ctx.drawImage(img,0,0);
            const actual=ctx.getImageData(0,0,side,side).data;
            ctx.clearRect(0,0,side,side);
            const load=async path=>{
                const art=new Image();
                art.src='/art/player/'+path;
                await art.decode();
                return art;
            };
            for(const [path,x,y,...trims] of layers){
                const piece=document.createElement('canvas'), cut=piece.getContext('2d');
                piece.width=piece.height=dots;
                cut.drawImage(await load(path),x,y,dots,dots,0,0,dots,dots);
                cut.globalCompositeOperation='destination-out';
                for(const trim of trims)cut.drawImage(await load(trim),0,0);
                pen.drawImage(piece,0,0);
            }
            ctx.imageSmoothingEnabled=fresh;
            ctx.imageSmoothingQuality='high';
            ctx.drawImage(flat,0,0,side,side);
            const expected=ctx.getImageData(0,0,side,side).data;
            return actual.every((v,i)=>v===expected[i]);
        }"""
        # Drawing is asynchronous, so give this look a moment to replace the one before it.
        # wait_for_function would accept the promise itself as true, so read each answer instead.
        for _ in range(25):
            if page.evaluate(compare, [image, layers, fresh]) is True:
                return
            page.wait_for_timeout(200)
        raise AssertionError(f'{image} does not show {[layer[0] for layer in layers]}')

    def check_tee(saved, wearing, shorts=False):
        # The glow tracks saved equipment. The pressed state tracks the preview.
        expected = {'top': 'costume-001'} if saved else {}
        if shorts:
            expected['bottom'] = 'costume-002'
        assert wardrobe()['equipped'] == expected
        expect(slot).to_have_attribute('aria-pressed', 'true' if wearing else 'false')
        expect(panel.locator('.wardrobe-slot[data-equipped]')).to_have_count(int(saved))
        pose = poses[facings.index(preview.get_attribute('alt').removeprefix('의상 미리보기 · '))]
        expect_look(PREVIEW, *['002-black-shorts'] * shorts, *['001-white-tee'] * wearing, pose=pose)
        expect(apply).to_be_enabled(enabled=saved != wearing)
        turned = preview.get_attribute('alt') != '의상 미리보기 · 앞오른쪽'
        expect(reset).to_be_enabled(enabled=saved != wearing or turned)
        check_actions()
        if saved == wearing:
            expect_empty_comparison()

    before = wardrobe()
    check_tee(False, False)
    click('wardrobe-pick')
    check_tee(False, True)
    expect(current.locator('[data-slot="top"] .wardrobe-empty')).to_have_count(1)
    expect(proposed.locator('strong')).to_have_text('흰 티')
    expect(proposed.locator('.wardrobe-grade')).to_have_text('[일반]')
    expect(comparison.locator('.wardrobe-stats')).to_have_count(0)
    inspect_piece('흰 티', '일반')
    click('wardrobe-clear')
    expect(proposed).to_have_count(0)
    check_tee(False, False)
    click('wardrobe-pick')
    expect(grid.locator('li:first-child button')).to_have_accessible_name('흰 티 · 일반 · 상의')
    expect(grid.locator('li[aria-hidden="true"]')).to_have_count(19)
    expect(grid).to_have_text('')
    expect(panel.locator('.wardrobe-label, .wardrobe-facing output')).to_have_count(0)
    # The first piece and the empty spaces share one square grid, even after resizing.
    for width, height in [(1280, 800), (1024, 540), (740, 600), (1024, 600)]:
        page.set_viewport_size(dict(width=width, height=height))
        expect(grid.locator('li')).to_have_count(20)
        assert bookmarks.evaluate_all("""tabs=>{
            const grid=document.querySelector('.wardrobe-grid').getBoundingClientRect();
            const cols=getComputedStyle(tabs[0].parentElement).gridTemplateColumns.split(' ').length;
            return tabs.length===10 && [5,10].includes(cols) && tabs.every((tab,i)=>{
                const rect=tab.getBoundingClientRect();
                const gap=cols===10?0:i<5?52:4;
                return Math.abs(rect.bottom-grid.top+gap)<1 && Math.abs(rect.left-grid.left-i%cols*(grid.width+4)/cols)<1;
            });
        }""")
        assert panel.evaluate("""panel=>{
            const [left,middle,right]=[...panel.querySelector('.wardrobe-body').children].map(el=>el.getBoundingClientRect());
            const portrait=panel.querySelector('.keeper-figure').getBoundingClientRect();
            const arrows=panel.querySelectorAll('.wardrobe-facing button');
            const paper=getComputedStyle(panel.querySelector('.wardrobe-body')).backgroundImage;
            return paper.includes('/guestbook/paper.webp') && Math.abs(portrait.width*4/3-portrait.height)<1 &&
                arrows.length===2 && [...arrows].every(button=>Math.abs(button.getBoundingClientRect().top-portrait.top)<6) &&
                left.right<middle.left && middle.right<right.left &&
                Math.abs((middle.left-left.right)-(right.left-middle.right))<1 &&
                [left,right].every(rect=>Math.abs(rect.top-middle.top)<1 && Math.abs(rect.bottom-middle.bottom)<1);
        }""")
        # A window taller than its frame hides the bottom edges. Finish the other checks before failing on it.
        over = panel.evaluate("""panel=>{
            const sheet=panel.closest('.sheet');
            return [sheet.scrollWidth-sheet.clientWidth, sheet.scrollHeight-sheet.clientHeight];
        }""")
        if max(over) > 1:
            errors.append(f'{width}x{height} 화면에서 옷장이 창틀보다 가로 {over[0]}px, 세로 {over[1]}px 커서 잘림')
        assert grid.evaluate("""(grid,cols)=>{
            const cells=[...grid.querySelectorAll('li')].map(el=>el.getBoundingClientRect());
            const first=cells[0];
            // A short wardrobe allows vertical scrolling. The last slot must be reachable.
            grid.scrollTop=grid.scrollHeight;
            const last=grid.querySelector('li:last-child').getBoundingClientRect();
            const visible=last.bottom<=grid.getBoundingClientRect().bottom+1 && last.top>=grid.getBoundingClientRect().top-1;
            grid.scrollTop=0;
            return grid.scrollWidth<=grid.clientWidth+1 && visible &&
                (grid.scrollHeight<=grid.clientHeight+1 || getComputedStyle(grid).overflowY==='auto') &&
                cells.every((cell,i)=>Math.abs(cell.width-cell.height)<1 &&
                    Math.abs(cell.width-first.width)<1 && cell.x===cells[i%cols].x &&
                    cell.y===cells[i-i%cols].y);
        }""", 5)
    check_tee(False, True)
    turn = page.locator('.wardrobe-facing [data-step="1"]')
    first = preview.get_attribute('src')
    choose('장갑')
    expect(slot).to_have_count(0)
    expect(preview).to_have_attribute('src', first)
    choose('상의')
    check_tee(False, True)

    # Turn through all eight directions, including the wraparound.
    def check_poses(*worn, paint=False):
        first = preview.get_attribute('src')
        for pose in poses:
            expect_look(PREVIEW, *worn, pose=pose, paint=paint)
            previous = preview.get_attribute('src')
            turn.click()
            expect(preview).not_to_have_attribute('src', previous)
        expect(preview).to_have_attribute('src', first)
        expect(preview).to_have_attribute('alt', '의상 미리보기 · 앞오른쪽')

    def preview_bottom(item):
        choose('하의')
        # Both outfits use data URLs. Wait for the new layers before recording the first pose.
        expect(preview).to_have_attribute('src', re.compile('^data:image/'))
        previous = preview.get_attribute('src')
        grid.locator(f'[data-id="{item}"]').tap()
        expect(preview).not_to_have_attribute('src', previous)

    check_poses('001-white-tee')
    assert wardrobe() == before
    choose('배경')
    turn.tap()
    expect(preview).to_have_attribute('alt', '의상 미리보기 · 오른쪽')
    expect(panel.locator('[data-act="wardrobe-apply"]')).to_be_enabled()
    click('wardrobe-apply')
    expect(active).to_have_accessible_name('배경')
    expect(preview).to_have_attribute('alt', '의상 미리보기 · 오른쪽')
    choose('상의')
    check_tee(True, True)
    expect(reset).to_be_enabled()
    expect(apply).to_be_disabled()
    reset.tap()
    expect(preview).to_have_attribute('src', first)
    expect(preview).to_have_attribute('alt', '의상 미리보기 · 앞오른쪽')
    expect(reset).to_be_disabled()
    check_tee(True, True)
    click('close')
    page.locator('#tabs [data-tab="shop"]').tap()
    expect(page.locator('[data-act="costume-draw"]').first).to_be_disabled()
    page.locator('[data-act="shop-tab"][data-id="piece"]').click()
    click('costume-exchange')
    expect(page.locator('[data-act="costume-confirm"]')).to_have_text('×10')
    expect(page.locator('[data-act="costume-confirm"] img')).to_have_attribute('src', re.compile('icon-piece'))
    click('costume-confirm')
    expect(draws).to_have_text('1')
    expect(pieces).to_have_text('0')
    expect(page.locator('[data-act="costume-exchange"]')).to_be_disabled()
    equipped = wardrobe()
    assert equipped == dict(tickets=1, pieces=0, owned=['costume-010','costume-001'], equipped={'top':'costume-001'})
    # The exchange ticket yields shorts. Previewing them must keep the tee on.
    page.locator('[data-act="shop-tab"][data-id="costume"]').click()
    draw(1, [2], skip=True)
    expect(page.locator('.costume-award li')).to_have_text('검정 반바지')
    expect(page.locator('.costume-award .costume-icon')).to_have_attribute('src', shorts_icon)
    dismiss_rewards()
    open_wardrobe()
    preview_bottom('costume-002')
    expect(active).to_have_accessible_name('하의')
    expect(slot).to_have_accessible_name('검정 반바지 · 일반 · 하의')
    expect(slot.locator('img')).to_have_attribute('src', shorts_icon)
    expect(slot).to_have_attribute('aria-pressed', 'true')
    expect(preview).to_have_attribute('src', re.compile('^data:image/'))
    check_poses('002-black-shorts', '001-white-tee')
    assert wardrobe()['equipped'] == {'top': 'costume-001'}
    click('wardrobe-apply')
    equipped = wardrobe()
    assert equipped == dict(tickets=0, pieces=0, owned=['costume-010', 'costume-001', 'costume-002'],
                            equipped={'top':'costume-001', 'bottom':'costume-002'})
    page.reload()
    expect(page.locator('#loading')).to_be_hidden()
    expect_look('.kh-portrait img', '002-black-shorts', '001-white-tee', pose='front')
    assert wardrobe() == equipped
    click('settings')
    page.locator('.backup-codes summary').click()
    click('export')
    code = page.locator('#code').input_value()
    legacy = json.loads(b64decode(code))
    assert legacy['save']['costume'] == equipped
    assert legacy['save']['innTickets'] == 10 and legacy['save']['gold'] == 0
    # A v1.15 backup with retired equipment can still restore the real outfit.
    legacy['save']['costume']['owned'].extend(['demo-crown', 'demo-ocean'])
    legacy['save']['costume']['equipped']['hat'] = 'demo-crown'
    legacy['save']['costume']['tickets'] = 2
    code = b64encode(json.dumps(legacy).encode()).decode()
    click('close')
    click('keeper')
    closet = page.locator('[data-keeper-info]').get_by_role('button', name='코스튬', exact=True)
    expect(closet).to_be_visible()
    # The healing and costume buttons split the row under the name into equal halves.
    assert closet.evaluate("""button=>{
        const [name,heal,box]=['.keeper-name','.lf-act','.keeper-closet'].map(css=>
            button.parentElement.querySelector(css).getBoundingClientRect());
        return Math.abs(heal.left-name.left)<1 && heal.right<box.left && Math.abs(box.right-name.right)<1 &&
            Math.abs(heal.width-box.width)<1 && heal.top===box.top && heal.height===box.height && box.height>=44;
    }""")
    closet.tap()
    expect_hats()
    choose('상의')
    check_tee(True, True, shorts=True)
    together = preview.get_attribute('src')
    # Rotation alone enables reset without changing the outfit or opening a comparison.
    turn.tap()
    expect(preview).not_to_have_attribute('src', together)
    expect(reset).to_be_enabled()
    expect(apply).to_be_disabled()
    expect_empty_comparison()
    reset.tap()
    expect(preview).to_have_attribute('src', together)
    expect(reset).to_be_disabled()
    expect_empty_comparison()
    assert wardrobe() == equipped
    click('wardrobe-pick')
    check_tee(True, False, shorts=True)
    expect(preview).not_to_have_attribute('src', together)
    back.tap()
    expect(closet).to_be_focused()
    assert wardrobe() == equipped
    closet.tap()
    expect_hats()
    choose('상의')
    check_tee(True, True, shorts=True)
    click('wardrobe-pick')
    choose('등')
    turn.tap()
    expect(preview).to_have_attribute('alt', '의상 미리보기 · 오른쪽')
    click('wardrobe-clear')
    expect(preview).to_have_attribute('src', together)
    expect(preview).to_have_attribute('alt', '의상 미리보기 · 앞오른쪽')
    expect(active).to_have_accessible_name('등')
    expect_empty_comparison()
    choose('상의')
    check_tee(True, True, shorts=True)
    click('wardrobe-pick')
    check_tee(True, False, shorts=True)
    click('wardrobe-apply')
    check_tee(False, False, shorts=True)
    expect(slot).not_to_have_attribute('aria-description', '현재 착용 중')
    back.tap()
    expect_look('[data-keeper-info] .keeper-figure img', '002-black-shorts')
    closet.tap()
    choose('하의')
    expect(panel.locator('.wardrobe-slot[data-equipped]')).to_have_count(1)
    click('wardrobe-pick')
    expect_look(PREVIEW)
    click('wardrobe-apply')
    assert wardrobe()['equipped'] == {}
    expect(active).to_have_accessible_name('하의')
    expect(grid.locator('[data-equipped]')).to_have_count(0)
    choose('상의')
    check_tee(False, False)
    click('close')
    click('settings')
    page.locator('.backup-codes summary').click()
    page.locator('#import').fill(code)
    click('import')
    page.locator('#record-yes').click()
    expect(page.locator('#record-confirm')).to_be_hidden()
    assert wardrobe() == dict(equipped, tickets=2)
    assert page.evaluate('key=>JSON.parse(localStorage.getItem(key)).innTickets', KEY) == 10
    expect_look('.kh-portrait img', '002-black-shorts', '001-white-tee', pose='front')
    # Switching bottoms leaves the shirt on, with the skirt's bow above it in all eight poses.
    page.locator('#tabs [data-tab="shop"]').click()
    draw(1, [3], reduced=True)
    expect(page.locator('.costume-award li')).to_have_text('올리브 롱 스커트')
    expect(page.locator('.costume-award .costume-icon')).to_have_attribute('src', skirt_icon)
    dismiss_rewards()
    open_wardrobe()
    preview_bottom('costume-003')
    expect(active).to_have_accessible_name('하의')
    expect(slot).to_have_count(2)
    expect(slot.first).to_have_attribute('aria-pressed', 'false')
    expect(slot.last).to_have_accessible_name('올리브 롱 스커트 · 일반 · 하의')
    expect(slot.last).to_have_attribute('aria-pressed', 'true')
    expect(slot.last.locator('img')).to_have_attribute('src', skirt_icon)
    expect(preview).to_have_attribute('src', re.compile('^data:image/'))
    check_poses('001-white-tee', '003-olive-skirt')
    unpainted = preview.get_attribute('src')
    assert wardrobe()['equipped'] == equipped['equipped']
    click('wardrobe-apply')
    expect(grid.locator('[data-equipped]')).to_have_attribute('data-id', 'costume-003')
    expect(slot.last).to_have_attribute('aria-description', '현재 착용 중')
    slot.first.tap()
    click('wardrobe-clear')
    expect(slot.last).to_have_attribute('aria-pressed', 'true')
    expect(preview).to_have_attribute('src', unpainted)
    click('close')
    page.locator('#tabs [data-tab="shop"]').tap()
    draw(1, [4])
    expect(page.locator('.costume-award li')).to_have_text('살구색 페인트')
    expect(page.locator('.costume-award .costume-icon')).to_have_attribute('src', paint_icon)
    dismiss_rewards()
    open_wardrobe()
    choose('장식')
    grid.locator('[data-id="costume-004"]').tap()
    expect(active).to_have_accessible_name('장식')
    expect(slot).to_have_count(2)
    expect(slot.first).to_have_accessible_name('살구색 페인트 · 일반 · 장식')
    expect(slot.first.locator('img')).to_have_attribute('src', paint_icon)
    expect(preview).to_have_attribute('src', re.compile('^data:image/'))
    expect(preview).not_to_have_attribute('src', unpainted)
    painted = preview.get_attribute('src')
    assert wardrobe()['equipped'] == {'top':'costume-001', 'bottom':'costume-003'}
    click('wardrobe-apply')
    page.reload()
    expect(page.locator('#loading')).to_be_hidden()
    assert wardrobe()['equipped'] == {'top':'costume-001', 'bottom':'costume-003', 'accessory':'costume-004'}
    click('keeper')
    # The figure is drawn at its own size on the screen, so compare the look and not the address.
    expect_look('[data-keeper-info] .keeper-figure img', '001-white-tee', '003-olive-skirt', paint=True)
    closet.tap()
    choose('상의')
    click('wardrobe-pick')
    choose('하의')
    slot.last.tap()
    expect_look(PREVIEW, paint=True)
    check_poses(paint=True)
    click('wardrobe-clear')
    choose('장식')
    expect(preview).to_have_attribute('src', painted)
    slot.first.tap()
    expect(preview).to_have_attribute('src', unpainted)
    click('wardrobe-apply')
    assert wardrobe()['equipped'] == {'top':'costume-001', 'bottom':'costume-003'}
    click('close')
    click('settings')
    for _ in range(3):
        page.get_by_role('button', name='뽑기권 10장 받기').click()
    click('close')
    page.locator('#tabs [data-tab="shop"]').tap()
    draw(5, [5, 6, 1, 7, 8, 9], reduced=True)  # Already owns the tee.
    expect(page.locator('.costume-award li')).to_have_text([
        '하늘색 스트라이프 셔츠', '흰색 퍼프소매 블라우스', '버건디 사선 오프숄더',
        '브라운 체크 오프숄더', '코코아 하늘색 줄무늬 니트'])
    expect(page.locator('.costume-award .grade-frame')).to_have_count(0)
    assert wardrobe()['pieces'] == 1
    dismiss_rewards()
    draw(1, [9], skip=True)
    expect(page.locator('.costume-prizes .is-duplicate')).to_contain_text('마법의 조각 +1')
    assert wardrobe()['pieces'] == 2 and wardrobe()['owned'].count('costume-010') == 1
    dismiss_rewards()
    # The tenth draw entry follows the welcome-only Apple Book.
    draw(1, [10], reduced=True)
    expect(page.locator('.costume-award li')).to_have_text('크림 고양이 맨투맨')
    expect(page.locator('.costume-award .costume-icon')).to_have_attribute('src', re.compile('011-cream-cat-sweatshirt/'))
    dismiss_rewards()
    pants = [
        ('진청 와이드 팬츠', '012-wide-denim'),
        ('버건디 커브드 팬츠', '013-burgundy-curved'),
        ('연청 워싱 팬츠', '014-washed-denim'),
        ('아이스 삼선 데님', '015-ice-stripe'),
        ('블랙 카고 데님', '016-black-cargo'),
        ('카멜 워크 팬츠', '017-camel-work'),
        ('버튼 롤업 데님', '018-button-rollup'),
    ]
    for number, (name, folder) in enumerate(pants, start=11):
        draw(1, [number], reduced=True)
        expect(page.locator('.costume-award li')).to_have_text(name)
        expect(page.locator('.costume-award .costume-icon')).to_have_attribute('src', re.compile(folder + '/icon'))
        dismiss_rewards()
    draw(1, [18], reduced=True)
    expect(page.locator('.costume-award li')).to_have_text('블랙 트레킹 백팩')
    expect(page.locator('.costume-award .costume-icon')).to_have_attribute('src', re.compile('019-black-trek/icon'))
    dismiss_rewards()
    draw(1, ['스트링'], reduced=True)
    expect(page.locator('.costume-award li')).to_have_text('블랙 스트링 백팩')
    expect(page.locator('.costume-award .costume-icon')).to_have_attribute('src', re.compile('020-black-string/icon'))
    expect(page.locator('.costume-award .grade-frame')).to_have_attribute('style', re.compile('border-uncommon'))
    check_box_frames(page.locator('.costume-award'))
    dismiss_rewards()
    draw(1, ['스트링'], reduced=True)
    expect(page.locator('.costume-prizes .is-duplicate')).to_contain_text('마법의 조각 +2')
    dismiss_rewards()
    draw(1, [19], reduced=True)
    expect(page.locator('.costume-award li')).to_have_text('블랙 번지 백팩')
    expect(page.locator('.costume-award .costume-icon')).to_have_attribute('src', re.compile('021-black-bungee/icon'))
    dismiss_rewards()
    draw(1, ['퍼'], reduced=True)
    expect(page.locator('.costume-award li')).to_have_text('베이지 퍼 백팩')
    expect(page.locator('.costume-award .costume-icon')).to_have_attribute('src', re.compile('022-beige-fur/icon'))
    expect(page.locator('.costume-award .grade-frame')).to_have_attribute('style', re.compile('border-uncommon'))
    check_box_frames(page.locator('.costume-award'))
    dismiss_rewards()
    draw(1, ['퍼'], reduced=True)
    expect(page.locator('.costume-prizes .is-duplicate')).to_contain_text('마법의 조각 +2')
    dismiss_rewards()
    open_wardrobe()
    choose('등')
    expect(slot).to_have_count(4)
    expect(slot.first).to_have_accessible_name('블랙 트레킹 백팩 · 일반 · 등')
    expect(slot.nth(1)).to_have_accessible_name('블랙 스트링 백팩 · 희귀 · 등')
    expect(slot.nth(2)).to_have_accessible_name('블랙 번지 백팩 · 일반 · 등')
    expect(slot.last).to_have_accessible_name('베이지 퍼 백팩 · 희귀 · 등')
    slot.nth(1).tap()
    check_stat_change('gain', ['+1', '+1'], ['4', '11'])
    inspect_piece('블랙 스트링 백팩', '희귀', ['+1', '+1'])
    slot.nth(2).tap()
    expect(comparison.locator('.wardrobe-stats')).to_have_count(0)
    inspect_piece('블랙 번지 백팩', '일반')
    slot.last.tap()
    check_stat_change('gain', ['+2'], ['12'])
    check_box_frames(grid)
    check_box_frames(proposed)
    inspect_piece('베이지 퍼 백팩', '희귀', ['+2'], ['최대 체력'])
    slot.first.tap()
    expect(comparison.locator('.wardrobe-stats')).to_have_count(0)
    slot.first.tap()
    choose('하의')
    expect(slot).to_have_count(2 + len(pants))
    for index, (name, _) in enumerate(pants, start=2):
        expect(slot.nth(index)).to_have_accessible_name(f'{name} · 일반 · 하의')
    # Tall trousers must not stretch the square wardrobe cells after the icons load.
    assert slot.locator('.costume-tile').evaluate_all("""async tiles=>{
        await Promise.all(tiles.map(tile=>tile.querySelector('img').decode()));
        return tiles.every(tile=>{
            const {width,height}=tile.getBoundingClientRect();
            return Math.abs(width-height)<1;
        });
    }""")
    choose('상의')
    expect(slot).to_have_count(7)
    expect(slot.last).to_have_accessible_name('크림 고양이 맨투맨 · 일반 · 상의')
    panel.locator('.wardrobe-slot[data-id="costume-009"]').tap()
    choose('장식')
    expect(slot).to_have_count(2)
    expect(slot.first.locator('.grade-frame')).to_have_count(0)
    expect(slot.last.locator('.grade-frame')).to_have_attribute('style', re.compile('border-hero'))

    def accessory_glow():
        check_box_frames(grid)
        # Only the frame carries the grade colour; every tile keeps the same paper background.
        assert len(set(grid.locator('.costume-tile').evaluate_all("tiles=>tiles.map(tile=>getComputedStyle(tile).backgroundImage)"))) == 1
        return grid.locator('.costume-tile').evaluate_all("""tiles=>tiles.map(tile=>{
            const frame=tile.querySelector('.grade-frame');
            if(getComputedStyle(tile).boxShadow!=='none')throw Error('Selection adds a second border');
            if(frame && !(Number(getComputedStyle(frame).zIndex)>0))throw Error('Grade frame behind icon');
            return getComputedStyle(tile,'::before').backgroundImage;
        })""")

    assert accessory_glow() == ['none', 'none']
    slot.first.tap()
    slot.last.tap()
    preview_glow = accessory_glow()
    assert 'none' not in preview_glow
    expect(grid.locator('[aria-pressed="true"]')).to_have_count(2)
    title = panel.locator('#costume-title')
    expect(title).to_have_text('여관 주인의 옷장')
    expect(slot.last).to_have_accessible_name('애플북 · 영웅 · 장식')
    check_stat_change('gain', ['+3', '+5', '+1'], ['6', '15', '1'])
    expect(proposed.locator('[data-slot="hand"] .grade-frame')).to_have_count(1)
    expect(current.locator('[data-slot="hand"] .wardrobe-empty')).to_have_count(1)
    # Top and paint remain previewed, but the comparison follows the last changed equipment slot.
    expect(comparison.locator('[data-slot]')).to_have_count(2)
    expect(proposed.locator('.wardrobe-caption')).to_have_text('애플북 [영웅]')
    page.set_viewport_size(dict(width=1024, height=540))
    assert proposed.locator('button').evaluate("""button=>{
        const b=button.getBoundingClientRect(), cell=button.closest('[data-slot]').getBoundingClientRect();
        return b.width>=44 && b.height>=44 && b.top>=cell.top-1 && b.bottom<=cell.bottom+1;
    }""")
    inspect_piece('애플북', '영웅', ['+3', '+5', '+1'])
    page.set_viewport_size(dict(width=1024, height=600))
    slot.first.tap()
    expect(comparison.locator('[data-slot]')).to_have_count(2)
    expect(proposed.locator('strong')).to_have_text('애플북')
    slot.first.tap()
    expect(proposed.locator('strong')).to_have_text('살구색 페인트')
    expect(comparison.locator('[data-slot]')).to_have_count(2)
    expect(comparison.locator('.wardrobe-stats')).to_have_count(0)
    expect(page.locator('.kh-xp-value.hp')).to_have_text('10 / 10')
    click('wardrobe-apply')
    expect_empty_comparison()
    expect(title).to_have_text('여관 주인의 옷장')
    expect(active).to_have_accessible_name('장식')
    expect(grid.locator('[data-equipped]')).to_have_count(2)
    expect(page.locator('.kh-xp-value.hp')).to_have_text('15 / 15')
    saved_glow = accessory_glow()
    assert all(saved != 'none' and saved != preview for saved, preview in zip(saved_glow, preview_glow))
    back.tap()

    def check_book():
        expect(page.locator('.keeper-right dd')).to_have_text(['Lv. 1','0 / 150','15 / 15','6','1'])
        expect(page.locator('.kh-xp-value.hp')).to_have_text('15 / 15')
        assert wardrobe()['equipped'] == dict(top='costume-009', bottom='costume-003',
                                              accessory='costume-004', hand='costume-010')

    check_book()
    page.reload()
    expect(page.locator('#loading')).to_be_hidden()
    click('settings')
    page.locator('.backup-codes summary').click()
    click('export')
    code = page.locator('#code').input_value()
    click('close')
    click('keeper')
    check_book()
    closet.tap()
    choose('장식')
    expect(title).to_have_text('여관 주인의 옷장')
    expect(grid.locator('[data-equipped]')).to_have_count(2)
    expect(slot.first.locator('.grade-frame')).to_have_count(0)
    expect(slot.last.locator('.grade-frame')).to_have_attribute('style', re.compile('border-hero'))
    assert accessory_glow() == saved_glow
    slot.last.tap()
    check_stat_change('loss', ['-3', '-5', '-1'], ['3', '10', '0'])
    inspect_piece('애플북', '영웅', ['+3', '+5', '+1'])
    check_stat_change('loss', ['-3', '-5', '-1'], ['3', '10', '0'])
    expect(current.locator('strong [data-item-grade="영웅"]')).to_have_text('애플북')
    expect(proposed.locator('[data-slot="hand"] .wardrobe-empty')).to_have_count(1)
    click('wardrobe-clear')
    expect_empty_comparison()
    slot.last.tap()
    click('wardrobe-apply')
    expect(grid.locator('[data-equipped]')).to_have_attribute('data-id', 'costume-004')
    back.tap()
    expect(page.locator('.keeper-right dd')).to_have_text(['Lv. 1','0 / 150','10 / 10','3','0'])
    assert wardrobe()['equipped']['accessory'] == 'costume-004'
    click('close')
    click('settings')
    page.locator('.backup-codes summary').click()
    page.locator('#import').fill(code)
    click('import')
    page.locator('#record-yes').click()
    expect(page.locator('#record-confirm')).to_be_hidden()
    click('keeper')
    check_book()
    # Spend one restored inn ticket. Cancel leaves both balances alone.
    click('close')
    page.locator('#tabs [data-tab="shop"]').tap()
    page.locator('[data-act="shop-tab"][data-id="cash"]').tap()
    before = wardrobe()
    expect(wallet).to_have_text(['0', '10'])
    click('costume-exchange')
    dialog = page.locator('#time-confirm[data-job="cash"]')
    expect(dialog).to_have_accessible_name('코스튬 뽑기권 교환')
    expect(dialog.locator('.lf-count')).to_have_text('10장')
    expect(dialog.locator('.lf-use')).to_have_text('1장 사용')
    click('ticket-cancel')
    expect(wallet).to_have_text(['0', '10'])
    assert wardrobe() == before
    click('costume-exchange')
    click('ticket-use')
    after = dict(before, tickets=before['tickets'] + 1)
    expect(wallet).to_have_text(['0', '9'])
    expect(draws).to_have_text(str(after['tickets']))
    assert wardrobe() == after
    page.reload()
    expect(page.locator('#loading')).to_be_hidden()
    assert wardrobe() == after
    assert page.evaluate('key=>JSON.parse(localStorage.getItem(key)).innTickets', KEY) == 9
    page.locator('#tabs [data-tab="shop"]').tap()
    draw(5, [1, 2, 3, 4, 5, 6], reduced=True)
    assert wardrobe()['pieces'] == after['pieces'] + 6
    dismiss_rewards()
    after = wardrobe()
    # A failed engine load still shows the paid draw exactly once and can be closed.
    page.route('**/lib/phaser.min.js*', lambda route: route.abort())
    page.reload()
    expect(page.locator('#loading')).to_be_hidden()
    page.locator('#tabs [data-tab="shop"]').tap()
    page.locator('[data-act="costume-draw"][data-i="1"]').evaluate("""btn=>{
        const random=Math.random,rolls=[.6,1.5/6];  // The fur backpack, already owned.
        try{Math.random=()=>rolls.shift()??random();btn.click();}finally{Math.random=random;}
    }""")
    expect(page.locator('.costume-results')).to_have_attribute('data-reveal','fallback')
    expect(page.locator('.costume-award')).to_have_count(0)
    expect(page.locator('.costume-prizes li')).to_have_count(1)
    expect(page.locator('.costume-prizes img')).to_have_js_property('naturalWidth', 252)
    fallback = wardrobe()
    assert fallback['tickets'] == after['tickets']-1
    assert fallback['owned'] == after['owned'] and fallback['pieces'] == after['pieces']+2
    page.wait_for_timeout(170)
    page.locator('.draw-action').tap()
    expect(page.locator('.costume-results')).to_have_count(0)
    page.reload()
    expect(page.locator('#loading')).to_be_hidden()
    assert wardrobe() == fallback
    assert not errors, errors
    ctx.close()
    print('OK costume migration, 5+1, duplicates, manual exchange, changes and backup restore')


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Local,directory=ROOT)) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        # Compare decoded costume pixels using the same rasterizer for both canvases.
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'),
                                     args=['--disable-accelerated-2d-canvas'])
        check(browser, f'http://127.0.0.1:{server.server_port}/dev/')
        check_costume(browser, f'http://127.0.0.1:{server.server_port}/dev/')
        browser.close()
        server.shutdown()
