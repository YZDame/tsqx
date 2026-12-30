#!/usr/bin/env python3
"""Batch-compile .tsqx files to .asy and .pdf with CSS-like ldgeo themes.

Examples:
  python3 book/scripts/build_tsqx.py book/examples/figures/ --theme okabe-ito
  python3 book/scripts/build_tsqx.py book/examples/figures/theme_demo.tsqx --theme print
  python3 book/scripts/build_tsqx.py fig.tsqx --theme colormath --standalone --check-png
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
BOOK_ROOT = SCRIPT_DIR.parent
REPO_ROOT = BOOK_ROOT.parent
if (REPO_ROOT / "book" / "scripts" / "tsqx_theme.py").is_file() and str(
    REPO_ROOT
) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

try:
    from book.scripts import tsqx_theme  # noqa: E402
except ImportError:  # pragma: no cover - standalone script fallback
    import tsqx_theme  # type: ignore[unresolved-import,no-redef]  # noqa: E402

DEFAULT_LDGEO = tsqx_theme.DEFAULT_LDGEO
VALID_THEMES = tsqx_theme.VALID_THEMES
automatic_theme = tsqx_theme.automatic_theme
discover_project_theme = tsqx_theme.discover_project_theme
resolve_theme = tsqx_theme.resolve_theme
resolve_tsqx_command = tsqx_theme.resolve_tsqx_command

SCALE_SIZES = {
    "compact": "5.5cm",
    "standard": "7.5cm",
    "wide": "11.5cm",
}

PDFINFO_PAGE_SIZE_RE = re.compile(r"Page size:\s*([0-9.]+)\s*x\s*([0-9.]+)\s*pts")
_EMITTER_LOCK = threading.Lock()


@dataclass
class BuildResult:
    source: Path
    asy_path: Path
    pdf_path: Path | None
    png_path: Path | None
    ok: bool
    theme: str
    message: str = ""
    warnings: tuple[str, ...] = ()
    cached: bool = False


def inline_ldgeo_into_asy(asy_source: str, ldgeo_path: Path, theme: str) -> str:
    """Embed ldgeo.asy definitions into a standalone .asy file."""
    return tsqx_theme.inject_theme_into_asy(asy_source, theme, ldgeo_path=ldgeo_path)


def inspect_pdf_geometry(pdf_path: Path) -> list[str]:
    """Check rendered PDF bounding box aspect ratio and dimensions via pdfinfo."""
    warnings: list[str] = []
    if shutil.which("pdfinfo") is None:
        return warnings
    proc = subprocess.run(
        ["pdfinfo", str(pdf_path)],
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        return warnings
    match = PDFINFO_PAGE_SIZE_RE.search(proc.stdout)
    if not match:
        return warnings
    width_pt = float(match.group(1))
    height_pt = float(match.group(2))
    if width_pt <= 0 or height_pt <= 0:
        warnings.append(f"异常 PDF 尺寸: {width_pt:.1f}x{height_pt:.1f} pt")
        return warnings
    ratio = max(width_pt, height_pt) / min(width_pt, height_pt)
    if ratio > 4.0:
        warnings.append(
            f"画面纵横比异常 ({ratio:.2f}:1, {width_pt:.0f}x{height_pt:.0f} pt)，"
            "请检查是否有交点跑飞或过长延长线。"
        )
    if min(width_pt, height_pt) < 25:
        warnings.append(
            f"图像短边过窄 ({min(width_pt, height_pt):.1f} pt)，可能发生退化共线。"
        )
    return warnings


def _load_inprocess_tsqx(tsqx_cmd: list[str], allow_inprocess: bool) -> Any | None:
    """Import upstream tsqx.emitter, preferring local REPO_ROOT if available."""
    if not allow_inprocess or tsqx_cmd not in (
        [sys.executable, "-m", "tsqx"],
        ["tsqx"],
    ):
        return None
    repo_pkg = REPO_ROOT / "tsqx" / "emitter.py"
    if repo_pkg.is_file() and str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    try:
        import tsqx.emitter as emitter_mod
    except ImportError:
        return None
    return emitter_mod


def _transpile_tsqx(
    source_path: Path,
    source_text: str,
    *,
    size: str | None,
    terse: bool,
    tsqx_cmd: list[str],
    allow_inprocess: bool = True,
) -> tuple[bool, str, str]:
    """Transpile TSQX to ASY via upstream tsqx.emitter in-process or CLI fallback."""
    del source_path
    mod = _load_inprocess_tsqx(tsqx_cmd, allow_inprocess)
    if mod is not None:
        effective_size = size or "8cm"
        normalized = source_text.replace("\r\n", "\n").replace("\r", "\n")
        buf = io.StringIO()
        try:
            with _EMITTER_LOCK, redirect_stdout(buf):
                mod.Emitter(
                    io.StringIO(normalized),
                    preamble=True,
                    size=effective_size,
                    terse=terse,
                ).emit()
            return True, buf.getvalue(), ""
        except SyntaxError as exc:
            return False, "", f"tsqx: {exc}"
        except Exception as exc:
            return False, "", str(exc)

    try:
        asy_text = tsqx_theme.transpile_with_upstream(
            source_text,
            preamble=True,
            size=size,
            terse=terse,
            tsqx_cmd=tsqx_cmd,
        )
    except tsqx_theme.UpstreamTranspileError as exc:
        return False, "", exc.stderr.strip()
    return True, asy_text, ""


def _default_cache_dir() -> Path:
    base = Path(os.environ.get("XDG_CACHE_HOME") or (Path.home() / ".cache"))
    return base / "tsqx-build"


def _compiler_fingerprint(tsqx_cmd: list[str], allow_inprocess: bool) -> str | None:
    """Return a SHA-256 digest of upstream tsqx/*.py, tsqx_theme.py, and build_tsqx.py."""
    h = hashlib.sha256()
    try:
        mod = _load_inprocess_tsqx(tsqx_cmd, allow_inprocess)
        if mod is not None:
            module_path = getattr(mod, "__file__", None)
            if module_path is None:
                return None
            emitter_file = Path(module_path)
            py_files = sorted(emitter_file.parent.glob("*.py"))
            if emitter_file not in py_files:
                py_files.append(emitter_file)
            for py_file in sorted(set(py_files), key=lambda p: p.name):
                data = py_file.read_bytes()
                h.update(py_file.name.encode("utf-8"))
                h.update(len(data).to_bytes(8, "little"))
                h.update(data)

        theme_file = getattr(tsqx_theme, "__file__", None)
        helper_paths = [Path(__file__)]
        if theme_file is not None:
            helper_paths.append(Path(theme_file))
        for helper_path in sorted(set(helper_paths), key=lambda p: p.name):
            data = helper_path.read_bytes()
            h.update(helper_path.name.encode("utf-8"))
            h.update(len(data).to_bytes(8, "little"))
            h.update(data)
    except OSError:
        return None
    return h.hexdigest()


def _compute_input_hash(
    source_bytes: bytes,
    *,
    theme: str,
    size: str | None,
    terse: bool,
    standalone: bool,
    no_pdf: bool,
    check_png: bool,
    ldgeo_bytes: bytes,
    tsqx_cmd: list[str],
    asy_cmd: list[str],
    compiler_id: str,
) -> str:
    h = hashlib.sha256()
    parts = [
        source_bytes,
        theme.encode("utf-8"),
        (size or "").encode("utf-8"),
        b"1" if terse else b"0",
        b"1" if standalone else b"0",
        b"1" if no_pdf else b"0",
        b"1" if check_png else b"0",
        ldgeo_bytes,
        "\0".join(tsqx_cmd).encode("utf-8"),
        "\0".join(asy_cmd if not no_pdf else []).encode("utf-8"),
        compiler_id.encode("utf-8"),
    ]
    for part in parts:
        h.update(len(part).to_bytes(8, "little"))
        h.update(part)
    return h.hexdigest()


def _output_sig(path: Path) -> list[int] | None:
    try:
        st = path.stat()
    except OSError:
        return None
    if st.st_size <= 0:
        return None
    return [st.st_size, st.st_mtime_ns]


def _load_cache_bucket(cache_file: Path) -> dict[str, Any]:
    if not cache_file.is_file():
        return {}
    try:
        data = json.loads(cache_file.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_cache_bucket(cache_file: Path, data: dict[str, Any]) -> None:
    try:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        tmp.replace(cache_file)
    except OSError:
        pass


def compile_one(
    source_path: Path,
    *,
    theme: str | None,
    size: str | None,
    ldgeo_path: Path,
    output_dir: Path | None,
    standalone: bool,
    no_pdf: bool,
    terse: bool,
    check_png: bool,
    png_dir: Path | None,
    tsqx_cmd: list[str],
    asy_cmd: list[str],
    allow_inprocess_tsqx: bool = True,
    cached_entry: dict[str, Any] | None = None,
) -> BuildResult:
    """Compile one TSQX file and return its BuildResult."""
    res, _ = _compile_one_impl(
        source_path,
        theme=theme,
        size=size,
        ldgeo_path=ldgeo_path,
        output_dir=output_dir,
        standalone=standalone,
        no_pdf=no_pdf,
        terse=terse,
        check_png=check_png,
        png_dir=png_dir,
        tsqx_cmd=tsqx_cmd,
        asy_cmd=asy_cmd,
        compiler_id=_compiler_fingerprint(tsqx_cmd, allow_inprocess_tsqx),
        allow_inprocess_tsqx=allow_inprocess_tsqx,
        cached_entry=cached_entry,
    )
    return res


def _compile_one_impl(
    source_path: Path,
    *,
    theme: str | None,
    size: str | None,
    ldgeo_path: Path,
    output_dir: Path | None,
    standalone: bool,
    no_pdf: bool,
    terse: bool,
    check_png: bool,
    png_dir: Path | None,
    tsqx_cmd: list[str],
    asy_cmd: list[str],
    compiler_id: str | None,
    allow_inprocess_tsqx: bool = True,
    cached_entry: dict[str, Any] | None = None,
    ldgeo_bytes_cache: bytes | None = None,
) -> tuple[BuildResult, dict[str, Any] | None]:
    source_path = source_path.resolve()
    source_bytes = source_path.read_bytes()
    source_text = source_bytes.decode("utf-8")
    try:
        effective_theme = resolve_theme(
            theme,
            source_text,
            source_path=source_path,
        )
    except ValueError:
        return (
            BuildResult(
                source=source_path,
                asy_path=source_path.with_suffix(".asy"),
                pdf_path=None,
                png_path=None,
                ok=False,
                theme=theme or "",
                message=f"未知主题: {theme}",
            ),
            None,
        )

    out_dir = output_dir.resolve() if output_dir else source_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    out_asy = out_dir / f"{source_path.stem}.asy"
    out_pdf = out_dir / f"{source_path.stem}.pdf"
    target_png_dir = png_dir.resolve() if png_dir else out_dir
    expected_png = target_png_dir / f"{source_path.stem}.png"
    out_png: Path | None = None
    warnings: list[str] = []

    use_theme = effective_theme != "none"
    if use_theme and not ldgeo_path.is_file():
        return (
            BuildResult(
                source=source_path,
                asy_path=out_asy,
                pdf_path=None,
                png_path=None,
                ok=False,
                theme=effective_theme,
                message=f"未找到 ldgeo.asy: {ldgeo_path}",
            ),
            None,
        )

    ldgeo_bytes = (
        ldgeo_bytes_cache
        if ldgeo_bytes_cache is not None
        else (ldgeo_path.read_bytes() if use_theme else b"")
    )
    input_hash = None
    if compiler_id is not None:
        input_hash = _compute_input_hash(
            source_bytes,
            theme=effective_theme,
            size=size,
            terse=terse,
            standalone=standalone,
            no_pdf=no_pdf,
            check_png=check_png,
            ldgeo_bytes=ldgeo_bytes,
            tsqx_cmd=tsqx_cmd,
            asy_cmd=asy_cmd,
            compiler_id=compiler_id,
        )

    if (
        input_hash is not None
        and cached_entry
        and cached_entry.get("input_hash") == input_hash
    ):
        sigs = cached_entry.get("outputs", {})
        expected_files: list[tuple[str, Path]] = [("asy", out_asy)]
        if not no_pdf:
            expected_files.append(("pdf", out_pdf))
            if check_png:
                expected_files.append(("png", expected_png))
        if all(
            sigs.get(kind) is not None and _output_sig(path) == sigs[kind]
            for kind, path in expected_files
        ):
            return (
                BuildResult(
                    source=source_path,
                    asy_path=out_asy,
                    pdf_path=None if no_pdf else out_pdf,
                    png_path=expected_png if check_png and not no_pdf else None,
                    ok=True,
                    theme=effective_theme,
                    warnings=tuple(cached_entry.get("warnings", ())),
                    cached=True,
                ),
                cached_entry,
            )

    with TemporaryDirectory(prefix=f".{source_path.stem}-tsqx-", dir=out_dir) as tmp:
        staging = Path(tmp)
        staged_asy = staging / f"{source_path.stem}.asy"
        staged_pdf = staging / f"{source_path.stem}.pdf"

        ok_tsqx, asy_text, err_tsqx = _transpile_tsqx(
            source_path,
            source_text,
            size=size,
            terse=terse,
            tsqx_cmd=tsqx_cmd,
            allow_inprocess=allow_inprocess_tsqx,
        )
        if not ok_tsqx:
            return (
                BuildResult(
                    source=source_path,
                    asy_path=out_asy,
                    pdf_path=None,
                    png_path=None,
                    ok=False,
                    theme=effective_theme,
                    message=f"tsqx 转换失败: {err_tsqx}",
                ),
                None,
            )

        if not asy_text.strip():
            return (
                BuildResult(
                    source=source_path,
                    asy_path=out_asy,
                    pdf_path=None,
                    png_path=None,
                    ok=False,
                    theme=effective_theme,
                    message="tsqx 输出为空。",
                ),
                None,
            )

        if use_theme and standalone:
            asy_text = inline_ldgeo_into_asy(asy_text, ldgeo_path, effective_theme)

        staged_asy.write_text(asy_text, encoding="utf-8")

        if not no_pdf:
            env = os.environ.copy()
            asy_args = [*asy_cmd]
            if use_theme and not standalone:
                existing_asy_dir = env.get("ASYMPTOTE_DIR", "")
                ldgeo_dir = str(ldgeo_path.parent)
                env["ASYMPTOTE_DIR"] = (
                    f"{ldgeo_dir}{os.pathsep}{existing_asy_dir}"
                    if existing_asy_dir
                    else ldgeo_dir
                )
                asy_args.extend(["-autoimport", ldgeo_path.stem, "-u", effective_theme])

            asy_args.extend(
                ["-f", "pdf", "-o", str(staged_pdf.with_suffix("")), str(staged_asy)]
            )
            asy_proc = subprocess.run(
                asy_args,
                cwd=source_path.parent,
                env=env,
                text=True,
                capture_output=True,
                check=False,
            )
            if asy_proc.returncode != 0:
                detail = (asy_proc.stderr or asy_proc.stdout).strip()
                return (
                    BuildResult(
                        source=source_path,
                        asy_path=out_asy,
                        pdf_path=None,
                        png_path=None,
                        ok=False,
                        theme=effective_theme,
                        message=f"asy 编译失败:\n{detail}",
                    ),
                    None,
                )
            if not staged_pdf.is_file() or staged_pdf.stat().st_size == 0:
                return (
                    BuildResult(
                        source=source_path,
                        asy_path=out_asy,
                        pdf_path=None,
                        png_path=None,
                        ok=False,
                        theme=effective_theme,
                        message="asy 返回成功但未产生非空 PDF。",
                    ),
                    None,
                )
            with staged_pdf.open("rb") as pf:
                if pf.read(5) != b"%PDF-":
                    return (
                        BuildResult(
                            source=source_path,
                            asy_path=out_asy,
                            pdf_path=None,
                            png_path=None,
                            ok=False,
                            theme=effective_theme,
                            message="生成文件缺少 %PDF- 文件头。",
                        ),
                        None,
                    )
            warnings.extend(inspect_pdf_geometry(staged_pdf))
            staged_pdf.replace(out_pdf)

        staged_asy.replace(out_asy)

    if check_png and not no_pdf:
        if shutil.which("pdftoppm") is None:
            warnings.append("未找到 pdftoppm，跳过 PNG 渲染检查。")
        else:
            target_png_dir.mkdir(parents=True, exist_ok=True)
            png_base = target_png_dir / source_path.stem
            png_proc = subprocess.run(
                [
                    "pdftoppm",
                    "-png",
                    "-r",
                    "180",
                    "-singlefile",
                    str(out_pdf),
                    str(png_base),
                ],
                text=True,
                capture_output=True,
                check=False,
            )
            if png_proc.returncode != 0:
                warnings.append(f"pdftoppm 渲染失败: {png_proc.stderr.strip()}")
            else:
                out_png = expected_png

    outputs: dict[str, Any] = {}
    if sig := _output_sig(out_asy):
        outputs["asy"] = sig
    if not no_pdf and (sig := _output_sig(out_pdf)):
        outputs["pdf"] = sig
    if out_png is not None and (sig := _output_sig(out_png)):
        outputs["png"] = sig

    new_cache_entry = {
        "input_hash": input_hash,
        "outputs": outputs,
        "warnings": warnings,
    }
    return (
        BuildResult(
            source=source_path,
            asy_path=out_asy,
            pdf_path=None if no_pdf else out_pdf,
            png_path=out_png,
            ok=True,
            theme=effective_theme,
            warnings=tuple(warnings),
            cached=False,
        ),
        new_cache_entry if input_hash is not None else None,
    )


def collect_tsqx_inputs(paths: list[str]) -> list[Path]:
    found: list[Path] = []
    for raw in paths:
        p = Path(raw).expanduser().resolve()
        if p.is_file():
            found.append(p)
        elif p.is_dir():
            found.extend(sorted(p.rglob("*.tsqx")))
        else:
            raise FileNotFoundError(f"输入路径不存在: {raw}")
    return list(dict.fromkeys(found))


def detect_output_collisions(
    files: list[Path],
    *,
    output_dir: Path | None,
    no_pdf: bool,
    check_png: bool,
    png_dir: Path | None,
) -> list[str]:
    """Return human-readable errors if distinct sources map to the same output."""
    seen: dict[Path, Path] = {}
    collisions: list[str] = []
    resolved_out = output_dir.resolve() if output_dir else None
    resolved_png = png_dir.resolve() if png_dir else None

    for src in files:
        src_resolved = src.resolve()
        target_dir = resolved_out if resolved_out else src_resolved.parent
        candidates = [target_dir / f"{src_resolved.stem}.asy"]
        if not no_pdf:
            candidates.append(target_dir / f"{src_resolved.stem}.pdf")
        if check_png and not no_pdf:
            png_target_dir = resolved_png if resolved_png else target_dir
            candidates.append(png_target_dir / f"{src_resolved.stem}.png")
        for target in candidates:
            prev = seen.get(target)
            if prev is None:
                seen[target] = src_resolved
            elif prev != src_resolved:
                collisions.append(f"{target}: {prev} 与 {src_resolved}")
    return collisions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="使用上游 TSQX v2.0.0 与统一 ldgeo 样式主题编译一个或多个 TSQX 文件。"
    )
    parser.add_argument("inputs", nargs="+", help=".tsqx 文件或包含 .tsqx 的目录")
    parser.add_argument(
        "--theme",
        choices=("auto", *VALID_THEMES),
        default=None,
        help=(
            "主配色 okabe-ito / latte / tol-muted / matlab / colormath；"
            "省略或 auto 时自动读取 .tsqxrc.json / project.yaml，"
            "否则语义图使用 okabe-ito，普通图使用 none"
        ),
    )
    parser.add_argument(
        "--scale",
        choices=tuple(SCALE_SIZES.keys()),
        default=None,
        help="预设物理画幅（compact=5.5cm, standard=7.5cm, wide=11.5cm）",
    )
    parser.add_argument(
        "--size", default=None, help="直接传给 tsqx -s 的尺寸（如 8cm）"
    )
    parser.add_argument(
        "--ldgeo",
        default=str(DEFAULT_LDGEO),
        help="ldgeo.asy 路径（默认 book/templates/tsqx/ldgeo.asy）",
    )
    parser.add_argument(
        "--output-dir", default=None, help="输出目录（默认与源码同目录）"
    )
    parser.add_argument(
        "--standalone",
        action="store_true",
        help="将 ldgeo.asy 与所选主题内联到 .asy 文件，便于独立分享与无外部依赖编译",
    )
    parser.add_argument(
        "--no-pdf", action="store_true", help="仅生成 .asy，不调用 asy 渲染 PDF"
    )
    parser.add_argument(
        "--terse", action="store_true", help="传 -t 给 tsqx，隐藏尾部注释"
    )
    parser.add_argument(
        "--check-png",
        action="store_true",
        help="调用 pdftoppm 输出 180 DPI PNG 以便人工/AI 视觉检查",
    )
    parser.add_argument("--png-dir", default=None, help="--check-png 的输出目录")
    parser.add_argument("--tsqx-cmd", default=None, help="自定义 tsqx 命令")
    parser.add_argument("--asy-cmd", default="asy", help="自定义 asy 命令")
    parser.add_argument(
        "-j",
        "--jobs",
        type=int,
        default=None,
        help="并发编译工作线程数（默认 CPU 核心数）",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="禁用内容哈希增量缓存，强制重新编译全部输入",
    )
    args = parser.parse_args(argv)

    try:
        files = collect_tsqx_inputs(args.inputs)
    except FileNotFoundError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    if not files:
        print("[WARN] 未发现任何 .tsqx 文件。", file=sys.stderr)
        return 0

    size = args.size or (SCALE_SIZES[args.scale] if args.scale else None)
    try:
        tsqx_cmd = resolve_tsqx_command(args.tsqx_cmd)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    allow_inprocess = args.tsqx_cmd is None
    asy_cmd = shlex.split(args.asy_cmd)
    ldgeo_path = Path(args.ldgeo).expanduser().resolve()
    out_dir = Path(args.output_dir) if args.output_dir else None
    png_dir = Path(args.png_dir) if args.png_dir else None

    collisions = detect_output_collisions(
        files,
        output_dir=out_dir,
        no_pdf=args.no_pdf,
        check_png=args.check_png,
        png_dir=png_dir,
    )
    if collisions:
        print("[ERROR] 检测到共享输出路径冲突，已中止构建：", file=sys.stderr)
        for item in collisions:
            print(f"  - {item}", file=sys.stderr)
        return 1

    use_cache = not args.no_cache
    cache_bucket_key = hashlib.sha256(
        str(out_dir.resolve() if out_dir else "beside-source").encode("utf-8")
    ).hexdigest()[:16]
    cache_file = _default_cache_dir() / f"{cache_bucket_key}.json"
    cache_data: dict[str, Any] = _load_cache_bucket(cache_file) if use_cache else {}
    ldgeo_bytes_cache = ldgeo_path.read_bytes() if ldgeo_path.is_file() else None
    compiler_id = (
        _compiler_fingerprint(tsqx_cmd, allow_inprocess) if use_cache else None
    )

    jobs = max(1, args.jobs or min(os.cpu_count() or 1, len(files)))

    def run_one(src: Path) -> tuple[BuildResult, dict[str, Any] | None]:
        cached_entry = cache_data.get(str(src.resolve())) if use_cache else None
        return _compile_one_impl(
            src,
            theme=args.theme,
            size=size,
            ldgeo_path=ldgeo_path,
            output_dir=out_dir,
            standalone=args.standalone,
            no_pdf=args.no_pdf,
            terse=args.terse,
            check_png=args.check_png,
            png_dir=png_dir,
            tsqx_cmd=tsqx_cmd,
            asy_cmd=asy_cmd,
            compiler_id=compiler_id,
            allow_inprocess_tsqx=allow_inprocess,
            cached_entry=cached_entry,
            ldgeo_bytes_cache=ldgeo_bytes_cache,
        )

    if jobs == 1 or len(files) == 1:
        outcomes = [run_one(f) for f in files]
    else:
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            outcomes = list(pool.map(run_one, files))

    failed = 0
    cached_hits = 0
    cache_dirty = False
    for f, (res, new_entry) in zip(files, outcomes):
        if res.ok:
            if res.cached:
                cached_hits += 1
            elif use_cache and new_entry is not None:
                cache_data[str(f.resolve())] = new_entry
                cache_dirty = True
            target = res.pdf_path or res.asy_path
            tag = "CACHED" if res.cached else "OK"
            print(f"[{tag}] ({res.theme}) {f.name} -> {target}")
            for w in res.warnings:
                print(f"  [WARN] {w}", file=sys.stderr)
        else:
            failed += 1
            print(f"[FAIL] ({res.theme}) {f}: {res.message}", file=sys.stderr)

    if use_cache and cache_dirty:
        _save_cache_bucket(cache_file, cache_data)

    print(
        f"完成：{len(files) - failed}/{len(files)} 成功"
        + (f"（缓存命中 {cached_hits}）" if cached_hits else "")
        + "。"
    )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
