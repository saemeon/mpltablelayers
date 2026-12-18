# Design note: `Selection.set`

Status: approved by the owner, 2026-12-18, with the proposed option for every open choice.

Roadmap item "Selection.set" (Release 0.2). Owner decision (2026-12-18): one general public method for cell properties, not a keyword per need; `HeaderStyle`, `RowStyle` and the Styler route apply their settings through it. Two items wait for it: "Header style options" and "Title row options".

Sources, read on 2026-12-18: `grid.py`, `_styles.py`, `_styled.py`, `styler.py`, `_backend.py`, `_table.py`; matplotlib 3.11 `Cell._set_text_position`, `Table._do_cell_alignment`, `Table._auto_set_font_size`, `Table._approx_text_height`; plottable `cell.py`.

## 1. What the wrapper had to do (the need)

A house-style wrapper on 0.1.1 set these by reaching into cells:
- header row height (1.4 × the row height) and `va="bottom"` on the header texts;
- an edge width on the cell edges;
- title text position: flush left and top, found by gid `mtl-title-text`;
- hide header or label texts (an idea on the roadmap).

## 2. Facts that shape the design

1. **Span texts are not cell texts.** A header label over several columns (`span="spancell"`) and a title text are plain `Text` artists on a selection's transform (`_styles._span_text`). The cells under them have empty texts. So a text property set on the cells alone does not reach them. Today the row style sets title text properties on the span text by hand (`_split_props`).
2. **matplotlib's `Cell` ignores `va`.** `Cell._set_text_position` puts the text at the vertical centre of the cell at each draw, whatever its vertical alignment. A cell created by matplotlib has `va="center"`; blume's cell sets `"center_baseline"` at each draw. So `va` needs our own `_set_text_position` (we already subclass both cells: `_BackFillCell`, `_BlumeCell`).
3. **Row heights are per row, set per cell.** `_do_cell_alignment` gives each row the largest height of its cells. A height on part of a row makes cells of different heights in one row; the drawn row then has gaps. So a height must act on whole rows.
4. **Heights are axes fractions, fixed at build.** `build` sets each cell to `_approx_text_height()` (1.2 × `Table.FONTSIZE` (10 pt), as a fraction of the axes height at build). The later item "Sizes in points at draw" changes this to a length laid out at each draw.
5. **The auto font size overwrites every cell's font size at each draw** (`_auto_set_font_size` sets one size on all cells). A per-cell `fontsize` survives only with a fixed font size.
6. **plottable** cells are its own `TableCell`s: a `rectangle_patch` and a `text` artist, placed once in data coordinates. No `visible_edges`, no padding, no layout hook of its own.

## 3. Signature

```python
sel.set(**props) -> Selection
```

- Keyword arguments only, as `Artist.set`. matplotlib's aliases work (`fc`, `ec`, `lw`, `ls`, `ha`, `va`, `fontsize`/`size`, `fontweight`/`weight`, ...), normalised with `cbook.normalize_kwargs` against `Patch` and `Text`.
- Returns the selection, so calls chain: `t.header[0, :].set(fontweight="bold").shade(facecolor="0.9")`. `Artist.set` returns a list of setter results, which has no use here.
- An unknown key raises `AttributeError`, as `Artist.set` does (`"Selection.set() got an unexpected keyword argument 'foo'"`). Nothing is set if a key is unknown (check all keys first).
- Method only, no `mtl.set` function: the function = method rule goes from function to method; `mtl.set` would also read as the builtin. `tests/test_public_api.py` needs no exception.
- An empty selection sets nothing and does not raise (a mask may select no cell).

## 4. Keys and where they go

Each key goes to one place: the cell (its patch), its text, or the row layout. Span texts (fact 1) count as the text of every cell they cover.

