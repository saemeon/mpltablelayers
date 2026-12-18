# Import a pandas Styler

If you already style a DataFrame with pandas' `Styler` (`df.style`), `mtl.table` can draw it. This is an import route for existing styles. For a new table, select cells and set their look on the table itself: `t.loc[...]`, `where`, layers and `Selection.set` (see the [gallery](auto_examples/index.rst)).

pandas needs jinja2 for `df.style`. Install it with the `styler` extra:

```bash
pip install "mpltablelayers[styler]"
```

## What it reads

`mtl.table(styler)` draws what `read_styler` reads, and applies the cell styles through `Selection.set`:

- the CSS that the Styler computes (`apply`, `map`, `set_properties`, `map_index`, `highlight_*`), for these properties only: `background-color` and `background` (the cell fill), `font-weight` (bold from 600), `font-style`, `color` and `text-align`;
- the formatted texts of `format`, and the label texts of `format_index` and `relabel_index`;
- the rows and columns that `hide` hides: the table leaves them out.

The data stays the Styler's data: `t.loc[...].values` gives the numbers, not the texts. `formats=` in `mtl.table` wins over the Styler's formats for the columns it names.

## What it leaves out

- Any other CSS property, e.g. `font-size`, borders, or the gradient of `Styler.bar`. The table warns once per property and lists it in `StyledTable.left_out`.
- Captions, tooltips, table-wide styles (`set_table_styles`) and HTML attributes: they are not read, and there is no warning.
- A Styler that hides some levels of the index or header but not all raises an error.

`read_styler` uses private attributes of the Styler; a test guards them. Its API is on the [API page](api.md), and the [Styler example](auto_examples/styler/plot_0_draw_styler.rst) draws one.
