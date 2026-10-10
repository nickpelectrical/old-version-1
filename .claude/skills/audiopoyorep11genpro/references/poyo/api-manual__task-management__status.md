> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Get Task Status

> Query task execution status and retrieve generation results

# Get Task Status

Query the execution status of image, video, audio, and 3D generation tasks and retrieve results when complete.

## Endpoint

```http theme={null}
GET https://api.poyo.ai/api/generate/status/{task_id}
```

## Authentication

All requests require Bearer token authentication:

```bash theme={null}
Authorization: Bearer YOUR_API_KEY
```

<Card title="Get API Key" icon="key" href="https://poyo.ai/dashboard/api-key">
  Generate your API key from the console
</Card>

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
    "task_id": "task-unified-1757165031-uyujaw3d",
    "status": "finished",
    "credits_amount": 2,
    "files": [
      {
        "file_url": "https://storage.poyo.ai/generated/image-abc123.jpg",
        "file_type": "image"
      }
    ],
    "created_time": "2025-11-12T10:30:00",
    "progress": 100,
    "error_message": null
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
| `data.files` | array | Generated media files (when status is `finished`) |
| `data.files[].file_url` | string | Direct URL to generated file |
| `data.files[].file_type` | string | Type of generated file: `image`, `video`, `audio`, `3d`, or `other` |
| `data.files[].label` | string | Optional file label. Common for 3D outputs, such as `model_glb` or `thumbnail` |
| `data.files[].format` | string | Optional file format, such as `glb`, `fbx`, `obj`, `png`, or `mp4` |
| `data.files[].content_type` | string | Optional MIME type of the generated file |
| `data.files[].file_name` | string | Optional file name |
| `data.files[].file_size` | integer | Optional file size in bytes |
| `data.files[]` structured fields | object | Some audio workflows return fields such as `voice_id`, `voice_status`, `is_available`, or `origin_data` instead of a single media URL |
| `data.created_time` | string | ISO 8601 timestamp of task creation |
| `data.progress` | integer | Completion percentage (0-100) |
| `data.error_message` | string | Error description (when status is `failed`) |

### Status Values

| Status | Description |
| - | - |
| `not_started` | Task is queued, waiting to be processed |
| `running` | Task is currently being generated |
| `finished` | Task completed successfully, results available in `files` |
| `failed` | Task failed, error details in `error_message` |

## Response Examples by Status

### Not Started

```json theme={null}
{
  "code": 200,
  "data": {
    "task_id": "task-unified-1757165031-uyujaw3d",
    "status": "not_started",
    "credits_amount": 2,
    "files": [],
    "created_time": "2025-11-12T10:30:00",
    "progress": 0,
    "error_message": null
  }
}
```

### Running

```json theme={null}
{
  "code": 200,
  "data": {
    "task_id": "task-unified-1757165031-uyujaw3d",
    "status": "running",
    "credits_amount": 2,
    "files": [],
    "created_time": "2025-11-12T10:30:00",
    "progress": 45,
    "error_message": null
  }
}
```

### Finished (Image)

```json theme={null}
{
  "code": 200,
  "data": {
    "task_id": "task-unified-1757165031-uyujaw3d",
    "status": "finished",
    "credits_amount": 2,
    "files": [
      {
        "file_url": "https://storage.poyo.ai/generated/image-abc123.jpg",
        "file_type": "image"
      }
    ],
    "created_time": "2025-11-12T10:30:00",
    "progress": 100,
    "error_message": null
  }
}
```

### Finished (Video)

```json theme={null}
{
  "code": 200,
  "data": {
    "task_id": "task-unified-1757165211-xyz789",
    "status": "finished",
    "credits_amount": 20,
    "files": [
      {
        "file_url": "https://storage.poyo.ai/generated/video-xyz789.mp4",
        "file_type": "video"
      }
    ],
    "created_time": "2025-11-12T10:30:00",
    "progress": 100,
    "error_message": null
  }
}
```

### Finished (TTS)

