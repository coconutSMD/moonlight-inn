// 사용법: node tools/sim.js --check   (문법 확인)
//        node tools/sim.js 8          (8시간 자동 플레이 시뮬레이션)
const fs = require('fs');
const path = require('path');

const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const m = html.match(/<script>([\s\S]*?)<\/script>/);
if (!m) { console.error('script 구역을 찾지 못했어요'); process.exit(1); }
const script = m[1];

if (process.argv[2] === '--check') {
  try { new Function(script); console.log('문법 OK'); }
  catch (e) { console.error('문법 오류:', e.message); process.exit(1); }
  process.exit(0);
}

const a = script.indexOf('// ===== LOGIC START =====');
const b = script.indexOf('// ===== LOGIC END =====');
if (a < 0 || b < 0) { console.error('LOGIC 구역 표시를 찾지 못했어요'); process.exit(1); }

const api = new Function(script.slice(a, b) + `;return {
  get state(){return state}, set state(v){state=v},
  newState, ensureParties, advance, upgradeInn, canUpgrade, recruit, recruitCost,
  autoFill, innCost, exportCode, importCode, tipMult, spawnInterval
};`)();

api.state = api.newState();
api.ensureParties();
const s = () => api.state;
const refill = () => { s().parties.forEach((p, i) => { if (!p.running) api.autoFill(i); }); };
refill();

const hours = Number(process.argv[2] || 8);
const H = 3600;
const rows = [];
for (let sec = 1; sec <= hours * H; sec++) {
  api.advance(1000, true);
  if (sec % 20 === 0) {
    let acted = true, guard = 0;
    while (acted && guard++ < 50) {
      acted = false;
      if (api.canUpgrade()) { api.upgradeInn(); acted = true; }
      else if (s().gold > api.recruitCost() * 2.5) { if (api.recruit()) acted = true; }
    }
    refill();
  }
  if (sec % 1800 === 0) {
    const st = s();
    rows.push(
      (sec / H).toFixed(1) + '시간 | 여관 Lv ' + st.inn +
      ' | 골드 ' + Math.round(st.gold) + ' | 식량 ' + Math.round(st.food) +
      ' | 영웅 ' + Object.keys(st.heroes).length +
      ' | 최고 레벨 ' + Math.max.apply(null, Object.values(st.heroes).map(h => h.lv)) +
      ' | 유물 ' + st.relics.length + ' | 손님 ' + st.stats.guests
    );
  }
}
console.log(rows.join('\n'));

const code = api.exportCode();
console.log('백업 코드 왕복:', api.importCode(code) ? '성공' : '실패');
