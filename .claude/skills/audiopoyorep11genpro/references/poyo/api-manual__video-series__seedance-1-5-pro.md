> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Seedance 1.5 Pro Video Generation

> High-quality video generation with Seedance 1.5 Pro

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Seedance 1.5 Pro Video Generation

Generate high-quality videos using Seedance 1.5 Pro by ByteDance. Supports both text-to-video and image-to-video workflows, with control over aspect ratio, resolution, duration, and optional audio generation.

## Available Model

* **seedance-1.5-pro** - Video generation with text-to-video and image-to-video support

## Key Features

* **Flexible Modes**: Text-to-video and image-to-video
* **Aspect Ratio Control**: Flexible output aspect ratios
* **Resolution Control**: Standard (480p), High (720p), or Ultra (1080p)
* **Duration Control**: Set duration in seconds
* **Fixed Lens**: Lock the camera lens for steady framing
* **Audio Generation**: Optionally generate an audio track


## OpenAPI

````yaml api-manual/video-series/seedance-1-5-pro.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Seedance 1.5 Pro API
  description: High-quality Video Generation with Seedance 1.5 Pro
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
        - Seedance 1.5 Pro
      summary: Submit Seedance 1.5 Pro Video Generation Task
      description: >-
        Generate high-quality videos using Seedance 1.5 Pro with text-to-video
        and image-to-video support
      operationId: submitSeedance15ProTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              text-to-video:
                summary: Seedance 1.5 Pro Text-to-Video
                value:
                  model: seedance-1.5-pro
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      slow zoom over a futuristic city at sunset, cinematic
                      lighting
                    aspect_ratio: '16:9'
                    resolution: 720p
                    duration: 4
                    fixed_lens: false
                    generate_audio: true
              image-to-video:
                summary: Seedance 1.5 Pro Image-to-Video
                value:
                  model: seedance-1.5-pro
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: slow zoom, sunset glow
                    image_urls:
                      - https://example.com/image.jpg
                    aspect_ratio: '16:9'
                    resolution: 720p
                    duration: 4
                    fixed_lens: false
                    generate_audio: true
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
          description: Seedance 1.5 Pro model identifier
          enum:
            - seedance-1.5-pro
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - prompt
            - aspect_ratio
            - duration
          description: Input parameters for generation
          properties:
            prompt:
              type: string
              description: Enter video description. Must be between 3 and 2,500 characters.
              minLength: 3
              maxLength: 2500
              example: slow zoom, sunset glow
            image_urls:
              type: array
              items:
                type: string
                format: uri
              maxItems: 2
              description: >-
                Reference image URLs for image-to-video generation (1st image as
                the first frame, 2nd image as the last frame). File URL after
                upload, not file content; Accepted types: image/jpeg, image/png,
                image/webp; Max size: 10.0MB
              example:
                - https://example.com/first-frame.jpg
                - https://example.com/last-frame.jpg
            aspect_ratio:
              type: string
              description: Select the frame dimensions.
              enum:
                - '1:1'
                - '21:9'
                - '4:3'
                - '3:4'
                - '16:9'
                - '9:16'
              example: '1:1'
            resolution:
              type: string
              description: Standard (480p) / High (720p) / Ultra (1080p)
              enum:
                - 480p
                - 720p
                - 1080p
              example: 720p
            duration:
              type: integer
              description: Video duration in seconds
              enum:
                - 4
                - 8
                - 12
              example: 4
            fixed_lens:
              type: boolean
              description: Whether to keep the camera lens fixed
              example: false
            generate_audio:
              type: boolean
              description: Whether to generate an audio track
              example: true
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