```json theme={null}
{
  "code": 200,
  "data": {
    "task_id": "KAI9LGP3UIXLG51W",
    "status": "finished",
    "credits_amount": 1,
    "files": [
      {
        "file_url": "https://cdn.doculator.org/audios/KAI9LGP3UIXLG51W/KAI9LGP3UIXLG51W.mp3",
        "file_type": "audio"
      },
      {
        "file_url": "https://cdn.doculator.org/audios/KAI9LGP3UIXLG51W/timestamps.json",
        "file_type": "other"
      }
    ],
    "created_time": "2026-05-13T10:39:39",
    "progress": 100,
    "error_message": null
  }
}
```

### Finished (3D)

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

### Failed

```json theme={null}
{
  "code": 200,
  "data": {
    "task_id": "task-unified-1757165031-uyujaw3d",
    "status": "failed",
    "credits_amount": 0,
    "files": [],
    "created_time": "2025-11-12T10:30:00",
    "progress": 0,
    "error_message": "The prompt violates our content policy"
  }
}
```

## Code Examples

### cURL

```bash theme={null}
curl -X GET https://api.poyo.ai/api/generate/status/task-unified-1757165031-uyujaw3d \
  -H "Authorization: Bearer YOUR_API_KEY"
```

### Python

```python theme={null}
import requests
import json

API_KEY = "your-api-key-here"
task_id = "task-unified-1757165031-uyujaw3d"

response = requests.get(
    f"https://api.poyo.ai/api/generate/status/{task_id}",
    headers={"Authorization": f"Bearer {API_KEY}"}
)

result = response.json()
data = result["data"]

print(f"Status: {data['status']}")
print(f"Progress: {data['progress']}%")
print(f"Credits: {data['credits_amount']}")

if data["status"] == "finished":
    for item in data["files"]:
        if "file_url" in item:
            print(f"Generated file: {item['file_url']}")
        else:
            print(f"Structured result: {json.dumps(item)}")
elif data["status"] == "failed":
    print(f"Error: {data['error_message']}")
```

### JavaScript / Node.js

```javascript theme={null}
const API_KEY = 'your-api-key-here';
const taskId = 'task-unified-1757165031-uyujaw3d';

const response = await fetch(
  `https://api.poyo.ai/api/generate/status/${taskId}`,
  {
    headers: {
      'Authorization': `Bearer ${API_KEY}`
    }
  }
);

const result = await response.json();
const data = result.data;

console.log(`Status: ${data.status}`);
console.log(`Progress: ${data.progress}%`);
console.log(`Credits: ${data.credits_amount}`);

if (data.status === 'finished') {
  data.files.forEach(item => {
    if (item.file_url) {
      console.log(`Generated file: ${item.file_url}`);
    } else {
      console.log(`Structured result: ${JSON.stringify(item)}`);
    }
  });
} else if (data.status === 'failed') {
  console.log(`Error: ${data.error_message}`);
}
```

### Go

```go theme={null}
package main

import (
    "encoding/json"
    "fmt"
    "io"
    "net/http"
)

const (
    APIKey = "your-api-key-here"
    BaseURL = "https://api.poyo.ai"
)

type APIResponse struct {
    Code int      `json:"code"`
    Data TaskData `json:"data"`
}

type TaskData struct {
    TaskID       string      `json:"task_id"`
    Status       string      `json:"status"`
    Files        []map[string]any `json:"files"`
    CreatedTime  string      `json:"created_time"`
    Progress     int         `json:"progress"`
    CreditsAmount float64     `json:"credits_amount"`
    ErrorMessage *string     `json:"error_message"`
}

