"""Captured execution on the built-in minipy shell."""
from .minipy.display import DisplayHook, capture_output
from .minipy.interactiveshell import InteractiveShell
from .minipy.magics import UsageError
from .shell import _CaptureShell, _CustDisplayHook


class _MiniDisplayHook(_CustDisplayHook, DisplayHook): pass


class MiniCaptureShell(_CaptureShell, InteractiveShell):
    displayhook_class = _MiniDisplayHook
    _usage_error = UsageError

    def __init__(self, path, mpl_format, history, timeout):
        if history: raise ValueError("history=True needs the IPython backend")
        super().__init__()
        self._start(path, mpl_format, timeout)

    def _capture(self, stdout, stderr): return capture_output(stdout, stderr, shell=self)

    def _enable_inline(self, fmt):
        from .minipy.inline import configure_inline_support
        configure_inline_support(self, fmt)
