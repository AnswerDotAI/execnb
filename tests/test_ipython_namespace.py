"""Adapted from the %who tests in IPython/tests/test_magic.py."""
# Copyright (c) IPython Development Team. BSD-3-Clause.
from collections import namedtuple
import pytest
from execnb.minipy.magics import UsageError


def test_who(ip, capsys):
    ip.run_cell("alpha = 123\nbeta = 'beta'\n_private = 0").raise_error()
    assert ip.run_cell("%who_ls int", store_history=True).result == ["alpha"]
    assert ip.run_line_magic("who_ls", "") == ["alpha", "beta"]
    ip.run_line_magic("who", "str")
    assert capsys.readouterr().out.splitlines()[-1].strip() == "beta"
    with pytest.raises(UsageError, match='forced soft reset'): ip.run_line_magic('reset', '-f')
    assert ip.run_cell('%reset -sf\n_private, get_ipython().run_line_magic("who_ls", "")').result == (0, [])


def test_whos(ip, capsys):
    class A:
        def __repr__(self): raise ValueError("bad repr")
    ip.user_ns["a"] = A()
    ip.run_line_magic("whos", "")
    assert "str() failed" in capsys.readouterr().out


@pytest.mark.parametrize("value,expected", [
    ("The quick brown fox jumps over the lazy dog", "The quick brown fox jumps over the lazy dog"),
    (" ".join(["The quick brown fox jumps over the lazy dog"] * 2), "The quick brown fox jumps<...>x jumps over the lazy dog"),
    ("\nThis is \n\na long\n\nstring\n", r"\nThis is \n\na long\n\nstring\n")])
def test_whos_longstr(ip, capsys, value, expected):
    ip.user_ns["s"] = value
    ip.run_line_magic("whos", "")
    assert capsys.readouterr().out.splitlines()[-1].split(None, 2)[2] == expected


def test_whos_len_namedtuple(ip, capsys):
    ip.user_ns["x"] = namedtuple("MyNamedTuple", "col1 col2")("a", "b")
    ip.user_ns["items"] = [1, 2]
    ip.run_line_magic("whos", "")
    output = capsys.readouterr().out
    assert "n=2" in output and "MyNamedTuple(col1='a', col2='b')" in output


def test_whos_len_pandas(ip, capsys):
    pd = pytest.importorskip("pandas")
    df = pd.DataFrame({"a": range(10), "b": range(10, 20)})
    ip.user_ns.update(df=df, s=df["a"])
    ip.run_line_magic("whos", "")
    assert capsys.readouterr().out.splitlines()[2:] == [
        "df         DataFrame    Shape: (10, 2)", "s          Series       Shape: (10,)"]
