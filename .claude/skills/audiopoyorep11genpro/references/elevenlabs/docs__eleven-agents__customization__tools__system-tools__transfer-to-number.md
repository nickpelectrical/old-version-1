> This is a page from the ElevenLabs documentation. For a complete page index, fetch https://elevenlabs.io/docs/llms.txt. For the full documentation in a single file, fetch https://elevenlabs.io/docs/llms-full.txt.

# Transfer to number

## Overview

The `transfer_to_number` system tool allows an ElevenLabs agent to transfer the ongoing call to a specified phone number or SIP URI when certain conditions are met. This enables agents to hand off complex issues, specific requests, or situations requiring human intervention to a live operator.

This feature supports transfers via Twilio and SIP trunk numbers. When triggered, the agent can provide a message to the user while they wait and a separate message summarizing the situation for the human operator receiving the call.

> **Note**
>
> The `transfer_to_number` system tool is only available for phone calls and is not available in the
> chat widget.

## Transfer Types

The system supports three types of transfers:

* **Conference Transfer**: Default behavior that calls the destination and adds the participant to a conference room, then removes the AI agent so only the caller and transferred participant remain. When using the [native Twilio integration](/docs/eleven-agents/phone-numbers/twilio-integration/native-integration), supports a warm transfer message (`agent_message`) read to the human operator.
* **Blind Transfer**: Transfers the call directly to the destination without a warm transfer message to the human operator. Preserves the original caller ID. Only available when the agent's phone number is imported via the [native Twilio integration](/docs/eleven-agents/phone-numbers/twilio-integration/native-integration).
* **SIP REFER Transfer**: Uses the SIP REFER protocol to transfer calls directly to the destination. Works with both phone numbers and SIP URIs, but only available when using SIP protocol during the conversation and requires your SIP Trunk to allow transfer via SIP REFER. Does not support warm transfer messages.

> **Note**
>
> Warm transfer messages (`agent_message`) are only available when the agent's phone number is
> imported via the [native Twilio integration](/docs/eleven-agents/phone-numbers/twilio-integration/native-integration). SIP-based
> transfers do not support warm transfer messages.

> **Note**
>
> **Blind transfers** are only available when the agent's phone number is imported via the [native Twilio integration](/docs/eleven-agents/phone-numbers/twilio-integration/native-integration) and
> must currently be configured via the JSON editor in the UI. Select "Edit as JSON" on the transfer
> tool configuration and set `"transfer_type": "blind"` for the desired transfer rule.

**Purpose**: Seamlessly hand off conversations to human operators when AI assistance is insufficient.

**Trigger conditions**: The LLM should call this tool when:

* Complex issues requiring human judgment
* User explicitly requests human assistance
* AI reaches limits of capability for the specific request
* Escalation protocols are triggered

**Parameters**:

* `reason` (string, optional): The reason for the transfer
* `transfer_number` (string, required): The phone number to transfer to (must match configured numbers)
* `client_message` (string, required): Message read to the client while waiting for transfer
* `agent_message` (string, required): Message for the human operator receiving the call

**Function call format**:

```json
{
  "type": "function",
  "function": {
    "name": "transfer_to_number",
    "arguments": "{\"reason\": \"Complex billing issue\", \"transfer_number\": \"+15551234567\", \"client_message\": \"I'm transferring you to a billing specialist who can help with your account.\", \"agent_message\": \"Customer has a complex billing dispute about order #12345 from last month.\"}"
  }
}
```

**Implementation**: Configure transfer phone numbers and conditions. Define messages for both customer and receiving human operator. Works with both Twilio and SIP trunking.

## Numbers that can be transferred to

Human transfer supports transferring to external phone numbers using both [SIP trunking](/docs/eleven-agents/phone-numbers/sip-trunking) and [Twilio phone numbers](/docs/eleven-agents/phone-numbers/twilio-integration/native-integration).

## Enabling human transfer

Human transfer is configured using the `transfer_to_number` system tool.

#### Add the transfer tool

Enable human transfer by selecting the `transfer_to_number` system tool in your agent's configuration within the `Agent` tab. Choose "Transfer to Human" when adding a tool.

![Add Human Transfer Tool](/docs/_fern-img/1b0a0985dd32cab9532b38b80aaa90873b4076bb26e7a47ce2e12832dd78ea45.webp)

#### Configure tool description (optional)

You can provide a custom description to guide the LLM on when to trigger a transfer. If left blank, a default description encompassing the defined transfer rules will be used.

![Human Transfer Tool Description](/docs/_fern-img/23b446030f915db9a10693153e44f95ab59c313e01df2b95291e40e12f2f4bde.webp)

#### Define transfer rules

Configure the specific rules for transferring to phone numbers or SIP URIs. For each rule, specify:

* **Transfer Type**: Choose between Conference (default), Blind, or SIP REFER transfer methods
* **Number Type**: Select Phone for regular phone numbers or SIP URI for SIP addresses
* **Phone Number/SIP URI**: The target destination in the appropriate format:
  * Phone numbers: E.164 format (e.g., +12125551234)
  * SIP URIs: SIP format (e.g., sip:[1234567890@example.com](mailto:1234567890@example.com))
