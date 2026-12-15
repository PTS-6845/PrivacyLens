"""Generate the PrivacyLens demo files with planted fake metadata.

The demo binaries are not stored in the repository; this script creates
them locally so anyone can reproduce the demo from a fresh clone:

    python demo/make_demo_files.py

All data is fictional (Jane Tester, GPS = centre of Bratislava).
Requires Pillow for photo.jpg (pip install Pillow); the other files
only need the standard library.

Made by PTS6845 — https://battingchart300.github.io
"""

from __future__ import annotations

import zipfile
from pathlib import Path

CREDIT = "Made by PTS6845 — https://battingchart300.github.io"

CORE_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties
    xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
    xmlns:dc="http://purl.org/dc/elements/1.1/"
    xmlns:dcterms="http://purl.org/dc/terms/"
    xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>Secret Plans</dc:title>
  <dc:creator>Jane Tester</dc:creator>
  <cp:lastModifiedBy>John Editor</cp:lastModifiedBy>
  <cp:keywords>secret, internal</cp:keywords>
  <dcterms:created xsi:type="dcterms:W3CDTF">2026-12-01T10:00:00Z</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">2026-12-10T12:00:00Z</dcterms:modified>
</cp:coreProperties>
"""

APP_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">
  <Application>Microsoft Office Word</Application>
  <AppVersion>16.0000</AppVersion>
  <Company>PTS Test Company</Company>
  <Manager>Big Boss</Manager>
</Properties>
"""


def make_docx(directory: Path) -> Path:
    path = directory / "sample.docx"
    document_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p><w:r><w:t>Hello </w:t></w:r>
      <w:ins w:id="1" w:author="Jane Tester" w:date="2026-12-10T12:00:00Z">
        <w:r><w:t>inserted text</w:t></w:r>
      </w:ins>
      <w:del w:id="2" w:author="John Editor" w:date="2026-12-10T12:05:00Z">
        <w:r><w:delText>deleted text</w:delText></w:r>
      </w:del>
    </w:p>
  </w:body>
</w:document>
"""
    comments_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:comments xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:comment w:id="0" w:author="Jane Tester" w:date="2026-12-10T12:00:00Z">
    <w:p><w:r><w:t>do not send this</w:t></w:r></w:p>
  </w:comment>
</w:comments>
"""
    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml"
    ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/comments.xml"
    ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"/>
  <Override PartName="/docProps/core.xml"
    ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
</Types>
"""
    document_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1"
    Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments"
    Target="comments.xml"/>
</Relationships>
"""
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("docProps/core.xml", CORE_XML)
        zf.writestr("docProps/app.xml", APP_XML)
        zf.writestr("word/document.xml", document_xml)
        zf.writestr("word/comments.xml", comments_xml)
        zf.writestr("word/_rels/document.xml.rels", document_rels)
    return path


def make_xlsx(directory: Path) -> Path:
    path = directory / "sample.xlsx"
    workbook_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <sheets>
    <sheet name="Visible" sheetId="1"/>
    <sheet name="Salaries" sheetId="2" state="hidden"/>
    <sheet name="VerySecret" sheetId="3" state="veryHidden"/>
  </sheets>
</workbook>
"""
    comments_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<comments xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <commentList>
    <comment ref="A1" authorId="0"><text><t>check this number</t></text></comment>
  </commentList>
</comments>
"""
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("docProps/core.xml", CORE_XML)
        zf.writestr("docProps/app.xml", APP_XML)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/comments1.xml", comments_xml)
    return path


def make_pdf(directory: Path) -> Path:
    path = directory / "sample.pdf"
    info = (
        b"<< /Title (Secret Plans) /Author (Jane Tester) "
        b"/Creator (TestWriter 1.0) /Producer (TestProducer) "
        b"/CreationDate (D:20261201100000Z) /ModDate (D:20261210120000Z) "
        b"/Keywords (secret, internal) /Subject <FEFF005300650063007200650074> >>"
    )
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] >>",
        info,
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref_pos = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R /Info 4 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n"
    ).encode()
    path.write_bytes(bytes(out))
    return path


def make_jpeg(directory: Path) -> Path:
    """JPEG with EXIF incl. GPS (centre of Bratislava). Requires Pillow."""
    from PIL import Image

    path = directory / "photo.jpg"
    img = Image.new("RGB", (640, 400), (200, 30, 30))
    exif = Image.Exif()
    exif[271] = "DemoCam"             # Make
    exif[272] = "DemoCam X100"        # Model
    exif[305] = "DemoSoft 2.0"        # Software
    exif[306] = "2026:12:15 12:00:00"  # DateTime
    exif[315] = "Jane Tester"         # Artist
    exif[0x8825] = {                  # GPS IFD: 48°8'56"N 17°6'28"E
        1: "N", 2: (48.0, 8.0, 56.0),
        3: "E", 4: (17.0, 6.0, 28.0),
    }
    img.save(path, "JPEG", exif=exif)
    return path


def main() -> None:
    directory = Path(__file__).resolve().parent
    for make in (make_jpeg, make_docx, make_xlsx, make_pdf):
        print("created", make(directory).name)
    print(CREDIT)


if __name__ == "__main__":
    main()
