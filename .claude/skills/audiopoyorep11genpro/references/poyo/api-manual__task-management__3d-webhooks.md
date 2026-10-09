> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# Webhook Callbacks

> Receive automatic notifications when 3D tasks complete

# Webhook Callbacks

Instead of polling the status endpoint, you can provide a callback URL when submitting 3D tasks to receive automatic notifications when generation completes.

## How It Works

1. **Submit with callback URL**: Include a `callback_url` in your 3D task submission
2. **Receive notification**: When the task completes (success or failure), PoYo AI sends a POST request to your URL
3. **Process result**: Your server receives the complete task data including generated model files

## Callback Request

When a task completes, PoYo AI sends a POST request to your callback URL. The callback body uses the same task data shape as the [3D status endpoint](/api-manual/task-management/3d-status), without the outer `code` and `data` wrapper.

### Request Headers

```http theme={null}
Content-Type: application/json
X-Webhook-Timestamp: 1783680000
X-Webhook-Signature: base64_hmac_sha256_signature
```

### Request Body

```json theme={null}
{
  "task_id": "9OTM0HH9LBS63LF0",
  "status": "finished",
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
  "error_message": null
}
```

### Failed Task Callback

```json theme={null}
{
  "task_id": "task-unified-1757165031-uyujaw3d",
  "status": "failed",
  "files": [],
  "created_time": "2025-11-12T10:30:00",
  "error_message": "The prompt violates our content policy"
}
```

## Signature Verification

PoYo signs every 3D webhook request with HMAC-SHA256. Existing receivers can ignore these headers, but production systems should verify them.

Get your webhook HMAC key:

```bash theme={null}
GET /api/api-keys/webhook-secret
```

Rotate your webhook HMAC key:

```bash theme={null}
POST /api/api-keys/webhook-secret/rotate
```

Signature rule:

```text theme={null}
base64(HMAC-SHA256(task_id + "." + timestamp, webhook_hmac_key))
```

Where:

* `task_id` is the top-level `task_id` in the callback body
* `timestamp` is the value of `X-Webhook-Timestamp`
* `webhook_hmac_key` is returned by `GET /api/api-keys/webhook-secret`

## Requirements

Your callback endpoint must meet the following requirements:

* **HTTPS only**: Must use HTTPS protocol (HTTP not supported)
* **Maximum URL length**: 2048 characters
* **Response timeout**: Must respond within 30 seconds
* **Success response**: Should return HTTP 200-299 status code
* **No internal IPs**: Cannot use private/internal IP addresses (e.g., 192.168.x.x, 10.x.x.x)
* **Public accessibility**: Must be publicly accessible from the internet

## Retry Policy

If your callback endpoint fails to respond or returns an error:

* **Retry attempts**: Up to 5 automatic retries
* **Retry delays**: Exponential backoff, starting at about 60 seconds and capped at 10 minutes
* **Final failure**: After all retry attempts fail, no further retries are made

<Warning>
  If all retry attempts fail, you can still retrieve the results by polling the [3D status endpoint](/api-manual/task-management/3d-status).
</Warning>

## Important Notes

<Tip>
  **Verify requests**: Validate `X-Webhook-Timestamp` and `X-Webhook-Signature` before processing callbacks.
</Tip>

<Tip>
  **Idempotency**: Design your webhook handler to be idempotent in case of duplicate deliveries.
</Tip>

<Tip>
  **Async processing**: Process the callback asynchronously and return 200 quickly to avoid timeouts.
</Tip>

## Next Steps

<CardGroup cols={2}>
  <Card title="Task Status" icon="list-check" href="/api-manual/task-management/3d-status">
    Learn about polling 3D task status
  </Card>

  <Card title="Meshy 6 3D" icon="box" href="/api-manual/3d-series/meshy-6-3d">
    Generate 3D models with Meshy 6
  </Card>

  <Card title="Tripo3D H3.1" icon="box" href="/api-manual/3d-series/tripo-h31-3d">
    Generate 3D models with Tripo3D H3.1
  </Card>
</CardGroup>


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.