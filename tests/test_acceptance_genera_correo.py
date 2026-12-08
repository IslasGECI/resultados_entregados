import json
import re
from pathlib import Path

from typer.testing import CliRunner

from resultados_entregados.cli import app

runner = CliRunner()
DATOS = Path(__file__).parent / "data"


def _renglones(pagina: str) -> list[str]:
    return re.findall(r"<li>.*?</li>", pagina, flags=re.DOTALL)


def _respuesta(hits: list[dict]) -> dict:
    return {"hits": {"total": len(hits), "hits": hits}}


def _hit(
    id_: int,
    fecha: str = "2025-09-04",
    titulo: str = "Reporte",
    tipo: str = "publication",
    subtipo: str = "report",
) -> dict:
    return {
        "id": id_,
        "conceptrecid": str(id_),
        "metadata": {
            "doi": f"10.5281/zenodo.{id_}",
            "publication_date": fecha,
            "title": titulo,
            "version": "1.0.0",
            "resource_type": {"type": tipo, "subtype": subtipo},
        },
    }


def test_escribe_la_pagina_del_mes(tmp_path: Path, monkeypatch) -> None:
    """Given: el archivo de septiembre de 2025
    When: corremos el comando para ese mes
    Then: escribe salida/2025-09.html con seis renglones y sale 0
    """

    # Given
    fuente = DATOS / "2025-09.json"
    monkeypatch.chdir(tmp_path)

    # When
    resultado = runner.invoke(app, ["--mes", "2025-09", "--fuente", str(fuente)])

    # Then
    assert resultado.exit_code == 0
    pagina = (tmp_path / "salida/2025-09.html").read_text(encoding="utf-8")
    assert len(_renglones(pagina)) == 6


def test_ordena_los_reportes_por_la_primera_entrega(tmp_path: Path, monkeypatch) -> None:
    """Given: el archivo de julio de 2025 con cinco reportes
    When: corremos el comando para ese mes
    Then: los renglones aparecen en orden cronológico de la primera entrega
    """

    # Given
    fuente = DATOS / "2025-07.json"
    esperados = ["Isla Socorro", "Diferencias", "Pico de la masa", "Isla Guadalupe", "Densidad"]
    monkeypatch.chdir(tmp_path)

    # When
    runner.invoke(app, ["--mes", "2025-07", "--fuente", str(fuente)])
    pagina = (tmp_path / "salida/2025-07.html").read_text(encoding="utf-8")

    # Then
    posiciones = [pagina.index(titulo) for titulo in esperados]
    assert posiciones == sorted(posiciones)


def test_agrupa_las_entregas_del_mismo_reporte(tmp_path: Path, monkeypatch) -> None:
    """Given: el archivo de julio de 2025, con Socorro entregado el 2 y el 30
    When: corremos el comando para ese mes
    Then: Socorro ocupa un solo renglón que nombra sus dos fechas
    """

    # Given
    fuente = DATOS / "2025-07.json"
    monkeypatch.chdir(tmp_path)

    # When
    runner.invoke(app, ["--mes", "2025-07", "--fuente", str(fuente)])
    pagina = (tmp_path / "salida/2025-07.html").read_text(encoding="utf-8")

    # Then
    renglones = [renglon for renglon in _renglones(pagina) if "Isla Socorro" in renglon]
    assert len(renglones) == 1
    assert ">2 de julio</a>" in renglones[0]
    assert ">30 de julio</a>" in renglones[0]


def test_enlaza_cada_entrega_a_su_version(tmp_path: Path, monkeypatch) -> None:
    """Given: el archivo de julio de 2025
    When: corremos el comando para ese mes
    Then: cada fecha de Socorro enlaza al DOI de su propia versión
    """

    # Given
    fuente = DATOS / "2025-07.json"
    monkeypatch.chdir(tmp_path)

    # When
    runner.invoke(app, ["--mes", "2025-07", "--fuente", str(fuente)])
    pagina = (tmp_path / "salida/2025-07.html").read_text(encoding="utf-8")

    # Then
    renglon = next(r for r in _renglones(pagina) if "Isla Socorro" in r)
    assert 'href="https://doi.org/10.5281/zenodo.15793358"' in renglon
    assert 'href="https://doi.org/10.5281/zenodo.16617047"' in renglon


def test_un_mes_sin_reportes_falla_sin_escribir(tmp_path: Path, monkeypatch) -> None:
    """Given: una respuesta con un solo dataset
    When: corremos el comando para ese mes
    Then: sale 1 y no escribe la página
    """

    # Given
    archivo = tmp_path / "respuesta.json"
    archivo.write_text(
        json.dumps(_respuesta([_hit(1, tipo="dataset", subtipo="")])), encoding="utf-8"
    )
    monkeypatch.chdir(tmp_path)

    # When
    resultado = runner.invoke(app, ["--mes", "2025-09", "--fuente", str(archivo)])

    # Then
    assert resultado.exit_code == 1
    assert not (tmp_path / "salida/2025-09.html").exists()


