from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Iterable, Literal, Sequence

from . import __version__

SKIP_DIRS = {
    ".git", ".hg", ".svn", ".tox", ".venv", "venv", "node_modules",
    "build", "dist", "target", "out", "vendor", "third_party", "third-party",
    "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache",
}
MAX_FILE_BYTES = 1_000_000
MAX_EXCERPT_CHARACTERS = 220
MAX_EVIDENCE_PER_CHECK = 12
TEXT_SUFFIXES = {
    ".c", ".h", ".cc", ".cpp", ".cxx", ".hxx", ".hpp", ".inc", ".s", ".mk",
    ".make", ".cmake", ".txt", ".md", ".sh", ".bash", ".py", ".json", ".xml",
    ".bld", ".conf", ".cfg", ".ini", ".toml", ".yaml", ".yml",
}
SPECIAL_NAMES = {"makefile", "gnumakefile", "cmakelists.txt", "buildfile", "common.mk"}

@dataclass(frozen=True, slots=True)
class Evidence:
    path: str
    line: int
    kind: str
    excerpt: str

@dataclass(frozen=True, slots=True)
class Check:
    key: str
    label: str
    status: Literal["found", "not found"]
    explanation: str
    evidence: tuple[Evidence, ...]
    truncated: bool

@dataclass(frozen=True, slots=True)
class Report:
    schema_version: int
    tool: str
    version: str
    project: str
    scanned_files: int
    skipped_large_files: int
    skipped_unreadable_paths: int
    checks: tuple[Check, ...]
    limitations: tuple[str, ...]

    @property
    def summary(self) -> str:
        found = sum(c.status == "found" for c in self.checks)
        return f"{found} of {len(self.checks)} QNX evidence groups found"

    def to_dict(self) -> dict[str, object]:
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
COMPILED_PATTERNS = tuple(
    (key, label, re.compile(pattern, re.IGNORECASE), kind)
    for key, label, pattern, kind in PATTERNS
)


def iter_source_files(
    root: Path,
    *,
    onerror: Callable[[OSError], None] | None = None,
) -> Iterable[Path]:
    for current, dirs, files in os.walk(root, onerror=onerror):
        dirs[:] = sorted(
            d for d in dirs
            if d.casefold() not in SKIP_DIRS and not d.startswith(".")
        )
        for name in sorted(files, key=str.casefold):
            path = Path(current, name)
            if name.casefold() in SPECIAL_NAMES or path.suffix.lower() in TEXT_SUFFIXES:
                yield path


def scan(root: Path, *, exclude_paths: Sequence[Path] = ()) -> Report:
    root = root.expanduser().resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"Target must be an existing directory: {root}")
    excluded = {path.expanduser().resolve() for path in exclude_paths}
    collected: dict[str, list[Evidence]] = {key: [] for key, *_ in PATTERNS}
    truncated = {key: False for key, *_ in PATTERNS}
    files = skipped_large = skipped_unreadable = 0

    def record_walk_error(_error: OSError) -> None:
        nonlocal skipped_unreadable
        skipped_unreadable += 1

    for path in iter_source_files(root, onerror=record_walk_error):
        if path.is_symlink() or path.resolve() in excluded:
            continue
        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                skipped_large += 1
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            skipped_unreadable += 1
            continue
        files += 1
        relative = path.relative_to(root).as_posix()
        for number, raw in enumerate(text.splitlines(), start=1):
            line = " ".join(raw.split())
            if not line or line.startswith(("# ", "// ", "/*", "* ")):
                continue
            for key, _label, pattern, kind in COMPILED_PATTERNS:
                if pattern.search(line):
                    excerpt = line[:MAX_EXCERPT_CHARACTERS]
                    if len(line) > MAX_EXCERPT_CHARACTERS:
                        excerpt = excerpt.rstrip() + "…"
                    evidence = Evidence(relative, number, kind, excerpt)
                    if evidence not in collected[key]:
                        if len(collected[key]) < MAX_EVIDENCE_PER_CHECK:
                            collected[key].append(evidence)
                        else:
                            truncated[key] = True
    checks = []
    for key, label, _pattern, _kind in PATTERNS:
        hits = tuple(collected[key])
        explanation = (
            "Matching source or configuration lines were found; inspect the cited locations."
            if hits else "No matching evidence was found in the scanned text files. This may be a false negative."
        )
        if truncated[key]:
            explanation += f" Only the first {MAX_EVIDENCE_PER_CHECK} distinct matches are listed."
        checks.append(
            Check(
                key=key,
                label=label,
                status="found" if hits else "not found",
                explanation=explanation,
                evidence=hits,
                truncated=truncated[key],
            )
        )
    return Report(
        schema_version=1,
        tool="QNX BuildLens",
        version=__version__,
        project=root.name or root.anchor,
        scanned_files=files,
        skipped_large_files=skipped_large,
        skipped_unreadable_paths=skipped_unreadable,
        checks=tuple(checks),
        limitations=(
            "Static text scanning only: this report does not compile, execute, or certify the project on QNX.",
            "A match is a review lead, not proof of correctness; comments and examples may also match.",
            "Only selected text files up to 1 MB are scanned. Hidden folders, generated outputs, dependency/vendor directories, and symbolic links are skipped.",
            "Unreadable paths are skipped and counted. A scan may therefore be incomplete.",
            "Run a real QNX 8.0 build and test on the intended target or QEMU before release.",
        ),
    )


def _code_span(value: str) -> str:
    """Wrap arbitrary single-line content in a Markdown-safe code span."""
    value = " ".join(value.split())
    longest = max((len(match.group(0)) for match in re.finditer(r"`+", value)), default=0)
    fence = "`" * (longest + 1)
    padding = " " if value.startswith("`") or value.endswith("`") else ""
    return f"{fence}{padding}{value}{padding}{fence}"


def render_markdown(report: Report) -> str:
    lines = [
        "# QNX BuildLens report", "",
        f"**Project:** {_code_span(report.project)}  ",
        f"**Scan:** {report.scanned_files} text files; {report.skipped_large_files} oversized files and {report.skipped_unreadable_paths} unreadable paths skipped  ",
        f"**Summary:** {report.summary}", "",
        "> This is a static evidence report. It does not establish that the project builds or runs on QNX.", "",
        "## Checks", "", "| Evidence group | Result |", "|---|---|",
    ]
    for check in report.checks:
        if check.status == "not found":
            result = "No match"
        elif check.truncated:
            result = "Evidence found (list capped)"
        else:
            result = "Evidence found"
        lines.append(f"| {check.label} | {result} |")
    for check in report.checks:
        lines.extend(["", f"### {check.label}", "", check.explanation])
        if check.evidence:
            lines.append("")
            for item in check.evidence:
                lines.append(f"- {_code_span(f'{item.path}:{item.line}')} — {_code_span(item.excerpt)}")
    lines.extend(["", "## Limitations", ""])
    lines.extend(f"- {item}" for item in report.limitations)
    lines.extend(["", f"Generated by QNX BuildLens {report.version}.", ""])
    return "\n".join(lines)


def write_json(report: Report, path: Path) -> None:
    _write_text_atomically(path, json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n")


def write_markdown(report: Report, path: Path) -> None:
    _write_text_atomically(path, render_markdown(report))


def _write_text_atomically(path: Path, content: str) -> None:
    """Write a complete UTF-8 report before replacing the destination."""
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=f".{path.name}.", suffix=".tmp", delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(content)
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass
