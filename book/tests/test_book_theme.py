from __future__ import annotations

import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

BOOK_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BOOK_ROOT.parent
THEME_SCRIPT = BOOK_ROOT / "scripts" / "tsqx_theme.py"
LDGEO_FILE = BOOK_ROOT / "templates" / "tsqx" / "ldgeo.asy"
FIGURES_DIR = BOOK_ROOT / "examples" / "figures"

EXAMPLE_SOURCES = [
    ("demo.txt", "none"),
    ("fig1.tsqx", "classic"),
    ("fig2.tsqx", "classic"),
    ("fig3.tsqx", "classic"),
    ("fig4_ninepoint.tsqx", "classic"),
    ("fig5_radical_axis.tsqx", "classic"),
    ("fig6_tangents_other.tsqx", "classic"),
    ("fig7_harmonic.tsqx", "classic"),
    ("fig8_solver_assert.tsqx", "classic"),
    ("reflection.tsqx", "none"),
    ("theme_demo.tsqx", "classic"),
]


@pytest.fixture
def theme_mod(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location("tsqx_book_theme", THEME_SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, mod)
    spec.loader.exec_module(mod)
    return mod


def test_theme_constants_and_ldgeo_parity(theme_mod: ModuleType) -> None:
    assert theme_mod.DEFAULT_SEMANTIC_THEME == "okabe-ito"
    assert theme_mod.PRIMARY_THEMES == (
        "okabe-ito",
        "latte",
        "tol-muted",
        "matlab",
        "colormath",
    )
    assert theme_mod.COMPAT_THEMES == (
        "okabe-ito-v1",
        "classic",
        "print",
        "flexoki",
        "slides",
        "evan",
    )
    assert theme_mod.VALID_THEMES == (
        "none",
        *theme_mod.PRIMARY_THEMES,
        *theme_mod.COMPAT_THEMES,
    )
    assert theme_mod.DEFAULT_LDGEO == LDGEO_FILE
    assert LDGEO_FILE.is_file()

    ldgeo_text = LDGEO_FILE.read_text(encoding="utf-8")
    assert "Canonical SSOT: book/templates/tsqx/ldgeo.asy" in ldgeo_text
    assert "/path/to/book/templates/tsqx" in ldgeo_text
    assert ldgeo_text.count("applytheme(_ldgeo_init_theme());") == 1
    for theme in (*theme_mod.PRIMARY_THEMES, *theme_mod.COMPAT_THEMES):
        assert f't == "{theme}"' in ldgeo_text
    for pen in theme_mod.SEMANTIC_PEN_TOKENS:
        assert f"pen {pen};" in ldgeo_text
    for helper in theme_mod.LDGEO_HELPERS:
        assert f"{helper}(" in ldgeo_text


def test_automatic_theme_detection_and_comment_isolation(
    theme_mod: ModuleType,
) -> None:
    for pen in theme_mod.SEMANTIC_PEN_TOKENS:
        assert theme_mod.automatic_theme(f"~triangle A B C\nA--B / {pen}\n") == (
            "okabe-ito"
        )
    for helper in theme_mod.LDGEO_HELPERS:
        assert theme_mod.automatic_theme(f"~triangle A B C\n!{helper}(A, B);\n") == (
            "okabe-ito"
        )

    assert theme_mod.automatic_theme("~triangle A B C\nA--B / blue # / key\n") == "none"
    assert (
        theme_mod.automatic_theme(
            '~triangle A B C\n!label("given check_perp", A);\n// aux\n'
        )
        == "none"
    )
    assert theme_mod.automatic_theme("mark = (0, 0)\nkey = (1, 0)\n") == "none"


def test_automatic_theme_from_asy_and_banner_isolation(
    theme_mod: ModuleType,
) -> None:
    for pen in theme_mod.SEMANTIC_PEN_TOKENS:
        assert theme_mod.automatic_theme_from_asy(f"draw(A--B, {pen});\n") == (
            "okabe-ito"
        )
    for helper in theme_mod.LDGEO_HELPERS:
        assert theme_mod.automatic_theme_from_asy(f"{helper}(A, B);\n") == "okabe-ito"

    plain_asy = (
        "import geometry;\n"
        "size(7.5cm);\n"
        'usepackage("amsmath");\n'
        'usepackage("amssymb");\n'
        'settings.tex="pdflatex";\n'
        'settings.outformat="pdf";\n'
        "pair A = (0, 0);\n"
        'label("given check_perp", A);\n'
        "// draw(A--B, key);\n"
        "/* TSQX source banner:\n"
        "   A--B / key\n"
        "   !check_perp(A, B, C, D);\n"
        "*/\n"
    )
    assert theme_mod.automatic_theme_from_asy(plain_asy) == "none"

    # Re-scanning already-themed plain .asy must ignore inlined ldgeo.asy declarations
    themed_plain = theme_mod.inject_theme_into_asy(plain_asy, "okabe-ito", LDGEO_FILE)
    assert theme_mod.automatic_theme_from_asy(themed_plain) == "none"


def test_discover_project_theme_precedence_and_symlinks(
    tmp_path: Path, theme_mod: ModuleType
) -> None:
    root = tmp_path / "proj"
    sub = root / "chap1" / "figs"
    sub.mkdir(parents=True)
    fig_a = sub / "a.tsqx"
    fig_b = sub / "b.tsqx"
    fig_a.write_text("~triangle A B C\n", encoding="utf-8")
    fig_b.write_text("~triangle A B C\n", encoding="utf-8")

    # 1. project.yaml at ancestor
    (root / "project.yaml").write_text(
        'title: demo\ntsqx_theme: "colormath" # comment\n', encoding="utf-8"
    )
    assert theme_mod.discover_project_theme(fig_a) == "colormath"

    # Single-quoted and unquoted variants
    (root / "project.yaml").write_text("tsqx_theme: 'tol-muted'\n", encoding="utf-8")
    assert theme_mod.discover_project_theme(fig_a) == "tol-muted"
    (root / "project.yaml").write_text("tsqx_theme: matlab\n", encoding="utf-8")
    assert theme_mod.discover_project_theme(fig_a) == "matlab"

    # 2. .tsqxrc.json theme overrides project.yaml
    (root / "chap1" / ".tsqxrc.json").write_text(
        json.dumps({"theme": "latte", "fileThemes": {"figs/a.tsqx": "print"}}),
        encoding="utf-8",
    )
    assert theme_mod.discover_project_theme(fig_a) == "print"
    assert theme_mod.discover_project_theme(fig_b) == "latte"

    # 3. Unknown theme in config is ignored cleanly
    (sub / ".tsqxrc.json").write_text(
        json.dumps({"theme": "bogus", "fileThemes": {"a.tsqx": "also-bogus"}}),
        encoding="utf-8",
    )
    assert theme_mod.discover_project_theme(fig_a) == "print"

    # 4. Nonexistent virtual source path & symlink safety
    unsaved = sub / "unsaved_buffer.tsqx"
    assert theme_mod.discover_project_theme(unsaved) == "latte"
    link = tmp_path / "link_a.tsqx"
    link.symlink_to(fig_a)
    assert theme_mod.discover_project_theme(link) == "print"


def test_resolve_theme_precedence_and_source_disambiguation(
    tmp_path: Path, theme_mod: ModuleType
) -> None:
    # A point named `mark` in plain .tsqx produces `pair mark = (0, 0);` in .asy.
    # Passing --source allows accurate .tsqx-level analysis instead of .asy fallback.
    src = tmp_path / "points.tsqx"
    src.write_text("mark = (0, 0)\n", encoding="utf-8")
    raw_asy = "pair mark = (0, 0);\ndot(mark);\n"

    assert (
        theme_mod.resolve_theme("auto", raw_asy, source_path=src, from_asy=True)
        == "none"
    )
    assert theme_mod.resolve_theme("latte", raw_asy, source_path=src) == "latte"

    with pytest.raises(ValueError, match="Unknown theme"):
        theme_mod.resolve_theme("not-a-theme", raw_asy)


def test_inject_theme_anchored_preamble_idempotency_and_stripping(
    tmp_path: Path, theme_mod: ModuleType
) -> None:
    raw_v2_asy = (
        "import geometry;\n"
        "size(7.5cm);\n"
        'usepackage("amsmath");\n'
        'usepackage("amssymb");\n'
        'settings.tex="pdflatex";\n'
        'settings.outformat="pdf";\n'
        "\n"
        "// leading comment\n"
        "pair A = dir(110);\n"
        "draw(A--dir(210), given);\n"
        "/* trailing TSQX banner\n"
        "size(99cm);\n"
        "// --- Begin inlined ldgeo.asy (theme: spoof) ---\n"
        "*/\n"
    )

    once = theme_mod.inject_theme_into_asy(raw_v2_asy, "okabe-ito", LDGEO_FILE)
    lines = once.splitlines()
    assert lines[:6] == [
        "import geometry;",
        "size(7.5cm);",
        'usepackage("amsmath");',
        'usepackage("amssymb");',
        'settings.tex="pdflatex";',
        'settings.outformat="pdf";',
    ]
    assert lines[6] == "// --- Begin inlined ldgeo.asy (theme: okabe-ito) ---"
    assert once.count('applytheme("okabe-ito");') == 1
    assert "applytheme(_ldgeo_init_theme());" not in once
    # Blank line and body preserved after End marker
    end_idx = lines.index("// --- End inlined ldgeo.asy ---")
    assert lines[end_idx + 1] == ""
    assert lines[end_idx + 2] == "// leading comment"

    # Idempotent same-theme re-injection
    twice = theme_mod.inject_theme_into_asy(once, "okabe-ito", LDGEO_FILE)
    assert twice == once

    # Switching themes replaces existing block cleanly
    switched = theme_mod.inject_theme_into_asy(once, "latte", LDGEO_FILE)
    assert switched == theme_mod.inject_theme_into_asy(raw_v2_asy, "latte", LDGEO_FILE)
    assert switched.count("// --- Begin inlined ldgeo.asy (theme: latte) ---") == 1
    assert switched.count("// --- End inlined ldgeo.asy ---") == 1

    # Stripping via theme="none" returns exact original .asy (preserving spoof in banner!)
    stripped = theme_mod.inject_theme_into_asy(switched, "none", LDGEO_FILE)
    assert stripped == raw_v2_asy

    # theme="none" on unthemed input is verbatim passthrough
    assert theme_mod.inject_theme_into_asy(raw_v2_asy, "none", LDGEO_FILE) == raw_v2_asy

    # No leading preamble -> insert at line 0 even if body has size(...)
    no_preamble = "pair A = (0, 0);\nsize(5cm);\ndraw(A--(1, 0), given);\n"
    injected_top = theme_mod.inject_theme_into_asy(no_preamble, "matlab", LDGEO_FILE)
    assert injected_top.startswith(
        "// --- Begin inlined ldgeo.asy (theme: matlab) ---\n"
    )

    # Unclosed marker raises ValueError
    unclosed = "// --- Begin inlined ldgeo.asy (theme: latte) ---\npair A = (0, 0);\n"
    with pytest.raises(ValueError, match="Unclosed"):
        theme_mod.inject_theme_into_asy(unclosed, "okabe-ito", LDGEO_FILE)

    # Missing ldgeo.asy raises FileNotFoundError
    with pytest.raises(FileNotFoundError):
        theme_mod.inject_theme_into_asy(
            raw_v2_asy, "okabe-ito", tmp_path / "missing.asy"
        )


def test_cli_list_themes_and_flag_validation(
    theme_mod: ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    assert theme_mod.main(["--list-themes"]) == 0
    listed = capsys.readouterr().out.strip().splitlines()
    assert listed == [*theme_mod.PRIMARY_THEMES, *theme_mod.COMPAT_THEMES, "none"]

    assert theme_mod.main(["--list-themes", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload == {
        "default": "okabe-ito",
        "primary": list(theme_mod.PRIMARY_THEMES),
        "compat": list(theme_mod.COMPAT_THEMES),
        "special": ["auto", "none"],
        "valid": list(theme_mod.VALID_THEMES),
    }

    for bad_argv in (
        ["--json"],
        ["--from-asy", "-p"],
        ["--from-asy", "-s", "6cm"],
        ["--from-asy", "--tsqx-cmd", "python3 -m tsqx"],
        ["--v1"],
        ["--v2"],
        ["--t"],
        ["--theme", "bogus"],
    ):
        with pytest.raises(SystemExit) as excinfo:
            theme_mod.main(bad_argv)
        assert excinfo.value.code == 2
        captured = capsys.readouterr()
        assert captured.out == ""
        assert captured.err != ""


def test_cli_end_to_end_from_asy_and_error_propagation(
    tmp_path: Path,
    theme_mod: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    tsqx_cmd = f"{sys.executable} -m tsqx"

    # End-to-end across all VALID_THEMES via stdin
    for theme in theme_mod.VALID_THEMES:
        monkeypatch.setattr(
            sys, "stdin", io.StringIO("~triangle A B C\nD = foot A B C\n")
        )
        rc = theme_mod.main(
            ["--theme", theme, "--tsqx-cmd", tsqx_cmd, "-s", "6cm", "-t"]
        )
        assert rc == 0
        captured = capsys.readouterr()
        assert captured.err == ""
        out = captured.out
        assert "projection(B, C)*A" in out
        assert "pair foot(" not in out
        assert "/* ---+" not in out
        if theme == "none":
            assert "import geometry;" not in out
            assert "applytheme(" not in out
        else:
            assert "import geometry;" in out
            assert "size(6cm);" in out
            assert out.count(f'applytheme("{theme}");') == 1

    # Explicit -p with --theme none keeps preamble without ldgeo injection
    monkeypatch.setattr(sys, "stdin", io.StringIO("A = (0, 0)\n"))
    assert theme_mod.main(["-p", "--theme", "none", "--tsqx-cmd", tsqx_cmd]) == 0
    plain_with_pre = capsys.readouterr().out
    assert "import geometry;" in plain_with_pre
    assert "applytheme(" not in plain_with_pre

    # --from-asy mode with --source & -o must NOT invoke upstream tsqx
    def fail_if_called(*args: object, **kwargs: object) -> str:
        raise AssertionError("transpile_with_upstream must not run in --from-asy mode")

    monkeypatch.setattr(theme_mod, "transpile_with_upstream", fail_if_called)
    src_file = tmp_path / "tri.tsqx"
    src_file.write_text("~triangle A B C\nA--B / key\n", encoding="utf-8")
    (tmp_path / ".tsqxrc.json").write_text('{"theme": "tol-muted"}', encoding="utf-8")
    raw_asy_file = tmp_path / "tri_raw.asy"
    raw_asy_file.write_text(plain_with_pre, encoding="utf-8")
    out_asy = tmp_path / "tri_out.asy"

    assert (
        theme_mod.main(
            [
                "--from-asy",
                "--source",
                str(src_file),
                "-o",
                str(out_asy),
                str(raw_asy_file),
            ]
        )
        == 0
    )
    assert capsys.readouterr().out == ""
    written = out_asy.read_text(encoding="utf-8")
    assert 'applytheme("tol-muted");' in written

    # Missing --ldgeo returns exit code 2, empty stdout
    assert (
        theme_mod.main(
            [
                "--from-asy",
                "--theme",
                "okabe-ito",
                "--ldgeo",
                str(tmp_path / "nope.asy"),
                str(raw_asy_file),
            ]
        )
        == 2
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "not found" in captured.err


def test_cli_subprocess_syntax_error_and_utf8_under_c_locale(tmp_path: Path) -> None:
    env = os.environ.copy()
    env["LC_ALL"] = "C"
    env.pop("PYTHONPATH", None)

    # Parse SyntaxError must propagate returncode 1, forward stderr, emit empty stdout, not touch -o
    bad_out = tmp_path / "should_not_exist.asy"
    parse_proc = subprocess.run(
        [
            sys.executable,
            str(THEME_SCRIPT),
            "-p",
            "--tsqx-cmd",
            f"{sys.executable} -m tsqx",
            "-o",
            str(bad_out),
        ],
        input="A = (0, 0)\nP = (A\n",
        text=True,
        encoding="utf-8",
        capture_output=True,
        env=env,
        check=False,
    )
    assert parse_proc.returncode == 1
    assert parse_proc.stdout == ""
    assert "tsqx: line 2:" in parse_proc.stderr
    assert not bad_out.exists()

    # Special-function arity error must also propagate cleanly with empty stdout
    arity_proc = subprocess.run(
        [
            sys.executable,
            str(THEME_SCRIPT),
            "-p",
            "--tsqx-cmd",
            f"{sys.executable} -m tsqx",
        ],
        input="H = foot A B\n",
        text=True,
        encoding="utf-8",
        capture_output=True,
        env=env,
        check=False,
    )
    assert arity_proc.returncode == 1
    assert arity_proc.stdout == ""
    assert "tsqx: foot takes 3 arguments" in arity_proc.stderr

    # UTF-8 Chinese comment under LC_ALL=C succeeds via repo-root PYTHONPATH auto-injection
    good_proc = subprocess.run(
        [
            sys.executable,
            str(THEME_SCRIPT),
            "-p",
            "--tsqx-cmd",
            f"{sys.executable} -m tsqx",
            str(FIGURES_DIR / "fig1.tsqx"),
        ],
        text=True,
        encoding="utf-8",
        capture_output=True,
        env=env,
        check=False,
    )
    assert good_proc.returncode == 0, good_proc.stderr
    assert 'applytheme("classic");' in good_proc.stdout
    assert "projection(" in good_proc.stdout


@pytest.mark.parametrize(("filename", "expected_theme"), EXAMPLE_SOURCES)
def test_all_11_example_figures_transpile_cleanly(
    theme_mod: ModuleType, filename: str, expected_theme: str
) -> None:
    src_path = FIGURES_DIR / filename
    assert src_path.is_file()
    source_text = src_path.read_text(encoding="utf-8")
    resolved = theme_mod.resolve_theme("auto", source_text, source_path=src_path)
    assert resolved == expected_theme

    raw_asy = theme_mod.transpile_with_upstream(
        source_text,
        preamble=True,
        size="5.5cm" if filename == "demo.txt" else "7.5cm",
        tsqx_cmd=[sys.executable, "-m", "tsqx"],
    )
    final_asy = theme_mod.inject_theme_into_asy(raw_asy, resolved, LDGEO_FILE)
    assert final_asy.startswith("import geometry;\n")
    assert "pair foot(" not in final_asy
    if expected_theme == "none":
        assert "// --- Begin inlined ldgeo.asy" not in final_asy
    else:
        assert f'applytheme("{expected_theme}");' in final_asy


def test_checked_in_example_asy_files_are_v2() -> None:
    asy_files = sorted(FIGURES_DIR.glob("*.asy"))
    assert len(asy_files) == 10
    for asy_path in asy_files:
        text = asy_path.read_text(encoding="utf-8")
        lines = text.splitlines()
        assert lines[0] == "import geometry;"
        assert lines[1] == (
            "size(5.5cm);" if asy_path.name == "demo.asy" else "size(7.5cm);"
        )
        assert lines[5] == 'settings.outformat="pdf";'
        for v1_artifact in (
            "pair foot(",
            "pair orthocenter(",
            "path Line(",
            "import settings;",
        ):
            assert v1_artifact not in text
        if asy_path.name == "demo.asy":
            assert "// --- Begin inlined ldgeo.asy" not in text
        else:
            assert lines[6] == "// --- Begin inlined ldgeo.asy (theme: classic) ---"
            assert "Canonical SSOT: book/templates/tsqx/ldgeo.asy" in text
            assert 'applytheme("classic");' in text


@pytest.mark.skipif(shutil.which("asy") is None, reason="asy not installed")
def test_live_asy_compile_smoke(tmp_path: Path) -> None:
    asy_out = tmp_path / "live_fig1.asy"
    proc = subprocess.run(
        [
            sys.executable,
            str(THEME_SCRIPT),
            "-p",
            "--tsqx-cmd",
            f"{sys.executable} -m tsqx",
            "--theme",
            "okabe-ito",
            "-o",
            str(asy_out),
            str(FIGURES_DIR / "fig1.tsqx"),
        ],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    asy_proc = subprocess.run(
        ["asy", "-f", "pdf", "-o", str(tmp_path / "live_fig1"), str(asy_out)],
        text=True,
        capture_output=True,
        check=False,
    )
    assert asy_proc.returncode == 0, asy_proc.stderr
    assert (tmp_path / "live_fig1.pdf").stat().st_size > 0
