> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Grok Imagine Image Quality Generation

> High-quality image generation and editing with Grok Imagine Image Quality

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Grok Imagine Image Quality Generation

Generate high-quality images using `grok-imagine-image-quality`. The same model supports text-to-image generation and image editing.

When `input.image_urls` is empty or omitted, PoYo creates images from the prompt. When `input.image_urls` has one or more images, PoYo uses those images as references for editing. Use `input.n` to set the number of output images.

Billing is image-based. The final cost depends on the requested output image count, resolution, and the number of input images.

## Available Models

* **grok-imagine-image-quality** - High-quality text-to-image and image editing


## OpenAPI

````yaml api-manual/image-series/grok-imagine-image-quality.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Grok Imagine Image Quality API
  description: >-
    High-quality Grok Imagine Image generation with text-to-image and image
    editing support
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
        - Grok Imagine Image Quality
      summary: Submit Grok Imagine Image Quality Task
      description: >-
        Generate or edit images with Grok Imagine Image Quality. When
        input.image_urls is provided, PoYo uses those images as references for
        editing; otherwise it creates images from the prompt.
      operationId: submitGrokImagineImageQualityTask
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
                  model: grok-imagine-image-quality
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A premium product photo of a matte black smart speaker on
                      a marble table, soft studio lighting
                    aspect_ratio: '1:1'
                    resolution: 1K
                    'n': 1
              image-edit:
                summary: Image editing with reference images
                value:
                  model: grok-imagine-image-quality
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      Replace the background with a warm modern studio and keep
                      the product shape unchanged
                    image_urls:
                      - https://example.com/source-image.png
                    aspect_ratio: '1:1'
                    resolution: 2K
                    'n': 1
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
          description: Grok Imagine Image Quality model identifier
          enum:
            - grok-imagine-image-quality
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
            Input parameters. If image_urls is provided, PoYo uses those images
            as references for editing; otherwise it creates images from the
            prompt.
          properties:
            prompt:
              type: string
              description: Generation or editing prompt
              example: A cinematic product photo on a clean studio background
            image_urls:
              type: array
              items:
                type: string
                format: uri
              maxItems: 3
              description: >-
                Optional reference image URLs. Provide one or more images for
                image editing.
              example:
                - https://example.com/source-image.png
            'n':
              type: integer
              minimum: 1
              description: Number of output images.
              default: 1
              example: 1
            aspect_ratio:
              type: string
              description: Output aspect ratio
              enum:
                - '1:1'
                - '2:3'
                - '3:2'
                - '9:16'
                - '16:9'
              default: '1:1'
              example: '1:1'
            resolution:
              type: string
              description: Output image resolution tier
              enum:
                - 1K
                - 2K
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