// Run with node tools/test-dev-guests.js.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const html = fs.readFileSync(path.join(__dirname, '../dev/index.html'), 'utf8');
const logic = html.match(/\/\/ ===== LOGIC START =====([\s\S]*?)\/\/ ===== LOGIC END =====/)[1];
const math = Object.create(Math);
let roll = 0.5;
let draws = 0;
let queuedRolls = [];
math.random = () => { draws++; return queuedRolls.length ? queuedRolls.shift() : roll; };
const game = new Function('Math', logic + `
  return { GUESTS, GUEST_ADVENTURES, GUEST_ADVENTURE_RULES, GUEST_VISIT_RANK_WEIGHTS, GUEST_PREFERENCES, GUEST_LEVEL_XP, INN_SERVICES, LODGING_SERVICE, formatTripReport,
    checkIn, spawnGuest, completeGuestIntroduction, startGuestTrip, occupiedRooms, advance, formatStayTime, formatTripTime, activitiesFor,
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
  state.openingCue = '';
  return state;
}
function firstRoom(guest) { game.completeGuestIntroduction(guest, game.LODGING_SERVICE); }
// Selection tests start at the end of a trip. The travel tests below run the full journey.
function prepareReturn(state, guest, leftMs = 0) {
  if (!state.discovered.includes(guest.id)) state.discovered.push(guest.id);
  if (!state.guestWorld.introduced.includes(guest.id)) state.guestWorld.introduced.push(guest.id);
  state.guestJournals[guest.id].trip = { id: 'test-return', name: '검사용 여정', durationMs: minute, leftMs, xp: 0, items: {} };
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
firstRoom(dodoring);
firstRoom(dodoring);
assert.deepEqual(single.guestWorld.introduced, ['dodoring']);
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
oldSave.guestWorld = { ...single.guestWorld };
delete oldSave.guestWorld.introduced;
delete oldSave.guestLevels;
delete oldSave.affinity;
delete oldSave.evolution;
const saved = game.load(JSON.stringify(oldSave));
assert.deepEqual(saved.guestWorld.introduced, ['dodoring']);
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
assert.equal(saved.guests.length, 0); // No approved adventure to finish yet.
assert.equal(saved.affinity.dodoring, 1);

// A long stay tracks the entire absence, even beyond the six-hour game simulation limit.
const long = finishedOpening();
long.nextGuest = Number.MAX_SAFE_INTEGER;
firstRoom({ ...dodoring, lodging: { ...dodoring.lodging, stayMs: 13 * hour } });
assert.equal(long.guests[0].total, 12 * hour);
game.advance(8 * hour, true);
assert.equal(long.t, 6 * hour);
assert.equal(long.guests[0].left, 4 * hour);
game.advance(4 * hour - 1, true);
assert.equal(long.guests.length, 1);
game.advance(1, true);
assert.equal(long.guests.length, 0);
assert.equal(long.stats.guests, 1);

// Both F guests have the same weight once their individual events and journeys are complete.
for (const [value, expected] of [[0, dodoring], [0.4999, dodoring], [0.5, bami], [0.9999, bami]]) {
  roll = value;
  const one = finishedOpening();
  prepareReturn(one, dodoring);
  prepareReturn(one, bami);
  assert.equal(game.spawnGuest(), true);
  assert.equal(one.guests[0].characterId, expected.id);
  assert.equal(game.checkIn(bami), false);
  assert.equal(one.guestJournals[expected.id].trip, null);
}

// At level 2 a vacancy beside Dodoring is available to Bami. Reload and revisit keep one guide entry.
const pair = finishedOpening(2);
firstRoom(dodoring);
prepareReturn(pair, bami);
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
assert.equal(game.checkIn(bami), false);
prepareReturn(restored, bami);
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

const other = { id: 'test-guest', name: '테스트 손님', adventureRank: 'F',
  lodging: { ...dodoring.lodging, level: 2, weight: 3 } };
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
prepareReturn(locked, dodoring);
locked.discovered.length = 0;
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
  firstRoom(bami);
  prepareReturn(two, dodoring);
  prepareReturn(two, other);
  assert.equal(game.spawnGuest(), true);
  assert.equal(two.guests[1].characterId, expected.id);
  assert.equal(game.spawnGuest(), true);
  assert.deepEqual(new Set(two.guests.map(g => g.characterId)), new Set([bami.id, dodoring.id, other.id]));
  assert.equal(game.spawnGuest(), false);
}

// An extra F guest must not change a rank's probability. An empty rank takes no weight.
other.adventureRank = 'test-rank';
game.GUEST_VISIT_RANK_WEIGHTS[other.adventureRank] = 3;
for (const [rankRoll, guestRoll, expected] of [[.249999, 0, dodoring], [.249999, .5, bami], [.25, 0, other]]) {
  const state = finishedOpening(2);
  for (const guest of [dodoring, bami, other]) prepareReturn(state, guest);
  queuedRolls = [rankRoll, guestRoll];
  assert.equal(game.spawnGuest(), true);
  assert.equal(state.guests[0].characterId, expected.id);
}
const onlyF = finishedOpening(2);
prepareReturn(onlyF, dodoring);
prepareReturn(onlyF, other, 1);
roll = .999;
assert.equal(game.spawnGuest(), true);
assert.equal(onlyF.guests[0].characterId, dodoring.id);
delete game.GUEST_VISIT_RANK_WEIGHTS[other.adventureRank];
console.log('개발판 손님 방문 검사 통과');

// The following catalogues and preferences exist only in this test process.
game.GUESTS.splice(game.GUESTS.indexOf(other));
for (const guest of [dodoring, bami]) {
  assert.equal(guest.adventureRank, 'F');
  guest.likes = [];
  guest.dislikes = [];
}
game.GUEST_ADVENTURES.length = 0;
game.INN_SERVICES.length = 0;
game.GUEST_LEVEL_XP.length = 0;
function quietInn(level = 1) {
  const state = finishedOpening(level);
  state.nextGuest = Number.MAX_SAFE_INTEGER;
  return state;
}
const emptyCatalog = quietInn();
firstRoom(dodoring);
game.advance(5 * minute, false);
assert.equal(game.checkIn(dodoring), false);
assert.equal(game.spawnGuest(), false);
assert.deepEqual(emptyCatalog.guestJournals.dodoring, { xp: 0, items: {}, known: [], recent: [], trip: null });
for (const [ms, text] of [[15000, '1분 미만'], [42 * minute, '42분'], [hour, '1시간'], [2 * hour + 15 * minute, '2시간 15분']]) {
  assert.equal(game.formatTripTime(ms), text);
}

// Rank selects rarity first. At completion, each grade supplies its own number of independent item draws.
const tiers = [
  ['일반', 55, 15, 150, {}, { 일반: 2 }],
  ['희귀', 25, 30, 200, {}, { 일반: 3 }],
  ['레어', 12, 50, 250, { 일반: 1 }, { 일반: 3 }],
  ['고급', 5, 60, 300, { 일반: 1 }, { 일반: 4 }],
  ['영웅', 2, 90, 400, { 일반: 2 }, { 일반: 4 }],
  ['전설', 0.75, 180, 500, { 일반: 2 }, { 일반: 5, 희귀: 1 }],
  ['유니크', 0.2, 300, 700, { 일반: 3, 희귀: 1 }, { 일반: 5, 희귀: 2 }],
  ['레전드', 0.05, 480, 1000, { 일반: 4, 희귀: 1 }, { 일반: 6, 희귀: 3, 레어: 1 }]
];
const samples = {
  일반: { id: 'common-sample', name: '일반 시험품' },
  희귀: { id: 'rare-sample', name: '희귀 시험품' },
  레어: { id: 'extra-sample', name: '레어 시험품' }
};
const sampleLoot = Object.fromEntries(Object.entries(samples).map(([grade, item]) => [grade, [item]]));
function expectedItems(counts) {
  return Object.fromEntries(Object.entries(counts).map(([grade, n]) => [samples[grade].id, n]));
}
for (const [rarity] of tiers) {
  game.GUEST_ADVENTURES.push({ id: 'a-' + rarity, name: '검사용 모험 ' + rarity, rank: 'F',
    regionId: 'a', placeId: 'a-' + rarity, rarity, loot: sampleLoot });
}
const firstPlace = game.GUEST_ADVENTURES[0];
firstPlace.placeWeight = 2;
const allTiers = { id: 'b-all', name: '검사용 공통 모험', rank: 'F', regionId: 'b', placeId: 'b1', loot: sampleLoot };
game.GUEST_ADVENTURES.push(
  { ...firstPlace, id: 'another-mission' }, { ...firstPlace, id: 'another-place', placeId: 'a2', placeWeight: 1 },
  ...tiers.map(([rarity]) => ({ ...allTiers, rarity })),
  { ...firstPlace, regionId: 'locked', placeId: 'locked1', requires: ['place:locked'] },
  { ...allTiers, regionId: 'other', rank: 'other', rarity: '일반' },
  { ...allTiers, placeId: 'disabled', rarity: '일반', placeWeight: 0 }, { ...allTiers, placeId: 'unassigned' }
);
function depart(guest, rolls, state = quietInn()) {
  firstRoom(guest);
  assert.equal(state.guests[0].characterId, guest.id);
  queuedRolls = rolls.slice();
  const before = draws;
  game.advance(5 * minute, false);
  assert.equal(draws - before, rolls.length, '퇴실할 때는 모험만 추첨한다');
  return state.guestJournals[guest.id].trip;
}
let lower = 0;
for (const [rarity, chance, minutes, xp, minItems, maxItems] of tiers) {
  const upper = lower + chance;
  for (const [guest, gradeRoll, placeRoll, qtyRoll, counts, placeId] of [
    [dodoring, lower / 100, 0, 0, minItems, 'a-' + rarity],
    [bami, (upper - .000001) / 100, .999999, .999999, maxItems, 'b1']
  ]) {
    const state = quietInn();
    const trip = depart(guest, [gradeRoll, placeRoll, 0], state);
    assert.deepEqual([trip.placeId, trip.rarity, trip.durationMs, trip.xp, trip.items],
      [placeId, rarity, minutes * minute, undefined, undefined]);
    const before = draws;
    queuedRolls = Object.keys(maxItems).map(() => qtyRoll);
    game.advance(trip.durationMs, true);
    assert.equal(draws - before, Object.keys(maxItems).length + Object.values(counts).reduce((a, b) => a + b, 0));
    assert.deepEqual([trip.xp, trip.items, state.guestJournals[guest.id].xp], [xp, expectedItems(counts), xp]);
  }
  lower = upper;
}
assert.equal(lower, 100);
// The two missions at one place share that place's weight. The three common places have weights 2:1:1.
assert.equal(depart(dodoring, [0, .499999, .499999]).id, firstPlace.id);
assert.equal(depart(dodoring, [0, .499999, .5]).id, 'another-mission');
assert.equal(depart(dodoring, [0, .5, 0]).id, 'another-place');
assert.equal(depart(dodoring, [0, .75, 0]).id, allTiers.id);
const unlocked = quietInn();
unlocked.guestWorld.unlocks.push('place:locked');
assert.equal(depart(bami, [0, .999999, 0], unlocked).placeId, 'locked1');

// Each slot chooses from this adventure and item grade. Gold and ordinary items may both repeat.
firstPlace.placeName = '모험지이름';
firstPlace.loot = { 일반: [{ id: 'item-a', name: '아이템a', weight: 1 }, { id: 'gold', amount: 70, weight: 3 },
  { id: 'unused', weight: 0 }, { id: 'gold' }], 희귀: [{ id: 'wrong-grade', name: '희귀 시험품' }] };
for (const [slotRoll, drops, expected, expectedLine] of [
  [.999, [.249999, .249999], { 'item-a': 2 }, '아이템a 2개를 획득했다.'],
  [.999, [.25, .999], { gold: 140 }, '골드 140원을 획득했다.'],
  [.999, [.25, .249999], { gold: 70, 'item-a': 1 }, '아이템a, 골드 70원을 획득했다.'],
  [.5, [.249999], { 'item-a': 1 }, '아이템a 1개를 획득했다.'],
  [0, [], {}, '경험치 150점을 획득했다.']
]) {
  const state = quietInn();
  const trip = depart(dodoring, [0, 0, 0], state);
  queuedRolls = [slotRoll, ...drops];
  game.advance(trip.durationMs, false);
  assert.deepEqual(queuedRolls, []);
  assert.deepEqual(trip.items, expected);
  assert.deepEqual(state.guestJournals.dodoring.recent, []);
  assert.equal(state.gold, 0);
  assert.equal(game.checkIn(dodoring), true);
  const record = game.load(JSON.stringify(state)).guestJournals.dodoring.recent[0];
  assert.deepEqual(record.items, expected);
  const iconIds = [];
  const report = game.formatTripReport(record, (label, id) => {
    if (id) iconIds.push(id);
    return label;
  });
  const expectedIcons = Object.keys(expected).filter(id => id !== 'gold');
  if (expected.gold) expectedIcons.push('gold');
  assert.deepEqual(iconIds, expectedIcons);
  assert.equal(report, '모험지이름(일반) - ' + expectedLine);
}

// No eligible destination for the rolled rarity. An empty item pool also cannot produce a made-up item.
const incomplete = { ...firstPlace, loot: {} };
const originalRoutes = game.GUEST_ADVENTURES.splice(0, game.GUEST_ADVENTURES.length, incomplete);
let awaitingPlace = quietInn();
assert.equal(depart(bami, [.55], awaitingPlace), null);
awaitingPlace = game.load(JSON.stringify(awaitingPlace));
assert.equal(awaitingPlace.guestJournals.bami.departureRarity, '희귀');
const beforeRetry = draws;
game.startGuestTrip(bami);
assert.equal(draws, beforeRetry);
assert.equal(game.spawnGuest(), false);
game.GUEST_ADVENTURES.push({ ...incomplete, rarity: '희귀' });
game.startGuestTrip(bami);
assert.equal(awaitingPlace.guestJournals.bami.trip.rarity, '희귀');
assert.equal(awaitingPlace.guestJournals.bami.departureRarity, undefined);
assert.equal(draws - beforeRetry, 2); // The destination and mission were selected; the rarity was retained.
game.GUEST_ADVENTURES.pop();
const withoutLoot = quietInn();
const noLoot = depart(bami, [0, 0, 0], withoutLoot);
queuedRolls = [.99];
game.advance(noLoot.durationMs, true);
assert.deepEqual([noLoot.xp, noLoot.items], [150, {}]);
game.GUEST_ADVENTURES.splice(0, 1, ...originalRoutes);

// Already-departed guests keep their destination and candidate list when a catalogue entry is edited.
const beforeEdit = quietInn();
const inFlight = depart(bami, [0, 0, 0], beforeEdit);
const savedLoot = firstPlace.loot;
firstPlace.loot = {};
const afterEdit = game.load(JSON.stringify(beforeEdit));
queuedRolls = [.999, .999, .999];
game.advance(inFlight.durationMs, false);
assert.deepEqual(afterEdit.guestJournals.bami.items, { gold: 140 });
firstPlace.loot = savedLoot;

// The eight-hour trip spans the offline cap and multiple reloads. Completing and returning are separate.
let travel = quietInn();
const legend = depart(dodoring, [.9995, .99999, 0], travel);
travel = game.load(JSON.stringify(travel));
assert.deepEqual(travel.guestJournals.dodoring.trip, legend);
const beforeCompletion = draws;
game.advance(8 * hour - 1, true);
travel = game.load(JSON.stringify(travel));
assert.equal(draws, beforeCompletion);
assert.equal(travel.guestJournals.dodoring.trip.leftMs, 1);
assert.equal(travel.guestJournals.dodoring.xp, 0);
assert.deepEqual(travel.guestJournals.dodoring.items, {});
assert.equal(game.checkIn(dodoring), false);
queuedRolls = [.99999, .5, 0];
game.advance(1, true);
const afterCompletion = draws;
travel = game.load(JSON.stringify(travel));
game.advance(minute, false);
assert.equal(draws, afterCompletion);
assert.equal(travel.guestJournals.dodoring.xp, 1000);
const legendItems = expectedItems({ 일반: 6, 희귀: 2 });
assert.deepEqual(travel.guestJournals.dodoring.items, legendItems);
assert.deepEqual(travel.guestJournals.dodoring.recent, []);
assert.equal(travel.guestJournals.bami.xp, 0);
assert.deepEqual(travel.guestWorld.items, {});
assert.equal(travel.gold, 0);
assert.equal(game.checkIn(dodoring), true);
assert.deepEqual(game.load(JSON.stringify(travel)).guestJournals.dodoring.recent,
  [{ name: allTiers.name, durationMs: 8 * hour, regionId: 'b', placeId: 'b1', rarity: '레전드', xp: 1000,
    items: legendItems, itemNames: { 'common-sample': '일반 시험품', 'rare-sample': '희귀 시험품' } }]);

// A trip from an older save keeps the duration and rewards set when it started.
for (const metadata of [{}, { placeId: 'b1', rarity: '레전드' }]) {
  const old = quietInn();
  prepareReturn(old, dodoring);
  const oldTrip = { id: allTiers.id, name: allTiers.name, durationMs: minute, leftMs: minute, xp: 8, items: { gold: 9 }, ...metadata };
  old.guestJournals.dodoring.trip = oldTrip;
  const priorRecord = { name: '이전 모험', durationMs: minute, ...metadata };
  old.guestJournals.dodoring.recent = [priorRecord];
  const loaded = game.load(JSON.stringify(old));
  assert.deepEqual(loaded.guestJournals.dodoring.trip, oldTrip);
  assert.deepEqual(loaded.guestJournals.dodoring.recent, [priorRecord]);
  assert.equal(game.formatTripReport(priorRecord), '이전 모험' + (metadata.rarity ? '(레전드)' : ''));
  game.advance(minute, false);
  assert.equal(loaded.guestJournals.dodoring.xp, 8);
  assert.deepEqual(loaded.guestJournals.dodoring.items, { gold: 9 });
}
game.GUEST_ADVENTURES.push({ id: 'f-event', name: '검사용 이벤트', rank: 'F', durationMs: minute, xp: 7,
  items: { token: 1 }, event: s => s.guestWorld.unlocks.includes('event:test') });
const withEvent = quietInn();
withEvent.guestWorld.unlocks.push('event:test');
const special = depart(bami, [0], withEvent);
assert.deepEqual([special.id, special.durationMs, special.xp, special.items], ['f-event', minute, 7, { token: 1 }]);
game.GUEST_ADVENTURES.length = 0;

// A separate rank exercises custom quest rewards, return gifts and invitations.
const fixtureRank = 'test-rank';
const customRule = { chance: 100, minutes: 135, xp: 10, itemRanges: { 일반: [1, 1], 희귀: [2, 2] } };
game.GUEST_ADVENTURE_RULES[fixtureRank] = { 일반: customRule };
game.GUEST_VISIT_RANK_WEIGHTS[fixtureRank] = 1;
for (const guest of [dodoring, bami]) guest.adventureRank = fixtureRank;
const invitee = { id: 'test-companion', name: '검사용 동료', adventureRank: fixtureRank,
  lodging: { ...bami.lodging, byInvitation: true } };
game.GUESTS.push(invitee);
game.GUEST_LEVEL_XP.push(10, 30);
dodoring.evolutionAt = [{ level: 2, hearts: 2 }, { level: 3, hearts: 4 }];
const outing = {
  id: 'test-trip', name: '검사용 모험', rank: fixtureRank, placeId: 'test-place', rarity: '일반', durationMs: 2 * hour + 15 * minute,
  xp: 10, items: { gold: 8, souvenir: 2 },
  loot: { 일반: [{ id: 'gold', amount: 8 }], 희귀: [{ id: 'souvenir', name: '기념품' }] },
  gifts: [{ item: 'gold', amount: 3, chanceByHeart: [0, 1] }, { item: 'souvenir', amount: 1, chanceByHeart: [0, 1] }],
  onReturn: ['country', 'place', 'guest'].map(kind => ({
    kind, id: kind === 'guest' ? invitee.id : 'test', name: '검사용 소식',
    when: (s, guest) => guest.id === dodoring.id && s.affinity[guest.id] >= 2
  }))
};
const lockedTrip = { ...outing, id: 'test-locked', requires: ['place:test'] };
const eventTrip = { ...outing, id: 'test-event', rank: 'test-other', event: s => s.guestWorld.unlocks.includes('country:test') };
game.GUEST_ADVENTURES.push(lockedTrip, { ...outing, id: 'wrong-rank', rank: 'test-other' }, eventTrip, outing);
let journey = quietInn();
assert.equal(game.checkIn(invitee), false);
firstRoom(dodoring);
game.advance(5 * minute, false);
assert.equal(journey.guestJournals.dodoring.trip.id, outing.id);
assert.equal(game.checkIn(dodoring), false);
game.advance(outing.durationMs - 1, true);
journey = game.load(JSON.stringify(journey));
assert.equal(journey.guestJournals.dodoring.xp, 0);
assert.equal(journey.guestJournals.dodoring.trip.leftMs, 1);
firstRoom({ ...bami, lodging: { ...bami.lodging, stayMs: 20 * minute } });
game.advance(1, false);
assert.equal(journey.guestLevels.dodoring, 2);
assert.equal(journey.evolution.dodoring, 1);
assert.deepEqual(journey.guestJournals.dodoring.items, outing.items);
assert.deepEqual(journey.guestJournals.dodoring.recent, []);
assert.equal(game.checkIn(dodoring), false);
assert.equal(journey.gold, 0);
game.advance(20 * minute, false);
const beforeReturn = JSON.stringify(journey);
assert.equal(game.checkIn(dodoring), true); // The low-affinity return brings no presents or unlocks.
assert.equal(journey.gold, 0);
assert.deepEqual(journey.guestWorld.unlocks, []);

journey = game.load(beforeReturn);
journey.affinity.dodoring = 2;
roll = 0.5;
assert.equal(game.spawnGuest(), true);
assert.equal(journey.evolution.dodoring, 2);
assert.deepEqual(journey.guestJournals.dodoring.recent, [{ name: outing.name, durationMs: outing.durationMs, placeId: outing.placeId, rarity: outing.rarity,
  xp: 10, items: { gold: 8, souvenir: 2 }, itemNames: { souvenir: '기념품' } }]);
assert.deepEqual(journey.guestJournals.dodoring.items, { gold: 5, souvenir: 1 });
assert.equal(journey.gold, 3);
assert.deepEqual(journey.guestWorld.items, { souvenir: 1 });
assert.deepEqual(journey.guestWorld.unlocks, ['country:test', 'place:test', 'guest:test-companion']);
assert.deepEqual(journey.guests.map(g => g.characterId), ['dodoring']);
assert.deepEqual(journey.guestWorld.invitations, [invitee.id]);
journey = game.load(JSON.stringify(journey));
assert.equal(game.checkIn(dodoring), false);
assert.equal(journey.gold, 3);
game.advance(5 * minute, false);
assert.equal(journey.guestJournals.dodoring.trip.id, eventTrip.id);
assert.equal(game.spawnGuest(), false);
assert.equal(journey.discovered.includes(invitee.id), false);
game.startGuestTrip(invitee);
assert.equal(journey.guestJournals[invitee.id].trip, null);
firstRoom(invitee); // The companion's own event has now finished.
assert.deepEqual(journey.guests.map(g => g.characterId), [invitee.id]);
assert.deepEqual(journey.guestWorld.invitations, []);
journey = game.load(beforeReturn);
journey.inn = 2;
journey.affinity.dodoring = 2;
assert.equal(game.spawnGuest(), true);
assert.deepEqual(journey.guests.map(g => g.characterId), [dodoring.id]);
assert.deepEqual(journey.guestWorld.invitations, [invitee.id]);

// Four genuine round trips, including an absence longer than the inn's offline simulation cap.
customRule.minutes = 480;
const frequent = quietInn();
for (let i = 1; i <= 4; i++) {
  const route = { ...outing, id: 'loop-' + i, name: '검사용 기록 ' + i, durationMs: 8 * hour };
  game.GUEST_ADVENTURES.splice(0, game.GUEST_ADVENTURES.length, route);
  if (i === 1) firstRoom(dodoring);
  game.advance(9 * hour, true);
  assert.equal(game.checkIn(dodoring), true);
}
assert.deepEqual(frequent.guestJournals.dodoring.recent.map(r => r.name), ['검사용 기록 4', '검사용 기록 3', '검사용 기록 2']);
assert.ok(frequent.guestJournals.dodoring.recent.every(r => r.durationMs === 8 * hour));
assert.equal(frequent.guestJournals.dodoring.xp, 40);
assert.equal(frequent.guestLevels.dodoring, 3);
assert.equal(frequent.evolution.dodoring, 1);
frequent.affinity.dodoring = 4;
game.advance(1000, false);
assert.equal(frequent.evolution.dodoring, 3);
assert.deepEqual(frequent.guestJournals.bami.recent, []);
const previousItems = { ...frequent.guestJournals.dodoring.items };
customRule.minutes = 1;
customRule.itemRanges = {};
game.GUEST_ADVENTURES.splice(0, 1, { ...outing, items: {}, durationMs: minute, onReturn: [],
  gifts: outing.gifts.map(gift => ({ ...gift, chanceByHeart: [1, 1, 1, 1, 1] })) });
game.advance(6 * minute, false);
game.checkIn(dodoring);
assert.equal(frequent.stats.adv, 5);
assert.equal(frequent.gold, 3);
assert.equal(frequent.guestJournals.dodoring.items.gold, previousItems.gold - 3);
assert.equal(frequent.guestJournals.dodoring.items.souvenir, previousItems.souvenir);
assert.deepEqual(frequent.guestWorld.items, {});
game.GUEST_ADVENTURES.length = 0;
delete game.GUEST_ADVENTURE_RULES[fixtureRank];
delete game.GUEST_VISIT_RANK_WEIGHTS[fixtureRank];
for (const guest of [dodoring, bami]) guest.adventureRank = 'F';

// A card, an invitation and visits from an old save cannot stand in for the guest's debut.
const testEvent = { id: 'gate-trip', name: '검사용 여정', durationMs: minute, xp: 3, items: {}, event: () => true };
game.GUEST_ADVENTURES.push(testEvent);
for (const [eventDone, registered] of [[false, false], [false, true], [true, false]]) {
  const blocked = quietInn();
  prepareReturn(blocked, bami);
  if (!eventDone) blocked.guestWorld.introduced = [];
  if (!registered) blocked.discovered = [];
  blocked.guestWorld.introduced.push(dodoring.id);
  blocked.discovered.push(dodoring.id);
  blocked.seen[bami.name] = 4;
  blocked.guestWorld.unlocks.push('guest:bami');
  blocked.guestWorld.invitations.push(bami.id);
  const loaded = game.load(JSON.stringify(blocked));
  assert.equal(loaded.openingCue, '');
  const before = draws;
  assert.equal(game.spawnGuest(), false);
  assert.equal(game.checkIn(bami), false);
  loaded.guestJournals.bami.trip.leftMs = 1;
  game.advance(1, true);
  assert.equal(loaded.guestJournals.bami.trip.leftMs, 1);
  loaded.guestJournals.bami.trip = null;
  game.startGuestTrip(bami);
  assert.equal(loaded.guestJournals.bami.trip, null);
  assert.equal(draws, before);
}
const legacyRoster = quietInn();
legacyRoster.discovered.push(dodoring.id, bami.id);
legacyRoster.seen = { 도도링: 2, 바미: 7 };
delete legacyRoster.guestWorld.introduced;
for (const [openingCue, introduced] of [['card', []], ['offer-news', []], ['', [dodoring.id]]]) {
  const loaded = game.load(JSON.stringify({ ...legacyRoster, openingCue }));
  assert.deepEqual(loaded.guestWorld.introduced, introduced);
  assert.equal(loaded.seen[bami.name], 7);
  assert.ok(loaded.discovered.includes(bami.id));
}
const partialOpening = game.load(JSON.stringify({ ...legacyRoster, guestWorld: { introduced: [] } }));
assert.equal(partialOpening.openingCue, 'card');
assert.deepEqual(partialOpening.guestWorld.introduced, []);
const oldBamiStay = { id: 7, name: bami.name, total: 5 * minute, left: minute, seed: 1 };
const oldBami = game.load(JSON.stringify({ ...legacyRoster, guests: [oldBamiStay] }));
assert.equal(oldBami.guests[0].left, minute);
game.advance(minute, true);
assert.equal(oldBami.guestJournals.bami.trip, null);
assert.ok(!oldBami.guestWorld.introduced.includes(bami.id));
const debut = quietInn();
game.completeGuestIntroduction(bami); // An authored event may end outside the inn.
assert.deepEqual(debut.discovered, [bami.id]);
assert.deepEqual(debut.guestWorld.introduced, [bami.id]);
assert.equal(debut.guestJournals.bami.trip.id, testEvent.id);
assert.equal(game.spawnGuest(), false);
game.advance(minute, false);
assert.equal(game.spawnGuest(), true);
assert.equal(debut.guestJournals.bami.recent.length, 1);
game.GUEST_ADVENTURES.length = 0;

// These coefficients and services are fixtures. A room can use other services after admission.
Object.assign(game.GUEST_PREFERENCES, { like: 1.5, dislike: .5, roomOnlyChance: .5 });
const service = { id: 'test-service', name: '검사용 서비스', activity: '서비스 이용 중', capacity: 1,
  durationMs: minute, longMs: 2 * minute, available: s => s.guestWorld.unlocks.includes('service:test-service'),
  like: { useChance: .8, longChance: .8 }, neutral: { useChance: .5, longChance: .5 }, dislike: { useChance: .2, longChance: .05 } };
game.INN_SERVICES.push(service);
dodoring.likes = ['service:test-service', 'guest:bami'];
bami.dislikes = ['service:test-service', 'guest:dodoring'];
dodoring.lodging.companyStay = { like: { chance: 1, durationMs: 3 * minute } };
bami.lodging.companyStay = { dislike: { chance: 1, durationMs: 2 * minute } };
bami.lodging.stayMs = 15 * minute;
for (const [guest, serviceRoll, longRoll, expectedKind, duration] of [
  [dodoring, .55, .99, 'room', 5 * minute], [dodoring, .56, .79, 'service', 3 * minute],
  [bami, .8, .99, 'room', 15 * minute], [bami, .84, .1, 'service', minute / 2]
]) {
  const state = quietInn();
  prepareReturn(state, guest);
  state.guestWorld.unlocks.push('service:test-service');
  queuedRolls = [0, 0, serviceRoll, longRoll];
  assert.equal(game.spawnGuest(), true);
  const [stay] = state.guests;
  assert.equal(stay.kind || 'room', expectedKind);
  assert.equal(stay.total, duration);
  roll = 0; // A lodger can rest through the first opportunity.
  game.advance(5000, false);
  assert.equal(!!stay.service, expectedKind === 'service');
  assert.deepEqual(state.guestJournals[guest.id].known, expectedKind === 'service' ? ['service:test-service'] : []);
}
const serviceOnly = quietInn(1);
firstRoom(dodoring);
prepareReturn(serviceOnly, bami);
const beforeSeat = draws;
assert.equal(game.spawnGuest(), false);
assert.equal(draws, beforeSeat);
assert.deepEqual(serviceOnly.guestJournals.bami.recent, []);
assert.equal(serviceOnly.guestJournals.bami.trip.leftMs, 0);
serviceOnly.guestWorld.unlocks.push('service:test-service');
bami.lodging.pay = 25;
bami.lodging.food = 3;
roll = .5;
serviceOnly.nextGuest = 0;
game.advance(1000, false); // The scheduled arrival must also work with all rooms occupied.
assert.deepEqual(serviceOnly.guests.map(g => g.characterId), [dodoring.id, bami.id]);
assert.equal(game.occupiedRooms(), 1);
assert.deepEqual(serviceOnly.guests.map(g => g.total), [8 * minute, minute / 4]);
assert.deepEqual(serviceOnly.guestJournals.dodoring.known, ['guest:bami']);
assert.deepEqual(serviceOnly.guestJournals.bami.known, ['service:test-service', 'guest:dodoring']);
assert.equal(serviceOnly.guestJournals.bami.recent.length, 1);
game.advance(1234, false);
const afterLoad = game.load(JSON.stringify(serviceOnly));
assert.deepEqual(afterLoad.guests, serviceOnly.guests);
prepareReturn(afterLoad, invitee);
afterLoad.guestWorld.unlocks.push('guest:' + invitee.id);
invitee.adventureRank = 'F';
const beforeFullService = draws;
assert.equal(game.spawnGuest(), false);
assert.equal(draws, beforeFullService);
afterLoad.nextGuest = Number.MAX_SAFE_INTEGER;
game.GUEST_ADVENTURES.push(testEvent);
roll = 0;
game.advance(minute / 4 - 1234, true);
assert.deepEqual(afterLoad.guests.map(g => g.characterId), [dodoring.id]);
assert.equal(afterLoad.guestJournals.bami.trip.leftMs, minute);
assert.deepEqual([afterLoad.gold, afterLoad.food, afterLoad.stats.guests], [0, 20, 1]);
assert.equal(game.spawnGuest(), true); // The service seat was released.
assert.equal(afterLoad.guests[1].service.id, service.id);
assert.equal(game.occupiedRooms(), 1);

console.log('개발판 첫 등장, 등급별 재방문, 서비스 정원, 모험과 취향 검사 통과');

// Generic services exist only in these tests.
game.GUEST_ADVENTURES.length = 0;
game.INN_SERVICES.length = 0;
const serviceA = { id: 'fixture-a', name: '검사용 A', durationMs: minute, capacity: 1, price: 17 };
const serviceB = { id: 'fixture-b', name: '검사용 B', durationMs: minute, capacity: 1, price: 23 };
game.INN_SERVICES.push(serviceA, serviceB);
function hotel() {
  for (const guest of [dodoring, bami]) {
    guest.likes = []; guest.dislikes = [];
    delete guest.lodging.companyStay;
    Object.assign(guest.lodging, { stayMs: 20 * minute, pay: 100, food: 2 });
  }
  for (const service of [serviceA, serviceB]) {
    service.available = s => s.guestWorld.unlocks.includes(service.id);
  }
  serviceA.price = 17;
  queuedRolls = []; roll = 0;
  return quietInn(2);
}
function allow(state, ...services) { state.guestWorld.unlocks = services.map(s => s.id); }
function reload(state) { return game.load(JSON.stringify(state)); }

// A stay and two uses settle as 100 + 17 + 23 once. Saved prices survive catalogue changes.
let billed = hotel();
firstRoom(dodoring);
allow(billed, serviceA);
roll = .99;
game.advance(5000, false);
assert.equal(billed.guests[0].serviceFees, 17);
assert.equal(game.occupiedRooms(), 1);
serviceA.price = 90;
dodoring.lodging.pay = 200;
allow(billed, serviceB);
billed = reload(billed);
game.advance(minute, true);
assert.deepEqual([billed.guests[0].service.id, billed.guests[0].serviceFees, billed.gold], [serviceB.id, 40, 0]);
allow(billed);
billed = reload(billed);
game.advance(billed.guests[0].left, true);
assert.deepEqual([billed.gold, billed.stats.earned, billed.food, billed.stats.guests], [140, 140, 18, 1]);
billed = reload(billed);
game.advance(1000, false);
assert.equal(billed.gold, 140);

const repeatUse = hotel();
firstRoom(dodoring); allow(repeatUse, serviceA); roll = .99;
game.advance(65000, false);
assert.equal(repeatUse.guests[0].serviceFees, 34);
allow(repeatUse); game.advance(repeatUse.guests[0].left, true);
assert.equal(repeatUse.gold, 134);

let reserved = hotel();
firstRoom(dodoring); prepareReturn(reserved, bami); allow(reserved, serviceA);
assert.equal(game.checkIn(bami, serviceA), true);
const serviceIndex = game.INN_SERVICES.indexOf(serviceA);
game.INN_SERVICES.splice(serviceIndex, 1);
reserved = reload(reserved);
assert.equal(reserved.guests[1].service.id, serviceA.id);
game.advance(reserved.guests[1].left, true);
assert.deepEqual([reserved.gold, reserved.stats.earned, reserved.food], [17, 17, 20]);
game.INN_SERVICES.splice(serviceIndex, 0, serviceA);

// A single optional service competes with resting, even with no other services on offer.
for (const [taste, decision, use, duration] of [
  ['likes', .45, true, 90000], ['neutral', .45, false, 0], ['neutral', .6, true, 60000],
  ['dislikes', .6, false, 0], ['dislikes', .9, true, 30000]
]) {
  const state = hotel();
  if (taste !== 'neutral') dodoring[taste].push('service:' + serviceA.id);
  firstRoom(dodoring);
  allow(state, serviceA); roll = decision;
  game.advance(5000, false);
  assert.equal(!!state.guests[0].service, use);
  if (use) assert.equal(state.guests[0].service.until - 5000, duration);
  assert.equal(state.guestJournals.dodoring.known.includes('service:' + serviceA.id), use && taste !== 'neutral');
}

// A disliked guest is already here. A service-only visit pays just the service and uses no room.
for (const [decision, room] of [[.49, true], [.5, false]]) {
  let state = hotel();
  bami.dislikes.push('guest:' + dodoring.id);
  firstRoom(dodoring);
  prepareReturn(state, bami);
  allow(state, serviceA);
  serviceA.available = (_, guest) => guest === bami;
  queuedRolls = [0, 0, decision];
  assert.equal(game.spawnGuest(), true);
  const visit = state.guests[1];
  assert.deepEqual([visit.company, visit.left, game.occupiedRooms()],
    room ? ['roomOnly', 10 * minute, 2] : ['lastService', minute / 2, 1]);
  state = reload(state);
  roll = .99; game.advance(visit.left, true);
  assert.deepEqual([state.gold, state.food, state.stats.guests], room ? [100, 18, 1] : [17, 20, 1]);
}

// Meeting mid-stay may lead to lodging only, one final new service, or finishing the current service.
for (const mode of ['roomOnly', 'chooseOne', 'inProgress']) {
  let state = hotel();
  dodoring.dislikes.push('guest:bami');
  firstRoom(dodoring);
  if (mode === 'inProgress') allow(state, serviceA);
  roll = .99; game.advance(5000, false);
  game.advance(10000, false);
  const elapsed = 15000;
  allow(state, serviceA);
  roll = mode === 'roomOnly' ? .1 : .9;
  firstRoom(bami);
  const stay = state.guests[0];
  assert.equal(stay.total - stay.left, elapsed);
  assert.equal(stay.company, mode === 'roomOnly' ? 'roomOnly' : 'lastService');
  assert.equal(game.occupiedRooms(), mode === 'roomOnly' ? 2 : 1);
  const remaining = mode === 'roomOnly' ? (20 * minute - elapsed) / 2 : mode === 'inProgress' ? 25000 : 30000;
  assert.equal(stay.left, remaining);
  const beforeLoad = JSON.stringify(state.guests);
  state = reload(state);
  assert.deepEqual(state.guests, JSON.parse(beforeLoad));
  assert.equal(state.guests[0].left, remaining);
  assert.equal(state.guests[0].serviceFees || 0, mode === 'roomOnly' ? 0 : 17);
  allow(state); game.advance(remaining - 1, true);
  assert.equal(state.guests[0].characterId, dodoring.id);
  game.advance(1, false);
  assert.deepEqual(state.guests.map(g => g.characterId), [bami.id]);
  assert.equal(state.gold, mode === 'roomOnly' ? 100 : 117);
}

// A liked guest arriving late extends only remaining time. An unchanged overlap cannot extend it twice.
let together = hotel();
dodoring.likes.push('guest:bami');
firstRoom(dodoring); allow(together, serviceA);
roll = .99; game.advance(15000, false);
firstRoom(bami);
const extended = together.guests[0];
assert.equal(extended.left, (20 * minute - 15000) * 1.5);
assert.equal(extended.service.until - 15000, 50000 * 1.5);
together = reload(reload(together));
assert.deepEqual(together.guests[0], extended);

for (const withFriend of [false, true]) {
  const state = hotel();
  if (withFriend) dodoring.likes.push('guest:bami');
  firstRoom(dodoring); firstRoom(bami);
  serviceA.available = (_, guest) => guest === dodoring;
  roll = .45; game.advance(5000, false);
  assert.equal(!!state.guests[0].service, withFriend);
}

// A liked companion also makes otherwise optional services more likely, including a second service on a day visit.
for (const withFriend of [false, true]) {
  const state = hotel();
  if (withFriend) bami.likes.push('guest:dodoring');
  firstRoom(dodoring); prepareReturn(state, bami);
  allow(state, serviceA, serviceB);
  for (const facility of [serviceA, serviceB]) facility.available = (_, guest) => guest === bami;
  assert.equal(game.checkIn(bami, serviceA), true);
  roll = .45;
  game.advance(state.guests[1].left, false);
  if (withFriend) {
    assert.equal(state.guests[1].service.id, serviceB.id);
    assert.deepEqual([state.guests[1].left, state.guests[1].serviceFees, game.occupiedRooms()], [90000, 40, 1]);
    roll = 0; game.advance(90000, true);
  }
  assert.deepEqual([state.gold, state.food, state.stats.guests], [withFriend ? 40 : 17, 20, 1]);
}
console.log('개발판 숙박 중 서비스, 동료 선호도와 요금 합산 검사 통과');
