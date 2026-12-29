"""설정 선택 근거 확인용: bus.jpg를 imgsz, conf를 바꿔 검출하고 experiment.json에 기록한다."""

import json
import os
import statistics
import time
from pathlib import Path

os.environ.setdefault("YOLO_OFFLINE", "true")

from ultralytics import YOLO

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
IMAGE = OUT / "sample" / "bus" / "input.jpg"


def main():
    model = YOLO(ROOT / "models" / "yolo26n.pt")
    model.predict(IMAGE, device="cpu", verbose=False)  # 첫 실행의 준비 시간은 재지 않는다
    results = []
    for imgsz in (640, 1280):
        for conf in (0.10, 0.25, 0.50):
            times = []
            for _ in range(5):
                started = time.perf_counter()
                r = model.predict(IMAGE, imgsz=imgsz, conf=conf, device="cpu", verbose=False)[0]
                times.append((time.perf_counter() - started) * 1000)
            found = [{"class_name": r.names[int(b.cls)], "score": round(float(b.conf), 3),
                      "box_xyxy": [round(v) for v in b.xyxy[0].tolist()]} for b in r.boxes]
            results.append({"imgsz": imgsz, "conf": conf, "median_ms": round(statistics.median(times), 1),
                            "count": len(found), "detections": found})
            print(imgsz, conf, results[-1]["median_ms"], "ms",
                  [(d["class_name"], d["score"], d["box_xyxy"]) for d in found])
    data = {"image": "sample/bus/input.jpg", "model": "yolo26n.pt", "device": "cpu", "repeats": 5, "results": results}
    (OUT / "experiment.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
