import os
import unittest
from unittest.mock import patch, Mock
from app.agents import GrowthOrchestrator, QualityAgent, ModelAgent


class AgentTests(unittest.TestCase):
    def test_baseline_pipeline_without_paid_api(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "baseline", "OPENAI_API_KEY": ""}):
            result = GrowthOrchestrator().run("mindful productivity", "https://cdn.example.com/post.jpg")
        self.assertIn("#MindfulProductivity", result["caption"])
        self.assertEqual(len(result["agent_trace"]), 4)
        self.assertEqual(result["agent_trace"][2]["result"]["model"], "baseline")

    def test_ollama_request_and_json_response(self):
        payload = {"hook": "A hook", "angle": "An angle", "caption": "A useful caption for Instagram.",
                   "hashtags": ["#Test"], "sources": []}
        response = Mock()
        response.status_code = 200
        response.json.return_value = {"response": __import__("json").dumps(payload)}
        with patch.dict(os.environ, {"AI_PROVIDER": "ollama", "OLLAMA_MODEL": "llama3.2:3b"}):
            with patch("app.agents.requests.post", return_value=response) as post:
                result = ModelAgent().generate("testing", "IMAGE", {"research_status": "topic_seed_only"})
        self.assertEqual(result["model"], "llama3.2:3b")
        self.assertEqual(result["hook"], "A hook")
        self.assertEqual(post.call_args.args[0], "http://127.0.0.1:11434/api/generate")

    def test_reject_http_media(self):
        self.assertFalse(QualityAgent().run("A sufficiently long caption for testing.", "http://example.com/a.jpg")["passed"])

    def test_invalid_format(self):
        with patch.dict(os.environ, {"AI_PROVIDER": "baseline"}):
            with self.assertRaises(ValueError):
                GrowthOrchestrator().run("creator growth", "https://cdn.example.com/a.jpg", "STORY")


if __name__ == "__main__":
    unittest.main()
