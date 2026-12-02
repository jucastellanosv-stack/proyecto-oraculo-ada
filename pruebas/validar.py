#!/usr/bin/env python3
"""Pruebas de comportamiento de proyecto_ada.py (solo biblioteca estándar).

Cada prueba corresponde a una afirmación del informe. Ejecutar:
    python pruebas/validar.py
Termina con código 0 si todas pasan.
"""

import itertools
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import proyecto_ada as pa  # noqa: E402

FALLOS = []
TOTAL = 0


def comprobar(condicion, mensaje):
    global TOTAL
    TOTAL += 1
    estado = "OK " if condicion else "FALLA"
    print(f"[{estado}] {mensaje}")
    if not condicion:
        FALLOS.append(mensaje)


def todas(k):
    return (1 << k) - 1


def solo(*valores):
    m = 0
    for v in valores:
        m |= 1 << v
    return m


# 1. Ejemplo pequeño: 2 categorías x 2 opciones y 3 preguntas -> 4 configuraciones, 12 parejas.
k = (2, 2)
preguntas = [(todas(2), todas(2)), (solo(0), todas(2)), (solo(1), solo(1))]
comprobar(pa.configuraciones(k) == [(0, 0), (0, 1), (1, 0), (1, 1)],
          "Ejemplo 2x2: las 4 configuraciones en orden lexicográfico")
res, tabla = pa.exhaustiva(k, preguntas)
comprobar(res.consultas == 12, "Ejemplo 2x2: la exhaustiva hace C*n = 4*3 = 12 consultas")
comprobar(tabla == {(0, 0): 2, (0, 1): 2, (1, 0): 1, (1, 1): 2},
          "Ejemplo 2x2: aciertos por configuración (2, 2, 1, 2)")
comprobar(res.config == (0, 0), "Empate en exhaustiva: gana la primera en orden lexicográfico")

# 2. Memoria y presupuesto en Consultas.
cons = pa.Consultas(preguntas, 3)
cons.resultado((0, 0), 0)
cons.resultado((0, 0), 0)
comprobar(cons.usadas == 1 and cons.lecturas == 1,
          "Reutilización: repetir una pareja no gasta otra consulta (1 consulta, 1 lectura)")
cons.resultado((0, 0), 1)
cons.resultado((0, 0), 2)
try:
    cons.resultado((0, 1), 0)
    agotado = False
except pa.PresupuestoAgotado:
    agotado = True
comprobar(agotado and cons.usadas == 3, "Consultas nunca supera B (excepción al pedir la 4.ª con B=3)")

# 3. Ejemplo de poda del informe: dos categorías binarias, 4 preguntas que solo aceptan 00.
k = (2, 2)
preguntas = [(solo(0), solo(0))] * 4
rp = pa.backtracking_poda(k, preguntas)
rx, _ = pa.exhaustiva(k, preguntas)
comprobar(rp.consultas == 8 and rx.consultas == 16,
          "Poda (ejemplo §4.1): 8 consultas con poda frente a 16 sin poda")
comprobar(rp.revisiones == 8 and rp.podadas == 1,
          "Poda (ejemplo §4.1): 8 revisiones de reglas y 1 rama podada (prefijo 1)")
comprobar(rp.config == (0, 0) and rp.aciertos_sel == 4, "Poda (ejemplo §4.1): gana 00 con 4 aciertos")

# 4. Presupuesto insuficiente para cada método.
k = (2, 2)
preguntas = [(todas(2), todas(2))] * 3
r = pa.backtracking_poda(k, preguntas, B=2)
comprobar(r.config is None and r.estado == "sin_ganador" and r.consultas == 0,
          "Poda con B < n: sin ganador y estado sin_ganador")
r = pa.backtracking_poda(k, preguntas, B=4)
comprobar(r.config == (0, 0) and r.estado == "presupuesto_agotado" and r.consultas == 3,
          "Poda con n <= B < 2n: devuelve la hoja completa evaluada y no certifica el óptimo")
r, _ = pa.exhaustiva(k, preguntas, B=7)
comprobar(r.consultas == 6 and r.estado == "presupuesto_agotado",
          "Exhaustiva con B=7, n=3: evalúa 2 hojas completas (6 consultas) y se detiene")
