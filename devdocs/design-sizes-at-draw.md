# Design note: sizes in points at draw

Status: approved by the owner, 2026-12-18: F1, G1, A1, P1, no `row_height=` keyword, and for L both L1 and L2 (a `label_width=` keyword in em and `set(width=)` on the label column, one implementation).

Roadmap item "Sizes in points at draw" (Release 0.2). Wrapper points 1, 2, 9 and 14; the ideas `label_width=` and "column widths in em"; the `set(height=)` base after `align_below`; the pad of title texts.

Sources, read on 2026-12-18: `_table.py`, `_backend.py`, `_styles.py`, `_cellprops.py`, `align.py`, `devdocs/design-selection-set.md`, `devdocs/memory.md`; matplotlib 3.11 `table.py` (`_update_positions`, `_do_cell_alignment`, `_approx_text_height`, `_auto_set_font_size`, `scale`); blume `table.py` (`Cell.auto_set_font_size`, `_get_horizontal_pad`, `_update_positions`); plottable `table.py` (`_get_column_widths`, `_init_rows`).

## 1. Facts today (measured)

Probe: a 2 × 2 frame with a long row label, figure 6 × 4 in, axes off. Heights and widths in points, read after a draw (a probe script, not committed).

| Case | Row height | Widths (label, data, data) | After figure height 4 → 2 in | After axes height → 0.3 |
|---|---|---|---|---|
| auto font size | 12 | 112, 112, 112 | rows 6 | rows 2.3, font 4 pt |
| `fontsize=11` | 12 | 137, 112, 112 (table 25 pt wider than the axes) | rows 6 | rows 2.3 |
| `fontsize=11, bbox=(0,0,1,1)` | 74 | 137, 99, 99 | rows 37; at width 3 in: 137, 15, 15 | rows 14 |

