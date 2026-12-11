import unittest
from app.agents import GrowthOrchestrator, QualityAgent
class AgentTests(unittest.TestCase):
    def test_pipeline(self):
        result=GrowthOrchestrator().run('mindful productivity','https://cdn.example.com/post.jpg')
        self.assertIn('#MindfulProductivity',result['caption'])
        self.assertEqual(len(result['agent_trace']),4)
    def test_reject_http_media(self):
        self.assertFalse(QualityAgent().run('A sufficiently long caption for testing.','http://example.com/a.jpg')['passed'])
    def test_invalid_format(self):
        with self.assertRaises(ValueError): GrowthOrchestrator().run('creator growth','https://cdn.example.com/a.jpg','STORY')
if __name__=='__main__': unittest.main()