r = pa.uniforme(k, preguntas, B=3)
comprobar(r.config is None and r.consultas == 0 and r.sobrante == 3,
          "Uniforme con B < C: m = 0, sin ganador, 0 consultas y sobrante B")
r = pa.rondas(k, preguntas, B=7, n0=2)
comprobar(r.config is None and r.consultas == 0 and r.estado == "sin_ganador",
          "Rondas con B < C*n0: no financia la primera ronda y no hay ganador")
r = pa.busqueda_local(k, preguntas, B=1, m=2)
comprobar(r.config is None and r.consultas == 0,
          "Local con B < m: comprueba el saldo ANTES de evaluar la inicial (sin ganador, 0 consultas)")
r = pa.busqueda_local(k, preguntas, B=2, m=2)
comprobar(r.config == (0, 0) and r.consultas == 2 and r.estado == "presupuesto_agotado",
          "Local con B = m: conserva la inicial evaluada y corta por presupuesto")

# 5. Uniforme: ejemplo del informe C=4, n=6, B=11 -> m=2, 8 consultas, sobran 3.
preguntas = [(todas(2), todas(2))] * 6
r = pa.uniforme((2, 2), preguntas, B=11)
comprobar(r.extra["m"] == 2 and r.consultas == 8 and r.sobrante == 3 and r.config == (0, 0),
          "Uniforme (ejemplo §7): m=2, 8 consultas, 3 sobrantes, empate -> primera")

# 6. Rondas: traza del informe (§5.1) donde la mejor se descarta temprano.
#    A=00, B=01, C=10, D=11. P1 acepta 00 y 01; P2..P4 aceptan solo 10.
k = (2, 2)
preguntas = [(solo(0), todas(2))] + [(solo(1), solo(0))] * 3
r = pa.rondas(k, preguntas, B=100, n0=1)
_, tabla = pa.exhaustiva(k, preguntas)
comprobar(r.consultas == 6 and r.config == (0, 0),
          "Rondas (traza §5.1): 4 + 2 = 6 consultas y gana A=00 por desempate")
comprobar(tabla[(1, 0)] == 3 and max(tabla.values()) == 3,
          "Rondas (traza §5.1): C=10 tenía 3/4 y fue descartada en la ronda 1")
asig = r.asignacion()
comprobar(asig == {(0, 0): 2, (0, 1): 2, (1, 0): 1, (1, 1): 1}
          and sorted(c for (c, j) in r.pares() if j == 1) == [(0, 0), (0, 1)],
          "Rondas (traza §5.1): solo A y B reciben P2; m_c = (2, 2, 1, 1) y suma 6")

# 7. Rondas: candidatas impares (techo) y muestras de distinto tamaño con tope n.
q = [(31,)] * 5                           # 5 opciones, todas permitidas, n = 5
r = pa.rondas((5,), q, B=18, n0=2)
comprobar((r.config, r.consultas, r.lecturas, r.muestra_sel) == ((0,), 18, 14, 5),
          "Rondas reales impares: 5 -> 3 -> 2, muestras 2, 4, 5: 18 consultas y 14 lecturas")
comprobar(sorted(r.asignacion().values()) == [2, 2, 4, 5, 5],
          "Rondas reales impares: m_c = 2, 2, 4, 5, 5 (las descartadas conservan su muestra)")
r = pa.rondas((5,), q, B=17, n0=2)
comprobar((r.estado, r.consultas, r.muestra_sel) == ("presupuesto_agotado", 16, 4),
          "Rondas con B = 17: paga 10 + 6, no cabe la ronda de 2 y devuelve el ganador con t = 4")
comprobar(pa.rondas((1,), [(1,)], B=1, n0=2).consultas == 1,
          "Rondas con una sola candidata y n < n0: paga su única muestra (1 consulta)")
r = pa.rondas((3,), [(7,), (7,)], B=5, n0=1)
comprobar(sorted(r.asignacion().values()) == [1, 2, 2] and len(list(r.pares())) == r.consultas == 5,
          "Registro de consultas: con 3 opciones, n = 2, n0 = 1, B = 5 -> m_c = (2, 2, 1)")
