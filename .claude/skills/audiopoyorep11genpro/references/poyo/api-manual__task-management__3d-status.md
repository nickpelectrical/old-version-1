> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Get Task Status

> Query 3D task execution status and retrieve generated model files

# Get Task Status

Query the execution status of 3D generation tasks and retrieve generated model files when complete.

## Endpoint

```http theme={null}
GET https://api.poyo.ai/api/generate/status/{task_id}
```

## Authentication

All requests require Bearer token authentication:

```bash theme={null}
Authorization: Bearer YOUR_API_KEY
```

## Parameters

### Path Parameters

| Parameter | Type | Required | Description |
| - | - | - | - |
| `task_id` | string | Yes | Unique task identifier returned from the submit endpoint |

## Response

### Success Response (200)

```json theme={null}
{
  "code": 200,
  "data": {
    "task_id": "9OTM0HH9LBS63LF0",
    "status": "finished",
    "credits_amount": 30,
    "files": [
      {
        "file_url": "https://cdn.doculator.org/3d/9OTM0HH9LBS63LF0/9OTM0HH9LBS63LF0_1.glb",
        "file_type": "3d"
      },
      {
        "file_url": "https://cdn.doculator.org/3d/9OTM0HH9LBS63LF0/9OTM0HH9LBS63LF0_2.png",
        "file_type": "image"
      },
      {
        "file_url": "https://cdn.doculator.org/3d/9OTM0HH9LBS63LF0/9OTM0HH9LBS63LF0_3.glb",
        "file_type": "3d"
      }
    ],
    "created_time": "2026-05-12T02:36:12",
    "progress": 100
  }
}
```

### Response Fields

| Field | Type | Description |
| - | - | - |
| `code` | integer | HTTP status code (200 for success) |
| `data.task_id` | string | Unique task identifier |
| `data.status` | string | Task status: `not_started`, `running`, `finished`, `failed` |
| `data.credits_amount` | number | Credits charged for the task |
| `data.files` | array | Generated 3D model, preview image, and supporting files when status is `finished` |
| `data.files[].label` | string | Optional file label, such as `model_glb`, `thumbnail`, a model format label, texture label, or animation label |
| `data.files[].file_url` | string | Direct URL to generated file |
| `data.files[].file_type` | string | Type of generated file: `3d`, `image`, or `other` |
| `data.files[].format` | string | Optional file format, such as `glb`, `fbx`, `obj`, `usdz`, `stl`, or `png` |
| `data.files[].content_type` | string | Optional MIME type of the generated file |
| `data.files[].file_name` | string | Optional file name |
| `data.files[].file_size` | integer | Optional file size in bytes |
| `data.created_time` | string | ISO 8601 timestamp of task creation |
| `data.progress` | number | Completion percentage (0-100) |
| `data.error_message` | string | Error description when status is `failed`; omitted for successful tasks |

### Status Values

| Status | Description |
| - | - |
| `not_started` | Task is queued, waiting to be processed |
| `running` | Task is currently being generated |
| `finished` | Task completed successfully, results available in `files` |
| `failed` | Task failed, error details in `error_message` |

## Code Example

```bash theme={null}
curl -X GET https://api.poyo.ai/api/generate/status/task-unified-1757165031-uyujaw3d \
  -H "Authorization: Bearer YOUR_API_KEY"
```

## Important Notes

<Warning>
  **Content Validity**: Generated 3D files are accessible for **24 hours** after creation. Download and save your content promptly.
</Warning>

<Tip>
  **Webhooks**: Instead of polling, you can provide a `callback_url` when submitting tasks to receive automatic notifications. See [3D Webhook Callbacks](/api-manual/task-management/3d-webhooks).
</Tip>


## OpenAPI

````yaml api-manual/task-management/3d-status.json GET /api/generate/status/{task_id}
openapi: 3.1.0
info:
  title: PoYo AI - 3D Task Status API
  description: Query 3D task execution status and retrieve generated model files
  version: 1.0.0
servers:
  - url: https://api.poyo.ai
security:
  - BearerAuth: []
