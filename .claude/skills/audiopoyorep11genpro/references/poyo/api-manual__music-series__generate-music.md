> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Generate Music

> AI-powered music generation with customizable styles and vocals

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Music Detail](/api-manual/music-series/query-music-detail) endpoint.
</Tip>

## Usage Guide

* This endpoint creates music based on your text prompt
* Multiple variations will be generated for each request
* You can control detail level with custom mode and instrumental settings

## Parameter Details

* In Custom Mode ( `custom_mode: true` ):

  * If `instrumental: true` : `style` and `title` are required

  * If `instrumental: false` : `style`, `prompt`, and `title` are required

  * Character limits vary by model:

    * **V4**: `prompt` 3000 characters, `style` 200 characters

    * **V4\_5 & V4\_5PLUS**: `prompt` 5000 characters, `style` 1000 characters

    * **V4\_5ALL**: `prompt` 5000 characters, `style` 1000 characters

    * **V5**: `prompt` 5000 characters, `style` 1000 characters

    * **V5\_5**: `prompt` 5000 characters, `style` 1000 characters

* In Non-custom Mode ( `custom_mode: false` ):

  * `prompt` length limit: 3000 characters

  * Other parameters should be left empty

## Developer Notes

* Recommendation for new users: Start with `custom_mode: false` for simpler usage

## Optional parameters

* `vocal_gender` (string): Vocal gender preference. Use `m` for male, `f` for female. Note: This parameter is only effective when `custom_mode` is `true` . Based on practice, this parameter can only increase the probability but cannot guarantee adherence to male/female voice instructions.

* `style_weight` (number): Strength of adherence to style. Range 0-1, up to 2 decimals. Example: `0.65` .

* `weirdness_constraint` (number): Controls creative deviation. Range 0-1, up to 2 decimals. Example: `0.65` .

* `audio_weight` (number): Balance weight for audio features. Range 0-1, up to 2 decimals. Example: `0.65` .

* `persona_id` (string): Persona ID to apply to the generated music. Use this to apply a specific persona style to your music generation. Only available when Custom Mode is enabled. How to generate persona\_id, visit [generate-persona](/api-manual/music-series/generate-persona).

* `persona_model` (string): `style_persona` or `voice_persona`. Requires `persona_id` and V5/V5\_5.

* `duration` (integer): Custom length from 10–360 seconds. Only supported when `custom_mode: true` and `mv: V5_5`.


## OpenAPI

