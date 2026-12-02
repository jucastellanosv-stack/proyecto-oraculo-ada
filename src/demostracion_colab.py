"""Formulario y salidas de la demostración del simulador en CPU."""

from html import escape
import base64
from time import perf_counter

import matplotlib.pyplot as plt
from IPython.display import HTML, Markdown, display
from matplotlib.patches import Patch
from matplotlib.ticker import PercentFormatter

import proyecto_ada as pa


def entero(valor, campo, minimo=None):
    condicion = "un entero" if minimo is None else f"un entero mayor o igual que {minimo}"
    mensaje = f"{campo} debe ser {condicion}."
    if type(valor) is not int or (minimo is not None and valor < minimo):
        raise ValueError(mensaje)
    return valor


def cantidad(numero):
    return f"{numero:,}".replace(",", " ")


def porcentaje(valor):
    return "—" if valor == "" else f"{100 * valor:.2f} %".replace(".", ",")


def mostrar_tabla(filas):
    columnas = ("Método", "Ganadora", "Estado", "Consultas nuevas", "Saldo",
                "Selección (aciertos/muestra)",
                "Precisión en búsqueda", "Precisión en validación", "Tiempo (s)")
    encabezado = "".join(f'<th scope="col">{titulo}</th>' for titulo in columnas)
    cuerpo = []
    for fila in filas:
        valores = (fila["config_elegida"] or "Sin ganador", fila["estado"],
                   cantidad(fila["consultas"]), cantidad(fila["sobrante"]),
                   (f'{fila["aciertos_seleccion"]}/{fila["muestra_seleccion"]}'
                    if fila["muestra_seleccion"] else "—"),
                   porcentaje(fila["precision_n"]), porcentaje(fila["precision_reserva"]),
                   f'{fila["tiempo_s"]:.6f}'.replace(".", ","))
        celdas = "".join(f"<td>{escape(valor)}</td>" for valor in valores)
        cuerpo.append(f'<tr><th scope="row">{fila["metodo"]}</th>{celdas}</tr>')
    estilo = ('<style>#tabla-ada {border-collapse: collapse; font-size: 1rem} '
              '#tabla-ada th, #tabla-ada td {padding: .5rem .7rem; text-align: right; '
              'border-bottom: 1px solid #8888} #tabla-ada th:first-child {text-align: left}</style>')
    display(HTML(estilo + f'<table id="tabla-ada"><thead><tr>{encabezado}</tr></thead>'
                 f'<tbody>{"".join(cuerpo)}</tbody></table>'))


def graficar_consultas(filas):
    presupuesto = filas[0]["B_heuristicas"]
    n = filas[0]["n"]
    grupos = []
    for usa_B, titulo in ((True, "Heurísticas · límite B"),
                          (False, "Métodos exactos · límite C × n")):
        grupo = [fila for fila in filas if (fila["metodo"] in pa.METODOS_PRESUPUESTO) == usa_B]
        if grupo:
            grupos.append((grupo, titulo, usa_B))

    fig, ejes = plt.subplots(len(grupos), 1, squeeze=False, layout="constrained",
                             figsize=(9, 1.4 + 1.1 * len(grupos) + .42 * len(filas)),
                             height_ratios=[len(grupo) for grupo, _, _ in grupos])
    fig.suptitle(f"Consultas por método · n = {cantidad(n)}", fontsize=15, weight="bold")
    for ax, (grupo, titulo, usa_B) in zip(ejes[:, 0], grupos):
        nombres = [fila["metodo"] for fila in grupo]
        consultas = [fila["consultas"] for fila in grupo]
        barras = ax.barh(nombres, consultas, color=[pa.ESTILO[nombre][0] for nombre in nombres])
        ax.bar_label(barras, labels=[cantidad(valor) for valor in consultas], padding=4, zorder=4,
                     bbox={"facecolor": ax.get_facecolor(), "edgecolor": "none", "pad": 1})
        if usa_B:
            ax.axvline(presupuesto, linestyle="--", color="#333333", zorder=1,
                       label=f"Presupuesto B = {cantidad(presupuesto)}")
            ax.legend(loc="lower right", bbox_to_anchor=(1, 1), frameon=False)
        mayor = max(*consultas, presupuesto if usa_B else 0, 1)
        ax.set(xlim=(0, mayor * 1.20), xlabel="Consultas nuevas usadas en la búsqueda")
        ax.set_title(titulo, loc="left")
        ax.invert_yaxis()
        ax.grid(axis="x", alpha=.2)
        ax.set_axisbelow(True)
    return fig


