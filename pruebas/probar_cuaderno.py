#!/usr/bin/env python3
"""Ejecuta los formularios en un kernel nuevo y comprueba sus salidas visibles."""

import base64
import csv
from importlib.util import find_spec
import io
from pathlib import Path
import platform
import re
from tempfile import TemporaryDirectory

import ipykernel
import nbclient
import nbformat
from nbclient import NotebookClient

CUADERNO = Path(__file__).resolve().parents[1] / "notebooks/Proyecto_ADA_Colab.ipynb"


def probar(ejecutar, temporal):
    def demo(**cambios):
        salidas = ejecutar("formulario", cambios)
        tabla = "".join(s.get("data", {}).get("text/html", "") for s in salidas)
        assert "<tbody><tr>" in tabla
        assert sum("image/png" in s.get("data", {}) for s in salidas) >= 2
        enlaces = re.findall(r'<a download="([^"]+)" href="data:[^;]+;base64,([^"]+)"', tabla)
        assert sorted(Path(nombre).suffix for nombre, _ in enlaces) == [".csv", ".png", ".png"]
        for nombre, datos in enlaces:
            contenido = base64.b64decode(datos, validate=True)
            assert contenido and (temporal / "demo" / nombre).read_bytes() == contenido
            if nombre.endswith(".csv"):
                filas = list(csv.DictReader(io.StringIO(contenido.decode("utf-8-sig"))))
        texto = "".join(s.get("text", "") + s.get("data", {}).get("text/markdown", "")
                        for s in salidas)
        assert "Parámetros efectivos" in texto
        return filas, texto, tabla

    for B, n, local, rondas, estado in (
        (576, 100, 500, 448, "calculada"), (1152, 100, 1100, 1132, "reutilizada"),
        (1152, 50, 800, 954, "calculada"), (0, 50, 0, 0, "reutilizada"),
    ):
        filas, texto, tabla = demo(**({} if B == 576 else {"B": B, "n": n}))
        assert estado in texto and "|C| = 144," in texto
        assert {f["metodo"]: int(f["consultas"]) for f in filas} == {
            "Local": local, "Rondas muestra": rondas}
        for f in filas:
            inicio = f'<th scope="row">{f["metodo"]}</th>'
            datos = re.findall(r"<td>(.*?)</td>", tabla.split(inicio)[1].split("</tr>")[0])
            assert datos[1] == f["estado"] and int(datos[2].replace(" ", "")) == int(f["consultas"])
            if B == 0:
                assert f["estado"] == "sin_ganador" and f["muestra_seleccion"] == "0"
        print(f"B = {B}, n = {n}: Local {local}, Rondas muestra {rondas}, referencia {estado}.")
    base, _, _ = demo()
    otras, texto, _ = demo(semilla=22)
    assert "calculada" in texto and "|C| = 144," in texto
    def resultados(filas):
        return [(f["config_elegida"], f["aciertos_n"], f["consultas"]) for f in filas]
    assert resultados(base) != resultados(otras)
    distintas, texto, _ = demo(semilla=22, Rol=3)
    assert "|C| = 216," in texto and "calculada" in texto and resultados(otras) != resultados(distintas)
    for campo in ("Exhaustiva", "Con_poda"):
        filas, _, _ = demo(Local=False, Rondas_muestra=False, **{campo: True})
        assert [f["metodo"] for f in filas] == [campo.replace("_", " ")]
    invalida = ejecutar("formulario", {"B": "texto"})
    assert all(s.output_type == "stream" for s in invalida)
    assert "B debe ser un entero" in "".join(s.text for s in invalida)
    for cambios, esperados, ganadora in (({}, [2, 2, 1, 2], "00"),
                                         ({"P2": "Rol=1"}, [1, 1, 2, 3], "11")):
        salidas = ejecutar("pequeno", cambios)
        html = "".join(s.get("data", {}).get("text/html", "") for s in salidas)
        filas = re.findall(r"<tr>(<td>.*?)</tr>", html)
        celdas = [re.findall(r"<td>(.*?)</td>", f) for f in filas]
        assert [f[0] for f in celdas] == ["00", "01", "10", "11"]
        assert "<th>Elegida por</th>" in html
        assert [f[-1] for f in celdas] == [
            "Exhaustiva, Con poda, Local" if f[0] == ganadora else "—" for f in celdas]
        assert [int(f[4]) for f in celdas] == esperados
        assert any(f"Exhaustiva: {ganadora}" in s.get("text", "") for s in salidas)
        assert any("image/png" in s.get("data", {}) for s in salidas)
    ejecutar("campanas", {})
    assert not (temporal / "reproduccion").exists()


def principal():
    cuaderno = nbformat.read(CUADERNO, as_version=4)
    indices = {c.id: i for i, c in enumerate(cuaderno.cells)}
    assert list(indices) == ["portada", "preparacion", "entorno", "demostracion",
                             "formulario", "ejemplo", "pequeno", "experimentos", "campanas"]
    assert cuaderno.cells[1].source.startswith("## Paso 1. Preparar el entorno")
    assert cuaderno.cells[3].source.startswith("## Paso 2. Demostración en vivo")
    with TemporaryDirectory() as carpeta:
        cliente = NotebookClient(cuaderno, kernel_name="python3", timeout=120,
                                 resources={"metadata": {"path": carpeta}})
        with cliente.setup_kernel():
            def ejecutar(nombre, cambios):
                i = indices[nombre]
                celda = cuaderno.cells[i]
                original = celda.source
                try:
                    for campo, valor in cambios.items():
                        celda.source, cuenta = re.subn(rf"^{campo} = .*?(?=  # @param)",
                                                       f"{campo} = {valor!r}", celda.source,
                                                       flags=re.MULTILINE)
                        assert cuenta == 1
                    return cliente.execute_cell(celda, i).outputs
                finally:
                    celda.source = original

            ejecutar("entorno", {})
            consulta = nbformat.v4.new_code_cell("print(RUTA_ADA)")
            cuaderno.cells.append(consulta)
            salida = cliente.execute_cell(consulta, len(cuaderno.cells) - 1)
            probar(ejecutar, Path(salida.outputs[0].text.strip()))
    print(f"Python {platform.python_version()}, nbclient {nbclient.__version__}, "
          f"ipykernel {ipykernel.__version__}, ipywidgets "
          f"{'disponible' if find_spec('ipywidgets') else 'ausente'}.")
    print("Jupyter/IPython local mediante nbclient (no Google Colab)")


if __name__ == "__main__":
    principal()
