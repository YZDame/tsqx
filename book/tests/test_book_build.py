from __future__ import annotations

import importlib.util
import shutil
import sys
from pathlib import Path
from subprocess import CompletedProcess
from types import ModuleType

import pytest

BOOK_ROOT = Path(__file__).resolve().parents[1]
BUILD_SCRIPT = BOOK_ROOT / "scripts" / "build_tsqx.py"

ALL_NON_NONE_THEMES = (
    "okabe-ito",
    "latte",
    "tol-muted",
    "matlab",
    "colormath",
    "okabe-ito-v1",
    "classic",
    "print",
    "flexoki",
    "slides",
    "evan",
)


@pytest.fixture
def build_script(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location("tsqx_book_build", BUILD_SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, mod)
    spec.loader.exec_module(mod)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    return mod


@pytest.fixture
def mock_renderers(
    monkeypatch: pytest.MonkeyPatch, build_script: ModuleType
) -> list[list[str]]:
    renderer_calls: list[list[str]] = []
    png_results = iter([1, 0])

    def run(args: list[str], **kwargs: object) -> CompletedProcess[str]:
        del kwargs
        renderer_calls.append(args)
        if args[0] == "pdftoppm":
            result = next(png_results)
            if result == 0:
                Path(f"{args[-1]}.png").write_bytes(b"mock PNG")
            return CompletedProcess(
                args, result, stdout="", stderr="mock error" if result else ""
            )
        assert args[0] in {"fake-asy", "other-asy"}
        Path(f"{args[args.index('-o') + 1]}.pdf").write_bytes(b"%PDF-mock")
        return CompletedProcess(args, 0, stdout="", stderr="")

    monkeypatch.setattr(build_script.subprocess, "run", run)
    monkeypatch.setattr(build_script.shutil, "which", lambda command: None)
    return renderer_calls


def test_build_tsqx_inprocess_parallel_and_cache(
    tmp_path: Path, build_script: ModuleType
) -> None:
    src_dir = tmp_path / "src"
    out_dir = tmp_path / "out"
    src_dir.mkdir()
    (src_dir / "a.tsqx").write_text(
        "~triangle A B C\nD = foot A B C\nA--B--C--cycle / given\n",
        encoding="utf-8",
    )
    (src_dir / "b.tsqx").write_text(
        "~regular P Q R S\nP--Q--R--S--cycle / key\n",
        encoding="utf-8",
    )

    rc1 = build_script.main(
        [str(src_dir), "--no-pdf", "--output-dir", str(out_dir), "-j", "2"]
    )
    assert rc1 == 0
    a_asy = (out_dir / "a.asy").read_text(encoding="utf-8")
    assert a_asy.startswith("import geometry;\n")
    assert "projection(B, C)*A" in a_asy
    assert "pair foot(" not in a_asy
    assert (out_dir / "b.asy").is_file()

    # Second run hits cache and leaves mtimes intact
    mtime_a = (out_dir / "a.asy").stat().st_mtime_ns
    mtime_b = (out_dir / "b.asy").stat().st_mtime_ns
    rc2 = build_script.main(
        [str(src_dir), "--no-pdf", "--output-dir", str(out_dir), "-j", "2"]
    )
    assert rc2 == 0
    assert (out_dir / "a.asy").stat().st_mtime_ns == mtime_a
    assert (out_dir / "b.asy").stat().st_mtime_ns == mtime_b

    # Mutate only a.tsqx: only a.asy rebuilds
    (src_dir / "a.tsqx").write_text("~triangle A B C\nA--B / key\n", encoding="utf-8")
    rc3 = build_script.main(
        [str(src_dir), "--no-pdf", "--output-dir", str(out_dir), "-j", "2"]
    )
    assert rc3 == 0
    assert "key" in (out_dir / "a.asy").read_text(encoding="utf-8")
    assert (out_dir / "a.asy").stat().st_mtime_ns != mtime_a
    assert (out_dir / "b.asy").stat().st_mtime_ns == mtime_b


def test_build_tsqx_invalidates_cache_when_compiler_changes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    build_script: ModuleType,
) -> None:
    import tsqx.emitter as upstream_emitter

    compiler_dir = tmp_path / "compiler_pkg"
    compiler_dir.mkdir()
    assert upstream_emitter.__file__ is not None
    compiler_file = compiler_dir / "emitter.py"
    compiler_file.write_bytes(Path(upstream_emitter.__file__).read_bytes())
    monkeypatch.setattr(upstream_emitter, "__file__", str(compiler_file))

    source = tmp_path / "triangle.tsqx"
    source.write_text("~triangle A B C\n", encoding="utf-8")
    args = [str(source), "--no-pdf"]

    assert build_script.main(args) == 0
    assert "[OK]" in capsys.readouterr().out
    assert build_script.main(args) == 0
    assert "[CACHED]" in capsys.readouterr().out

    with compiler_file.open("ab") as fh:
        fh.write(b"\n# compiler update\n")
    assert build_script.main(args) == 0
    assert "[OK]" in capsys.readouterr().out


