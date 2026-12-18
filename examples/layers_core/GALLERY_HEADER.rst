Layers on a table
-----------------

A layer puts one plain matplotlib artist on the cells of a selection, with the selection's ``transform``. Five base layers (``PatchLayer``, ``PathLayer``, ``TextLayer``, ``AxesLayer``, ``LinkLayer``) and ``map_cells`` build every configuration in this section: shade, span, outlines, rules, heat colouring, notes and annotations. Without a ``zorder``, a patch or line sits above the cell fills and below the cell texts.
