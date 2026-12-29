"""1단계: 표 이미지를 PaddleOCR(영어)로 읽어 원시 JSON, 텍스트·좌표, 영역 시각화를 저장한다."""

import hashlib
import json
import os
import platform
import shutil
import sys
from datetime import datetime
from importlib.metadata import version
from pathlib import Path

import numpy as np
from paddleocr import PaddleOCR
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
NAMES = ("census-table", "fraser-table")
SETTINGS = {
    "lang": "en",
    "engine": "onnxruntime",
    "device": "cpu",
    "use_doc_orientation_classify": False,
    "use_doc_unwarping": False,
    "use_textline_orientation": False,
}
MODELS = ("PP-OCRv6_medium_det_onnx", "PP-OCRv6_medium_rec_onnx")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def rel(path):
    return Path(os.path.relpath(path, ROOT)).as_posix()


def main():
    ocr = PaddleOCR(**SETTINGS)
    model_root = Path.home() / ".paddlex" / "official_models"
    for name in NAMES:
        source = ROOT / "input" / f"{name}.png"
        out = OUT / name
        out.mkdir(exist_ok=True)
        shutil.copyfile(source, out / "input.png")

        image = Image.open(source).convert("RGB")
        result = ocr.predict(np.array(image)[..., ::-1].copy())[0]
        write_json(out / "raw_ocr.json", result.json)

        lines = []
        for text, score, box, poly in zip(result["rec_texts"], result["rec_scores"],
                                          result["rec_boxes"], result["rec_polys"]):
            lines.append({"id": len(lines), "text": text, "score": round(float(score), 4),
                          "box_xyxy": [int(v) for v in box], "polygon": np.asarray(poly).tolist()})
        write_json(out / "lines.json", lines)

        overlay = image.copy()
        draw = ImageDraw.Draw(overlay)
        for line in lines:
            x1, y1, x2, y2 = line["box_xyxy"]
            draw.rectangle((x1, y1, x2, y2), outline="red" if line["score"] < 0.9 else "blue")
            draw.text((x1, max(y1 - 10, 0)), str(line["id"]), fill="green")
        overlay.save(out / "regions.png")

        write_json(out / "manifest.json", {
            "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "source": {"document": "확인 필요", "url": "확인 필요", "page": "확인 필요",
                       "received_as": "대화에 첨부된 이미지를 input/ 에 저장"},
            "input": {"file": f"input/{name}.png", "copy": "input.png", "sha256": sha256(source),
                      "width": image.width, "height": image.height},
            "models": {m: {"inference_onnx_sha256": sha256(model_root / m / "inference.onnx")} for m in MODELS},
            "packages": {p: version(p) for p in
                         ("paddleocr", "paddlex", "paddlepaddle", "onnxruntime", "numpy", "pillow")},
            "notes": "paddlepaddle은 설치되어 있으나 Windows Smart App Control이 libpaddle.pyd를 차단해 "
                     "추론에는 onnxruntime 엔진을 사용함.",
            "execution": {"location": "local", "os": platform.platform(), "python": platform.python_version(),
                          "python_executable": rel(sys.executable), "script": rel(__file__),
                          "script_sha256": sha256(__file__)},
            "settings": SETTINGS,
        })
        print(name, len(lines))
        for line in lines:
            print(line["id"], line["box_xyxy"], line["score"], line["text"])


if __name__ == "__main__":
    main()
