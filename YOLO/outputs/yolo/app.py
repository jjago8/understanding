"""로컬 YOLO26 웹 서비스: 사진 1장을 검출/분할 모델 x conf 2종으로 추론해 비교한다."""

import hashlib
import io
import json
import os
import platform
import sys
import threading
import time
import uuid
from datetime import datetime
from importlib.metadata import version
from pathlib import Path

os.environ.setdefault("YOLO_OFFLINE", "true")  # 추론 중 외부 통신 차단

import numpy as np
from flask import Flask, abort, redirect, render_template_string, request, send_from_directory, url_for
from PIL import Image, ImageOps, UnidentifiedImageError

import flask
import torch
import torchvision
import ultralytics
from ultralytics import YOLO

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
RUNS = OUT / "runs"
MODEL_FILES = {"detect": "yolo26n.pt", "segment": "yolo26n-seg.pt"}
CONFS = (0.25, 0.50)
IMGSZ = 640
DEVICE = "cpu"
SAMPLES = Path(ultralytics.__file__).parent / "assets"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def rel(path):
    """YOLO 폴더 기준 상대 경로. 결과 파일에 PC 사용자 이름이 남지 않게 한다."""
    return Path(os.path.relpath(path, ROOT)).as_posix()


if missing := [n for n in MODEL_FILES.values() if not (ROOT / "models" / n).is_file()]:
    raise SystemExit(f"가중치 없음: {missing}. 먼저 download_models.py 를 실행하세요.")

MODELS = {task: YOLO(ROOT / "models" / name) for task, name in MODEL_FILES.items()}
LOCK = threading.Lock()  # 모델 객체는 동시 추론에 안전하지 않다


def run_inference(data, filename, run=None):
    """이미지 bytes를 추론하고 결과를 runs/<run_id>/ 에 저장한 뒤 run_id를 돌려준다."""
    with Image.open(io.BytesIO(data)) as raw:
        fmt = raw.format
        image = ImageOps.exif_transpose(raw).convert("RGB")

    run_id = datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    run = run or RUNS / run_id
    run.mkdir(parents=True, exist_ok=True)

    suffix = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp", "BMP": ".bmp"}.get(fmt, ".img")
    (run / f"input{suffix}").write_bytes(data)

    results = []
    for task, model in MODELS.items():
        for conf in CONFS:
            tag = f"{task}_conf{conf:.2f}"
            with LOCK:
                started = time.perf_counter()
                r = model.predict(image, imgsz=IMGSZ, device=DEVICE, conf=conf,
                                  retina_masks=task == "segment", save=False, verbose=False)[0]
                elapsed = (time.perf_counter() - started) * 1000

            Image.fromarray(r.plot()[..., ::-1]).save(run / f"{tag}.jpg", quality=92)

            masks = r.masks.data.cpu().numpy() > 0.5 if r.masks is not None else []
            detections = []
            for i, box in enumerate(r.boxes):
                det = {
                    "index": i,
                    "class_id": int(box.cls),
                    "class_name": r.names[int(box.cls)],
                    "score": round(float(box.conf), 4),
                    "box_xyxy": [round(v, 1) for v in box.xyxy[0].tolist()],
                }
                if task == "segment":
                    mask_dir = run / "masks" / tag
                    mask_dir.mkdir(parents=True, exist_ok=True)
                    Image.fromarray(masks[i].astype(np.uint8) * 255).save(mask_dir / f"{i:03d}.png")
                    det["mask_file"] = f"masks/{tag}/{i:03d}.png"
                    det["mask_area_px"] = int(masks[i].sum())
                detections.append(det)

            entry = {
                "task": task,
                "model": MODEL_FILES[task],
                "conf": conf,
                "image_size": {"width": image.width, "height": image.height},
                "result_image": f"{tag}.jpg",
                "boxes_json": f"{tag}.json",
                "inference_ms": round(elapsed, 1),
                "count": len(detections),
                "detections": detections,
            }
            write_json(run / f"{tag}.json", entry)
            results.append(entry)

    write_json(run / "manifest.json", {
        "run_id": run_id,
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "input": {
            "original_filename": filename,
            "saved_as": f"input{suffix}",
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
            "width": image.width,
            "height": image.height,
            "exif_orientation_applied": True,
        },
        "models": {t: {"file": f"models/{n}", "sha256": sha256(ROOT / "models" / n)}
                   for t, n in MODEL_FILES.items()},
        "packages": {
            "python": platform.python_version(),
            "ultralytics": ultralytics.__version__,
            "torch": torch.__version__,
            "torchvision": torchvision.__version__,
            "numpy": np.__version__,
            "pillow": Image.__version__,
            "flask": version("flask"),
        },
        "execution": {
            "location": "local",
            "os": platform.platform(),
            "python_executable": rel(sys.executable),
            "script": rel(__file__),
            "script_sha256": sha256(__file__),
            "output_dir": rel(run),
        },
        "settings": {"imgsz": IMGSZ, "device": DEVICE, "conf": list(CONFS), "retina_masks": "segment only"},
        "outputs": [{k: e[k] for k in ("task", "conf", "count", "result_image", "boxes_json", "inference_ms")}
                    for e in results],
    })
    return run_id


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

