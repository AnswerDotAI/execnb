# Adapted from IPython/tests/test_compilerop.py (BSD-3-Clause).
import linecache

import pytest

from execnb.minipy import compilerop


@pytest.mark.parametrize("cell_number,prefix", [
    (0, "<ipython-input-0"),
    (9, "<ipython-input-9"),
    (42, "<ipython-input-42"),
])
def test_code_name_cell_number(cell_number, prefix):
    name = compilerop.code_name("x=1", cell_number)
    assert name.startswith(prefix)


def test_code_name_default_is_zero():
    name = compilerop.code_name("x=1")
    assert name.startswith("<ipython-input-0")


def test_cache():
    """Test the compiler correctly compiles and caches inputs"""
    cp = compilerop.CachingCompiler()
    ncache = len(linecache.cache)
    cp.cache("x=1")
    assert len(linecache.cache) > ncache

@pytest.mark.parametrize("src", [
    "a_unique_var_for_test_1 = 1",
    "t = 'žćčšđ_unique'",
    "y = '日本語_unique'",
])
def test_cache_source(src):
    cp = compilerop.CachingCompiler()
    ncache = len(linecache.cache)
    cp.cache(src)
    assert len(linecache.cache) > ncache


def test_compiler_check_cache():
    """Test the compiler properly manages the cache."""
    cp = compilerop.CachingCompiler()
    cp.cache("x=1", 99)
    linecache.checkcache()
    assert any(
        k.startswith("<ipython-input-99") for k in linecache.cache
    ), "Entry for input-99 missing from linecache"
