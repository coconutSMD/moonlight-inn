// 사용법: node tools/test-world.js   (시간대 섞기·해달 위치·카메라 배율 계산 시험)
const fs = require('fs');
const path = require('path');
const assert = require('assert');

const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const a = script.indexOf('// ===== LOGIC START =====');
const b = script.indexOf('// ===== LOGIC END =====');
const api = new Function(script.slice(a, b) + `;return {
  PHASES: typeof PHASES!=='undefined'?PHASES:undefined,
  skyMix: typeof skyMix!=='undefined'?skyMix:undefined,
  celestial: typeof celestial!=='undefined'?celestial:undefined,
  camScale: typeof camScale!=='undefined'?camScale:undefined,
  innArtSize: typeof innArtSize!=='undefined'?innArtSize:undefined,
  PUBLIC: typeof PUBLIC!=='undefined'?PUBLIC:undefined,
  PUBLIC_VERSION: typeof PUBLIC_VERSION!=='undefined'?PUBLIC_VERSION:undefined,
  NEWS: typeof NEWS!=='undefined'?NEWS:undefined,
  LATEST_NEWS: typeof LATEST_NEWS!=='undefined'?LATEST_NEWS:undefined,
  newState: typeof newState!=='undefined'?newState:undefined,
  MINIGAMES: typeof MINIGAMES!=='undefined'?MINIGAMES:undefined,
  savedKartKeys: typeof savedKartKeys!=='undefined'?savedKartKeys:undefined,
  BATTLE_SITES, BATTLE_SKILLS, BATTLE_SUMMON_LIMIT, battleManaPrize, PLAYER_ADVENTURE_COST, PLAYER_ADVENTURE_EXP, staffOpen, SAUNA, HOT_SPRING, KEEPER_HD, COSTUME_POOLS, roomCap, LAST_BUILDABLE_INN, upgradeInn, finishDueWork, merchantGoods, COSTUMES, costumeOpen, wardrobeOpen,
  load(raw) { state = parseSave(raw); return state; },
  buyInnTickets, exchangeCostumeTicket, drawCostumes, parseSave, workDuration,
  GUESTS, ATLAS_PLACES, ITEM_CATALOG, RECIPE_CATALOG, GUEST_ADVENTURE_RULES,
  REQUEST_CATALOG, GUEST_ADVENTURES, adventureRankOpen, recipeBookChoices, grantChristmasGift2026, claimExamGift, syncWelcomeGifts,
  SAVE_SEASON: typeof SAVE_SEASON!=='undefined'?SAVE_SEASON:undefined,
  innkeeperName: typeof innkeeperName!=='undefined'?innkeeperName:undefined,
  needsInnkeeper: typeof needsInnkeeper!=='undefined'?needsInnkeeper:undefined
};`)();

const near = (x, y, msg) => assert.ok(Math.abs(x - y) < 1e-3, `${msg}: ${x} != ${y}`);
const mix = (m, from, to, t) => { const r = api.skyMix(m); assert.strictEqual(r.from, from, `skyMix(${m}).from`); assert.strictEqual(r.to, to, `skyMix(${m}).to`); near(r.t, t, `skyMix(${m}).t`); };

assert.ok(api.skyMix, 'skyMix is not defined');
assert.deepStrictEqual(api.PHASES.map(p => p.start), [240, 360, 420, 660, 990, 1110, 1260]);

// 시간대 섞기 (smoothstep)
mix(960, 3, 3, 0);
mix(990, 3, 4, 0.5);
mix(1005, 3, 4, 0.84375);
mix(1020, 4, 4, 0);
mix(365, 0, 1, 0.68359375);
mix(390, 1, 1, 0);
// 밤은 자정을 넘어 이어짐
mix(1430, 6, 6, 0);
mix(10, 6, 6, 0);
mix(230, 6, 0, 0.259259);
mix(250, 6, 0, 0.740741);
mix(300, 0, 0, 0);

// 해와 달의 호
const C = api.celestial;
let s = C(360).sun; near(s.x, 0, 'sun x 06:00'); near(s.y, 0, 'sun y 06:00'); assert.ok(s.up);
s = C(735).sun; near(s.x, 0.5, 'sun x 12:15'); near(s.y, 1, 'sun y 12:15');
s = C(1110).sun; near(s.x, 1, 'sun x 18:30'); near(s.y, 0, 'sun y 18:30');
assert.strictEqual(C(1200).sun.up, false, 'sun down at 20:00');
near(C(1110).moon.x, 0, 'moon x 18:30');
let m = C(15).moon; near(m.x, 0.5, 'moon x 00:15'); near(m.y, 1, 'moon y 00:15');
near(C(360).moon.x, 1, 'moon x 06:00');
assert.strictEqual(C(720).moon.up, false, 'moon down at noon');

