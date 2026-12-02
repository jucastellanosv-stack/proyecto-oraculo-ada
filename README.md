# Búsqueda de configuraciones de prompts bajo presupuesto limitado

**Análisis y Diseño de Algoritmos · Universidad Nacional de Colombia · 2026-2**

Juan Fernando Castellanos Villa y Juan David Carvajal

[Informe (PDF)](informe/informe-algoritmos.pdf) · [Fuente LaTeX](informe/informe.tex) · [Cuaderno de Colab](notebooks/Proyecto_ADA_Colab.ipynb) · [Abrir en Colab](https://colab.research.google.com/github/jucastellanosv-stack/proyecto-oraculo-ada/blob/main/notebooks/Proyecto_ADA_Colab.ipynb) · [Resultados](resultados/)

## Problema y métodos

Una configuración elige una opción en cada categoría del prompt (Rol, Estrategia, Formato, Estilo y Cierre). Cada pareja nueva (configuración, instancia) cuesta una consulta, el presupuesto es `B` y una respuesta acierta solo si cumple todas las reglas de su instancia. El escenario principal sigue al oráculo del curso: `C = 8^5 = 32 768` configuraciones, `n = 100` instancias de búsqueda y 87 de validación, generadas de forma sintética en CPU.

El informe compara la búsqueda exhaustiva (`Q = C·n`), el backtracking con poda por la cota `U(p)` (`Q = H·n ≤ C·n`), el descarte por rondas o *Successive Halving* (`Q = Σ a_r (t_r − t_{r−1})`), la búsqueda local por coordenadas y el reparto uniforme frente al adaptativo. Incluye las demostraciones, una cota aditiva de calidad para el reparto uniforme, la reducción desde Cobertura Máxima y la validación experimental con cinco tamaños de `n`.

## Demostración en Colab en tres pasos

1. Abre el cuaderno con el enlace **Abrir en Colab**. Como el repositorio es privado, autoriza a Colab en la pestaña GitHub con **Incluir repositorios privados**. Otra opción es descargar el `.ipynb` y subirlo en **Archivo → Subir cuaderno**. Deja el entorno en CPU.
2. Ejecuta una vez la celda **Paso 1. Preparar el entorno**.
3. En **Paso 2. Demostración en vivo**, cambia `B`, `n`, la semilla, las opciones por categoría o los métodos, y ejecuta esa misma celda. Por ejemplo, con `n = 100` pasa de `B = 576` a `B = 1152`: Local sube de 500 a 1100 consultas y Rondas muestra de 448 a 1132. En la celda **Caso pequeño**, cambia `P2` de `Rol=0` a `Rol=1` y la ganadora pasa de 00 a 11.

La tabla y las gráficas se descargan en CSV y PNG desde los enlaces de la salida. La campaña completa se ejecuta aparte con la casilla `ejecutar_campanas`.

## Reproducción y pruebas

Desde un clon limpio, con Python 3.13 y TeX Live (`latexmk`, `texlive-latex-extra`, `texlive-lang-spanish`, `texlive-science`):

```bash
python3 -m pip install -r requirements.txt
```

```bash
bash scripts/reproducir.sh --sin-experimentos
```

El guion ejecuta las pruebas, regenera las tablas desde los CSV incluidos, compila `informe/informe-algoritmos.pdf` y ejecuta el cuaderno en un kernel nuevo. Sin `--sin-experimentos`, repite además ambas campañas, que toman unos 2,5 minutos de CPU. Detecta solo el intérprete (`python3`, `python` o `py`). Si no encuentra `latexmk`, prepara la fuente del informe sin compilar el PDF, que ya viene compilado en el repositorio. Los pasos individuales están en la sección 12 del informe.

### En Windows

En Windows, `python3` suele abrir el acceso directo de Microsoft Store («No se encontró Python…»). Instala Python 3.13 desde [python.org](https://www.python.org/downloads/) o con `winget install Python.Python.3.13` y, en **Configuración → Aplicaciones → Configuración avanzada de aplicaciones → Alias de ejecución de aplicaciones**, desactiva los alias `python.exe` y `python3.exe`. Después usa el lanzador `py` en PowerShell, desde la carpeta del repositorio:

```powershell
py -m pip install -r requirements.txt
```

```powershell
py -B pruebas/validar.py
```

```powershell
py -B pruebas/probar_heuristicas_oraculo.py
```

```powershell
py -B scripts/generar_cuaderno.py --verificar
```

```powershell
py -B pruebas/probar_cuaderno.py
```

Con Git Bash también funciona `bash scripts/reproducir.sh --sin-experimentos`; para elegir el intérprete a mano, `PYTHON=py bash scripts/reproducir.sh --sin-experimentos`. Compilar el PDF en Windows requiere MiKTeX o TeX Live con `latexmk`, que a su vez necesita Perl.

| Prueba | Resultado verificado |
| --- | --- |
| `python3 -B pruebas/validar.py` | 84/84 comprobaciones |
| `python3 -B pruebas/probar_heuristicas_oraculo.py` | Local y Rondas coinciden con un oráculo simulado de la misma interfaz en cinco semillas |
| `python3 -B scripts/generar_cuaderno.py --verificar` | Fuentes integradas idénticas y 84/84 desde la copia del cuaderno |
| `python3 -B pruebas/probar_cuaderno.py` | Ejecución real de las celdas con nbclient: consultas 500/448, 1100/1132, 800/954 y 0/0 sin ganador; descargas y caso pequeño |
| `python3 -B pruebas/comparar_campanas.py ANTES resultados` | 445 y 300 filas idénticas fuera de las columnas de tiempo; 56/56 cifras del informe anterior |

La prueba automática del cuaderno se ejecutó en Jupyter/IPython local mediante nbclient. Además, el equipo probó la demostración en Google Colab (anexo A del informe). Los métodos para el oráculo real en GPU ([src/heuristicas_oraculo.py](src/heuristicas_oraculo.py)) solo se probaron con un oráculo simulado.

## Archivos

| Ruta | Contenido |
| --- | --- |
| [informe/](informe/) | `informe.tex` y `secciones/` (fuente editable), `informe_autonomo.tex` (un solo archivo para Overleaf), tablas y cifras generadas en `fuente/`, figuras y PDF compilado. |
| [src/](src/) | Simulador y algoritmos (`proyecto_ada.py`), demostración de Colab, adaptador para el oráculo del curso, generación de tablas y compilación del informe (`armar_informe.py`). |
| [pruebas/](pruebas/) | Comprobaciones del simulador, de las heurísticas del oráculo, del cuaderno y comparación de campañas. |
| [resultados/](resultados/) | CSV de corridas y promedios, entorno y relojes, seis figuras y cotejo con el informe anterior. |
| [notebooks/](notebooks/) | Cuaderno autónomo de Colab, generado por `scripts/generar_cuaderno.py`. |
| [scripts/](scripts/) | Reproducción completa y generación del cuaderno. |

Las cifras ambiguas del enunciado se confirmaron en el repositorio del curso, en la copia [JuManoel/ADA-2026-2-GP01 @ 4d8358d](https://github.com/JuManoel/ADA-2026-2-GP01/tree/4d8358dd7df9f73710d80e0367ed7d95b54208c5). El informe identifica cada archivo y cada valor usado.
