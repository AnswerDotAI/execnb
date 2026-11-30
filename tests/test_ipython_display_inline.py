"""Adapted from IPython/tests/test_pylabtools.py."""
# Copyright (c) IPython Development Team. BSD-3-Clause.
import pytest

pytest.importorskip("matplotlib")
from matplotlib.figure import Figure
from execnb.minipy.inline import print_figure, retina_figure


def test_figure_to_svg():
    fig = Figure()
    assert print_figure(fig, "svg") is None
    fig.add_subplot(1, 1, 1).plot([1, 2, 3])
    fig.canvas = None
    svg = print_figure(fig, "svg")
    assert "doctype svg" in svg[:100].lower()


def test_retina_figure():
    fig = Figure()
    assert retina_figure(fig) is None
    fig.add_subplot(1, 1, 1).plot([1, 2, 3])
    png, md = retina_figure(fig)
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    assert "width" in md and "height" in md


def test_inline_format_config(ip):
    def formats(): return {mime for mime,f in ip.display_formatter.formatters.items() if Figure in f}
    ip.run_line_magic("config", "InlineBackend.figure_format = 'svg'")
    assert not formats()
    ip.run_line_magic("matplotlib", "inline")
    ip.run_line_magic("matplotlib", "inline")
    assert formats() == {"image/svg+xml"}
    ip.run_line_magic("config", "InlineBackend.figure_format = 'png'")
    assert formats() == {"image/png"}
