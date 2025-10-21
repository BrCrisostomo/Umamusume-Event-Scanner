#!/usr/bin/env bash
set -euo pipefail

# Build a standalone executable via PyInstaller

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" &> /dev/null && pwd)
ROOT_DIR=$(cd -- "$SCRIPT_DIR/.." &> /dev/null && pwd)

cd "$ROOT_DIR"

# Try to use venv if available; otherwise fallback to user install
USE_VENV=1
python3 - <<'EOF'
import sys
try:
    import ensurepip  # noqa: F401
except Exception:
    sys.exit(1)
sys.exit(0)
EOF
if [[ $? -ne 0 ]]; then
  USE_VENV=0
fi

if [[ $USE_VENV -eq 1 ]]; then
  if [[ ! -d .venv ]]; then
    python3 -m venv .venv || USE_VENV=0
  fi
fi

if [[ $USE_VENV -eq 1 ]]; then
  source .venv/bin/activate
  pip install --upgrade pip wheel setuptools
  pip install -r requirements.txt pyinstaller==6.10.0
  PYI="pyinstaller"
else
  python3 -m pip install --user --upgrade pip wheel setuptools
  python3 -m pip install --user -r requirements.txt
  python3 -m pip install --user pyinstaller==6.10.0
  PYI="$(python3 - <<'EOF'
import os, site
print(os.path.join(site.getuserbase(), 'bin', 'pyinstaller'))
EOF
)"
fi

# PyInstaller spec: package entry app/__main__.py as 'umapyoi-event-scanner'
"$PYI" \
  --name umapyoi-event-scanner \
  --noconfirm \
  --clean \
  --onefile \
  --add-data "assets:assets" \
  -p app \
  app/__main__.py

printf "\nBuilt dist/umapyoi-event-scanner\n"
