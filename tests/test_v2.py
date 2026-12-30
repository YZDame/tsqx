import pytest

from tsqx import transpile


def test_native_geometry():
    source = "H = foot A B C\nX = IP A--B C--D\n"
    assert "foot(A, B, C)" in transpile(source)
    result = transpile(source, v2=True, preamble=True)
    assert "projection(B, C)*A" in result
    assert "plain.intersectionpoints(A--B, C--D)[0]" in result
    assert "pair foot(" not in result


def test_minus_and_errors():
    result = transpile("X = f A -B\nY = f A - B", v2=True)
    assert "f(A, -B)" in result and "f(A-B)" in result
    with pytest.raises(SyntaxError, match="line 2"):
        transpile("\nH = foot A B", v2=True)


def test_cli_v2_theme_and_legacy_default(tmp_path):
    import subprocess
    import sys

    path = tmp_path / "figure.tsqx"
    path.write_text("H = foot A B C\nA--H / blue\n", encoding="utf-8")
    cmd = [sys.executable, "-m", "tsqx", "-pt", str(path)]
    old = subprocess.check_output(cmd, text=True)
    new = subprocess.check_output([*cmd, "--v2", "--theme", "okabe-ito"], text=True)
    assert "pair H = foot(A, B, C);" in old
    assert "pair H = projection(B, C)*A;" in new
    assert new.count("Begin inlined ldgeo.asy") == 1
    assert "draw(A--H, blue);" in new


def test_arithmetic_groups_expanded_arguments():
    result = transpile(
        "P = mult(reflpoint(A,B),2)\nQ = minus B (reflpoint A B)\nR = divide A (x+y)",
        v2=True,
    )
    assert "pair P = ((-A+2*B)*2);" in result
    assert "pair Q = (B-(-A+2*B));" in result
    assert "pair R = (A/(x+y));" in result
