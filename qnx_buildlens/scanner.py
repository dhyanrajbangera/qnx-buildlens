from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable
from . import __version__

SKIP_DIRS = {".git", ".hg", ".svn", ".venv", "venv", "node_modules", "build", "dist", "target", "__pycache__"}
MAX_FILE_BYTES = 1_000_000
TEXT_SUFFIXES = {".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".mk", ".make", ".cmake", ".txt", ".md", ".sh", ".py", ".json", ".xml", ".bld", ".conf", ".yaml", ".yml"}
SPECIAL_NAMES = {"makefile", "GNUmakefile", "Makefile", "CMakeLists.txt", "buildfile", "common.mk"}

@dataclass(frozen=True)
class Evidence:
    path: str
    line: int
    kind: str
    excerpt: str

@dataclass(frozen=True)
class Check:
    key: str
    label: str
    status: str
    explanation: str
    evidence: tuple[Evidence, ...]

@dataclass(frozen=True)
class Report:
    tool: str
    version: str
    target: str
    scanned_files: int
    skipped_large_files: int
    checks: tuple[Check, ...]
    limitations: tuple[str, ...]

    @property
    def summary(self) -> str:
        found = sum(c.status == "found" for c in self.checks)
        return f"{found} of {len(self.checks)} QNX evidence groups found"

    def to_dict(self) -> dict:
        data = asdict(self)
        data["summary"] = self.summary
        return data

PATTERNS: tuple[tuple[str, str, str, str], ...] = (
    ("compiler", "QNX compiler or compiler driver", r"\bqcc\b|\bq++\b", "compiler"),
    ("qnx_make", "QNX make or buildfile integration", r"\bnto\b|\.bld\b|\bmkifs\b", "build"),
    ("toolchain", "QNX target triplet or variant", r"gcc_nto(?:aarch64le|x86_64|armv7le|shle|ppcbe)|-V(?:gcc|clang)_nto", "target"),
    ("qnx_api", "QNX native API usage", r"#\s*include\s*[<\"](?:sys/(?:neutrino|dispatch|syspage|slog2)\.h|devctl\.h)|\b(?:ChannelCreate|MsgSend|MsgReceive|slog2\w*|dispatch_create|devctl)\s*\(", "api"),
    ("runtime_config", "QNX runtime or image configuration", r"\b(?:procnto|startup-[a-z0-9_]+|\.ifs\b|mkifs|on -t|mount -t qnx)\b", "runtime"),
    ("qnx_version", "QNX 8.0 version reference", r"\bQNX\s*(?:SDP\s*)?8\.0\b|\bQNX800\b|\b8\.0\.0\b", "version"),
)
CHECK_KEYS = tuple(item[0] for item in PATTERNS)


def iter_source_files(root: Path) -> Iterable[Path]:
    for current, dirs, files in __import__("os").walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        for name in sorted(files):
            path = Path(current, name)
            if name in SPECIAL_NAMES or path.suffix.lower() in TEXT_SUFFIXES:
                yield path


def scan(root: Path) -> Report:
    root = root.expanduser().resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"Target must be an existing directory: {root}")
    collected: dict[str, list[Evidence]] = {key: [] for key, *_ in PATTERNS}
    files = skipped = 0
    for path in iter_source_files(root):
        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                skipped += 1
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        files += 1
        relative = path.relative_to(root).as_posix()
        for number, raw in enumerate(text.splitlines(), start=1):
            line = raw.strip()
            if not line or line.startswith(("# ", "// ", "/*", "* ")):
                continue
            for key, _label, pattern, kind in PATTERNS:
                if re.search(pattern, line, re.IGNORECASE):
                    evidence = Evidence(relative, number, kind, line[:220])
                    if evidence not in collected[key] and len(collected[key]) < 12:
                        collected[key].append(evidence)
    checks = []
    for key, label, _pattern, _kind in PATTERNS:
        hits = tuple(collected[key])
        explanation = (
            "Matching source or configuration lines were found; inspect the cited locations."
            if hits else "No matching evidence was found in the scanned text files. This may be a false negative."
        )
        checks.append(Check(key, label, "found" if hits else "not found", explanation, hits))
    return Report(
        tool="QNX BuildLens", version=__version__, target=str(root),
        scanned_files=files, skipped_large_files=skipped, checks=tuple(checks),
        limitations=(
            "Static text scanning only: this report does not compile, execute, or certify the project on QNX.",
            "A match is a review lead, not proof of correctness; comments and examples may also match.",
            "Only selected text files up to 1 MB are scanned. Hidden folders, common build outputs, and vendor directories are skipped.",
            "Run a real QNX 8.0 build and test on the intended target or QEMU before release.",
        ),
    )


def render_markdown(report: Report) -> str:
    lines = [
        "# QNX BuildLens report", "", f"**Target:** `{report.target}`  ",
        f"**Scan:** {report.scanned_files} text files; {report.skipped_large_files} oversized files skipped  ",
        f"**Summary:** {report.summary}", "",
        "> This is a static evidence report. It does not establish that the project builds or runs on QNX.", "",
        "## Checks", "", "| Evidence group | Result |", "|---|---|",
    ]
    lines.extend(f"| {c.label} | {'Evidence found' if c.status == 'found' else 'No match'} |" for c in report.checks)
    for check in report.checks:
        lines.extend(["", f"### {check.label}", "", check.explanation])
        if check.evidence:
            lines.append("")
            for item in check.evidence:
                excerpt = item.excerpt.replace("|", "\\|")
                lines.append(f"- `{item.path}:{item.line}` — {excerpt}")
    lines.extend(["", "## Limitations", ""])
    lines.extend(f"- {item}" for item in report.limitations)
    lines.extend(["", f"Generated by QNX BuildLens {report.version}.", ""])
    return "\n".join(lines)


def write_json(report: Report, path: Path) -> None:
    path.write_text(json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
