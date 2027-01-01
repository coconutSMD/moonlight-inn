// 카지노: 짓기와 요금, 손님의 돈, 섯다 족보·베팅·정산, 저장. node tools/test-casino.js [index.html] → casino OK (기본은 개발판)
// node tools/test-casino.js --sim 6000 은 자동 계산(20판 한 자리에서 잃고 일어날 확률)만 길게 돌린다.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const html = fs.readFileSync(process.argv.find(arg => arg.endsWith('.html')) || path.join(__dirname, '../dev/index.html'), 'utf8').replaceAll('\r\n', '\n');
const logic = html.match(/\/\/ ===== LOGIC START =====([\s\S]*?)\/\/ ===== LOGIC END =====/)[1];
const names = ['CASINO_LEVELS', 'CASINO', 'INN_SERVICES', 'LAST_BUILDABLE_INN', 'GUESTS', 'GAMBLER', 'WORK_TIMERS', 'newState', 'normalize', 'casinoFrom', 'casinoPurse',
  'keepCasinoPurse', 'casinoGuestSeat', 'seotdaPlayers', 'seotdaContacts', 'seotdaReady', 'countSeotdaHand', 'startCasinoBowls', 'gamblerOpen', 'settleGambler', 'takeGamblerPot',
  'canBuildCasino', 'startCasinoConstruction', 'finishBuilding', 'finishDueWork', 'SEOTDA_TYPES', 'SEOTDA_GUESTS', 'SEOTDA_DECK', 'SEOTDA_RANK', 'seotdaValue', 'seotdaName',
  'seotdaSeat', 'emptySeotdaSeat', 'newSeotda', 'seotdaAlive', 'paySeotda', 'seotdaOptions', 'actSeotda', 'seotdaBrain', 'seotdaPonder', 'seotdaPots', 'seotdaHand', 'staffBath', 'nextServiceRate'];
names.push('guestSeotdaTable','advanceGuestSeotda','SEOTDA_COMBOS','SEOTDA_COMBO_TOP');
const G = new Function(logic + '\nreturn {' + names.filter(n => n !== 'nextServiceRate').join(',') + ',set state(v){state=v;},get state(){return state;}};')();
const { SEOTDA_DECK, seotdaValue, seotdaName, seotdaSeat, newSeotda, seotdaHand, seotdaBrain, seotdaPonder, seotdaOptions, seotdaPots, SEOTDA_TYPES, SEOTDA_GUESTS } = G;
const HOUR = 3600000, NOW = 1798700000000;

// ----- 섯다 족보 -----
const card = (n, k) => SEOTDA_DECK.find(c => c.n === n && Boolean(c.k) === Boolean(k));
assert.equal(SEOTDA_DECK.length, 40);
assert.equal(new Set(SEOTDA_DECK.map(c => c.id)).size, 40);
assert.deepEqual(SEOTDA_DECK.filter(c => c.k).map(c => c.n), [1, 3, 8]);
// 뒷면 한 장과 앞면 40장. 덮개나 다른 그림을 같은 패에 겹치지 않는다.
{
  const render = new Function(html.slice(html.indexOf('const CZ_HWATU='), html.indexOf('const czButton=')) + '\nreturn czCard;')();
  const files = new Set();
  for (const c of [null, ...SEOTDA_DECK]) {
    const el = render(c);
    const src = [...el.matchAll(/<img src="([^"]+)"/g)].map(m => m[1].split('?')[0]);
    const name = c ? String(c.n).padStart(2, '0') + '-' + (c.id % 4 + 1) : 'back';
    assert.deepEqual(src, ['img/casino/hwatu/' + name + '.webp']);
    assert.equal(el.includes('<i>광</i>'), Boolean(c?.k));
    assert(fs.existsSync(path.join(__dirname, '../dev', src[0])));
    files.add(src[0]);
  }
  assert.equal(files.size, 41);
  assert(!html.includes('.cz-c.mine::after'));
}
const pairs = [[1, 2, '알리'], [1, 4, '독사'], [1, 9, '구삥'], [1, 10, '장삥'], [4, 10, '장사'], [4, 6, '세륙']];
// 첫 패를 받으면 각 조합을 완성하는 월만 보인다. 일반 패와 광이 같은 월이어도 구별한다.
const guide = new Function('game', 'const {SEOTDA_DECK, SEOTDA_COMBOS, SEOTDA_COMBO_TOP, seotdaValue, seotdaName}=game;\n'
  + html.slice(html.indexOf('function seotdaHint('), html.indexOf('// 섯다 한 자리.')) + '\nreturn seotdaHint;')(G);
