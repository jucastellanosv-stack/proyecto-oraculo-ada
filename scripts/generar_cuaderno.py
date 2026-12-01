#!/usr/bin/env python3
"""Genera el cuaderno autónomo y verifica que coincida con sus fuentes."""

import argparse
import ast
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from textwrap import wrap

BASE = Path(__file__).resolve().parents[1]
ARCHIVOS = ("src/proyecto_ada.py", "pruebas/validar.py", "src/tablas_informe.py",
            "src/heuristicas_oraculo.py", "pruebas/probar_heuristicas_oraculo.py",
            "src/demostracion_colab.py")
CUADERNO = BASE / "notebooks" / "Proyecto_ADA_Colab.ipynb"

PREPARACION = """\
# @title Preparar el entorno en CPU {{ display-mode: "form" }}
import base64
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from importlib.util import find_spec

if find_spec("matplotlib") is None:
    subprocess.run([sys.executable, "-m", "pip", "install", "matplotlib==3.10.9"], check=True)
get_ipython().run_line_magic("matplotlib", "inline")

if "ada_temporal" not in globals():
    ada_temporal = tempfile.TemporaryDirectory(prefix="proyecto-ada-")
RUTA_ADA = Path(ada_temporal.name)

# Copia de los archivos del repositorio, integrada por el generador del cuaderno.
FUENTES = (
{paquete}
)
for nombre, fuente in json.loads(base64.b64decode(FUENTES)).items():
    ruta = RUTA_ADA / nombre
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(fuente, encoding="utf-8", newline="\\n")

if str(RUTA_ADA / "src") not in sys.path:
    sys.path.insert(0, str(RUTA_ADA / "src"))
from demostracion_colab import mostrar_demo

cache_demo = {{}}
print("Entorno listo. Ejecuta la celda de Demostración en vivo.")
"""

FORMULARIO = """\
# @title Demostración en vivo { display-mode: "form" }
B = "576" # @param {type:"string"}
n = "100" # @param {type:"string"}
semilla = "11" # @param {type:"string"}
espacio = "2,2,3,3,4" # @param {type:"string"}
metodos = "Local, Rondas muestra" # @param {type:"string"}

from IPython.display import clear_output

clear_output(wait=False)
if "mostrar_demo" in globals():
    mostrar_demo(B, n, semilla, espacio, metodos, cache_demo)
else:
    print("Ejecuta primero la celda Preparar el entorno.")
"""

REPRODUCCION = """\
# @title Mostrar el botón de reproducción { display-mode: "form" }
import os

from IPython.display import Image, display
from ipywidgets import Button, Output

boton_campanas = Button(description="Ejecutar ambas campañas", icon="play",
                        layout={"width": "auto"})
salida_campanas = Output()

def reproducir_informe(boton):
    boton.disabled = True
    try:
        with salida_campanas:
            salida_campanas.clear_output(wait=True)
            resultados = RUTA_ADA / "reproduccion" / "resultados"
            tablas = RUTA_ADA / "reproduccion" / "tablas"
            for argumentos in (
                ("src/proyecto_ada.py", resultados),
                ("src/proyecto_ada.py", resultados / "anterior", "anterior"),
                ("src/tablas_informe.py", resultados, tablas),
            ):
                print(f"Ejecutando {argumentos[0]} ({argumentos[1]})…", flush=True)
                proceso = subprocess.run([sys.executable, *argumentos], cwd=RUTA_ADA,
                                         capture_output=True, text=True, encoding="utf-8",
                                         env={**os.environ, "PYTHONIOENCODING": "utf-8"})
                print(proceso.stdout)
                if proceso.returncode:
                    print(proceso.stderr)
                    return
            print(f"Cotejo histórico: {resultados / 'anterior' / 'cotejo_pdf.csv'}")
            print(f"Tablas: {tablas}")
            for ruta in sorted(resultados.glob("fig[1-6]_*.png")):
                display(Image(filename=str(ruta), width=760))
    finally:
        boton.disabled = False

boton_campanas.on_click(reproducir_informe)
display(boton_campanas, salida_campanas)
"""


def celda_md(texto, id_celda):
    return {"id": id_celda, "cell_type": "markdown", "metadata": {},
            "source": texto.splitlines(keepends=True)}


def celda_codigo(texto, id_celda):
    return {"id": id_celda, "cell_type": "code", "metadata": {}, "execution_count": None,
            "outputs": [], "source": texto.splitlines(keepends=True)}


