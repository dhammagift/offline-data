# Rules for the translation files

## Nothing is dropped (owner, 2026-12-09)

A line or a word of a translator's text is never left out of our files, and neither is a line or a word of a Pali
edition. When an import or an alignment cannot place a line exactly on its segment, the line goes next to the line
before it in the translator's own order (or onto the nearest segment), verbatim, and the case is reported; it is never
dropped because it "does not fit".

Only what is not the translation of the text may stay out, and only when it is named in the commit: the translator's
notes and the commentary he interleaves (kept apart where we can), page headings and navigation of a website.

Every import ends with a word count: the translator's words in the source == the words in our files (notes named
above apart). An import that does not add up is not committed.
