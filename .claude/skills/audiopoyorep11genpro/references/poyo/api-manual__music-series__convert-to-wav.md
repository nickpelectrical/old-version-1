> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Convert to WAV

> Convert generated music tracks to high-quality WAV format

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Music Detail](/api-manual/music-series/query-music-detail) endpoint.
</Tip>

## Usage Guide

* This endpoint converts generated music tracks to high-quality WAV format
* WAV files provide lossless audio quality for professional use
* The download URL for the WAV file is delivered via the callback

## Parameter Details

* `task_id` (required): Task ID from a completed music generation (Generate Music or Extend Music)
* `audio_id` (required): Specific audio track identifier from the callback data

## Developer Notes

* Each audio track can only be converted to WAV once
* The callback will include a download URL for the high-quality WAV file
* WAV files are significantly larger than compressed formats - plan storage accordingly


## OpenAPI

````yaml api-manual/music-series/convert-to-wav.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Convert to WAV API
  description: Convert generated music tracks to high-quality WAV format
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
        - Audio Conversion
      summary: Submit WAV Conversion Task
      description: Convert a generated music track to high-quality WAV format
      operationId: submitConvertToWavTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              basic-conversion:
                summary: Basic WAV Conversion
                value:
                  model: convert-to-wav
                  callback_url: https://your-domain.com/callback
                  input:
                    task_id: 5c79xxxxbe8e
                    audio_id: e231xxxx-xxxx-xxxx-xxxx-xxxx8cadc7dc
      responses:
        '200':
          description: Task submitted successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SubmitResponse'
        '409':
          description: WAV conversion already exists
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              example:
                code: 409
                error:
                  message: WAV record already exists for this audio
                  type: conflict_error
components:
  schemas:
    SubmitRequest:
      type: object
      required:
        - model
        - callback_url
        - input
      properties:
        model:
          type: string
          description: |-
            API model identifier.

            Must be `convert-to-wav` for this endpoint.
          enum:
            - convert-to-wav
          example: convert-to-wav
        callback_url:
          type: string
          format: uri
          description: >-
            Webhook callback URL for result notifications.


            The endpoint will receive POST requests with WAV conversion
            completion status and high-quality file download URL.
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - task_id
            - audio_id
          description: Input parameters for WAV conversion
          properties:
            task_id:
              type: string
              description: >-
                Unique identifier of the music generation task.


                Should be a task_id returned from either the Generate Music or
                Extend Music endpoints.
              example: 5c79xxxxbe8e
            audio_id:
              type: string
              description: >-
                Unique identifier of the specific audio track to convert.


                This ID is returned in the callback data after music generation
                completes.
              example: e231xxxx-xxxx-xxxx-xxxx-xxxx8cadc7dc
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
              example: '2025-11-12T10:30:00'
              description: ISO 8601 timestamp when the task was created
    ErrorResponse:
      type: object
      required:
        - code
        - error
      properties:
        code:
          type: integer
          example: 400
          description: HTTP status code
        error:
          type: object
          required:
            - message
            - type
          properties:
            message:
              type: string
              example: Invalid request parameters
              description: Error message describing what went wrong
            type:
              type: string
              example: invalid_request_error
              description: Error type identifier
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

        Authorization: Bearer PoYo_API_KEY

        ```

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.