for (const first of SEOTDA_DECK) {
  const strip = guide([first]);
  assert(!strip.includes('aria-current'));
  const cells = [...strip.matchAll(/<span[^>]*>(.*?)<\/span>/g)].map(m => m[1]);
  assert.deepEqual(cells.map(s => s.replace(/<i[^>]*>\d+<\/i>/g, '')), ['광땡', '땡', ...pairs.map(p => p[2]), '끗']);
  const needed = cells.map(s => [...s.matchAll(/aria-label="(\d+[광월])"/g)].map(m => m[1]));
  assert.deepEqual(needed, [
    first.k ? [1, 3, 8].filter(n => n !== first.n).map(n => n + '광') : [], [first.n + '월'],
    ...pairs.map(([x, y]) => x === first.n ? [y + '월'] : y === first.n ? [x + '월'] : []), []
  ]);
}
const order = [[card(3, 1), card(8, 1)], [card(1, 1), card(8, 1)], [card(10), card(10)], [card(1), card(1)],
  ...pairs.map(([a, b]) => [card(a), card(b)]), [card(4), card(5)], [card(7), card(8)], [card(2), card(8)]];
assert.deepEqual(order.map(c => seotdaName(...c)), ['38광땡', '18광땡', '10땡', '1땡', ...pairs.map(p => p[2]), '9끗', '5끗', '0끗']);
order.slice(1).forEach((c, i) => assert.ok(seotdaValue(...order[i]) > seotdaValue(...c)));
order.slice(1).forEach((c, i) => assert.ok(G.SEOTDA_RANK[seotdaValue(...order[i])] > G.SEOTDA_RANK[seotdaValue(...c)]));
const counts = new Map();
for (const [i, a] of SEOTDA_DECK.entries()) for (const b of SEOTDA_DECK.slice(i + 1)) {
  const combo = pairs.find(([x, y]) => x === a.n && y === b.n);
  const name = a.k && b.k ? '' + a.n + b.n + '광땡' : a.n === b.n ? a.n + '땡' : combo?.[2] ?? (a.n + b.n) % 10 + '끗';
  assert.equal(seotdaName(a, b), name);
  assert.equal(seotdaName(b, a), name);
  assert.equal(seotdaValue(a, b), seotdaValue(b, a));
  const strip = guide([a, b]);
  assert.equal(strip, guide([b, a]));
  assert(!strip.includes('<i'));
  assert.deepEqual([...strip.matchAll(/aria-current="true"><b>(.*?)<\/b>/g)].map(m => m[1]), [name]);
  counts.set(name, (counts.get(name) || 0) + 1);
}
assert.equal([...counts.values()].reduce((a, b) => a + b), 780);
assert.equal(counts.size, 29);
for (const [, , name] of pairs) assert.equal(counts.get(name), 16);
assert.equal(seotdaValue(card(1, 1), card(3, 1)), seotdaValue(card(8, 1), card(1, 1)));
assert.equal(seotdaName(card(8, 1), card(1, 1)), '18광땡');

// ----- 올인 정산: 낸 만큼까지만 가져간다 -----
const pots = (...rows) => seotdaPots({ seats: rows.map(([total, dead]) => ({ total, dead })) });
assert.deepEqual(pots([3000], [3000], [5000]), [{ sum: 9000, ids: [0, 1, 2] }, { sum: 2000, ids: [2] }]);
assert.deepEqual(pots([3000], [7000], [7000]), [{ sum: 9000, ids: [0, 1, 2] }, { sum: 8000, ids: [1, 2] }]);
assert.deepEqual(pots([500, true], [2000], [2000], [0, true]), [{ sum: 4500, ids: [1, 2] }]);
assert.deepEqual(pots([4000, true], [2000], [3000]), [{ sum: 6000, ids: [1, 2] }, { sum: 3000, ids: [2] }]);