// 카메라 배율
near(api.camScale(1180, 820, 320, 256, 96), 0.26 * 820 / 252, 'iPad 1180x820');
near(api.camScale(1000, 750, 320, 256, 96), 0.26 * 750 / 252, 'iPad 1000x750');
near(api.camScale(844, 390, 320, 256, 96), 0.26 * 390 / 252, 'phone landscape');
near(api.camScale(1180, 820, 1600, 300, 96), 1180 * 0.84 / 1600, 'wide plot pulls back');
const big = api.innArtSize(14);
near(api.camScale(1180, 820, big.w, big.h, 96), 0.26 * 820 / 252, 'drawn building keeps level-1 scale');
assert.deepStrictEqual(api.innArtSize(1), { w: 320, h: 256 });

// 공개판의 게임 콘텐츠, 뉴스, 개발자 도구 제외 여부를 검증한다.
if (api.PUBLIC !== undefined) {
  // 7·8레벨 손님 8명이 모든 성장 단계에서 숙박·온천·식당에서 실제 그림을 사용할 수 있어야 한다.
  const world = JSON.parse(html.match(/^const WORLD=(.*);$/m)[1]);
  const pins = require('./cloud-images.json');
  for (const [file, pin] of Object.entries(pins)) {
    assert.ok(html.includes('https://moonlight-inn-images-test.coconutsmd.workers.dev/'+pin+'/'+file+'?h='+pin.slice(0,8)),file);
    assert.ok(fs.existsSync(path.join(__dirname, '..', 'dev', file)),file);
    assert.ok(!fs.existsSync(path.join(__dirname, '..', file)),file);
  }
  for (const [guest, cards] of [['sleepy-duck', 12], ['dulian', 12], ['hamtori', 12], ['jweri', 10], ['kamo', 12], ['ollu', 12], ['rangcho', 10], ['sutkong', 12]]) {
    const person = api.GUESTS.find(g => g.id === guest);
    const level=['kamo','ollu','rangcho','sutkong'].includes(guest)?8:7;
    assert.ok(person && !person.firstVisitWhen({inn:level-1,saunaLevel:1}) && person.firstVisitWhen({inn:level,saunaLevel:1}), guest);
    if(guest==='sutkong')assert.equal(person.firstVisitWhen({inn:8,saunaLevel:0}),false);
    assert.strictEqual(api.REQUEST_CATALOG.filter(card => card.guestId === guest).length, cards);
    for (const id of [guest, guest+'-2', guest+'-3']) {
      assert.ok(world.guests[id] && world.hotSpring.guests[id] && world.restaurant.guests[id], id);
      for (const asset of [`guests/${id}/portrait.webp`, `hot-spring/soak-${id}.webp`, `restaurant/dining/${id}.webp`]) {
        assert.ok(pins['img/'+asset] || fs.existsSync(path.join(__dirname, '..', 'img', asset)), asset);
      }
    }
  }
  assert.strictEqual(api.GUESTS.length, 26);
  assert.strictEqual(api.REQUEST_CATALOG.length, 246);
  assert.strictEqual(api.GUEST_ADVENTURES.length, 63);
  assert.strictEqual(api.GUEST_ADVENTURES.filter(route => route.rank === 'D').length, 24);
  assert.ok(api.GUEST_ADVENTURE_RULES.D);
  for (const id of ['goblin-dagger', 'skeleton-bone-fragment', 'mana-stone-fragment', 'venom-stinger',
                     'troll-hide', 'boar-meat', 'rusty-key']) {
    assert.strictEqual(api.ITEM_CATALOG.get(id).rank, 'D');
    assert.ok(fs.existsSync(path.join(__dirname, '..', 'img/items', id + '.webp')), id);
  }
  assert.ok(api.ITEM_CATALOG.has('twig:레어') && api.ITEM_CATALOG.has('slime-jelly:희귀'));
  assert.strictEqual(api.RECIPE_CATALOG.length, 50);
  const restaurant = api.newState();
  restaurant.restaurantBuilt = true;
  const choices = api.recipeBookChoices(restaurant, api.ITEM_CATALOG.get('recipe-book:희귀'));
  assert.deepStrictEqual(choices.map(r => r.id), ['boar-barbecue']);
  assert.ok(fs.existsSync(path.join(__dirname, '..', choices[0].art.split('?')[0])));
  assert.strictEqual(api.adventureRankOpen(restaurant, 'D'), false);
  restaurant.discovered = restaurant.guestWorld.introduced = ['dulian'];
  assert.strictEqual(api.adventureRankOpen(restaurant, 'D'), true);
  assert.strictEqual(api.PUBLIC, true, '루트 index.html은 공개판이어야 해요');
  assert.strictEqual(api.BATTLE_SITES.length, 39, '주인 전투 F 18곳과 E 21곳');
  assert.strictEqual(api.staffOpen(restaurant), false);
  assert.strictEqual(api.staffOpen({...restaurant,inn:8,staffTrial:true}), false);
  assert.strictEqual(api.BATTLE_SKILLS.length, 31);
  assert.ok(api.BATTLE_SITES.slice(18).every(site=>site.rank==='E'));
  assert.strictEqual(api.BATTLE_SITES.at(-1).id,'first-commission');
  assert.strictEqual(api.BATTLE_SUMMON_LIMIT, 20);
  assert.deepStrictEqual([1,2,3,4,5].map(api.battleManaPrize), [10,10,10,15,10]);
  assert.deepStrictEqual(Object.values(api.PLAYER_ADVENTURE_COST), [3,5,7,9,10]);
  assert.deepStrictEqual(Object.values(api.PLAYER_ADVENTURE_EXP), [150,200,250,300,300]);
  assert.doesNotMatch(html, /completeDevRankF|staff-dummy|dev-staff-(?:show|legend|fx)|레전드 확정 뽑기|STAFF_FX_SHOWS|openStaffFxLab|drawStaffFxLab/);
  assert.ok(!fs.existsSync(path.join(__dirname, '..', 'img/shop/staff-dummy')));
  for (const name of ['E_ENEMIES','E_MOVES','dragonIntroDue','STAFF_BY_ID','drawStaffFromShop','staffRound','다음 모험은 준비 중이에요.'])
    assert.ok(html.includes(name),name);
  for (const art of ['staff-info','staff-fx/clips.json','shop/icon-staff.webp','shop/feature/moon-orchard.webp',
      'shop/feature/dusk-summon.webp','shop/feature/dusk-summon.mp4','encounters/e-dragon.mp4','battle/keeper-skills/tiles.webp']) {
    assert.ok(fs.existsSync(path.join(__dirname, '..', 'img', art)), '공개판 자료 ' + art);
  }
  const versions = api.NEWS.map(news => news.v);
  // 다섯 개 제한(NEWS_KEEP)은 이 규칙이 들어간 공개판부터 확인한다.
  if (/NEWS_KEEP/.test(html)) assert.ok(versions.length <= 5, '업데이트 뉴스는 최신 다섯 개까지만 보여요');
  assert.strictEqual(versions[0], api.PUBLIC_VERSION, '맨 위 기사는 지금 공개판 버전이에요');
  for (const news of api.NEWS) {
    assert.match(news.date, /^\d{4}\.\d{2}\.\d{2}$/);
    assert.match(news.time, /^\d{2}:\d{2}$/);
    if (news.v === '1.8.1') {
      assert.strictEqual(news.headline, '"챌린지 모드와 함께 챌린저가 되어보세요!"');
      assert.deepStrictEqual(news.body, ['고급 난이도 보다 어려운 챌린지 모드를 통해서 다른 플레이어와 경쟁해보세요! 랭킹 1등은 미니게임을 할 때마다 모든 플레이어에게 표시됩니다!']);
      assert.deepStrictEqual(news.notes, ['챌린지 모드 추가', '챌린저 랭킹 시스템 추가']);
      assert.ok(!news.sections?.length, '1.8.1 기사는 제목과 본문, 두 항목만 표시해요');
    } else {
      assert.ok(news.sections.length && news.sections.every(section => section.title));
    }
  }
  const patch = api.NEWS.find(news => news.v === '1.6.1');
  if (patch) assert.deepStrictEqual(patch.sections, [
    {title:'새로운 모험가 등장!',notes:['새로운 모험가가 추가되었습니다.']},
    {title:'요리가 잘 안되신다고요?',notes:['요리 강화 확률을 소폭 상향하였습니다.']},
    {title:'버그 및 밸런스 수정',notes:['각종 버그 및 밸런스가 수정되었습니다.']}
  ]);
  const release = api.NEWS.find(news => news.v === '1.3');
  // 1.3 기사는 뉴스가 다섯 개를 넘으면 빠지므로, 남아 있을 때만 확인한다.
  if (release) assert.deepStrictEqual(release.sections.map(section => section.title), [
    '새로운 손님이 왔습니다!', '출석 이벤트를 시작합니다!', '배경음악이 추가되었습니다', '시스템 개선', '버그 수정'
  ]);
  assert.strictEqual(api.LATEST_NEWS, api.NEWS[0].v);
  const smallUpdate = api.NEWS.find(news => news.v === '1.8.6');
  if (smallUpdate) {
    assert.strictEqual(smallUpdate.headline, '소규모 업데이트');
    assert.deepStrictEqual(smallUpdate.sections.map(section => section.title), [
      '신규 시설 - 찜질방', '여관 최대 레벨 상향', '주인님, 찜질방에 니트를 입고 가시게요?', '온천 밸런스 조정', '화면 개선 및 버그 수정'
    ]);
    assert.deepStrictEqual(smallUpdate.sections[0].notes, ['여관 8레벨에 찜질방 해금']);
    assert.deepStrictEqual(smallUpdate.sections[2].notes, ['코스튬 일반 등급 상의 1종 추가']);
    assert.deepStrictEqual(smallUpdate.sections[3].notes, ['레벨당 수익 소폭 상승']);
  }
  // 접속 선물은 한국 시각 12월 31일 끝까지 공개판 저장당 한 번만 지급한다.
  const deadline = Date.parse('2026-12-31T15:00:00Z');
  for (const previous of ['', 'sent', 'seen']) {
    const s = api.newState();
    Object.assign(s, {inn:previous?6:1, innTickets:previous?7:0, updateGift18:previous, updateGift18Books:!!previous,
      welcomeGiftPending:true, shopWelcomePending:true, recipeWelcomePending:true});
    if(previous){
      s.costume.tickets=2;
      s.costume.owned=['costume-010'];
      s.guestWorld.items['recipe-book:일반']=4;
    }
    const old=api.parseSave(JSON.stringify(s));
    const amount=old.innTickets;
    assert.strictEqual(api.grantChristmasGift2026(old,deadline-1),true);
    assert.deepStrictEqual([old.innTickets,old.christmasGift2026],[amount+3,'sent']);
    assert.strictEqual(api.grantChristmasGift2026(old,deadline-1),false);
    assert.strictEqual(old.innTickets,amount+3);
    const reloaded=api.parseSave(JSON.stringify(old));
    reloaded.inn=6;
    reloaded.restaurantBuilt=true;
    api.syncWelcomeGifts(reloaded);
    assert.strictEqual(api.claimExamGift(reloaded),false);
    assert.deepStrictEqual([reloaded.welcomeGiftPending,reloaded.shopWelcomePending,reloaded.recipeWelcomePending],[false,false,false]);
    assert.strictEqual(reloaded.costume.tickets,previous?2:0);
    assert.deepStrictEqual(reloaded.costume.owned,previous?['costume-010']:[]);
    assert.deepStrictEqual(reloaded.guestWorld.items,previous?{'recipe-book:일반':4}:{});
    assert.strictEqual(api.grantChristmasGift2026(reloaded,deadline-1),false);
    reloaded.christmasGift2026='seen';
    reloaded.innTickets=0;
    const spent=api.parseSave(JSON.stringify(reloaded));
    assert.strictEqual(api.grantChristmasGift2026(spent,deadline-1),false);
    assert.strictEqual(spent.innTickets,0);
  }
  for(const now of [deadline,deadline+86400000]){
    const late=api.newState();
    assert.strictEqual(api.grantChristmasGift2026(late,now),false);
    assert.strictEqual(late.innTickets,0);
  }
  const full=api.newState();
  full.innTickets=Number.MAX_SAFE_INTEGER;
  assert.strictEqual(api.grantChristmasGift2026(full,deadline-1),false);
  assert.strictEqual(full.christmasGift2026,'');
  const fresh = api.newState();
  assert.strictEqual(fresh.guestWorld.readNews, api.LATEST_NEWS, '새로 시작하면 뉴스 점이 없어야 해요');
  assert.strictEqual(fresh.season, api.SAVE_SEASON, '새 저장에 개업 이후 표시가 있어야 해요');
  // 미니게임과 여관 8레벨은 공개판에도 있고, 개발자 도구와 개발판 뉴스는 제외된다.
  assert.doesNotMatch(html, /dev-duck-stage|devDuckPreview|grantDevRecipeBooks|grantDevFarmSeeds|grantDevGold|grantDevCostumes|setQuickWork|dev-gold|dev-draw-tickets|DEV_DRAW_TICKETS|dev-costumes|dev-quick|dev-controls|devAttendance|DEV_NEWS|show me the money|no time no mercy|perfWrap|dev-perf|moonlight-inn-perf/i);
  assert.deepStrictEqual(api.MINIGAMES.map(game => game.id), ['sweep', 'dance', 'cards', 'shisen', 'archery', 'kart']);
  // 공개판에서 설명서의 모든 장이 글까지 그려지는지 본다. 개발판 전용 표시가 남으면 글이 빠진다.
  const guideCode = ['const MINIGAME_GUIDES={', 'function showMinigameGuide('].map(start => {
    const from = script.indexOf('\n' + start) + 1;
    return script.slice(from, script.indexOf('\n}', from) + 2);
  });
  const guides = new Function('asset', 'commonCue', 'guidePages', 'guideWay', 'GUIDE_WAYS', 'advPopup', 'advBody', 'fitMinigameGuide', 'guideFit', 'document', 'matchMedia', 'kartKeys',
    script.slice(a, b) + ';' + guideCode.join(';\n') + ';return {all: MINIGAME_GUIDES, show: showMinigameGuide};');
  let drawn = '';
  const loadGuide = coarse => {
    const g = guides(src => src, () => {}, id => g.all[id].pages || g.all[id].ways.pad, () => 'pad',
      {pad: '패드', key: '컴퓨터'}, page => { drawn = page; }, () => null, () => {}, null, {},
      query => ({matches: coarse && query === '(pointer:coarse)'}), api.savedKartKeys?.());
    return g;
  };
  const guide = loadGuide(true);
  assert.doesNotMatch(guide.all.archery.pages[1].text, /스페이스바/);
  assert.match(loadGuide(false).all.archery.pages[1].text, /스페이스바/);
  for (const game of api.MINIGAMES) {
    guide.show(game.id, 0, 'first');
    assert.ok(drawn.includes('adv-guide-page'), game.id + ' 설명서');
    assert.doesNotMatch(drawn, /undefined|NaN/, game.id + ' 설명서에 빠진 글이 있어요');
  }
  assert.strictEqual(guide.all.kart.ways.pad[0].keys.length, 5);
  guide.show('kart', 0, 'first');
  for (const [way, list] of Object.entries(guide.all.kart.ways)) for (const row of list[0].keys) {
    assert.ok(drawn.includes('<p>' + (Array.isArray(row) ? row[1] : row) + '</p>'), '카트 설명서 ' + way + ': ' + row);
  }
  assert.match(html, /advGame=playShisen\(run\)/);
  assert.match(html, /advGame=playArchery\(run\)/);
  assert.ok(api.COSTUME_POOLS.find(p => p.grade === '일반').items.some(item => item.id === 'costume-025' && item.name === '플럼 니트'));
  assert.deepStrictEqual(api.KEEPER_HD.smooth.ids, ['costume-025', 'costume-012']);
  for (const id of api.KEEPER_HD.smooth.ids) assert.ok(api.KEEPER_HD.smooth.follow[id]);
  for (const src of JSON.stringify(api.KEEPER_HD).match(/img\/keeper-hd\/[\w./-]+\.webp/g)) {
    assert.ok(fs.existsSync(path.join(__dirname, '..', src)), src);
  }
  assert.strictEqual(api.MINIGAMES.find(game => game.id === 'dance').rounds, 3);
  assert.match(html, /advGame=playDance\(run\)/);
  // 공개판 1.10은 코스튬을 1.9.5의 51종으로 묶어 두고 카지노와 여관 9레벨을 연다.
  assert.strictEqual(api.COSTUMES.length, 51);
  assert.strictEqual(api.LAST_BUILDABLE_INN, 9);
  assert.strictEqual(api.roomCap(9), 8);
  assert.strictEqual(api.roomCap(7), 6);
  assert.strictEqual(api.roomCap(8), 7);
  assert.deepStrictEqual(api.innArtSize(8), {w:448, h:256});
  assert.deepStrictEqual([world.inn8.w,world.inn8.h,world.inn8.doorX,world.inn8.frames], [448,256,219,12]);
  for (const level of [1,2,3]) {
    for (const pose of ['dayIdle','dayOccupied','daySteam','moonIdle','moonOccupied','moonSteam']) {
      const src=world.sauna[level][pose].split('?')[0];
      assert.ok(fs.existsSync(path.join(__dirname, '..', src)), src);
    }
  }
  for (const level of [1,2]) {
    const s={inn:8,saunaLevel:level,hotSpringLevel:level};
    assert.ok(api.SAUNA.unlocked(s));
    assert.strictEqual(api.SAUNA.capacity(s), level);
    assert.strictEqual(api.SAUNA.ratePerBlock(s), 4+level);
    assert.strictEqual(api.HOT_SPRING.ratePerBlock(s), 4+level);
  }
  assert.ok(!api.SAUNA.unlocked({inn:7,saunaLevel:1}));
  assert.ok(!api.SAUNA.unlocked({inn:8,saunaLevel:3}));
  assert.ok(api.SAUNA.unlocked({inn:9,saunaLevel:3}));
  for (const name of ['inn-9/day-idle','inn-9/moon-occupied','restaurant-3/day','hot-spring-4/moon','casino/level1/day','casino/level2/moon-lit'])
    assert.ok(html.includes('img/'+name+'.webp?h=') && fs.existsSync(path.join(__dirname, '..', 'img', name+'.webp')), name);
  for (let level=7; level<=8; level++) {
    for (const state of ['empty', 'occupied']) for (const light of ['day', 'moon']) {
      const file = 'img/tent-' + level + '-' + state + '-' + light + '.webp';
      assert.ok(world['inn'+level][state][light].split('?')[0]===file && fs.existsSync(path.join(__dirname, '..', file)), file);
    }
  }
  assert.strictEqual(api.roomCap(6), 5);
  assert.match(html, /"inn6"/);
  for (const file of ['lib/phaser.min.js', 'lib/LICENSE.md', 'lib/archery-kit.min.js', 'lib/archery-scene.js', 'img/keeper-hd/000-body/archer.webp',
    'img/minigames/archery/guide-1.webp', 'img/minigames/archery/guide-2.webp', 'img/minigames/archery/guide-3.webp', 'img/shop/draw/capsule_top.webp',
    'img/tent-6-empty-day.webp', 'img/tent-6-occupied-moon.webp', 'img/minigames/cards/guide-1.webp',
    'img/minigames/shisen/guide-1.webp', 'img/minigames/shisen/guide-2.webp', 'img/minigames/shisen/guide-3.webp',
    'img/minigames/dance/guide-1.webp', 'img/minigames/dance/guide-2.webp', 'img/minigames/dance/guide-3.webp']) {
    assert.ok(fs.existsSync(path.join(__dirname, '..', file)), file);
  }
  assert.ok(['solpangu', 'eunaeng', 'mogu', 'todok', 'miyo'].every(id => api.GUESTS.some(guest => guest.id === id)));
  assert.ok(['fried-bat-wings', 'bone-soup'].every(id => api.RECIPE_CATALOG.some(dish => dish.id === id)));
  // 기존 전리품 수와 농장 건설 후에 추가되는 강담의 일반 작물 세 종을 따로 검사한다.
  for (const [level, count] of [[1, 7], [2, 21]]) {
    const goods = [...api.merchantGoods(level).keys()];
    const crops = goods.filter(id => id.startsWith('crop:'));
    assert.strictEqual(goods.length - crops.length, count);
    assert.deepStrictEqual(crops.sort(), level === 2 ? ['crop:감자', 'crop:당근', 'crop:무'] : []);
    assert.ok(![...api.merchantGoods(level, fresh).keys()].some(id => id.startsWith('crop:')));
  }
  // 출시 준비본의 의상은 상점과 주인장 폴더에 나뉘어 있다. 실제 아이콘을 전부 검사한다.
  assert.deepStrictEqual(api.COSTUMES.map(c=>c.id),Array.from({length:51},(_,i)=>'costume-'+String(i+1).padStart(3,'0')));
  for(const item of api.COSTUMES){
    assert.ok(fs.existsSync(path.join(__dirname, '..', item.icon.split('?')[0])), item.id);
  }
  const knit = api.COSTUMES[24];
  assert.strictEqual(knit.id, 'costume-025');
  assert.ok(fs.existsSync(path.join(__dirname, '..', knit.icon.split('?')[0])));
  assert.ok(!api.costumeOpen(fresh) && !api.wardrobeOpen(fresh));
  // 웰컴 이벤트 종료 후에는 구판 저장을 복원하거나 레벨을 올려도 선물을 지급하지 않는다.
  const older = { ...fresh, inn: 5, restaurantBuilt: true, gold: 12000, openingCue: '',
    guestWorld: { ...fresh.guestWorld, merchantGuide: 'read', items: { twig: 3, pebble: 3, rope: 2 } } };
  for (const key of ['costume','innTickets','welcomeLevels','welcomeGiftPending','shopWelcomePending','recipeWelcomePending']) {
    delete older[key];
  }
  const early = api.parseSave(JSON.stringify({ ...older, inn: 2 }));
  assert.ok(!api.wardrobeOpen(early) && !api.costumeOpen(early) && !api.buyInnTickets(early, 1));
  assert.ok(api.costumeOpen(api.parseSave(JSON.stringify({ ...older, inn: 3 }))));
  const migrated = api.load(JSON.stringify(older));
  assert.deepStrictEqual(migrated.welcomeLevels, []);
  assert.strictEqual(migrated.costume.tickets, 0);
  assert.deepStrictEqual(migrated.costume.owned, []);
  assert.ok(!migrated.guestWorld.items['recipe-book:일반']);
  assert.ok(api.upgradeInn());
  assert.strictEqual(migrated.buildEnd - migrated.t, 3 * 3600000);
  assert.strictEqual(migrated.gold, 7500);
  assert.deepStrictEqual(migrated.guestWorld.items, {pebble:2});
  api.finishDueWork(migrated, migrated.buildEnd);
  assert.strictEqual(migrated.inn, 6);
  assert.ok(api.buyInnTickets(migrated, 1));
  assert.strictEqual(migrated.gold, 2500);
  assert.ok(api.exchangeCostumeTicket(migrated, 'cash'));
  assert.strictEqual(migrated.innTickets, 0);
  assert.strictEqual(api.drawCostumes(migrated, 1, () => 0).length, 1);
  const loaded = api.parseSave(JSON.stringify(migrated));
  assert.strictEqual(loaded.inn, 6);
  assert.strictEqual(loaded.costume.tickets, 0);
  assert.strictEqual(loaded.costume.pieces, 0);
  assert.ok(!loaded.guestWorld.items['recipe-book:일반']);
  assert.ok(['yeoul', 'beoseo', 'danhong', 'chamusae', 'soongi'].every(id => api.GUESTS.some(guest => guest.id === id)));
  for (const id of ['inn', 'nature', 'animoeul']) assert.ok(api.ATLAS_PLACES.some(p => p.id === id), id);
  assert.ok(api.ITEM_CATALOG.has('tutorial-recipe-book') && api.ITEM_CATALOG.has('wolf-tooth'));
  assert.ok(api.RECIPE_CATALOG.some(recipe => recipe.id === 'mushroom-pudding'));
  assert.ok(api.GUEST_ADVENTURE_RULES.E);
  for (const asset of ['guests/chamusae', 'hot-spring/soak-chamusae.webp', 'restaurant/dining/chamusae.webp',
    'guests/soongi', 'hot-spring/soak-soongi.webp', 'restaurant/dining/soongi.webp', 'guests/danhong',
    'items/wolf-tooth.webp', 'restaurant/order-tickets/mushroom-pudding.webp']) {
    assert.ok(fs.existsSync(path.join(__dirname, '..', 'img', asset)), asset);
  }
  for (const id of ['miyo', 'miyo-2', 'miyo-3']) {
    for (const asset of [`guests/${id}/portrait.webp`, `hot-spring/soak-${id}.webp`, `restaurant/dining/${id}.webp`]) {
      assert.ok(fs.existsSync(path.join(__dirname, '..', 'img', asset)), asset);
    }
  }
  const hour = 3600000;
  for (const [inn, minutes] of [[1,1], [2,10], [3,30], [4,60], [5,180]]) {
    const duration = minutes * 60000;
    for (const remaining of [duration / 2, duration * 2]) {
      const saved = api.parseSave(JSON.stringify({ ...fresh, inn, t: 1000, buildEnd: 1000 + remaining }));
      assert.strictEqual(saved.buildEnd - saved.t, Math.min(remaining, duration));
    }
  }
  const imported = api.parseSave(JSON.stringify({ ...fresh, t: 1000, inn: 4, buildEnd: 3500,
    gold: 420, quickTimers: true, quickWorkBase: { buildEnd: 4 * hour }, recipeGiftFrom: 'chamusae',
    discovered: ['dodoring', 'chamusae'], guestWorld: { ...fresh.guestWorld,
      items: { 'tutorial-recipe-book': 1, twig: 2 }, itemNames: { 'tutorial-recipe-book': '요리 레시피북' }
    }
  }));
  assert.ok(imported);
  assert.strictEqual(imported.buildEnd - imported.t, hour / 2);
  assert.strictEqual(api.workDuration(5 * hour, { quickTimers: true }), 5 * hour);
  assert.strictEqual(imported.gold, 420);
  assert.ok(!Object.hasOwn(imported, 'quickTimers'));
  assert.strictEqual(imported.recipeGiftFrom, '', '차무새를 아직 만나지 않았으면 선물 안내를 지워요');
  assert.deepStrictEqual(imported.discovered, ['dodoring', 'chamusae']);
  assert.deepStrictEqual(imported.guestWorld.items, { 'tutorial-recipe-book': 1, twig: 2 });
  // 숙박부 서명: 처음에는 튜토리얼 뒤에, 이어 할 때는 서명하지 않은 경우 바로 묻는다.
  assert.strictEqual(fresh.innkeeper, '', '새 저장은 아직 서명 전');
  assert.strictEqual(api.needsInnkeeper(fresh), false, '튜토리얼 중에는 묻지 않아요');
  assert.strictEqual(api.needsInnkeeper(fresh, true), true, '서명 없이 저장한 튜토리얼도 다음 접속에는 서명부터 해요');
  const done = { ...fresh, openingCue: '', guestWorld: { ...fresh.guestWorld, introduced: ['dodoring'] } };
  assert.strictEqual(api.needsInnkeeper(done), true, '튜토리얼이 끝나면 서명을 받아요');
  assert.strictEqual(api.needsInnkeeper({ ...done, innkeeper: '코코넛' }), false, '서명은 한 번만');
  assert.strictEqual(api.needsInnkeeper({ ...fresh, innkeeper: '코코넛' }, true), false, '이미 서명한 기록은 이어서 해요');
  assert.strictEqual(api.innkeeperName('  코코\t\t넛  '), '코코 넛');
  assert.strictEqual(api.innkeeperName('   '), '');
  assert.strictEqual(api.innkeeperName('가나다라마바사아자차카타'), '가나다라마바사아자차', '10글자까지');
  assert.strictEqual(api.innkeeperName(undefined), '');
  assert.strictEqual(api.innkeeperName({}), '', '별명 저장값이 잘못되면 다시 서명해요');
}

