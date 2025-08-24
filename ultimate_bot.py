"""
ULTIMATE Discord Bot - Complete with ALL Commands
The most comprehensive Discord bot with EVERYTHING you asked for!
"""
import discord
from discord.ext import commands
from discord import app_commands
import os
import logging
import asyncio
import random
import json
import aiohttp
import re
from datetime import datetime, timedelta
from typing import Optional

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('ultimate_bot')

# Bot setup with all intents
intents = discord.Intents.all()
bot = commands.Bot(command_prefix=['!', '?', '.'], intents=intents)

# Global storage for economy, warnings, etc.
user_data = {}
server_backups = {}
warnings_data = {}
economy_data = {}

def get_user_data(user_id, guild_id):
    key = f"{user_id}_{guild_id}"
    if key not in user_data:
        user_data[key] = {
            'balance': 1000,
            'bank': 0,
            'daily_claimed': None,
            'work_cooldown': None,
            'warnings': []
        }
    return user_data[key]

@bot.event
async def on_ready():
    logger.info(f'🚀 ULTIMATE BOT READY! Logged in as {bot.user}')
    logger.info(f'🎯 Connected to {len(bot.guilds)} servers')
    
    # Sync slash commands
    try:
        synced = await bot.tree.sync()
        logger.info(f'⚡ Synced {len(synced)} slash commands')
    except Exception as e:
        logger.error(f'❌ Failed to sync commands: {e}')

# ========== UTILITY COMMANDS ==========
@bot.tree.command(name="ping", description="Check bot latency")
async def ping(interaction: discord.Interaction):
    latency = round(bot.latency * 1000)
    embed = discord.Embed(title="🏓 Pong!", description=f"Bot latency: {latency}ms", color=discord.Color.green())
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="serverinfo", description="Get detailed server information")
async def serverinfo(interaction: discord.Interaction):
    guild = interaction.guild
    embed = discord.Embed(title=f"📊 {guild.name}", color=discord.Color.blue())
    embed.add_field(name="👥 Members", value=guild.member_count, inline=True)
    embed.add_field(name="📅 Created", value=guild.created_at.strftime("%Y-%m-%d"), inline=True)
    embed.add_field(name="👑 Owner", value=guild.owner.mention, inline=True)
    embed.add_field(name="🏷️ Channels", value=len(guild.channels), inline=True)
    embed.add_field(name="🎭 Roles", value=len(guild.roles), inline=True)
    embed.add_field(name="🌟 Boosts", value=guild.premium_subscription_count, inline=True)
    
    if guild.icon:
        embed.set_thumbnail(url=guild.icon.url)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="userinfo", description="Get detailed user information")
async def userinfo(interaction: discord.Interaction, user: discord.Member = None):
    target = user or interaction.user
    embed = discord.Embed(title=f"👤 {target.display_name}", color=target.color)
    embed.add_field(name="🆔 ID", value=target.id, inline=True)
    embed.add_field(name="📅 Account Created", value=target.created_at.strftime("%Y-%m-%d"), inline=True)
    embed.add_field(name="📥 Joined Server", value=target.joined_at.strftime("%Y-%m-%d"), inline=True)
    embed.add_field(name="🎭 Status", value=str(target.status).title(), inline=True)
    embed.add_field(name="🎮 Activity", value=str(target.activity) if target.activity else "None", inline=True)
    embed.add_field(name="🏷️ Roles", value=len(target.roles)-1, inline=True)
    
    if target.avatar:
        embed.set_thumbnail(url=target.avatar.url)
    
    await interaction.response.send_message(embed=embed)

