#!/usr/bin/env bash
# Suite E2E exhaustive de nexussaudit.fr.
#
# REGLE ABSOLUE DE NATHAN (25 decembre 2026) :
# A chaque mise a jour du site, on rejoue les tests E2E. Si un test echoue,
# interdiction de modifier le test automatiquement : diagnostiquer d'abord si le
# probleme vient du code ou du test ; corriger le code si c'est un bug applicatif ;
# si c'est le test, expliquer le probleme a Nathan et attendre sa validation avant
# de modifier le test.
#
# Usage : scripts/run_e2e.sh [options pytest]
# Variables : E2E_PYTHON (interpreteur), E2E_PORT (port du serveur local, >= 8850),
#             E2E_CHROME (chemin d'un Chrome/Chromium si Playwright n'a pas le sien),
#             E2E_WORKERS (nombre de workers pytest-xdist en parallele, 3 par defaut ;
#             0 ou 1 = execution sequentielle). Chaque worker lance son propre serveur
#             local sur un port ephemere libre.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [ -n "${E2E_PYTHON:-}" ]; then
  PY="$E2E_PYTHON"
elif [ -x "$ROOT/.venv-e2e/bin/python" ]; then
  PY="$ROOT/.venv-e2e/bin/python"
elif [ -x "/workspace/nexuss-audit/.venv/bin/python" ]; then
  PY="/workspace/nexuss-audit/.venv/bin/python"
else
  PY="python3"
fi

if ! "$PY" -c "import playwright, pytest" >/dev/null 2>&1; then
  echo "Playwright ou pytest absent pour $PY. Installation :" >&2
  echo "  python3 -m venv .venv-e2e && .venv-e2e/bin/pip install -r tests/e2e/requirements.txt && .venv-e2e/bin/python -m playwright install chromium" >&2
  exit 2
fi

WORKERS="${E2E_WORKERS:-3}"
if ! [[ "$WORKERS" =~ ^[0-9]+$ ]]; then
  echo "E2E_WORKERS doit etre un entier (recu : $WORKERS)" >&2
  exit 2
fi

if [ "$WORKERS" -le 1 ]; then
  exec "$PY" -m pytest tests/e2e -p no:cacheprovider -q "$@"
fi

if ! "$PY" -c "import xdist" >/dev/null 2>&1; then
  echo "pytest-xdist absent pour $PY : execution sequentielle. Pour paralleliser :" >&2
  echo "  uv pip install --python $PY pytest-xdist   (ou pip install pytest-xdist)" >&2
  exec "$PY" -m pytest tests/e2e -p no:cacheprovider -q "$@"
fi

# Plusieurs workers : chaque worker a son propre serveur local (port ephemere) et son navigateur.
exec "$PY" -m pytest tests/e2e -p no:cacheprovider -q -n "$WORKERS" --dist load "$@"
