# Discord.py 2.3+.  Written May 2025.
import asyncio
import io
import textwrap
import aiohttp
import discord
import datetime
import json
from discord import app_commands
from discord.ext import commands
from PIL import Image, ImageSequence
import os
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

# Get token from environment variables
TOKEN = os.environ.get("DISCORD_TOKEN")
GUILD_CREATE_DELAY = 5

# Import permission management system
import permissions

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)


async def read_as_png(bytes_in: bytes) -> bytes:
    """Convert GIF/WEBP emoji → PNG because create_custom_emoji rejects non-PNG for some accounts."""
    try:
        im = Image.open(io.BytesIO(bytes_in))
        if im.format == "PNG":
            return bytes_in
        png_io = io.BytesIO()
        im = ImageSequence.Iterator(im).__next__()
        im.save(png_io, format="PNG")
        return png_io.getvalue()
    except Exception:
        return bytes_in


def map_role_overwrites(old_over, role_map, default_new):
    new = {}
    for target, perm in old_over.items():
        if isinstance(target, discord.Role):
            new[target.is_default() and default_new
                or role_map.get(target.id)] = perm
    return new


@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Logged in as {bot.user}")
    
    # Setup permissions commands
    permissions.setup_permission_commands(bot)
    
    # Start background task to check temporary permissions
    bot.loop.create_task(check_expired_permissions())

async def check_expired_permissions():
    """Background task to check and remove expired permissions"""
    while True:
        await permissions.check_temp_permissions()
        await asyncio.sleep(60)  # Check every minute


@bot.tree.command(name="cloneall",
                  description="Deep-clone this server into a new one.")