func main() {
    taskID := "task-unified-1757165031-uyujaw3d"

    req, _ := http.NewRequest(
        "GET",
        fmt.Sprintf("%s/api/generate/status/%s", BaseURL, taskID),
        nil,
    )
    req.Header.Set("Authorization", "Bearer "+APIKey)

    client := &http.Client{}
    resp, err := client.Do(req)
    if err != nil {
        panic(err)
    }
    defer resp.Body.Close()

    body, _ := io.ReadAll(resp.Body)

    var apiResp APIResponse
    json.Unmarshal(body, &apiResp)

    data := apiResp.Data
    fmt.Printf("Status: %s\n", data.Status)
    fmt.Printf("Progress: %d%%\n", data.Progress)
    fmt.Printf("Credits: %.2f\n", data.CreditsAmount)

    if data.Status == "finished" {
        for _, item := range data.Files {
            if fileURL, ok := item["file_url"].(string); ok {
                fmt.Printf("Generated file: %s\n", fileURL)
            } else {
                encoded, _ := json.Marshal(item)
                fmt.Printf("Structured result: %s\n", encoded)
            }
        }
    } else if data.Status == "failed" {
        fmt.Printf("Error: %s\n", *data.ErrorMessage)
    }
}
```

### Java

```java theme={null}
import java.net.http.*;
import java.net.URI;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.JsonNode;

public class PoYoAPI {
    private static final String API_KEY = "your-api-key-here";
    private static final String BASE_URL = "https://api.poyo.ai";

    public static void main(String[] args) throws Exception {
        String taskId = "task-unified-1757165031-uyujaw3d";

        HttpClient client = HttpClient.newHttpClient();
        HttpRequest request = HttpRequest.newBuilder()
            .uri(URI.create(BASE_URL + "/api/generate/status/" + taskId))
            .header("Authorization", "Bearer " + API_KEY)
            .GET()
            .build();

        HttpResponse<String> response = client.send(
            request,
            HttpResponse.BodyHandlers.ofString()
        );

        ObjectMapper mapper = new ObjectMapper();
        JsonNode root = mapper.readTree(response.body());
        JsonNode data = root.get("data");

        String status = data.get("status").asText();
        int progress = data.get("progress").asInt();
        double creditsAmount = data.get("credits_amount").asDouble();

        System.out.println("Status: " + status);
        System.out.println("Progress: " + progress + "%");
        System.out.println("Credits: " + creditsAmount);

        if ("finished".equals(status)) {
            JsonNode files = data.get("files");
            files.forEach(item -> {
                if (item.hasNonNull("file_url")) {
                    System.out.println("Generated file: " + item.get("file_url").asText());
                } else {
                    System.out.println("Structured result: " + item.toString());
                }
            });
        } else if ("failed".equals(status)) {
            System.out.println("Error: " + data.get("error_message").asText());
        }
    }
}
```

### PHP

```php theme={null}
<?php

$apiKey = 'your-api-key-here';
$taskId = 'task-unified-1757165031-uyujaw3d';
$baseUrl = 'https://api.poyo.ai';

$ch = curl_init();
curl_setopt($ch, CURLOPT_URL, "$baseUrl/api/generate/status/$taskId");
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
curl_setopt($ch, CURLOPT_HTTPHEADER, [
    "Authorization: Bearer $apiKey"
]);

$response = curl_exec($ch);
curl_close($ch);

$result = json_decode($response, true);
$data = $result['data'];

echo "Status: {$data['status']}\n";
echo "Progress: {$data['progress']}%\n";
echo "Credits: {$data['credits_amount']}\n";

if ($data['status'] === 'finished') {
    foreach ($data['files'] as $item) {
        if (isset($item['file_url'])) {
            echo "Generated file: {$item['file_url']}\n";
        } else {
            echo "Structured result: " . json_encode($item) . "\n";
        }
    }
} elseif ($data['status'] === 'failed') {
    echo "Error: {$data['error_message']}\n";
}
```

### Ruby

```ruby theme={null}
require 'net/http'
require 'json'
require 'uri'

api_key = 'your-api-key-here'
task_id = 'task-unified-1757165031-uyujaw3d'
base_url = 'https://api.poyo.ai'

uri = URI("#{base_url}/api/generate/status/#{task_id}")
request = Net::HTTP::Get.new(uri)
request['Authorization'] = "Bearer #{api_key}"

