# Design: resultados_entregados

`resultados_entregados` writes the monthly delivery email that Ciencia de Datos sends to Fede. It
reads the Zenodo community, groups the month's versions by report, and writes one HTML page whose
body is pasted into the mail client. The email is the deliverable: a person reviews it, copies it,
writes the subject, and sends it. The tool owns everything up to that copy and nothing after it.

`DESIGN.md` owns the mechanism and ordering. The observable outcomes live in the fixture tests under
`tests/`, which are not written yet; there are no spec files. The status table below is the index:
every row is a block of this document, and every block is planned because no implementation artifact
exists.

## Status

| Block | Status | Evidence |
| --- | --- | --- |
| Command surface | planned | no artifact yet |
| Zenodo query | planned | no artifact yet |
| Grouping and ordering | planned | no artifact yet |
| Bullet rendering | planned | no artifact yet |
| Email template | planned | no artifact yet |
| Warnings | planned | no artifact yet |
| Verification | planned | no artifact yet |
| Packaging and modules | planned | no artifact yet |

## Command surface

One invocation writes one month's email. `make` builds the previous calendar month; `make MES=2025-09`
builds the month named by the argument.

```text
make
make MES=2025-09
```

The argument is `YYYY-MM` with a zero-padded month; `2025-9` is a usage mistake. The previous month is
the calendar month before the day of the run, so a run on 8 December 2026 builds November 2026 and a
run on 5 January builds December of the previous year.

The output is `salida/YYYY-MM.html`, opened with `xdg-open` when the page is written. If opening fails,
the path goes to standard output and the run still succeeds; the file, not the browser, is the
result. `salida/` is ignored by git because the page is a draft that a person copies and discards.

Exit status separates the three endings: 0 when the page is written, with or without warnings; 1 when
the month has no reports or the query fails; 2 when the argument is malformed.

Why: the default month is the only one a monthly ritual needs, and naming it explicitly is the whole
of the correction path. A file on disk is inspectable before it is pasted, survives a mail client
mistake, and makes the run reproducible.

## Zenodo query

The month comes from one query against the community catalog:

```text
GET https://zenodo.org/api/communities/islasgeci/records
    ?q=publication_date:[YYYY-MM-01 TO YYYY-MM-LAST]
    &allversions=true
    &sort=mostrecent
    &size=25
    &page=N
```

Pages are read until the hits counter is exhausted. The request is anonymous: the token is not read,
required, or reported.

`allversions=true` is not optional. Without it the catalog returns one row per report — its latest
version — so a report delivered twice in a month shows once, an older version disappears from a past
month when a new one is published, and a report published at the end of the month vanishes from the
list that was built the day before. That behavior produced the September email that omitted the
4 September and 26 September reports; it is the reason this tool exists.

Two filters apply to the hits, in this order:

1. `metadata.resource_type.type` must be `publication`.
2. `metadata.resource_type.subtype` must be `report`.

Anything left out by the second filter is reported as a warning, never silently dropped. Datasets are
excluded by the first filter and need no warning: the community publishes them beside the reports,
they were never part of this email, and counting them as omissions would train the reader to ignore
the warnings.

The month is decided by `metadata.publication_date`, never by `created`. Publication dates are
backdatable — the community holds a July 2025 dataset created in January 2026 — and the delivery date
is the field the team fills on purpose, so it is also the field a reader can check against the record.

Why: one request shape, no credentials, and a filter that mirrors the checklist's `Publication>Report`
rule. The tool reads the same catalog the team reads by hand, so a discrepancy is a bug in one of
them, not a difference of sources.

## Grouping and ordering

Hits are grouped by `conceptrecid`: one concept is one report, and its hits in the month are that
report's deliveries. The email has one bullet per concept, never one per version.

Each group keeps:

- The publication dates of its versions in the month, ascending.
- The version with the highest publication date, which supplies the title.
- Every version's record id, which supplies the delivery link.

The titles of two versions in the same month usually differ, because the title carries the data range
and the range grows with each delivery: Guadalupe's 7 August version ends "al 3 de agosto de 2025" and
its 19 August version ends "al 17 de agosto de 2025". The bullet shows the title of the last delivery,
because the email announces what is new and how far it reaches; the earlier date keeps its own link,
so the earlier coverage is one click away.

