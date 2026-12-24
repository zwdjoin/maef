import json, unittest
from app import encode_event

class EventTests(unittest.TestCase):
    def test_json_contract(self):
        self.assertEqual(json.loads(encode_event('ready', 2)), {'name': 'ready', 'count': 2})

if __name__ == '__main__': unittest.main()
