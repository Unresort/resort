import json
import tempfile
import unittest
from pathlib import Path
from import_outfits import publish

class ImportTests(unittest.TestCase):
    def test_import(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            manifest = root / "outfits-public.json"
            manifest.write_text(json.dumps({"schemaVersion":1,"outfits":[{"id":"manual"}]}))
            row = {"id":123,"name":"Example","creator":"Creator","gender":"male",
                   "versions":["Legacy","Enhanced"],"config":"example config"}
            export = {"outfits":[row,row]}
            self.assertEqual(publish(root, export, "partner", True)["added"],1)
            self.assertFalse((root / "outfit-assets").exists())
            self.assertEqual(publish(root, export, "partner")["added"],1)
            data = json.loads(manifest.read_text())["outfits"]
            self.assertEqual(data[0]["id"],"manual")
            self.assertEqual(data[1]["versions"],["Legacy","Enhanced"])
            self.assertEqual((root / data[1]["file"]).read_text(),"example config")
            self.assertEqual(publish(root, export, "partner")["unchanged"],1)
            before = manifest.read_bytes()
            with self.assertRaises(ValueError):
                publish(root, {"outfits":[row,dict(row,name="conflict")]}, "partner")
            with self.assertRaises(ValueError):
                publish(root, {"outfits":[dict(row,config="<html>error</html>")]}, "partner")
            self.assertEqual(manifest.read_bytes(),before)
            self.assertEqual(publish(root, {"outfits":[dict(row,name="Changed")]}, "partner")["updated"],1)

if __name__ == "__main__":
    unittest.main()
