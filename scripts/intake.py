"""Prepare a source-linked brief and attachment inventory for a modeling team."""
import argparse
import csv
import hashlib
import json
import re
import tempfile
from pathlib import Path

from docx import Document
from openpyxl import load_workbook
from pypdf import PdfReader


def digest(path):
    with path.open("rb") as handle:
        result = hashlib.sha256()
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            result.update(chunk)
        return result.hexdigest()


def sections(path):
    kind = path.suffix.lower()
    if kind == ".pdf":
        return [(f"page {i}", page.extract_text() or "")
                for i, page in enumerate(PdfReader(path).pages, 1)]
    if kind == ".docx":
        parts = []
        for i, block in enumerate(Document(path).iter_inner_content(), 1):
            if hasattr(block, "rows"):
                content = "\n".join(" | ".join(c.text for c in row.cells) for row in block.rows)
            else:
                content = block.text
            parts.append((f"block {i}", content))
        return parts
    if kind in {".txt", ".md"}:
        return [("document", path.read_text(encoding="utf-8-sig"))]
    raise ValueError("Expected a PDF, DOCX, Markdown or UTF-8 text brief")


def profile(rows):
    rows = iter(rows)
    fields = [str(cell or "") for cell in next(rows, ())]
    missing = [0] * len(fields)
    count = irregular = 0
    for row in rows:
        if all(value in ("", None) for value in row):
            continue
        count += 1
        irregular += len(row) != len(fields)
        for i in range(len(fields)):
            missing[i] += i >= len(row) or row[i] in ("", None)
    return dict(headers=fields, data_rows=count, missing_by_position=missing,
                irregular_width_rows=irregular)


def inventory(path):
    result = dict(filename=path.name, sha256=digest(path))
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as handle:
            result["tables"] = {"CSV": profile(csv.reader(handle))}
    elif path.suffix.lower() == ".xlsx":
        book = load_workbook(path, read_only=True, data_only=True)
        try:
            result["tables"] = {sheet.title: profile(sheet.values) for sheet in book}
        finally:
            book.close()
    return result


def prepare(brief, attachments, output):
    if output.exists():
        raise FileExistsError(f"Choose a new output directory: {output}")
    blocks = sections(brief)
    if not any(text.strip() for _, text in blocks):
        raise ValueError("No extractable text. Provide a transcription or OCR copy.")
    signals = re.compile(r"^\s*(?:(?:question|task|problem|part)\s+[0-9A-Z]\b|"
                         r"第[一二三四五六七八九十0-9]+问|问题[一二三四五六七八九十0-9]+|"
                         r"\d+[.)、]\s+|[•●]\s*)", re.I)
    candidates = [dict(location=label, excerpt=line.strip()) for label, content in blocks
                  for line in content.splitlines() if signals.match(line)]
    record = dict(brief=brief.name, sha256=digest(brief), candidates=candidates,
                  blank_sections=[label for label, body in blocks if not body.strip()],
                  attachments=[inventory(path) for path in attachments])
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "project"
        stage.mkdir()
        (stage / "brief.txt").write_text("\n\n".join(f"[{k}]\n{v}" for k, v in blocks),
                                        encoding="utf-8")
        (stage / "inventory.json").write_text(json.dumps(record, ensure_ascii=False, indent=2),
                                              encoding="utf-8")
        doc = Document()
        doc.add_heading(brief.stem, 0)
        doc.add_paragraph("Modeling decision sheet • Review candidates against the full brief.")
        for item in candidates:
            doc.add_paragraph(f"{item['location']} — {item['excerpt']}")
        if not candidates:
            doc.add_paragraph("No explicit task markers found. Identify the questions in brief.txt.")
        doc.add_heading("Decisions by subproblem", 1)
        table = doc.add_table(rows=1, cols=4)
        table.style = "Table Grid"
        for cell, name in zip(table.rows[0].cells, ["Requirement", "Data and units", "Method and baseline", "Validation"]):
            cell.text = name
        for item in candidates or [{}]:
            table.add_row().cells[0].text = item.get("excerpt", "")
        doc.save(stage / "decisions.docx")
        stage.rename(output)
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--data", type=Path, nargs="+", default=[])
    args = parser.parse_args()
    prepare(args.brief, args.data, args.output)
