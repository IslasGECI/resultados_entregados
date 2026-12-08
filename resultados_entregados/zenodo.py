"""Read the community catalog from Zenodo."""

from __future__ import annotations

import calendar
import html
import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.parse import quote

import requests

COMUNIDAD = "islasgeci"
URL = "https://zenodo.org/api/communities/{comunidad}/records"
URL_WEB = "https://zenodo.org/communities/{comunidad}/records"
TAMANO_DE_PAGINA = 25
TIEMPO_LIMITE = 30


class ErrorDeConsulta(Exception):
    """The catalog could not be read."""


@dataclass(frozen=True)
class Registro:
    """One published version, reduced to the fields the email uses."""

    id: int
    concepto: str
    doi: str
    fecha: date
    titulo: str
    version: str
    tipo: str
    subtipo: str
    descripcion: str
    notas: str


def descarga(anio: int, mes: int) -> list[dict]:
    """Read every version published in the month from the community catalog."""

    consulta = _consulta(anio, mes)
    hits: list[dict] = []
    pagina = 1
    try:
        while True:
            respuesta = requests.get(
                URL.format(comunidad=COMUNIDAD),
                params={
                    "q": consulta,
                    "allversions": "true",
                    "sort": "mostrecent",
                    "size": str(TAMANO_DE_PAGINA),
                    "page": str(pagina),
                },
                timeout=TIEMPO_LIMITE,
            )
            respuesta.raise_for_status()
            cuerpo = respuesta.json()
            hits.extend(cuerpo["hits"]["hits"])
            if len(hits) >= cuerpo["hits"]["total"] or not cuerpo["hits"]["hits"]:
                return hits
            pagina += 1
    except (requests.RequestException, KeyError, ValueError) as error:
        raise ErrorDeConsulta(f"No se pudo leer el catálogo: {error}") from error


def lee(ruta: Path) -> list[dict]:
    """Read a saved catalog response instead of querying the network."""

    try:
        cuerpo = json.loads(ruta.read_text(encoding="utf-8"))
        return cuerpo["hits"]["hits"]
    except (OSError, KeyError, ValueError) as error:
        raise ErrorDeConsulta(f"No se pudo leer {ruta}: {error}") from error


def registros(hits: list[dict]) -> list[Registro]:
    """Reduce the catalog hits to the fields the email uses."""

    return [_registro(hit) for hit in hits]


def url_de_entregas(anio: int, mes: int) -> str:
    """Return the community search that lists every delivery of the month."""

    consulta = quote(_consulta(anio, mes), safe="")
    return (
        f"{URL_WEB.format(comunidad=COMUNIDAD)}?q={consulta}"
        "&f=resource_type%3Apublication"
        "&f=allversions%3Atrue"
    )


def _consulta(anio: int, mes: int) -> str:
    ultimo = calendar.monthrange(anio, mes)[1]
    primero = date(anio, mes, 1).isoformat()
    return f"publication_date:[{primero} TO {date(anio, mes, ultimo).isoformat()}]"


def _registro(hit: dict) -> Registro:
    metadatos = hit["metadata"]
    recurso = metadatos["resource_type"]
    return Registro(
        id=int(hit["id"]),
        concepto=str(hit["conceptrecid"]),
        doi=str(metadatos.get("doi") or hit.get("doi", "")),
        fecha=date.fromisoformat(metadatos["publication_date"]),
        titulo=str(metadatos["title"]),
        version=str(metadatos.get("version", "")),
        tipo=str(recurso["type"]),
        subtipo=str(recurso.get("subtype", "")),
        descripcion=_texto(metadatos.get("description")),
        notas=_texto(metadatos.get("notes")),
    )


def _texto(valor: object) -> str:
    """Strip the HTML and the extra whitespace from a metadata field."""

    sin_etiquetas = re.sub(r"<[^>]+>", " ", str(valor or ""))
    return re.sub(r"\s+", " ", html.unescape(sin_etiquetas)).strip()
