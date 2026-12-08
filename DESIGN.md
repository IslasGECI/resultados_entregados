# Design: resultados_entregados

`resultados_entregados` writes the monthly email that Ciencia de Datos sends to Fede. The command
reads the Zenodo community, keeps the reports published in the month, groups their versions, and
writes one HTML page whose body is pasted into the mail client. The page is the deliverable: a
person opens it, copies it, writes the subject, and sends it. The command owns everything up to that
copy and nothing after it.

`DESIGN.md` owns the mechanism and ordering. The caller's view is in `DOCS.md`, and the observable
outcomes are the acceptance criteria in `tests/test_acceptance_*.py`, which carry their Given, When,
Then scenario in the docstring. There are no spec files and no qed: the acceptance suite is the
contract.

The status table is the index. A row is `built` only while every automated evidence item passes.

## Status

| Block | Status | Evidence |
| --- | --- | --- |
| Command surface | built | `tests/test_acceptance_genera_correo.py` |
| Catalog reading | built | `tests/test_zenodo.py` |
| Grouping and ordering | built | `tests/test_reportes.py` |
| Bullet rendering | built | `tests/test_correo.py`, `tests/test_acceptance_genera_correo.py` |
| Email template | built | `tests/test_correo.py::test_el_render_sustituye_el_mes_y_la_lista` |
| Warnings | built | `tests/test_acceptance_avisa.py` |
| Verification | built | `tests/test_acceptance_genera_correo.py` |
| Images and compose | planned | manual: `docker compose run --rm develop make acceptance` |
| Continuous integration | planned | no artifact yet |

## Command surface

One invocation writes one month's email:

```text
resultados --mes 2025-09
resultados --mes 2025-09 --fuente tests/data/2025-09.json
```

`--mes` takes `YYYY-MM` with a zero-padded month and defaults to the previous calendar month, read
from the container clock. Both images set `TZ=America/Tijuana`, so a run on the first day of a month
does not slip into the previous one. A value that does not match the pattern is a usage mistake: the
command prints the expected form and exits 2.

The output is `salida/YYYY-MM.html`, relative to the working directory, which compose mounts at
`/workdir`. The path goes to standard output. The command never opens a browser: it runs inside a
container, and the file is already on the host through the volume.

Exit status separates three endings: 0 when the page is written, with or without warnings; 1 when
the month has no reports or the catalog cannot be read; 2 when an argument is malformed.

Why: one command, one page, one month. The explicit month is the correction path, and the default
keeps the monthly ritual to a single invocation.

## Catalog reading

The month comes from one query against the community catalog:

```text
GET https://zenodo.org/api/communities/islasgeci/records
    ?q=publication_date:[YYYY-MM-01 TO YYYY-MM-LAST]
    &allversions=true
    &sort=mostrecent
    &size=25
    &page=N
```

Pages are read until `hits.total` is covered. The request is anonymous: no token is read, required,
or reported.

`allversions=true` is not optional. Without it the catalog returns one row per report — its latest
version — so a report delivered twice in a month shows once, and an older delivery disappears from a
past month when a newer version is published. That behavior produced the September email that
omitted the reports of 4 and 26 September.

`--fuente` replaces the request with a saved response, so a month can be reproduced after the
catalog has moved on. The file holds the response body as Zenodo returned it: a `hits` object with
`total` and `hits`.

The month is decided by `metadata.publication_date`, never by `created`. Publication dates are
backdatable — the community holds a July 2025 dataset created in January 2026 — and the delivery
date is the field the team fills on purpose.

Why: one request shape, no credentials, and a filter that matches the checklist's
`Publication>Report` rule. The command reads the same catalog the team reads by hand, so a
discrepancy is a bug in one of them, not a difference of sources.

## Grouping and ordering

Hits are grouped by `conceptrecid`: one concept is one report, and its hits in the month are that
report's deliveries. The email has one bullet per concept, never one per version.

Each group keeps:

- The versions published in the month, ordered by date, then by version number, then by record id.
- The last of those versions, which supplies the title.
- One delivery per distinct date, each linked to the version published that day.

The titles of two versions in the same month usually differ, because the title carries the data
range and the range grows with each delivery. The bullet shows the title of the last delivery; the
earlier date keeps its own link, so the earlier coverage is one click away.

When two versions share a date, the later version supplies the link and the date appears once. The
email names 18 July once, not twice.

