#!/usr/bin/env python3
"""Genera, desde los CSV, las tablas del informe y el cotejo con el PDF anterior.

Uso:  python src/tablas_informe.py [carpeta_resultados] [carpeta_tablas]
Lee:
  resultados/resumen_promedios.csv           campaña principal (estructura del repositorio)
  resultados/anterior/resumen_promedios.csv  parámetros del informe anterior (cotejo)
Escribe:
  resultados/anterior/cotejo_pdf.csv          valores del PDF anterior frente a la corrida nueva
  informe/fuente/tablas/*.tex                 fragmentos LaTeX de las tablas
"""

import os
import sys
from statistics import mean

import proyecto_ada as pa

RES = sys.argv[1] if len(sys.argv) > 1 else "resultados"
TAB = sys.argv[2] if len(sys.argv) > 2 else os.path.join("informe", "fuente", "tablas")
os.makedirs(TAB, exist_ok=True)


def cargar(ruta):
    return pa.leer_csv(ruta) if os.path.exists(ruta) else []


resumen = cargar(os.path.join(RES, "resumen_promedios.csv"))
anterior = cargar(os.path.join(RES, "anterior", "resumen_promedios.csv"))


def fila(tabla, escenario, C, n, metodo, B=None):
    for r in tabla:
        if (r["escenario"] == escenario and int(r["C"]) == C and int(r["n"]) == n
                and r["metodo"] == metodo and (B is None or int(r["B_heuristicas"]) == B)):
            return r
    raise KeyError((escenario, C, n, metodo, B))


def num(r, col):
    return float(r[col]) if r[col] != "" else None


def miles(x, dec=0):
    """Espacio fino de miles y coma decimal (convención en español)."""
    if x is None:
        return "---"
    s = f"{x:,.{dec}f}"
    return s.replace(",", "@").replace(".", "{,}").replace("@", "\\,")


