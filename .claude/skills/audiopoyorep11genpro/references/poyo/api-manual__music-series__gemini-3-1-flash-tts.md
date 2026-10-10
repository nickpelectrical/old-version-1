> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Gemini 3.1 Flash TTS

> Generate expressive multilingual speech using Gemini 3.1 Flash TTS

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Gemini 3.1 Flash TTS

`gemini-3-1-flash-tts` converts text inputs into expressive speech audio using Google's Gemini 3.1 Flash TTS model. Results are returned as task `files`, matching the standard image, video, 3D, and audio task response structure.

## Available Model

* **gemini-3-1-flash-tts** - Gemini 3.1 Flash text-to-speech generation

## Required Parameters

* **text**: Text to convert to speech
  * Length: `1-50000` characters
  * Supports natural-language style, pace, accent, and emotional direction inline
  * Supports expressive audio tags such as `[sigh]`, `[laughing]`, `[whispering]`, and `[short pause]`
  * For multi-speaker synthesis, prefix text lines with speaker aliases that match `speakers[].speaker_id`

## Optional Parameters

* **style\_instructions**: Optional style, delivery, pace, accent, tone, or emotional direction applied to the request
* **voice**: Voice preset for single-speaker synthesis. Ignored when `speakers` is set. Default: `Kore`
* **language\_code**: Optional language enum used to steer multilingual synthesis. If omitted, the model auto-detects from `text`
* **speakers**: Exactly two speaker objects for dialogue. When set, top-level `voice` is ignored. Each item includes:
  * `voice`: Gemini voice preset
  * `speaker_id`: Alias containing only letters, numbers, and underscores with no whitespace, unique within the request, used as a prefix in `text`
* **temperature**: Number controlling delivery variation. Default: `1`. Range: `0-2`
* **output\_format**: `mp3`, `wav`, or `ogg_opus`. Default: `mp3`. Use `mp3` for compact playback, `wav` for uncompressed post-production, and `ogg_opus` for quality-to-size balance

## Voice Presets

Supported values: `Achernar`, `Achird`, `Algenib`, `Algieba`, `Alnilam`, `Aoede`, `Autonoe`, `Callirrhoe`, `Charon`, `Despina`, `Enceladus`, `Erinome`, `Fenrir`, `Gacrux`, `Iapetus`, `Kore`, `Laomedeia`, `Leda`, `Orus`, `Pulcherrima`, `Puck`, `Rasalgethi`, `Sadachbia`, `Sadaltager`, `Schedar`, `Sulafat`, `Umbriel`, `Vindemiatrix`, `Zephyr`, `Zubenelgenubi`.

## Credit Billing

Billing is calculated by text length plus style instruction length: `24` credits per `1000` characters.

## Request Examples

### Single speaker with audio tags

Estimated usage: `152` billable characters, `3.648000` credits.

```json theme={null}
{
  "model": "gemini-3-1-flash-tts",
  "callback_url": "https://your-domain.com/callback",
  "input": {
    "text": "Good morning, team. [short pause] Our release is stable, and the customer demo starts in ten minutes.",
    "style_instructions": "Warm, confident product narrator with clear pacing.",
    "voice": "Kore",
    "temperature": 1,
    "output_format": "mp3"
  }
}
```

### Multilingual store assistant

Estimated usage: `185` billable characters, `4.440000` credits.

```json theme={null}
{
  "model": "gemini-3-1-flash-tts",
  "callback_url": "https://your-domain.com/callback",
  "input": {
    "text": "English: Your order is ready for pickup.\nSpanish: Su pedido esta listo para recoger.\nFrench: Votre commande est prete a etre retiree.",
    "style_instructions": "Friendly store assistant voice, natural and concise.",
    "voice": "Zephyr",
    "language_code": "English (US)",
    "temperature": 1,
    "output_format": "wav"
  }
}
```

### Two speaker podcast

Estimated usage: `200` billable characters, `4.800000` credits.

```json theme={null}
{
  "model": "gemini-3-1-flash-tts",
  "callback_url": "https://your-domain.com/callback",
  "input": {
    "text": "Host: Welcome back to Launch Notes. [laughing] Today's build finally passed.\nGuest: Great news. Let's keep the update clear and calm for users.",
    "style_instructions": "Conversational podcast tone with distinct speaker energy.",
    "speakers": [
      {
        "speaker_id": "Host",
        "voice": "Charon"
      },
      {
        "speaker_id": "Guest",
        "voice": "Kore"
      }
    ],
    "temperature": 1,
    "output_format": "ogg_opus"
  }
}
```

