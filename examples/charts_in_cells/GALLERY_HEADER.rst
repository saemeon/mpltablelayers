Charts in cells
---------------

``sel.add_axes()`` puts a plain matplotlib axes over one cell or a span of cells; the axes follows the cells when the table or the figure changes size. ``t.plot(col, fn)`` puts one axes over each body cell of a column and calls ``fn(ax, value)`` with the cell's value, with a shared scale by default. ``cell_bar``, ``cell_sparkline``, ``cell_dot`` and ``cell_range`` are ready-made plot functions; any function of an axes and a value works.
