#!/usr/bin/env bash
# add-command-wsl.sh
# Install or remove a `codebase-extractor` command on WSL/Linux.
# Usage:
#   ./add-command-wsl.sh            # install (copy mode)
#   ./add-command-wsl.sh --symlink  # launcher points to repo file
#   ./add-command-wsl.sh --uninstall

set -euo pipefail

APP_NAME="codebase-extractor"
PY_SRC="codebase-extractor.py"
BIN_DIR="${HOME}/.local/bin"
TARGET="${BIN_DIR}/${APP_NAME}"
SHARE_DIR="${HOME}/.local/share/${APP_NAME}"

ensure_path_export() {
  local rc="$1"
  local line='export PATH="$HOME/.local/bin:$PATH"'
  if [ -f "$rc" ] && ! grep -qF "$line" "$rc"; then
    printf '\n# Add per-user bin to PATH for %s\n%s\n' "$APP_NAME" "$line" >> "$rc"
  fi
}

normalize_lf() {
  # Strip CR from a file if present (no external deps)
  [ -f "$1" ] && sed -i 's/\r$//' "$1" || true
}

make_launcher_pointing_to() {
  local pyfile="$1"  # absolute path to the .py
  mkdir -p "$BIN_DIR"
  cat > "$TARGET" <<'LAUNCH'
#!/usr/bin/env bash
set -euo pipefail

choose_python() {
  if command -v python3 >/dev/null 2>&1; then echo "python3"; return; fi
  if command -v python  >/dev/null 2>&1; then echo "python";  return; fi
  echo "ERROR: No Python interpreter found (tried python3, python)." >&2
  echo "Install Python 3 (e.g., sudo apt install python3) and retry." >&2
  exit 1
}

PYTHON_BIN="$(choose_python)"
PYFILE="__PYFILE__"
exec "${PYTHON_BIN}" "${PYFILE}" "$@"
LAUNCH

  # Inject absolute path, ensure launcher is LF and executable
  sed -i "s|__PYFILE__|${pyfile//|/\\|}|g" "$TARGET"
  normalize_lf "$TARGET"
  chmod +x "$TARGET"
}

uninstall() {
  rm -f "$TARGET"
  rm -rf "$SHARE_DIR"
  echo "Removed ${TARGET} and ${SHARE_DIR}"
}

install_copy() {
  mkdir -p "$SHARE_DIR"
  cp "$PY_SRC" "${SHARE_DIR}/${APP_NAME}.py"
  normalize_lf "${SHARE_DIR}/${APP_NAME}.py"
  make_launcher_pointing_to "${SHARE_DIR}/${APP_NAME}.py"
  echo "Installed (copy): $TARGET -> ${SHARE_DIR}/${APP_NAME}.py"
}

install_symlink() {
  local abs="$(realpath "$PY_SRC")"
  make_launcher_pointing_to "$abs"
  echo "Installed (launcher -> repo file): $TARGET -> $abs"
}

post_install() {
  ensure_path_export "${HOME}/.bashrc"
  ensure_path_export "${HOME}/.zshrc"
  [ -n "${PS1-}" ] && { [ -f "${HOME}/.bashrc" ] && . "${HOME}/.bashrc"; [ -f "${HOME}/.zshrc" ] && . "${HOME}/.zshrc"; } || true
  echo
  echo "Verify:"
  echo "  which -a ${APP_NAME} || true"
  echo "  ${APP_NAME} --help"
}

main() {
  if [ ! -f "$PY_SRC" ]; then
    echo "Error: '${PY_SRC}' not found in current directory." >&2
    exit 1
  fi

  case "${1-}" in
    --uninstall) uninstall; exit 0 ;;
    --symlink)   install_symlink ;;
    "" )         install_copy ;;
    * )          echo "Usage: $0 [--symlink|--uninstall]"; exit 2 ;;
  esac

  post_install
  echo
  echo "Notes:"
  echo "  • Launcher chooses interpreter: python3 → python."
  echo "  • Copy mode keeps a stable copy in ~/.local/share/${APP_NAME}."
  echo "  • Symlink mode points to your repo file; move/rename ⇒ re-run."
}

main "$@"
