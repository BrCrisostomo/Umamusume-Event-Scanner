#!/usr/bin/env bash
set -euo pipefail

# Installer for Umapyoi Event Scanner (Linux)
# - Creates venv
# - Installs system deps (tesseract)
# - Installs Python deps
# - Creates desktop shortcut script

APP_DIR=${APP_DIR:-$HOME/.local/share/umapyoi-event-scanner}
BIN_DIR=${BIN_DIR:-$HOME/.local/bin}

mkdir -p "$APP_DIR" "$BIN_DIR"

# Copy project files
SRC_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." &> /dev/null && pwd)
rsync -a --delete "$SRC_DIR/" "$APP_DIR/" --exclude .git --exclude dist --exclude build --exclude .venv || true

# System deps (best-effort)
if command -v apt-get &> /dev/null; then
  sudo apt-get update -y
  sudo apt-get install -y tesseract-ocr libgl1
elif command -v dnf &> /dev/null; then
  sudo dnf install -y tesseract tesseract-langpack-jpn mesa-libGL
elif command -v pacman &> /dev/null; then
  sudo pacman -Syu --noconfirm tesseract tesseract-data mesa
fi

# Python env
cd "$APP_DIR"
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip wheel setuptools
pip install -r requirements.txt

# Launcher script
cat > "$BIN_DIR/umapyoi-event-scanner" <<'EOF'
#!/usr/bin/env bash
APP_DIR="$HOME/.local/share/umapyoi-event-scanner"
source "$APP_DIR/.venv/bin/activate"
python -m app
EOF
chmod +x "$BIN_DIR/umapyoi-event-scanner"

echo "Installed. Add $BIN_DIR to PATH if not present, then run: umapyoi-event-scanner"