def graficar_precision(filas):
    n = filas[0]["n"]
    fig, ax = plt.subplots(figsize=(9, 2.0 + .65 * len(filas)), layout="constrained")
    posiciones = range(len(filas))
    leyenda = []
    for clave, etiqueta, color, offset in (
        ("precision_n", f"Búsqueda ({cantidad(n)} instancias)", "#17629b", -.19),
        ("precision_reserva", f"Validación ({pa.N_RESERVA} instancias)", "#a8461c", .19),
    ):
        puntos = [(i + offset, fila[clave]) for i, fila in enumerate(filas) if fila[clave] != ""]
        barras = ax.barh([y for y, _ in puntos], [valor for _, valor in puntos],
                         height=.33, color=color)
        ax.bar_label(barras, labels=[porcentaje(valor) for _, valor in puntos], padding=4)
        leyenda.append(Patch(facecolor=color, label=etiqueta))

    for i, fila in enumerate(filas):
        if not fila["config_elegida"]:
            ax.text(.015, i, "Sin ganador", va="center", color="#555555")
    ax.set_yticks(posiciones, [fila["metodo"] for fila in filas])
    ax.set(xlim=(0, 1.14), ylim=(len(filas) - .5, -.5), xlabel="Instancias acertadas (%)")
    ax.set_xticks([0, .25, .5, .75, 1])
    ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_title(f"Precisión en búsqueda y validación · n = {cantidad(n)}", loc="left",
                 fontsize=15, weight="bold")
    ax.legend(handles=leyenda, loc="upper center", bbox_to_anchor=(.5, -.24), ncols=2, frameon=False)
    ax.grid(axis="x", alpha=.2)
    ax.set_axisbelow(True)
    return fig


def explicar(filas):
    frases = []
    for clave, conjunto in (("precision_n", "búsqueda"), ("precision_reserva", "validación")):
        precisiones = [fila[clave] for fila in filas if fila[clave] != ""]
        if precisiones:
            mejor = max(precisiones)
            lideres = [fila["metodo"] for fila in filas if fila[clave] == mejor]
            if len(lideres) > 1:
                nombres = ", ".join(lideres[:-1]) + " y " + lideres[-1]
                resultado = f"hubo un empate entre {nombres} con"
            else:
                resultado = f"{lideres[0]} obtuvo"
            frases.append(f"En {conjunto}, {resultado} {porcentaje(mejor)}.")
    sin_ganador = [fila["metodo"] for fila in filas if not fila["config_elegida"]]
    if sin_ganador:
        verbo = "quedó" if len(sin_ganador) == 1 else "quedaron"
        frases.append(f"{', '.join(sin_ganador)} {verbo} sin ganador.")
    display(Markdown(" ".join(frases)))


