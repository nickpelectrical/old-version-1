> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Upload File Stream

> Upload files to PoYo AI using multipart/form-data format for direct file uploads

## Usage Guide

* This endpoint enables direct file uploads using the standard `multipart/form-data` format
* Supports uploading files directly from local storage with automatic file type identification
* Best suited for local file uploads from desktop applications, mobile apps, or web forms
* Files are immediately accessible via the returned URL. Images remain available for 72 hours; videos remain available for 24 hours when stored under the `temp/videos` lifecycle prefix

## Parameter Details

* **File Upload Requirement**:

  * The `file` field must contain binary file data

  * Supported image formats: **JPEG, PNG, GIF, WebP**

  * Supported video formats: **MP4, WebM, MOV/QuickTime, AVI, MKV**

  * Maximum upload limit: **1 file per request**. Videos are limited to **100MB**

  * The system automatically identifies the file type from the binary data

* **Parameter Naming Convention**:

  * This endpoint supports both **snake\_case** and **camelCase** naming conventions

  * `upload_path` or `uploadPath` - both are accepted

  * `file_name` or `fileName` - both are accepted

  * Use whichever convention matches your application's coding style

* **Storage Configuration**:

  * All files are automatically stored with a `temp/` prefix in the storage path

  * If you specify `upload_path: "photos"`, the actual path will be `temp/photos`

  * Images expire and are automatically deleted **72 hours** after upload

  * Videos uploaded with the default path are stored under `temp/videos/` and expire after **24 hours** when the R2 lifecycle rule is configured for that prefix

* **File Naming**:

  * If `file_name` is not provided, the system generates a unique name in the format: `{timestamp}_{random}_{extension}`

  * Example auto-generated name: `20251229130857_a8B9cD2e.png`

## Developer Notes

* When to use file stream upload:

  * Direct file uploads from user's local storage

  * Form-based file uploads from web applications

  * Mobile app file uploads

  * Server-to-server file transfers

* This is the most efficient upload method for files already stored on disk

* The multipart/form-data format is standard across all programming languages and HTTP clients

* For persistent storage needs, download and save the file locally before expiration: 72 hours for images, 24 hours for videos

## Rate Limits and Quotas

* **Rate Limit**: 10 requests per 60-second fixed window per authenticated user, per upload endpoint

* When the rate limit is exceeded, you will receive a `429 Too Many Requests` error

* The fixed window starts with the first request in the window and is shared by JWT and API key requests from the same user

* Implement exponential backoff retry logic for handling rate limit errors

## Common Error Scenarios

* **Missing File**: No file was provided in the request body (422 error)

* **Unsupported File Type**: The uploaded file is not a supported image format (JPEG, PNG, GIF, WebP) or video format (MP4, WebM, MOV/QuickTime, AVI, MKV)

* **Video Too Large**: The uploaded video exceeds the 100MB limit (413 error)

* **Empty File**: The uploaded file has zero bytes or is corrupted

* **Authentication Error**: Missing or invalid API key in the Authorization header

## Example Usage

### cURL Example

```bash theme={null}
curl -X POST "https://api.poyo.ai/api/common/upload/stream" \
  -H "Authorization: Bearer PoYo_API_KEY" \
  -F "file=@/path/to/image.png" \
  -F "file_name=my-image.png"
```

### Python Example

```python theme={null}
import requests

url = "https://api.poyo.ai/api/common/upload/stream"
headers = {"Authorization": "Bearer PoYo_API_KEY"}

files = {"file": open("/path/to/image.png", "rb")}  # or /path/to/video.mp4
data = {"file_name": "my-image.png"}

response = requests.post(url, headers=headers, files=files, data=data)
print(response.json())
```

### JavaScript Example (Node.js)

```javascript theme={null}
const FormData = require('form-data');
const fs = require('fs');
const axios = require('axios');

const form = new FormData();
form.append('file', fs.createReadStream('/path/to/image.png')); // or /path/to/video.mp4
form.append('file_name', 'my-image.png');

axios.post('https://api.poyo.ai/api/common/upload/stream', form, {
  headers: {
    'Authorization': 'Bearer PoYo_API_KEY',
    ...form.getHeaders()
  }
})
.then(response => console.log(response.data))
.catch(error => console.error(error));
```

### Video Upload Example

```bash theme={null}
curl -X POST "https://api.poyo.ai/api/common/upload/stream"   -H "Authorization: Bearer PoYo_API_KEY"   -F "file=@/path/to/video.mp4"   -F "file_name=my-video.mp4"
```

Video uploads using the default path are stored under `temp/videos/`. Configure the R2 lifecycle rule for this prefix to expire objects after 1 day.


## OpenAPI

````yaml api-manual/file-series/upload-stream.json POST /api/common/upload/stream
openapi: 3.0.0
info:
  title: PoYo AI - Upload File Stream
  description: >-
    Upload files to PoYo AI using multipart/form-data format for direct file
    uploads
  version: 1.0.0
servers:
  - url: https://api.poyo.ai
    description: Production server
security:
  - BearerAuth: []
