import io
import tempfile
import unittest
from pathlib import Path

from importer import import_files


class ImportTest(unittest.TestCase):
    def test_copies_everything(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp, "src")
            src.mkdir()
            for name in ("a.png", "b.png", "c.png"):
                (src / name).write_text(name)
            out = io.StringIO()
            import_files(sorted(src.iterdir()), Path(tmp, "lib"), out)
            self.assertEqual(len(list(Path(tmp, "lib").iterdir())), 3)
            self.assertIn("Imported 3 files", out.getvalue())


if __name__ == "__main__":
    unittest.main()
