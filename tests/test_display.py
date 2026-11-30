# Adapted from IPython's test_formatters.py and test_display_2.py (BSD-3-Clause).
from contextlib import closing
from execnb.minipy.formatters import DisplayFormatter
from execnb.shell import CaptureShell


def test_display_import_in_library_code():
    with closing(CaptureShell(mpl_format=None)) as shell:
        note, = shell.run("from fastcore.xtras import hl_md\nfrom IPython.display import display\ndisplay(hl_md('<b>example</b>'))")
        assert ''.join(note['data']['text/markdown']) == '```html\n<b>example</b>\n```'


def test_mimebundle_display():
    class Picture:
        def _repr_pretty_(self, p, cycle): p.text("picture")
        def _repr_html_(self): return "<b>picture</b>"
        def _repr_png_(self): return b"individual"
        def _repr_mimebundle_(self, include, exclude): return {"image/png": b"bundle"}, {"image/png": {"width": 20}}

    fmt, pic = DisplayFormatter(), Picture()
    data, meta = fmt.format(pic)
    assert data == {"text/plain": "picture", "text/html": "<b>picture</b>", "image/png": b"bundle"}
    assert meta == {"image/png": {"width": 20}}
    assert fmt.format(pic, exclude={"image/png"}) == ({"text/plain": "picture", "text/html": "<b>picture</b>"}, {})
    fmt.formatters["image/png"].for_type(Picture, lambda o: (b"registered", {"width": 40}))
    assert fmt.format(pic, include={"image/png"}) == ({"image/png": b"registered"}, {"image/png": {"width": 40}})


def test_display_handle_capture():
    with closing(CaptureShell(mpl_format=None)) as shell:
        shell.run("""%%capture captured
from IPython.display import display, update_display
handle = display(display_id=True)
handle.display('first')
handle.update('second')
update_display('named', display_id='other')""")
        cap = shell.user_ns['captured']
        hid = shell.user_ns['handle'].display_id
        assert [o.data for o in cap.outputs] == [{}, {'text/plain': "'first'"}, {'text/plain': "'second'"}, {'text/plain': "'named'"}]
        assert [(o.transient['display_id'], o.update) for o in cap.outputs] == [(hid, False), (hid, False), (hid, True), ('other', True)]


def test_clear_captured_output():
    with closing(CaptureShell(mpl_format=None)) as shell:
        stream, = shell.run("""from IPython.display import display, Markdown, clear_output
print('before')
display(Markdown('discard'))
clear_output(wait=True)""")
        assert stream['output_type'] == 'stream'
        assert ''.join(stream['text']) == 'before\n\033[2K\r\033[2K\r'


def test_html_isolated():
    with closing(CaptureShell(mpl_format=None)) as shell:
        plain, = shell.run('%%html\n<b>hello</b>\n')
        isolated, = shell.run('%%html --isolated\n<b>hello</b>\n')
    assert plain['data']['text/html'] == isolated['data']['text/html'] == ['<b>hello</b>\n']
    assert (plain['metadata'], isolated['metadata']) == ({}, {'text/html':{'isolated':True}})
