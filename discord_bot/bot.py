"""Percfect Discord bot — slash commands hit the website generators.

Auth: website user API key (X-API-Key) after /link, or DISCORD_BOT_SECRET
to the Flask bridge. xAI keys never live in this process.

  /character  /precision  /approve  /roster  /setup  /link
"""
from __future__ import annotations

import asyncio
import hashlib
import os
import time
from pathlib import Path

import discord
import httpx
from discord import app_commands
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
load_dotenv(Path.home() / "percfect-3d-bot" / ".env")

TOKEN = (os.getenv("DISCORD_BOT_TOKEN") or os.getenv("DISCORD_TOKEN") or "").strip()
GUILD_ID = int(os.getenv("GUILD_ID", "1511636369527668786"))
VIP_ROLE_ID = int(os.getenv("VIP_ROLE_ID", "1448858748008534096"))
SITE = (os.getenv("SITE_URL") or os.getenv("PERCFECT_API_BASE") or "https://percfectai.com").rstrip("/")
PINK = 0xEC4899


def bot_secret() -> str:
    """Must match percfectstudios/discord_bridge.bot_shared_secret."""
    explicit = (os.getenv("DISCORD_BOT_SECRET") or "").strip()
    if explicit:
        return explicit
    cid = (os.getenv("DISCORD_CLIENT_ID") or "1549023376935489566").strip()
    return hashlib.sha256(f"percfect-discord-bridge:{cid}".encode()).hexdigest()


intents = discord.Intents.default()
# Members intent is optional (VIP checks). Off so the bot can log in
# without Privileged Gateway Intents flipped in the Developer Portal.
intents.members = False
bot = discord.Client(intents=intents)
tree = app_commands.CommandTree(bot)


def embed(title: str, desc: str = "") -> discord.Embed:
    e = discord.Embed(title=title, description=desc, color=PINK)
    e.set_footer(text="Percfect Characters · percfectai.com/discord")
    return e


def headers() -> dict:
    return {"X-Bot-Secret": bot_secret(), "Content-Type": "application/json"}


async def api(method: str, path: str, **kwargs) -> tuple[int, dict]:
    url = SITE + path
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.request(method, url, headers=headers(), **kwargs)
        try:
            data = r.json()
        except Exception:
            data = {"error": r.text[:300]}
        return r.status_code, data if isinstance(data, dict) else {"error": "bad response"}


async def poll_job(job_id: str, discord_user_id: str) -> dict:
    deadline = time.time() + 180
    while time.time() < deadline:
        code, data = await api(
            "GET",
            f"/api/discord/jobs/{job_id}",
            params={"discord_user_id": discord_user_id},
        )
        st = str((data or {}).get("status") or "").lower()
        if st in ("done", "completed", "success") or data.get("url"):
            return data
        if st in ("failed", "error"):
            raise RuntimeError(data.get("error") or "Generation failed")
        await asyncio.sleep(1.2)
    raise RuntimeError("Timed out waiting for the website generator")


@bot.event
async def on_guild_join(guild: discord.Guild):
    print(f"Joined guild: {guild.name} ({guild.id})")
    try:
        tree.copy_global_to(guild=guild)
        synced = await tree.sync(guild=guild)
        print(f"Synced {len(synced)} commands to {guild.name}")
    except Exception as e:
        print(f"Guild sync after join failed: {e}")


@bot.event
async def on_ready():
    print(f"Percfect Discord ready as {bot.user}")
    print("Guilds: " + (", ".join(f"{g.name} ({g.id})" for g in bot.guilds) or "(none — invite the bot)"))
    for g in bot.guilds:
        try:
            tree.copy_global_to(guild=g)
            synced = await tree.sync(guild=g)
            print(f"Synced {len(synced)} commands to {g.name} ({g.id})")
        except discord.Forbidden:
            print(f"Missing Access on {g.name} ({g.id}) — re-invite with applications.commands scope")
        except Exception as e:
            print(f"Guild sync failed for {g.id}: {e}")
    try:
        synced = await tree.sync()
        print(f"Synced {len(synced)} global commands")
    except Exception as e:
        print(f"Global sync failed: {e}")


