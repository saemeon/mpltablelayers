Links to charts
---------------

``sel.add_row_axes()`` puts an axes over cells whose x positions are the column centres: ``x = i`` is the centre of the i-th column, so a line or bars line up with the cells. ``sel.add_column_axes()`` does the same for the rows on y, the first row on top. ``sel.add_color_key(colors)`` draws a swatch beside each cell in the colours of a chart's lines or bars, and ``sel.add_connection(xy, ax)`` draws a line from a cell to a data point of another axes, or with ``sel.add_connection(other_sel)`` to the cells of another table. All of them follow the cells when the figure changes size.