def test_build_tsqx_invalidates_cache_when_renderer_changes(
    tmp_path: Path, build_script: ModuleType, mock_renderers: list[list[str]]
) -> None:
    source = tmp_path / "triangle.tsqx"
    source.write_text("~triangle A B C\nA--B / key\n", encoding="utf-8")

    for command in ["fake-asy", "fake-asy", "other-asy", "other-asy --flag"]:
        assert build_script.main([str(source), "--asy-cmd", command]) == 0

    assert [args[: args.index("-autoimport")] for args in mock_renderers] == [
        ["fake-asy"],
        ["other-asy"],
        ["other-asy", "--flag"],
    ]
    for call in mock_renderers:
        idx = call.index("-autoimport")
        assert call[idx + 1 : idx + 4] == ["ldgeo", "-u", "okabe-ito"]


def test_build_tsqx_retries_uncached_png(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    build_script: ModuleType,
    mock_renderers: list[list[str]],
) -> None:
    source = tmp_path / "triangle.fig.tsqx"
    source.write_text("~triangle A B C\n", encoding="utf-8")
    args = [str(source), "--asy-cmd", "fake-asy", "--check-png"]
    png_path = source.with_suffix(".png")

    assert build_script.main(args) == 0
    assert not png_path.exists()
    assert [call[0] for call in mock_renderers] == ["fake-asy"]

    monkeypatch.setattr(
        build_script.shutil, "which", lambda cmd: cmd if cmd == "pdftoppm" else None
    )
    assert build_script.main(args) == 0
    assert not png_path.exists()
    assert build_script.main(args) == 0
    assert png_path.is_file()
    assert sum(call[0] == "pdftoppm" for call in mock_renderers) == 2

    capsys.readouterr()
    assert build_script.main(args) == 0
    assert "[CACHED]" in capsys.readouterr().out
    assert sum(call[0] == "pdftoppm" for call in mock_renderers) == 2


@pytest.mark.parametrize("theme", ALL_NON_NONE_THEMES)
def test_theme_config_and_standalone(
    tmp_path: Path,
    build_script: ModuleType,
    mock_renderers: list[list[str]],
    theme: str,
) -> None:
    source = tmp_path / "fig.tsqx"
    source.write_text("~triangle A B C\nA--B / claim\n", encoding="utf-8")
    (tmp_path / "project.yaml").write_text(f"tsqx_theme: {theme}\n", encoding="utf-8")

    assert build_script.discover_project_theme(source) == theme
    assert (
        build_script.main([str(source), "--standalone", "--asy-cmd", "fake-asy"]) == 0
    )

    standalone = source.with_suffix(".asy").read_text(encoding="utf-8")
    lines = standalone.splitlines()
    assert lines[0] == "import geometry;"
    assert lines[5] == 'settings.outformat="pdf";'
    assert lines[6] == f"// --- Begin inlined ldgeo.asy (theme: {theme}) ---"
    assert f't == "{theme}"' in standalone
    assert f'applytheme("{theme}");' in standalone
    assert "claim = key + dashed;" in standalone

    # --standalone must NOT pass -autoimport to asy
    assert len(mock_renderers) == 1
    assert "-autoimport" not in mock_renderers[0]


