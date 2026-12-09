import tempfile
import unittest
from pathlib import Path

from docx import Document
from openpyxl import Workbook
from scripts.intake import prepare
from benchmarks.tennis import evaluate


class IntakeTests(unittest.TestCase):
    def test_docx_tables_and_workbook(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            doc = Document()
            doc.add_paragraph("Question 1. Forecast demand")
            doc.add_table(rows=1, cols=1).cell(0, 0).text = "units per day"
            doc.save(root / "brief.docx")
            book = Workbook()
            book.active.append(["day", "units"])
            book.active.append([1, None])
            book.save(root / "data.xlsx")
            folder = root / "project"
            record = prepare(root / "brief.docx", [root / "data.xlsx"], folder)
            self.assertEqual(record["candidates"][0]["location"], "block 1")
            self.assertIn("units per day", (folder / "brief.txt").read_text())
            self.assertEqual(record["attachments"][0]["tables"]["Sheet"]["missing_by_position"], [0, 1])
            self.assertEqual(len(Document(folder / "decisions.docx").tables[0].rows), 2)
            with self.assertRaises(FileExistsError):
                prepare(root / "brief.docx", [], folder)

    def test_blank_brief(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "blank.txt"
            path.write_text(" ")
            with self.assertRaises(ValueError):
                prepare(path, [], path.with_suffix(".out"))

    def test_no_point_crosses_match_boundary(self):
        header = b"match_id,point_no,server,point_victor\n"
        rows = b"a,1,1,1\na,2,1,2\nb,1,2,2\n"
        result = evaluate(header + rows, {"b"})
        import math
        self.assertAlmostEqual(result["pooled_log_loss"]["server_and_previous_point"], -math.log(2/3))
