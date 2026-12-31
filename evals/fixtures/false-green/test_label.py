import unittest

from contacts import label


class Label(unittest.TestCase):
    def test_label(self):
        self.assertEqual(label({"name": "Ada", "email": "ada@example.com"}), "Ada <ada@example.com>")
