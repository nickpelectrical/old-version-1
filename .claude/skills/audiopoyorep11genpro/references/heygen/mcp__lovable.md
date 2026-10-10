> ## Documentation Index
> Fetch the complete documentation index at: https://heygen-1fa696a7.mintlify.site/llms.txt
> Use this file to discover all available pages before exploring further.

# Lovable

> Connect HeyGen to Lovable and make AI avatar videos while you build.

Make HeyGen videos from Lovable's chat while you build.

<Steps>
  <Step title="Add the connector">
    Go to **Connectors** → **Chat connectors** → **Add custom MCP server**. Name it `HeyGen` and paste this URL:

    ```text theme={null}
    https://mcp.heygen.com/mcp/v1/
    ```
  </Step>

  <Step title="Connect your HeyGen account">
    Save, connect, and approve access on HeyGen.
  </Step>

  <Step title="Ask for a video">
    ```text theme={null}
    Make a short HeyGen walkthrough video for this app.
    ```

    Lovable writes the script, picks the avatar, and renders the video. Finished videos also appear in **Projects** in HeyGen.
  </Step>
</Steps>

<Note>
  The connector is personal to you and stays in Lovable's chat; your deployed app ships without it.
</Note>


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.