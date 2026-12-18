Headers
-------

Multi-level column headers. A ``HeaderStyle`` says how the header is drawn: spans, rules, boxes, vertical lines, alignment and bold levels; pass a preset or your own as ``header=``. A ``HeaderLayout`` says what is drawn: ``HeaderLayout.from_columns`` computes the levels and spans from flat columns of periods, timestamps, intervals or split texts, with break rules; pass it as ``header_layout=``. Each rule, box and span text is a plain matplotlib artist on a selection's ``transform``.
