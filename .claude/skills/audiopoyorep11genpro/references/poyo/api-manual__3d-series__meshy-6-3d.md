> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Meshy 6 3D

> Meshy 6 text-to-3D, image-to-3D, and multi-image-to-3D generation

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the result through the unified [Query Task Status](/api-manual/task-management/3d-status) endpoint.
</Tip>

# Meshy 6 3D

Meshy 6 3D supports text-to-3D, single image-to-3D, and multi-image-to-3D generation through three public model IDs.

## Available Models

* **meshy-6-text-to-3d** - Generate a 3D model from a prompt
* **meshy-6-image-to-3d** - Generate a 3D model from one image
* **meshy-6-multi-image-to-3d** - Generate a 3D model from 1-4 images

## Required Parameters

* **model**: `meshy-6-text-to-3d`, `meshy-6-image-to-3d`, or `meshy-6-multi-image-to-3d`
* **input.prompt**: Required for `meshy-6-text-to-3d`
* **input.image\_urls**: Required for image models. Use exactly 1 image for `meshy-6-image-to-3d`, and 1-4 images for `meshy-6-multi-image-to-3d`

## Optional Parameters

* **mode**: Text-to-3D only. `preview` or `full`. Default is `full`
* **seed**: Text-to-3D only. Integer seed for reproducible results
* **topology**: `quad` or `triangle`. Default is `triangle`
* **target\_polycount**: Target polygon count. Default is `30000`
* **should\_remesh**: Whether to enable the remesh phase. Default is `true`
* **symmetry\_mode**: `off`, `auto`, or `on`. Default is `auto`
* **should\_texture**: Image models only. Whether to generate textures. Default is `true`
* **enable\_pbr**: Generate PBR maps such as metallic, roughness, and normal maps
* **pose\_mode**: `a-pose`, `t-pose`, or an empty string for no specific pose
* **enable\_prompt\_expansion**: Text-to-3D only. Whether to expand the prompt automatically
* **texture\_prompt**: Text prompt to guide texturing
* **texture\_image\_url**: Image URL to guide texturing
* **enable\_rigging**: Whether to rig humanoid characters
* **rigging\_height\_meters**: Character height used when rigging is enabled. Default is `1.7`
* **enable\_animation**: Whether to apply an animation preset. Requires rigging
* **animation\_action\_id**: Meshy animation preset ID. Default is `1001`
* **enable\_safety\_checker**: Whether to enable input safety checking. Default is `true`
* **callback\_url**: Optional webhook URL for task completion notification

## Output

The task result may include:

* `model_glb`
* `thumbnail`
* `model_urls`: `glb`, `fbx`, `obj`, `usdz`, `blend`, and `stl` when available
* `texture_urls`: base color and optional PBR texture files
* `animation_glb` and `animation_fbx` when animation is enabled
* `rigged_character_glb` and `rigged_character_fbx` when rigging is enabled
* `basic_animations` when rigging is enabled

Each file item includes `label`, `file_url`, `file_type`, `format`, `content_type`, `file_name`, and `file_size` when available.

## Notes

* `meshy-6-image-to-3d` accepts exactly one image in `image_urls`.
* `meshy-6-multi-image-to-3d` accepts 1-4 images. Images should show the same object from different angles.
* The API returns asynchronous task status. Poll the unified task status endpoint or use `callback_url`.


## OpenAPI

````yaml api-manual/3d-series/meshy-6-3d.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Meshy 6 3D API
  description: Meshy 6 text-to-3D, image-to-3D, and multi-image-to-3D generation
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
        - Meshy 6 3D
      summary: Submit Meshy 6 3D Task
      description: Generate a 3D model from text, one image, or multiple images.
      operationId: submitMeshy6ThreeDTask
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
                  model: meshy-6-text-to-3d
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A worn leather explorer backpack with brass buckles,
                      canvas straps, realistic stitching, game-ready asset
                    mode: full
                    topology: triangle
                    target_polycount: 30000
                    should_remesh: true
                    symmetry_mode: auto
                    enable_pbr: true
                    pose_mode: ''
                    enable_prompt_expansion: true
                    enable_safety_checker: true
              image-to-3d:
                summary: Image to 3D
                value:
                  model: meshy-6-image-to-3d
                  input:
                    image_urls:
                      - https://example.com/object-front.png
                    topology: triangle
                    target_polycount: 30000
                    symmetry_mode: auto
                    should_remesh: true
                    should_texture: true
                    enable_pbr: true
                    enable_safety_checker: true
              multi-image-to-3d:
                summary: Multi image to 3D
                value:
                  model: meshy-6-multi-image-to-3d
                  input:
                    image_urls:
                      - https://example.com/object-front.png
                      - https://example.com/object-side.png
                      - https://example.com/object-back.png
                    topology: triangle
                    target_polycount: 30000
                    symmetry_mode: auto
                    should_remesh: true
                    should_texture: true
                    enable_pbr: true
                    enable_safety_checker: true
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
            - meshy-6-text-to-3d
            - meshy-6-image-to-3d
            - meshy-6-multi-image-to-3d
        callback_url:
          type: string
          format: uri
        input:
          $ref: '#/components/schemas/Meshy6Input'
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
    Meshy6Input:
      type: object
      properties:
        prompt:
          type: string
          maxLength: 600
          description: Required for meshy-6-text-to-3d.
        image_urls:
          type: array
          items:
            type: string
            format: uri
          minItems: 1
          maxItems: 4
          description: >-
            Required for image models. Use exactly 1 item for
            meshy-6-image-to-3d and 1-4 items for meshy-6-multi-image-to-3d.
        mode:
          type: string
          enum:
            - preview
            - full
          default: full
          description: Text-to-3D only.
        seed:
          type: integer
          description: Text-to-3D only.
        topology:
          type: string
          enum:
            - quad
            - triangle
          default: triangle
        target_polycount:
          type: integer
          default: 30000
        should_remesh:
          type: boolean
          default: true
        symmetry_mode:
          type: string
          enum:
            - 'off'
            - auto
            - 'on'
          default: auto
        should_texture:
          type: boolean
          default: true
          description: Image models only.
        enable_pbr:
          type: boolean
        pose_mode:
          type: string
          enum:
            - a-pose
            - t-pose
            - ''
          default: ''
        enable_prompt_expansion:
          type: boolean
          description: Text-to-3D only.
        texture_prompt:
          type: string
        texture_image_url:
          type: string
          format: uri
        enable_rigging:
          type: boolean
        rigging_height_meters:
          type: number
          default: 1.7
        enable_animation:
          type: boolean
        animation_action_id:
          type: integer
          default: 1001
        enable_safety_checker:
          type: boolean
          default: true
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: API Key

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.