# 모량여관 — AI 개발 규칙 (Codex·Claude 공통)

이 저장소는 사용자가 Claude(Claude Code)와 Codex를 번갈아 쓰며 함께 개발하는 게임이다.
자세한 게임 구조와 지난 결정은 **`CLAUDE.md`** 와 **`docs/superpowers/specs/2026-11-29-fullscreen-world-design.md`** 에 있다. 작업 전에 둘 다 읽는다. 이 파일과 `CLAUDE.md`가 다르면 `CLAUDE.md`를 따른다.

## 프로젝트
- 방치형 여관 게임. 배포: GitHub Pages(`main` 브랜치 → https://coconutsmd.github.io/moonlight-inn/). 친구들이 실제로 플레이 중이라 **main에 들어가면 바로 반영된다.**
- 지원 기기는 태블릿 **가로** 화면과 컴퓨터뿐이다(개발판 v1.3, 공개판 v1.4.3부터). 휴대폰은 안내만 띄우고 게임을 열지 않으며, 태블릿 세로 화면은 돌려 달라는 안내와 함께 시간을 멈춘다.
- 사용자는 코드를 직접 읽지 않는다. 설명과 보고는 **쉬운 한국어**로, 끝나면 무엇이 바뀌었는지 짧게 알린다.
- 작업을 마치면 실제 게임에서 그 장면이나 결과를 캡처해 최종 답변에 이미지로 보여 준다. 보상이나 상태 변화는 결과가 보이는 순간을 찍는다.
- 새 캐릭터를 만들 때는 제작 양식을 `docs/캐릭터/캐릭터이름.md`로 복사한다. 기존 파일이 있으면 그 파일에 결정한 설정을 이어 적는다. [캐릭터 제작 체크리스트](docs/캐릭터/제작-체크리스트.md)

## 테스트 계정
- 게임을 직접 조작할 때 공개판과 개발판 모두 주소 끝에 담당자별 값을 붙인다. 운영자는 `?test=owner`, Codex는 `?test=codex`, Claude는 `?test=claude`를 쓴다. 다른 옵션이 있으면 `&test=…`로 한 번만 붙인다.
- 테스트할 때는 탭 제목과 상단의 빨간 `테스트 · 담당자` 표시를 확인한다. 표시가 없거나 다른 담당자면 중단한다. 개발판은 일반 주소까지 모두 기기에만 저장한다.
- 판과 담당자별로 기기 저장과 백업을 분리한다. 일반 플레이 기록과 서로 덮어쓰지 않는다. 닉네임으로 테스트 여부를 판정하지 않는다.
- 테스트 중에는 Supabase 인증·저장·랭킹 등록을 하지 않는다. 일반 저장이나 서버 연동 검사는 별도 브라우저 환경에서 서버 요청을 가로채 모의 응답으로 확인한다.

## 절대 규칙
- 게임 코드는 `dev/index.html` 한 파일. `python -I tools/make-public.py`가 공개판 파일을 만들 때 판 이름과 제목을 바꾸고 개발판 전용 구간과 그림을 제외한다. 공개판의 루트 `index.html`, `img/`, `fonts/`는 손으로 고치지 않는다.
- 게임 코드는 한 파일. 빌드 도구·외부 스크립트 추가 금지. 서비스 워커는 그림 보관함 `sw.js`(지문 `?h=` 붙은 `img/`·`fonts/`만 보관) 하나뿐이고, 게임 페이지·`version.json`·배경음악은 절대 보관하지 않는다(업데이트가 새로고침으로 바로 적용되어야 함).
- 저장 키 `moonlight-inn-v1`과 저장 구조(`state.v === 1`)를 바꾸지 않는다. 새 저장 필드는 `normalize()`에서 기본값을 채운다. `SAVE_SEASON`을 올리면 공개판 기록이 모두 처음부터 시작되므로 사용자 허락 없이 바꾸지 않는다.
- `// ===== LOGIC START =====` ~ `LOGIC END` 구역에는 `document`, `window`를 쓰지 않는다(Node에서 시험함).
- 화면 문구는 짧은 한국어. 버튼 높이 44px 이상, 가로 스크롤 금지, `alert/confirm/prompt` 금지(모달은 `openModal`).
- 도감에 내용을 더할 때는 기존 배치를 유지하고 공간이 부족한 칸의 글자와 아이콘을 먼저 줄인다. 그래도 길면 본문을 끝까지 스크롤할 수 있게 한다. 손님 수첩의 최근 행적지 세 건과 긴 스킬·아이템·요리 설명으로 확인한다.
- 세계지도는 PC와 태블릿 모두 항상 게임 화면 전체를 채운다. 태블릿(터치 가로)에서 다른 창은 위쪽 설정 줄과 아래 메뉴 줄 사이에만 띄운다(`syncModalFrame`, `--frame-top/bottom`).
- 한 창 안에서 좌우로 놓인 버튼은 모두 같은 너비로 늘 나란히 둔다(위아래로 쌓지 않음). 공통 규칙은 `dev/index.html`의 `</style>` 바로 앞.
- 게임에 부가 안내를 넣고 싶을 때는 문구와 표시 위치를 사용자와 먼저 정한다.
- `dev/img/`, `dev/fonts/`, `dev/version.json`과 `dev/index.html`의 `WORLD DATA`·`ASSET HASH` 구역, 주소 뒤의 `?h=` 지문은 손으로 고치지 않는다. 그림이나 `dev/index.html`을 바꾼 뒤에는 `python tools/prep-assets.py`(`-I` 없이, fontTools 필요)로 글꼴·지문·새 버전 표시를 다시 만든다. 원본 글꼴은 `art/fonts/`. 그림 원본은 `art/`에 두고 `python -I tools/prep-art.py --dev-… art` 로 만든다. 옵션 없는 `prep-art.py art`는 옛 공개판 풍경용이라 루트를 덮어쓰니 쓰지 않는다.
- 그림은 [그림 공통 규격](docs/그림-규격-프롬프트.md)(고화질)을 따른다. 화면에서 그림을 늘리지 않고, 찌그러뜨리지 않으며, 새 그림은 종류별 원본 크기로 받는다. 지금 그림의 점검과 할 일은 [고화질 점검](docs/고화질-점검-2026-12-20.md). 창·버튼·아이콘 그림은 `tools/prep-art.py`의 `HIRES` 표 배율로 키워 저장하므로, 그런 그림을 9칸 틀(`border-image`)로 쓰면 자르는 숫자를 배율만큼 곱하고 `image-rendering:pixelated`는 넣지 않는다(`test-hires.py`가 검사).
- 사용자가 준 그림 재료에서는 **그림·이미지·애니메이션만** 쓴다. 재료 안 JSON의 시간·속도·경로·전환 방식 같은 시스템 값은 따르지 않고 사용자와 대화로 정한다.
- 시스템(시간대, 섞는 방식, 해·달 경로, 카메라 등)을 바꾸는 결정은 혼자 내리지 말고 사용자에게 제안한 뒤 정한다.

## 함께 작업하는 순서 (충돌 방지)
1. 시작: `git checkout main` → `git pull`. 다른 작업 브랜치가 남아 있으면 사용자에게 먼저 묻는다.
2. `docs/작업기록.md`를 읽고 마지막 작업자가 무엇을 했는지 확인한다.
3. 새 기능·큰 변경은 브랜치에서 한다(Codex는 `codex/…`, Claude는 `claude/…`). 클라우드 작업은 PR로 남긴다.
4. 끝: 아래 점검을 모두 통과 → 커밋 → `docs/작업기록.md` **맨 위**에 한 줄 추가.
   형식: `- YYYY-MM-DD 작업자: 바꾼 내용 한 줄 (버전/브랜치)`
5. **main에 합치기·push·배포는 사용자가 "올려 줘"라고 할 때만** 한다.

## 점검 (코드를 바꿨으면 매번)
- `python tools/prep-assets.py` → 글꼴·주소 지문·새 버전 표시를 최신으로(`--check`는 검사만, `-I`로도 된다)
- `python -I tools/make-public.py` → 공개판을 개발판에 맞춘다(배포 전에는 `--check`로 같은지 확인)
- `node tools/sim.js --check` → 공개판·개발판 각각 `문법 OK` (스크립트 전체 검사)
- `node tools/sim.js 8` → 8시간 풍경 확인
- `node tools/test-world.js` → `world OK` (공개판 뉴스 형식과 개발판 전용 기능 제외 검사 포함)
- `node tools/test-dev-guests.js` → 개발판 손님 규칙 검사 통과
- `node tools/test-shisen.js` → `shisen OK` (개발판 미니게임 사천성의 길 찾기·늘 풀리는 판·섞기·등급별 시간과 벌칙)
- `node tools/test-archery.js` → `archery OK` (개발판 미니게임 양궁의 바람·점수·조준점 움직임·등급별 난이도. 게임 단축키는 양궁의 스페이스바만 예외로 쓴다). 고화질 장면은 `dev/lib/archery-scene.js`가 그리고 `test-layout-ui.py`의 `check_archery_scene`이 확인한다
- `python3 -I tools/test-hires.py` → `hires OK` (고화질 배율표, WebP 크기 한계, 9칸 틀 자르는 위치, `pixelated` 남긴 곳)
- `node tools/test-seed-crop.js` → `seed-crop OK` (개발판 씨앗·작물 얻기: 상점 씨앗 탭 하루 개수, 전투 클리어 확률·등급 상한, 출석 씨앗, 강담 2레벨 작물 묶음)
- 그림을 건드렸으면 `python -I tools/prep-art.py --check art` → 재료 검사 통과
- 화면을 바꿨으면 `python -m http.server 8765`로 열어 1000x750, 1280x800, 844x390, 390x844에서 가로 스크롤 없음 확인. 주소 뒤 `?t=18:10`은 그 시각 하늘, `?t=fast`는 하루를 24분에.
- 화면을 눈으로 확인할 수 없는 환경(클라우드)이면 그 사실을 PR 설명과 작업기록에 적는다.

## 배포 (사용자가 올려 달라고 할 때만)
1. `dev/index.html`에서 바꾼 판의 버전과 뉴스를 올린다.
   - 공개판 `PUBLIC_VERSION`·`PUBLIC_NEWS`: 개업이 1.0, 올릴 때마다 1.1, 1.2…. 뉴스 첫 줄에 배포 버전 / 날짜 / 시간(한국 시간)을 표시하고 그 아래에 항목별 제목과 본문을 둔다. 이전 공개판 기사에도 같은 형식을 쓴다. `python -I tools/make-public.py`를 다시 돌린다.
   - 공개판을 올리면 개발판 `DEV_VERSION`은 1.0으로 돌아간다(그 공개판과 같은 게임에서 다시 시작). 다음 공개판에는 개발판 1.0부터 마지막 버전까지의 내용이 들어간다.
   - 개발판 `DEV_VERSION`·`DEV_NEWS`: 작은 수정 1.0→1.1, 큰 변화 →2.0.
2. `CLAUDE.md`의 '버전 관리'에서 해당 판 줄에 한 줄 추가.
3. main에 합치고 태그를 단다. 공개판 `public-v버전`, 개발판 `dev-p기준공개판-v버전`(예: `dev-p1.0-v1.3`, 개발판 번호가 되풀이되므로). 예: `git tag public-v1.1` → `git push origin main public-v1.1`.
4. `gh release create public-v1.1 --verify-tag --title "모량여관 공개판 v1.1" --notes "바뀐 점을 쉬운 한국어로"`
5. 배포 주소에서 새 버전이 뜰 때까지 확인하고 사용자에게 알린다.
- 옛 태그 `v1.0`~`v3.4`(앞에 판 이름이 없는 것)는 1.0 출시 전 기록이다. 지우거나 다시 쓰지 않는다.

## 클라우드 환경 (Codex cloud)
- 설정 스크립트: `pip install pillow` (Node.js는 기본 제공). 인터넷 접근은 필요 없다.
- GitHub에 올라간 파일만 볼 수 있다. 새 그림 재료는 먼저 `art/`에 올려야 한다.
