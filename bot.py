import os
import sqlite3
from datetime import datetime, timezone
import discord
from discord import app_commands
from discord.ext import commands

DB_PATH = "tickets.db"


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                channel_id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


class CloseTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Close & Archive Ticket",
        style=discord.ButtonStyle.danger,
        custom_id="persistent_close_ticket",
    )
    async def close_ticket(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        await interaction.response.send_message(
            "Archiving transcript and closing channel in 5 seconds..."
        )
        lines = []
        async for msg in interaction.channel.history(limit=200, oldest_first=True):
            timestamp = msg.created_at.strftime("%Y-%m-%d %H:%M")
            content = msg.content or "[Embed/Attachment]"
            lines.append(f"[{timestamp}] {msg.author}: {content}")

        transcript_name = f"transcript-{interaction.channel.name}.txt"
        with open(transcript_name, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "UPDATE tickets SET status = 'CLOSED' WHERE channel_id = ?",
                (interaction.channel.id,),
            )

        log_channel = discord.utils.get(
            interaction.guild.text_channels, name="ticket-logs"
        )
        if log_channel:
            await log_channel.send(
                content=f"Transcript archived for **#{interaction.channel.name}** (closed by {interaction.user.mention})",
                file=discord.File(transcript_name),
            )

        if os.path.exists(transcript_name):
            os.remove(transcript_name)

        await interaction.channel.delete(reason=f"Ticket closed by {interaction.user}")


class TicketLaunchView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Open Commission / Support Ticket",
        style=discord.ButtonStyle.green,
        custom_id="persistent_open_ticket",
    )
    async def open_ticket(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        guild = interaction.guild
        existing = discord.utils.get(
            guild.text_channels, name=f"ticket-{interaction.user.name.lower()}"
        )
        if existing:
            await interaction.response.send_message(
                f"You already have an active ticket open: {existing.mention}",
                ephemeral=True,
            )
            return

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            interaction.user: discord.PermissionOverwrite(
                read_messages=True, send_messages=True, attach_files=True
            ),
            guild.me: discord.PermissionOverwrite(
                read_messages=True, send_messages=True, manage_channels=True
            ),
        }

        channel = await guild.create_text_channel(
            name=f"ticket-{interaction.user.name.lower()}",
            overwrites=overwrites,
            topic=f"Owner ID: {interaction.user.id}",
        )

        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "INSERT INTO tickets (channel_id, user_id, category, status, created_at) VALUES (?, ?, ?, ?, ?)",
                (
                    channel.id,
                    interaction.user.id,
                    "General",
                    "OPEN",
                    datetime.now(timezone.utc).isoformat(),
                ),
            )

        embed = discord.Embed(
            title="Private Support & Order Channel",
            description=(
                f"Welcome {interaction.user.mention}.\n"
                "Describe your requirements, timeline, and budget below. "
                "Click **Close & Archive Ticket** when finished."
            ),
            color=0x2ECC71,
        )
        await channel.send(embed=embed, view=CloseTicketView())
        await interaction.response.send_message(
            f"Ticket created: {channel.mention}", ephemeral=True
        )


class VerifyView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Verify Account",
        style=discord.ButtonStyle.blurple,
        custom_id="persistent_verify_member",
    )
    async def verify_member(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ):
        role = discord.utils.get(interaction.guild.roles, name="Verified")
        if not role:
            await interaction.response.send_message(
                "Verified role not configured yet. Ask an admin to create a 'Verified' role.",
                ephemeral=True,
            )
            return

        if role in interaction.user.roles:
            await interaction.response.send_message(
                "You are already verified.", ephemeral=True
            )
            return

        await interaction.user.add_roles(role, reason="Button verification passed")
        await interaction.response.send_message(
            "Verification complete. Access granted.", ephemeral=True
        )


class ServiceBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        init_db()
        self.add_view(TicketLaunchView())
        self.add_view(CloseTicketView())
        self.add_view(VerifyView())
        await self.tree.sync()


bot = ServiceBot()


@bot.event
async def on_ready():
    print(f"Online as {bot.user} (ID: {bot.user.id})")


@bot.tree.command(name="panel_tickets", description="Deploy the persistent ticket panel")
@app_commands.checks.has_permissions(administrator=True)
async def panel_tickets(interaction: discord.Interaction):
    embed = discord.Embed(
        title="Client Orders & Support",
        description="Click the button below to open a private channel with our team.",
        color=0x2ECC71,
    )
    await interaction.channel.send(embed=embed, view=TicketLaunchView())
    await interaction.response.send_message("Ticket panel deployed.", ephemeral=True)


@bot.tree.command(name="panel_verify", description="Deploy the member verification panel")
@app_commands.checks.has_permissions(administrator=True)
async def panel_verify(interaction: discord.Interaction):
    embed = discord.Embed(
        title="Server Verification",
        description="Click **Verify Account** to unlock all community channels.",
        color=0x5865F2,
    )
    await interaction.channel.send(embed=embed, view=VerifyView())
    await interaction.response.send_message("Verification panel deployed.", ephemeral=True)


if __name__ == "__main__":
    token = os.getenv("DISCORD_BOT_TOKEN")
    if not token:
        raise RuntimeError("Set DISCORD_BOT_TOKEN environment variable before running.")
    bot.run(token)
