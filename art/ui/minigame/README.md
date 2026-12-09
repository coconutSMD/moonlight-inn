# 모량여관 · 미니게임 내부 UI 에셋팩

방금 승인 전 시안(목재 프레임, 나침반/잎 장식 제목, 라운드 리본, 기회 토큰, 시간바, 안내판, 보상 슬롯, 조사 버튼)을 실제 게임용 분리 PNG로 재구성했습니다. 외부 게임 HUD와 인벤토리·손님 패널은 포함하지 않습니다. 기존 모험창 UI 에셋팩과 함께 사용하세요.

## 바로 확인
1. ZIP을 풀고 `demo/standalone.html`을 브라우저에서 열면 됩니다. 모든 이미지와 코드가 내장되어 있습니다. `demo/index.html`은 분리 에셋을 참조하는 개발용 예제입니다. 브라우저가 로컬 HTML 실행을 제한하면 로컬 웹 서버에 올리세요.
2. 시간대, 라운드, 기회 수, 게이지 및 상태를 변경해 UI를 확인할 수 있습니다.
3. 조사, 대상, 포기, 닫기, 보상 버튼은 테스트 이벤트를 출력합니다. 실제 보상·확률·시간 제한·정지 타이밍 등의 게임 로직은 구현하지 않습니다.

## 실제 적용 (웹 게임)
`integration/minigame-ui.css`와 `integration/minigame-ui.js`를 불러오고 `mountMoryangMinigame`을 사용하세요. 기존 엔진의 스타일 또는 동작을 대체할 경우 필요한 PNG만 가져와도 됩니다.

```html
<link rel="stylesheet" href="./integration/minigame-ui.css">
<div id="adventure-minigame"></div>
<script src="./integration/minigame-ui.js"></script>
<script>
const ui = mountMoryangMinigame(document.getElementById('adventure-minigame'), {
  assetBase: './',
  initialState: {round:1, totalRounds:5, chances:2, time:1, dayNight:'night'},
  onAction(action, data) { /* 기존 게임 함수에 연결 */ }
});
ui.update({round:2, chances:1, time:0.42, hint:'바닥을 살펴봐요', canInvestigate:true});
// ui.destroy(); // 팝업 닫힐 때 정리
</script>
```

### 상태 필드
`title`, `round`, `totalRounds`, `chances`(0~2), `time`(0~1), `dayNight`(`day`/`night`), `hint`, `rewardLabel`, `actionLabel`, `giveUpLabel`, `showHint`, `showRewards`, `showNotice`, `showTarget`, `canInvestigate`, `canGiveUp`, `canClose`, `targetAsset`, `playerAsset`, `backgroundAsset`, `playerRect`, `targetRect`, `rewards`(최대 4개 경로). 모든 이미지 경로는 `assetBase` 기준입니다. `playerRect`와 `targetRect`는 레이아웃 기준 [x,y,w,h].

이벤트: `investigate`, `target`, `giveup`, `close`, `reward`(0부터 시작하는 `index`). UI 컴포넌트 자체는 게임 상태를 변경하지 않습니다. 콜백이나 `moryang:minigame-action` 이벤트 중 하나를 사용하세요.

## 다른 엔진 적용
- 디자인 기준 984×782px; `layout.json`의 좌표는 해당 스테이지 기준입니다. `outer_frame` PNG 자체는 984×720px이며 상단 장식이 별도 레이어입니다.
- 순서: 숲길 → 상하단 패널 → 투명 중앙 외곽 프레임 → 제목/상태 → 플레이어·오브젝트·안내판 → 버튼. 월드 영역은 940×482px. 원본 숲길 2560×1600px를 크롭/스크롤합니다(데모에서는 cover). UI 자체에는 밤 색보정을 적용하지 마세요.
- 시간바는 `timer_fill_gold.png`(40% 초과), `timer_fill_warning.png`(20~40%), `timer_fill_danger.png`(20% 이하)를 폭 방향으로 클리핑합니다. 원본 이미지를 늘리지 마세요. 채움 폭은 2px 배수로 반올림합니다.
- 버튼 상태: normal / hover / pressed / disabled. 보상 슬롯은 normal / hover / selected / disabled. 대상 표시 target_01~03은 필요에 따라 바꿔 표시합니다.
- 플레이어, 목표물의 실제 움직임은 기존 애니메이션/미니게임 코드로 구현합니다. 제공되는 `player_broom_sample.png`는 기존 프레임 1장입니다.
- Point / Nearest 필터 권장. 스크린에 배치하는 최종 좌표도 가능하면 2px 또는 정수배 기준으로 맞추세요. UI와 글꼴은 별도 렌더링합니다. 폰트 파일은 포함하지 않습니다.

## 에셋 검사
`assets_manifest.json`: 모든 생산 PNG 크기와 용도, 색상 수. `validation.json`: PNG별 실제 RGBA 픽셀 검사. `layout.json`: 배치 좌표. `preview/`는 참고 이미지이며 게임용 2×2 검사 대상이 아닙니다.

## 범위 및 제한
원본 시안은 합성된 이미지이므로 가려진 영역과 글자 영역을 추출·재구성했습니다. 외곽선은 참조 이미지의 두께와 질감을 최대한 유지했으므로 모든 UI 장식이 1도트 외곽선으로 재설계된 것은 아닙니다. 보상 아이콘은 시안의 예시를 분리한 것이며, 실제 보상 테이블에는 기존 정식 아이템 PNG를 연결하는 것이 좋습니다. 숲길/캐릭터/목표물 6개는 기존 에셋을 재사용했습니다. 개발 중인 게임 소스 자체를 열어 통합한 것은 아닙니다. Chromium에서 내장형 데모로 조합 화면, 이미지 로딩, 상태 변경 및 조사 버튼 이벤트를 확인했습니다. 이 환경에서는 일반 로컬 파일/서버 탐색이 제한되어 분리 파일 형태의 직접 브라우저 테스트는 하지 못했습니다. `browser_test.json` 참조.
