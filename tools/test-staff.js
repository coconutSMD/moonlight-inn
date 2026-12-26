// 직원 뽑기: 명단이 비었을 때 잠금, 여는 조건, 여관 티켓 1장, 등급 확률, 겹친 직원의 조각, 저장. 실행: node tools/test-staff.js
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const html = fs.readFileSync(path.join(__dirname, '../dev/index.html'), 'utf8');
const logic = html.match(/\/\/ ===== LOGIC START =====([\s\S]*?)\/\/ ===== LOGIC END =====/)[1];
const game = new Function(logic + `
  const GAME_VERSION=DEV_VERSION;
  return {newState,parseSave,exportCode,STAFF,STAFF_GRADES,STAFF_TICKETS,STAFF_REPEAT_PIECES,SHOP_INN,BATTLE_SITES,COSTUME_POOLS,
    staffPools,staffReady,staffOpen,canDrawStaff,drawStaff,staffFrom,newestTop};`)();
const roster = game.STAFF_GRADES.flatMap(([grade]) => [1, 2].map(n => ({id: grade + n, name: grade + n, grade, art: ''})));
const cleared = Object.fromEntries(game.BATTLE_SITES.map(site => [site.id, 5]));
function ready() {
  const s = game.newState();
  s.inn = game.SHOP_INN; s.innTickets = 3; s.battle.cleared = {...cleared};
  return s;
}

// 확률 합은 100%이고 1회에 여관 티켓 1장이다.
assert.deepEqual(game.STAFF_GRADES.map(([, rate]) => rate), [7500, 2100, 300, 80, 18, 2]);
assert.equal(game.STAFF_GRADES.reduce((sum, [, rate]) => sum + rate, 0), 10000);
assert.equal(game.STAFF_TICKETS, 1);

// 등급마다 직원이 정해지기 전에는 티켓을 쓰지 않는다.
for (const list of [[], roster.slice(0, 2), roster.filter(one => one.grade !== 'S')]) {
  const s = ready();
  assert.equal(game.canDrawStaff(s, list), false);
  assert.equal(game.drawStaff(s, () => 0, list), null);
  assert.equal(s.innTickets, 3);
}
// 실제 명단에 있는 직원은 등급이 맞고 이름·그림이 있으며 id가 겹치지 않는다.
for (const one of game.STAFF) assert(one.id && one.name && one.art && game.STAFF_GRADES.some(([g]) => g === one.grade));
assert.equal(new Set(game.STAFF.map(one => one.id)).size, game.STAFF.length);

// 개발판의 임시 직원은 등급마다 한 명이라 뽑기가 열린다. 임시 직원은 공개판에 나가지 않는다.
assert.equal(game.staffReady(), true);
{
  const list = html.match(/const STAFF=\[\n([\s\S]*?)\n\];/)[1].split('\n').map(line => line.trim());
  assert.deepEqual([list[0], list.at(-1)], ['/* DEV_ONLY_START */', '/* DEV_ONLY_END */']);
  for (const one of game.STAFF.filter(one => one.id.startsWith('dummy-'))) {
    const file = one.art.split('?')[0];
    assert(file.startsWith('img/shop/staff-dummy/') && fs.existsSync(path.join(__dirname, '../dev', file)), file);
  }
}
// 시험 스위치는 모험지 조건만 건너뛰고, 켠 상태가 저장에 남는다. 이상한 값은 끈 것으로 본다.
{
  const s = ready();
  s.battle.cleared = {}; s.staffTrial = true;
  assert.equal(game.canDrawStaff(s, roster), true);
  s.innTickets = 0;
  assert.equal(game.canDrawStaff(s, roster), false);
  assert.equal(game.parseSave(JSON.stringify(s)).staffTrial, true);
  assert.equal('staffTrial' in game.parseSave(JSON.stringify({...s, staffTrial: 'yes'})), false);
}

// 상점이 열리고, F등급 모험지를 모두 끝내고, 티켓이 있어야 한다.
for (const change of [s => s.inn = game.SHOP_INN - 1, s => s.innTickets = 0,
  s => s.battle.cleared[game.BATTLE_SITES.at(-1).id] = 4, s => delete s.battle.cleared[game.BATTLE_SITES[0].id]]) {
  const s = ready();
  change(s);
  assert.equal(game.canDrawStaff(s, roster), false);
}
assert.equal(game.canDrawStaff(ready(), roster), true);

// 처음이면 직원, 겹치면 그 직원의 조각 10개.
{
  const s = ready();
  assert.deepEqual(game.drawStaff(s, () => 0, roster), {item: roster[0], pieces: 0});
  assert.deepEqual([s.innTickets, s.staff], [2, {E1: {pieces: 0}}]);
  assert.equal(game.drawStaff(s, () => 0, roster).pieces, 10);
  assert.deepEqual([s.innTickets, s.staff], [1, {E1: {pieces: 10}}]);
}
// 표의 확률과 실제 확률이 같다: 1만 칸을 빠짐없이 뽑아 센다.
{
  const count = {};
  for (let i = 0; i < 10000; i++) {
    const s = ready(), rolls = [i / 10000 + 1e-9, .5];
    const {item} = game.drawStaff(s, () => rolls.shift(), roster);
    count[item.id] = (count[item.id] || 0) + 1;
  }
  assert.deepEqual(count, Object.fromEntries(game.STAFF_GRADES.map(([grade, rate]) => [grade + 2, rate])));
}
// 저장: 옛 기록에는 빈칸으로 생기고, 잘못된 값은 버린다.
{
  const s = game.newState();
  delete s.staff;
  assert.deepEqual(game.parseSave(JSON.stringify(s)).staff, {});
  assert.deepEqual(game.staffFrom({E1: {pieces: 20}, S2: {pieces: -3}, none: {pieces: 5}, D1: null}, roster), {E1: {pieces: 20}, S2: {pieces: 0}});
  assert.deepEqual(game.staffFrom('x', roster), {});
}
// 뽑기 화면의 주인공은 가장 높은 등급의 가장 새것이다.
assert.equal(game.newestTop(game.staffPools(roster)).id, 'S2');
assert.equal(game.newestTop(game.staffPools([])), undefined);
assert.equal(game.newestTop(game.COSTUME_POOLS), game.COSTUME_POOLS.at(-1).items.at(-1));
console.log('직원 뽑기 확인 끝');
