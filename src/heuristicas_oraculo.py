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
METODO = "local"      # "local" o "rondas"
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


def busqueda_local(contador, instancias, inicial=None, limite_pasadas=LIMITE_PASADAS,
                   regla=None):
    """Busca con la misma muestra completa y el mismo contador en cada alternativa."""
    if regla is not None and (type(regla) is not int or regla not in (1, 2, 3)):
        raise ValueError("regla debe ser 1, 2 o 3")

    def evaluar(config):
        resultado = contador.evaluar(config, instancias)
        if resultado is not None:
            contador.anotar(resultado.precision)
        return resultado

    def agotar(etapa, ranura, vecino):
        if regla is not None:
            indices = tuple(vecino[r] for r in RANURAS)
            contador.detalle_terminacion = (
                f"{etapa}, ranura {ranura}, índice {vecino[ranura]}, "
                f"configuración pendiente {indices}"
            )
        return "presupuesto_agotado"

    def ascender(ganador, ranuras, pasadas, etapa):
        for pasada in range(1, pasadas + 1):
            anterior = ganador
            for ranura in ranuras:
                _, actual = ganador
                for indice in range(len(CATALOGO[ranura])):
                    vecino = dict(actual, **{ranura: indice})
                    resultado = evaluar(vecino)
                    if resultado is None:
                        return ganador, agotar(f"{etapa}, pasada {pasada}", ranura, vecino)
                    if resultado.precision > ganador[0]:
                        ganador = resultado.precision, vecino
            if ganador == anterior:
                return ganador, "convergencia"
        return ganador, "limite_pasadas"

    inicial = inicial or dict({r: 0 for r in RANURAS}, temperatura=TEMPERATURA)
    resultado = evaluar(inicial)
    if resultado is None:
        if regla is not None:
            contador.detalle_terminacion = "Evaluación de la configuración inicial"
        return None, "sin_ganador"
    partida = resultado.precision, inicial
    if regla is None:
        return ascender(partida, RANURAS, limite_pasadas, "Búsqueda grupal")
    if limite_pasadas <= 0:
        return partida, "limite_pasadas"

    if regla == 1:
        ganador, estado = ascender(partida, RANURAS, 1, "Pasada habitual")
        if estado == "presupuesto_agotado":
            return ganador, estado
        _, base = ganador
        for ranura in RANURAS:
            for indice in range(len(CATALOGO[ranura])):
                if indice == base[ranura]:
                    continue
                vecino = dict(base, **{ranura: indice})
                resultado = evaluar(vecino)
                if resultado is None:
                    return ganador, agotar("Vecindad final", ranura, vecino)
                if resultado.precision > ganador[0]:
                    ganador = resultado.precision, vecino
        return ganador, "completo"

    if regla == 2:
        def prioridad(candidato):
            precision, config = candidato
            return -precision, tuple(config[r] for r in RANURAS)

        caminos = [partida]
        ganador = partida
        for ranura in RANURAS:
            por_indice = {}
            for camino, (_, base) in enumerate(caminos, start=1):
                for indice in range(len(CATALOGO[ranura])):
                    vecino = dict(base, **{ranura: indice})
                    resultado = evaluar(vecino)
                    if resultado is None:
                        return ganador, agotar(f"Camino {camino}", ranura, vecino)
                    candidato = resultado.precision, vecino
                    previo = por_indice.get(indice)
                    if previo is None or prioridad(candidato) < prioridad(previo):
                        por_indice[indice] = candidato
                    if prioridad(candidato) < prioridad(ganador):
                        ganador = candidato
            caminos = sorted(por_indice.values(), key=prioridad)[:2]
        return caminos[0], "completo"

    primero, estado_primero = ascender(
        partida, ("rol", "estrategia", "formato"), limite_pasadas, "Grupo 1"
    )
    if estado_primero == "presupuesto_agotado":
        return primero, estado_primero
    segundo, estado_segundo = ascender(
        partida, ("estilo", "cierre"), limite_pasadas, "Grupo 2"
    )
    ganador = max((primero, segundo), key=lambda candidato: candidato[0])
    if estado_segundo == "presupuesto_agotado":
        return ganador, estado_segundo
    if "limite_pasadas" in (estado_primero, estado_segundo):
        return ganador, "limite_pasadas"
    return ganador, "convergencia"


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


def rondas_muestra(contador, instancias, n0=N0, semilla=SEMILLA):
    """Descarte por rondas sobre a0 configuraciones sorteadas cuyo plan cabe en B."""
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
        activos.sort(key=lambda i: (-puntaje[i], i))     # desempate lexicográfico
        ganador = (puntaje[activos[0]], config_de_indice(activos[0]))
        if t == n:                                        # solo muestras completas
            contador.anotar(ganador[0])
        if len(activos) == 1 or t == n:
            break
        activos = activos[: math.ceil(len(activos) / 2)]
        if len(activos) == 1:
            break
        anterior, t = t, min(n, 2 * t)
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