def test_un_mes_mal_formado_es_un_error_de_uso(tmp_path: Path, monkeypatch) -> None:
    """Given: el mes escrito como 2025-9
    When: corremos el comando con ese valor
    Then: sale 2 y no escribe ninguna página
    """

    # Given
    mes = "2025-9"
    monkeypatch.chdir(tmp_path)

    # When
    resultado = runner.invoke(app, ["--mes", mes])

    # Then
    assert resultado.exit_code == 2
    assert not (tmp_path / "salida").exists()


def test_enlaza_el_mes_con_la_lista_de_entregas(tmp_path: Path, monkeypatch) -> None:
    """Given: el archivo de septiembre de 2025
    When: corremos el comando para ese mes
    Then: el mes de la introducción enlaza a las entregas de septiembre en Zenodo
    """

    # Given
    fuente = DATOS / "2025-09.json"
    esperado = (
        "https://zenodo.org/communities/islasgeci/records"
        "?q=publication_date%3A%5B2025-09-01%20TO%202025-09-30%5D"
        "&f=resource_type%3Apublication"
        "&f=allversions%3Atrue"
    )
    monkeypatch.chdir(tmp_path)

    # When
    resultado = runner.invoke(app, ["--mes", "2025-09", "--fuente", str(fuente)])
    pagina = (tmp_path / "salida/2025-09.html").read_text(encoding="utf-8")

    # Then
    assert resultado.exit_code == 0
    enlace = re.search(r'<a href="([^"]+)">septiembre</a>', pagina)
    assert enlace is not None
    assert enlace.group(1) == esperado


def test_enlaza_la_fecha_con_el_mes(tmp_path: Path, monkeypatch) -> None:
    """Given: el archivo de septiembre de 2025
    When: corremos el comando para ese mes
    Then: la fecha de una entrega enlaza el día y el mes juntos
    """

    # Given
    fuente = DATOS / "2025-09.json"
    monkeypatch.chdir(tmp_path)

    # When
    resultado = runner.invoke(app, ["--mes", "2025-09", "--fuente", str(fuente)])
    pagina = (tmp_path / "salida/2025-09.html").read_text(encoding="utf-8")

    # Then
    assert resultado.exit_code == 0
    renglon = next(r for r in _renglones(pagina) if "Progreso hacia la erradicación" in r)
    assert 'href="https://doi.org/10.5281/zenodo.17058363">4 de septiembre</a>' in renglon


def test_usa_letra_sin_serifas(tmp_path: Path, monkeypatch) -> None:
    """Given: el archivo de septiembre de 2025
    When: corremos el comando para ese mes
    Then: el cuerpo de la página declara una tipografía sin serifas
    """

    # Given
    fuente = DATOS / "2025-09.json"
    monkeypatch.chdir(tmp_path)

    # When
    resultado = runner.invoke(app, ["--mes", "2025-09", "--fuente", str(fuente)])
    pagina = (tmp_path / "salida/2025-09.html").read_text(encoding="utf-8")

    # Then
    assert resultado.exit_code == 0
    cuerpo = re.search(r"<body[^>]*>", pagina)
    assert cuerpo is not None
    assert "sans-serif" in cuerpo.group(0)


def test_explica_el_cambio_con_la_descripcion(tmp_path: Path, monkeypatch) -> None:
    """Given: el archivo de septiembre de 2025
    When: corremos el comando para ese mes
    Then: el reporte de Socorro explica el cambio con la descripción de su última versión
    """

    # Given
    fuente = DATOS / "2025-09.json"
    monkeypatch.chdir(tmp_path)

    # When
    resultado = runner.invoke(app, ["--mes", "2025-09", "--fuente", str(fuente)])
    pagina = (tmp_path / "salida/2025-09.html").read_text(encoding="utf-8")

    # Then
    assert resultado.exit_code == 0
    renglon = next(r for r in _renglones(pagina) if "Isla Socorro" in r)
    assert "Agregamos los datos de las semanas del 24 y 31 de agosto de 2025" in renglon


def test_explica_el_cambio_con_la_nota(tmp_path: Path, monkeypatch) -> None:
    """Given: el archivo de septiembre de 2025
    When: corremos el comando para ese mes
    Then: el reporte de progreso explica el cambio con la nota limpia de su última versión
    """

    # Given
    fuente = DATOS / "2025-09.json"
    monkeypatch.chdir(tmp_path)

    # When
    resultado = runner.invoke(app, ["--mes", "2025-09", "--fuente", str(fuente)])
    pagina = (tmp_path / "salida/2025-09.html").read_text(encoding="utf-8")

    # Then
    assert resultado.exit_code == 0
    renglon = next(r for r in _renglones(pagina) if "Progreso hacia la erradicación" in r)
    assert "Actualizamos los datos hasta agosto de 2025" in renglon
    assert "Agregamos la figura comparativa del CPUE anual" in renglon
    assert "Cambiamos de la versión" not in renglon
    assert "Correo de entrega" not in renglon
    assert "Para Isla Guadalupe" not in renglon
