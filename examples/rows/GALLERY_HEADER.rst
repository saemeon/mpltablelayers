Row labels
----------

Row labels from a row MultiIndex: indent steps, parent rows, title rows and empty rows. ``RowLayout.from_frame`` computes them, and a ``RowStyle`` says how they are drawn: one indented label column, title rows, or one label column per level. Pass a preset or your own as ``rows=``. Indents are in em, a multiple of the font size.
