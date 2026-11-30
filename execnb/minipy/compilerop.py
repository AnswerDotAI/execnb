"""IPython's cell compiler and traceback source cache."""
# Copyright (C) 2010-2011 The IPython Development Team. BSD-3-Clause.

import ast, codeop, hashlib, linecache
from contextlib import contextmanager


def code_name(code, number=0):
    hash_digest = hashlib.sha1(code.encode("utf-8"), usedforsecurity=False).hexdigest()
    return f'<ipython-input-{number}-{hash_digest[:12]}>'


class CachingCompiler(codeop.Compile):
    def ast_parse(self, source, filename='<unknown>', symbol='exec'):
        "Parse code to an AST with the current compiler flags active."
        return compile(source, filename, symbol, self.flags | ast.PyCF_ONLY_AST, dont_inherit=True)

    def cache(self, transformed_code, number=0):
        name = code_name(transformed_code, number)
        # No mtime: linecache.checkcache() must not evict cell source.
        linecache.cache[name] = len(transformed_code), None, [line + '\n' for line in transformed_code.splitlines()], name
        return name

    @contextmanager
    def extra_flags(self, flags):
        turn_on_bits = ~self.flags & flags
        self.flags |= flags
        try: yield
        finally: self.flags &= ~turn_on_bits  # Preserve future flags set by the cell.
