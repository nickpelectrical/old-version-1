> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Tripo3D P1 API

> Clean low-poly Tripo3D P1 text-to-3D and image-to-3D generation

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, PoYo sends a POST request when the task becomes `finished` or `failed`.
  2. You can retrieve results through the unified [Query Task Status](/api-manual/task-management/3d-status) endpoint.
</Tip>

# Tripo3D P1 API

Tripo3D P1 supports text-to-3D and single image-to-3D generation for clean, lightweight 3D assets.

## Available Models

* **tripo3d-p1-text-to-3d** - Generate a low-poly 3D model from a prompt
* **tripo3d-p1-image-to-3d** - Generate a low-poly 3D model from one object image

## Required Parameters

* **model**: `tripo3d-p1-text-to-3d` or `tripo3d-p1-image-to-3d`
* **input.prompt**: Required for `tripo3d-p1-text-to-3d`
* **input.image\_urls**: Required for `tripo3d-p1-image-to-3d`; use exactly one item

## Optional Parameters

* **face\_limit**: Target face count, from `48` to `20000`
* **texture**: Whether to generate textures. Default is `true`
* **model\_seed**: Optional integer seed for reproducible geometry
* **callback\_url**: Optional webhook URL for task completion notification

## Pricing

* Without textures: 56 credits
* With textures: 70 credits

## Output

The task result is returned as a file list. Available items may include:

* `model_glb`
* `thumbnail`
* entries from `model_urls`, such as `glb`, `base_model`, and `pbr_model`, when available

Each file item includes `label`, `file_url`, `file_type`, `format`, `content_type`, `file_name`, and `file_size` when available.

## Notes

* P1 is best suited to lightweight, clean-mesh assets where lower polygon budgets are useful.
* The API returns asynchronous task status. Poll the unified task status endpoint or use `callback_url`.


## OpenAPI

````yaml api-manual/3d-series/tripo-p1-3d.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Tripo3D P1 API
  description: Tripo3D P1 text-to-3D and image-to-3D generation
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
        - Tripo3D P1
      summary: Submit Tripo3D P1 3D Task
      description: Generate a clean low-poly 3D model from text or one image.
      operationId: SubmitTripo3dP13dTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              text-to-3d:
                summary: Text to 3D
                value:
                  model: tripo3d-p1-text-to-3d
                  input:
                    prompt: >-
                      A miniature pirate ship with tattered sails, cannon ports,
                      and wooden deck details
                    texture: true
                    face_limit: 12000
              image-to-3d:
                summary: Image to 3D
                value:
                  model: tripo3d-p1-image-to-3d
                  input:
                    image_urls:
                      - https://example.com/object-front.png
                    texture: false
                    face_limit: 8000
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
          enum:
            - tripo3d-p1-text-to-3d
            - tripo3d-p1-image-to-3d
        callback_url:
          type: string
          format: uri
        input:
          $ref: '#/components/schemas/TripoP1Input'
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
              description: ISO 8601 timestamp when the task was created
    TripoP1Input:
      type: object
      properties:
        prompt:
          type: string
          maxLength: 1024
          description: Required for tripo3d-p1-text-to-3d.
        image_urls:
          type: array
          items:
            type: string
            format: uri
          minItems: 1
          maxItems: 1
          description: Use exactly 1 image for image-to-3D.
        face_limit:
          type: integer
          minimum: 48
          maximum: 20000
        texture:
          type: boolean
          default: true
        model_seed:
          type: integer
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: API Key

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.