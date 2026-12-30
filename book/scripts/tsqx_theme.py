#!/usr/bin/env python3
"""Standalone theme resolver and .asy post-processor for upstream TSQX v2.0.0.

Invokes upstream `tsqx` (or accepts raw `.asy` via `--from-asy`) and injects
`book/templates/tsqx/ldgeo.asy` with the resolved theme immediately after the
leading upstream v2 preamble block.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

BOOK_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = BOOK_ROOT.parent
DEFAULT_LDGEO = BOOK_ROOT / "templates" / "tsqx" / "ldgeo.asy"

DEFAULT_SEMANTIC_THEME = "okabe-ito"
PRIMARY_THEMES: tuple[str, ...] = (
    "okabe-ito",
    "latte",
    "tol-muted",
    "matlab",
    "colormath",
)
COMPAT_THEMES: tuple[str, ...] = (
    "okabe-ito-v1",
    "classic",
    "print",
    "flexoki",
    "slides",
    "evan",
)
VALID_THEMES: tuple[str, ...] = ("none", *PRIMARY_THEMES, *COMPAT_THEMES)

SEMANTIC_PEN_TOKENS: tuple[str, ...] = (
    "given",
    "aux",
    "aux2",
    "key",
    "accent",
    "circ",
    "circ2",
    "mark",
    "fill1",
    "fill2",
    "fillkey",
    "maintri",
    "incirc",
    "related",
    "claim",
)
LDGEO_HELPERS: tuple[str, ...] = (
    "otherPt",
    "other",
    "perpPt",
    "paraPt",
    "bisectorPt",
    "extBisectorPt",
    "tangentPt",
    "tangentPtR",
    "rightanglemark",
    "anglemark",
    "pathtick",
    "radicalAxis",
    "check_perp",
    "check_parallel",
    "check_collinear",
    "check_cyclic",
    "check_on_circle",
    "check_equal_dist",
)

_PEN_PATTERN = "|".join(SEMANTIC_PEN_TOKENS)
_HELPER_PATTERN = "|".join(LDGEO_HELPERS)

LDGEO_FEATURE = re.compile(rf"/[^#\n]*\b(?:{_PEN_PATTERN})\b|\b(?:{_HELPER_PATTERN})\b")
ASY_LDGEO_FEATURE = re.compile(rf"(?<![.\w])(?:{_PEN_PATTERN}|{_HELPER_PATTERN})\b")
PROJECT_YAML_THEME_RE = re.compile(
    r"""^\s*tsqx_theme\s*:\s*(?:"([A-Za-z0-9_-]+)"|'([A-Za-z0-9_-]+)'|([A-Za-z0-9_-]+))\s*(?:#.*)?$"""
)
_TSQX_STRIP_RE = re.compile(r'"(?:\\.|[^"\\\n])*"|/\*[\s\S]*?\*/|#.*|//.*')
_ASY_STRIP_RE = re.compile(
    r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|/\*[\s\S]*?\*/|//[^\n]*'
)
_PREAMBLE_LINE_RE = re.compile(
    r"^[ \t]*(?:"
    r"import\s+[^;]+;"
    r"|access\s+[^;]+;"
    r"|size\([^;]*\);"
    r"|usepackage\([^;]*\);"
    r"|settings\.[A-Za-z_][A-Za-z0-9_]*\s*=[^;]+;"
    r")[ \t]*(?://.*)?$"
)
_BEGIN_MARKER_RE = re.compile(
    r"^// --- Begin inlined ldgeo\.asy \(theme: [^)\r\n]+\) ---[ \t]*$"
)
_END_MARKER_RE = re.compile(r"^// --- End inlined ldgeo\.asy ---[ \t]*$")
_END_MARKER_LINE = "// --- End inlined ldgeo.asy ---"
_INIT_THEME_CALL = "applytheme(_ldgeo_init_theme());"


