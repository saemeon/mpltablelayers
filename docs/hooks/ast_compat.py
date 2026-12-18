"""Restore ``ast.Str`` for mkdocs-gallery on Python 3.14 and later.

mkdocs-gallery 0.10.4 reads module docstrings with ``ast.Str`` and ``.s``.
Python 3.14 removed both; this hook adds them back before the plugin runs.
"""

import ast

if not hasattr(ast, "Str"):

    class _StrMeta(type):
        def __instancecheck__(cls, obj):
            return isinstance(obj, ast.Constant) and isinstance(obj.value, str)

    class Str(metaclass=_StrMeta):
        pass

    ast.Str = Str
    ast.Constant.s = property(lambda self: self.value)
