import tempfile
import unittest
from pathlib import Path
from scripts.figures import prediction_figure

class FigureTests(unittest.TestCase):
    def test_pdf(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"figure.pdf"
            prediction_figure(dict(actual=[1,2],predictions=[1,3],baseline_predictions=[1,1]),p)
            self.assertTrue(p.read_bytes().startswith(b"%PDF"))
