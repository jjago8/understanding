# Table 1 — Gross area and population, 1910

- 단위: 면적: square miles / 인구: 명 (1910)
- 출처: 확인 필요 / 원문 페이지: 확인 필요
- 파일: [원본 사본](input.png) · [영역 시각화](regions.png) · [CSV](table.csv) · [셀별 원본 위치](cells.csv) · [텍스트·좌표](lines.json) · [원시 OCR](raw_ocr.json) · [manifest](manifest.json)
- `—`는 원본에 값이 없는 칸(점선)입니다.

## 처리 범위

- 표에 넣은 것: 데이터 11행의 항목명과 숫자. OCR이 읽은 41줄 중 32줄을 셀에 연결했습니다.
- OCR 값을 그대로 쓰지 않은 것: 열 이름(영문), 단위, 표 아래 설명 문구는 원본을 보고 코드에 직접 적었습니다.
- 행·열 위치 규칙은 이 이미지에 맞춰 정했습니다. 다른 표에는 적용되지 않습니다.
- 셀에 연결하지 않은 9줄(제목, 머리글, 구역명, 각주 등): `Table 1`, `Gross area`, `(land and water)`, `Population:`, `AREA.`, `1910`, `in square miles.`, `1 Population in 1903.`, `2 Population in 1912.`

## 표

| area | parent | gross_area_sq_mi | population_1910 | note |
|---|---|---|---|---|
| United States, with outlying possessions | — | 3743306 | 101115487 | — |
| United States, exclusive of outlying possessions | — | 3026789 | 91972266 | — |
| Outlying possessions | — | 716517 | 9143221 | — |
| Alaska | Outlying possessions | 590884 | 64356 | — |
| Hawaii | Outlying possessions | 6449 | 191909 | — |
| Porto Rico | Outlying possessions | 3435 | 1118012 | — |
| Military and naval service abroad | Outlying possessions | — | 55608 | — |
| Philippine Islands | Outlying possessions | 115026 | 7635426 | 1: Population in 1903 |
| Panama Canal Zone | Outlying possessions | 436 | 62810 | 2: Population in 1912 |
| Guam (population estimated) | Outlying possessions | 210 | 9000 | — |
| Samoa (population estimated) | Outlying possessions | 77 | 6100 | — |

¹ Population in 1903.  
² Population in 1912.  

## 확인 필요

- [ ] 출처 문서명·URL·원문 페이지 (manifest.json)

## 수정 내역

| 행 | 열 | OCR 값 | 수정 값 | 원본 위치 (px) | 원본 (빨간 상자) | 근거 |
|---|---|---|---|---|---|---|
| Philippine Islands | population_1910 | 17635426 | 7635426 | x 921–1035, y 340–365 (줄 29) | ![01](review/01.png) | 각주 번호 ¹이 숫자에 붙어 읽힘 (AI 확대 대조) |
| Philippine Islands | note | — | 1: Population in 1903 | x 921–1035, y 340–365 (줄 29) | ![02](review/02.png) | 원본의 각주 ¹ |
| Panama Canal Zone | population_1910 | 262810 | 62810 | x 952–1035, y 363–388 (줄 32) | ![03](review/03.png) | 각주 번호 ²가 숫자에 붙어 읽힘 (AI 확대 대조) |
| Panama Canal Zone | note | — | 2: Population in 1912 | x 952–1035, y 363–388 (줄 32) | ![04](review/04.png) | 원본의 각주 ² |

자동 정리 규칙: 숫자의 쉼표·공백 제거, 항목명 끝의 점선 제거, 연도(1934/1935)를 별도 열로 분리.

## 검산

4건 중 4건 일치. 검산은 합이 맞는지만 확인하며, 항목명과 합이 상쇄되는 오류는 잡지 못합니다.

## 검토 기록

| 날짜 | 검토자 | 범위 | 방법 | 결과 |
|---|---|---|---|---|
| 2026-12-29 | AI(Claude). OCR 수정을 한 것과 같은 검토자이며 독립 검토가 아님 | 11행의 항목명, 면적, 인구, 각주 표시 | 원본을 1.5배 확대해 CSV와 눈으로 대조, 합계 4건 검산 | 수정 4건 반영 후 다른 불일치를 찾지 못함 |
| 2026-12-29 | 사람 | Philippine Islands, Panama Canal Zone의 인구 수정 2건 | 번호를 표시한 원본 이미지에서 확인 | 7,635,426과 62,810이 맞음 (앞의 ¹, ²는 각주). 다른 셀은 사람 검토를 하지 않음 |

## OCR 점수 0.9 미만

없음

## 고치는 방법

`corrections.json`에 `row`, `column`, `before`, `after`, `status`(`수정`, `확인 필요`, `확인 완료`), `reason`을 추가하고 `build_tables.py`를 다시 실행합니다. document.md를 직접 고치면 덮어써집니다.
