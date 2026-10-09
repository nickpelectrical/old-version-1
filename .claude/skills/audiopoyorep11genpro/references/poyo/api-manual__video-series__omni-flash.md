> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Omni Flash

> Text, image, and video input generation with Omni Flash

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, PoYo sends a POST request when the task reaches `finished` or `failed`.
  2. You can always retrieve the latest result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Omni Flash

`omni-flash` creates short videos from text prompts, optional image references, or an optional video reference.

## Available Model

* **omni-flash** - Text-to-video, image-to-video, reference image fusion, and video-input generation

## Required Parameters

* **prompt**: Text prompt describing the scene, motion, style, camera behavior, and other generation instructions

## Optional Parameters

* **image\_urls**: Image URL array. Allowed counts are `0`, `1`, or `3`
* **video\_urls**: Video URL array. At most `1` video is allowed
* **resolution**: `720p`, `1080p`, or `4k`. Default is `720p`
* **duration**: `4`, `6`, `8`, or `10` seconds. Default is `6`. Do not provide this field when `video_urls` is provided
* **aspect\_ratio**: `16:9` or `9:16`. `16:9` is landscape, and `9:16` is portrait. Default is `16:9`
* **callback\_url**: Optional webhook URL for completion notifications

## Input Modes

* **Text to video**: Send `prompt` only, plus optional `resolution`, `duration`, and `aspect_ratio`
* **Image to video**: Send `prompt` and exactly one image in `image_urls`
* **Reference image fusion**: Send `prompt` and exactly three images in `image_urls`
* **Video input**: Send `prompt` and one video in `video_urls`; omit `duration`

## Billing

Requests without video input are billed by selected resolution and duration. Requests with video input are billed per generation by selected resolution.

## Notes

* Use public HTTPS image and video URLs, or upload files through the playground before submitting
* `image_urls` with two images is not supported
* `video_urls` supports at most one video
* When `video_urls` is provided, `duration` must be omitted
* The response returns a `task_id`; query task status to retrieve generated video files

## Submit Examples

### Text to Video

```json theme={null}
{
  "model": "omni-flash",
  "callback_url": "https://your-domain.com/callback",
  "input": {
    "prompt": "A cinematic macro shot of a glass marble rolling across a wet reflective table, realistic physics, slow camera push-in",
    "resolution": "720p",
    "duration": 6,
    "aspect_ratio": "16:9"
  }
}
```

### Image to Video

```json theme={null}
{
  "model": "omni-flash",
  "input": {
    "prompt": "Animate this product photo with a slow turntable motion, soft studio highlights, and subtle background parallax",
    "image_urls": ["https://example.com/source-image.webp"],
    "resolution": "720p",
    "duration": 6,
    "aspect_ratio": "16:9"
  }
}
```

### Three-Image Reference Fusion

```json theme={null}
{
  "model": "omni-flash",
  "input": {
    "prompt": "Combine the character, outfit, and set references into a single fashion campaign clip with gentle camera drift",
    "image_urls": [
      "https://example.com/character.webp",
      "https://example.com/outfit.webp",
      "https://example.com/set.webp"
    ],
    "resolution": "720p",
    "duration": 8,
    "aspect_ratio": "9:16"
  }
}
```

### Video Input

```json theme={null}
{
  "model": "omni-flash",
  "input": {
    "prompt": "Use the reference motion as the timing guide and transform the final look into a clean cinematic product reveal",
    "video_urls": ["https://example.com/reference-video.mp4"],
    "resolution": "720p",
    "aspect_ratio": "16:9"
  }
}
```


## OpenAPI

````yaml api-manual/video-series/omni-flash.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Omni Flash API
  description: Text, image, and video input generation with Omni Flash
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
        - Omni Flash
      summary: Submit Omni Flash Task
      description: >-
        Generate a video from a prompt, optional images, or an optional video
        reference
      operationId: submitOmniFlashTask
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
                  model: omni-flash
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A cinematic macro shot of a glass marble rolling across a
                      wet reflective table, realistic physics, slow camera
                      push-in
                    resolution: 720p
                    duration: 6
                    aspect_ratio: '16:9'
              image-to-video:
                summary: Image to video
                value:
                  model: omni-flash
                  input:
                    prompt: >-
                      Animate this product photo with a slow turntable motion,
                      soft studio highlights, and subtle background parallax
                    image_urls:
                      - https://example.com/source-image.webp
                    resolution: 720p
                    duration: 6
                    aspect_ratio: '16:9'
              reference-fusion:
                summary: Three-image reference fusion
                value:
                  model: omni-flash
                  input:
                    prompt: >-
                      Combine the character, outfit, and set references into a
                      single fashion campaign clip with gentle camera drift
                    image_urls:
                      - https://example.com/character.webp
                      - https://example.com/outfit.webp
                      - https://example.com/set.webp
                    resolution: 720p
                    duration: 8
                    aspect_ratio: '9:16'
              video-input:
                summary: Video input generation
                value:
                  model: omni-flash
                  input:
                    prompt: >-
                      Use the reference motion as the timing guide and transform
                      the final look into a clean cinematic product reveal
                    video_urls:
                      - https://example.com/reference-video.mp4
                    resolution: 720p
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
          description: Omni Flash model identifier
          enum:
            - omni-flash
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - prompt
          properties:
            prompt:
              type: string
              description: >-
                Text prompt for video generation. Maximum length is 20,000
                characters.
              maxLength: 20000
              example: >-
                A cinematic macro shot of a glass marble rolling across a wet
                reflective table
            image_urls:
              type: array
              description: Optional source images. Allowed counts are 0, 1, or 3.
              minItems: 0
              maxItems: 3
              items:
                type: string
                format: uri
              example:
                - https://example.com/source-image.webp
            video_urls:
              type: array
              description: Optional source video. At most one video is supported.
              minItems: 0
              maxItems: 1
              items:
                type: string
                format: uri
              example:
                - https://example.com/reference-video.mp4
            resolution:
              type: string
              description: >-
                The resolution of the generated video. Available values are
                720p, 1080p, and 4k.
              enum:
                - 720p
                - 1080p
                - 4k
              default: 720p
              example: 720p
            duration:
              type: integer
              description: Output duration in seconds. Omit when video_urls is provided.
              enum:
                - 4
                - 6
                - 8
                - 10
              default: 6
              example: 6
            aspect_ratio:
              type: string
              description: >-
                The aspect ratio of the generated video. 16:9 is landscape, and
                9:16 is portrait.
              enum:
                - '16:9'
                - '9:16'
              default: '16:9'
              example: '16:9'
    SubmitResponse:
      type: object
      required:
        - code
        - data
      properties:
        code:
          type: integer
          example: 200
        message:
          type: string
          example: success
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
              example: '2026-06-03T10:30:00'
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