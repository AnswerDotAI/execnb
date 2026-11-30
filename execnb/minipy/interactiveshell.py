"""IPython's in-process cell execution without the terminal or history manager."""
# Copyright (C) 2001 Janko Hauser; 2001-2007 Fernando Perez;
# 2008-2011 The IPython Development Team. BSD-3-Clause.

import ast, builtins, inspect, sys, traceback
from contextlib import closing, contextmanager
from dataclasses import dataclass
from types import ModuleType

from fastcore.nbio import run_cell

from .compilerop import CachingCompiler
from .display import DisplayHook, DisplayPublisher, display
from .events import EventManager
from .formatters import DisplayFormatter
from .inputtransformer2 import TransformerManager
from .magics import MagicsMixin


@dataclass
class ExecutionInfo:
    raw_cell: str
    store_history: bool
    silent: bool
    shell_futures: bool
    cell_id: str | None
    cell_meta: dict | None = None
    transformed_cell: str | None = None


@dataclass
class ExecutionResult:
    info: ExecutionInfo
    execution_count: int | None = None
    error_before_exec: BaseException | None = None
    error_in_exec: BaseException | None = None
    result: object = None

    @property
    def success(self): return self.error_before_exec is None and self.error_in_exec is None

    def raise_error(self):
        if self.error_before_exec is not None: raise self.error_before_exec
        if self.error_in_exec is not None: raise self.error_in_exec


class InteractiveShell(MagicsMixin):
    displayhook_class = DisplayHook
    ast_node_interactivity = 'last_expr'

    def __init__(self):
        self.user_module = ModuleType('__main__')
        self.user_ns = self.user_global_ns = self.user_module.__dict__
        self.user_ns.update(__builtin__=builtins, __builtins__=builtins, get_ipython=self.get_ipython)
        self.user_ns_hidden = self.user_ns.copy()
        builtins.display = display
        sys.modules[self.user_module.__name__] = self.user_module  # pickle resolves cell-defined classes by module name.
        self.execution_count = 1
        self.last_execution_result, self.last_execution_succeeded = None, True
        self.compile = CachingCompiler()
        self.input_transformer_manager = TransformerManager()
        self.input_transformers_cleanup = self.input_transformer_manager.cleanup_transforms
        self.events = EventManager(self)
        self.display_formatter = DisplayFormatter()
        self.display_pub = DisplayPublisher()
        self.displayhook = self.displayhook_class(shell=self)
        self.init_magics()

    def get_ipython(self): return self
    def transform_cell(self, raw_cell): return self.input_transformer_manager.transform_cell(raw_cell)

    @contextmanager
    def builtin_trap(self):
        missing = object()
        saved = getattr(builtins, 'get_ipython', missing)
        builtins.get_ipython = self.get_ipython
        try: yield
        finally:
            if saved is missing: del builtins.get_ipython
            else: builtins.get_ipython = saved

    def run_cell(self, raw_cell, store_history=False, silent=False, shell_futures=True, cell_id=None):
        "Run a non-suspending cell synchronously, as IPython's pseudo-sync runner does."
        with closing(run_cell(self, raw_cell, store_history, silent, shell_futures, cell_id)) as coro:
            try: coro.send(None)
            except StopIteration as exc: return exc.value
        raise RuntimeError('Cell suspended. Use await fastcore.nbio.run_cell(shell, code) for asynchronous execution.')

    def _store_result(self, result):
        self.last_execution_result, self.last_execution_succeeded = result, result.success
        return result

    async def run_cell_async(self, raw_cell, store_history=False, silent=False, shell_futures=True, *,
                             transformed_cell=None, preprocessing_exc_tuple=None, cell_id=None, cell_meta=None):
        if transformed_cell is None: raise TypeError('Pass the result of transform_cell via transformed_cell.')
        info = ExecutionInfo(raw_cell, store_history, silent, shell_futures, cell_id, cell_meta, transformed_cell)
        result = ExecutionResult(info)
        if not raw_cell or raw_cell.isspace(): return self._store_result(result)
        result.execution_count = self.execution_count
        if store_history and not silent: self.execution_count += 1

        with self.builtin_trap():
            self.events.trigger('pre_execute')
            if not silent: self.events.trigger('pre_run_cell', info)
            if preprocessing_exc_tuple is not None:
                result.error_before_exec = preprocessing_exc_tuple[1]
                self.showtraceback(preprocessing_exc_tuple)
                return self._store_result(result)
            compiler = self.compile if shell_futures else CachingCompiler()
            cell_name = compiler.cache(transformed_cell, result.execution_count)
            previous_result, previous_hook = self.displayhook.exec_result, sys.displayhook
            self.displayhook.exec_result = result
            # A nested %%capture can temporarily replace the outer cell's displayhook.
            if previous_result is None: sys.displayhook = self.displayhook
            try:
                code_ast = compiler.ast_parse(transformed_cell, cell_name)
                await self.run_ast_nodes(code_ast.body, cell_name, 'none' if silent else self.ast_node_interactivity, compiler, result)
            except (SyntaxError, OverflowError, ValueError, TypeError, MemoryError) as e:
                result.error_before_exec = e
                self.showtraceback()
            finally:
                self.displayhook.exec_result, sys.displayhook = previous_result, previous_hook
        return self._store_result(result)

    async def run_ast_nodes(self, nodelist, cell_name, interactivity, compiler, result):
        if not nodelist: return
        if interactivity == 'last_expr_or_assign':
            asg = nodelist[-1]
            target = None
            if isinstance(asg, ast.Assign) and len(asg.targets) == 1: target = asg.targets[0]
            elif isinstance(asg, (ast.AugAssign, ast.AnnAssign)): target = asg.target
            if isinstance(target, ast.Name): nodelist.append(ast.fix_missing_locations(ast.Expr(ast.Name(target.id, ast.Load()))))
            interactivity = 'last_expr'
        if interactivity == 'last_expr': interactivity = 'last' if isinstance(nodelist[-1], ast.Expr) else 'none'
        if interactivity == 'none': to_run_exec, to_run_interactive = nodelist, []
        elif interactivity == 'last': to_run_exec, to_run_interactive = nodelist[:-1], nodelist[-1:]
        elif interactivity == 'all': to_run_exec, to_run_interactive = [], nodelist
        else: raise ValueError(f'Interactivity was {interactivity!r}')

        for node, mode in [(n, 'exec') for n in to_run_exec] + [(n, 'single') for n in to_run_interactive]:
            mod = ast.Module([node], []) if mode == 'exec' else ast.Interactive([node])
            with compiler.extra_flags(ast.PyCF_ALLOW_TOP_LEVEL_AWAIT): code = compiler(mod, cell_name, mode)
            if await self.run_code(code, result, async_=bool(code.co_flags & inspect.CO_COROUTINE)): return

    async def run_code(self, code_obj, result, *, async_=False):
        try:
            if async_: await eval(code_obj, self.user_global_ns, self.user_ns)
            else: exec(code_obj, self.user_global_ns, self.user_ns)
        except BaseException as e:
            result.error_in_exec = e
            self.showtraceback()
            return True
        return False

    def showtraceback(self, exc_tuple=None):
        if exc_tuple is None: traceback.print_exc()
        else: traceback.print_exception(*exc_tuple)
