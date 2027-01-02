// 카트 경주(미니게임) 규칙 시험. node tools/test-kart.js → kart OK
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const Race = require('../dev/lib/kart/race-logic.js');

const html = fs.readFileSync(path.join(__dirname, '../dev/index.html'), 'utf8');
const logic = html.match(/\/\/ ===== LOGIC START =====([\s\S]*?)\/\/ ===== LOGIC END =====/)[1];
const game = new Function(logic + `
  return { MINIGAMES, PLAYER_ADVENTURE_GRADES, newState, normalize, startPlayerAdventure, recordChallenge, challengeRecordText,
    KART_KEYS, savedKartKeys, bindKartKey, kartKeyMap, kartKeyNames,
    KART_PADS, KART_PAD_SIZE, savedKartPads, kartPadSpot, moveKartPad, flipKartPads };`)();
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
// 부스터를 쓰는 중에 생긴 순간 부스터는 부스터가 끝날 때까지 남아 있다가, 끝난 뒤 평소처럼 잠깐 쓸 수 있다.
for (const kind of ['boost', 'start']) {
  const kept = () => running({ [kind]: 1.5, minis: 1, window: TUNE.miniWindow }), late = 1.5 + TUNE.miniWindow;
  const used = kept();
  assert.equal(run(used, 1.45, {}).minis, 1, kind + ' 중에 순간 부스터가 사라졌다');
  run(used, .3, i => ({ gasTap: i === 20 }));
  assert.ok(used.kart.mini > 0 && used.kart.minis === 0, kind + '가 끝났는데 남겨 둔 순간 부스터가 나오지 않는다');
  assert.equal(run(kept(), late - .1, {}).minis, 1);
  assert.equal(run(kept(), late + .1, {}).minis, 0, '부스터가 끝난 뒤에도 순간 부스터가 계속 남는다');
}
// 부스터 중에 역방향으로 넘겨도 남겨 둔 순간 부스터는 그대로다. 벽에 세게 부딪히면 부스터 중이라도 잃는다.
{
  const { x, z } = pointAt(track, -7, -6), race = running({ x, z, boost: 3, minis: 1, window: TUNE.miniWindow });
  run(race, .3, i => ({ steer: 1, drift: true, driftTap: i === 0 }));
  run(race, .55, i => ({ steer: -1, drift: true, driftTap: i === 0 }));
  assert.ok(race.kart.events.includes('flip'), '역방향으로 넘기지 못했다');
  assert.equal(race.kart.minis, 1, '역방향으로 넘기자 남겨 둔 순간 부스터가 사라졌다');
  const crash = running({ boost: 3, minis: 1, window: TUNE.miniWindow, a: pointAt(track, 0).a + 1.2 });
  crash.kart.way = crash.kart.a;
  for (let i = 0; i < 2 / STEP && !crash.kart.events.some(e => e === 'hit' || e === 'lose'); i++) stepRace(crash, HANDS_OFF, STEP);
  assert.ok(crash.kart.events.includes('lose') && crash.kart.minis === 0);
}
// 부스터가 끝나 남겨 둔 순간 부스터를 쓸 수 있게 되면 한 번 알려 준다.
{
  const race = running({ boost: .5, minis: 1, window: TUNE.miniWindow }), told = [];
  for (let i = 0; i < 1 / STEP; i++) {
    stepRace(race, HANDS_OFF, STEP);
    if (race.kart.events.splice(0).includes('window')) told.push(race.kart.boost);
  }
  assert.deepEqual(told, [0]);
}
// 버튼을 뗀 뒤: 살짝 누른 드리프트는 방향키를 계속 누르고 있어도 곧 끝난다. 깊게 꺾은 드리프트는 1초 안팎 더 미끄러지다가(끌기) 저절로 풀린다.
// 어느 쪽이든 방향키만으로 끝없이 이어지지는 않는다.
const pressed = (seconds, more = {}) => {
  const { x, z } = pointAt(track, -7, -6), race = running({ x, z, ...more });
  run(race, seconds, i => ({ steer: 1, drift: true, driftTap: i === 0 }));
  assert.ok(race.kart.drifting, `${seconds}초 눌렀는데 드리프트가 걸리지 않았다`);
  race.kart.events.length = 0;
  return race;
};
const WAYS = [{}, { boost: 3, v: TUNE.boostSpeed }];
for (const more of WAYS) for (const steer of [0, 1]) {
  for (const seconds of [.08, .16, .24]) {
    const race = pressed(seconds, more);
    run(race, .62, { steer });
    assert.ok(!race.kart.drifting && !race.kart.events.includes('drag'), `${seconds}초 누르고 뗀 드리프트가 이어진다`);
  }
  for (const seconds of [.42, .6]) {
    const race = pressed(seconds, more);
    let time = 0, deepest = 0;
    // 길가에 부딪히지 않도록 늘 길 가운데에서 잰다
    while (race.kart.drifting && time < 3) {
      const p = pointAt(track, race.kart.prog);
      Object.assign(race.kart, { x: p.x, z: p.z });
      run(race, STEP, { steer });
      time += STEP;
      deepest = Math.max(deepest, race.kart.slip);
    }
    assert.ok(time > .7 && time < (steer ? 1.6 : 1.35), `깊게 꺾은 드리프트가 뗀 뒤 ${time.toFixed(2)}초 이어졌다`);
    assert.ok(deepest > TUNE.dragAngle && race.kart.events.includes('techDrag') && race.kart.minis === 1);
  }
}
// 끌기 중에 반대로 꺾으면 더 빨리 끝나고, 같은 방향으로 한 번 더 누르면 더 돌며 이어진다(연속 끌기).
for (const more of WAYS) {
  const length = (from, to, input) => {
    const race = pressed(.42, more), start = race.kart.a;
    let time = 0;
    while (race.kart.drifting && time < 4) {
      const p = pointAt(track, race.kart.prog);
      Object.assign(race.kart, { x: p.x, z: p.z });
      run(race, STEP, time >= from && time < to ? { ...input, driftTap: input.drift && time < from + STEP } : {});
      time += STEP;
    }
    return { time, turn: Race.wrap(race.kart.a - start), names: race.kart.events };
  };
  const alone = length(9, 9, {}), back = length(.2, 9, { steer: -1 }), again = length(.4, .6, { steer: 1, drift: true });
  assert.ok(back.time < alone.time - .2, `반대로 꺾어도 ${back.time.toFixed(2)}초 이어졌다`);
  assert.ok(again.time > alone.time + .3 && again.names.includes('techDrags'), `한 번 더 눌러도 ${again.time.toFixed(2)}초에 끝났다`);
}
// 화면의 각도 눈금에서 금색이 시작하는 곳은 끌기가 되는 각도와 같다.
{
  const page = {};
  new Function('window', fs.readFileSync(path.join(__dirname, '../dev/lib/kart/race-hud.js'), 'utf8'))(page);
  assert.equal(page.KartHud.LEAN.line, Math.round(TUNE.dragAngle * 180 / Math.PI));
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
      Object.assign(s, { inn: 3, boardBuilt: true, keeper: { ...s.keeper, lv: 40, hp: 60, hpUps: '21'.repeat(19)+'2' } });
      const run = game.startPlayerAdventure(s, '고급', null, closed);
      if (run) seen.add(run.gameId);
    }
  }
  assert.deepEqual([...picked].sort(), game.MINIGAMES.map(m => m.id).sort());
  assert.deepEqual([...rest].sort(), game.MINIGAMES.map(m => m.id).filter(id => id !== 'kart').sort());
}
// 운전 키는 설정에서 바꿀 수 있다. 어떤 순서로 바꿔도 모든 동작에 키가 남고, 한 키가 두 가지 일을 하지 않는다.
{
  const { KART_KEYS, savedKartKeys, bindKartKey, kartKeyMap, kartKeyNames } = game, base = savedKartKeys();
  const bind = (keys, id, code) => {
    const before = JSON.stringify(keys), result = bindKartKey(keys, id, code);
    assert.equal(JSON.stringify(keys), before, '받은 키 목록은 고치지 않는다');
    return result;
  };
  const sound = keys => {
    const codes = Object.values(keys).flat();
    assert.deepEqual(Object.keys(keys), KART_KEYS.map(k => k.id));
    assert.ok(Object.values(keys).every(list => list.length) && new Set(codes).size === codes.length, JSON.stringify(keys));
    assert.ok(!(codes.some(c => c.startsWith('Control')) && codes.some(c => /^(Key[NTW]|Page)/.test(c))), 'Ctrl+W는 창을 닫는다');
    assert.ok(!(codes.some(c => c.startsWith('Shift')) && codes.some(c => /^Numpad(\d|Decimal)$/.test(c))), 'Shift를 누른 채 숫자판을 누르면 Shift가 풀린다');
  };
  // 처음 키는 예전과 같다.
  assert.deepEqual(kartKeyMap(base), { ArrowUp: 'gas', ArrowDown: 'brake', ArrowLeft: 'left', ArrowRight: 'right', ShiftLeft: 'drift', ShiftRight: 'drift', KeyZ: 'drift',
    ControlLeft: 'boost', ControlRight: 'boost', Space: 'boost', KeyR: 'rescue' });
  assert.deepEqual(KART_KEYS.map(k => kartKeyNames(base[k.id]).join(' ')), ['↑', '↓', '←', '→', 'Shift Z', 'Ctrl Space', 'R']);
  assert.deepEqual(kartKeyNames(['ShiftLeft', 'Numpad4', 'Digit4', 'Semicolon']), ['왼쪽 Shift', '숫자판 4', '4', ';']);
  // 새 키는 그 동작의 예전 키를 모두 대신한다.
  assert.deepEqual(bind(base, 'rescue', 'KeyQ').keys, { ...base, rescue: ['KeyQ'] });
  // 다른 동작이 쓰던 키: 그 동작에 다른 키가 남으면 빼기만 하고, 하나뿐이면 서로 바꾼다.
  assert.deepEqual(bind(base, 'rescue', 'KeyZ').keys, { ...base, drift: ['ShiftLeft', 'ShiftRight'], rescue: ['KeyZ'] });
  assert.deepEqual(bind(base, 'gas', 'ArrowDown').keys, { ...base, gas: ['ArrowDown'], brake: ['ArrowUp'] });
  // 이미 그 동작의 키면 그대로 둔다.
  assert.deepEqual(bind(base, 'drift', 'ShiftLeft').keys, base);
  // WASD로 바꾸면 Ctrl+W로 창이 닫히지 않게 Ctrl을 빼고 알린다.
  const w = bind(base, 'gas', 'KeyW');
  assert.deepEqual([w.keys.gas, w.keys.boost, !!w.note, w.error], [['KeyW'], ['Space'], true, undefined]);
  assert.ok(bind(w.keys, 'boost', 'ControlLeft').error);
  // Ctrl만 쓰는 동작이 있으면 Ctrl을 뺄 수 없으니 W를 받지 않는다.
  assert.ok(bind(bind(base, 'brake', 'ControlLeft').keys, 'gas', 'KeyW').error);
  const pad = bind(base, 'left', 'Numpad4');
  assert.deepEqual([pad.keys.left, pad.keys.drift, !!pad.note], [['Numpad4'], ['KeyZ'], true]);
  for (const code of ['Escape', 'Tab', 'AltLeft', 'MetaLeft', 'F5', 'CapsLock', 'Lang1', '', 'constructor']) assert.ok(bind(base, 'gas', code).error, code);
  // 아무렇게나 300번씩 바꿔도 규칙이 깨지지 않고, 저장했다가 다시 읽어도 같다.
  const codes = ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ShiftLeft', 'ShiftRight', 'ControlLeft', 'ControlRight', 'Space', 'Enter', 'KeyW', 'KeyA', 'KeyS', 'KeyD', 'KeyT', 'KeyZ', 'KeyR', 'PageUp', 'Numpad4', 'Numpad6', 'NumpadEnter'];
  let seed = 7;
  const roll = n => (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) % n;
  for (let round = 0; round < 40; round++) for (let keys = base, i = 0; i < 300; i++) {
    const id = KART_KEYS[roll(KART_KEYS.length)].id, code = codes[roll(codes.length)], result = bind(keys, id, code);
    if (result.error) continue;
    keys = result.keys; sound(keys);
    assert.ok(keys[id].includes(code));
    assert.deepEqual(savedKartKeys(JSON.parse(JSON.stringify(keys))), keys);
  }
  // 깨진 기록은 처음 키로 돌린다.
  for (const bad of [null, [], 'x', { gas: ['ArrowUp'] }, { ...base, gas: [] }, { ...base, gas: 'KeyW' }, { ...base, gas: ['F5'] }, { ...base, gas: ['ArrowDown'] }, { ...base, gas: [3] }])
    assert.deepEqual(savedKartKeys(bad), base);
}
// 화면 버튼은 설정에서 옮기고 크기를 바꾼다. 어디로 끌어도 놀이 칸 안에 남고, 다시 읽어도 같은 자리다.
{
  const { KART_PADS, KART_PAD_SIZE, savedKartPads, kartPadSpot, moveKartPad, flipKartPads } = game, room = { width: 210, height: 92 };
  const hud = fs.readFileSync(path.join(__dirname, '../dev/lib/kart/race-hud.js'), 'utf8');
  // 처음 자리는 화면 판의 모양과 같다.
  for (const { id, x, y, w, h } of KART_PADS) {
    const rule = hud.match(new RegExp('\\n\\.kt-' + id + '\\{([^}]*)\\}'))[1], of = name => Number(rule.match(new RegExp('(?:^|;)' + name + ':[^;]*?\\*([\\d.]+)\\)'))?.[1]);
    const tall = of('--ph') || of('--pw');
    assert.deepEqual([w, h, x, y], [of('--pw'), tall, x < 0 ? -(of('right') + w / 2) : of('left') + w / 2, of('bottom') + h / 2], id);
  }
  assert.deepEqual(savedKartPads(), {});
  const inside = pads => {
    for (const { id, w, h } of KART_PADS) {
      const spot = kartPadSpot(pads, id), left = spot.x < 0 ? room.width + spot.x : spot.x, k = spot.size / 200;
      assert.ok(left - w * k >= -.3 && left + w * k <= room.width + .3 && spot.y - h * k >= -.3 && spot.y + h * k <= room.height + .3, id + JSON.stringify(spot));
      assert.ok(Math.abs(spot.x) <= room.width / 2);
    }
  };
  inside({});
  // 가까운 쪽 끝에서 재므로 폭이 다른 화면에서도 끝에 붙은 버튼은 끝에 남는다.
  assert.deepEqual(moveKartPad({}, 'drift', { left: 40, up: 30, size: 100 }, room), { drift: { x: 40, y: 30, size: 100 } });
  assert.deepEqual(moveKartPad({}, 'drift', { left: 180, up: 30, size: 100 }, room), { drift: { x: -30, y: 30, size: 100 } });
  const before = { back: { x: 50, y: 50, size: 90 } }, copy = JSON.stringify(before);
  assert.deepEqual(Object.keys(moveKartPad(before, 'quick', { left: -99, up: 999, size: 140 }, room)).sort(), ['back', 'quick']);
  assert.equal(JSON.stringify(before), copy, '받은 자리는 고치지 않는다');
  let seed = 11;
  const roll = n => (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) % n;
  for (let pads = {}, i = 0; i < 3000; i++) {
    const size = KART_PAD_SIZE.min + roll(15) * KART_PAD_SIZE.step;
    pads = roll(9) ? moveKartPad(pads, KART_PADS[roll(KART_PADS.length)].id, { left: roll(400) - 100, up: roll(300) - 100, size }, room) : flipKartPads(pads);
    inside(pads);
    assert.deepEqual(savedKartPads(JSON.parse(JSON.stringify(pads))), pads);
  }
  // 좌우를 두 번 바꾸면 제자리다.
  for (const { id } of KART_PADS) assert.deepEqual(flipKartPads(flipKartPads({}))[id], kartPadSpot({}, id));
  // 깨진 버튼만 처음 자리로 돌린다.
  assert.deepEqual(savedKartPads({ drift: { x: 40, y: 30, size: 999 }, boost: { x: 'a', y: 1, size: 100 }, back: { x: 0, y: 3, size: 100 }, quick: null, wheel: { x: 30, y: -5, size: 100 }, nope: { x: 1, y: 1, size: 100 } }),
    { drift: { x: 40, y: 30, size: KART_PAD_SIZE.max } });
  for (const bad of [null, [], 'x', 3]) assert.deepEqual(savedKartPads(bad), {});
}
// 카트를 할 때 불러오는 파일은 폴더에 있는 것과 같다. 공개판에도 같은 파일과 실행 코드가 남아야 한다.
{
  const folder = path.join(__dirname, '../dev/lib/kart');
  const listed = [...html.match(/const KART_LIBS=\[([\s\S]*?)\];/)[1].matchAll(/lib\/kart\/([\w.-]+\.js)\?h=/g)].map(m => m[1]);
  assert.deepEqual([...listed].sort(), fs.readdirSync(folder).filter(name => name.endsWith('.js')).sort());
  const shared = html.replace(/^\s*\/\* DEV_ONLY_START \*\/$[\s\S]*?^\s*\/\* DEV_ONLY_END \*\/$/gm, '');
  assert.match(shared, /id:'kart'/);
  assert.match(shared, /function playKart\(run\)/);
  assert.ok(shared.includes('lib/kart/') && shared.includes('createKartGame'));
}
console.log('kart OK');
