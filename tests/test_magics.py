"""Magics adapted from IPython's test_magic, test_text and test_oinspect."""
# Copyright (c) IPython Development Team. BSD-3-Clause.
from contextlib import closing
import os, shutil, pytest
from execnb.minipy.interactiveshell import InteractiveShell
from execnb.shell import CaptureShell


def test_timeit_in_cell_namespace():
    with closing(CaptureShell(mpl_format=None)) as ip:
        ip.run("label = 'not expanded'\nseen = []\ndef record(value): seen.append(value)")
        assert ip.run("res = %timeit -n2 -r2 -q -o record('  {label}  ')") == []
        timing = ip.user_ns['res']
        assert (timing.loops, len(timing.timings)) == (2, 2)
        assert ip.user_ns['seen'] == ['  {label}  '] * 4
        assert ip.run("%%timeit -n2 -r3 -q count = len(seen)\nrecord(count)") == []
        assert ip.user_ns['seen'][4:] == [4, 4, 6, 6, 8, 8]


def test_timeit_save(ip, capsys):
    assert ip.run_line_magic('timeit', '-n10 -r10 -t -p1 -v wall 1') is None
    wall = ip.user_ns['wall']
    assert wall._precision == 1 and str(wall) in capsys.readouterr().out
    assert ip.run_cell_magic('timeit', '-n1 -r1 -c -q -o -v cpu', 'pass') is ip.user_ns['cpu']


def test_time_multiline_and_local_scope(capsys):
    ip = InteractiveShell()
    ip.run_cell("def twice(word):\n    %time print(word * 2)\ntwice('hi')").raise_error()
    assert 'hihi' in capsys.readouterr().out
    assert ip.run_cell('%%time\nsubtotal = 8\nsubtotal + 1').result == 9


def test_magic_arguments_expand_but_bodies_do_not():
    ip = InteractiveShell()
    def parts(line, cell=None, *, local_ns): return (line, cell, local_ns['words'][0])
    parts.needs_local_scope = True
    ip.register_magic_function(parts, 'line_cell')
    ip.run_cell("words = ['zero', 'one', 'two']").raise_error()
    assert ip.run_cell('%parts $words {words[1:]}').result == ("['zero', 'one', 'two'] ['one', 'two']", None, 'zero')
    assert ip.run_cell('%%parts {words[0]}\n$words\n{words[1]}').result == ('zero', '$words\n{words[1]}\n', 'zero')
    assert ip.run_cell_magic('parts', 'from Python', 'body') == ('from Python', 'body', 'zero')


def test_help_finds_docs_and_source_on_a_method(capsys):
    ip = InteractiveShell()
    ip.run_cell("class Numbers:\n    def twice(self, value):\n        'Double a value.'\n        return 2 * value").raise_error()
    ip.run_cell('Numbers.twice?').raise_error()
    assert 'Double a value.' in capsys.readouterr().out
    ip.run_cell('Numbers.twice??').raise_error()
    assert 'return 2 * value' in capsys.readouterr().out


def test_capture_shell_output():
    ip = InteractiveShell()
    ip.run_cell("prefix = 'answer'").raise_error()
    ip.run_cell("%%capture cap\nitems = !echo {prefix} 42\n!echo done\nitems.s").raise_error()
    captured = ip.user_ns['cap']
    assert captured.stdout == 'done\n'
    assert captured.outputs[0].data['text/plain'] == "'answer 42'"


@pytest.mark.skipif(os.name != 'posix' or not shutil.which('bash'), reason='requires bash on POSIX')
def test_shell_escapes_use_preferred_shell(ip, monkeypatch, capsys):
    bash = shutil.which('bash')
    monkeypatch.setenv('SHELL', bash)
    ip.run_cell('!echo "$$0"').raise_error()
    assert capsys.readouterr().out.strip() == bash
    assert ip.run_cell(r'''!!echo "$$0"; printf '\377' ''').result == [bash, '\ufffd']


def test_ls_magic(ip):
    lsmagic = ip.run_line_magic('lsmagic','')
    assert isinstance(lsmagic, str)
    assert 'Available line magics:' in lsmagic and 'Available cell magics:' in lsmagic
    registered = ip.run_line_magic('lsmagic','--json')
    assert sorted(registered) == ['cell', 'line'] and 'lsmagic' in registered['line'] and 'capture' in registered['cell']