response = Net::HTTP.start(uri.hostname, uri.port, use_ssl: true) do |http|
  http.request(request)
end

result = JSON.parse(response.body)
data = result['data']

puts "Status: #{data['status']}"
puts "Progress: #{data['progress']}%"
puts "Credits: #{data['credits_amount']}"

if data['status'] == 'finished'
  data['files'].each do |item|
    if item['file_url']
      puts "Generated file: #{item['file_url']}"
    else
      puts "Structured result: #{JSON.generate(item)}"
    end
  end
elsif data['status'] == 'failed'
  puts "Error: #{data['error_message']}"
end
```

## Polling Best Practices

When polling for task completion, follow these recommendations:

<Tip>
  **Poll Interval**: Check status every 2-5 seconds. Avoid polling more frequently to prevent rate limiting.
</Tip>

<Tip>
  **Timeout**: Implement timeouts to avoid infinite loops. Typical generation times:

  * Images: 15-60 seconds
  * Videos: 90-300 seconds
</Tip>

<Tip>
  **Exponential Backoff**: On rate limit (429) or server errors (5xx), implement exponential backoff (wait 1s, 2s, 4s, 8s...).
</Tip>

### Complete Polling Example

```python theme={null}
import requests
import time
import json

API_KEY = "your-api-key-here"
BASE_URL = "https://api.poyo.ai"

def wait_for_completion(task_id, timeout=600, poll_interval=2):
    """
    Wait for task completion with timeout

    Args:
        task_id: Task identifier
        timeout: Maximum wait time in seconds
        poll_interval: Seconds between checks

    Returns:
        Task data when complete

    Raises:
        TimeoutError: If timeout exceeded
        RuntimeError: If task failed
    """
    start_time = time.time()
    headers = {"Authorization": f"Bearer {API_KEY}"}

    while True:
        # Check timeout
        if time.time() - start_time > timeout:
            raise TimeoutError(f"Task did not complete within {timeout}s")

        # Get status
        response = requests.get(
            f"{BASE_URL}/api/generate/status/{task_id}",
            headers=headers
        )

        if response.status_code == 429:
            # Rate limited - wait longer
            time.sleep(poll_interval * 2)
            continue

        response.raise_for_status()
        result = response.json()
        data = result["data"]

        # Log progress
        elapsed = int(time.time() - start_time)
        print(f"[{elapsed}s] Status: {data['status']}, Progress: {data['progress']}%")

        # Check completion
        if data["status"] == "finished":
            print(f"✓ Task completed successfully")
            return data
        elif data["status"] == "failed":
            raise RuntimeError(f"Task failed: {data['error_message']}")

        time.sleep(poll_interval)

# Usage
try:
    task_id = "task-unified-1757165031-uyujaw3d"
    result = wait_for_completion(task_id)

    for item in result["files"]:
        if "file_url" in item:
            print(f"Download: {item['file_url']}")
        else:
            print(f"Structured result: {json.dumps(item)}")

except TimeoutError as e:
    print(f"Timeout: {e}")
except RuntimeError as e:
    print(f"Error: {e}")
