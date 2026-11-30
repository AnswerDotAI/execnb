# Adapted from IPython/tests/test_process.py (BSD-3-Clause).
import sys
import pytest


def test_system(ip, tmp_path):
    script = tmp_path/'output.py'
    script.write_text("import sys; print('on stdout',end=''); print('on stderr',end='',file=sys.stderr)")
    ip.system(f'"{sys.executable}" "{script}"')
    assert ip.user_ns['_exit_code'] == 0
    out = ip.getoutput(f'"{sys.executable}" "{script}"').s
    assert out in ('on stderron stdout','on stdouton stderr')


def test_system_quotes(ip):
    ip.system(f'"{sys.executable}" -c "import sys"')
    assert ip.user_ns['_exit_code'] == 0


@pytest.mark.parametrize('code', ['"print (1)"', "'print (1)'", """'print ("1")'"""])
def test_getoutput_quoted(ip, code):
    assert ip.getoutput(f'"{sys.executable}" -c {code}').s == '1'