def test_default_semantic_theme_and_pins(
    tmp_path: Path, build_script: ModuleType
) -> None:
    (tmp_path / ".tsqxrc.json").write_text(
        '{"fileThemes":{"old.tsqx":"classic","legacy_okabe.tsqx":"okabe-ito-v1"}}',
        encoding="utf-8",
    )
    for name, pen, expected in [
        ("old", "given", "classic"),
        ("legacy_okabe", "circ2", "okabe-ito-v1"),
        ("new", "claim", "okabe-ito"),
        ("plain", "blue # / key", "none"),
    ]:
        source = tmp_path / f"{name}.tsqx"
        source.write_text(f"~triangle A B C\nA--B / {pen}\n", encoding="utf-8")
        assert (
            build_script.main(
                [str(source), "--theme", "auto", "--standalone", "--no-pdf"]
            )
            == 0
        )
        output = source.with_suffix(".asy").read_text(encoding="utf-8")
        if expected == "none":
            assert "applytheme(" not in output
        else:
            assert output.count(f'applytheme("{expected}");') == 1

        # Explicit --theme none bypasses theme injection
        assert (
            build_script.main(
                [str(source), "--theme", "none", "--standalone", "--no-pdf"]
            )
            == 0
        )
        assert "applytheme(" not in source.with_suffix(".asy").read_text(
            encoding="utf-8"
        )


def test_output_collision_detection(
    tmp_path: Path, build_script: ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    d1 = tmp_path / "d1"
    d2 = tmp_path / "d2"
    out = tmp_path / "shared"
    d1.mkdir()
    d2.mkdir()
    (d1 / "fig.tsqx").write_text("~triangle A B C\n", encoding="utf-8")
    (d2 / "fig.tsqx").write_text("~triangle A B C\n", encoding="utf-8")

    rc = build_script.main([str(d1), str(d2), "--output-dir", str(out), "--no-pdf"])
    assert rc == 1
    assert "冲突" in capsys.readouterr().err


def test_scale_presets_and_terse(tmp_path: Path, build_script: ModuleType) -> None:
    source = tmp_path / "scaled.tsqx"
    source.write_text("~triangle A B C\nA--B / given\n", encoding="utf-8")

    for preset, expected_size in [
        ("compact", "5.5cm"),
        ("standard", "7.5cm"),
        ("wide", "11.5cm"),
    ]:
        assert (
            build_script.main([str(source), "--scale", preset, "--terse", "--no-pdf"])
            == 0
        )
        text = source.with_suffix(".asy").read_text(encoding="utf-8")
        assert f"size({expected_size});" in text
        assert "/* ---+" not in text


def test_missing_ldgeo_fails_cleanly(
    tmp_path: Path, build_script: ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    source = tmp_path / "themed.tsqx"
    source.write_text("~triangle A B C\nA--B / given\n", encoding="utf-8")

    rc = build_script.main(
        [str(source), "--ldgeo", str(tmp_path / "missing.asy"), "--no-pdf"]
    )
    assert rc == 1
    assert "未找到 ldgeo.asy" in capsys.readouterr().err


def test_subprocess_tsqx_cmd_fallback(tmp_path: Path, build_script: ModuleType) -> None:
    source = tmp_path / "sub.tsqx"
    source.write_text("~triangle A B C\nD = foot A B C\nA--D / aux\n", encoding="utf-8")

    rc = build_script.main(
        [
            str(source),
            "--tsqx-cmd",
            f"{sys.executable} -m tsqx",
            "--standalone",
            "--no-pdf",
        ]
    )
    assert rc == 0
    asy = source.with_suffix(".asy").read_text(encoding="utf-8")
    assert "projection(B, C)*A" in asy
    assert 'applytheme("okabe-ito");' in asy


@pytest.mark.skipif(shutil.which("asy") is None, reason="asy not installed")
def test_live_asy_pdf_compile_smoke(tmp_path: Path, build_script: ModuleType) -> None:
    source = tmp_path / "live.tsqx"
    source.write_text("~triangle A B C\nA--B--C--cycle / given\n", encoding="utf-8")
    assert build_script.main([str(source), "--standalone"]) == 0
    assert source.with_suffix(".pdf").stat().st_size > 0