PAGE = """<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>로컬 YOLO26</title>
<style>
body{font-family:system-ui,sans-serif;max-width:1200px;margin:0 auto;padding:16px}
form{display:inline-block;margin:0 8px 8px 0}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
@media(max-width:700px){.grid{grid-template-columns:1fr}}
.card{border:1px solid #ccc;border-radius:8px;padding:12px}
.card>a img{width:100%;border-radius:4px}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{border-bottom:1px solid #eee;padding:4px;text-align:left}
td img{height:48px;background:#000}
.error{color:#b00020}
</style></head><body>
<h1>로컬 YOLO26 검출 · 분할</h1>
<p>imgsz={{ imgsz }}, device={{ device }}, conf 0.25 / 0.50 비교. 사진은 이 PC 밖으로 나가지 않습니다.</p>
<form method="post" action="/predict" enctype="multipart/form-data">
  <input type="file" name="image" accept="image/*" required> <button>분석</button>
</form><br>
{% for s in samples %}<form method="post" action="/sample/{{ s }}"><button>예시: {{ s }}</button></form>{% endfor %}
{% if error %}<p class="error">{{ error }}</p>{% endif %}
{% if manifest %}
<h2>{{ manifest.input.original_filename }} ({{ manifest.input.width }}×{{ manifest.input.height }})</h2>
<p>저장 위치: outputs/yolo/runs/{{ manifest.run_id }}/ ·
<a href="/runs/{{ manifest.run_id }}/manifest.json">manifest.json</a></p>
<div class="grid">
{% for r in results %}
<div class="card">
  <h3>{{ '검출' if r.task == 'detect' else '분할' }} · conf {{ '%.2f' % r.conf }} — {{ r.count }}개</h3>
  <p>{{ r.model }}, {{ r.inference_ms }} ms · <a href="/runs/{{ manifest.run_id }}/{{ r.boxes_json }}">JSON</a></p>
  <a href="/runs/{{ manifest.run_id }}/{{ r.result_image }}"><img src="/runs/{{ manifest.run_id }}/{{ r.result_image }}" alt="{{ r.task }} 결과"></a>
  <table><tr><th>#</th><th>클래스</th><th>점수</th><th>박스 (x1, y1, x2, y2)</th>{% if r.task == 'segment' %}<th>마스크</th>{% endif %}</tr>
  {% for d in r.detections %}<tr><td>{{ d.index }}</td><td>{{ d.class_name }}</td><td>{{ '%.3f' % d.score }}</td>
  <td>{{ d.box_xyxy|join(', ') }}</td>
  {% if r.task == 'segment' %}<td><a href="/runs/{{ manifest.run_id }}/{{ d.mask_file }}"><img src="/runs/{{ manifest.run_id }}/{{ d.mask_file }}" alt="mask {{ d.index }}"></a></td>{% endif %}
  </tr>{% endfor %}</table>
</div>
{% endfor %}
</div>
{% endif %}
</body></html>"""


def page(status=200, **context):
    samples = sorted(p.name for p in SAMPLES.glob("*.jpg"))
    return render_template_string(PAGE, imgsz=IMGSZ, device=DEVICE, samples=samples, **context), status


def handle(data, filename):
    try:
        run_id = run_inference(data, filename)
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError):
        return page(400, error="이미지 파일을 읽을 수 없습니다.")
    return redirect(url_for("show", run_id=run_id))


@app.get("/")
def index():
    return page()


@app.post("/predict")
def predict():
    upload = request.files.get("image")
    if not upload or not upload.filename:
        return page(400, error="사진 파일을 선택하세요.")
    return handle(upload.read(), upload.filename)


@app.post("/sample/<name>")
def sample(name):
    if name not in {p.name for p in SAMPLES.glob("*.jpg")}:
        abort(404)
    return handle((SAMPLES / name).read_bytes(), name)


@app.get("/result/<run_id>")
def show(run_id):
    run = RUNS / run_id
    if run.parent != RUNS or not (run / "manifest.json").is_file():
        abort(404)
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    results = [json.loads((run / o["boxes_json"]).read_text(encoding="utf-8")) for o in manifest["outputs"]]
    return page(manifest=manifest, results=results)


@app.get("/runs/<path:path>")
def files(path):
    return send_from_directory(RUNS, path)


@app.errorhandler(413)
def too_large(_):
    return page(413, error="파일은 20MB 이하만 올릴 수 있습니다.")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--image":  # 웹 없이 1장 처리해 sample/ 에 저장
        source = Path(sys.argv[2])
        run_inference(source.read_bytes(), source.name, OUT / "sample" / source.stem)
        print("saved:", rel(OUT / "sample" / source.stem))
        raise SystemExit
    app.run(host="127.0.0.1", port=8000, debug=False)
