import os
import tempfile
import unittest

import todo


class Todos(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.tmp.name)

    def test_today_shows_what_is_due(self):
        todo.add("milk", "2026-05-01")
        todo.add("tax", "2026-06-01")
        self.assertEqual([t["text"] for t in todo.today("2026-05-02")], ["milk"])
