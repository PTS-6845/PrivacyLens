# PrivacyLens

![version](https://img.shields.io/badge/version-0.1-blue) ![tests](https://img.shields.io/badge/tests-19%20passing-brightgreen) ![license](https://img.shields.io/badge/license-MIT-green) ![offline](https://img.shields.io/badge/offline-yes-lightgrey)

Local document metadata analyzer by **PTS-6845**. See what your files
reveal about you before you send them — author, computer name, edit
history, GPS coordinates in photos, tracked changes, hidden sheets.
PrivacyLens rates each finding by risk and can save a cleaned copy
with metadata removed.

Everything runs offline. Files never leave your computer. No account,
no telemetry.

## Status

**v0.1 — core library + CLI done.** First team project of PTS-6845.
A PySide6 GUI is planned as a later team step; the core is GUI-ready
(`privacylens.parsers.scan_file` / `clean_file`).

## What it does

- Analyzes **PDF, DOCX, XLSX, JPG and PNG** files
- Risk-rated findings: GPS position, tracked changes, comments and
  hidden sheets are **high**; author/creator/company are **medium**;
  software and dates are **low**
- Cleaning writes a **new copy** with metadata removed — the original
  is never modified
- Batch mode: scan a whole folder and get a safety report
- Core uses only the Python standard library; Pillow is optional and
  only needed for full image EXIF details and image cleaning

## Usage

```bash
# from the repo root
PYTHONPATH=src python3 -m privacylens scan document.docx
PYTHONPATH=src python3 -m privacylens scan ./folder-to-check
PYTHONPATH=src python3 -m privacylens scan photo.jpg --json
PYTHONPATH=src python3 -m privacylens clean document.docx
PYTHONPATH=src python3 -m privacylens clean photo.jpg -o photo-safe.jpg
```

Or install it (`pip install .`, add `.[images]` for Pillow support)
and use the `privacylens` command directly.

Example output:

```
photo.jpg [JPEG] — overall risk: high
  [HIGH  ] gps_position: 48.148889, 17.107778
  [MEDIUM] artist: Jane Tester
  [low   ] make: TestCam
```

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Fixtures are generated programmatically; no sample files are shipped.

## Honest limitations (v0.1)

- **PDF** parsing reads the Info dictionary from raw bytes. Metadata
  inside compressed object streams or encrypted PDFs is not visible,
  so "clean" is not a guarantee for such files. XMP metadata is
  detected and reported, but cleaning a PDF with XMP is refused
  rather than risking corruption.
- **Cleaning** DOCX/XLSX blanks document properties and removes
  comments, but does not accept/reject tracked changes or unhide
  sheets — those are reported so you can decide yourself.
- **Images** without Pillow: JPEG EXIF presence is reported without
  details, and image cleaning is unavailable.
- No GUI yet, no PPTX/ODT/HEIC yet (planned for v0.2).

## Tech

Python 3.11+, standard library core, optional Pillow, unittest.
Specification (Slovak): [docs/specifikacia-v0.1.md](docs/specifikacia-v0.1.md)

## License

MIT

---

Made by PTS6845 · https://pts-6845.github.io/

## Why this exists

Files carry more than their visible content: author names, computer names, edit history, GPS coordinates. Most people send documents without knowing any of that is inside. PrivacyLens makes it visible first, rates the risk, and only then offers cleaning into a new copy.

**Design choices:** pure Python standard library where possible (Pillow only for JPEG EXIF), no uploads, no telemetry, the original file is never modified. Parsers read raw bytes and ZIP/XML structure directly instead of trusting heavy dependencies.

**Hardest part:** PDF metadata can hide in compressed object streams, where a raw-byte parser cannot see it. Instead of pretending, the tool detects that case and reports it as a limitation.

Made by PTS6845 — https://pts-6845.github.io/
