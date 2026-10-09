> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Hailuo 03 Video Generation

> Generate 2K videos from text, keyframes, or multimodal references

<Tip>
  1. A successful submission returns a `task_id`. When `callback_url` is provided, the result is posted to that URL after the task finishes or fails.
  2. You can always retrieve the result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

## Capabilities

* **Text-to-Video**: Generate a video directly from a prompt.
* **Image-to-Video**: Provide one starting frame and an optional ending frame through `image_urls`.
* **Reference-to-Video**: Guide the result with reference images, videos, and audio.
* **2K Output**: The current output resolution is fixed at `2K`.

## Input Modes

* With no media input, the request uses text-to-video mode.
* `image_urls` selects image-to-video mode. It accepts one starting frame and an optional second ending frame.
* Any of `reference_image_urls`, `reference_video_urls`, or `reference_audio_urls` selects reference-to-video mode.
* `image_urls` cannot be combined with any `reference_*_urls` field.
* Reference images, videos, and audio can be combined in one reference-to-video request.
* Reference audio cannot be the only reference input. Include at least one reference image or reference video.

## Parameter Notes

* `prompt` is required and accepts up to 2,000 characters.
* `duration` accepts an integer from `5` through `15` seconds and defaults to `5`.
* `resolution` currently accepts only `2K`.
* Text-to-video supports `21:9`, `16:9`, `4:3`, `1:1`, `3:4`, and `9:16`. Its default is `16:9`.
* Reference-to-video supports the same fixed aspect ratios plus `adaptive`. Its default is `adaptive`.
* Image-to-video follows the aspect ratio of the first image, so `aspect_ratio` is not accepted in that mode.
* `reference_image_urls` accepts up to 9 images.
* `reference_video_urls` accepts up to 3 video clips. Each clip should be 2–15 seconds, with a combined duration of at most 15 seconds.
* `reference_audio_urls` accepts up to 3 audio clips. Each clip should be 2–15 seconds, with a combined duration of at most 15 seconds.
* Mention reference assets in the prompt by modality and order, such as `Image 1`, `Video 1`, and `Audio 1`.
* All media URLs must be publicly accessible and directly downloadable.

## Billing

Video generation is billed by duration. When reference videos are used, their input duration is also included in duration-based billing.


## OpenAPI

````yaml api-manual/video-series/hailuo-03.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Hailuo 03 API
  description: Generate 2K videos from text, keyframes, or multimodal references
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
        - Hailuo 03
      summary: Submit Hailuo 03 Task
      operationId: submitHailuo03Task
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              text-to-video:
                summary: Text to Video
                value:
                  model: hailuo-03
                  input:
                    prompt: A cinematic aerial view of a coastal city at sunrise
                    duration: 5
                    resolution: 2K
                    aspect_ratio: '16:9'
              image-to-video:
                summary: First and Last Frame
                value:
                  model: hailuo-03
                  input:
                    prompt: The camera glides forward as daylight turns into sunset
                    duration: 8
                    resolution: 2K
                    image_urls:
                      - https://storage.poyo.ai/examples/hailuo-03/start.jpg
                      - https://storage.poyo.ai/examples/hailuo-03/end.jpg
              reference-images:
                summary: Reference Images
                value:
                  model: hailuo-03
                  input:
                    prompt: Image 1 walks through the environment shown in Image 2
                    duration: 10
                    resolution: 2K
                    aspect_ratio: adaptive
                    reference_image_urls:
                      - https://storage.poyo.ai/examples/hailuo-03/subject.jpg
                      - https://storage.poyo.ai/examples/hailuo-03/style.jpg
              reference-video:
                summary: Reference Video
                value:
                  model: hailuo-03
                  input:
                    prompt: Use the motion from Video 1
                    duration: 5
                    resolution: 2K
                    reference_video_urls:
                      - https://storage.poyo.ai/examples/hailuo-03/motion.mp4
              multimodal-reference:
                summary: Combined Image, Video, and Audio References
                value:
                  model: hailuo-03
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      Image 1 follows the movement in Video 1 with the
                      atmosphere of Audio 1
                    duration: 10
                    resolution: 2K
                    aspect_ratio: '16:9'
                    reference_image_urls:
                      - https://storage.poyo.ai/examples/hailuo-03/character.jpg
                    reference_video_urls:
                      - https://storage.poyo.ai/examples/hailuo-03/motion.mp4
                    reference_audio_urls:
                      - >-
                        https://storage.poyo.ai/examples/hailuo-03/atmosphere.mp3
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
          enum:
            - hailuo-03
          example: hailuo-03
        callback_url:
          type: string
          format: uri
          description: Optional webhook callback URL.
        input:
          $ref: '#/components/schemas/Hailuo03Input'
    SubmitResponse:
      type: object
      properties:
        code:
          type: integer
          example: 200
        message:
          type: string
          example: success
        data:
          type: object
          properties:
            task_id:
              type: string
              example: 8FDN1I7M7Q68DDG8
    Hailuo03Input:
      type: object
      required:
        - prompt
      properties:
        prompt:
          type: string
          minLength: 1
          maxLength: 2000
          description: >-
            Text prompt. Reference assets by modality and order, for example
            Image 1, Video 1, or Audio 1.
        duration:
          type: integer
          minimum: 5
          maximum: 15
          default: 5
          description: Generated video duration in seconds.
        resolution:
          type: string
          enum:
            - 2K
          default: 2K
        aspect_ratio:
          type: string
          enum:
            - adaptive
            - '21:9'
            - '16:9'
            - '4:3'
            - '1:1'
            - '3:4'
            - '9:16'
          description: >-
            Available for text-to-video and reference-to-video. Image-to-video
            follows the first image.
        image_urls:
          type: array
          minItems: 1
          maxItems: 2
          items:
            type: string
            format: uri
          description: >-
            Starting frame and optional ending frame. Cannot be combined with
            reference fields.
        reference_image_urls:
          type: array
          maxItems: 9
          items:
            type: string
            format: uri
          description: Subject or style reference images.
        reference_video_urls:
          type: array
          maxItems: 3
          items:
            type: string
            format: uri
          description: >-
            Reference video clips. Each clip must be 2–15 seconds and combined
            duration must not exceed 15 seconds.
        reference_audio_urls:
          type: array
          maxItems: 3
          items:
            type: string
            format: uri
          description: >-
            Reference audio clips. Each clip must be 2–15 seconds. Audio
            requires at least one reference image or video.
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: API Key

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.