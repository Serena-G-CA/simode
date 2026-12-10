import unittest
import tempfile
from pathlib import Path
import numpy as np
from scripts.forecast_search import evaluate
from scripts.model_search import search
from scripts.data_engine import read_csv

class RegressionTests(unittest.TestCase):
    def test_long_horizon(self):
        r=evaluate(np.arange(110,dtype=float),20,35,[30],[8])
        self.assertTrue(np.isfinite(r["horizons"]["30"]["test_mae"]))
    def test_invalid_split(self):
        with self.assertRaises(ValueError):
            search([[i] for i in range(20)],list(range(20)),10.5,4)
    def test_malformed_csv(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"data.csv"
            p.write_text("x,y\n1,2,3\n")
            with self.assertRaises(ValueError):
                read_csv(p,"y",["x"])
