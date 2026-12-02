#!/usr/bin/env bash
# Reproduce las pruebas, las campañas, las tablas, el informe PDF y el cuaderno.
# Uso: bash scripts/reproducir.sh [--sin-experimentos]
#   --sin-experimentos  reutiliza los CSV de resultados/ incluidos en el repositorio.
# El intérprete se detecta solo (python3, python o py, en ese orden); para forzar uno,
# por ejemplo en Windows con Git Bash: PYTHON=py bash scripts/reproducir.sh
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ $# -gt 1 || ($# -eq 1 && "$1" != "--sin-experimentos") ]]; then
    echo "Uso: bash scripts/reproducir.sh [--sin-experimentos]" >&2
    exit 2
fi

# Un candidato sirve si ejecuta código y es Python 3.10 o superior. Así se descarta el
# acceso directo de Microsoft Store que Windows instala como python o python3.
funciona() {
    command -v "$1" >/dev/null 2>&1 &&
        "$1" -c "import sys; sys.exit(sys.version_info < (3, 10))" >/dev/null 2>&1
}

if [[ -n "${PYTHON:-}" ]]; then
    python_cmd="$PYTHON"
    if ! funciona "$python_cmd"; then
        echo "PYTHON=$python_cmd no ejecuta Python 3.10 o superior." >&2
        exit 1
    fi
else
    python_cmd=""
    for candidato in python3 python py; do
        if funciona "$candidato"; then
            python_cmd="$candidato"
            break
        fi
    done
    if [[ -z "$python_cmd" ]]; then
        echo "No se encontró Python 3.10 o superior (se probaron python3, python y py)." >&2
        echo "En Windows, instálelo desde python.org o con 'winget install Python.Python.3.13'" >&2
        echo "y desactive los alias de Microsoft Store en Configuración > Aplicaciones >" >&2
        echo "Configuración avanzada de aplicaciones > Alias de ejecución de aplicaciones." >&2
        exit 1
    fi
fi
echo "Usando $python_cmd ($("$python_cmd" -c 'import sys; print(sys.version.split()[0])'))"

"$python_cmd" -B pruebas/validar.py
"$python_cmd" -B pruebas/probar_heuristicas_oraculo.py

if [[ $# -eq 0 ]]; then
    "$python_cmd" -B src/proyecto_ada.py resultados
    "$python_cmd" -B src/proyecto_ada.py resultados/anterior anterior
fi

"$python_cmd" -B src/tablas_informe.py resultados informe/fuente/tablas
if command -v latexmk >/dev/null 2>&1; then
    "$python_cmd" -B src/armar_informe.py
else
    echo "Aviso: no se encontró latexmk; se prepara la fuente del informe sin compilar el PDF."
    "$python_cmd" -B src/armar_informe.py --sin-compilar
fi
"$python_cmd" -B scripts/generar_cuaderno.py --verificar
"$python_cmd" -B pruebas/probar_cuaderno.py
