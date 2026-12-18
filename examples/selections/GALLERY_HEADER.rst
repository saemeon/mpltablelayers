Selections
----------

Three selectors find cells on a drawn table, as pandas has them: ``t.loc`` takes data labels (labels, tuples of a MultiIndex, slices, lists, boolean masks, functions of the data and ``pd.col`` expressions), ``t.iloc`` takes data positions, and ``t.cells`` takes drawn positions, header rows, label columns and inserted rows included. ``t.rows``, ``t.header`` and ``t.labels`` select whole rows, header cells and row labels, and ``where`` keeps the selected cells that meet a condition. Every selection has a ``transform``: (0, 0) is the bottom left and (1, 1) the top right of the selected cells, as ``ax.transAxes`` is for an axes. Any matplotlib artist placed with it rides on the cells and follows them when the table or the figure changes size.
