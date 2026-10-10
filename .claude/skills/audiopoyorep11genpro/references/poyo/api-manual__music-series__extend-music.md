> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Extend Music

> Extend or modify existing music by creating a continuation based on a source audio track

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Music Detail](/api-manual/music-series/query-music-detail) endpoint.
</Tip>

`instrumental` explicitly controls vocal output. `persona_model` accepts `style_persona` or `voice_persona` with `persona_id` only when `default_param_flag: true` on V5/V5\_5.

## Usage Guide

* This endpoint extends an existing audio track from a specified point
* You can customize the extension with new style, prompt, and title, or inherit from the original track
* Use `default_param_flag` to control whether to use custom parameters or original track settings

## Parameter Details

* In Custom Mode ( `default_param_flag: true` ):

  * `style`, `title`, and `continue_at` are **required**

  * `prompt` is required for vocal extensions. When `instrumental: true`, `prompt` is not sent.

  * `continue_at` specifies the timestamp (in seconds) where extension begins

  * Character limits vary by model:
    * **V4**: `prompt` 3000 characters, `style` 200 characters, `title` 80 characters
    * **V4\_5 & V4\_5PLUS**: `prompt` 5000 characters, `style` 1000 characters, `title` 100 characters
    * **V4\_5ALL**: `prompt` 5000 characters, `style` 1000 characters, `title` 80 characters
    * **V5**: `prompt` 5000 characters, `style` 1000 characters, `title` 100 characters
    * **V5\_5**: `prompt` 5000 characters, `style` 1000 characters, `title` 100 characters

* In Simple Mode ( `default_param_flag: false` ):

  * Only `audio_id` is required; the source track settings are inherited

## Developer Notes

* Ensure you have a valid `audio_id` from a previously generated track before using this endpoint

* The extension will seamlessly continue from the specified `continue_at` timestamp

## Optional parameters

* `negative_tags` (string): Music styles or characteristics to exclude from the extension.

* `vocal_gender` (string): Vocal gender preference. Use `m` for male, `f` for female. Note: This parameter increases the probability but cannot guarantee adherence.

* `style_weight` (number): Strength of adherence to style. Range 0-1, up to 2 decimals.

* `weirdness_constraint` (number): Controls creative deviation. Range 0-1, up to 2 decimals.

* `audio_weight` (number): Balance weight for audio features. Range 0-1, up to 2 decimals.

* `persona_id` (string): Persona ID to apply to the extended music. Only available when `default_param_flag: true` with V5/V5\_5. How to generate persona\_id, visit [generate-persona](/api-manual/music-series/generate-persona).

* `persona_model` (string): `style_persona` or `voice_persona`. Requires `persona_id`, `default_param_flag: true`, and V5/V5\_5.


## OpenAPI

