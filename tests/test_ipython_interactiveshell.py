# Adapted from IPython/tests/test_interactiveshell.py (BSD-3-Clause).
import asyncio, pickle, signal
import pytest
from fastcore.nbio import run_cell
from execnb.minipy import interactiveshell


def test_run_empty_cell(ip):
    """Just make sure we don't get a horrible error with a blank
    cell of input. Yes, I did overlook that."""
    old_xc = ip.execution_count
    res = ip.run_cell("")
    assert ip.execution_count == old_xc
    assert res.execution_count is None


def test_run_cell_multiline(ip):
    """Multi-block, multi-line cells must execute correctly."""
    src = "\n".join(
        [
            "x=1",
            "y=2",
            "if 1:",
            "    x += 1",
            "    y += 1",
        ]
    )
    res = ip.run_cell(src)
    assert ip.user_ns["x"] == 2
    assert ip.user_ns["y"] == 3
    assert res.success is True
    assert res.result is None


def test_multiline_string_cells(ip):
    "Code sprinkled with multiline strings should execute (GH-306)"
    ip.run_cell("tmp=0")
    assert ip.user_ns["tmp"] == 0
    res = ip.run_cell('tmp=1;"""a\nb"""\n')
    assert ip.user_ns["tmp"] == 1
    assert res.success is True
    assert res.result == "a\nb"

def test_syntax_error(ip):
    res = ip.run_cell("raise = 3")
    assert isinstance(res.error_before_exec, SyntaxError)

def test_last_execution_result(ip):
    result = ip.run_cell("a = 5; a")
    assert ip.last_execution_succeeded and ip.last_execution_result is result
    assert result.result == 5
    result = ip.run_cell("a = x_invalid_id_x")
    assert not ip.last_execution_succeeded and ip.last_execution_result is result
    assert isinstance(result.error_in_exec, NameError)

def test_magic_names_in_string(ip):
    ip.run_cell('a = """\n%exit\n"""')
    assert ip.user_ns["a"] == "\n%exit\n"


def test_trailing_newline(ip):
    """test that running !(command) does not raise a SyntaxError"""
    ip.run_cell("!(true)\n", False)
    ip.run_cell("!(true)\n\n\n", False)

def test_global_ns(ip):
    "Code in functions must be able to access variables outside them."
    ip.run_cell("a = 10")
    ip.run_cell(("def f(x):\n" "    return x + a"))
    ip.run_cell("b = f(12)")
    assert ip.user_ns["b"] == 22

def test_var_expand(ip):
    ip.user_ns["f"] = "Ca\xf1o"
    assert ip.var_expand("echo $f") == "echo Ca\xf1o"
    assert ip.var_expand("echo {f}") == "echo Ca\xf1o"
    assert ip.var_expand("echo {f[:-1]}") == "echo Ca\xf1"
    assert ip.var_expand("echo {1*2}") == "echo 2"

    assert (
        ip.var_expand("grep x | awk '{print $1}'") == "grep x | awk '{print $1}'"
    )

    ip.user_ns["f"] = b"Ca\xc3\xb1o"
    # This should not raise any exception:
    ip.var_expand("echo $f")


def test_var_expand_local(ip):
    """Test local variable expansion in !system and %magic calls"""
    # !system
    ip.run_cell(
        "def test():\n"
        '    lvar = "ttt"\n'
        "    ret = !echo {lvar}\n"
        "    return ret[0]\n"
    )
    res = ip.run_cell("test()").result
    assert "ttt" in res

def test_var_expand_self(ip):
    """Test variable expansion with the name 'self', which was failing.

    See https://github.com/ipython/ipython/issues/1878#issuecomment-7698218
    """
    ip.run_cell(
        "class cTest:\n"
        '  classvar="see me"\n'
        "  def test(self):\n"
        "    res = !echo Variable: {self.classvar}\n"
        "    return res[0]\n"
    )
    assert "see me" in ip.run_cell("cTest().test()").result


def test_bad_var_expand(ip):
    """var_expand on invalid formats shouldn't raise"""
    # SyntaxError
    assert ip.var_expand("{'a':5}") == "{'a':5}"
    # NameError
    assert ip.var_expand("{asdf}") == "{asdf}"
    # ZeroDivisionError
    assert ip.var_expand("{1/0}") == "{1/0}"