@app_commands.describe(new_name="Optional: name for the new server")
async def cloneall(inter: discord.Interaction, new_name: str | None = None):
    src: discord.Guild = inter.guild
    if not src:
        return await inter.response.send_message("Run this inside a server.",
                                                 ephemeral=True)

    if not (inter.user.guild_permissions.manage_guild
            or inter.user.id == src.owner_id):
        return await inter.response.send_message("You need **Manage Server**.",
                                                 ephemeral=True)

    await inter.response.defer(ephemeral=True, thinking=True)
    if new_name is None:
        new_name = f"{src.name} Copy"

    payload = {
        "name": new_name,
        "region": None,
        "icon": None,
        "verification_level": src.verification_level.value,
        "default_message_notifications": src.default_notifications.value,
        "explicit_content_filter": src.explicit_content_filter.value,
    }
    data = await bot.http.request(discord.http.Route("POST", "/guilds"),
                                  json=payload)
    dst_id = int(data["id"])
    await asyncio.sleep(GUILD_CREATE_DELAY)
    dst: discord.Guild = await bot.fetch_guild(dst_id)

    role_map = {}
    for role in sorted([r for r in src.roles if not r.is_default()],
                       key=lambda r: r.position):
        try:
            new = await dst.create_role(name=role.name,
                                        permissions=role.permissions,
                                        colour=role.colour,
                                        hoist=role.hoist,
                                        mentionable=role.mentionable,
                                        reason="Guild clone")
            role_map[role.id] = new
        except Exception as e:
            print("role error:", e)

    try:
        await dst.edit_role_positions(positions={
            role_map[r.id]: r.position
            for r in src.roles if r.id in role_map
        })
    except Exception as e:
        print("order err", e)

    cat_map = {}
    for cat in src.categories:
        ow = map_role_overwrites(cat.overwrites, role_map, dst.default_role)
        cat_map[cat.id] = await dst.create_category(cat.name,
                                                    overwrites=ow,
                                                    position=cat.position,
                                                    reason="clone")

    async def clone_channel(ch):
        parent = cat_map.get(ch.category_id)
        ow = map_role_overwrites(ch.overwrites, role_map, dst.default_role)
        params = dict(name=ch.name,
                      position=ch.position,
                      category=parent,
                      overwrites=ow,
                      reason="clone")
        if isinstance(ch, discord.TextChannel):
            params.update(topic=ch.topic,
                          nsfw=ch.nsfw,
                          slowmode_delay=ch.slowmode_delay)
            return await dst.create_text_channel(**params)
        if isinstance(ch, discord.VoiceChannel):
            params.update(bitrate=ch.bitrate, user_limit=ch.user_limit)
            return await dst.create_voice_channel(**params)
        if isinstance(ch, discord.StageChannel):
            params.update(topic=ch.topic)
            return await dst.create_stage_channel(**params)
        # Handle forum channels if available in this discord.py version
        try:
            if isinstance(ch, discord.ForumChannel):
                params.update(topic=getattr(ch, 'topic', None),
                              nsfw=getattr(ch, 'nsfw', False),
                              slowmode_delay=getattr(ch, 'slowmode_delay', 0))
                return await dst.create_forum_channel(**params)
        except (AttributeError, TypeError):
            # Skip if not supported
            pass

    for ch in sorted(src.channels, key=lambda c: (c.position, c.id)):
        if ch.type in {
                discord.ChannelType.public_thread,
                discord.ChannelType.private_thread
        }:
            continue
        await clone_channel(ch)

    try:
        if src.icon:
            await dst.edit(icon=await src.icon.read())
        if src.banner:
            await dst.edit(banner=await src.banner.read())
        if src.splash:
            await dst.edit(splash=await src.splash.read())
    except Exception as e:
        print("icon/banner:", e)

    kwargs = {
        "afk_channel": None,
        "afk_timeout": src.afk_timeout,
        "system_channel": None,
        "system_channel_flags": src.system_channel_flags,
        "verification_level": src.verification_level,
        "default_notifications": src.default_notifications,
        "explicit_content_filter": src.explicit_content_filter,
        "description": src.description,
        "preferred_locale": src.preferred_locale,
    }
    if src.afk_channel:
        kwargs["afk_channel"] = discord.utils.find(
            lambda c: c.name == src.afk_channel.name and isinstance(
                c, discord.VoiceChannel), dst.channels)
    if src.system_channel:
        kwargs["system_channel"] = discord.utils.find(
            lambda c: c.name == src.system_channel.name and isinstance(
                c, discord.TextChannel), dst.channels)
    await dst.edit(**kwargs)

    if "COMMUNITY" in src.features:
        try:
            await bot.http.request(discord.http.Route(
                "PUT", f"/guilds/{dst.id}/features"),
                                   json={"enabled": ["COMMUNITY"]})
        except Exception as e:
            print("community feature:", e)
    if src.rules_channel:
        rules = discord.utils.find(lambda c: c.name == src.rules_channel.name,
                                   dst.channels)
        try:
            await bot.http.request(discord.http.Route(
                "PATCH", f"/guilds/{dst.id}/community"),
                                   json={
                                       "rules_channel_id":
                                       str(rules.id) if rules else None,
                                       "public_updates_channel_id":
                                       None,
                                       "welcome_screen": {
                                           "description": src.description
                                           or "",
                                           "welcome_channels": []
                                       }
                                   })
        except Exception as e:
            print("rules screen:", e)

    async with aiohttp.ClientSession() as session:
        for emoji in src.emojis:
            try:
                data = await emoji.read()
                data = await read_as_png(data)
                await dst.create_custom_emoji(name=emoji.name,
                                              image=data,
                                              reason="clone")
            except Exception as e:
                print("emoji", emoji.name, e)

        for sticker in src.stickers:
            try:
                url = sticker.url
                async with session.get(url) as r:
                    await dst.create_sticker(
                        name=sticker.name,
                        description=sticker.description or "",
                        # Use emoji instead of tags for Discord.py compatibility
                        emoji="🙂",
                        file=discord.File(io.BytesIO(await r.read()),
                                          filename="sticker.png"),
                        reason="clone")
            except Exception as e:
                print("sticker", sticker.name, e)

    text = discord.utils.find(lambda c: isinstance(c, discord.TextChannel),
                              dst.channels)
    invite = await text.create_invite(max_age=86400,
                                      reason="Clone invite") if text else None
    msg = textwrap.dedent(f"""
    ✅ **Clone finished!**
    • New guild: **{dst.name}** (`{dst.id}`)
    • Invite (24 h): {invite.url if invite else "—"}
    • To transfer ownership, use `/transfer_ownership {dst.id} @user`
    """)
    await inter.followup.send(msg, ephemeral=True)

# Add transfer ownership command
@bot.tree.command(name="transfer_ownership", description="Transfer ownership of a server to another user")
@app_commands.describe(
    server_id="The ID of the server to transfer ownership",
    new_owner="The user who will become the new owner"
)
async def transfer_ownership(inter: discord.Interaction, server_id: str, new_owner: discord.Member):
    # Check if user has permission
    if not inter.user.guild_permissions.administrator and inter.user.id != inter.guild.owner_id:
        return await inter.response.send_message("You need Administrator permission or be the owner to use this command.", ephemeral=True)
    
    try:
        # Convert server ID to integer
        guild_id = int(server_id)
        
        # Check if bot is in the specified server
        guild = bot.get_guild(guild_id)
        if not guild:
            return await inter.response.send_message(f"I couldn't find a server with ID {server_id}. Make sure I'm in that server.", ephemeral=True)
        
        # Check if the bot has permission to transfer ownership
        if guild.owner_id != bot.user.id:
            return await inter.response.send_message(f"I can't transfer ownership because I'm not the owner of {guild.name}.", ephemeral=True)
        
        await inter.response.defer(ephemeral=True, thinking=True)
        
        # Make sure the target user is in the server
        member = guild.get_member(new_owner.id)
        if not member:
            return await inter.followup.send(f"{new_owner.name} must be in the server {guild.name} to receive ownership.", ephemeral=True)
        
        # Transfer ownership
        try:
            await guild.edit(owner=member)
            await inter.followup.send(f"✅ Successfully transferred ownership of **{guild.name}** to **{member.name}**!", ephemeral=True)
        except discord.Forbidden:
            await inter.followup.send("I don't have permission to transfer ownership.", ephemeral=True)
        except discord.HTTPException as e:
            await inter.followup.send(f"Failed to transfer ownership: {str(e)}", ephemeral=True)
            
    except ValueError:
        await inter.followup.send("Invalid server ID. Please provide a valid numeric ID.", ephemeral=True)
    except Exception as e:
        await inter.followup.send(f"An error occurred: {str(e)}", ephemeral=True)

