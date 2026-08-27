# Pico Linux Kit

Local MCP and CLI toolkit for Linux development with Pico headsets.

The first target is Pico 4 Ultra development via ADB: device discovery, APK install/launch, logcat presets, screenshots, and compact diagnostic reports for Codex/opencode agents.

## CLI quick start

```sh
uv run pico-kit devices
uv run pico-kit info
uv run pico-kit clear-logs
uv run pico-kit launch org.androeed.picocadviewer
uv run pico-kit logs --filter godot_openxr --package org.androeed.picocadviewer
uv run pico-kit report --package org.androeed.picocadviewer
```

When verifying a fresh launch, clear logs before launching and collect the report after launch. Do not clear logcat in parallel with launch or report collection.

## MCP server

```sh
uv run pico-linux-kit-mcp
```

opencode local MCP example:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "pico-linux-kit": {
      "type": "local",
      "command": [
        "uv",
        "--directory",
        "/home/kaliuser/projects/androeed/pico-linux-kit",
        "run",
        "pico-linux-kit-mcp"
      ],
      "enabled": true,
      "environment": {
        "PICO_KIT_CONFIG": "/home/kaliuser/projects/androeed/pico-linux-kit/pico-kit.toml"
      },
      "timeout": 30000
    }
  }
}
```

Restart opencode after changing MCP config.

## License

Pico Linux Kit is licensed under GPL-3.0-or-later. See `LICENSE`.
