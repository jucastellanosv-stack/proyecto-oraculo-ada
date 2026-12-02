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
from demostracion_colab import mostrar_demo, mostrar_pequeno
import matplotlib.pyplot as plt
from IPython.display import clear_output

cache_demo = {{}}
print("Entorno listo. Ejecuta la celda de Demostración en vivo.")
"""

FORMULARIO = """\
# @title Demostración en vivo { display-mode: "form" }
from IPython.display import clear_output
clear_output(wait=False)

B = 576  # @param {type:"integer"}
n = 100  # @param {type:"integer"}
semilla = 11  # @param {type:"integer"}
Rol = 2  # @param {type:"slider", min:1, max:8, step:1}
Estrategia = 2  # @param {type:"slider", min:1, max:8, step:1}
Formato = 3  # @param {type:"slider", min:1, max:8, step:1}
Estilo = 3  # @param {type:"slider", min:1, max:8, step:1}
Cierre = 4  # @param {type:"slider", min:1, max:8, step:1}
Exhaustiva = False  # @param {type:"boolean"}
Con_poda = False  # @param {type:"boolean"}
Uniforme = False  # @param {type:"boolean"}
Rondas = False  # @param {type:"boolean"}
Rondas_muestra = True  # @param {type:"boolean"}
Aleatoria = False  # @param {type:"boolean"}
Local = True  # @param {type:"boolean"}

# Ajustes avanzados. Un cero en m_local indica que se usan las n instancias.
n0 = 2  # @param {type:"integer"}
m_local = 0  # @param {type:"integer"}
L = 10  # @param {type:"integer"}

if "RUTA_ADA" not in globals():
    print("Ejecuta primero la celda Preparar el entorno.")
else:
    try:
        metodos = [nombre for nombre, marcado in (("Exhaustiva", Exhaustiva), ("Con poda", Con_poda), ("Uniforme", Uniforme), ("Rondas", Rondas), ("Rondas muestra", Rondas_muestra), ("Aleatoria", Aleatoria), ("Local", Local)) if marcado]
        mostrar_demo(B, n, semilla, (Rol, Estrategia, Formato, Estilo, Cierre),
                     metodos, n0, m_local, L, cache_demo, RUTA_ADA / "demo")
    except Exception as error:
        plt.close("all")
        clear_output(wait=False)
        print(f"Corrige el formulario. {error}")
"""

PEQUENO = """\
# @title Caso pequeño editable { display-mode: "form" }
from IPython.display import clear_output
clear_output(wait=False)

P1 = ''  # @param {type:"string"}
P2 = 'Rol=0'  # @param {type:"string"}
P3 = 'Rol=1, Formato=1'  # @param {type:"string"}
B = 12  # @param {type:"integer"}
Exhaustiva = True  # @param {type:"boolean"}
Con_poda = True  # @param {type:"boolean"}
Local = True  # @param {type:"boolean"}

if "RUTA_ADA" not in globals():
    print("Ejecuta primero la celda Preparar el entorno.")
else:
    try:
        metodos = [nombre for nombre, marcado in (("Exhaustiva", Exhaustiva), ("Con poda", Con_poda), ("Local", Local)) if marcado]
        mostrar_pequeno((P1, P2, P3), B, metodos)
    except Exception as error:
        plt.close("all")
        clear_output(wait=False)
        print(f"Corrige el formulario. {error}")
"""

REPRODUCCION = """\
# @title Reproducir los experimentos { display-mode: "form" }
ejecutar_campanas = False  # @param {type:"boolean"}

import shutil
from IPython.display import HTML, Image, display

def reproducir_informe():
    carpeta = RUTA_ADA / "reproduccion"
    resultados = carpeta / "resultados"
    tablas = carpeta / "tablas"
    for paso, argumentos in (
        ("campaña principal", ("src/proyecto_ada.py", resultados)),
        ("campaña anterior", ("src/proyecto_ada.py", resultados / "anterior", "anterior")),
        ("tablas del informe", ("src/tablas_informe.py", resultados, tablas)),
    ):
        print(f"Ejecutando {paso}…", flush=True)
        salida = subprocess.run([sys.executable, *argumentos], cwd=RUTA_ADA,
                                capture_output=True, text=True)
        if salida.returncode:
            print(f"Falló el paso {paso} (código {salida.returncode}).")
            for linea in salida.stderr.splitlines()[-20:]:
                print(linea)
            return
    for ruta in sorted(resultados.glob("fig[1-6]_*.png")):
        display(Image(filename=str(ruta), width=760))
    archivo = Path(shutil.make_archive(str(RUTA_ADA / "campanas"), "zip", carpeta))
    print(f"Archivo de las campañas: {archivo}")
    try:
        from google.colab import files
    except ImportError:
        datos = base64.b64encode(archivo.read_bytes()).decode()
        display(HTML(f'<a download="campanas.zip" href="data:application/zip;base64,{datos}">Descargar campañas</a>'))
    else:
        files.download(str(archivo))

if ejecutar_campanas:
    reproducir_informe()
else:
    print("Marca ejecutar_campanas y ejecuta esta celda para reproducir el informe.")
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
            "En Colab, prepara el entorno una vez y después edita y ejecuta la demostración. "
            "La campaña larga se ejecuta aparte desde la última celda.\n",
            "portada"),
        celda_md("## Paso 1. Preparar el entorno (una vez por sesión)", "preparacion"),
        celda_codigo(preparacion, "entorno"),
        celda_md(
            "## Paso 2. Demostración en vivo: cambia los campos y ejecuta esta misma celda\n"
            "La tabla y las gráficas se generan "
            "debajo del formulario.\n\n"
            "- **B** fija el máximo de consultas nuevas por heurística.\n"
            "- **n** elige cuántas instancias se usan para la búsqueda.\n"
            "- **semilla** fija la generación de las instancias y los sorteos de los métodos.\n"
            "El documento Word usa Rol, Estrategia, Formato, Verificación y Recordatorio. "
            "En el oráculo del curso, Verificación y Recordatorio se fundieron en Cierre "
            "y se añadió Estilo. El producto de las cinco opciones determina |C|. "
            "Marca los métodos que quieras comparar.\n\n"
            "En la tabla, las opciones de cada configuración se numeran desde cero. "
            "Para ver el efecto del presupuesto, compara el caso inicial con **B = 1152** "
            "sin cambiar los demás campos.\n",
            "demostracion"),
        celda_codigo(FORMULARIO, "formulario"),
        celda_md("## Caso pequeño de la sección 2.1\n"
                 "Una regla vacía admite cualquier opción. Cambia P2 a Rol=1 para "
                 "comparar las cuatro configuraciones con el ejemplo inicial.", "ejemplo"),
        celda_codigo(PEQUENO, "pequeno"),
        celda_md(
            "## Reproducir los experimentos del informe\n"
            "Marca ejecutar_campanas y ejecuta la celda para correr la campaña "
            "principal y el cotejo histórico con los parámetros "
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
