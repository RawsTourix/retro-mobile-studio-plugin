import json
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_plugin as bp

class PackageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.root = self.base / "source"
        self.expected = sorted([*bp.PAYLOAD,*bp.public_library(ROOT)])
        for name in self.expected:
            dest = self.root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, dest)
    def tearDown(self):
        self.tmp.cleanup()
    def test_identical_archives_and_private_exclusion(self):
        for name in ("assets/references/local/private.jpg", ".env",
                     "scripts/unknown.py", "assets/references/unapproved.png",
                     "library/historical/research-only/private.png"):
            dest = self.root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b"SYNTHETIC-PRIVATE-SENTINEL")
        a, b = self.base / "a.zip", self.base / "b.zip"
        ma = bp.build(self.root, a)
        mb = bp.build(self.root, b)
        self.assertEqual(ma["sha256"], mb["sha256"])
        self.assertEqual(a.read_bytes(), b.read_bytes())
        with zipfile.ZipFile(a) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(archive.namelist(), self.expected)
            self.assertEqual(ma["library_assets"],1152)
            for entry in archive.infolist():
                self.assertEqual(entry.date_time, (1980, 1, 1, 0, 0, 0))
                self.assertNotIn(b"SYNTHETIC-PRIVATE-SENTINEL", archive.read(entry))
    def test_library_asset_tamper(self):
        path=next(self.root/name for name in self.expected if name.startswith("library/historical/originals/"))
        path.write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError,"Historical source byte mismatch"):
            bp.build(self.root,self.base/"bad.zip")
    def test_library_index_tamper(self):
        p=self.root/"library/historical/index.json"
        p.write_bytes(p.read_bytes()+b" ")
        with self.assertRaisesRegex(ValueError,"Unreviewed library metadata"):
            bp.build(self.root,self.base/"bad.zip")
    def test_manifest_mismatch(self):
        p = self.root / ".codex-plugin/plugin.json"
        manifest = json.loads(p.read_text(encoding="utf-8"))
        manifest["version"] = "99.0.0"
        p.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Manifest mismatch"):
            bp.build(self.root, self.base / "bad.zip")
    def test_missing_file(self):
        (self.root / "assets/icon.svg").unlink()
        with self.assertRaisesRegex(ValueError, "Missing regular file"):
            bp.build(self.root, self.base / "bad.zip")
    def test_skill_mismatch(self):
        p = self.root / "skills/pixel-art/SKILL.md"
        p.write_text("---\nname: other\ndescription: test\n---\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "skill metadata"):
            bp.build(self.root, self.base / "bad.zip")
    def test_no_overwrite(self):
        out = self.base / "existing.zip"
        out.write_bytes(b"keep")
        with self.assertRaises(FileExistsError):
            bp.build(self.root, out)
        self.assertEqual(out.read_bytes(), b"keep")
    def test_symlink_rejected(self):
        p = self.root / "assets/icon.svg"
        target = self.base / "private.txt"
        target.write_text("SYNTHETIC")
        p.unlink()
        try:
            p.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable on this platform")
        with self.assertRaisesRegex(ValueError, "Symlink rejected"):
            bp.build(self.root, self.base / "bad.zip")

if __name__ == "__main__":
    unittest.main()
