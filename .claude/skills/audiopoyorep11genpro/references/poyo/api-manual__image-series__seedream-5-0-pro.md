> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Seedream-5.0-Pro Image Generation

> Flagship Seedream image generation and editing model with precise prompt following, layout control, and multi-image reference editing

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Seedream-5.0-Pro Image Generation

Seedream-5.0-Pro is ByteDance's flagship image model for text-to-image generation and region-precise image editing. It is designed for complex prompts, structured layouts, multilingual typography, product visuals, and multi-reference editing workflows.

## Available Models

* **seedream-5.0-pro** - Flagship text-to-image generation
* **seedream-5.0-pro-edit** - Image editing with multi-image reference support (up to 10 images)

## Size Parameter

`input.size` is required and controls the output aspect ratio. If omitted, the system uses `1:1` by default:

* Ratio preset: `1:1`, `4:3`, `3:4`, `16:9`, `9:16`, `2:3`, `3:2`, `21:9`

## Resolution Parameter

`input.resolution` is required and controls the output resolution. If omitted, the system uses `1K` by default:

* Resolution preset: `1K`, `2K`

## Pricing

Each request generates one image by default and uses the current Seedream-5.0-Pro price.

## How to Call

Use the unified submit endpoint: `POST /api/generate/submit`

Text-to-image example:

```bash theme={null}
curl --request POST \
  --url https://api.poyo.ai/api/generate/submit \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "model": "seedream-5.0-pro",
    "callback_url": "https://your-domain.com/callback",
    "input": {
      "prompt": "Editorial studio portrait of a fashion model wearing vibrant West African wax-print clothing, matching headwrap, layered bead jewelry and bracelets, confident pose, warm textured backdrop, saturated colors, dramatic fashion lighting.",
      "size": "3:4",
      "resolution": "2K",
      "output_format": "jpeg"
    }
  }'
```

Multiple images example:

```bash theme={null}
curl --request POST \
  --url https://api.poyo.ai/api/generate/submit \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "model": "seedream-5.0-pro",
    "input": {
      "prompt": "A clean science magazine cover about renewable city infrastructure, dense but readable layout, accurate icons, modern editorial design",
      "size": "16:9",
      "resolution": "1K",
      "output_format": "png"
    }
  }'
```

Edit example:

```bash theme={null}
curl --request POST \
  --url https://api.poyo.ai/api/generate/submit \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "model": "seedream-5.0-pro-edit",
    "callback_url": "https://your-domain.com/callback",
    "input": {
      "prompt": "Replace the perfume bottle in the first reference image with the green BB cream tube from the second reference image, keep the outdoor flower-and-water background, and apply the script logo from the third reference image to the front label.",
      "image_urls": [
        "https://example.com/reference-scene.jpg",
        "https://example.com/reference-product.jpg",
        "https://example.com/reference-logo.jpg"
      ],
      "size": "3:4",
      "resolution": "2K"
    }
  }'
```


## OpenAPI

````yaml api-manual/image-series/seedream-5-0-pro.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Seedream-5.0-Pro API
  description: >-
    Flagship Seedream image generation and editing model with precise prompt
    following, layout control, and multi-image reference editing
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
        - Seedream-5.0-Pro
      summary: Submit Seedream-5.0-Pro Generation Task
      description: >-
        Flagship text-to-image and image editing with ratio size presets and
        1K/2K resolution control
      operationId: submitSeedream50ProTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              seedream-5-0-pro:
                summary: Seedream-5.0-Pro Text-to-Image Generation
                value:
                  model: seedream-5.0-pro
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      Editorial studio portrait of a fashion model wearing
                      vibrant West African wax-print clothing, matching
                      headwrap, layered bead jewelry and bracelets, confident
                      pose, warm textured backdrop, saturated colors, dramatic
                      fashion lighting.
                    size: '3:4'
                    resolution: 2K
                    output_format: jpeg
              seedream-5-0-pro-multiple:
                summary: Seedream-5.0-Pro Multiple Images
                value:
                  model: seedream-5.0-pro
                  input:
                    prompt: >-
                      A clean science magazine cover about renewable city
                      infrastructure, dense but readable layout, accurate icons,
                      modern editorial design
                    size: '16:9'
                    resolution: 1K
                    output_format: png
              seedream-5-0-pro-edit:
                summary: Seedream-5.0-Pro Image Editing with References
                value:
                  model: seedream-5.0-pro-edit
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      Replace the perfume bottle in the first reference image
                      with the green BB cream tube from the second reference
                      image, keep the outdoor flower-and-water background, and
                      apply the script logo from the third reference image to
                      the front label.
                    image_urls:
                      - https://example.com/reference-scene.jpg
                      - https://example.com/reference-product.jpg
                      - https://example.com/reference-logo.jpg
                    size: '3:4'
                    resolution: 2K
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
              example:
                code: 400
                error:
                  message: Invalid request parameters
                  type: invalid_request_error
        '401':
          description: Unauthorized - Invalid API key
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              example:
                code: 401
                error:
                  message: Unauthorized - Invalid API key
                  type: authentication_error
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
          description: Seedream-5.0-Pro model identifier
          enum:
            - seedream-5.0-pro
            - seedream-5.0-pro-edit
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - prompt
            - size
            - resolution
          description: Input parameters for generation
          properties:
            prompt:
              type: string
              description: Generation or edit prompt describing the desired output.
              example: >-
                A premium product photo with precise typography and controlled
                studio lighting
            image_urls:
              type: array
              items:
                type: string
                format: uri
              minItems: 1
              maxItems: 10
              description: >-
                Reference image URLs for editing (1-10 images). Required for
                seedream-5.0-pro-edit.
              example:
                - https://example.com/reference1.jpg
                - https://example.com/reference2.jpg
            size:
              type: string
              description: >-
                Required output aspect ratio preset. If omitted, the system uses
                1:1 by default.
              enum:
                - '1:1'
                - '4:3'
                - '3:4'
                - '16:9'
                - '9:16'
                - '2:3'
                - '3:2'
                - '21:9'
              default: '1:1'
              example: '16:9'
            resolution:
              type: string
              description: >-
                Required output resolution preset. If omitted, the system uses
                1K by default.
              enum:
                - 1K
                - 2K
              default: 1K
              example: 1K
            output_format:
              type: string
              description: Output image format.
              enum:
                - jpeg
                - png
              default: jpeg
              example: jpeg
            enable_safety_checker:
              type: boolean
              description: Optional safety checker switch. Defaults to true when omitted.
              default: true
              example: true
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
              example: '2026-07-09T10:30:00'
              description: ISO 8601 timestamp when the task was created
    ErrorResponse:
      type: object
      required:
        - code
        - error
      properties:
        code:
          type: integer
          example: 400
          description: HTTP status code
        error:
          type: object
          required:
            - message
            - type
          properties:
            message:
              type: string
              example: Invalid request parameters
              description: Error message describing what went wrong
            type:
              type: string
              example: invalid_request_error
              description: Error type identifier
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

        Authorization: Bearer YOUR_API_KEY

        ```

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.