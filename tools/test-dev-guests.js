// Run with node tools/test-dev-guests.js.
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
const bami = game.GUESTS.find(g => g.id === 'bami');
assert.equal(dodoring.number, 1);
assert.equal(bami.number, 2);
assert.equal(dodoring.village, '네이처 마을');
assert.equal(bami.village, '네이처 마을');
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
assert.deepEqual(opening.guestLevels, { dodoring: 1, bami: 1 });
assert.deepEqual(opening.affinity, { dodoring: 1, bami: 1 });
assert.deepEqual(opening.evolution, { dodoring: 1, bami: 1 });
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
const oldSave = { ...single, guests: [legacy, stay] };
delete oldSave.guestLevels;
delete oldSave.affinity;
delete oldSave.evolution;
const saved = game.load(JSON.stringify(oldSave));
assert.deepEqual(saved.guests, [stay]);
assert.deepEqual(saved.guestLevels, { dodoring: 1, bami: 1 });
assert.deepEqual(saved.affinity, { dodoring: 1, bami: 1 });
assert.deepEqual(saved.evolution, { dodoring: 1, bami: 1 });
saved.nextGuest = saved.t + stay.left + 1000;
game.advance(stay.left, true);
assert.equal(saved.guests.length, 0);
assert.equal(saved.stats.guests, 1);
assert.equal(saved.gold, 0);
assert.equal(saved.food, 20);
saved.nextGuest = saved.t;
roll = 0;
game.advance(1000, false);
assert.equal(saved.guests[0].characterId, dodoring.id);
assert.equal(saved.guests[0].total - saved.guests[0].left, 0);
assert.equal(saved.affinity.dodoring, 1);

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

// Both real guests can visit from level 1. A failed admission cannot unlock a card.
for (const [value, expected] of [[0, dodoring], [0.4999, dodoring], [0.5, bami], [0.9999, bami]]) {
  roll = value;
  const one = finishedOpening();
  assert.equal(game.spawnGuest(), true);
  assert.equal(one.guests[0].characterId, expected.id);
  assert.equal(game.checkIn(bami), false);
  assert.equal(one.discovered.includes(bami.id), expected === bami);
}

// At level 2 a vacancy beside Dodoring is available to Bami. Reload and revisit keep one guide entry.
const pair = finishedOpening(2);
game.checkIn(dodoring);
assert.equal(game.spawnGuest(), true);
assert.deepEqual(pair.guests.map(g => g.characterId), ['dodoring', 'bami']);
const beforeFull = draws;
assert.equal(game.spawnGuest(), false);
assert.equal(draws, beforeFull);
pair.nextGuest = Number.MAX_SAFE_INTEGER;
game.advance(minute, false);
pair.affinity.bami = 5;
const beforeStars = game.load(JSON.stringify({ ...pair, evolution: undefined }));
assert.equal(beforeStars.affinity.bami, 5);
assert.deepEqual(beforeStars.evolution, { dodoring: 1, bami: 1 });
pair.evolution.dodoring = 3;
pair.evolution.bami = 2;
pair.guestLevels.bami = 12;
const restored = game.load(JSON.stringify(pair));
assert.deepEqual(restored.discovered, ['dodoring', 'bami']);
assert.deepEqual(restored.guestLevels, { dodoring: 1, bami: 12 });
assert.deepEqual(restored.affinity, { dodoring: 1, bami: 5 });
assert.deepEqual(restored.evolution, { dodoring: 3, bami: 2 });
assert.deepEqual(restored.guests, pair.guests);
assert.equal(restored.guests[1].total - restored.guests[1].left, minute);
game.advance(4 * minute, true);
assert.equal(restored.guests.length, 0);
assert.equal(game.checkIn(bami), true);
assert.equal(restored.seen[bami.name], 2);
assert.deepEqual(restored.guestLevels, { dodoring: 1, bami: 12 });
assert.deepEqual(restored.discovered, ['dodoring', 'bami']);
assert.equal(restored.affinity.bami, 5);
assert.equal(restored.evolution.bami, 2);

const outsideRange = game.load(JSON.stringify({
  ...pair, guestLevels: { dodoring: 0, bami: 12.5 },
  affinity: { dodoring: -1, bami: 8 }, evolution: { dodoring: 7, bami: 0 }
}));
assert.deepEqual(outsideRange.guestLevels, { dodoring: 1, bami: 12 });
assert.deepEqual(outsideRange.affinity, { dodoring: 1, bami: 5 });
assert.deepEqual(outsideRange.evolution, { dodoring: 3, bami: 1 });

const other = { id: 'test-guest', name: '테스트 손님',
  lodging: { ...dodoring.lodging, level: 2, weight: 3, requiresMeeting: false } };
game.GUESTS.push(other, { ...other, id: 'disabled', lodging: { ...other.lodging, weight: 0 } });
const expandedRoster = game.load(JSON.stringify(pair));
assert.equal(expandedRoster.guestLevels[other.id], 1);
assert.equal(expandedRoster.guestLevels.bami, 12);
const common = game.activitiesFor(other.id);
assert.deepEqual(game.activitiesFor(bami.id).filter(line => !common.includes(line)), [
  '렌치 닦는 중', '나사 조이는 중', '부품 정리 중'
]);
const dodoringActivities = game.activitiesFor(dodoring.id);
assert.deepEqual(dodoringActivities.filter(line => !common.includes(line)), [
  '기사 제목 고민 중', '수첩에 소문 적는 중', '귀에 꽂은 연필 찾는 중', '명함 모서리 펴는 중', '인터뷰 질문 고르는 중'
]);
roll = 0.99;
const locked = finishedOpening();
locked.discovered = [];
assert.equal(game.checkIn(dodoring), false);
assert.equal(game.checkIn(other), false);
locked.discovered.push(dodoring.id);
assert.equal(game.checkIn(dodoring), true);
assert.equal(locked.guests[0].characterId, dodoring.id);
assert.equal(locked.guests[0].seed, dodoringActivities.length - 1);

// Weights 1 and 3 split the draw at 0.25. An occupied character is excluded.
for (const [value, expected] of [[0, dodoring], [0.2499, dodoring], [0.25, other], [0.9999, other]]) {
  roll = value;
  const two = finishedOpening(3);
  game.checkIn(bami);
  assert.equal(game.spawnGuest(), true);
  assert.equal(two.guests[1].characterId, expected.id);
  assert.equal(game.spawnGuest(), true);
  assert.deepEqual(new Set(two.guests.map(g => g.characterId)), new Set([bami.id, dodoring.id, other.id]));
  assert.equal(game.spawnGuest(), false);
}
console.log('개발판 손님 방문 검사 통과');