# Add moderation commands
@bot.tree.command(name="kick", description="Kick a member from the server")
@app_commands.describe(
    member="The member to kick",
    reason="Reason for the kick"
)
async def kick_member(inter: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
    # Check permissions
    if not inter.user.guild_permissions.kick_members:
        return await inter.response.send_message("You don't have permission to kick members.", ephemeral=True)
    
    if not inter.guild.me.guild_permissions.kick_members:
        return await inter.response.send_message("I don't have permission to kick members.", ephemeral=True)
    
    # Can't kick yourself or the bot
    if member == inter.user:
        return await inter.response.send_message("You cannot kick yourself.", ephemeral=True)
    
    if member == inter.guild.me:
        return await inter.response.send_message("I cannot kick myself.", ephemeral=True)
    
    # Check role hierarchy
    if member.top_role >= inter.user.top_role and inter.user != inter.guild.owner:
        return await inter.response.send_message("You cannot kick this member due to role hierarchy.", ephemeral=True)
    
    if member.top_role >= inter.guild.me.top_role:
        return await inter.response.send_message("I cannot kick this member due to role hierarchy.", ephemeral=True)
    
    try:
        await member.kick(reason=f"Kicked by {inter.user}: {reason}")
        await inter.response.send_message(f"✅ **{member}** has been kicked.\n**Reason:** {reason}", ephemeral=True)
    except discord.Forbidden:
        await inter.response.send_message("I don't have permission to kick this member.", ephemeral=True)
    except discord.HTTPException as e:
        await inter.response.send_message(f"Failed to kick member: {str(e)}", ephemeral=True)

@bot.tree.command(name="ban", description="Ban a member from the server")
@app_commands.describe(
    member="The member to ban",
    reason="Reason for the ban",
    delete_messages="How many days of messages to delete (0-7)"
)
async def ban_member(inter: discord.Interaction, member: discord.Member, reason: str = "No reason provided", delete_messages: int = 0):
    # Check permissions
    if not inter.user.guild_permissions.ban_members:
        return await inter.response.send_message("You don't have permission to ban members.", ephemeral=True)
    
    if not inter.guild.me.guild_permissions.ban_members:
        return await inter.response.send_message("I don't have permission to ban members.", ephemeral=True)
    
    # Validate delete_messages parameter
    if delete_messages < 0 or delete_messages > 7:
        return await inter.response.send_message("Delete messages days must be between 0 and 7.", ephemeral=True)
    
    # Can't ban yourself or the bot
    if member == inter.user:
        return await inter.response.send_message("You cannot ban yourself.", ephemeral=True)
    
    if member == inter.guild.me:
        return await inter.response.send_message("I cannot ban myself.", ephemeral=True)
    
    # Check role hierarchy
    if member.top_role >= inter.user.top_role and inter.user != inter.guild.owner:
        return await inter.response.send_message("You cannot ban this member due to role hierarchy.", ephemeral=True)
    
    if member.top_role >= inter.guild.me.top_role:
        return await inter.response.send_message("I cannot ban this member due to role hierarchy.", ephemeral=True)
    
    try:
        await member.ban(reason=f"Banned by {inter.user}: {reason}", delete_message_days=delete_messages)
        await inter.response.send_message(f"✅ **{member}** has been banned.\n**Reason:** {reason}", ephemeral=True)
    except discord.Forbidden:
        await inter.response.send_message("I don't have permission to ban this member.", ephemeral=True)
    except discord.HTTPException as e:
        await inter.response.send_message(f"Failed to ban member: {str(e)}", ephemeral=True)

@bot.tree.command(name="timeout", description="Timeout a member")
@app_commands.describe(
    member="The member to timeout",
    duration="Duration in minutes",
    reason="Reason for the timeout"
)
async def timeout_member(inter: discord.Interaction, member: discord.Member, duration: int, reason: str = "No reason provided"):
    # Check permissions
    if not inter.user.guild_permissions.moderate_members:
        return await inter.response.send_message("You don't have permission to timeout members.", ephemeral=True)
    
    if not inter.guild.me.guild_permissions.moderate_members:
        return await inter.response.send_message("I don't have permission to timeout members.", ephemeral=True)
    
    # Validate duration
    if duration < 1 or duration > 40320:  # Max 28 days
        return await inter.response.send_message("Duration must be between 1 minute and 28 days (40320 minutes).", ephemeral=True)
    
    # Can't timeout yourself or the bot
    if member == inter.user:
        return await inter.response.send_message("You cannot timeout yourself.", ephemeral=True)
    
    if member == inter.guild.me:
        return await inter.response.send_message("I cannot timeout myself.", ephemeral=True)
    
    # Check role hierarchy
    if member.top_role >= inter.user.top_role and inter.user != inter.guild.owner:
        return await inter.response.send_message("You cannot timeout this member due to role hierarchy.", ephemeral=True)
    
    if member.top_role >= inter.guild.me.top_role:
        return await inter.response.send_message("I cannot timeout this member due to role hierarchy.", ephemeral=True)
    
    try:
        timeout_until = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=duration)
        await member.timeout(timeout_until, reason=f"Timed out by {inter.user}: {reason}")
        
        # Format duration
        if duration < 60:
            duration_str = f"{duration} minute(s)"
        elif duration < 1440:
            hours = duration // 60
            minutes = duration % 60
            duration_str = f"{hours} hour(s)"
            if minutes > 0:
                duration_str += f" {minutes} minute(s)"
        else:
            days = duration // 1440
            hours = (duration % 1440) // 60
            duration_str = f"{days} day(s)"
            if hours > 0:
                duration_str += f" {hours} hour(s)"
        
        await inter.response.send_message(f"✅ **{member}** has been timed out for {duration_str}.\n**Reason:** {reason}", ephemeral=True)
    except discord.Forbidden:
        await inter.response.send_message("I don't have permission to timeout this member.", ephemeral=True)
    except discord.HTTPException as e:
        await inter.response.send_message(f"Failed to timeout member: {str(e)}", ephemeral=True)

