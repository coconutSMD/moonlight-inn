// 사용법: node tools/test-world.js   (시간대 섞기·해달 위치·카메라 배율 계산 시험)
const fs = require('fs');
const path = require('path');
const assert = require('assert');

const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const a = script.indexOf('// ===== LOGIC START =====');
const b = script.indexOf('// ===== LOGIC END =====');
const api = new Function(script.slice(a, b) + `;return {
  PHASES: typeof PHASES!=='undefined'?PHASES:undefined,
  skyMix: typeof skyMix!=='undefined'?skyMix:undefined,
  celestial: typeof celestial!=='undefined'?celestial:undefined,
  camScale: typeof camScale!=='undefined'?camScale:undefined,
  innArtSize: typeof innArtSize!=='undefined'?innArtSize:undefined,
  PUBLIC: typeof PUBLIC!=='undefined'?PUBLIC:undefined,
  NEWS: typeof NEWS!=='undefined'?NEWS:undefined,
  LATEST_NEWS: typeof LATEST_NEWS!=='undefined'?LATEST_NEWS:undefined,
  newState: typeof newState!=='undefined'?newState:undefined,
  SAVE_SEASON: typeof SAVE_SEASON!=='undefined'?SAVE_SEASON:undefined,
  innkeeperName: typeof innkeeperName!=='undefined'?innkeeperName:undefined,
  needsInnkeeper: typeof needsInnkeeper!=='undefined'?needsInnkeeper:undefined
};`)();

const near = (x, y, msg) => assert.ok(Math.abs(x - y) < 1e-3, `${msg}: ${x} != ${y}`);
const mix = (m, from, to, t) => { const r = api.skyMix(m); assert.strictEqual(r.from, from, `skyMix(${m}).from`); assert.strictEqual(r.to, to, `skyMix(${m}).to`); near(r.t, t, `skyMix(${m}).t`); };

assert.ok(api.skyMix, 'skyMix is not defined');
assert.deepStrictEqual(api.PHASES.map(p => p.start), [240, 360, 420, 660, 990, 1110, 1260]);

// 시간대 섞기 (smoothstep)
mix(960, 3, 3, 0);
mix(990, 3, 4, 0.5);
mix(1005, 3, 4, 0.84375);
mix(1020, 4, 4, 0);
mix(365, 0, 1, 0.68359375);
mix(390, 1, 1, 0);
// 밤은 자정을 넘어 이어짐
mix(1430, 6, 6, 0);
mix(10, 6, 6, 0);
mix(230, 6, 0, 0.259259);
mix(250, 6, 0, 0.740741);
mix(300, 0, 0, 0);

// 해와 달의 호
const C = api.celestial;
let s = C(360).sun; near(s.x, 0, 'sun x 06:00'); near(s.y, 0, 'sun y 06:00'); assert.ok(s.up);
s = C(735).sun; near(s.x, 0.5, 'sun x 12:15'); near(s.y, 1, 'sun y 12:15');
s = C(1110).sun; near(s.x, 1, 'sun x 18:30'); near(s.y, 0, 'sun y 18:30');
assert.strictEqual(C(1200).sun.up, false, 'sun down at 20:00');
near(C(1110).moon.x, 0, 'moon x 18:30');
let m = C(15).moon; near(m.x, 0.5, 'moon x 00:15'); near(m.y, 1, 'moon y 00:15');
near(C(360).moon.x, 1, 'moon x 06:00');
assert.strictEqual(C(720).moon.up, false, 'moon down at noon');

// 카메라 배율
near(api.camScale(1180, 820, 320, 256, 96), 0.26 * 820 / 252, 'iPad 1180x820');
near(api.camScale(1000, 750, 320, 256, 96), 0.26 * 750 / 252, 'iPad 1000x750');
near(api.camScale(844, 390, 320, 256, 96), 0.26 * 390 / 252, 'phone landscape');
near(api.camScale(1180, 820, 1600, 300, 96), 1180 * 0.84 / 1600, 'wide plot pulls back');
const big = api.innArtSize(14);
near(api.camScale(1180, 820, big.w, big.h, 96), 0.26 * 820 / 252, 'drawn building keeps level-1 scale');
assert.deepStrictEqual(api.innArtSize(1), { w: 320, h: 256 });

// 공개판(루트 index.html)은 개발판을 복사해 판 이름만 바꾼다.
if (api.PUBLIC !== undefined) {
  assert.strictEqual(api.PUBLIC, true, '루트 index.html은 공개판이어야 해요');
  assert.ok(api.NEWS.length >= 1 && api.NEWS.length <= 3, '공개판 업데이트 뉴스는 최근 세 개까지');
  assert.strictEqual(api.LATEST_NEWS, api.NEWS[0].v);
  const fresh = api.newState();
  assert.strictEqual(fresh.guestWorld.readNews, api.LATEST_NEWS, '새로 시작하면 뉴스 점이 없어야 해요');
  assert.strictEqual(fresh.season, api.SAVE_SEASON, '새 저장에 개업 이후 표시가 있어야 해요');
  // 숙박부 서명: 튜토리얼을 마친 뒤에만, 한 번만 묻는다.
  assert.strictEqual(fresh.innkeeper, '', '새 저장은 아직 서명 전');
  assert.strictEqual(api.needsInnkeeper(fresh), false, '튜토리얼 중에는 묻지 않아요');
  const done = { ...fresh, openingCue: '', guestWorld: { ...fresh.guestWorld, introduced: ['dodoring'] } };
  assert.strictEqual(api.needsInnkeeper(done), true, '튜토리얼이 끝나면 서명을 받아요');
  assert.strictEqual(api.needsInnkeeper({ ...done, innkeeper: '코코넛' }), false, '서명은 한 번만');
  assert.strictEqual(api.innkeeperName('  코코\t\t넛  '), '코코 넛');
  assert.strictEqual(api.innkeeperName('   '), '');
  assert.strictEqual(api.innkeeperName('가나다라마바사아자차카타'), '가나다라마바사아자차', '10글자까지');
  assert.strictEqual(api.innkeeperName(undefined), '');
}

console.log('world OK');
