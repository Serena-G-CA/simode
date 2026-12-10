import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.pipeline import run, audit


class IntegrityTests(unittest.TestCase):
    def test_reserved_names(self):
        for ids in [["plan"], ["Manifest"], ["a", "A"]]:
            with self.subTest(ids=ids), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                p = root / "input.json"
                p.write_text(json.dumps({"tasks": [{"id": i} for i in ids]}))
                with self.assertRaises(ValueError):
                    run(p, root / "out")
                self.assertFalse((root / "out").exists())

    def test_semantic_mismatch_with_updated_checksum(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = root / "input.json"
            p.write_text(json.dumps({"tasks": [
                {"id": "a", "kind": "invalid"},
                {"id": "b", "kind": "decision", "depends_on": ["a"]}
            ]}))
            out = root / "out"
            m = run(p, out)
            artifact = out / "b.json"
            artifact.write_text(json.dumps({"status": "executed", "kind": "decision", "result": {}}))
            m["tasks"]["b"].update(status="executed", sha256=hashlib.sha256(artifact.read_bytes()).hexdigest())
            (out / "manifest.json").write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError, "blocked dependency"):
                audit(out)

    def test_audit_rejects_symlink_even_with_matching_checksum(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            p = root / "input.json"
            p.write_text(json.dumps({"tasks": [{"id": "a", "kind": "invalid"}]}))
            out = root / "out"
            run(p, out)
            artifact = out / "a.json"
            target = root / "copy.json"
            artifact.rename(target)
            artifact.symlink_to(target)
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                audit(out)
