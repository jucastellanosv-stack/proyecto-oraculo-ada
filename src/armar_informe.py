#!/usr/bin/env python3
"""Prepara la fuente LaTeX del informe y compila el PDF.

Uso (desde la raíz del repositorio):
    python3 src/armar_informe.py                # prepara y compila informe/informe-algoritmos.pdf
    python3 src/armar_informe.py --sin-compilar # solo prepara los archivos

Pasos:
1. Copia resultados/fig1..fig6*.png a informe/figuras/.
2. Convierte los prompts literales de informe/anexos/*.txt a informe/fuente/anexos/*.tex.
3. Comprueba que existan todos los archivos citados con \\input e \\includegraphics.
4. Escribe informe/informe_autonomo.tex, con secciones, tablas, cifras y anexos insertados,
   para pegarlo en Overleaf junto con las figuras.
5. Compila informe/informe.tex con latexmk en un directorio temporal y, solo si termina bien,
   reemplaza informe/informe-algoritmos.pdf. El registro queda en informe/informe.log.
"""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

RAIZ = Path(__file__).resolve().parents[1]
INFORME = RAIZ / "informe"
FIGURAS = INFORME / "figuras"
PDF = INFORME / "informe-algoritmos.pdf"
INPUT = re.compile(r"\\input\{([^{}]+)\}")
GRAFICO = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^{}]+)\}")
ESPECIALES = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "$": r"\$", "&": r"\&",
              "#": r"\#", "^": r"\^{}", "_": r"\_", "%": r"\%", "~": r"\textasciitilde{}"}


def copiar_figuras():
    FIGURAS.mkdir(exist_ok=True)
    for i in range(1, 7):
        archivos = sorted((RAIZ / "resultados").glob(f"fig{i}_*.png"))
        if len(archivos) != 1:
            sys.exit(f"Se esperaba exactamente una figura resultados/fig{i}_*.png.")
        shutil.copyfile(archivos[0], FIGURAS / archivos[0].name)


def escapar(texto):
    return "".join(ESPECIALES.get(c, c) for c in texto)


def texto_a_latex(texto):
    """Convierte un texto plano con viñetas «- », títulos y tablas «| a | b |» en LaTeX."""
    salida, lista, tabla = [], False, []

    def cerrar_lista():
        nonlocal lista
        if lista:
            salida.append(r"\end{itemize}")
            lista = False

    def cerrar_tabla():
        if not tabla:
            return
        filas = [[escapar(c.strip()) for c in f.strip().strip("|").split("|")] for f in tabla
                 if not re.fullmatch(r"\|[\s\-|:]+\|", f.strip())]
        columnas = max(len(f) for f in filas)
        salida.append(r"\begin{center}\begin{tabular}{" + "r" * columnas + "}")
        for i, f in enumerate(filas):
            salida.append(" & ".join(f) + r" \\" + (r" \hline" if i == 0 else ""))
        salida.append(r"\end{tabular}\end{center}")
        tabla.clear()

    for linea in texto.splitlines():
        s = linea.strip()
        if s.startswith("|"):
            cerrar_lista()
            tabla.append(s)
            continue
        cerrar_tabla()
        if not s:
            cerrar_lista()
            salida.append("")
        elif s.startswith("## ") or re.fullmatch(r"\d+\. [^.]{3,60}", s):
            cerrar_lista()
            salida.append(r"\par\smallskip\textbf{" + escapar(s.lstrip("# ")) + r"}\par")
        elif s.startswith("- "):
            if not lista:
                salida.append(r"\begin{itemize}[leftmargin=1.2em,itemsep=1pt]")
                lista = True
            salida.append(r"\item " + escapar(s[2:]))
        else:
            cerrar_lista()
            salida.append(escapar(s))
    cerrar_lista()
    cerrar_tabla()
    return ("% Generado por src/armar_informe.py desde informe/anexos/*.txt; no editar.\n"
            "\\begin{small}\\begin{quote}\\sloppy\n" + "\n".join(salida) + "\n\\end{quote}\\end{small}\n")