1. **Row heights are axes fractions fixed at build.** `build` gives each cell `_approx_text_height()`: 1.2 × `Table.FONTSIZE` (10 pt, not the table's font size) as a fraction of the axes height at build. So a row is 12 pt whatever `fontsize` is, and it scales with every later change of the axes height (point 14).
2. **Column widths are 1/n of the axes width**, label columns counted in (point 1). With a fixed font size, `_fit_label_columns` widens the label columns at each draw, only up (point 2), so the table grows past the axes. With a `bbox` it squeezes the data columns instead: at 3 in, the data columns are 15 pt wide.
3. **matplotlib positions the cells itself after our sizes.** `_update_positions` runs the auto column widths, the auto font size, `_do_cell_alignment`, then either scales all cells to fill `bbox` or places the grid by `loc` in the axes. Our `_HookedTable._update_positions` already runs code before it (`_fit_label_columns`) and after it (layout hooks).
4. **The auto font size reads widths only.** matplotlib's `Cell.auto_set_font_size` shrinks the font until the text fits the cell width. blume's also checks the height, and with a `bbox` it first grows the font.
5. **Several sizes are fixed at build or set from cells.** `_widen_labels` (`RowStyle.label_space`, em) adds an axes fraction at build. `set_row_height` reads the base row height from a cell, which `align_below` has changed. `align_below` and `align_beside` read all sizes in inches once, when called.
6. **Pads are fractions of a width.** `Cell.PAD` is 0.1 of the cell width (blume: 0.7 em). A left-aligned `SpanText` takes the `PAD` of its first cell, a fraction of that cell's width, so a title pad changes with the width of the label column. (Corrected in phase 2: an earlier draft said a fraction of the whole span.)
7. **plottable** sizes in data units: column widths are relative (`ColumnDefinition(width=)`), each row is 1 high, and the axes limits are set once. Its rows fill the axes, as with a `bbox`.
8. **Gallery use.** 35 examples. `bbox=` is in about 44 table calls (33 times `(0, 0, 1, 1)`); most table calls pass `fontsize=` (10 or 11). `set(height=…)` 7 times, `align_below`/`align_beside` 8 times.

## 2. What the table fills

**Option F (open).**
- **F1, keep matplotlib's two modes (proposal).** With `bbox`, the table fills that box: rows keep their ratios and stretch to its height, columns fill its width. Without `bbox`, the table has its own height (the sum of its row heights in points), placed by `loc` in the axes; its width is the axes width. Reason: 33 gallery calls use `bbox=(0, 0, 1, 1)` to fill a panel, and matplotlib users know these modes. Point 14 holds without `bbox`; with `bbox`, rows follow the box by request.
- F2, own size always. `bbox` gives only the width and the top edge; rows never stretch. Point 14 holds in all cases, but a table no longer fills a panel, and the 33 gallery figures get empty space at the bottom.
- F3, F1 plus a height-free box: `bbox=(x, y, w, None)` fills the width and keeps the own height, top at `y`. Only if the wrapper needs a box width with rows in points; not proposed unless the owner says the wrapper does.

## 3. Unit model

One record per table holds the sizes: the base row height, a factor per set row (today `Table._row_heights`, moved here as the one source), a width per fixed column, the label space. The back end turns it into cell sizes at each layout, before matplotlib positions the cells (fact 3).

**em** below is the table's base font size: `fontsize` if given, else matplotlib's `Table.FONTSIZE` (10 pt). It is not the font size after the auto shrink. Reason: the auto font size depends on the widths, so widths in a shrinking em would loop; with the base size, rows and widths do not change when the auto font size shrinks, as today.

### Heights
- **Base row height: 1.2 em.** Without `fontsize` this is 12 pt, as today. With `fontsize=11` it is 13.2 pt (today 12 pt).
- `set(height=f)` stays a multiple of the base row height (decided in the `Selection.set` design, option H1).
- **Multi-line rows grow (point 9).** A row's height is the larger of its set height (or the base) and the base plus the extra height of its tallest text: the text's height minus the height of one line in the same font, measured at the draw. So a one-line row is unchanged, a two-line row at 11 pt grows by one line spacing (about 1.2 em), and mathtext counts too. The wrapper's factor 1 + 0.75 × (lines − 1) is a fixed guess; the measured height fits any font and line spacing.

**Option G (open): a set height on a row with taller texts.**
- G1, the larger one wins (proposal): `set(height=1.4)` on a header with two-line labels never clips them.
- G2, the set height wins: exact control, texts may spill.

### Widths (points 1 and 2)
At each layout, in this order:
1. A column with a set width (`set(width=w)`, new, in em) keeps it. It stays fixed on resize.
2. Label columns without a set width fit their texts, at the base font size, and grow or shrink at each draw (point 2). `RowStyle.label_space` (em) is added here, at each draw, not once at build.
3. Data and empty columns without a set width share the rest of the box width equally (point 1). Empty columns stay as narrow as today, relative to a data column.
4. With a fixed font size, a data column never gets less than its texts need; the table then grows past the box. With the auto font size, the font shrinks instead (fact 4).

`set(width=)` acts on whole columns, as `height` acts on whole rows; it replaces today's `NotImplementedError`. A user's `t.artist.auto_set_column_width` still wins: matplotlib applies it after our widths.

**Option L (open): how to fix the label width.**
- L1, `set(width=)` on the label column, e.g. `t.cells[:, 0].set(width=8)` (proposal). One mechanism for all columns; no new name.
- L2, also a keyword `mtl.table(..., label_width=8)`. Easier to find, but a second way to do the same.

**Option A (open): label columns under the auto font size.** Today they fit only with a fixed font size.
- A1, they fit their texts at the base font size too (proposal). One rule for both modes. The data columns get narrower, so the auto font may shrink more: changes the default `mtl.table(df)` output.
- A2, they keep an equal share, as today. No change without `fontsize`; two rules.

### Pads
**Option P (open): unit of `pad`.**
- P1, `pad` in em of the cell's font size (proposal): `set(pad=0.5)`, `HeaderStyle(pad=0.5)`. A pad then stays the same when a column changes width. Unset, a cell keeps its back end's pad (matplotlib 0.1 of the width, blume 0.7 em), so default output does not change. A hard cut of the meaning of a given `pad` (alpha): CHANGELOG "Changed".
- P2, `pad` stays a fraction of the cell width; only span texts change (P1's fix below). No break, but pads still change with widths.

With either option, a `SpanText` takes the pad of its first or last cell in display units, so a pad in em reaches it unchanged (fact 6).

## 4. Other parts

- **`bbox=`**: as option F. Rows keep their ratios inside the box, so a set height or a two-line row keeps its share.
- **`fontsize` auto**: unchanged except option A; rows and widths in em use the base size, so they do not follow the shrink.
- **`align_below` / `align_beside`**: they read row heights and label widths from the size record at each draw, in points, instead of once in inches. So `set(height=)` or a longer label after the call takes effect, and `set_row_height` no longer reads its base from a cell that `align_below` moved. Data columns stay on the axis values. Drawn output at the time of the call is the same.
- **blume**: same model; blume keeps its own auto font size (it can grow the font with a `bbox`) and its own default pad.
- **plottable**: unchanged. It places its own cells (fact 7); `set(height=)` and `set(width=)` raise `NotImplementedError` as now.
- **Layers, cell axes, span texts**: no change. They follow the cells through the layout hook.

## 5. New public names

- `Selection.set(width=)`: column width in em (section 3).
- None else with L1. With L2, `label_width=` on `table`. A `row_height=` keyword on `table` (base row height in em) only if the owner wants it; `t.cells[:, :].set(height=f)` scales all rows today.

## 6. What changes in drawn output

To be checked image by image in phase 2; expected:
1. `fontsize` given, no `bbox`: rows 1.2 em (13.2 pt at 11 pt) instead of 12 pt; the table no longer grows past the axes on the right.
2. `fontsize` given, with `bbox`: label columns as wide as their texts (also narrower than 1/n), data columns share the rest. Row heights unchanged (the box sets them).
3. No `fontsize` (option A1): label columns fit their texts; data columns narrower; the font may be smaller.
4. Rows with line breaks are taller; within a `bbox` they take a larger share.
5. Title texts and other span texts: unchanged without a set `pad`; with one, the pad is in em (option P1).
6. `pad` given (option P1): pads in em; the one `set(pad=0.02)` in the gallery gets an em value.
7. After a resize or an axes height change without `bbox`: rows keep their points (point 14).

## 7. Tests (phase 2, written first and seen failing)

Expected values by hand:
- No `bbox`, `fontsize=11`: each row is 13.2 pt after a draw; after `fig.set_size_inches(6, 2)` and after `ax.set_position` with a third of the height, still 13.2 pt. Checked on rendered pixels: the row rules of an edged table at the expected pixel rows.
- `bbox=(0, 0, 1, 1)`: rows fill the axes height before and after a resize; a row with `set(height=2)` is twice a plain row.
- Data columns: label width plus n equal data widths equals the box width; after a resize the label width is unchanged in points.
- Label fit shrinks: a frame whose long label is replaced by a short one gets a narrower label column at the next draw.
- `set(width=8)` at `fontsize=10`: 80 pt before and after a resize.
- Two-line label: its row is the base plus one line height of the font; one-line rows unchanged.
- `align_below`, then `set(height=1.4)` on the header: header row 1.4 × base in points.
- Title text with `ha="left"`: its left edge is at the cell pad in pixels, independent of the table width.
- blume: the height and width tests; plottable: `set(width=)` raises.

## 8. Open questions for the owner

1. F: keep matplotlib's two modes, `bbox` fills and no `bbox` keeps rows in points (F1, proposed), or own size always (F2)? Does the wrapper need F3?
2. G: on a row with taller texts, the larger height wins (G1, proposed) or the set height (G2)?
3. L: label width through `set(width=)` only (L1, proposed), or also `label_width=` (L2)?
4. A: label columns fit their texts under the auto font size too (A1, proposed; changes default output), or keep an equal share (A2)?
5. P: `pad` in em (P1, proposed; hard cut of its meaning), or a fraction of the width (P2)?
6. A `row_height=` keyword on `table` for the base row height: wanted now?
