from pathlib import Path
import tempfile
import unittest

from vault import initialize, replace_secret, snapshot


class ReplaceSecretTest(unittest.TestCase):
    def setUp(self):
        scratch = Path(__file__).resolve().parent / "temp"
        scratch.mkdir(exist_ok=True)
        self.directory = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.directory.cleanup)
        self.database = Path(self.directory.name) / "vault.sqlite"
        initialize(self.database)

    def test_success_persists_replacement_and_audit(self):
        replace_secret(self.database, "new")
        self.assertEqual(snapshot(self.database), ("new", [("new",)]))

    def test_exception_restores_previous_value(self):
        def interrupted():
            raise RuntimeError("audit interrupted")

        with self.assertRaisesRegex(RuntimeError, "audit interrupted"):
            replace_secret(self.database, "new", interrupted)
        self.assertEqual(snapshot(self.database), ("old", []))


if __name__ == "__main__":
    unittest.main()
