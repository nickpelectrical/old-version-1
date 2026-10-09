> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Seedance 1.0 Pro Video Generation

> High-quality video generation with Seedance 1.0 Pro

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Seedance 1.0 Pro Video Generation

Generate high-quality videos using Seedance 1.0 Pro by ByteDance. Supports both text-to-video and image-to-video generation with flexible duration and resolution options.

## Available Model

* **seedance-1.0-pro** - Video generation with text-to-video and image-to-video support, plus 3x faster rendering

## Key Features

* **Flexible Modes**: Text-to-video and image-to-video
* **Multiple Resolutions**: 720p and 1080p support
* **Duration Options**: 5 or 10 seconds
* **Fast Rendering**: 3x faster than the standard Pro version


## OpenAPI

````yaml api-manual/video-series/seedance-1.0-pro.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Seedance 1.0 Pro API
  description: High-quality Video Generation with Seedance 1.0 Pro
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
        - Seedance 1.0 Pro
      summary: Submit Seedance 1.0 Pro Video Generation Task
      description: >-
        Generate high-quality videos using Seedance 1.0 Pro with text-to-video
        and image-to-video support
      operationId: submitSeedance10ProTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              text-to-video:
                summary: Seedance 1.0 Pro Text-to-Video
                value:
                  model: seedance-1.0-pro
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: slow zoom over a glowing mountain temple at dawn
                    resolution: 720p
                    duration: 5
              image-to-video:
                summary: Seedance 1.0 Pro Image-to-Video
                value:
                  model: seedance-1.0-pro
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: slow zoom, sunset glow
                    image_urls:
                      - https://example.com/image.jpg
                    resolution: 720p
                    duration: 5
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
      properties:
        model:
          type: string
          description: Seedance 1.0 Pro model identifier
          enum:
            - seedance-1.0-pro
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
              description: Generation prompt describing the desired video animation
              maxLength: 10000
              example: slow zoom, sunset glow
            image_urls:
              type: array
              items:
                type: string
                format: uri
              maxItems: 1
              description: >-
                Reference image URL for image-to-video generation (required for
                image-to-video)
              example:
                - https://example.com/image.jpg
            resolution:
              type: string
              description: Output video resolution
              enum:
                - 720p
                - 1080p
              example: 720p
            duration:
              type: integer
              description: Video duration in seconds
              enum:
                - 5
                - 10
              example: 5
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