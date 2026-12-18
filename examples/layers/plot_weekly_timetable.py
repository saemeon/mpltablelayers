"""
Weekly timetable
================

``span`` draws one cell over a block of cells, so a course of two or three hours
fills one box with one label. The table itself is a grid of empty cells: one row
per hour, one column per day. The spans cover only empty cells, so no value is
hidden below them. ``t.loc[first:last, day]`` selects the hours of a course,
both ends included, as a label slice in pandas.

The courses of a made-up community centre fill the week.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

days = ["Mon", "Tue", "Wed", "Thu", "Fri"]
hours = [f"{h:02d}:00" for h in range(9, 17)]
grid = pd.DataFrame("", index=hours, columns=days)

# (day, first and last hour slot, course, kind); a slot is the hour from its label
courses = [
    ("Mon", "09:00", "10:00", "Yoga", "move"),
    ("Mon", "13:00", "15:00", "Pottery", "make"),
    ("Tue", "10:00", "11:00", "Chess club", "learn"),
    ("Tue", "14:00", "16:00", "Choir", "make"),
    ("Wed", "09:00", "11:00", "Pottery", "make"),
    ("Wed", "15:00", "16:00", "Yoga", "move"),
    ("Thu", "11:00", "13:00", "Spanish", "learn"),
    ("Thu", "14:00", "15:00", "Chess club", "learn"),
    ("Fri", "09:00", "10:00", "Yoga", "move"),
    ("Fri", "12:00", "16:00", "Repair café", "make"),
]
looks = {
    "move": {"facecolor": "#4a7ab5", "color": "white"},
    "make": {"facecolor": "#e3eef8", "color": "0.15"},
    "learn": {"facecolor": "#c0504d", "color": "white"},
}

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(grid, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, cellLoc="center")
_ = t.cells[:, :].set(edgecolor="0.85")
_ = t.labels[:].set(va="top")

for day, first, last, course, kind in courses:
    _ = t.loc[first:last, day].span(
        course, edgecolor="white", linewidth=2, fontsize=10, **looks[kind]
    )

_ = plt.tight_layout()
