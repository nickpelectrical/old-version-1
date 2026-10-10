> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# VEO 3.1 Official Video Generation

> Official VEO 3.1 video generation with duration, audio control, and image-guided modes

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# VEO 3.1 Official Video Generation

Generate VEO 3.1 videos through PoYo's official model family. The generation models support text-to-video, image-to-video, first/last-frame video, and `generation_type` driven three-image generation depending on the selected model.

## Available Models

* **veo3.1-fast-official** - Fast official generation with 4, 6, or 8 second duration options
* **veo3.1-lite-official** - Lightweight official generation with lower per-second pricing
* **veo3.1-quality-official** - Higher-quality official generation with 4K support

## Input Modes

### Generation Models

* No `image_urls`: text-to-video
* One image: image-to-video
* Two images: first/last-frame video; `veo3.1-lite-official` supports this mode at 8 seconds only
* Three images: `generation_type: "reference"`, fixed at 8 seconds
* `veo3.1-lite-official` supports at most two images and does not support `generation_type: "reference"`

## Parameters

* **prompt**: required text prompt
* **image\_urls**: optional image URL array for generation models
* **generation\_type**: optional `frame` or `reference`; if omitted, PoYo infers the mode from `image_urls`; two images on `veo3.1-lite-official` still require `duration: 8`
* **duration**: generation models support `4`, `6`, or `8`; `generation_type: "reference"` with three `image_urls` supports `8` only; `veo3.1-lite-official` with two `image_urls` supports `8` only; `veo3.1-lite-official` with `resolution: "1080p"` supports `8` only
* **aspect\_ratio**: `16:9` or `9:16`; `auto` is also supported for image-to-video and first/last-frame generation
* **resolution**: `720p`, `1080p`, or `4k` where supported; `veo3.1-lite-official` does not support `4k`
* **sound**: `true` by default; set `false` for silent output

## Pricing

Pricing is charged per generated second and varies by model, resolution, and whether audio is generated. See the model page for the current credit table.


## OpenAPI

````yaml api-manual/video-series/veo-3-1-official.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - VEO 3.1 Official API
  description: >-
    Official VEO 3.1 video generation with duration, audio control, and
    image-guided modes.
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
        - VEO 3.1 Official
      summary: Submit VEO 3.1 Official Video Task
      description: >-
        Submit a VEO 3.1 official generation task. Generation models support
        text, image, first/last-frame, and generation_type driven three-image
        generation depending on the selected model.
      operationId: submitVEO31OfficialTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              fast:
                summary: Fast official generation
                value:
                  model: veo3.1-fast-official
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A cinematic close-up of a paper boat drifting through a
                      neon-lit canal
                    duration: 6
                    aspect_ratio: '16:9'
                    resolution: 1080p
                    sound: true
              lite-image:
                summary: Lite official image-to-video
                value:
                  model: veo3.1-lite-official
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: The product rotates slowly on a clean studio table
                    duration: 8
                    aspect_ratio: auto
                    resolution: 720p
                    sound: false
                    image_urls:
                      - https://example.com/product-start.jpg
              quality-reference:
                summary: Quality official generation_type reference
                value:
                  model: veo3.1-quality-official
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A premium fashion campaign with consistent subject
                      appearance
                    duration: 8
                    aspect_ratio: '9:16'
                    resolution: 4k
                    sound: true
                    generation_type: reference
                    image_urls:
                      - https://example.com/reference-1.jpg
                      - https://example.com/reference-2.jpg
                      - https://example.com/reference-3.jpg
              lite-frame:
                summary: Lite official first/last-frame generation
                value:
                  model: veo3.1-lite-official
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      The first frame shows a runner at the starting line, then
                      the video transitions naturally to the runner crossing the
                      finish line.
                    duration: 8
                    aspect_ratio: auto
                    resolution: 720p
                    sound: true
                    generation_type: frame
                    image_urls:
                      - https://example.com/first-frame.jpg
                      - https://example.com/last-frame.jpg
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
        '401':
          description: Unauthorized - Invalid API key
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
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
          description: VEO 3.1 official model identifier
          enum:
            - veo3.1-fast-official
            - veo3.1-lite-official
            - veo3.1-quality-official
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
              example: A cinematic video scene
            image_urls:
              type: array
              items:
                type: string
                format: uri
              maxItems: 3
              description: >-
                Image URLs for generation models.


                - 1 image: image-to-video.


                - 2 images: first/last-frame video. For `veo3.1-lite-official`,
                this mode supports duration 8 only.


                - 3 images: `generation_type: "reference"` on supported models.
                This mode supports duration 8 only.


                - `veo3.1-lite-official` supports at most 2 images.
              example: []
            generation_type:
              type: string
              description: >-
                Optional generation type for image-guided generation.


                - `frame`: requires exactly 2 `image_urls`. For
                `veo3.1-lite-official`, `duration` must be 8.


                - `reference`: requires exactly 3 `image_urls` and is not
                supported by `veo3.1-lite-official`.


                If omitted, PoYo infers the mode from the number of
                `image_urls`; two images on `veo3.1-lite-official` still require
                `duration: 8`.
              enum:
                - frame
                - reference
              example: frame
            duration:
              type: integer
              description: >-
                Generation duration in seconds.


                - Generation models support 4, 6, or 8 seconds.


                - `generation_type: "reference"` with three `image_urls`
                supports 8 seconds only.


                - `veo3.1-lite-official` with two `image_urls` supports 8
                seconds only, even when `generation_type` is omitted.


                - `veo3.1-lite-official` with `resolution: "1080p"` supports 8
                seconds only.
              example: 8
            aspect_ratio:
              type: string
              description: >-
                Video aspect ratio. `auto` is supported for image-to-video and
                first/last-frame generation.
              enum:
                - auto
                - '16:9'
                - '9:16'
              example: '16:9'
            resolution:
              type: string
              description: >-
                Output resolution. 4K is available on supported generation
                models.
              enum:
                - 720p
                - 1080p
                - 4k
              default: 720p
              example: 1080p
            sound:
              type: boolean
              description: Whether to generate audio with the video. Default is `true`.
              default: true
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
            status:
              type: string
              enum:
                - not_started
              example: not_started
            created_time:
              type: string
              format: date-time
              example: '2026-05-18T10:30:00'
    ErrorResponse:
      type: object
      required:
        - code
        - error
      properties:
        code:
          type: integer
          example: 400
        error:
          type: object
          required:
            - message
            - type
          properties:
            message:
              type: string
              example: Invalid request parameters
            type:
              type: string
              example: invalid_request_error
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: API Key
      description: |-
        All API endpoints require Bearer Token authentication.

        Use the header:

        ```
        Authorization: Bearer PoYo_API_KEY
        ```

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.