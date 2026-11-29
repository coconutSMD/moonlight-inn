# 모량여관 2.0 화면 전체 여관 세계 — 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 여관 장면을 화면 전체 풍경으로 바꾸고, 기기 시계에 맞춰 7개 시간대 하늘이 천천히 섞이며, 여관 레벨에 따라 카메라가 물러나게 한다.

**Architecture:** 게임은 지금처럼 `index.html` 한 파일이다. 숫자만 다루는 계산(시간대 섞기, 카메라 배율)은 `LOGIC` 구역의 순수 함수로 두고 `tools/test-world.js`로 Node에서 시험한다. 화면은 한 번만 만드는 `#world`(하늘·땅·풀·여관 레이어 + CSS transform 카메라)와, 탭마다 다시 그리는 `#panel`(홈 흙 패널)·`#page`(다른 탭)로 나눈다. 사용자가 준 2배 픽셀 그림은 `tools/prep-art.py`로 게임용 WebP로 바꾼다.

**Tech Stack:** HTML/CSS/바닐라 JS(한 파일), Node(시험), Python 3 + Pillow(그림 준비 도구, 게임에는 포함 안 됨)

**Spec:** `docs/superpowers/specs/2026-11-29-fullscreen-world-design.md`

**시작 조건:** 아래 "필요한 그림" 9개가 `art/`에 모두 들어온 뒤 Task 1부터 시작한다(사용자 결정: 그림을 모두 받고 한 번에 업데이트).

## 필요한 그림 (사용자가 `art/`에 넣음)

| 파일 이름 | 내용 |
|---|---|
| `art/sky-dawn.png` | 새벽 하늘 |
| `art/sky-daybreak.png` | 동틀녘 하늘 |
| `art/sky-morning.png` | 아침 하늘 |
| `art/sky-noon.png` | 점심 하늘 |
| `art/sky-sunset.png` | 노을 하늘 |
| `art/sky-evening.png` | 저녁 하늘 |
| `art/sky-night.png` | 밤 하늘 |
| `art/ground.png` | 낮 기준 땅 띠(풀+흙, 위 투명, 좌우 이어짐) |
| `art/grass-gust.png` | 땅 띠에 맞춘 바람 풀 시트(세로로 24장, 첫 장 = 땅 띠의 풀) |

규격은 스펙 11.2. 하늘 7장은 크기가 모두 같아야 한다. 모든 그림은 2배 픽셀이다.

## Global Constraints

- 게임 코드는 `index.html` 하나. 게임에 빌드 도구·외부 스크립트·서비스 워커 금지.
- 저장 키 `moonlight-inn-v1`, `state.v === 1` 그대로. 새 저장 필드 없음.
- `LOGIC` 구역(`// ===== LOGIC START =====` ~ `LOGIC END`)에 `document`/`window` 금지.
- 시간대(분): 새벽 240, 동틀녘 360, 아침 420, 점심 660, 노을 990, 저녁 1110, 밤 1260(자정을 넘어 다음 날 240까지). 경계 전환은 앞뒤 30분, 단 360·420 경계는 앞뒤 20분.
- 1레벨 텐트 높이 = 화면 높이 × 0.26(가로 화면에서는 배율이 `화면너비/1280`을 넘지 않음). 풀 윗면 = 화면 높이 × 0.60. 좌우 여백 = 화면 너비 × 0.08씩. 배율 변경 애니메이션 1.5초.
- 세계 좌표: `bg.webp` 1px = 1. 풀 윗면 y=590, 흙 패널 윗변 y≈612. 텐트 세계 크기 320×256(시트 한 장), 보이는 높이 252.
- 바람: `GUST_EVERY = 7000`ms, 한 번 2.4초, `steps(24, jump-none)`.
- 버튼 44px 이상, `alert/confirm/prompt` 금지, 화면 문구는 짧은 한국어.
- 버전 `GAME_VERSION = '2.0'`, GitHub 릴리스 `v2.0`.
- 매 Task 끝: `node tools/sim.js --check` 통과. 로직을 건드린 Task는 `node tools/sim.js 8`이 "약 7시간에 Lv 14"를 유지.

## Review Focus

