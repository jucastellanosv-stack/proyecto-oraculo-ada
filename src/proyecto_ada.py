#!/usr/bin/env python3
"""Búsqueda de configuraciones de prompts bajo presupuesto limitado.

Proyecto de Análisis y Diseño de Algoritmos (UNAL, 2026-2).

Estructura tomada del repositorio del curso (Proyecto Oráculo,
DanielMelo404/Proyecto-Oraculo-AyD, copia en JuManoel/ADA-2026-2-GP01):

* cinco ranuras Rol, Estrategia, Formato, Estilo y Cierre (en el oráculo,
  «cierre» funde las antiguas Verificación y Recordatorio), con ocho opciones
  cada una: C = 8^5 = 32 768 configuraciones (oraculo.espacio());
* 100 instancias de búsqueda y 87 de validación (datos_visibles.json);
* temperatura opcional con tres niveles (0.0, 0.3, 0.7): C = 98 304;
* puntuación todo-o-nada y caché: una pareja (configuración, instancia) ya
  generada no se vuelve a pagar;
* el cuaderno del curso usa un tope de 100 evaluaciones de 100 instancias,
  es decir, 10 000 consultas (B_CUADERNO).

El oráculo real genera respuestas con un modelo de lenguaje en GPU. Aquí, sin
GPU, las respuestas se SIMULAN con las reglas del informe anterior: por
ranura, una pregunta restringe a una sola opción con probabilidad 0,55; la
opción preferida (la «limpia» del oráculo) pesa 4 y las demás 1.

Los parámetros del informe anterior (k = (2,2,3,3,4), C = 144, n = 150,
B = 1152, m = 8, reserva de 100) se conservan en la campaña «anterior», que
solo sirve para comprobar que esta reconstrucción reproduce las cifras del PDF.

Convención de índices: el pseudocódigo del informe numera desde 1; aquí desde
0. La opción 1 de una ranura es el valor 0 y la pregunta j es preguntas[j-1].

La búsqueda y las pruebas usan solo la biblioteca estándar; las figuras usan
matplotlib.
"""

from __future__ import annotations

import csv
import itertools
import json
import math
import os
import platform
import random
import statistics
import sys
import time
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Estructura del Proyecto Oráculo (repositorio del curso)
# ---------------------------------------------------------------------------
CATEGORIAS = ("Rol", "Estrategia", "Formato", "Estilo", "Cierre")
K_BASE = (8, 8, 8, 8, 8)          # C = 32 768
N_BASE = 100                      # instancias de búsqueda
N_RESERVA = 87                    # instancias de validación
B_CUADERNO = 10_000               # 100 evaluaciones x 100 instancias
FACTOR_B = 8                      # presupuesto amplio B = 8C (regla del informe anterior)
N0_RONDAS = 2
LIMITE_PASADAS = 10
SEMILLAS = (11, 22, 33, 44, 55)
P_RESTRINGIR = 0.55
PESO_PREFERIDA = 4
REPETICIONES_TIEMPO = 3           # se reporta la mediana de 3 cronometrajes

VALORES_N = (20, 40, 60, 80, 100)
K_POR_C = {                       # n = 100; hasta ocho opciones por ranura
    2048: (4, 4, 4, 4, 8),
    4096: (4, 4, 4, 8, 8),
    8192: (4, 4, 8, 8, 8),
    16384: (4, 8, 8, 8, 8),
    32768: (8, 8, 8, 8, 8),
}
K_TEMPERATURA = (8, 8, 8, 8, 8, 3)  # C = 98 304
PRESUPUESTOS_COMPARACION = (10_000, 32_768, 65_536, 131_072, 262_144, 524_288)

# ---------------------------------------------------------------------------
# Parámetros del informe anterior (solo para el cotejo de la reconstrucción)
# ---------------------------------------------------------------------------
K_ANTERIOR = (2, 2, 3, 3, 4)
N_ANTERIOR = 150
B_ANTERIOR = 1152
M_ANTERIOR = 8
N_RESERVA_ANTERIOR = 100
VALORES_N_ANTERIOR = (25, 50, 100, 150, 300)
K_POR_C_ANTERIOR = {32: (2, 2, 2, 2, 2), 72: (2, 2, 2, 3, 3), 144: (2, 2, 3, 3, 4),
                    324: (3, 3, 3, 3, 4), 1024: (4, 4, 4, 4, 4)}
K_TEMPERATURA_ANTERIOR = (2, 2, 3, 3, 4, 3)
K_3840 = (4, 4, 4, 6, 10)

SIN_GANADOR = None
DESCONOCIDO = 2                   # valor de una pareja aún no consultada


# ---------------------------------------------------------------------------
# Simulador
# ---------------------------------------------------------------------------
def producto(valores) -> int:
    """C = k_1 * k_2 * ... * k_d (principio de multiplicación)."""
    total = 1
    for v in valores:
        total *= v
    return total


def configuraciones(k):
    """Enumera las C tuplas en orden lexicográfico (índices desde 0)."""
    return list(itertools.product(*(range(ki) for ki in k)))


def config_de_indice(indice, k):
    """Tupla número `indice` (desde 0) en orden lexicográfico, sin enumerar."""
    valores = []
    for ki in reversed(k):
        indice, v = divmod(indice, ki)
        valores.append(v)
    return tuple(reversed(valores))


def generar_preferidas(k, rng):
    """Una opción preferida («limpia») por ranura, fija para toda la instancia."""
    return tuple(rng.randrange(ki) for ki in k)


def generar_pregunta(k, preferidas, rng):
    """Reglas de una pregunta: una máscara de opciones permitidas por ranura.

    Con probabilidad P_RESTRINGIR la ranura queda restringida a UNA opción,
    elegida con peso PESO_PREFERIDA para la preferida y 1 para las demás.
    En otro caso se permiten todas. La máscara es un entero cuyo bit v vale 1
    si la opción v está permitida (en el pseudocódigo: un conjunto).
    """
    mascaras = []
    for ki, pref in zip(k, preferidas):
        if rng.random() < P_RESTRINGIR:
            pesos = [PESO_PREFERIDA if v == pref else 1 for v in range(ki)]
            elegida = rng.choices(range(ki), weights=pesos, k=1)[0]
            mascaras.append(1 << elegida)
        else:
            mascaras.append((1 << ki) - 1)
    return tuple(mascaras)


