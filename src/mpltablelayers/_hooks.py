"""One layout hook per matplotlib or blume table.

A table places its cells in ``_update_positions``. `on_layout` runs callbacks right
after it, and adds an invisible artist that lays the table out before anything else
in the axes draws, so elements placed from the cells never draw a frame late.
"""

from __future__ import annotations

from collections.abc import Callable

from matplotlib.artist import Artist

_HOOKS = "_mtl_layout_hooks"


class _LayoutTrigger(Artist):
    """Run a table's layout first when its axes draws."""

    zorder = float("-inf")

    def __init__(self, table) -> None:
        super().__init__()
        self._table = table
        self.set_in_layout(False)

    def draw(self, renderer) -> None:
        if self._table.get_visible():
            self._table._update_positions(renderer)


def on_layout(table, func: Callable[[], None]) -> None:
    """Run `func` each time `table` has placed its cells."""
    hooks = getattr(table, _HOOKS, None)
    if hooks is None:
        hooks = []
        setattr(table, _HOOKS, hooks)
        if not getattr(type(table), "_mtl_runs_hooks", False):
            _wrap_instance(table, hooks)
        if table.axes is not None:
            table.axes.add_artist(_LayoutTrigger(table))
    hooks.append(func)


def run_hooks(table) -> None:
    """Run the callbacks of `table`; for table classes that call it themselves."""
    for func in getattr(table, _HOOKS, ()):
        func()


def _wrap_instance(table, hooks: list) -> None:
    update = table._update_positions

    def _update_positions(renderer):
        update(renderer)
        for func in hooks:
            func()

    table._update_positions = _update_positions
