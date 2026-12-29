// 씨앗·작물 얻기(개발판 v2.8) 시험. node tools/test-seed-crop.js → seed-crop OK
// 상점 씨앗 탭, 전투 클리어 보상, 출석 보상, 강담 2레벨 작물 묶음을 확인한다.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const html = fs.readFileSync(path.join(__dirname, '../dev/index.html'), 'utf8');
const logic = html.match(/\/\/ ===== LOGIC START =====([\s\S]*?)\/\/ ===== LOGIC END =====/)[1];
const math = Object.create(Math);
let queued = [];
math.random = () => (queued.length ? queued.shift() : Math.random());
const game = new Function('Math', logic + `
  // 이 시험은 F등급 전투 자체를 검증한다. 개발판 자동 완료는 test-staff.js에서 검증한다.
  completeDevRankF=()=>{};
  const GAME_VERSION=DEV_VERSION;
  return { SEED_SHOP, SEED_SHOP_GRADES, FARM_DROP, ATTENDANCE_SEED_WEIGHTS, ATTENDANCE_NORMAL, ATTENDANCE_GOOD, GUEST_RARITIES,
    ITEM_CATALOG, FARM_SEEDS, MERCHANT_LEVELS, kstDay, seedShopLeft, buySeed, rollFarmDrop, farmDropGrade, farmItemText,
    rollAttendancePrize, claimAttendance, merchantGoods, merchantTerms, keeperBonuses, keeperFrom, battleStart, battleQueue, battlePass, battleUse,
    start() { state = newState(); return state; },
    load(raw) { state = parseSave(raw); return state; },
    get state() { return state; }
  };`)(math);

const GRADES = [...game.GUEST_RARITIES];
const DAY = 24 * 3600000;
// 2026-12-20 00:00 한국 시간
const midnight = Date.UTC(2026, 11, 19, 15);
function farmGame(built = true) {
  const s = game.start();
  s.inn = 7; s.farmLevel = built ? 1 : 0; s.gold = 100000;
  return s;
}
const bagCount = (s, id) => s.guestWorld.items[id] || 0;
const setLuck = (s, luck) => game.keeperBonuses.set(s.keeper, { hp: 0, atk: 0, luck });

// 가방 설명은 씨앗 8등급이 공통이고 작물 24종은 각각 다르다. 재배 시간은 별도 값이다.
{
  assert.equal(game.FARM_SEEDS.length, 8);
  const descriptions = new Set();
  for (const [index, seed] of game.FARM_SEEDS.entries()) {
    assert.equal(seed.hours, index + 1);
    assert.equal(seed.description, '무엇이 나올지 모르겠다. 어디서 발견한 씨앗인지도 모르겠다. 심은 시간에 따라서 열매가 달라진다는 소문이 있다.');
    for (const crop of seed.pools.flat()) {
      assert.ok(crop.description?.trim(), crop.name);
      assert.doesNotMatch(crop.description, /에 심은 미지의 씨앗에서 자란/);
      descriptions.add(crop.description);
    }
  }
  assert.equal(descriptions.size, 24);
  assert.equal(game.ITEM_CATALOG.get('crop:토마토').description, '토마토는 거꾸로 읽어도 토마토');
}