filas, gasto = pa.plan_rondas(5, 5, 2)
comprobar([f["a_r"] for f in filas] == [5, 3, 2] and [f["t_r"] for f in filas] == [2, 4, 5],
          "Rondas: impares 5 -> 3 -> 2 y muestras 2, 4, 5 (tope n = 5)")
comprobar(gasto == 5 * 2 + 3 * 2 + 2 * 1, "Rondas: costo a_r*(t_r - t_anterior) = 10 + 6 + 2 = 18")
filas, gasto = pa.plan_rondas(4, 1, 2)
comprobar(filas[0]["t_r"] == 1 and gasto == 4 and len(filas) == 1,
          "Rondas con n < n0: la muestra se recorta a n y se hace una sola ronda")
preguntas = [(todas(2), todas(2), todas(2))] * 5
r = pa.rondas((2, 2, 2), preguntas, B=10**6, n0=2)
_, gasto_plan = pa.plan_rondas(8, 5, 2)
comprobar(r.consultas == gasto_plan == 8 * 2 + 4 * 2 + 2 * 1,
          "Rondas: el conteo real coincide con plan_rondas (8 candidatas, n=5: 16 + 8 + 2 = 26)")

# 8. Tablas de rondas del informe anterior: C=144, n=150, n0=2.
filas, gasto = pa.plan_rondas(144, 150, 2)
comprobar([f["a_r"] for f in filas] == [144, 72, 36, 18, 9, 5, 3, 2],
          "Rondas C=144: a_r = 144, 72, 36, 18, 9, 5, 3, 2")
comprobar([f["t_r"] for f in filas] == [2, 4, 8, 16, 32, 64, 128, 150],
          "Rondas C=144: t_r = 2, 4, 8, 16, 32, 64, 128, 150")
comprobar([f["costo"] for f in filas] == [288, 144, 144, 144, 144, 160, 192, 44] and gasto == 1260,
          "Rondas C=144 con presupuesto suficiente: 1260 consultas")
filas, gasto = pa.plan_rondas(144, 150, 2, B=1152)
comprobar(gasto == 1024 and 1152 - gasto == 128 and filas[-1]["costo"] == 192
          and not filas[-1]["cabe"],
          "Rondas C=144, B=1152: gasta 1024, sobran 128 y la ronda siguiente costaría 192")
_, gasto = pa.plan_rondas(3840, 150, 2)
comprobar(gasto == 31380, "Rondas C=3840 con presupuesto suficiente: 31 380 consultas")
_, gasto = pa.plan_rondas(3840, 150, 2, B=30720)
comprobar(gasto == 30720, "Rondas C=3840, B=30 720: gasta exactamente 30 720")
filas, gasto = pa.plan_rondas(432, 150, 2, B=3456)
comprobar(gasto == 3040 and filas[-1]["costo"] == 448,
          "Rondas temperatura C=432, B=3456: gasta 3040, sobran 416, la siguiente cuesta 448")
_, busq, _ = pa.generar_instancia(pa.K_ANTERIOR, 150, 11)
r = pa.rondas(pa.K_ANTERIOR, busq, 1152, 2)
comprobar(r.consultas == 1024 and r.muestra_sel == 64,
          "Rondas reales (C=144, semilla 11): 1024 consultas y ganador elegido con 64 preguntas")

# 8b. Estructura del repositorio: C = 8^5 = 32 768, n = 100, B = 8C o B = 10 000.
filas, gasto = pa.plan_rondas(32768, 100, 2)
comprobar([f["a_r"] for f in filas] == [32768, 16384, 8192, 4096, 2048, 1024, 512]
          and [f["t_r"] for f in filas] == [2, 4, 8, 16, 32, 64, 100] and gasto == 247808,
          "Rondas C=32768, n=100: a_r = 32768..512, t_r = 2..64, 100; 65536 + 5*32768 + 512*36 = 247 808")
_, gasto = pa.plan_rondas(32768, 100, 2, B=8 * 32768)
comprobar(gasto == 247808 and 8 * 32768 - gasto == 14336,
          "Rondas C=32768 con B=8C=262 144: completa todas las rondas y sobran 14 336")
