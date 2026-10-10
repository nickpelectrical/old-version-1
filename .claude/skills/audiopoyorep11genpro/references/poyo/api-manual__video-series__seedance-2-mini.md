> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Seedance 2 Mini Video Generation

> Fast video generation with Seedance 2 Mini

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

## Available Model

* **seedance-2-mini** - Fast Seedance 2 Mini video generation

## Key Features

* **Text-to-Video**: Generate videos directly from prompt text
* **First and Last Frame Control**: Use up to 2 images as the first and last frame
* **Reference-to-Video**: Guide generation with reference images, videos, and audio
* **Optional Audio**: Request generated audio together with the video

## Important Notes

* `prompt` is required.
* `duration` supports integer values from `4` to `15`.
* `resolution` supports `480p` and `720p`.
* `aspect_ratio` is optional. Supported values are `auto`, `21:9`, `16:9`, `4:3`, `1:1`, `3:4`, `9:16`.
* `image_urls` and any `reference_*_urls` fields are mutually exclusive.
* `reference_image_urls` supports up to 9 images.
* `reference_video_urls` supports up to 3 videos.
* `reference_audio_urls` supports up to 3 audio files and requires at least one reference image or reference video.
* The total number of reference files across image, video, and audio references must not exceed 12.
* Usage is billed by generated video duration.
* All remote URLs should be publicly accessible and directly downloadable.


## OpenAPI

````yaml api-manual/video-series/seedance-2-mini.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Seedance 2 Mini API
  description: Fast video generation with Seedance 2 Mini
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
        - Seedance 2 Mini
      summary: Submit Seedance 2 Mini Video Generation Task
      description: >-
        Generate videos using Seedance 2 Mini with text-to-video, first and last
        frame, and reference-to-video workflows.
      operationId: submitSeedance2MiniTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              text-to-video:
                summary: Text to video
                value:
                  model: seedance-2-mini
                  input:
                    prompt: >-
                      Camera follows a man in black sprinting through a crowded
                      street, a group chasing close behind. The shot cuts to a
                      side tracking angle as he panics and crashes into a
                      roadside fruit stall, scrambles to his feet, and keeps
                      running. Sounds of a frantic crowd.
                    aspect_ratio: auto
                    resolution: 720p
                    duration: 8
                    generate_audio: true
              image-to-video:
                summary: Image to video
                value:
                  model: seedance-2-mini
                  input:
                    prompt: >-
                      Begin with a clean studio product shot of pastel ice cream
                      cones on a white surface, then transition into a warm
                      coral studio setup where a person adjusts the umbrella
                      beside a table. Keep the soft commercial lighting, playful
                      pastel color palette, and smooth camera movement.
                    image_urls:
                      - >-
                        https://storage.poyo.ai/models/seedance-2-mini/examples/image-to-video-first-frame.jpg
                      - >-
                        https://storage.poyo.ai/models/seedance-2-mini/examples/image-to-video-last-frame.jpg
                    aspect_ratio: auto
                    resolution: 720p
                    duration: 8
                    generate_audio: true
              reference-to-video:
                summary: Reference to video
                value:
                  model: seedance-2-mini
                  input:
                    prompt: >-
                      Create a new cinematic chase scene that follows the
                      frantic street-running rhythm, fast camera cuts, and
                      physical action pacing of the reference video. Keep the
                      motion grounded and energetic, with crowd reactions and
                      quick directional changes.
                    reference_video_urls:
                      - >-
                        https://storage.poyo.ai/models/seedance-2-mini/examples/text-to-video-chase-output.mp4
                    aspect_ratio: auto
                    resolution: 720p
                    duration: 8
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
        - input
      properties:
        model:
          type: string
          description: Seedance 2 Mini model identifier
          enum:
            - seedance-2-mini
        callback_url:
          type: string
          format: uri
          description: >-
            Webhook callback URL for result notifications. Use a publicly
            reachable endpoint that you control.
        input:
          type: object
          required:
            - prompt
            - duration
          description: Input parameters for generation
          properties:
            prompt:
              type: string
              description: Text prompt describing the target video.
              minLength: 3
              maxLength: 20000
              example: >-
                Camera follows a man in black sprinting through a crowded
                street, a group chasing close behind. The shot cuts to a side
                tracking angle as he panics and crashes into a roadside fruit
                stall, scrambles to his feet, and keeps running. Sounds of a
                frantic crowd.
            image_urls:
              type: array
              items:
                type: string
                format: uri
              maxItems: 2
              description: >-
                Optional first and last frame images for image-to-video mode.
                Index 0 is the starting frame and index 1 is the optional ending
                frame. Cannot be used together with reference_*_urls fields.
              example:
                - >-
                  https://storage.poyo.ai/models/seedance-2-mini/examples/image-to-video-first-frame.jpg
                - >-
                  https://storage.poyo.ai/models/seedance-2-mini/examples/image-to-video-last-frame.jpg
            reference_image_urls:
              type: array
              items:
                type: string
                format: uri
              maxItems: 9
              description: >-
                Optional reference image URLs for reference-to-video mode.
                Cannot be used together with image_urls.
              example:
                - >-
                  https://storage.poyo.ai/models/seedance-2-mini/examples/image-to-video-first-frame.jpg
            reference_video_urls:
              type: array
              items:
                type: string
                format: uri
              maxItems: 3
              description: >-
                Reference videos to guide video generation. Refer to them in the
                prompt as @Video1, @Video2, etc. Supported formats: MP4, MOV. Up
                to 3 videos, combined duration must be between 2 and 15 seconds,
                total size under 50 MB. Each video must be between ~480p
                (640x640) and ~720p (834x1112) in resolution.
              example:
                - >-
                  https://storage.poyo.ai/models/seedance-2-mini/examples/text-to-video-chase-output.mp4
            reference_audio_urls:
              type: array
              items:
                type: string
                format: uri
              maxItems: 3
              description: >-
                Reference audio to guide video generation. Refer to them in the
                prompt as @Audio1, @Audio2, etc. Supported formats: MP3, WAV. Up
                to 3 files, combined duration must not exceed 15 seconds. Max 15
                MB per file. If audio is provided, at least one reference image
                or video is required.
            generate_audio:
              type: boolean
              description: Whether to generate an audio track.
              example: true
            resolution:
              type: string
              description: Output resolution
              enum:
                - 480p
                - 720p
              default: 720p
              example: 720p
            aspect_ratio:
              type: string
              description: Optional output video aspect ratio.
              enum:
                - auto
                - '1:1'
                - '21:9'
                - '4:3'
                - '3:4'
                - '16:9'
                - '9:16'
              example: auto
            duration:
              type: integer
              description: >-
                Video duration in seconds. Supported values are integers from 4
                to 15. Usage is billed by generated video duration.
              minimum: 4
              maximum: 15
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
              example: '2026-06-25T10:30:00'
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