def test_silent_noadvance(ip):
    """run_cell(silent=True) doesn't advance execution_count"""
    ec = ip.execution_count
    # silent should force store_history=False
    ip.run_cell("1", store_history=True, silent=True)

    assert ec == ip.execution_count
    # double-check that non-silent exec did what we expected
    # silent to avoid
    ip.run_cell("1", store_history=True)
    assert ec + 1 == ip.execution_count

def test_transform_only_once(ip):
    cleanup = 0
    line_t = 0

    def count_cleanup(lines):
        nonlocal cleanup
        cleanup += 1
        return lines

    def count_line_t(lines):
        nonlocal line_t
        line_t += 1
        return lines

    ip.input_transformer_manager.cleanup_transforms.append(count_cleanup)
    ip.input_transformer_manager.line_transforms.append(count_line_t)

    ip.run_cell("1")

    assert cleanup == 1
    assert line_t == 1

def test_run_cell_async(ip):
    ip.run_cell("import asyncio")
    raw_cell = "await asyncio.sleep(0.01)\n5"
    coro = ip.run_cell_async(raw_cell, transformed_cell=ip.transform_cell(raw_cell))
    assert asyncio.iscoroutine(coro)
    loop = asyncio.new_event_loop()
    try:
        result = loop.run_until_complete(coro)
    finally:
        loop.close()
    assert isinstance(result, interactiveshell.ExecutionResult)
    assert result.result == 5

@pytest.mark.parametrize('src,expected', [('"a"', 'a'), ('"""a\nb"""', 'a\nb'), ('1;', None), ('1;1;', None), ('1;1', 1)])
def test_naked_strings_and_semicolon(ip, src, expected):
    assert ip.run_cell(src, store_history=True).result == expected


def test_future_flags(ip):
    ip.run_cell("from __future__ import barry_as_FLUFL")
    assert ip.run_cell("1 <> 2").result is True


def test_can_pickle(ip):
    ip.run_cell("class Mylist(list): pass\nw=Mylist([1,2,3])")
    assert isinstance(pickle.dumps(ip.user_ns["w"]), bytes)


def test_silent_postexec(ip):
    calls = []
    for name in ip.events.callbacks: ip.events.register(name, lambda *args, name=name: calls.append((name, args)))
    ip.run_cell("1", silent=True)
    assert [n for n, _ in calls] == ['pre_execute','post_execute']
    for cell in ('1', 'syntax error'):
        calls.clear()
        ip.run_cell(cell)
        assert [n for n, _ in calls] == ['pre_execute','pre_run_cell','post_execute','post_run_cell']
        assert calls[1][1][0] is calls[3][1][0].info


def test_silent_nodisplayhook(ip, capsys):
    assert ip.run_cell("1", silent=True).result is None
    assert capsys.readouterr().out == ''
    assert ip.run_cell("1").result == 1
    assert capsys.readouterr().out


def test_syntaxerror_input_transformer(ip):
    def reject(lines):
        if 'syntaxerror' in lines[0]: raise SyntaxError('input contains "syntaxerror"')
        return lines
    ip.input_transformers_cleanup.append(reject)
    assert ip.run_cell('1234').result == 1234
    assert isinstance(ip.run_cell('1 2 3').error_before_exec, SyntaxError)
    assert str(ip.run_cell('2345  # syntaxerror').error_before_exec) == 'input contains "syntaxerror"'
    assert ip.run_cell('3456').result == 3456


@pytest.mark.parametrize('cell,meta', [('a=1', None), ('a=1', {'test':[1,2,3]}), ('a=1', {'nested':{'a':[1,2,3]}, 'flag':True}), ('raise ValueError()', {'test':[1,2,3]})])
def test_cell_meta(ip, cell, meta):
    seen = []
    ip.events.register('pre_run_cell', seen.append)
    kwargs = {} if meta is None else {'cell_meta':meta}
    result = asyncio.run(ip.run_cell_async(cell, transformed_cell=ip.transform_cell(cell), **kwargs))
    assert seen[0].cell_meta == result.info.cell_meta == meta


@pytest.mark.parametrize('code', [0,1])
def test_exit_code(ip, code):
    ip.system(f'exit {code}')
    assert ip.user_ns['_exit_code'] == code


@pytest.mark.skipif(not hasattr(signal, 'SIGALRM'), reason='POSIX signal')
def test_exit_code_signal(ip):
    ip.system('kill -ALRM $$')
    assert ip.user_ns['_exit_code'] == -signal.SIGALRM


def test_run_cell_await(ip):
    ip.run_cell("import asyncio")
    result = asyncio.run(run_cell(ip, 'await asyncio.sleep(0.01); 10'))
    assert result.result == 10

