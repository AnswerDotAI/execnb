# Adapted from IPython/tests/test_magic.py (BSD-3-Clause).
import io, os, sys
from unittest import mock
from pathlib import Path

import pytest
from execnb.minipy.magics import UsageError
from execnb.minipy.timing import _format_time, clock2


# IPython/tests/test_timing.py
def test_clock2_returns_two_floats():
    u, s = clock2()
    assert isinstance(u, float) and isinstance(s, float)
    assert u >= 0.0 and s >= 0.0


def test_magic_not_found(ip):
    # magic not found raises UsageError
    with pytest.raises(UsageError):
        ip.run_line_magic("doesntexist", "")

    # ensure result isn't success when a magic isn't found
    result = ip.run_cell("%doesntexist")
    assert isinstance(result.error_in_exec, UsageError)


def test_cell_magic_not_found(ip):
    # magic not found raises UsageError
    with pytest.raises(UsageError):
        ip.run_cell_magic("doesntexist", "line", "cell")

    # ensure result isn't success when a magic isn't found
    result = ip.run_cell("%%doesntexist")
    assert isinstance(result.error_in_exec, UsageError)


def test_magic_error_status(ip):
    def fail(shell):
        1 / 0

    ip.register_magic_function(fail)
    result = ip.run_cell("%fail")
    assert isinstance(result.error_in_exec, ZeroDivisionError)

def test_time_last_not_expression(ip):
    ip.run_cell("%%time\n" "var_1 = 1\n" "var_2 = 2\n")
    assert ip.user_ns["var_1"] == 1
    del ip.user_ns["var_1"]
    assert ip.user_ns["var_2"] == 2
    del ip.user_ns["var_2"]

def test_time_local_ns(ip):
    """
    Test that local_ns is actually global_ns when running a cell magic
    """
    ip.run_cell("%%time\n" "myvar = 1")
    assert ip.user_ns["myvar"] == 1
    del ip.user_ns["myvar"]

def test_run_magic_preserve_code_block(ip):
    """Test to assert preservation of non-option part of magic-block, while running magic."""
    ip.user_ns["spaces"] = []
    ip.run_line_magic(
        "timeit", "-n1 -r1 spaces.append([s.count(' ') for s in ['document']])"
    )
    assert ip.user_ns["spaces"] == [[0]]

def test_timeit_shlex(ip):
    """test shlex issues with timeit (#1109)"""
    ip.run_cell("def f(*a,**kw): pass")
    ip.run_line_magic("timeit", '-n1 "this is a bug".count(" ")')
    ip.run_line_magic("timeit", '-r1 -n1 f(" ", 1)')
    ip.run_line_magic("timeit", '-r1 -n1 f(" ", 1, " ", 2, " ")')
    ip.run_line_magic("timeit", '-r1 -n1 ("a " + "b")')
    ip.run_line_magic("timeit", '-r1 -n1 f("a " + "b")')
    ip.run_line_magic("timeit", '-r1 -n1 f("a " + "b ")')

def test_timeit_return(ip):
    """
    test whether timeit -o return object
    """

    res = ip.run_line_magic("timeit", "-n10 -r10 -o 1")
    assert res is not None

def test_timeit_invalid_return(ip):
    with pytest.raises(SyntaxError):
        ip.run_line_magic("timeit", "return")

def test_env(ip):
    env = ip.run_line_magic("env", "")
    assert isinstance(env, dict)


def test_env_secret(ip):
    hidden = "<hidden>"
    with mock.patch.dict(
        os.environ,
        {
            "API_KEY": "abc123",
            "SECRET_THING": "ssshhh",
            "JUPYTER_TOKEN": "",
            "VAR": "abc",
        },
    ):
        env = ip.run_line_magic("env", "")
    assert env["API_KEY"] == hidden
    assert env["SECRET_THING"] == hidden
    assert env["JUPYTER_TOKEN"] == hidden
    assert env["VAR"] == "abc"


def test_env_get_set_simple(ip):
    env = ip.run_line_magic("env", "var val1")
    assert env is None
    assert os.environ["var"] == "val1"
    assert ip.run_line_magic("env", "var") == "val1"
    env = ip.run_line_magic("env", "var=val2")
    assert env is None
    assert os.environ["var"] == "val2"


def test_env_get_set_complex(ip):
    env = ip.run_line_magic("env", "var 'val1 '' 'val2")
    assert env is None
    assert os.environ["var"] == "'val1 '' 'val2"
    assert ip.run_line_magic("env", "var") == "'val1 '' 'val2"
    env = ip.run_line_magic("env", 'var=val2 val3="val4')
    assert env is None
    assert os.environ["var"] == 'val2 val3="val4'


def test_env_set_bad_input(ip):
    with pytest.raises(UsageError):
        ip.run_line_magic("set_env", "var")


def test_env_set_whitespace(ip):
    with pytest.raises(UsageError):
        ip.run_line_magic("env", "var A=B")

def test_time_no_var_expand(ip):
    ip.user_ns["a"] = 5
    ip.user_ns["b"] = []
    ip.run_line_magic("time", 'b.append("{a}")')
    assert ip.user_ns["b"] == ["{a}"]


# this is slow, put at the end for local testing.
def test_timeit_arguments(ip):
    "Test valid timeit arguments, should not cause SyntaxError (GH #1269)"
    ip.run_line_magic("timeit", "-n1 -r1 a=('#')")

