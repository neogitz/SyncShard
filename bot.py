"""
Core Discord bot functionality.
This file contains the Discord bot setup and event handlers.
"""
import os
import asyncio
import discord
from discord.ext import commands
import logging
from config import get_config
from commands import setup_commands

# Get logger
logger = logging.getLogger("discord_bot")

# Configure intents
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

# Create bot instance with command prefix
bot = commands.Bot(command_prefix=get_config("COMMAND_PREFIX", "!"), intents=intents)

@bot.event
async def on_ready():
    """Called when the bot is ready and connected to Discord."""
    logger.info(f"Logged in as {bot.user.name} (ID: {bot.user.id})")
    logger.info(f"Connected to {len(bot.guilds)} guilds")
    
    # Set bot status
    await bot.change_presence(activity=discord.Activity(
        type=discord.ActivityType.listening, 
        name=f"{bot.command_prefix}help"
    ))
    
    logger.info("Bot is ready!")

@bot.event
async def on_guild_join(guild):
    """Called when the bot joins a new server."""
    logger.info(f"Joined new guild: {guild.name} (ID: {guild.id})")

@bot.event
async def on_command_error(ctx, error):
    """Global error handler for bot commands."""
    if isinstance(error, commands.CommandNotFound):
        await ctx.send(f"Command not found. Type `{bot.command_prefix}help` for a list of commands.")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"Missing required argument: {error.param.name}")
    elif isinstance(error, commands.BadArgument):
        await ctx.send(f"Bad argument: {str(error)}")
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("You don't have permission to use this command.")
    elif isinstance(error, commands.BotMissingPermissions):
        await ctx.send(f"I don't have the required permissions: {', '.join(error.missing_permissions)}")
    else:
        logger.error(f"Unhandled command error: {str(error)}")
        await ctx.send("An error occurred while processing the command.")

def run_bot():
    """Start the Discord bot with the token from environment variables."""
    token = get_config("DISCORD_TOKEN")
    
    if not token:
        logger.critical("No Discord token found. Please set the DISCORD_TOKEN environment variable.")
        return
    
    # Setup commands
    setup_commands(bot)
    
    # Run the bot
    try:
        bot.run(token)
    except discord.LoginFailure:
        logger.critical("Invalid Discord token. Please check your DISCORD_TOKEN environment variable.")
    except Exception as e:
        logger.critical(f"Failed to start bot: {str(e)}")