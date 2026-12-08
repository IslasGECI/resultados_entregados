import json
from pathlib import Path

import pytest

from resultados_entregados import zenodo


class _Respuesta:
    def __init__(self, cuerpo: dict) -> None:
        self._cuerpo = cuerpo

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self._cuerpo


def _cuerpo(hits: list[dict], total: int) -> dict:
    return {"hits": {"total": total, "hits": hits}}


def test_la_consulta_cubre_el_mes_completo(monkeypatch) -> None:
    capturado: dict = {}

    def get(url: str, params: dict, timeout: int) -> _Respuesta:
        capturado.update(params)
        return _Respuesta(_cuerpo([], 0))

    monkeypatch.setattr(zenodo.requests, "get", get)

    zenodo.descarga(2025, 9)

    assert capturado["q"] == "publication_date:[2025-09-01 TO 2025-09-30]"
    assert capturado["allversions"] == "true"


def test_descarga_recorre_las_paginas(monkeypatch) -> None:
    paginas = {
        "1": _Respuesta(_cuerpo([{"id": 1}, {"id": 2}], total=3)),
        "2": _Respuesta(_cuerpo([{"id": 3}], total=3)),
    }

    def get(url: str, params: dict, timeout: int) -> _Respuesta:
        return paginas[params["page"]]

    monkeypatch.setattr(zenodo.requests, "get", get)

    hits = zenodo.descarga(2025, 7)

    assert [hit["id"] for hit in hits] == [1, 2, 3]


def test_lee_una_respuesta_guardada(tmp_path: Path) -> None:
    archivo = tmp_path / "respuesta.json"
    archivo.write_text(json.dumps(_cuerpo([{"id": 7}], total=1)), encoding="utf-8")

    hits = zenodo.lee(archivo)

    assert hits == [{"id": 7}]


def test_lee_avisa_cuando_falta_el_archivo(tmp_path: Path) -> None:
    with pytest.raises(zenodo.ErrorDeConsulta):
        zenodo.lee(tmp_path / "no_existe.json")


def test_la_descarga_avisa_cuando_la_red_falla(monkeypatch) -> None:
    def get(url: str, params: dict, timeout: int) -> _Respuesta:
        raise zenodo.requests.RequestException("sin red")

    monkeypatch.setattr(zenodo.requests, "get", get)

    with pytest.raises(zenodo.ErrorDeConsulta):
        zenodo.descarga(2025, 7)
