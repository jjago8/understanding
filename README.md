# understanding

로컬 PC(CPU)에서 실행하는 샘플 두 가지.

| 폴더 | 내용 | 입력 | 저장된 결과 |
|---|---|---|---|
| [YOLO](YOLO/) | 사진 속 물체 검출·분할 웹 서비스 | 웹에서 올린 사진 | [YOLO/outputs/yolo/sample/](YOLO/outputs/yolo/sample/) |
| [OCR](OCR/) | 표 이미지를 검색·복사 가능한 표로 변환 | `OCR/input/*.png` | [OCR/outputs/ocr/](OCR/outputs/ocr/) |

- 실행 위치와 선택 이유: [EXPLANATION.md](EXPLANATION.md)
- 처리 범위, 실패, 미확인 항목: [SCOPE.md](SCOPE.md)

## 확인한 환경

Windows 11, PowerShell, CPU. YOLO는 Python 3.14, OCR은 Python 3.13 (`paddlepaddle`이 3.14를 지원하지 않음).
설치와 첫 실행에는 인터넷이 필요하다(패키지, 모델 내려받기). 추론은 PC 안에서 처리한다.

실행 방법은 각 폴더의 README에 있다: [YOLO/README.md](YOLO/README.md), [OCR/README.md](OCR/README.md)
