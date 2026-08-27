# opencode MCP setup

Add the local MCP server to `opencode.json`:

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

Restart opencode after editing config; MCP config is loaded only on startup.
