"""Cell execution adapted from IPython's test_interactiveshell and test_compilerop."""
# Copyright (c) IPython Development Team. BSD-3-Clause.

import asyncio, inspect, pickle
from fastcore.nbio import run_cell
from execnb.minipy.interactiveshell import InteractiveShell


def test_compiler_remembers_futures_and_cell_source():
    sh = InteractiveShell()
    sh.run_cell('from __future__ import barry_as_FLUFL').raise_error()
    src = 'def different(π, x):\n    return π <> x'
    sh.run_cell(src).raise_error()
    assert inspect.getsource(sh.user_ns['different']).rstrip() == src
    assert sh.run_cell('different(2, 3)').result is True
    assert isinstance(sh.run_cell('2 <> 3', shell_futures=False).error_before_exec, SyntaxError)


def test_nested_cell_preserves_outer_result_and_module():
    sh = InteractiveShell()
    sh.run_cell('class Point: pass').raise_error()
    cell = """from fastcore.nbio import run_cell
inner = await run_cell(get_ipython(), 'Point()')
inner.result"""
    result = asyncio.run(run_cell(sh, cell))
    result.raise_error()
    assert result.result is sh.user_ns['inner'].result
    assert type(pickle.loads(pickle.dumps(result.result))) is sh.user_module.Point
