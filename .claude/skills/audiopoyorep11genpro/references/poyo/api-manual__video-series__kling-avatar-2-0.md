> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Kling Avatar 2.0

> Audio-driven avatar video generation with Kling Avatar 2.0 Standard and Pro

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Kling Avatar 2.0

`kling-avatar-2.0/standard` and `kling-avatar-2.0/pro` create an audio-driven avatar video from one reference image and one driving audio file.

## Available Models

* **kling-avatar-2.0/standard** - Standard avatar video generation
* **kling-avatar-2.0/pro** - Pro avatar video generation with higher quality

## Required Parameters

* **image\_urls**: Reference image array. Exactly `1` image is supported, and `image_urls[0]` is used as the avatar image
* **audio\_url**: Driving audio URL. Audio duration must be between `2` and `60` seconds

## Optional Parameters

* **prompt**: Optional text prompt for the avatar video

## Credit Billing

Billing is calculated from the detected audio duration, rounded up to the nearest second.
Credit usage depends on the selected model and detected audio duration.

## Notes

* Use `image_urls`, consistent with other video generation APIs. The service maps `image_urls[0]` to the upstream `image_url` field.
* `audio_url` must be an HTTP or HTTPS URL. If the file size can be detected before submission, it must be `5MB` or less.
* This page only describes the unified submit request. Query status through the standard task status API.


## OpenAPI

````yaml api-manual/video-series/kling-avatar-2-0.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Kling Avatar 2.0 API
  description: Audio-driven avatar video generation with Kling Avatar 2.0 Standard and Pro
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
        - Kling Avatar 2.0
      summary: Submit Kling Avatar 2.0 Task
      description: Generate an audio-driven avatar video from one image and one audio file.
      operationId: submitKlingAvatar20Task
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              standard:
                summary: Standard Avatar Video
                value:
                  model: kling-avatar-2.0/standard
                  callback_url: https://your-domain.com/callback
                  input:
                    image_urls:
                      - https://example.com/avatar.png
                    audio_url: https://example.com/voice.mp3
                    prompt: A natural talking avatar facing the camera.
              pro:
                summary: Pro Avatar Video
                value:
                  model: kling-avatar-2.0/pro
                  callback_url: https://your-domain.com/callback
                  input:
                    image_urls:
                      - https://example.com/avatar.png
                    audio_url: https://example.com/voice.mp3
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
          description: Kling Avatar 2.0 model identifier
          enum:
            - kling-avatar-2.0/standard
            - kling-avatar-2.0/pro
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - image_urls
            - audio_url
          properties:
            image_urls:
              type: array
              items:
                type: string
                format: uri
              minItems: 1
              maxItems: 1
              description: >-
                Avatar reference image URLs. Exactly one image is supported, and
                image_urls[0] is used.
              example:
                - https://example.com/avatar.png
            audio_url:
              type: string
              format: uri
              description: Driving audio URL. Duration must be between 2 and 60 seconds.
              example: https://example.com/voice.mp3
            prompt:
              type: string
              description: >-
                Optional text prompt for the avatar video. Maximum length is
                5,000 characters.
              maxLength: 5000
              example: A natural talking avatar facing the camera.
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
    ErrorResponse:
      type: object
      properties:
        code:
          type: integer
          example: 400
        error:
          type: object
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
      description: >-
        All API endpoints require Bearer Token authentication.


        Get your API Key from the [API Key Management
        Page](https://poyo.ai/dashboard/api-key).


        Add it to the request header:


        ```

        Authorization: Bearer YOUR_API_KEY

        ```

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.