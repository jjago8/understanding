"""검출 결과를 원본 위치와 연결한 검토 기록(review.md)을 만든다. 판정은 <sample>/review.json 에 적는다."""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent


def crop(image, box, path):
    marked = image.copy()
    ImageDraw.Draw(marked).rectangle(box, outline="red", width=3)
    x1, y1, x2, y2 = box
    marked.crop((max(x1 - 30, 0), max(y1 - 30, 0), min(x2 + 30, image.width), min(y2 + 30, image.height))).save(path)


def main(name):
    out = OUT / "sample" / name
    review = json.loads((out / "review.json").read_text(encoding="utf-8"))
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    image = Image.open(out / manifest["input"]["saved_as"]).convert("RGB")
    (out / "review").mkdir(exist_ok=True)
    md = [f"# 검토 기록: {manifest['input']['original_filename']}", "",
          f"- 날짜: {review['date']}", f"- 검토자: {review['reviewer']}", f"- 범위: {review['scope']}",
          "- 좌표는 원본 픽셀 (x1, y1, x2, y2). 빨간 상자가 해당 위치.", ""]
    md += ["## 범위와 한계", "", *[f"- {x}" for x in review["limits"]], ""]
    for task, verdicts in review["detections"].items():
        result = json.loads((out / f"{task}_conf0.25.json").read_text(encoding="utf-8"))
        if len(verdicts) != len(result["detections"]):
            raise SystemExit(f"{task}: 검출 수가 검토 기록과 다름. 다시 검토하세요.")
        md += [f"## {task} (conf 0.25)", "", "| # | 클래스 | 점수 | 좌표 | 판정 | 메모 | 원본 위치 |", "|---|---|---|---|---|---|---|"]
        for d in result["detections"]:
            verdict, memo = verdicts[str(d["index"])]
            file = f"review/{task}_{d['index']}.png"
            crop(image, [round(v) for v in d["box_xyxy"]], out / file)
            md.append(f"| {d['index']} | {d['class_name']} | {d['score']} | {d['box_xyxy']} | {verdict} | {memo} "
                      f"| <img src=\"{file}\" width=\"120\"> |")
        md.append("")
    md += ["## 검출되지 않은 후보", "", "| 대상 | 좌표 (눈으로 추정) | 판정 | 원본 위치 |", "|---|---|---|---|"]
    for i, item in enumerate(review["not_detected"]):
        file = f"review/missed_{i}.png"
        crop(image, item["box_xyxy"], out / file)
        md.append(f"| {item['what']} | {item['box_xyxy']} | {item['status']} | <img src=\"{file}\" width=\"120\"> |")
    md += ["", "정답 라벨이 없으므로 정확도(precision, recall)는 계산하지 않았다.", ""]
    (out / "review.md").write_text("\n".join(md), encoding="utf-8")
    print("saved: review.md")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "bus")
