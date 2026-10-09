> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Claude

> Connect Claude Code or Claude Desktop to PoYo MCP

# Connect Claude

Claude Code can connect directly to hosted PoYo MCP. Claude Desktop can use the local stdio bridge.

## Claude Code

Set `POYO_API_KEY`, then run:

```bash theme={null}
claude mcp add --transport http poyo \
  https://api.poyo.ai/mcp \
  --header "Authorization: Bearer $POYO_API_KEY"
```

## Claude Desktop

Node.js 20 or later is required. Add this server to the Claude Desktop developer configuration, then restart Claude:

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
  This local configuration contains a credential. Do not commit or share it.
</Warning>

On native Windows, Claude Code can also use the stdio bridge:

```powershell theme={null}
$env:POYO_API_KEY="YOUR_API_KEY"
claude mcp add poyo --scope user -- cmd /c npx -y @poyoapi/mcp
```

## Verify

Ask Claude: `Use PoYo to check my account and list image-generation models.`

For typed model tools and usage examples, see [PoYo MCP](/integrations/mcp).


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.