@bot.tree.command(name="untimeout", description="Remove timeout from a member")
@app_commands.describe(
    member="The member to remove timeout from",
    reason="Reason for removing the timeout"
)
async def untimeout_member(inter: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
    # Check permissions
    if not inter.user.guild_permissions.moderate_members:
        return await inter.response.send_message("You don't have permission to manage timeouts.", ephemeral=True)
    
    if not inter.guild.me.guild_permissions.moderate_members:
        return await inter.response.send_message("I don't have permission to manage timeouts.", ephemeral=True)
    
    # Check if member is actually timed out
    if not member.is_timed_out():
        return await inter.response.send_message("This member is not currently timed out.", ephemeral=True)
    
    try:
        await member.timeout(None, reason=f"Timeout removed by {inter.user}: {reason}")
        await inter.response.send_message(f"✅ Timeout removed from **{member}**.\n**Reason:** {reason}", ephemeral=True)
    except discord.Forbidden:
        await inter.response.send_message("I don't have permission to remove timeout from this member.", ephemeral=True)
    except discord.HTTPException as e:
        await inter.response.send_message(f"Failed to remove timeout: {str(e)}", ephemeral=True)

# Basic utility commands
@bot.tree.command(name="ping", description="Check bot latency")
async def ping(inter: discord.Interaction):
    latency = round(bot.latency * 1000)
    await inter.response.send_message(f"🏓 Pong! Bot latency: {latency}ms", ephemeral=True)

@bot.tree.command(name="serverinfo", description="Get information about the server")
async def serverinfo(inter: discord.Interaction):
    guild = inter.guild
    if not guild:
        return await inter.response.send_message("This command can only be used in servers.", ephemeral=True)
    
    embed = discord.Embed(
        title=f"{guild.name}",
        description="Server Information",
        color=discord.Color.blue()
    )
    
    embed.add_field(name="Server ID", value=guild.id, inline=True)
    embed.add_field(name="Owner", value=guild.owner.mention if guild.owner else "Unknown", inline=True)
    embed.add_field(name="Members", value=guild.member_count, inline=True)
    embed.add_field(name="Created", value=guild.created_at.strftime("%Y-%m-%d"), inline=True)
    embed.add_field(name="Channels", value=len(guild.channels), inline=True)
    embed.add_field(name="Roles", value=len(guild.roles), inline=True)
    
    if guild.icon:
        embed.set_thumbnail(url=guild.icon.url)
    
    await inter.response.send_message(embed=embed, ephemeral=True)

# Run the bot if this file is executed directly
if __name__ == "__main__":
    if TOKEN:
        bot.run(TOKEN)
    else:
        print("Error: DISCORD_TOKEN not found in environment variables")
