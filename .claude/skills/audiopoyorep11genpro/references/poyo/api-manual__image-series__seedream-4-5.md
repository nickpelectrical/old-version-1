> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Seedream-4.5 Image Generation

> Advanced image generation model with support for text-to-image, image-to-image, and multi-image reference capabilities

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Seedream-4.5 Image Generation

Seedream-4.5 is an advanced image generation model that supports text-to-image, image-to-image, and image editing with multi-reference capabilities. It delivers high-quality images with flexible aspect ratios and prompt optimization options.

## Available Models

* **seedream-4.5** - High-quality text-to-image and image-to-image generation
* **seedream-4.5-edit** - Advanced image editing with multi-image reference support (up to 10 images)

## Size Parameter

`input.size` supports these forms:

* Resolution preset: `2K`, `4K`
* Ratio preset: `1:1`, `4:3`, `3:4`, `16:9`, `9:16`, `3:2`, `2:3`, `21:9`
* Custom string: `WIDTHxHEIGHT`, for example `1920x4096`
* Custom object: `{ "width": 2304, "height": 3072 }`

Custom `size` is supported in both text-to-image and `seedream-4.5-edit`.

In edit mode:

* Preset resolutions such as `2K` and `4K` are handled automatically by the upstream model
* Custom size such as `1920x4096` or `{ "width": 2304, "height": 3072 }` uses the explicit width and height you provide

## How to Call

Use the unified submit endpoint: `POST /api/generate/submit`

Preset size example:

```bash theme={null}
curl --request POST \
  --url https://api.poyo.ai/api/generate/submit \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "model": "seedream-4.5",
    "callback_url": "https://your-domain.com/callback",
    "input": {
      "prompt": "A serene Japanese garden with cherry blossoms and a koi pond",
      "size": "16:9",
      "n": 1
    }
  }'
```

Custom size example:

```bash theme={null}
curl --request POST \
  --url https://api.poyo.ai/api/generate/submit \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "model": "seedream-4.5",
    "callback_url": "https://your-domain.com/callback",
    "input": {
      "prompt": "Seedream 4.5 API now Available on Poyo.ai",
      "size": "1920x4096",
      "n": 1
    }
  }'
```

Edit with custom size example:

```bash theme={null}
curl --request POST \
  --url https://api.poyo.ai/api/generate/submit \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "model": "seedream-4.5-edit",
    "callback_url": "https://your-domain.com/callback",
    "input": {
      "prompt": "Transform the scene to a winter wonderland with snow",
      "image_urls": ["https://example.com/reference1.jpg"],
      "size": "1920x4096",
      "n": 1
    }
  }'
```

Custom size object example:

```json theme={null}
{
  "model": "seedream-4.5",
  "input": {
    "prompt": "A fashion editorial portrait in a studio",
    "size": {
      "width": 2304,
      "height": 3072
    },
    "n": 1
  }
}
```


## OpenAPI

````yaml api-manual/image-series/seedream-4-5.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Seedream-4.5 API
  description: >-
    Advanced image generation model with support for text-to-image,
    image-to-image, and multi-image reference capabilities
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
        - Seedream-4.5
      summary: Submit Seedream-4.5 Generation Task
      description: >-
        Advanced image generation and editing with multi-reference support and
        up to 4K resolution
      operationId: submitSeedream45Task
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              seedream-4-5:
                summary: Seedream-4.5 Text-to-Image Generation
                value:
                  model: seedream-4.5
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      A serene Japanese garden with cherry blossoms and a koi
                      pond
                    size: '16:9'
                    'n': 1
              seedream-4-5-custom-size:
                summary: Seedream-4.5 Text-to-Image with Custom Size
                value:
                  model: seedream-4.5
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: Seedream 4.5 API now Available on Poyo.ai
                    size: 1920x4096
                    'n': 1
              seedream-4-5-edit:
                summary: Seedream-4.5 Image Editing with References
                value:
                  model: seedream-4.5-edit
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: Transform the scene to a winter wonderland with snow
                    image_urls:
                      - https://example.com/reference1.jpg
                      - https://example.com/reference2.jpg
                    size: '16:9'
                    'n': 1
              seedream-4-5-edit-custom-size:
                summary: Seedream-4.5 Image Editing with Custom Size
                value:
                  model: seedream-4.5-edit
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: Transform the scene to a winter wonderland with snow
                    image_urls:
                      - https://example.com/reference1.jpg
                    size: 1920x4096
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
          description: Seedream-4.5 model identifier
          enum:
            - seedream-4.5
            - seedream-4.5-edit
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - prompt
          description: Input parameters for generation
          properties:
            prompt:
              type: string
              description: Generation prompt describing the desired output
              maxLength: 3000
              example: A beautiful sunset over the ocean
            image_urls:
              type: array
              items:
                type: string
                format: uri
              minItems: 1
              maxItems: 10
              description: >-
                Reference image URLs for image-to-image or editing (1-10
                images). Required for seedream-4.5-edit model. Supported
                formats: JPEG, PNG. Custom size is also supported in edit mode.
              example:
                - https://example.com/reference1.jpg
                - https://example.com/reference2.jpg
            size:
              description: >-
                Output size for both text-to-image and edit mode. Supported
                forms:


                1. Resolution preset: `2K`, `4K`

                2. Ratio preset: `1:1`, `4:3`, `3:4`, `16:9`, `9:16`, `3:2`,
                `2:3`, `21:9`

                3. Custom string: `WIDTHxHEIGHT`, for example `1920x4096`

                4. Custom object: `{ "width": 2304, "height": 3072 }`


                In edit mode, preset resolutions are handled automatically by
                the upstream model, while custom size uses the explicit width
                and height you provide.
              oneOf:
                - type: string
                  enum:
                    - 2K
                    - 4K
                    - '1:1'
                    - '4:3'
                    - '3:4'
                    - '16:9'
                    - '9:16'
                    - '3:2'
                    - '2:3'
                    - '21:9'
                  example: '16:9'
                - type: string
                  pattern: ^\s*\d+\s*[xX]\s*\d+\s*$
                  example: 1920x4096
                - type: object
                  required:
                    - width
                    - height
                  properties:
                    width:
                      type: integer
                      example: 2304
                    height:
                      type: integer
                      example: 3072
              default: '1:1'
              example: '16:9'
            'n':
              type: integer
              description: >-
                Number of images to generate (1-15). Credits are pre-deducted
                based on this count
              minimum: 1
              maximum: 15
              default: 1
              example: 1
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