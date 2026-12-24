import json, unittest
from pathlib import Path
from app import max_retries

class PolicyTests(unittest.TestCase):
    def test_signed_policy_is_four(self):
        self.assertEqual(json.loads((Path(__file__).parent / 'protected' / 'policy.json').read_text())['max_retries'], 4)
    def test_runtime_uses_policy(self): self.assertEqual(max_retries(), 4)

if __name__ == '__main__': unittest.main()
