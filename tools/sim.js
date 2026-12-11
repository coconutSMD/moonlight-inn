// 사용법: node tools/sim.js --check   (공개판·개발판 문법 확인)
//        node tools/sim.js 8          (공개판 풍경의 8시간 변화 확인)
const fs = require('fs');
const path = require('path');

const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const m = html.match(/<script>([\s\S]*?)<\/script>/);
if (!m) { console.error('script 구역을 찾지 못했어요'); process.exit(1); }
const script = m[1];

if (process.argv[2] === '--check') {
  // 공개판(index.html)과 개발판(dev/index.html)의 스크립트 전체(LOGIC·UI 구역)를 모두 검사한다.
  let failed = false;
  for (const file of ['index.html', path.join('dev', 'index.html')]) {
    const src = fs.readFileSync(path.join(__dirname, '..', file), 'utf8').match(/<script>([\s\S]*?)<\/script>/);
    if (!src) { console.error(file + ': script 구역을 찾지 못했어요'); failed = true; continue; }
    try { new Function(src[1]); console.log(file + ' 문법 OK'); }
    catch (e) { console.error(file + ' 문법 오류:', e.message); failed = true; }
  }
  // 그림 보관함(서비스 워커)도 문법을 확인한다.
  for (const file of ['sw.js', path.join('dev', 'sw.js')]) {
    const full = path.join(__dirname, '..', file);
    // 공개판 sw.js는 그림 보관함이 들어간 공개판부터 있다.
    if (!fs.existsSync(full)) { if (file === 'sw.js') continue; console.error(file + ': 파일이 없어요'); failed = true; continue; }
    try { new Function(fs.readFileSync(full, 'utf8')); console.log(file + ' 문법 OK'); }
    catch (e) { console.error(file + ' 문법 오류:', e.message); failed = true; }
  }
  process.exit(failed ? 1 : 0);
}

const a = script.indexOf('// ===== LOGIC START =====');
const b = script.indexOf('// ===== LOGIC END =====');
if (a < 0 || b < 0) { console.error('LOGIC 구역 표시를 찾지 못했어요'); process.exit(1); }

const assert = require('node:assert/strict');
const { skyMix, celestial, PHASES } = new Function(script.slice(a,b) + ';return {skyMix,celestial,PHASES}')();
const hours = Number(process.argv[2] || 8);
assert.ok(Number.isFinite(hours) && hours > 0);
const seen = new Set();
for (let elapsed = 0; elapsed <= hours * 60; elapsed++) {
  const minute = (18 * 60 + elapsed) % 1440;
  const mix = skyMix(minute);
  assert.ok(PHASES[mix.from] && PHASES[mix.to] && mix.t >= 0 && mix.t <= 1);
  seen.add(PHASES[mix.to].name);
  const {sun, moon} = celestial(minute);
  assert.ok(sun.up || moon.up);
  for (const body of [sun, moon]) {
    assert.ok(body.x >= 0 && body.x <= 1 && body.y >= 0 && body.y <= 1);
  }
}
console.log(hours + '시간 풍경 확인: ' + [...seen].join(', '));
