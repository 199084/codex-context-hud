#!/usr/bin/env bash
set -euo pipefail

CODEX_HOME_DIR="${CODEX_HOME:-$HOME/.codex}"
CONFIG_PATH="$CODEX_HOME_DIR/config.toml"
STATE_PATH="$CODEX_HOME_DIR/codex-context-hud-install.json"

if [[ ! -f "$CONFIG_PATH" ]]; then
  echo "Codex config not found: $CONFIG_PATH" >&2
  exit 1
fi

python3 - "$CONFIG_PATH" "$STATE_PATH" <<'PY'
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

config_path = Path(sys.argv[1]).expanduser()
state_path = Path(sys.argv[2]).expanduser()
if not state_path.exists():
    raise SystemExit("No Codex Context HUD install record was found; restore the desired config manually.")
state = json.loads(state_path.read_text(encoding="utf-8"))
backup = Path(state.get("backup", "")).expanduser()
if not backup.is_file():
    raise SystemExit(f"Install backup is missing: {backup}")

shutil.copy2(backup, config_path)
state_path.unlink(missing_ok=True)
print(f"Restored Codex config from {backup}")
print("Restart Codex CLI to unload the provider.")
PY