```

## Error Responses

### HTTP Error Codes

| Code | Description | Action |
| - | - | - |
| 401 | Unauthorized | Check your API key |
| 403 | Forbidden | Task belongs to another user |
| 404 | Not Found | Task ID does not exist |
| 429 | Too Many Requests | Reduce polling frequency, implement backoff |
| 500 | Server Error | Retry with exponential backoff |
| 502 | Bad Gateway | Service temporarily unavailable, retry |

### Error Response Format

```json theme={null}
{
  "detail": "Task not found"
}
```

## Important Notes

<Warning>
  **Content Validity**: Generated images and videos are accessible for **24 hours** after creation. Download and save your content promptly.
</Warning>

<Info>
  **Credits**: Credits are only deducted when the task status becomes `finished`. Failed tasks do not consume credits.
</Info>

<Tip>
  **Webhooks**: Instead of polling, you can provide a `callback_url` when submitting tasks to receive automatic notifications. See the [Quick Start guide](/guides/getting-started/quickstart#webhook-callbacks).
</Tip>

## Next Steps

<CardGroup cols={2}>
  <Card title="Submit Task" icon="upload" href="/api-manual/overview">
    Learn how to submit generation tasks
  </Card>

  <Card title="Image Generation" icon="image" href="/api-manual/image-series/gpt-4o-image">
    Generate images with GPT-4o
  </Card>

  <Card title="Video Generation" icon="video" href="/api-manual/video-series/sora-2">
    Create videos with Sora 2
  </Card>

  <Card title="Quick Start" icon="rocket" href="/guides/getting-started/quickstart">
    Complete integration guide
  </Card>
</CardGroup>


## OpenAPI

````yaml openapi.json GET /api/generate/status/{task_id}
openapi: 3.0.0
info:
  title: PoYo AI API
  description: Professional Image, Video, and 3D Generation APIs
  version: 1.0.0
  contact:
    email: support@poyo.ai
servers:
  - url: https://api.poyo.ai
    description: Production server
security:
  - BearerAuth: []
paths:
  /api/generate/status/{task_id}:
    get:
      tags:
        - Task Management
      summary: Get task status
      description: Query the status and results of a generation task
      operationId: getTaskStatus
      parameters:
        - name: task_id
          in: path
          required: true
          schema:
            type: string
          description: Unique task identifier
      responses:
        '200':
          description: Task status retrieved successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StatusResponse'
        '404':
          description: Task not found
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ErrorResponse'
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
          description: HTTP status code
        data:
          type: object
          required:
            - task_id
            - status
            - credits_amount
            - files
            - created_time
            - progress
          properties:
            task_id:
              type: string
              example: task-unified-1757165031-uyujaw3d
              description: Unique task identifier
            status:
              type: string
              enum:
                - not_started
                - running
                - finished
                - failed
              example: finished
              description: Current task status
            credits_amount:
              type: number
              example: 2
              description: Credits charged for the task
            files:
              type: array
              description: Generated media files (populated when status is finished)
              items:
                type: object
                required:
                  - file_url
                  - file_type
                properties:
                  file_url:
                    type: string
                    format: uri
                    example: https://storage.poyo.ai/generated/image-abc123.jpg
                    description: Direct URL to the generated file (valid for 24 hours)
                  file_type:
                    type: string
                    enum:
                      - image
                      - video
                      - 3d
                      - other
                    example: image
                    description: 'Type of generated file: ''image'', ''video'', ''3d'', or ''other'''
                  label:
                    type: string
                    description: Optional file label, commonly used for 3D outputs
                  format:
                    type: string
                    description: Optional file format, such as glb, fbx, obj, png, or mp4
                  content_type:
                    type: string
                    description: Optional MIME type of the generated file
                  file_name:
                    type: string
                    description: Optional file name
                  file_size:
                    type: integer
                    description: Optional file size in bytes
              example:
                - file_url: https://storage.poyo.ai/generated/image-abc123.jpg
                  file_type: image
            created_time:
              type: string
              format: date-time
              example: '2025-11-12T10:30:00'
              description: ISO 8601 timestamp of task creation
            progress:
              type: integer
              minimum: 0
              maximum: 100
              example: 100
              description: Completion percentage
            error_message:
              type: string
              nullable: true
              example: null
              description: Error description (when status is failed)
      example:
        code: 200
        data:
          task_id: task-unified-1757165031-uyujaw3d
          status: finished
          credits_amount: 2
          files:
            - file_url: https://storage.poyo.ai/generated/image-abc123.jpg
              file_type: image
          created_time: '2025-11-12T10:30:00'
          progress: 100
          error_message: null
    ErrorResponse:
      type: object
      properties:
        code:
          type: integer
        error:
          type: object
          properties:
            message:
              type: string
            type:
              type: string
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: API Key

````

This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.