def construir():
    fuentes = {nombre: (BASE / nombre).read_bytes().decode("utf-8") for nombre in ARCHIVOS}
    contenido = json.dumps(fuentes, ensure_ascii=False).encode("utf-8")
    paquete = "\n".join(f'    "{linea}"' for linea in wrap(base64.b64encode(contenido).decode(), 96))
    preparacion = PREPARACION.format(paquete=paquete)
    celdas = [
        celda_md(
            "# Búsqueda de configuraciones de prompts bajo presupuesto limitado\n"
            "Análisis y Diseño de Algoritmos · UNAL 2026-2\n\n"
            "Este cuaderno usa el oráculo sintético y funciona en CPU. "
            "Puedes subir el archivo `.ipynb` directamente a Colab.\n",
            "portada"),
        celda_md(
            "## Preparar el entorno\n"
            "Ejecuta esta celda una vez por sesión. Prepara el simulador a partir del código "
            "integrado en el cuaderno.\n",
            "preparar"),
        celda_codigo(preparacion, "entorno"),
        celda_md(
            "## Demostración en vivo\n"
            "Cambia los campos y ejecuta esta misma celda. La tabla y las gráficas se generan "
            "debajo del formulario.\n\n"
            "- **B** fija el máximo de consultas nuevas por heurística.\n"
            "- **n** elige cuántas instancias se usan para la búsqueda.\n"
            "- **semilla** fija la generación de las instancias y los sorteos de los métodos.\n"
            "- **espacio** indica las opciones por ranura, de 1 a 8, en orden Rol, Estrategia, "
            "Formato, Estilo y Cierre. Su producto es el número total de configuraciones **C**.\n"
            "- **metodos** permite escoger uno o varios de estos nombres separados por comas. "
            "Exhaustiva, Con poda, Uniforme, Rondas, Rondas muestra, Aleatoria y Local.\n\n"
            "En la tabla, las opciones de cada configuración se numeran desde cero. "
            "Para ver el efecto del presupuesto, compara el caso inicial con **B = 1152** "
            "sin cambiar los demás campos.\n",
            "demostracion"),
        celda_codigo(FORMULARIO, "formulario"),
        celda_md(
            "## Reproducir los experimentos del informe\n"
            "Ejecuta la celda para mostrar el botón **Ejecutar ambas campañas**. Pulsa el "
            "botón para correr la campaña principal y el cotejo histórico con los parámetros "
            "del informe. La corrida puede tomar varios minutos en CPU y produce CSV, tablas "
            "y las seis figuras del informe en el directorio temporal de esta sesión.\n",
            "experimentos"),
        celda_codigo(REPRODUCCION, "campanas"),
    ]
    return {"cells": celdas, "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"}, "colab": {"provenance": []}},
        "nbformat": 4, "nbformat_minor": 5}


def verificar(esperado):
    cuaderno = json.loads(CUADERNO.read_text(encoding="utf-8"))
    if cuaderno != esperado:
        sys.exit("El cuaderno está desactualizado. Ejecuta scripts/generar_cuaderno.py para regenerarlo.")

    preparacion = next(celda for celda in cuaderno["cells"] if celda["id"] == "entorno")
    arbol = ast.parse("".join(preparacion["source"]))
    paquete = next(nodo.value for nodo in arbol.body if isinstance(nodo, ast.Assign)
                   and isinstance(nodo.targets[0], ast.Name) and nodo.targets[0].id == "FUENTES")
    fuentes = json.loads(base64.b64decode(ast.literal_eval(paquete)))
    with tempfile.TemporaryDirectory() as tmp:
        for nombre in ARCHIVOS:
            contenido = fuentes[nombre].encode("utf-8")
            if contenido != (BASE / nombre).read_bytes():
                sys.exit(f"{nombre}: DIFERENTE")
            ruta = Path(tmp) / nombre
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_bytes(contenido)
            print(f"{nombre}: idéntico ({hashlib.sha256(contenido).hexdigest()[:12]})")
        salida = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "pruebas/validar.py"],
                                capture_output=True, encoding="utf-8", cwd=tmp)
        if salida.returncode:
            sys.exit(salida.stdout + salida.stderr)
        print("validar.py desde el cuaderno:", salida.stdout.strip().splitlines()[-1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verificar", action="store_true",
                        help="comprueba el cuaderno existente y prueba su copia integrada")
    opciones = parser.parse_args()
    cuaderno = construir()
    if opciones.verificar:
        verificar(cuaderno)
    else:
        CUADERNO.write_text(json.dumps(cuaderno, ensure_ascii=False, indent=1) + "\n",
                           encoding="utf-8", newline="\n")
        print("Escrito", CUADERNO)
