> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Separate Vocals

> Separate vocals and instruments from music tracks

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Music Detail](/api-manual/music-series/query-music-detail) endpoint.
</Tip>

## Usage Guide

<Note>
  **Vocal Separation Options:**

  * [separate-vocals](/api-manual/music-series/vocal-remover/separate-vocals): Supports PoYo task audio or `upload_url`, 2-stem split, based on Suno
  * [stem-split](/api-manual/music-series/vocal-remover/stem-split): Supports PoYo task audio or `upload_url`, multi-stem split, based on Suno
  * [upload-and-separate-vocals](/api-manual/music-series/vocal-remover/upload-and-separate-vocals): Supports uploading audio, 7-stem split
</Note>

* This endpoint separates vocals and instruments from music tracks
* Useful for remixing, karaoke tracks, or isolating specific instruments

## Parameter Details

* Source A: `task_id` and `audio_id` from a completed PoYo music task
* Source B: a public `upload_url`

The two source modes are mutually exclusive.

## Developer Notes

* Duplicate submissions are not deduplicated; reuse the returned task when retrying a status query
* The callback includes download URLs for each separated track
* The task\_id from vocal separation is required for the Generate MIDI endpoint


## OpenAPI

````yaml api-manual/music-series/vocal-remover/separate-vocals.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Separate Vocals API
  description: Separate vocals and instruments from music tracks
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
        - Audio Processing
      summary: Submit Vocal Separation Task
      description: Separate vocals and instruments from a music track
      operationId: submitSeparateVocalsTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              separate-vocal:
                summary: Separate Vocals and Accompaniment
                value:
                  model: separate-vocals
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
          description: Separation already exists
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              example:
                code: 409
                error:
                  message: Separation already exists for this audio
                  type: conflict_error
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
          description: |-
            API model identifier.

            Must be `separate-vocals` for this endpoint.
          enum:
            - separate-vocals
          example: separate-vocals
        callback_url:
          type: string
          format: uri
          description: >-
            Webhook callback URL for result notifications.


            The endpoint will receive POST requests with separation completion
            status and download URLs for each track.
          example: https://your-domain.com/callback
        input:
          type: object
          oneOf:
            - required:
                - task_id
                - audio_id
              not:
                required:
                  - upload_url
            - required:
                - upload_url
              not:
                anyOf:
                  - required:
                      - task_id
                  - required:
                      - audio_id
          description: Input parameters for vocal separation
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
                Unique identifier of the specific audio track to process for
                vocal separation.


                This ID is returned in the callback data after music generation
                completes.
              example: e231xxxx-xxxx-xxxx-xxxx-xxxx8cadc7dc
            upload_url:
              type: string
              format: uri
              pattern: ^https?://
              description: >-
                HTTP(S) uploaded source; mutually exclusive with
                task_id/audio_id.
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