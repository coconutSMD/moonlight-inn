// 공개판 1.10부터 도박꾼은 오지 않고 컵 찾기는 카지노에서 한다. 판돈 정산과 환불은 함께 쓰므로 방문을 켜고 시험한다.
// 도박꾼: 방문 일정, 판돈 정산, 저장 복원과 컵 찾기 규칙 시험. node tools/test-gambler.js → gambler OK
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const html = fs.readFileSync(path.join(__dirname, '../index.html'), 'utf8');
const logic = html.match(/\/\/ ===== LOGIC START =====([\s\S]*?)\/\/ ===== LOGIC END =====/)[1];
const { GAMBLER, MINIGAMES, bowlsPlan, newState, normalize, gamblerSchedule, gamblerPot, startGambler, settleGambler, takeGamblerPot, gamblerFrom } = new Function(logic.replace('let gamblerVisits=false;', 'let gamblerVisits=true;') +
  '\nreturn { GAMBLER, MINIGAMES, bowlsPlan, newState, normalize, gamblerSchedule, gamblerPot, startGambler, settleGambler, takeGamblerPot, gamblerFrom };')();

const MIN = 60000, T = 1797000000000;
const inn = (gold = 5000, gambler = { firstVisitAt: T, played: 0, run: null }) => Object.assign(newState(), { inn: 8, openingCue: '', gold, gambler });

// 도박꾼 게임은 모험·챌린지·랭킹에 나오지 않는다.
assert.ok(!MINIGAMES.some(g => GAMBLER.games.some(x => x.id === g.id)));

// 3시간마다 와서 30분 머문다. 도전한 뒤에도 일정은 그대로다.
for (const played of [0, T, T + 180 * MIN]) {
  const s = inn(5000, { firstVisitAt: T, played, run: null });
  for (const [at, visit, next] of [[180, 180, 0], [209.9, 180, 0], [210, 0, 360], [359.9, 0, 360], [360, 360, 0], [180 * 9 + 5, 180 * 9, 0]])
    assert.deepEqual(gamblerSchedule(s, T + at * MIN), { visit: visit && T + visit * MIN, nextVisit: next && T + next * MIN }, at + '분');
}
// 기기 시계를 되돌려도 이미 도전한 방문이 다시 열리지 않는다.
assert.equal(gamblerSchedule(inn(5000, { firstVisitAt: T, played: T + 180 * MIN, run: null }), T + 5 * MIN).visit, 0);

// 이길수록 두 배, 세 번 이기면 바로 지급, 지면 모두 잃는다. 방문마다 한 번만 도전한다.
assert.deepEqual([0, 1, 2, 3].map(gamblerPot), [500, 1000, 2000, 4000]);
for (const [wins, take, gold] of [[0, false, 4500], [1, true, 5500], [2, true, 6500], [2, false, 4500], [3, false, 8500]]) {
  const s = inn(), earned = s.stats.earned;
  assert.ok(startGambler(s, T, 'bowls'));
  assert.equal(s.gold, 4500);
  for (let i = 1; i <= wins; i++) assert.equal(settleGambler(s, true), gamblerPot(i));
  if (take) assert.equal(takeGamblerPot(s), gamblerPot(wins));
  else if (wins < 3) assert.equal(settleGambler(s, false), 0);
  assert.equal(s.gold, gold);
  assert.equal(s.stats.earned - earned, Math.max(0, gold - 5000));
  assert.equal(s.gambler.run, null);
  assert.equal(takeGamblerPot(s), 0, '두 번 받을 수 없어요');
  assert.equal(settleGambler(s, true), 0, '끝난 판을 다시 이길 수 없어요');
  assert.equal(startGambler(s, T + 29 * MIN, 'bowls'), false, '같은 방문에 두 번 도전할 수 없어요');
  assert.ok(startGambler(s, T + 180 * MIN, 'bowls'));
}
// 도전할 수 없는 때
assert.equal(startGambler(inn(499), T, 'bowls'), false);
assert.equal(startGambler(inn(), T + 40 * MIN, 'bowls'), false);
assert.equal(startGambler(inn(), T, 'dice'), false);
assert.equal(startGambler(Object.assign(inn(), { inn: 7 }), T, 'bowls'), false);

// 저장: 옛 기록은 빈 값으로 채우고, 하던 판은 그대로, 잘못된 값은 버린다.
const saved = s => normalize(JSON.parse(JSON.stringify(s))).gambler;
const old = inn(); delete old.gambler;
assert.deepEqual(saved(old), { firstVisitAt: 0, played: 0, run: null });
const mid = inn(); startGambler(mid, T, 'bowls'); settleGambler(mid, true);
assert.deepEqual(saved(mid), { firstVisitAt: T, played: T, run: { game: 'bowls', wins: 1 } });
for (const run of [{ game: 'bowls', wins: 3 }, { game: 'bowls', wins: -1 }, { game: 'bowls', wins: 1.5 }, { game: 'dice', wins: 0 }, 'x'])
  assert.equal(gamblerFrom({ run }, 8).run, null);
assert.deepEqual(gamblerFrom(mid.gambler, 7), { firstVisitAt: 0, played: 0, run: null });

// 컵 찾기: 판이 오를수록 어려워진다.
let harder = null;
for (const [stage, level] of GAMBLER.games.find(g => g.id === 'bowls').stages.entries()) {
  const n = level.cols * level.rows, name = stage + 1 + '판';
  let stayed = 0, moved = 0, total = 0;
  for (let i = 0; i < 400; i++) {
    const plan = bowlsPlan(level);
    assert.equal(plan.steps.length, level.steps);
    let at = [...Array(n).keys()], before = -1;
    for (const step of plan.steps) {
      // 컵은 있던 칸에서 떠나고, 두 컵이 한 칸에 놓이지 않으며, 바로 이웃한 칸으로만 간다.
      step.forEach((m, b) => {
        assert.equal(m.from, at[b]);
        const dx = Math.abs(m.from % level.cols - m.to % level.cols), dy = Math.abs(Math.floor(m.from / level.cols) - Math.floor(m.to / level.cols));
        assert.ok(dx <= 1 && dy <= 1);
        if (m.from !== m.to) moved++;
        // 자리를 맞바꾸는 두 컵은 같은 쪽 값으로 휘어 서로 반대편으로 비켜 간다.
        const other = step.find(o => o.from === m.to);
        if (other.to === m.from && m.from !== m.to) assert.ok(m.bend !== 0 && m.bend === other.bend);
      });
      assert.equal(new Set(step.map(m => m.to)).size, n);
      const { from, to } = step[plan.hidden];
      if (from !== to) { assert.notEqual(to, before, '손님 컵이 방금 있던 칸으로 되돌아가면 안 돼요'); before = from; }
      at = step.map(m => m.to);
      total += n;
    }
    assert.deepEqual(plan.end, at);
    if (at[plan.hidden] === plan.hidden) stayed++;
  }
  assert.ok(stayed < 120, name + ' 제자리로 끝나는 판이 너무 많아요');
  // 판이 오를수록 컵이 늘고 빨라지며 고르는 시간이 준다.
  if (harder) assert.ok(n >= harder.n && level.stepMs < harder.ms && level.seconds < harder.sec, name);
  harder = { n, ms: level.stepMs, sec: level.seconds };
  console.log(name, level.cols + '×' + level.rows, '섞는 시간', (level.steps * level.stepMs / 1000).toFixed(1) + '초',
    '한 번에 움직인 비율', (moved / total * 100).toFixed(0) + '%', '제자리로 끝난 판', (stayed / 4).toFixed(0) + '%');
}
console.log('gambler OK');