@tree.command(name="link", description="Connect your PercfectAI account (needed for /character)")
async def cmd_link(interaction: discord.Interaction):
    code, data = await api("POST", "/api/discord/link-code", json={
        "discord_user_id": str(interaction.user.id),
        "discord_username": interaction.user.display_name,
        "guild_id": str(interaction.guild_id or GUILD_ID),
    })
    if code >= 400:
        await interaction.response.send_message(embed=embed("Link failed", data.get("error") or "Website unreachable"), ephemeral=True)
        return
    if data.get("already_linked"):
        await interaction.response.send_message(
            embed=embed("Already linked", f"Percfect user **{data.get('percfect_username')}**.\nDashboard: {data.get('dashboard')}"),
            ephemeral=True,
        )
        return
    await interaction.response.send_message(
        embed=embed(
            "Link PercfectAI",
            f"1. Open {data.get('dashboard')} while logged in\n"
            f"2. Paste this code: `{data.get('code')}`\n"
            "Or generate an API key under Settings → API Keys / Discord → API keys.",
        ),
        ephemeral=True,
    )


async def _build_character(
    interaction: discord.Interaction,
    *,
    name: str,
    gender: str,
    description: str,
    precision: bool,
    image_url: str = "",
) -> None:
    await interaction.response.defer(thinking=True)
    code, data = await api("POST", "/api/discord/character/generate", json={
        "discord_user_id": str(interaction.user.id),
        "guild_id": str(interaction.guild_id or GUILD_ID),
        "channel_id": str(interaction.channel_id),
        "name": name,
        "gender": gender or "female",
        "description": description,
        "precision": precision,
        "image_url": image_url,
    })
    if code == 403 and data.get("need_link"):
        await interaction.followup.send(embed=embed("Link required", "Run `/link` then open percfectai.com/discord"))
        return
    if code >= 400:
        await interaction.followup.send(embed=embed("Build failed", data.get("error") or str(code)))
        return
    try:
        done = await poll_job(data["job_id"], str(interaction.user.id))
    except Exception as e:
        await interaction.followup.send(embed=embed("Build failed", str(e)))
        return
    url = done.get("url") or ""
    how = "from your photo" if image_url else "from your prompt"
    e = embed(f"{name} · {how}", "Like it? Open percfectai.com/discord to add a backstory, or `/approve` for a pack.")
    if url:
        e.set_image(url=url)
    await interaction.followup.send(embed=e)


@tree.command(name="character", description="Photo, prompt, or both — same character engine as the website")
@app_commands.describe(
    name="Character name",
    gender="male / female / other",
    description="Look, outfit, vibe (optional if you attach a photo)",
    photo="Upload a photo to turn into a 3D/2D character",
    precision="Percfect Precision (5 credits)",
)
@app_commands.choices(gender=[
    app_commands.Choice(name="female", value="female"),
    app_commands.Choice(name="male", value="male"),
    app_commands.Choice(name="other", value="other"),
])
async def cmd_character(
    interaction: discord.Interaction,
    name: str,
    gender: app_commands.Choice[str],
    description: str = "",
    photo: discord.Attachment = None,
    precision: bool = False,
):
    image_url = ""
    if photo is not None:
        if not (photo.content_type or "").startswith("image/"):
            await interaction.response.send_message(embed=embed("Need a photo", "Attach an image file."), ephemeral=True)
            return
        image_url = photo.url
    await _build_character(
        interaction,
        name=name,
        gender=gender.value if gender else "female",
        description=description,
        precision=precision,
        image_url=image_url,
    )


@tree.command(name="precision", description="Percfect Precision — type the character name only")
@app_commands.describe(name="Character name only", gender="male / female / other")
@app_commands.choices(gender=[
    app_commands.Choice(name="female", value="female"),
    app_commands.Choice(name="male", value="male"),
    app_commands.Choice(name="other", value="other"),
])
async def cmd_precision(interaction: discord.Interaction, name: str, gender: app_commands.Choice[str]):
    await _build_character(
        interaction,
        name=name,
        gender=gender.value if gender else "female",
        description="",
        precision=True,
    )


