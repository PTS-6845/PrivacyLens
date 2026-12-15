"""Format dispatch: scan and clean by file extension."""

from __future__ import annotations

import zipfile
from pathlib import Path

from ..findings import ScanResult
from . import image, ooxml, pdf
from .pdf import CleanError

PARSERS = {
    ".pdf": ("PDF", pdf.parse_pdf),
    ".docx": ("DOCX", ooxml.parse_docx),
    ".xlsx": ("XLSX", ooxml.parse_xlsx),
    ".jpg": ("JPEG", image.parse_jpeg),
    ".jpeg": ("JPEG", image.parse_jpeg),
    ".png": ("PNG", image.parse_png),
}

SUPPORTED_EXTENSIONS = frozenset(PARSERS)


def scan_file(path: Path) -> ScanResult:
    ext = path.suffix.lower()
    if ext not in PARSERS:
        return ScanResult(
            path=path,
            format="unknown",
            error=f"unsupported format '{ext or '(none)'}' "
                  f"(supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))})",
        )
    fmt, parser = PARSERS[ext]
    try:
        findings = parser(path)
    except (OSError, zipfile.BadZipFile, ValueError) as exc:
        return ScanResult(path=path, format=fmt, error=f"could not read file: {exc}")
    findings.sort(key=lambda f: -f.severity.rank)
    return ScanResult(path=path, format=fmt, findings=findings)


def scan_path(path: Path) -> list[ScanResult]:
    """Scan a single file, or every supported file under a folder."""
    if path.is_dir():
        files = sorted(
            p for p in path.rglob("*")
            if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
        )
        return [scan_file(p) for p in files]
    return [scan_file(path)]


def clean_file(source: Path, destination: Path) -> None:
    """Write a cleaned copy. The original is never modified."""
    if source.resolve() == destination.resolve():
        raise CleanError("output path is the same as the input file; "
                         "the original is never overwritten")
    ext = source.suffix.lower()
    if ext == ".pdf":
        pdf.clean_pdf(source, destination)
    elif ext in (".docx", ".xlsx"):
        ooxml.clean_ooxml(source, destination)
    elif ext in (".jpg", ".jpeg", ".png"):
        image.clean_image(source, destination)
    else:
        raise CleanError(f"unsupported format '{ext}'")
