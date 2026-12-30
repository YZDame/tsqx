# TSQX Chinese handbook

Read the [Chinese manual](examples/tsqx_example.pdf), browse its [LaTeX source](examples/tsqx_example.tex) or try [reflection.tsqx](examples/figures/reflection.tsqx). See the [Chinese README](README.md) for installation commands and the [syntax reference](docs/syntax-reference.md) for migration examples.

- [TSQX Compiler 0.8.0](https://marketplace.visualstudio.com/items?itemName=LYDT.tsqx-compiler) defaults to v2. For a legacy workspace set `"tsqx.extraTsqxArgs": ["-p", "--v1"]` in `.vscode/settings.json`.
- [Upstream v2.0.0](https://github.com/vEnhance/tsqx/tree/v2.0.0) uses `tsqx -p reflection.tsqx > reflection.asy`. It accepts no version switch.
- This checkout retains v1 by default. Install it with `python3 -m pip install -e .` in a separate environment. Use `tsqx --v2 -p examples/figures/reflection.tsqx > reflection.asy`, then `asy -f pdf reflection.asy`. Omit `--v2` for v1. New semantic drawings use Okabe–Ito unless overridden by [theme settings](docs/theme-guide.md).

With Python 3.11+, Asymptote, pdfLaTeX, XeLaTeX with Chinese support and latexmk installed, run `sh examples/build.sh` from the repository root. It rebuilds the handbook using v2 in a temporary directory and preserves archived figures.