paths:
  /api/generate/status/{task_id}:
    get:
      tags:
        - 3D Task Management
      summary: Query 3D Task Status
      operationId: queryThreeDTaskStatus
      parameters:
        - name: task_id
          in: path
          required: true
          schema:
            type: string
          description: Unique task identifier returned from the submit endpoint
      responses:
        '200':
          description: Task status
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StatusResponse'
              examples:
                finished:
                  summary: Finished 3D task
                  value:
                    code: 200
                    data:
                      task_id: 9OTM0HH9LBS63LF0
                      status: finished
                      credits_amount: 30
                      files:
                        - file_url: >-
                            https://cdn.doculator.org/3d/9OTM0HH9LBS63LF0/9OTM0HH9LBS63LF0_1.glb
                          file_type: 3d
                        - file_url: >-
                            https://cdn.doculator.org/3d/9OTM0HH9LBS63LF0/9OTM0HH9LBS63LF0_2.png
                          file_type: image
                        - file_url: >-
                            https://cdn.doculator.org/3d/9OTM0HH9LBS63LF0/9OTM0HH9LBS63LF0_3.glb
                          file_type: 3d
                      created_time: '2026-05-12T02:36:12'
                      progress: 100
components:
  schemas:
    StatusResponse:
      type: object
      required:
        - code
        - data
      properties:
        code:
          type: integer
          example: 200
        data:
          $ref: '#/components/schemas/TaskStatus'
      example:
        code: 200
        data:
          task_id: 9OTM0HH9LBS63LF0
          status: finished
          credits_amount: 30
          files:
            - file_url: >-
                https://cdn.doculator.org/3d/9OTM0HH9LBS63LF0/9OTM0HH9LBS63LF0_1.glb
              file_type: 3d
            - file_url: >-
                https://cdn.doculator.org/3d/9OTM0HH9LBS63LF0/9OTM0HH9LBS63LF0_2.png
              file_type: image
            - file_url: >-
                https://cdn.doculator.org/3d/9OTM0HH9LBS63LF0/9OTM0HH9LBS63LF0_3.glb
              file_type: 3d
          created_time: '2026-05-12T02:36:12'
          progress: 100
    TaskStatus:
      type: object
      properties:
        task_id:
          type: string
        status:
          type: string
          enum:
            - not_started
            - running
            - finished
            - failed
          example: finished
        credits_amount:
          type: number
          description: Credits charged for the task
          example: 30
        files:
          type: array
          items:
            $ref: '#/components/schemas/FileItem'
        created_time:
          type: string
          format: date-time
        progress:
          type: number
          example: 100
        error_message:
          type:
            - string
            - 'null'
      example:
        task_id: 9OTM0HH9LBS63LF0
        status: finished
        credits_amount: 30
        files:
          - file_url: >-
              https://cdn.doculator.org/3d/9OTM0HH9LBS63LF0/9OTM0HH9LBS63LF0_1.glb
            file_type: 3d
          - file_url: >-
              https://cdn.doculator.org/3d/9OTM0HH9LBS63LF0/9OTM0HH9LBS63LF0_2.png
            file_type: image
          - file_url: >-
              https://cdn.doculator.org/3d/9OTM0HH9LBS63LF0/9OTM0HH9LBS63LF0_3.glb
            file_type: 3d
        created_time: '2026-05-12T02:36:12'
        progress: 100
    FileItem:
      type: object
      required:
        - file_url
        - file_type
      properties:
        label:
          type: string
          description: Optional file label when provided by the model
        file_url:
          type: string
          format: uri
          example: https://cdn.doculator.org/3d/9OTM0HH9LBS63LF0/9OTM0HH9LBS63LF0_1.glb
        file_type:
          type: string
          enum:
            - 3d
            - image
            - other
          example: 3d
        format:
          type: string
          description: Optional file format when provided by the model
        content_type:
          type: string
          description: Optional MIME type when provided by the model
        file_name:
          type: string
          description: Optional file name when provided by the model
        file_size:
          type: integer
          description: Optional file size in bytes when provided by the model
      example:
        file_url: https://cdn.doculator.org/3d/9OTM0HH9LBS63LF0/9OTM0HH9LBS63LF0_1.glb
        file_type: 3d
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: API Key

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.