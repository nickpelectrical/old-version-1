> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Kling 3.0 Motion Control

> Reference image and reference video motion transfer

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Kling 3.0 Motion Control

`kling-3.0-motion-control` combines one reference image and one reference video to transfer motion to the target character.

## Available Model

* **kling-3.0-motion-control** - Motion transfer from reference video to reference image

## Required Parameters

* **image\_urls**: Exactly `1` reference image
* **video\_urls**: Exactly `1` reference video
* **character\_orientation**: `image` or `video`

## Optional Parameters

* **prompt**: Optional scene prompt
* **resolution**: `720p` or `1080p`. Default is `720p`
* **kling\_elements**: Optional facial consistency element. Only available when `character_orientation=video`

## Notes

* Images support `.jpg`, `.jpeg`, `.png`, up to `10MB`
* Videos support `.mp4`, `.mov`, up to `100MB`
* Reference video must be at least `3` seconds
* When `character_orientation=image`, the reference video must not exceed `10` seconds
* When `character_orientation=video`, the reference video must not exceed `30` seconds
* `kling_elements` supports only `1` facial element. Each element requires `frontal_image_url` and `reference_image_urls` with `1` to `3` images
* When using `kling_elements`, reference the element in your prompt as `@Element1`


## OpenAPI

````yaml api-manual/video-series/kling-3-0-motion-control.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Kling 3.0 Motion Control API
  description: Reference image and reference video motion transfer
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
        - Kling 3.0 Motion Control
      summary: Submit Kling 3.0 Motion Control Task
      description: Transfer motion from a reference video to a reference image
      operationId: submitKling30MotionControlTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              kling-3-0-motion-control:
                summary: Kling 3.0 Motion Control
                value:
                  model: kling-3.0-motion-control
                  callback_url: https://your-domain.com/callback
                  input:
                    image_urls:
                      - >-
                        https://storage.poyo.ai/kling-3.0-motion-control/reference-image-new.png
                    video_urls:
                      - >-
                        https://storage.poyo.ai/kling-3.0-motion-control/reference-video-new.mp4
                    character_orientation: video
                    resolution: 720p
                    prompt: >-
                      Keep the identity consistent and reference @Element1 for
                      facial details
                    kling_elements:
                      - frontal_image_url: https://example.com/front-face.png
                        reference_image_urls:
                          - https://example.com/face-angle-1.png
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
          description: Kling 3.0 Motion Control model identifier
          enum:
            - kling-3.0-motion-control
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - image_urls
            - video_urls
            - character_orientation
          properties:
            prompt:
              type: string
              description: >-
                Optional prompt for scene details. Can be empty or up to 2,500
                characters.
              maxLength: 2500
              example: Keep the character movement smooth and natural
            image_urls:
              type: array
              items:
                type: string
                format: uri
              minItems: 1
              maxItems: 1
              description: >-
                Reference image URL array. Only one image is supported. Supports
                JPG, JPEG, PNG, max 10MB
              example:
                - >-
                  https://storage.poyo.ai/kling-3.0-motion-control/reference-image-new.png
            video_urls:
              type: array
              items:
                type: string
                format: uri
              minItems: 1
              maxItems: 1
              description: >-
                Reference video URL array. Only one video is supported. Supports
                MP4, MOV, max 100MB
              example:
                - >-
                  https://storage.poyo.ai/kling-3.0-motion-control/reference-video-new.mp4
            character_orientation:
              type: string
              description: Character orientation mode
              enum:
                - image
                - video
              example: image
            resolution:
              type: string
              description: Output resolution
              enum:
                - 720p
                - 1080p
              default: 720p
              example: 720p
            kling_elements:
              type: array
              maxItems: 1
              items:
                type: object
                required:
                  - frontal_image_url
                  - reference_image_urls
                properties:
                  frontal_image_url:
                    type: string
                    format: uri
                    description: >-
                      Required frontal image URL for the facial element main
                      view. Supports JPG, JPEG, PNG, WebP, max 10MB
                    example: https://example.com/front-face.png
                  reference_image_urls:
                    type: array
                    items:
                      type: string
                      format: uri
                    minItems: 1
                    maxItems: 3
                    description: >-
                      Additional facial reference image URLs from different
                      angles. 1-3 images are supported
                    example:
                      - https://example.com/face-angle-1.png
              description: >-
                Optional facial consistency element definitions. Only available
                when `character_orientation` is `video`. Only 1 element is
                supported and can be referenced in the prompt as `@Element1`.
                When an element is provided, both `frontal_image_url` and
                `reference_image_urls` are required
              example:
                - frontal_image_url: https://example.com/front-face.png
                  reference_image_urls:
                    - https://example.com/face-angle-1.png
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
              example: '2025-11-12T10:30:00'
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