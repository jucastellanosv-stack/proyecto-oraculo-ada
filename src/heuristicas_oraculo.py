# =====================================================================
#  Celda 4 del cuaderno del curso (proyecto_oraculo.ipynb): heurísticas
#  del equipo sobre el ORÁCULO REAL.
#
#  Uso: en Colab con GPU T4, ejecutar las celdas 1 a 3 del cuaderno del
#  curso, borrar el ejemplo de la celda 4 y pegar este archivo completo.
#  Usa `oraculo` y `busqueda`, ya definidos por la celda 3, y deja definidas
#  `mejor` (precisión, config) e `INSTANCIAS`, que usan las celdas siguientes.
#
#  Cuenta una consulta por cada pareja NUEVA (configuración, instancia),
#  igual que la caché del oráculo. Si el archivo de caché ya traía respuestas
#  de corridas anteriores, el oráculo no las vuelve a generar, pero aquí se
#  cuentan igual: el conteo es por corrida.
# =====================================================================
import math
import random

from oraculo import CATALOGO, RANURAS

try:
    from ayudas import curva
except ImportError:          # fuera del cuaderno del curso
    curva = None

B = 10_000            # presupuesto de consultas nuevas (el cuaderno usa 100 x 100)
INSTANCIAS = busqueda  # noqa: F821  (las 100 instancias de búsqueda, de la celda 3)
SEMILLA = 1           # semilla del oráculo (solo importa si temperatura > 0)
TEMPERATURA = 0.0
METODO = "rondas"  
REGLA = 1    # "local" o "rondas"
N0 = 2                # primera muestra de las rondas
LIMITE_PASADAS = 10


class Contador:
    """Envuelve oraculo.evaluar: controla B y cuenta parejas nuevas.

    Cuenta parejas distintas (configuración, instancia) dentro de ESTA
    búsqueda, con modelo y semilla fijos. La clave de caché del oráculo
    incluye además el modelo y la semilla (también con temperatura 0.0).
    `historial` guarda (consultas acumuladas, precisión) de cada evaluación
    sobre la muestra completa, para dibujar la mejor precisión frente a Q.
    """

    def __init__(self, oraculo, B):
        self.oraculo, self.B = oraculo, B
        self.vistas = set()
        self.historial = []

    @staticmethod
    def clave(config):
        return tuple(config[r] for r in RANURAS) + (config["temperatura"],)

    @property
    def usadas(self):
        return len(self.vistas)

    def nuevas(self, config, instancias):
        k = self.clave(config)
        return sum(1 for x in instancias if (k, x["id"]) not in self.vistas)

    def evaluar(self, config, instancias):
        """Devuelve el Resultado del oráculo, o None si no alcanza el presupuesto."""
        if self.usadas + self.nuevas(config, instancias) > self.B:
            return None
        r = self.oraculo.evaluar(config, instancias, semilla=SEMILLA)
        k = self.clave(config)
        self.vistas.update((k, x["id"]) for x in instancias)
        return r

    def anotar(self, precision):
        self.historial.append((self.usadas, precision))


def config_de_indice(indice):
    """Configuración número `indice` (desde 0) en orden lexicográfico de ranuras."""
    valores = []
    for ranura in reversed(RANURAS):
        indice, v = divmod(indice, len(CATALOGO[ranura]))
        valores.append(v)
    return dict(zip(RANURAS, reversed(valores)), temperatura=TEMPERATURA)


def busqueda_local(contador, instancias, inicial=None, limite_pasadas=LIMITE_PASADAS):
    """Ascenso por coordenadas: misma muestra para todas, solo mejoras estrictas."""
    actual = inicial or dict({r: 0 for r in RANURAS}, temperatura=TEMPERATURA)
    r = contador.evaluar(actual, instancias)
    if r is None:
        return None, "sin_ganador"
    p_actual = r.precision
    contador.anotar(p_actual)
    for _ in range(limite_pasadas):
        cambio = False
        for ranura in RANURAS:
            mejor_c, mejor_p = actual, p_actual
            for v in range(len(CATALOGO[ranura])):
                vecino = dict(actual, **{ranura: v})
                r = contador.evaluar(vecino, instancias)
                if r is None:
                    return (mejor_p, mejor_c), "presupuesto_agotado"
                contador.anotar(r.precision)
                if r.precision > mejor_p:
                    mejor_c, mejor_p = vecino, r.precision
            if mejor_c != actual:
                actual, p_actual, cambio = mejor_c, mejor_p, True
        if not cambio:
            return (p_actual, actual), "convergencia"
    return (p_actual, actual), "limite_pasadas"


