> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Nano Banana Pro Image Generation

> Image generation and editing for both classic Nano Banana 2 and the new Nano Banana Pro models

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Nano Banana Pro Image Generation

This page documents both the legacy `nano-banana-2` models and the new `nano-banana-pro` models.

* `nano-banana-2` / `nano-banana-2-edit`: classic Nano Banana 2 models
* `nano-banana-pro` / `nano-banana-pro-edit`: Nano Banana Pro models with `output_format`, `enable_web_search`, and `size=auto`

## Available Models

* **nano-banana-2** - Text-to-image and image-to-image generation
* **nano-banana-2-edit** - Advanced image editing capabilities
* **nano-banana-pro** - Text-to-image generation with `output_format`, `enable_web_search`, and `size=auto`
* **nano-banana-pro-edit** - Image editing with up to 14 reference images, `output_format`, `enable_web_search`, and `size=auto`

## Nano Banana Pro Notes

* `size` supports `auto` and defaults to `auto`
* `resolution` supports `1K`, `2K`, `4K`
* `output_format` supports `png` and `jpg`
* `enable_web_search` supports `true` / `false`


## OpenAPI

````yaml api-manual/image-series/nano-banana-2.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Nano Banana Pro API
  description: Classic Nano Banana 2 and Nano Banana Pro image generation and editing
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
        - Nano Banana
      summary: Submit Nano Banana Pro Image Generation Task
      description: >-
        Image generation and editing for both Nano Banana 2 and Nano Banana Pro
        model families
      operationId: submitNanoBanana2Task
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              nano-banana-2:
                summary: Nano Banana 2 Image Generation
                value:
                  model: nano-banana-2
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: A cyberpunk street scene with neon signs and rain
                    size: '16:9'
                    resolution: 2K
              nano-banana-2-edit:
                summary: Nano Banana 2 Image Edit
                value:
                  model: nano-banana-2-edit
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: Add colorful flowers in the foreground
                    image_urls:
                      - https://example.com/landscape.jpg
                    size: '16:9'
                    resolution: 2K
              nano-banana-pro:
                summary: Nano Banana Pro Image Generation
                value:
                  model: nano-banana-pro
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      An action shot of a black lab swimming in an inground
                      suburban swimming pool. The camera is placed meticulously
                      on the water line, dividing the image in half, revealing
                      both the dogs head above water holding a tennis ball in
                      it's mouth, and it's paws paddling underwater.
                    resolution: 1K
                    size: auto
                    'n': 1
                    output_format: png
                    enable_web_search: false
              nano-banana-pro-edit:
                summary: Nano Banana Pro Image Edit
                value:
                  model: nano-banana-pro-edit
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      Add cinematic ripples and sharpen the dog's motion trail
                      while keeping the tennis ball intact
                    image_urls:
                      - https://example.com/dog-in-pool.png
                    resolution: 1K
                    size: auto
                    'n': 1
                    output_format: png
                    enable_web_search: false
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
          description: Nano Banana model identifier
          enum:
            - nano-banana-2
            - nano-banana-2-edit
            - nano-banana-pro
            - nano-banana-pro-edit
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - prompt
          description: Input parameters for generation
          properties:
            prompt:
              type: string
              description: Generation prompt describing the desired output
              maxLength: 10000
              example: A beautiful sunset over the ocean
            image_urls:
              type: array
              items:
                type: string
                format: uri
              description: >-
                Reference image URLs (required for edit models, Nano Banana Pro
                edit supports up to 14 images)
              example: []
            size:
              type: string
              description: >-
                Image size ratio. Nano Banana Pro also supports `auto` and
                defaults to `auto`.
              enum:
                - auto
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
              example: auto
            resolution:
              type: string
              description: Output image resolution
              enum:
                - 1K
                - 2K
                - 4K
              default: 1K
              example: 1K
            'n':
              type: integer
              description: Number of output images. Current supported value is `1`.
              enum:
                - 1
              default: 1
              example: 1
            output_format:
              type: string
              description: Nano Banana Pro only. Output image format.
              enum:
                - png
                - jpg
              default: png
              example: png
            enable_web_search:
              type: boolean
              description: Nano Banana Pro only. Enable web search before generation.
              default: false
              example: false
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
              example: '2025-11-12T10:30:00'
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