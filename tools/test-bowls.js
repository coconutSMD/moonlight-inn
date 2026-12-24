// 그릇 찾기(개발판 미니게임) 규칙 시험. node tools/test-bowls.js → bowls OK
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const html = fs.readFileSync(path.join(__dirname, '../dev/index.html'), 'utf8');
const logic = html.match(/\/\/ ===== LOGIC START =====([\s\S]*?)\/\/ ===== LOGIC END =====/)[1];
const { MINIGAMES, PLAYER_ADVENTURE_GRADES, bowlsRound, bowlsPlan, minigameLives } = new Function(logic +
  '\nreturn { MINIGAMES, PLAYER_ADVENTURE_GRADES, bowlsRound, bowlsPlan, minigameLives };')();

const game = MINIGAMES.find(g => g.id === 'bowls');
assert.ok(game, '그릇 찾기가 MINIGAMES에 있어야 해요');
const grades = [...PLAYER_ADVENTURE_GRADES, '영웅'];
let harder = null;
for (const grade of grades) {
  const level = game.levels[grade], n = level.cols * level.rows;
  assert.ok(minigameLives(game, grade) > 0);
  const [first, , final] = [0, 1, 2].map(r => bowlsRound(level, r, game.rounds));
  assert.deepEqual([first.steps, final.steps], level.steps);
  assert.deepEqual([first.stepMs, final.stepMs], level.stepMs);
  let stayed = 0, moved = 0, total = 0;
  for (let i = 0; i < 400; i++) {
    const now = bowlsRound(level, i % 3, game.rounds), plan = bowlsPlan(now);
    assert.equal(plan.steps.length, now.steps);
    let at = [...Array(n).keys()], before = -1;
    for (const step of plan.steps) {
      // 그릇은 있던 칸에서 떠나고, 두 그릇이 한 칸에 놓이지 않으며, 바로 이웃한 칸으로만 간다.
      step.forEach((m, b) => {
        assert.equal(m.from, at[b]);
        const dx = Math.abs(m.from % level.cols - m.to % level.cols), dy = Math.abs(Math.floor(m.from / level.cols) - Math.floor(m.to / level.cols));
        assert.ok(dx <= 1 && dy <= 1);
        if (m.from !== m.to) moved++;
        // 자리를 맞바꾸는 두 그릇은 같은 쪽 값으로 휘어 서로 반대편으로 비켜 간다.
        const other = step.find(o => o.from === m.to);
        if (other.to === m.from && m.from !== m.to) assert.ok(m.bend !== 0 && m.bend === other.bend);
      });
      assert.equal(new Set(step.map(m => m.to)).size, n);
      const { from, to } = step[plan.hidden];
      if (from !== to) { assert.notEqual(to, before, '손님 그릇이 방금 있던 칸으로 되돌아가면 안 돼요'); before = from; }
      at = step.map(m => m.to);
      total += n;
    }
    assert.deepEqual(plan.end, at);
    if (at[plan.hidden] === plan.hidden) stayed++;
  }
  assert.ok(stayed < 120, grade + ' 제자리로 끝나는 판이 너무 많아요');
  // 등급이 오를수록 그릇이 늘고 빨라지며 고르는 시간이 준다.
  if (harder) assert.ok(n >= harder.n && level.stepMs[0] < harder.ms && level.seconds < harder.sec, grade);
  harder = { n, ms: level.stepMs[0], sec: level.seconds };
  console.log(grade, level.cols + '×' + level.rows, '섞는 시간', [first, final].map(r => (r.steps * r.stepMs / 1000).toFixed(1) + '초').join('→'),
    '한 번에 움직인 비율', (moved / total * 100).toFixed(0) + '%', '제자리로 끝난 판', (stayed / 4).toFixed(0) + '%');
}
console.log('bowls OK');
