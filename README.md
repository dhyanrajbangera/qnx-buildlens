# QNX BuildLens

**A local, evidence-first scanner for QNX 8.0 project repositories.**

![QNX BuildLens scans project files, reports cited findings, and supports optional CI gates](assets/buildlens-overview.png)

**Project status:** the host scanner and optional CI requirements are implemented. The example QNX program has not yet been built or run with QNX SDP 8.0.

QNX BuildLens helps reviewers find QNX-related clues across source, build, and configuration files. It produces a Markdown report with relative file paths, line numbers, and short excerpts. An optional JSON report is available for automation. Scanning is local; the tool does not upload repository files.

## Quick start

Requires Python 3.10 or newer. Install the package from the repository:

```sh
python -m pip install .
```

Scan a project and write both report formats:

```sh
qnx-buildlens ./path/to/project --output buildlens-report.md --json buildlens-report.json
```

For a source checkout without installing the command:

```sh
python -m qnx_buildlens.cli ./path/to/project --output buildlens-report.md
```

## What it checks

| Check key | Example signals |
|---|---|
| `compiler` | QNX compiler drivers `qcc` and `q++` |
| `qnx_make` | `nto`, `.bld`, and `mkifs` build conventions |
| `toolchain` | QNX target variants such as `gcc_ntoaarch64le` |
| `qnx_api` | QNX headers and APIs such as `ChannelCreate`, `MsgSend`, and `slog2` |
| `runtime_config` | `procnto`, startup images, and image configuration |
| `qnx_version` | Explicit QNX 8.0 version references |

These are independent signal groups. A project does not need every group, so CI checks are opt-in.
For readability, the report lists at most 12 distinct citations per group and marks groups whose lists were capped.

## CI requirements

Use `--require` for the evidence that matters to your project. Repeat the option to require more than one group:

```sh
qnx-buildlens ./path/to/project --require compiler --require toolchain --require qnx_api
```

BuildLens writes the report even when a required group is missing. It then exits with code `1` so a CI job can fail clearly.

## Command reference

| Option | Purpose |
|---|---|
| `--version` | Print the installed BuildLens version |
| `--output PATH` or `-o PATH` | Write the Markdown report |
| `--json PATH` | Also write a JSON report |
| `--require CHECK` | Require a signal group; repeat for additional groups |

Exit codes are `0` when the report is written and all requested groups are present, `1` when one or more requested groups are missing, and `2` for an invalid project path or report-writing error.

## Reports and privacy

- Markdown is intended for people; JSON is intended for scripts and integrations.
- JSON reports include `schema_version: 1` so downstream tools can identify the report structure.
- The version 1 contract is published in [schemas/report-v1.schema.json](schemas/report-v1.schema.json).
- File citations are relative to the scanned project. The report records the project directory name instead of its full local path.
- Reports can include excerpts from matched source lines. Review them before sharing a report publicly.
- Each signal group lists up to 12 distinct citations; the report marks groups whose lists were capped.
- Put report outputs outside the tree being scanned when convenient. The active Markdown and JSON output paths are excluded from that scan.
- Report files are written to a temporary file and then atomically replaced, reducing the chance of leaving a partial report after an interrupted write.

## Scan scope and limits

BuildLens scans selected C/C++ source, scripts, build files, configuration, and documentation text, including C/C++ headers and sources, Python, shell, Make/CMake, JSON, XML, TOML, INI, YAML, Markdown, and plain text. It skips hidden directories, common generated and dependency directories, symbolic-link files, and files larger than 1 MB. Unreadable files or directories are skipped and counted.

A text match is a review lead, not proof. Comments, examples, or copied documentation may match; valid projects may also use conventions this scanner does not recognize. The scan does not compile, execute, certify, or assess the safety of a QNX program. It does not establish timing behavior, runtime correctness, or target compatibility.

**A real QNX 8.0 build and target run remain necessary to validate target behavior.**

## Example program

`examples/minimal-qnx-channel/` contains a small QNX Neutrino channel lifecycle example and a Makefile using `qcc`. BuildLens can scan the example on any supported host:

```sh
python -m qnx_buildlens.cli examples/minimal-qnx-channel --output work/example-report.md
```

The example is intended for QNX SDP 8.0 with the `gcc_ntoaarch64le` variant:

```sh
cd examples/minimal-qnx-channel
make QNX_VARIANT=gcc_ntoaarch64le
./qnx-channel-demo
```

Those are build instructions, not a report of a verified build. QNX headers, `qcc`, and a suitable QNX target are required; this repository does not bundle the QNX SDK.

## Development

BuildLens uses only the Python standard library at runtime. See [CONTRIBUTING.md](CONTRIBUTING.md) for scope and contribution guidance. Project progress and the remaining QNX validation milestone are documented in [LEVELS.md](LEVELS.md).

## License

MIT. See [LICENSE](LICENSE).
