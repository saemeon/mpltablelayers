Placement
---------

Three selectors find cells on a drawn table, as pandas has them: ``t.loc`` takes data labels (labels, tuples of a MultiIndex, slices, lists, boolean masks), ``t.iloc`` takes data positions, and ``t.cells`` takes drawn positions, header rows, label columns and inserted rows included. Title rows and empty rows do not shift ``loc`` and ``iloc``; they shift ``cells``. Each example marks a selection with a plain matplotlib patch on ``sel.transform``.
