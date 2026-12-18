A first table
-------------

``mtl.table`` draws a pandas DataFrame on a matplotlib axes and returns a ``Table``. Keywords set the header and row styles (``header=``, ``rows=``), the display text of each column (``formats=``) and the font size; the rest goes to the back end. Each part that mpltablelayers adds is a plain matplotlib artist, listed in ``t.artists``.