def convertir_anexos():
    destino = INFORME / "fuente" / "anexos"
    destino.mkdir(parents=True, exist_ok=True)
    for origen in sorted((INFORME / "anexos").glob("*.txt")):
        texto = origen.read_text(encoding="utf-8")
        (destino / f"{origen.stem}.tex").write_text(texto_a_latex(texto), encoding="utf-8",
                                                    newline="\n")


def ruta_input(nombre):
    ruta = INFORME / nombre
    return ruta if ruta.suffix else ruta.with_suffix(".tex")


def _sustituir(fuente, pila):
    """Inserta recursivamente cada \\input y comprueba que existan las figuras."""
    partes, inicio = [], 0
    for c in INPUT.finditer(fuente):
        partes.append(fuente[inicio:c.start()])
        ruta = ruta_input(c.group(1))
        if not ruta.is_file():
            sys.exit(f"Falta el archivo citado por \\input: {ruta.relative_to(RAIZ)}")
        if ruta in pila:
            sys.exit(f"Inclusión circular: {ruta}")
        contenido = ruta.read_text(encoding="utf-8")
        for grafico in GRAFICO.findall(contenido):
            if not (FIGURAS / grafico).is_file():
                sys.exit(f"Falta la figura citada: informe/figuras/{grafico}")
        partes.append(f"% --- {ruta.relative_to(INFORME)} ---\n"
                      + _sustituir(contenido, pila + (ruta,)))
        inicio = c.end()
    partes.append(fuente[inicio:])
    return "".join(partes)


def compilar():
    if shutil.which("latexmk") is None or shutil.which("pdflatex") is None:
        sys.exit("Falta LaTeX: instale TeX Live con latexmk, texlive-latex-extra, "
                 "texlive-lang-spanish y texlive-science. El PDF existente no se modificó.")
    # Fecha fija en los metadatos del PDF para que dos compilaciones de la misma fuente
    # produzcan el mismo archivo byte a byte (pdfTeX respeta SOURCE_DATE_EPOCH).
    entorno = {**os.environ, "SOURCE_DATE_EPOCH": os.environ.get("SOURCE_DATE_EPOCH", "1796169600"),
               "FORCE_SOURCE_DATE": "1"}
    with tempfile.TemporaryDirectory(prefix="informe-") as carpeta:
        proceso = subprocess.run(
            ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error",
             f"-outdir={carpeta}", "informe.tex"],
            cwd=INFORME, capture_output=True, text=True, errors="replace", env=entorno)
        registro = Path(carpeta) / "informe.log"
        if registro.exists():
            shutil.copyfile(registro, INFORME / "informe.log")
        if proceso.returncode:
            print(proceso.stdout[-3000:])
            sys.exit("La compilación falló; revise informe/informe.log. El PDF existente no se modificó.")
        shutil.copyfile(Path(carpeta) / "informe.pdf", PDF)
    log = (INFORME / "informe.log").read_text(encoding="utf-8", errors="replace")
    indefinidas = re.findall(r"(?:Reference|Citation) `[^']+' on page \d+ undefined", log)
    if indefinidas:
        sys.exit("Referencias indefinidas:\n" + "\n".join(sorted(set(indefinidas))))
    paginas = re.search(r"Output written on .*?\((\d+) pages", log)
    print(f"Informe compilado: {PDF.relative_to(RAIZ)}"
          + (f" ({paginas.group(1)} páginas)" if paginas else ""))


def principal():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sin-compilar", action="store_true",
                        help="solo copia figuras, convierte anexos y escribe la versión autónoma")
    opciones = parser.parse_args()
    copiar_figuras()
    convertir_anexos()
    fuente = (INFORME / "informe.tex").read_text(encoding="utf-8")
    autonomo = _sustituir(fuente, ())
    autonomo = autonomo.replace(r"\graphicspath{{figuras/}}", r"\graphicspath{{figuras/}{./}}")
    (INFORME / "informe_autonomo.tex").write_text(
        "% Versión autónoma generada por src/armar_informe.py. Para Overleaf: subir este archivo\n"
        "% y las seis figuras fig*.png a la misma carpeta (o a figuras/).\n" + autonomo,
        encoding="utf-8", newline="\n")
    print("Fuente preparada: informe/informe_autonomo.tex y informe/figuras/")
    if not opciones.sin_compilar:
        compilar()


if __name__ == "__main__":
    principal()