def generar_preguntas(k, cantidad, preferidas, rng):
    return [generar_pregunta(k, preferidas, rng) for _ in range(cantidad)]


def generar_instancia(k, n, semilla, n_reserva=N_RESERVA):
    """Genera (preferidas, preguntas de búsqueda, preguntas de reserva).

    Un solo generador random.Random(semilla): primero las preferidas, luego las
    n preguntas de búsqueda y a continuación las n_reserva de reserva. Este
    orden reproduce las precisiones de reserva del informe anterior. Con la
    misma semilla las búsquedas son anidadas (las primeras 20 de n = 100 son
    las de n = 20); la reserva cambia con n porque continúa la secuencia.
    """
    rng = random.Random(semilla)
    preferidas = generar_preferidas(k, rng)
    busqueda = generar_preguntas(k, n, preferidas, rng)
    reserva = generar_preguntas(k, n_reserva, preferidas, rng)
    return preferidas, busqueda, reserva


def cumple(config, pregunta) -> int:
    """x(c, j) = 1 si cada opción de c está permitida en la pregunta j (todo-o-nada)."""
    for valor, mascara in zip(config, pregunta):
        if not (mascara >> valor) & 1:
            return 0
    return 1


def permitido(mascara, valor) -> bool:
    return bool((mascara >> valor) & 1)


def precision_esperada(config, k, preferidas):
    """Acc_fut(c) = E_J[x(c, J)] bajo la distribución del generador.

    Las ranuras son independientes dentro de una pregunta, así que
    P(x = 1) = prod_i P(c_i en A_{J,i}), con
    P(c_i en A_{J,i}) = (1 - p) + p * w(c_i) / (k_i - 1 + PESO_PREFERIDA),
    donde w = PESO_PREFERIDA si c_i es la preferida y 1 en otro caso.
    """
    total = 1.0
    for ci, ki, pref in zip(config, k, preferidas):
        w = PESO_PREFERIDA if ci == pref else 1
        total *= (1 - P_RESTRINGIR) + P_RESTRINGIR * w / (ki - 1 + PESO_PREFERIDA)
    return total


# ---------------------------------------------------------------------------
# Evaluador con presupuesto y memoria (equivale al caché del oráculo)
# ---------------------------------------------------------------------------
class PresupuestoAgotado(Exception):
    pass


class Consultas:
    """Cuenta consultas nuevas, guarda resultados y lleva lecturas de memoria.

    memoria[c] es un bytearray que crece solo hasta la última pregunta
    consultada de c: la posición j vale 0 o 1 si la pareja (c, j) ya se
    consultó y DESCONOCIDO si no. Así, tocar una configuración con t preguntas
    cuesta O(t) tiempo y espacio, no O(n).
    Invariante: 0 <= usadas <= B y usadas es el número de parejas conocidas.
    """

    def __init__(self, preguntas, B):
        self.preguntas = preguntas
        self.n = len(preguntas)
        self.B = B
        self.usadas = 0
        self.lecturas = 0
        self.memoria = {}

    @property
    def restante(self):
        return self.B - self.usadas

    def nuevas_necesarias(self, config, inicio, fin):
        fila = self.memoria.get(config)
        if fila is None:
            return fin - inicio
        largo = len(fila)
        dentro = fila.count(DESCONOCIDO, inicio, min(fin, largo)) if inicio < largo else 0
        return dentro + max(0, fin - max(inicio, largo))

    def resultado(self, config, j):
        fila = self.memoria.get(config)
        if fila is not None and j < len(fila) and fila[j] != DESCONOCIDO:
            self.lecturas += 1
            return fila[j]
        if self.usadas >= self.B:
            raise PresupuestoAgotado
        if fila is None:
            fila = bytearray()
            self.memoria[config] = fila
        if len(fila) <= j:
            fila.extend(bytes([DESCONOCIDO]) * (j + 1 - len(fila)))
        self.usadas += 1
        x = cumple(config, self.preguntas[j])
        fila[j] = x
        return x

    def aciertos(self, config, t, inicio=0):
        """Aciertos de config en las preguntas inicio..t-1 (consulta solo las nuevas)."""
        if inicio == 0 and config not in self.memoria and t <= self.restante:
            # Camino rápido para una configuración nueva: las t parejas son nuevas.
            preguntas = self.preguntas
            fila = bytearray(cumple(config, preguntas[j]) for j in range(t))
            self.memoria[config] = fila
            self.usadas += t
            return sum(fila)
        return sum(self.resultado(config, j) for j in range(inicio, t))


@dataclass
class Resultado:
    metodo: str
    config: tuple | None
    aciertos_sel: int
    muestra_sel: int
    consultas: int
    limite: int
    estado: str
    revisiones: int = 0
    podadas: int = 0
    lecturas: int = 0
    extra: dict = field(default_factory=dict)
    registro: dict = field(default_factory=dict, repr=False)  # config -> bytearray

    @property
    def sobrante(self):
        return self.limite - self.consultas

    def asignacion(self):
        """m_c: consultas que recibió cada configuración (salida del enunciado)."""
        m_c = {}
        for c, fila in self.registro.items():
            conocidas = len(fila) - fila.count(DESCONOCIDO)
            if conocidas:
                m_c[c] = conocidas
        return m_c

    def pares(self):
        """Parejas (configuración, pregunta) consultadas."""
        for c, fila in self.registro.items():
            for j, v in enumerate(fila):
                if v != DESCONOCIDO:
                    yield (c, j)


def _cerrar(res, cons):
    if res.config is SIN_GANADOR:
        res.estado = "sin_ganador"
        res.muestra_sel = 0
    res.lecturas = cons.lecturas
    res.registro = cons.memoria
    return res


