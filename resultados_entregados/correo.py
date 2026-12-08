"""Write the email body from the grouped reports."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from resultados_entregados import zenodo
from resultados_entregados.reportes import Entrega, Reporte

PLANTILLA = Path(__file__).with_name("plantilla.html")
NOMBRES = (
    "",
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)


def nombre_mes(mes: int) -> str:
    """Return the Spanish name of the month."""

    return NOMBRES[mes]


def mes_anterior(hoy: date) -> tuple[int, int]:
    """Return the year and month before the given date."""

    if hoy.month == 1:
        return hoy.year - 1, 12
    return hoy.year, hoy.month - 1


def clausula(entregas: tuple[Entrega, ...], mes: int) -> str:
    """Name the delivery dates in Spanish, each one linked to its version."""

    enlaces = [
        f'<a href="https://doi.org/{entrega.doi}">{entrega.fecha.day} de {nombre_mes(mes)}</a>'
        for entrega in entregas
    ]
    if len(enlaces) == 1:
        dias = enlaces[0]
    elif len(enlaces) == 2:
        dias = f"{enlaces[0]} y {enlaces[1]}"
    else:
        dias = f"{', '.join(enlaces[:-1])} y {enlaces[-1]}"
    return f"entregado el {dias}"


def renglon(reporte: Reporte, mes: int) -> str:
    """Render one report as a list item."""

    cambio = f"<br>{reporte.cambio}" if reporte.cambio else ""
    return f"<li>{reporte.titulo} ({clausula(reporte.entregas, mes)}){cambio}</li>"


def mes_enlazado(anio: int, mes: int) -> str:
    """Link the month name to the community list of its deliveries."""

    return f'<a href="{zenodo.url_de_entregas(anio, mes)}">{nombre_mes(mes)}</a>'


def render(anio: int, mes: int, reportes: tuple[Reporte, ...]) -> str:
    """Fill the template with the month's list items."""

    lista = "\n".join(renglon(reporte, mes) for reporte in reportes)
    plantilla = PLANTILLA.read_text(encoding="utf-8")
    return (
        plantilla.replace("{{mes_enlazado}}", mes_enlazado(anio, mes))
        .replace("{{mes}}", nombre_mes(mes))
        .replace("{{lista}}", lista)
    )
