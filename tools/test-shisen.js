// 사천성(개발판 미니게임) 규칙 시험. node tools/test-shisen.js → shisen OK
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const html = fs.readFileSync(path.join(__dirname, '../dev/index.html'), 'utf8');
const logic = html.match(/\/\/ ===== LOGIC START =====([\s\S]*?)\/\/ ===== LOGIC END =====/)[1];
const game = new Function(logic + `
  return { MINIGAMES, PLAYER_ADVENTURE_GRADES, shisenPath, shisenMove, shisenFaces, shisenDeal, shisenBoard, shisenShuffle };`)();
const { shisenPath, shisenMove, shisenFaces, shisenDeal, shisenBoard, shisenShuffle } = game;

// 작은 판을 글자로 만든다. '.'은 빈칸, 나머지 글자는 그림.
function parse(rows) {
  const cols = rows[0].length;
  return { cols, rows: rows.length, board: rows.join('').split('').map(c => c === '.' ? null : c) };
}
const at = (cols, x, y) => y * cols + x;

// 곧게 이어짐, 막힘
{
  const { cols, rows, board } = parse(['A.A', 'BCB']);
  assert.deepEqual(shisenPath(board, cols, rows, at(cols, 0, 0), at(cols, 2, 0)), [[0, 0], [2, 0]]);
  // 아래 줄 B 사이는 C가 막지만 바깥 줄로 돌아 두 번 꺾어 이어진다.
  const p = shisenPath(board, cols, rows, at(cols, 0, 1), at(cols, 2, 1));
  assert.equal(p.length, 4);
  assert.deepEqual(p[1], [0, 2]);
}
// 한 번 꺾기
{
  const { cols, rows, board } = parse(['A..', 'XX.', 'XXA']);
  assert.deepEqual(shisenPath(board, cols, rows, at(cols, 0, 0), at(cols, 2, 2)), [[0, 0], [2, 0], [2, 2]]);
}
// 세 번 꺾어야 하는 경우는 이을 수 없다.
{
  const { cols, rows, board } = parse([
    'bcdef',
    'gA.hi',
    'jkl.m',
    'no.Ap',
    'qrstu',
  ]);
  assert.equal(shisenPath(board, cols, rows, at(cols, 1, 1), at(cols, 3, 3)), null);
  assert.equal(shisenMove(board, cols, rows), null);
}
// 옆 칸은 바로 이어진다.
{
  const { cols, rows, board } = parse(['bAAc', 'defg']);
  assert.deepEqual(shisenMove(board, cols, rows), [1, 2]);
}

// 그림 나누기: 25쌍을 13종류로 → 12종류는 네 장, 1종류는 두 장
{
  const faces = shisenFaces(25, 13);
  assert.equal(faces.length, 50);
  const counts = new Map();
  for (const f of faces) counts.set(f, (counts.get(f) || 0) + 1);
  assert.equal(counts.size, 13);
  assert.ok([...counts.values()].every(n => n % 2 === 0));
}
// 홀수 장이면 판을 만들지 않는다.
assert.equal(shisenDeal(2, 2, [0, 1, 2], [0, 0, 1]), null);
assert.equal(shisenDeal(2, 2, [0, 1, 2, 3], [0, 0, 0, 1]), null);

// 등급별 판은 끝까지 풀 수 있고, 아무렇게나 없애다 막혀도 섞으면 다시 풀린다.
const shisen = game.MINIGAMES.find(g => g.id === 'shisen');
assert.ok(shisen, '사천성이 MINIGAMES에 있어야 해요');
// 영웅은 화면 높이에 관계없이 30쌍을 맞춘다.
assert.deepEqual(shisen.levels.영웅, {cols:12, rows:5, kinds:20, seconds:60, miss:4, shuffle:10});
// 첫 시도에서 마지막 짝을 놓지 못해도 같은 종류와 수로 다시 만든다.
{
  const hero = shisen.levels.영웅, count = hero.cols * hero.rows;
  const cells = [...Array(count).keys()], faces = shisenFaces(count / 2, hero.kinds);
  let calls = 0;
  assert.equal(shisenDeal(hero.cols, hero.rows, cells, faces, () => { calls++; return 0.5; }), null);
  const board = shisenBoard(hero, () => calls-- > 0 ? 0.5 : 0);
  assert.deepEqual(board.slice().sort(), faces.slice().sort());
  assert.ok(shisenMove(board, hero.cols, hero.rows));
}
const grades = [...game.PLAYER_ADVENTURE_GRADES, '영웅'];
const shapes = grades.map(grade => [grade, shisen.levels[grade]]);
for (const [grade, cols] of [['레어',10], ['고급',13], ['영웅',15]]) {
  shapes.push([grade + ' 눕힘', { ...shisen.levels[grade], cols, rows: 4 }]);
}
for (const [grade, level] of shapes) {
  assert.ok(level, grade + ' 난이도');
  assert.ok(level.kinds <= 24, '작물 그림은 24종류뿐이에요');
  assert.ok(level.seconds > 0 && level.miss >= 0 && level.shuffle > 0, grade + ' 시간·벌칙');
  let shuffles = 0, adjacent = 0;
  for (let round = 0; round < 40; round++) {
    const board = shisenBoard(level);
    assert.ok(board, grade + ' 판 만들기');
    assert.equal(board.filter(f => f != null).length, level.cols * level.rows);
    board.forEach((f, i) => { if (f != null && (i + 1) % level.cols && board[i + 1] === f) adjacent++; if (f != null && board[i + level.cols] === f) adjacent++; });
    // 플레이어처럼 이어지는 짝 중 아무거나 고른다.
    let b = board, guard = 0;
    while (b.some(f => f != null)) {
      assert.ok(++guard < 500, '끝나지 않음');
      const moves = [];
      b.forEach((f, i) => {
        if (f == null) return;
        for (let j = i + 1; j < b.length; j++)
          if (b[j] === f && shisenPath(b, level.cols, level.rows, i, j)) moves.push([i, j]);
      });
      if (!moves.length) {
        shuffles++;
        const before = b.filter(f => f != null).sort().join();
        b = shisenShuffle(b, level.cols, level.rows);
        // 섞어도 패의 자리와 그림 묶음은 그대로다.
        assert.equal(b.filter(f => f != null).sort().join(), before);
        assert.ok(shisenMove(b, level.cols, level.rows), '섞은 판에는 이을 짝이 있어야 해요');
        continue;
      }
      const [i, j] = moves[Math.floor(Math.random() * moves.length)];
      b = b.slice(); b[i] = b[j] = null;
    }
  }
  console.log(grade, level.cols + '×' + level.rows, '아무렇게나 40판 중 섞기', shuffles + '번', '처음 판의 옆 칸 짝 평균', (adjacent / 40).toFixed(1));
}
// 등급이 오를수록 한 쌍에 주는 시간은 줄고 벌칙은 늘거나 같다.
{
  const lv = grades.map(g => shisen.levels[g]);
  for (let i = 1; i < lv.length; i++) {
    const per = l => l.seconds / (l.cols * l.rows / 2);
    assert.ok(per(lv[i]) <= per(lv[i - 1]), '한 쌍당 시간');
    assert.ok(lv[i].miss >= lv[i - 1].miss && lv[i].shuffle >= lv[i - 1].shuffle, '벌칙');
  }
}
console.log('shisen OK');
