# TSQX Quickstart Guide

TSQX is a compact plain-text language for Euclidean geometry diagrams. Write a few lines describing points, circles, feet, and intersections,
and Asymptote turns them into sharp, mathematically accurate vector PDFs—ideal for handouts, competition problems, and AI-assisted drawing.

This book uses upstream [vEnhance/tsqx](https://github.com/vEnhance/tsqx) `v2.0.0`.
The `book/` directory adds this guide, the full Chinese handbook, runnable examples,
the theme library (`book/templates/tsqx/ldgeo.asy`), and helper scripts (`book/scripts/tsqx_theme.py`, `book/scripts/build_tsqx.py`).

## Step 1: Set Up Your Environment

Pick whichever path fits your workflow.

### Option A: VS Code Extension (Fastest Start)

1. Install [TSQX Compiler](https://marketplace.visualstudio.com/items?itemName=LYDT.tsqx-compiler) in VS Code (source: [YZDame/tsqx-compiler](https://github.com/YZDame/tsqx-compiler)).
2. Open any `.tsqx` file to get a live SVG preview as you type—no Python setup needed just to inspect figures.
3. To auto-compile PDFs on save, also install [Asymptote](https://asymptote.sourceforge.io/) and a TeX distribution containing `pdflatex` (TeX Live, MacTeX, or MiKTeX).
   Poppler (`pdftocairo`) is optional for SVG/PNG export and Asymptote preview fallback.

Useful settings (defaults work well for most users):

- `tsqx.theme`: Theme preset, default `auto`.
- `tsqx.scale`: Canvas width preset (`default`, `compact`, `standard`, or `wide`).
- `tsqx.extraTsqxArgs`: Arguments forwarded to `tsqx`, default `["-p"]`.
- `tsqx.transpilerBackend`: Defaults to `"typescript"` (built-in instant preview); can also be `"auto"` or `"python"`.
- `tsqx.themeScriptPath`: Optional path to `book/scripts/tsqx_theme.py` (supports `${workspaceFolder}` and `${fileDirname}`;
  when empty, checks `TSQX_THEME_SCRIPT` and ancestor folders up to the workspace root).
- `tsqx.pythonPath` / `tsqx.customLdgeoPath`: Optional overrides for Python or a custom `ldgeo.asy`.

### Option B: Command-Line Setup

Make sure you have Python 3.11+, Asymptote (`asy`), and TeX (`pdflatex`), then install `tsqx`:

```bash
# Option 1: Install from the upstream tsqx checkout
python3 -m pip install -e .

# Option 2: Install directly from upstream without cloning
python3 -m pip install "git+https://github.com/vEnhance/tsqx.git@v2.0.0"
```

Verify the installation:

```bash
tsqx --version   # should print 2.0.0
asy --version
```

## Step 2: Your First Figure in 3 Minutes

Create `tri.tsqx` with these 4 lines:

```text
~triangle A B C
D 270 = foot A B C
A--B--C--cycle / 0.1 lightcyan / blue
A--D / dashed gray
```

What each line does:

1. `~triangle A B C` places a triangle on the unit circle with default dots and labels.
2. `D 270 = foot A B C` computes the foot of the altitude from `A` to line `BC` and places its label at `270` degrees (straight below).
3. `A--B--C--cycle / 0.1 lightcyan / blue` fills the triangle with 10% opacity `lightcyan` and strokes the border in `blue`.
4. `A--D / dashed gray` draws altitude `AD` as a dashed gray segment.

Compile it to `tri.pdf`:

```bash
tsqx -p tri.tsqx > tri.asy
asy -f pdf tri.asy
```

You can also run the same commands on [`examples/figures/demo.txt`](examples/figures/demo.txt)—plain `.txt` files work too.
When you are ready for more constructors and options,
see the [Syntax Reference](docs/syntax-reference.md) (Chinese) or the [Full Chinese Manual PDF](examples/tsqx_example.pdf).

## Step 3: Draw Geometry Problems with AI

Asking an AI for 15 lines of declarative TSQX is far easier to verify and adjust than 100 lines of raw TikZ coordinates.
With [YZDame/tsqx-gen-skill](https://github.com/YZDame/tsqx-gen-skill) (`$tsqx-gen`), the workflow takes 4 steps:

1. **Install the skill** (other AI coding assistants supporting `SKILL.md` can import the repo directly):

   ```bash
   git clone https://github.com/YZDame/tsqx-gen-skill.git "${CODEX_HOME:-$HOME/.codex}/skills/tsqx-gen-skill"
   ```

2. **Send the problem and layout hints**:

   ```text
   Use $tsqx-gen to generate TSQX for this geometry problem:
   - Problem: In acute triangle ABC, D is the foot of A on BC, M is the midpoint of BC... (replace with your statement)
   - Scope: Statement diagram only (do not add proof-only auxiliary lines)
   - Layout: Keep BC horizontal with AB < AC, and avoid overlapping labels
   - Checks: Include assertions for the key perpendicular/collinear/equal-distance conditions
   ```

3. **Review and preview**: By default the skill replies in five sections—`Assumptions`, `Geometry Parse`, `TSQX`, `Checks`, and `Open Questions`—
   separating exact givens from layout choices. Open the `.tsqx` file in VS Code to inspect the diagram and confirm the assertions pass.

4. **Tweak labels and export**: Adjust any crowded label angle (for example, change `M 270` to `M 235`), then export to PDF.

To double-check generated figures from the command line inside `tsqx-gen-skill`:

```bash
# Plain upstream pipeline
python3 scripts/verify_tsqx_pipeline.py --theme none --no-cache --output-dir /tmp/tsqx-check testdata/v2.tsqx

# With a semantic theme
python3 scripts/verify_tsqx_pipeline.py --theme okabe-ito \
  --theme-script /path/to/tsqx-guide/book/scripts/tsqx_theme.py \
  --output-dir /tmp/tsqx-themed testdata/pedal.tsqx
```

## Step 4: Consistent Themes & Batch Builds

Native colors like `blue` and `dashed` are plenty for quick one-off sketches.
For multi-figure handouts or exams where you want consistent styling and easy switching between color and black-and-white print,
use `book/scripts/tsqx_theme.py` (Python 3.11+ standard library only):

```bash
python3 book/scripts/tsqx_theme.py -p book/examples/figures/fig1.tsqx > fig1.asy
asy -f pdf fig1.asy
```

Five primary palettes are built in (`okabe-ito` is the default):

- `okabe-ito` (default): High-contrast, colorblind-safe palette for digital notes and handouts.
- `latte`: Soft, bright paper-friendly colors.
- `tol-muted`: Restrained, low-saturation palette for clean academic styling.
- `matlab`: Crisp blue-orange-green engineering palette.
- `colormath`: Deeper, print-oriented color palette.

Use `--theme print` for crisp monochrome laser printing. See the [Theme Guide](docs/theme-guide.md) (Chinese) for semantic pens, project config files, and 1:1 LaTeX sizing.

Handy commands for larger sets of figures:

```bash
# Batch-compile a folder (supports --scale compact|standard|wide and -j for parallel jobs)
python3 book/scripts/build_tsqx.py book/examples/figures/ --theme okabe-ito --standalone

# List all available theme names
python3 book/scripts/tsqx_theme.py --list-themes

# Rebuild the full Chinese manual PDF (requires Python 3.11+, Asymptote, pdfLaTeX, XeLaTeX + CJK fonts, latexmk)
sh book/examples/build.sh
```

## Links

- [中文入门指南 (Chinese README)](README.md)
- [Full Chinese Manual PDF](examples/tsqx_example.pdf)
- [Syntax Reference (Chinese)](docs/syntax-reference.md) · [Theme Guide (Chinese)](docs/theme-guide.md) · [Troubleshooting (Chinese)](docs/troubleshooting.md)
- Upstream docs: [SPEC.md](https://github.com/vEnhance/tsqx/blob/v2.0.0/docs/SPEC.md) · [FUNCTIONS.md](https://github.com/vEnhance/tsqx/blob/v2.0.0/docs/FUNCTIONS.md)
