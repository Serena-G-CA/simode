"""Optional Streamlit smoke checks, run with requirements-studio.txt installed."""
import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest

class StudioSmoke(unittest.TestCase):
    def test_method_library(self):
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"studio.py")).run()
        self.assertFalse(app.exception)
        app.sidebar.radio[0].set_value("Method library").run()
        self.assertFalse(app.exception)
        app.text_area[0].set_value("integer scheduling binary assignment").run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Mixed-integer programming" in e.label for e in app.expander))
    def test_workspace_routes(self):
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"studio.py")).run()
        for mode in ("Inspect manifest","Modeling examples","Model search"):
            app.sidebar.radio[0].set_value(mode).run()
            self.assertFalse(app.exception)