## Notes

* PoYo's public parameter name is `text`.
* Query status through the standard task status API.
* Successful responses return `files`, where the generated speech uses `file_type: audio`.


## OpenAPI

````yaml api-manual/music-series/gemini-3-1-flash-tts.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Gemini 3.1 Flash TTS API
  description: Generate expressive multilingual speech using Gemini 3.1 Flash TTS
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
        - Gemini 3.1 Flash TTS
      summary: Submit Gemini 3.1 Flash TTS Task
      description: Convert text inputs into expressive speech audio.
      operationId: submitGemini31FlashTtsTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              single-audio-tags-mp3:
                summary: Single speaker with audio tags (3.648000 credits)
                description: >-
                  152 billable characters: 101 text characters + 51 style
                  instruction characters.
                value:
                  model: gemini-3-1-flash-tts
                  callback_url: https://your-domain.com/callback
                  input:
                    text: >-
                      Good morning, team. [short pause] Our release is stable,
                      and the customer demo starts in ten minutes.
                    style_instructions: Warm, confident product narrator with clear pacing.
                    voice: Kore
                    temperature: 1
                    output_format: mp3
              multilingual-store-wav:
                summary: Multilingual single voice output (4.440000 credits)
                description: >-
                  185 billable characters: 133 text characters + 52 style
                  instruction characters.
                value:
                  model: gemini-3-1-flash-tts
                  callback_url: https://your-domain.com/callback
                  input:
                    text: |-
                      English: Your order is ready for pickup.
                      Spanish: Su pedido esta listo para recoger.
                      French: Votre commande est prete a etre retiree.
                    style_instructions: Friendly store assistant voice, natural and concise.
                    voice: Zephyr
                    language_code: English (US)
                    temperature: 1
                    output_format: wav
              two-speaker-podcast-ogg:
                summary: Two speaker podcast dialogue (4.800000 credits)
                description: >-
                  200 billable characters: 143 text characters + 57 style
                  instruction characters.
                value:
                  model: gemini-3-1-flash-tts
                  callback_url: https://your-domain.com/callback
                  input:
                    text: >-
                      Host: Welcome back to Launch Notes. [laughing] Today's
                      build finally passed.

                      Guest: Great news. Let's keep the update clear and calm
                      for users.
                    style_instructions: Conversational podcast tone with distinct speaker energy.
                    speakers:
                      - speaker_id: Host
                        voice: Charon
                      - speaker_id: Guest
                        voice: Kore
                    temperature: 1
                    output_format: ogg_opus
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
      additionalProperties: false
      properties:
        model:
          type: string
          description: Model identifier.
          enum:
            - gemini-3-1-flash-tts
          example: gemini-3-1-flash-tts
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          $ref: '#/components/schemas/Gemini31FlashTtsInput'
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
              example: '2026-06-25T10:30:00'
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
    Gemini31FlashTtsInput:
      type: object
      required:
        - text
      additionalProperties: false
      properties:
        text:
          type: string
          description: >-
            Text to convert to speech. Supports natural-language style, pace,
            accent, and emotional direction inline, plus expressive audio tags
            such as [sigh], [laughing], [whispering], and [short pause]. For
            multi-speaker synthesis, prefix lines with speaker aliases that
            match speakers[].speaker_id.
          minLength: 1
          maxLength: 50000
          example: >-
            Good morning, team. [short pause] Our release is stable, and the
            customer demo starts in ten minutes.
        style_instructions:
          type: string
          description: >-
            Optional style, delivery, pace, accent, tone, or emotional direction
            applied to the whole request.
          example: Warm, confident product narrator with clear pacing.
        voice:
          $ref: '#/components/schemas/VoiceEnum'
        language_code:
          $ref: '#/components/schemas/LanguageCodeEnum'
        speakers:
          type: array
          description: >-
            Exactly two speaker objects for dialogue. When set, top-level voice
            is ignored. Each speaker_id must contain only letters, numbers, and
            underscores with no whitespace, be unique within the request, and be
            used as a prefix in text.
          minItems: 2
          maxItems: 2
          items:
            $ref: '#/components/schemas/SpeakerConfig'
        temperature:
          type: number
          description: >-
            Controls speech variation from 0 to 2. Higher values can produce
            more varied delivery.
          minimum: 0
          maximum: 2
          default: 1
          example: 1
        output_format:
          type: string
          description: >-
            Audio output format. mp3 is compact and recommended for playback,
            wav is uncompressed for post-production, and ogg_opus balances
            quality and size.
          enum:
            - mp3
            - wav
            - ogg_opus
          default: mp3
          example: mp3
    VoiceEnum:
      type: string
      description: Gemini TTS voice preset.
      enum:
        - Achernar
        - Achird
        - Algenib
        - Algieba
        - Alnilam
        - Aoede
        - Autonoe
        - Callirrhoe
        - Charon
        - Despina
        - Enceladus
        - Erinome
        - Fenrir
        - Gacrux
        - Iapetus
        - Kore
        - Laomedeia
        - Leda
        - Orus
        - Pulcherrima
        - Puck
        - Rasalgethi
        - Sadachbia
        - Sadaltager
        - Schedar
        - Sulafat
        - Umbriel
        - Vindemiatrix
        - Zephyr
        - Zubenelgenubi
      default: Kore
      example: Kore
    LanguageCodeEnum:
      type: string
      description: >-
        Language for multilingual synthesis. If omitted, the model auto-detects
        from text.
      enum:
        - Arabic (Egypt)
        - Bangla (Bangladesh)
        - Dutch (Netherlands)
        - English (India)
        - English (US)
        - French (France)
        - German (Germany)
        - Hindi (India)
        - Indonesian (Indonesia)
        - Italian (Italy)
        - Japanese (Japan)
        - Korean (South Korea)
        - Marathi (India)
        - Polish (Poland)
        - Portuguese (Brazil)
        - Romanian (Romania)
        - Russian (Russia)
        - Spanish (Spain)
        - Tamil (India)
        - Telugu (India)
        - Thai (Thailand)
        - Turkish (Turkey)
        - Ukrainian (Ukraine)
        - Vietnamese (Vietnam)
        - Afrikaans (South Africa)
        - Albanian (Albania)
        - Amharic (Ethiopia)
        - Arabic (World)
        - Armenian (Armenia)
        - Azerbaijani (Azerbaijan)
        - Basque (Spain)
        - Belarusian (Belarus)
        - Bulgarian (Bulgaria)
        - Burmese (Myanmar)
        - Catalan (Spain)
        - Cebuano (Philippines)
        - Chinese Mandarin (China)
        - Chinese Mandarin (Taiwan)
        - Croatian (Croatia)
        - Czech (Czech Republic)
        - Danish (Denmark)
        - English (Australia)
        - English (UK)
        - Estonian (Estonia)
        - Filipino (Philippines)
        - Finnish (Finland)
        - French (Canada)
        - Galician (Spain)
        - Georgian (Georgia)
        - Greek (Greece)
        - Gujarati (India)
        - Haitian Creole (Haiti)
        - Hebrew (Israel)
        - Hungarian (Hungary)
        - Icelandic (Iceland)
        - Javanese (Java)
        - Kannada (India)
        - Konkani (India)
        - Lao (Laos)
        - Latin (Vatican City)
        - Latvian (Latvia)
        - Lithuanian (Lithuania)
        - Luxembourgish (Luxembourg)
        - Macedonian (North Macedonia)
        - Maithili (India)
        - Malagasy (Madagascar)
        - Malay (Malaysia)
        - Malayalam (India)
        - Mongolian (Mongolia)
        - Nepali (Nepal)
        - Norwegian Bokmal (Norway)
        - Norwegian Nynorsk (Norway)
        - Odia (India)
        - Pashto (Afghanistan)
        - Persian (Iran)
        - Portuguese (Portugal)
        - Punjabi (India)
        - Serbian (Serbia)
        - Sindhi (India)
        - Sinhala (Sri Lanka)
        - Slovak (Slovakia)
        - Slovenian (Slovenia)
        - Spanish (Latin America)
        - Spanish (Mexico)
        - Swahili (Kenya)
        - Swedish (Sweden)
        - Urdu (Pakistan)
      example: English (US)
    SpeakerConfig:
      type: object
      required:
        - voice
        - speaker_id
      additionalProperties: false
      properties:
        voice:
          $ref: '#/components/schemas/VoiceEnum'
        speaker_id:
          type: string
          description: >-
            Alias containing only letters, numbers, and underscores with no
            whitespace, unique within the request, used to identify this speaker
            as a prefix in the text field.
          pattern: ^[A-Za-z0-9_]+$
          example: Host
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