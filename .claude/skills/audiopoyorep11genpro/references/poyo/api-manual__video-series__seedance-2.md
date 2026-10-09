> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Seedance 2 Video Generation

> Video generation with Seedance 2 and Seedance 2 Fast

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

## Available Models

* **seedance-2** - Standard Seedance 2 video generation model
* **seedance-2-fast** - Faster, lower-cost Seedance 2 variant

## Key Features

* **Text-to-Video**: Generate videos directly from prompt text
* **First and Last Frame Control**: Use up to 2 images as the first and last frame
* **Multimodal Reference**: Guide generation with reference images, videos, and audio
* **Optional Audio**: Request generated audio together with the video

## Variant Notes

* `seedance-2` is the default standard-quality variant
* `seedance-2` supports `480p`, `720p`, `1080p`, and `4k`
* `seedance-2-fast` uses the same input schema but is optimized for lower latency and lower credit cost, and supports `480p` and `720p` only

## Important Notes

* `prompt` must be between 3 and 20,000 characters.
* `image_urls` is used for image-to-video mode and supports up to 2 images only:
  index `0` maps to the starting frame and index `1` maps to the optional ending frame.
* `image_urls` supports JPG, JPEG, PNG, WebP, GIF, and AVIF images. Each image should be publicly accessible and up to 30 MB.
* `image_urls` and any `reference_*_urls` fields are mutually exclusive and cannot be used together in the same request.
* `reference_image_urls` is used for reference-to-video mode and supports up to 9 images. Supported formats are JPG, JPEG, PNG, and WebP, with each image up to 30 MB.
* `reference_video_urls` supports up to 3 MP4 or MOV files. The combined reference video duration should be 2 to 15 seconds total, total video size should be under 50 MB, and each video should be 480p to 720p.
* `reference_audio_urls` supports up to 3 MP3 or WAV files. The combined reference audio duration should not exceed 15 seconds, and each audio file should be up to 15 MB. Audio references require at least one reference image or reference video.
* For reference-to-video mode, the total number of files across `reference_image_urls`, `reference_video_urls`, and `reference_audio_urls` must not exceed 12.
* Reference assets can be mentioned in the prompt by order, such as `@Image1`, `@Video1`, and `@Audio1`.
* `aspect_ratio` is optional. When provided, supported values are `auto`, `21:9`, `16:9`, `4:3`, `1:1`, `3:4`, `9:16`.
* `duration` supports integer values from `4` to `15`.
* `resolution` supports `1080p` and `4k` only for `seedance-2`. `seedance-2-fast` remains limited to `480p` and `720p`.
* All remote URLs should be publicly accessible and directly downloadable.

## Credits Reference

* Credits are calculated based on video duration and selected resolution.
* If `reference_video_urls` is provided, the final credit cost may differ from requests without video references.


## OpenAPI

