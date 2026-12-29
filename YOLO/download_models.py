"""공식 ultralytics 릴리스에서 가중치를 models/ 로 내려받는다. 처음 한 번만 실행한다."""

from pathlib import Path

from ultralytics.utils.downloads import attempt_download_asset

MODELS = Path(__file__).resolve().parent / "models"

MODELS.mkdir(exist_ok=True)
for name in ("yolo26n.pt", "yolo26n-seg.pt"):
    path = Path(attempt_download_asset(MODELS / name))
    if not path.is_file():
        raise SystemExit(f"내려받기 실패: {name}")
    print(name, path.stat().st_size, "bytes")
