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
#             E2E_CHROME (chemin d'un Chrome/Chromium si Playwright n'a pas le sien).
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

# Un seul worker : rapide, stable, et le serveur local reste unique.
exec "$PY" -m pytest tests/e2e -p no:cacheprovider -q "$@"
