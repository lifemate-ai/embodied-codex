# shellcheck shell=bash
# Source this file, then call run_python instead of python3. On Windows `python3` is
# often the Microsoft Store alias, which exits without running anything, so each
# candidate has to prove that it works.

export PYTHONUTF8=1

run_python() {
  if [ -z "${CODEX_HOOK_PYTHON:-}" ]; then
    local candidate
    for candidate in python3 python; do
      if "$candidate" -c "import sys; sys.exit(sys.version_info < (3, 9))" >/dev/null 2>&1; then
        CODEX_HOOK_PYTHON="$candidate"
        break
      fi
    done
  fi
  if [ -n "${CODEX_HOOK_PYTHON:-}" ]; then
    "$CODEX_HOOK_PYTHON" "$@"
  else
    uv run --no-project --quiet python "$@"
  fi
}
