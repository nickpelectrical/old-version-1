> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# GPT Image 2 Generation

> Text-to-image and multi-image editing with GPT Image 2

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# GPT Image 2 Generation

Generate images from text prompts or edit one or more reference images with natural-language instructions using GPT Image 2 models.

## Available Models

* **gpt-image-2** - Text-to-image generation, and optional reference-image-guided generation
* **gpt-image-2-edit** - Image editing based on one or more reference images and a text instruction

## Notes

* `gpt-image-2-edit` requires `image_urls`.
* `image_urls` supports uploading multiple reference images.
* `prompt` supports up to 20,000 characters.
* Each request returns a single image.
* `quality` controls output image quality. Possible values: `low`, `medium`, `high`. Default: `low`.
* Supported `size` values: `auto`, `1:1`, `2:3`, `3:2`, `4:3`, `3:4`, `4:5`, `5:4`, `16:9`, `9:16`, `21:9`, or custom `WIDTHxHEIGHT`.

## Resolution

The `resolution` parameter controls the output image resolution and credits cost.

| Resolution | Credits Multiplier | Description |
| - | - | - |
| `1K` (default) | 1x | Standard resolution |
| `2K` | 2x | High resolution |
| `4K` | 4x | Ultra-high resolution (true 4K sizes only) |

### Resolution Rules

* Images with `size` set to `auto` or without a `size` parameter will always use **1K** resolution, regardless of the `resolution` parameter.
* Custom size (`WIDTHxHEIGHT`) requires `resolution` to be `2K` or `4K`.
* **4K costs 4x credits only for** `16:9`, `9:16`, `21:9`, or custom sizes with a 3840-pixel edge. All other 4K selections are automatically downgraded to 2K billing (2x credits).

### Custom Size Constraints

Custom sizes use `WIDTHxHEIGHT` format (e.g., `2304x1536`) and must meet the following requirements:

* Both dimensions must be divisible by 16
* Maximum edge length: 3840 pixels
* Aspect ratio: up to 3:1
* Total pixels: between 655,360 and 8,294,400

## Request Examples

### Generate Image

```json theme={null}
{
  "model": "gpt-image-2",
  "callback_url": "https://your-domain.com/callback",
  "input": {
    "prompt": "A premium product photo of a silver espresso machine on a clean white studio background",
    "quality": "low",
    "size": "1:1",
    "resolution": "1K"
  }
}
```

### Edit Image

```json theme={null}
{
  "model": "gpt-image-2-edit",
  "callback_url": "https://your-domain.com/callback",
  "input": {
    "prompt": "Replace the background with a clean white studio backdrop and add a soft natural shadow",
    "image_urls": ["https://example.com/product.jpg"],
    "quality": "high",
    "size": "1:1"
  }
}
```


## OpenAPI

````yaml api-manual/image-series/gpt-image-2.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - GPT Image 2 API
  description: GPT Image 2 generation and multi-image editing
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
        - GPT Image 2
      summary: Submit GPT Image 2 Task
      description: >-
        Generate images from text or edit one or more reference images using GPT
        Image 2 models
      operationId: submitGPTImage2Task
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              gpt-image-2:
                summary: GPT Image 2 Generation (1K)
                value:
                  model: gpt-image-2
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A premium product photo of a silver espresso machine on a
                      clean white studio background, realistic lighting, high
                      detail
                    quality: low
                    size: '1:1'
              gpt-image-2-2k:
                summary: GPT Image 2 Generation (2K)
                value:
                  model: gpt-image-2
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A premium product photo of a silver espresso machine on a
                      clean white studio background, realistic lighting, high
                      detail
                    quality: medium
                    size: '16:9'
                    resolution: 2K
              gpt-image-2-4k:
                summary: GPT Image 2 Generation (4K)
                value:
                  model: gpt-image-2
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A cinematic landscape with dramatic lighting, ultra-high
                      detail
                    quality: high
                    size: '16:9'
                    resolution: 4K
              gpt-image-2-custom-size:
                summary: GPT Image 2 with Custom Size
                value:
                  model: gpt-image-2
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A premium product photo of a silver espresso machine on a
                      clean white studio background
                    quality: medium
                    size: 2304x1536
                    resolution: 2K
              gpt-image-2-edit:
                summary: GPT Image 2 Edit
                value:
                  model: gpt-image-2-edit
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      Use these reference images together to create a polished
                      product photo: keep the flower subject, use the vase shape
                      from the second image, replace the background with a clean
                      white studio backdrop, and add a soft natural shadow
                    quality: high
                    image_urls:
                      - https://example.com/flower.jpg
                      - https://example.com/vase.jpg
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
      properties:
        model:
          type: string
          description: GPT Image 2 model identifier
          enum:
            - gpt-image-2
            - gpt-image-2-edit
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - prompt
          description: Input parameters for generation or editing
          properties:
            prompt:
              type: string
              description: Prompt describing the target image or requested edit
              maxLength: 20000
              example: A beautiful sunset over the ocean
            quality:
              type: string
              description: >-
                Output image quality. Possible enum values: `low`, `medium`,
                `high`.
              enum:
                - low
                - medium
                - high
              default: low
              example: low
            image_urls:
              type: array
              items:
                type: string
                format: uri
              description: >-
                Reference image URLs. Required for `gpt-image-2-edit`. Supports
                multiple input images.
              example:
                - https://example.com/flower.jpg
                - https://example.com/vase.jpg
            size:
              type: string
              description: >-
                Output image aspect ratio or custom pixel size. Preset values:
                `auto`, `1:1`, `2:3`, `3:2`, `4:3`, `3:4`, `4:5`, `5:4`, `16:9`,
                `9:16`, `21:9`. Custom size uses `WIDTHxHEIGHT` format (e.g.,
                `2304x1536`) and requires `resolution` to be `2K` or `4K`.
                Images with `auto` or without a `size` parameter will always use
                1K resolution.
              default: auto
              example: '1:1'
            resolution:
              type: string
              description: >-
                Output image resolution. `1K` (default): standard resolution (1x
                credits). `2K`: high resolution (2x credits). `4K`: ultra-high
                resolution, true 4K billing (4x credits) applies only to `16:9`,
                `9:16`, `21:9`, or custom sizes with a 3840-pixel edge; other 4K
                selections are billed as 2K.
              enum:
                - 1K
                - 2K
                - 4K
              default: 1K
              example: 1K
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
              example: '2026-04-19T21:19:42'
              description: ISO 8601 timestamp when the task was created
    ErrorResponse:
      type: object
      required:
        - code
        - error
      properties:
        code:
          type: integer
          example: 400
          description: HTTP status code
        error:
          type: object
          required:
            - message
            - type
          properties:
            message:
              type: string
              example: Invalid request parameters
              description: Error message describing what went wrong
            type:
              type: string
              example: invalid_request_error
              description: Error type identifier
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