filas, gasto = pa.plan_rondas(32768, 100, 2, B=10000)
comprobar(gasto == 0 and not filas[0]["cabe"] and filas[0]["costo"] == 65536,
          "Con B=10 000 ni la ronda 0 de las 32 768 cabe (costaría 65 536)")
comprobar(pa.candidatas_que_caben(32768, 100, 2, 10000) == 1024
          and pa.plan_rondas(1024, 100, 2)[1] == 7744,
          "Rondas muestra con B=10 000: a0 = 1024 candidatas, plan completo de 7 744 consultas")
_, busq, _ = pa.generar_instancia(pa.K_BASE, 100, 11)
r = pa.rondas_muestra(pa.K_BASE, busq, pa.B_CUADERNO, 2, semilla=11)
comprobar(r.consultas == 7744 and r.extra["a0"] == 1024 and r.muestra_sel == 100
          and len(r.asignacion()) == 1024,
          "Rondas muestra reales (semilla 11): 1024 candidatas, 7 744 consultas, elige con 100 preguntas")
r = pa.uniforme(pa.K_BASE, busq, pa.B_CUADERNO)
comprobar(r.config is None and r.extra["m"] == 0 and r.consultas == 0,
          "Uniforme con B=10 000 < C=32 768: m = 0 y sin ganador")
r = pa.aleatoria(pa.K_BASE, busq, pa.B_CUADERNO, semilla=11)
comprobar(r.consultas == 10000 and len(r.asignacion()) == 100
          and all(v == 100 for v in r.asignacion().values()),
          "Aleatoria con B=10 000: 100 configuraciones distintas x 100 preguntas (como el cuaderno)")
r = pa.busqueda_local(pa.K_BASE, busq, pa.B_CUADERNO)
comprobar(r.consultas <= min(pa.B_CUADERNO, pa.cota_local(pa.K_BASE, 100, pa.LIMITE_PASADAS))
          and r.muestra_sel == 100,
          "Local con B=10 000 y m=n=100: Q <= min(B, 100*min(C, 1 + 10*35))")
_, busq_largo, _ = pa.generar_instancia((4, 4, 4), 1000, 3)
r = pa.uniforme((4, 4, 4), busq_largo, 64)
comprobar(r.extra["m"] == 1 and r.consultas == 64
          and all(len(fila) == 1 for fila in r.registro.values()),
          "Memoria perezosa: con m = 1 y n = 1000 cada fila guarda 1 posición (tiempo O(Cm), no O(Cn))")
comprobar(all(pa.config_de_indice(i, (2, 3, 4)) == c
              for i, c in enumerate(pa.configuraciones((2, 3, 4)))),
          "config_de_indice reproduce el orden lexicográfico de configuraciones")

# 9. Óptimo local del informe (§6): 00:2, 01:1, 10:1, 11:3 con tres categorías de una opción.
k = (2, 2, 1, 1, 1)
uno = todas(1)
preguntas = [(todas(2), todas(2), uno, uno, uno), (solo(0), solo(0), uno, uno, uno),
             (solo(1), solo(1), uno, uno, uno), (solo(1), solo(1), uno, uno, uno)]
r = pa.busqueda_local(k, preguntas, B=100, m=4)
_, tabla = pa.exhaustiva(k, preguntas)
comprobar(r.config == (0, 0, 0, 0, 0) and r.estado == "convergencia" and r.consultas == 12,
          "Local (§6): se queda en 00 tras 12 consultas y estado convergencia")
comprobar(tabla[(1, 1, 0, 0, 0)] == 3 and r.aciertos_sel == 2,
          "Local (§6): 11 tiene 3 aciertos, fuera de la vecindad de 00")

# 10. Local: actualizar mejor guarda vecino Y puntaje (puntajes 1, 3, 2 en una coordenada).
k = (3,)
preguntas = [(todas(3),), (solo(1, 2),), (solo(1),)]
r = pa.busqueda_local(k, preguntas, B=100, m=3)
comprobar(r.config == (1,) and r.aciertos_sel == 3,
          "Local: con puntajes 1, 3, 2 en la coordenada retiene la opción de 3")
r = pa.busqueda_local((2, 2), [(todas(2), todas(2))] * 2, B=100, m=2, inicial=(1, 1))
comprobar(r.config == (1, 1), "Local: en empate conserva la configuración actual")
r = pa.busqueda_local((3,), [(todas(3),), (solo(1, 2),), (solo(1),)], B=100, m=3,
                      limite_pasadas=1)
