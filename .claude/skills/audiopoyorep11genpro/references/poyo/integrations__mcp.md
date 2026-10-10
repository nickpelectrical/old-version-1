> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Connect with MCP

> Connect an AI assistant to PoYo's hosted MCP server

# PoYo MCP

Connect your AI assistant to PoYo to search the live model catalog, inspect schemas and prices, run models, and resume long-running generation tasks without leaving your editor.

The hosted server uses stateless Streamable HTTP at `https://api.poyo.ai/mcp`. Initialization, tool discovery, and public model discovery work without authentication. Account access and model execution require a PoYo API key, which is validated on each authenticated request and is not stored by the MCP server.

<Info>
  Use MCP for agent-driven discovery and execution. Use the [REST API](/api-manual/overview) for application traffic or token-by-token chat streaming.
</Info>

## Connect your client

Set `POYO_API_KEY` in the environment that starts your client, then use the matching configuration. The key is optional for public discovery, but configuring it now enables account and execution tools.

<Tabs>
  <Tab title="Claude Code">
    ```bash theme={null}
    claude mcp add --transport http poyo \
      https://api.poyo.ai/mcp \
      --header "Authorization: Bearer $POYO_API_KEY"
    ```

    See the [Claude guide](/integrations/claude-desktop) for Claude Desktop and native Windows setup.
  </Tab>

  <Tab title="Cursor">
    Add this to your Cursor MCP configuration:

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

    If authenticated remote servers are unavailable, use the [Cursor stdio setup](/integrations/cursor).
  </Tab>

  <Tab title="Codex">
    Add this to `~/.codex/config.toml`:

    ```toml theme={null}
    [mcp_servers.poyo]
    url = "https://api.poyo.ai/mcp"
    bearer_token_env_var = "POYO_API_KEY"
    tool_timeout_sec = 45
    ```

    Start a new Codex session after saving. See the [Codex guide](/integrations/codex) for typed tools and Agent Skill setup.
  </Tab>

  <Tab title="VS Code">
    Run **MCP: Open User Configuration** and add:

    ```json theme={null}
    {
      "servers": {
        "poyo": {
          "type": "stdio",
          "command": "npx",
          "args": ["-y", "@poyoapi/mcp"],
          "env": {
            "POYO_API_KEY": "${input:poyo-api-key}"
          }
        }
      },
      "inputs": [
        {
          "type": "promptString",
          "id": "poyo-api-key",
          "description": "PoYo API key",
          "password": true
        }
      ]
    }
    ```

    See the [VS Code guide](/integrations/vscode) for verification steps.
  </Tab>

  <Tab title="Other clients">
    Use Streamable HTTP with this endpoint and header:

    ```text theme={null}
    URL: https://api.poyo.ai/mcp
    Authorization: Bearer YOUR_API_KEY
    ```

    If the client only supports stdio, configure the local bridge:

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
  </Tab>
</Tabs>

<Warning>
  Keep the API key out of prompts, URLs, client-side applications, and committed configuration. Prefer environment variables or secure client inputs.
</Warning>

## Verify the connection

Ask your assistant:

```text theme={null}
Use PoYo to check my account, find an image model for a cinematic product
photo, show its input schema and price, and explain which execution tool
you would use. Do not run a paid request yet.
```

A working connection can call `poyo_account`, `poyo_search_models`, `poyo_get_model_schema`, and `poyo_get_pricing`.

## Available tools

### Discovery

| Tool | What it does |
| - | - |
| `poyo_search_models` | Search models by query, service type, category, or tags |
| `poyo_get_model_schema` | Read current input/output schemas, examples, protocols, and capabilities |
| `poyo_get_pricing` | Check public credit pricing before execution |

### Execution

| Tool | What it does |
| - | - |
| `poyo_chat` | Run chat and return one complete MCP Tool Result |
| `poyo_run_model` | Run generation and wait up to 30 seconds |
| `poyo_submit_job` | Submit long-running generation and return a `task_id` |
| `poyo_check_job` | Check task status and retrieve outputs |

### Utility

| Tool | What it does |
| - | - |
| `poyo_account` | Read authenticated account and credit information |

## Try these requests

### Generate an image

> "Find a suitable image model for a cinematic product photo, show me its price, then generate the image."

The assistant searches the catalog, checks the model schema and pricing, then calls `poyo_run_model`.

### Turn an image into video

> "Find a model that accepts this image, create a five-second video, and wait for the result."

The assistant inspects compatible models, calls `poyo_submit_job`, and polls the returned `task_id` with `poyo_check_job`.

### Check pricing first

> "Compare the prices of suitable image-to-video models. Do not run them."

The assistant uses live catalog and pricing data without making a paid generation request.

## Load typed model tools

The default endpoint exposes a compact discovery and execution tool set. Add explicit model IDs when you want model-specific JSON Schemas:

```text theme={null}
https://api.poyo.ai/mcp?models=flux-schnell,tripo3d-h3.1-text-to-3d
```

See [Choose MCP tools](/integrations/mcp-filtering) for category filters, selection guidance, and limits.

## Handle long-running tasks

Use `poyo_run_model` for short work and `poyo_submit_job` for long-running media. See [Task lifecycle](/integrations/tasks-results) for polling, normalized statuses, retries, and result handling.

## How it works

1. Your MCP client sends a tool request to PoYo, with a Bearer token when the tool requires authentication.
2. Public discovery reads the live Capability Catalog without account access.
3. Authenticated tools apply the same access, balance, routing, and billing rules as the public API.

## Troubleshooting

See [Troubleshooting integrations](/integrations/troubleshooting) for authentication, missing tools, streaming behavior, task recovery, error codes, and retry guidance.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.