The title is copied whole. The trailing range is part of the title, not metadata to strip: stripping
it would make the bullet shorter and would also make the same report read differently in the months
where it has a range and the months where it does not.

Bullets are ordered by the group's first delivery date in the month, ascending. Ties break on the
title. A chronological list narrates the month as it happened, needs no configuration, and moves a
report to the top the month it is first delivered — which is the month the reader cares about.

Why: the concept is the unit a person recognizes as a report, and the version is the unit a person
opens. Grouping by concept is what lets one line carry "entregado el 2 y 30 de julio" without
repeating the title.

## Bullet rendering

Each bullet is one list item: the title as text, then the delivery clause in parentheses.

```html
<li>Resumen de esfuerzos y capturas en el proyecto de erradicación de gato feral en Isla Socorro de
mayo de 2014 a junio de 2025 (entregado el <a href="https://doi.org/10.5281/zenodo.15793358">2</a> y
<a href="https://doi.org/10.5281/zenodo.16617047">30</a> de julio)</li>
```

The clause names the dates in Spanish and links each day number to that version's DOI:

- One delivery: `entregado el <a>22</a> de septiembre`.
- Two: `entregado el <a>2</a> y <a>30</a> de julio`.
- Three or more: `entregado el <a>8</a>, <a>15</a> y <a>18</a> de julio`.

The month name appears once, at the end of the clause, and comes from the month being built, not from
the record titles. The title is never a link: the bullet's link is the delivery, and a title link
would compete with it for the same click.

Why: the reader opens the version that was delivered on a given date, which is the version DOI, not
the concept DOI. The day number, not the whole clause, is the link target so the sentence stays
readable when copied as plain text and the pointer still lands on a specific day.

## Email template

The page is `plantilla.html`, a UTF-8 HTML document with two placeholders: one for the month name in
the intro and one for the list items. The fixed prose lives in the file, in plain semantic HTML with
no CSS, no classes, and no timestamps:

```text
Hola Fede:

Espero que estés muy bien.

Los resultados que Ciencia de Datos entregó durante {mes} fueron:
{lista}

Que tengas un excelente día.

Saludos y un abrazo,
Evaristo
```

The closing line is a default, not a decision: changing it means editing the template, which is a
text edit with a visible diff and no code change. No subject is generated; the mail client's subject
field is the person's.

Why: the mail client pastes rich text, so plain semantic markup — paragraphs, an unordered list, and
anchors — survives the copy with its bullets and links. CSS would be dropped or mangled, and a subject
line inside the body would be pasted as a first paragraph someone has to delete.

## Warnings

Warnings go to standard error, never into the page, and never change the exit status:

- A report with more than one version in the month, with its versions listed.
- A report whose versions in the month carry different titles, naming the title that was used.
- A publication in the month whose subtype is not `report`, with its subtype.
- A closing reminder to link the email in each published record, which is the checklist's delivery
  email field.

A month with no reports is not a warning: it is a failure with exit 1 and no file, because an empty
email is not a valid outcome and a missing file is easier to notice than an empty list.

Why: the warnings exist for the class of mistake this tool was built against — a report that is
published but missing from the email. They inform the person who is about to send the page; they do
not second-guess the checklist, block a send, or turn a normal month with two versions into an
interruption.

## Verification

Three months are the golden set: July, August, and September 2025. The raw API responses are stored
as `tests/data/2025-07.json`, `2025-08.json`, and `2025-09.json`, captured once with `allversions=true`,
and the tests render each month from the fixture without touching the network.

The expected pages are `tests/expected/2025-07.html`, `2025-08.html`, and `2025-09.html`, compared
byte for byte. Determinism comes from the template having no timestamps and the ordering rules having
no ties left open.

- July expects five bullets — Socorro, Diferencias, Pico, Guadalupe, madrigueras — with the delivery
  dates of the sent email: 2 and 30, 8 and 15 and 18, 15 and 18, 23, and 24.
- August expects two bullets, Guadalupe on 7 and 19, Socorro on 14 and 27.
- September expects six bullets: the four that were sent, plus "Progreso hacia la erradicación de
  gato feral en las islas Guadalupe y Socorro hasta agosto 2025" on 4 September and the pico de masa
  version on 26 September. The fixture keeps the sent email's omission visible as a diff.