// ----- 자동으로 치기. 가상 주인은 여섯 성격의 평균 숫자로 치고 성격별 추가 규칙은 없다 -----
// 치는 방식을 바꾸면 결과도 달라진다. 허세를 전혀 안 부리면 약 53%, 상대가 올린 것을 믿지 않고 다 따라가면 약 55~57%다.
const mean = key => Object.values(SEOTDA_TYPES).reduce((sum, t) => sum + t[key], 0) / 6;
const plain = { bluff: mean('bluff'), max: 1, fold: mean('fold'), trust: mean('trust'), hide: mean('hide'), more: [1, 3] };
function owner(gold) { return Object.assign(seotdaSeat('me', gold), { type: 'plain', trait: plain }); }
// 두 사람이 끝까지 콜하면 새 족보는 모두 9끗을 이기고 1땡에는 진다. 실제 판돈 지급까지 본다.
for (const [x, y, name] of pairs) for (const [a, b, winner] of [[2, 7, 0], [1, 1, 1]]) {
  const table = newSeotda([owner(5000), seotdaSeat('dor', 5000)]);
  const hand = seotdaHand(table);
  assert.equal(hand.next().value.step, 'ante');
  const deal = [x, a, y, b].map(n => table.deck.splice(table.deck.findIndex(c => c.n === n), 1)[0]);
  table.deck.push(...deal.reverse());
  let event;
  do { event = hand.next(event?.step === 'turn' ? 'call' : 0).value; } while (event.step !== 'end');
  assert.equal(table.seats[0].hand, name);
  assert.equal(event.winner, winner);
  assert.equal(event.got[winner], 1000);
  assert.equal(table.seats[winner].gold, 5500);
}
function play(table, check) {
  const hand = seotdaHand(table);
  const before = table.seats.reduce((sum, p) => sum + p.gold, 0);
  let answer, last;
  for (;;) {
    const { value, done } = hand.next(answer);
    if (done) break;
    answer = undefined; last = value;
    if (value.step === 'turn') answer = check ? check(table, value.i) : seotdaBrain(table, value.i);
    if (value.step === 'pick') answer = Math.random() < .5 ? 0 : 1;
  }
  assert.equal(table.seats.reduce((sum, p) => sum + p.gold, 0), before, '돈이 새면 안 된다');
  assert.ok(table.seats.every(p => p.gold >= 0));
  assert.equal(last.step, 'end');
  assert.equal(last.got.reduce((a, b) => a + b), last.pot);
  return last;
}
const ids = Object.keys(SEOTDA_GUESTS), any = list => list[Math.floor(Math.random() * list.length)];
const guest = () => seotdaSeat(any(ids), 5000 + Math.floor(Math.random() ** 2 * 300) * 100);
function sitting(gold, foes, hands) {
  const table = newSeotda([owner(gold), ...Array.from({ length: 3 }, (_, i) => i < foes ? guest() : G.emptySeotdaSeat())]);
  for (let n = 0; n < hands && table.seats[0].gold >= 500; n++) {
    play(table);
    table.seats.forEach((p, i) => { if (i && !p.away && p.gold < 500) table.seats[i] = guest(); });
  }
  return table.seats[0].gold - gold;
}
function chance(count, foes) {
  const net = Array.from({ length: count }, () => sitting(30000, foes, 20));
  return { lose: net.filter(n => n < 0).length / count, mean: net.reduce((a, b) => a + b) / count };
}
if (process.argv[2] === '--sim') {
  const count = Number(process.argv[3]) || 6000;
  for (const foes of [3, 2]) {
    const r = chance(count, foes);
    console.log('상대', foes + '명', '잃고 일어날 확률', (r.lose * 100).toFixed(1) + '%', '평균 손익', Math.round(r.mean) + '골드');
  }
  process.exit();
}

