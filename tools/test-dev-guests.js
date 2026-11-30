// Run with node tools/test-dev-guests.js. Extra guests exist only in this test.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const html = fs.readFileSync(path.join(__dirname, '../dev/index.html'), 'utf8');
const logic = html.match(/\/\/ ===== LOGIC START =====([\s\S]*?)\/\/ ===== LOGIC END =====/)[1];
const math = Object.create(Math);
let roll = 0.5;
let draws = 0;
math.random = () => { draws++; return roll; };
const game = new Function('Math', logic + `
  return { GUESTS, checkIn, spawnGuest, advance, formatStayTime, activitiesFor,
    start() { state = newState(); return state; },
    load(raw) { state = parseSave(raw); return state; }
  };`)(math);
const dodoring = game.GUESTS.find(g => g.id === 'dodoring');
const minute = 60000, hour = 60 * minute;

for (const [ms, expected] of [[0, '0초'], [1000, '1초'], [59999, '59초'], [minute, '1분'],
  [2 * minute - 1, '1분'], [2 * minute, '2분'], [hour, '60분'], [12 * hour - 1, '719분']]) {
  assert.equal(game.formatStayTime(ms), expected);
}

function finishedOpening(level = 1) {
  const state = game.start();
  state.inn = level;
  state.discovered.push(dodoring.id);
  state.openingCue = '';
  return state;
}

const opening = game.start();
game.advance(60000, true);
assert.equal(opening.guests.length, 0);
opening.discovered.push(dodoring.id);
opening.openingCue = 'card';
assert.equal(game.checkIn(dodoring), false);
assert.equal(game.spawnGuest(), false);
assert.equal(draws, 0);

// A full inn makes no draw, even when the next arrival is due.
const single = finishedOpening();
assert.equal(game.checkIn(dodoring), true);
const before = draws;
single.nextGuest = 0;
game.advance(5000, false);
assert.equal(game.spawnGuest(), false);
assert.equal(draws, before);
assert.equal(single.guests.length, 1);
const stay = single.guests[0];
assert.equal(stay.total, 5 * minute);
assert.equal(stay.total - stay.left, 5000);
assert.equal(single.seen[dodoring.name], 1);

// An old 18-second visit keeps its five elapsed seconds when the minimum duration changes.
const legacy = { ...stay, total: 18000, left: 13000 };
delete legacy.characterId;
const saved = game.load(JSON.stringify({ ...single, guests: [legacy, stay] }));
assert.deepEqual(saved.guests, [stay]);
saved.nextGuest = saved.t + stay.left + 1000;
game.advance(stay.left, true);
assert.equal(saved.guests.length, 0);
assert.equal(saved.stats.guests, 1);
assert.equal(saved.gold, 0);
assert.equal(saved.food, 20);
saved.nextGuest = saved.t;
game.advance(1000, false);
assert.equal(saved.guests[0].characterId, dodoring.id);
assert.equal(saved.guests[0].total - saved.guests[0].left, 0);

// A long stay tracks the entire absence, even beyond the six-hour game simulation limit.
const long = finishedOpening();
long.nextGuest = Number.MAX_SAFE_INTEGER;
game.checkIn({ ...dodoring, lodging: { ...dodoring.lodging, stayMs: 13 * hour } });
assert.equal(long.guests[0].total, 12 * hour);
game.advance(8 * hour, true);
assert.equal(long.t, 6 * hour);
assert.equal(long.guests[0].left, 4 * hour);
game.advance(4 * hour - 1, true);
assert.equal(long.guests.length, 1);
game.advance(1, true);
assert.equal(long.guests.length, 0);
assert.equal(long.stats.guests, 1);

const other = { id: 'test-guest', name: '테스트 손님',
  lodging: { ...dodoring.lodging, level: 2, weight: 3, requiresMeeting: false } };
game.GUESTS.push(other, { ...other, id: 'disabled', lodging: { ...other.lodging, weight: 0 } });
const common = game.activitiesFor(other.id);
const dodoringActivities = game.activitiesFor(dodoring.id);
assert.deepEqual(dodoringActivities.filter(line => !common.includes(line)), [
  '기사 제목 고민 중', '수첩에 소문 적는 중', '귀에 꽂은 연필 찾는 중', '명함 모서리 펴는 중', '인터뷰 질문 고르는 중'
]);
roll = 0.99;
const locked = finishedOpening();
locked.discovered = [];
assert.equal(game.spawnGuest(), false);
locked.discovered.push(dodoring.id);
assert.equal(game.spawnGuest(), true);
assert.equal(locked.guests[0].characterId, dodoring.id);
assert.equal(locked.guests[0].seed, dodoringActivities.length - 1);

// Weights 1 and 3 split the draw at 0.25. An occupied character is excluded.
for (const [value, expected] of [[0, dodoring], [0.2499, dodoring], [0.25, other], [0.9999, other]]) {
  roll = value;
  const two = finishedOpening(2);
  assert.equal(game.spawnGuest(), true);
  assert.equal(two.guests[0].characterId, expected.id);
  assert.equal(game.spawnGuest(), true);
  assert.deepEqual(new Set(two.guests.map(g => g.characterId)), new Set([dodoring.id, other.id]));
  assert.equal(game.spawnGuest(), false);
}
console.log('개발판 손님 방문 검사 통과');
