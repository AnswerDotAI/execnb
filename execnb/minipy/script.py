"""Plain Python scripts from IPython's %run, safe_execfile and argument helpers."""
# Copyright (c) IPython Development Team. BSD-3-Clause.
import builtins, glob, os, shlex, sys, warnings
from contextlib import suppress
from pathlib import Path
from types import ModuleType


if os.name == 'nt':
    from ctypes import POINTER, byref, c_int, windll
    from ctypes.wintypes import HLOCAL, LPCWSTR

    _split = windll.shell32.CommandLineToArgvW
    _split.argtypes, _split.restype = [LPCWSTR, POINTER(c_int)], POINTER(LPCWSTR)
    _free = windll.kernel32.LocalFree
    _free.argtypes, _free.restype = [HLOCAL], HLOCAL

    def _native_argv(line):
        if not line.strip(): return []
        count = c_int()
        tokens = _split(line.lstrip(), byref(count))
        try: return tokens[:count.value]
        finally: _free(tokens)
else: _native_argv = shlex.split


def arg_split(line):
    """Split magic arguments, retaining quotes and any unfinished final token."""
    lex = shlex.shlex(line, posix=False)
    lex.whitespace_split, lex.commenters = True, ''
    out = []
    try:
        for token in lex: out.append(token)
    except ValueError: out.append(lex.token)
    return out


def script_argv(line):
    args = _native_argv(line)
    raw = arg_split(line)
    if len(raw) != len(args): raw = [''] * len(args)
    return [(arg, "'" in token or '"' in token) for arg,token in zip(args,raw)]


def _unescape_glob(arg):
    def unescape(s):
        for ch in '*[]!?': s = s.replace('\\'+ch, ch)
        return s
    return '\\'.join(map(unescape, arg.split('\\\\'))) if os.name == 'posix' else arg


def _safe_execfile(shell, path, ns):
    path = path.resolve()
    try: code = path.read_bytes()
    except OSError:
        warnings.warn(f'Could not open file <{path}> for safe execution.')
        return
    directory = str(path.parent)
    added = directory not in sys.path
    if added: sys.path.insert(0, directory)
    try:
        with shell.builtin_trap(): exec(compile(code, str(path), 'exec'), ns)
    except SystemExit as e:
        if e.code: shell.showtraceback((type(e), e, None))
    except BaseException as e: shell.showtraceback((type(e), e, e.__traceback__.tb_next))
    finally:
        if added:
            with suppress(ValueError): sys.path.remove(directory)


def run_script(shell, tokens, interactive):
    (filename,_), *args = tokens
    filename = os.path.expanduser(filename)
    if not os.path.isfile(filename):
        if not filename.endswith('.py') and os.path.isfile(filename+'.py'): filename += '.py'
        else: raise OSError(f'File `{filename!r}` not found.')
    argv = [filename]
    for arg,quoted in args:
        expanded = os.path.expanduser(arg)
        if quoted: argv.append(expanded)
        else: argv.extend(glob.glob(expanded) or [_unescape_glob(expanded)])

    path = Path(filename)
    if interactive:
        mod, old_name = shell.user_module, shell.user_ns['__name__']
        mod.__name__, mod.__file__ = '__main__', filename
    else:
        key = os.path.abspath(filename)
        mod = shell._main_mod_cache.get(key)
        if mod is None: mod = shell._main_mod_cache[key] = ModuleType('__main__')
        else:
            mod.__dict__.clear()
            mod.__name__ = '__main__'
        mod.__file__ = key

    old_argv, old_main = sys.argv, sys.modules['__main__']
    sys.argv, sys.modules['__main__'] = argv, mod
    try:
        ns = mod.__dict__
        _safe_execfile(shell, path, ns)
        if interactive: ns['__name__'] = old_name
        else:
            ns.pop('__name__', None)
            shell.user_ns.update((k,v) for k,v in ns.items() if k != '__file__')
    finally:
        shell.user_ns['__builtins__'] = builtins
        sys.argv, sys.modules['__main__'] = old_argv, old_main
        if '__mp_main__' in sys.modules: sys.modules['__mp_main__'] = old_main