Bullets are ordered by the group's first delivery date in the month, ascending; ties break on the
title. A chronological list narrates the month as it happened and needs no configuration.

Why: the concept is the unit a person recognizes as a report, and the version is the unit a person
opens. Grouping by concept is what lets one line carry two dates without repeating the title.

## Bullet rendering

Each bullet is one list item: the title as text, then the delivery clause in parentheses.

```html
<li>Resumen de esfuerzos y capturas en el proyecto de erradicación de gato feral en Isla Socorro de
mayo de 2014 a junio de 2025 (entregado el
<a href="https://doi.org/10.5281/zenodo.15793358">2 de julio</a> y
<a href="https://doi.org/10.5281/zenodo.16617047">30 de julio</a>)</li>
```

The clause names the dates in Spanish and links each date to that version's DOI:

- One delivery: `entregado el <a>22 de septiembre</a>`.
- Two: `entregado el <a>2 de julio</a> y <a>30 de julio</a>`.
- Three or more: `entregado el <a>8 de julio</a>, <a>15 de julio</a> y <a>18 de julio</a>`.

Each link carries its own date, month included, so every anchor reads as a date on its own. The
title is never a link: the bullet's link is the delivery.

The bullet continues on a second line with the change of the last version. The description supplies
it when it opens with Agregamos or En esta versión, because those reports record the delta there.
Otherwise the notes supply it, stripped of the version prefix and of a trailing delivery email line.
An empty result leaves the second line out.

Why: the reader opens the version delivered on a given date, which is the version DOI, not the
concept DOI. The second line says what changed without opening the record, and it reuses the text
the versioning checklist already demands. Linking the whole date, not the clause, keeps each anchor
self-contained when copied as plain text.

## Email template

The page is `resultados_entregados/plantilla.html`, a UTF-8 HTML document with three placeholders:
the month name for the title, the linked month for the introduction, and the list items. The fixed
prose lives in the file, in plain semantic HTML with one inline rule on the body, no classes, and no
timestamps:

```text
Hola Fede:

Espero que estés muy bien.

Los resultados que Ciencia de Datos entregó durante {mes_enlazado} fueron:
{lista}

Que tengas un excelente día.

Saludos y un abrazo,
Evaristo
```

The linked month points to the community search for that month: publications only, every version,
from the first to the last day. The title keeps the plain month, because a link inside a title is
noise. The URL is built from the same month the command already reads, so the link can never name a
different month than the list.

The closing line is a default, not a decision: changing it means editing the template, which is a
text edit with a visible diff and no code change. No subject is generated.

Why: the mail client pastes rich text, so paragraphs, an unordered list, and anchors survive the
copy. A stylesheet would be dropped or mangled, and a subject line inside the body would be pasted
as a first paragraph someone has to delete. The one inline rule survives the paste and sets the
body face. The month link is the audit trail: the reader opens the catalog list and checks every
delivery of the month at once.

## Warnings

Warnings go to standard error, never into the page, and never change the exit status:

- A report with more than one version in the month, with its versions listed.
- A report whose versions in the month carry different titles, naming the title that was used.
- A publication in the month whose subtype is not `report`, with its subtype.
- A closing reminder to link the email in each published record, which is the checklist's delivery
  email field.

Datasets are excluded without a warning: the community publishes them beside the reports, and
counting them as omissions would train the reader to ignore the warnings.

A month with no reports is not a warning: it is a failure with exit 1 and no file, because an empty
email is not a valid outcome and a missing file is easier to notice than an empty list.

Why: the warnings exist for the class of mistake the command was built against — a report that is
published but missing from the email. They inform the person about to send the page; they do not
block the send or turn a normal month with two versions into an interruption.

## Verification

Three months are the golden set: July, August, and September 2025. Their catalog responses are
saved as `tests/data/2025-07.json`, `2025-08.json`, and `2025-09.json`, captured once with
`allversions=true`, and the tests render each month from the file without touching the network.

The acceptance criteria assert what the reader sees: the number of list items, their order, the
titles, the year-free dates, the link targets, the exit status, and the warnings. The exact HTML,
the whitespace, and the attribute order belong to the unit tests, so a template edit that keeps the
email readable does not break the acceptance suite.

- July expects five bullets in chronological order — Socorro, Diferencias, Pico, Guadalupe,
  madrigueras — with the dates of the sent email: 2 and 30, 8 and 15 and 18, 15 and 18, 23, 24.
