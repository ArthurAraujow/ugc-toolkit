#!/usr/bin/env bash
# Runner do UGC Toolkit.
#   ugc.sh blender <script.py> [args...]  -> roda o script dentro do Blender (sem interface)
#   ugc.sh py <script.py> [args...]       -> roda com o Python que vem junto do Blender (urllib, sem pip)
# O caminho do Blender vem de $BLENDER ou é procurado nos lugares comuns.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export UGC_SCRIPTS="$HERE"
export UGC_MODEL_LIB="$(cd "$HERE/../../ugc-modelar-claude/lib" 2>/dev/null && pwd || echo "")"

find_blender() {
  if [[ -n "${BLENDER:-}" && -x "$BLENDER" ]]; then echo "$BLENDER"; return; fi
  for c in \
    "/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe" \
    "/c/Program Files/Blender Foundation/"*/blender.exe \
    "/Applications/Blender.app/Contents/MacOS/Blender" \
    "$(command -v blender 2>/dev/null || true)"; do
    [[ -n "$c" && -x "$c" ]] && { echo "$c"; return; }
  done
  echo "ERRO: Blender não encontrado. Defina BLENDER=/caminho/blender.exe" >&2; exit 2
}

mode="${1:-}"; shift || true
script="${1:-}"; shift || true
[[ -z "$mode" || -z "$script" ]] && { sed -n '2,5p' "$0"; exit 1; }
[[ -f "$script" ]] || script="$HERE/$script"
BL="$(find_blender)"

case "$mode" in
  blender)
    "$BL" -b --factory-startup -P "$script" -- "$@" 2>&1 \
      | grep -v -E "^(Blender [0-9]|Read prefs|Read blend|Blender quit|$)|DeprecationWarning|use_nodes" || true
    ;;
  py)
    PY="$(dirname "$BL")/$(ls "$(dirname "$BL")" | grep -E '^[0-9]+\.[0-9]+$' | sort -V | tail -1)/python/bin/python.exe"
    [[ -x "$PY" ]] || PY="$(dirname "$BL")/$(ls "$(dirname "$BL")" | grep -E '^[0-9]+\.[0-9]+$' | sort -V | tail -1)/python/bin/python3"
    "$PY" -I "$script" "$@"
    ;;
  *) echo "modo desconhecido: $mode (use blender ou py)"; exit 1 ;;
esac