// ----- 손님은 남이 숨긴 패를 쓰지 않는다: 숨긴 패를 모두 바꿔도 같은 난수에서 같은 판단을 한다 -----
function seeded(seed, run) {
  const real = Math.random; let x = seed;
  Math.random = () => (x = x * 16807 % 2147483647) / 2147483647;
  try { return run(); } finally { Math.random = real; }
}
let peeks = 0;
for (let n = 0; n < 400; n++) {
  play(newSeotda([owner(30000), guest(), guest(), guest()]), (table, i) => {
    if (!i) return seotdaBrain(table, i);
    const seed = 1 + Math.floor(Math.random() * 2e9);
    const act = seeded(seed, () => seotdaBrain(structuredClone(table), i)), wait = seeded(seed, () => seotdaPonder(table, i));
    const twin = structuredClone(table);
    twin.deck = [];
    twin.seats.forEach((p, j) => { if (j !== i) p.cards = p.cards.map((c, k) => k === p.open ? c : any(SEOTDA_DECK)); });
    assert.equal(seeded(seed, () => seotdaBrain(twin, i)), act);
    // 고민하는 시간은 자기 패와도 상관이 없다.
    twin.seats[i].cards = twin.seats[i].cards.map(() => any(SEOTDA_DECK)); twin.seats[i].nerve = Math.random();
    assert.equal(seeded(seed, () => seotdaPonder(twin, i)), wait);
    assert.ok(wait >= 1 && wait <= 15);
    peeks++;
    return seotdaBrain(table, i);
  });
}
assert.ok(peeks > 1500);

// 같은 첫 장과 배짱에서 콜 후 남은 돈과 성격만 바꾼다. 주인과 두 손님의 잔액은 같다.
{
  function opening(id, other, gold=20000) {
    const t = newSeotda([owner(other), seotdaSeat(id, gold), seotdaSeat('dor', other), seotdaSeat('yeoul', other)]);
    t.round = 1; t.pot = 2000;
    t.seats.forEach(p => p.total = 500);
    Object.assign(t.seats[1], { cards: [card(2, false)], mood: 1, nerve: .2 });
    return t;
  }
  const decide = t => seeded(1, () => seotdaBrain(t, 1));
  assert.equal(decide(opening('solpangu', 20000)), 'call');
  assert.equal(decide(opening('solpangu', 10000)), 'half');
  assert.equal(decide(opening('bami', 10000)), 'quarter');
  assert.equal(decide(opening('todok', 10000)), 'call');
  assert.equal(decide(opening('solpangu', 500, 1500)), 'call', '자금 압박에 잔액의 1/4을 넘게 걸지 않는다');
  const t = opening('solpangu', 5000);
  t.seats[0].gold = 20000;
  t.seats[2].dead = true;
  Object.assign(t.seats[3], { allin: true, gold: 0 });
  assert.equal(decide(t), 'call', '다이와 올인한 손님은 비교에서 제외');
  t.seats[0].gold = 5000;
  assert.equal(decide(t), 'half');
  t.seats[1].ups = 1;
  assert.equal(decide(t), 'call', '같은 판에 자금 압박을 반복하지 않는다');
  t.seats[1].ups = 0;
  Object.assign(t.seats[0], { allin: true, gold: 0 });
  assert.equal(decide(t), 'call', '더 낼 상대가 없으면 압박하지 않는다');
}

