> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Nano Banana 2 Image Generation

> Next-generation AI image generation powered by Gemini 3.1 Flash Image Preview

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Nano Banana 2 Image Generation

Next-generation AI image generation powered by Google's Gemini 3.1 Flash Image Preview. Delivers native 2K / 4K resolution images with precise multilingual text rendering, chain-of-thought understanding of physical relationships, and support for up to 14 reference images.

## Available Models

* **nano-banana-2-new** - Text-to-image and image-to-image generation
* **nano-banana-2-new-edit** - Advanced image editing capabilities
* **nano-banana-2-official** - Text-to-image generation with `output_format`, `size=auto`, and `0.5K` / `1K` / `2K` / `4K` resolution
* **nano-banana-2-official-edit** - Image editing with up to 14 reference images, plus `output_format`, `size=auto`, and `0.5K` / `1K` / `2K` / `4K` resolution


## OpenAPI

````yaml api-manual/image-series/nano-banana-2-new.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Nano Banana 2 API
  description: >-
    Next-generation AI image generation powered by Gemini 3.1 Flash Image
    Preview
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
        - Nano Banana 2
      summary: Submit Nano Banana 2 / Nano Banana 2 Official Generation Task
      description: >-
        Image generation and editing for both Gemini 3.1 Flash Image Preview and
        Fal official Nano Banana 2 model families
      operationId: submitNanoBanana2NewTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              nano-banana-2-new:
                summary: Nano Banana 2 Image Generation
                value:
                  model: nano-banana-2-new
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: A cyberpunk street scene with neon signs and rain
                    size: '16:9'
                    resolution: 2K
              nano-banana-2-new-edit:
                summary: Nano Banana 2 Image Edit
                value:
                  model: nano-banana-2-new-edit
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: Add colorful flowers in the foreground
                    image_urls:
                      - https://example.com/landscape.jpg
                    size: '16:9'
                    resolution: 2K
              nano-banana-2-official:
                summary: Nano Banana 2 Official Image Generation
                value:
                  model: nano-banana-2-official
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A product hero shot of a transparent glass perfume bottle
                      on reflective stone, soft daylight, premium editorial
                      composition
                    size: auto
                    resolution: 0.5K
                    output_format: webp
                    google_search: true
                    seed: 24680
              nano-banana-2-official-edit:
                summary: Nano Banana 2 Official Image Edit
                value:
                  model: nano-banana-2-official-edit
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      Replace the background with a clean studio gradient and
                      keep the product label sharp
                    image_urls:
                      - https://example.com/perfume-bottle.png
                    size: auto
                    resolution: 1K
                    output_format: png
                    google_search: false
                    seed: 24680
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
          description: Nano Banana 2 model identifier
          enum:
            - nano-banana-2-new
            - nano-banana-2-new-edit
            - nano-banana-2-official
            - nano-banana-2-official-edit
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
            Input parameters for generation. Supported fields vary by model
            family.
          properties:
            prompt:
              type: string
              description: Generation prompt describing the desired output
              maxLength: 20000
              example: A beautiful sunset over the ocean
            image_urls:
              type: array
              items:
                type: string
                format: uri
              description: >-
                Reference image URLs. Required for edit models and supports up
                to 14 images.
              example: []
            size:
              type: string
              description: >-
                Image size ratio. `nano-banana-2-new` supports standard aspect
                ratios. `nano-banana-2-official` also supports `auto`, `4:1`,
                `1:4`, `8:1`, and `1:8`.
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
                - '4:1'
                - '1:4'
                - '8:1'
                - '1:8'
              example: '16:9'
            resolution:
              type: string
              description: >-
                Output image resolution. `nano-banana-2-new` supports `1K`,
                `2K`, `4K`. `nano-banana-2-official` also supports `0.5K`.
              enum:
                - 0.5K
                - 1K
                - 2K
                - 4K
              default: 1K
              example: 1K
            output_format:
              type: string
              description: Nano Banana 2 Official only. Output image format.
              enum:
                - png
                - jpg
                - jpeg
                - webp
              default: png
              example: png
            google_search:
              type: boolean
              description: >-
                Use Google Web Search grounding to generate images based on
                real-time information. Supported by both model families;
                official models map it internally to `enable_web_search`.
              default: false
              example: false
            seed:
              type: integer
              description: >-
                Nano Banana 2 Official only. Optional random seed for
                reproducible output.
              example: 24680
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