* **Condition**: A natural language description of the circumstances under which the transfer should occur (e.g., "User explicitly requests to speak to a human", "User needs to update sensitive account information").

The LLM will use these conditions, along with the tool description, to decide when and to which destination to transfer.

> **Note**
>
> **SIP REFER transfers** require SIP protocol during the conversation and your SIP Trunk must allow transfer via SIP REFER. Only SIP REFER supports transferring to a SIP URI.

> **Note**
>
> **Blind transfers** are only available when the agent's phone number is imported via the [native Twilio integration](/docs/eleven-agents/phone-numbers/twilio-integration/native-integration) and must be configured via the JSON editor. The original caller ID is preserved, but no warm transfer message is sent to the human operator.

![Human Transfer Rules Configuration](/docs/_fern-img/86e46148dc133fe68e6b517752d38bf493bef8347fee91a577e9f27600bafa5d.webp)

> **Note**
>
> Ensure destinations are correctly formatted:
>
> * Phone numbers: E.164 format and associated with a properly configured account
> * SIP URIs: Valid SIP format (sip:user\@domain or sips:user\@domain)

#### Configure custom SIP REFER headers (optional)

When using SIP REFER transfers, you can include custom SIP headers to pass additional information to the receiving system.

For each custom header, specify:

* **Header Name**: The SIP header name (e.g., `X-Customer-ID`, `X-Priority`)
* **Header Value**: The header value, which can be static text or include [dynamic variables](/docs/eleven-agents/customization/personalization/dynamic-variables)

> **Note**
>
> Custom SIP REFER headers are only included with **SIP REFER transfers**. Conference transfers do not support custom headers.

> **Warning**
>
> System headers `X-Conversation-ID` and `X-Caller-ID` are automatically included by ElevenLabs and will override any custom headers with the same names (case-insensitive).

#### Configure User-to-User Information (UUI) (optional)

