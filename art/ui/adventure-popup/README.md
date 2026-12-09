# Moonlight Inn — Adventure UI assets

직전 모험 성공 시안 기반의 텍스트 없는 UI PNG. 이미지의 2×2 RGBA 블록을 검사했다.

## 적용
- `panels/frame_forest_decorated.png` 와 `panels/parchment_forest_footer.png`는 동일 1500×1024 캔버스에 겹친다. 일반 창에는 `parchment_plain.png` 사용. 상단 제목판, 닫기 버튼, 보상 줄, 장식을 별도 배치한다.
- 각 에셋 원본 해상도와 위치는 `manifest.json`의 size_px 및 reference_position_px. 위치는 1500×1024 기준 왼쪽 위 원점.
- 일반 크기 변경용 `panel_9slice.png`, `primary_9slice_*`, `secondary_9slice_*`, `reward_row.png`에는 nine_slice_px 가이드가 있다. 장식형 프레임/제목/버튼은 고정 종횡비 권장.
- Nearest/Point 텍스처 필터, 스무딩/손실 압축/밉맵 끄기. UI 좌표 및 배율은 정수 도트에 정렬.
- 텍스트는 게임 코드에서 렌더링한다. `preview/`와 `blank_composition_reference.png`는 조합 참고용. X는 닫기 아이콘이다.
- 버튼 상태: normal, hover, pressed, disabled. 모두 동일한 크기.
- 본 팩은 컨셉 이미지에서 분리/텍스트 영역 재구성 및 팔레트 정리한 에셋이다. 원본에서 가려진 부분은 복원 대신 재설계했다. 실제 게임 엔진 실행 및 UI 반응은 검증하지 않았다.
