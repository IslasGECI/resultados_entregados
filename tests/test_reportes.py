from datetime import date

from resultados_entregados.reportes import agrupa
from resultados_entregados.zenodo import Registro


def _registro(
    id_: int = 1,
    concepto: str = "1",
    fecha: str = "2025-07-02",
    titulo: str = "Título",
    version: str = "1.0.0",
    tipo: str = "publication",
    subtipo: str = "report",
) -> Registro:
    return Registro(
        id=id_,
        concepto=concepto,
        doi=f"10.5281/zenodo.{id_}",
        fecha=date.fromisoformat(fecha),
        titulo=titulo,
        version=version,
        tipo=tipo,
        subtipo=subtipo,
    )


def test_descarta_los_datasets_sin_aviso():
    resultado = agrupa([_registro(), _registro(id_=2, tipo="dataset", subtipo="")])

    assert len(resultado.reportes) == 1
    assert resultado.avisos == ()


def test_avisa_una_publicacion_que_no_es_report():
    resultado = agrupa([_registro(), _registro(id_=2, titulo="Artículo", subtipo="article")])

    assert len(resultado.reportes) == 1
    assert any("Artículo no es un report" in aviso for aviso in resultado.avisos)


def test_agrupa_las_versiones_del_mismo_concepto():
    resultado = agrupa(
        [
            _registro(id_=1, concepto="7", fecha="2025-07-02"),
            _registro(id_=2, concepto="7", fecha="2025-07-30"),
        ]
    )

    assert len(resultado.reportes) == 1
    assert len(resultado.reportes[0].entregas) == 2


def test_usa_el_titulo_de_la_ultima_version():
    resultado = agrupa(
        [
            _registro(id_=1, concepto="7", fecha="2025-07-02", titulo="Hasta junio"),
            _registro(id_=2, concepto="7", fecha="2025-07-30", titulo="Hasta julio"),
        ]
    )

    assert resultado.reportes[0].titulo == "Hasta julio"


def test_una_sola_entrega_por_dia():
    resultado = agrupa(
        [
            _registro(id_=1, concepto="7", fecha="2025-07-18", version="3.2.2"),
            _registro(id_=2, concepto="7", fecha="2025-07-18", version="3.2.3"),
        ]
    )

    entregas = resultado.reportes[0].entregas

    assert len(entregas) == 1
    assert entregas[0].doi == "10.5281/zenodo.2"


def test_ordena_por_la_primera_entrega_del_mes():
    resultado = agrupa(
        [
            _registro(id_=1, concepto="1", fecha="2025-07-23", titulo="Tarde"),
            _registro(id_=2, concepto="2", fecha="2025-07-02", titulo="Temprano"),
        ]
    )

    assert [reporte.titulo for reporte in resultado.reportes] == ["Temprano", "Tarde"]


def test_avisa_cuando_hay_varias_versiones():
    resultado = agrupa(
        [
            _registro(id_=1, concepto="7", fecha="2025-07-02", version="2.2.0"),
            _registro(id_=2, concepto="7", fecha="2025-07-30", version="2.2.1"),
        ]
    )

    assert any("2 versiones en el mes" in aviso for aviso in resultado.avisos)


def test_cuenta_las_versiones_incluidas():
    resultado = agrupa(
        [
            _registro(id_=1, concepto="7"),
            _registro(id_=2, concepto="7", fecha="2025-07-30"),
            _registro(id_=3, tipo="dataset", subtipo=""),
        ]
    )

    assert resultado.registros == 2
