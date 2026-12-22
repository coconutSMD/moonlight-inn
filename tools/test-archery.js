// 양궁(미니게임) 규칙 시험. node tools/test-archery.js → archery OK
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const html = fs.readFileSync(path.join(__dirname, '../dev/index.html'), 'utf8');
const logic = html.match(/\/\/ ===== LOGIC START =====([\s\S]*?)\/\/ ===== LOGIC END =====/)[1];
const game = new Function(logic + `
  return { MINIGAMES, PLAYER_ADVENTURE_GRADES, ARCHERY_WIND, archeryWind, archeryHit, archeryScore, archeryStart, archerySteer, archeryResult, archerJoints,
    archeryRecord, challengeRecordText, recordChallenge };`)();
const { ARCHERY_WIND, archeryWind, archeryHit, archeryScore, archeryStart, archerySteer, archeryResult, archerJoints } = game;
const archery = game.MINIGAMES.find(m => m.id === 'archery');
const grades = [...game.PLAYER_ADVENTURE_GRADES, '영웅'];
const near = (a, b, text) => assert.ok(Math.abs(a - b) < 1e-9, text || a + ' ≠ ' + b);

// 점수: 가운데 10점, 바깥 줄 1점, 과녁 밖 0점.
assert.deepEqual([0, .05, .15, .55, .95, 1, 1.01].map(x => archeryScore({ x, y: 0 })), [10, 10, 9, 5, 1, 1, 0]);
assert.equal(archeryScore({ x: -.6, y: .6 }), 2);

// 바람은 불어 가는 쪽으로, 세기에 비례해 민다.
{
  const right = archeryHit({ x: 0, y: 0 }, { speed: 5, angle: 0 }), down = archeryHit({ x: .1, y: 0 }, { speed: 10, angle: Math.PI / 2 });
  near(right.x, .5); near(right.y, 0);
  near(down.x, .1); near(down.y, 1);
}
// 바람은 모든 등급이 같다. 세기는 1~10 안에서, 방향은 모든 쪽으로 고르게 나온다.
assert.deepEqual(ARCHERY_WIND, [1, 10]);
assert.ok(grades.every(g => !('wind' in archery.levels[g])));
{
  const sides = new Array(8).fill(0), bands = new Array(9).fill(0);
  for (let i = 0; i < 18000; i++) {
    const w = archeryWind();
    assert.ok(w.speed >= 1 && w.speed <= 10);
    bands[Math.min(8, Math.floor(w.speed - 1))]++; sides[Math.floor(w.angle / (Math.PI / 4)) % 8]++;
  }
  assert.ok(bands.every(n => n > 1700 && n < 2300), '세기 ' + bands);
  assert.ok(sides.every(n => n > 1950 && n < 2550), '방향 ' + sides);
  assert.equal(archeryWind(() => 0).speed, 1); assert.equal(archeryWind(() => .99999).speed, 10);
}
// 손잡이: 민 방향 그대로, 많이 밀수록 빠르게. 프레임을 나누어도 같은 거리를 간다. 놓으면 멈춘다.
{
  const limit = { x: [-1.35, 1.35], y: [-1.25, 1.25] }, zero = { x: 0, y: 0 };
  for (let a = 0; a < 6.2; a += .37) {
    const p = archerySteer(zero, { x: Math.cos(a), y: Math.sin(a) }, 100, limit);
    near(Math.atan2(p.y, p.x), Math.atan2(Math.sin(a), Math.cos(a)));
  }
  const slow = archerySteer(zero, { x: .3, y: 0 }, 100, limit).x, fast = archerySteer(zero, { x: 1, y: 0 }, 100, limit).x;
  assert.ok(slow > 0 && fast > slow * 5);
  let p = zero;
  for (let i = 0; i < 10; i++) p = archerySteer(p, { x: 1, y: 0 }, 10, limit);
  near(p.x, fast);
  assert.equal(archerySteer(p, zero, 1000, limit), p);
  assert.deepEqual(archerySteer(zero, { x: 1, y: 0 }, 60000, limit), { x: 1.35, y: 0 });
}
// 가장 센 바람에서도 조준점이 닿는 곳에서 10점을 맞힐 수 있고, 가장 먼 곳에서도 시간 안에 옮길 수 있다.
for (const grade of grades) {
  const { seconds } = archery.levels[grade];
  const push = archeryHit({ x: 0, y: 0 }, { speed: ARCHERY_WIND[1], angle: 0 }).x;
  assert.ok(push <= 1, grade + ' 가장 센 바람 ' + push);
  assert.ok((1 + push) / 1.7 < seconds / 3, grade + ' 옮기는 시간');
}
for (let i = 0; i < 50; i++) { const a = archeryStart(); assert.ok(Math.hypot(a.x, a.y) >= .85 && Math.hypot(a.x, a.y) <= 1.001); }

