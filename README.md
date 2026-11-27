# Búsqueda de configuraciones de prompts bajo presupuesto limitado

**Análisis y Diseño de Algoritmos · Universidad Nacional de Colombia · 2026-2**

Juan Fernando Castellanos Villa y Juan David Carvajal

[Informe técnico (PDF)](informe/informe-algoritmos.pdf) · [Cuaderno de simulación](notebooks/Proyecto_ADA_Colab.ipynb) · [Resultados experimentales](resultados/)

## Problema y métodos

El proyecto estudia cómo escoger una configuración de prompt con un presupuesto de consultas. Hay cinco ranuras de ocho opciones, para un total de **32 768 configuraciones**. Se usan 100 instancias de búsqueda, 87 de validación y el límite de **10 000 consultas** del cuaderno del curso como punto de comparación. Cada pareja nueva de configuración e instancia consume una consulta. Una respuesta cuenta como acierto cuando satisface todas las restricciones de su instancia.

Se comparan la búsqueda exhaustiva, el backtracking con poda, el descarte por rondas (*Successive Halving*) sobre todo el espacio o sobre una muestra, la búsqueda local por coordenadas, el reparto uniforme y la búsqueda aleatoria. Las métricas incluyen consultas nuevas, precisión sobre las instancias de búsqueda y de validación, revisiones de reglas y tiempo de pared. El informe desarrolla los contratos, las cotas y las condiciones de aplicabilidad de los métodos.

## Resultados experimentales

La campaña incluida usa un **oráculo sintético en CPU** con cinco semillas. La precisión de validación corresponde a instancias sintéticas reservadas. El archivo [entorno.json](resultados/entorno.json) registra las condiciones de la campaña y [anterior/](resultados/anterior/) contiene el cotejo histórico. Los tiempos de una nueva corrida dependen del equipo.

![Precisión sobre las instancias de búsqueda por método y presupuesto de consultas](resultados/fig6_presupuesto.png)

*Figura 6 del informe. Precisión media con el mismo presupuesto para los métodos comparados.*

| Variable | Figuras |
| --- | --- |
| Número de instancias de búsqueda | [Tiempo](resultados/fig1_tiempo_vs_n.png), [consultas](resultados/fig2_consultas_vs_n.png), [precisión](resultados/fig3_precision_vs_n.png) y [revisiones de reglas](resultados/fig4_revisiones_vs_n.png) |
| Tamaño del espacio de configuraciones | [Tiempo](resultados/fig5_tiempo_vs_C.png) |
| Presupuesto de consultas | [Precisión por método](resultados/fig6_presupuesto.png) |

## Reproducción local

Ejecuta los comandos desde la raíz del repositorio. Las pruebas usan la biblioteca estándar de Python. Matplotlib se usa para generar las figuras. Los comandos se verificaron con Python 3.13.

```text
python -B pruebas/validar.py
python -B pruebas/probar_heuristicas_oraculo.py
python -B scripts/generar_cuaderno.py --verificar
```

La primera prueba ejecuta 74 comprobaciones. La segunda compara las dos heurísticas del cuaderno con el simulador en cinco semillas. El tercer comando regenera el cuaderno y comprueba que su código coincide byte a byte con los archivos del repositorio.

Para repetir ambas campañas y regenerar sus CSV, figuras y tablas, ejecuta lo siguiente. Las nuevas mediciones se escriben sobre los resultados de la copia de trabajo.

```text
python -m pip install -r requirements.txt
python -B src/proyecto_ada.py resultados
python -B src/proyecto_ada.py resultados/anterior anterior
python -B src/tablas_informe.py resultados informe/fuente/tablas
```

En Bash también puedes ejecutar `bash scripts/reproducir.sh`. El argumento `--sin-experimentos` reutiliza los CSV de la entrega. Si tu instalación ofrece `python` como comando, usa `PYTHON=python bash scripts/reproducir.sh`.

## Cuadernos en Google Colab

- **Simulación en CPU.** Descarga [Proyecto_ADA_Colab.ipynb](notebooks/Proyecto_ADA_Colab.ipynb), súbelo a Colab y ejecuta las celdas en orden. El cuaderno reconstruye el código, corre las pruebas y genera las figuras.
- **Oráculo del curso en GPU.** Abre el [cuaderno del curso](https://github.com/JuManoel/ADA-2026-2-GP01/blob/4d8358dd7df9f73710d80e0367ed7d95b54208c5/proyecto_oraculo.ipynb) con una GPU T4. Ejecuta las celdas 1 a 3 y sigue el aviso de reinicio de la primera celda. En la celda 4 pega [heuristicas_oraculo.py](src/heuristicas_oraculo.py) y elige `METODO = "local"` o `METODO = "rondas"`. Después continúa con la validación y la exportación que ofrece el cuaderno del curso. La ejecución con el modelo real y la exportación oficial siguen pendientes de verificación.

## Archivos de la entrega

| Ruta | Contenido |
| --- | --- |
| [informe/](informe/) | PDF técnico suministrado y fragmentos LaTeX de las tablas. La reproducción de esta entrega abarca los experimentos y las tablas. |
| [src/](src/) | Simulador, algoritmos, adaptador para el oráculo del curso y generación de tablas. |
| [pruebas/](pruebas/) | Comprobaciones del simulador y de las heurísticas con una implementación simulada de la interfaz del oráculo. |
| [resultados/](resultados/) | Corridas, promedios, metadatos, seis figuras y cotejo histórico. |
| [notebooks/](notebooks/) | Cuaderno reproducible de simulación. |
| [scripts/](scripts/) | Automatización de las pruebas, experimentos y generación del cuaderno. |

La estructura del oráculo y del cuaderno proviene del material del curso. [Proyecto Oráculo, revisión consultada](https://github.com/JuManoel/ADA-2026-2-GP01/tree/4d8358dd7df9f73710d80e0367ed7d95b54208c5).
