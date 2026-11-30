# ADR 003 · Executive PDF renderer

Status: accepted for Phase 4 server-side reports.

Use pinned `fpdf2` in the FastAPI service. It lays out wrapped text, paginated tables and native
vector graphics without a running Chromium process or a separate HTML/CSS rendering service.
WeasyPrint would introduce native text-layout dependencies, while Playwright print-to-PDF would
require Chromium in the backend runtime or an additional service. An HTML/CSS-based engine may
be reconsidered if report templates need to share layout with the web interface.

The renderer consumes the same governed aggregate and evidence as Excel. It produces a summary,
an optional count chart and group table, filters, coverage, and repeated snapshot-date footers.
The first template uses standard PDF fonts. Unsupported glyphs are replaced with a question
mark in the PDF. Full Unicode fidelity requires an approved embedded font. Map images require
the browser-only snapshot flow. That flow validates and re-encodes the PNG in memory and
adds a dedicated page with source context and demo labelling.

The export store handles expiring signatures, session ownership, and download audit events for
both formats. The renderer receives an internally generated output path and does not fetch
external URLs.

References: [fpdf2 tables](https://py-pdf.github.io/fpdf2/Tables.html) and
[font and Unicode support](https://py-pdf.github.io/fpdf2/Unicode.html).
