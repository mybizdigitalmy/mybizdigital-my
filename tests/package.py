"""Exercise inventory guards without modifying the website or release folder."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from release import digest, verify


class PackageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.file = self.root / "index.html"
        self.file.write_bytes(b"approved")
        self.expected = {"index.html": digest(b"approved")}
        verify(self.root, self.expected, package=True)

    def rejected(self):
        with self.assertRaises(ValueError):
            verify(self.root, self.expected, package=True)

    def test_unreviewed_content(self):
        self.file.write_bytes(b"different")
        self.rejected()

    def test_absent_file(self):
        self.file.unlink()
        self.rejected()

    def test_hidden_extra_file(self):
        (self.root / ".env").write_bytes(b"fixture")
        self.rejected()

    def test_linked_file(self):
        try:
            (self.root / "alias").symlink_to(self.file)
        except OSError:
            self.skipTest("File links unavailable")
        self.expected["alias"] = self.expected["index.html"]
        self.rejected()


if __name__ == "__main__":
    unittest.main()