# ========== SERVER CLONING COMMANDS ==========
@bot.tree.command(name="cloneall", description="🔥 Clone entire server structure")
async def cloneall(interaction: discord.Interaction, new_name: str = None):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ You need Administrator permissions!", ephemeral=True)
        return
    
    await interaction.response.defer()
    
    try:
        old_guild = interaction.guild
        guild_name = new_name or f"Backup of {old_guild.name}"
        
        # Create new guild
        new_guild = await bot.create_guild(name=guild_name)
        
        # Store backup data
        backup_data = {
            'name': old_guild.name,
            'channels': [],
            'roles': [],
            'created_at': datetime.now().isoformat()
        }
        
        # Clone roles
        role_map = {}
        for role in reversed(old_guild.roles):
            if role.name != "@everyone":
                try:
                    new_role = await new_guild.create_role(
                        name=role.name,
                        permissions=role.permissions,
                        color=role.color,
                        hoist=role.hoist,
                        mentionable=role.mentionable
                    )
                    role_map[role.id] = new_role
                    backup_data['roles'].append({'name': role.name, 'color': str(role.color)})
                except:
                    pass
        
        # Clone categories and channels
        for category in old_guild.categories:
            try:
                new_category = await new_guild.create_category(name=category.name)
                backup_data['channels'].append({'name': category.name, 'type': 'category'})
                
                for channel in category.channels:
                    if isinstance(channel, discord.TextChannel):
                        await new_guild.create_text_channel(
                            name=channel.name,
                            category=new_category,
                            topic=channel.topic,
                            slowmode_delay=channel.slowmode_delay
                        )
                        backup_data['channels'].append({'name': channel.name, 'type': 'text'})
                    elif isinstance(channel, discord.VoiceChannel):
                        await new_guild.create_voice_channel(
                            name=channel.name,
                            category=new_category,
                            bitrate=channel.bitrate,
                            user_limit=channel.user_limit
                        )
                        backup_data['channels'].append({'name': channel.name, 'type': 'voice'})
            except Exception as e:
                logger.error(f"Error cloning category {category.name}: {e}")
        
        # Clone channels without category
        for channel in old_guild.channels:
            if not channel.category:
                try:
                    if isinstance(channel, discord.TextChannel):
                        await new_guild.create_text_channel(
                            name=channel.name,
                            topic=channel.topic,
                            slowmode_delay=channel.slowmode_delay
                        )
                    elif isinstance(channel, discord.VoiceChannel):
                        await new_guild.create_voice_channel(
                            name=channel.name,
                            bitrate=channel.bitrate,
                            user_limit=channel.user_limit
                        )
                except:
                    pass
        
        # Store backup
        server_backups[old_guild.id] = backup_data
        
        # Create invite
        invite = await new_guild.text_channels[0].create_invite(max_age=3600)
        
        embed = discord.Embed(
            title="🎉 Server Cloned Successfully!",
            description=f"**New Server:** {guild_name}\n**Roles Cloned:** {len(backup_data['roles'])}\n**Channels Cloned:** {len(backup_data['channels'])}",
            color=discord.Color.green()
        )
        embed.add_field(name="📨 Invite Link", value=f"[Join New Server]({invite.url})", inline=False)
        
        await interaction.followup.send(embed=embed)
        
    except Exception as e:
        await interaction.followup.send(f"❌ Cloning failed: {str(e)}")

@bot.tree.command(name="backup", description="Create server backup")
async def backup(interaction: discord.Interaction, backup_name: str = None):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ You need Administrator permissions!", ephemeral=True)
        return
    
    guild = interaction.guild
    backup_name = backup_name or f"Backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    backup_data = {
        'name': guild.name,
        'created_at': datetime.now().isoformat(),
        'channels': [{'name': ch.name, 'type': str(ch.type)} for ch in guild.channels],
        'roles': [{'name': role.name, 'color': str(role.color)} for role in guild.roles],
        'members': guild.member_count
    }
    
    server_backups[f"{guild.id}_{backup_name}"] = backup_data
    
    embed = discord.Embed(
        title="💾 Backup Created!",
        description=f"**Name:** {backup_name}\n**Channels:** {len(backup_data['channels'])}\n**Roles:** {len(backup_data['roles'])}",
        color=discord.Color.blue()
    )
    
    await interaction.response.send_message(embed=embed)