````yaml api-manual/music-series/extend-music.json POST /api/generate/submit
openapi: 3.1.0
info:
  title: PoYo AI - Extend Music API
  description: >-
    Extend or modify existing music by creating a continuation based on a source
    audio track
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
        - Music Extension
      summary: Submit Music Extension Task
      description: >-
        Extend or modify existing music by creating a continuation based on a
        source audio track
      operationId: submitExtendMusicTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              custom-mode:
                summary: Custom Mode - Full Control
                value:
                  model: extend-music
                  callback_url: https://your-domain.com/callback
                  input:
                    default_param_flag: true
                    audio_id: audio_abc123
                    instrumental: false
                    prompt: Continue with an energetic chorus section
                    style: Pop, Upbeat
                    title: Summer Vibes Extended
                    continue_at: 120
                    mv: V5_5
                    negative_tags: Heavy Metal, Sad
                    style_weight: 0.7
              simple-mode:
                summary: Simple Mode - Use Original Parameters
                value:
                  model: extend-music
                  callback_url: https://your-domain.com/callback
                  input:
                    default_param_flag: false
                    audio_id: audio_abc123
                    mv: V4_5PLUS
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
          description: |-
            API model identifier.

            Must be `extend-music` for this endpoint.
          enum:
            - extend-music
          example: extend-music
        callback_url:
          type: string
          format: uri
          description: |-
            Webhook callback URL for result notifications.

            Endpoint that receives task completion updates.
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - audio_id
          description: Input parameters for music extension
          properties:
            default_param_flag:
              type: boolean
              default: true
              description: >-
                Controls whether to use custom parameters or inherit from the
                source audio.


                - When `true`: Enables custom parameter mode. `mv`, `style`,
                `title`, and `continue_at` become required. `prompt` is
                additionally required for vocal extensions.


                - When `false`: Only `audio_id` is required.
              example: true
            audio_id:
              type: string
              description: >-
                Identifier of the source audio track to extend.


                This is the unique ID of an existing track that you want to
                continue or modify.
              example: audio_abc123
            prompt:
              type: string
              description: >-
                Description of how you want to extend the music.


                Required for vocal extensions when `default_param_flag` is
                `true`. It is not sent when `instrumental` is `true`.


                Character limits by model:

                - **V4**: Maximum 3000 characters

                - **V4_5 & V4_5PLUS**: Maximum 5000 characters

                - **V4_5ALL**: Maximum 5000 characters

                - **V5**: Maximum 5000 characters

                - **V5_5**: Maximum 5000 characters
              example: Continue with an energetic chorus section
            style:
              type: string
              description: |-
                Music style specification for the extended section.

                Required when `default_param_flag` is `true`.

                Character limits by model:
                - **V4**: Maximum 200 characters
                - **V4_5 & V4_5PLUS**: Maximum 1000 characters
                - **V4_5ALL**: Maximum 1000 characters
                - **V5**: Maximum 1000 characters
                - **V5_5**: Maximum 1000 characters
              example: Pop, Upbeat
            title:
              type: string
              description: |-
                Title for the extended track.

                Required when `default_param_flag` is `true`.

                Character limits by model:
                - **V4**: Maximum 80 characters
                - **V4_5 & V4_5PLUS**: Maximum 100 characters
                - **V4_5ALL**: Maximum 80 characters
                - **V5**: Maximum 100 characters
                - **V5_5**: Maximum 100 characters
              example: Summer Vibes Extended
            continue_at:
              type: number
              exclusiveMinimum: 0
              description: >-
                The timestamp (in seconds) from which to start the extension.


                Specifies the point in the original track where the extension
                should begin.


                Required when `default_param_flag` is `true`.
              example: 120
            mv:
              type: string
              description: >-
                AI model version for music extension.


                - **V5**: Superior musical expressiveness with faster generation

                - **V5_5**: Personalized model tuned to your unique taste.

                - **V4_5PLUS**: Enhanced tonal richness with new creative
                approaches, max 8 min duration

                - **V4_5**: Improved prompt intelligence and faster generation,
                max 8 min duration

                - **V4_5ALL**: V4_5ALL enables smarter prompts, faster
                generations, max 8 min duration

                - **V4**: Improved vocal quality, max 4 min duration
              enum:
                - V4
                - V4_5
                - V4_5ALL
                - V4_5PLUS
                - V5
                - V5_5
              example: V5_5
            negative_tags:
              type: string
              description: >-
                Music styles or characteristics to exclude from the extension.


                Specify unwanted genres, moods, or instruments to avoid in the
                output.
              example: Heavy Metal, Sad
            vocal_gender:
              type: string
              description: >-
                Preferred vocal gender for the extended section.


                - `m`: Male vocals

                - `f`: Female vocals


                **Note**: This parameter increases the probability but cannot
                guarantee the specified gender.
              enum:
                - m
                - f
              example: m
            style_weight:
              type: number
              multipleOf: 0.01
              description: >-
                Controls how strongly the specified style influences the
                extension.


                Range: 0-1, up to 2 decimals.


                Higher values result in stronger adherence to the specified
                style.
              minimum: 0
              maximum: 1
              example: 0.7
            weirdness_constraint:
              type: number
              multipleOf: 0.01
              description: >-
                Controls the level of experimental creativity and unconventional
                elements.


                Range: 0-1, up to 2 decimals.


                - Lower values: More conventional music

                - Higher values: More experimental and unique outputs
              minimum: 0
              maximum: 1
              example: 0.5
            audio_weight:
              type: number
              multipleOf: 0.01
              description: >-
                Balances audio characteristics against other generation factors.


                Range: 0-1, up to 2 decimals.


                Adjusts the emphasis on audio quality and sonic features in the
                final output.
              minimum: 0
              maximum: 1
              example: 0.6
            persona_id:
              type: string
              description: >-
                Persona ID to apply to the extended music.


                Only available when Custom Mode ( `default_param_flag: true` )
                is enabled.


                Use this to apply a specific persona style to your music
                extension.


                How to generate persona_id, visit
                [generate-persona](/api-manual/music-series/generate-persona).
              example: persona_123
            persona_model:
              type: string
              enum:
                - style_persona
                - voice_persona
              description: >-
                Persona type; requires persona_id, default_param_flag=true, and
                V5/V5_5.
            instrumental:
              type: boolean
              description: >-
                Whether the extension is instrumental. When true, prompt is not
                sent.
          allOf:
            - if:
                properties:
                  default_param_flag:
                    const: true
              then:
                required:
                  - mv
                  - style
                  - title
                  - continue_at
            - if:
                properties:
                  default_param_flag:
                    const: true
                  instrumental:
                    not:
                      const: true
              then:
                required:
                  - prompt
            - if:
                required:
                  - persona_model
              then:
                required:
                  - persona_id
                properties:
                  default_param_flag:
                    const: true
            - if:
                required:
                  - persona_id
              then:
                properties:
                  mv:
                    enum:
                      - V5
                      - V5_5
                  default_param_flag:
                    const: true
            - if:
                properties:
                  default_param_flag:
                    const: true
                  mv:
                    const: V4
              then:
                properties:
                  prompt:
                    maxLength: 3000
                  style:
                    maxLength: 200
                  title:
                    maxLength: 80
            - if:
                properties:
                  default_param_flag:
                    const: true
                  mv:
                    const: V4_5ALL
              then:
                properties:
                  prompt:
                    maxLength: 5000
                  style:
                    maxLength: 1000
                  title:
                    maxLength: 80
            - if:
                properties:
                  default_param_flag:
                    const: true
                  mv:
                    enum:
                      - V4_5
                      - V4_5PLUS
                      - V5
                      - V5_5
              then:
                properties:
                  prompt:
                    maxLength: 5000
                  style:
                    maxLength: 1000
                  title:
                    maxLength: 100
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