// 너무 자주 접지 않는다: 주인이 매번 하프로 올려도 첫 장에서는 거의 남고, 낮은 패로도 끝까지 따라오는 손님이 있다.
// 새 족보로 첫 장의 가치 차이가 커져 경계값에 가까워졌다. 같은 25,000판과 기존 비율로 비교한다.
const folds = { all: 0, first: 0, low: 0, lowStay: 0 };
const foldHands = 25000;
seeded(173, () => {
  for (let n = 0; n < foldHands; n++) {
    const table = newSeotda([owner(30000), guest(), guest(), guest()]);
    play(table, (t, i) => {
      if (!i) return seotdaOptions(t, i).canRaise ? 'half' : 'call';
      const act = seotdaBrain(t, i), low = t.round === 2 && seotdaOptions(t, i).need > 0 && seotdaValue(...t.seats[i].cards) <= 4;
      if (act === 'die') { folds.all++; if (t.round === 1) folds.first++; }
      if (low) { folds.low++; if (act !== 'die') folds.lowStay++; }
      return act;
    });
  }
});
assert.ok(folds.all / (foldHands * 3) < .5, '손님이 너무 자주 다이한다');
assert.ok(folds.first / (foldHands * 3) < .1, '첫 장만 보고 너무 자주 다이한다');
assert.ok(folds.lowStay / folds.low > .12 && folds.lowStay / folds.low < .6, '낮은 패로 따라오는 정도 ' + folds.lowStay / folds.low);

// 아무거나 눌러도 규칙이 지켜진다: 최소 500골드, 올리기 첫 베팅 두 번·둘째 베팅 세 번, 비기면 한 장 승부.
let duels = 0;
for (let n = 0; n < 4000; n++) {
  const table = newSeotda([owner(any([500, 700, 5000, 90000])), guest(), any([guest, G.emptySeotdaSeat])(), guest()]);
  const hand = seotdaHand(table); let answer;
  for (;;) {
    const { value, done } = hand.next(answer);
    if (done) break;
    if (value.step === 'turn') {
      const o = seotdaOptions(table, value.i), p = table.seats[value.i];
      assert.ok(!p.dead && !p.allin && table.raises <= (table.round === 1 ? 2 : 3));
      if (o.canRaise) assert.ok(o.quarter === p.gold || o.quarter - o.need >= 500);
      answer = any(['die', 'check', 'call', 'call', 'quarter', 'half', 'allin']);
    } else answer = undefined;
    if (value.step === 'duel') { duels++; assert.equal(value.top, Math.max(...value.cards.map(c => c.n))); }
  }
}
assert.ok(duels > 20);
// 첫 판은 주인부터, 그다음은 이긴 사람부터 건다.
{
  const table = newSeotda([owner(50000), guest(), guest(), guest()]);
  let expected = 0;
  for (let n = 0; n < 30; n++) {
    table.seats.forEach(p => { p.gold = 50000; });
    const hand = seotdaHand(table); let step = hand.next(), first = null;
    while (!step.done) {
      const v = step.value;
      if (v.step === 'turn') first ??= v.i;
      if (v.step === 'end') { assert.equal(first, expected); expected = v.winner; }
      step = hand.next(v.step === 'turn' ? 'call' : undefined);
    }
  }
}

// ----- 시설 -----
const everyone = G.GUESTS.map(g => g.id);
const inn = (over = {}) => normalizeState(Object.assign(G.newState(), { inn: 8, openingCue: '', gold: 20000, boardBuilt: true,
  discovered: [...everyone], guestWorld: { introduced: [...everyone], merchantGuide: 'read' } }, over));
