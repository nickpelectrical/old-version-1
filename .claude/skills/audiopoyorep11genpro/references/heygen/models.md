> ## Documentation Index
> Fetch the complete documentation index at: https://heygen-1fa696a7.mintlify.site/llms.txt
> Use this file to discover all available pages before exploring further.

# Models

> The models behind the HeyGen API: HeyGen Video for prompt-to-video, the Avatar V, Avatar IV, and Avatar III rendering engines, and HeyGen Voice for voice cloning and speech.

<img className="w-full h-44 object-cover rounded-xl" src="https://mintcdn.com/heygen-1fa696a7/hfMXXwJzjE7vBSYZ/images/theme/research-3.webp?fit=max&auto=format&n=hfMXXwJzjE7vBSYZ&q=85&s=c8191ba4743fd85050f1af1a93ed4969" alt="" noZoom width="1400" height="788" data-path="images/theme/research-3.webp" />

<CardGroup cols={5}>
  <Card title="HeyGen Video" icon="clapperboard" href="/docs/models/heygen-video">
    Prompt to video. Generates the whole frame.
  </Card>

  <Card title="Avatar V" icon="sparkles" href="/avatar-v">
    Highest fidelity. Opt-in per look.
  </Card>

  <Card title="Avatar IV" icon="user" href="/avatar-iv">
    Default engine. Broadest coverage.
  </Card>

  <Card title="Avatar III" icon="image" href="/avatar-iii">
    Photo-to-video pipeline. 4K.
  </Card>

  <Card title="HeyGen Voice" icon="waveform-lines" href="/docs/models/heygen-voice">
    Voice clones and speech.
  </Card>
</CardGroup>

The v3 API exposes three model families.

## HeyGen Video

**[HeyGen Video](/docs/models/heygen-video)** generates video from a prompt, inventing the subject, the setting and the sound together in one call to [`POST /v3/models/videos`](/reference/create-heygen-video).

## HeyGen Avatar

Avatar rendering engines turn a look and a script into video, selected per request through the `engine` field on [`POST /v3/videos`](/reference/create-video). New integrations should default to [Avatar IV](/avatar-iv) for broad coverage, opt into [Avatar V](/avatar-v) for the highest-fidelity motion and lip-sync, and use [Avatar III](/avatar-iii) for its dedicated photo-to-video pipeline.

```json theme={null}
{
  "type": "avatar",
  "avatar_id": "YOUR_LOOK_ID",
  "script": "Hello from HeyGen.",
  "voice_id": "YOUR_VOICE_ID",
  "engine": { "type": "avatar_iv" }
}
```

Before requesting an engine, confirm the look supports it: `supported_api_engines` on [`GET /v3/avatars/looks/{look_id}`](/reference/get-avatar-look) lists which of `avatar_iii`, `avatar_iv`, and `avatar_v` the look accepts. Requesting an engine that isn't listed returns `400`.

| | [Avatar V](/avatar-v) | [Avatar IV](/avatar-iv) | [Avatar III](/avatar-iii) |
| - | - | - | - |
| `engine.type` | `avatar_v` | `avatar_iv` | `avatar_iii` |
| API version | v3 | v3 | v3 |
| Default engine | ✗ (explicit opt-in) | ✓ | ✗ (explicit opt-in) |
| Available to new users | ✓ | ✓ | ✓ |
| Digital Twin | ✓ | ✓ | ✓ |
| Photo Avatar | ✗ | ✓ | ✓ (dedicated pipeline) |
| Studio Avatar | ✗ | ✓ | ✓ (renders as Digital Twin) |
| Arbitrary image input | ✗ | ✓ | ✗ |
| `motion_prompt` | ✓ | ✓ | ✗ |
| `expressiveness` | ✗ | ✓ | ✗ |
| Cross-reference animation | ✓ | ✗ | ✗ |
| Eligibility check required | ✓ | ✗ | ✗ |

<Note>
  A separate, older Avatar III engine remains available to existing customers through the **legacy v1/v2 endpoints**. It uses a different pipeline and is **not** the same as the Avatar III (`avatar_iii`) engine documented here. See [Avatar III](/avatar-iii#legacy-avatar-iii-v1v2) for the distinction.
</Note>

## HeyGen Voice

[HeyGen Voice](/docs/models/heygen-voice) is HeyGen's in-house voice model. Clone a speaker in one of two modes on `POST /v3/models/audio/voices`; both speak through [Text to Speech](/docs/voices/heygen-voice-speech), completed or streamed.

| | [Instant Clone](/docs/voices/heygen-voice-instant-clone) | [Professional Clone](/docs/voices/professional-voice-clone) |
| - | - | - |
| `mode` | `instant` | `professional` |
| Source audio | One recording | 1–10 recordings, 20+ minutes in total |
| Ready in | Seconds | Asynchronous training; poll until `ACTIVE` |
| Speech price | \$15 per million characters | 0.6 API credits per generated minute |
| Availability | Beta. Free to create during the preview | Beta. Paid: one purchased [voice clone slot](https://app.heygen.com/developers/usage) per voice |

Stock and [designed voices](/docs/voices/design-voices) from the [voice catalog](/docs/voices/overview) speak through [Third Party Speech](/docs/voices/speech) instead.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.