comprobar(r.config == (1,) and r.estado == "limite_pasadas",
          "Local: con L = 1 y una mejora, el estado es limite_pasadas (no convergencia)")

# 10b. Denominadores: precisión de selección (m preguntas) frente a precisión sobre n.
r = pa.uniforme((2,), [(solo(0),), (solo(1),), (solo(1),)], B=2)
_, tabla = pa.exhaustiva((2,), [(solo(0),), (solo(1),), (solo(1),)])
comprobar(r.config == (0,) and r.aciertos_sel / r.muestra_sel == 1 and tabla[(0,)] / 3 == 1 / 3,
          "Uniforme con m = 1: precisión de selección 1 pero precisión sobre n = 1/3")

# 11. Coincidencia de óptimos entre poda y exhaustiva en 20 semillas, y cotas.
coinciden, cotas_ok = True, True
for semilla in range(1, 21):
    rng = random.Random(semilla)
    k = tuple(rng.randint(1, 4) for _ in range(rng.randint(2, 5)))
    n = rng.randint(5, 40)
    _, busq, _ = pa.generar_instancia(k, n, semilla)
    rx, tabla = pa.exhaustiva(k, busq)
    rp = pa.backtracking_poda(k, busq)
    coinciden &= (rx.config == rp.config and rx.aciertos_sel == rp.aciertos_sel)
    cotas_ok &= rp.consultas <= pa.producto(k) * n
    cotas_ok &= rp.revisiones <= pa.cota_revisiones(k, n)
    cotas_ok &= rp.consultas == rp.extra["hojas_evaluadas"] * n
comprobar(coinciden, "Poda = exhaustiva (misma configuración y aciertos) en 20 semillas aleatorias")
comprobar(cotas_ok, "Poda: Q <= C*n, revisiones <= n*sum P_l y Q = hojas*n en las 20 semillas")
coinciden = True
for s in pa.SEMILLAS:
    _, busq, _ = pa.generar_instancia(pa.K_ANTERIOR, 150, s)
    rx, _ = pa.exhaustiva(pa.K_ANTERIOR, busq)
    rp = pa.backtracking_poda(pa.K_ANTERIOR, busq)
    coinciden &= rx.config == rp.config
_, busq, _ = pa.generar_instancia(pa.K_BASE, 100, 11)
rx, _ = pa.exhaustiva(pa.K_BASE, busq)
rp = pa.backtracking_poda(pa.K_BASE, busq)
coinciden &= rx.config == rp.config and rx.aciertos_sel == rp.aciertos_sel
coinciden &= rx.consultas == 3276800
comprobar(coinciden, "Poda = exhaustiva con C=144 (semillas 11..55) y con C=32 768, n=100 (Q = 3 276 800)")

# 12. U(p) es cota superior válida para todo prefijo (prueba exhaustiva en casos pequeños).
valida = True
for semilla in range(1, 11):
    k = (2, 3, 2, 2)
    _, busq, _ = pa.generar_instancia(k, 12, semilla)
    _, tabla = pa.exhaustiva(k, busq)
    for largo in range(1, len(k)):
        for p in itertools.product(*(range(ki) for ki in k[:largo])):
            U = sum(1 for q in busq if all(pa.permitido(q[i], p[i]) for i in range(largo)))
            mejor_hoja = max(a for c, a in tabla.items() if c[:largo] == p)
            valida &= mejor_hoja <= U
comprobar(valida, "U(p) >= aciertos de toda hoja que extiende p (10 instancias, todos los prefijos)")

# 13. Peor caso de la poda: sin podar nada, Q = C*n y revisiones = n*sum P_l exactamente.
k = (2, 3, 2, 4)
n = 8                                     # divisible por k_d = 4
preguntas = [tuple(todas(ki) for ki in k[:-1]) + (solo(j % 4),) for j in range(n)]
rp = pa.backtracking_poda(k, preguntas)
comprobar(rp.consultas == pa.producto(k) * n and rp.revisiones == pa.cota_revisiones(k, n)
          and rp.podadas == 0,
          "Peor caso de la poda: Q = C*n = 384 y revisiones = n*sum P_l = 8*(2+6+12) = 160 (cotas alcanzadas)")