| Key | Goes to | Notes |
|---|---|---|
| `facecolor`, `edgecolor`, `linewidth`, `linestyle`, `fill`, `hatch` | cell patch | `linewidth` is the edge width (wrapper point 5). |
| `visible_edges` | cell | `"closed"`, `"open"`, `"horizontal"`, `"vertical"` or a substring of `"BRTL"`, as matplotlib. Fill stays (the back end draws fills). |
| `pad` | cell | Horizontal text padding, a fraction of the cell width (matplotlib's `Cell.PAD`). |
| `height` | row layout | See section 5. Acts on every selected row as a whole. |
| `ha`, `va` | text | `va` needs our `_set_text_position` (section 6). |
| `color`, `fontsize`, `fontweight`, `fontstyle`, `fontfamily`, `rotation`, `visible`, `alpha`, `text`, ... | text | Any `Text` property. `visible=False` hides the text and keeps the cell: this covers "hide header or label texts". `text` replaces the string. |
| `width` | – | Not in this item. Raises with a pointer to "Sizes in points at draw". |

Keys that `Patch` and `Text` both have go to the text: `color`, `alpha`, `visible`, `zorder`, `clip_on`, `gid`, `label`. Reason: in a table, "colour" and "hide" mean the text; the fill has `facecolor`, and the fill is drawn by one artist for all cells, so a cell's `alpha` or `zorder` would not act alone anyway.

**Option K (open): how to name the two groups.**
- K1, flat keys with the routing above (proposal). Short, one vocabulary with `Artist.set`; the routing table is the cost, and a key on both artists has one fixed meaning.
- K2, two dicts: `set(cell={...}, text={...})`, as matplotlib's `Table` had `cellText`/`cellColours`. No ambiguity, but longer, and every call needs to know which group a key is in.
- K3, K1 plus prefixed escapes for the shared keys (`cell_alpha`, `cell_visible`). Only if a real need comes up; not now.

## 5. Height

The wrapper sets the header to 1.4 rows; `RowStyle.empty_row_height` is already a factor of the body row height. The later item lays out sizes in points at each draw; this item does not build that.

**Option H (open): unit of `height`.**
- H1, a multiple of the table's default row height: `height=1.4` (proposal). Same unit as `empty_row_height` and the wrapper; no unit to convert; a row keeps its share when the later item puts the default row height in points or em. Set at once: today, `height=f` sets each cell of the row to `f × default`, where default is the height `build` gave (fact 4).
- H2, points: `height=18`. Absolute, as `fontsize` and `linewidth`. Needs a conversion at each draw (points to axes fraction), which is the core of the later item; doing it for set rows only now means two layouts until that item lands.
- H3, em of the cell's font size. The unit of `RowStyle` lengths (owner, 2026-12-18). With the auto font size, the font size changes at each draw, so a row height in em would also change at each draw; that needs the later item's layout too.

With any option, the table records the height of each set row (`Table._row_heights: dict[int, float]`, drawn row → value), so the later item re-applies it at each draw instead of reading cell heights back. Setting a height twice keeps the last value.

## 6. Vertical alignment and text position

- **Cell texts**: `_BackFillCell` and `_BlumeCell` get a `_set_text_position` that reads the text's `va`: `"top"` places the text's top a vertical pad below the cell's top, `"bottom"` its bottom a vertical pad above the cell's bottom, `"center"`/`"center_baseline"`/`"baseline"` at the centre (as today). `ha` stays as matplotlib does it (with `PAD`).
- **Vertical pad**: a fixed 0.25 em of the text's font size, not a key yet. Reason: the wrapper needs only top and bottom alignment; a `ypad` key can come with "Title row options" if the owner wants it there.
- **Span texts**: they get the same rule. Each span text keeps its anchor selection and reads its own `ha`, `va` and the pad at each layout (one `on_layout` callback per span text, as `_follow_fontsize` is now), so `set(ha="left", va="top")` on title rows moves the title text flush left and up (wrapper point 11) without a gid.
- Blume's cell sets `"center_baseline"` at each draw; ours keeps the `va` the user gave, with `"center_baseline"` as the default of a blume cell.

## 7. Span texts

The table keeps a registry of span texts: `Table._span_texts: dict[Cell, list[Text]]`, every drawn cell a span text covers → that text. `set` collects the span texts of all selected cells, each once, and sets the text keys on them too. So:
- `t.header[0, :].set(fontweight="bold")` makes the spanning labels bold;
- `t.titles().set(color="0.3")` (or `t.rows[...]` on title rows) reaches the title texts;
- a selection of one column under a span reaches the span's text. Reason: the text belongs to each cell it covers; a rule "only the first cell" would make `t.header[0, "2025"]` miss the label above "2025" if the column is not the first of the span.

`_follow_fontsize` stays: a span text takes the cell's font size at each layout, unless `fontsize` was set on it (then it keeps the set size).

## 8. Back ends

- **matplotlib and blume**: every key of section 4.
- **plottable**: patch keys go to `cell.rectangle_patch`, text keys to `cell.text` (plottable's `TextCell`). `height`, `va`, `pad` and `visible_edges` raise `NotImplementedError` ("plottable places its own cells; set this with plottable's ColumnDefinition"). Reason: plottable places cells once, in data coordinates, with its own row heights; we would have to re-place its cells.

## 9. Recording and re-applying

**Option R (open).**
- R1, apply at once; record only what a later layout must re-apply: row heights (section 5), `va`/`ha` of span texts (read at each layout anyway), a set `fontsize` of span texts (proposal). Like `Artist.set`: a later direct change through the cell API wins, and nothing replays.
- R2, record every call in order on the table (`Table._settings: list[tuple[positions, props]]`) and replay all at each layout. A later relayout or a restyle can never lose a setting; but each draw sets every property again, a direct `cell.set_*` by the user is undone at the next draw, and the cost grows with the calls.
- R3, record every call, replay only when the table is rebuilt. Nothing rebuilds a table today, so the record would have no use until it does; it could feed an export later.

Note on the auto font size (section 2, fact 5): with R1, `set(fontsize=...)` on cells has no lasting effect while the auto font size is on. Proposal: `set(fontsize=...)` on a table with the auto font size warns once and says to pass `fontsize=` to `mtl.table`. Alternative: it turns the auto font size off for the whole table (matplotlib's `auto_set_font_size(False)`); that is a table-wide side effect of a cell call, so not proposed.

## 10. Order of calls

One path, in this order inside `mtl.table`, then the user:

1. back end builds the cells;
2. `HeaderStyle` (span texts are made and registered first, then `set` on the header rows);
3. `RowStyle` (label alignment, indent, bold parents, title rows, empty-row heights);
4. Styler (cell CSS; it wins over the styles, as CSS on a cell is more specific);
5. `formats` (texts only);
6. user calls of `set`, in call order; the last call wins.

Indent stays a transform (`EmOffset`), not a `set` key: it is a row-style rule, and `set(ha=...)` must not undo it.

## 11. Styles and the Styler through `set`

- `_draw_header`: `t.cells[0:n_levels, :].set(visible_edges="")`; per level `set(ha=style.align_of(level))`; bold levels `set(fontweight="bold")`; `pad` → `set(pad=...)`. `_span_text` no longer takes `bold`; it registers the text, and the `set` call reaches it.
- `_draw_rows`: label columns `set(ha="left")`; parents `set(fontweight="bold")`; title rows `set(**style.title_props)` replaces `_split_props` (cell and text keys both route through `set`, title span text included); empty rows `set(height=style.empty_row_height)`.
- `_styled._set`: builds one dict per cell (`facecolor`, `fontweight`, `fontstyle`, `color`, `ha`) and calls `t.cells[row, col].set(**props)`. Change: CSS on a header cell under a span now reaches the span text (today it sets the empty cell text below it). That is a fix; CHANGELOG "Fixed".
- Gids (`mtl-title-text`, `mtl-span-text`) stay, so the wrapper keeps working, but the docs show `set`.

## 12. Tests (phase 2, written first and seen failing)

Expected values by hand, not from the code:
- `t.cells[0, :].set(height=1.4)`: drawn row 0 is 1.4 × a body row; every cell of row 0 has that height; the body rows keep theirs.
- `va="top"` / `"bottom"`: the text's window extent top (bottom) is 0.25 em from the cell's top (bottom), in pixels after a draw; also on blume.
- `linewidth=2`, `visible_edges="B"`: the cell reports them; the fill is still drawn (pixel under the cell).
- span text: `t.header[0, <one column under a span>].set(color="red")` turns the span text red; title rows `set(ha="left", va="top")` places the title text at the left pad and the top pad.
- `visible=False` on header cells hides their texts and span texts, and keeps fills and edges.
- unknown key raises `AttributeError` and sets nothing; `width` raises.
- plottable: `facecolor` and `color` reach `rectangle_patch` and `text`; `height` raises `NotImplementedError`.
- regression: the gallery output of the existing header and row examples does not change (styles through `set` give the same artists' properties as before).

## 13. Open questions for the owner

1. K: flat keys with fixed routing (K1, proposed) or two dicts (K2)?
2. H: `height` as a multiple of the default row height (H1, proposed), in points (H2) or in em (H3)?
3. R: apply at once and record only layout-dependent settings (R1, proposed), or record and replay all (R2)?
4. `set(fontsize=...)` with the auto font size on: warn (proposed) or turn the auto font size off for the table?
5. Vertical pad for `va="top"`/`"bottom"`: a fixed 0.25 em now (proposed), or a `ypad` key in this item?
