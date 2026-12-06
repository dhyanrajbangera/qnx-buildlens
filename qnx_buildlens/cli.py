from __future__ import annotations

import argparse
import sys
from pathlib import Path
from . import __version__
from .scanner import CHECK_KEYS, scan, write_json, write_markdown


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="qnx-buildlens",
        description="Find reviewable QNX targeting signals in a project tree.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("project", type=Path, help="Project directory to inspect")
    parser.add_argument(
        "--output", "-o", type=Path, default=Path("qnx-buildlens-report.md"),
        help="Markdown report path (default: ./qnx-buildlens-report.md)",
    )
    parser.add_argument(
        "--json", dest="json_output", type=Path,
        help="Also write a machine-readable JSON report",
    )
    parser.add_argument(
        "--require", action="append", choices=CHECK_KEYS, default=[], metavar="CHECK",
        help="Fail with exit code 1 unless this evidence group is found; repeat to require several groups",
    )
    args = parser.parse_args()
    try:
        args.output = args.output.expanduser()
        if args.json_output is not None:
            args.json_output = args.json_output.expanduser()
        output_paths = [args.output]
        if args.json_output is not None:
            output_paths.append(args.json_output)
        resolved_outputs = [path.expanduser().resolve() for path in output_paths]
        if len(set(resolved_outputs)) != len(resolved_outputs):
            raise ValueError("Markdown and JSON reports must use different output paths")

        report = scan(args.project, exclude_paths=output_paths)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        write_markdown(report, args.output)
        if args.json_output:
            args.json_output.parent.mkdir(parents=True, exist_ok=True)
            write_json(report, args.json_output)
    except (OSError, ValueError) as exc:
        print(f"qnx-buildlens: {exc}", file=sys.stderr)
        return 2
    print(f"{report.summary}. Markdown: {args.output}")
    if args.json_output:
        print(f"JSON: {args.json_output}")
    print("Static scan only; verify with a real QNX 8.0 build and target run.")
    found = {check.key for check in report.checks if check.status == "found"}
    missing = sorted(set(args.require) - found)
    if missing:
        print("Required evidence not found: " + ", ".join(missing), file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
