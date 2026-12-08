from datetime import date

from resultados_entregados.correo import clausula, mes_anterior, render, renglon
from resultados_entregados.reportes import Entrega, Reporte


def _entrega(dia: int, doi: str) -> Entrega:
    return Entrega(fecha=date(2025, 7, dia), doi=doi)


def test_el_mes_anterior_cruza_el_anio():
    assert mes_anterior(date(2026, 1, 15)) == (2025, 12)


def test_el_mes_anterior_es_el_anterior_en_el_mismo_anio():
    assert mes_anterior(date(2025, 9, 30)) == (2025, 8)


def test_la_clausula_de_una_entrega_enlaza_la_fecha():
    texto = clausula((_entrega(22, "10.5281/zenodo.1"),), 9)

    assert texto == 'entregado el <a href="https://doi.org/10.5281/zenodo.1">22 de septiembre</a>'


def test_la_clausula_de_dos_entregas_usa_y():
    texto = clausula((_entrega(2, "10.5281/zenodo.1"), _entrega(30, "10.5281/zenodo.2")), 7)

    assert texto == (
        'entregado el <a href="https://doi.org/10.5281/zenodo.1">2 de julio</a> y '
        '<a href="https://doi.org/10.5281/zenodo.2">30 de julio</a>'
    )


def test_la_clausula_de_tres_entregas_usa_comas_y_y():
    entregas = (
        _entrega(8, "10.5281/zenodo.1"),
        _entrega(15, "10.5281/zenodo.2"),
        _entrega(18, "10.5281/zenodo.3"),
    )

    texto = clausula(entregas, 7)

    assert texto == (
        'entregado el <a href="https://doi.org/10.5281/zenodo.1">8 de julio</a>, '
        '<a href="https://doi.org/10.5281/zenodo.2">15 de julio</a> y '
        '<a href="https://doi.org/10.5281/zenodo.3">18 de julio</a>'
    )


def test_el_renglon_envuelve_el_titulo_y_la_clausula():
    reporte = Reporte(titulo="Isla Socorro", entregas=(_entrega(2, "10.5281/zenodo.1"),))

    assert renglon(reporte, 7) == (
        "<li>Isla Socorro ("
        'entregado el <a href="https://doi.org/10.5281/zenodo.1">2 de julio</a>'
        ")</li>"
    )


def test_el_render_sustituye_el_mes_y_la_lista():
    reporte = Reporte(titulo="Isla Socorro", entregas=(_entrega(2, "10.5281/zenodo.1"),))

    pagina = render(2025, 7, (reporte,))

    assert "{{" not in pagina
    assert "<title>Resultados entregados en julio</title>" in pagina
    assert "durante <a href=" in pagina
    assert ">julio</a> fueron:" in pagina
    assert "<li>Isla Socorro" in pagina