def escribir(nombre, lineas):
    with open(os.path.join(TAB, nombre), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("% Generado por tablas_informe.py desde resultados/*.csv\n")
        fh.write("\n".join(lineas) + "\n")


NOMBRE = {"Exhaustiva": "Sin poda (exhaustiva)", "Con poda": "Con poda", "Uniforme": "Uniforme",
          "Rondas": "Rondas", "Local": "Local", "Rondas muestra": "Rondas (muestra)",
          "Aleatoria": "Aleatoria"}
CB = pa.producto(pa.K_BASE)

# ---------------------------------------------------------------------------
# 1. Cotejo con las cifras publicadas en el PDF anterior
# ---------------------------------------------------------------------------
REPORTADO = []  # (sección, escenario, C, n, método, columna, valor_pdf, decimales, tipo)
for met, cons, prec, res_, t in (("Exhaustiva", 21600, 0.3827, 0.422, 0.01500),
                                 ("Con poda", 3840, 0.3827, 0.422, 0.00241),
                                 ("Uniforme", 1152, 0.2373, 0.228, 0.00087),
                                 ("Rondas", 1024, 0.3827, 0.422, 0.00098),
                                 ("Local", 116.8, 0.1947, 0.194, 0.00013)):
    tipo_consultas = "datos" if met in ("Con poda", "Local") else "conteo"
    REPORTADO += [("11.2", "variar_n", 144, 150, met, "consultas", cons, 1, tipo_consultas),
                  ("11.2", "variar_n", 144, 150, met, "precision_n", prec, 4, "datos"),
                  ("11.2", "variar_n", 144, 150, met, "precision_reserva", res_, 3, "datos"),
                  ("11.2", "variar_n", 144, 150, met, "tiempo_s", t, 5, "tiempo")]
REPORTADO.append(("11.2", "variar_n", 144, 150, "Con poda", "revisiones_reglas_cota", 2741.4, 1, "datos"))
for n, cx, tx, cp, rp, tp in ((25, 3600, 0.00277, 820, 458.6, 0.00056),
                              (50, 7200, 0.00520, 1360, 875.8, 0.00086),
                              (100, 14400, 0.01277, 2400, 1790.6, 0.00164),
                              (150, 21600, 0.01500, 3840, 2741.4, 0.00241),
                              (300, 43200, 0.03034, 7440, 5355.4, 0.00463)):
    REPORTADO += [("11.3", "variar_n", 144, n, "Exhaustiva", "consultas", cx, 0, "conteo"),
                  ("11.3", "variar_n", 144, n, "Exhaustiva", "tiempo_s", tx, 5, "tiempo"),
                  ("11.3", "variar_n", 144, n, "Con poda", "consultas", cp, 0, "datos"),
                  ("11.3", "variar_n", 144, n, "Con poda", "revisiones_reglas_cota", rp, 1, "datos"),
                  ("11.3", "variar_n", 144, n, "Con poda", "tiempo_s", tp, 5, "tiempo")]
for C, cx, tx in ((32, 4800, 0.00283), (72, 10800, 0.00664), (144, 21600, 0.01306),
                  (324, 48600, 0.03187), (1024, 153600, 0.10742)):
    REPORTADO += [("11.4", "variar_C", C, 150, "Exhaustiva", "consultas", cx, 0, "conteo"),
                  ("11.4", "variar_C", C, 150, "Exhaustiva", "tiempo_s", tx, 5, "tiempo")]
REPORTADO.append(("11.4", "variar_C", 72, 150, "Rondas", "brecha", 0.032, 3, "datos"))
REPORTADO += [
    ("11.4", "temperatura", 432, 150, "Exhaustiva", "consultas", 64800, 0, "conteo"),
    ("11.4", "temperatura", 432, 150, "Exhaustiva", "precision_n", 0.3173, 4, "datos"),
    ("11.4", "temperatura", 432, 150, "Con poda", "consultas", 4320, 0, "datos"),
    ("11.4", "temperatura", 432, 150, "Con poda", "revisiones_reglas_cota", 4458.8, 1, "datos"),
    ("11.4", "temperatura", 432, 150, "Con poda", "precision_n", 0.3173, 4, "datos"),
    ("11.4", "temperatura", 432, 150, "Uniforme", "consultas", 3456, 0, "conteo"),
    ("11.4", "temperatura", 432, 150, "Uniforme", "precision_n", 0.2213, 4, "datos"),
    ("11.4", "temperatura", 432, 150, "Rondas", "consultas", 3040, 0, "conteo"),
    ("11.4", "temperatura", 432, 150, "Rondas", "precision_n", 0.3000, 4, "datos"),
    ("11.4", "temperatura", 432, 150, "Local", "consultas", 153.6, 1, "datos"),
    ("11.4", "temperatura", 432, 150, "Local", "precision_n", 0.1680, 4, "datos"),
    ("11.4", "C3840", 3840, 150, "Exhaustiva", "consultas", 576000, 0, "conteo"),
    ("11.4", "C3840", 3840, 150, "Exhaustiva", "precision_n", 0.1893, 4, "datos"),
    ("11.4", "C3840", 3840, 150, "Con poda", "consultas", 83700, 0, "datos"),
    ("11.4", "C3840", 3840, 150, "Con poda", "revisiones_reglas_cota", 14394, 0, "datos"),
    ("11.4", "C3840", 3840, 150, "Uniforme", "consultas", 30720, 0, "conteo"),
    ("11.4", "C3840", 3840, 150, "Uniforme", "precision_n", 0.1040, 4, "datos"),
    ("11.4", "C3840", 3840, 150, "Rondas", "consultas", 30720, 0, "conteo"),
    ("11.4", "C3840", 3840, 150, "Rondas", "precision_n", 0.1733, 4, "datos"),
]

if anterior:
    cotejo = []
    for sec, esc, C, n, met, col, vpdf, dec, tipo in REPORTADO:
        vnuevo = num(fila(anterior, esc, C, n, met), col)
        coincide = ("no aplica (depende de la máquina)" if tipo == "tiempo"
                    else ("sí" if round(vnuevo, dec) == round(vpdf, dec) else "NO"))
        cotejo.append({"seccion_pdf": sec, "escenario": esc, "C": C, "n": n, "metodo": met,
                       "magnitud": col, "tipo": tipo, "valor_pdf": vpdf,
                       "valor_corrida_nueva": round(vnuevo, 6), "coincide": coincide})
    pa.escribir_csv(os.path.join(RES, "anterior", "cotejo_pdf.csv"), cotejo)
    no_tiempo = [c for c in cotejo if c["tipo"] != "tiempo"]
    iguales = sum(1 for c in no_tiempo if c["coincide"] == "sí")
    print(f"Cotejo: {iguales}/{len(no_tiempo)} cifras no temporales del PDF anterior coinciden.")
    lin = [r"\begin{tabular}{llrr}", r"\toprule",
           r"Grupo de cifras del PDF anterior & Tipo & Cifras & Coinciden \\", r"\midrule"]
    grupos = {}
    for c in cotejo:
        g = grupos.setdefault((c["seccion_pdf"], c["tipo"]), [0, 0])
        g[0] += 1
        g[1] += c["coincide"] == "sí"
    TIPOS = {"conteo": "conteo fijado por los parámetros", "datos": "depende de los datos",
             "tiempo": "tiempo de pared"}
    for (sec, tipo), (tot, ok) in sorted(grupos.items()):
        lin.append(f"\\S{sec} & {TIPOS[tipo]} & {tot} & {ok if tipo != 'tiempo' else 'no aplica'} \\\\")
    lin += [r"\bottomrule", r"\end{tabular}"]
    escribir("tabla_cotejo.tex", lin)

# ---------------------------------------------------------------------------
# 2. Tablas de la campaña principal (estructura del repositorio)
# ---------------------------------------------------------------------------
METODOS = ("Exhaustiva", "Con poda", "Uniforme", "Rondas", "Local")
ENCABEZADO = (r"Método & Límite & Consultas & Sobrante & Prec.\ selección & Prec.\ $n$"
              r" & Prec.\ validación & Prec.\ esperada & Tiempo (ms) \\")


def linea_metodo(r, met, dec_cons=0):
    return (f"{NOMBRE[met]} & {miles(num(r, 'limite'))} & {miles(num(r, 'consultas'), dec_cons)}"
            f" & {miles(num(r, 'sobrante'), dec_cons)} & {miles(num(r, 'precision_seleccion'), 4)}"
            f" & {miles(num(r, 'precision_n'), 4)} & {miles(num(r, 'precision_reserva'), 3)}"
            f" & {miles(num(r, 'precision_esperada'), 3)} & {miles(1000 * num(r, 'tiempo_s'), 2)} \\\\")


if resumen:
    lin = [r"\begin{tabular}{lrrrrrrrr}", r"\toprule", ENCABEZADO, r"\midrule"]
    for met in METODOS:
        r = fila(resumen, "variar_n", CB, pa.N_BASE, met)
        lin.append(linea_metodo(r, met, 1 if met == "Local" else 0))
    lin += [r"\bottomrule", r"\end{tabular}"]
    escribir("tabla_principal.tex", lin)

    lin = [r"\begin{tabular}{lrrrrrrrr}", r"\toprule", ENCABEZADO, r"\midrule"]
    ref = fila(resumen, "variar_n", CB, pa.N_BASE, "Exhaustiva")
    lin.append(linea_metodo(ref, "Exhaustiva"))
    lin.append(r"\midrule")
    for met in pa.METODOS_CUADERNO:
        r = fila(resumen, "cuaderno", CB, pa.N_BASE, met)
        lin.append(linea_metodo(r, met, 1 if met == "Local" else 0))
    lin += [r"\bottomrule", r"\end{tabular}"]
    escribir("tabla_cuaderno.tex", lin)

    lin = [r"\begin{tabular}{rrrrrrr}", r"\toprule",
           r"$n$ & $Cn$ & Sin poda (ms) & $\frac{\text{tiempo}}{Cn}$ (ns) & Poda: consultas & Poda: revisiones & Poda (ms) \\",
           r"\midrule"]
    for n in pa.VALORES_N:
        rx, rp = fila(resumen, "variar_n", CB, n, "Exhaustiva"), fila(resumen, "variar_n", CB, n, "Con poda")
        t = num(rx, "tiempo_s")
        lin.append(f"{n} & {miles(num(rx, 'consultas'))} & {miles(1000 * t, 1)} & {miles(1e9 * t / (CB * n), 0)}"
                   f" & {miles(num(rp, 'consultas'))} & {miles(num(rp, 'revisiones_reglas_cota'), 1)}"
                   f" & {miles(1000 * num(rp, 'tiempo_s'), 2)} \\\\")
    lin += [r"\bottomrule", r"\end{tabular}"]
    escribir("tabla_n.tex", lin)

    lin = [r"\begin{tabular}{rlrrrrr}", r"\toprule",
           r"$C$ & $k$ & $Cn$ & Sin poda (ms) & $\frac{\text{tiempo}}{Cn}$ (ns) & Poda: consultas & Rondas: brecha \\",
           r"\midrule"]
    for C, k in pa.K_POR_C.items():
        rx, rp, rr = (fila(resumen, "variar_C", C, pa.N_BASE, m) for m in ("Exhaustiva", "Con poda", "Rondas"))
        t = num(rx, "tiempo_s")
        lin.append(f"{miles(C)} & $({','.join(map(str, k))})$ & {miles(num(rx, 'consultas'))} & {miles(1000 * t, 1)}"
                   f" & {miles(1e9 * t / (C * pa.N_BASE), 0)} & {miles(num(rp, 'consultas'))}"
                   f" & {miles(num(rr, 'brecha'), 3)} \\\\")
    lin += [r"\bottomrule", r"\end{tabular}"]
    escribir("tabla_C.tex", lin)

    CT = pa.producto(pa.K_TEMPERATURA)
    lin = [r"\begin{tabular}{lrrrrrrrr}", r"\toprule", ENCABEZADO, r"\midrule"]
    for met in METODOS:
        r = fila(resumen, "temperatura", CT, pa.N_BASE, met)
        lin.append(linea_metodo(r, met, 1 if met == "Local" else 0))
    lin += [r"\bottomrule", r"\end{tabular}"]
    escribir("tabla_temperatura.tex", lin)

    lin = [r"\begin{tabular}{r|rr|rr|rrr|r|rr}", r"\toprule",
           r" & \multicolumn{2}{c|}{Uniforme} & \multicolumn{2}{c|}{Rondas} & \multicolumn{3}{c|}{Rondas (muestra)}"
           r" & Aleatoria & \multicolumn{2}{c}{Local} \\",
           r"$B$ & $m$ & prec.\ $n$ & gasto & prec.\ $n$ & $a_0$ & gasto & prec.\ $n$ & prec.\ $n$ & gasto & prec.\ $n$ \\",
           r"\midrule"]
    for B in pa.PRESUPUESTOS_COMPARACION:
        g = {m: fila(resumen, "presupuesto", CB, pa.N_BASE, m, B) for m in pa.METODOS_PRESUPUESTO}
        a0 = pa.candidatas_que_caben(CB, pa.N_BASE, pa.N0_RONDAS, B)
        lin.append(f"{miles(B)} & {min(pa.N_BASE, B // CB)} & {miles(num(g['Uniforme'], 'precision_n'), 4)}"
                   f" & {miles(num(g['Rondas'], 'consultas'))} & {miles(num(g['Rondas'], 'precision_n'), 4)}"
                   f" & {miles(a0)} & {miles(num(g['Rondas muestra'], 'consultas'))}"
                   f" & {miles(num(g['Rondas muestra'], 'precision_n'), 4)}"
                   f" & {miles(num(g['Aleatoria'], 'precision_n'), 4)}"
                   f" & {miles(num(g['Local'], 'consultas'), 1)} & {miles(num(g['Local'], 'precision_n'), 4)} \\\\")
    lin += [r"\bottomrule", r"\end{tabular}"]
    escribir("tabla_presupuesto.tex", lin)
    print("Tablas de la campaña principal escritas en", TAB)

# ---------------------------------------------------------------------------
# 3. Tablas de rondas (solo dependen de C, n, n0 y B)
# ---------------------------------------------------------------------------
CT = pa.producto(pa.K_TEMPERATURA)
planes = [(r"$C=32\,768$, $B=8C$", CB, 8 * CB),
          (r"muestra $a_0=1\,024$, $B=10\,000$",
           pa.candidatas_que_caben(CB, pa.N_BASE, 2, pa.B_CUADERNO), pa.B_CUADERNO),
          (r"$C=98\,304$ (temp.), $B=8C$", CT, 8 * CT)]
datos = []
for titulo, C, B in planes:
    completo, total = pa.plan_rondas(C, pa.N_BASE, 2)
    _, gastado = pa.plan_rondas(C, pa.N_BASE, 2, B=B)
    datos.append((titulo, C, B, completo, total, gastado))
filas_max = max(len(d[3]) for d in datos)


def multi(i, texto):
    return r"\multicolumn{3}{" + ("r|" if i < 2 else "r") + "}{" + texto + "}"


lin = [r"\begin{tabular}{rrr|rrr|rrr|rrr}", r"\toprule",
       r" & & & " + " & ".join(r"\multicolumn{3}{" + ("c|" if i < 2 else "c") + "}{" + d[0] + "}"
                               for i, d in enumerate(datos)) + r" \\",
       r"$r$ & $t_r$ & $t_r-t_{r-1}$ & " + " & ".join([r"$a_r$ & costo & acum."] * 3) + r" \\",
       r"\midrule"]
for i in range(filas_max):
    celdas, base = [], None
    for _, C, B, completo, total, gastado in datos:
        if i < len(completo):
            f = completo[i]
            acum = sum(g["costo"] for g in completo[: i + 1])
            marca = r"$^{\dagger}$" if acum > B and acum - f["costo"] <= B else ""
            celdas.append(f"{miles(f['a_r'])} & {miles(f['costo'])} & {miles(acum)}{marca}")
            base = base or f
        else:
            celdas.append(" & & ")
    lin.append(f"{i} & {base['t_r']} & {base['nuevas_por_candidata']} & " + " & ".join(celdas) + r" \\")
lin.append(r"\midrule")
lin.append(r"\multicolumn{3}{l|}{Total con $B$ suficiente} & "
           + " & ".join(multi(i, miles(d[4])) for i, d in enumerate(datos)) + r" \\")
lin.append(r"\multicolumn{3}{l|}{Gasto con ese $B$ (sobrante)} & "
           + " & ".join(multi(i, f"{miles(d[5])} ({miles(d[2] - d[5])})") for i, d in enumerate(datos))
           + r" \\")
lin += [r"\bottomrule", r"\end{tabular}"]
escribir("tabla_rondas.tex", lin)

completo, total = pa.plan_rondas(144, 150, 2)
_, gastado = pa.plan_rondas(144, 150, 2, B=1152)
acum = 0
lin = [r"\begin{tabular}{rrrrrrr}", r"\toprule",
       r"$r$ & $a_r$ & $t_r$ & $t_r-t_{r-1}$ & costo & acumulado & saldo con $B=1\,152$ \\", r"\midrule"]
for f in completo:
    acum += f["costo"]
    marca = r"$^{\dagger}$" if acum > 1152 and acum - f["costo"] <= 1152 else ""
    saldo = miles(1152 - acum) if acum <= 1152 else "no cabe"
    lin.append(f"{f['r']} & {f['a_r']} & {f['t_r']} & {f['nuevas_por_candidata']} & {miles(f['costo'])}"
               f" & {miles(acum)}{marca} & {saldo} \\\\")
lin += [r"\midrule",
        r"\multicolumn{4}{l}{Total con $B$ suficiente} & \multicolumn{3}{r}{" + miles(total) + r"} \\",
        r"\multicolumn{4}{l}{Con $B=1\,152$: gasto (sobrante)} & \multicolumn{3}{r}{"
        + f"{miles(gastado)} ({miles(1152 - gastado)})" + r"} \\",
        r"\bottomrule", r"\end{tabular}"]
escribir("tabla_rondas_144.tex", lin)
print("Tablas de rondas escritas.")

from collections import defaultdict
from statistics import mean

corridas = cargar(os.path.join(RES, "experimentos.csv"))
grupos = defaultdict(list)
for r in corridas:
    if r["escenario"] in ("variar_n", "cuaderno", "presupuesto") and int(r["n"]) == pa.N_BASE:
        grupos[(r["escenario"], int(r["B_heuristicas"]), r["metodo"])].append(r)

FACTOR_8C = pa.FACTOR_B * CB
macros = []
for nombre, metodo, campo, escala, dec in [
    ("PodaConsultas", "Con poda", "consultas", 1, 0),
    ("PodaHojas", "Con poda", "consultas", 1 / pa.N_BASE, 1),
    ("PodaRevisiones", "Con poda", "revisiones_reglas_cota", 1, 1),
    ("PodaTiempo", "Con poda", "tiempo_s", 1000, 2),
    ("ExactaTiempo", "Exhaustiva", "tiempo_s", 1000, 2),
    ("ExactaBusqueda", "Exhaustiva", "precision_n", 1, 3),
    ("ExactaReserva", "Exhaustiva", "precision_reserva", 1, 3),
    ("ExactaEsperada", "Exhaustiva", "precision_esperada", 1, 3),
    ("UniformeSeleccion", "Uniforme", "precision_seleccion", 1, 3),
    ("UniformeBusqueda", "Uniforme", "precision_n", 1, 3),
    ("UniformeEsperada", "Uniforme", "precision_esperada", 1, 3),
    ("LocalConsultas", "Local", "consultas", 1, 0),
    ("LocalEsperada", "Local", "precision_esperada", 1, 3),
    ("LocalOptimos", "Local", "optimos", 1, 0),
    ("RondasOptimos", "Rondas", "optimos", 1, 0),
]:
    r = fila(resumen, "variar_n", CB, pa.N_BASE, metodo)
    B = int(r["B_heuristicas"])
    valor = (sum(num(x, "brecha") == 0 for x in grupos["variar_n", B, metodo])
             if campo == "optimos" else num(r, campo) * escala)
    macros.extend([f"% variar_n, k={r['k']}, n={r['n']}, B heurístico={B}, límite={r['limite']}, {metodo}",
                   rf"\newcommand{{\{nombre}}}{{{miles(valor, dec)}}}"])
# El cociente de medias pondera cada operación por igual entre las semillas.
def teoria_n():
    lineas = [r"\begin{tabular}{lrrrrrr}", r"\toprule",
              r"Método & $n$ & Consultas & $A$ & Media (ms) & ns/unidad & Rango (ms) \\",
              r"\midrule"]
    razones = []
    sufijos = {"Exhaustiva": "Exacta", "Con poda": "Poda", "Uniforme": "Uniforme",
               "Rondas": "Rondas", "Local": "Local"}
    for metodo, sufijo in sufijos.items():
        puntos = []
        for n in sorted({int(r["n"]) for r in resumen if r["escenario"] == "variar_n"}):
            r = fila(resumen, "variar_n", CB, n, metodo, FACTOR_8C)
            consultas = num(r, "consultas")
            revisiones = 0
            rango = "---"
            tiempo = num(r, "tiempo_s")
            if metodo == "Exhaustiva":
                consultas = CB * n
                muestras = [num(f, "tiempo_s") * 1000 for f in corridas
                            if f["escenario"] == "variar_n" and int(f["n"]) == n
                            and f["metodo"] == metodo and int(f["C"]) == CB
                            and int(f["B_heuristicas"]) == FACTOR_8C]
                rango = f"{miles(min(muestras), 2)}--{miles(max(muestras), 2)}"
            elif metodo == "Con poda":
                revisiones = num(r, "revisiones_reglas_cota")
            elif metodo == "Uniforme":
                consultas = CB * min(n, FACTOR_8C // CB)
            elif metodo == "Rondas":
                _, consultas = pa.plan_rondas(CB, n, pa.N0_RONDAS, FACTOR_8C)
            unidades = consultas + revisiones
            puntos.append((tiempo, unidades))
            lineas.append(" & ".join([metodo, str(n), miles(consultas, 0 if float(consultas).is_integer() else 1),
                                     miles(revisiones, 0 if float(revisiones).is_integer() else 1) if revisiones else "---",
                                     miles(tiempo * 1000, 2), miles(tiempo * 1e9 / unidades, 1),
                                     rango]) + r" \\")
        t0, u0 = puntos[0]
        t1, u1 = puntos[-1]
        razones.append(f"{metodo} & {miles(t1/t0, 2)} & {miles(u1/u0, 2)}" + r" \\")
        for prefijo, razon in (("RazonTiempo", t1/t0), ("RazonConteo", u1/u0)):
            macros.append(rf"\newcommand{{\{prefijo}{sufijo}}}{{{miles(razon, 2)}}}")
    lineas.extend([r"\bottomrule", r"\end{tabular}", r"\par\smallskip",
                   r"\begin{tabular}{lrr}", r"\toprule",
                   r"Método & $t_{100}/t_{20}$ & Unidades$_{100}$/unidades$_{20}$ \\",
                   r"\midrule", *razones, r"\bottomrule", r"\end{tabular}",
                   r"\par\smallskip {\small Las unidades son $Cn$ (exhaustiva), "
                   r"$Hn+A$ (poda, una unidad por consulta o revisión), $Cm$ (uniforme), "
                   r"$Q$ del plan (rondas) y $Q$ medido (local). El rango recoge el mínimo "
                   r"y el máximo de las medianas por semilla.}"])
    escribir("tabla_teoria_n.tex", lineas)


teoria_n()


def ajuste_afin():
    """Mínimos cuadrados de T(n) = C(alfa + beta n) para la exhaustiva de variar_n."""
    puntos = [(int(r["n"]), num(r, "tiempo_s")) for r in resumen
              if r["escenario"] == "variar_n" and r["metodo"] == "Exhaustiva"]
    xs, ys = zip(*sorted(puntos))
    mx, my = mean(xs), mean(ys)
    b = sum((x - mx) * (y - my) for x, y in puntos) / sum((x - mx) ** 2 for x in xs)
    a = my - b * mx
    total = sum((y - my) ** 2 for y in ys)
    residuo = sum((y - (a + b * x)) ** 2 for x, y in puntos)
    macros.extend([
        "% Ajuste afín T(n) = C(alfa + beta n) de la exhaustiva, variar_n, C = 32 768",
        rf"\newcommand{{\AjusteAlfa}}{{{miles(a / CB * 1e9, 0)}}}",
        rf"\newcommand{{\AjusteBeta}}{{{miles(b / CB * 1e9, 0)}}}",
        rf"\newcommand{{\AjusteRdos}}{{{miles(1 - residuo / total, 4)}}}",
        rf"\newcommand{{\NsParMin}}{{{miles(min(y / (CB * x) for x, y in puntos) * 1e9, 0)}}}",
        rf"\newcommand{{\NsParMax}}{{{miles(max(y / (CB * x) for x, y in puntos) * 1e9, 0)}}}",
    ])


ajuste_afin()
escribir("cifras.tex", macros)

def calidad(lote):
    """Brecha OPT-ALG en precisión sobre n, peor brecha, óptimos, razón ALG/OPT (OPT>0)."""
    ganan = [r for r in lote if r["precision_n"] != ""]
    brechas = [num(r, "brecha") for r in ganan]
    razones = [num(r, "precision_n") / num(r, "optimo_n") for r in ganan if num(r, "optimo_n") > 0]
    return {"media": mean(brechas) if brechas else None, "peor": max(brechas, default=None),
            "optimos": brechas.count(0), "corridas": len(lote),
            "razon": mean(razones) if razones else None,
            "cero": sum(num(r, "optimo_n") == 0 for r in lote), "sg": len(lote) - len(ganan)}


lin = [r"\begin{tabular}{llrrcrcc}", r"\toprule",
       r"Escenario & Método & Brecha media & Peor brecha & Óptimo & ALG/OPT & OPT$=0$ & Sin ganador \\",
       r"\midrule"]
for esc, B, etiqueta, metodos in (
        ("variar_n", FACTOR_8C, r"Principal ($B=8C$)", ("Exhaustiva", "Con poda", "Uniforme", "Rondas", "Local")),
        ("cuaderno", pa.B_CUADERNO, r"Cuaderno ($B=10\,000$)", ("Uniforme", "Aleatoria", "Rondas muestra", "Local"))):
    for metodo in metodos:
        q = calidad(grupos[esc, B, metodo])
        lin.append(" & ".join([etiqueta, NOMBRE[metodo], miles(q["media"], 3), miles(q["peor"], 3),
                               f"{q['optimos']}/{q['corridas']}", miles(q["razon"], 3),
                               str(q["cero"]), str(q["sg"])]) + r" \\")
        etiqueta = ""
    lin.append(r"\midrule" if esc == "variar_n" else r"\bottomrule")
lin.append(r"\end{tabular}")
escribir("tabla_calidad.tex", lin)

metodos_b = ("Uniforme", "Rondas", "Rondas muestra", "Aleatoria", "Local")
lin = [r"\begin{tabular}{r" + "c" * len(metodos_b) + "}", r"\toprule",
       r"$B$ & " + " & ".join(NOMBRE[m] for m in metodos_b) + r" \\", r"\midrule"]
for B in pa.PRESUPUESTOS_COMPARACION:
    celdas = []
    for metodo in metodos_b:
        q = calidad(grupos["presupuesto", B, metodo])
        celdas.append("sin ganador" if q["sg"] == q["corridas"] else
                      f"{miles(q['media'], 3)} ({miles(q['peor'], 3)}) {q['optimos']}/{q['corridas']}")
    lin.append(miles(B) + " & " + " & ".join(celdas) + r" \\")
lin += [r"\bottomrule", r"\end{tabular}"]
escribir("tabla_calidad_presupuesto.tex", lin)
print("Tablas de calidad escritas.")