function normalizeState(s) { return G.normalize(JSON.parse(JSON.stringify(s))); }
// 입구와 관전에서 같은 판을 이어 받는다. 주인 몫은 다음 판 전까지 0이다.
{
  const s=inn({casinoLevel:1}),before=JSON.stringify(s.casino),gold=s.gold;
  const ids=['solpangu','yeoul','dor'];
  assert.equal(G.guestSeotdaTable(s,ids.slice(0,1),NOW),null);
  for(let n=0;n<100;n++){
    const group=ids.slice(0,2+n%2),live=G.guestSeotdaTable(s,group,NOW);
    const game=live.G,amount=group.reduce((sum,id)=>sum+G.casinoPurse(s,id,NOW),0);
    assert.deepEqual(game.seats.filter(p=>!p.away).map(p=>p.id),group);
    assert.ok(game.pot>=group.length*500);
    assert.ok(live.action.i>0);
    let steps=0;
    while(live.event.step!=='end'){
      assert.ok(++steps<100);
      if(live.event.step==='turn')assert.notEqual(live.event.i,0);
      assert.equal(game.seats[0].cards.length,0);
      assert.equal(game.pot+game.seats.reduce((sum,p)=>sum+p.gold,0),amount);
      G.advanceGuestSeotda(live);
    }
    const end=live.event;
    assert.ok(end.winner>0);
    assert.equal(end.net[0],0);
    assert.equal(game.seats.reduce((sum,p)=>sum+p.gold,0),amount);
    G.advanceGuestSeotda(live);
    assert.equal(live.event,end);
    assert.equal(s.gold,gold);
    assert.equal(JSON.stringify(s.casino),before);
  }
}
assert.equal(G.LAST_BUILDABLE_INN, 9);
{
  const s = G.state = inn();
  assert.equal(G.gamblerOpen(s), false, '개발판에는 도박꾼이 오지 않는다');
  assert.equal(G.canBuildCasino(), false);
  const cost = G.CASINO_LEVELS[1];
  s.guestWorld.items = Object.fromEntries(cost.materials.map(m => [m.id, m.amount]));
  assert.deepEqual(cost.materials.map(m => m.amount), [3, 3, 2]);
  assert.ok(G.startCasinoConstruction());
  assert.equal(s.gold, 15000);
  assert.deepEqual(s.guestWorld.items, {});
  assert.equal(s.casinoBuildEnd - s.t, 3 * HOUR);
  assert.equal(normalizeState(s).casinoBuildEnd, s.casinoBuildEnd);
  assert.equal(G.CASINO.unlocked(s), false);
  G.finishDueWork(s, s.casinoBuildEnd);
  assert.equal(s.casinoLevel, 1);
  assert.ok(s.buildNotices.includes('casino:1'));
  assert.ok(G.CASINO.unlocked(s) && G.CASINO.capacity(s) === 2 && G.CASINO.ratePerBlock(s) === 8);
  assert.equal(G.startCasinoConstruction(), false, '2레벨은 아직 지을 수 없다');
  assert.equal(normalizeState(s).casinoLevel, 1);
  assert.ok(normalizeState(s).buildNotices.includes('casino:1'));
  assert.equal(normalizeState({ ...s, inn: 7 }).casinoLevel, 0);
  // 컵 찾기: 횟수 제한 없이 500골드부터 두 배씩
  for (let n = 0; n < 3; n++) {
    const gold = s.gold;
    assert.ok(G.startCasinoBowls(s));
    assert.equal(G.startCasinoBowls(s), false);
    assert.equal(s.gold, gold - 500);
    assert.equal(G.settleGambler(s, true), 1000);
    assert.equal(normalizeState(s).gambler.run.wins, 1);
    assert.equal(G.takeGamblerPot(s), 1000);
    assert.equal(s.gold, gold + 500);
  }
  s.gold = 499;
  assert.equal(G.startCasinoBowls(s), false);
}
// 옛 저장에는 카지노 칸이 없다.
{
  const old = inn(); delete old.casino; delete old.casinoLevel; delete old.casinoBuildEnd;
  const s = normalizeState(old);
  assert.deepEqual([s.casinoLevel, s.casinoBuildEnd, s.casino], [0, 0, { day: 0, hands: 0, purses: {} }]);
  assert.deepEqual(G.casinoFrom({ day: -1, hands: 'x', purses: { solpangu: { gold: -5, base: 1.5 }, nobody: { gold: 1 } } }), { day: 0, hands: 0, purses: { solpangu: { gold: 0, base: 0, broke: 0 } } });
}

