# AGENTS

`resultados_entregados` writes the monthly email that Ciencia de Datos sends to Fede. This file is
the developer manual: environment, commands, gates, conventions, and the public interface. The
system's shape is in `DESIGN.md`.

## Environment

Docker and Docker Compose are the only requirements. The production image carries the command; the
development image carries the tools. Both mount the repository at `/workdir`. The development image
puts that mount first on the import path, so the tests run the code you are editing.

Outside Docker, the package needs Python 3.11 or newer and the dependencies in `pyproject.toml`.

## Commands

```shell
docker compose build resultados                    # production image
docker compose --profile develop build develop     # development image, from the production one
docker compose run --rm resultados --mes 2025-09
docker compose run --rm develop make check
docker compose run --rm develop make tests
docker compose run --rm develop make acceptance
docker compose run --rm develop make canario
```

The `develop` service answers the `dev-run`, `dev-build`, `dev-pull`, and `dev-push` aliases.

`make canario` is the only target that reaches the network; it is run by hand.

## Public interface

The interface is the `resultados` command, a Typer CLI. A person runs it once a month to write one
HTML page; the page is the deliverable and the person pastes it into the mail client. There is no
other entry point: no Python API, no make wrapper for the command itself.

Acceptance tests observe the interface alone: the exit status, the warnings on standard error, and
the page on disk. `DOCS.md` lists the current elements.

## Gates

`make check` passes black, flake8, and mypy; `make tests` runs the unit suite; `make acceptance`
runs the acceptance criteria. The pipeline runs the three in the development image.

Acceptance tests live in `tests/test_acceptance_*.py` and carry a Given/When/Then docstring with
matching `# Given`, `# When`, and `# Then` comments. A skipped acceptance test is a criterion not
started; the list of skipped tests is the plan for behavior, and `TODO.md` holds the scaffolding.

## Conventions

- The package lives at the repository root, like `geci_caller` and `recurrator`.
- Fixtures are saved catalog responses in `tests/data/`, named after the month.
- The email prose lives in `resultados_entregados/plantilla.html`, not in Python.
- Commits start with a gitmoji and an imperative English summary.
- `salida/` holds generated drafts and is ignored by git.

## Operational map

- `resultados_entregados/zenodo.py` reads the catalog, from the network or from a saved response.
- `resultados_entregados/reportes.py` filters, groups by concept, and orders the reports.
- `resultados_entregados/correo.py` formats the dates and fills the template.
- `resultados_entregados/cli.py` parses the month, composes the stages, and writes the page.
- `tests/` holds the acceptance criteria, the unit tests, and the canary.
