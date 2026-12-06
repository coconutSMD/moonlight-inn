// Sample new inns using the same guests, admission lottery, trip rewards and fees as the game.
// Run with: node tools/sim-dodoring-evolution.js [runs per route] [first seed]
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');

const source = fs.readFileSync(path.join(__dirname, '../dev/index.html'), 'utf8');
const logic = source.split('// ===== LOGIC START =====')[1].split('// ===== LOGIC END =====')[0];
const math = Object.create(Math);
const game = new Function('Math', logic + `
  return {
    start() {
      state = newState();
      state.openingCue = '';
      completeGuestIntroduction(GUESTS.find(g => g.id === 'dodoring'), LODGING_SERVICE);
      state.nextGuest = state.t + spawnInterval();
      return state;
    },
    step, finishGuestDebut, activeDebut, acknowledgeGuestNotice,
    upgradeInn, startBoardConstruction, startHotSpringConstruction,
    readAffinity() {
      const notice = nextAffinityNotice(state);
      if (!notice) return;
      const guest = GUESTS.find(g => g.id === notice.guestId);
      if (affinityEventFor(guest, notice)) completeAffinityEvent(guest, notice.hearts);
      if (!notice.eventOnly) {
        promoteAffinity(guest, notice);
        dismissAffinityNotice(guest, notice.hearts);
      }
    }
  };`)(math);
function seededRandom(seed) {
  return () => {
    seed = (seed + 0x6D2B79F5) >>> 0;
    let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x ^= x + Math.imul(x ^ (x >>> 7), 61 | x);
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}
const hour = 3600000;
function stats(s) {
  return {level:s.guestLevels.dodoring, hearts:s.affinity.dodoring, visits:s.seen['도도링'], hours:s.t / hour};
}
function sample(seed, buildFacilities) {
  math.random = seededRandom(seed);
  const s = game.start();
  const results = {};
  let finishAt = 0;
  while (s.t < 180 * hour) {
    // Observe the live draw schedule and the exact completion of the hypothetical construction.
    let dt = Math.max(1000, Math.ceil((s.nextGuest - s.t) / 1000) * 1000);
    if (finishAt > s.t) dt = Math.min(dt, finishAt - s.t);
    game.step(dt);
    if (!results.inn4 && s.inn === 4) results.inn4 = stats(s);
    if (!results.inn5 && finishAt && s.t >= finishAt) results.inn5 = stats(s);
    const debut = game.activeDebut(s);
    if (debut) game.finishGuestDebut(debut);
    if (s.newGuestNotice) game.acknowledgeGuestNotice();
    game.readAffinity();
    if (results.inn4 && !results.return4 && s.seen['도도링'] > results.inn4.visits) results.return4 = stats(s);
    if (results.inn5 && s.seen['도도링'] > results.inn5.visits) {
      results.return5 = stats(s);
      return results;
    }
    if (s.dodoringLetter === 'unread') s.dodoringLetter = 'read';
    if (s.inn === 2 && buildFacilities && !s.boardBuilt && !s.boardBuildEnd) game.startBoardConstruction();
    if (s.inn === 3 && buildFacilities && !s.hotSpringLevel && !s.hotSpringBuildEnd) game.startHotSpringConstruction();
    if (s.inn < 4) game.upgradeInn();
    // Level 5 is not playable. Spend actual earnings in this simulation only and keep
    // level-4 rooms/rates/services until the first return (no level-5 stats have been set).
    if (s.inn === 4 && !finishAt && s.gold >= 4000) {
      s.gold -= 4000;
      finishAt = s.t + 4 * hour;
    }
  }
  throw Error('No post-level-5 return for seed ' + seed);
}
const runs = Number(process.argv[2] || 256), firstSeed = Number(process.argv[3] || 1000);
assert.ok(Number.isSafeInteger(runs) && runs > 0 && Number.isSafeInteger(firstSeed));
function report(results) {
  const summary = {};
  for (const phase of ['inn4','return4','inn5','return5']) {
    const rows = results.map(r => r[phase]);
    const mean = key => rows.reduce((sum, r) => sum + r[key], 0) / rows.length;
    const level = mean('level'), hearts = mean('hearts');
    const levelCounts = {}, heartCounts = {};
    for (const r of rows) {
      levelCounts[r.level] = (levelCounts[r.level] || 0) + 1;
      heartCounts[r.hearts] = (heartCounts[r.hearts] || 0) + 1;
    }
    const targetLevel = Math.round(level), targetHearts = Math.round(hearts);
    const matching = rows.filter(r => r.level >= targetLevel && r.hearts >= targetHearts).length;
    summary[phase] = {level, hearts, visits:mean('visits'), hours:mean('hours'), targetLevel, targetHearts, matching, levelCounts, heartCounts};
  }
  return summary;
}
const all = [];
for (const buildFacilities of [true, false]) {
  const results = Array.from({length:runs}, (_, i) => sample(firstSeed + i, buildFacilities));
  all.push(...results);
  console.log(JSON.stringify({route:buildFacilities ? 'facilities-first':'inn-first',runs,firstSeed,summary:report(results)}));
}
console.log(JSON.stringify({route:'both',runs:all.length,firstSeed,summary:report(all)}));