1. **자정 넘어가기**: 밤은 21:00부터 다음 날 04:00까지 이어진다. 23:59와 00:01이 같은 밤 하늘이고, 03:30–04:30에 밤→새벽이 섞여야 한다 → Task 2 테스트 `night spans midnight`.
2. **오래 꺼 뒀다 다시 켜기**: 몇 시간 뒤 앱으로 돌아오면 바로 지금 시각의 하늘이어야 한다(서서히가 아니라) → Task 5에서 `visibilitychange` 시 즉시 적용, 수동 확인 항목.
3. **화면 회전·크기 변경**: 아이패드를 돌리거나 분할 화면을 쓰면 카메라가 다시 맞춰져야 하고 가로 스크롤이 없어야 한다 → Task 3 `resize` 처리, Task 6 크기별 확인.
4. **그림 못 불러옴**: 하늘·땅 파일이 없거나 늦게 오면 화면이 검게 비지 않아야 한다 → Task 3에서 시간대 대표색 바탕과 `bg.webp` 땅 대체, 확인 항목.
5. **손님 도착·탭 이동 중 애니메이션**: 손님이 오가고 탭을 옮겨도 바람·천막·하늘이 처음으로 돌아가지 않아야 한다 → Task 4 확인 스크립트(장면 노드가 그대로인지).

---

### Task 1: 그림 준비 도구

**Files:**
- Create: `tools/prep-art.py`
- Create: `sky-dawn.webp` … `sky-night.webp`, `ground.webp`, `grass-sheet.webp`(덮어씀)
- Modify: `.gitignore`(원본 `art/`는 저장소에 넣을지 사용자에게 물어서 결정. 기본은 넣음)

**Interfaces:**
- Produces: 게임용 파일 `sky-<id>.webp`(id: dawn, daybreak, morning, noon, sunset, evening, night), `ground.webp`, `grass-sheet.webp`. 콘솔에 세계 좌표 크기를 출력한다: `sky W×H`, `ground W×H`, `grass frame W×H, frames 24, top offset`.

- [ ] **Step 1:** `python -I tools/prep-art.py --check art/` 를 만들어, 각 그림이 2배 픽셀인지(2×2 묶음이 아닌 픽셀 비율 < 0.1%), 하늘 7장 크기가 같은지, 땅·풀 너비가 같은지, 풀 시트 높이가 24로 나누어지는지, 풀 시트 첫 장이 땅 띠의 같은 줄과 일치하는지(차이 0)를 검사하고 실패하면 이유를 한국어로 출력하고 종료 코드 1.
- [ ] **Step 2:** 지금 그림으로 실패를 확인: `art/`가 비어 있으면 "art/sky-dawn.png 이 없어요" 출력, 종료 코드 1.
- [ ] **Step 3:** 변환 구현: 모두 `NEAREST`로 절반. 하늘·땅은 무손실 WebP. 풀 시트는 v1.7과 같은 방식(땅 띠와 다른 픽셀의 합집합 마스크, 3px 팽창)으로 투명 처리하되 **가로로 자르지 않고** 땅 띠 너비 그대로 둔다(가로 반복용). 땅 띠 대비 풀 시트의 세로 위치(top offset)를 출력.
- [ ] **Step 4:** 사용자 그림으로 실행: `python -I tools/prep-art.py art/` → 검사 통과, 파일 9개 생성, 크기 출력.
- [ ] **Step 5:** Commit `Add art prep tool and v2.0 world art`.

### Task 2: 시간대 섞기와 카메라 배율 계산 (LOGIC)

**Files:**
- Modify: `index.html` LOGIC 구역 맨 끝(`// ===== LOGIC END =====` 바로 위)
- Create: `tools/test-world.js` (sim.js처럼 LOGIC 구역을 꺼내 실행)

