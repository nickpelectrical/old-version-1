> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Flux Dev Image Generation

> Flux Dev text-to-image generation and single-image editing

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Flux Dev Image Generation

Generate images with `flux-dev` from a prompt, or provide one `input.image_urls` item to edit an existing image.

Use `input.size` for text-to-image output size, `input.n` for the output image count, and `input.output_format` for the returned image format. Supported size values are `1:1`, `1:1 HD`, `4:3`, `3:4`, `16:9`, and `9:16`; `1:1 HD` is the high-definition square option. Custom `WIDTHxHEIGHT` values such as `1024x1536` are also supported. For image-to-image tasks, the source image guides the output and `input.size` is ignored.

Billing is based on output image size and output image count.

## Available Models

* **flux-dev** - Text-to-image generation and single-image editing


## OpenAPI

````yaml api-manual/image-series/flux-dev.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Flux Dev API
  description: Flux Dev image generation and single-image editing API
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
        - Flux Dev
      summary: Submit Flux Dev Task
      description: >-
        Generate images from text with Flux Dev, or provide one image URL for
        image-to-image editing.
      operationId: submitFluxDevTask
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
                  model: flux-dev
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A cinematic product photo of a matte black smart speaker
                      on a marble table, soft studio lighting
                    size: '4:3'
                    'n': 1
                    output_format: png
              image-to-image:
                summary: Image-to-image editing
                value:
                  model: flux-dev
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      Turn the scene into a polished studio product shot while
                      preserving the subject shape
                    image_urls:
                      - https://example.com/source-image.png
                    'n': 1
                    output_format: png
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
          description: Flux Dev model identifier
          enum:
            - flux-dev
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
            Input parameters. Omit image_urls for text-to-image generation, or
            provide one image URL for image-to-image editing.
          properties:
            prompt:
              type: string
              description: Generation or editing prompt.
              minLength: 1
              example: A cinematic product photo on a clean studio background
            image_urls:
              type: array
              items:
                type: string
                format: uri
              minItems: 1
              maxItems: 1
              description: >-
                Optional source image URL for image-to-image editing. Only one
                image is supported.
              example:
                - https://example.com/source-image.png
            size:
              type: string
              description: >-
                Output image size for text-to-image generation. Use 1:1 for
                standard square output and 1:1 HD for high-definition square
                output. Custom WIDTHxHEIGHT values are supported.
              oneOf:
                - enum:
                    - '1:1'
                    - 1:1 HD
                    - '4:3'
                    - '3:4'
                    - '16:9'
                    - '9:16'
                - pattern: ^\d+x\d+$
              default: '1:1'
              example: '4:3'
            'n':
              type: integer
              description: Number of output images.
              default: 1
              example: 1
            output_format:
              type: string
              description: Output image format.
              enum:
                - jpeg
                - png
              default: png
              example: png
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
              example: '2026-06-26T10:30:00'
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