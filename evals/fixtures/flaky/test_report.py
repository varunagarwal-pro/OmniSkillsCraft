import unittest

from report import total


class Report(unittest.TestCase):
    def test_total(self):
        self.assertEqual(total([("tea", 3), ("cup", 4.5)]), "Total: 7.50 EUR")


if __name__ == "__main__":
    unittest.main()
