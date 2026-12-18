"""Read periods from column labels: a `pandas.Period` or texts ("2025", "Q1")."""

from __future__ import annotations

import math
import re
from typing import Any

import pandas as pd

__all__ = ["MONTHS", "frequency", "is_filler", "parse"]

#: Month names in column labels (short and long, lower case) -> month number.
MONTHS: dict[str, int] = {
    name.lower(): number
    for number in range(1, 13)
    for name in (
        pd.Timestamp(2000, number, 1).strftime("%b"),
        pd.Timestamp(2000, number, 1).strftime("%B"),
    )
}


def is_filler(value: Any) -> bool:
    """Return whether a label is empty: None, NaN, NaT or "".

    Parameters
    ----------
    value : Any
        One label, e.g. one level of a MultiIndex key.
    """
    if value is None or value is pd.NaT:
        return True
    if isinstance(value, float):
        return math.isnan(value)
    return isinstance(value, str) and value == ""


def frequency(period: pd.Period) -> str:
    """Return the frequency letter of a period: "Y", "Q", "M", "W", "D", ...

    Parameters
    ----------
    period : pandas.Period
        The period. The old annual letter "A" is returned as "Y".
    """
    letter = period.freqstr[0]
    result = "Y" if letter == "A" else letter
    return result


def parse(label: Any) -> pd.Period | None:
    """Return the period a column label shows, or None.

    A `pandas.Period`; or texts: a year at the top and below it a quarter ("Q1"),
    a month ("Jan", "January") or nothing (the year itself). Fillers (None, NaN,
    "") at the end count as nothing. A label with a line of text above its period
    gives None.

    Parameters
    ----------
    label : Any
        The label of a column; a tuple for a MultiIndex.
    """
    labels: tuple[Any, ...] = label if isinstance(label, tuple) else (label,)
    while labels and is_filler(labels[-1]):
        labels = labels[:-1]
    if any(isinstance(v, pd.Period) for v in labels):
        # ty does not narrow a tuple by len(), so it sees the empty tuple of the loop
        result = labels[0] if len(labels) == 1 else None  # ty: ignore[index-out-of-bounds]
        return result
    texts = tuple(str(v).strip() for v in labels)
    if not texts or len(texts) > 2 or not re.fullmatch(r"\d{4}", texts[0]):
        return None
    year = int(texts[0])
    below = texts[1] if len(texts) == 2 else ""
    if below == "":
        return pd.Period(year=year, freq="Y")
    if match := re.fullmatch(r"Q([1-4])", below):
        return pd.Period(year=year, quarter=int(match.group(1)), freq="Q")
    if below.lower() in MONTHS:
        return pd.Period(year=year, month=MONTHS[below.lower()], freq="M")
    return None