**Interfaces:**
- Produces:
  - `PHASES`: `[{id:'dawn',name:'새벽',start:240},{id:'daybreak',name:'동틀녘',start:360},{id:'morning',name:'아침',start:420},{id:'noon',name:'점심',start:660},{id:'sunset',name:'노을',start:990},{id:'evening',name:'저녁',start:1110},{id:'night',name:'밤',start:1260}]`
  - `fadeAt(start)` → 분. 360·420이면 20, 아니면 30.
  - `skyMix(minute: number 0–1440)` → `{from: number, to: number, t: number}` (PHASES 인덱스, t는 0–1, 전환 구간 밖이면 `from===to`, `t=0`)
  - `camScale(viewW, viewH, artW, artH, topBarH)` → number. `s1 = 0.26*viewH/252`, 가로 화면(viewW≥viewH)이면 `s1 = min(s1, viewW/1280)`; 결과 `= min(s1, viewW*0.84/artW, (0.60*viewH - topBarH - 8)/artH)`
  - `celestial(minute)` → 해·달의 호 위 위치(스펙 17.1). 화면 좌표로 바꾸는 것은 Task 5.
  - `innArtSize(level)` → `{w, h}` 세계 px. 1레벨은 `{w:320,h:256}`. 그림 없는 레벨은 코드 건물: `w=(150+min(level,20)*4+40)*2.6`, `h=(34*층수+34)*2.6` (층수는 지금 `bldSVG`와 같은 규칙: 1 + (L≥6) + (L≥12) + (L≥18)).

- [ ] **Step 1: 실패하는 테스트 작성** — `tools/test-world.js`에 `assert` 로:
  - `skyMix(960)` → `{from:3,to:3,t:0}` (16:00 점심만)
  - `skyMix(990)` → `from:3,to:4,t:0.5`
  - `skyMix(1005)` → `t≈0.84375` (u=0.75의 smoothstep)
  - `skyMix(1020)` → `{from:4,to:4,t:0}`
  - `skyMix(365)` → `from:0,to:1`, `t≈0.6836` (u=0.625, 20분 경계)
  - `skyMix(390)` → `{from:1,to:1,t:0}` (동틀녘만)
  - `night spans midnight`: `skyMix(1430)` → `{from:6,to:6,t:0}`, `skyMix(10)` → `{from:6,to:6,t:0}`, `skyMix(230)` → `from:6,to:0,t≈0.2593`, `skyMix(250)` → `from:6,to:0,t≈0.7407`, `skyMix(300)` → `{from:0,to:0,t:0}`
  - `celestial(minute)` → `{sun:{x,y,up}, moon:{x,y,up}}` (x: 0=동쪽 끝, 1=서쪽 끝, y: 0=지평선, 1=가장 높이, up: 떠 있는지). 해: `celestial(360).sun` = `{x:0,y:0,up:true}`, `celestial(735).sun.x`=0.5·`y`=1, `celestial(1110).sun` = `{x:1,y:0}`, `celestial(1200).sun.up`=false. 달: `celestial(1110).moon.x`=0, `celestial(15).moon` ≈ `{x:0.5,y:1}`, `celestial(360).moon.x`=1, `celestial(720).moon.up`=false. 높이는 `y=sin(πx)`.
  - `camScale(1180,820,320,256,96)` ≈ 0.8460 (=0.26×820/252)
  - `camScale(1000,750,320,256,96)` ≈ 0.7738 (=0.26×750/252, 1000/1280=0.78보다 작음)
  - `camScale(844,390,320,256,96)` ≈ 0.4024 (폰 가로)
  - 부지가 화면보다 넓으면 물러남: `camScale(1180,820,1600,700,96)` ≈ `1180*0.84/1600` (≈0.6195, 1레벨 0.8460보다 작음)
  - 코드 건물은 부지가 화면 안이라 1레벨 배율 유지: `camScale(1180,820,innArtSize(14).w,innArtSize(14).h,96)` ≈ 0.8460
- [ ] **Step 2:** `node tools/test-world.js` → 실패("skyMix is not defined").
- [ ] **Step 3:** 위 함수 구현. `skyMix`는 각 경계 b의 구간 `[b-f, b+f)`에 들면 `u=(m-(b-f))/(2f)`, `t=u*u*(3-2u)`(smoothstep). 240보다 이른 시각(00:00–03:59)은 m+1440으로 보고 밤(1260 시작)에 속한다.
- [ ] **Step 4:** `node tools/test-world.js` → `world OK`. `node tools/sim.js --check`, `node tools/sim.js 8` → 기존과 같은 결과.
- [ ] **Step 5:** Commit `Add sky mix and camera scale math with tests`.

### Task 3: 세계 레이어와 카메라 (`#world`)

**Files:**
- Modify: `index.html` — `<body>` 구조, CSS, UI 구역의 장면 코드(지금 `INN_ART`, `sceneKey`, `sceneHTML`, `bldSVG`, `.scene`/`.stage` CSS)