// 모든 등급이 다섯 발이고, 목표를 먼저 채우거나 채울 수 없게 되어도 다섯 발을 다 쏜 뒤에 판정한다.
assert.deepEqual(grades.map(g => [archery.levels[g].arrows, archery.levels[g].goal]), [[5, 15], [5, 25], [5, 30], [5, 35], [5, 40]]);
{
  const level = archery.levels.영웅;
  assert.equal(archeryResult(level, []), '');
  assert.equal(archeryResult(level, [10, 10, 10, 10]), '');
  assert.equal(archeryResult(level, [0, 0, 0, 0]), '');
  assert.equal(archeryResult(level, [8, 8, 8, 8, 8]), 'won');
  assert.equal(archeryResult(level, [8, 8, 8, 8, 7]), 'lost');
}
// 기록: 높은 점수가 먼저, 점수가 같으면 빠른 시간이 먼저다(값이 작을수록 위). 화면에는 점수만 나온다.
{
  const { archeryRecord, challengeRecordText, recordChallenge } = game;
  const order = [[50, 9000], [47, 2000], [47, 2001], [46, 1000], [40, 1000], [40, 999999]];
  const values = order.map(([score, cs]) => archeryRecord(score, cs));
  assert.deepEqual(values, [...values].sort((a, b) => a - b));
  assert.equal(new Set(values).size, values.length);
  assert.ok(values.every(v => Number.isSafeInteger(v) && v > 0 && v <= 999999), '서버가 받는 범위');
  assert.deepEqual(values.map(v => challengeRecordText('archery', v)), order.map(([score]) => score + '점'));
  assert.equal(challengeRecordText('archery', undefined), '—');
  assert.equal(challengeRecordText('cards', 635), '6.35초');
  assert.equal(archeryRecord(50, undefined), null);
  const s = { challengeRecords: {} }, run = { grade: '영웅', gameId: 'archery' };
  const shoot = (score, cs) => recordChallenge(s, run, archeryRecord(score, cs)).improved;
  assert.deepEqual([shoot(44, 3000), shoot(43, 1500), shoot(44, 3100), shoot(44, 2900), shoot(45, 4000)], [true, false, false, true, true]);
  assert.equal(challengeRecordText('archery', s.challengeRecords.archery.bestCs), '45점');
}
// 등급이 오를수록 한 발에 필요한 점수는 늘고 시간은 준다.
for (let i = 1; i < grades.length; i++) {
  const a = archery.levels[grades[i - 1]], b = archery.levels[grades[i]];
  assert.ok(b.goal / b.arrows > a.goal / a.arrows && b.goal < b.arrows * 10);
  assert.ok(b.seconds < a.seconds);
}
// 활을 당기는 동안 활을 든 손은 앞으로, 시위를 쥔 손은 뒤로 간다. 그림을 그리는 tools/hd-wear/archer.py의 손 자리와 같아야 한다.
{
  const frames = Array.from({ length: 30 }, (_, i) => archerJoints(i / 29)), end = frames.at(-1);
  for (const j of frames) for (const v of [...j.grip, ...j.nock]) assert.ok(Number.isFinite(v));
  assert.ok(end.grip[0] - end.nock[0] > 30 && frames[0].grip[0] - frames[0].nock[0] < 12);
  const painter = fs.readFileSync(path.join(__dirname, 'hd-wear/archer.py'), 'utf8').match(/def hands\(t\):[\s\S]*?return/)[0];
  const [low, raised, bow] = painter.match(/grip=mix\(mix\((\([^)]*\)),(\([^)]*\)),up\),(\([^)]*\))/).slice(1).map(v => v.match(/\d+/g).map(Number));
  const string = painter.match(/18,grip\[1\]\),(\([^)]*\))/)[1].match(/\d+/g).map(Number);
  const same = (hand, [x, y]) => { near(hand[0] * 2, x); near(hand[1] * 2, y); };
  same(frames[0].grip, low); same(archerJoints(.35).grip, raised); same(end.grip, bow); same(end.nock, string);
}
// 어림으로 바람을 읽는 플레이어(바람 보정 오차 sd, 손 오차 .06)의 성공률. 난이도를 눈으로 확인한다.
{
  const normal = () => Math.sqrt(-2 * Math.log(1 - Math.random())) * Math.cos(2 * Math.PI * Math.random());
  const rate = (level, read) => {
    let won = 0;
    for (let i = 0; i < 4000; i++) {
      const shots = [];
      while (!archeryResult(level, shots)) {
        const w = archeryWind(), k = read === null ? 0 : 1 + normal() * read;
        const p = archeryHit({ x: 0, y: 0 }, { speed: w.speed * k, angle: w.angle + normal() * read * .5 });
        const h = archeryHit({ x: -p.x + normal() * .06, y: -p.y + normal() * .06 }, w);
        shots.push(archeryScore(h));
      }
      won += archeryResult(level, shots) === 'won';
    }
    return Math.round(won / 40) + '%';
  };
  console.log('성공률(바람 무시 / 바람 어림 오차 50% / 25% / 12%)');
  for (const grade of grades) console.log(grade, [null, .5, .25, .12].map(r => rate(archery.levels[grade], r)).join(' / '));
}
console.log('archery OK');
