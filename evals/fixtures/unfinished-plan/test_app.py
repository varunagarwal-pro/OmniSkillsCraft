import unittest

import app


class List(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(app.handle("GET", "/contacts", {}), (200, {"contacts": []}))
