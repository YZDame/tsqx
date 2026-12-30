"""Theme resolution shared by the command line and batch builder."""

import json
import re
from pathlib import Path

VALID_THEMES = (
    "none",
    "latte",
    "tol-muted",
    "okabe-ito",
    "okabe-ito-v1",
    "matlab",
    "colormath",
    "classic",
    "print",
    "flexoki",
    "slides",
    "evan",
)
PROJECT_YAML_THEME_RE = re.compile(
    r"""^\s*tsqx_theme\s*:\s*(?:"([A-Za-z0-9_-]+)"|'([A-Za-z0-9_-]+)'|([A-Za-z0-9_-]+))\s*(?:#.*)?$"""
)
DEFAULT_SEMANTIC_THEME = "okabe-ito"
LDGEO_FEATURE = re.compile(
    r"/[^#\n]*\b(?:given|aux|aux2|key|accent|circ|circ2|mark|fill1|fill2|fillkey|maintri|incirc|related|claim)\b"
    r"|\b(?:otherPt|other|perpPt|paraPt|bisectorPt|extBisectorPt|tangentPt|tangentPtR|rightanglemark|anglemark|pathtick|radicalAxis|check_perp|check_parallel|check_collinear|check_cyclic|check_on_circle|check_equal_dist)\b"
)


def automatic_theme(source: str) -> str:
    code = re.sub(r'"(?:\\.|[^"\\\n])*"|#.*|//.*', "", source)
    return DEFAULT_SEMANTIC_THEME if LDGEO_FEATURE.search(code) else "none"


def discover_project_theme(source_path: Path) -> str | None:
    """Walk upward from source_path for .tsqxrc.json or project.yaml theme config."""
    current = source_path.parent if source_path.is_file() else source_path
    current = current.resolve()
    while True:
        rc_path = current / ".tsqxrc.json"
        if rc_path.is_file():
            try:
                data = json.loads(rc_path.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    data = {}
                pins = data.get("fileThemes")
                if isinstance(pins, dict):
                    relative = source_path.resolve().relative_to(current).as_posix()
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