**Interfaces:**
- Consumes: `skyMix`, `camScale`, `innArtSize`, `PHASES` (Task 2)
- Produces:
  - DOM: `#world > #cam > (.sky.a, .sky.b, .ground, .grass, .inn)`; `#world`는 `#app` 안 맨 뒤 레이어로 한 번만 생성.
  - `buildWorld()` — 처음 한 번 레이어 생성
  - `placeCamera(animate: boolean)` — 화면 크기와 `state.inn`으로 `camScale` 계산, `#cam`에 `transform: translate(x,y) scale(s)` 적용(풀 윗면 y=590이 화면 높이 60%, 가로 가운데). `animate`면 1.5초 전환.
  - `setInnArt()` — `.inn`에 레벨 그림(`INN_ART[level]`, 값 `{src,w,h}`) 또는 `bldSVG()`를 넣음. 바닥을 y=590에 맞춤(텐트는 4px 정도 풀에 묻히게).
  - `INN_ART = {1:{day:'tent-day.webp',moon:'tent-moon.webp',frames:12,w:320,h:256}}` (Task 1이 `art/tent/`의 시트를 절반 크기 WebP로 변환)

- [ ] **Step 1:** 기존 `.card.scene`·`sceneHTML`·`sceneKey`와 `render()`의 장면 유지 코드를 지우고, `buildWorld()`/`placeCamera()`/`setInnArt()`로 대체. 하늘 레이어는 세계 좌표에서 아래끝 y=590, 가로 가운데, 바탕색으로 시간대 대표색(하늘 그림 맨 위 줄 평균색)을 깔아 그림 바깥과 로딩 실패를 덮는다. 땅 `.ground`는 `background: url(ground.webp) repeat-x`, 그 아래는 흙 바탕색으로 화면 끝까지. 풀 `.grass`는 Task 1이 출력한 top offset에 `repeat-x`, v1.7의 `gust` 애니메이션과 `gust()` 그대로. 모든 레이어 `image-rendering: pixelated`(여관 그림 제외).
- [ ] **Step 2:** `window` `resize`·`orientationchange`에서 `placeCamera(false)`. 여관 확장(`upgrade`) 성공 시 `setInnArt()` 후 `placeCamera(true)`.
- [ ] **Step 3:** 확인: 로컬 서버(`python -m http.server 8765 --bind 127.0.0.1`)를 열고 1180×820에서 텐트 높이/화면 높이 ≈ 0.26, 풀 윗면 ≈ 화면 60%, 가로 스크롤 없음(`scrollWidth === innerWidth`). 저장 레벨을 5, 14로 바꿔(로컬 미리보기에서만) 건물이 화면 안에 들어오고 상단 줄에 안 가리는지 확인.
- [ ] **Step 4:** 확인: 하늘·땅 파일 이름을 잠시 틀리게 해서 대표색과 `bg.webp` 땅으로 대체되는지 확인 후 원복.
- [ ] **Step 5:** `node tools/sim.js --check`. Commit `Build the persistent world layers and level camera`.

### Task 4: 화면 틀 — 상단 줄, 아이콘 줄, 홈 흙 패널, 탭 페이지

**Files:**
- Modify: `index.html` — `#app` 마크업, CSS, `render()`, `setTab()`, `VIEWS`

**Interfaces:**
- Consumes: `#world` (Task 3)
- Produces: `#top`(그대로, 반투명 픽셀 테두리), `#panel`(홈 흙 패널, 내부 스크롤), `#page`(다른 탭, 화면 전체), `#tabs`(픽셀 아이콘 줄). `render()`는 `tab==='inn'`이면 `#panel`에 `viewInn()`(장면 카드 제외: 손님, 확장, 도감)을 넣고 `#world`·`#panel`을 보이며 `#page`를 숨긴다. 다른 탭이면 `#page`에 `VIEWS[tab]()`, `#world`·`#panel`을 숨긴다(삭제하지 않음).

