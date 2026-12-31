import unittest

from contacts import import_contacts


class Import(unittest.TestCase):
    def test_spaces(self):
        self.assertEqual(import_contacts(" Ada , ada@example.com "), [{"name": "Ada", "email": "ada@example.com"}])

    def test_empty_name_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "2"):
            import_contacts("Ada,ada@example.com\n,x@example.com")
