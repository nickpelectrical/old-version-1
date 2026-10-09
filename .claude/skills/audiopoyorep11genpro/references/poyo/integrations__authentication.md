> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Authentication

> Authenticate PoYo MCP and CLI requests with a PoYo API key.

# Authentication

MCP initialization, tool discovery, and public model discovery do not require authentication. Account access and all paid MCP or CLI execution requests require a PoYo API key.

```http theme={null}
Authorization: Bearer YOUR_API_KEY
Content-Type: application/json
```

A successful model search does not confirm that the configured API key is valid. Use `poyo_account` or `poyo auth status` to verify authentication.

## CLI

Store the key in the system keyring:

```bash theme={null}
poyo auth login
```

For an ephemeral environment:

```bash theme={null}
export POYO_API_KEY="YOUR_API_KEY"
```

Credential priority is `--api-key`, `POYO_API_KEY`, system keyring, then local config fallback.

## Security

* Never include a key in an MCP URL or prompt.
* Never commit a key to MCP configuration.
* Prefer environment interpolation when configuring a client.
* Apply API-key model and credit limits in the PoYo dashboard.

## Authentication failures

REST requests use an HTTP `401` response:

```json theme={null}
{
  "code": 401,
  "error": {
    "message": "Invalid API key",
    "type": "authentication_error"
  }
}
```

MCP business and authentication failures are returned as Tool Results with `isError: true`, even when the MCP HTTP transport itself returns `200`. Clients should inspect the tool result instead of relying only on the HTTP status.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.