"""Nested execution: a cell driving `fastcore.nbio.run_cell` against a shell, run on the shell's own loop. Pins that inner-run assignments persist in the right namespace and errors stay structural."""
from base64 import b64decode
from fastcore.nbio import new_nb, read_nb, write_nb
from execnb.shell import CaptureShell


def test_nested_run_separate_shell():
    "Inner runs against a second shell: assignments persist in the inner ns, visible during and after the outer cell"
    k = CaptureShell(mpl_format=None)
    k.user_ns['psh'] = CaptureShell(mpl_format=None)
    outs = k.run(
        "from fastcore.nbio import run_cell\n"
        "r1 = await run_cell(psh, 'zz = 5', silent=True)\n"
        "r2 = await run_cell(psh, 'zz2 = zz+1', store_history=True)\n"
        "ok = psh.user_ns.get('zz')==5 and psh.user_ns.get('zz2')==6")
    assert not k.exc, outs
    psh = k.user_ns['psh']
    assert k.user_ns['ok'], 'inner assignments not visible inside the outer cell'
    assert psh.user_ns.get('zz')==5 and psh.user_ns.get('zz2')==6, 'inner assignments lost after the outer cell'


def test_nested_run_self_shell():
    "Inner runs against the outer shell itself via get_ipython(): assignments persist in its ns"
    k = CaptureShell(mpl_format=None)
    outs = k.run(
        "from fastcore.nbio import run_cell\n"
        "await run_cell(get_ipython(), 'qq = 7', silent=True)\n"
        "await run_cell(get_ipython(), 'qq2 = qq+1', store_history=True)\n"
        "inner_saw = get_ipython().user_ns.get('qq2')")
    assert not k.exc, outs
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
    stream, first, result = read_nb(path).cells[0].outputs
    assert first.output_type == result.output_type == 'execute_result' and first.data['text/plain'] == '1'
    assert b64decode(result.data['application/pdf']) == pdf
    assert stream.text == 'formatted\n'
    assert result.data['text/markdown'] == 'hello' and result.metadata == {'render':1}


def test_first_backend_lasts_after_close():
    import subprocess, sys
    subprocess.run([sys.executable, '-c', r"""
from execnb.shell import CaptureShell, capture_output
from pytest import raises

with capture_output() as cap: print('before the first shell')
assert (cap.stdout, cap.outputs) == ('before the first shell\n', [])
first = CaptureShell(use_ipython=False, mpl_format=None)
from IPython import display
from IPython.display import Markdown
assert display.Markdown is Markdown
with raises(ModuleNotFoundError): import IPython.core
first.close()
with raises(ValueError, match='uses minipy'): CaptureShell(use_ipython=True)
with raises(ValueError, match='history'): CaptureShell(history=True)
second = CaptureShell(mpl_format=None)
assert type(second) is type(first)
second.close()
"""], check=True)
    subprocess.run([sys.executable, '-c', r"""
from importlib.util import find_spec
from execnb.shell import CaptureShell
from pytest import raises

if find_spec('IPython') is not None:
    import IPython
    with raises(ValueError, match='uses IPython'): CaptureShell(use_ipython=False)
"""], check=True)
