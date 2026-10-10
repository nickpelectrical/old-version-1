> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Query Music Detail

> Query detailed results of music generation tasks

## Usage Guide

* All POST submission requests in the Music Series can query their results through this endpoint. Different models return different [response fields](#response-fields-files-data).

## Parameter Details

* `task_id` (required): The unique task identifier returned from the music generation submission endpoint

## Developer Notes

* Poll this endpoint to check task completion status
* The `files` array is normally empty until completion. Voice tasks may expose intermediate `voice_status` or `validate_info` while still running.
* When a task fails, check the `error_message` field for details
* Multiple audio files may be returned for a single task as variations are generated
* `minimax-music-2.6` detail responses return `audio_id`, `audio_url`, `title`, `duration`, and `prompt`
* `credits_amount` is returned at the task level, alongside `task_id`, `status`, and `files`. It is not repeated inside each item in `files`.

## Response Fields (task data)

| Field | Type | Description |
| - | - | - |
| `task_id` | string | Unique task identifier |
| `status` | string | Task status: `not_started`, `running`, `finished`, `failed` |
| `credits_amount` | number | Credits charged for the task |
| `progress` | number | Current task progress from 0 to 100 |
| `files` | array | Generated music result files or task-specific result objects |
| `created_time` | string | ISO 8601 timestamp when the task was created |
| `error_message` | string \| null | Error message when the task failed |

## Response Fields (files data)

The `files` array content varies depending on which model created the task.

| Model | Field | Type | Description |
| - | - | - | - |
| `generate-music`, `extend-music`, `upload-and-cover-audio`, `upload-and-extend-audio`, `add-instrumental`, `add-vocals`, `replace-section` | `audio_id` | string | Unique identifier for the audio file |
| `generate-music`, `extend-music`, `upload-and-cover-audio`, `upload-and-extend-audio`, `add-instrumental`, `add-vocals`, `replace-section` | `audio_url` | string | Direct download URL for the audio file |
| `generate-music`, `extend-music`, `upload-and-cover-audio`, `upload-and-extend-audio`, `add-instrumental`, `add-vocals`, `replace-section` | `image_url` | string | Cover image URL |
| `generate-music`, `extend-music`, `upload-and-cover-audio`, `upload-and-extend-audio`, `add-instrumental`, `add-vocals`, `replace-section` | `title` | string | Track title |
| `generate-music`, `extend-music`, `upload-and-cover-audio`, `upload-and-extend-audio`, `add-instrumental`, `add-vocals`, `replace-section` | `tags` | string | Style tags |
| `generate-music`, `extend-music`, `upload-and-cover-audio`, `upload-and-extend-audio`, `add-instrumental`, `add-vocals`, `replace-section` | `duration` | number | Audio duration in seconds |
| `generate-music`, `extend-music`, `upload-and-cover-audio`, `upload-and-extend-audio`, `add-instrumental`, `add-vocals`, `replace-section` | `prompt` | string | Generation prompt used |
| `generate-mashup`, `generate-sounds` | `audio_id`, `audio_url`, `stream_audio_url`, `image_url`, `title`, `tags`, `prompt`, `duration` | mixed | Generated audio fields when available |
| Standard music results | `model_name`, `source_audio_url`, `source_image_url`, `source_stream_audio_url` | string | Model and derivative source metadata when available |
| `minimax-music-2.6` | `audio_id` | string | Unique identifier for the generated audio file |
| `minimax-music-2.6` | `audio_url` | string | Direct download URL for the generated audio file |
| `minimax-music-2.6` | `title` | string | Track title derived from the submitted prompt |
| `minimax-music-2.6` | `duration` | number | Audio duration in seconds |
| `minimax-music-2.6` | `prompt` | string | Original prompt used for generation |
| `get-timestamped-lyrics` | `timestampe_lyrics` | string | Lyrics with timestamps |
| `generate-lyrics` | `title` | string | Lyrics title |
| `generate-lyrics` | `text` | string | Complete lyrics content |
| `boost-music-style` | `style` | string | Enhanced music style |
| `convert-to-wav` | `wav_url` | string | URL to converted WAV file |
| `separate-vocals` | `separate_vocals` | object | Separated audio URLs. [See details](#separate-vocals) |
| `upload-and-separate-vocals` | `vocal_removal` | object | Separated stem URLs. [See details](#upload-and-separate-vocals) |
| `stem-split` | `stem_split` | object | Full stem separation URLs. [See details](#stem-split) |
| `generate-music-cover` | `generate_cover` | array | Generated cover images. [See details](#generate-music-cover) |
| `generate-persona` | `persona_id` | string | Generated persona identifier |
| `create-music-video` | `video_url` | string | Generated video URL |
| `suno-voice-validate`, `suno-voice-regenerate` | `validate_info`, `voice_status` | string \| null | Verification phrase and current validation state |
| `suno-voice-generate` | `voice_id`, `voice_status` | string \| null | Generated voice identifier and creation state |
| `suno-voice-check` | `is_available` | boolean | Whether the generated voice can currently be used |
| Suno Voice tasks | `error_message`, `error_code` | string/number \| null | Structured error details when available |

### Voice Generate result example

```json theme={null}
{"task_id":"POYO_VOICE_GENERATE_TASK","status":"finished","credits_amount":0,"progress":100,"files":[{"voice_status":"success","voice_id":"voice_abc123"}],"error_message":null}
```

### Voice Validate or Regenerate result example

```json theme={null}
{"task_id":"POYO_VOICE_VALIDATE_TASK","status":"finished","credits_amount":0,"progress":100,"files":[{"voice_status":"wait_validating","validate_info":"Read the displayed verification phrase clearly."}],"error_message":null}
```

### Voice Check result example

```json theme={null}
{"task_id":"POYO_VOICE_CHECK_TASK","status":"finished","credits_amount":0,"progress":100,"files":[{"is_available":true}],"error_message":null}
```

### JSON Field Details

#### separate-vocals

`separate_vocals` fields:

* `vocal_url` - URL to the extracted vocal track
* `instrumental_url` - URL to the instrumental track

#### upload-and-separate-vocals

`vocal_removal` fields:

* `bass` - URL to the bass track
* `drums` - URL to the drums track
* `piano` - URL to the piano track
* `guitar` - URL to the guitar track
* `vocals` - URL to the vocals track
* `other` - URL to other audio elements

#### stem-split

`stem_split` fields:

* `backing_vocals_url` - URL to backing vocals
* `bass_url` - URL to bass track
* `brass_url` - URL to brass instruments
* `drums_url` - URL to drums track
* `fx_url` - URL to sound effects
* `guitar_url` - URL to guitar track
* `keyboard_url` - URL to keyboard track
* `percussion_url` - URL to percussion track
* `strings_url` - URL to strings track
* `synth_url` - URL to synthesizer track
* `vocal_url` - URL to main vocals
* `woodwinds_url` - URL to woodwinds track
* `piano_url` - URL to piano track

#### generate-music-cover

`generate_cover` is a JSON array containing cover image objects:

* `file_url` - URL to the generated cover image
* `file_type` - File type (for example, `image`)


## OpenAPI

````yaml api-manual/music-series/query-music-detail.json GET /api/generate/detail/music
openapi: 3.0.0
info:
  title: PoYo AI - Query Music Detail API
  description: Query detailed results of music generation tasks
  version: 1.0.0
servers:
  - url: https://api.poyo.ai
    description: Production server
security:
  - BearerAuth: []
paths:
  /api/generate/detail/music:
    get:
      tags:
        - Music Generation
      summary: Query Music Generation Detail
      description: Retrieve detailed results and status of a music generation task
      operationId: queryMusicDetail
      parameters:
        - name: task_id
          in: query
          required: true
          schema:
            type: string
          description: >-
            Unique task identifier returned from the music generation submission
            endpoint.
          example: 8FDN1I7M7Q68DDG8
      responses:
        '200':
          description: Task detail retrieved successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DetailResponse'
              examples:
                generate-music:
                  summary: Music Generation (generate-music, extend-music, etc.)
                  value:
                    code: 200
                    data:
                      task_id: 8FDN1I7M7Q68DDG8
                      status: finished
                      credits_amount: 10
                      files:
                        - audio_id: 62e4542a-73be-44e1-b397-7716ee7505c6
                          audio_url: >-
                            https://storage.poyo.ai/audio/8FDN1I7M7Q68DDG8/20251125113627_QIivN2_tmphb8rgpeb_audio_62e4542a-73be-44e1-b397-7716ee7505c6.mp3
                          image_url: >-
                            https://storage.poyo.ai/audio/8FDN1I7M7Q68DDG8/20251125113628_4DfWp6_tmpz72j05o5_cover_62e4542a-73be-44e1-b397-7716ee7505c6.jpeg
                          title: Peaceful Piano Meditation
                          tags: Classical
                          duration: 240
                          prompt: ''
                        - audio_id: 8e755734-a840-4c13-beac-b9f1044979ca
                          audio_url: >-
                            https://storage.poyo.ai/audio/8FDN1I7M7Q68DDG8/20251125113630_x7VTpV_tmpvsijwxa6_audio_8e755734-a840-4c13-beac-b9f1044979ca.mp3
                          image_url: >-
                            https://storage.poyo.ai/audio/8FDN1I7M7Q68DDG8/20251125113631_3MTe5V_tmp98wzcx2m_cover_8e755734-a840-4c13-beac-b9f1044979ca.jpeg
                          title: Peaceful Piano Meditation
                          tags: Classical
                          duration: 130
                          prompt: ''
                      created_time: '2025-11-25T08:50:13'
                      error_message: null
                minimax-music-2.6:
                  summary: MiniMax Music 2.6
                  value:
                    code: 200
                    data:
                      task_id: task-unified-1757165031-uyujaw3d
                      status: finished
                      credits_amount: 8
                      files:
                        - audio_id: task-unified-1757165031-uyujaw3d_audio
                          audio_url: >-
                            https://storage.poyo.ai/audios/task-unified-1757165031-uyujaw3d/output.mp3
                          title: City pop, 80s retro, groovy synth bass
                          duration: 0
                          prompt: City pop, 80s retro, groovy synth bass
                      created_time: '2026-04-15T10:30:00'
                      error_message: null
                get-timestamped-lyrics:
                  summary: Timestamped Lyrics
                  value:
                    code: 200
                    data:
                      task_id: 8FDN1I7M7Q68DDG8
                      status: finished
                      credits_amount: 1
                      files:
                        - timestampe_lyrics: |-
                            [00:00.00] First line of lyrics
                            [00:05.23] Second line of lyrics
                      created_time: '2025-11-25T08:50:13'
                      error_message: null
                generate-lyrics:
                  summary: Generated Lyrics
                  value:
                    code: 200
                    data:
                      task_id: 8FDN1I7M7Q68DDG8
                      status: finished
                      credits_amount: 1
                      files:
                        - title: Peaceful Piano Meditation
                          text: Peaceful Piano Meditation lyrics content...
                      created_time: '2025-11-25T08:50:13'
                      error_message: null
                boost-music-style:
                  summary: Music Style Enhancement
                  value:
                    code: 200
                    data:
                      task_id: 8FDN1I7M7Q68DDG8
                      status: finished
                      credits_amount: 1
                      files:
                        - style: Enhanced music style result
                      created_time: '2025-11-25T08:50:13'
                      error_message: null
                generate-music-cover:
                  summary: Music Cover Image
                  value:
                    code: 200
                    data:
                      task_id: 8FDN1I7M7Q68DDG8
                      status: finished
                      credits_amount: 2
                      files:
                        - generate_cover:
                            - file_url: >-
                                https://storage.poyo.ai/audio/0JQHD119NP7B5KLE/cover_1.png
                              file_type: image
                            - file_url: >-
                                https://storage.poyo.ai/audio/0JQHD119NP7B5KLE/cover_2.png
                              file_type: image
                      created_time: '2025-11-25T08:50:13'
                      error_message: null
                generate-persona:
                  summary: Generated Persona
                  value:
                    code: 200
                    data:
                      task_id: 8FDN1I7M7Q68DDG8
                      status: finished
                      credits_amount: 1
                      files:
                        - persona_id: persona_abc123
                      created_time: '2025-11-25T08:50:13'
                      error_message: null
                convert-to-wav:
                  summary: WAV Conversion
                  value:
                    code: 200
                    data:
                      task_id: 8FDN1I7M7Q68DDG8
                      status: finished
                      credits_amount: 1
                      files:
                        - wav_url: >-
                            https://storage.poyo.ai/audio/8FDN1I7M7Q68DDG8/output.wav
                      created_time: '2025-11-25T08:50:13'
                      error_message: null
                separate-vocals:
                  summary: Vocal Separation
                  value:
                    code: 200
                    data:
                      task_id: 8FDN1I7M7Q68DDG8
                      status: finished
                      credits_amount: 2
                      files:
                        - separate_vocals:
                            vocal_url: xx
                            instrumental_url: yy
                      created_time: '2025-11-25T08:50:13'
                      error_message: null
                upload-and-separate-vocals:
                  summary: Upload & Separate Vocals
                  value:
                    code: 200
                    data:
                      task_id: 8FDN1I7M7Q68DDG8
                      status: finished
                      credits_amount: 2
                      files:
                        - vocal_removal:
                            bass: https://storage.poyo.ai/audio/bass.mp3
                            drums: https://storage.poyo.ai/audio/drums.mp3
                            piano: https://storage.poyo.ai/audio/piano.mp3
                            guitar: https://storage.poyo.ai/audio/guitar.mp3
                            vocals: https://storage.poyo.ai/audio/vocals.mp3
                            other: https://storage.poyo.ai/audio/other.mp3
                      created_time: '2025-11-25T08:50:13'
                      error_message: null
                stem-split:
                  summary: Stem Split (Full Separation)
                  value:
                    code: 200
                    data:
                      task_id: 8FDN1I7M7Q68DDG8
                      status: finished
                      credits_amount: 2
                      files:
                        - stem_split:
                            backing_vocals_url: ''
                            bass_url: ''
                            brass_url: ''
                            drums_url: ''
                            fx_url: ''
                            guitar_url: ''
                            keyboard_url: ''
                            percussion_url: ''
                            strings_url: ''
                            synth_url: ''
                            vocal_url: ''
                            woodwinds_url: ''
                      created_time: '2025-11-25T08:50:13'
                      error_message: null
                suno-voice-generate:
                  summary: Suno Voice Generate result
                  value:
                    code: 200
                    data:
                      task_id: POYO_VOICE_GENERATE_TASK
                      status: finished
                      credits_amount: 0
                      progress: 100
                      files:
                        - voice_status: success
                          voice_id: voice_abc123
                      created_time: '2026-08-26T10:00:00'
                      error_message: null
                suno-voice-check:
                  summary: Suno Voice Check result
                  value:
                    code: 200
                    data:
                      task_id: POYO_VOICE_CHECK_TASK
                      status: finished
                      credits_amount: 0
                      progress: 100
                      files:
                        - is_available: true
                      created_time: '2026-08-26T10:01:00'
                      error_message: null
                create-music-video:
                  summary: Music Video Generation
                  value:
                    code: 200
                    data:
                      task_id: 8FDN1I7M7Q68DDG8
                      status: finished
                      credits_amount: 5
                      files:
                        - video_url: >-
                            https://storage.poyo.ai/video/8FDN1I7M7Q68DDG8/music_video.mp4
                      created_time: '2025-11-25T08:50:13'
                      error_message: null
                failed:
                  summary: Failed Task
                  value:
                    code: 200
                    data:
                      task_id: task-unified-1757165031-uyujaw3d
                      status: failed
                      credits_amount: 0
                      files: []
                      created_time: '2025-11-12T10:30:00'
                      error_message: The prompt violates our content policy
components:
  schemas:
    DetailResponse:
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
            - credits_amount
            - files
            - created_time
          properties:
            task_id:
              type: string
              example: 8FDN1I7M7Q68DDG8
              description: Unique task identifier
            status:
              type: string
              enum:
                - not_started
                - running
                - finished
                - failed
              example: finished
              description: |-
                Current status of the task.

                - `not_started`: Task is queued but not yet processing
                - `running`: Task is currently being processed
                - `finished`: Task completed successfully
                - `failed`: Task failed due to an error
            credits_amount:
              type: number
              example: 10
              description: >-
                Credits charged for the task. This field is returned at the task
                level and is not repeated inside `files`.
            progress:
              type: number
              minimum: 0
              maximum: 100
              example: 100
              description: >-
                Current task progress. Voice tasks may also expose intermediate
                fields in `files` while running.
            files:
              type: array
              description: >-
                Array of generated files or structured task results. Voice tasks
                may expose intermediate `voice_status` or `validate_info` while
                running.
              items:
                $ref: '#/components/schemas/AudioFile'
            created_time:
              type: string
              format: date-time
              example: '2025-11-25T08:50:13'
              description: ISO 8601 timestamp when the task was created
            error_message:
              type: string
              nullable: true
              example: null
              description: |-
                Error message if the task failed.

                `null` when task is successful or still processing.
    AudioFile:
      type: object
      description: >-
        Superset of possible music result fields. Each model returns only the
        fields documented for that model.
      properties:
        audio_id:
          type: string
          example: 62e4542a-73be-44e1-b397-7716ee7505c6
          description: Unique identifier for this audio file
        audio_url:
          type: string
          format: uri
          example: >-
            https://storage.poyo.ai/audio/8FDN1I7M7Q68DDG8/20251125113627_QIivN2_tmphb8rgpeb_audio_62e4542a-73be-44e1-b397-7716ee7505c6.mp3
          description: Direct URL to download the generated audio file
        stream_audio_url:
          type: string
          format: uri
          description: Streaming audio URL when available.
        model_name:
          type: string
          description: Music model name.
        source_audio_url:
          type: string
          format: uri
          description: Source audio URL for derivative tasks.
        source_image_url:
          type: string
          format: uri
          description: Source image URL when available.
        source_stream_audio_url:
          type: string
          format: uri
          description: Source streaming audio URL when available.
        image_url:
          type: string
          format: uri
          example: >-
            https://storage.poyo.ai/audio/8FDN1I7M7Q68DDG8/20251125113628_4DfWp6_tmpz72j05o5_cover_62e4542a-73be-44e1-b397-7716ee7505c6.jpeg
          description: >-
            Direct URL to the cover image for this audio file. Present only for
            models that return a cover image.
        title:
          type: string
          example: Peaceful Piano Meditation
          description: Title of the generated track
        tags:
          type: string
          example: Classical
          description: Style tags associated with the generated track
        duration:
          type: number
          example: 240
          description: >-
            Duration of the audio file in seconds. Some models may return `0`
            when duration metadata is not available.
        prompt:
          type: string
          example: City pop, 80s retro, groovy synth bass
          description: Original prompt used for generation when available.
        text:
          type: string
          example: Peaceful Piano Meditation lyrics content...
          description: Lyrics or text content returned by text-oriented music endpoints.
        timestampe_lyrics:
          type: string
          example: |-
            [00:00.00] First line of lyrics
            [00:05.23] Second line of lyrics
          description: Lyrics with timestamps.
        style:
          type: string
          example: Enhanced music style result
          description: Style text returned by music style enhancement endpoints.
        wav_url:
          type: string
          format: uri
          example: https://storage.poyo.ai/audio/8FDN1I7M7Q68DDG8/output.wav
          description: Converted WAV file URL.
        separate_vocals:
          type: object
          additionalProperties:
            type: string
          example:
            vocal_url: xx
            instrumental_url: yy
          description: Separated vocal and instrumental URLs.
        vocal_removal:
          type: object
          additionalProperties:
            type: string
          example:
            bass: https://storage.poyo.ai/audio/bass.mp3
            drums: https://storage.poyo.ai/audio/drums.mp3
          description: Separated stem URLs.
        stem_split:
          type: object
          additionalProperties:
            type: string
          example:
            backing_vocals_url: ''
            bass_url: ''
          description: Full stem separation URLs.
        generate_cover:
          type: array
          items:
            type: object
          example:
            - file_url: https://storage.poyo.ai/audio/cover_1.png
              file_type: image
          description: Generated cover image objects.
        persona_id:
          type: string
          example: persona_abc123
          description: Generated persona identifier.
        video_url:
          type: string
          format: uri
          example: https://storage.poyo.ai/video/8FDN1I7M7Q68DDG8/music_video.mp4
          description: Generated video URL.
        validate_info:
          type: string
          description: Voice verification phrase.
        voice_id:
          type: string
          description: Reusable Suno Voice ID.
        is_available:
          type: boolean
          description: Whether a generated Suno Voice is available.
        voice_status:
          type: string
          description: Suno Voice processing state.
        error_message:
          type: string
          nullable: true
          description: >-
            Model-level error information when a structured task result is
            available.
        error_code:
          nullable: true
          description: Model error code when available.
          oneOf:
            - type: string
            - type: integer
        origin_data:
          type: array
          description: Advanced stem results.
          items:
            type: object
            properties:
              extract:
                $ref: '#/components/schemas/AdvancedStemBranch'
              remove:
                $ref: '#/components/schemas/AdvancedStemBranch'
    AdvancedStemBranch:
      type: object
      properties:
        duration:
          type: number
        audio_url:
          type: string
          format: uri
        stem_type_group_name:
          type: string
        id:
          type: string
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