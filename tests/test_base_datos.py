from src.base_datos import RepositorioHistorial
from src.integracion.esquemas import Deteccion, ResultadoAnalisis


def test_historial_persistencia_y_estadisticas(tmp_path):
    repositorio = RepositorioHistorial(tmp_path / "historial.sqlite3")
    resultado = ResultadoAnalisis(
        [Deteccion(1, "pulgon", 0.91, 1, 2, 10, 20)],
        origen="foto.jpg",
    )

    analisis_id = repositorio.guardar_analisis(resultado, "foto.jpg", "foto_procesada.jpg")

    filas = repositorio.listar_analisis()
    assert filas[0]["id"] == analisis_id
    assert filas[0]["total_detecciones"] == 1
    detalle = repositorio.obtener_analisis(analisis_id)
    assert detalle["detecciones"][0]["clase"] == "pulgon"
    assert repositorio.estadisticas() == {
        "total_analisis": 1,
        "total_objetos": 1,
        "por_clase": {"pulgon": 1},
    }
    assert repositorio.eliminar_analisis(analisis_id)
    assert repositorio.obtener_analisis(analisis_id) is None

