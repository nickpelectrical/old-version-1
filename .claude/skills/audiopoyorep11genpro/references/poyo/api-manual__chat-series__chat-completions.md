> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# General Chat API

> Unified chat API interface supporting all text generation models

* Unified chat API interface supporting all text generation models
* Select different AI models via the model parameter
* Compatible with OpenAI Chat Completions API format

## Usage Examples

### Basic Conversation

```json theme={null} theme={null}
{
  "model": "gpt-5.2",
  "messages": [
    {"role": "user", "content": "Explain vector databases in one sentence."}
  ]
}
```

### System Prompt

```json theme={null} theme={null}
{
  "model": "claude-sonnet-4-5-20250929",
  "messages": [
    {"role": "system", "content": "You are a technical editor. Improve clarity of product copy."},
    {"role": "user", "content": "Rewrite the button text 'Submission failed' to be friendly and actionable."}
  ]
}
```

### Multi-turn Conversation

```json theme={null} theme={null}
{
  "model": "gemini-3-flash-preview",
  "messages": [
    {"role": "user", "content": "Give me 3 customer support bot names."},
    {"role": "assistant", "content": "1) HelpWave 2) CarePilot 3) SwiftSupport"},
    {"role": "user", "content": "Add one style tag for each name."}
  ]
}
```

### Streaming Output

```json theme={null} theme={null}
{
  "model": "gpt-5.2",
  "messages": [
    {"role": "user", "content": "Generate 5 short titles (max 6 words) about AI video generation."}
  ],
  "stream": true
}
```

## Notes

* Use `stream: true` for SSE streaming responses.
* Different models may support different context lengths, output limits, and optional parameters.
* For new OpenAI-compatible workflows that need tools or multimodal structured input, use the Responses API.


## OpenAPI

````yaml api-manual/chat-series/chat-completions.json POST /v1/chat/completions
openapi: 3.0.0
info:
  title: General Chat API
  description: Unified chat API interface supporting all text generation models.
  version: 1.0.0
servers:
  - url: https://api.poyo.ai
    description: Production server
security:
  - BearerAuth: []
paths:
  /v1/chat/completions:
    post:
      tags:
        - Text Series
      summary: General Chat API
      description: OpenAI-compatible chat completions endpoint.
      operationId: createChatCompletion
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/ChatCompletionRequest'
            examples:
              basic:
                summary: Basic chat completion
                value:
                  model: gpt-5.2
                  messages:
                    - role: system
                      content: >-
                        You are a structured output assistant. Reply with JSON
                        only.
                    - role: user
                      content: >-
                        Generate a paginated list response example with fields
                        items, page, page_size, total and sample values.
      responses:
        '200':
          description: Completion created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ChatCompletionResponse'
              examples:
                success:
                  summary: Successful response
                  value:
                    code: 200
                    data:
                      id: chatcmpl-9876543210
                      object: chat.completion
                      created: 1677652288
                      model: gpt-5.2
                      choices:
                        - index: 0
                          message:
                            role: assistant
                            content: >-
                              The history of artificial intelligence (AI) dates
                              back to the 1950s...
                          finish_reason: stop
                      usage:
                        prompt_tokens: 28
                        completion_tokens: 320
                        total_tokens: 348
components:
  schemas:
    ChatCompletionRequest:
      type: object
      required:
        - model
        - messages
      properties:
        model:
          type: string
          description: >-
            Model name. Example: `gpt-5.2`, `claude-sonnet-4-5-20250929`,
            `gemini-3-flash-preview`.
          example: gpt-5.2
        messages:
          type: array
          description: >-
            List of conversation messages. Each message contains a `role` and
            `content`. Use `system` to define model behavior, `user` for user
            input, and `assistant` for previous model responses in multi-turn
            conversations. Example: [{"role": "user", "content": "Explain vector
            databases in one sentence."}].
          items:
            $ref: '#/components/schemas/ChatMessage'
        temperature:
          type: number
          minimum: 0
          maximum: 2
          description: >-
            Controls output randomness, range 0-2. Lower values such as 0.2 make
            output more deterministic. Higher values such as 1.8 make output
            more random. Default: 1.0.
          example: 1
        max_tokens:
          type: integer
          minimum: 1
          description: >-
            Maximum number of tokens to generate. Different models have
            different maximum limits.
          example: 256
        stream:
          type: boolean
          description: >-
            Whether to use streaming output. `true` returns a streaming response
            in SSE format. `false` returns the complete response at once.
            Default: false.
          example: false
        top_p:
          type: number
          minimum: 0
          maximum: 1
          description: >-
            Nucleus sampling parameter, range 0-1. Controls diversity of
            generated text. We recommend using either `top_p` or `temperature`,
            not both. Default: 1.0.
          example: 1
        frequency_penalty:
          type: number
          minimum: -2
          maximum: 2
          description: >-
            Frequency penalty, range -2.0 to 2.0. Positive values reduce the
            likelihood of repeating the same words. Default: 0.
          example: 0
        presence_penalty:
          type: number
          minimum: -2
          maximum: 2
          description: >-
            Presence penalty, range -2.0 to 2.0. Positive values increase the
            likelihood of talking about new topics. Default: 0.
          example: 0
        stop:
          description: >-
            Stop sequences. Up to 4 sequences where generation will stop when
            encountered.
          oneOf:
            - type: string
              example: |-


                Human:
            - type: array
              items:
                type: string
        'n':
          type: integer
          minimum: 1
          description: >-
            Number of completions to generate. Default: 1. Must be a plain
            number such as `1`; do not use quotes.
          example: 1
    ChatCompletionResponse:
      type: object
      properties:
        code:
          type: integer
          example: 200
        data:
          $ref: '#/components/schemas/ChatCompletion'
    ChatMessage:
      type: object
      required:
        - role
        - content
      properties:
        role:
          type: string
          enum:
            - system
            - user
            - assistant
          description: >-
            Message role. `user` is user input, `assistant` is previous model
            output for multi-turn conversations, and `system` is the system
            prompt. Default is `user`.
          default: user
          example: user
        content:
          type: string
          description: Message content, question, or instruction.
          example: Explain vector databases in one sentence.
    ChatCompletion:
      type: object
      properties:
        id:
          type: string
          description: Unique identifier for the response.
          example: chatcmpl-9876543210
        object:
          type: string
          description: Object type.
          example: chat.completion
        created:
          type: integer
          description: Creation timestamp.
          example: 1677652288
        model:
          type: string
          description: The actual model name used.
          example: gpt-5.2
        choices:
          type: array
          items:
            $ref: '#/components/schemas/ChatCompletionChoice'
        usage:
          $ref: '#/components/schemas/Usage'
    ChatCompletionChoice:
      type: object
      properties:
        index:
          type: integer
          example: 0
        message:
          $ref: '#/components/schemas/ChatMessage'
        finish_reason:
          type: string
          description: Reason for completion.
          enum:
            - stop
            - length
            - content_filter
            - function_call
          example: stop
    Usage:
      type: object
      properties:
        prompt_tokens:
          type: integer
          description: Number of tokens in the input messages.
          example: 28
        completion_tokens:
          type: integer
          description: Number of tokens in the generated content.
          example: 320
        total_tokens:
          type: integer
          description: Total number of tokens.
          example: 348
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: API Key
      description: >-
        All API endpoints require Bearer Token authentication.


        Get your API Key:


        Visit the [API Key Management Page](https://poyo.ai/dashboard/api-key)
        to get your API Key


        Add it to the request header:


        ```

        Authorization: Bearer YOUR_API_KEY

        ```

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.