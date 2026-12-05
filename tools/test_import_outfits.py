import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parent / "import_outfits.py"

class ImporterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.pack = self.base / "pack"
        self.root = self.base / "site"
        self.pack.mkdir()
        self.root.mkdir()
        self.raw = b'{"synthetic_test":true}\r\n'
        (self.pack / "sample.json").write_bytes(self.raw)
        self.entry = {"name":"Synthetic test", "creator":"Test fixture",
                      "character":"Female","version":"Legacy","file":"sample.json"}
        self.manifest = self.pack / "manifest.json"

    def run_import(self, rows, *flags):
        self.manifest.write_text(json.dumps({"outfits":rows}), encoding="utf-8")
        return subprocess.run([sys.executable,str(SCRIPT),"--pack",str(self.manifest),
                               "--root",str(self.root),*flags],capture_output=True,text=True)

    def test_permission_required(self):
        self.assertNotEqual(self.run_import([self.entry],"--apply").returncode,0)
        self.assertFalse((self.root / "outfits-public.json").exists())

    def test_dry_run(self):
        result = self.run_import([self.entry],"--authorized")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertFalse((self.root / "outfits-public.json").exists())

    def test_apply_and_repeat(self):
        rows = [self.entry, dict(self.entry,name="Duplicate")]
        for _ in range(2):
            result = self.run_import(rows,"--authorized","--apply")
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            catalog = json.loads((self.root / "outfits-public.json").read_text())
            self.assertEqual(len(catalog["outfits"]),1)
            item = catalog["outfits"][0]
            self.assertEqual(item["id"],hashlib.sha256(self.raw).hexdigest())
            self.assertEqual((self.root / item["file"]).read_bytes(),self.raw)
            self.assertEqual(item["creator"],"Test fixture")
            self.assertEqual(item["character"],"Female")

    def test_reject_invalid(self):
        (self.pack / "bad.txt").write_text("<html>not a config</html>")
        (self.base / "outside.json").write_text("{}")
        rows = [dict(self.entry,file="bad.txt"),dict(self.entry,file="../outside.json"),
                dict(self.entry,creator="")]
        result = self.run_import(rows,"--authorized","--apply")
        self.assertEqual(result.returncode,1)
        self.assertFalse((self.root/"outfits-public.json").exists())

    def test_failed_batch_preserves_existing_catalog(self):
        first = self.run_import([self.entry],"--authorized","--apply")
        self.assertEqual(first.returncode,0,first.stderr)
        before = (self.root / "outfits-public.json").read_bytes()
        (self.pack / "next.json").write_text('{"synthetic_test":2}')
        second = dict(self.entry,file="next.json")
        invalid = dict(self.entry,file="missing.json")
        result = self.run_import([second,invalid],"--authorized","--apply")
        self.assertEqual(result.returncode,1)
        self.assertEqual((self.root / "outfits-public.json").read_bytes(),before)
        self.assertEqual(len(list((self.root / "outfit-assets").iterdir())),1)

if __name__ == "__main__":
    unittest.main()
