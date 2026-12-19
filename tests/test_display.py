# Adapted from IPython's test_display_2.py (BSD-3-Clause).
from contextlib import closing
from execnb.shell import CaptureShell


def test_display_import_in_library_code():
    with closing(CaptureShell(mpl_format=None)) as shell:
        note, = shell.run("from fastcore.xtras import hl_md\nfrom IPython.display import display\ndisplay(hl_md('<b>example</b>'))")
        assert ''.join(note['data']['text/markdown']) == '```html\n<b>example</b>\n```'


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
        outs = shell.run("""h = display('old', display_id=True)
print('mid')
h.update('new')""")
        assert [o['output_type'] for o in outs] == ['display_data', 'stream']
        assert outs[0]['data']['text/plain'] == ["'new'"] and outs[0]['metadata']['did'] == shell.user_ns['h'].display_id


def test_clear_captured_output():
    with closing(CaptureShell(mpl_format=None)) as shell:
        assert shell.run("""from IPython.display import display, Markdown, clear_output
print('before')
display(Markdown('discard'))
clear_output(wait=False)""") == []
        held = shell.run("""print('before')
display(Markdown('kept'))
clear_output(wait=True)""")
        assert [o['output_type'] for o in held] == ['stream', 'display_data']
        assert ''.join(held[0]['text']) == 'before\n'
        replaced, = shell.run("""print('before')
display(Markdown('discard'))
clear_output(wait=True)
print('after')""")
        assert replaced == dict(output_type='stream', name='stdout', text=['after\n'])
        errored, = shell.run("""print('old')
clear_output(wait=True)
1/0""")
        assert errored['output_type'] == 'error' and errored['ename'] == 'ZeroDivisionError'


def test_html_isolated():
    with closing(CaptureShell(mpl_format=None)) as shell:
        plain, = shell.run('%%html\n<b>hello</b>\n')
        isolated, = shell.run('%%html --isolated\n<b>hello</b>\n')
    assert plain['data']['text/html'] == isolated['data']['text/html'] == ['<b>hello</b>\n']
    assert (plain['metadata'], isolated['metadata']) == ({}, {'text/html':{'isolated':True}})