A fourth test, `make canario`, is the only one that reaches the network: it queries the current month
and fails if the shape of the response no longer matches the fixtures' fields. It is run by hand
before a release, not as part of the default suite, because the live catalog changes underneath it —
backdated records and new versions move past months.

Why: the fixtures pin the two properties that were wrong in practice — completeness and grouping —
and do it offline and in milliseconds. The canary catches the one thing fixtures cannot: Zenodo
renaming a field or changing how `allversions` behaves.

## Packaging and modules

The project is a Python package with a `pyproject.toml` and a `src/` layout. The runtime dependencies
are the standard library and `requests`. The development dependency is `pytest`. The `Makefile`
carries the default target, `pruebas`, and `canario`.

- `src/resultados_entregados/zenodo.py`: build the query, page through the results, and return the
  hits as plain records.
- `src/resultados_entregados/reportes.py`: filter by resource type, group by concept, choose titles,
  and order the groups.
- `src/resultados_entregados/correo.py`: format the dates in Spanish and render the template.
- `src/resultados_entregados/cli.py`: parse the month, compose the stages, write `salida/`, open it,
  and report warnings and exit status.

`cli.py` owns no date logic and no HTML: every rule above is testable by importing a module.

Why: the stages fail differently — a network error, a filter that drops a report, a grouping that
picks the wrong title — and each deserves its own test. The layout is the one the team's other
repositories use, so the commands feel the same here.

## Decisions and rejected alternatives

- **All reports of the month, not a curated list.** The omission of a published report is the failure
  this tool exists to prevent, so the default must be inclusion. Rejected: a selection step each
  month, which reintroduces the manual decision that failed; an exclusion file, which hides a rule
  nobody reviews; reporting only established products, which misses a new report in its first month.
- **Read the catalog with `allversions=true`.** The default view returns one row per report and hides
  the deliveries the email is about. Rejected: querying each concept's versions, which needs the
  concept list first; relying on the web view, which is what produced the incomplete September email.
- **Anonymous access.** Restricted records expose their metadata, so the token buys nothing. Rejected:
  a required token, which adds an expiring secret and a new failure mode; an optional token, which
  adds a second path to maintain and test.
- **Group versions by concept, one bullet per report.** The report is what the reader recognizes and
  the version is what they open. Rejected: one bullet per version, which repeats the title; one
  bullet per concept with the first title of the month, which announces old coverage.
- **The last title of the month.** The bullet must say how far the data reaches after the month's
  last delivery. Rejected: the first title of the month, which is stale exactly when the email says
  something new; the newest title at run time, which breaks the reconstruction of a past month.
- **Keep the range inside the title.** The range is title text, and the same report should not lose a
  clause in one month and keep it in another. Rejected: stripping the range, which shortens the line
  but makes the title a different string from the record's.
- **Chronological order by first delivery.** The list narrates the month and needs no configuration.
  Rejected: alphabetical order, which scatters related reports; a configured product order, which is
  one more list to maintain; order by the concept's age, whose rule is invisible to the reader.
- **Date links point to the version DOI.** The delivered artifact is the version. Rejected: the
  concept DOI, which lands on the newest version and not on the day the reader clicked.
- **Fixed prose in an HTML template, no subject, no CSS.** The body is pasted, so it must survive a
  rich-text copy without cleanup. Rejected: text in Python, which mixes presentation into the code;
  a subject in the body, which must be deleted after pasting; inline styles, which the mail client
  drops anyway.
- **Warnings, never a block.** The checklist has fields a person may fix after sending, and stopping
  the run would not fix them. Rejected: blocking on the full checklist, which turns a reminder into an
  obstacle; silence, which is what let the omission happen.
- **Fixture tests plus a manual canary.** The live catalog rewrites past months. Rejected: live tests,
  which break when a record is backdated; fixtures alone, which cannot notice a change in the API.
- **A page on disk opened in the browser, not the clipboard.** Copying rendered HTML is what preserves
  the links, and the file is a reviewable draft. Rejected: raw HTML on standard output, which pastes
  as code; writing to the clipboard, which depends on the session type and hides the result.
