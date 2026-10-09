> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Kling 3.0 Video Generation

> Next-generation video generation with standard and pro resolution

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

## Available Models

* **kling-3.0/standard** - HD resolution (\~720p/1K)
* **kling-3.0/pro** - Full HD resolution (1080p/2K), sharper and more detailed output

## Key Features

* **Native Audio**: Controlled by `input.sound`. Set `true` to enable sound effects and `false` to disable them. When `multi_shots` is `true`, `sound` must be `true`
* **Flexible Duration**: 3 to 15 seconds
* **Aspect Ratios**: 1:1 (square), 16:9 (landscape), and 9:16 (portrait)
* **Modes**: Text-to-video and image-to-video (start and end frames)
* **Multi-Shot**: Multi-shot storytelling with per-shot prompts and durations
* **Element References**: Define reusable elements (via images or video) and reference them in prompts using `@element_name` syntax. `image_urls` is required when using element references


## OpenAPI

````yaml api-manual/video-series/kling-3-0.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Kling 3.0 API
  description: Next-generation Video Generation with Kling 3.0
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
        - Kling 3.0
      summary: Submit Kling 3.0 Video Generation Task
      description: >-
        Generate high-quality videos using Kling 3.0 with standard and pro
        resolution options
      operationId: submitKling30Task
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              kling-3.0/standard:
                summary: Kling 3.0 Standard - Text to Video
                value:
                  model: kling-3.0/standard
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A chef carefully plating a gourmet dish in a modern
                      kitchen, steam rising from the food under warm lighting
                    multi_shots: false
                    duration: 5
                    sound: true
                    aspect_ratio: '16:9'
              kling-3.0/pro:
                summary: Kling 3.0 Pro - Text to Video
                value:
                  model: kling-3.0/pro
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A vintage train traveling through a misty valley at dawn,
                      golden light breaking through the clouds above rolling
                      green hills
                    multi_shots: false
                    duration: 10
                    sound: true
                    aspect_ratio: '16:9'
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
            Kling 3.0 model identifier. Use `kling-3.0/standard` for HD
            resolution (~720p/1K) or `kling-3.0/pro` for Full HD resolution
            (1080p/2K) with sharper and more detailed output
          enum:
            - kling-3.0/standard
            - kling-3.0/pro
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
                Array of image URLs. For single shot mode (multi_shots: false),
                provide start and end frame URLs. For multi-shot mode
                (multi_shots: true), provide only the start frame URL.
                **Required** when `kling_elements` is provided
              example:
                - https://example.com/start-frame.png
            prompt:
              type: string
              description: >-
                Video generation prompt. Required when multi_shots is false. You
                can reference elements using @element_name syntax (e.g.,
                @element_dog)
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
                multi_shots is true. Each object contains a prompt and duration.
                Total duration of all shots cannot exceed 15 seconds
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
                Video duration in seconds. For single shot mode, duration can be
                3-15 seconds. For multi-shot mode, duration is the total
                duration of all shots
              minimum: 3
              maximum: 15
              example: 5
            multi_shots:
              type: boolean
              description: >-
                Enable multi-shot mode. When true, use multi_prompt array
                instead of prompt. When false, use prompt string. Default is
                false
              default: false
              example: false
            sound:
              type: boolean
              description: >-
                Whether to enable sound effects. true enables sound effects,
                false disables them. When multi_shots is true, this field must
                be true.
              default: true
              example: true
            kling_elements:
              type: array
              items:
                type: object
                required:
                  - name
                properties:
                  name:
                    type: string
                    description: Element name used in @element_name references
                  description:
                    type: string
                    description: Element description
                  element_input_urls:
                    type: array
                    items:
                      type: string
                      format: uri
                    description: Array of 2-4 image URLs (JPG/PNG, max 10MB each)
                  element_input_video_urls:
                    type: array
                    items:
                      type: string
                      format: uri
                    description: Array with 1 video URL (MP4/MOV, max 50MB)
              description: >-
                Array of element objects that can be referenced in prompts using
                @element_name syntax. Elements can be defined using images (2-4
                images) or a single video. When provided, `image_urls` is
                required
              example:
                - name: element_robot
                  description: robot character
                  element_input_urls:
                    - https://example.com/robot-front.jpeg
                    - https://example.com/robot-side.png
                - name: element_dancer
                  description: dancer reference motion
                  element_input_video_urls:
                    - https://example.com/dancer-motion.mp4
            aspect_ratio:
              type: string
              description: >-
                Video aspect ratio. When the input does not contain reference
                images (image_urls), the default is 1:1 if the aspect_ratio
                parameter is not passed; when the input contains the first frame
                image, the aspect_ratio parameter will be ignored, and the
                output will use the aspect ratio of the first frame image
              enum:
                - '1:1'
                - '16:9'
                - '9:16'
              example: '1:1'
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