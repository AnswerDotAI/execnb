"Nested execution: a cell driving `fastcore.nbio.run_cell` against a shell, run on the shell's own loop. Pins that inner-run assignments persist in the right namespace and errors stay structural."
from base64 import b64decode
from fastcore.nbio import new_nb, read_nb, write_nb
from execnb.shell import CaptureShell


def test_nested_run_separate_shell():
    "Inner runs against a second shell: assignments persist in the inner ns, visible during and after the outer cell"
    with CaptureShell(mpl_format=None) as k, CaptureShell(mpl_format=None) as psh:
        k.user_ns['psh'] = psh
        outs = k.run("""from fastcore.nbio import run_cell
r1 = await run_cell(psh, 'zz = 5', silent=True)
r2 = await run_cell(psh, 'zz2 = zz+1', store_history=True)
ok = psh.user_ns.get('zz')==5 and psh.user_ns.get('zz2')==6""")
        assert k.exc is None, outs
        assert k.user_ns['ok'], 'inner assignments not visible inside the outer cell'
        assert psh.user_ns.get('zz')==5 and psh.user_ns.get('zz2')==6, 'inner assignments lost after the outer cell'


def test_nested_run_self_shell():
    "Inner runs against the outer shell itself via get_ipython(): assignments persist in its ns"
    with CaptureShell(mpl_format=None) as k:
        outs = k.run("""from fastcore.nbio import run_cell
await run_cell(get_ipython(), 'qq = 7', silent=True)
await run_cell(get_ipython(), 'qq2 = qq+1', store_history=True)
inner_saw = get_ipython().user_ns.get('qq2')""")
        assert k.exc is None, outs
        assert k.user_ns.get('inner_saw')==8, 'inner runs did not see their own writes'
        assert k.user_ns.get('qq')==7 and k.user_ns.get('qq2')==8, \
            f"assignments lost after outer cell: qq={k.user_ns.get('qq')} qq2={k.user_ns.get('qq2')}"


def test_final_expression_mimebundle(tmp_path):
    pdf = b'%PDF-1.7\n%\x80\xff'
    class Stamp:
        calls = 0
        def _repr_pdf_(self): return pdf
        def _repr_mimebundle_(self, **kwargs):
            self.calls += 1
            print('formatted')
            return {'text/markdown':'hello'}, {'render':self.calls}
    k = CaptureShell(mpl_format=None)
    k.ast_node_interactivity = 'all'
    k.user_ns['stamp'] = stamp = Stamp()
    nb = new_nb(['1\nstamp'])
    try: k.run_all(nb)
    finally: k.close()
    assert k.result is stamp and stamp.calls == 1
    path = tmp_path/'stamp.ipynb'
    write_nb(nb, path)
    first, stream, result = read_nb(path).cells[0].outputs
    assert first.output_type == result.output_type == 'execute_result' and first.data['text/plain'] == '1'
    assert b64decode(result.data['application/pdf']) == pdf
    assert stream.text == 'formatted\n'
    assert result.data['text/markdown'] == 'hello' and result.metadata == {'render':1}


def test_errors_counts_and_async_timeout():
    from pytest import raises
    with CaptureShell(mpl_format=None) as k:
        falsy = k.run("class FalsyErr(Exception):\n    def __bool__(self): return False\nraise FalsyErr('boom')")
        assert k.exc is not None and falsy[0]['output_type'] == 'error' and falsy[0]['ename'] == 'FalsyErr'
        nb = new_nb(['2 + 2', '   ', '3 + 3'])
        k.run_all(nb)
        assert [c.execution_count for c in nb.cells] == [2, None, 3]
        to_outs = k.run("""import asyncio
cleaned = False
try: await asyncio.sleep(60)
finally:
    await asyncio.sleep(0.02)
    cleaned = True""", timeout=0.1, grace=1)
        assert to_outs[0]['ename'] == 'TimeoutError' and k.closed and k.leaks == [] and k.user_ns['cleaned'] is True
        with raises(RuntimeError, match='closed'): k.run('1+1')


def test_shell_process_isolation():
    import subprocess, sys
    subprocess.run([sys.executable, '-c', r"""
import builtins, sys
from importlib.util import find_spec
from execnb.shell import CaptureShell, capture_output
from fastcore.imports import in_notebook
from ipycore import InteractiveShell

main_before, input_before = sys.modules['__main__'], builtins.input
had_display = hasattr(builtins, 'display')
with capture_output() as cap: print('before the first shell')
assert (cap.stdout, cap.outputs) == ('before the first shell\n', [])

with CaptureShell(mpl_format=None) as first:
    assert sys.modules['__main__'] is main_before and hasattr(builtins, 'display') == had_display
    from IPython.display import Markdown
    assert Markdown('m').data == 'm'
    err_out = first.run("input('prompt:')")
    assert err_out[0]['output_type'] == 'error' and err_out[0]['ename'] == 'StdinNotImplementedError'
    assert builtins.input is input_before
assert first.closed and sys.modules['__main__'] is main_before

live = InteractiveShell().install()
try:
    live_main = sys.modules['__main__']
    with CaptureShell(mpl_format=None) as cs_none:
        assert sys.modules['__main__'] is live_main
        if find_spec('matplotlib') is not None:
            import matplotlib.pyplot as plt
            from ipycore.inline import configure_inline_support
            configure_inline_support(live, 'png')
            with live.builtin_trap():
                live_fig = plt.figure(); plt.plot([1, 2])
            orig_hook = sys.displayhook
            assert cs_none.run('import matplotlib.pyplot as plt; plt.figure(); plt.plot([3, 4]);') == []
            assert live_fig.number in plt.get_fignums()
            with CaptureShell(mpl_format='png') as cs_png:
                outs_png = cs_png.run('import matplotlib.pyplot as plt; plt.figure(); plt.plot([5, 6]);')
                assert len(outs_png) == 1 and 'image/png' in outs_png[0]['data'] and live_fig.number in plt.get_fignums()
            assert sys.displayhook is orig_hook
    assert sys.modules['__main__'] is live_main and cs_none.closed
finally: live.close()
assert not in_notebook()
"""], check=True)
