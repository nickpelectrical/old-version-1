> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Claude Messages API

> Fully compatible with Claude Messages API format

* Fully compatible with Claude Messages API format
* Supports multi-turn conversations and single queries
* Supports multimodal content including text and images

<Note>
  For parameter details, see the official Anthropic Messages API documentation:
  [https://platform.claude.com/docs/en/api/messages/create](https://platform.claude.com/docs/en/api/messages/create)
</Note>

## Usage Examples

### Basic Conversation

```json theme={null} theme={null}
{
  "model": "claude-sonnet-4-5-20250929",
  "max_tokens": 256,
  "messages": [
    {"role": "user", "content": "Explain the meaning of 'rate limiting' in three sentences."}
  ]
}
```

### Streaming Response

```json theme={null} theme={null}
{
  "model": "claude-sonnet-4-5-20250929",
  "max_tokens": 256,
  "thinking": {
    "type": "enabled",
    "budget_tokens": 2048,
    "display": "summarized"
  },
  "stream": true,
  "messages": [
    {"role": "user", "content": "Write a product update announcement under 80 words, professional yet friendly."}
  ]
}
```

### Tool Use

```json theme={null} theme={null}
{
  "model": "claude-sonnet-4-5-20250929",
  "max_tokens": 256,
  "tools": [
    {
      "name": "get_weather",
      "description": "Get weather by city",
      "input_schema": {
        "type": "object",
        "properties": {
          "city": {"type": "string"}
        },
        "required": ["city"]
      }
    }
  ],
  "tool_choice": "auto",
  "messages": [
    {"role": "user", "content": "Check the weather in Tokyo and provide a one-sentence travel suggestion."}
  ]
}
```

### Structured Output With Cache

```json theme={null} theme={null}
{
  "model": "claude-sonnet-4-5-20250929",
  "max_tokens": 256,
  "cache_control": {
    "type": "ephemeral",
    "ttl": "1h"
  },
  "output_config": {
    "effort": "high",
    "format": {
      "type": "json_schema",
      "schema": {
        "type": "object",
        "properties": {
          "summary": {"type": "string"},
          "tone": {"type": "string"}
        },
        "required": ["summary", "tone"]
      }
    }
  },
  "messages": [
    {"role": "user", "content": "Summarize this release note and label its tone."}
  ]
}
```

### Vision Understanding

```json theme={null} theme={null}
{
  "model": "claude-sonnet-4-5-20250929",
  "max_tokens": 256,
  "messages": [
    {
      "role": "user",
      "content": [
        {"type": "text", "text": "Describe the main subject and scene in the image, and provide an alt text for it."},
        {
          "type": "image",
          "source": {
            "type": "base64",
            "media_type": "image/png",
            "data": "BASE64_IMAGE_DATA"
          }
        }
      ]
    }
  ]
}
```

## Notes

* Use `max_tokens` to control the output length.
* Thinking tokens count toward `max_tokens`.
* Image input can use supported base64 media payloads.


## OpenAPI

````yaml api-manual/chat-series/claude-messages.json POST /v1/messages
openapi: 3.0.0
info:
  title: Claude Messages API
  description: Anthropic Messages-compatible endpoint for Claude models.
  version: 1.0.0
servers:
  - url: https://api.poyo.ai
    description: Production server
security:
  - ApiKeyAuth: []
paths:
  /v1/messages:
    post:
      tags:
        - Text Series
      summary: Claude Messages API
      description: >-
        Send requests in the Claude Messages format. For the latest request
        parameter definitions, refer to the official Anthropic documentation:
        https://platform.claude.com/docs/en/api/messages/create
      operationId: createClaudeMessage
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ClaudeMessageRequest'
            examples:
              basic:
                summary: Basic Claude message
                value:
                  model: claude-sonnet-4-5-20250929
                  max_tokens: 1024
                  messages:
                    - role: user
                      content: >-
                        Rewrite the following product announcement to be more
                        gentle and user-friendly: We will have maintenance for 2
                        hours this weekend, services will be unavailable during
                        this time.
      responses:
        '200':
          description: Message created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ClaudeMessageResponse'
              examples:
                success:
                  summary: Successful response
                  value:
                    code: 200
                    data:
                      id: msg_013zva2CMHNLnXJNN3QKQ2EF
                      type: message
                      role: assistant
                      content:
                        - type: text
                          text: Hello! I'm Claude. Nice to meet you.
                      model: claude-sonnet-4-5-20250929
                      stop_reason: end_turn
                      stop_sequence: null
                      usage:
                        input_tokens: 10
                        output_tokens: 13
components:
  schemas:
    ClaudeMessageRequest:
      type: object
      required:
        - model
        - messages
      properties:
        model:
          type: string
          description: 'Model name. Example: `claude-sonnet-4-5-20250929`.'
          example: claude-sonnet-4-5-20250929
        messages:
          type: array
          description: >-
            List of conversation messages in order. Each message contains a
            `role` and `content`. Use `user` for user input and `assistant` for
            previous model output in multi-turn conversations. Example:
            [{"role": "user", "content": "Summarize the purpose of feature
            canary releases in two sentences."}].
          items:
            $ref: '#/components/schemas/ClaudeMessage'
        max_tokens:
          type: integer
          minimum: 1
          description: Maximum number of tokens to generate.
          example: 1024
        system:
          description: >-
            System prompt for the assistant. Supports a string or structured
            text blocks.
          oneOf:
            - type: string
              example: >-
                You are a product announcement editor, keep it objective and
                concise.
            - type: array
              items:
                $ref: '#/components/schemas/ClaudeContentBlock'
        cache_control:
          $ref: '#/components/schemas/ClaudeCacheControl'
        stream:
          type: boolean
          description: Whether to use streaming output.
          example: false
        stop_sequences:
          type: array
          description: >-
            Stop sequences. The model stops when it encounters any of these
            strings.
          items:
            type: string
        metadata:
          type: object
          description: Additional metadata such as `user_id`.
          additionalProperties: true
        output_config:
          $ref: '#/components/schemas/ClaudeOutputConfig'
        thinking:
          description: >-
            Configuration for Claude extended thinking. Use this field with the
            `claude-opus-4-7-thinking` model. Thinking tokens count toward
            `max_tokens`.
          oneOf:
            - $ref: '#/components/schemas/ClaudeThinkingEnabled'
            - $ref: '#/components/schemas/ClaudeThinkingAdaptive'
            - $ref: '#/components/schemas/ClaudeThinkingDisabled'
        tools:
          type: array
          description: Tool definitions available to the model.
          items:
            $ref: '#/components/schemas/ClaudeTool'
        tool_choice:
          description: >-
            Controls tool usage behavior. Examples: `auto`, or an object such as
            {"type": "tool", "name": "get_weather"}.
          oneOf:
            - type: string
              example: auto
            - type: object
              additionalProperties: true
    ClaudeMessageResponse:
      type: object
      properties:
        code:
          type: integer
          example: 200
        data:
          $ref: '#/components/schemas/ClaudeMessageResult'
    ClaudeMessage:
      type: object
      required:
        - role
        - content
      properties:
        role:
          type: string
          enum:
            - user
            - assistant
          description: >-
            Role type. Use `user` for user messages and `assistant` for model
            responses in multi-turn conversations.
          example: user
        content:
          description: >-
            Message content. Supports plain text or structured blocks such as
            text and image content.
          oneOf:
            - type: string
              example: >-
                Summarize the purpose of feature canary releases in two
                sentences.
            - type: array
              items:
                $ref: '#/components/schemas/ClaudeContentBlock'
    ClaudeContentBlock:
      type: object
      required:
        - type
      properties:
        type:
          type: string
          example: text
        text:
          type: string
          description: Text content for text blocks.
          example: Hello! I'm Claude. Nice to meet you.
        source:
          type: object
          description: Source for image blocks.
          properties:
            type:
              type: string
              example: base64
            media_type:
              type: string
              example: image/png
            data:
              type: string
              description: Base64-encoded image data.
            url:
              type: string
              description: Image URL (if using URL source).
    ClaudeCacheControl:
      type: object
      description: >-
        Top-level cache control automatically applies a cache_control marker to
        the last cacheable block in the request.
      properties:
        type:
          type: string
          enum:
            - ephemeral
          description: Cache control type.
          example: ephemeral
        ttl:
          type: string
          enum:
            - 5m
            - 1h
          description: Optional cache TTL. Defaults to `5m`.
          example: 1h
    ClaudeOutputConfig:
      type: object
      description: >-
        Configuration options for the model's output, such as output format and
        effort level.
      properties:
        effort:
          type: string
          enum:
            - low
            - medium
            - high
            - xhigh
            - max
          description: Output effort level.
          example: high
        format:
          $ref: '#/components/schemas/ClaudeOutputFormat'
          description: Structured output format configuration.
    ClaudeThinkingEnabled:
      type: object
      description: >-
        Enabled extended thinking. Requires `budget_tokens` >= 1024 and less
        than `max_tokens`.
      required:
        - budget_tokens
      properties:
        type:
          type: string
          enum:
            - enabled
          example: enabled
        budget_tokens:
          type: integer
          minimum: 1024
          description: Token budget for Claude's internal reasoning process.
          example: 2048
        display:
          type: string
          enum:
            - summarized
            - omitted
          description: >-
            Controls how thinking content appears in the response. Defaults to
            `summarized`.
          example: summarized
    ClaudeThinkingAdaptive:
      type: object
      description: Adaptive extended thinking configuration.
      properties:
        type:
          type: string
          enum:
            - adaptive
          example: adaptive
        display:
          type: string
          enum:
            - summarized
            - omitted
          description: >-
            Controls how thinking content appears in the response. Defaults to
            `summarized`.
          example: omitted
    ClaudeThinkingDisabled:
      type: object
      description: Disable extended thinking.
      properties:
        type:
          type: string
          enum:
            - disabled
          example: disabled
    ClaudeTool:
      type: object
      description: Tool definition available to the model.
      required:
        - name
        - input_schema
      properties:
        name:
          type: string
          description: Tool name.
          example: get_weather
        description:
          type: string
          description: Tool description shown to the model.
          example: Fetch the weather by city name.
        input_schema:
          type: object
          description: JSON Schema for tool inputs.
          additionalProperties: true
    ClaudeMessageResult:
      type: object
      properties:
        id:
          type: string
          example: msg_013zva2CMHNLnXJNN3QKQ2EF
        type:
          type: string
          example: message
        role:
          type: string
          example: assistant
        content:
          type: array
          items:
            $ref: '#/components/schemas/ClaudeContentBlock'
        model:
          type: string
          example: claude-sonnet-4-5-20250929
        stop_reason:
          type: string
          example: end_turn
        stop_sequence:
          nullable: true
          type: string
        usage:
          $ref: '#/components/schemas/ClaudeUsage'
    ClaudeOutputFormat:
      type: object
      description: Schema-based structured output configuration.
      required:
        - type
        - schema
      properties:
        type:
          type: string
          enum:
            - json_schema
          example: json_schema
        schema:
          type: object
          description: JSON Schema that defines the output format.
          additionalProperties: true
    ClaudeUsage:
      type: object
      properties:
        input_tokens:
          type: integer
          example: 10
        output_tokens:
          type: integer
          example: 13
  securitySchemes:
    ApiKeyAuth:
      type: apiKey
      in: header
      name: x-api-key
      description: |-
        API key for authentication.

        Visit the API Key Management Page to get your API Key

        Add to the request header:

        ```
        x-api-key: YOUR_API_KEY
        ```

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.