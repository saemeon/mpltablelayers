"""Pin pandas' behaviour of ``pd.col`` expressions that selections rely on.

Each test states one fact from `devdocs/memory.md` ("pd.col"). If pandas changes
it, the test fails and the selection code needs a look.
"""

import numpy as np
import pandas as pd
import pytest

pytestmark = pytest.mark.skipif(
    not hasattr(pd, "col"), reason="pd.col needs pandas 3 (Python 3.11 or later)"
)

DATA = pd.DataFrame(
    {
        "Q3": [5, 12, 8, np.nan],
        "Q4": [11, 3, 20, 7],
        "name": ["Apple pie", "Bread", "Cake", "Apple tart"],
    },
    index=["a", "b", "c", "d"],
)
MULTI = pd.DataFrame({("2025", "H1"): [1, 5], ("2025", "H2"): [4, 2]}, index=["x", "y"])


def test_expression_is_a_public_type():
    from pandas.api.typing import Expression

    assert isinstance(pd.col("Q4") > 10, Expression)


def test_expression_defeats_duck_typing():
    # so isinstance must come before any callable or attribute test
    expr = pd.col("Q4") > 10
    assert callable(expr)
    assert bool(expr) is True
    assert hasattr(expr, "no_such_name")
    assert type(expr(DATA)).__name__ == "Expression"  # calling does not evaluate


def test_eval_expression_is_what_loc_uses():
    # private pandas API that _select.pdcol._evaluate calls
    expr = pd.col("Q4") > 10
    value = expr._eval_expression(DATA)
    assert value.tolist() == [True, False, True, False]
    assert DATA.loc[expr].index.tolist() == ["a", "c"]


def test_col_reads_only_columns_and_getitem():
    # _select.pdcol._Names stands in for the frame with only these two members
    class Names:
        columns = ("Q4",)

        def __getitem__(self, name):
            return DATA[name]

    value = (pd.col("Q4") > 10)._eval_expression(Names())
    assert value.tolist() == [True, False, True, False]


@pytest.mark.parametrize(
    ("expr", "rows"),
    [
        # lambdas, so the module collects on pandas 2 too
        (lambda: pd.col("Q4") - pd.col("Q3") > 0, ["a", "c"]),  # NaN - x: False
        (lambda: (pd.col("Q4") > 5) & ~(pd.col("Q3") > 10), ["a", "c", "d"]),
        (lambda: pd.col("name").isin(["Bread", "Cake"]), ["b", "c"]),
        (lambda: pd.col("name").str.contains("Apple"), ["a", "d"]),
        (lambda: pd.col("Q4") == pd.col("Q4").max(), ["c"]),
        (lambda: pd.col("Q3").isna(), ["d"]),
        (lambda: pd.col("Q3") > 6, ["b", "c"]),  # NaN compares False
    ],
)
def test_loc_row_condition(expr, rows):
    assert DATA.loc[expr()].index.tolist() == rows


def test_loc_rejects_expression_in_column_position():
    with pytest.raises(pd.errors.IndexingError):
        DATA.loc[:, pd.col("Q4") > 10]


def test_iloc_rejects_expression():
    with pytest.raises(ValueError, match="iLocation based boolean indexing"):
        DATA.iloc[pd.col("Q4") > 10]


def test_missing_column_raises():
    with pytest.raises(ValueError, match="Column 'Q9' not found"):
        DATA.loc[pd.col("Q9") > 1]


def test_multiindex_full_key_is_a_row_condition():
    assert MULTI.loc[pd.col(("2025", "H1")) > 2].index.tolist() == ["y"]


def test_multiindex_top_level_gives_a_frame():
    value = (pd.col("2025") > 2)._eval_expression(MULTI)
    assert isinstance(value, pd.DataFrame)
    with pytest.raises(ValueError, match="multidimensional key"):
        MULTI.loc[pd.col("2025") > 2]


def test_multiindex_top_level_in_where_fails_silently():
    # the reason Selection.where raises here
    result = MULTI.where(pd.col("2025") > 2)
    assert result.isna().all().all()
