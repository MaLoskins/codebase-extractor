#!/usr/bin/env bash
# add-command-win-git-bash.sh
# Install or remove a `codebase-extractor` command for Git Bash (MSYS2).
# Usage:
#   ./add-command-win-git-bash.sh           # install (copy mode; recommended)
#   ./add-command-win-git-bash.sh --symlink # install (symlink launcher -> repo file; requires symlink support)
#   ./add-command-win-git-bash.sh --uninstall

set -euo pipefail

APP_NAME="codebase-extractor"
PY_SRC="codebase-extractor.py"
BIN_DIR="${HOME}/.local/bin"
TARGET="${BIN_DIR}/${APP_NAME}"

ensure_path_export() {
  local rc="$1"
  local line='export PATH="$HOME/.local/bin:$PATH"'
  if [ -f "$rc" ]; then
    if ! grep -qF "$line" "$rc"; then
      printf '\n# Add per-user bin to PATH for %s (Git Bash)\n%s\n' "$APP_NAME" "$line" >> "$rc"
    fi
  fi
}

make_launcher_pointing_to() {
  local pyfile="$1"  # absolute POSIX path to the Python file
  cat > "$TARGET" <<'LAUNCHER'
#!/usr/bin/env bash
set -euo pipefail

choose_python() {
  if command -v python >/dev/null 2>&1; then
    echo "python"; return
  fi
  # Windows Python launcher (available when Python from python.org is installed)
  if command -v py >/dev/null 2>&1; then
    echo "py -3"; return
  fi
  if command -v python >/dev/null 2>&1; then
    echo "python"; return
  fi
  echo "ERROR: No Python interpreter found (tried: python, py -3, python)." >&2
  echo "Please install Python 3 and ensure it's on your PATH." >&2
  exit 1
}

PYTHON_BIN="$(choose_python)"
# __PYFILE__ will be replaced with the absolute, quoted path by the installer
PYFILE="__PYFILE__"

exec ${PYTHON_BIN} "${PYFILE}" "$@"
LAUNCHER

  # inject absolute path to the python file (quoted)
  local escaped
  # shellcheck disable=SC2001
  escaped=$(printf '%s' "$pyfile" | sed 's/[&/\]/\\&/g')
  sed -i "s|__PYFILE__|$escaped|g" "$TARGET"
  chmod +x "$TARGET"
}

uninstall() {
  if [ -e "$TARGET" ]; then
    rm -f "$TARGET"
    echo "Removed: $TARGET"
  else
    echo "Nothing to remove at $TARGET"
  fi
  echo "Done."
}

install_copy() {
  mkdir -p "$BIN_DIR"
  # Use a launcher so we can tolerate different Python setups on Windows
  # We'll copy the .py into a stable location, then point the launcher to it.
  local share_dir="${HOME}/.local/share/${APP_NAME}"
  mkdir -p "$share_dir"
  cp "$PY_SRC" "${share_dir}/${APP_NAME}.py"
  make_launcher_pointing_to "${share_dir}/${APP_NAME}.py"
  echo "Installed (copy): $TARGET -> ${share_dir}/${APP_NAME}.py"
}

install_symlink() {
  mkdir -p "$BIN_DIR"
  # Git Bash symlinks may require admin + core.symlinks=true. Fallback is copy.
  if ln -sfn "$(realpath "$PY_SRC")" "$TARGET" 2>/dev/null; then
    # Symlink directly to the .py and rely on launcher? No: Git Bash can't execute .py as a shell script.
    # Replace with a launcher that calls the repo file via Python:
    rm -f "$TARGET"
    make_launcher_pointing_to "$(realpath "$PY_SRC")"
    echo "Installed (launcher -> repo file): $TARGET -> $(realpath "$PY_SRC")"
  else
    echo "Warning: symlink unsupported; installing in copy mode instead." >&2
    install_copy
  fi
}

post_install() {
  # Ensure PATH is present for Git Bash sessions
  ensure_path_export "${HOME}/.bashrc"
  ensure_path_export "${HOME}/.bash_profile"

  if [ -n "${PS1-}" ]; then
    [ -f "${HOME}/.bashrc" ] && . "${HOME}/.bashrc" || true
    [ -f "${HOME}/.bash_profile" ] && . "${HOME}/.bash_profile" || true
  fi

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
    --uninstall)
      uninstall
      exit 0
      ;;
    --symlink)
      install_symlink
      ;;
    "" )
      install_copy
      ;;
    * )
      echo "Usage: $0 [--symlink|--uninstall]" >&2
      exit 2
      ;;
  esac

  post_install

  echo
  echo "Notes:"
  echo "  • The launcher chooses an interpreter in this order: python → py -3 → python."
  echo "  • If you move this repo, re-run the installer (copy mode stores a safe copy; symlink mode points at the repo)."
}

main "$@"