def costo_plan(a0, n, n0):
    """Consultas de un plan completo de rondas con a0 candidatas (memoria y tope n)."""
    total, activos, anterior, t = 0, a0, 0, min(n0, n)
    while True:
        total += activos * (t - anterior)
        if activos == 1 or t == n:
            return total
        activos = math.ceil(activos / 2)
        if activos == 1:
            return total
        anterior, t = t, min(n, 2 * t)


def rondas_muestra(contador, instancias, n0=N0, semilla=SEMILLA, regla=1):    """Descarte por rondas sobre a0 configuraciones sorteadas cuyo plan cabe en B."""
    C = math.prod(len(CATALOGO[r]) for r in RANURAS)
    n = len(instancias)
    restante = contador.B - contador.usadas
    if costo_plan(C, n, n0) <= restante:
        a0 = C
    else:
        a0, p = 0, 1
        while p < C:
            if costo_plan(p, n, n0) <= restante:
                a0 = p
            p *= 2
    if a0 == 0:
        return None, "sin_ganador"
    rng = random.Random(2_000_003 + semilla)
    activos = sorted(range(C)) if a0 == C else sorted(rng.sample(range(C), a0))
    anterior, t, ganador = 0, min(n0, n), None
    while activos:
        if contador.usadas + len(activos) * (t - anterior) > contador.B:
            return ganador, "presupuesto_agotado" if ganador else "sin_ganador"
        puntaje = {i: contador.evaluar(config_de_indice(i), instancias[:t]).precision
                   for i in activos}
activos.sort(key=lambda i: (-puntaje[i], i))

if regla == 2 and t == n:
    finalistas = activos[:2]
    ganador = (
        puntaje[finalistas[0]],
        config_de_indice(finalistas[0])
    )
else:
    ganador = (
        puntaje[activos[0]],
        config_de_indice(activos[0])
    )
        if t == n:                                        # solo muestras completas
            contador.anotar(ganador[0])
        if len(activos) == 1 or t == n:
            break
        activos = activos[: math.ceil(len(activos) / 2)]
        if len(activos) == 1:
            break
        anterior, t = t, min(n, 2 * t)
        # REGLA 1: mejora local cambiando una ranura a la vez
    if regla == 1 and ganador is not None:
        mejor_p, mejor_config = ganador
        hubo_mejora = True

        while hubo_mejora:
            hubo_mejora = False

            for ranura in RANURAS:
                for v in range(len(CATALOGO[ranura])):

                    vecino = dict(mejor_config)
                    vecino[ranura] = v

                    if vecino == mejor_config:
                        continue

                    resultado = contador.evaluar(vecino, instancias)

                    if resultado is None:
                        return (mejor_p, mejor_config), "presupuesto_agotado"

                    contador.anotar(resultado.precision)

                    if resultado.precision > mejor_p:
                        mejor_p = resultado.precision
                        mejor_config = vecino
                        hubo_mejora = True

        ganador = (mejor_p, mejor_config)

    return ganador, "completo"


contador = Contador(oraculo, B)  # noqa: F821  (`oraculo` viene de la celda 3)
if METODO == "local":
    mejor, estado = busqueda_local(contador, INSTANCIAS)
else:
    mejor, estado = rondas_muestra(contador, INSTANCIAS)
print(f"método={METODO}  estado={estado}  consultas nuevas={contador.usadas} de B={B}")
if mejor is None:
    raise RuntimeError("Sin ganador: B no alcanza ni para la primera muestra. Aumente B.")
print(f"mejor precisión en búsqueda: {mejor[0]:.1%}")
print("mejor configuración:", mejor[1])
if curva is not None and contador.historial:
    # curva() dibuja la mejor precisión hasta cada evaluación sobre las n instancias.
    curva([p for _, p in contador.historial])