````yaml api-manual/music-series/generate-music.json POST /api/generate/submit
openapi: 3.1.0
info:
  title: PoYo AI - Generate Music API
  description: AI-powered music generation with customizable styles and vocals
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
        - Music Generation
      summary: Submit Music Generation Task
      description: Generate music with or without vocals using AI models
      operationId: submitMusicTask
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
                  model: generate-music
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: A calm and relaxing piano track with soft melodies
                    style: Classical
                    title: Peaceful Piano Meditation
                    custom_mode: true
                    instrumental: true
                    mv: V5_5
                    negative_tags: Heavy Metal, Upbeat Drums
                    style_weight: 0.65
              simple-mode:
                summary: Simple Mode - Lyrics Only
                value:
                  model: generate-music
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: Write a song about summer love and beach sunsets
                    custom_mode: false
                    instrumental: false
                    mv: V4
              instrumental:
                summary: Instrumental Track
                value:
                  model: generate-music
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: Epic orchestral soundtrack for a fantasy adventure
                    style: Cinematic, Orchestral
                    title: Dragon's Journey
                    custom_mode: true
                    instrumental: true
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

            Must be `generate-music` for this endpoint.
          enum:
            - generate-music
          example: generate-music
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - mv
          description: Input parameters for music generation
          properties:
            prompt:
              type: string
              description: >-
                A description of the desired audio content.


                - In Custom Mode ( `custom_mode: true` ): Required if
                `instrumental` is `false`. The prompt will be strictly used as
                the lyrics and sung in the generated track.
                  Character limits by model:
                  - **V4**: Maximum 3000 characters
                  - **V4_5 & V4_5PLUS**: Maximum 5000 characters
                  - **V4_5ALL**: Maximum 5000 characters
                  - **V5**: Maximum 5000 characters
                - **V5_5**: Maximum 5000 characters


                - In Non-custom Mode ( `custom_mode: false` ): Always required.
                The prompt serves as the core idea, and lyrics will be
                automatically generated based on it (not strictly matching the
                input). Maximum 3000 characters.
                  Example: "A short relaxing piano tune"
              example: A calm and relaxing piano track with soft melodies
            custom_mode:
              type: boolean
              default: true
              description: >-
                Enable advanced parameter customization mode.


                - When `true`: Enables full control over style, title, and other
                parameters. `style` and `title` become required fields.


                - When `false`: Simplified mode where only `prompt` is needed.
                Lyrics will be automatically generated based on your prompt.
              example: true
            instrumental:
              type: boolean
              default: true
              description: >-
                Specifies whether to generate instrumental music without vocals.


                - When `true`: Produces pure instrumental track without any
                vocals. Only `style` and `title` are needed.


                - When `false`: `style`, `prompt`, and `title` are required.
              example: true
            style:
              type: string
              description: >-
                Music style specification defining genre, mood, or artistic
                direction.


                Required when `custom_mode` is `true`.


                Character limits by model:

                - **V4**: Maximum 200 characters

                - **V4_5 & V4_5PLUS**: Maximum 1000 characters

                - **V4_5ALL**: Maximum 1000 characters

                - **V5**: Maximum 1000 characters

                - **V5_5**: Maximum 1000 characters
              example: Classical
            title:
              type: string
              description: |-
                Track title displayed in player and used for file naming.

                Required when `custom_mode` is `true`.

                Maximum 80 characters.
              example: Peaceful Piano Meditation
            mv:
              type: string
              description: >-
                AI model version for music generation.


                - **V5**: Superior musical expression, faster generation.

                - **V5_5**: Personalized model tuned to your unique taste.

                - **V4_5PLUS**: V4_5PLUS delivers richer sound, new ways to
                create, max 8 min.

                - **V4_5**: V4_5 enables smarter prompts, faster generations,
                max 8 min.

                - **V4_5ALL**: V4_5ALL enables smarter prompts, faster
                generations, max 8 min.

                - **V4**: V4 improves vocal quality, max 4 min.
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
                Music styles or characteristics to exclude from generation.


                Specify unwanted genres, moods, or instruments to avoid in the
                output.
              example: Heavy Metal, Upbeat Drums
            vocal_gender:
              type: string
              description: >-
                Preferred vocal gender for the generated music.


                - `m`: Male vocals

                - `f`: Female vocals


                Only effective when `custom_mode` is `true` and `instrumental`
                is `false`.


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
                generation.


                Range: 0-1, up to 2 decimals.


                Higher values result in stronger adherence to the specified
                style.
              minimum: 0
              maximum: 1
              example: 0.65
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
              example: 0.65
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
              example: 0.65
            persona_id:
              type: string
              description: >-
                Persona ID to apply to the generated music.


                Use this to apply a specific persona style to your music
                generation. Persona IDs are obtained through the persona
                creation endpoint.


                Only available when Custom Mode is enabled.


                How to generate persona_id, visit
                [generate-persona](/api-manual/music-series/generate-persona).
              example: persona_123
            persona_model:
              type: string
              enum:
                - style_persona
                - voice_persona
              description: >-
                Persona type; requires persona_id, custom_mode=true, and
                V5/V5_5.
            duration:
              type: integer
              minimum: 10
              maximum: 360
              description: Only with custom_mode=true and mv=V5_5.
          allOf:
            - if:
                properties:
                  custom_mode:
                    const: true
              then:
                required:
                  - style
                  - title
            - if:
                required:
                  - custom_mode
                properties:
                  custom_mode:
                    const: false
              then:
                required:
                  - prompt
                properties:
                  prompt:
                    maxLength: 3000
            - if:
                required:
                  - instrumental
                properties:
                  instrumental:
                    const: false
              then:
                required:
                  - prompt
            - if:
                required:
                  - duration
              then:
                properties:
                  mv:
                    const: V5_5
                  custom_mode:
                    const: true
            - if:
                required:
                  - persona_model
              then:
                required:
                  - persona_id
                properties:
                  custom_mode:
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
                  custom_mode:
                    const: true
            - if:
                properties:
                  custom_mode:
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
                  custom_mode:
                    const: true
                  mv:
                    enum:
                      - V4_5
                      - V4_5ALL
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
                    maxLength: 80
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