# ---------------------------------------------------------------------------
# A. Búsqueda exhaustiva (referencia)
# ---------------------------------------------------------------------------
def exhaustiva(k, preguntas, B=None):
    """Evalúa cada configuración en las n preguntas.

    Con memoria vacía evalúa H = min(C, piso(B/n)) hojas y Q = n*H; con
    B >= C*n, Q = C*n.
    """
    n = len(preguntas)
    C = producto(k)
    if B is None:
        B = C * n
    cons = Consultas(preguntas, B)
    mejor, mejor_aciertos = SIN_GANADOR, -1
    tabla = {}
    estado = "completo"
    for c in itertools.product(*(range(ki) for ki in k)):
        if cons.restante < n:
            estado = "presupuesto_agotado"
            break
        a = cons.aciertos(c, n)
        tabla[c] = a
        if a > mejor_aciertos:          # estricto: conserva el primero en empate
            mejor, mejor_aciertos = c, a
    res = Resultado("Exhaustiva", mejor, max(mejor_aciertos, 0), n, cons.usadas, B, estado)
    return _cerrar(res, cons), tabla


# ---------------------------------------------------------------------------
# A. Backtracking con poda por cota superior U(p)
# ---------------------------------------------------------------------------
def backtracking_poda(k, preguntas, B=None):
    """Recorrido en profundidad (pila implícita = LIFO) con cota U(p).

    U(p) = número de preguntas cuyas reglas aceptan todas las opciones del
    prefijo p. Se poda el hijo si U(hijo) <= mejorAciertos.
    revisiones: comprobaciones «¿la opción v está permitida en la pregunta j?»
    hechas para calcular cotas en niveles internos (no son consultas).
    """
    d, n = len(k), len(preguntas)
    if B is None:
        B = producto(k) * n
    cons = Consultas(preguntas, B)
    estado = {"mejor": SIN_GANADOR, "mejorAciertos": -1, "revisiones": 0,
              "podadas": 0, "hojas": 0, "agotado": False}

    def visitar(prefijo, compatibles):
        i = len(prefijo)                      # categoría que toca decidir (0..d)
        if i == d:                            # caso base: hoja = configuración
            if cons.restante < n:
                estado["agotado"] = True
                return
            a = cons.aciertos(prefijo, n)
            estado["hojas"] += 1
            if a > estado["mejorAciertos"]:
                estado["mejor"], estado["mejorAciertos"] = prefijo, a
            return
        for valor in range(k[i]):
            if estado["agotado"]:
                return
            hijo = prefijo + (valor,)
            if i < d - 1:                     # nivel interno: calcular U(hijo)
                nuevos = [j for j in compatibles if (preguntas[j][i] >> valor) & 1]
                estado["revisiones"] += len(compatibles)
                if len(nuevos) > estado["mejorAciertos"]:
                    visitar(hijo, nuevos)
                else:
                    estado["podadas"] += 1
            else:                             # última categoría: se evalúa la hoja
                visitar(hijo, compatibles)

    visitar((), list(range(n)))
    final = "presupuesto_agotado" if estado["agotado"] else "completo"
    res = Resultado("Con poda", estado["mejor"], max(estado["mejorAciertos"], 0), n,
                    cons.usadas, B, final, revisiones=estado["revisiones"],
                    podadas=estado["podadas"], extra={"hojas_evaluadas": estado["hojas"]})
    return _cerrar(res, cons)


def cota_revisiones(k, n):
    """n * sum_{l=1}^{d-1} P_l con P_l = k_1 * ... * k_l."""
    total, P = 0, 1
    for ki in k[:-1]:
        P *= ki
        total += P
    return n * total


# ---------------------------------------------------------------------------
# B. Descarte por rondas (Successive Halving)
# ---------------------------------------------------------------------------
def plan_rondas(C, n, n0, B=None):
    """Tabla teórica de rondas: a_r, t_r, costo a_r*(t_r - t_anterior).

    Solo depende de C, n, n0 y B, no de las respuestas.
    """
    filas, activos, anterior, objetivo, gastado = [], C, 0, min(n0, n), 0
    while activos > 0:
        costo = activos * (objetivo - anterior)
        cabe = B is None or gastado + costo <= B
        filas.append({"r": len(filas), "a_r": activos, "t_r": objetivo,
                      "nuevas_por_candidata": objetivo - anterior, "costo": costo,
                      "cabe": cabe})
        if not cabe:
            break
        gastado += costo
        if activos == 1 or objetivo == n:
            break
        activos = math.ceil(activos / 2)
        if activos == 1:
            break
        anterior, objetivo = objetivo, min(n, 2 * objetivo)
    return filas, gastado


def rondas(k, preguntas, B, n0=N0_RONDAS, candidatas=None, nombre="Rondas"):
    """Descarte por rondas. Por omisión parte de las C configuraciones."""
    n = len(preguntas)
    cons = Consultas(preguntas, B)
    activos = sorted(candidatas) if candidatas is not None else configuraciones(k)
    anterior, objetivo = 0, min(n0, n)
    ganador, aciertos_g, muestra_g = SIN_GANADOR, 0, 0
    estado, hechas = "completo", 0
    while activos:
        costo = len(activos) * (objetivo - anterior)
        if costo > cons.restante:
            estado = "presupuesto_agotado"
            break
        puntaje = {c: cons.aciertos(c, objetivo) for c in activos}
        hechas += 1
        activos.sort(key=lambda c: (-puntaje[c], c))   # desempate lexicográfico
        ganador, aciertos_g, muestra_g = activos[0], puntaje[activos[0]], objetivo
        if len(activos) == 1 or objetivo == n:
            break
        activos = activos[: math.ceil(len(activos) / 2)]
        if len(activos) == 1:
            break
        anterior, objetivo = objetivo, min(n, 2 * objetivo)
    if ganador is SIN_GANADOR:
        estado = "sin_ganador"
    res = Resultado(nombre, ganador, aciertos_g, muestra_g, cons.usadas, B, estado,
                    extra={"rondas_completas": hechas,
                           "a0": len(candidatas) if candidatas is not None else producto(k)})
    return _cerrar(res, cons)


