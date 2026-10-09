> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Kling 2.5 Turbo Pro

> Prompt-based video generation with optional start and end frame guidance

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Kling 2.5 Turbo Pro

`kling-2.5-turbo-pro` supports prompt-only generation and optional start/end frame guidance in the same request format.

## Available Model

* **kling-2.5-turbo-pro** - Text-to-video with optional frame guidance

## Required Parameters

* **prompt**: Text prompt for generation

## Optional Parameters

* **duration**: `5` or `10`. Default is `5`
* **start\_image\_url**: Optional first frame image
* **end\_image\_url**: Optional last frame image
* **aspect\_ratio**: Optional string value
* **negative\_prompt**: Optional negative prompt

## Notes

* You can submit prompt-only requests
* You can also provide `start_image_url`, `end_image_url`, or both


## OpenAPI

````yaml api-manual/video-series/kling-2-5-turbo-pro.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Kling 2.5 Turbo Pro API
  description: Prompt-based video generation with optional start and end frame guidance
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
        - Kling 2.5 Turbo Pro
      summary: Submit Kling 2.5 Turbo Pro Task
      description: Generate video with Kling 2.5 Turbo Pro
      operationId: submitKling25TurboProTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              kling-2-5-turbo-pro:
                summary: Kling 2.5 Turbo Pro
                value:
                  model: kling-2.5-turbo-pro
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A man in a trench coat holding a black umbrella walks
                      briskly through the streets of Tokyo on a rainy night,
                      splashing through puddles. A handheld follow-cam shot from
                      his side and slightly behind. The focus is locked on the
                      man, while background neon signs blur into beautiful
                      bokeh. Cyberpunk aesthetic with a film noir quality; the
                      mood is mysterious and lonely. The pavement is slick and
                      wet, reflecting the vibrant neon signs. Individual
                      raindrops are visible, and a light fog hangs in the air.
                    duration: 5
                    aspect_ratio: '16:9'
                    start_image_url: >-
                      https://cdn.doculator.org/kling-2.5-turbo-pro/start-image.jpeg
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
          description: Kling 2.5 Turbo Pro model identifier
          enum:
            - kling-2.5-turbo-pro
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
              description: Text prompt for generation. Maximum length is 2,500 characters.
              maxLength: 2500
              example: >-
                A man in a trench coat holding a black umbrella walks briskly
                through the streets of Tokyo on a rainy night, splashing through
                puddles. A handheld follow-cam shot from his side and slightly
                behind. The focus is locked on the man, while background neon
                signs blur into beautiful bokeh. Cyberpunk aesthetic with a film
                noir quality; the mood is mysterious and lonely. The pavement is
                slick and wet, reflecting the vibrant neon signs. Individual
                raindrops are visible, and a light fog hangs in the air.
            duration:
              type: integer
              description: Output duration in seconds
              enum:
                - 5
                - 10
              default: 5
              example: 5
            start_image_url:
              type: string
              format: uri
              description: Optional first frame image URL
              example: https://cdn.doculator.org/kling-2.5-turbo-pro/start-image.jpeg
            end_image_url:
              type: string
              format: uri
              description: Optional last frame image URL
              example: https://example.com/end-image.png
            aspect_ratio:
              type: string
              description: Optional aspect ratio string
              example: '16:9'
            negative_prompt:
              type: string
              description: Optional negative prompt
              example: low quality, blur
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