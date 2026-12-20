# Codex Context HUD

A stdio MCP statusline provider for Codex CLI. It renders a live footer with the active model, context tokens used versus the model window, remaining percentage, and cumulative input/output tokens.

Example:

    gpt-6.1-sol (max)  working  ctx 12.3k/200k 6%  left 94%  in 18.1k  out 4.2k

The values come directly from Codex's statusline snapshot. No API calls, log polling, or extra Python packages are required.

## Install

Run the installer from this directory:

    ./install.sh

It creates a timestamped backup of `~/.codex/config.toml`, registers the provider, and selects it as the active statusline provider. Restart Codex CLI afterward. If the provider picker is still showing the default footer, open `/statusline` and choose **Context HUD**.

To restore the config saved by the installer:

    ./uninstall.sh

## Manual registration

Add this to ~/.codex/config.toml:

Use absolute paths to the cloned directory in `~/.codex/config.toml`:

```toml
[mcp_servers.codex-context-hud]
command = "python3"
args = ["-u", "/absolute/path/to/codex-context-hud/context_hud.py"]
cwd = "/absolute/path/to/codex-context-hud"
env_vars = ["PYTHONUTF8"]

[tui]
status_line_provider = { server = "codex-context-hud", tool = "statusline" }
```

Keep `features.tui_extensions_statusline = true`. This directory also contains `.codex-plugin/plugin.json` and `.mcp.json` for local plugin packaging.

## Protocol self-test

    python3 -m py_compile context_hud.py
    printf '%s\n' \
      '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' \
      '{"jsonrpc":"2.0","id":2,"method":"resources/read","params":{"uri":"ui://codex-context-hud/footer","_meta":{"com.openai/codex-statusline-state":{"thread":{"model":{"display_name":"gpt-6.1-sol","reasoning_level":"max"},"agent":{"state":"working"},"usage":{"context":{"used_tokens":12345,"context_window_size":200000,"used_percentage":6.17},"total":{"total_input_tokens":18100,"output_tokens":4200}}}}}}}' \
      | python3 -u context_hud.py

## License

MITNC-1.0. See [LICENSE](LICENSE).\n\nMITNC-1.0 is a custom source-available license, not an OSI-approved Open Source license. It applies only to material the repository's copyright holders are entitled to license; third-party and upstream material remains subject to its own terms.

