#!/usr/bin/env bash
set -euo pipefail

PLUGIN_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
CODEX_HOME_DIR="${CODEX_HOME:-$HOME/.codex}"
CONFIG_PATH="$CODEX_HOME_DIR/config.toml"
PROVIDER="$PLUGIN_DIR/context_hud.py"
SERVER="codex-context-hud"

if [[ ! -f "$PROVIDER" ]]; then
  echo "Codex Context HUD provider not found: $PROVIDER" >&2
  exit 1
fi
if [[ ! -f "$CONFIG_PATH" ]]; then
  echo "Codex config not found: $CONFIG_PATH" >&2
  exit 1
fi

python3 - "$CONFIG_PATH" "$PROVIDER" "$SERVER" <<'PY'
from __future__ import annotations

import datetime as dt
import json
import shutil
import sys
from pathlib import Path

config_path = Path(sys.argv[1]).expanduser()
provider_path = Path(sys.argv[2]).resolve()
server = sys.argv[3]
original = config_path.read_text(encoding="utf-8")

stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M%S")
backup = config_path.with_name(f"{config_path.name}.backup.context-hud-{stamp}")
shutil.copy2(config_path, backup)

lines = original.splitlines()
out: list[str] = []
in_tui = False
provider_written = False
for line in lines:
    stripped = line.strip()
    if stripped.startswith("[") and stripped.endswith("]"):
        in_tui = stripped == "[tui]"
    if in_tui and stripped.startswith("status_line_provider"):
        out.append(f"status_line_provider = {{ server = \"{server}\", tool = \"statusline\" }}")
        provider_written = True
    else:
        out.append(line)

if not any(line.strip() == "[tui]" for line in out):
    if out and out[-1].strip():
        out.append("")
    out.extend(["[tui]", f"status_line_provider = {{ server = \"{server}\", tool = \"statusline\" }}"])
elif not provider_written:
    for index, line in enumerate(out):
        if line.strip() == "[tui]":
            out.insert(index + 1, f"status_line_provider = {{ server = \"{server}\", tool = \"statusline\" }}")
            provider_written = True
            break

server_header = f"[mcp_servers.{server}]"
if not any(line.strip() == server_header for line in out):
    if out and out[-1].strip():
        out.append("")
    out.extend([
        "# Codex Context HUD",
        server_header,
        'command = "python3"',
        f'args = ["-u", "{provider_path.as_posix()}"]',
        f'cwd = "{provider_path.parent.as_posix()}"',
        'env_vars = ["PYTHONUTF8"]',
    ])

updated = "\n".join(out).rstrip() + "\n"
try:
    import tomllib
    tomllib.loads(updated)
except Exception as exc:
    shutil.copy2(backup, config_path)
    backup.unlink(missing_ok=True)
    raise SystemExit(f"Refusing to write invalid TOML: {exc}")

config_path.write_text(updated, encoding="utf-8")
state_path = config_path.parent / "codex-context-hud-install.json"
state_path.write_text(
    json.dumps(
        {
            "config": str(config_path),
            "backup": str(backup),
            "provider": str(provider_path),
            "server": server,
        },
        indent=2,
    )
    + "\n",
    encoding="utf-8",
)
print(f"Installed Codex Context HUD. Backup: {backup}")
print("Restart Codex CLI to load the provider; use /statusline and choose Context HUD if needed.")
PY