// ----- 손님의 돈 -----
{
  const s = inn({ casinoLevel: 1 });
  const earn = (id, gold) => { s.guestJournals[id].items = { ...s.guestJournals[id].items, gold }; };
  earn('solpangu', 3000);
  assert.equal(G.casinoPurse(s, 'solpangu', NOW), 8000);
  G.keepCasinoPurse(s, 'solpangu', 1200, NOW); earn('solpangu', 3800);
  assert.equal(G.casinoPurse(s, 'solpangu', NOW), 5800);
  G.keepCasinoPurse(s, 'solpangu', 9000, NOW); earn('solpangu', 4600);
  assert.equal(G.casinoPurse(s, 'solpangu', NOW), 9800);
  earn('solpangu', 100);
  assert.equal(G.casinoPurse(s, 'solpangu', NOW), 9000, '골드 기록이 줄면 더하지 않는다');
  G.keepCasinoPurse(s, 'solpangu', 300, NOW); earn('solpangu', 700);
  assert.equal(G.casinoPurse(s, 'solpangu', NOW + 12 * HOUR - 1), 0);
  assert.equal(G.casinoPurse(s, 'solpangu', NOW + 12 * HOUR), 5600);
  assert.equal(G.casinoPurse(normalizeState(s), 'solpangu', NOW + HOUR), 0, '저장해도 12시간이 이어진다');

  // 섯다 잔액과 새 모험 수입은 개인별로 한 번만 이어진다. 같은 자리에 여러 판 머물러도 같다.
  earn('bami', 12000);
  G.keepCasinoPurse(s, 'bami', 50000, NOW);
  earn('bami', 15000);
  const returning = G.casinoGuestSeat(normalizeState(s), 'bami', NOW + HOUR);
  assert.equal(returning.gold, 53000, '남은 5만 골드와 새로 번 3천 골드');
  assert.equal(G.casinoPurse(s, 'bami', NOW + HOUR), 53000, '입장 가능 여부 조회로는 돈이 늘지 않는다');
  earn('bami', 17000);
  for (const gold of [55000, 52000]) G.keepCasinoPurse(s, 'bami', gold, NOW + HOUR, returning.tripBase);
  const again = G.casinoGuestSeat(normalizeState(s), 'bami', NOW + 2 * HOUR);
  assert.equal(again.gold, 54000, '마지막 판의 잔액과 섯다 중에 끝난 모험의 수입');
  G.keepCasinoPurse(s, 'bami', again.gold, NOW + 2 * HOUR, again.tripBase);
  assert.equal(G.casinoPurse(normalizeState(s), 'bami', NOW + 3 * HOUR), 54000, '재접속해도 같은 보상을 두 번 받지 않는다');
  assert.equal(G.casinoPurse(s, 'solpangu', NOW + HOUR), 0, '다른 모험가가 거둔 수입은 섞이지 않는다');

  // 앉을 손님: 카지노 손님 먼저, 다른 시설 이용 중이면 제외. 연락은 여관에 없는 손님에게만.
  const met = ['solpangu', 'yeoul', 'todok', 'dor', 'bami', 'haeba'];
  s.discovered = [...met]; s.guestWorld.introduced = [...met];
  const stay = (id, service) => ({ id: met.indexOf(id) + 1, characterId: id, name: id, left: HOUR, total: 2 * HOUR, ...(service ? { service: { id: service, until: 2 * HOUR } } : {}) });
  s.guests = [stay('solpangu'), stay('yeoul'), stay('todok', 'hot-spring'), stay('dor', 'casino')];
  assert.deepEqual(G.seotdaPlayers(s, NOW + HOUR), ['dor', 'yeoul']);
  assert.deepEqual(new Set(G.seotdaPlayers(s, NOW + 13 * HOUR)), new Set(['dor', 'yeoul', 'solpangu']));
  assert.deepEqual(G.seotdaContacts(s, NOW), ['bami', 'haeba']);
  assert.ok(G.seotdaReady(s, NOW));
  s.guests = [stay('todok', 'hot-spring')]; s.discovered = ['todok', 'solpangu', 'bami'];
  assert.equal(G.seotdaReady(s, NOW + HOUR), false);
  assert.equal(G.seotdaReady(s, NOW + 12 * HOUR), true, '12시간이 지나면 다시 열린다');

  // 말리는 말: 5판, 15판, 25판… 0시에 다시 센다.
  const said = Array.from({ length: 40 }, (_, i) => [i + 1, G.countSeotdaHand(s, NOW)]).filter(([, k]) => k >= 0);
  assert.deepEqual(said, [[5, 0], [15, 1], [25, 2], [35, 3]]);
  assert.equal(G.countSeotdaHand(s, NOW + 24 * HOUR), -1);
  assert.equal(s.casino.hands, 1);
}
assert.ok(ids.every(id => G.GUESTS.some(g => g.id === id)) && G.GUESTS.every(g => SEOTDA_GUESTS[g.id]), '모든 손님에게 성격이 있어야 한다');

