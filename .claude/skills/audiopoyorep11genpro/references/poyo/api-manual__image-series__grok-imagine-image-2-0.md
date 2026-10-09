> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Grok Imagine Image 2.0 Generation

> Image generation and editing with selectable quality and resolution

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Grok Imagine Image 2.0 Generation

Use `grok-imagine-image-2.0` for text-to-image generation and image editing through one model ID.

When `input.image_urls` is empty or omitted, the model creates images from the prompt. When `input.image_urls` contains one to three images, the model edits those images. The default aspect ratio is `1:1`.

Use `input.quality` and `input.resolution` to control the output tier, and `input.n` to request up to four output images. Usage depends on the selected output count, quality, resolution, and number of input images.

## Available Models

* **grok-imagine-image-2.0** - Text-to-image generation and multi-image editing


## OpenAPI

````yaml api-manual/image-series/grok-imagine-image-2-0.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Grok Imagine Image 2.0 API
  description: >-
    Grok Imagine Image 2.0 generation and editing with selectable quality and
    resolution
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
        - Grok Imagine Image 2.0
      summary: Submit Grok Imagine Image 2.0 Task
      description: >-
        Generate images from text or edit up to three input images. Providing
        input.image_urls automatically selects image editing.
      operationId: submitGrokImagineImage20Task
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              text-to-image:
                summary: Text-to-image generation
                value:
                  model: grok-imagine-image-2.0
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A cinematic product photo of a glass perfume bottle on
                      black stone, dramatic rim lighting
                    'n': 1
                    aspect_ratio: '16:9'
                    resolution: 2K
                    quality: medium
              image-edit:
                summary: Image editing
                value:
                  model: grok-imagine-image-2.0
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      Keep the subject unchanged and replace the background with
                      a warm modern studio
                    image_urls:
                      - https://example.com/source-image.png
                    'n': 1
                    aspect_ratio: '1:1'
                    resolution: 1K
                    quality: low
      responses:
        '200':
          description: Task submitted successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SubmitResponse'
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
          description: Grok Imagine Image 2.0 model identifier
          enum:
            - grok-imagine-image-2.0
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
            Generation parameters. Providing image_urls selects image editing;
            otherwise the request creates images from text.
          properties:
            prompt:
              type: string
              minLength: 1
              maxLength: 8000
              description: Generation or editing prompt
              example: A cinematic product photo on a clean studio background
            image_urls:
              type: array
              minItems: 1
              maxItems: 3
              items:
                type: string
                format: uri
              description: >-
                Optional input image URLs. When provided, the request edits
                these images.
              example:
                - https://example.com/source-image.png
            'n':
              type: integer
              minimum: 1
              maximum: 4
              default: 1
              description: Number of output images
              example: 1
            aspect_ratio:
              type: string
              enum:
                - '1:1'
                - '2:3'
                - '3:2'
                - '9:16'
                - '16:9'
              description: Output aspect ratio
              default: '1:1'
              example: '1:1'
            resolution:
              type: string
              enum:
                - 1K
                - 2K
              default: 1K
              description: Output image resolution tier
              example: 1K
            quality:
              type: string
              enum:
                - low
                - medium
              default: medium
              description: Output quality level
              example: medium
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
              example: task-unified-1786751400-abcd1234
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
              example: '2026-08-15T10:30:00'
              description: ISO 8601 timestamp when the task was created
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