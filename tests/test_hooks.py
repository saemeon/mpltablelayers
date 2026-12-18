"""Tests for the layout hooks of the back-end tables."""

import matplotlib
import matplotlib.pyplot as plt
import pytest

from mpltablelayers import _hooks

matplotlib.use("Agg")


def test_a_table_that_does_not_run_hooks_raises():
    # a plain matplotlib table never calls run_hooks, so its callbacks would not run
    fig, ax = plt.subplots()
    table = ax.table(cellText=[["1"]])
    with pytest.raises(TypeError, match="does not run layout hooks"):
        _hooks.on_layout(table, lambda: None)
    plt.close(fig)
