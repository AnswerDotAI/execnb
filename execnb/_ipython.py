"""Captured execution on the installed IPython shell."""
import sys
from fastcore.imports import in_notebook
from IPython.core.displayhook import DisplayHook
from IPython.core.error import StdinNotImplementedError, UsageError
from IPython.core.interactiveshell import InteractiveShell
from IPython.utils.capture import capture_output
from traitlets.config import Config
from .shell import _CaptureShell, _CustDisplayHook


class _IPythonDisplayHook(_CustDisplayHook, DisplayHook):
    def log_output(self, data):
        if self.shell.history_manager.enabled: super().log_output(data)


class IPythonCaptureShell(_CaptureShell, InteractiveShell):
    displayhook_class = _IPythonDisplayHook
    _capture = staticmethod(capture_output)
    _usage_error = UsageError
    _stdin_error = StdinNotImplementedError

    def __init__(self, path, mpl_format, history, timeout, *, cache_size=None):
        cfg = Config()
        if not history: cfg.HistoryManager.hist_file = ':memory:'
        if cache_size is not None: cfg.InteractiveShell.cache_size = cache_size
        super().__init__(config=cfg)
        self.history_manager.enabled = history
        old = InteractiveShell._instance
        if not in_notebook() and (old is None or isinstance(old, IPythonCaptureShell)):
            if old is not None and (plt := sys.modules.get('matplotlib.pyplot')): plt.uninstall_repl_displayhook()
            InteractiveShell._instance = self
        self._start(path, mpl_format, timeout)

    def showsyntaxerror(self, *args, **kwargs):
        r = self.displayhook.exec_result
        if r is not None and r.success: return super().showsyntaxerror(*args, **kwargs)

    def _enable_inline(self, fmt):
        from matplotlib_inline.backend_inline import set_matplotlib_formats
        self.enable_matplotlib('inline')
        set_matplotlib_formats(fmt)