// ① 상점 씨앗 탭: 아래 네 등급, 등급마다 하루 3개, 0시 초기화, 농장 전에는 못 산다.
{
  assert.deepEqual(game.SEED_SHOP.prices, { 일반: 50, 희귀: 150, 레어: 300, 고급: 500 });
  assert.equal(game.SEED_SHOP.limit, 3);
  const locked = farmGame(false);
  assert.equal(game.buySeed(locked, '일반', midnight), false);
  assert.equal(locked.gold, 100000);

  const s = farmGame();
  for (const grade of game.SEED_SHOP_GRADES) {
    const price = game.SEED_SHOP.prices[grade];
    for (let i = 0; i < 3; i++) {
      assert.equal(game.seedShopLeft(s, grade, midnight + 1000), 3 - i);
      const gold = s.gold;
      assert.ok(game.buySeed(s, grade, midnight + 1000));
      assert.equal(gold - s.gold, price);
    }
    assert.equal(game.seedShopLeft(s, grade, midnight + 1000), 0);
    assert.equal(game.buySeed(s, grade, midnight + 1000), false);
    assert.equal(bagCount(s, 'seed:' + grade), 3);
  }
  // 영웅 이상은 상점에 없다.
  assert.equal(game.seedShopLeft(s, '영웅', midnight), 0);
  assert.equal(game.buySeed(s, '영웅', midnight), false);
  // 저장했다 불러와도 오늘 산 개수가 남는다.
  const loaded = game.load(JSON.stringify(s));
  assert.equal(game.seedShopLeft(loaded, '희귀', midnight + DAY - 1), 0);
  // 다음 날 0시에 다시 3개.
  assert.equal(game.seedShopLeft(loaded, '희귀', midnight + DAY), 3);
  // 시계를 과거로 돌리면 사지 못한다.
  assert.equal(game.seedShopLeft(loaded, '희귀', midnight - 1), 0);
  assert.ok(game.buySeed(loaded, '희귀', midnight + DAY));
  assert.deepEqual(loaded.seedShop.bought, { 일반: 0, 희귀: 1, 레어: 0, 고급: 0 });
  // 골드가 모자라면 사지 못한다.
  loaded.gold = 499;
  assert.equal(game.buySeed(loaded, '고급', midnight + DAY), false);
  assert.equal(loaded.gold, 499);
  // 옛 저장에는 빈 기록이 채워진다.
  const old = farmGame(); delete old.seedShop;
  assert.deepEqual(game.load(JSON.stringify(old)).seedShop, { day: 0, bought: { 일반: 0, 희귀: 0, 레어: 0, 고급: 0 } });
}

// ② 전투 클리어: 씨앗 5%+운×0.1%p, 작물 5%+운×0.1%p, 등급 상한과 다시 뽑기.
{
  assert.equal(game.rollFarmDrop(farmGame(false), 'F'), null);
  const s = farmGame();
  // 운 0: 0.05 미만은 씨앗, 0.05~0.1은 작물, 그 위는 없음.
  setLuck(s, 0);
  queued = [0.0499, 0]; assert.equal(game.rollFarmDrop(s, 'F'), 'seed:일반');
  queued = [0.05, 0, 0, 0]; assert.equal(game.ITEM_CATALOG.get(game.rollFarmDrop(s, 'F')).kind, 'crop');
  queued = [0.0999, 0, 0, 0]; assert.equal(game.ITEM_CATALOG.get(game.rollFarmDrop(s, 'F')).kind, 'crop');
  queued = [0.1]; assert.equal(game.rollFarmDrop(s, 'F'), null);
  // 운 50 → 각 10%, 운은 100까지만(각 15%).
  setLuck(s, 50);
  queued = [0.0999, 0]; assert.equal(game.rollFarmDrop(s, 'F'), 'seed:일반');
  queued = [0.1999, 0, 0, 0]; assert.equal(game.ITEM_CATALOG.get(game.rollFarmDrop(s, 'F')).kind, 'crop');
  queued = [0.2001]; assert.equal(game.rollFarmDrop(s, 'F'), null);
  setLuck(s, 300);
  queued = [0.2999, 0, 0, 0]; assert.equal(game.ITEM_CATALOG.get(game.rollFarmDrop(s, 'F')).kind, 'crop');
  queued = [0.3001]; assert.equal(game.rollFarmDrop(s, 'F'), null);
  queued = [];

  // 등급 비율과 모험지 등급별 상한. 상한 위는 등급만 다시 뽑으므로 나머지 비율은 그대로다.
  const weights = { 일반: 54, 희귀: 27, 레어: 9, 고급: 4, 영웅: 3, 전설: 1.5, 유니크: 1, 레전드: .5 };
  assert.deepEqual(game.FARM_DROP.weights, weights);
  for (const [rank, cap] of [['F', '영웅'], ['E', '전설'], ['D', '유니크'], ['C', '레전드'], ['S', '레전드']]) {
    const n = 200000, seen = Object.fromEntries(GRADES.map(g => [g, 0]));
    for (let i = 0; i < n; i++) seen[game.farmDropGrade(rank)]++;
    const allowed = GRADES.slice(0, GRADES.indexOf(cap) + 1);
    const total = allowed.reduce((sum, g) => sum + weights[g], 0);
    for (const grade of GRADES) {
      if (!allowed.includes(grade)) { assert.equal(seen[grade], 0, rank + ' ' + grade); continue; }
      const expect = weights[grade] / total, got = seen[grade] / n;
      assert.ok(Math.abs(got - expect) < Math.max(.004, expect * .12), rank + ' ' + grade + ' ' + got + ' vs ' + expect);
    }
  }
  // 작물은 그 등급의 세 작물이 같은 확률(시간대와 무관).
  setLuck(s, 0);
  const crops = {};
  for (let i = 0; i < 300000; i++) {
    const id = game.rollFarmDrop(s, 'F');
    if (id && id.startsWith('crop:') && game.ITEM_CATALOG.get(id).grade === '일반') crops[id] = (crops[id] || 0) + 1;
  }
  assert.deepEqual(Object.keys(crops).sort(), ['crop:감자', 'crop:당근', 'crop:무'].sort());
  const counts = Object.values(crops), mean = counts.reduce((a, b) => a + b) / 3;
  assert.ok(counts.every(c => Math.abs(c - mean) < mean * .08), JSON.stringify(crops));
  assert.equal(game.farmItemText('seed:희귀'), '미지의 씨앗(희귀) 1개');
  assert.equal(game.farmItemText('crop:감자'), '감자 1개');
}

