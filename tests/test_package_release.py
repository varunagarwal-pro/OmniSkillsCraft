"""Verify the contents and modes of the npm archive rather than the Git index."""
import io
import shutil
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

from tests.scratch import fixture_root

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build
import package_release


class PackageArchive(unittest.TestCase):
    def setUp(self):
        self.scratch = Path(self.enterContext(tempfile.TemporaryDirectory(dir=fixture_root())))

    def test_extraction_rejects_mode_loss_or_unexpected_members(self):
        name = package_release.HELPERS[0]
        expected = package_release.inventory(ROOT)
        self.assertEqual(expected[name][1], 0o755)
        for member, raw, mode, error in (
                (name, (ROOT / name).read_bytes(), 0o644, "package mode"),
                ("private-skills/example/SKILL.md", b"private fixture", 0o644, "unexpected"),
                ("../outside", b"unexpected path", 0o644, "unsafe")):
            with self.subTest(member=member):
                archive = self.scratch / "fixture.tgz"
                with tarfile.open(archive, "w:gz") as contents:
                    header = tarfile.TarInfo("package/" + member)
                    header.mode, header.size = mode, len(raw)
                    contents.addfile(header, io.BytesIO(raw))
                with self.assertRaisesRegex(ValueError, error):
                    package_release.extract(archive, self.scratch / "unpacked", expected)

    @unittest.skipUnless(sys.platform == "linux" and all(shutil.which(x) for x in ("node", "npm", "dot", "bash")),
                         "building the supported archive requires Linux, Bash, Node.js, npm and Graphviz")
    def test_actual_linux_npm_archive_is_reproducible_and_runs_after_extraction(self):
        source = self.scratch / "repo"
        for name in [*package_release.NPM_FILES, "README.md", "LICENSE"]:
            before, after = ROOT / name, source / name
            after.parent.mkdir(parents=True, exist_ok=True)
            if before.is_dir():
                shutil.copytree(before, after)
            else:
                shutil.copyfile(before, after)
        build.write_plugins(source, [])
        excluded = ("sources/local", "tests/local", "temp/local", "private-skills/local", "skills/.env.local")
        for name in excluded:
            file = source / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("local fixture\n", encoding="utf-8")
        first = package_release.pack(source, self.scratch / "first")
        second = package_release.pack(source, self.scratch / "second")
        self.assertTrue(first["linux_smoke"])
        self.assertEqual(first, second)
        self.assertGreater(len(first["files"]), 100)
        for name in excluded:
            self.assertNotIn(name, first["files"])
        for helper in package_release.HELPERS:
            self.assertEqual(first["files"][helper]["mode"], "0755")
        for notice in ("LICENSE", "THIRD_PARTY_NOTICES.md", "licenses/superpowers.LICENSE"):
            self.assertIn(notice, first["files"])
