# Contributing

QNX BuildLens is an alpha, host-based review aid. Contributions should keep its output traceable and its limits explicit.

## Engineering principles

- Keep runtime dependencies in the Python standard library.
- Preserve Python 3.10 compatibility.
- Keep scanning local; do not upload repository contents.
- Cite matches with project-relative paths and line numbers.
- Treat every pattern match as evidence to review, never as proof of a successful QNX build or runtime.
- When changing a detection pattern, describe likely false positives and false negatives.
- Document changes to the JSON report structure and increment its schema version for incompatible changes.

## QNX-specific claims

Claims that the example builds or runs require an actual QNX SDP 8.0 toolchain and a named hardware or QEMU target. Record the QNX version, target, build command, and observed result. Do not describe static scan output as target validation.

## Pull requests

Please include:

- the problem and intended behavior;
- representative evidence that demonstrates the change;
- compatibility or report-format impact;
- verification performed, including any target or SDK limitations.

Keep changes focused and avoid committing generated reports, SDK binaries, credentials, or private source excerpts.
