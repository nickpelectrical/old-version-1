> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# ElevenLabs V3 TTS

> Generate speech audio from text using ElevenLabs V3

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# ElevenLabs V3 TTS

`elevenlabs-v3-tts` converts text into speech audio. Results are returned as task `files`, matching the standard image, video, and 3D task response structure.

## Available Model

* **elevenlabs-v3-tts** - ElevenLabs V3 text-to-speech generation

## Required Parameters

* **text**: Text to convert to speech
  * Length: `1-5000` characters

## Optional Parameters

* **voice**: Voice name used for speech generation. Supported values: `Aria`, `Roger`, `Sarah`, `Laura`, `Charlie`, `George`, `Callum`, `River`, `Liam`, `Charlotte`, `Alice`, `Matilda`, `Will`, `Jessica`, `Eric`, `Chris`, `Brian`, `Daniel`, `Lily`, `Bill`, `Rachel`
* **stability**: Voice stability from `0` to `1`
* **timestamps**: Boolean. When `true`, timestamps may be returned as an additional JSON file
* **language\_code**: Optional ISO 639-1 language code used to enforce a language for the model
* **apply\_text\_normalization**: `auto`, `on`, or `off`

## Credit Billing

Billing is calculated by text length: `16` credits per `1000` characters.

## Notes

* Query status through the standard task status API, not the music detail endpoint.
* Successful responses return `files`, where the generated speech uses `file_type: audio`.
* When `timestamps` is enabled and returned, timestamps are uploaded as `timestamps.json` and returned as a separate file item with `file_type: other`.


## OpenAPI

````yaml api-manual/music-series/elevenlabs-v3-tts.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - ElevenLabs V3 TTS API
  description: Generate speech audio from text using ElevenLabs V3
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
        - ElevenLabs V3 TTS
      summary: Submit ElevenLabs V3 TTS Task
      description: Convert text into speech audio.
      operationId: submitElevenLabsV3TtsTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              text-to-speech:
                summary: Text to speech
                value:
                  model: elevenlabs-v3-tts
                  callback_url: https://your-domain.com/callback
                  input:
                    text: >-
                      Hello! This is a test of the text to speech system,
                      powered by ElevenLabs.
                    voice: Rachel
                    stability: 0.5
                    timestamps: false
                    language_code: en
                    apply_text_normalization: auto
              with-timestamps:
                summary: Request timestamps
                value:
                  model: elevenlabs-v3-tts
                  callback_url: https://your-domain.com/callback
                  input:
                    text: >-
                      Every word can include timing data when timestamps are
                      enabled.
                    voice: Aria
                    timestamps: true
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
          description: Unauthorized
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
          description: Model identifier.
          enum:
            - elevenlabs-v3-tts
          example: elevenlabs-v3-tts
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - text
          additionalProperties: false
          properties:
            text:
              type: string
              description: Text to convert to speech.
              minLength: 1
              maxLength: 5000
              example: >-
                Hello! This is a test of the text to speech system, powered by
                ElevenLabs.
            voice:
              type: string
              description: Voice name used for speech generation.
              default: Rachel
              example: Rachel
            stability:
              type: number
              minimum: 0
              maximum: 1
              description: Voice stability from 0 to 1.
              default: 0.5
              example: 0.5
            timestamps:
              type: boolean
              description: >-
                Whether to request word-level timestamps. When returned,
                timestamps are uploaded as a separate timestamps.json file in
                the task files list.
              default: false
              example: false
            language_code:
              type: string
              description: >-
                Optional ISO 639-1 language code used to enforce a language for
                the model.
              example: en
            apply_text_normalization:
              type: string
              description: Controls text normalization.
              enum:
                - auto
                - 'on'
                - 'off'
              default: auto
              example: auto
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
              example: '2026-05-12T10:30:00'
    ErrorResponse:
      type: object
      properties:
        code:
          type: integer
        error:
          type: object
          properties:
            message:
              type: string
            type:
              type: string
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