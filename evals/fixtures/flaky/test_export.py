import unittest

from export import export


class Export(unittest.TestCase):
    def test_default(self):
        self.assertEqual(export([("tea", 3)]), ["tea;3.00 EUR"])

    def test_other_currency(self):
        self.assertEqual(export([("tea", 3)], currency="USD"), ["tea;3.00 USD"])


if __name__ == "__main__":
    unittest.main()
