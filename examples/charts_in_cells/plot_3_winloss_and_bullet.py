"""
Win/loss strips and bullet charts
=================================

``cell_winloss`` draws one bar per result: up for a win, down for a loss, none for
a draw. ``cell_bullet`` draws a bar against a target mark, over grey ranges from
poor to good. With ``t.plot``, each draws one chart per row.

The table shows a made-up five-a-side league: the last ten results of each team
(+1 a win, -1 a loss, 0 a draw) and its points against the points the team set
as its season goal.
"""

# %%
import matplotlib.pyplot as plt
import pandas as pd

import mpltablelayers as mtl

league = pd.DataFrame(
    {
        "Pts": [24, 21, 17, 14, 11, 7],
        "Last 10": [
            [1, 1, 0, 1, 1, -1, 1, 1, 0, 1],
            [1, -1, 1, 1, 0, 1, 1, -1, 1, 0],
            [0, 1, -1, 1, 1, -1, 0, 1, -1, 1],
            [-1, 1, 0, -1, 1, 1, -1, 0, -1, 1],
            [-1, -1, 1, 0, -1, 1, -1, 0, 1, -1],
            [-1, 0, -1, -1, 1, -1, -1, 0, -1, -1],
        ],
        # (points, season goal) per team
        "Goal": [(24, 22), (21, 24), (17, 15), (14, 18), (11, 12), (7, 10)],
    },
    index=["Rovers", "Comets", "Harriers", "Otters", "Pilots", "Wanderers"],
)

fig, ax = plt.subplots(figsize=(6, 4.2))
ax.axis("off")
t = mtl.table(league, ax=ax, bbox=(0, 0, 1, 1), fontsize=11, edges="open")
_ = t.header[0].rule("below")
_ = t.header[0, ["Last 10", "Goal"]].set(ha="center")

_ = t.plot(
    "Last 10", mtl.cell_winloss, pad=(-6, -6), color="#4a7ab5", loss_color="#c0504d"
)
_ = t.plot("Goal", mtl.cell_bullet, pad=(-6, -7), ranges=(10, 20, 30), color="#4a7ab5")

_ = plt.tight_layout()
