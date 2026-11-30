"""Adapted from IPython/tests/test_formatters.py."""
# Copyright (c) IPython Development Team. BSD-3-Clause.
from functools import partialmethod
from typing import NamedTuple

import pytest


def test_ipython_display_formatter(ip):
    catcher = []
    class SelfDisplaying:
        def _ipython_display_(self): catcher.append(self)
    class NotSelfDisplaying:
        def __repr__(self): return "NotSelfDisplaying"
        def _ipython_display_(self): raise NotImplementedError

    yes, no = SelfDisplaying(), NotSelfDisplaying()
    fmt = ip.display_formatter.format
    assert fmt(no) == ({"text/plain": repr(no)}, {})
    assert catcher == []
    assert fmt(yes) == ({}, {})
    assert catcher == [yes]


def test_pass_correct_include_exclude(ip):
    class Tester:
        def _repr_mimebundle_(self, include, exclude):
            return {"application/test": [include, exclude]}
    include, exclude = {"application/test", "b"}, {"b"}
    data, _ = ip.display_formatter.format(Tester(), include=include, exclude=exclude)
    assert data == {"application/test": [include, exclude]}


def test_repr_mime_failure(ip, capsys):
    class BadReprMime:
        def _repr_mimebundle_(self, include=None, exclude=None): raise RuntimeError("bad bundle")
    d, _ = ip.display_formatter.format(BadReprMime())
    assert "text/plain" in d
    assert "bad bundle" in capsys.readouterr().err


@pytest.mark.parametrize("error", [ValueError("Bad HTML"), NotImplementedError()])
def test_error_method(ip, capsys, error):
    class BadHTML:
        def _repr_html_(self): raise error
    fmt = ip.display_formatter.formatters["text/html"]
    assert fmt(BadHTML()) is None
    captured = capsys.readouterr()
    if isinstance(error, NotImplementedError): assert captured.out == captured.err == ""
    else: assert "_repr_html_" in captured.err and "Bad HTML" in captured.err


def test_print_method_bound(ip):
    class MyHTML:
        def _repr_html_(self): return "hello"
    fmt = ip.display_formatter.formatters["text/html"]
    assert fmt(MyHTML) is None
    assert fmt(MyHTML()) == "hello"


def test_print_method_weird(ip):
    class TextMagicHat:
        def __getattr__(self, key): return key
    class CallableMagicHat:
        def __getattr__(self, key): return lambda: key

    fmt = ip.display_formatter.formatters["text/html"]
    assert fmt(TextMagicHat()) is None
    assert fmt(CallableMagicHat()) is None


def test_for_type(ip):
    class C: pass
    fmt = ip.display_formatter.formatters["text/plain"]
    def printer(obj, pp, cycle): pp.text("foo")
    assert fmt.for_type(C, printer) is None
    assert fmt.for_type(C) is printer
    assert fmt(C()) == "foo"
    assert fmt([C()]) == "[foo]"


def test_custom_repr_namedtuple_partialmethod(ip):
    class Foo(NamedTuple): pass
    Foo.__repr__ = partialmethod(lambda obj: "Hello World")
    assert ip.display_formatter.formatters["text/plain"](Foo()) == "Hello World"
