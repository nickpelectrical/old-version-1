> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Tripo3D H3.1 API

> High-detail Tripo3D H3.1 text-to-3D, image-to-3D, and multiview-to-3D generation

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, PoYo sends a POST request when the task becomes `finished` or `failed`.
  2. You can retrieve results through the unified [Query Task Status](/api-manual/task-management/3d-status) endpoint.
</Tip>

# Tripo3D H3.1 API

Tripo3D H3.1 supports high-detail text-to-3D, single image-to-3D, and multiview-to-3D generation through three public model IDs.

## Available Models

* **tripo3d-h3.1-text-to-3d** - Generate a high-detail 3D model from a prompt
* **tripo3d-h3.1-image-to-3d** - Generate a 3D model from one object image
* **tripo3d-h3.1-multiview-to-3d** - Generate a 3D model from 2-4 views of the same object

## Required Parameters

* **model**: `tripo3d-h3.1-text-to-3d`, `tripo3d-h3.1-image-to-3d`, or `tripo3d-h3.1-multiview-to-3d`
* **input.prompt**: Required for `tripo3d-h3.1-text-to-3d`
* **input.image\_urls**: Required for image models. Use exactly one item for image-to-3D; use 2-4 items for multiview-to-3D

## Optional Parameters

* **negative\_prompt**: Text-to-3D only. Features to avoid
* **face\_limit**: Target face count, from `1000` to `2000000`
* **texture**: Whether to generate textures. Default is `true`
* **pbr**: Whether to generate PBR materials when textures are enabled
* **model\_seed**, **image\_seed**, **texture\_seed**: Optional integer seeds
* **texture\_quality**: `standard` or `detailed`. Default is `standard`
* **geometry\_quality**: `standard` or `detailed`. Default is `standard`
* **auto\_size**: Whether to auto-scale the model
* **quad**: Whether to generate quad mesh topology
* **callback\_url**: Optional webhook URL for task completion notification

## Pricing

* Text-to-3D and multiview-to-3D: 15 credits without textures, 30 credits with standard textures, or 45 credits with detailed textures
* Image-to-3D: 30 credits without textures, 45 credits with standard textures, or 60 credits with detailed textures
* Detailed geometry adds 30 credits
* Quad mesh adds 7.5 credits

## Output

The task result is returned as a file list. Available items may include:

* `model_glb`
* `thumbnail`
* entries from `model_urls`, such as `glb`, `base_model`, and `pbr_model`, when available

Each file item includes `label`, `file_url`, `file_type`, `format`, `content_type`, `file_name`, and `file_size` when available.

## Notes

* Multiview inputs should show the same object from different angles.
* The API returns asynchronous task status. Poll the unified task status endpoint or use `callback_url`.


## OpenAPI

````yaml api-manual/3d-series/tripo-h31-3d.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Tripo3D H3.1 API
  description: Tripo3D H3.1 text-to-3D, image-to-3D, and multiview-to-3D generation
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
        - Tripo3D H3.1
      summary: Submit Tripo3D H3.1 3D Task
      description: >-
        Generate a high-detail 3D model from text, one image, or multiple object
        views.
      operationId: SubmitTripo3dH3.13dTask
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
                  model: tripo3d-h3.1-text-to-3d
                  input:
                    prompt: >-
                      A japanese samurai kabuto helmet with gold dragon ornament
                      and red cord lacing
                    texture: true
                    texture_quality: standard
                    geometry_quality: standard
                    quad: false
              image-to-3d:
                summary: Image to 3D
                value:
                  model: tripo3d-h3.1-image-to-3d
                  input:
                    image_urls:
                      - https://example.com/object-front.png
                    texture: true
                    texture_quality: standard
                    geometry_quality: standard
              multiview-to-3d:
                summary: Multiview to 3D
                value:
                  model: tripo3d-h3.1-multiview-to-3d
                  input:
                    image_urls:
                      - https://example.com/object-front.png
                      - https://example.com/object-left.png
                    texture: false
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
            - tripo3d-h3.1-text-to-3d
            - tripo3d-h3.1-image-to-3d
            - tripo3d-h3.1-multiview-to-3d
        callback_url:
          type: string
          format: uri
        input:
          $ref: '#/components/schemas/TripoH31Input'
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
    TripoH31Input:
      type: object
      properties:
        prompt:
          type: string
          maxLength: 1024
          description: Required for tripo3d-h3.1-text-to-3d.
        negative_prompt:
          type: string
          maxLength: 1024
        image_urls:
          type: array
          items:
            type: string
            format: uri
          minItems: 1
          maxItems: 4
          description: >-
            Use exactly 1 image for image-to-3D and 2-4 images of the same
            object for multiview-to-3D.
        face_limit:
          type: integer
          minimum: 1000
          maximum: 2000000
        texture:
          type: boolean
          default: true
        pbr:
          type: boolean
        model_seed:
          type: integer
        image_seed:
          type: integer
          description: Text-to-3D only.
        texture_seed:
          type: integer
        texture_quality:
          type: string
          enum:
            - standard
            - detailed
          default: standard
        geometry_quality:
          type: string
          enum:
            - standard
            - detailed
          default: standard
        auto_size:
          type: boolean
        quad:
          type: boolean
          default: false
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: API Key

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.