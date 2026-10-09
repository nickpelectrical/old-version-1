> ## Documentation Index
> Fetch the complete documentation index at: https://heygen-1fa696a7.mintlify.site/llms.txt
> Use this file to discover all available pages before exploring further.

# HeyGen Voice

> HeyGen Voice is HeyGen's in-house voice model: instant voices from one recording, professional clones trained per speaker, and completed or streaming speech from either.

<img className="w-full h-44 object-cover rounded-xl" src="https://mintcdn.com/heygen-1fa696a7/hfMXXwJzjE7vBSYZ/images/theme/research-3.webp?fit=max&auto=format&n=hfMXXwJzjE7vBSYZ&q=85&s=c8191ba4743fd85050f1af1a93ed4969" alt="" noZoom width="1400" height="788" data-path="images/theme/research-3.webp" />

HeyGen Voice is HeyGen's in-house voice model. It learns one speaker's voice, then speaks your text in that voice. Make a voice in one of two modes; both speak through the same endpoints.

## Choose a mode

| | Instant <sup>New</sup> | Professional |
| - | - | - |
| `mode` | `instant` | `professional` |
| You give it | One recording. The first 3 minutes are used. | 1–10 recordings of the same speaker, 20+ minutes in total |
| Ready | Usually within seconds | After training. Poll until `ACTIVE`. |
| Retrain | No. Create a new voice. | Yes, with new recordings |
| Speech controls | `expressiveness_boost` | `seed`, `speed`, `pitch_shift`, `pitch_variance`, `<break>` pauses |
| Speech price | \$15 per million characters | 0.6 API credits per generated minute |
| Cost to create | Free during the preview | One purchased voice clone slot per voice |
| Guide | [Instant Voice Clone](/docs/voices/heygen-voice-instant-clone) | [Professional Voice Clone](/docs/voices/professional-voice-clone) |

## Endpoints

| Endpoint | Purpose |
| - | - |
| [`POST /v3/models/audio/voices`](/reference/create-or-retrain-an-audio-voice) | Create an instant or professional voice, or retrain a professional voice. |
| [`GET /v3/models/audio/voices/{voice_id}`](/reference/get-an-audio-voice) | Read a voice: `mode`, `status`, and `failure_reason`. |
| [`GET /v3/models/audio/voices`](/reference/list-audio-voices) | List your instant and professional voices, newest first. |
| [`DELETE /v3/models/audio/voices/{voice_id}`](/reference/delete-an-audio-voice) | Delete a voice. |
| [`POST /v3/models/audio/tts`](/reference/generate-model-speech) | Generate one completed WAV. |
| [`POST /v3/models/audio/tts/stream`](/reference/stream-speech) | Stream audio parts as they are generated. |

Send your API key in the `X-Api-Key` header; create one in the [API dashboard](https://app.heygen.com/developers/api). Voices belong to the workspace that created them.

## Pricing

| | |
| - | - |
| Instant voice | Free to create during the preview. Counts toward the workspace's voice clone allowance. |
| Instant speech | \$15 per million characters of submitted text, rounded up per request to whole units of 1/60 API credit (about \$0.0167, up to 1,111 characters). Only successful requests are charged. |
| Professional voice | One purchased voice clone slot per voice, bought on the [API usage page](https://app.heygen.com/developers/usage). Five pooled trainings per slot per monthly billing period, initial training included. Failed trainings are free. |
| Professional speech | 0.6 API credits per generated minute. |

A professional voice beyond the workspace's slot limit, for example after a slot add-on lapses, returns `voice_expired` on speech. Add a slot or delete another professional voice and it works again immediately.

## The voice catalog

The [voice catalog](/docs/voices/overview) (`/v3/voices`) is a separate surface: 300+ stock voices and [designed voices](/docs/voices/design-voices). Catalog voices speak through [Third Party Speech](/docs/voices/speech), which also runs on the HeyGen Voice engine, and in [`POST /v3/videos`](/reference/create-video). HeyGen Voice `voice_id`s speak through [Text to Speech](/docs/voices/heygen-voice-speech).

<CardGroup cols={3}>
  <Card title="Instant Voice Clone" icon="bolt" href="/docs/voices/heygen-voice-instant-clone">
    One recording, ready in seconds.
  </Card>

  <Card title="Professional Voice Clone" icon="microphone" href="/docs/voices/professional-voice-clone">
    Train from 20+ minutes of recordings.
  </Card>

  <Card title="Text to Speech" icon="waveform-lines" href="/docs/voices/heygen-voice-speech">
    Completed or streaming speech from any `ACTIVE` voice.
  </Card>
</CardGroup>


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.