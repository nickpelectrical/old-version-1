> ## Documentation Index
> Fetch the complete documentation index at: https://heygen-1fa696a7.mintlify.site/llms.txt
> Use this file to discover all available pages before exploring further.

# Claude Web

> Connect HeyGen to Claude and make AI avatar videos from a chat.

Make HeyGen videos from a Claude chat. Requires a paid Claude plan; a HeyGen Creator plan or above is recommended.

<Steps>
  <Step title="Add the connector">
    <div className="grid gap-6 md:grid-cols-5 items-start">
      <div className="md:col-span-2">
        In Claude, go to **+** → **Connectors** → **Manage connectors** → **+ Add custom connector**. Name it `HeyGen` and paste this URL:

        ```text wrap theme={null}
        https://mcp.heygen.com/mcp/v1/
        ```
      </div>

      <div className="md:col-span-3">
        <Frame>
          <img src="https://mintcdn.com/heygen-1fa696a7/o9WvJNbxQay0GhVc/images/HCvxlzDWIAAwxO6.jpeg?fit=max&auto=format&n=o9WvJNbxQay0GhVc&q=85&s=7a5f4c806320bc9eeae52074f7f9d0ea" alt="Connectors and Manage connectors in the Claude + menu" width="1200" height="730" data-path="images/HCvxlzDWIAAwxO6.jpeg" />
        </Frame>

        <Frame>
          <img src="https://mintcdn.com/heygen-1fa696a7/o9WvJNbxQay0GhVc/images/HCvyFxbaUAA0CGl.jpeg?fit=max&auto=format&n=o9WvJNbxQay0GhVc&q=85&s=dac15548ae5d06ea7b97ca2045d1a8b6" alt="Add custom connector in the Connectors panel" width="1200" height="728" data-path="images/HCvyFxbaUAA0CGl.jpeg" />
        </Frame>

        <Frame>
          <img src="https://mintcdn.com/heygen-1fa696a7/o9WvJNbxQay0GhVc/images/HCvyUKIWoAAle2X.jpeg?fit=max&auto=format&n=o9WvJNbxQay0GhVc&q=85&s=5d70877165c6e38157e4c373cb812ab7" alt="Add custom connector dialog with Name and Remote MCP server URL fields" width="1200" height="776" data-path="images/HCvyUKIWoAAle2X.jpeg" />
        </Frame>
      </div>
    </div>
  </Step>

  <Step title="Connect your HeyGen account">
    <div className="grid gap-6 md:grid-cols-5 items-start">
      <div className="md:col-span-2">
        Click **Connect** and approve access on HeyGen.
      </div>

      <div className="md:col-span-3">
        <Frame>
          <img src="https://mintcdn.com/heygen-1fa696a7/o9WvJNbxQay0GhVc/images/HCvzFgbXMAA7tVo-1.jpeg?fit=max&auto=format&n=o9WvJNbxQay0GhVc&q=85&s=eb81f0393f25f20b92a4b905e06b3f02" alt="Connect button on the HeyGen connector" width="1200" height="850" data-path="images/HCvzFgbXMAA7tVo-1.jpeg" />
        </Frame>

        <Frame>
          <img src="https://mintcdn.com/heygen-1fa696a7/o9WvJNbxQay0GhVc/images/HCvzSBdXkAEkSZL.jpeg?fit=max&auto=format&n=o9WvJNbxQay0GhVc&q=85&s=b8a33f900f8a64fad6ebfa88f4c04858" alt="HeyGen authorization page" width="889" height="500" data-path="images/HCvzSBdXkAEkSZL.jpeg" />
        </Frame>
      </div>
    </div>
  </Step>

  <Step title="Ask for a video">
    <div className="grid gap-6 md:grid-cols-5 items-start">
      <div className="md:col-span-2">
        ```text wrap theme={null}
        Generate a video using HeyGen MCP about the difference between Skills and MCP.
        ```

        Claude picks the avatar, writes the script, and renders the video. Finished videos also appear in **Projects** in HeyGen.
      </div>

      <div className="md:col-span-3">
        <Frame>
          <img src="https://mintcdn.com/heygen-1fa696a7/o9WvJNbxQay0GhVc/images/HCvwsP0W8AEbNkG.jpeg?fit=max&auto=format&n=o9WvJNbxQay0GhVc&q=85&s=f870418f0637a06ae7cef8533b92ba9f" alt="HeyGen video prompt in Claude" width="1199" height="436" data-path="images/HCvwsP0W8AEbNkG.jpeg" />
        </Frame>

        <Frame>
          <img src="https://mintcdn.com/heygen-1fa696a7/o9WvJNbxQay0GhVc/images/HCvw2e2XkAAe8oK.jpeg?fit=max&auto=format&n=o9WvJNbxQay0GhVc&q=85&s=fc8d696c7dff848afa11de332b867b92" alt="HeyGen video rendering in Claude" width="1200" height="506" data-path="images/HCvw2e2XkAAe8oK.jpeg" />
        </Frame>
      </div>
    </div>
  </Step>
</Steps>

<Tip>
  Set the HeyGen connector to **Always Allow** to skip permission prompts.
</Tip>


This documentation is built and hosted on [Mintlify](https://mintlify.com), a developer documentation platform.