Layout core: cells as coordinates
---------------------------------

Every selection of a table (``t.loc``, ``t.iloc``, ``t.cells``, ``t.header``, ``t.labels``) has a ``transform``: (0, 0) is the bottom left and (1, 1) the top right of the selected cells, as ``ax.transAxes`` is for an axes. Any matplotlib artist placed with it rides on the cells and follows them when the table or the figure changes size.
