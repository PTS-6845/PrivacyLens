"""PDF metadata extraction and cleaning using raw byte parsing.

Limitation (honest, v0.1): this reads the document Info dictionary and
detects XMP metadata by scanning raw bytes. Metadata stored inside
compressed object streams (/ObjStm) or encrypted files is NOT visible
to this parser, so a "clean" result is not a guarantee for such files.
Cleaning blanks Info string values in place, preserving byte length so
cross-reference offsets stay valid; XMP metadata cannot be removed this
way and cleaning raises an error instead of corrupting the file.
"""

from __future__ import annotations

import re
from pathlib import Path

from ..findings import Finding

INFO_FIELDS = {
    b"Title": "title",
    b"Author": "author",
    b"Creator": "creator",
    b"Producer": "producer",
    b"CreationDate": "creation_date",
    b"ModDate": "modification_date",
    b"Keywords": "keywords",
    b"Subject": "subject",
}

# /Key (literal string with escapes)  or  /Key <hex string>
_VALUE_RE = re.compile(
    rb"/(Title|Author|Creator|Producer|CreationDate|ModDate|Keywords|Subject)"
    rb"\s*(?:\((?P<literal>(?:\\.|[^\\()])*)\)|<(?P<hex>[0-9A-Fa-f\s]+)>)"
)


class CleanError(Exception):
    """Raised when a file cannot be cleaned safely."""


def _decode_pdf_string(raw: bytes) -> str:
    # Unescape literal-string escapes.
    raw = re.sub(rb"\\([nrtbf()\\])", lambda m: {
        b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b",
        b"f": b"\f", b"(": b"(", b")": b")", b"\\": b"\\",
    }[m.group(1)], raw)
    raw = re.sub(rb"\\[0-7]{1,3}", lambda m: bytes([int(m.group(0)[1:], 8) & 0xFF]), raw)
    if raw.startswith(b"\xfe\xff"):
        return raw[2:].decode("utf-16-be", errors="replace").strip()
    return raw.decode("latin-1", errors="replace").strip()


def _decode_hex_string(raw: bytes) -> str:
    digits = re.sub(rb"\s+", b"", raw)
    if len(digits) % 2:
        digits += b"0"
    try:
        return _decode_pdf_string(bytes.fromhex(digits.decode("ascii")))
    except ValueError:
        return ""


def has_xmp(data: bytes) -> bool:
    return b"<x:xmpmeta" in data or b"/Type/Metadata" in data or b"/Type /Metadata" in data


def parse_pdf(path: Path) -> list[Finding]:
    data = path.read_bytes()
    findings: list[Finding] = []
    seen: set[tuple[str, str]] = set()
    for match in _VALUE_RE.finditer(data):
        field_name = INFO_FIELDS[match.group(1)]
        if match.group("literal") is not None:
            value = _decode_pdf_string(match.group("literal"))
        else:
            value = _decode_hex_string(match.group("hex"))
        if value and (field_name, value) not in seen:
            seen.add((field_name, value))
            findings.append(Finding(field_name, value))
    if has_xmp(data):
        findings.append(Finding(
            "xmp_metadata",
            "XMP metadata stream present (may contain author, dates, "
            "software history; not parsed in v0.1)",
        ))
    if b"/ObjStm" in data:
        findings.append(Finding(
            "pdf_object_streams",
            "compressed object streams present — metadata inside them "
            "cannot be read by PrivacyLens v0.1",
        ))
    return findings


def clean_pdf(source: Path, destination: Path) -> None:
    """Blank Info string values in place, preserving byte length.

    Raises CleanError if XMP metadata is present, because removing it
    safely requires rewriting the file structure.
    """
    data = bytearray(source.read_bytes())
    if has_xmp(bytes(data)):
        raise CleanError(
            "PDF contains XMP metadata, which PrivacyLens v0.1 cannot "
            "remove safely. No cleaned copy was written."
        )

    def blank(match: re.Match) -> bytes:
        whole = match.group(0)
        for group in ("literal", "hex"):
            start, end = match.span(group)
            if start != -1:
                rel_start = start - match.start()
                rel_end = end - match.start()
                # Spaces keep the byte length (and xref offsets) intact;
                # a string of spaces / whitespace-only hex reads as empty.
                return whole[:rel_start] + b" " * (rel_end - rel_start) + whole[rel_end:]
        return whole

    cleaned = _VALUE_RE.sub(blank, bytes(data))
    assert len(cleaned) == len(data)
    destination.write_bytes(cleaned)
