#!/usr/bin/env python3
"""Compara los CSV históricos y regenerados de las dos campañas."""

import argparse
import csv
from pathlib import Path

RELOJES = {"tiempo_s", "tiempo_generacion_s", "tiempo_validacion_s"}


def leer(ruta):
    with ruta.open(encoding="utf-8", newline="") as archivo:
        lector = csv.DictReader(archivo)
        return lector.fieldnames, list(lector)


def comparar(antes, despues, ruta, esperadas=None):
    columnas, originales = leer(antes / ruta)
    nuevas, actuales = leer(despues / ruta)
    campos = [c for c in columnas if c not in RELOJES]
    eliminadas = set(columnas) - set(nuevas)
    bien = not eliminadas and len(originales) == len(actuales)
    if esperadas is not None:
        bien &= len(actuales) == esperadas
    print(f"{ruta}: {len(originales)} filas anteriores, {len(actuales)} actuales")
    if eliminadas:
        print("Columnas eliminadas:", sorted(eliminadas))
    conteo = dict.fromkeys(campos, 0)
    for i in range(max(len(originales), len(actuales))):
        a = originales[i] if i < len(originales) else {}
        b = actuales[i] if i < len(actuales) else {}
        cambios = []
        for c in campos:
            if (a.get("tipo") == b.get("tipo") == "tiempo" and c == "valor_corrida_nueva"):
                continue
            if a.get(c) != b.get(c):
                conteo[c] += 1
                cambios.append(f"{c}: {a.get(c)!r} → {b.get(c)!r}")
                if not (c == "muestra_seleccion" and b.get("estado") == "sin_ganador"
                        and b.get(c) == "0"):
                    bien = False
        if cambios:
            clave = [b.get(c, a.get(c, "")) for c in ("escenario", "n", "semilla", "metodo")]
            print(f"  Fila {i+1} ({', '.join(clave)}):", ", ".join(cambios))
    print("  Celdas distintas:", ", ".join(f"{c}={n}" for c, n in conteo.items()))
    return bien


def principal():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("antes", type=Path)
    parser.add_argument("despues", type=Path)
    args = parser.parse_args()
    bien = True
    for carpeta, cantidad in ((Path(), 445), (Path("anterior"), 300)):
        for nombre in ("experimentos.csv", "resumen_promedios.csv"):
            bien &= comparar(args.antes, args.despues, carpeta / nombre,
                             cantidad if nombre == "experimentos.csv" else None)
    ruta = Path("anterior/cotejo_pdf.csv")
    bien &= comparar(args.antes, args.despues, ruta)
    _, cotejo = leer(args.despues / ruta)
    cifras = [r for r in cotejo if r["tipo"] != "tiempo"]
    iguales = sum(r["coincide"] == "sí" for r in cifras)
    print(f"Cotejo histórico: {iguales}/{len(cifras)} cifras no temporales coinciden.")
    return bien and iguales == len(cifras) == 56


if __name__ == "__main__":
    raise SystemExit(0 if principal() else 1)