// 그림 한 장을 펼치면 가로×세로×4바이트를 쓴다. 파일은 15KB여도 빈 칸이 많은 큰 그림은 아이패드의 창을 꺼뜨린다.
{
  const heavy = [], dir = path.join(__dirname, '..', 'dev', 'img'), head = Buffer.alloc(30);
  for (const name of fs.readdirSync(dir, { recursive: true })) {
    if (!name.endsWith('.webp')) continue;
    const file = fs.openSync(path.join(dir, name), 'r');
    fs.readSync(file, head, 0, 30, 0);
    fs.closeSync(file);
    const kind = head.toString('latin1', 12, 16), bits = head.readUInt32LE(21);
    const [w, h] = kind === 'VP8X' ? [1 + head.readUIntLE(24, 3), 1 + head.readUIntLE(27, 3)]
      : kind === 'VP8L' ? [1 + (bits & 16383), 1 + (bits >>> 14 & 16383)]
      : [head.readUInt16LE(26) & 16383, head.readUInt16LE(28) & 16383];
    if (w * h * 4 > 40 * 1048576) heavy.push(`${name} ${w}×${h} ${Math.round(w * h * 4 / 1048576)}MB`);
  }
  assert.deepStrictEqual(heavy, [], '펼치면 40MB가 넘는 그림이 있어요. 빈 칸을 자르거나 장면을 나눠 주세요');
}

console.log('world OK');