class UpstreamTranspileError(RuntimeError):
    """Raised when invoking upstream `tsqx` fails."""

    def __init__(self, stderr: str, returncode: int = 1) -> None:
        super().__init__(stderr.strip() or f"tsqx exited with code {returncode}")
        self.stderr = stderr
        self.returncode = returncode


def _scan_block_comment_state(line: str, in_block_comment: bool) -> bool:
    """Update Asymptote /* ... */ block-comment state across a single line."""
    i = 0
    n = len(line)
    while i < n:
        if in_block_comment:
            end_pos = line.find("*/", i)
            if end_pos == -1:
                return True
            in_block_comment = False
            i = end_pos + 2
            continue
        ch = line[i]
        if ch in ('"', "'"):
            quote = ch
            i += 1
            while i < n:
                if line[i] == "\\":
                    i += 2
                elif line[i] == quote:
                    i += 1
                    break
                else:
                    i += 1
            continue
        if ch == "/" and i + 1 < n:
            nxt = line[i + 1]
            if nxt == "/":
                return False
            if nxt == "*":
                in_block_comment = True
                i += 2
                continue
        i += 1
    return in_block_comment


def _find_inlined_ldgeo_span(lines: list[str]) -> tuple[int, int] | None:
    """Find the first inlined ldgeo.asy marker span outside /* ... */ comments."""
    in_block_comment = False
    start_idx: int | None = None
    for idx, raw_line in enumerate(lines):
        stripped = raw_line.rstrip("\r\n")
        if not in_block_comment:
            if start_idx is None and _BEGIN_MARKER_RE.match(stripped):
                start_idx = idx
                continue
            if start_idx is not None and _END_MARKER_RE.match(stripped):
                return (start_idx, idx + 1)
        in_block_comment = _scan_block_comment_state(stripped, in_block_comment)
    if start_idx is not None:
        raise ValueError("Unclosed '// --- Begin inlined ldgeo.asy ...' marker block")
    return None


def _strip_inlined_ldgeo_blocks(asy_source: str) -> tuple[str, bool]:
    """Remove any existing inlined ldgeo.asy marker blocks from asy_source."""
    lines = asy_source.splitlines(keepends=True)
    had_markers = False
    while True:
        span = _find_inlined_ldgeo_span(lines)
        if span is None:
            break
        start_idx, end_idx = span
        del lines[start_idx:end_idx]
        had_markers = True
    return "".join(lines), had_markers


def _find_preamble_end_index(lines: list[str]) -> int:
    """Return the insertion line index immediately after the leading preamble."""
    last_preamble_idx = -1
    for idx, raw_line in enumerate(lines):
        line = raw_line.rstrip("\r\n")
        if not line.strip():
            continue
        if _PREAMBLE_LINE_RE.match(line):
            last_preamble_idx = idx
            continue
        break
    return last_preamble_idx + 1


def automatic_theme(source: str) -> str:
    """Return DEFAULT_SEMANTIC_THEME if TSQX source uses ldgeo features, else 'none'."""
    code = _TSQX_STRIP_RE.sub("", source)
    return DEFAULT_SEMANTIC_THEME if LDGEO_FEATURE.search(code) else "none"


def automatic_theme_from_asy(asy_source: str) -> str:
    """Return DEFAULT_SEMANTIC_THEME if raw .asy uses ldgeo tokens/helpers, else 'none'."""
    try:
        cleaned, _ = _strip_inlined_ldgeo_blocks(asy_source)
    except ValueError:
        cleaned = asy_source
    code = _ASY_STRIP_RE.sub(" ", cleaned)
    return DEFAULT_SEMANTIC_THEME if ASY_LDGEO_FEATURE.search(code) else "none"


