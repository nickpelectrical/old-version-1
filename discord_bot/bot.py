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
from discord.ext import commands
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
intents.members = False
bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree


def embed(title: str, desc: str = "") -> discord.Embed:
    e = discord.Embed(title=title, description=desc, color=PINK)
    e.set_footer(text="Percfect Characters · Discord app")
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


# In-Discord UI — no browser.

class EditModal(discord.ui.Modal, title="Edit this shot"):
    fix = discord.ui.TextInput(label="What should change?", style=discord.TextStyle.paragraph, max_length=400)

    def __init__(self, owner_id: int):
        super().__init__()
        self.owner_id = owner_id

    async def on_submit(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("That's not your character.", ephemeral=True)
            return
        await interaction.response.defer(thinking=True)
        who = (await api("POST", "/api/discord/whoami", json={"discord_user_id": str(interaction.user.id)}))[1]
        pending = (who or {}).get("pending") or {}
        url = pending.get("url") or ""
        if not url:
            await interaction.followup.send(embed=embed("Nothing to edit", "Build one with /character first."))
            return
        code, data = await api("POST", "/api/discord/character/generate", json={
            "discord_user_id": str(interaction.user.id),
            "discord_username": interaction.user.display_name,
            "guild_id": str(interaction.guild_id or GUILD_ID),
            "channel_id": str(interaction.channel_id),
            "name": pending.get("name") or "Character",
            "gender": pending.get("gender") or "female",
            "description": str(self.fix),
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
        name = pending.get("name") or "Character"
        e = embed(f"{name} · edited", "Like it? Bring them to life. Or edit again.")
        if done.get("url"):
            e.set_image(url=done["url"])
        await interaction.followup.send(embed=e, view=ReviewView(self.owner_id, name))


class BackstoryModal(discord.ui.Modal, title="Backstory — bring them to life"):
    story = discord.ui.TextInput(
        label="Who are they?",
        style=discord.TextStyle.paragraph,
        placeholder="Born in… they want… they sound like…",
        max_length=1500,
        required=True,
    )

    def __init__(self, owner_id: int):
        super().__init__()
        self.owner_id = owner_id

    async def on_submit(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("That's not your character.", ephemeral=True)
            return
        await interaction.response.defer(thinking=True)
        who = (await api("POST", "/api/discord/whoami", json={"discord_user_id": str(interaction.user.id)}))[1]
        pending = (who or {}).get("pending") or {}
        code, data = await api("POST", "/api/discord/character/awaken", json={
            "discord_user_id": str(interaction.user.id),
            "guild_id": str(interaction.guild_id or GUILD_ID),
            "primary_image_url": pending.get("url") or "",
            "name": pending.get("name") or "Character",
            "gender": pending.get("gender") or "",
            "description": pending.get("description") or "",
            "backstory": str(self.story),
        })
        if code >= 400:
            await interaction.followup.send(embed=embed("Couldn't bring them to life", data.get("error") or str(code)))
            return
        char = data.get("character") or {}
        name = char.get("name") or pending.get("name") or "Character"
        e = embed(f"{name} is alive", "Hero card, or talk to them right here.")
        if char.get("primary_image_url"):
            e.set_image(url=char["primary_image_url"])
        await interaction.followup.send(
            embed=e,
            view=LiveView(self.owner_id, str(char.get("id") or ""), name),
        )


class TalkModal(discord.ui.Modal, title="Talk to them"):
    message = discord.ui.TextInput(label="You say", style=discord.TextStyle.paragraph, max_length=500)

    def __init__(self, owner_id: int, name: str):
        super().__init__()
        self.owner_id = owner_id
        self.name = name

    async def on_submit(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("That's not your character.", ephemeral=True)
            return
        await interaction.response.defer(thinking=True)
        code, data = await api("POST", "/api/discord/character/talk", json={
            "discord_user_id": str(interaction.user.id),
            "message": str(self.message),
            "name": self.name,
        })
        if code >= 400:
            await interaction.followup.send(embed=embed("No reply", data.get("error") or str(code)))
            return
        e = embed(self.name, data.get("reply") or "…")
        await interaction.followup.send(embed=e, view=LiveView(self.owner_id, "", self.name))


class ReviewView(discord.ui.View):
    def __init__(self, owner_id: int, name: str):
        super().__init__(timeout=600)
        self.owner_id = owner_id
        self.name = name

    def _mine(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="I like it", style=discord.ButtonStyle.success)
    async def like(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self._mine(interaction):
            await interaction.response.send_message("That's not your character.", ephemeral=True)
            return
        await interaction.response.send_modal(BackstoryModal(self.owner_id))

    @discord.ui.button(label="Edit", style=discord.ButtonStyle.primary)
    async def edit(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self._mine(interaction):
            await interaction.response.send_message("That's not your character.", ephemeral=True)
            return
        await interaction.response.send_modal(EditModal(self.owner_id))


class StatsModal(discord.ui.Modal, title="Card stats · 0–100"):
    s1 = discord.ui.TextInput(label="Stat 1 (Attack)", max_length=3, required=True, placeholder="0–100")
    s2 = discord.ui.TextInput(label="Stat 2 (Defence)", max_length=3, required=True, placeholder="0–100")
    s3 = discord.ui.TextInput(label="Stat 3 (Speed / Beauty)", max_length=3, required=True, placeholder="0–100")
    s4 = discord.ui.TextInput(label="Stat 4 (Swag / Seduction)", max_length=3, required=True, placeholder="0–100")
    number = discord.ui.TextInput(label="Card number", max_length=4, required=False, placeholder="7")

    def __init__(self, press: "CardPressView"):
        super().__init__()
        self.press = press

    async def on_submit(self, interaction: discord.Interaction):
        def clamp(raw: str) -> int:
            try:
                return max(0, min(100, int(str(raw).strip() or 0)))
            except ValueError:
                return 0

        self.press.stats = [clamp(self.s1), clamp(self.s2), clamp(self.s3), clamp(self.s4)]
        try:
            self.press.number = int(str(self.number).strip() or 0)
        except ValueError:
            self.press.number = 0
        await interaction.response.send_message(
            embed=embed("Stats set", f"{self.press.stats} · no. {self.press.number or '—'}"),
            ephemeral=True,
        )


class CardPressView(discord.ui.View):
    """Studio-page options, in Discord."""

    THEMES = [
        ("Princess", "P"), ("DC", "D"), ("Marvel", "M"), ("Villain", "V"),
        ("Nintendo", "N"), ("GOT", "G"), ("Vintage", "I"), ("Hero", "H"), ("Fantasy", "F"),
    ]
    BACKDROPS = [
        ("None", "none"), ("DC", "dc"), ("Marvel", "marvel"), ("GOT", "got"), ("Villain", "villain"),
    ]
    FONTS = [("Hero", "hero"), ("Gothic", "gothic"), ("Script", "script"), ("Serif", "serif"), ("Stencil", "stencil")]
    FINISHES = [("Matte", "R"), ("Holo", "S"), ("Very Rare · Fire", "G")]

    def __init__(self, owner_id: int, char_id: str, name: str):
        super().__init__(timeout=900)
        self.owner_id = owner_id
        self.char_id = char_id
        self.name = name
        self.theme = "H"
        self.backdrop = "none"
        self.font = "hero"
        self.rarity = "R"
        self.stats: list | None = None
        self.number = 0
        self._theme_map = {t[1]: t[0] for t in self.THEMES}

        theme_sel = discord.ui.Select(
            placeholder="Theme",
            row=0,
            options=[discord.SelectOption(label=l, value=v, default=(v == "H")) for l, v in self.THEMES],
        )
        theme_sel.callback = self._on_theme
        self.add_item(theme_sel)

        bg_sel = discord.ui.Select(
            placeholder="Background",
            row=1,
            options=[discord.SelectOption(label=l, value=v, default=(v == "none")) for l, v in self.BACKDROPS],
        )
        bg_sel.callback = self._on_bg
        self.add_item(bg_sel)

        font_sel = discord.ui.Select(
            placeholder="Plate font",
            row=2,
            options=[discord.SelectOption(label=l, value=v, default=(v == "hero")) for l, v in self.FONTS],
        )
        font_sel.callback = self._on_font
        self.add_item(font_sel)

        fin_sel = discord.ui.Select(
            placeholder="Finish",
            row=3,
            options=[discord.SelectOption(label=l, value=v, default=(v == "R")) for l, v in self.FINISHES],
        )
        fin_sel.callback = self._on_finish
        self.add_item(fin_sel)

    def _mine(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    async def _on_theme(self, interaction: discord.Interaction):
        if not self._mine(interaction):
            await interaction.response.send_message("Not your plate.", ephemeral=True)
            return
        self.theme = interaction.data["values"][0]
        mapped = {"D": "dc", "M": "marvel", "V": "villain", "G": "got"}.get(self.theme)
        if mapped:
            self.backdrop = mapped
        await interaction.response.send_message(
            embed=embed("Theme", self._theme_map.get(self.theme, self.theme)),
            ephemeral=True,
        )

    async def _on_bg(self, interaction: discord.Interaction):
        if not self._mine(interaction):
            await interaction.response.send_message("Not your plate.", ephemeral=True)
            return
        self.backdrop = interaction.data["values"][0]
        await interaction.response.send_message(
            embed=embed("Background", self.backdrop),
            ephemeral=True,
        )

    async def _on_font(self, interaction: discord.Interaction):
        if not self._mine(interaction):
            await interaction.response.send_message("Not your plate.", ephemeral=True)
            return
        self.font = interaction.data["values"][0]
        await interaction.response.send_message(embed=embed("Font", self.font), ephemeral=True)

    async def _on_finish(self, interaction: discord.Interaction):
        if not self._mine(interaction):
            await interaction.response.send_message("Not your plate.", ephemeral=True)
            return
        self.rarity = interaction.data["values"][0]
        await interaction.response.send_message(embed=embed("Finish", self.rarity), ephemeral=True)

    @discord.ui.button(label="Set stats", style=discord.ButtonStyle.secondary, row=4)
    async def stats_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self._mine(interaction):
            await interaction.response.send_message("Not your plate.", ephemeral=True)
            return
        await interaction.response.send_modal(StatsModal(self))

    @discord.ui.button(label="Custom BG", style=discord.ButtonStyle.secondary, row=4)
    async def custom_bg(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self._mine(interaction):
            await interaction.response.send_message("Not your plate.", ephemeral=True)
            return
        await interaction.response.send_message(
            embed=embed(
                "Custom background",
                "Upload a photo with `/card-bg` (attach the image), then **Stamp card**.\n"
                "Or pick DC / Marvel / GOT / Villain from Background.",
            ),
            ephemeral=True,
        )

    @discord.ui.button(label="Stamp card", style=discord.ButtonStyle.success, row=4)
    async def stamp(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self._mine(interaction):
            await interaction.response.send_message("Not your plate.", ephemeral=True)
            return
        await interaction.response.defer(thinking=True)
        who = (await api("POST", "/api/discord/whoami", json={"discord_user_id": str(interaction.user.id)}))[1]
        pending = (who or {}).get("pending") or {}
        stats_payload = None
        if self.stats:
            stats_payload = [{"value": v} for v in self.stats]
        code, data = await api("POST", "/api/discord/character/hero-card", json={
            "discord_user_id": str(interaction.user.id),
            "character_id": self.char_id,
            "theme": self.theme,
            "rarity": self.rarity,
            "backdrop": self.backdrop,
            "custom_backdrop": pending.get("custom_backdrop") or "",
            "plate_font": self.font,
            "stats": stats_payload,
            "number": self.number,
            "restyle": False,
        })
        if code >= 400:
            await interaction.followup.send(embed=embed("Card failed", data.get("error") or str(code)))
            return
        url = data.get("url") or ""
        serial = (data.get("spec") or {}).get("serial") or ""
        e = embed(f"{self.name} · {serial or 'hero card'}", f"Theme {self.theme} · {self.font} · {self.backdrop}")
        if url:
            e.set_image(url=url)
        await interaction.followup.send(embed=e, view=LiveView(self.owner_id, self.char_id, self.name))


class LiveView(discord.ui.View):
    def __init__(self, owner_id: int, char_id: str, name: str):
        super().__init__(timeout=900)
        self.owner_id = owner_id
        self.char_id = char_id
        self.name = name

    def _mine(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id

    @discord.ui.button(label="Hero card", style=discord.ButtonStyle.primary)
    async def card(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self._mine(interaction):
            await interaction.response.send_message("That's not your character.", ephemeral=True)
            return
        e = embed(
            f"{self.name} · Card Studio",
            "Same press as percfectai.com/studios/trading-cards.\n"
            "Theme · background · font · finish · stats, then **Stamp card**.\n"
            "Custom background: `/card-bg` with a photo.",
        )
        await interaction.response.send_message(
            embed=e,
            view=CardPressView(self.owner_id, self.char_id, self.name),
            ephemeral=True,
        )

    @discord.ui.button(label="Talk to them", style=discord.ButtonStyle.success)
    async def talk(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self._mine(interaction):
            await interaction.response.send_message("That's not your character.", ephemeral=True)
            return
        await interaction.response.send_modal(TalkModal(self.owner_id, self.name))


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
        "discord_username": interaction.user.display_name,
        "guild_id": str(interaction.guild_id or GUILD_ID),
        "channel_id": str(interaction.channel_id),
        "name": name,
        "gender": gender or "female",
        "description": description,
        "precision": precision,
        "image_url": image_url,
    })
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
    e = embed(f"{name} · {how}", "Stay in Discord. Like it → backstory. Or edit the shot.")
    if url:
        e.set_image(url=url)
    await interaction.followup.send(embed=e, view=ReviewView(interaction.user.id, name))


@tree.command(name="card-bg", description="Upload a custom background for the Card Studio press")
@app_commands.describe(photo="Background image for the card")
async def cmd_card_bg(interaction: discord.Interaction, photo: discord.Attachment):
    if not (photo.content_type or "").startswith("image/"):
        await interaction.response.send_message(embed=embed("Need a photo", "Attach an image."), ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True, thinking=True)
    code, data = await api("POST", "/api/discord/character/card-bg", json={
        "discord_user_id": str(interaction.user.id),
        "url": photo.url,
    })
    if code >= 400:
        await interaction.followup.send(embed=embed("Background failed", data.get("error") or str(code)), ephemeral=True)
        return
    await interaction.followup.send(
        embed=embed("Background saved", "Now open **Hero card** and Stamp. This photo is the plate scene."),
        ephemeral=True,
    )


@tree.command(name="talk", description="Talk to the character you just brought to life")
@app_commands.describe(message="What you say to them")
async def cmd_talk(interaction: discord.Interaction, message: str):
    await interaction.response.defer(thinking=True)
    code, data = await api("POST", "/api/discord/character/talk", json={
        "discord_user_id": str(interaction.user.id),
        "message": message,
    })
    if code >= 400:
        await interaction.followup.send(embed=embed("No reply", data.get("error") or str(code)))
        return
    name = data.get("name") or "Character"
    await interaction.followup.send(embed=embed(name, data.get("reply") or "…"), view=LiveView(interaction.user.id, "", name))


@tree.command(name="character", description="Build a character in Discord — photo, prompt, or both")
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
    e = embed("Edited", "Like it → backstory. Or edit again.")
    if done.get("url"):
        e.set_image(url=done["url"])
    await interaction.followup.send(embed=e, view=ReviewView(interaction.user.id, pending.get("name") or "Character"))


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
    if not data.get("linked") and not data.get("characters"):
        await interaction.followup.send(embed=embed("Roster empty", "Build one with `/character` — all in Discord."))
        return
    chars = data.get("characters") or []
    if not chars:
        await interaction.followup.send(embed=embed("Roster empty", "Build one with `/character`."))
        return
    e = embed("Roster", "\n".join(f"• **{c.get('name') or 'Unnamed'}**" for c in chars[:12]))
    if chars[0].get("primary_image_url"):
        e.set_thumbnail(url=chars[0]["primary_image_url"])
    await interaction.followup.send(embed=e)


@tree.command(name="link", description="Optional: connect an existing percfectai.com account")
async def cmd_link(interaction: discord.Interaction):
    await interaction.response.send_message(
        embed=embed(
            "You don't need a website",
            "Discord **is** the app. `/character` opens your account automatically.\n"
            "`/link` is only if you already have credits on percfectai.com and want those.",
        ),
        ephemeral=True,
    )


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
