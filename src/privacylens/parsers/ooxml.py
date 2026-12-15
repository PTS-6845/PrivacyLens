"""DOCX/XLSX (Office Open XML) metadata extraction and cleaning.

Uses only zipfile + XML from the standard library.
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from ..findings import Finding

# localname in docProps/core.xml -> finding field
CORE_FIELDS = {
    "creator": "creator",
    "lastModifiedBy": "last_modified_by",
    "title": "title",
    "subject": "subject",
    "keywords": "keywords",
    "category": "category",
    "description": "description",
    "created": "creation_date",
    "modified": "modification_date",
    "revision": "revision",
}
# localname in docProps/app.xml -> finding field
APP_FIELDS = {
    "Company": "company",
    "Manager": "manager",
    "Application": "application",
    "AppVersion": "application_version",
    "Template": "template",
}

COMMENTS_RE = re.compile(r"(^|/)comments\d*\.xml$")


def _localname(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _read_props(zf: zipfile.ZipFile, part: str, mapping: dict) -> list[Finding]:
    if part not in zf.namelist():
        return []
    try:
        root = ET.fromstring(zf.read(part))
    except ET.ParseError:
        return [Finding("unparseable_part", f"{part} could not be parsed")]
    findings = []
    for elem in root.iter():
        field_name = mapping.get(_localname(elem.tag))
        if field_name and elem.text and elem.text.strip():
            findings.append(Finding(field_name, elem.text.strip()))
    return findings


def _comment_findings(zf: zipfile.ZipFile) -> list[Finding]:
    findings = []
    for name in zf.namelist():
        if COMMENTS_RE.search(name):
            authors: set[str] = set()
            count = 0
            try:
                root = ET.fromstring(zf.read(name))
                for elem in root.iter():
                    if _localname(elem.tag) == "comment":
                        count += 1
                        for attr, val in elem.attrib.items():
                            if _localname(attr) == "author" and val:
                                authors.add(val)
            except ET.ParseError:
                pass
            detail = f"{count} comment(s) in {name}"
            if authors:
                detail += f" by {', '.join(sorted(authors))}"
            findings.append(Finding("comments", detail))
    return findings


def parse_docx(path: Path) -> list[Finding]:
    with zipfile.ZipFile(path) as zf:
        findings = _read_props(zf, "docProps/core.xml", CORE_FIELDS)
        findings += _read_props(zf, "docProps/app.xml", APP_FIELDS)
        findings += _comment_findings(zf)
        if "word/document.xml" in zf.namelist():
            root = ET.fromstring(zf.read("word/document.xml"))
            ins = [e for e in root.iter() if _localname(e.tag) == "ins"]
            dels = [e for e in root.iter() if _localname(e.tag) == "del"]
            if ins or dels:
                authors = {
                    val
                    for e in ins + dels
                    for attr, val in e.attrib.items()
                    if _localname(attr) == "author" and val
                }
                detail = (
                    f"{len(ins)} insertion(s), {len(dels)} deletion(s) "
                    "tracked in document"
                )
                if authors:
                    detail += f" by {', '.join(sorted(authors))}"
                findings.append(Finding("tracked_changes", detail))
    return findings


def parse_xlsx(path: Path) -> list[Finding]:
    with zipfile.ZipFile(path) as zf:
        findings = _read_props(zf, "docProps/core.xml", CORE_FIELDS)
        findings += _read_props(zf, "docProps/app.xml", APP_FIELDS)
        findings += _comment_findings(zf)
        if "xl/workbook.xml" in zf.namelist():
            root = ET.fromstring(zf.read("xl/workbook.xml"))
            for elem in root.iter():
                if _localname(elem.tag) == "sheet":
                    state = elem.attrib.get("state", "visible")
                    if state != "visible":
                        findings.append(Finding(
                            "hidden_sheet",
                            f"sheet '{elem.attrib.get('name', '?')}' is {state}",
                        ))
    return findings


def _blank_props(data: bytes) -> bytes:
    """Blank all element text in a docProps XML part, keeping structure."""
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return data
    for elem in root.iter():
        if elem.text and elem.text.strip():
            elem.text = ""
    return ET.tostring(root, encoding="UTF-8", xml_declaration=True)


def _strip_comment_references(name: str, data: bytes) -> bytes:
    """Remove relationship / content-type entries pointing at comments."""
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return data
    changed = False
    for parent in root.iter():
        for child in list(parent):
            target = child.attrib.get("Target", "") or child.attrib.get("PartName", "")
            if "comments" in target:
                parent.remove(child)
                changed = True
    if not changed:
        return data
    return ET.tostring(root, encoding="UTF-8", xml_declaration=True)


def clean_ooxml(source: Path, destination: Path) -> None:
    """Write a copy with blanked docProps and comments parts removed.

    Note: tracked changes and hidden sheets are reported by scan but
    are not removed by cleaning in v0.1 — accepting/rejecting changes
    is an editorial decision, not a metadata wipe.
    """
    with zipfile.ZipFile(source) as zin:
        with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                name = item.filename
                if COMMENTS_RE.search(name):
                    continue
                data = zin.read(name)
                if name in ("docProps/core.xml", "docProps/app.xml"):
                    data = _blank_props(data)
                elif name.endswith(".rels") or name == "[Content_Types].xml":
                    data = _strip_comment_references(name, data)
                zout.writestr(item, data)
