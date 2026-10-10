> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Kling O3 Video Generation

> Next-generation video generation with Kling O3 standard and pro

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

## Available Models

* **kling-o3/standard** - Standard quality tier
* **kling-o3/pro** - Higher-quality pro tier

## Key Features

* **Three Modes**: Supports text-to-video, image-to-video, and reference-to-video
* **Reference Images**: Use `reference_image_urls` to enter reference-to-video mode, with up to 4 reference images
* **Image Anchors**: `image_urls` supports up to 2 images. In image mode they map to the main image and optional end frame; in reference mode they act as optional start and end anchors
* **Aspect Ratios**: `1:1`, `16:9`, and `9:16` are supported for text-to-video and reference-to-video. `aspect_ratio` is ignored in image-to-video
* **Multi-Shot**: Multi-shot storytelling with per-shot prompts and durations. When `multi_shots` is `true`, `multi_prompt` is required and `sound` must be `true`
* **Kling Elements**: `kling_elements` is only available in reference-to-video and is forwarded to the upstream `elements` field
* **Credits**: `kling-o3/standard` costs 10 credits/s without audio or 13 credits/s with audio. `kling-o3/pro` costs 13 credits/s without audio or 16 credits/s with audio


## OpenAPI

````yaml api-manual/video-series/kling-o3.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Kling O3 API
  description: Next-generation video generation with Kling O3 standard and pro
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
        - Kling O3
      summary: Submit Kling O3 Video Generation Task
      description: >-
        Generate videos using Kling O3 standard and pro across text-to-video,
        image-to-video, and reference-to-video modes
      operationId: submitKlingO3Task
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              kling-o3-standard-text:
                summary: Kling O3 Standard - Text to Video
                value:
                  model: kling-o3/standard
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A chef carefully plating a gourmet dish in a modern
                      kitchen, steam rising from the food under warm lighting
                    multi_shots: false
                    duration: 5
                    sound: true
                    aspect_ratio: '16:9'
              kling-o3-pro-image:
                summary: Kling O3 Pro - Image to Video
                value:
                  model: kling-o3/pro
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A cinematic push-in shot of the lighthouse as waves crash
                      against the cliff under storm clouds
                    image_urls:
                      - https://example.com/start-frame.png
                      - https://example.com/end-frame.png
                    multi_shots: false
                    duration: 10
                    sound: true
              kling-o3-standard-reference:
                summary: Kling O3 Standard - Reference to Video
                value:
                  model: kling-o3/standard
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A fashion portrait comes to life as the model turns toward
                      the camera and walks through a minimalist studio
                    image_urls:
                      - https://example.com/start-frame.png
                      - https://example.com/end-frame.png
                    reference_image_urls:
                      - https://example.com/reference-1.png
                      - https://example.com/reference-2.png
                    multi_shots: false
                    duration: 5
                    sound: true
                    aspect_ratio: '1:1'
                    kling_elements:
                      - name: element_model
                        description: main model styling reference
                        element_input_urls:
                          - https://example.com/model-detail-1.png
                          - https://example.com/model-detail-2.png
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
          description: >-
            Kling O3 model identifier. Use `kling-o3/standard` for the standard
            tier or `kling-o3/pro` for the higher-quality pro tier
          enum:
            - kling-o3/standard
            - kling-o3/pro
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - duration
            - multi_shots
            - sound
          description: Input parameters for generation
          properties:
            image_urls:
              type: array
              items:
                type: string
                format: uri
              description: >-
                Primary image URLs, up to 2 items. In `image-to-video`,
                `image_urls[0]` is sent as `image_url` and `image_urls[1]` is
                sent as `end_image_url`. In `reference-to-video`,
                `image_urls[0]` and `image_urls[1]` are used as optional
                `start_image_url` and `end_image_url` anchors
              example:
                - https://example.com/start-frame.png
            reference_image_urls:
              type: array
              items:
                type: string
                format: uri
              description: >-
                Reference image URLs for `reference-to-video`, up to 4 items.
                When this field is provided, the request is routed to
                `reference-to-video`
              example:
                - https://example.com/reference-1.png
                - https://example.com/reference-2.png
            prompt:
              type: string
              description: Video generation prompt. Required when `multi_shots` is false
              maxLength: 2500
              example: >-
                A street musician playing violin on a rainy evening, reflections
                shimmering on wet cobblestones
            multi_prompt:
              type: array
              items:
                type: object
                required:
                  - prompt
                  - duration
                properties:
                  prompt:
                    type: string
                    description: Prompt text for this shot
                    maxLength: 2500
                  duration:
                    type: integer
                    description: Duration in seconds for this shot (1-12)
                    minimum: 1
                    maximum: 12
              description: >-
                Array of prompt objects for multi-shot mode. Required when
                `multi_shots` is true. Total duration of all shots must be
                between 3 and 15 seconds
              example:
                - prompt: >-
                    A surfer paddling out into the ocean as waves build on the
                    horizon
                  duration: 4
                - prompt: >-
                    The surfer catches a massive wave and rides it toward the
                    shore at sunset
                  duration: 5
            duration:
              type: integer
              description: >-
                Video duration in seconds. Valid range is 3-15 seconds. In
                multi-shot mode, this is the total duration of all shots
              minimum: 3
              maximum: 15
              example: 5
            multi_shots:
              type: boolean
              description: >-
                Enable multi-shot mode. When true, use `multi_prompt` instead of
                `prompt`. Default is false
              default: false
              example: false
            sound:
              type: boolean
              description: >-
                Whether to generate audio. This field is required. When
                `multi_shots` is true, this field must be true
              example: true
            aspect_ratio:
              type: string
              description: >-
                Video aspect ratio. Supported in `text-to-video` and
                `reference-to-video`. This field is ignored in `image-to-video`
              enum:
                - '1:1'
                - '16:9'
                - '9:16'
              example: '16:9'
            kling_elements:
              type: array
              items:
                type: object
                required:
                  - name
                properties:
                  name:
                    type: string
                    description: Element name used in prompt references
                  description:
                    type: string
                    description: Element description
                  element_input_urls:
                    type: array
                    items:
                      type: string
                      format: uri
                    description: Reference image URLs for this element
                  element_input_video_urls:
                    type: array
                    items:
                      type: string
                      format: uri
                    description: Reference video URLs for this element
              description: >-
                Optional Kling element definitions. Only allowed in
                `reference-to-video`, where they are passed through to the
                upstream `elements` field
              example:
                - name: element_model
                  description: main model styling reference
                  element_input_urls:
                    - https://example.com/model-detail-1.png
                    - https://example.com/model-detail-2.png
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