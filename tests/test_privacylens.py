"""PrivacyLens v0.1 tests (stdlib unittest, fixtures generated on the fly).

Run: PYTHONPATH=src python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # for fixtures import

import fixtures
from privacylens.cli import main as cli_main
from privacylens.findings import Severity, classify
from privacylens.parsers import clean_file, scan_file, scan_path
from privacylens.parsers.pdf import CleanError

try:
    import PIL  # noqa: F401
    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False


def fields(result) -> dict[str, str]:
    return {f.field: f.value for f in result.findings}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TempDirTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()


class TestRiskClassification(unittest.TestCase):
    def test_high_fields(self):
        for name in ("gps_position", "tracked_changes", "comments",
                     "hidden_sheet"):
            self.assertEqual(classify(name), Severity.HIGH, name)

    def test_medium_fields(self):
        for name in ("author", "creator", "last_modified_by", "company"):
            self.assertEqual(classify(name), Severity.MEDIUM, name)

    def test_low_fields(self):
        for name in ("software", "creation_date", "modification_date",
                     "make", "model"):
            self.assertEqual(classify(name), Severity.LOW, name)


class TestDocx(TempDirTest):
    def test_scan_finds_planted_metadata(self):
        result = scan_file(fixtures.make_docx(self.dir))
        found = fields(result)
        self.assertEqual(found["creator"], "Jane Tester")
        self.assertEqual(found["last_modified_by"], "John Editor")
        self.assertEqual(found["company"], "PTS Test Company")
        self.assertEqual(found["manager"], "Big Boss")
        self.assertIn("comments", found)
        self.assertIn("Jane Tester", found["comments"])
        self.assertIn("tracked_changes", found)
        self.assertIn("1 insertion", found["tracked_changes"])
        self.assertEqual(result.overall_risk, Severity.HIGH)

    def test_clean_blanks_props_drops_comments_keeps_original(self):
        source = fixtures.make_docx(self.dir)
        before = digest(source)
        cleaned = self.dir / "cleaned.docx"
        clean_file(source, cleaned)
        self.assertEqual(digest(source), before, "original must be untouched")

        with zipfile.ZipFile(cleaned) as zf:
            self.assertNotIn("word/comments.xml", zf.namelist())
            core = zf.read("docProps/core.xml").decode()
            app = zf.read("docProps/app.xml").decode()
            rels = zf.read("word/_rels/document.xml.rels").decode()
            content_types = zf.read("[Content_Types].xml").decode()
        for secret in ("Jane Tester", "John Editor", "Secret Plans"):
            self.assertNotIn(secret, core)
        for secret in ("PTS Test Company", "Big Boss"):
            self.assertNotIn(secret, app)
        self.assertNotIn("comments", rels)
        self.assertNotIn("comments", content_types)

        result = scan_file(cleaned)
        found = fields(result)
        self.assertNotIn("creator", found)
        self.assertNotIn("company", found)
        self.assertNotIn("comments", found)


class TestXlsx(TempDirTest):
    def test_scan_finds_hidden_sheets_and_comments(self):
        result = scan_file(fixtures.make_xlsx(self.dir))
        found = fields(result)
        self.assertEqual(found["creator"], "Jane Tester")
        hidden = [f.value for f in result.findings if f.field == "hidden_sheet"]
        self.assertEqual(len(hidden), 2)
        self.assertTrue(any("Salaries" in v for v in hidden))
        self.assertTrue(any("veryHidden" in v for v in hidden))
        self.assertIn("comments", found)
        self.assertEqual(result.overall_risk, Severity.HIGH)

    def test_clean_removes_props_and_comments(self):
        source = fixtures.make_xlsx(self.dir)
        before = digest(source)
        cleaned = self.dir / "cleaned.xlsx"
        clean_file(source, cleaned)
        self.assertEqual(digest(source), before)
        with zipfile.ZipFile(cleaned) as zf:
            self.assertNotIn("xl/comments1.xml", zf.namelist())
        found = fields(scan_file(cleaned))
        self.assertNotIn("creator", found)
        self.assertNotIn("comments", found)


class TestPdf(TempDirTest):
    def test_scan_finds_info_fields(self):
        result = scan_file(fixtures.make_pdf(self.dir))
        found = fields(result)
        self.assertEqual(found["title"], "Secret Plans")
        self.assertEqual(found["author"], "Jane Tester")
        self.assertEqual(found["creator"], "TestWriter 1.0")
        self.assertEqual(found["producer"], "TestProducer")
        self.assertEqual(found["subject"], "Secret")  # UTF-16BE hex string
        self.assertIn("creation_date", found)
        self.assertEqual(result.overall_risk, Severity.MEDIUM)

    def test_scan_detects_xmp(self):
        result = scan_file(fixtures.make_pdf(self.dir, with_xmp=True))
        self.assertIn("xmp_metadata", fields(result))

    def test_clean_blanks_info_preserving_length(self):
        source = fixtures.make_pdf(self.dir)
        before = digest(source)
        cleaned = self.dir / "cleaned.pdf"
        clean_file(source, cleaned)
        self.assertEqual(digest(source), before)
        self.assertEqual(len(cleaned.read_bytes()), len(source.read_bytes()))
        self.assertNotIn(b"Jane Tester", cleaned.read_bytes())
        self.assertEqual(scan_file(cleaned).findings, [])

    def test_clean_refuses_xmp_pdf(self):
        source = fixtures.make_pdf(self.dir, with_xmp=True)
        with self.assertRaises(CleanError):
            clean_file(source, self.dir / "cleaned.pdf")
        self.assertFalse((self.dir / "cleaned.pdf").exists())


@unittest.skipUnless(HAS_PILLOW, "Pillow not installed")
class TestImages(TempDirTest):
    def test_jpeg_exif_and_gps(self):
        result = scan_file(fixtures.make_jpeg(self.dir))
        found = fields(result)
        self.assertEqual(found["make"], "TestCam")
        self.assertEqual(found["model"], "TestCam X100")
        self.assertEqual(found["artist"], "Jane Tester")
        self.assertIn("gps_position", found)
        self.assertIn("48.883333", found["gps_position"])
        self.assertIn("18.050000", found["gps_position"])
        self.assertEqual(result.overall_risk, Severity.HIGH)

    def test_jpeg_clean_removes_exif(self):
        source = fixtures.make_jpeg(self.dir)
        before = digest(source)
        cleaned = self.dir / "cleaned.jpg"
        clean_file(source, cleaned)
        self.assertEqual(digest(source), before)
        self.assertEqual(scan_file(cleaned).findings, [])

    def test_png_text_chunks(self):
        result = scan_file(fixtures.make_png(self.dir))
        found = fields(result)
        self.assertEqual(found["png_text_author"], "Jane Tester")
        self.assertEqual(found["png_text_software"], "TestSoft 2.0")
        author = next(f for f in result.findings
                      if f.field == "png_text_author")
        self.assertEqual(author.severity, Severity.MEDIUM)

    def test_png_clean_removes_text(self):
        source = fixtures.make_png(self.dir)
        before = digest(source)
        cleaned = self.dir / "cleaned.png"
        clean_file(source, cleaned)
        self.assertEqual(digest(source), before)
        self.assertEqual(scan_file(cleaned).findings, [])


class TestScanAndCli(TempDirTest):
    def test_unsupported_format(self):
        path = self.dir / "notes.txt"
        path.write_text("hello")
        result = scan_file(path)
        self.assertIsNotNone(result.error)

    def test_folder_batch_scan(self):
        fixtures.make_docx(self.dir)
        fixtures.make_pdf(self.dir)
        (self.dir / "ignore.txt").write_text("x")
        results = scan_path(self.dir)
        self.assertEqual(len(results), 2)

    def test_clean_refuses_to_overwrite_original(self):
        source = fixtures.make_pdf(self.dir)
        with self.assertRaises(CleanError):
            clean_file(source, source)

    def test_cli_scan_json_and_clean(self):
        source = fixtures.make_docx(self.dir)
        import io
        from contextlib import redirect_stdout
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli_main(["scan", str(source), "--json"])
        self.assertEqual(code, 0)
        data = json.loads(out.getvalue())
        self.assertEqual(data[0]["overall_risk"], "high")
        self.assertTrue(any(f["field"] == "creator"
                            for f in data[0]["findings"]))

        out = io.StringIO()
        with redirect_stdout(out):
            code = cli_main(["clean", str(source)])
        self.assertEqual(code, 0)
        self.assertTrue((self.dir / "sample.clean.docx").exists())


if __name__ == "__main__":
    unittest.main()
