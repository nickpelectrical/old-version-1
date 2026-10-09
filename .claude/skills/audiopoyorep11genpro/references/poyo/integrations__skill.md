> ## Documentation Index
> Fetch the complete documentation index at: https://docs.poyo.ai/llms.txt
> Use this file to discover all available pages before exploring further.

# PoYo Agent Skill

> Install and use the poyo-ai-models workflow with coding agents

# PoYo Agent Skill

The `poyo-ai-models` Skill teaches compatible coding agents to discover models, validate schemas, check pricing, execute safely, and resume asynchronous tasks.

The Skill is distributed from the `poyo-devtools` repository under:

```text theme={null}
skills/poyo-ai-models
```

## Workflow

The Skill instructs an agent to:

1. Restate modality, inputs, constraints, output requirements, and budget.
2. Search the production Capability Catalog.
3. Inspect the selected model's schema and pricing.
4. Choose non-streaming MCP chat, CLI streaming chat, short generation, or asynchronous submission.
5. Poll queued/running tasks until they succeed or fail.
6. Report model ID, credits, status, outputs, and partial failures.

## Guardrails

* Never invent a model ID or parameter.
* Never put an API key in a prompt or committed file.
* Check credits before expensive or repeated work.
* Do not automatically resubmit a paid request after a timeout or transport failure; first determine whether a task was created.
* Do not claim completion while a task is queued or running.
* Preserve task IDs so an interrupted workflow can resume without resubmission.


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.