rx, _ = pa.exhaustiva(k, preguntas)
comprobar((rp.config, rp.aciertos_sel) == (rx.config, rx.aciertos_sel),
          "Peor caso de la poda: misma ganadora y mismo desempate que la exhaustiva")

# 13b. Caso favorable de la poda: la primera hoja acierta todo, Q = k_d*n y A = n*sum_{l<d} k_l.
preguntas = [tuple(solo(0) for _ in k)] * n
rp = pa.backtracking_poda(k, preguntas)
rx, _ = pa.exhaustiva(k, preguntas)
comprobar((rp.consultas, rp.revisiones, rp.podadas, rp.extra["hojas_evaluadas"]) == (32, 56, 4, 4)
          and (rp.config, rp.aciertos_sel) == (rx.config, rx.aciertos_sel) == ((0, 0, 0, 0), 8)
          and rx.consultas == 384,
          "Caso favorable de la poda: Q = k_d*n = 32, A = n*(2+3+2) = 56, misma ganadora que la exhaustiva (384)")

# 14. Cota de la búsqueda local con memoria y límite de pasadas.
ok = True
for s in pa.SEMILLAS:
    _, busq, _ = pa.generar_instancia(pa.K_ANTERIOR, 150, s)
    for L in (1, 2, 3, 10):
        r = pa.busqueda_local(pa.K_ANTERIOR, busq, 1152, 8, L)
        ok &= r.consultas <= min(1152, pa.cota_local(pa.K_ANTERIOR, 8, L))
comprobar(ok, "Local: Q <= min(B, m*min(C, 1 + L*sum(k_i - 1))) para L = 1, 2, 3, 10")

# 15. Cifras que solo dependen de los parámetros (y una corrida real de temperatura).
_, busq, _ = pa.generar_instancia(pa.K_TEMPERATURA_ANTERIOR, 150, 11)
rx, _ = pa.exhaustiva(pa.K_TEMPERATURA_ANTERIOR, busq)
comprobar(rx.consultas == 64800 and len(list(rx.pares())) == 64800,
          "Temperatura anterior (corrida real): la exhaustiva hace 432*150 = 64 800 consultas")
comprobar(pa.producto(pa.K_BASE) == 32768 == 8 ** 5 and 32768 * 100 == 3276800,
          "Repositorio: C = 8^5 = 32 768 y C*n = 3 276 800 con n = 100")
comprobar(pa.producto(pa.K_TEMPERATURA) == 98304 and 98304 * 100 == 9830400,
          "Repositorio con temperatura: C = 32 768*3 = 98 304 y C*n = 9 830 400")
comprobar(pa.cota_revisiones(pa.K_BASE, 100) == 468000,
          "Cota de revisiones (repositorio): n*(8+64+512+4096) = 4680n = 468 000")
comprobar(pa.producto(pa.K_ANTERIOR) == 144 and 144 * 150 == 21600, "Anterior: C = 2*2*3*3*4 = 144 y C*n = 21 600")
comprobar(pa.producto(pa.K_3840) == 3840 and 3840 * 150 == 576000 and 4 ** 5 == 1024,
          "Escenario 3840 = 4*4*4*6*10 > 4^5 = 1024; 3840*150 = 576 000")
comprobar(pa.cota_revisiones(pa.K_ANTERIOR, 150) == 8100, "Cota de revisiones anterior n*sum P_l = 150*54 = 8100")
comprobar(round(3840 * 2 * math.log2(3840), 2) == 91444.92 and 3840 * 2 * 12 == 92160,
          "Enunciado: 3840*2*log2(3840) = 91 444,92 (no entero) y con techo 92 160")

# 16. Reducción desde Cobertura Máxima (versión generalizada disyuntiva), comprobación exhaustiva.
def max_cobertura(U, S, k):
    mejor = 0
    for t in range(0, k + 1):
        for comb in itertools.combinations(range(len(S)), t):
            mejor = max(mejor, len(set().union(*[S[i] for i in comb]) if comb else set()))
    return mejor


