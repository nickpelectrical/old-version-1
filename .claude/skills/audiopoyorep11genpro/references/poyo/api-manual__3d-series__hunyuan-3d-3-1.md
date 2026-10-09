> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Hunyuan 3D v3.1

> Hunyuan 3D v3.1 Pro and Rapid text-to-3D and image-to-3D generation

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the result through the unified [Query 3D Task Status](/api-manual/task-management/3d-status) endpoint.
</Tip>

# Hunyuan 3D v3.1

Hunyuan 3D v3.1 supports Pro and Rapid text-to-3D and image-to-3D models through four public model IDs.

## Available Models

* **hunyuan-3d/v3.1/pro/image-to-3d** - Generate a Pro 3D model from one front-view image, with optional extra view images
* **hunyuan-3d/v3.1/pro/text-to-3d** - Generate a Pro 3D model from a text prompt
* **hunyuan-3d/v3.1/rapid/text-to-3d** - Generate a faster Rapid 3D model from a text prompt
* **hunyuan-3d/v3.1/rapid/image-to-3d** - Generate a faster Rapid 3D model from one image

## Required Parameters

* **model**: One of the four Hunyuan 3D v3.1 public model IDs
* **input.prompt**: Required for text-to-3D models
* **input.image\_urls**: Required for image-to-3D models. Use exactly one image URL.

## Optional Parameters

* **generate\_type**: Pro models only. `Normal` or `Geometry`
* **enable\_pbr**: Enable PBR material generation. Ignored for geometry-only generation
* **face\_count**: Pro models only. Target face count between `40000` and `1500000`; default is `500000`
* **enable\_geometry**: Rapid models only. Generate a geometry-only white model without textures
* **back\_image\_url**, **left\_image\_url**, **right\_image\_url**, **top\_image\_url**, **bottom\_image\_url**, **left\_front\_image\_url**, **right\_front\_image\_url**: Pro image-to-3D only. Optional extra object views
* **callback\_url**: Optional webhook URL for task completion notification

## Pricing

Hunyuan 3D v3.1 is charged per generation. Optional features such as PBR materials, Pro image multi-view inputs, and custom face count may add extra credits when enabled.

## Output

The task result may include:

* `model_glb` or another returned 3D model file
* `thumbnail`
* `model_urls`: `glb`, `obj`, `mtl`, `texture`, and other formats when available
* texture and material files when available

Each file item includes `label`, `file_url`, `file_type`, `format`, `content_type`, `file_name`, and `file_size` when available.

## Notes

* Image-to-3D models accept exactly one required image in `image_urls`.
* Pro image-to-3D can also accept optional named extra view image URLs.
* The API returns asynchronous task status. Poll the unified 3D task status endpoint or use `callback_url`.


## OpenAPI

````yaml api-manual/3d-series/hunyuan-3d-3-1.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Hunyuan 3D v3.1 API
  description: Hunyuan 3D v3.1 Pro and Rapid text-to-3D and image-to-3D generation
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
        - Hunyuan 3D v3.1
      summary: Submit Hunyuan 3D v3.1 Task
      description: >-
        Generate a 3D model from text or one image with Hunyuan 3D v3.1 Pro or
        Rapid.
      operationId: submitHunyuan3D31Task
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              pro-image-to-3d:
                summary: Pro Image to 3D
                value:
                  model: hunyuan-3d/v3.1/pro/image-to-3d
                  callback_url: https://your-domain.com/callback
                  input:
                    image_urls:
                      - https://example.com/object-front.png
                    generate_type: Normal
                    enable_pbr: true
                    face_count: 500000
              pro-text-to-3d:
                summary: Pro Text to 3D
                value:
                  model: hunyuan-3d/v3.1/pro/text-to-3d
                  input:
                    prompt: >-
                      A detailed sci-fi cargo drone with compact landing legs
                      and panel seams
                    generate_type: Normal
                    enable_pbr: true
                    face_count: 500000
              rapid-text-to-3d:
                summary: Rapid Text to 3D
                value:
                  model: hunyuan-3d/v3.1/rapid/text-to-3d
                  input:
                    prompt: A rustic wooden treasure chest with metal bands
                    enable_pbr: false
              rapid-image-to-3d:
                summary: Rapid Image to 3D
                value:
                  model: hunyuan-3d/v3.1/rapid/image-to-3d
                  input:
                    image_urls:
                      - https://example.com/object-front.png
                    enable_geometry: false
                    enable_pbr: false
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
            - hunyuan-3d/v3.1/pro/image-to-3d
            - hunyuan-3d/v3.1/pro/text-to-3d
            - hunyuan-3d/v3.1/rapid/text-to-3d
            - hunyuan-3d/v3.1/rapid/image-to-3d
        callback_url:
          type: string
          format: uri
        input:
          $ref: '#/components/schemas/Hunyuan3D31Input'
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
            status:
              type: string
              enum:
                - not_started
              example: not_started
            created_time:
              type: string
              format: date-time
    Hunyuan3D31Input:
      type: object
      properties:
        prompt:
          type: string
          description: >-
            Required for text-to-3D models. Pro supports up to 1024 characters;
            Rapid supports up to 200 characters.
        image_urls:
          type: array
          items:
            type: string
            format: uri
          minItems: 1
          maxItems: 1
          description: Required for image-to-3D models. Use exactly one image URL.
        generate_type:
          type: string
          enum:
            - Normal
            - Geometry
          description: Pro models only.
        enable_pbr:
          type: boolean
          description: Ignored for geometry-only generation.
        face_count:
          type: integer
          minimum: 40000
          maximum: 1500000
          default: 500000
          description: Pro models only.
        enable_geometry:
          type: boolean
          description: Rapid models only.
        back_image_url:
          type: string
          format: uri
          description: Pro image-to-3D only.
        left_image_url:
          type: string
          format: uri
          description: Pro image-to-3D only.
        right_image_url:
          type: string
          format: uri
          description: Pro image-to-3D only.
        top_image_url:
          type: string
          format: uri
          description: Pro image-to-3D only.
        bottom_image_url:
          type: string
          format: uri
          description: Pro image-to-3D only.
        left_front_image_url:
          type: string
          format: uri
          description: Pro image-to-3D only.
        right_front_image_url:
          type: string
          format: uri
          description: Pro image-to-3D only.
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: API Key

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.