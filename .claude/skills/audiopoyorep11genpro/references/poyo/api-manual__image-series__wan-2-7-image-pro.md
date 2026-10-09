> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Wan-2.7-Image-Pro

> High-quality image generation with unified text-to-image and image editing support, including custom image sizes

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Wan-2.7-Image-Pro

`wan-2.7-image-pro` is a high-quality image model for generation and editing.

It uses a unified request shape:

* If `input.image_urls` is omitted, the request is handled as text-to-image
* If `input.image_urls` is provided, the request is handled as edit mode automatically

## Available Model

* **wan-2.7-image-pro** - Unified text-to-image and image editing model

## Size Parameter

`input.size` supports these preset values:

* `512x512`
* `1024x1024`
* `768x1024`
* `1024x768`
* `576x1024`
* `1024x576`

Default value: `1024x1024`

### Custom Size

For custom image sizes, you can pass `width` and `height` as an object:

```json theme={null}
"size": {
  "width": 1280,
  "height": 720
}
```

## Supported Parameters

* `prompt` - Required prompt
* `size` - Output image size preset, or a custom `{ width, height }` object
* `n` - Number of images, `1-4`
* `seed` - Optional random seed
* `image_urls` - Reference images for editing, `1-4` images required. Order matters: reference them as image 1, image 2, image 3, image 4 in the prompt

## How to Call

Use the unified submit endpoint: `POST /api/generate/submit`

Text-to-image example:

```bash theme={null}
curl --request POST \
  --url https://api.poyo.ai/api/generate/submit \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "model": "wan-2.7-image-pro",
    "callback_url": "https://your-domain.com/callback",
    "input": {
      "prompt": "A cinematic portrait of a traveler in golden sunset light",
      "size": "1024x1024",
      "n": 1,
      "seed": 12345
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
    "model": "wan-2.7-image-pro",
    "callback_url": "https://your-domain.com/callback",
    "input": {
      "prompt": "Turn the scene into a snowy night with neon reflections",
      "image_urls": ["https://example.com/reference1.jpg"],
      "size": "1024x576",
      "n": 2
    }
  }'
```

Custom size example:

```json theme={null}
{
  "model": "wan-2.7-image-pro",
  "input": {
    "prompt": "A dramatic fashion editorial scene",
    "size": {
      "width": 1280,
      "height": 720
    },
    "n": 1
  }
}
```


## OpenAPI

````yaml api-manual/image-series/wan-2-7-image-pro.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Wan-2.7-Image-Pro API
  description: >-
    High-quality image generation model with unified text-to-image and image
    editing support, including custom image sizes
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
        - Wan-2.7-Image-Pro
      summary: Submit Wan-2.7-Image-Pro Generation Task
      description: >-
        Unified text-to-image and image editing. When `image_urls` is provided,
        the request is handled as edit mode automatically.
      operationId: submitWan27ImageProTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              wan-2-7-image-pro-text:
                summary: Wan-2.7-Image-Pro Text-to-Image
                value:
                  model: wan-2.7-image-pro
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: A cinematic portrait of a traveler in golden sunset light
                    size: 1024x1024
                    'n': 1
                    seed: 12345
              wan-2-7-image-pro-edit:
                summary: Wan-2.7-Image-Pro Image Editing
                value:
                  model: wan-2.7-image-pro
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: Turn the scene into a snowy night with neon reflections
                    image_urls:
                      - https://example.com/reference1.jpg
                    size: 1024x576
                    'n': 2
              wan-2-7-image-pro-custom-size:
                summary: Wan-2.7-Image-Pro with Custom Size
                value:
                  model: wan-2.7-image-pro
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: A dramatic fashion editorial scene
                    size:
                      width: 1280
                      height: 720
                    'n': 1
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
          description: Wan-2.7-Image-Pro model identifier
          enum:
            - wan-2.7-image-pro
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - prompt
          description: >-
            Input parameters for generation. When `image_urls` is present, the
            request is routed to edit mode automatically.
          properties:
            prompt:
              type: string
              description: >-
                Prompt describing the desired output. Maximum length is 5,000
                characters.
              maxLength: 5000
              example: A beautiful sunset over the ocean
            image_urls:
              type: array
              items:
                type: string
                format: uri
              minItems: 1
              maxItems: 4
              description: >-
                Reference images for editing (1-4 images required). Order
                matters: reference them as image 1, image 2, image 3, image 4 in
                the prompt.
              example:
                - https://example.com/reference1.jpg
            size:
              description: >-
                Output size. Supported preset values: `512x512`, `1024x1024`,
                `768x1024`, `1024x768`, `576x1024`, `1024x576`. For custom image
                sizes, you can pass `width` and `height` as an object: `{
                "width": 1280, "height": 720 }`.
              oneOf:
                - type: string
                  enum:
                    - 512x512
                    - 1024x1024
                    - 768x1024
                    - 1024x768
                    - 576x1024
                    - 1024x576
                  example: 1024x1024
                - type: object
                  required:
                    - width
                    - height
                  properties:
                    width:
                      type: integer
                      example: 1280
                    height:
                      type: integer
                      example: 720
                  example:
                    width: 1280
                    height: 720
              default: 1024x1024
              example: 1024x1024
            'n':
              type: integer
              description: >-
                Number of images to generate (1-4). Credits are charged by image
                count.
              minimum: 1
              maximum: 4
              default: 1
              example: 1
            seed:
              type: integer
              description: Optional random seed for reproducible output
              example: 12345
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
              example: '2025-11-12T10:30:00'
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