SIP REFER transfers can carry [User-to-User Information (UUI)](https://www.rfc-editor.org/rfc/rfc7433), a small payload delivered to the receiving platform (for example Talkdesk or Genesys Cloud) in the `User-to-User` parameter of the `Refer-To` header. UUI is only sent on **SIP REFER transfers to a SIP URI** destination; phone-number (`tel:`) destinations do not carry it.

Configure UUI per transfer rule with the `uui` object:

* **`data`**: The payload to send, as plaintext. ElevenLabs hex-encodes it and appends `;encoding=hex`. Can be static text or include [dynamic variables](/docs/eleven-agents/customization/personalization/dynamic-variables). Maximum 256 bytes (UTF-8), enforced after dynamic variables are substituted — for plain ASCII that is 256 characters, fewer for multi-byte characters.
* **`protocol_discriminator`**: A single hex octet, for example `04`. Include it for platforms that strip the first octet of the payload; omit it for platforms that pass the payload through.
* **`protocol_discriminator_mode`**: `prefix` (default) prepends the octet, producing `04<hex>;encoding=hex`. `pd_parameter` adds it as a separate parameter, producing `<hex>;pd=04;encoding=hex`.

> **Note**
>
> Talkdesk passes the value through unchanged, so omit the protocol discriminator. Genesys Cloud strips the first octet of the payload unless a discriminator is present, so include a `protocol_discriminator`. See [Genesys UUI data formats](https://help.genesys.cloud/articles/uui-data-formats/).

> **Warning**
>
> The 256-byte limit applies after dynamic variables are substituted. Pass identifiers or short codes such as an account ID, not free-form text like a full call summary, which exceeds the limit and is dropped from the transfer.

To receive UUI on inbound SIP calls, no configuration is required. When an incoming INVITE contains a `User-to-User` header, its value is exposed to the agent as the `{{sip_uui_raw}}` and `{{sip_uui_data}}` dynamic variables. See the [SIP reference](/docs/eleven-agents/phone-numbers/sip-reference).

#### Configure post-dial digits (optional)

Post-dial digits are DTMF tones that are relayed after the phone connects to the transfer destination. This is useful for entering extensions or navigating IVR (Interactive Voice Response) menus automatically.

For each transfer rule, you can specify a `post_dial_digits` string containing:

* **Digits** (`0-9`): Standard DTMF tones
* **`w`**: 0.5 second delay
* **`W`**: 1 second delay
* **`*` and `#`**: Special DTMF tones

For example, `ww1234` waits 1 second after the call connects, then dials extension 1234.

> **Note**
>
> **Post-dial digits** are only available when the agent's phone number (the number initiating the transfer) is imported via the [native Twilio integration](/docs/eleven-agents/phone-numbers/twilio-integration/native-integration). The destination number can be any phone number.

> **Note**
>
> Post-dial digits are supported for **conference** and **blind** transfer types only. SIP REFER transfers do not support post-dial digits.

## API Implementation

You can configure the `transfer_to_number` system tool when creating or updating an agent via the API ([Create agent](/docs/api-reference/agents/create), [Update agent](/docs/api-reference/agents/update)). The tool allows specifying messages for both the client (user being transferred) and the agent (human operator receiving the call).

```python
from elevenlabs import AgentConfig, ConversationalConfig, ElevenLabs

elevenlabs = ElevenLabs(api_key="YOUR_API_KEY")

# Define transfer rules
transfer_rules = [
    {
        "transfer_destination": {"type": "phone", "phone_number": "+15551234567"},
        "condition": "When the user asks for billing support.",
        "transfer_type": "conference",
        # Wait 1s, then dial extension 1234 (native Twilio only)
        "post_dial_digits": {"type": "static", "value": "ww1234"},
    },
    {
        "transfer_destination": {"type": "phone", "phone_number": "+15559876543"},
        "condition": "When the user asks to speak to a human.",
        # Native Twilio integration only, preserves caller ID, no warm transfer message
        "transfer_type": "blind",
    },
    {
        "transfer_destination": {"type": "sip_uri", "sip_uri": "sip:support@example.com"},
        "condition": "When the user requests to file a formal complaint.",
        "transfer_type": "sip_refer",
        "custom_sip_headers": [
            {"type": "static", "key": "X-Department", "value": "complaints"},
            {"type": "static", "key": "X-Priority", "value": "high"},
            # Use "dynamic" to read the value from a dynamic variable
            {"type": "dynamic", "key": "X-Customer-ID", "value": "{{customer_id}}"},
        ],
        "uui": {
            "data": "account_id={{customer_id}}",
            "protocol_discriminator": "04",           # Genesys Cloud; omit for Talkdesk
            "protocol_discriminator_mode": "prefix",  # or "pd_parameter"
        },
    },
]

response = elevenlabs.conversational_ai.agents.create(
    conversation_config=ConversationalConfig(
        agent=AgentConfig(
            first_message="Hi, how can I help you today?",
            prompt={
                "prompt": "You are a helpful assistant.",
                "built_in_tools": {
                    "transfer_to_number": {
                        "type": "system",
                        "name": "transfer_to_number",
                        # Optional custom description
                        "description": "Transfer the user to a human operator based on their request.",
                        "params": {
                            "system_tool_type": "transfer_to_number",
                            "transfers": transfer_rules,
                        },
                    }
                },
            },
        ),
    ),
)

# Note: When the LLM decides to call this tool, it needs to provide:
# - transfer_number: The phone number to transfer to (must match one defined in rules).
# - client_message: Message read to the user during transfer.
# - agent_message: Message read to the human operator receiving the call (native Twilio integration only, not used for blind transfers or SIP).
```

```javascript
import { ElevenLabsClient } from "@elevenlabs/elevenlabs-js";

const elevenlabs = new ElevenLabsClient({
  apiKey: "YOUR_API_KEY",
});

await elevenlabs.conversationalAi.agents.create({
  conversationConfig: {
    agent: {
      firstMessage: "Hi, how can I help you today?",
      prompt: {
        prompt: "You are a helpful assistant.",
        builtInTools: {
          transferToNumber: {
            type: "system",
            name: "transfer_to_number",
            description: "Transfer the user to a human operator based on their request.", // Optional custom description
            params: {
              systemToolType: "transfer_to_number",
              transfers: [
                {
                  transferDestination: { type: "phone", phoneNumber: "+15551234567" },
                  condition: "When the user asks for billing support.",
                  transferType: "conference",
                  // Wait 1s, then dial extension 1234 (native Twilio only)
                  postDialDigits: { type: "static", value: "ww1234" },
                },
                {
                  transferDestination: { type: "phone", phoneNumber: "+15559876543" },
                  condition: "When the user asks to speak to a human.",
                  // Native Twilio only, preserves caller ID, no warm transfer message
                  transferType: "blind",
                },
                {
                  transferDestination: { type: "sip_uri", sipUri: "sip:support@example.com" },
                  condition: "When the user requests to file a formal complaint.",
                  transferType: "sip_refer",
                  customSipHeaders: [
                    { type: "static", key: "X-Department", value: "complaints" },
                    { type: "static", key: "X-Priority", value: "high" },
                    // Use "dynamic" to read the value from a dynamic variable
                    { type: "dynamic", key: "X-Customer-ID", value: "{{customer_id}}" },
                  ],
                  uui: {
                    data: "account_id={{customer_id}}",
                    protocolDiscriminator: "04", // Genesys Cloud; omit for Talkdesk
                    protocolDiscriminatorMode: "prefix", // or "pd_parameter"
                  },
                },
              ],
            },
          },
        },
      },
    },
  },
});

// Note: When the LLM decides to call this tool, it needs to provide:
// - transfer_number: The phone number to transfer to (must match one defined in rules).
// - client_message: Message read to the user during transfer.
// - agent_message: Message read to the human operator receiving the call (native Twilio integration only, not used for blind transfers or SIP).
```