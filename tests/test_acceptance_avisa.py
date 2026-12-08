import json
import re
from pathlib import Path

from typer.testing import CliRunner

from resultados_entregados.cli import app

runner = CliRunner()


def _renglones(pagina: str) -> list[str]:
    return re.findall(r"<li>.*?</li>", pagina, flags=re.DOTALL)


def _hit(id_: int, titulo: str, subtipo: str) -> dict:
    return {
        "id": id_,
        "conceptrecid": str(id_),
        "metadata": {
            "doi": f"10.5281/zenodo.{id_}",
            "publication_date": "2025-09-04",
            "title": titulo,
            "version": "1.0.0",
            "resource_type": {"type": "publication", "subtype": subtipo},
        },
    }


def _salida(resultado) -> str:
    return resultado.output + getattr(resultado, "stderr", "")


def test_avisa_y_excluye_una_publicacion_que_no_es_report(tmp_path: Path, monkeypatch) -> None:
    """Given: una respuesta con un report y una publicación de otro subtipo
    When: corremos el comando para ese mes
    Then: el renglón es solo del report y la terminal avisa del otro
    """

    # Given
    archivo = tmp_path / "respuesta.json"
    hits = [_hit(1, "Reporte", "report"), _hit(2, "Artículo", "article")]
    archivo.write_text(json.dumps({"hits": {"total": 2, "hits": hits}}), encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    # When
    resultado = runner.invoke(app, ["--mes", "2025-09", "--fuente", str(archivo)])
    pagina = (tmp_path / "salida/2025-09.html").read_text(encoding="utf-8")

    # Then
    assert resultado.exit_code == 0
    assert len(_renglones(pagina)) == 1
    assert "Artículo no es un report" in _salida(resultado)
