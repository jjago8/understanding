# 처리 범위, 실패, 미확인 항목

2026-12-29 기준. 항목별 근거는 연결된 문서에 있다.

## 처리한 것

| 대상 | 범위 | 근거 |
|---|---|---|
| YOLO | 검출·분할 모델, conf 0.25/0.50, CPU. 저장된 예시는 bus.jpg 1장 | [review.md](YOLO/outputs/yolo/sample/bus/review.md) |
| OCR Table 1 | 데이터 11행, 합계 검산 4/4 일치 | [document.md](OCR/outputs/ocr/census-table/document.md) |
| OCR No. 11 | 데이터 48행, 행 합계 검산 48/48 일치 | [document.md](OCR/outputs/ocr/fraser-table/document.md) |

검산 일치는 합이 맞는다는 뜻이며 모든 글자가 정확하다는 증명은 아니다.

## 실패한 것

| 실패 | 어떻게 처리했나 |
|---|---|
| YOLO가 휴대전화와 자전거를 검출하지 못함 | 결과를 고치지 않고 미검출로 기록 |
| YOLO 검출 박스가 왼쪽 사람의 손을 빠뜨림 (사람 확인) | 결과를 고치지 않고 박스 부족으로 기록 |
| OCR 오류: 각주 번호가 숫자에 붙음(2건), 13,767을 13,707로, Mar.를 Mür.로, 2와 8을 28로 읽음 | 원시 결과는 두고 `corrections.json`으로 수정, 전후 값 기록 |
| Smart App Control이 torch 2.16.0 DLL을 차단 (YOLO) | torch 2.10.0 사용. 보안 설정은 바꾸지 않음 |
| paddlepaddle이 Python 3.14를 지원하지 않음 | Python 3.13 설치 |
| Smart App Control이 paddlepaddle 3.3.1, 3.2.2의 libpaddle.pyd를 차단 | **paddlepaddle 추론은 하지 못함.** PaddleOCR을 onnxruntime 엔진으로 실행 |

## 확인하지 못한 것

- 표 이미지의 출처 문서명, URL, 원문 페이지. 추측하지 않고 `확인 필요`로 둠.
- 사람 검토는 일부만 함: 미검출 2건(휴대전화, 자전거), 왼쪽 사람의 손, OCR 수정 6곳, `June 26` 표기. 나머지 대조는 AI가 한 것이며 독립 검토가 아님.
- 다른 PC에서의 재실행, OCR 모델을 처음 내려받는 과정의 재시험.
- conf 0.25와 0.50의 차이 (bus.jpg에서는 결과가 같음. [설정 비교](EXPLANATION.md)는 사진 1장만 함).
- 더 큰 YOLO 모델이 놓친 작은 물체를 찾는지.
- YOLO 정확도(precision, recall): 정답 라벨이 없어 계산하지 않음.

## 하지 않은 것

- 모델 학습이나 미세 조정.
- 제공된 두 이미지 이외의 표 처리.
- 얼굴 검출, 신원 식별.
