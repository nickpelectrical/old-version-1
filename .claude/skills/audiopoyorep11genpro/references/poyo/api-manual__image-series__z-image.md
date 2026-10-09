> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Z-Image Generation

> High-quality image generation with unified text-to-image and image editing support

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

# Z-Image Generation

Generate high-quality images using the Z-Image model. Supports both text-to-image and image editing with a unified request shape.

`z-image` uses a unified request format:

* If `input.image_urls` is omitted, the request is handled as text-to-image
* If `input.image_urls` is provided, the request is handled as image editing automatically

## Available Model

* **z-image** - Unified text-to-image and image editing model

## Supported Parameters

* `prompt` - Required prompt, max `1000` characters
* `size` - Required for text-to-image, optional for image editing. Supported values: `1:1`, `4:3`, `3:4`, `16:9`, `9:16`
* `image_urls` - Optional reference image array for editing, must contain exactly `1` image URL
* `enable_safety_checker` - Optional boolean safety checker switch, defaults to `true`

## Notes

* `input.image_urls[0]` is used as the edit reference image
* When `image_urls` is present, `size` can be omitted

## How to Call

Use the unified submit endpoint: `POST /api/generate/submit`

Text-to-image example:

```bash theme={null}
curl --request POST \
  --url https://api.poyo.ai/api/generate/submit \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "model": "z-image",
    "callback_url": "https://your-domain.com/callback",
    "input": {
      "prompt": "A serene mountain landscape at sunset with vibrant colors",
      "size": "1:1",
      "enable_safety_checker": true
    }
  }'
```

Image editing example:

```bash theme={null}
curl --request POST \
  --url https://api.poyo.ai/api/generate/submit \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "model": "z-image",
    "callback_url": "https://your-domain.com/callback",
    "input": {
      "prompt": "Turn this product photo into a premium studio shot with soft rim lighting",
      "image_urls": ["https://example.com/reference-image.png"],
      "size": "4:3",
      "enable_safety_checker": true
    }
  }'
```


## OpenAPI

````yaml api-manual/image-series/z-image.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Z-Image API
  description: Z-Image Generation with unified text-to-image and image editing support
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
        - Z-Image
      summary: Submit Z-Image Generation Task
      description: >-
        Generate images using Z-Image model with unified text-to-image and image
        editing support
      operationId: submitZImageTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              z-image-text:
                summary: Z-Image Text-to-Image
                value:
                  model: z-image
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: A serene mountain landscape at sunset with vibrant colors
                    size: '1:1'
                    enable_safety_checker: true
              z-image-edit:
                summary: Z-Image Image Editing
                value:
                  model: z-image
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      Turn this product photo into a premium studio shot with
                      soft rim lighting
                    image_urls:
                      - https://example.com/reference-image.png
                    size: '4:3'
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
          description: Z-Image model identifier
          enum:
            - z-image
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
            Input parameters for generation. `size` is required for
            text-to-image. When `image_urls` is present, the request is routed
            to image editing automatically and `size` becomes optional.
          properties:
            prompt:
              type: string
              description: Generation prompt describing the desired output
              maxLength: 1000
              example: A beautiful sunset over the ocean
            image_urls:
              type: array
              items:
                type: string
                format: uri
              maxItems: 1
              description: >-
                Optional reference image array for editing. Must contain exactly
                1 public image URL. Supported formats: JPEG, PNG, WEBP. Max
                size: 10MB.
              example:
                - https://example.com/reference-image.png
            size:
              type: string
              description: >-
                Image size ratio. Required for text-to-image and optional for
                image editing.
              enum:
                - '1:1'
                - '4:3'
                - '3:4'
                - '16:9'
                - '9:16'
              example: '1:1'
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