def max_aciertos_generalizado(U, S, k):
    # k categorías; cada una elige un índice de subconjunto; la pregunta u acierta
    # si ALGUNA opción elegida contiene a u (regla disyuntiva).
    mejor = 0
    for config in itertools.product(range(len(S)), repeat=k):
        aciertos = sum(1 for u in U if any(u in S[c] for c in config))
        mejor = max(mejor, aciertos)
    return mejor


ok = True
for semilla in range(30):
    rng = random.Random(semilla)
    U = list(range(rng.randint(3, 7)))
    S = [set(u for u in U if rng.random() < 0.35) for _ in range(rng.randint(1, 5))]
    k = rng.randint(1, len(S))
    for q in range(len(U) + 1):
        si_cobertura = max_cobertura(U, S, k) >= q
        si_generalizado = max_aciertos_generalizado(U, S, k) >= q
        ok &= si_cobertura == si_generalizado
comprobar(ok, "Reducción: «cubrir >= q con <= k conjuntos» <=> «configuración con >= q aciertos» (30 casos, todo q)")

# 16b. Registro: en cada método, número de parejas guardadas = consultas (también al cortar).
ok = True
_, busq, _ = pa.generar_instancia(pa.K_ANTERIOR, 150, 22)
for res in (pa.backtracking_poda(pa.K_ANTERIOR, busq, B=1000), pa.rondas(pa.K_ANTERIOR, busq, 1152),
            pa.busqueda_local(pa.K_ANTERIOR, busq, 50, 8), pa.uniforme(pa.K_ANTERIOR, busq, 1152),
            pa.exhaustiva(pa.K_ANTERIOR, busq, B=500)[0],
            pa.rondas_muestra(pa.K_ANTERIOR, busq, 300, 2, 22), pa.aleatoria(pa.K_ANTERIOR, busq, 700, 22)):
    ok &= len(list(res.pares())) == res.consultas == sum(res.asignacion().values())
comprobar(ok, "Registro: parejas guardadas = consultas = suma de m_c en los siete métodos, con cortes")

# 16c. Precondición n > 0 y resumen recalculado desde disco.
try:
    pa.correr_caso("vacio", (1,), 0, 11, 0, repeticiones=1)
    lanza = False
except ValueError:
    lanza = True
comprobar(lanza, "correr_caso con n = 0 lanza ValueError (precisión indefinida)")
import csv, io  # noqa: E401,E402
filas = pa.correr_caso("prueba", (2, 2, 3), 20, 7, 48, repeticiones=1)
buf = io.StringIO()
w = csv.DictWriter(buf, fieldnames=list(filas[0].keys()))
w.writeheader()
w.writerows(filas)
releidas = list(csv.DictReader(io.StringIO(buf.getvalue())))
comprobar([r["optimo_alcanzado"] for r in pa.resumir(releidas)]
          == [r["optimo_alcanzado"] for r in pa.resumir(filas)],
          "resumir() da los mismos óptimos alcanzados en memoria y releyendo el CSV")

# 16d. Reducción complementaria desde MAX-CUT (reglas conjuntivas del simulador, d variable).
#      Cada arista (u, v) da dos preguntas: «c_u = 1 y c_v = 0» y «c_u = 0 y c_v = 1».
ok = True
for semilla in range(25):
    rng = random.Random(semilla)
    V = rng.randint(2, 7)
    E = [(u, v) for u in range(V) for v in range(u + 1, V) if rng.random() < 0.5]
    k = (2,) * V
    preg = []
    for u, v in E:
        for a, b in ((1, 0), (0, 1)):
            q = [todas(2)] * V
            q[u], q[v] = solo(a), solo(b)
            preg.append(tuple(q))
    for c in itertools.product((0, 1), repeat=V):
        corte = sum(1 for u, v in E if c[u] != c[v])
        ok &= sum(pa.cumple(c, q) for q in preg) == corte
comprobar(ok, "MAX-CUT: aciertos(c) = tamaño del corte definido por c (25 grafos, todas las c)")