````yaml api-manual/video-series/seedance-2.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Seedance 2 API
  description: Video generation with Seedance 2 and Seedance 2 Fast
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
        - Seedance 2
      summary: Submit Seedance 2 Video Generation Task
      description: >-
        Generate videos using Seedance 2 or Seedance 2 Fast with text-to-video,
        first and last frame, and multimodal reference workflows.
      operationId: submitSeedance2Task
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              seedance-2-text-to-video:
                summary: Seedance 2 Text-to-Video
                value:
                  model: seedance-2
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A cinematic drone shot flying over a neon city after rain,
                      reflections shimmering on the streets
                    aspect_ratio: '16:9'
                    resolution: 4k
                    duration: 5
                    generate_audio: true
              seedance-2-fast-text-to-video:
                summary: Seedance 2 Fast Text-to-Video
                value:
                  model: seedance-2-fast
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A fast-paced tracking shot through a cyberpunk alley with
                      glowing signs and drifting mist
                    aspect_ratio: '16:9'
                    resolution: 720p
                    duration: 5
                    generate_audio: true
              seedance-2-first-last-frame:
                summary: Seedance 2 First and Last Frame
                value:
                  model: seedance-2
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A smooth transition from sunrise to golden afternoon over
                      a mountain lake
                    image_urls:
                      - https://example.com/first-frame.jpg
                      - https://example.com/last-frame.jpg
                    aspect_ratio: '16:9'
                    resolution: 720p
                    duration: 10
                    generate_audio: false
              seedance-2-fast-multimodal-reference:
                summary: Seedance 2 Fast Multimodal Reference-to-Video
                value:
                  model: seedance-2-fast
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A stylish fashion short with energetic pacing, matching
                      the movement rhythm of the reference clip
                    reference_image_urls:
                      - https://example.com/reference-image.jpg
                    reference_video_urls:
                      - https://example.com/reference-video.mp4
                    reference_audio_urls:
                      - https://example.com/reference-audio.mp3
                    aspect_ratio: '9:16'
                    resolution: 720p
                    duration: 5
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
          description: >-
            Seedance 2 model identifier. Use `seedance-2` for the standard
            variant or `seedance-2-fast` for faster, lower-cost generation.
          enum:
            - seedance-2
            - seedance-2-fast
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - prompt
            - resolution
            - duration
          description: Input parameters for generation
          properties:
            prompt:
              type: string
              description: >-
                Text prompt describing the target video. Must be between 3 and
                20,000 characters.
              minLength: 3
              maxLength: 20000
              example: A cinematic drone shot flying over a neon city after rain
            image_urls:
              type: array
              items:
                type: string
                format: uri
              maxItems: 2
              description: >-
                Optional first and last frame images for image-to-video mode.
                Provide 1 or 2 publicly accessible image URLs. Index 0 is mapped
                to the starting frame and index 1 is mapped to the optional
                ending frame. Supported image formats are JPG, JPEG, PNG, WebP,
                GIF, and AVIF; each image should be up to 30 MB. Cannot be used
                together with any reference_*_urls fields.
              example:
                - https://example.com/first-frame.jpg
                - https://example.com/last-frame.jpg
            reference_image_urls:
              type: array
              items:
                type: string
                format: uri
              maxItems: 9
              description: >-
                Optional reference image URLs for multimodal reference-to-video
                mode. Supports up to 9 publicly accessible images. Supported
                image formats are JPG, JPEG, PNG, and WebP; each image should be
                up to 30 MB. You can reference images in the prompt by order,
                such as @Image1 or @Image2. Cannot be used together with
                image_urls.
              example:
                - https://example.com/reference-image.jpg
            reference_video_urls:
              type: array
              items:
                type: string
                format: uri
              maxItems: 3
              description: >-
                Optional reference video URLs for multimodal reference-to-video
                mode. Supports up to 3 publicly accessible MP4 or MOV files. The
                combined reference video duration should be 2 to 15 seconds
                total, total video size should be under 50 MB, and each video
                should be 480p to 720p. You can reference videos in the prompt
                by order, such as @Video1 or @Video2. Cannot be used together
                with image_urls.
              example:
                - https://example.com/reference-video.mp4
            reference_audio_urls:
              type: array
              items:
                type: string
                format: uri
              maxItems: 3
              description: >-
                Optional reference audio URLs for multimodal reference-to-video
                mode. Supports up to 3 publicly accessible MP3 or WAV files. The
                combined reference audio duration should not exceed 15 seconds,
                and each file should be up to 15 MB. Audio references require at
                least one reference image or reference video. You can reference
                audio files in the prompt by order, such as @Audio1 or @Audio2.
                Cannot be used together with image_urls.
              example:
                - https://example.com/reference-audio.mp3
            generate_audio:
              type: boolean
              description: Whether to generate an audio track.
              example: true
            resolution:
              type: string
              description: >-
                Output resolution. `seedance-2` supports `480p`, `720p`,
                `1080p`, and `4k`. `seedance-2-fast` supports `480p` and `720p`
                only.
              enum:
                - 480p
                - 720p
                - 1080p
                - 4k
              example: 4k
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
                to 15.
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
              example: '2026-04-04T10:30:00'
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