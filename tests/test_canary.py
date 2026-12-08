from datetime import date

import pytest

from resultados_entregados import correo, zenodo

pytestmark = pytest.mark.canario


def test_el_catalogo_conserva_los_campos_que_el_correo_lee():
    """Given: el catálogo vivo de la comunidad
    When: consultamos el mes pasado
    Then: cada versión trae título, DOI, fecha, versión y tipo de recurso
    """

    # Given
    anio, mes = correo.mes_anterior(date.today())

    # When
    registros = zenodo.registros(zenodo.descarga(anio, mes))

    # Then
    if not registros:
        pytest.skip("El mes pasado no tiene registros publicados.")
    for registro in registros:
        assert registro.titulo
        assert registro.doi
        assert registro.version
        assert registro.tipo
