// 카트 경주(개발판 미니게임) 규칙 시험. node tools/test-kart.js → kart OK
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const Race = require('../dev/lib/kart/race-logic.js');

const html = fs.readFileSync(path.join(__dirname, '../dev/index.html'), 'utf8');
const logic = html.match(/\/\/ ===== LOGIC START =====([\s\S]*?)\/\/ ===== LOGIC END =====/)[1];
const game = new Function(logic + `
  return { MINIGAMES, PLAYER_ADVENTURE_GRADES, newState, normalize, startPlayerAdventure, recordChallenge, challengeRecordText };`)();
const { TUNE, buildTrack, pointAt, newRace, stepRace, newPilot, pilot, resetKart } = Race;
const STEP = 1 / 120, HANDS_OFF = { steer: 0, gas: true, brake: false, drift: false, driftTap: false, boostTap: false, gasTap: false };
const track = buildTrack(), kart = game.MINIGAMES.find(m => m.id === 'kart');
const grades = [...game.PLAYER_ADVENTURE_GRADES, '영웅'];

// 자동 주행으로 한 판을 끝까지 달린다. skill 0은 드리프트와 부스터 없이, 1은 모두 쓴다.
function drive(skill) {
  const race = newRace(track, 2), driver = newPilot(skill);
  while (!race.done && race.time < 200) {
    const input = pilot(track, race.kart, driver);
    if (skill && race.time < 0) input.gasTap = race.time > -.1;
    stepRace(race, input, STEP);
    race.kart.events.length = 0;
  }
  return race;
}
// 달리고 있는 카트 하나. 시계는 출발한 뒤부터 흐른다.
function running(more = {}) {
  const race = newRace(track, 2);
  race.time = 5;
  Object.assign(race.kart, { v: TUNE.topSpeed, ...more });
  return race;
}
const run = (race, seconds, input) => {
  for (let i = 0; i < Math.round(seconds / STEP); i++) stepRace(race, { ...HANDS_OFF, ...(typeof input === 'function' ? input(i) : input) }, STEP);
  return race.kart;
};

