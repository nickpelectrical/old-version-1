> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Cursor

> Connect Cursor to PoYo MCP

# Connect Cursor

Add PoYo to Cursor's MCP configuration, then restart the MCP server so Cursor refreshes its tools.

```json theme={null}
{
  "mcpServers": {
    "poyo": {
      "url": "https://api.poyo.ai/mcp",
      "headers": {
        "Authorization": "Bearer ${env:POYO_API_KEY}"
      }
    }
  }
}
```

If your Cursor version does not support authenticated remote servers, use the stdio bridge:

```json theme={null}
{
  "mcpServers": {
    "poyo": {
      "command": "npx",
      "args": ["-y", "@poyoapi/mcp"],
      "env": { "POYO_API_KEY": "YOUR_API_KEY" }
    }
  }
}
```

<Warning>
  Keep the API key in an environment variable when possible. Do not commit a configuration containing it.
</Warning>

## Verify

Ask Cursor: `Use PoYo to find image models, inspect one model's schema, and show its price. Do not run it.`

For typed model tools and usage examples, see [PoYo MCP](/integrations/mcp).


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.