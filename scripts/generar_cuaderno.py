#!/usr/bin/env python3
"""Construye Proyecto_ADA_Colab.ipynb a partir de los archivos .py del proyecto.

El cuaderno escribe en Colab los MISMOS archivos (celdas %%writefile) y luego
los ejecuta, de modo que script y cuaderno no pueden divergir. Con --verificar
se extraen las celdas del cuaderno, se comparan byte a byte con los .py y se
ejecuta validar.py desde esa copia.
"""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parents[1]
ARCHIVOS = ("src/proyecto_ada.py", "pruebas/validar.py", "src/tablas_informe.py",
            "src/heuristicas_oraculo.py", "pruebas/probar_heuristicas_oraculo.py")
CUADERNO = BASE / "notebooks" / "Proyecto_ADA_Colab.ipynb"


def celda_md(texto):
    return {"cell_type": "markdown", "metadata": {}, "source": texto.splitlines(keepends=True)}


def celda_codigo(texto):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": texto.splitlines(keepends=True)}


def construir():
    celdas = [celda_md(
        "# Búsqueda de configuraciones de prompts bajo presupuesto limitado\n"
        "Análisis y Diseño de Algoritmos, UNAL 2026-2.\n\n"
        "Estructura del repositorio del curso (Proyecto Oráculo): 5 ranuras x 8 opciones\n"
        "(C = 32 768), 100 instancias de búsqueda y 87 de validación. Las respuestas se\n"
        "**simulan** (no requiere GPU). Para el oráculo real use `src/heuristicas_oraculo.py`\n"
        "en la celda 4 del cuaderno del curso.\n\n"
        "Ejecute las celdas en orden. Las celdas `%%writefile` crean exactamente los mismos\n"
        "archivos `.py` del proyecto; después se valida, se corren los experimentos y se\n"
        "muestran las figuras. Si falta Matplotlib, ejecute `%pip install matplotlib==3.10.9` "
        "en una celda antes de la campaña.\n"),
        celda_codigo("from pathlib import Path\n"
                     "import subprocess\n"
                     "import sys\n"
                     "Path('src').mkdir(exist_ok=True)\n"
                     "Path('pruebas').mkdir(exist_ok=True)\n")]
    for nombre in ARCHIVOS:
        contenido = (BASE / nombre).read_text(encoding="utf-8")
        celdas.append(celda_md(f"## `{nombre}`\n"))
        celdas.append(celda_codigo(f"%%writefile {nombre}\n" + contenido))
    celdas += [
        celda_md("## Validación (debe terminar con 74/74) y prueba de la celda del oráculo\n"),
        celda_codigo("subprocess.run([sys.executable, 'pruebas/validar.py'], check=True)\n"
                     "subprocess.run([sys.executable, 'pruebas/probar_heuristicas_oraculo.py'], check=True)\n"),
        celda_md("## Experimentos de la campaña principal y del cotejo histórico\n"),
        celda_codigo("subprocess.run([sys.executable, 'src/proyecto_ada.py', 'resultados'], check=True)\n"
                     "subprocess.run([sys.executable, 'src/proyecto_ada.py', 'resultados/anterior', 'anterior'], check=True)\n"
                     "subprocess.run([sys.executable, 'src/tablas_informe.py', 'resultados', 'informe/fuente/tablas'], check=True)\n"),
        celda_md("## Resumen y figuras\n"),
        celda_codigo(
            "import csv, glob\n"
            "from IPython.display import Image, display\n"
            "filas = list(csv.DictReader(open('resultados/resumen_promedios.csv', encoding='utf-8')))\n"
            "for f in filas:\n"
            "    if f['escenario'] in ('variar_n', 'cuaderno') and f['n'] == '100':\n"
            "        if f['precision_n'] == '':\n"
            "            print(f\"{f['escenario']:9s} {f['metodo']:15s} sin ganador\")\n"
            "            continue\n"
            "        print(f\"{f['escenario']:9s} {f['metodo']:15s} B={f['B_heuristicas']:>7s} \"\n"
            "              f\"consultas={float(f['consultas']):10.1f} prec_n={float(f['precision_n']):.4f} \"\n"
            "              f\"validacion={float(f['precision_reserva']):.3f}\")\n"
            "for ruta in sorted(glob.glob('resultados/fig*.png')):\n"
            "    display(Image(ruta, width=650))\n"),
    ]
    for indice, celda in enumerate(celdas):
        celda["id"] = f"ada-{indice:02d}"
    cuaderno = {"cells": celdas, "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"}, "colab": {"provenance": []}},
        "nbformat": 4, "nbformat_minor": 5}
    with CUADERNO.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(cuaderno, fh, ensure_ascii=False, indent=1)
    print("Escrito", CUADERNO)


def verificar():
    cuaderno = json.loads(CUADERNO.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        temporal = Path(tmp)
        for celda in cuaderno["cells"]:
            texto = "".join(celda["source"])
            if celda["cell_type"] == "code" and texto.startswith("%%writefile "):
                primera, _, cuerpo = texto.partition("\n")
                nombre = primera.split()[1]
                ruta = temporal / nombre
                ruta.parent.mkdir(exist_ok=True)
                ruta.write_text(cuerpo, encoding="utf-8", newline="\n")
        for nombre in ARCHIVOS:
            a = hashlib.sha256((BASE / nombre).read_bytes()).hexdigest()
            b = hashlib.sha256((temporal / nombre).read_bytes()).hexdigest()
            print(f"{nombre}: {'idéntico' if a == b else 'DIFERENTE'} ({a[:12]})")
            if a != b:
                sys.exit(1)
        salida = subprocess.run([sys.executable, "-I", str(temporal / "pruebas" / "validar.py")],
                                capture_output=True, text=True, cwd=tmp)
        print("validar.py desde el cuaderno:", salida.stdout.strip().splitlines()[-1])
        if salida.returncode != 0:
            sys.exit(1)


if __name__ == "__main__":
    construir()
    if "--verificar" in sys.argv:
        verificar()