def candidatas_que_caben(C, n, n0, B):
    """Mayor a0 (C o una potencia de 2 menor que C) cuyo plan completo cabe en B."""
    if plan_rondas(C, n, n0)[1] <= B:
        return C
    a = 0
    p = 1
    while p < C:
        if plan_rondas(p, n, n0)[1] <= B:
            a = p
        p *= 2
    return a


def rondas_muestra(k, preguntas, B, n0=N0_RONDAS, semilla=0):
    """Rondas sobre una muestra aleatoria de a0 configuraciones que cabe en B.

    Es la forma de usar el descarte por rondas cuando B < C*n0 (por ejemplo,
    con el tope de 10 000 consultas del cuaderno del curso).
    """
    C, n = producto(k), len(preguntas)
    a0 = candidatas_que_caben(C, n, n0, B)
    if a0 == 0:
        res = Resultado("Rondas muestra", SIN_GANADOR, 0, 0, 0, B, "sin_ganador",
                        extra={"a0": 0})
        return res
    if a0 == C:
        candidatas = configuraciones(k)
    else:
        rng = random.Random(2_000_003 + semilla)
        candidatas = [config_de_indice(i, k) for i in rng.sample(range(C), a0)]
    return rondas(k, preguntas, B, n0, candidatas, nombre="Rondas muestra")


