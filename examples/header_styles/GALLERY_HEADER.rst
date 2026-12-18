Header styles
-------------

A ``HeaderStyle`` says how a multi-level header is drawn: spans, rules, boxes, vertical lines, alignment and bold levels. The ``HeaderLayout`` says what is drawn: the levels and spans from the columns. Each rule, box, line and span text is a plain matplotlib artist on a selection's ``transform``, so it follows the cells when the table or the figure changes size.