// ----- 대사: 상황마다 말이 있다 -----
const text = JSON.parse(html.match(/^const CASINO_TEXT=(\{.*\});$/m)[1]);
for (const [id, type] of Object.entries(SEOTDA_GUESTS)) {
  for (const kind of ['sit', 'up', 'call', 'check', 'die', 'allin', 'win', 'lose', 'pup', 'pdie', 'slow', 'tie', 'broke'])
    assert.ok((text.special[id] || text.lines[type])[kind].length, id + ' ' + kind);
  assert.equal((text.special[id] || text.lines[type]).ans.length, text.talk.length);
  assert.ok(text.reply[id] && (text.special[id] || text.own[id].length === 3));
}

// ----- 공개판에도 있다(공개판 1.10부터) -----
const lines = html.split('\n'); let dev = false;
const open = lines.filter(line => {
  const mark = line.trim();
  if (/^(\/\* DEV_ONLY_START \*\/|<!-- DEV_ONLY_START -->)$/.test(mark)) { dev = true; return false; }
  if (/^(\/\* DEV_ONLY_END \*\/|<!-- DEV_ONLY_END -->)$/.test(mark)) { dev = false; return false; }
  return !dev;
}).join('\n');
for (const part of ['function showCasinoHome', 'function playSeotda', 'function* seotdaHand', 'casinoMusic=musicList', "case 'build-casino'"]) assert.ok(open.includes(part), part);
assert.ok(!open.includes('function devCasino'), '개발 도구는 공개판에 넣지 않는다');
// 카지노가 생긴 뒤로 도박꾼은 두 판 모두 찾아오지 않는다.
assert.equal(G.gamblerOpen(Object.assign(G.newState(), { inn: 9, openingCue: '' })), false);
// 카지노 화면에는 도박꾼을 넣지 않는다(사용자 결정). 컵 그림만 함께 쓴다.
const casinoScreens = html.slice(html.indexOf('// ===== 카지노 화면 ====='), html.indexOf('function seotdaBook'));
assert.ok(casinoScreens.includes('function showCasinoHome') && !/img\/(gambler|guests\/gambler)\//.test(casinoScreens));
// 여관 9레벨과 거기서 열리는 시설도 공개판에 있다.
for (const level of ['INN_LODGING[9]=', 'INN_UPGRADES[8]=', 'FARM_LEVELS[2]=', 'SPRING_LEVELS[4]=', 'RESTAURANT_LEVELS[3]=']) assert.ok(open.includes(level), level);
for (const place of ['restaurant-3', 'hot-spring-4']) for (const name of ['day', 'moon', 'day-parts', 'moon-parts'])
  assert.ok(html.includes(`img/${place}/${name}.webp?h=`), place + ' ' + name);
// 농장 2레벨은 1레벨 흙밭을 두 번 그린다. 보관 중인 옛 그림은 지문 표에만 남을 수 있다.
assert.doesNotMatch(html.replace(/^const ASSET_HASH=.*$/m, ''), /img\/farm-2\/|fence-plot|mm-fenced/);
for (const name of ['ground', 'wind', 'still']) assert.ok(html.includes(`img/farm/${name}.webp?h=`), name);
for (const name of ['day-idle', 'day-occupied', 'moon-idle', 'moon-occupied']) assert.ok(html.includes(`img/inn-9/${name}.webp?h=`), name);

const { lose, mean: net } = chance(1500, 3);
console.log('평균으로 치는 주인이 20판 뒤 잃고 일어날 확률', (lose * 100).toFixed(1) + '%', '평균 손익', Math.round(net) + '골드');
assert.ok(lose > .44 && lose < .58, '손님의 실력이 크게 달라졌다');
console.log('casino OK');
