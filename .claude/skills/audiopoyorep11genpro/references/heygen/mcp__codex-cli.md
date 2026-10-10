> ## Documentation Index
> Fetch the complete documentation index at: https://heygen-1fa696a7.mintlify.site/llms.txt
> Use this file to discover all available pages before exploring further.

# Codex CLI

> Connect HeyGen to Codex CLI and make AI avatar videos from your terminal.

Make HeyGen videos from Codex CLI with a plain-language prompt. Using ChatGPT instead? See [OpenAI](/mcp/open-ai).

<Steps>
  <Step title="Add the server">
    Run this in your terminal:

    ```bash theme={null}
    codex mcp add heygen --url https://mcp.heygen.com/mcp/v1
    ```

    Keep `--url` and leave off the trailing slash: Codex needs both to find HeyGen's sign-in.
  </Step>

  <Step title="Connect your HeyGen account">
    Codex opens HeyGen in your browser. Approve access and you're set. To sign in again later, run `codex mcp login heygen`.
  </Step>

  <Step title="Ask for a video">
    ```text theme={null}
    Make a 60-second HeyGen explainer about our new API endpoints.
    ```

    Codex writes the script, picks the avatar, and renders the video. Finished videos also appear in **Projects** in HeyGen.
  </Step>
</Steps>

<Tip>
  For sharper scripts and scene structure, add [HeyGen Skills](/skills/install) to Codex.
</Tip>

<Accordion title="Troubleshooting">
  * **`No authorization support detected`**: the URL has a trailing slash. Run `codex mcp remove heygen`, then add it again with the command above.
  * **`OAuth login is only supported for streamable HTTP servers`**: the server was added without `--url`. Remove it and add it again with the command above.
  * **Tools missing after sign-in**: restart Codex CLI.
</Accordion>


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.