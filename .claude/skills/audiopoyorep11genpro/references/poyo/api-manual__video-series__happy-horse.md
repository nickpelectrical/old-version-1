> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Happy Horse

> Alibaba Happy Horse text-to-video, image-to-video, reference-to-video, and video-edit workflows

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Happy Horse

`happy-horse` supports text-to-video, image-to-video, reference-to-video, and video-edit through one public model ID.

## Available Model

* **happy-horse** - Alibaba Happy Horse 1.0 video generation and editing

## Workflows

### Text to Video

Send a `prompt` without image or video input fields. Use `aspect_ratio`, `resolution`, and `duration` to control the output.

### Image to Video

Send a single-item `image_urls` array. The image is used as the first frame. `prompt` is optional in this workflow.

### Reference to Video

Send `reference_image_urls` with 1-9 images and a required `prompt`. Reference the images in prompt text as `character1`, `character2`, and so on, matching the order of `reference_image_urls`.

Do not combine `reference_image_urls` with `image_urls`.

### Video Edit

Send `video_url` with a required edit `prompt`. Optional `reference_image_urls` can guide the edit; refer to them as `@Image1`, `@Image2`, and so on. `audio_setting` controls whether Happy Horse decides audio handling automatically or preserves the original audio.

The source video must be 3-60 seconds. Video-edit billing uses the probed source video duration, capped at 15 seconds, because output follows the source video and truncates longer input to the first 15 seconds.

## Required Parameters

* **model**: `happy-horse`
* **input.prompt**: Required for text-to-video, reference-to-video, and video-edit. Optional for image-to-video. Maximum length is 5,000 non-Chinese characters or 2,500 Chinese characters.
* **input.video\_url**: Required for video-edit.
* **input.reference\_image\_urls**: Required for reference-to-video.

## Optional Parameters

* **image\_urls**: Single-item first-frame image URL array for image-to-video
* **reference\_image\_urls**: 1-9 images for reference-to-video, or up to 5 optional images for video-edit
* **aspect\_ratio**: Text-to-video and reference-to-video only. `16:9`, `9:16`, `1:1`, `4:3`, or `3:4`. Default is `16:9`
* **resolution**: `720p` or `1080p`. Default is `1080p`
* **duration**: Integer seconds from `3` to `15` for text-to-video, image-to-video, and reference-to-video. Ignored for video-edit
* **audio\_setting**: Video-edit only. `auto` or `origin`. Default is `auto`
* **seed**: Optional integer from `0` to `2147483647`
* **enable\_safety\_checker**: Optional boolean

## Notes

* `image_urls` must resolve to exactly one image and is only for image-to-video.
* `reference_image_urls` selects reference-to-video unless `video_url` is present, in which case it is treated as optional video-edit reference imagery.
* For text-to-video and reference-to-video, omit `video_url` and use `aspect_ratio`.
* For video-edit, omit `duration`; the backend probes the source video duration for validation and duration-based billing.


## OpenAPI

````yaml api-manual/video-series/happy-horse.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Happy Horse API
  description: >-
    Alibaba Happy Horse text-to-video, image-to-video, reference-to-video, and
    video-edit workflows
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
        - Happy Horse
      summary: Submit Happy Horse Task
      description: Generate or edit video with Alibaba Happy Horse
      operationId: submitHappyHorseTask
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
                  model: happy-horse
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A small robot barista prepares coffee in a sunlit Tokyo
                      cafe, cinematic camera movement, warm ambient sound.
                    aspect_ratio: '16:9'
                    resolution: 1080p
                    duration: 5
              image-to-video:
                summary: Image to video
                value:
                  model: happy-horse
                  input:
                    image_urls:
                      - https://example.com/first-frame.png
                    prompt: >-
                      Bring the scene in the image to life with gentle camera
                      movement.
                    resolution: 720p
                    duration: 5
              reference-to-video:
                summary: Reference to video
                value:
                  model: happy-horse
                  input:
                    prompt: >-
                      A dance battle between character1 and character2,
                      cinematic lighting, smooth camera movement.
                    reference_image_urls:
                      - https://example.com/character1.png
                      - https://example.com/character2.png
                    aspect_ratio: '16:9'
                    resolution: 1080p
                    duration: 5
                    seed: 42
              video-edit:
                summary: Video edit
                value:
                  model: happy-horse
                  input:
                    video_url: https://example.com/source-video.mp4
                    prompt: Recolor the sky to a deep purple sunset.
                    reference_image_urls:
                      - https://example.com/style-reference.png
                    resolution: 1080p
                    audio_setting: auto
                    enable_safety_checker: true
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
          description: Happy Horse model identifier
          enum:
            - happy-horse
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          properties:
            prompt:
              type: string
              maxLength: 5000
              description: >-
                Text prompt. Required for text-to-video, reference-to-video, and
                video-edit. Optional for image-to-video. Maximum length is 5,000
                non-Chinese characters or 2,500 Chinese characters.
              example: >-
                A small robot barista prepares coffee in a sunlit Tokyo cafe,
                cinematic camera movement, warm ambient sound.
            image_urls:
              type: array
              maxItems: 1
              items:
                type: string
                format: uri
              description: >-
                Single-item first-frame image URL array for image-to-video. Do
                not combine with reference_image_urls or video_url.
              example:
                - https://example.com/first-frame.png
            reference_image_urls:
              type: array
              items:
                type: string
                format: uri
              description: >-
                Reference images. For reference-to-video, provide 1-9 images and
                refer to them as character1, character2, and so on in the
                prompt. For video-edit, provide up to 5 optional images and
                refer to them as @Image1, @Image2, and so on.
              example:
                - https://example.com/reference.png
            video_url:
              type: string
              format: uri
              description: >-
                Source video URL for video-edit. Supported source duration is
                3-60 seconds. Billing is based on the probed source video
                duration, capped at 15 seconds.
              example: https://example.com/source-video.mp4
            aspect_ratio:
              type: string
              description: Output aspect ratio for text-to-video and reference-to-video
              enum:
                - '16:9'
                - '9:16'
                - '1:1'
                - '4:3'
                - '3:4'
              default: '16:9'
              example: '16:9'
            resolution:
              type: string
              description: Output resolution
              enum:
                - 720p
                - 1080p
              default: 1080p
              example: 1080p
            duration:
              type: integer
              description: >-
                Output duration in seconds for text-to-video, image-to-video,
                and reference-to-video. Ignored for video-edit because the
                output follows the source video and is capped at 15 seconds.
              minimum: 3
              maximum: 15
              default: 5
              example: 5
            audio_setting:
              type: string
              description: >-
                Video-edit audio handling. `auto` lets the model decide whether
                to regenerate audio; `origin` preserves original audio.
              enum:
                - auto
                - origin
              default: auto
              example: auto
            seed:
              type: integer
              description: Optional random seed for reproducible generation
              minimum: 0
              maximum: 2147483647
              example: 42
            enable_safety_checker:
              type: boolean
              description: Enable content moderation for input and output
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
              example: '2026-04-27T10:30:00'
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