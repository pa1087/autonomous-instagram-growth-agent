import os
import unittest
from unittest.mock import patch
from app.agents import GrowthOrchestrator, QualityAgent, ModelAgent

class AgentTests(unittest.TestCase):
    def test_baseline_pipeline_without_key(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY":""}):
            result=GrowthOrchestrator().run('mindful productivity','https://cdn.example.com/post.jpg')
        self.assertIn('#MindfulProductivity',result['caption'])
        self.assertEqual(len(result['agent_trace']),4)
        self.assertEqual(result['agent_trace'][2]['result']['model'],'baseline')
    def test_reject_http_media(self):
        self.assertFalse(QualityAgent().run('A sufficiently long caption for testing.','http://example.com/a.jpg')['passed'])
    def test_invalid_format(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY":""}):
            with self.assertRaises(ValueError): GrowthOrchestrator().run('creator growth','https://cdn.example.com/a.jpg','STORY')
if __name__=='__main__': unittest.main()
