> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Nano Banana 2 Lite Image Generation

> Google's fastest and most cost-efficient Gemini Image model for rapid ideation, low-latency creative drafts, and high-throughput image generation

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Nano Banana 2 Lite Image Generation

Nano Banana 2 Lite is Google's fastest and most cost-efficient Gemini Image model, corresponding to Gemini 3.1 Flash Lite Image. It is designed for rapid ideation, low-latency creative drafts, high-throughput generation, and scaled image pipelines where speed and cost matter most.

## Available Models

* **nano-banana-2-lite** - Text-to-image generation
* **nano-banana-2-lite-edit** - Image editing with reference images

## Input Parameters

* `prompt` - Required. Text instruction for the generated or edited image.
* `image_urls` - Required for `nano-banana-2-lite-edit`. Not supported for `nano-banana-2-lite`.
* `size` - Optional aspect ratio. If omitted, no explicit output aspect ratio is specified.

Supported `size` values: `1:1`, `2:3`, `3:2`, `3:4`, `4:3`, `4:5`, `5:4`, `9:16`, `16:9`, `21:9`.

## Text-to-Image Example

```json theme={null}
{
  "model": "nano-banana-2-lite",
  "callback_url": "https://your-domain.com/callback",
  "input": {
    "prompt": "A small red cube on a plain white background",
    "size": "1:1"
  }
}
```

## Image Editing Example

```json theme={null}
{
  "model": "nano-banana-2-lite-edit",
  "callback_url": "https://your-domain.com/callback",
  "input": {
    "prompt": "Change the background to a clean pale blue studio backdrop",
    "image_urls": ["https://example.com/source-image.png"],
    "size": "1:1"
  }
}
```


## OpenAPI

````yaml api-manual/image-series/nano-banana-2-lite.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Nano Banana 2 Lite API
  description: Nano Banana 2 Lite image generation and image editing API
  version: 1.0.0
servers:
  - url: https://api.poyo.ai
    description: Production server
security:
  - BearerAuth: []
paths:
  /api/generate/submit:
    post:
      tags:
        - Nano Banana 2 Lite
      summary: Submit Nano Banana 2 Lite Image Task
      description: >-
        Generate an image from a prompt, or edit an image using reference image
        URLs.
      operationId: submitNanoBanana2LiteTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              nano-banana-2-lite:
                summary: Nano Banana 2 Lite Image Generation
                value:
                  model: nano-banana-2-lite
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: A small red cube on a plain white background
                    size: '1:1'
              nano-banana-2-lite-edit:
                summary: Nano Banana 2 Lite Image Edit
                value:
                  model: nano-banana-2-lite-edit
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: Change the background to a clean pale blue studio backdrop
                    image_urls:
                      - https://example.com/source-image.png
                    size: '1:1'
      responses:
        '200':
          description: Task submitted successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SubmitResponse'
        '400':
          description: Invalid request parameters
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              example:
                code: 400
                error:
                  message: Invalid request parameters
                  type: invalid_request_error
        '401':
          description: Unauthorized - Invalid API key
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              example:
                code: 401
                error:
                  message: Unauthorized - Invalid API key
                  type: authentication_error
components:
  schemas:
    SubmitRequest:
      type: object
      required:
        - model
        - input
      properties:
        model:
          type: string
          description: Nano Banana 2 Lite model identifier
          enum:
            - nano-banana-2-lite
            - nano-banana-2-lite-edit
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - prompt
          description: >-
            Input parameters. `image_urls` is required for
            `nano-banana-2-lite-edit` and is not supported for
            `nano-banana-2-lite`.
          properties:
            prompt:
              type: string
              description: Text instruction for the generated or edited image
              example: A small red cube on a plain white background
            image_urls:
              type: array
              items:
                type: string
                format: uri
              description: >-
                Reference image URLs. Required for `nano-banana-2-lite-edit`.
                Not supported for `nano-banana-2-lite`.
              minItems: 1
              maxItems: 14
              example:
                - https://example.com/source-image.png
            size:
              type: string
              description: >-
                Optional output image aspect ratio. If omitted, no explicit
                output aspect ratio is specified.
              enum:
                - '1:1'
                - '2:3'
                - '3:2'
                - '3:4'
                - '4:3'
                - '4:5'
                - '5:4'
                - '9:16'
                - '16:9'
                - '21:9'
              example: '1:1'
    SubmitResponse:
      type: object
      required:
        - code
        - data
      properties:
        code:
          type: integer
          example: 200
          description: HTTP status code
        data:
          type: object
          required:
            - task_id
            - status
            - created_time
          properties:
            task_id:
              type: string
              example: task-unified-1757165031-uyujaw3d
              description: Unique task identifier for status tracking
            status:
              type: string
              enum:
                - not_started
              example: not_started
              description: Initial task status
            created_time:
              type: string
              format: date-time
              example: '2026-07-01T10:30:00'
              description: ISO 8601 timestamp when the task was created
    ErrorResponse:
      type: object
      properties:
        code:
          type: integer
          description: Error code
        error:
          type: object
          properties:
            message:
              type: string
              description: Error message
            type:
              type: string
              description: Error type
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: API Key
      description: >-
        All API endpoints require Bearer Token authentication


        Get your API Key:


        Visit the [API Key Management Page](https://poyo.ai/dashboard/api-key)
        to get your API Key


        Add it to the request header:


        ```

        Authorization: Bearer YOUR_API_KEY

        ```

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.