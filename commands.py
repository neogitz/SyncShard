"""
Command definitions for the Discord bot.
This file contains all the commands that the bot can respond to.
"""
import discord
from discord.ext import commands
import logging
import random
import datetime
import asyncio

# Get logger
logger = logging.getLogger("discord_bot")

def setup_commands(bot):
    """
    Set up all commands for the bot.
    
    Args:
        bot: The Discord bot instance
    """
    
    @bot.command(name="ping", help="Check if the bot is responsive")
    async def ping(ctx):
        """Simple command to check if the bot is responsive."""
        latency = round(bot.latency * 1000)
        await ctx.send(f"Pong! Bot latency: {latency}ms")
    
    @bot.command(name="info", help="Get information about the bot")
    async def info(ctx):
        """Display information about the bot."""
        embed = discord.Embed(
            title="Bot Information",
            description="A Discord bot hosted on Replit",
            color=discord.Color.blue()
        )
        
        # Add bot stats
        embed.add_field(name="Servers", value=str(len(bot.guilds)), inline=True)
        embed.add_field(name="Python Version", value=discord.__version__, inline=True)
        embed.add_field(name="Created By", value="Your Name", inline=True)
        
        # Add uptime info
        embed.set_footer(text=f"Bot is running on Replit | Prefix: {bot.command_prefix}")
        
        await ctx.send(embed=embed)
    
    @bot.command(name="roll", help="Roll a dice (default: 1d6)")
    async def roll(ctx, dice: str = "1d6"):
        """
        Roll dice in NdN format.
        
        Args:
            dice (str): Dice in NdN format (e.g., 2d6 for two six-sided dice)
        """
        try:
            rolls, limit = map(int, dice.split('d'))
            if rolls > 100:
                await ctx.send("I can't roll that many dice!")
                return
            if limit > 1000:
                await ctx.send("Those dice have too many sides!")
                return
                
            results = [random.randint(1, limit) for _ in range(rolls)]
            total = sum(results)
            
            if len(results) == 1:
                await ctx.send(f"🎲 You rolled a {total}")
            else:
                await ctx.send(f"🎲 You rolled {dice}: {results} = {total}")
        except Exception as e:
            await ctx.send(f"Error: Format must be NdN (e.g., 2d6)")
            logger.error(f"Roll command error: {str(e)}")
    
    @bot.command(name="clear", help="Clear a specified number of messages")
    @commands.has_permissions(manage_messages=True)
    async def clear(ctx, amount: int = 5):
        """
        Clear a specified number of messages from the channel.
        
        Args:
            amount (int): Number of messages to delete (default: 5, max: 100)
        """
        if amount <= 0 or amount > 100:
            await ctx.send("Please provide a number between 1 and 100.")
            return
            
        await ctx.channel.purge(limit=amount + 1)  # +1 to include the command message
        confirmation = await ctx.send(f"✅ Cleared {amount} messages.")
        
        # Delete the confirmation message after 5 seconds
        await asyncio.sleep(5)
        await confirmation.delete()
    
    @bot.command(name="server", help="Get information about the server")
    async def server(ctx):
        """Display information about the current server."""
        guild = ctx.guild
        
        # Skip if command is used in DMs
        if guild is None:
            await ctx.send("This command can only be used in servers.")
            return
            
        # Create embed with server info
        embed = discord.Embed(
            title=f"{guild.name}",
            description=f"Server Information",
            color=discord.Color.green()
        )
        
        # Add server information
        embed.add_field(name="Server ID", value=guild.id, inline=True)
        embed.add_field(name="Owner", value=guild.owner.display_name, inline=True)
        embed.add_field(name="Members", value=guild.member_count, inline=True)
        embed.add_field(name="Created On", value=guild.created_at.strftime("%Y-%m-%d"), inline=True)
        embed.add_field(name="Channels", value=len(guild.channels), inline=True)
        embed.add_field(name="Roles", value=len(guild.roles), inline=True)
        
        # Set server icon if available
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        
        await ctx.send(embed=embed)
    
    logger.info("Commands have been set up")