"""JPG/PNG metadata extraction and cleaning.

Pillow is an optional dependency. Without it, JPEG files are checked
for an EXIF block by scanning segments and PNG text chunks are parsed
directly; image cleaning requires Pillow and raises a clear error
without it.
"""

from __future__ import annotations

import struct
from pathlib import Path

from ..findings import Finding
from .pdf import CleanError

try:
    from PIL import Image
except ImportError:  # pragma: no cover - exercised only without Pillow
    Image = None

# EXIF tag id -> finding field
EXIF_FIELDS = {
    271: "make",
    272: "model",
    305: "software",
    306: "modification_date",
    315: "artist",
    270: "description",
    36867: "creation_date",  # DateTimeOriginal
}
GPS_IFD_TAG = 0x8825


def _format_gps(gps: dict) -> str | None:
    def to_degrees(values) -> float | None:
        try:
            d, m, s = (float(v) for v in values)
            return d + m / 60 + s / 3600
        except (TypeError, ValueError):
            return None

    lat = to_degrees(gps.get(2)) if gps.get(2) else None
    lon = to_degrees(gps.get(4)) if gps.get(4) else None
    if lat is None or lon is None:
        return "GPS data present" if gps else None
    if gps.get(1) == "S":
        lat = -lat
    if gps.get(3) == "W":
        lon = -lon
    return f"{lat:.6f}, {lon:.6f}"


def _parse_jpeg_with_pillow(path: Path) -> list[Finding]:
    findings = []
    with Image.open(path) as img:
        exif = img.getexif()
        for tag_id, field_name in EXIF_FIELDS.items():
            value = exif.get(tag_id)
            if value:
                findings.append(Finding(field_name, str(value).strip()))
        try:
            gps = exif.get_ifd(GPS_IFD_TAG)
        except Exception:
            gps = {}
        if gps:
            findings.append(Finding("gps_position", _format_gps(gps) or "GPS data present"))
    return findings


def _jpeg_has_exif(path: Path) -> bool:
    """Scan JPEG segments for an APP1 Exif block (no Pillow needed)."""
    data = path.read_bytes()
    if not data.startswith(b"\xff\xd8"):
        return False
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            break
        marker = data[pos + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        segment = data[pos + 4:pos + 2 + length]
        if marker == 0xE1 and segment.startswith(b"Exif\x00\x00"):
            return True
        if marker == 0xDA:  # start of scan: metadata segments are over
            break
        pos += 2 + length
    return False


def parse_jpeg(path: Path) -> list[Finding]:
    if Image is not None:
        return _parse_jpeg_with_pillow(path)
    if _jpeg_has_exif(path):
        return [Finding(
            "exif_present",
            "EXIF block present (install Pillow for details, "
            "including possible GPS position)",
        )]
    return []


def parse_png(path: Path) -> list[Finding]:
    """Parse PNG tEXt/iTXt chunks directly (standard library only)."""
    data = path.read_bytes()
    findings = []
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return findings
    pos = 8
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        chunk_type = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if chunk_type == b"tEXt" and b"\x00" in chunk:
            key, _, value = chunk.partition(b"\x00")
            findings.append(Finding(
                f"png_text_{key.decode('latin-1').lower().replace(' ', '_')}",
                value.decode("latin-1", errors="replace"),
            ))
        elif chunk_type == b"iTXt" and b"\x00" in chunk:
            key = chunk.split(b"\x00", 1)[0]
            findings.append(Finding(
                f"png_text_{key.decode('latin-1').lower().replace(' ', '_')}",
                "(international text chunk present)",
            ))
        elif chunk_type == b"eXIf":
            findings.append(Finding("exif_present", "EXIF chunk present in PNG"))
        if chunk_type == b"IEND":
            break
        pos += 12 + length
    # Author/creator keys in PNG text are identity metadata: reclassify.
    for finding in findings:
        if any(k in finding.field for k in ("author", "creator", "artist")):
            from ..findings import Severity
            finding.severity = Severity.MEDIUM
    return findings


def clean_image(source: Path, destination: Path) -> None:
    """Re-save the image from pixels only, dropping EXIF/text chunks."""
    if Image is None:
        raise CleanError(
            "Cleaning images requires Pillow (pip install Pillow). "
            "No cleaned copy was written."
        )
    with Image.open(source) as img:
        img.load()
        clean = Image.frombytes(img.mode, img.size, img.tobytes())
        fmt = "PNG" if destination.suffix.lower() == ".png" else "JPEG"
        clean.save(destination, fmt)
