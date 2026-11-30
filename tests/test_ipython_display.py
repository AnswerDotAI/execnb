"""Adapted from IPython's test_capture, test_display_functions, test_display_2, and test_displayhook."""
# Copyright (c) IPython Development Team. BSD-3-Clause.
import sys
from base64 import b64decode
import pytest

from execnb.minipy.display import HTML, Image, JSON, Pretty, SVG, capture_output, display, display_html, display_png


@pytest.mark.parametrize("stdout,stderr,rich", [(True, True, True), (False, True, True), (True, False, True), (True, True, False)])
def test_capture_output(ip, stdout, stderr, rich):
    data = {"image/png": b"binarydata", "text/html": "<b>bold</b>"}
    metadata = {"image/png": {"width": 10, "height": 20}}
    with ip.builtin_trap(), capture_output() as outer, capture_output(stdout=stdout, stderr=stderr, display=rich) as cap:
        print("hi, stdout")
        print("hi, stderr", file=sys.stderr)
        display(data, metadata=metadata, raw=True)
    assert cap.stdout == ("hi, stdout\n" if stdout else "")
    assert cap.stderr == ("hi, stderr\n" if stderr else "")
    assert [(o.data, o.metadata) for o in cap.outputs] == ([(data, metadata)] if rich else [])
    assert outer.stderr == ("" if stderr else "hi, stderr\n")
    assert [o.data for o in outer.outputs] == ([] if rich else [data])


def test_text_display_objects(ip):
    html = HTML("<h1>Test</h1>", metadata={"isolated": True})
    with ip.builtin_trap(), capture_output() as cap:
        display_html(html, 42, metadata={"tag": "heading"})
    output, = cap.outputs
    assert output.data == {"text/html": "<h1>Test</h1>"}
    assert output.metadata == {"text/html": {"isolated": True, "tag": "heading"}}
    assert html.metadata == {"isolated": True}
    assert ip.display_formatter.format(Pretty("plain text"))[0] == {"text/plain": "plain text"}


def test_json():
    data = [{"a": 5}]
    obj = JSON(data, root="tree", metadata={"expanded": True, "key": 1}, key=2)
    assert obj._repr_json_() == (data, {"expanded": True, "root": "tree", "key": 2})
    with pytest.warns(UserWarning, match="not JSON strings"): obj = JSON('{"a": 5}')
    assert obj._repr_json_() == (data[0], {"expanded": False, "root": "root"})
    with pytest.raises(TypeError, match="dict or list"): JSON(5)


def test_svg():
    svg = SVG(b'<?xml version="1.0"?><svg><circle/></svg>', metadata={"isolated": True})
    assert svg._repr_svg_() == ("<svg><circle/></svg>", {"isolated": True})
    svg.data = "<wrapper><svg/></wrapper>"
    assert svg.data == "<svg/>"


def test_image_mimes(ip):
    png = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABAQMAAAAl21bKAAAAA1BMVEUAAACnej3aAAAAAWJLR0QAiAUdSAAAAAlwSFlzAAALEwAACxMBAJqcGAAAAAd0SU1FB94BCRQnOqNu0b4AAAAKSURBVAjXY2AAAAACAAHiIbwzAAAAAElFTkSuQmCC"
    payload = b64decode(png)
    img = Image(payload, width=64, alt="a <dot>", metadata={"width": 1, "height": 48})
    assert (img.width, img.height, img.alt) == (64, 48, "a <dot>")
    data, meta = ip.display_formatter.format(img)
    assert set(data) == {"text/plain", "image/png"}
    assert data["image/png"] == png
    assert meta == {"image/png": {"width": 64, "height": 48, "alt": "a <dot>"}}
    with ip.builtin_trap(), capture_output() as cap: display_png(payload, raw=True, metadata={"width": 16})
    raw, = cap.outputs
    assert (raw.data, raw.metadata) == ({"image/png": payload}, {"image/png": {"width": 16}})


@pytest.mark.parametrize("cell,expected", [
    ("1+1 # comment with a semicolon;", 2), ("1+1\n#commented_out_function();", 2),
    ("1+1; # comment with a semicolon", None), ("1+1;\n#commented_out_function()", None)])
def test_output_displayed_or_quiet(ip, cell, expected):
    result = ip.run_cell(cell)
    result.raise_error()
    assert result.result == expected


def test_interactivehooks_ast_modes(ip):
    ip.ast_node_interactivity = "last_expr_or_assign"
    assert ip.run_cell("a = 1+1").result == 2
    assert ip.run_cell("b = 1+8 # comment with a semicolon;").result == 9
    assert ip.run_cell("c = 1+6\n#commented_out_function();").result == 7
    ip.run_cell("d = 11")
    assert ip.run_cell("d += 1").result == 12
    assert ip.run_cell("(u,v) = (41+1, 43-1)").result is None
    assert ip.run_cell("y = 1+6; # comment with a semicolon").result is None
    assert ip.run_cell("z = 1+8;\n#commented_out_function()").result is None
