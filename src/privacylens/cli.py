"""PrivacyLens command line interface.

Usage:
    python -m privacylens scan <file-or-folder> [--json]
    python -m privacylens clean <file> [-o output]

Made by PTS6845 · https://pts-6845.github.io/
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .findings import ScanResult, Severity
from .parsers import clean_file, scan_path
from .parsers.pdf import CleanError

SIGNATURE = "Made by PTS6845 · https://pts-6845.github.io/"

_SEVERITY_LABEL = {
    Severity.HIGH: "HIGH  ",
    Severity.MEDIUM: "MEDIUM",
    Severity.LOW: "low   ",
}


def _print_result(result: ScanResult) -> None:
    risk = result.overall_risk
    header = f"{result.path} [{result.format}]"
    if result.error:
        print(f"{header} — error: {result.error}")
        return
    if risk is None:
        print(f"{header} — clean, no metadata found")
        return
    print(f"{header} — overall risk: {risk.value}")
    for finding in result.findings:
        print(f"  [{_SEVERITY_LABEL[finding.severity]}] "
              f"{finding.field}: {finding.value}")


def _cmd_scan(args: argparse.Namespace) -> int:
    path = Path(args.path)
    if not path.exists():
        print(f"error: {path} does not exist", file=sys.stderr)
        return 2
    results = scan_path(path)
    if args.json:
        print(json.dumps([r.to_dict() for r in results], indent=2,
                         ensure_ascii=False))
    else:
        if not results:
            print("No supported files found.")
        for result in results:
            _print_result(result)
        if len(results) > 1:
            risky = sum(1 for r in results if r.overall_risk is not None)
            print(f"\n{len(results)} file(s) scanned, "
                  f"{risky} with metadata findings.")
    return 0


def _cmd_clean(args: argparse.Namespace) -> int:
    source = Path(args.file)
    if not source.is_file():
        print(f"error: {source} does not exist", file=sys.stderr)
        return 2
    if args.output:
        destination = Path(args.output)
    else:
        destination = source.with_name(f"{source.stem}.clean{source.suffix}")
    try:
        clean_file(source, destination)
    except CleanError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"Cleaned copy written to {destination} (original untouched).")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="privacylens",
        description="PrivacyLens — local document metadata analyzer. "
                    "See what your files reveal about you before you send them.",
        epilog=SIGNATURE,
    )
    parser.add_argument("--version", action="version",
                        version=f"PrivacyLens {__version__}\n{SIGNATURE}")
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="scan a file or folder for metadata",
                          epilog=SIGNATURE)
    scan.add_argument("path", help="file or folder to scan")
    scan.add_argument("--json", action="store_true",
                      help="print results as JSON")
    scan.set_defaults(func=_cmd_scan)

    clean = sub.add_parser("clean", help="write a copy with metadata removed",
                           epilog=SIGNATURE)
    clean.add_argument("file", help="file to clean")
    clean.add_argument("-o", "--output",
                       help="output path (default: <name>.clean<ext>)")
    clean.set_defaults(func=_cmd_clean)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
