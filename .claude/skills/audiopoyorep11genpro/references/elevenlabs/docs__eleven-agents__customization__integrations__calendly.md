> This is a page from the ElevenLabs documentation. For a complete page index, fetch https://elevenlabs.io/docs/llms.txt. For the full documentation in a single file, fetch https://elevenlabs.io/docs/llms-full.txt.

# Calendly

## Overview

Connect your ElevenLabs AI agents with Calendly to manage scheduling and calendar automation. This integration enables your agents to check availability, book meetings, list scheduled events, and cancel appointments through natural conversation.

## Capabilities

| Capability                | Support                                    |
| ------------------------- | ------------------------------------------ |
| Zero retention mode (ZRM) | Not supported                              |
| Attachments in tools      | Not supported — tools operate on text only |

## Setup

This integration uses a **Calendly Personal Access Token** for authentication.

#### Navigate to API settings

In your [Calendly](https://calendly.com) dashboard, go to **Integrations & Apps > API and Webhooks**. You can also navigate directly to [calendly.com/integrations/api\_webhooks](https://calendly.com/integrations/api_webhooks).

#### Generate a token

Under **Personal Access Tokens**, click **Get a token now** (or **Create a token** if you already have one). Give it a descriptive name and click **Create Token**.

#### Copy the token

Copy the token immediately — Calendly only displays it once. If you lose it, you will need to revoke and regenerate.

#### Connect in ElevenLabs

In the ElevenLabs integration setup, paste your personal access token in the **Access Token** field.

## Useful links

* [Calendly Developer documentation](https://developer.calendly.com/getting-started)
* [Personal Access Tokens guide](https://developer.calendly.com/how-to-authenticate-with-personal-access-tokens)