import json
import tempfile
import unittest
from pathlib import Path

from scripts.pipeline import run


class PipelinePreflightTests(unittest.TestCase):
    def test_invalid_plans_leave_no_artifacts(self):
        cases = [
            [{"id": "a"}, {"id": "b", "depends_on": ["missing"]}],
            [{"id": "a", "depends_on": ["a"]}],
            [{"id": "a"}, {"id": "b", "depends_on": ["a", "a"]}],
            [{"id": "a"}, {"id": "b", "depends_on": [7]}],
            [{"id": 7}],
            [{"id": "a"}, {"id": "a"}],
        ]
        for tasks in cases:
            with self.subTest(tasks=tasks), tempfile.TemporaryDirectory() as root:
                plan = Path(root) / "plan.json"
                output = Path(root) / "run"
                plan.write_text(json.dumps({"tasks": tasks}), encoding="utf-8")
                with self.assertRaises(ValueError):
                    run(plan, output)
                self.assertFalse(output.exists())