@pytest.mark.parametrize('prefix', ['%time ', '%%time\n'])
@pytest.mark.parametrize('suffix,visible', [('',True), (';',False), (' # Comment',True), ('; # Comment',False), (' # ;Comment',True)])
def test_time_no_output_with_semicolon(ip, capsys, prefix, suffix, visible):
    ip.run_cell(prefix+'123000+456'+suffix+'\n')
    out = capsys.readouterr().out
    assert 'Wall time: ' in out and 'CPU times: ' in out
    assert ('123456' in out) is visible


@pytest.mark.skipif(sys.platform == 'win32', reason='POSIX CPU timing')
def test_time2(ip, capsys):
    ip.run_cell('%time None')
    assert 'CPU times: user ' in capsys.readouterr().out


def test_time3(ip, capsys):
    ip.run_cell('%%time\nrun = 0\nrun += 1').raise_error()
    assert 'not found' not in capsys.readouterr().err


@pytest.mark.parametrize('enc,unit', [('utf-8','μs'),('ascii','us')])
def test_time_microseconds_display(enc, unit):
    with mock.patch('sys.stdout', io.TextIOWrapper(io.BytesIO(),encoding=enc)):
        assert _format_time(.000001) == f'1 {unit}'


def test_timeit_special_syntax(ip):
    def lmagic(line): ip.user_ns['lmagic_out'] = line
    ip.register_magic_function(lmagic)
    ip.run_line_magic('timeit', '-n1 -r1 %lmagic my line')
    assert ip.user_ns['lmagic_out'] == 'my line'
    ip.run_cell_magic('timeit', '-n1 -r1', '%lmagic my line2')
    assert ip.user_ns['lmagic_out'] == 'my line2'


@pytest.mark.parametrize('opts,expects_result', [('-q',False),('-q -o',True)])
def test_timeit_quiet(ip, capsys, opts, expects_result):
    result = ip.run_line_magic('timeit', f'-n1 -r1 {opts} 1')
    assert 'loops' not in capsys.readouterr().out
    assert (result is not None) is expects_result


@pytest.mark.parametrize('magic,opts', [('time',''),('time','--no-raise-error'),('timeit','')])
def test_time_raise_on_interrupt(ip, magic, opts):
    with pytest.raises(KeyboardInterrupt): ip.run_cell_magic(magic, opts, 'raise KeyboardInterrupt')


def test_time_no_raise_error(ip, capsys):
    with pytest.raises(ZeroDivisionError): ip.run_line_magic('time', '1/0')
    assert ip.run_line_magic('time', '1/0 --no-raise-error') is None
    assert ip.run_cell_magic('time', '--no-raise-error', 'partial = 3\nraise ValueError()') is None
    assert ip.user_ns['partial'] == 3 and capsys.readouterr().out.count('Wall time:') == 3
    with pytest.raises(SyntaxError): ip.run_line_magic('time', '--no-raise-error if')


def test_capture(ip):
    ip.run_cell('%%capture abc\n1+2')
    assert ip.user_ns['abc'].outputs[0].data['text/plain'] == '3'
    ip.run_cell('%%capture abc\n7+8;')
    assert 'abc' not in ip.user_ns


def test_cell_magic_reg(ip):
    def cellm(line,cell): return line,cell
    ip.register_magic_function(cellm, 'cell', 'cellm2')
    assert ip.run_cell_magic('cellm2','a','b') == ('a','b')
    assert ip.run_cell('%%cellm2 c\nd\n').result == ('c','d\n')


def test_dirops(ip, tmp_path, capsys):
    start = os.getcwd()
    try:
        ip.run_line_magic('cd', f'"{tmp_path}"')
        assert ip.run_cell('%cd no-such-dir\n%pwd').result == str(tmp_path.resolve())
        assert 'no-such-dir' in capsys.readouterr().out
    finally: os.chdir(start)


@pytest.mark.parametrize('name', ['file1', pytest.param("'file1'", marks=pytest.mark.skipif(os.name=='nt', reason='POSIX filename')),
    pytest.param('"file1"', marks=pytest.mark.skipif(os.name=='nt', reason='POSIX filename')), 'file name'])
def test_file(ip, tmp_path, name):
    fname = tmp_path/name
    line = f'"{fname}"' if ' ' in name else str(fname)
    ip.run_cell_magic('writefile', line, 'line1\nline2')
    assert fname.read_text() == 'line1\nline2'


def test_file_var_expand(ip, tmp_path):
    fname = tmp_path/'file1'
    ip.user_ns['filename'] = str(fname)
    ip.run_cell_magic('writefile', '$filename', 'line1\nline2')
    assert fname.read_text() == 'line1\nline2'


def test_file_amend_and_unicode(ip, tmp_path):
    fname = tmp_path/'file2'
    ip.run_cell_magic('writefile', str(fname), 'liné1\nliné2\n')
    ip.run_cell_magic('writefile', f'-a {fname}', 'line3\nline4')
    assert fname.read_text(encoding='utf-8') == 'liné1\nliné2\nline3\nline4'


@pytest.mark.parametrize('cmd', ['sh','bash'])
def test_script_defaults(ip, cmd):
    assert cmd in ip.magics['cell']

