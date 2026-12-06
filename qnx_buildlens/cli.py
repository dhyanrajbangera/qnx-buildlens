from __future__ import annotations
import argparse
import sys
from pathlib import Path
from .scanner import CHECK_KEYS, render_markdown, scan, write_json

def main() -> int:
    parser = argparse.ArgumentParser(prog="qnx-buildlens", description="Find reviewable QNX targeting signals in a project tree.")
    parser.add_argument("project", type=Path, help="Project directory to inspect")
    parser.add_argument("--output", "-o", type=Path, default=Path("qnx-buildlens-report.md"), help="Markdown report path (default: ./qnx-buildlens-report.md)")
    parser.add_argument("--json", dest="json_output", type=Path, help="Also write a machine-readable JSON report")
    parser.add_argument(
        "--require", action="append", choices=CHECK_KEYS, default=[], metavar="CHECK",
        help="Fail with exit code 1 unless this evidence group is found; repeat to require several groups",
    )
    args = parser.parse_args()
    try:
        report = scan(args.project)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(render_markdown(report), encoding="utf-8")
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