// 전투 클리어에 실제로 붙는지: 실제 전투로 1스테이지를 깨고, 저장·불러오기 뒤에도 보상 창 기록이 남는다.
function battleWin(built, luck, cleared) {
  const s = game.start();
  s.inn = 7; s.farmLevel = built ? 1 : 0; s.welcomeLevels = [2, 3, 5];
  s.keeper = game.keeperFrom({ lv: 15, hpUps: '12121212121212', hp: 1 });
  setLuck(s, luck);
  if (cleared) s.battle.cleared = { [s.battle.site]: 1 };
  assert.ok(game.battleStart(s));
  const b = s.battle;
  b.board[0] = { id: 'sword', level: 7 };
  assert.ok(game.battleQueue(b, 0));
  assert.ok(game.battlePass(b));
  game.battleUse(s);
  assert.equal(b.phase, 'won');
  return s;
}
{
  let drops = 0, repeatDrops = 0;
  for (let i = 0; i < 300; i++) {
    const s = battleWin(true, 100, false);
    if (s.battle.reward.farm) {
      drops++;
      const id = s.battle.reward.farm;
      assert.ok(bagCount(s, id) >= 1);
      const loaded = game.load(JSON.stringify(s));
      assert.equal(loaded.battle.phase, 'won');
      assert.equal(loaded.battle.reward.farm, id);
    }
    // 이미 깬 스테이지를 다시 깨면 골드·재료는 없지만 씨앗·작물 판정은 한다.
    const again = battleWin(true, 100, true);
    assert.equal(again.battle.reward.gold, 0);
    if (again.battle.reward.farm) repeatDrops++;
    // 농장 전에는 나오지 않는다.
    assert.equal(battleWin(false, 100, false).battle.reward.farm, undefined);
  }
  // 운 100이면 씨앗 15%+작물 15% = 30%
  assert.ok(drops > 60 && drops < 120, 'drops ' + drops);
  assert.ok(repeatDrops > 60 && repeatDrops < 120, 'repeat ' + repeatDrops);
  // 잘못된 씨앗 기록은 받아들이지 않는다(전투 기록을 처음으로 돌린다).
  const s = battleWin(true, 0, false);
  s.battle.reward.farm = 'twig';
  assert.notEqual(game.load(JSON.stringify(s)).battle.phase, 'won');
}

