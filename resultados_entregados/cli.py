"""Generate the monthly delivery email."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import typer

from resultados_entregados import correo, reportes, zenodo

PATRON_DE_MES = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")

app = typer.Typer(
    add_completion=False,
    help="Escribe el correo mensual con los resultados que Ciencia de Datos entregó.",
)


@app.command()
def genera(
    mes: str | None = typer.Option(
        None,
        "--mes",
        help="Mes a generar, como 2025-09. Por omisión, el mes pasado.",
    ),
    fuente: Path | None = typer.Option(
        None,
        "--fuente",
        help="Archivo con una respuesta de Zenodo en lugar de consultar la red.",
    ),
) -> None:
    """Write the email body for one month."""

    anio, numero = _mes(mes)
    hits = _hits(anio, numero, fuente)
    resultado = reportes.agrupa(zenodo.registros(hits))

    if not resultado.reportes:
        typer.echo(f"El mes {anio}-{numero:02d} no tiene reportes.", err=True)
        raise typer.Exit(code=1)

    destino = Path("salida") / f"{anio}-{numero:02d}.html"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(correo.render(anio, numero, resultado.reportes), encoding="utf-8")

    for aviso in resultado.avisos:
        typer.echo(aviso, err=True)
    typer.echo(_recordatorio(resultado.registros), err=True)
    typer.echo(str(destino))


def _mes(valor: str | None) -> tuple[int, int]:
    if valor is None:
        return correo.mes_anterior(date.today())
    coincidencia = PATRON_DE_MES.match(valor)
    if coincidencia is None:
        raise typer.BadParameter("Escribe el mes como 2025-09.")
    return int(coincidencia.group(1)), int(coincidencia.group(2))


def _hits(anio: int, mes: int, fuente: Path | None) -> list[dict]:
    try:
        if fuente is None:
            return zenodo.descarga(anio, mes)
        return zenodo.lee(fuente)
    except zenodo.ErrorDeConsulta as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(code=1) from error


def _recordatorio(registros: int) -> str:
    if registros == 1:
        return "Enlaza este correo en el registro publicado."
    return f"Enlaza este correo en los {registros} registros publicados."


def main() -> None:
    app()