def discover_project_theme(source_path: Path) -> str | None:
    """Walk upward from source_path for .tsqxrc.json or project.yaml theme config."""
    resolved_source = source_path.expanduser().resolve()
    current = resolved_source if resolved_source.is_dir() else resolved_source.parent
    while True:
        rc_path = current / ".tsqxrc.json"
        if rc_path.is_file():
            try:
                data = json.loads(rc_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    pins = data.get("fileThemes")
                    if isinstance(pins, dict) and not resolved_source.is_dir():
                        relative = resolved_source.relative_to(current).as_posix()
                        pinned = pins.get(relative)
                        if isinstance(pinned, str) and pinned in VALID_THEMES:
                            return pinned
                    theme = data.get("theme")
                    if isinstance(theme, str) and theme in VALID_THEMES:
                        return theme
            except (OSError, ValueError):
                pass

        card_path = current / "project.yaml"
        if card_path.is_file():
            try:
                for line in card_path.read_text(encoding="utf-8").splitlines():
                    match = PROJECT_YAML_THEME_RE.match(line)
                    if match:
                        theme = next((g for g in match.groups() if g is not None), "")
                        if theme in VALID_THEMES:
                            return theme
            except OSError:
                pass

        if current.parent == current:
            break
        current = current.parent
    return None


def resolve_theme(
    explicit: str | None,
    source: str,
    source_path: Path | None = None,
    *,
    from_asy: bool = False,
) -> str:
    """Resolve effective theme from explicit arg, project config, or source analysis."""
    if explicit is not None and explicit != "auto":
        if explicit not in VALID_THEMES:
            valid = ", ".join(VALID_THEMES)
            raise ValueError(f"Unknown theme '{explicit}'. Valid themes: {valid}")
        return explicit

    if source_path is not None:
        project_theme = discover_project_theme(source_path)
        if project_theme is not None:
            return project_theme

    if from_asy:
        if (
            source_path is not None
            and source_path.is_file()
            and source_path.suffix.lower() != ".asy"
        ):
            try:
                tsqx_text = source_path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                pass
            else:
                return automatic_theme(tsqx_text)
        return automatic_theme_from_asy(source)

    return automatic_theme(source)


def inject_theme_into_asy(
    asy_source: str,
    theme: str,
    ldgeo_path: Path = DEFAULT_LDGEO,
) -> str:
    """Inject (or replace/strip) inlined ldgeo.asy immediately after leading preamble."""
    if theme not in VALID_THEMES:
        valid = ", ".join(VALID_THEMES)
        raise ValueError(f"Unknown theme '{theme}'. Valid themes: {valid}")

    cleaned, had_markers = _strip_inlined_ldgeo_blocks(asy_source)
    if theme == "none":
        return cleaned if had_markers else asy_source

    if not ldgeo_path.is_file():
        raise FileNotFoundError(f"ldgeo.asy not found: {ldgeo_path}")

    ldgeo_code = (
        ldgeo_path.read_text(encoding="utf-8")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .strip()
    )
    ldgeo_code = ldgeo_code.replace(_INIT_THEME_CALL, f'applytheme("{theme}");')

    if "\r" in cleaned:
        cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")

    begin_marker = f"// --- Begin inlined ldgeo.asy (theme: {theme}) ---"
    block = f"{begin_marker}\n{ldgeo_code}\n{_END_MARKER_LINE}\n"

    lines = cleaned.splitlines(keepends=True)
    insert_idx = _find_preamble_end_index(lines)
    prefix = "".join(lines[:insert_idx])
    suffix = "".join(lines[insert_idx:])
    if prefix and not prefix.endswith("\n"):
        prefix += "\n"
    return prefix + block + suffix


def resolve_tsqx_command(explicit: str | None = None) -> list[str]:
    """Resolve upstream `tsqx` command."""
    if explicit is not None:
        parts = shlex.split(explicit)
        if not parts:
            raise ValueError("Empty --tsqx-cmd value")
        return parts
    if shutil.which("tsqx"):
        return ["tsqx"]
    return [sys.executable, "-m", "tsqx"]


def _is_module_tsqx_cmd(cmd: list[str]) -> bool:
    return any(
        cmd[idx] == "-m" and idx + 1 < len(cmd) and cmd[idx + 1] == "tsqx"
        for idx in range(len(cmd))
    )


def transpile_with_upstream(
    source: str,
    *,
    preamble: bool = False,
    size: str | None = None,
    soft_label: bool = False,
    terse: bool = False,
    tsqx_cmd: list[str] | None = None,
) -> str:
    """Invoke upstream TSQX v2.0.0 CLI on source via stdin and return .asy stdout."""
    used_default_cmd = tsqx_cmd is None
    cmd = list(tsqx_cmd) if tsqx_cmd is not None else resolve_tsqx_command()
    if preamble:
        cmd.append("-p")
    if size is not None:
        cmd.extend(["-s", size])
    if soft_label:
        cmd.append("-b")
    if terse:
        cmd.append("-t")

    env = os.environ.copy()
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    if _is_module_tsqx_cmd(cmd) and (REPO_ROOT / "tsqx" / "__main__.py").is_file():
        repo_str = str(REPO_ROOT)
        existing = env.get("PYTHONPATH", "")
        entries = [p for p in existing.split(os.pathsep) if p] if existing else []
        if used_default_cmd:
            if not entries or entries[0] != repo_str:
                env["PYTHONPATH"] = os.pathsep.join([repo_str, *entries])
        elif repo_str not in entries:
            env["PYTHONPATH"] = os.pathsep.join([*entries, repo_str])

    try:
        proc = subprocess.run(
            cmd,
            input=source,
            text=True,
            encoding="utf-8",
            capture_output=True,
            env=env,
            check=False,
        )
    except OSError as exc:
        raise UpstreamTranspileError(
            f"tsqx_theme: failed to execute {cmd!r}: {exc}\n",
            returncode=1,
        ) from exc

    if proc.returncode != 0:
        raise UpstreamTranspileError(proc.stderr, returncode=proc.returncode)
    return proc.stdout


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Run upstream TSQX v2.0.0 and inject book/templates/tsqx/ldgeo.asy "
            "semantic themes, or post-process raw .asy via --from-asy."
        ),
        allow_abbrev=False,
    )
    parser.add_argument(
        "-p",
        "--pre",
        dest="preamble",
        action="store_true",
        help="Include upstream TSQX v2.0.0 preamble (auto-enabled for themed output)",
    )
    parser.add_argument(
        "-s",
        "--size",
        default=None,
        help="Diagram size passed to upstream tsqx -s (e.g. 7.5cm)",
    )
    parser.add_argument(
        "-b",
        "--soft-label",
        dest="soft_label",
        action="store_true",
        help="Forward -b/--soft-label to upstream tsqx",
    )
    parser.add_argument(
        "-t",
        "--terse",
        dest="terse",
        action="store_true",
        help="Forward -t/--terse to upstream tsqx",
    )
    parser.add_argument(
        "--theme",
        choices=("auto", *VALID_THEMES),
        default="auto",
        help=(
            "Theme preset: auto (default), none, primary "
            "(okabe-ito/latte/tol-muted/matlab/colormath), or compat "
            "(okabe-ito-v1/classic/print/flexoki/slides/evan)"
        ),
    )
    parser.add_argument(
        "--source",
        default=None,
        metavar="PATH",
        help="Original .tsqx path used for .tsqxrc.json / project.yaml discovery",
    )
    parser.add_argument(
        "--ldgeo",
        default=None,
        metavar="PATH",
        help="Path to ldgeo.asy (default: book/templates/tsqx/ldgeo.asy)",
    )
    parser.add_argument(
        "--tsqx-cmd",
        default=None,
        metavar="CMD",
        help="Override upstream tsqx command (e.g. 'python3 -m tsqx')",
    )
    parser.add_argument(
        "--from-asy",
        action="store_true",
        help="Post-process raw .asy input directly without invoking upstream tsqx",
    )
    parser.add_argument(
        "--list-themes",
        action="store_true",
        help="List all selectable theme names and exit",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output machine-readable JSON (only valid with --list-themes)",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="OUTPUT.asy",
        help="Write resulting .asy to file instead of stdout",
    )
    parser.add_argument(
        "input",
        nargs="?",
        default=None,
        metavar="INPUT",
        help="Input .tsqx (or .asy with --from-asy); reads stdin if omitted or '-'",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.json and not args.list_themes:
        parser.error("--json requires --list-themes")

    if args.list_themes:
        if args.json:
            payload = {
                "default": DEFAULT_SEMANTIC_THEME,
                "primary": list(PRIMARY_THEMES),
                "compat": list(COMPAT_THEMES),
                "special": ["auto", "none"],
                "valid": list(VALID_THEMES),
            }
            sys.stdout.write(json.dumps(payload, indent=2) + "\n")
        else:
            sys.stdout.write(
                "\n".join((*PRIMARY_THEMES, *COMPAT_THEMES, "none")) + "\n"
            )
        return 0

    if args.from_asy and any(
        (
            args.preamble,
            args.size is not None,
            args.soft_label,
            args.terse,
            args.tsqx_cmd is not None,
        )
    ):
        parser.error("-p/-s/-b/-t/--tsqx-cmd cannot be used with --from-asy")

    tsqx_cmd: list[str] | None = None
    if args.tsqx_cmd is not None:
        try:
            tsqx_cmd = resolve_tsqx_command(args.tsqx_cmd)
        except ValueError as exc:
            sys.stderr.write(f"tsqx_theme: {exc}\n")
            return 2

    if args.ldgeo is not None:
        ldgeo_path = Path(args.ldgeo).expanduser().resolve()
        if not ldgeo_path.is_file():
            sys.stderr.write(f"tsqx_theme: ldgeo.asy not found: {ldgeo_path}\n")
            return 2
    else:
        ldgeo_path = DEFAULT_LDGEO

    input_path = None if (args.input is None or args.input == "-") else Path(args.input)
    if input_path is not None:
        try:
            raw_input = input_path.read_text(encoding="utf-8")
        except OSError as exc:
            sys.stderr.write(f"tsqx_theme: failed to read {input_path}: {exc}\n")
            return 1
    else:
        raw_input = sys.stdin.read()

    if args.from_asy:
        source_path = Path(args.source) if args.source else None
    else:
        source_path = Path(args.source) if args.source else input_path

    try:
        effective_theme = resolve_theme(
            args.theme,
            raw_input,
            source_path=source_path,
            from_asy=args.from_asy,
        )
    except ValueError as exc:
        sys.stderr.write(f"tsqx_theme: {exc}\n")
        return 2

    if effective_theme != "none" and not ldgeo_path.is_file():
        sys.stderr.write(f"tsqx_theme: ldgeo.asy not found: {ldgeo_path}\n")
        return 2

    if args.from_asy:
        raw_asy = raw_input
    else:
        need_preamble = args.preamble or effective_theme != "none"
        try:
            raw_asy = transpile_with_upstream(
                raw_input,
                preamble=need_preamble,
                size=args.size,
                soft_label=args.soft_label,
                terse=args.terse,
                tsqx_cmd=tsqx_cmd,
            )
        except UpstreamTranspileError as exc:
            if exc.stderr:
                sys.stderr.write(exc.stderr)
            else:
                sys.stderr.write(f"tsqx_theme: {exc}\n")
            return exc.returncode or 1

    try:
        result = inject_theme_into_asy(raw_asy, effective_theme, ldgeo_path=ldgeo_path)
    except FileNotFoundError as exc:
        sys.stderr.write(f"tsqx_theme: {exc}\n")
        return 2
    except (ValueError, OSError) as exc:
        sys.stderr.write(f"tsqx_theme: {exc}\n")
        return 1

    if args.output:
        try:
            Path(args.output).write_text(result, encoding="utf-8")
        except OSError as exc:
            sys.stderr.write(f"tsqx_theme: failed to write {args.output}: {exc}\n")
            return 1
    else:
        sys.stdout.write(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
