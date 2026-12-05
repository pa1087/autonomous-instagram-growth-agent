import unittest

from scripts.preflight import check_json, check_yaml


class PreflightTests(unittest.TestCase):
    def test_repository_content_json_is_valid(self):
        self.assertEqual(check_json(), [])

    def test_repository_workflow_yaml_is_valid(self):
        self.assertEqual(check_yaml(), [])


if __name__ == "__main__":
    unittest.main()
