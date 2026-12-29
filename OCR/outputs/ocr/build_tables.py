"""2단계: lines.json의 좌표로 행·열을 연결하고 corrections.json을 반영해 table.csv, document.md를 만든다.

원시 OCR 결과(raw_ocr.json, lines.json)는 바꾸지 않는다.
사람이 원본과 대조해 고칠 내용은 <표>/corrections.json 에 추가한 뒤 이 스크립트를 다시 실행한다.
"""

import csv
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent
MATURITY = ["within_15_days", "days_16_30", "days_31_60", "days_61_90", "days_91_to_6m", "over_6_months"]

TABLES = {
    "census-table": {
        "title": "Table 1 — Gross area and population, 1910",
        "unit": "면적: square miles / 인구: 명 (1910)",
        "data_y": (110, 440),
        "label_right": 672,
        "columns": {"gross_area_sq_mi": (672, 856), "population_1910": (856, 2000)},
        "footer": ["¹ Population in 1903.", "² Population in 1912."],
    },
    "fraser-table": {
        "title": "No. 11 — Holdings of bills discounted and bills bought by Federal Reserve Banks, by maturities, 1934–35",
        "unit": "In thousands of dollars",
        "data_y": (255, 1290),
        "label_right": 270,
        "columns": dict(zip(["total"] + MATURITY, [(270, 366), (366, 455), (455, 543), (543, 631),
                                                   (631, 720), (720, 808), (808, 2000)])),
        "footer": ["Back figures.—See Annual Report for 1934 (table 26) and similar tables in previous annual reports."],
    },
}


def center_x(line):
    return (line["box_xyxy"][0] + line["box_xyxy"][2]) / 2


def build_rows(name, lines):
    """왼쪽 항목명을 행의 기준으로 삼고, 숫자는 윗변(y1)이 가장 가까운 행의 해당 열에 넣는다."""
    cfg = TABLES[name]
    top, bottom = cfg["data_y"]
    body = [l for l in lines if top <= l["box_xyxy"][1] <= bottom]
    labels = sorted((l for l in body if center_x(l) < cfg["label_right"]), key=lambda l: l["box_xyxy"][1])

    rows, section, year, parent = [], "", "", ""
    for label in labels:
        text = re.sub(r"[\s.\-:·]+$", "", label["text"])
        if name == "fraser-table":
            if text.startswith("Bills"):
                section, year = text, ""
                continue
            match = re.match(r"^(19\d\d)\s*[—\-–]*\s*(.*)$", text)
            if match:
                year, text = match.group(1), match.group(2)
            text = re.sub(r"\.(?=\d)", ". ", text)
            row = {"section": section, "year": year, "date": text}
            key = f"{section} / {year} {text}"
        else:
            indent = label["box_xyxy"][0]
            row = {"area": text, "parent": parent if indent > 50 and indent < 80 else ""}
            if indent < 50:
                parent = text
            key = text
        row.update({c: "" for c in cfg["columns"]})
        if name == "census-table":
            row["note"] = ""
        rows.append({"key": key, "y": label["box_xyxy"][1], "values": row, "source_ids": {"label": label["id"]}})

    for line in body:
        if center_x(line) < cfg["label_right"]:
            continue
        column = next(c for c, (a, b) in cfg["columns"].items() if a <= center_x(line) < b)
        row = min(rows, key=lambda r: abs(r["y"] - line["box_xyxy"][1]))
        if abs(row["y"] - line["box_xyxy"][1]) > 12 or row["values"][column]:
            raise ValueError(f"{name}: 줄 {line['id']} {line['text']!r} 의 위치를 정할 수 없음")
        row["values"][column] = re.sub(r"[,\s]", "", line["text"])
        row["source_ids"][column] = line["id"]
    return rows


def number(value):
    return int(value) if value else 0


def checksums(name, rows):
    """표 안의 합계 관계로 검산한다. (설명, 기대값, 계산값) 목록을 돌려준다."""
    checks = []
    if name == "fraser-table":
        for row in rows:
            v = row["values"]
            checks.append((f"{row['key']}: 만기별 합 = Total", number(v["total"]), sum(number(v[c]) for c in MATURITY)))
    else:
        by_key = {r["key"]: r["values"] for r in rows}
        total = by_key["United States, with outlying possessions"]
        inner = by_key["United States, exclusive of outlying possessions"]
        outer = by_key["Outlying possessions"]
        children = [r["values"] for r in rows if r["values"]["parent"] == "Outlying possessions"]
        for column in ("gross_area_sq_mi", "population_1910"):
            checks.append((f"{column}: 본토 + 속령 = 전체", number(total[column]),
                           number(inner[column]) + number(outer[column])))
            checks.append((f"{column}: 속령 하위 {len(children)}개 합 = 속령", number(outer[column]),
                           sum(number(c[column]) for c in children)))
    return checks


