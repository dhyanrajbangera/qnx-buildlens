# QNX BuildLens

**Find QNX evidence in a codebase, cite where it lives, and optionally enforce selected checks in CI.**

![QNX BuildLens scans project files, reports cited findings, and supports optional CI gates](assets/buildlens-overview.png)

QNX BuildLens is an offline command-line tool for reviewing projects that target QNX 8.0. It searches selected source, build, and configuration files, then writes a Markdown report with file-and-line references. An optional JSON report supports follow-up automation. Project files stay on the host.

## Workflow

1. Point BuildLens at a project directory.
2. It scans text files for six categories of QNX-related signals.
3. It writes a report containing matching paths, line numbers, and excerpts.
4. Add `--require` checks when a CI job should fail if chosen signals are absent.

The sample findings in the cover image come from the included example files. They illustrate report citations; they are not evidence that the example has been built on QNX.

## Checks

| Key | Example signals |
|---|---|
| `compiler` | `qcc`, `q++` |
| `qnx_make` | `nto`, `.bld`, `mkifs` |
| `toolchain` | QNX target variants such as `gcc_ntoaarch64le` |
| `qnx_api` | Headers and APIs such as `ChannelCreate`, `MsgSend`, `slog2` |
| `runtime_config` | `procnto`, startup and image configuration |
| `qnx_version` | Explicit QNX 8.0 version references |

BuildLens reports matches and missing signals. It does not certify a project: text matches can be examples or documentation, and a static scan cannot prove compilation, runtime behavior, timing, or safety.

## Install

Requires Python 3.10 or newer. Install from this repository:

```sh
python -m pip install .
```

The scanner has no third-party runtime dependencies.

## Run a scan

```sh
qnx-buildlens ./path/to/project --output buildlens-report.md --json buildlens-report.json
```

Without installing the command:

```sh
python -m qnx_buildlens.cli ./path/to/project
```

The scanner reads selected source, build, configuration, and documentation text files up to 1 MB. It skips hidden folders, common generated output folders, and dependency directories. Put reports outside the scanned tree so later scans do not inspect previous reports.

## Add a CI gate

Require only the evidence relevant to your project. Repeat `--require` for each check; BuildLens still writes the report and returns exit code `1` if a requested group is missing.

```sh
qnx-buildlens ./path/to/project --require compiler --require toolchain --require qnx_api
```

Exit codes: `0` report generated and required checks found; `1` report generated but a required group is missing; `2` invalid project path or output error.

## Example and QNX validation

`examples/minimal-qnx-service/` contains a small QNX Neutrino channel-service source file and a Makefile using `qcc`. BuildLens can scan it on the host:

```sh
python -m qnx_buildlens.cli examples/minimal-qnx-service --output work/example-report.md
```

BuildLens itself runs on the host and supports QNX development by locating QNX toolchain, target, API, and image-configuration evidence. The included C example is intended for QNX SDP 8.0, but has not yet been built or run on QEMU or hardware. A real QNX build and target run are required to verify it.

See [project progress levels](LEVELS.md) for what is implemented and what remains.

## License

MIT. See [LICENSE](LICENSE).
