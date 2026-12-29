# YOLO

`yolo26n.pt`(검출)와 `yolo26n-seg.pt`(분할)를 `imgsz=640`, `device=cpu`, `conf` 0.25/0.50으로 실행해 비교한다.

## 설치 (처음 한 번, 이 폴더에서)

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe download_models.py
```

## 실행

웹 서비스: 실행한 뒤 브라우저에서 http://127.0.0.1:8000 을 연다. 종료는 Ctrl+C.

```powershell
.\.venv\Scripts\python.exe outputs\yolo\app.py
```

웹 없이 사진 1장 처리:

```powershell
.\.venv\Scripts\python.exe outputs\yolo\app.py --image .venv\Lib\site-packages\ultralytics\assets\bus.jpg
```

## 저장 위치

| 실행 방식 | 위치 | git |
|---|---|---|
| 웹 | `outputs/yolo/runs/<실행 ID>/` | 제외 (올린 사진이 공개되지 않게) |
| `--image` | `outputs/yolo/sample/<파일 이름>/` | 포함 |

각 폴더에는 입력 사본, 결과 이미지 4장, 박스 JSON 4개, 마스크 PNG, `manifest.json`이 저장된다.

## 원본 대조

판정을 `outputs/yolo/sample/bus/review.json`에 적고 실행하면 `review.md`가 만들어진다.

```powershell
.\.venv\Scripts\python.exe outputs\yolo\review_sample.py bus
```