- [ ] **Step 1:** 마크업을 `#app > #world, #top, #panel, #page, #tabs`로. `#panel`의 윗변은 세계 y=612가 화면에 오는 위치(카메라가 계산해 CSS 변수 `--soil-top`으로 넘김), 아래는 `#tabs` 위까지. `#panel`과 `#page`는 반투명 어두운 상자 + 나무색(#8a5a32/#3b2a1c) 2–3px 테두리. 아이콘 줄 버튼은 나무 테두리 픽셀 버튼, 높이 ≥ 44px, 선택된 탭은 밝은 나무색.
- [ ] **Step 2:** `viewInn()`에서 장면 카드를 빼고 나머지를 그대로 둔다. 모달(`.sheet`)도 나무 테두리로 맞춘다.
- [ ] **Step 3:** 확인 스크립트(브라우저 콘솔): 홈에서 `#scene`이 아닌 `#world` 노드를 잡아 두고 20초 기다린 뒤, 그리고 영웅 탭→여관 탭으로 갔다 온 뒤 같은 노드인지(`===`) 확인. 둘 다 `true`.
- [ ] **Step 4:** 확인: 1180×820, 1000×750, 1280×800, 844×390, 390×844에서 다섯 탭 모두 가로 스크롤 없음, 버튼 높이 ≥ 44, 상단 줄 내용이 잘리지 않음. 폰 세로에서 패널 내용이 스크롤되는지.
- [ ] **Step 5:** `node tools/sim.js --check`. Commit `Full-screen shell: soil panel on home, full pages for other tabs`.

### Task 5: 시간대 적용과 테스트용 시각

**Files:**
- Modify: `index.html` UI 구역

**Interfaces:**
- Consumes: `skyMix`, `PHASES` (Task 2), `.sky.a`, `.sky.b`, `.ground`, `.grass` (Task 3)
- Produces: `applySky(minute: number)` — 두 하늘 레이어에 `sky-<id>.webp`와 투명도(`b`의 opacity = t)를 넣고, 땅·풀에 시간대 색 보정(`GROUND_TINT[id]`: CSS `filter` 값 문자열, 두 시간대 값을 t로 섞을 수 있도록 `brightness`, `saturate`, `hue-rotate` 세 숫자로 저장)을 적용. `nowMinute()` — `?t=HH:MM`이면 그 값, `?t=fast`면 실제 1초 = 게임 1분, 아니면 기기 현지 시각.

- [ ] **Step 1:** `applySky`, `nowMinute`, `GROUND_TINT` 구현. `start()`에서 한 번, 이후 10초마다(`fast`면 1초마다), `visibilitychange`로 다시 보일 때 즉시 호출. 하늘 레이어 `src`는 바뀔 때만 교체(같으면 그대로 둠).
- [ ] **Step 2:** 확인: `?t=` 로 05:00, 06:30, 09:00, 14:00, 17:30, 19:45, 00:30(각 시간대 한가운데)과 16:00/16:30/17:00, 05:40/06:00/06:20, 03:30/04:00/04:30, 23:59/00:01에서 스크린샷. 경계 앞뒤가 반반으로 섞이고, 한가운데는 한 장만 보이는지.
- [ ] **Step 3:** 확인: `?t=fast`로 2분 동안 보면서 '툭' 바뀌는 순간이 없는지.
- [ ] **Step 4:** `node tools/sim.js --check`. Commit `Sky follows the device clock with slow fades`.

### Task 6: 마무리와 배포

**Files:**
- Modify: `index.html`(`GAME_VERSION='2.0'`), `CLAUDE.md`(파일 목록, 장면 구조, 시간대 상수 위치, 그림 준비 도구 사용법, 지난 버전 줄에 v2.0)

- [ ] **Step 1:** `node tools/sim.js --check`, `node tools/sim.js 8`(약 7시간 Lv 14), `node tools/test-world.js` 모두 통과.
- [ ] **Step 2:** Review Focus 5개를 다시 확인(자정을 넘는 밤, 복귀, 회전, 그림 없음, 노드 유지).
- [ ] **Step 3:** 첫 화면 무게 확인: 첫 화면이 받는 그림 합계를 출력해 사용자에게 알림.
- [ ] **Step 4:** `CLAUDE.md` 갱신, `GAME_VERSION='2.0'`, commit, `git tag v2.0`, push, `gh release create v2.0` (바뀐 점을 쉬운 한국어로), 실제 주소에서 `GAME_VERSION='2.0'`과 새 그림 파일이 200으로 뜰 때까지 확인.
- [ ] **Step 5:** 사용자에게 실제 아이패드에서 볼 것(상단 흐림, 시간대, 바람, 확장 시 카메라)을 알려 줌.