- August expects two bullets, Guadalupe on 7 and 19 and Socorro on 14 and 27.
- September expects six bullets: the four that were sent, plus "Progreso hacia la erradicación…" on
  4 September and the pico de masa version on 26 September.

`make canario` is the only target that reaches the network. It queries the previous month and fails
if the response no longer carries the fields the command reads. It is a manual check, not part of
the pipeline, because the live catalog rewrites past months.

Why: the fixtures pin the two properties that were wrong in practice, completeness and grouping,
offline and in milliseconds. The canary catches the one thing fixtures cannot: Zenodo changing a
field or the meaning of `allversions`.

## Images and compose

Two images, built from the same source tree.

`Dockerfile` is the production image. It starts from `python:latest`, installs `tzdata` so the
container clock honors `TZ`, installs the package with pip, and declares the command as the entry
point behind a shell that lowers the umask. It carries no test tooling.

`Dockerfile.dev` starts from the production image, adds git, make, black, flake8, mypy, and pytest,
puts the mounted repository first on the import path, and replaces the entry point with the same
umask wrapper, so every make target runs with it. The tests run here, and a dependency that only
exists because a tool lives here fails the production image the day someone runs it.

`docker-compose.yml` declares `resultados` in the default profile and `develop` under the `develop`
profile, each mounting `$PWD` at `/workdir`. The images are tagged `islasgeci/resultados:latest` and
`islasgeci/resultados:develop`, so the team's development aliases find the service they expect.

Why: the split is what makes the production image honest — the command runs with exactly what it
ships — and the volume is what puts the page on the host without a browser inside the container. The
umask wrapper keeps the mounted folder writable, so the person who ran the command can delete the
draft even though the container wrote it as root.

## Continuous integration

The workflow at `.github/workflows/actions.yml` runs on every push to `develop`: it builds the two
images, runs `make check`, `make tests`, and `make acceptance` in the development image, then logs
in to Docker Hub and pushes `islasgeci/resultados:latest`.

Nothing else is published: no package on PyPI, no coverage report, and no per-commit image tag.

Why: the acceptance suite is the gate, and the production image is the artifact a person runs. The
pipeline exercises the same commands a developer runs, so a green pipeline and a green laptop mean
the same thing.

## Decisions and rejected alternatives

- **The command is the interface; make runs only the tests.** Acceptance drives the CLI, not a make
  target. Rejected: make as the monthly entry point, which hides the command behind a second
  language and makes the acceptance test depend on the working directory and the environment.
- **Two images, one source.** The production image runs the command; the development image runs the
  tests. Rejected: a single image with the test tools, which lets a missing runtime dependency pass
  every test; a host-only install, which loses the reproducibility the team's projects have.
- **Read the catalog with `allversions=true`.** The default view returns one row per report and
  hides the deliveries the email is about. Rejected: querying each concept's versions, which needs
  the concept list first; relying on the web view, which produced the incomplete September email.
- **Anonymous access.** Restricted records expose their metadata, so a token buys nothing. Rejected:
  a required token, which adds an expiring secret and a new failure mode.
- **Group versions by concept, one bullet per report.** Rejected: one bullet per version, which
  repeats the title; one bullet per concept with the first title of the month, which announces old
  coverage.
- **The last title of the month.** Rejected: the first title of the month, which is stale exactly
  when the email says something new; the newest title at run time, which breaks the reconstruction
  of a past month.
- **Keep the range inside the title.** Rejected: stripping the range, which shortens the line but
  makes the title a different string from the record's.
- **Chronological order by first delivery.** Rejected: alphabetical order, which scatters related
  reports; a configured product order, which is one more list to maintain.
- **Date links point to the version DOI.** Rejected: the concept DOI, which lands on the newest
  version and not on the day the reader clicked.
- **Fixed prose in a packaged template, no subject, no CSS.** Rejected: text in Python, which mixes
  presentation into the code; a subject in the body, which must be deleted after pasting.
- **Warnings, never a block.** Rejected: blocking on the full checklist, which turns a reminder into
  an obstacle; silence, which is what let the omission happen.
- **Semantic acceptance plus a manual canary.** Rejected: byte-for-byte golden pages, which break on
  any template edit; live acceptance tests, which break when a record is backdated.
- **A page on disk, not the clipboard.** Rejected: raw HTML on standard output, which pastes as
  code; writing to the clipboard, which depends on the session type and hides the result.
