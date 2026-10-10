> ## Documentation Index
> Fetch the complete documentation index at: https://heygen-1fa696a7.mintlify.site/llms.txt
> Use this file to discover all available pages before exploring further.

# Text to Speech

> Generate completed or streaming speech from an instant or professional HeyGen Voice clone with POST /v3/models/audio/tts and POST /v3/models/audio/tts/stream.

<img className="w-full h-44 object-cover rounded-xl" src="https://mintcdn.com/heygen-1fa696a7/hfMXXwJzjE7vBSYZ/images/theme/research-2.webp?fit=max&auto=format&n=hfMXXwJzjE7vBSYZ&q=85&s=d6ee10585b27ddaf8137d6ed67791708" alt="" noZoom width="1400" height="788" data-path="images/theme/research-2.webp" />

<Note>
  **New in October 2026.** HeyGen Voice speech now takes [instant voices](/docs/voices/heygen-voice-instant-clone) as well as professional clones, bills instant speech per character, and takes an explicit `model`. Stock and designed catalog voices speak through [Third Party Speech](/docs/voices/speech), which also runs on the HeyGen Voice engine.
</Note>

The [HeyGen Voice](/docs/models/heygen-voice) model speaks two ways from the same request body:

* [`POST /v3/models/audio/tts`](/reference/generate-model-speech) waits for synthesis and returns one 44.1 kHz WAV URL.
* [`POST /v3/models/audio/tts/stream`](/reference/stream-speech) returns ordered audio parts as Server-Sent Events (SSE).

`voice_id` must be an `ACTIVE` HeyGen Voice clone in your workspace: an [instant voice](/docs/voices/heygen-voice-instant-clone) or a [professional clone](/docs/voices/professional-voice-clone). Each endpoint allows 30 requests per minute per workspace member.

## Generate speech with an agent

