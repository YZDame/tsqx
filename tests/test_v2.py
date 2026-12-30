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
