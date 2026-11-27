#!/usr/bin/env python3
"""Prueba heuristicas_oraculo.py con un oráculo SIMULADO de la misma interfaz.

El oráculo del curso necesita GPU. Aquí se reemplaza por un objeto con la
misma API (`evaluar(config, instancias, semilla)` que devuelve `.precision`)
cuyas respuestas salen del simulador de proyecto_ada.py. La celda debe elegir
la misma configuración y gastar las mismas consultas que las funciones del
simulador. Ejecutar:  python pruebas/probar_heuristicas_oraculo.py
"""

import sys
import types
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
import proyecto_ada as pa  # noqa: E402

RANURAS = ["rol", "estrategia", "formato", "estilo", "cierre"]


class ResultadoFalso:
    def __init__(self, precision, n):
        self.precision, self.n, self.trazas = precision, n, []


class OraculoFalso:
    """Misma interfaz que oraculo.Oraculo; responde con el simulador y tiene caché."""

    def __init__(self, preguntas):
        self.preguntas = preguntas
        self.cache = {}
        self.generadas = 0

    def evaluar(self, config, instancias, semilla=1):
        c = tuple(config[r] for r in RANURAS)
        res = []
        for x in instancias:
            clave = (c, config["temperatura"], x["id"], semilla)
            if clave not in self.cache:
                self.cache[clave] = pa.cumple(c, self.preguntas[x["id"]])
                self.generadas += 1
            res.append(self.cache[clave])
        return ResultadoFalso(sum(res) / len(res), len(res))


def correr_celda(metodo, semilla_datos):
    _, preguntas, _ = pa.generar_instancia(pa.K_BASE, 100, semilla_datos)
    modulo = types.ModuleType("oraculo")
    modulo.RANURAS = RANURAS
    modulo.CATALOGO = {r: [f"opción {i}" for i in range(8)] for r in RANURAS}
    sys.modules["oraculo"] = modulo
    oraculo = OraculoFalso(preguntas)
    codigo = (SRC / "heuristicas_oraculo.py").read_text(encoding="utf-8")
    codigo = codigo.replace('METODO = "local"', f'METODO = "{metodo}"')
    entorno = {"oraculo": oraculo, "busqueda": [{"id": j} for j in range(100)]}
    exec(compile(codigo, "heuristicas_oraculo.py", "exec"), entorno)
    return entorno, oraculo, preguntas


fallos = 0
for semilla in pa.SEMILLAS:
    ent, orac, preguntas = correr_celda("local", semilla)
    esperado = pa.busqueda_local(pa.K_BASE, preguntas, pa.B_CUADERNO)
    elegido = tuple(ent["mejor"][1][r] for r in RANURAS)
    ok = (elegido == esperado.config and ent["contador"].usadas == esperado.consultas
          == orac.generadas and ent["estado"] == esperado.estado)
    fallos += not ok
    print(f"[{'OK ' if ok else 'FALLA'}] local, semilla {semilla}: {elegido}, "
          f"{ent['contador'].usadas} consultas, {ent['estado']}")

    ent, orac, preguntas = correr_celda("rondas", semilla)
    esperado = pa.rondas_muestra(pa.K_BASE, preguntas, pa.B_CUADERNO, 2, semilla=1)
    elegido = tuple(ent["mejor"][1][r] for r in RANURAS)
    ok = (elegido == esperado.config and ent["contador"].usadas == esperado.consultas
          == orac.generadas)
    fallos += not ok
    print(f"[{'OK ' if ok else 'FALLA'}] rondas muestra, semilla {semilla}: {elegido}, "
          f"{ent['contador'].usadas} consultas")

print("Todas coinciden con el simulador." if not fallos else f"{fallos} diferencias.")
sys.exit(1 if fallos else 0)
