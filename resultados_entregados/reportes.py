"""Group the month's versions into the reports the email lists."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from resultados_entregados.zenodo import Registro


@dataclass(frozen=True)
class Entrega:
    """One delivery: the date the reader clicks and the version it opens."""

    fecha: date
    doi: str


@dataclass(frozen=True)
class Reporte:
    """One report and every delivery it had in the month."""

    titulo: str
    entregas: tuple[Entrega, ...]


@dataclass(frozen=True)
class Resultado:
    """What the email lists, what it warns about, and how many versions it covers."""

    reportes: tuple[Reporte, ...]
    avisos: tuple[str, ...]
    registros: int


def agrupa(registros: list[Registro]) -> Resultado:
    """Keep the reports, group their versions, and choose the title and order."""

    publicaciones = [registro for registro in registros if registro.tipo == "publication"]
    informes = [registro for registro in publicaciones if registro.subtipo == "report"]
    otros = [registro for registro in publicaciones if registro.subtipo != "report"]

    avisos = [
        f"{registro.titulo} no es un report (subtipo {registro.subtipo}); quedó fuera."
        for registro in otros
    ]

    por_concepto: dict[str, list[Registro]] = {}
    for registro in informes:
        por_concepto.setdefault(registro.concepto, []).append(registro)

    reportes: list[Reporte] = []
    for grupo in por_concepto.values():
        ordenados = sorted(grupo, key=lambda r: (r.fecha, _version(r.version), r.id))
        titulo = ordenados[-1].titulo
        reportes.append(Reporte(titulo=titulo, entregas=_entregas(ordenados)))
        if len(ordenados) > 1:
            versiones = ", ".join(registro.version for registro in ordenados)
            avisos.append(f"{titulo}: {len(ordenados)} versiones en el mes ({versiones}).")
        if len({registro.titulo for registro in ordenados}) > 1:
            avisos.append(
                f"{titulo}: los títulos cambian en el mes; se usó el de la última versión."
            )

    reportes.sort(key=lambda reporte: (reporte.entregas[0].fecha, reporte.titulo))
    return Resultado(reportes=tuple(reportes), avisos=tuple(avisos), registros=len(informes))


def _version(texto: str) -> tuple[int, ...]:
    return tuple(int(parte) for parte in re.findall(r"\d+", texto))


def _entregas(ordenados: list[Registro]) -> tuple[Entrega, ...]:
    por_fecha: dict[date, Registro] = {}
    for registro in ordenados:
        por_fecha[registro.fecha] = registro
    return tuple(
        Entrega(fecha=fecha, doi=registro.doi) for fecha, registro in sorted(por_fecha.items())
    )
