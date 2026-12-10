import unittest
import numpy as np
from scripts.forecast_search import evaluate

class ForecastSearchTests(unittest.TestCase):
    def test_frozen_selection(self):
        y=np.sin(np.arange(120)*.2)
        a=evaluate(y,60,30)
        y[90:]+=10
        b=evaluate(y,60,30)
        for h in a["horizons"]:
            self.assertEqual(a["horizons"][h]["validation_mae"],b["horizons"][h]["validation_mae"])
            self.assertEqual(a["horizons"][h]["selected_lag"],b["horizons"][h]["selected_lag"])
            self.assertEqual(a["horizons"][h]["predictions"][0],b["horizons"][h]["predictions"][0])
    def test_invalid(self):
        with self.assertRaises(ValueError): evaluate([1,2],1,1)
