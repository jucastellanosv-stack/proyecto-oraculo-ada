#!/usr/bin/env bash
# Reproduce las pruebas, las campañas, las tablas, el informe PDF y el cuaderno.
# Uso: bash scripts/reproducir.sh [--sin-experimentos]
#   --sin-experimentos  reutiliza los CSV de resultados/ incluidos en el repositorio.
set -euo pipefail
cd "$(dirname "$0")/.."

python_cmd="${PYTHON:-python3}"
if [[ $# -gt 1 || ($# -eq 1 && "$1" != "--sin-experimentos") ]]; then
    echo "Uso: bash scripts/reproducir.sh [--sin-experimentos]" >&2
    exit 2
fi

"$python_cmd" -B pruebas/validar.py
"$python_cmd" -B pruebas/probar_heuristicas_oraculo.py

if [[ $# -eq 0 ]]; then
    "$python_cmd" -B src/proyecto_ada.py resultados
    "$python_cmd" -B src/proyecto_ada.py resultados/anterior anterior
fi

"$python_cmd" -B src/tablas_informe.py resultados informe/fuente/tablas
"$python_cmd" -B src/armar_informe.py
"$python_cmd" -B scripts/generar_cuaderno.py --verificar
"$python_cmd" -B pruebas/probar_cuaderno.py
