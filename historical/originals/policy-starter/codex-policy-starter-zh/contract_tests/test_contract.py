"""公开行为契约测试；修改本文件必须通过治理类任务审批。"""
import unittest
from src.example import add

class ContractTest(unittest.TestCase):
    def test_public_behavior(self):
        self.assertEqual(add(0, 5), 5)
        self.assertEqual(add(-2, 2), 0)
