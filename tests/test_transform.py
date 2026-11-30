"""Token and cell cases from IPython's test_inputtransformer2{,_line}.py."""
# Copyright (c) IPython Development Team. BSD-3-Clause.
import pytest
from execnb.minipy.inputtransformer2 import TransformerManager


@pytest.mark.parametrize('source, expected', [
    ("(a,\nb) = π.foo??", "get_ipython().run_line_magic('pinfo2', 'π.foo')\n"),
    ("%%foo arg\r\nliteral ! or % stays put\r\n", "get_ipython().run_cell_magic('foo', 'arg', 'literal ! or % stays put\\r\\n')\n"),
    ('x = """literal\n%foo\n"""\nx != "!ls"  # %foo', 'x = """literal\n%foo\n"""\nx != "!ls"  # %foo\n'),
])
def test_transform_cell(source, expected):
    assert TransformerManager().transform_cell(source) == expected