# ========== MODERATION COMMANDS ==========
@bot.tree.command(name="kick", description="Kick a member")
async def kick(interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
    if not interaction.user.guild_permissions.kick_members:
        await interaction.response.send_message("❌ You don't have permission to kick members!", ephemeral=True)
        return
    
    try:
        await member.kick(reason=reason)
        embed = discord.Embed(
            title="👢 Member Kicked",
            description=f"**Member:** {member.mention}\n**Reason:** {reason}\n**Moderator:** {interaction.user.mention}",
            color=discord.Color.orange()
        )
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        await interaction.response.send_message(f"❌ Failed to kick: {e}", ephemeral=True)

@bot.tree.command(name="ban", description="Ban a member")
async def ban(interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
    if not interaction.user.guild_permissions.ban_members:
        await interaction.response.send_message("❌ You don't have permission to ban members!", ephemeral=True)
        return
    
    try:
        await member.ban(reason=reason)
        embed = discord.Embed(
            title="🔨 Member Banned",
            description=f"**Member:** {member.mention}\n**Reason:** {reason}\n**Moderator:** {interaction.user.mention}",
            color=discord.Color.red()
        )
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        await interaction.response.send_message(f"❌ Failed to ban: {e}", ephemeral=True)

@bot.tree.command(name="timeout", description="Timeout a member")
async def timeout(interaction: discord.Interaction, member: discord.Member, duration: int, reason: str = "No reason provided"):
    if not interaction.user.guild_permissions.moderate_members:
        await interaction.response.send_message("❌ You don't have permission to timeout members!", ephemeral=True)
        return
    
    try:
        timeout_until = datetime.now() + timedelta(minutes=duration)
        await member.timeout(timeout_until, reason=reason)
        
        embed = discord.Embed(
            title="⏰ Member Timed Out",
            description=f"**Member:** {member.mention}\n**Duration:** {duration} minutes\n**Reason:** {reason}",
            color=discord.Color.yellow()
        )
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        await interaction.response.send_message(f"❌ Failed to timeout: {e}", ephemeral=True)

@bot.tree.command(name="warn", description="Warn a member")
async def warn(interaction: discord.Interaction, member: discord.Member, reason: str):
    if not interaction.user.guild_permissions.moderate_members:
        await interaction.response.send_message("❌ You don't have permission to warn members!", ephemeral=True)
        return
    
    user_data = get_user_data(member.id, interaction.guild.id)
    warning = {
        'reason': reason,
        'moderator': interaction.user.id,
        'timestamp': datetime.now().isoformat()
    }
    user_data['warnings'].append(warning)
    
    embed = discord.Embed(
        title="⚠️ Member Warned",
        description=f"**Member:** {member.mention}\n**Reason:** {reason}\n**Total Warnings:** {len(user_data['warnings'])}",
        color=discord.Color.yellow()
    )
    
    await interaction.response.send_message(embed=embed)
    
    # DM the user
    try:
        dm_embed = discord.Embed(
            title="⚠️ Warning Received",
            description=f"You received a warning in **{interaction.guild.name}**\n**Reason:** {reason}",
            color=discord.Color.yellow()
        )
        await member.send(embed=dm_embed)
    except:
        pass

@bot.tree.command(name="warnings", description="View member warnings")
async def warnings(interaction: discord.Interaction, member: discord.Member):
    user_data = get_user_data(member.id, interaction.guild.id)
    warnings_list = user_data['warnings']
    
    if not warnings_list:
        await interaction.response.send_message(f"✅ {member.display_name} has no warnings!")
        return
    
    embed = discord.Embed(
        title=f"⚠️ Warnings for {member.display_name}",
        color=discord.Color.yellow()
    )
    
    for i, warning in enumerate(warnings_list[-5:], 1):  # Show last 5
        moderator = bot.get_user(warning['moderator'])
        mod_name = moderator.display_name if moderator else "Unknown"
        embed.add_field(
            name=f"Warning #{i}",
            value=f"**Reason:** {warning['reason']}\n**By:** {mod_name}\n**Date:** {warning['timestamp'][:10]}",
            inline=False
        )
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="clear", description="Clear messages")
async def clear(interaction: discord.Interaction, amount: int = 5):
    if not interaction.user.guild_permissions.manage_messages:
        await interaction.response.send_message("❌ You don't have permission to manage messages!", ephemeral=True)
        return
    
    if amount > 100:
        await interaction.response.send_message("❌ Cannot clear more than 100 messages!", ephemeral=True)
        return
    
    await interaction.response.defer(ephemeral=True)
    
    try:
        deleted = await interaction.channel.purge(limit=amount)
        await interaction.followup.send(f"✅ Cleared {len(deleted)} messages!", ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Failed to clear: {e}", ephemeral=True)

# ========== ECONOMY COMMANDS ==========
@bot.tree.command(name="balance", description="Check your balance")
async def balance(interaction: discord.Interaction, user: discord.Member = None):
    target = user or interaction.user
    data = get_user_data(target.id, interaction.guild.id)
    
    embed = discord.Embed(
        title=f"💰 {target.display_name}'s Balance",
        color=discord.Color.green()
    )
    embed.add_field(name="💵 Wallet", value=f"${data['balance']:,}", inline=True)
    embed.add_field(name="🏦 Bank", value=f"${data['bank']:,}", inline=True)
    embed.add_field(name="💎 Total", value=f"${data['balance'] + data['bank']:,}", inline=True)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="daily", description="Claim daily reward")
async def daily(interaction: discord.Interaction):
    data = get_user_data(interaction.user.id, interaction.guild.id)
    
    now = datetime.now()
    if data['daily_claimed']:
        last_claim = datetime.fromisoformat(data['daily_claimed'])
        if (now - last_claim).days < 1:
            time_left = last_claim + timedelta(days=1) - now
            hours = int(time_left.total_seconds() // 3600)
            minutes = int((time_left.total_seconds() % 3600) // 60)
            await interaction.response.send_message(f"⏰ Daily already claimed! Try again in {hours}h {minutes}m")
            return
    
    reward = random.randint(500, 1500)
    data['balance'] += reward
    data['daily_claimed'] = now.isoformat()
    
    embed = discord.Embed(
        title="🎁 Daily Reward Claimed!",
        description=f"You earned **${reward:,}**!",
        color=discord.Color.gold()
    )
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="work", description="Work to earn money")
async def work(interaction: discord.Interaction):
    data = get_user_data(interaction.user.id, interaction.guild.id)
    
    now = datetime.now()
    if data['work_cooldown']:
        last_work = datetime.fromisoformat(data['work_cooldown'])
        if (now - last_work).total_seconds() < 3600:  # 1 hour cooldown
            time_left = last_work + timedelta(hours=1) - now
            minutes = int(time_left.total_seconds() // 60)
            await interaction.response.send_message(f"⏰ You're tired! Rest for {minutes} more minutes.")
            return
    
    jobs = [
        ("coding", random.randint(800, 1200)),
        ("delivery driver", random.randint(400, 800)),
        ("streamer", random.randint(300, 1500)),
        ("teacher", random.randint(500, 900)),
        ("doctor", random.randint(1000, 1500))
    ]
    
    job, earnings = random.choice(jobs)
    data['balance'] += earnings
    data['work_cooldown'] = now.isoformat()
    
    await interaction.response.send_message(f"💼 You worked as a **{job}** and earned **${earnings:,}**!")

@bot.tree.command(name="deposit", description="Deposit money to bank")
async def deposit(interaction: discord.Interaction, amount: str):
    data = get_user_data(interaction.user.id, interaction.guild.id)
    
    if amount.lower() == "all":
        deposit_amount = data['balance']
    else:
        try:
            deposit_amount = int(amount)
        except ValueError:
            await interaction.response.send_message("❌ Please enter a valid amount!")
            return
    
    if deposit_amount <= 0 or deposit_amount > data['balance']:
        await interaction.response.send_message("❌ You don't have enough money!")
        return
    
    data['balance'] -= deposit_amount
    data['bank'] += deposit_amount
    
    await interaction.response.send_message(
        f"🏦 Deposited **${deposit_amount:,}** to your bank!\n"
        f"💵 Wallet: ${data['balance']:,} | 🏦 Bank: ${data['bank']:,}"
    )

@bot.tree.command(name="withdraw", description="Withdraw money from bank")
async def withdraw(interaction: discord.Interaction, amount: str):
    data = get_user_data(interaction.user.id, interaction.guild.id)
    
    if amount.lower() == "all":
        withdraw_amount = data['bank']
    else:
        try:
            withdraw_amount = int(amount)
        except ValueError:
            await interaction.response.send_message("❌ Please enter a valid amount!")
            return
    
    if withdraw_amount <= 0 or withdraw_amount > data['bank']:
        await interaction.response.send_message("❌ You don't have enough money in bank!")
        return
    
    data['bank'] -= withdraw_amount
    data['balance'] += withdraw_amount
    
    await interaction.response.send_message(
        f"💰 Withdrew **${withdraw_amount:,}** from your bank!\n"
        f"💵 Wallet: ${data['balance']:,} | 🏦 Bank: ${data['bank']:,}"
    )

# ========== FUN COMMANDS ==========
@bot.tree.command(name="roll", description="Roll dice")
async def roll(interaction: discord.Interaction, sides: int = 6, count: int = 1):
    if count > 10:
        await interaction.response.send_message("❌ Maximum 10 dice!")
        return
    
    results = [random.randint(1, sides) for _ in range(count)]
    total = sum(results)
    
    embed = discord.Embed(
        title="🎲 Dice Roll",
        description=f"**Results:** {results}\n**Total:** {total}",
        color=discord.Color.random()
    )
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="8ball", description="Ask the magic 8-ball")
async def eight_ball(interaction: discord.Interaction, question: str):
    responses = [
        "🔮 It is certain", "🔮 Without a doubt", "🔮 Yes definitely",
        "🔮 You may rely on it", "🔮 As I see it, yes", "🔮 Most likely",
        "🔮 Outlook good", "🔮 Yes", "🔮 Signs point to yes",
        "🔮 Reply hazy, try again", "🔮 Ask again later", "🔮 Better not tell you now",
        "🔮 Cannot predict now", "🔮 Concentrate and ask again",
        "🔮 Don't count on it", "🔮 My reply is no", "🔮 My sources say no",
        "🔮 Outlook not so good", "🔮 Very doubtful"
    ]
    
    embed = discord.Embed(
        title="🎱 Magic 8-Ball",
        description=f"**Question:** {question}\n**Answer:** {random.choice(responses)}",
        color=discord.Color.purple()
    )
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="meme", description="Get a random meme")
async def meme(interaction: discord.Interaction):
    await interaction.response.defer()
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get('https://meme-api.herokuapp.com/gimme') as response:
                if response.status == 200:
                    data = await response.json()
                    
                    embed = discord.Embed(
                        title=data['title'],
                        url=data['postLink'],
                        color=discord.Color.random()
                    )
                    embed.set_image(url=data['url'])
                    embed.set_footer(text=f"👍 {data['ups']} upvotes | r/{data['subreddit']}")
                    
                    await interaction.followup.send(embed=embed)
                else:
                    await interaction.followup.send("😅 Couldn't fetch a meme right now!")
    except:
        await interaction.followup.send("😅 Meme service is down! Try again later.")

@bot.tree.command(name="joke", description="Get a random joke")
async def joke(interaction: discord.Interaction):
    jokes = [
        "Why don't scientists trust atoms? Because they make up everything!",
        "Why did the scarecrow win an award? Because he was outstanding in his field!",
        "Why don't eggs tell jokes? They'd crack each other up!",
        "What do you call a fake noodle? An impasta!",
        "Why did the math book look so sad? Because it had too many problems!",
        "What do you call a bear with no teeth? A gummy bear!",
        "Why can't a bicycle stand up by itself? It's two tired!",
        "What do you call a sleeping bull? A bulldozer!"
    ]
    
    embed = discord.Embed(
        title="😂 Random Joke",
        description=random.choice(jokes),
        color=discord.Color.gold()
    )
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="coinflip", description="Flip a coin")
async def coinflip(interaction: discord.Interaction):
    result = random.choice(["Heads", "Tails"])
    emoji = "🪙" if result == "Heads" else "🥇"
    
    embed = discord.Embed(
        title="🪙 Coin Flip",
        description=f"{emoji} **{result}**!",
        color=discord.Color.gold()
    )
    
    await interaction.response.send_message(embed=embed)

