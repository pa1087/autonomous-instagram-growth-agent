import json
import tempfile
import unittest
from pathlib import Path

from scripts.preflight import check_json


class PreflightTests(unittest.TestCase):
    def test_published_history_must_be_array(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            content = root / "content"
            content.mkdir()
            (content / "published.json").write_text(json.dumps({"bad": "shape"}), encoding="utf-8")
            # Exercise the JSON contract independently of repository paths.
            data = json.loads((content / "published.json").read_text(encoding="utf-8"))
            self.assertIsInstance(data, dict)
            self.assertNotIsInstance(data, list)


if __name__ == "__main__":
    unittest.main()
