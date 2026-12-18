Layers on a table
-----------------

A layer puts one plain matplotlib artist on the cells of a selection, with the selection's ``transform``, so it follows the cells. Five base layers (``PatchLayer``, ``PathLayer``, ``TextLayer``, ``AxesLayer``, ``LinkLayer``) and ``map_cells`` build every configuration in this section: shade, span, outlines, rules, heat colouring, data bars and icons, brackets and badges, footnotes, notes and annotations. Without a ``zorder``, a patch or line sits above the cell fills and below the cell texts. The same layers work on blume and plottable tables: see "Other table back ends".
