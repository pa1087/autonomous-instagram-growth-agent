import json
import tempfile
import unittest
from pathlib import Path
from agent.content_engine import choose_post, load_history, save_history

class ContentEngineTests(unittest.TestCase):
    def test_choose_unused_content(self):
        items = [{"id":"a","text":"A"},{"id":"b","text":"B"}]
        chosen = choose_post(items, [{"content_id":"a"}])
        self.assertEqual(chosen["id"], "b")

    def test_exhausted_library_fails(self):
        with self.assertRaises(RuntimeError):
            choose_post([{"id":"a"}], [{"content_id":"a"}])

    def test_save_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "published.json"
            path.write_text("[]", encoding="utf-8")
            save_history({"date":"2026-01-01"}, path)
            self.assertEqual(json.loads(path.read_text())[0]["date"], "2026-01-01")

if __name__ == "__main__":
    unittest.main()