// 등급이 오를수록 제한 시간이 짧다. 드리프트 없이도 고급까지는 들어올 수 있고, 영웅은 드리프트와 부스터를 써야 한다.
{
  const limits = grades.map(g => kart.levels[g].seconds);
  assert.deepEqual(limits, [...limits].sort((a, b) => b - a));
  const plain = drive(0), skilled = drive(1);
  assert.ok(plain.total / 100 < kart.levels.고급.seconds && plain.total / 100 > kart.levels.영웅.seconds, '드리프트 없이 ' + plain.total / 100);
  assert.ok(skilled.total / 100 + 5 < kart.levels.영웅.seconds, '드리프트와 부스터로 ' + skilled.total / 100);
  assert.ok(kart.levels.일반.seconds > plain.total / 100 * 1.6);
  // 기록은 1/100초 정수이고 두 바퀴의 합이다. 같은 조작은 늘 같은 기록이 된다.
  assert.ok(Number.isSafeInteger(skilled.total) && skilled.lapTimes.length === 2);
  assert.ok(Math.abs(skilled.lapTimes[0] + skilled.lapTimes[1] - skilled.total / 100) < .006);
  assert.equal(drive(1).total, skilled.total);
}
// 출발선을 뒤로 넘어갔다가 다시 지나도 한 바퀴로 세지 않는다.
{
  const race = running({ v: 0 });
  for (let i = 0; i < 4; i++) { run(race, 2, {}); run(race, 5, { gas: false, brake: true }); }
  assert.deepEqual([race.lapTimes.length, race.done], [0, false]);
}
// 거꾸로 달리는 동안에는 벽에 부딪혀도 되돌아가라는 표시가 꺼지지 않는다. 앞으로 달리거나 뒤로 물러날 때는 뜨지 않고, 길로 돌아오면 바로 꺼진다.
{
  const { a, x, z } = pointAt(track, 300), race = running({ x, z, a: a + Math.PI, way: a + Math.PI, prog: 300, v: 30, node: Race.locate(track, x, z).node });
  let hits = 0;
  run(race, .5, {});
  for (let i = 0; i < 6 / STEP; i++) {
    const k = race.kart, aim = pointAt(track, k.prog - 30, i % 240 < 120 ? 14 : -14);
    stepRace(race, { ...HANDS_OFF, steer: Math.sign(Race.wrap(Math.atan2(aim.x - k.x, aim.z - k.z) - k.way)) }, STEP);
    hits += k.events.splice(0).filter(name => name === 'hit').length;
    if (Math.abs(Race.wrap(k.a - k.trackA)) > 1.4) assert.ok(k.wrongWay, `${i} 표시가 꺼졌다`);
  }
  assert.ok(hits > 0, '벽에 닿아 보지 못했다');
  resetKart(track, race.kart);
  assert.equal(race.kart.wrongWay, false);
  assert.equal(run(running({ v: 0 }), 3, { gas: false, brake: true }).wrongWay, false);
  const forward = newRace(track, 2), driver = newPilot(2);
  while (!forward.done && forward.time < 200) { stepRace(forward, pilot(track, forward.kart, driver), STEP); assert.ok(!forward.kart.wrongWay); }
}
// 출발 부스터: 신호에 맞춰 눌러야 켜진다. 버튼이 켜지자마자 누르면 그 판에는 다시 눌러도 나오지 않는다.
for (const [taps, works] of [[[0], true], [[-TUNE.startWindow + .02], true], [[-TUNE.startWindow - .1], false], [[-.6, 0], false], [[TUNE.startWindow + .05], false], [[-2, 0], true]]) {
  const race = newRace(track, 2), left = [...taps];
  let started = false;
  while (race.time < .5) {
    const tap = left.length && race.time + STEP >= left[0];
    if (tap) left.shift();
    stepRace(race, { ...HANDS_OFF, gasTap: !!tap }, STEP);
    started ||= race.kart.start > 0;
  }
  assert.equal(started, works, '누른 때 ' + taps);
}
// 부스터를 쓰는 동안에는 순간 부스터가 나오지 않고, 끝나면 나온다.
{
  const race = running({ boost: .5, minis: 1, window: TUNE.miniWindow });
  run(race, .2, i => ({ gasTap: i === 0 }));
  assert.ok(race.kart.boost > 0 && race.kart.mini === 0);
  const after = running({ minis: 1, window: TUNE.miniWindow });
  run(after, .05, i => ({ gasTap: i === 0 }));
  assert.ok(after.kart.mini > 0 && after.kart.minis === 0);
}
// 드리프트는 버튼을 누르는 동안만 이어진다. 방향키를 계속 누르고 있어도 버튼을 떼면 곧 끝나고, 순간 부스터가 생긴다.
for (const [press, more] of [[.08, {}], [.3, {}], [.6, {}], [.3, { boost: 3, v: TUNE.boostSpeed }]]) for (const steer of [0, 1]) {
  const { x, z } = pointAt(track, -7, -6), race = running({ x, z, ...more });
  run(race, press, i => ({ steer: 1, drift: true, driftTap: i === 0 }));
  assert.ok(race.kart.drifting);
  run(race, .62, { steer });
  assert.ok(!race.kart.drifting, `${press}초 누르고 뗀 드리프트가 이어진다`);
}
{
  const { x, z } = pointAt(track, -7, -6), race = running({ x, z });
  assert.ok(run(race, 1, i => ({ steer: 1, drift: true, driftTap: i === 0 })).drifting, '누르고 있는데 드리프트가 풀렸다');
}
// 버튼을 떼면서 반대로 꺾어 차를 바로 세우면 순간 부스터가 생긴다.
// 그때 게이지가 다 차 있으면 부스터가 한 칸 생긴다. 두 칸까지 모인다.
for (const [slots, kept] of [[0, 1], [1, 2], [2, 2]]) {
  const { x, z } = pointAt(track, -7, -6), race = running({ x, z, gauge: 99, slots });
  run(race, .25, i => ({ steer: 1, drift: true, driftTap: i === 0 }));
  assert.ok(race.kart.drifting && race.kart.gauge === 100 && !race.kart.minis && race.kart.slots === slots);
  assert.ok(run(race, .15, { steer: 1 }).drifting);
  run(race, .3, { steer: -1 });
  run(race, .2, {});
  assert.ok(!race.kart.drifting && race.kart.minis === 1 && race.kart.window > 0);
  assert.equal(race.kart.slots, kept);
}
{
  const race = running({ slots: 2 });
  run(race, .4, i => ({ boostTap: i === 0 }));
  assert.ok(race.kart.boost > 0 && race.kart.slots === 1 && race.kart.v > TUNE.topSpeed + 5);
  run(race, .1, i => ({ boostTap: i === 0 }));
  assert.equal(race.kart.slots, 1, '부스터를 쓰는 동안 한 칸을 더 쓰지 않는다');
}
// 어떻게 몰아도 울타리를 넘지 못하고 값이 망가지지 않는다. 길로 돌아오기는 있던 자리의 길 가운데에 세운다.
{
  let seed = 7;
  const random = () => (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296;
  for (let n = 0; n < 30; n++) {
    const race = running();
    let now = HANDS_OFF;
    for (let i = 0; i < 25 / STEP; i++) {
      if (i % 24 === 0) now = { steer: Math.floor(random() * 3) - 1, gas: random() < .9, brake: random() < .1, drift: random() < .5, driftTap: random() < .3, boostTap: random() < .2, gasTap: random() < .3 };
      if (random() < .001) race.kart.slots = 2;
      stepRace(race, i % 24 ? { ...now, driftTap: false, boostTap: false, gasTap: false } : now, STEP);
      const k = race.kart;
      assert.ok([k.x, k.z, k.a, k.way, k.v, k.prog].every(Number.isFinite));
      assert.ok(Math.abs(k.side) < TUNE.half + TUNE.verge && Math.abs(k.v) < 80, `벗어난 거리 ${k.side} 속도 ${k.v}`);
      k.events.length = 0;
    }
    const at = race.kart.prog;
    resetKart(track, race.kart);
    assert.ok(race.kart.v === 0 && race.kart.side === 0 && race.kart.prog === at && !race.kart.drifting);
  }
}
// 영웅 챌린지는 가장 빠른 시간을 남긴다. 카트가 없던 저장도 그대로 열린다.
{
  const s = game.newState(), hero = { grade: '영웅', gameId: 'kart' };
  assert.equal(s.challengeRecords.kart, undefined);
  assert.equal(game.recordChallenge(s, { ...hero, grade: '고급' }, 4000), null);
  assert.ok(game.recordChallenge(s, hero, 4790).improved);
  assert.ok(!game.recordChallenge(s, hero, 5000).improved);
  assert.ok(game.recordChallenge(s, hero, 4377).improved);
  assert.deepEqual(game.normalize(JSON.parse(JSON.stringify(s))).challengeRecords.kart, { bestCs: 4377, lastCs: 4377 });
  assert.equal(game.challengeRecordText('kart', 4377), '43.77초');
}
// 3D 장면을 그리지 못하는 기기에서는 무작위로 고를 때 카트를 뺀다.
{
  const picked = new Set(), rest = new Set();
  for (let i = 0; i < 400; i++) {
    for (const [seen, closed] of [[picked, []], [rest, ['kart']]]) {
      const s = game.newState();
      Object.assign(s, { inn: 3, boardBuilt: true, keeper: { ...s.keeper, lv: 40, hp: 60 } });
      const run = game.startPlayerAdventure(s, '고급', null, closed);
      if (run) seen.add(run.gameId);
    }
  }
  assert.deepEqual([...picked].sort(), game.MINIGAMES.map(m => m.id).sort());
  assert.deepEqual([...rest].sort(), game.MINIGAMES.map(m => m.id).filter(id => id !== 'kart').sort());
}
// 카트를 할 때 불러오는 파일은 폴더에 있는 것과 같다. 공개판으로 옮기는 코드에는 카트가 없다.
{
  const folder = path.join(__dirname, '../dev/lib/kart');
  const listed = [...html.match(/const KART_LIBS=\[([\s\S]*?)\];/)[1].matchAll(/lib\/kart\/([\w.-]+\.js)\?h=/g)].map(m => m[1]);
  assert.deepEqual([...listed].sort(), fs.readdirSync(folder).filter(name => name.endsWith('.js')).sort());
  const shared = html.replace(/^\s*\/\* DEV_ONLY_START \*\/$[\s\S]*?^\s*\/\* DEV_ONLY_END \*\/$/gm, '');
  assert.doesNotMatch(shared, /lib\/kart|createKartGame|playKart\(run\){|id:'kart'/);
}
console.log('kart OK');
