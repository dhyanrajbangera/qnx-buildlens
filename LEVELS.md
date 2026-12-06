# QNX BuildLens: progress levels

## Level 1 — Evidence scanner (0.1.0)

- Scan local source, build, and configuration text.
- Report QNX compiler, target, API, runtime, and version signals with file and line citations.
- Write Markdown and optional JSON.

## Level 2 — CI guardrails and clear project story (0.2.0)

- Use repeatable `--require` checks to fail a CI job when selected evidence groups are absent.
- Keep checks opt-in, because not every valid QNX project uses every API or build convention.
- Add a project overview graphic in SVG and PNG.

## Level 2.1 — Reliability and privacy (0.3.0)

- Add a versioned JSON report schema and a CLI version option.
- Keep report citations relative and avoid writing the host's full project path into reports.
- Exclude the active report outputs from scans, skip symbolic-link files, and count unreadable paths.
- Write reports atomically and format source excerpts safely for Markdown.

## Level 3 — QNX target validation (planned)

- Build the example with QNX SDP 8.0 and `qcc` for a named QEMU or hardware target.
- Run it on that target and capture the actual build and runtime evidence.
- Update this status and the submission only after those steps are complete.

BuildLens remains a static review aid at Levels 1 and 2. A report match is not a build result or a safety certification.
