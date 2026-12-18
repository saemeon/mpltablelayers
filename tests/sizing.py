"""Give every drawn column of a table an equal share, as tests on layers assume.

Since sizes are laid out at each draw, label columns fit their texts. Tests that
compute cell positions by hand on a grid of equal columns, before and after a
resize, let the label columns share the box width as the data columns do. This
uses the private size record of the table (`_sizes.Sizes.label_cols`).
"""


def equal_columns(t):
    """Let the label columns of `t` share the box width with the other columns."""
    t.backend.sizes.label_cols = ()