// ③ 출석: 두 줄 모두 씨앗 1개. 일반 줄 54:27:9:4, 좋은 줄 영웅 60·전설 30·유니크 9·레전드 1. 농장 전에는 후보에서 뺀다.
{
  assert.equal(game.ATTENDANCE_NORMAL.length, 7);
  assert.equal(game.ATTENDANCE_GOOD.length, 5);
  assert.deepEqual(game.ATTENDANCE_SEED_WEIGHTS.normal, { 일반: 54, 희귀: 27, 레어: 9, 고급: 4 });
  assert.deepEqual(game.ATTENDANCE_SEED_WEIGHTS.good, { 영웅: 60, 전설: 30, 유니크: 9, 레전드: 1 });
  for (const good of [false, true]) {
    const s = farmGame();
    s.restaurantBuilt = true;
    const n = 140000, seeds = {}, options = new Set();
    let seedCount = 0;
    for (let i = 0; i < n; i++) {
      const prize = game.rollAttendancePrize(good);
      options.add(prize.gold ? 'gold' + prize.gold : prize.id.startsWith('seed:') ? 'seed'
        : prize.id === 'recipe-book:일반' || prize.id === 'costume-gacha-ticket' ? prize.id : 'item' + prize.n);
      if (prize.id?.startsWith('seed:')) {
        seedCount++;
        assert.equal(prize.n, 1);
        const grade = prize.id.slice(5);
        seeds[grade] = (seeds[grade] || 0) + 1;
      }
    }
    const w = game.ATTENDANCE_SEED_WEIGHTS[good ? 'good' : 'normal'];
    // 열린 후보끼리 같은 확률이다. 이 상태에서는 두 줄의 후보가 모두 열려 있다.
    const open = options.size;
    assert.equal(open, (good ? game.ATTENDANCE_GOOD : game.ATTENDANCE_NORMAL).length);
    assert.ok(Math.abs(seedCount / n - 1 / open) < .01, good + ' 씨앗 비율 ' + seedCount / n + ' 후보 ' + open);
    const total = Object.values(w).reduce((a, b) => a + b);
    assert.deepEqual(Object.keys(seeds).sort(), Object.keys(w).sort());
    for (const [grade, weight] of Object.entries(w)) {
      const expect = weight / total, got = seeds[grade] / seedCount;
      assert.ok(Math.abs(got - expect) < Math.max(.006, expect * .15), grade + ' ' + got + ' vs ' + expect);
    }
  }
  // 농장 전에는 씨앗이 나오지 않는다.
  farmGame(false);
  for (let i = 0; i < 20000; i++) {
    assert.ok(!game.rollAttendancePrize(i % 2 === 0).id?.startsWith('seed:'));
  }
  // 받은 씨앗은 가방에 들어가고 달력에 저장된다.
  const s = farmGame();
  queued = [0.99, 0.99, 0];
  const result = game.claimAttendance(midnight + 1000);
  assert.equal(result.prize.id, 'seed:일반');
  assert.equal(bagCount(s, 'seed:일반'), 1);
  const loaded = game.load(JSON.stringify(s));
  assert.deepEqual(loaded.attendance.prizes[0], { g: 0, id: 'seed:일반', n: 1 });
  queued = [];
}

// ④ 강담 2레벨: 진열 4칸, 농장을 지었으면 일반 작물 3종이 5개 묶음 1,000골드로 재료와 함께 후보에 든다.
{
  assert.equal(game.merchantTerms(1).slots, 3);
  assert.equal(game.merchantTerms(2).slots, 4);
  const built = farmGame(), locked = farmGame(false);
  const lv1 = game.merchantGoods(1, built);
  assert.ok(![...lv1.keys()].some(id => id.startsWith('crop:')));
  const lv2 = game.merchantGoods(2, built);
  const crops = [...lv2.keys()].filter(id => id.startsWith('crop:'));
  assert.deepEqual(crops.sort(), ['crop:감자', 'crop:당근', 'crop:무'].sort());
  for (const id of crops) assert.equal(lv2.get(id).unit * 5, 1000);
  assert.ok(![...game.merchantGoods(2, locked).keys()].some(id => id.startsWith('crop:')));
}

console.log('seed-crop OK');