def locate(name, lines, row, column):
    """셀의 원본 위치. OCR 줄이 있으면 그 상자, 없으면 열 범위와 행 높이로 정한다."""
    cfg = TABLES[name]
    source = {"area": "label", "date": "label", "note": "population_1910"}.get(column, column)
    if source in row["source_ids"]:
        line = lines[row["source_ids"][source]]
        return line["id"], line["text"], line["box_xyxy"]
    left, right = cfg["columns"][column]
    return "", "", [left, row["y"], min(right, cfg["width"]), row["y"] + 20]


def write_cells(name, out, lines, rows, fixes):
    """모든 값을 원본 좌표와 연결한 cells.csv를 쓰고, 수정·확인 필요 셀은 원본을 잘라 review/에 저장한다."""
    image = Image.open(out / "input.png").convert("RGB")
    cfg = TABLES[name] | {"width": image.width}
    TABLES[name] = cfg
    status = {(f["row"], f["column"]): f["status"] for f in fixes}
    label_column = "area" if name == "census-table" else "date"
    records = []
    for row in rows:
        for column in [label_column, *cfg["columns"], *(["note"] if name == "census-table" else [])]:
            value = row["values"][column]
            if column == "note" and not value:
                continue
            line_id, text, box = locate(name, lines, row, column)
            default = "OCR 그대로" if column == label_column or line_id != "" else "원본 빈칸"
            records.append({"row": row["key"], "column": column, "value": value, "ocr_line_id": line_id,
                            "ocr_text": text, "x1": box[0], "y1": box[1], "x2": box[2], "y2": box[3],
                            "status": status.get((row["key"], column), default)})
    with (out / "cells.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)

    (out / "review").mkdir(exist_ok=True)
    by_cell = {(r["row"], r["column"]): r for r in records}
    for number_, fix in enumerate(fixes, 1):
        record = by_cell[(fix["row"], fix["column"])]
        box = [record[k] for k in ("x1", "y1", "x2", "y2")]
        area = (max(box[0] - 40, 0), max(box[1] - 20, 0), min(box[2] + 40, image.width), min(box[3] + 20, image.height))
        marked = image.copy()
        ImageDraw.Draw(marked).rectangle((box[0] - 2, box[1] - 2, box[2] + 2, box[3] + 2), outline="red")
        crop = marked.crop(area)
        crop.resize((crop.width * 3, crop.height * 3), Image.LANCZOS).save(out / "review" / f"{number_:02d}.png")
        fix["location"] = f"x {box[0]}–{box[2]}, y {box[1]}–{box[3]}"
        if record["ocr_line_id"] != "":
            fix["location"] += f" (줄 {record['ocr_line_id']})"
        fix["image"] = f"![{number_:02d}](review/{number_:02d}.png)"


def cell(value):
    return value if value else "—"


def main():
    for name, cfg in TABLES.items():
        out = OUT / name
        lines = json.loads((out / "lines.json").read_text(encoding="utf-8"))
        rows = build_rows(name, lines)
        fixes_path = out / "corrections.json"
        fixes = json.loads(fixes_path.read_text(encoding="utf-8")) if fixes_path.exists() else []

        for fix in fixes:
            row = next((r for r in rows if r["key"] == fix["row"]), None)
            if row is None or fix["column"] not in row["values"]:
                raise ValueError(f"{name}: corrections.json 대상 없음: {fix['row']} / {fix['column']}")
            if fix["status"] == "수정":
                if row["values"][fix["column"]] != fix["before"]:
                    raise ValueError(f"{name}: {fix['row']} / {fix['column']} 의 현재 값이 before와 다름")
                row["values"][fix["column"]] = fix["after"]

        headers = list(rows[0]["values"])
        with (out / "table.csv").open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            writer.writerows(r["values"] for r in rows)

        checks = checksums(name, rows)
        write_cells(name, out, lines, rows, fixes)
        failed = [c for c in checks if c[1] != c[2]]
        low = [l for l in lines if l["score"] < 0.9]
        used = {i for r in rows for i in r["source_ids"].values()}
        unused = [l for l in lines if l["id"] not in used]
        manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))

        md = [f"# {cfg['title']}", "", f"- 단위: {cfg['unit']}",
              f"- 출처: {manifest['source']['document']} / 원문 페이지: {manifest['source']['page']}",
              "- 파일: [원본 사본](input.png) · [영역 시각화](regions.png) · [CSV](table.csv) · "
              "[셀별 원본 위치](cells.csv) · [텍스트·좌표](lines.json) · [원시 OCR](raw_ocr.json) · [manifest](manifest.json)",
              "- `—`는 원본에 값이 없는 칸(점선)입니다.", "",
              "## 처리 범위", "",
              f"- 표에 넣은 것: 데이터 {len(rows)}행의 항목명과 숫자. OCR이 읽은 {len(lines)}줄 중 {len(used)}줄을 셀에 연결했습니다.",
              "- OCR 값을 그대로 쓰지 않은 것: 열 이름(영문), 단위, 표 아래 설명 문구는 원본을 보고 코드에 직접 적었습니다.",
              "- 행·열 위치 규칙은 이 이미지에 맞춰 정했습니다. 다른 표에는 적용되지 않습니다.",
              f"- 셀에 연결하지 않은 {len(unused)}줄(제목, 머리글, 구역명, 각주 등): "
              + ", ".join(f"`{l['text']}`" for l in unused), "",
              "## 표", "",
              "| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
        md += ["| " + " | ".join(cell(r["values"][h]) for h in headers) + " |" for r in rows]
        md += ["", *[f"{t}  " for t in cfg["footer"]], "", "## 확인 필요", ""]
        pending = [f for f in fixes if f["status"] == "확인 필요"]
        md += [f"- [ ] {f['row']} / {f['column']} — {f['location']}: {f['reason']}<br>{f['image']}" for f in pending]
        md += [f"- [ ] 검산 불일치 — {d}: 표 {a}, 계산 {b}" for d, a, b in failed]
        if manifest["source"]["page"] == "확인 필요":
            md.append("- [ ] 출처 문서명·URL·원문 페이지 (manifest.json)")
        done = [f for f in fixes if f["status"] == "확인 완료"]
        if done:
            md += ["", "## 확인 완료", ""]
            md += [f"- [x] {f['row']} / {f['column']} — {f['location']}: {f['reason']}<br>{f['image']}" for f in done]
        md += ["", "## 수정 내역", "", "| 행 | 열 | OCR 값 | 수정 값 | 원본 위치 (px) | 원본 (빨간 상자) | 근거 |", "|---|---|---|---|---|---|---|"]
        md += [f"| {f['row']} | {f['column']} | {cell(f['before'])} | {cell(f['after'])} | {f['location']} | {f['image']} | {f['reason']} |"
               for f in fixes if f["status"] == "수정"]
        md += ["", "자동 정리 규칙: 숫자의 쉼표·공백 제거, 항목명 끝의 점선 제거, 연도(1934/1935)를 별도 열로 분리.",
               "", "## 검산", "", f"{len(checks)}건 중 {len(checks) - len(failed)}건 일치. "
               "검산은 합이 맞는지만 확인하며, 항목명과 합이 상쇄되는 오류는 잡지 못합니다.",
               "", "## 검토 기록", "", "| 날짜 | 검토자 | 범위 | 방법 | 결과 |", "|---|---|---|---|---|"]
        reviews = json.loads((out / "reviews.json").read_text(encoding="utf-8"))
        md += [f"| {r['date']} | {r['by']} | {r['scope']} | {r['method']} | {r['result']} |" for r in reviews]
        md += ["", "## OCR 점수 0.9 미만", ""]
        md += [f"- 줄 {l['id']}: `{l['text']}` ({l['score']})" for l in low] or ["없음"]
        md += ["", "## 고치는 방법", "",
               "`corrections.json`에 `row`, `column`, `before`, `after`, `status`(`수정`, `확인 필요`, `확인 완료`), "
               "`reason`을 추가하고 `build_tables.py`를 다시 실행합니다. document.md를 직접 고치면 덮어써집니다.", ""]
        (out / "document.md").write_text("\n".join(md), encoding="utf-8")

        print(name, f"rows={len(rows)} checks={len(checks) - len(failed)}/{len(checks)} fixes={len(fixes)}")
        for d, a, b in failed:
            print("  FAIL", d, a, b)


if __name__ == "__main__":
    main()