def mostrar_demo(B, n, semilla, k, metodos, n0, m_local, L, cache, carpeta):
    entero(B, "B", 0)
    entero(n, "n", 1)
    entero(semilla, "Semilla")
    entero(n0, "n0", 1)
    entero(m_local, "m_local", 0)
    entero(L, "L", 1)
    for nombre, valor in zip(pa.CATEGORIAS, k):
        if entero(valor, nombre, 1) > 8:
            raise ValueError(f"{nombre} admite de 1 a 8 opciones.")
    if not metodos:
        raise ValueError("Marca al menos un método.")
    m = min(m_local or n, n)
    clave = pa.clave_referencia(k, n, semilla, pa.N_RESERVA)
    reutilizada = clave in cache
    if not reutilizada:
        cache.clear()  # conservar solo la referencia de la instancia actual
    inicio = perf_counter()
    filas = pa.correr_caso("demostracion", k, n, semilla, B, metodos=metodos,
                          n0=n0, m_local=m, limite_pasadas=L,
                          n_reserva=pa.N_RESERVA, repeticiones=1, cache_referencia=cache, reutilizar_referencia_medida=True)
    duracion = perf_counter() - inicio

    caso = filas[0]
    print("Parámetros efectivos")
    print(f"k = {k}, |C| = {caso['C']}, n = {n}, B = {B}, semilla = {semilla}")
    print(f"n0 = {n0}, m efectiva = {m}, L = {L}. Métodos: {', '.join(metodos)}")
    mostrar_tabla(filas)
    costo = cantidad(caso["costo_referencia_compartida"])
    estado = "reutilizada" if reutilizada else "calculada en esta corrida"
    tiempo_ref = (" El tiempo de Exhaustiva corresponde a la medición guardada."
                  if reutilizada and "Exhaustiva" in metodos else "")
    display(Markdown(
        f"La referencia exhaustiva ({estado}) cuesta **{costo} consultas** al construirse. "
        "Es compartida y queda fuera de B, que aplica a cada heurística. Exhaustiva y Con poda "
        f"usan el límite C × n. La validación usa {pa.N_RESERVA} instancias reservadas por "
        "configuración elegida. La tabla muestra un cronometraje de búsqueda por método."
        f"{tiempo_ref} El cálculo del caso tardó **{duracion:.3f} s** antes de dibujar."
    ))
    carpeta.mkdir(exist_ok=True)
    sufijo = (f"B{B}_n{n}_s{semilla}_k{caso['k']}_n0-{n0}_m{m}_L{L}_"
              + "-".join(metodos).replace(" ", "_"))
    csv = carpeta / f"demo_{sufijo}.csv"
    pa.escribir_csv(csv, filas)
    archivos = [(csv, "text/csv")]
    for nombre, funcion in (("consultas", graficar_consultas), ("precision", graficar_precision)):
        fig = funcion(filas)
        ruta = carpeta / f"{nombre}_{sufijo}.png"
        fig.savefig(ruta)
        display(fig)
        plt.close(fig)
        archivos.append((ruta, "image/png"))
    explicar(filas)
    for ruta, tipo in archivos:
        datos = base64.b64encode(ruta.read_bytes()).decode()
        display(HTML(f'<a download="{ruta.name}" href="data:{tipo};base64,{datos}">'
                     f'Descargar {ruta.name}</a>'))


def mostrar_pequeno(reglas, B, metodos):
    entero(B, "B", 0)
    if not metodos:
        raise ValueError("Marca al menos un método.")
    preguntas, tabla = pa.tabla_caso_pequeno(reglas)
    nombres = {c: f"{c[0]}{c[2]}" for c in tabla}
    corredores = {"Exhaustiva": lambda: pa.exhaustiva(pa.K_PEQUENO, preguntas, B)[0],
                  "Con poda": lambda: pa.backtracking_poda(pa.K_PEQUENO, preguntas, B),
                  "Local": lambda: pa.busqueda_local(pa.K_PEQUENO, preguntas, B)}
    print("Los exactos recorren las hojas en orden lexicográfico y conservan la primera "
          "en empate. Local parte de 00 y solo acepta mejoras estrictas.")
    ganadoras = {}
    for metodo in metodos:
        r = corredores[metodo]()
        print(f"{metodo}: {nombres.get(r.config, 'sin ganador')} ({r.estado})")
        ganadoras.setdefault(r.config, []).append(metodo)
    filas = []
    for c, puntos in tabla.items():
        valores = (nombres[c], *puntos, sum(puntos), porcentaje(sum(puntos) / 3),
                   ", ".join(ganadoras.get(c, [])) or "—")
        filas.append("<tr>" + "".join(f"<td>{v}</td>" for v in valores) + "</tr>")
    titulos = ("Rol y Formato", "P1", "P2", "P3", "Aciertos", "Precisión", "Elegida por")
    display(HTML("<table><tr>" + "".join(f"<th>{t}</th>" for t in titulos) + "</tr>"
                 + "".join(filas) + "</table>"))
    fig, ax = plt.subplots()
    barras = ax.bar(list(nombres.values()), [sum(v) for v in tabla.values()],
           color=["#17629b" if c in ganadoras else "#aaaaaa" for c in tabla])
    ax.bar_label(barras, padding=3)
    titulo = " · ".join(f"{' y '.join(ms)}: {nombres.get(c, 'sin ganador')}"
                        for c, ms in ganadoras.items())
    ax.set(xlabel="Rol y Formato", ylabel="Aciertos", yticks=range(4),
           title=titulo, ylim=(0, max(3, max(sum(v) for v in tabla.values())) + 0.4))
    fig.tight_layout()
    display(fig)
    plt.close(fig)
