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
  return { GUESTS, GUEST_ADVENTURES, F_ADVENTURE_CHANCES, GUEST_LEVEL_XP, INN_SERVICES,
    checkIn, spawnGuest, advance, formatStayTime, formatTripTime, activitiesFor,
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
game.checkIn(dodoring);
game.advance(5 * minute, false);
assert.equal(game.checkIn(dodoring), true);
assert.deepEqual(emptyCatalog.guestJournals.dodoring, { xp: 0, items: {}, known: [], recent: [], trip: null });
for (const [ms, text] of [[15000, '1분 미만'], [42 * minute, '42분'], [hour, '1시간'], [2 * hour + 15 * minute, '2시간 15분']]) {
  assert.equal(game.formatTripTime(ms), text);
}

// Two destinations with different numbers of missions share the entire F-rank distribution.
const rarities = ['일반', '희귀', '레어', '고급', '영웅', '전설', '유니크', '레전드'];
assert.deepEqual(Object.keys(game.F_ADVENTURE_CHANCES), rarities);
function setFChances(values) {
  rarities.forEach((rarity, i) => { game.F_ADVENTURE_CHANCES[rarity] = values[i] ?? null; });
}
const baseRoute = { id: 'sample-a', name: '검사용 공통 모험', rank: 'F', placeId: 'sample-a', durationMs: minute,
  rewardsByRarity: Object.fromEntries(rarities.map((r, i) => [r, { xp: i + 1, items: { gold: i + 2 } }])) };
game.GUEST_ADVENTURES.push(baseRoute);
for (const [i, rarity] of rarities.entries()) {
  game.GUEST_ADVENTURES.push({ id: 'sample-b-' + i, name: '검사용 개별 모험 ' + i, rank: 'F', placeId: 'sample-b',
    durationMs: minute, rarity, xp: i + 10, items: { gold: i + 20 } });
}
game.GUEST_ADVENTURES.push({ ...game.GUEST_ADVENTURES[1], id: 'another-common' },
  { ...baseRoute, placeId: 'locked', requires: ['place:locked'] }, { ...baseRoute, rank: 'other', placeId: 'other' });
function depart(guest, placeRoll, rarityRoll, missionRoll = 0) {
  const state = quietInn();
  game.checkIn(guest);
  queuedRolls = [placeRoll, rarityRoll, missionRoll];
  game.advance(5 * minute, false);
  queuedRolls = [];
  return state.guestJournals[guest.id].trip;
}
setFChances([]);
assert.equal(depart(dodoring, 0, 0), null);
setFChances([10]); // An unfinished percentage table must not turn 10% into 100%.
assert.equal(depart(dodoring, 0, 0), null);
const chances = [50, 20, 15, 8, 4, 2, .75, .25];
setFChances(chances);
let lower = 0;
for (const [i, rarity] of rarities.entries()) {
  const rarityRoll = (lower + chances[i] / 2) / 100;
  const atA = depart(dodoring, .499999, rarityRoll);
  const atB = depart(bami, .5, rarityRoll);
  assert.deepEqual([atA.placeId, atA.rarity, atA.xp, atA.items.gold], ['sample-a', rarity, i + 1, i + 2]);
  assert.deepEqual([atB.placeId, atB.rarity, atB.xp, atB.items.gold], ['sample-b', rarity, i + 10, i + 20]);
  lower += chances[i];
}
assert.equal(depart(bami, .499999, .97).placeId, 'sample-a');
assert.equal(depart(dodoring, .5, .97).placeId, 'sample-b');
const withNewPlace = quietInn();
withNewPlace.guestWorld.unlocks.push('place:locked');
game.checkIn(bami);
queuedRolls = [.99, .9975, 0];
game.advance(5 * minute, false);
assert.deepEqual([withNewPlace.guestJournals.bami.trip.placeId, withNewPlace.guestJournals.bami.trip.rarity], ['locked', '레전드']);
assert.equal(depart(bami, .99, 0, .99).id, 'another-common');
assert.equal(depart(bami, .99, 0, 0).id, 'sample-b-0');
assert.equal(depart(dodoring, 0, .99749).rarity, '유니크');
const rareTrip = depart(dodoring, 0, .9975);
assert.equal(rareTrip.rarity, '레전드');
setFChances([100]);
const travelSave = quietInn();
travelSave.guestJournals.dodoring.trip = rareTrip;
const resumed = game.load(JSON.stringify(travelSave));
assert.deepEqual(resumed.guestJournals.dodoring.trip, rareTrip);
game.advance(minute, false);
game.checkIn(dodoring);
assert.equal(resumed.guestJournals.dodoring.xp, 8);
assert.equal(resumed.guestJournals.dodoring.items.gold, 9);
assert.deepEqual(game.load(JSON.stringify(resumed)).guestJournals.dodoring.recent,
  [{ name: baseRoute.name, durationMs: minute, placeId: 'sample-a', rarity: '레전드' }]);
delete travelSave.guestJournals.dodoring.trip.placeId;
delete travelSave.guestJournals.dodoring.trip.rarity;
assert.deepEqual(game.load(JSON.stringify(travelSave)).guestJournals.dodoring.trip, travelSave.guestJournals.dodoring.trip);
game.GUEST_ADVENTURES.length = 0;

const invitee = { id: 'test-companion', name: '검사용 동료', adventureRank: 'F',
  lodging: { ...bami.lodging, weight: 0, byInvitation: true } };
game.GUESTS.push(invitee);
game.GUEST_LEVEL_XP.push(10, 30);
dodoring.evolutionAt = [{ level: 2, hearts: 2 }, { level: 3, hearts: 4 }];
const outing = {
  id: 'test-trip', name: '검사용 모험', rank: 'F', placeId: 'test-place', rarity: '일반', durationMs: 2 * hour + 15 * minute,
  xp: 10, items: { gold: 8, souvenir: 2 },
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
game.checkIn(dodoring);
game.advance(5 * minute, false);
assert.equal(journey.guestJournals.dodoring.trip.id, outing.id);
assert.equal(game.checkIn(dodoring), false);
game.advance(outing.durationMs - 1, true);
journey = game.load(JSON.stringify(journey));
assert.equal(journey.guestJournals.dodoring.xp, 0);
assert.equal(journey.guestJournals.dodoring.trip.leftMs, 1);
game.checkIn({ ...bami, lodging: { ...bami.lodging, stayMs: 20 * minute } });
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
assert.deepEqual(journey.guestJournals.dodoring.recent, [{ name: outing.name, durationMs: outing.durationMs, placeId: outing.placeId, rarity: outing.rarity }]);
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
assert.equal(game.spawnGuest(), true);
assert.deepEqual(journey.guests.map(g => g.characterId), [invitee.id]);
assert.deepEqual(journey.guestWorld.invitations, []);
journey = game.load(beforeReturn);
journey.inn = 2;
journey.affinity.dodoring = 2;
assert.equal(game.spawnGuest(), true);
assert.deepEqual(journey.guests.map(g => g.characterId), [dodoring.id, invitee.id]);

// Four genuine round trips, including an absence longer than the inn's offline simulation cap.
const frequent = quietInn();
for (let i = 1; i <= 4; i++) {
  const route = { ...outing, id: 'loop-' + i, name: '검사용 기록 ' + i, durationMs: 8 * hour };
  game.GUEST_ADVENTURES.splice(0, game.GUEST_ADVENTURES.length, route);
  if (i === 1) game.checkIn(dodoring);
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

// Seeing a name, a dummy activity or an available service never reveals a taste by itself.
const service = { id: 'test-service', name: '검사용 서비스', activity: '서비스 이용 중',
  durationMs: minute, longMs: 2 * minute, available: s => s.guestWorld.unlocks.includes('service:test-service'),
  like: { useChance: .8, longChance: .8 }, neutral: { useChance: .5, longChance: .5 }, dislike: { useChance: .2, longChance: .05 } };
game.INN_SERVICES.push(service);
dodoring.likes = ['service:test-service', 'guest:bami'];
bami.dislikes = ['service:test-service', 'guest:dodoring'];
dodoring.lodging.companyStay = { like: { chance: 1, durationMs: 3 * minute } };
bami.lodging.companyStay = { dislike: { chance: 1, durationMs: 2 * minute } };
bami.lodging.stayMs = 15 * minute;
let guests = quietInn(2);
roll = .6;
game.checkIn(dodoring);
game.advance(5000, false);
assert.deepEqual(guests.guestJournals.dodoring.known, []);
guests.guestWorld.unlocks.push('service:test-service');
game.advance(5000, false);
assert.deepEqual(guests.guestJournals.dodoring.known, ['service:test-service']);
assert.equal(guests.guests[0].service.until, 10000 + 2 * minute);
game.checkIn(bami);
assert.deepEqual(guests.guestJournals.dodoring.known, ['service:test-service', 'guest:bami']);
assert.deepEqual(guests.guestJournals.bami.known, ['guest:dodoring']);
assert.deepEqual(guests.guests.map(g => g.total), [8 * minute, 13 * minute]);
assert.equal(guests.guests[0].total - guests.guests[0].left, 10000);
assert.equal(guests.guests[1].service, undefined);
const snapshotBeforeLoad = JSON.stringify(guests);
guests = game.load(snapshotBeforeLoad);
assert.deepEqual(guests.guests, JSON.parse(snapshotBeforeLoad).guests);
assert.equal(game.checkIn(bami), false);
roll = .1;
game.advance(5000, false);
assert.deepEqual(guests.guestJournals.bami.known, ['guest:dodoring', 'service:test-service']);
assert.equal(guests.guests[1].service.until, 5000 + minute);
assert.deepEqual(game.load(JSON.stringify(guests)).guestJournals, guests.guestJournals);
const contact = quietInn();
bami.onReturn = [{ kind: 'place', id: 'test-news', name: '검사용 소식', when: s => s.seen[bami.name] >= 2 }];
game.checkIn(bami);
assert.deepEqual(contact.guestWorld.unlocks, []);
game.advance(15 * minute, false);
game.checkIn(bami);
assert.deepEqual(contact.guestWorld.unlocks, ['place:test-news']);
assert.deepEqual(contact.guestJournals.bami.recent, []);
console.log('개발판 손님 모험, 재방문, 취향 검사 통과');