paths:
  /api/common/upload/stream:
    post:
      tags:
        - File Upload
      summary: Upload File Stream
      description: >-
        Upload files using multipart/form-data format. Supports image uploads
        and video uploads. Videos are stored under the temp/videos prefix by
        default, are limited to 100MB, and expire after 24 hours.
      operationId: uploadFileStream
      requestBody:
        required: true
        content:
          multipart/form-data:
            schema:
              $ref: '#/components/schemas/UploadStreamRequest'
            examples:
              basic-upload:
                summary: Basic File Upload
                value:
                  file: (binary file data)
              custom-naming-snake-case:
                summary: Upload with Custom Path and Name (snake_case)
                value:
                  file: (binary file data)
                  upload_path: photos
                  file_name: vacation-photo.jpg
              custom-naming-camel-case:
                summary: Upload with Custom Path and Name (camelCase)
                value:
                  file: (binary file data)
                  uploadPath: documents
                  fileName: profile-image.png
              video-upload:
                summary: Video Upload
                value:
                  file: (binary video data)
                  file_name: input-video.mp4
      responses:
        '200':
          description: File uploaded successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/UploadResponse'
        '400':
          description: Bad request - Unsupported file type or empty file
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              examples:
                unsupported-type:
                  summary: Unsupported File Type
                  value:
                    detail: 'Unsupported file type: application/pdf'
                empty-file:
                  summary: Empty File
                  value:
                    detail: File is empty
        '401':
          description: Unauthorized - Missing or invalid authentication
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              examples:
                not-authenticated:
                  summary: Not Authenticated
                  value:
                    detail: Not authenticated
        '413':
          description: Payload too large - Video exceeds 100MB limit
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              examples:
                video-too-large:
                  summary: Video Too Large
                  value:
                    detail: Video file too large. Maximum size is 100MB
        '422':
          description: Unprocessable Entity - Missing required file field
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ValidationErrorResponse'
              examples:
                missing-file:
                  summary: Missing File Field
                  value:
                    detail:
                      - loc:
                          - body
                          - file
                        msg: field required
                        type: value_error.missing
        '429':
          description: >-
            Rate limit exceeded - 10 requests per 60-second fixed window per
            authenticated user, per upload endpoint
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              examples:
                rate-limit:
                  summary: Rate Limit Exceeded
                  value:
                    detail: Rate limit exceeded
        '500':
          description: Server error - Storage connection or upload failure
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
              examples:
                server-error:
                  summary: Server Error
                  value:
                    detail: 'Upload failed: Failed to write file to storage'
components:
  schemas:
    UploadStreamRequest:
      type: object
      required:
        - file
      properties:
        file:
          type: string
          format: binary
          description: >-
            File binary data to upload.


            **Supported image formats**: JPEG, PNG, GIF, WebP


            **Supported video formats**: MP4, WebM, QuickTime/MOV, AVI, MKV


            **Maximum**: 1 file per request. Videos are limited to 100MB.


            **Retention**: Images expire after 72 hours. Videos expire after 24
            hours when stored under the temp/videos lifecycle prefix.


            **Note**: The system automatically identifies and categorizes file
            types.
        upload_path:
          type: string
          description: >-
            Custom storage directory path.


            Supports both naming conventions:

            - **snake_case**: `upload_path`

            - **camelCase**: `uploadPath`


            If not specified, the system uses `temp`. Video uploads using the
            default `temp` path are stored as `temp/videos`.


            **Note**: API routing normalizes custom paths under the `temp/`
            prefix.
          example: photos
        file_name:
          type: string
          description: >-
            Custom filename for the uploaded file.


            Supports both naming conventions:

            - **snake_case**: `file_name`

            - **camelCase**: `fileName`


            If not specified, the system will generate a unique filename in the
            format: `{timestamp}_{random}_{extension}`


            **Example auto-generated name**: `20251229130857_a8B9cD2e.png`
          example: photo.png
    UploadResponse:
      type: object
      required:
        - success
        - code
        - msg
        - data
      properties:
        success:
          type: boolean
          example: true
          description: Indicates whether the upload was successful
        code:
          type: integer
          example: 200
          description: HTTP status code
        msg:
          type: string
          example: File uploaded successfully
          description: Response message
        data:
          type: object
          required:
            - file_id
            - file_name
            - file_size
            - mime_type
            - file_url
            - download_url
            - expires_at
          properties:
            file_id:
              type: string
              example: 872defd8180ee9c6d32265ef4e8d255b
              description: Unique file identifier (MD5 hash)
            file_name:
              type: string
              example: test-stream.png
              description: The stored filename
            original_name:
              type: string
              example: uploaded-file.png
              description: The original filename from the uploaded file
            file_size:
              type: integer
              example: 3242
              description: File size in bytes
            mime_type:
              type: string
              example: image/png
              description: MIME type of the uploaded file, such as image/png or video/mp4
            upload_path:
              type: string
              example: temp/videos
              description: >-
                Storage path. Default video uploads use temp/videos; default
                image uploads use temp.
            file_url:
              type: string
              format: uri
              example: https://storage.poyo.ai/temp/videos/input-video.mp4
              description: Direct access URL for the uploaded file
            download_url:
              type: string
              format: uri
              example: https://storage.poyo.ai/temp/videos/input-video.mp4
              description: Download URL (same as file_url)
            upload_time:
              type: string
              format: date-time
              example: '2025-12-29T13:09:04.731057'
              description: Upload timestamp in ISO 8601 format
            expires_at:
              type: string
              format: date-time
              example: '2026-01-01T13:09:04.731057'
              description: >-
                Expiration timestamp in ISO 8601 format. Images expire after 72
                hours; videos expire after 24 hours.
    ErrorResponse:
      type: object
      required:
        - detail
      properties:
        detail:
          type: string
          description: Error message describing what went wrong
          example: Not authenticated
    ValidationErrorResponse:
      type: object
      required:
        - detail
      properties:
        detail:
          type: array
          description: List of validation errors
          items:
            type: object
            properties:
              loc:
                type: array
                items:
                  type: string
                description: Location of the validation error
              msg:
                type: string
                description: Error message
              type:
                type: string
                description: Error type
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

        Authorization: Bearer PoYo_API_KEY

        ```

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.