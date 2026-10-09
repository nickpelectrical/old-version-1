> This is a page from the ElevenLabs documentation. For a complete page index, fetch https://elevenlabs.io/docs/llms.txt. For the full documentation in a single file, fetch https://elevenlabs.io/docs/llms-full.txt.

# Tools

## Overview

Tools allow ElevenLabs agents to perform actions beyond generating text responses.
They enable agents to interact with external systems, execute custom logic, or access specific functionalities during a conversation.
This allows for richer, more capable interactions tailored to specific use cases.

ElevenLabs Agents supports the following kinds of tools:

#### [Client Tools](/docs/eleven-agents/customization/tools/client-tools)

Tools executed directly on the client-side application (e.g., web browser, mobile app).

#### [Webhook tools](/docs/eleven-agents/customization/tools/webhook-tools)

Custom tools that call external APIs through webhooks.

#### [Code Tools](/docs/eleven-agents/customization/tools/code-tools)

Custom JavaScript executed in a sandboxed environment on ElevenLabs' infrastructure.

#### [MCP Tools](/docs/eleven-agents/customization/tools/mcp)

Model Context Protocol servers that provide tools and resources to agents.

#### [System Tools](/docs/eleven-agents/customization/tools/system-tools)

Built-in tools provided by the platform for common actions.

## Tool Features

#### [Tool Call Sounds](/docs/eleven-agents/customization/tools/tool-configuration/tool-call-sounds)

Add ambient audio during tool execution to enhance user experience.

#### [Tool Interruptions](/docs/eleven-agents/customization/tools/tool-configuration/tool-interruptions)

Control whether users can interrupt the agent while a tool runs.