# ---------------------------------------------------------------------------
# Búsqueda aleatoria (ejemplo del cuaderno del curso, celda 4)
# ---------------------------------------------------------------------------
def aleatoria(k, preguntas, B, semilla=0):
    """Sortea configuraciones sin repetición y mide cada una en las n preguntas.

    Q = n * min(C, piso(B/n)). En empate conserva la primera sorteada.
    """
    C, n = producto(k), len(preguntas)
    cons = Consultas(preguntas, B)
    evaluaciones = min(C, B // n) if n else 0
    if evaluaciones == 0:
        return Resultado("Aleatoria", SIN_GANADOR, 0, 0, 0, B, "sin_ganador")
    rng = random.Random(3_000_017 + semilla)
    mejor, mayor = SIN_GANADOR, -1
    for indice in rng.sample(range(C), evaluaciones):
        c = config_de_indice(indice, k)
        a = cons.aciertos(c, n)
        if a > mayor:
            mejor, mayor = c, a
    res = Resultado("Aleatoria", mejor, mayor, n, cons.usadas, B, "completo",
                    extra={"evaluaciones": evaluaciones})
    return _cerrar(res, cons)


# ---------------------------------------------------------------------------
# C. Búsqueda local por coordenadas
# ---------------------------------------------------------------------------
def busqueda_local(k, preguntas, B, m=None, limite_pasadas=LIMITE_PASADAS,
                   inicial=None):
    """Ascenso por coordenadas con muestra fija de m preguntas (por omisión, todas)."""
    d = len(k)
    m = len(preguntas) if m is None else min(m, len(preguntas))
    cons = Consultas(preguntas, B)
    actual = tuple(inicial) if inicial is not None else tuple(0 for _ in k)
    if m == 0 or cons.nuevas_necesarias(actual, 0, m) > cons.restante:
        return Resultado("Local", SIN_GANADOR, 0, 0, cons.usadas, B, "sin_ganador",
                         extra={"m": m, "pasadas": 0})
    p_actual = cons.aciertos(actual, m)
    estado, pasadas = "limite_pasadas", 0
    for _ in range(limite_pasadas):
        pasadas += 1
        cambio = False
        for i in range(d):
            mejor, mejor_p = actual, p_actual
            for valor in range(k[i]):
                vecino = actual[:i] + (valor,) + actual[i + 1:]
                if cons.nuevas_necesarias(vecino, 0, m) > cons.restante:
                    res = Resultado("Local", mejor, mejor_p, m, cons.usadas, B,
                                    "presupuesto_agotado",
                                    extra={"m": m, "pasadas": pasadas})
                    return _cerrar(res, cons)
                p = cons.aciertos(vecino, m)
                if p > mejor_p:                       # solo mejoras estrictas
                    mejor, mejor_p = vecino, p
            if mejor != actual:
                actual, p_actual, cambio = mejor, mejor_p, True
        if not cambio:
            estado = "convergencia"
            break
    res = Resultado("Local", actual, p_actual, m, cons.usadas, B, estado,
                    extra={"m": m, "pasadas": pasadas})
    return _cerrar(res, cons)


def cota_local(k, m, L):
    S = sum(ki - 1 for ki in k)
    return m * min(producto(k), 1 + L * S)


# ---------------------------------------------------------------------------
# D. Reparto uniforme
# ---------------------------------------------------------------------------
def uniforme(k, preguntas, B):
    C, n = producto(k), len(preguntas)
    m = min(n, B // C)
    cons = Consultas(preguntas, B)
    if m == 0:
        return Resultado("Uniforme", SIN_GANADOR, 0, 0, 0, B, "sin_ganador", extra={"m": 0})
    mejor, mayor = SIN_GANADOR, -1
    for c in itertools.product(*(range(ki) for ki in k)):
        a = cons.aciertos(c, m)
        if a > mayor:
            mejor, mayor = c, a
    res = Resultado("Uniforme", mejor, mayor, m, cons.usadas, B, "completo", extra={"m": m})
    return _cerrar(res, cons)


# ---------------------------------------------------------------------------
# Coordinación de experimentos
# ---------------------------------------------------------------------------
METODOS_8C = ("Exhaustiva", "Con poda", "Uniforme", "Rondas", "Local")
METODOS_CUADERNO = ("Uniforme", "Aleatoria", "Rondas muestra", "Local")
METODOS_PRESUPUESTO = ("Uniforme", "Rondas", "Rondas muestra", "Aleatoria", "Local")


def cronometrar(funcion, repeticiones=REPETICIONES_TIEMPO):
    """Ejecuta varias veces la MISMA búsqueda y devuelve (resultado, mediana s)."""
    tiempos, salida = [], None
    for _ in range(repeticiones):
        salida = None
        t0 = time.perf_counter()
        salida = funcion()
        tiempos.append(time.perf_counter() - t0)
    return salida, statistics.median(tiempos)


def evaluar_reserva(config, reserva):
    """Precisión en la reserva; cuesta len(reserva) consultas fuera de B."""
    if config is SIN_GANADOR or not reserva:
        return None, 0
    return sum(cumple(config, q) for q in reserva) / len(reserva), len(reserva)


K_PEQUENO = (2, 1, 2, 1, 1)


def tabla_caso_pequeno(reglas):
    """Convierte las reglas en máscaras y evalúa las cuatro configuraciones."""
    preguntas = []
    for j, regla in enumerate(reglas, 1):
        mascaras = [3, 1, 3, 1, 1]
        if not isinstance(regla, str):
            raise ValueError(f"P{j} debe contener texto.")
        for condicion in regla.split(",") if regla.strip() else ():
            partes = [v.strip() for v in condicion.split("=")]
            if len(partes) != 2 or partes[0] not in ("Rol", "Formato") or partes[1] not in ("0", "1"):
                raise ValueError(f"P{j}: usa Rol=0 o Formato=1, con valores 0 o 1 y comas entre condiciones.")
            i = CATEGORIAS.index(partes[0])
            if mascaras[i] != 3:
                raise ValueError(f"P{j}: la ranura {partes[0]} aparece dos veces.")
            mascaras[i] = 1 << int(partes[1])
        preguntas.append(tuple(mascaras))
    tabla = {c: tuple(cumple(c, p) for p in preguntas) for c in configuraciones(K_PEQUENO)}
    return preguntas, tabla


def clave_referencia(k, n, semilla, n_reserva):
    return k, n, semilla, n_reserva, P_RESTRINGIR, PESO_PREFERIDA


def correr_caso(escenario, k, n, semilla, B, metodos=METODOS_8C, n0=N0_RONDAS,
                m_local=None, limite_pasadas=LIMITE_PASADAS, n_reserva=N_RESERVA,
                repeticiones=REPETICIONES_TIEMPO, cache_referencia=None, *,
                reutilizar_referencia_medida=False, tiempos=None):
    """Corre los métodos pedidos sobre una instancia y devuelve una fila por método.

    La referencia exhaustiva se calcula una vez por (k, n, semilla, n_reserva) y
    se comparte (cache_referencia). Por defecto, al pedir «Exhaustiva» se repite
    su medición. La demostración puede reutilizarla para la misma instancia
    cuando pide un solo cronometraje.
    """
    if n <= 0:
        raise ValueError("n debe ser positivo: la precisión sobre 0 preguntas no está definida")
    inicio = time.perf_counter()
    preferidas, busqueda, reserva = generar_instancia(k, n, semilla, n_reserva)
    generacion = time.perf_counter() - inicio
    if tiempos is not None:
        tiempos["generacion"] += generacion
    C = producto(k)
    cache = cache_referencia if cache_referencia is not None else {}
    clave = clave_referencia(k, n, semilla, n_reserva)
    medir_exhaustiva = "Exhaustiva" in metodos and (
        not reutilizar_referencia_medida or repeticiones != 1)
    if clave not in cache or medir_exhaustiva:
        reps = repeticiones if "Exhaustiva" in metodos else 1
        inicio = time.perf_counter()
        (ref, tabla), t_ref = cronometrar(lambda: exhaustiva(k, busqueda), reps)
        if tiempos is not None:
            tiempos["busqueda"] += time.perf_counter() - inicio
        ref.extra["m_c"] = _resumen_mc(ref)
        ref.registro = {}                     # libera memoria; la tabla basta
        cache[clave] = (ref, tabla, t_ref)
    ref, tabla, t_ref = cache[clave]
    optimo = ref.aciertos_sel

    corredores = {
        "Con poda": lambda: backtracking_poda(k, busqueda),
        "Uniforme": lambda: uniforme(k, busqueda, B),
        "Rondas": lambda: rondas(k, busqueda, B, n0),
        "Rondas muestra": lambda: rondas_muestra(k, busqueda, B, n0, semilla),
        "Aleatoria": lambda: aleatoria(k, busqueda, B, semilla),
        "Local": lambda: busqueda_local(k, busqueda, B, m_local, limite_pasadas),
    }
    filas = []
    for nombre in metodos:
        if nombre == "Exhaustiva":
            res, t = ref, t_ref
            num_conf, mc_max = ref.extra["m_c"]
        else:
            inicio = time.perf_counter()
            res, t = cronometrar(corredores[nombre], repeticiones)
            if tiempos is not None:
                tiempos["busqueda"] += time.perf_counter() - inicio
            num_conf, mc_max = _resumen_mc(res)
        inicio = time.perf_counter()
        prec_res, costo_res = evaluar_reserva(res.config, reserva)
        validacion = time.perf_counter() - inicio if costo_res else 0
        if tiempos is not None:
            tiempos["validacion"] += validacion
        aciertos_n = tabla.get(res.config) if res.config is not SIN_GANADOR else None
        extra = {c: v for c, v in res.extra.items() if c != "m_c"}
        filas.append({
            "escenario": escenario,
            "semilla": semilla,
            "k": "x".join(map(str, k)),
            "d": len(k),
            "C": C,
            "n": n,
            "metodo": nombre,
            "limite": res.limite,
            "B_heuristicas": B,
            "n0": n0,
            "m_local": n if m_local is None else min(m_local, n),
            "limite_pasadas": limite_pasadas,
            "consultas": res.consultas,
            "sobrante": res.sobrante,
            "revisiones_reglas_cota": res.revisiones,
            "ramas_podadas": res.podadas,
            "lecturas_memoria": res.lecturas,
            "configuraciones_consultadas": num_conf,
            "m_c_max": mc_max,
            "estado": res.estado,
            "config_elegida": "" if res.config is None else "-".join(map(str, res.config)),
            "muestra_seleccion": res.muestra_sel,
            "aciertos_seleccion": res.aciertos_sel,
            "precision_seleccion": (res.aciertos_sel / res.muestra_sel
                                    if res.config is not None and res.muestra_sel else ""),
            "aciertos_n": "" if aciertos_n is None else aciertos_n,
            "precision_n": "" if aciertos_n is None else aciertos_n / n,
            "optimo_n": optimo / n,
            "brecha": "" if aciertos_n is None else (optimo - aciertos_n) / n,
            "precision_reserva": "" if prec_res is None else prec_res,
            "precision_esperada": ("" if res.config is None
                                   else precision_esperada(res.config, k, preferidas)),
            "consultas_reserva": costo_res,
            # La tabla de referencia (C*n parejas) se construye UNA vez por caso y la
            # comparten todos los métodos: no sumar esta columna entre métodos.
            "costo_referencia_compartida": C * n,
            "tiempo_s": t,
            "repeticiones_tiempo": repeticiones,
            "detalle": json.dumps(extra, ensure_ascii=False),
            "tiempo_generacion_s": generacion,
            "tiempo_validacion_s": validacion,
        })
    return filas


def _resumen_mc(res):
    m_c = res.asignacion()
    return len(m_c), (max(m_c.values()) if m_c else 0)


def casos_experimento(campana="principal"):
    """Lista de (escenario, k, n, B, métodos, parámetros) de una campaña.

    «principal»: estructura del repositorio del curso.
    «anterior»: parámetros del informe anterior, solo para el cotejo.
    """
    casos = []
    if campana == "principal":
        Cb = producto(K_BASE)
        for n in VALORES_N:
            casos.append(("variar_n", K_BASE, n, FACTOR_B * Cb, METODOS_8C, {}))
        for C, k in K_POR_C.items():
            casos.append(("variar_C", k, N_BASE, FACTOR_B * C, METODOS_8C, {}))
        casos.append(("temperatura", K_TEMPERATURA, N_BASE,
                      FACTOR_B * producto(K_TEMPERATURA), METODOS_8C, {}))
        casos.append(("cuaderno", K_BASE, N_BASE, B_CUADERNO, METODOS_CUADERNO, {}))
        for B in PRESUPUESTOS_COMPARACION:
            casos.append(("presupuesto", K_BASE, N_BASE, B, METODOS_PRESUPUESTO, {}))
    elif campana == "anterior":
        viejo = {"m_local": M_ANTERIOR, "n_reserva": N_RESERVA_ANTERIOR}
        for n in VALORES_N_ANTERIOR:
            casos.append(("variar_n", K_ANTERIOR, n, B_ANTERIOR, METODOS_8C, viejo))
        for C, k in K_POR_C_ANTERIOR.items():
            casos.append(("variar_C", k, N_ANTERIOR, 8 * C, METODOS_8C, viejo))
        casos.append(("temperatura", K_TEMPERATURA_ANTERIOR, N_ANTERIOR,
                      8 * producto(K_TEMPERATURA_ANTERIOR), METODOS_8C, viejo))
        casos.append(("C3840", K_3840, N_ANTERIOR, 8 * producto(K_3840), METODOS_8C, viejo))
    else:
        raise ValueError(campana)
    return casos


def entorno(semillas=SEMILLAS, repeticiones=REPETICIONES_TIEMPO, campana="principal"):
    info = {
        "campana": campana,
        "python": sys.version.split()[0],
        "implementacion": platform.python_implementation(),
        "sistema": platform.platform(),
        "procesador": platform.processor() or platform.machine(),
        "cpus": os.cpu_count(),
        "fecha": time.strftime("%Y-%m-%d %H:%M:%S"),
        "semillas": list(semillas),
        "repeticiones_tiempo": repeticiones,
        "parametros": ({"k": K_BASE, "n": N_BASE, "n_reserva": N_RESERVA,
                        "B_cuaderno": B_CUADERNO, "B_amplio": "8C", "n0": N0_RONDAS,
                        "m_local": "n", "limite_pasadas": LIMITE_PASADAS,
                        "p_restringir": P_RESTRINGIR, "peso_preferida": PESO_PREFERIDA}
                       if campana == "principal" else
                       {"k": K_ANTERIOR, "n": N_ANTERIOR, "n_reserva": N_RESERVA_ANTERIOR,
                        "B": B_ANTERIOR, "n0": N0_RONDAS, "m": M_ANTERIOR,
                        "limite_pasadas": LIMITE_PASADAS, "p_restringir": P_RESTRINGIR,
                        "peso_preferida": PESO_PREFERIDA}),
        "medida": "tiempo transcurrido (reloj de pared) con time.perf_counter; ejecución en CPU, sin GPU",
    }
    try:
        import matplotlib
        info["matplotlib"] = matplotlib.__version__
    except ImportError:
        info["matplotlib"] = None
    return info


NUMERICAS = ("limite", "consultas", "sobrante", "revisiones_reglas_cota", "ramas_podadas",
             "lecturas_memoria", "precision_seleccion", "precision_n", "optimo_n", "brecha",
             "precision_reserva", "precision_esperada", "consultas_reserva",
             "configuraciones_consultadas", "m_c_max", "tiempo_s", "tiempo_generacion_s", "tiempo_validacion_s")


def resumir(filas):
    grupos = {}
    for f in filas:
        clave = (f["escenario"], f["k"], f["C"], f["n"], f["B_heuristicas"], f["metodo"])
        grupos.setdefault(clave, []).append(f)
    resumen = []
    for (esc, k, C, n, B, met), fs in grupos.items():
        fila = {"escenario": esc, "k": k, "C": C, "n": n, "B_heuristicas": B, "metodo": met,
                "corridas": len(fs),
                "con_ganador": sum(1 for f in fs if f["config_elegida"] != ""),
                "optimo_alcanzado": sum(1 for f in fs
                                        if f["brecha"] != "" and float(f["brecha"]) == 0),
                "estados": ";".join(sorted({f["estado"] for f in fs}))}
        for col in NUMERICAS:
            valores = [float(f[col]) for f in fs if f[col] != ""]
            fila[col] = statistics.mean(valores) if valores else ""
        resumen.append(fila)
    return resumen


def escribir_csv(ruta, filas):
    with open(ruta, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(filas)


def leer_csv(ruta):
    with open(ruta, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def ejecutar_experimentos(carpeta="resultados", campana="principal", semillas=SEMILLAS,
                          figuras=True, repeticiones=REPETICIONES_TIEMPO, casos=None):
    inicio = time.perf_counter()
    tiempos = dict(generacion=0., busqueda=0., validacion=0., dibujo=0.)
    os.makedirs(carpeta, exist_ok=True)
    filas, cache = [], {}
    for escenario, k, n, B, metodos, extra in (casos or casos_experimento(campana)):
        for s in semillas:
            filas.extend(correr_caso(escenario, k, n, s, B, metodos=metodos,
                                     repeticiones=repeticiones, cache_referencia=cache,
                                     tiempos=tiempos, **extra))
        print(f"  {escenario:12s} k={k} n={n} B={B}: listo", flush=True)
    escribir_csv(os.path.join(carpeta, "experimentos.csv"), filas)
    resumen = resumir(filas)
    escribir_csv(os.path.join(carpeta, "resumen_promedios.csv"), resumen)
    if figuras:
        comienzo = time.perf_counter()
        graficar(resumen, carpeta, repeticiones)
        tiempos["dibujo"] = time.perf_counter() - comienzo
    tiempos["total_pared"] = time.perf_counter() - inicio
    datos = entorno(semillas, repeticiones, campana)
    datos["tiempos_campana_s"] = tiempos
    with open(os.path.join(carpeta, "entorno.json"), "w", encoding="utf-8") as fh:
        json.dump(datos, fh, ensure_ascii=False, indent=2)
    return filas, resumen


# ---------------------------------------------------------------------------
# Figuras (matplotlib)
# ---------------------------------------------------------------------------
ESTILO = {  # orden categórico fijo; el marcador da una segunda codificación
    "Exhaustiva": ("#257de0", "o", "Exhaustiva (límite Cn)"),
    "Con poda": ("#f47230", "s", "Con poda (límite Cn)"),
    "Uniforme": ("#00b894", "^", "Uniforme (B)"),
    "Rondas": ("#f2a600", "D", "Rondas (B)"),
    "Local": ("#ee7fac", "v", "Local (B)"),
    "Rondas muestra": ("#008a17", "X", "Rondas muestra (B)"),
    "Aleatoria": ("#6a4ce2", "P", "Aleatoria (B)"),
}


def _serie(resumen, escenario, metodo, x, y, filtro=None):
    puntos = [(float(r[x]), float(r[y])) for r in resumen
              if r["escenario"] == escenario and r["metodo"] == metodo and r[y] != ""
              and (filtro is None or filtro(r))]
    return sorted(puntos)


def _ejes(ax, titulo, xlab, ylab):
    ax.set_title(titulo, fontsize=11, loc="left")
    ax.set_xlabel(xlab)
    ax.set_ylabel(ylab)
    ax.grid(True, color="#dddddd", linewidth=0.6)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.spines["left"].set_color("#888888")
    ax.spines["bottom"].set_color("#888888")


def _leyenda(ax):
    """Leyenda fuera del área de datos para no tapar curvas."""
    ax.legend(fontsize=8, frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))


def ajuste_origen(xs, ys):
    """Mínimos cuadrados de y = a*x (recta por el origen)."""
    num = sum(x * y for x, y in zip(xs, ys))
    den = sum(x * x for x in xs)
    return num / den if den else 0.0


def _unico(valores, nombre, escenario):
    if len(valores) != 1:
        raise ValueError(f"La serie {escenario} no tiene un {nombre} único: {valores}")
    return valores[0]


def limite_precision(valores):
    """Límites en proporción con cinco puntos porcentuales de margen."""
    return 0, max(valores, default=0) + 0.05


def graficar(resumen, carpeta, repeticiones=REPETICIONES_TIEMPO):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    limites = {}

    def guardar(fig, nombre):
        limites[nombre] = fig.axes[0].get_ylim()
        fig.tight_layout()
        fig.savefig(os.path.join(carpeta, nombre), dpi=200)
        plt.close(fig)

    def trazar(ax, escenario, met, x, y, **extra):
        pts = _serie(resumen, escenario, met, x, y)
        col, mk, lab = ESTILO[met]
        ausentes = sorted({int(r[x]) for r in resumen if r["escenario"] == escenario
                           and r["metodo"] == met and r[y] == ""})
        if ausentes:
            lab = extra.get("label", lab)
            motivo = ("sin ganador en este escenario" if not pts else
                      f"sin ganador para {'B' if x == 'B_heuristicas' else x} = "
                      + ", ".join(map(str, ausentes)))
            extra["label"] = f"{lab} ({motivo})"
            if not pts:
                ax.plot([], [], color=col, marker=mk, label=extra["label"])
        if pts:
            opciones = dict(color=col, marker=mk, markersize=7, linewidth=2, label=lab)
            opciones.update(extra)
            ax.plot(*zip(*pts), **opciones)
        return pts

    def fijos(escenario):
        filas = [r for r in resumen if r["escenario"] == escenario]
        return (sorted({r["k"] for r in filas}), sorted({int(float(r["C"])) for r in filas}),
                sorted({int(float(r["n"])) for r in filas}),
                sorted({int(float(r["B_heuristicas"])) for r in filas}))

    metodos = [m for m in ESTILO if any(r["metodo"] == m for r in resumen)]
    etiqueta_t = f"segundos (mediana de {repeticiones}, escala log)"

    ks, Cs, _, Bs = fijos("variar_n")
    if ks:
        k_n = tuple(int(v) for v in _unico(ks, "k", "variar_n").split("x"))
        C_n = _unico(Cs, "C", "variar_n")
        B_n = _unico(Bs, "B", "variar_n")
        fijo = f"C = {C_n}; heurísticas con B = {B_n}"

        fig, ax = plt.subplots(figsize=(7.6, 4.0))
        for met in metodos:
            trazar(ax, "variar_n", met, "n", "tiempo_s")
        pts = _serie(resumen, "variar_n", "Exhaustiva", "n", "tiempo_s")
        a = ajuste_origen([C_n * x for x, _ in pts], [y for _, y in pts])
        xs = [x for x, _ in pts]
        ax.plot(xs, [a * C_n * x for x in xs], color="#555555", linestyle="--", linewidth=1.2,
                label="Ajuste a·C·n (exhaustiva)")
        ax.set_yscale("log")
        _ejes(ax, f"Tiempo medio de búsqueda frente a n ({fijo})",
              "n (preguntas de búsqueda)", etiqueta_t)
        _leyenda(ax)
        guardar(fig, "fig1_tiempo_vs_n.png")

        fig, ax = plt.subplots(figsize=(7.6, 4.0))
        for met in metodos:
            trazar(ax, "variar_n", met, "n", "consultas")
        ax.axhline(B_n, color="#555555", linestyle=":", linewidth=1.2,
                   label=f"B = {B_n} (heurísticas)")
        ax.set_yscale("log")
        _ejes(ax, f"Consultas nuevas medias frente a n (C = {C_n})",
              "n (preguntas de búsqueda)", "consultas (escala log)")
        _leyenda(ax)
        guardar(fig, "fig2_consultas_vs_n.png")

        fig, ax = plt.subplots(figsize=(7.6, 4.0))
        trazar(ax, "variar_n", "Exhaustiva", "n", "precision_n",
               label="Óptimo: exhaustiva = con poda", linewidth=3)
        for met in METODOS_PRESUPUESTO:
            trazar(ax, "variar_n", met, "n", "precision_n",
                   **({"markerfacecolor": "none", "markersize": 10, "linestyle": "--"}
                      if met == "Rondas" else {}))
        _ejes(ax, f"Precisión sobre las n preguntas de la elegida ({fijo})",
              "n (preguntas de búsqueda)", "proporción de instancias acertadas sobre n")
        ax.set_ylim(*limite_precision(y for linea in ax.lines for y in linea.get_ydata()))
        _leyenda(ax)
        guardar(fig, "fig3_precision_vs_n.png")

        fig, ax = plt.subplots(figsize=(7.6, 4.0))
        pts = trazar(ax, "variar_n", "Con poda", "n", "revisiones_reglas_cota",
                     label="Con poda: revisiones medidas")
        xs = [x for x, _ in pts]
        ax.plot(xs, [cota_revisiones(k_n, int(x)) for x in xs], color="#555555",
                linestyle="--", linewidth=1.2,
                label=f"Cota n·ΣP_l = {cota_revisiones(k_n, 1)}n")
        ax.set_yscale("log")
        _ejes(ax, f"Revisiones de reglas para la cota U(p) (C = {C_n})",
              "n (preguntas de búsqueda)", "revisiones de reglas (escala log)")
        _leyenda(ax)
        guardar(fig, "fig4_revisiones_vs_n.png")

    _, _, ns, _ = fijos("variar_C")
    if ns:
        n_C = _unico(ns, "n", "variar_C")
        fig, ax = plt.subplots(figsize=(7.6, 4.0))
        for met in metodos:
            trazar(ax, "variar_C", met, "C", "tiempo_s")
        pts = _serie(resumen, "variar_C", "Exhaustiva", "C", "tiempo_s")
        a = ajuste_origen([n_C * x for x, _ in pts], [y for _, y in pts])
        xs = [x for x, _ in pts]
        ax.plot(xs, [a * n_C * x for x in xs], color="#555555", linestyle="--", linewidth=1.2,
                label="Ajuste a·C·n (exhaustiva)")
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        _ejes(ax, f"Tiempo medio frente a C (n = {n_C}; heurísticas con B = 8C)",
              "C (configuraciones, escala log2)", etiqueta_t)
        _leyenda(ax)
        guardar(fig, "fig5_tiempo_vs_C.png")

    _, Cs, ns, _ = fijos("presupuesto")
    if ns:
        fig, ax = plt.subplots(figsize=(7.6, 4.0))
        for met in METODOS_PRESUPUESTO:
            trazar(ax, "presupuesto", met, "B_heuristicas", "precision_n",
                   label=ESTILO[met][2].replace(" (B)", ""))
        opt = sorted({(float(r["B_heuristicas"]), float(r["optimo_n"]))
                      for r in resumen if r["escenario"] == "presupuesto"})
        ax.plot(*zip(*opt), color="#555555", linestyle="--", linewidth=1.2,
                label="Óptimo sobre n (referencia)")
        if opt[0][0] > 0:
            ax.set_xscale("log", base=2)
        ax.set_xticks([p[0] for p in opt])
        ax.set_xticklabels([f"{int(p[0]):,}".replace(",", " ") for p in opt], fontsize=8)
        _ejes(ax, f"Mismo presupuesto B: precisión sobre n (C = {_unico(Cs, 'C', 'presupuesto')}, "
                  f"n = {_unico(ns, 'n', 'presupuesto')})",
              "B (consultas, escala log2)" if opt[0][0] > 0 else "B (consultas)", "proporción de instancias acertadas sobre n")
        ax.set_ylim(*limite_precision(y for linea in ax.lines for y in linea.get_ydata()))
        _leyenda(ax)
        guardar(fig, "fig6_presupuesto.png")

    return limites


if __name__ == "__main__":
    carpeta = sys.argv[1] if len(sys.argv) > 1 else "resultados"
    campana = sys.argv[2] if len(sys.argv) > 2 else "principal"
    if campana == "--solo-figuras":
        graficar(leer_csv(os.path.join(carpeta, "resumen_promedios.csv")), carpeta)
        sys.exit(0)
    print("Ejecutando la campaña", campana, "en", carpeta)
    ejecutar_experimentos(carpeta, campana, figuras=(campana == "principal"))
    print("Listo: experimentos.csv, resumen_promedios.csv, entorno.json"
          + (" y figuras." if campana == "principal" else "."))

    raiz = os.path.dirname(os.path.normpath(carpeta)) if campana == "anterior" else carpeta
    with open(os.path.join(raiz, "tiempo_campanas.txt"), "w", encoding="utf-8") as salida:
        for nombre, subdir in (("principal", ""), ("anterior", "anterior")):
            ruta = os.path.join(raiz, subdir, "entorno.json")
            if os.path.isfile(ruta):
                with open(ruta, encoding="utf-8") as fh:
                    tiempos = json.load(fh).get("tiempos_campana_s")
                if tiempos:
                    print(nombre, *(f"{k}={v:.6f} s" for k, v in tiempos.items()), file=salida)