@tree.command(name="edit", description="Don't like the last shot? Describe the change")
@app_commands.describe(fix="What should change")
async def cmd_edit(interaction: discord.Interaction, fix: str):
    await interaction.response.defer(thinking=True)
    code, who = await api("POST", "/api/discord/whoami", json={"discord_user_id": str(interaction.user.id)})
    pending = (who or {}).get("pending") or {}
    url = pending.get("url") or ""
    if not url:
        await interaction.followup.send(embed=embed("Nothing to edit", "Run `/character` first."))
        return
    code, data = await api("POST", "/api/discord/character/generate", json={
        "discord_user_id": str(interaction.user.id),
        "guild_id": str(interaction.guild_id or GUILD_ID),
        "channel_id": str(interaction.channel_id),
        "name": pending.get("name") or "Character",
        "gender": pending.get("gender") or "female",
        "description": fix,
        "image_url": url,
        "precision": False,
    })
    if code >= 400:
        await interaction.followup.send(embed=embed("Edit failed", data.get("error") or str(code)))
        return
    try:
        done = await poll_job(data["job_id"], str(interaction.user.id))
    except Exception as e:
        await interaction.followup.send(embed=embed("Edit failed", str(e)))
        return
    e = embed("Edited", "Like it? `/approve` or open percfectai.com/discord for backstory.")
    if done.get("url"):
        e.set_image(url=done["url"])
    await interaction.followup.send(embed=e)


@tree.command(name="approve", description="Turn the last front shot into 4 stills + 360 spin")
@app_commands.describe(name="Optional name override")
async def cmd_approve(interaction: discord.Interaction, name: str = ""):
    await interaction.response.defer(thinking=True)
    code, data = await api("POST", "/api/discord/character/pack", json={
        "discord_user_id": str(interaction.user.id),
        "guild_id": str(interaction.guild_id or GUILD_ID),
        "channel_id": str(interaction.channel_id),
        "name": name,
    })
    if code >= 400:
        await interaction.followup.send(embed=embed("Pack failed", data.get("error") or str(code)))
        return
    try:
        done = await poll_job(data["job_id"], str(interaction.user.id))
    except Exception as e:
        await interaction.followup.send(embed=embed("Pack failed", str(e)))
        return
    imgs = done.get("images") or []
    spin = done.get("spin_video_url") or done.get("url") or ""
    e = embed(f"{name or 'Character'} pack", "4 shots from percfectai.com")
    if imgs:
        e.set_image(url=imgs[0])
    files_note = spin and f"\n360: {spin}" or ""
    await interaction.followup.send(embed=e, content=files_note or None)
    for extra in imgs[1:4]:
        ee = discord.Embed(color=PINK)
        ee.set_image(url=extra)
        await interaction.followup.send(embed=ee)


@tree.command(name="roster", description="Your Percfect characters")
async def cmd_roster(interaction: discord.Interaction):
    await interaction.response.defer(thinking=True, ephemeral=True)
    code, data = await api("GET", "/api/discord/roster", params={"discord_user_id": str(interaction.user.id)})
    if not data.get("linked"):
        await interaction.followup.send(embed=embed("Not linked", "Run `/link` first."))
        return
    chars = data.get("characters") or []
    if not chars:
        await interaction.followup.send(embed=embed("Roster empty", "Build one with `/character`."))
        return
    e = embed("Roster", "\n".join(f"• **{c.get('name') or 'Unnamed'}**" for c in chars[:12]))
    if chars[0].get("primary_image_url"):
        e.set_thumbnail(url=chars[0]["primary_image_url"])
    await interaction.followup.send(embed=e)


@tree.command(name="setup", description="Set this channel as the character drop (admin)")
async def cmd_setup(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.manage_guild:
        await interaction.response.send_message(embed=embed("Admin only", "Need Manage Server."), ephemeral=True)
        return
    code, data = await api("POST", "/api/discord/config", json={
        "guild_id": str(interaction.guild_id or GUILD_ID),
        "drop_channel_id": str(interaction.channel_id),
        "name": getattr(interaction.guild, "name", "") or "",
    })
    if code >= 400:
        await interaction.response.send_message(embed=embed("Setup failed", data.get("error") or str(code)), ephemeral=True)
        return
    await interaction.response.send_message(
        embed=embed("Drop channel set", f"Character builds will land in {interaction.channel.mention}"),
        ephemeral=True,
    )


def main() -> None:
    if not TOKEN:
        raise SystemExit("Set DISCORD_BOT_TOKEN in discord_bot/.env")
    bot.run(TOKEN)


if __name__ == "__main__":
    main()
