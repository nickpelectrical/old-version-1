> ## Documentation Index
> Fetch the complete documentation index at: https://heygen-1fa696a7.mintlify.site/llms.txt
> Use this file to discover all available pages before exploring further.

# Generate Speech

> Synthesizes speech from text with a catalog voice and returns an audio URL, its duration and optional word timestamps. Omit engine to use the voice's saved default and settings, or set it per request; choose an ElevenLabs model with settings: {model_id: 'eleven_v4'}. Requests that omit engine use Orca for most public catalog voices. Pass engine: 'starfish' to explicitly request Starfish. A professional HeyGen Voice clone is synthesized by POST /v3/models/audio/tts instead. HTTP 400: the saved default or explicit engine is unsupported, not allowed on your plan, or incompatible with the requested locale or language. HTTP 403 (ai_vendor_access_restricted): workspace vendor policy blocks ElevenLabs and all of its model variants.



## OpenAPI

````yaml /openapi/external-api.json post /v3/voices/speech
openapi: 3.1.0
info:
  title: HeyGen External API
  version: 1.0.0
  description: >-
    HeyGen's external API for programmatic AI video creation. See
    https://docs.heygen.com for full documentation.
  contact:
    name: HeyGen Product Infra
    url: https://heygen.com
servers:
  - url: https://api.heygen.com
    description: Production
security:
  - ApiKeyAuth: []
  - BearerAuth: []
tags:
  - name: Video Agent
    description: Create videos from text prompts using AI
  - name: Videos
    description: Create, list, retrieve, and delete videos
  - name: Templates
    description: Generate videos from reusable templates by replacing their variables
  - name: Voices
    description: Text-to-speech and voice management
  - name: Audio
    description: Search the background-music and sound-effects catalog
  - name: Video Translate
    description: Translate videos into other languages
  - name: AI Clipping
    description: Turn long-form videos into ready-to-share short clips with captions
  - name: Batches
    description: Create and track batches of videos.
  - name: Video Translation Batches
    description: Create and track batches of video translations.
  - name: Lipsync Batches
    description: Create and track batches of lipsyncs.
  - name: Asset Batches
    description: Create and track batches of direct-to-S3 asset uploads.
  - name: User
    description: Account information and billing
  - name: API Keys
    description: Inspect the API key authenticating the current request
  - name: Avatars
    description: List and manage avatars and looks
  - name: Assets
    description: Upload files for use in video creation
  - name: Folders
    description: >-
      Create folders to organize videos and translations in the workspace, and
      look up any folder, Assets library folders included, by id
  - name: Webhooks
    description: Manage webhook endpoints and events
  - name: Lipsync
    description: Dub or replace audio on existing videos
  - name: Brand
    description: >-
      Brand-related resources — brand kits (colors, fonts, logos) and brand
      glossaries (custom term translations)
  - name: HyperFrames
    description: Render HyperFrames composition zips into video — separate from /v3/videos
  - name: Models
    description: ''
  - name: Filler Word Removal
    description: ''
