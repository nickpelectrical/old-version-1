> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Grok Imagine Video 1.5

> Text, image, and reference-to-video generation with Grok Imagine Video 1.5

<Tip>
  1. After submission, a `task_id` is returned. If you provide a `callback_url`, PoYo sends a POST request when the task reaches `finished` or `failed`.
  2. You can always retrieve the latest result through [Query Task Status](/api-manual/task-management/status).
</Tip>

# Grok Imagine Video 1.5

Use `grok-imagine-video-1.5` for three generation modes with 1–15 second outputs:

* **Text to video**: omit both image fields. Supports 480p, 720p, and 1080p.
* **Image to video**: provide exactly one item in `image_urls` as the first frame. Supports 480p, 720p, and 1080p.
* **Reference to video**: provide 1–7 items in `reference_image_urls`. Reference them in the prompt as `<IMAGE_0>`, `<IMAGE_1>`, and so on. Supports 480p and 720p.

`image_urls` and `reference_image_urls` cannot be used together.

## Parameters

* **prompt** (required): up to 4,096 characters.
* **image\_urls**: exactly one first-frame image for image-to-video.
* **reference\_image\_urls**: 1–7 reference images for character, subject, or style consistency.
* **resolution**: `480p`, `720p`, or `1080p`. Reference-to-video does not support `1080p`. Default: `720p`.
* **duration**: integer from `1` to `15`. Default: `6` for text/image mode and `8` for reference mode.
* **aspect\_ratio**: `16:9`, `4:3`, `3:2`, `1:1`, `2:3`, `3:4`, or `9:16`. Available only for text and reference modes; default: `16:9`.
* **callback\_url**: optional completion webhook URL.

## Billing

Billing depends on the selected resolution, output duration, and number of input images. See the [Grok Imagine Video 1.5 model page](https://poyo.ai/models/grok-imagine-video-1-5) for current pricing.

Use public HTTPS image URLs or upload images through the playground before submitting.


## OpenAPI

````yaml api-manual/video-series/grok-imagine-video-1-5.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Grok Imagine Video 1.5 API
  description: Text, image, and reference-to-video generation with Grok Imagine Video 1.5
  version: 1.1.0
servers:
  - url: https://api.poyo.ai
    description: Production server
security:
  - BearerAuth: []
paths:
  /api/generate/submit:
    post:
      tags:
        - Grok Imagine Video 1.5
      summary: Submit Grok Imagine Video 1.5 Task
      description: Selects text, image, or reference mode from the supplied image field.
      operationId: submitGrokImagineVideo15Task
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
                  model: grok-imagine-video-1.5
                  input:
                    prompt: A cinematic city at sunrise
                    resolution: 1080p
                    duration: 6
                    aspect_ratio: '16:9'
              image-to-video:
                summary: Image to video
                value:
                  model: grok-imagine-video-1.5
                  input:
                    prompt: Slow camera push-in
                    image_urls:
                      - https://example.com/first-frame.png
                    resolution: 1080p
                    duration: 6
              reference-to-video:
                summary: Reference to video
                value:
                  model: grok-imagine-video-1.5
                  input:
                    prompt: <IMAGE_0> meets <IMAGE_1> in a neon street
                    reference_image_urls:
                      - https://example.com/character.png
                      - https://example.com/style.png
                    resolution: 720p
                    duration: 8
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
        - input
      properties:
        model:
          type: string
          enum:
            - grok-imagine-video-1.5
        callback_url:
          type: string
          format: uri
        input:
          $ref: '#/components/schemas/GenerationInput'
    SubmitResponse:
      type: object
      properties:
        code:
          type: integer
          example: 200
        message:
          type: string
        data:
          type: object
          properties:
            task_id:
              type: string
            status:
              type: string
            created_time:
              type: string
              format: date-time
    GenerationInput:
      type: object
      required:
        - prompt
      description: >-
        Omit image fields for text-to-video. Use image_urls for one first frame,
        or reference_image_urls for 1–7 references. The image fields are
        mutually exclusive.
      properties:
        prompt:
          type: string
          maxLength: 4096
          description: Prompt. In reference mode, use <IMAGE_0>, <IMAGE_1>, etc.
        image_urls:
          type: array
          minItems: 1
          maxItems: 1
          items:
            type: string
            format: uri
          description: Single first-frame image for image-to-video.
        reference_image_urls:
          type: array
          minItems: 1
          maxItems: 7
          items:
            type: string
            format: uri
          description: Reference images for reference-to-video.
        resolution:
          type: string
          enum:
            - 480p
            - 720p
            - 1080p
          default: 720p
          description: Reference-to-video supports only 480p and 720p.
        duration:
          type: integer
          minimum: 1
          maximum: 15
          description: Defaults to 6, or 8 in reference mode.
        aspect_ratio:
          type: string
          enum:
            - '16:9'
            - '4:3'
            - '3:2'
            - '1:1'
            - '2:3'
            - '3:4'
            - '9:16'
          default: '16:9'
          description: Only for text and reference modes.
      allOf:
        - not:
            required:
              - image_urls
              - reference_image_urls
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: API Key

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.