"""Selected plain-script cases from IPython/tests/test_run.py."""
# Copyright (c) IPython Development Team. BSD-3-Clause.
import builtins, sys
from contextlib import closing
import pytest
from execnb.minipy.magics import UsageError
from execnb.shell import CaptureShell


def test_run_second(ip, tmp_path):
    script, empty = tmp_path/'first.py', tmp_path/'second.py'
    (tmp_path/'run_local_helper.py').write_text('value = 1')
    script.write_bytes(b"# coding: latin-1\nimport __main__\nfrom run_local_helper import value\n"
                       b"script_file, main_name = __file__, __name__\nclass C: pass\n"
                       b"def f(): return value, C(), 'caf\xe9'\nassert __main__.C is C\n"
                       b"assert 'interactive_only' not in globals()")
    empty.write_text('')
    ip.user_ns.update(interactive_only=2, __file__='notebook')
    argv, main, path = sys.argv, sys.modules['__main__'], sys.path.copy()
    try:
        ip.run_line_magic('run', f'"{script.with_suffix("")}"')
        ip.run_line_magic('run', f'"{empty}"')
        value, instance, word = ip.user_ns['f']()
        assert (value, type(instance), word) == (1, ip.user_ns['C'], 'café')
        assert (ip.user_ns['main_name'], ip.user_ns['script_file'], ip.user_ns['__file__']) == ('__main__', str(script), 'notebook')
        script.write_text(f"""fresh = 'C' not in globals()
for i in range(5): get_ipython().run_line_magic('run', {str(empty)!r})
value = i""")
        ip.run_line_magic('run', f'"{script}"')
        assert ip.user_ns['fresh'] and ip.user_ns['f'].__globals__['value'] == 4
        assert ip.user_ns['__builtins__'] is builtins and sys.argv is argv and sys.modules['__main__'] is main and sys.path == path
    finally: sys.modules.pop('run_local_helper', None)


def test_run_i_and_quoted_glob(tmp_path, monkeypatch):
    script = tmp_path/'show argv.py'
    script.write_text("import sys\ntotal += 1\nargs = sys.argv.copy()\nfile_seen = __file__")
    monkeypatch.chdir(tmp_path)
    for name in ('foo.txt', 'bar.txt'): (tmp_path/name).touch()
    with closing(CaptureShell(mpl_format=None)) as ip:
        ip.run('total = 3\n%run -i "show argv.py" *.txt -x 3')
        args = ip.user_ns['args']
        assert args[0] == 'show argv.py' and sorted(args[1:-2]) == ['bar.txt','foo.txt'] and args[-2:] == ['-x','3']
        ip.run('%run -i "show argv.py" "*.txt" "two words"')
        assert ip.user_ns['args'][1:] == ['*.txt','two words'] and ip.user_ns['total'] == 5
        assert ip.user_ns['file_seen'] == ip.user_ns['__file__'] == 'show argv.py'


def test_run_repeated_glob(ip, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path/'args.py').write_text('import sys\nargs = sys.argv[1:]')
    ip.run_line_magic('run', 'args.py *.py "*.py"')
    assert ip.user_ns['args'] == ['args.py', '*.py']


def test_run_script_error(ip, tmp_path, capsys):
    script = tmp_path/'oops.py'
    script.write_text("before = 4\nraise ValueError('from script')")
    with closing(CaptureShell(mpl_format=None)) as shell:
        argv, main, path = sys.argv, sys.modules['__main__'], sys.path.copy()
        text = shell.run_text(f'%run "{script}"\nbefore + 1')
        assert shell.exc is None and shell.result == 5 and 'ValueError: from script' in text and script.name in text
        assert sys.argv is argv and sys.modules['__main__'] is main and sys.path == path
        script.write_text('if :')
        assert 'SyntaxError' in shell.run_text(f'%run "{script}"\n42') and shell.result == 42 and shell.exc is None
    for code in (0, 2):
        script.write_text(f"import sys\nsys.exit({code})")
        ip.run_line_magic('run', f'"{script}"')
        assert capsys.readouterr().err == ('SystemExit: 2\n' if code else '')


def test_run_mode(ip):
    with pytest.raises(UsageError, match='option -m'): ip.run_line_magic('run', '-m package')
    with pytest.raises(UsageError, match=r'execnb\[ipython\]'): ip.run_line_magic('run', 'notebook.ipynb')
