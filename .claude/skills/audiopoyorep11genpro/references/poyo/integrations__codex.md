> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Codex

> Connect Codex to PoYo MCP and add the PoYo Agent Skill

# Connect Codex

Codex CLI and the IDE extension read MCP configuration from `~/.codex/config.toml`.

Set `POYO_API_KEY` before starting Codex, then add:

```toml theme={null}
[mcp_servers.poyo]
url = "https://api.poyo.ai/mcp"
bearer_token_env_var = "POYO_API_KEY"
tool_timeout_sec = 45
```

Start a new Codex session after saving.

<Warning>
  Keep the API key in the environment. Do not put it in the URL or commit it to project configuration.
</Warning>

## Add typed tools

Use a filtered URL when a task benefits from model-specific schemas:

```toml theme={null}
[mcp_servers.poyo_image]
url = "https://api.poyo.ai/mcp?categories=image"
bearer_token_env_var = "POYO_API_KEY"
tool_timeout_sec = 45
```

See [Choose MCP tools](/integrations/mcp-filtering) for filter behavior and limits.

## Add workflow guidance

The `poyo-ai-models` Agent Skill adds model selection, pricing, execution, and task-waiting guidance. It complements MCP rather than replacing it. See [PoYo Agent Skill](/integrations/skill).

## Verify

Ask Codex: `Use PoYo to check my account, find an image model, inspect its schema and price, and explain how you would run it.`


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.