> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Seedance 2.5 Video Generation

> Generate videos with Seedance 2.5 from text, frames, or multimodal references

<Tip>
  The API returns a `task_id`. Use the unified [Query Task Status](/api-manual/task-management/status) endpoint, or provide `callback_url` to receive the final result.
</Tip>

## Model

Use `seedance-2.5` for text-to-video, first/last-frame generation, and multimodal reference-to-video.

## Input modes

* Omit media fields for text-to-video.
* Use `image_urls` with one starting frame and an optional ending frame.
* Use `reference_image_urls`, `reference_video_urls`, and `reference_audio_urls` for multimodal references. Mention them in the prompt as `@Image1`, `@Video1`, or `@Audio1`.

## Important notes

* `prompt`, `duration`, and `resolution` are required.
* `duration` accepts integer values from 4 to 30 seconds.
* `resolution` accepts `480p`, `720p`, or `1080p`.
* `image_urls` accepts at most two images, cannot be combined with reference media, and uses `aspect_ratio: auto`.
* Reference mode accepts up to 30 images, 10 videos, and 10 audio files, with at most 50 files in total.
* Audio references require at least one reference image or video.
* `aspect_ratio` accepts `auto`, `21:9`, `16:9`, `4:3`, `1:1`, `3:4`, or `9:16`.
* All media URLs must be publicly accessible and directly downloadable.


## OpenAPI

````yaml api-manual/video-series/seedance-2.5.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Seedance 2.5 API
  description: >-
    Generate videos with Seedance 2.5 from text, frames, or multimodal
    references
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
        - Seedance 2.5
      summary: Submit a Seedance 2.5 video task
      operationId: submitSeedance25Task
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              text-to-video:
                value:
                  model: seedance-2.5
                  input:
                    prompt: A cinematic aerial view of a city at night
                    duration: 5
                    resolution: 1080p
                    aspect_ratio: '16:9'
                    generate_audio: true
              first-last-frame:
                value:
                  model: seedance-2.5
                  input:
                    prompt: Transition smoothly between the two frames
                    image_urls:
                      - https://example.com/first.jpg
                      - https://example.com/last.jpg
                    duration: 5
                    resolution: 720p
              reference-to-video:
                value:
                  model: seedance-2.5
                  input:
                    prompt: Use @Video1 for motion and @Audio1 for rhythm
                    reference_video_urls:
                      - https://example.com/reference.mp4
                    reference_audio_urls:
                      - https://example.com/reference.wav
                    duration: 5
                    resolution: 480p
      responses:
        '200':
          description: Task submitted successfully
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
          enum:
            - seedance-2.5
        callback_url:
          type: string
          format: uri
        input:
          type: object
          additionalProperties: false
          required:
            - prompt
            - duration
            - resolution
          properties:
            prompt:
              type: string
              minLength: 1
            image_urls:
              type: array
              maxItems: 2
              items:
                type: string
                format: uri
            reference_image_urls:
              type: array
              maxItems: 30
              items:
                type: string
                format: uri
            reference_video_urls:
              type: array
              maxItems: 10
              items:
                type: string
                format: uri
            reference_audio_urls:
              type: array
              maxItems: 10
              items:
                type: string
                format: uri
            resolution:
              type: string
              enum:
                - 480p
                - 720p
                - 1080p
            duration:
              type: integer
              minimum: 4
              maximum: 30
            aspect_ratio:
              type: string
              enum:
                - auto
                - '21:9'
                - '16:9'
                - '4:3'
                - '1:1'
                - '3:4'
                - '9:16'
            generate_audio:
              type: boolean
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: API Key

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.