Not technical? Paste this into [Claude Code](https://claude.com/claude-code), [Codex](https://openai.com/codex/), or Cursor and it generates speech from your voice with you, in your own terminal. To make the voice first, start from the [Instant Clone](/docs/voices/heygen-voice-instant-clone#set-up-with-an-agent) or [Professional Clone](/docs/voices/professional-voice-clone#set-up-with-an-agent) prompt.

```text Prompt for your agent wrap theme={null}
I have a HeyGen Voice clone (instant or professional) and want to generate speech with it. I am not a developer, so run the commands for me where you can, explain each step in one plain sentence, and when I have to do something myself tell me exactly what and wait for me.

Read these first and follow them exactly:
- https://developers.heygen.com/docs/voices/heygen-voice-speech.md
- https://developers.heygen.com/docs/for-ai-agents.md (rules for agents)

Then take me through this, checking each step before the next:
1. API key. Look for HEYGEN_API_KEY in my environment. If it is missing, send me to https://app.heygen.com/developers/api to create one and have me export it in my terminal myself. Never ask me to paste the key into this chat. Confirm it works with GET /v3/users/me.
2. Voice. List my voices with GET /v3/models/audio/voices and show me each name, mode and status. Use the one I pick; it must be ACTIVE.
3. Text. Ask me what I want the voice to say and in which language, up to 5,000 characters of plain prose.
4. Speak. Call POST /v3/models/audio/tts with model heygen-voice-1, the voice_id, text and language. Download the WAV and open it so I can listen. Show me how to change the text and run it again. If the voice's mode is professional, also show me how to keep the delivery the same across runs with a seed. Never send seed, speed or pitch for an instant voice.

If a request fails, look the error code up in the Errors table on that page and tell me the fix. Never invent keys, IDs, or URLs; if something is missing, ask me for that one thing.
```

## Request fields

| Field | Type | Required | Description |
| - | - | - | - |
| `model` | string | No | `heygen-voice-1`, the only supported value and the default. `null` and other names return `400`. |
| `voice_id` | string | Yes | An `ACTIVE` instant or professional voice owned by the API key's workspace. |
| `text` | string | Yes | Plain prose to synthesize, 1–5,000 characters. |
| `language` | string | Yes | Language code for synthesis, such as `en`. See the [supported languages](/docs/voices/heygen-voice-instant-clone#languages). |
| `expressiveness_boost` | number | No | Instant voices only. `0.0`–`1.0`, default `1.0`. |
| `seed` | integer | No | Professional voices only. Best-effort deterministic seed, `0`–`4294967295`. |
| `speed` | number | No | Professional voices only. Speech speed multiplier from `0.75` to `1.25`. |
| `pitch_shift` | number | No | Professional voices only. Shifts pitch from `-4` to `+4` semitones. |
| `pitch_variance` | number | No | Professional voices only. Pitch variation from `0.5` to `2.0`; `1.0` keeps the default. |
| `with_timestamps` | boolean | No | Streaming only. Adds character-alignment events to the stream. Default `false`. |

Unknown fields return `400 invalid_parameter`, and so does a control sent for the wrong kind of voice, with `param` set to that field. Professional voices take `<break time="0.5s"/>` pauses of up to 5 seconds each; instant voices do not. Other SSML is not supported. Instant voices made before HeyGen Voice 1 must be cloned again before they can speak here.

## Generate completed speech

```bash theme={null}
curl -X POST "https://api.heygen.com/v3/models/audio/tts" \
  -H "X-Api-Key: $HEYGEN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "heygen-voice-1",
    "voice_id": "7c2a9e4f1b3d4e6a8f0c2d4e6a8b1234",
    "text": "Hello from my instant voice.",
    "language": "en",
    "expressiveness_boost": 0.8
  }'
```

```json Response theme={null}
{
  "data": {
    "audio_url": "https://files.heygen.ai/generated/model-speech.wav",
    "duration": 3.42
  }
}
```

The request stays open until the file is assembled, so no polling is needed. `audio_url` is one mono PCM16 WAV at 44.1 kHz; `duration` is in seconds.

For a professional voice, swap the instant-only control for the prosody controls:

```json theme={null}
{
  "model": "heygen-voice-1",
  "voice_id": "0f4e5d8c9a1b4d62a914938d06c31234",
  "text": "Hello from my professional voice. <break time=\"0.5s\"/> Let us begin.",
  "language": "en",
  "seed": 7,
  "speed": 1.1,
  "pitch_shift": -1.0,
  "pitch_variance": 1.2
}
```

## Stream speech

The stream is `text/event-stream`. Disable response buffering and handle each event as it arrives.

```bash theme={null}
curl -N --no-buffer -X POST "https://api.heygen.com/v3/models/audio/tts/stream" \
  -H "X-Api-Key: $HEYGEN_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Accept: text/event-stream" \
  -d '{
    "model": "heygen-voice-1",
    "voice_id": "7c2a9e4f1b3d4e6a8f0c2d4e6a8b1234",
    "text": "Hello from my instant voice.",
    "language": "en",
    "with_timestamps": true
  }'
```

**Audio events** carry base64-encoded standalone WAV parts. Play them in ascending `part_index` order; each part is a complete WAV container, so decode them individually rather than concatenating the bytes.

```text theme={null}
data: {"type":"audio","part_index":0,"audio":"UklGR..."}

data: {"type":"audio","part_index":1,"audio":"UklGR..."}
```

**Character-alignment events** appear when `with_timestamps` is `true`. `original_characters` follows the submitted text, while `normalized_characters` follows the text spoken after normalization. Each character carries `text`, `start_time`, and `end_time` in seconds.

```text theme={null}
data: {"type":"character_alignment","original_characters":[{"text":"H","start_time":0.0,"end_time":0.08}],"normalized_characters":[{"text":"H","start_time":0.0,"end_time":0.08}]}
```

A clean stream ends with `data: [DONE]`. If synthesis fails mid-stream, the stream ends with an error event instead and no `[DONE]`:

```text theme={null}
data: {"type":"error","detail":"Voice inference failed mid-stream"}
```

Errors before the first event use the standard JSON [error envelope](/docs/error-codes).

## Pricing

| Voice | Speech price |
| - | - |
| Instant | \$15 per million characters of submitted text, spaces and punctuation included. Each request is rounded up to whole billing units of 1/60 API credit (about \$0.0167), which covers up to 1,111 characters; 1,112 characters cost about \$0.0333. Only successful requests are charged; a failed or disconnected stream is free. |
| Professional | 0.6 API credits per generated minute. |

## Errors

| HTTP status | Error code | Meaning |
| - | - | - |
| `400` | `invalid_parameter` | Missing or unknown field, an invalid value, an unsupported `language` or `model`, or a professional-only control sent for an instant voice. |
| `400` | `voice_expired` | The workspace is over its professional voice clone slot limit. [Add a slot](https://app.heygen.com/developers/usage) or delete another professional voice. |
| `402` | `insufficient_credit` | The API credit balance is empty. |
| `403` | `forbidden` | The voice is a professional clone and the account is not enabled for professional voice cloning. Check the plan on the [API usage page](https://app.heygen.com/developers/usage). |
| `404` | `voice_not_found` | The voice is not in the caller's workspace. |
| `409` | `voice_not_ready` | The voice is still `PENDING`. Retry after the seconds in `Retry-After`. |
| `409` | `voice_training_failed` | The voice is `FAILED`. Read `failure_reason` on the voice. |
| `429` | `rate_limit_exceeded` | Retry after the seconds in `Retry-After`. |
| `503` | `service_unavailable` | Inference is busy; the request is safe to retry. |


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.