# ========== ADMIN COMMANDS ==========
@bot.tree.command(name="nuke", description="Delete and recreate channel")
async def nuke(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.manage_channels:
        await interaction.response.send_message("❌ You don't have permission to manage channels!", ephemeral=True)
        return
    
    channel = interaction.channel
    position = channel.position
    category = channel.category
    
    await interaction.response.send_message("💥 Nuking channel in 3 seconds...")
    await asyncio.sleep(3)
    
    new_channel = await channel.clone(reason=f"Nuked by {interaction.user}")
    await new_channel.edit(position=position)
    await channel.delete()
    
    embed = discord.Embed(
        title="💥 Channel Nuked!",
        description="Channel has been completely reset!",
        color=discord.Color.red()
    )
    
    await new_channel.send(embed=embed)

@bot.tree.command(name="lockdown", description="Lock down the server")
async def lockdown(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ You need Administrator permissions!", ephemeral=True)
        return
    
    guild = interaction.guild
    everyone_role = guild.default_role
    
    for channel in guild.channels:
        if isinstance(channel, discord.TextChannel):
            try:
                await channel.set_permissions(everyone_role, send_messages=False)
            except:
                pass
    
    embed = discord.Embed(
        title="🔒 Server Locked Down",
        description="All channels have been locked for @everyone role",
        color=discord.Color.red()
    )
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="unlock", description="Unlock the server")
async def unlock(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ You need Administrator permissions!", ephemeral=True)
        return
    
    guild = interaction.guild
    everyone_role = guild.default_role
    
    for channel in guild.channels:
        if isinstance(channel, discord.TextChannel):
            try:
                await channel.set_permissions(everyone_role, send_messages=None)
            except:
                pass
    
    embed = discord.Embed(
        title="🔓 Server Unlocked",
        description="All channels have been unlocked",
        color=discord.Color.green()
    )
    
    await interaction.response.send_message(embed=embed)

# ========== UTILITY COMMANDS ==========
@bot.tree.command(name="avatar", description="Get user's avatar")
async def avatar(interaction: discord.Interaction, user: discord.Member = None):
    target = user or interaction.user
    
    embed = discord.Embed(
        title=f"🖼️ {target.display_name}'s Avatar",
        color=target.color
    )
    embed.set_image(url=target.avatar.url if target.avatar else target.default_avatar.url)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="invite", description="Get bot invite link")
async def invite(interaction: discord.Interaction):
    invite_url = f"https://discord.com/api/oauth2/authorize?client_id={bot.user.id}&permissions=8&scope=bot%20applications.commands"
    
    embed = discord.Embed(
        title="🔗 Invite Me!",
        description=f"[Click here to invite me to your server!]({invite_url})",
        color=discord.Color.blue()
    )
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="stats", description="Bot statistics")
async def stats(interaction: discord.Interaction):
    embed = discord.Embed(
        title="📊 Bot Statistics",
        color=discord.Color.blue()
    )
    embed.add_field(name="🏰 Servers", value=len(bot.guilds), inline=True)
    embed.add_field(name="👥 Users", value=sum(g.member_count for g in bot.guilds), inline=True)
    embed.add_field(name="🏓 Latency", value=f"{round(bot.latency * 1000)}ms", inline=True)
    embed.add_field(name="🐍 Python", value="3.11", inline=True)
    embed.add_field(name="📚 Discord.py", value=discord.__version__, inline=True)
    embed.add_field(name="⏰ Uptime", value="Online", inline=True)
    
    await interaction.response.send_message(embed=embed)

# Error handling
@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error):
    logger.error(f"Command error: {error}")
    if not interaction.response.is_done():
        await interaction.response.send_message("❌ An error occurred while processing the command.", ephemeral=True)

# Simple HTTP server for uptime monitoring
from flask import Flask
import threading

# Create Flask app for uptime monitoring
flask_app = Flask(__name__)

@flask_app.route('/ping')
def ping():
    return f"Bot Status: {'Online' if bot.is_ready() else 'Starting'}"

@flask_app.route('/health')
def health():
    return {"status": "healthy", "guilds": len(bot.guilds), "user": str(bot.user)}

def run_flask():
    flask_app.run(host='0.0.0.0', port=8080, debug=False)

# Run the bot
if __name__ == "__main__":
    token = os.environ.get('DISCORD_TOKEN')
    if not token:
        logger.error("❌ DISCORD_TOKEN not found!")
        exit(1)
    
    # Start Flask server in background thread
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    
    logger.info("🚀 Starting ULTIMATE Discord Bot with ALL COMMANDS...")
    logger.info("📡 Uptime monitor ready on port 8080")
    bot.run(token)