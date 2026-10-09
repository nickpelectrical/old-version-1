> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Kling-o1

> A high-consistency image generation model optimized for precise reference alignment and fine detail control, ideal for character and product-focused use cases

<Tip>
  1. After submission, a `task_id` will be returned. If you provided a `callback_url`, when the task status becomes `finished` or `failed`, a POST request will be sent to the `callback_url`.
  2. Regardless of whether `callback_url` is provided, you can retrieve the response result through the unified [Query Task Status](/api-manual/task-management/status) endpoint.
</Tip>

## Available Model

* **kling-o1-image-edit** - Image editing with reference images and optional element guidance

## Supported Parameters

* `prompt` - Required editing prompt
* `image_urls` - Required reference image URLs, `1-10` images
* `elements` - Optional array of element descriptors for character/object control. Reference them in prompt as `@Element1`, `@Element2`, etc. Recommended structure: `frontal_image_url` for the main face/object image, and optional `reference_image_urls` for additional reference views
* `resolution` - `1K` or `2K`
* `size` - `auto`, `16:9`, `9:16`, `1:1`, `4:3`, `3:4`, `3:2`, `2:3`, `21:9`
* `output_format` - `jpeg`, `png`, `webp`
* `n` - Number of output images, `1-9`

## Billing Notes

Billing is based on the selected resolution and the output count specified by `n`.

* Total charge depends on the selected resolution and `n`

## How to Call

Use the unified submit endpoint: `POST /api/generate/submit`

```bash theme={null}
curl --request POST \
  --url https://api.poyo.ai/api/generate/submit \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "model": "kling-o1-image-edit",
    "callback_url": "https://your-domain.com/callback",
    "input": {
      "prompt": "Transform the product shot into a premium studio campaign image",
      "image_urls": ["https://example.com/reference1.png"],
      "elements": [
        {
          "frontal_image_url": "https://example.com/subject-front.png",
          "reference_image_urls": ["https://example.com/subject-side.png"]
        }
      ],
      "resolution": "2K",
      "size": "16:9",
      "output_format": "png",
      "n": 2
    }
  }'
```


## OpenAPI

````yaml api-manual/image-series/kling-o1.json POST /api/generate/submit
openapi: 3.0.0
info:
  title: PoYo AI - Kling-O1-Image-Edit API
  description: >-
    A high-consistency image generation model optimized for precise reference
    alignment and fine detail control, ideal for character and product-focused
    use cases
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
        - Kling-O1-Image-Edit
      summary: Submit Kling-O1-Image-Edit Generation Task
      description: >-
        A high-consistency image generation model optimized for precise
        reference alignment and fine detail control, ideal for character and
        product-focused use cases
      operationId: submitKlingO1ImageEditTask
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitRequest'
            examples:
              kling-o1-image-edit:
                summary: Kling-O1-Image-Edit Image Editing
                value:
                  model: kling-o1-image-edit
                  callback_url: https://your-domain.com/callback
                  input:
                    prompt: >-
                      Transform the product shot into a premium studio campaign
                      image
                    image_urls:
                      - https://example.com/reference1.png
                    elements:
                      - frontal_image_url: https://example.com/subject-front.png
                        reference_image_urls:
                          - https://example.com/subject-side.png
                    resolution: 2K
                    size: '16:9'
                    output_format: png
                    'n': 2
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
          description: Kling-O1-Image-Edit model identifier
          enum:
            - kling-o1-image-edit
        callback_url:
          type: string
          format: uri
          description: Webhook callback URL for result notifications
          example: https://your-domain.com/callback
        input:
          type: object
          required:
            - prompt
            - image_urls
          description: Input parameters for image editing
          properties:
            prompt:
              type: string
              description: Editing prompt describing the desired output
              maxLength: 2000
              example: Transform the product shot into a premium studio campaign image
            image_urls:
              type: array
              items:
                type: string
                format: uri
              minItems: 1
              maxItems: 10
              description: >-
                Reference image URLs for editing. Required for
                kling-o1-image-edit.
              example:
                - https://example.com/reference1.png
            elements:
              type: array
              description: >-
                Optional array of element descriptors for character/object
                control. Reference them in prompt as @Element1, @Element2, etc.
                Recommended fields are `frontal_image_url` and optional
                `reference_image_urls`.
              items:
                type: object
                properties:
                  frontal_image_url:
                    type: string
                    format: uri
                    description: Public image URL for the main face/object reference.
                  reference_image_urls:
                    type: array
                    description: >-
                      Optional additional public image URLs for the same
                      element.
                    items:
                      type: string
                      format: uri
                additionalProperties: true
              example:
                - frontal_image_url: https://example.com/subject-front.png
                  reference_image_urls:
                    - https://example.com/subject-side.png
            resolution:
              type: string
              description: Output resolution preset
              enum:
                - 1K
                - 2K
              default: 1K
              example: 2K
            size:
              type: string
              description: Output aspect ratio preset
              enum:
                - auto
                - '16:9'
                - '9:16'
                - '1:1'
                - '4:3'
                - '3:4'
                - '3:2'
                - '2:3'
                - '21:9'
              default: auto
              example: '16:9'
            output_format:
              type: string
              description: Output image format.
              enum:
                - jpeg
                - png
                - webp
              default: png
              example: png
            'n':
              type: integer
              description: >-
                Number of images to generate (1-9). Billing is based on the
                selected resolution and `n`.
              minimum: 1
              maximum: 9
              default: 1
              example: 2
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