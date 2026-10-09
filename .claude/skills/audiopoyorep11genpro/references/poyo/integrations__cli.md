> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# PoYo CLI

> Discover models, stream chat, run generation, and manage tasks

# PoYo CLI

Run the CLI without a global installation:

```bash theme={null}
npx -y @poyoapi/cli help
```

The examples below use the shorter `poyo` command. Install it globally first, or replace `poyo` with `npx -y @poyoapi/cli`:

```bash theme={null}
npm install --global @poyoapi/cli
```

## Authentication

```bash theme={null}
npx -y @poyoapi/cli auth login
npx -y @poyoapi/cli auth status
```

Credential priority is:

1. `--api-key`
2. `POYO_API_KEY`
3. System keyring
4. Local config fallback

Prefer the environment or keyring so the key does not enter shell history.

## Discover models

```bash theme={null}
poyo models
poyo models image
poyo describe MODEL_ID
```

## Chat

```bash theme={null}
poyo chat MODEL_ID \
  --protocol openai-chat \
  --input '{"messages":[{"role":"user","content":"Hello"}]}'
```

Stream chat tokens:

```bash theme={null}
poyo chat MODEL_ID \
  --protocol anthropic \
  --stream \
  --input-file request.json
```

Supported protocol values are `openai-chat`, `openai-responses`, `anthropic`, and `gemini`. Text is printed incrementally by default; use `--format jsonl` to preserve raw SSE event JSON.

## Generation

```bash theme={null}
poyo run MODEL_ID --input '{"prompt":"A mountain lake"}'
poyo submit MODEL_ID --input-file request.json
poyo task get TASK_ID
poyo task wait TASK_ID --timeout 300
```

`run` submits and waits. `submit` returns immediately unless `--wait` is provided.

## stdio MCP

```bash theme={null}
poyo mcp
poyo mcp --models flux-schnell,tripo3d-h3.1-text-to-3d
```

See [Choose MCP tools](/integrations/mcp-filtering) before exposing category or model-specific tools.

## Output

Use `--format table|json|jsonl|csv` and optionally `--output FILE`.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.