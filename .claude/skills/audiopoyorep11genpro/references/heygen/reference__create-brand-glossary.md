> ## Documentation Index
> Fetch the complete documentation index at: https://heygen-1fa696a7.mintlify.site/llms.txt
> Use this file to discover all available pages before exploring further.

# Create Brand Glossary

> Creates a brand glossary. Pass the returned `brand_glossary_id` when creating a video or translation to apply it. `name` must be unique in the workspace, ignoring case; a duplicate returns 409. Term lists are optional and can be added later with PATCH.



## OpenAPI

````yaml /openapi/external-api.json post /v3/brand-glossaries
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
  /v3/brand-glossaries:
    post:
      tags:
        - Brand
      summary: Create Brand Glossary
      description: >-
        Creates a brand glossary. Pass the returned `brand_glossary_id` when
        creating a video or translation to apply it. `name` must be unique in
        the workspace, ignoring case; a duplicate returns 409. Term lists are
        optional and can be added later with PATCH.
      operationId: createBrandGlossary
      parameters:
        - $ref: '#/components/parameters/IdempotencyKey'
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateBrandGlossaryRequest'
      responses:
        '201':
          description: Created.
          content:
            application/json:
              schema:
                type: object
                properties:
                  data:
                    $ref: '#/components/schemas/BrandGlossaryDetail'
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
                  message: '''name'' must be between 1 and 64 characters.'
                  param: name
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
        '409':
          description: >-
            Conflict — either the request conflicts with existing state, or a
            prior request with this `Idempotency-Key` is still in progress
            (`request_in_progress`).
          content:
            application/json:
              schema:
                type: object
                properties:
                  error:
                    $ref: '#/components/schemas/StandardAPIError'
              examples:
                conflict:
                  summary: Resource conflict
                  value:
                    error:
                      code: conflict
                      message: A brand glossary with this name already exists.
                      param: null
                      doc_url: null
                request_in_progress:
                  summary: Concurrent retry with same Idempotency-Key
                  value:
                    error:
                      code: request_in_progress
                      message: >-
                        A request with this Idempotency-Key is already in
                        progress. Retry shortly.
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
      security:
        - ApiKeyAuth: []
        - BearerAuth: []
components:
  parameters:
    IdempotencyKey:
      name: Idempotency-Key
      in: header
      required: false
      description: >-
        Optional client-supplied key for safely retrying mutations. Subsequent
        calls within 24 hours that share this key replay the original response —
        even if the request body differs slightly (a warning is logged). A retry
        that arrives while the original is still in flight gets a 409
        `request_in_progress`. Keys must be 1–255 characters from
        `[A-Za-z0-9_:.-]`; a UUID is a safe default. Scope is per-endpoint and
        per-resource: the same key on a different route or path parameter is
        independent.
      schema:
        type: string
        pattern: ^[A-Za-z0-9_\-:.]{1,255}$
        maxLength: 255
        minLength: 1
      example: 550e8400-e29b-41d4-a716-446655440000
  schemas:
    CreateBrandGlossaryRequest:
      additionalProperties: false
      description: Request body for POST /v3/brand-glossaries.
      properties:
        name:
          description: >-
            Display name for the glossary. Surrounding whitespace is removed,
            and the trimmed name must be 1-64 characters and unique within your
            workspace, compared without regard to case.
          maxLength: 64
          minLength: 1
          title: Name
          type: string
        terms:
          default: []
          description: >-
            Term-to-pronunciation mappings. Omit it, or pass an empty array, to
            create a glossary you fill in later.
          items:
            $ref: '#/components/schemas/BrandGlossaryTermWrite'
          title: Terms
          type: array
        do_not_translate_terms:
          default: []
          description: >-
            Terms to keep untranslated when this glossary is used by a
            translation feature. Omit it, or pass an empty array, to add none.
          items:
            $ref: '#/components/schemas/DoNotTranslateEntryWrite'
          title: Do Not Translate Terms
          type: array
        forced_translations:
          default: []
          description: >-
            Force Translate rules: terms translated into an exact replacement
            when this glossary is used by a translation feature. Omit it, or
            pass an empty array, to add none. A term should not appear in both
            this list and `do_not_translate_terms`; behavior is undefined if it
            does.
          items:
            $ref: '#/components/schemas/ForcedTranslationEntryWrite'
          title: Forced Translations
          type: array
      required:
        - name
      title: CreateBrandGlossaryRequest
      type: object
    BrandGlossaryDetail:
      description: >-
        A single brand glossary with its full term list (GET
        /v3/brand-glossaries/{id}).
      properties:
        brand_glossary_id:
          description: >-
            Unique brand glossary ID. Pass it as `brand_glossary_id` when
            creating a video or translation to apply this glossary.
          title: Brand Glossary Id
          type: string
        name:
          description: Display name of the brand glossary.
          title: Name
          type: string
        created_at:
          description: Creation timestamp (UTC).
          format: date-time
          title: Created At
          type: string
        updated_at:
          description: Last update timestamp (UTC).
          format: date-time
          title: Updated At
          type: string
        terms:
          description: >-
            Every term mapping in this glossary. Empty when the glossary has no
            terms yet, in which case applying it has no effect.
          items:
            $ref: '#/components/schemas/BrandGlossaryTerm'
          title: Terms
          type: array
        do_not_translate_terms:
          default: null
          description: Don't Translate rules in this glossary. Omitted when it has none.
          items:
            $ref: '#/components/schemas/DoNotTranslateEntry'
          title: Do Not Translate Terms
          type: array
        forced_translations:
          default: null
          description: >-
            Force Translate rules in this glossary. Omitted when it has none. A
            term should not appear in both this list and
            `do_not_translate_terms`; behavior is undefined if it does.
          items:
            $ref: '#/components/schemas/ForcedTranslationEntry'
          title: Forced Translations
          type: array
      required:
        - brand_glossary_id
        - name
        - created_at
        - updated_at
        - terms
      title: BrandGlossaryDetail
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
    BrandGlossaryTermWrite:
      description: >-
        One glossary entry as accepted on POST / PATCH: a written term and how
        it should be spoken.
      properties:
        term:
          description: >-
            The term as written in a script, matched case-insensitively.
            Surrounding whitespace is removed and the trimmed value must be
            non-empty.
          minLength: 1
          title: Term
          type: string
        pronunciation:
          description: >-
            Respelling handed to the speech synthesizer in place of `term` (for
            example 'hey-jen' for 'HeyGen'). Affects generated audio only —
            captions and subtitles keep the original `term` spelling.
            Surrounding whitespace is removed and the trimmed value must be
            non-empty.
          minLength: 1
          title: Pronunciation
          type: string
      required:
        - term
        - pronunciation
      title: BrandGlossaryTermWrite
      type: object
    DoNotTranslateEntryWrite:
      additionalProperties: false
      description: One Don't Translate rule as accepted on POST / PATCH bodies.
      properties:
        term:
          description: >-
            A term to keep untranslated. When this glossary is used by a
            translation feature, each occurrence of the term — matched
            case-insensitively — is kept untranslated in every target language.
            Surrounding whitespace is removed and the trimmed value must be
            non-empty.
          minLength: 1
          title: Term
          type: string
      required:
        - term
      title: DoNotTranslateEntryWrite
      type: object
    ForcedTranslationEntryWrite:
      additionalProperties: false
      description: One Force Translate rule as accepted on POST / PATCH bodies.
      properties:
        term:
          description: >-
            The term to replace, matched in the source text case-insensitively.
            Surrounding whitespace is removed and the trimmed value must be
            non-empty.
          minLength: 1
          title: Term
          type: string
        translation:
          description: >-
            The exact text used in place of `term` in the translated output, in
            every target language. Inserted verbatim: grammatical inflection
            (case, gender, number) is not adapted to the surrounding sentence.
            Surrounding whitespace is removed and the trimmed value must be
            non-empty.
          minLength: 1
          title: Translation
          type: string
      required:
        - term
        - translation
      title: ForcedTranslationEntryWrite
      type: object
    BrandGlossaryTerm:
      description: 'One glossary entry: a written term and how it should be spoken.'
      properties:
        term:
          description: The term as written in a script, matched case-insensitively.
          title: Term
          type: string
        pronunciation:
          description: >-
            Respelling handed to the speech synthesizer in place of `term` (for
            example 'hey-jen' for 'HeyGen'). Affects generated audio only —
            captions and subtitles keep the original `term` spelling.
          title: Pronunciation
          type: string
      required:
        - term
        - pronunciation
      title: BrandGlossaryTerm
      type: object
    DoNotTranslateEntry:
      description: >-
        One Don't Translate rule: a term kept untranslated when content is
        translated.
      properties:
        term:
          description: >-
            A term to keep untranslated. When this glossary is used by a
            translation feature, each occurrence of the term — matched
            case-insensitively — is kept untranslated in every target language.
          title: Term
          type: string
      required:
        - term
      title: DoNotTranslateEntry
      type: object
    ForcedTranslationEntry:
      description: >-
        One Force Translate rule: a term and the exact translation that replaces
        it.
      properties:
        term:
          description: The term to replace, matched in the source text case-insensitively.
          title: Term
          type: string
        translation:
          description: >-
            The exact text used in place of `term` in the translated output, in
            every target language. Inserted verbatim: grammatical inflection
            (case, gender, number) is not adapted to the surrounding sentence.
          title: Translation
          type: string
      required:
        - term
        - translation
      title: ForcedTranslationEntry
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