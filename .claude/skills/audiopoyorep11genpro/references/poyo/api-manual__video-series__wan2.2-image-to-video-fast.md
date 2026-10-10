> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Wan 2.2 Image-to-Video Fast

> Fast image-to-video generation with Alibaba Wan 2.2 Fast

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Wan 2.2 Image-to-Video Fast

`wan2.2-image-to-video-fast` animates one reference image, and optionally uses a second image as the last frame for stronger transition control.

## Available Model

* **wan2.2-image-to-video-fast** - Animate a reference image into a short video

## Key Parameters

* **Image URLs**: 1 required, up to 2 supported
* **Resolution**: `480p` or `720p`
* **Seed**: optional integer for reproducible outputs


## OpenAPI

````yaml api-manual/video-series/wan2.2-image-to-video-fast.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Wan 2.2 Image-to-Video Fast API
  description: Fast image-to-video generation with Alibaba Wan 2.2 Fast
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
        - Wan 2.2 Fast
      summary: Submit Wan 2.2 Image-to-Video Fast Task
      description: Animate one or two reference images with Wan 2.2 Fast
      operationId: submitWan22ImageToVideoFastTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              wan2.2-image-to-video-fast:
                summary: Wan 2.2 Image-to-Video Fast
                value:
                  model: wan2.2-image-to-video-fast
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A cinematic panda walking through neon rain in Shanghai at
                      night
                    image_urls:
                      - https://example.com/start-image.jpg
                    resolution: 480p
                    seed: 224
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
          description: Wan 2.2 Fast image-to-video model identifier
          enum:
            - wan2.2-image-to-video-fast
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - prompt
            - image_urls
          description: Input parameters for generation
          properties:
            prompt:
              type: string
              description: >-
                Text prompt for the motion and scene. Maximum length is 800
                characters; longer text is automatically truncated by the
                upstream model.
              maxLength: 800
              example: A cinematic video scene
            image_urls:
              type: array
              items:
                type: string
                format: uri
              minItems: 1
              maxItems: 2
              description: >-
                Reference image URLs. The first image is required; the optional
                second image is used as the last frame.
              example:
                - https://example.com/start-image.jpg
            resolution:
              type: string
              description: Output video resolution
              enum:
                - 480p
                - 720p
              default: 480p
              example: 480p
            seed:
              type: integer
              description: Optional random seed for reproducibility
              example: 224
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