paths:
  /v3/voices/speech:
    post:
      tags:
        - Voices
      summary: Generate Speech
      description: >-
        Synthesizes speech from text with a catalog voice and returns an audio
        URL, its duration and optional word timestamps. Omit engine to use the
        voice's saved default and settings, or set it per request; choose an
        ElevenLabs model with settings: {model_id: 'eleven_v4'}. Requests that
        omit engine use Orca for most public catalog voices. Pass engine:
        'starfish' to explicitly request Starfish. A professional HeyGen Voice
        clone is synthesized by POST /v3/models/audio/tts instead. HTTP 400: the
        saved default or explicit engine is unsupported, not allowed on your
        plan, or incompatible with the requested locale or language. HTTP 403
        (ai_vendor_access_restricted): workspace vendor policy blocks ElevenLabs
        and all of its model variants.
      operationId: createSpeechV3
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateSpeechV3Request'
      responses:
        '200':
          description: Successful response
          content:
            application/json:
              schema:
                type: object
                properties:
                  data:
                    $ref: '#/components/schemas/CreateSpeechV3ResponseData'
        '400':
          description: Invalid request parameters
          content:
            application/json:
              schema:
                type: object
                properties:
                  error:
                    $ref: '#/components/schemas/StandardAPIError'
              example:
                error:
                  code: invalid_parameter
                  message: '''voice_id'' is required.'
                  param: voice_id
                  doc_url: null
        '401':
          description: Authentication failed
          content:
            application/json:
              schema:
                type: object
                properties:
                  error:
                    $ref: '#/components/schemas/StandardAPIError'
              example:
                error:
                  code: unauthorized
                  message: Invalid or expired API key. Verify your x-api-key header.
                  param: null
                  doc_url: null
        '403':
          description: Forbidden
          content:
            application/json:
              schema:
                type: object
                properties:
                  error:
                    $ref: '#/components/schemas/StandardAPIError'
              example:
                error:
                  code: ai_vendor_access_restricted
                  message: >-
                    Workspace AI vendor policy blocks elevenlabs for this
                    request.
                  param: null
                  doc_url: null
        '429':
          description: Rate limit exceeded
          content:
            application/json:
              schema:
                type: object
                properties:
                  error:
                    $ref: '#/components/schemas/StandardAPIError'
              example:
                error:
                  code: rate_limit_exceeded
                  message: >-
                    Too many requests. Retry after the duration specified in the
                    Retry-After header.
                  param: null
                  doc_url: null
          headers:
            Retry-After:
              description: Seconds to wait before retrying
              schema:
                type: integer
        '502':
          description: >-
            Upstream dependency failed — the request did not complete and is
            safe to retry.
          content:
            application/json:
              schema:
                type: object
                properties:
                  error:
                    $ref: '#/components/schemas/StandardAPIError'
              example:
                error:
                  code: voice_provider_error
                  message: >-
                    Our voice service is temporarily unavailable. Please try
                    again in a moment.
                  param: null
                  doc_url: null
        '504':
          description: >-
            Upstream dependency timed out — the request did not complete and is
            safe to retry.
          content:
            application/json:
              schema:
                type: object
                properties:
                  error:
                    $ref: '#/components/schemas/StandardAPIError'
              example:
                error:
                  code: gateway_timeout
                  message: >-
                    Our voice service is temporarily unavailable. Please try
                    again in a moment.
                  param: null
                  doc_url: null
      security:
        - ApiKeyAuth: []
        - BearerAuth: []
components:
  schemas:
    CreateSpeechV3Request:
      additionalProperties: false
      properties:
        text:
          description: >-
            Text to synthesize (1-5000 characters). Break tags must express time
            in seconds (for example, <break time="0.35s"/>); millisecond values
            are not supported.
          maxLength: 5000
          minLength: 1
          title: Text
          type: string
        voice_id:
          description: >-
            Voice ID from the voice catalog. Professional voice clones use model
            speech generation instead.
          title: Voice Id
          type: string
        input_type:
          default: text
          description: >-
            Type of the input: 'text' for plain text, 'ssml' for SSML markup.
            Defaults to 'text'.
          title: Input Type
          type: string
        speed:
          default: 1
          description: Speed multiplier (0.5-2.0).
          maximum: 2
          minimum: 0.5
          title: Speed
          type: number
        language:
          anyOf:
            - type: string
            - type: 'null'
          default: null
          description: >-
            Base language code (e.g. 'en', 'pt', 'zh'). Optional — auto-detected
            from text when omitted.
          title: Language
        locale:
          anyOf:
            - type: string
            - type: 'null'
          default: null
          description: >-
            Locale tag for Starfish (e.g. 'zh-HK'). ElevenLabs does not support
            locale selection; use language instead.
          title: Locale
        force_regenerate:
          default: false
          description: >-
            Bypass HeyGen's speech cache and request fresh synthesis. Normal
            speech quota applies. Defaults to false.
          title: Force Regenerate
          type: boolean
          x-mcp-omit-default: true
        engine:
          anyOf:
            - $ref: '#/components/schemas/SpeechEngine'
            - type: 'null'
          default: null
          description: >-
            Speech engine override for this request only. Omit to use the
            voice's saved default, including your saved preference. Voices
            without a concrete saved default retain Starfish. Unsupported
            defaults or overrides return an error; engines are never silently
            substituted. Orca is the HeyGen voice engine. ElevenLabs model
            variants are selected through settings.model_id. The deprecated
            elevenlabs_v3 engine retains its existing behavior while callers and
            saved defaults migrate.
        settings:
          anyOf:
            - $ref: '#/components/schemas/ElevenLabsSpeechSettings'
            - type: 'null'
          default: null
          description: >-
            Request-only ElevenLabs model settings. Applied after saved
            preferences; valid for elevenlabs or the deprecated elevenlabs_v3
            compatibility engine.
      required:
        - text
        - voice_id
      title: CreateSpeechV3Request
      type: object
    CreateSpeechV3ResponseData:
      properties:
        audio_url:
          description: URL of the generated audio file.
          examples:
            - https://files.heygen.ai/audio/tts_abc123.mp3
          title: Audio Url
          type: string
        duration:
          description: Duration of the audio in seconds.
          examples:
            - 4.5
          title: Duration
          type: number
        request_id:
          anyOf:
            - type: string
            - type: 'null'
          default: null
          description: Unique identifier for this generation request.
          examples:
            - req_abc123
          title: Request Id
        word_timestamps:
          anyOf:
            - items:
                $ref: '#/components/schemas/WordWithTimestamp'
              type: array
            - type: 'null'
          default: null
          description: Word-level timing data.
          title: Word Timestamps
        engine:
          $ref: '#/components/schemas/SpeechEngine'
          description: Engine selected for this speech generation.
      required:
        - audio_url
        - duration
        - engine
      title: CreateSpeechV3ResponseData
      type: object
    StandardAPIError:
      type: object
      properties:
        code:
          type: string
          description: Machine-readable error code
          example: invalid_parameter
        message:
          type: string
          description: Human-readable error message
          example: Video not found
        param:
          type:
            - string
            - 'null'
          description: Which request field caused the error
        doc_url:
          type:
            - string
            - 'null'
          description: Link to error documentation
        errors:
          type: array
          description: >-
            Per-item error details for batch/multi-node failures (e.g. graph
            compilation errors by node).
          items:
            $ref: '#/components/schemas/StandardAPIErrorDetail'
      required:
        - code
        - message
    SpeechEngine:
      enum:
        - starfish
        - orca
        - elevenlabs
        - elevenlabs_v3
      title: SpeechEngine
      type: string
    ElevenLabsSpeechSettings:
      additionalProperties: false
      properties:
        model_id:
          description: >-
            ElevenLabs model for this request only. Omit settings to retain the
            voice's saved model preference.
          enum:
            - eleven_multilingual_v2
            - eleven_flash_v2
            - eleven_flash_v2_5
            - eleven_turbo_v2_5
            - eleven_v3
            - eleven_v4
          title: Model Id
          type: string
      required:
        - model_id
      title: ElevenLabsSpeechSettings
      type: object
    WordWithTimestamp:
      description: Word-level timing data from TTS generation.
      properties:
        word:
          description: The word.
          examples:
            - Hello
          title: Word
          type: string
        start:
          description: Start time in seconds.
          examples:
            - 0
          title: Start
          type: number
        end:
          description: End time in seconds.
          examples:
            - 0.35
          title: End
          type: number
      required:
        - word
        - start
        - end
      title: WordWithTimestamp
      type: object
    StandardAPIErrorDetail:
      type: object
      properties:
        code:
          type: string
          description: Machine-readable error code
          example: unknown_node_type
        message:
          type: string
          description: Human-readable error message
          example: Unknown node type
        node_id:
          type: string
          description: Graph node id this error pertains to, if applicable
        port:
          type: string
          description: Port name on the node this error pertains to, if applicable
        path:
          type: string
          description: Field path within the item this error pertains to, if applicable
      required:
        - code
        - message
  securitySchemes:
    ApiKeyAuth:
      type: apiKey
      in: header
      name: x-api-key
      description: HeyGen API key. Obtain from your HeyGen dashboard.
    BearerAuth:
      type: http
      scheme: bearer
      description: OAuth2 bearer token.

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.