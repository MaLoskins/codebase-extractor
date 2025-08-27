#!/usr/bin/env bash
# add-command-wsl.sh
# Install or remove a `codebase-extractor` command on WSL/Linux.
# Usage:
#   ./add-command-wsl.sh            # install (copy mode)
#   ./add-command-wsl.sh --symlink  # install (symlink to repo file)
#   ./add-command-wsl.sh --uninstall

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
      printf '\n# Add per-user bin to PATH for %s\n%s\n' "$APP_NAME" "$line" >> "$rc"
    fi
  fi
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
  # Copy the Python script and make it directly executable (shebang uses /usr/bin/env python3)
  install -m 0755 "$PY_SRC" "$TARGET"
  echo "Installed (copy): $TARGET"
}

install_symlink() {
  mkdir -p "$BIN_DIR"
  chmod +x "$PY_SRC"
  ln -sfn "$(realpath "$PY_SRC")" "$TARGET"
  echo "Installed (symlink -> $(realpath "$PY_SRC")): $TARGET"
}

post_install() {
  # Add ~/.local/bin to PATH for common shells
  ensure_path_export "${HOME}/.bashrc"
  ensure_path_export "${HOME}/.zshrc"

  # Source if interactive; otherwise advise to open a new shell
  if [ -n "${PS1-}" ]; then
    if [ -f "${HOME}/.bashrc" ]; then . "${HOME}/.bashrc" || true; fi
    if [ -f "${HOME}/.zshrc" ]; then . "${HOME}/.zshrc" || true; fi
  fi

  echo
  echo "Verify:"
  echo "  which -a ${APP_NAME} || true"
  echo "  ${APP_NAME} --help"
}

main() {
  # in-repo checks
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
  echo "  • Copy mode is self-contained; future repo changes won't affect the command."
  echo "  • Symlink mode always uses this repo file; if you move/rename it, re-run with --symlink."
  echo "  • Shebang uses '/usr/bin/env python3'. Ensure 'python3' exists (e.g., 'sudo apt install python3')."
}

main "$@"