# 16e. Precisión esperada: fórmula exacta frente a una estimación con 20 000 preguntas.
ok = True
for k in (pa.K_ANTERIOR, pa.K_BASE):
    rng = random.Random(5)
    pref = pa.generar_preferidas(k, rng)
    muestra = pa.generar_preguntas(k, 20000, pref, rng)
    for c in (pref, (0, 0, 0, 0, 0), (1, 1, 2, 2, 3)):
        estimada = sum(pa.cumple(c, q) for q in muestra) / len(muestra)
        ok &= abs(estimada - pa.precision_esperada(c, k, pref)) < 0.015
pref_a, pref_b = (0,) * 5, (0,) * 5
comprobar(ok and abs(pa.precision_esperada(pref_a, pa.K_ANTERIOR, pref_a) - 0.40376) < 1e-4
          and abs(pa.precision_esperada(pref_b, pa.K_BASE, pref_b) - 0.65 ** 5) < 1e-12,
          "Precisión esperada: fórmula = simulación (±0,015); todas preferidas: 0,4038 (k anterior) y 0,65^5 = 0,1160 (8^5)")

def probar_primera_muestra():
    k = (2, 2, 1, 1, 1)
    _, preguntas, _ = pa.generar_instancia(k, 3, 11)
    for r in (pa.exhaustiva(k, preguntas, 2)[0], pa.backtracking_poda(k, preguntas, 2),
              pa.busqueda_local(k, preguntas, 2, m=3)):
        comprobar((r.config, r.aciertos_sel, r.muestra_sel, r.consultas, r.sobrante, r.estado)
                  == (None, 0, 0, 0, 2, "sin_ganador"), f"{r.metodo}: primera muestra impagable")
    fila, = pa.correr_caso("prueba", k, 3, 11, 2, metodos=("Local",))
    comprobar(fila["muestra_seleccion"] == 0 and fila["precision_seleccion"] == "",
              "Local registra una muestra vacía sin precisión")
    r, _ = pa.exhaustiva(k, preguntas, 3)
    comprobar((r.muestra_sel, r.consultas, r.estado) == (3, 3, "presupuesto_agotado"),
              "Exhaustiva conserva la muestra de la primera hoja pagada")


probar_primera_muestra()

def probar_ejes_precision():
    from importlib.util import find_spec
    from tempfile import TemporaryDirectory

    if find_spec("matplotlib") is None:
        print("Prueba de ejes omitida porque matplotlib no está disponible.")
        return
    metodos = tuple(pa.ESTILO)
    casos = [("variar_n", (1,) * 5, 3, 1, metodos, {}),
             ("variar_C", (1,) * 5, 1, 8, metodos, {}),
             ("presupuesto", (2, 2, 1, 1, 1), 1, 1, metodos, {})]
    with TemporaryDirectory() as carpeta:
        _, resumen = pa.ejecutar_experimentos(carpeta, semillas=(0,), repeticiones=1,
                                               casos=casos, figuras=False)
        limites = pa.graficar(resumen, carpeta, 1)
    for escenario, figura in (("variar_n", "fig3_precision_vs_n.png"),
                              ("presupuesto", "fig6_presupuesto.png")):
        valores = [r["precision_n"] for r in resumen if r["escenario"] == escenario]
        minimo, maximo = limites[figura]
        comprobar("" in valores and all(minimo <= float(v) < maximo for v in valores if v != "")
                  and maximo == 1.05, f"{figura} incluye todas las precisiones y el 100 %")
    comprobar(0 in valores and pa.limite_precision([]) == pa.limite_precision([0]) == (0, .05),
              "Los ejes admiten precisiones nulas y series vacías")


probar_ejes_precision()

# 17. Determinismo: misma semilla, mismos resultados.
f1 = pa.correr_caso("prueba", (2, 2, 3), 20, 7, 48, repeticiones=1)
f2 = pa.correr_caso("prueba", (2, 2, 3), 20, 7, 48, repeticiones=1)
quitar = lambda fs: [{c: v for c, v in f.items() if c not in ("tiempo_s", "tiempo_generacion_s", "tiempo_validacion_s")} for f in fs]
comprobar(quitar(f1) == quitar(f2), "Determinismo: dos corridas con la misma semilla dan filas idénticas")

print()
print(f"{TOTAL - len(FALLOS)}/{TOTAL} comprobaciones correctas.")
if FALLOS:
    print("Fallaron:")
    for f in FALLOS:
        print(" -", f)
    sys.exit(1)
