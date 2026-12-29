# OCR

표 이미지(`input/`)를 검색·복사할 수 있는 표로 바꾼다. 결과는 `outputs/ocr/<표 이름>/`.

## 설치 (처음 한 번, 이 폴더에서)

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

영어 OCR 모델은 첫 실행 때 사용자 폴더의 `.paddlex\official_models\`로 자동으로 내려받는다.

## 실행

```powershell
$env:PYTHONUTF8='1'
.\.venv\Scripts\python.exe outputs\ocr\run_ocr.py
.\.venv\Scripts\python.exe outputs\ocr\build_tables.py
```

- `run_ocr.py`: 원시 OCR JSON, 텍스트·좌표, 영역 시각화, manifest 저장
- `build_tables.py`: 행·열 연결, `corrections.json` 반영, `table.csv`, `document.md`, 셀별 원본 좌표 `cells.csv`, 수정 위치 이미지 `review/` 생성 (검토 기록은 `reviews.json`에 적는다)
- 추론 엔진은 `onnxruntime`. 작업한 PC에서는 Windows Smart App Control이 `paddlepaddle`의 `libpaddle.pyd`를 차단했다.
- 표의 열 위치는 제공된 두 이미지에 맞춰 `build_tables.py`에 적혀 있다. 다른 표에는 그대로 쓸 수 없다.
