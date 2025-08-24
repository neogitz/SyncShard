"""
Permission management system for Discord bot.
This file contains the permission definitions, role creation, and permission assignment functionality.
"""
import asyncio
import datetime
import discord
from discord import app_commands
from discord.ext import commands
import json
import os
import uuid

# Define permission codes with unique IDs
PERMISSIONS = {
    "ADMINISTRATOR": {"id": "ADMIN-001", "description": "Full access to all commands and features"},
    "KICK_MEMBERS": {"id": "MOD-001", "description": "Ability to kick members from the server"},
    "BAN_MEMBERS": {"id": "MOD-002", "description": "Ability to ban members from the server"},
    "MANAGE_MESSAGES": {"id": "MOD-003", "description": "Ability to delete messages and manage channels"},
    "MANAGE_ROLES": {"id": "MOD-004", "description": "Ability to create and manage roles"},
    "MANAGE_CHANNELS": {"id": "MOD-005", "description": "Ability to create and manage channels"},
    "MANAGE_SERVER": {"id": "ADMIN-002", "description": "Ability to change server settings"},
    "MUTE_MEMBERS": {"id": "MOD-006", "description": "Ability to mute members in voice and text channels"},
    "MOVE_MEMBERS": {"id": "MOD-007", "description": "Ability to move members between voice channels"},
    "VIEW_AUDIT_LOG": {"id": "MOD-008", "description": "Ability to view the server audit log"},
    "CLONE_SERVER": {"id": "UTIL-001", "description": "Ability to use server cloning features"},
    "TRANSFER_OWNERSHIP": {"id": "UTIL-002", "description": "Ability to transfer server ownership"},
    "ANNOUNCE": {"id": "UTIL-003", "description": "Ability to make server announcements"},
    "MANAGE_EMOJIS": {"id": "UTIL-004", "description": "Ability to add and remove server emojis"},
    "CREATE_INSTANT_INVITE": {"id": "MEMBER-001", "description": "Ability to create server invites"},
    "CHANGE_NICKNAME": {"id": "MEMBER-002", "description": "Ability to change own nickname"},
    "MANAGE_NICKNAMES": {"id": "MOD-009", "description": "Ability to change other members' nicknames"},
    "MANAGE_WEBHOOKS": {"id": "ADMIN-003", "description": "Ability to create and manage webhooks"},
    "MANAGE_EMOJIS_AND_STICKERS": {"id": "UTIL-005", "description": "Ability to manage emojis and stickers"},
    "VIEW_CHANNEL": {"id": "MEMBER-003", "description": "Ability to view channels"},
    "SEND_MESSAGES": {"id": "MEMBER-004", "description": "Ability to send messages in text channels"},
    "EMBED_LINKS": {"id": "MEMBER-005", "description": "Ability to embed links in messages"},
    "ATTACH_FILES": {"id": "MEMBER-006", "description": "Ability to attach files to messages"},
    "ADD_REACTIONS": {"id": "MEMBER-007", "description": "Ability to add reactions to messages"},
    "USE_EXTERNAL_EMOJIS": {"id": "MEMBER-008", "description": "Ability to use emojis from other servers"},
    "MENTION_EVERYONE": {"id": "MOD-010", "description": "Ability to mention @everyone and @here"},
    "MANAGE_EVENTS": {"id": "UTIL-006", "description": "Ability to create and manage server events"},
    "MODERATE_MEMBERS": {"id": "MOD-011", "description": "Ability to timeout or mute members"},
}

# Permission categories for easier display
PERMISSION_CATEGORIES = {
    "ADMIN": "Administrative Permissions",
    "MOD": "Moderation Permissions",
    "UTIL": "Utility Permissions",
    "MEMBER": "Member Permissions"
}

# File to store temporary permissions
TEMP_PERMISSIONS_FILE = "temp_permissions.json"

def get_perm_by_id(perm_id):
    """Get permission name by ID."""
    for perm_name, perm_data in PERMISSIONS.items():
        if perm_data["id"] == perm_id:
            return perm_name
    return None

def save_temp_permissions(temp_permissions):
    """Save temporary permissions to a file."""
    with open(TEMP_PERMISSIONS_FILE, 'w') as f:
        json.dump(temp_permissions, f, indent=2)

def load_temp_permissions():
    """Load temporary permissions from a file."""
    if not os.path.exists(TEMP_PERMISSIONS_FILE):
        return {}
    
    try:
        with open(TEMP_PERMISSIONS_FILE, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return {}

async def check_temp_permissions():
    """Check and remove expired temporary permissions."""
    temp_permissions = load_temp_permissions()
    current_time = datetime.datetime.now().timestamp()
    
    updated = False
    for guild_id in list(temp_permissions.keys()):
        for user_id in list(temp_permissions.get(guild_id, {}).keys()):
            user_perms = temp_permissions[guild_id][user_id]
            for perm_id in list(user_perms.keys()):
                if user_perms[perm_id] < current_time and user_perms[perm_id] != -1:
                    # Permission expired
                    del temp_permissions[guild_id][user_id][perm_id]
                    updated = True
            
            # Clean up empty user entries
            if not temp_permissions[guild_id][user_id]:
                del temp_permissions[guild_id][user_id]
                updated = True
        
        # Clean up empty guild entries
        if not temp_permissions[guild_id]:
            del temp_permissions[guild_id]
            updated = True
    
    if updated:
        save_temp_permissions(temp_permissions)

def has_permission(guild_id, user_id, permission_id):
    """Check if a user has a specific permission."""
    temp_permissions = load_temp_permissions()
    
    # Check temporary permissions
    guild_perms = temp_permissions.get(str(guild_id), {})
    user_perms = guild_perms.get(str(user_id), {})
    
    if permission_id in user_perms:
        # Check if permission is permanent or not expired
        expiry = user_perms[permission_id]
        if expiry == -1 or expiry > datetime.datetime.now().timestamp():
            return True
    
    return False

def setup_permission_commands(bot):
    """Set up all permission-related commands for the bot."""
    
    @bot.tree.command(name="list_permissions", description="List all available permissions with their IDs")
    async def list_permissions(inter: discord.Interaction):
        # Check if user has permission to view this
        if not inter.user.guild_permissions.administrator:
            return await inter.response.send_message("You need Administrator permission to use this command.", ephemeral=True)
        
        # Create embed for each category
        embeds = []
        
        for category_prefix, category_name in PERMISSION_CATEGORIES.items():
            embed = discord.Embed(
                title=f"{category_name}",
                color=discord.Color.blue()
            )
            
            # Add permissions for this category
            for perm_name, perm_data in sorted(PERMISSIONS.items()):
                if perm_data["id"].startswith(category_prefix):
                    embed.add_field(
                        name=f"{perm_data['id']} - {perm_name}",
                        value=perm_data["description"],
                        inline=False
                    )
            
            if len(embed.fields) > 0:
                embeds.append(embed)
        
        # Add footer to the last embed
        if embeds:
            embeds[-1].set_footer(text="Use these IDs with the /grant_permission command")
        
        # Send embeds
        await inter.response.send_message("Here are all available permissions:", ephemeral=True)
        for embed in embeds:
            await inter.followup.send(embed=embed, ephemeral=True)
    
    @bot.tree.command(name="create_permission_roles", description="Create roles for each permission")
    @app_commands.describe(
        prefix="Prefix for the role names (e.g., 'Perm: ')"
    )
    async def create_permission_roles(inter: discord.Interaction, prefix: str = "Perm: "):
        # Check if user has permission
        if not inter.user.guild_permissions.administrator:
            return await inter.response.send_message("You need Administrator permission to use this command.", ephemeral=True)
        
        # Check if bot has permission
        if not inter.guild.me.guild_permissions.manage_roles:
            return await inter.response.send_message("I don't have permission to manage roles.", ephemeral=True)
        
        await inter.response.defer(ephemeral=True, thinking=True)
        
        # Create a role for each permission
        created_roles = []
        existing_roles = []
        
        for perm_name, perm_data in PERMISSIONS.items():
            role_name = f"{prefix}{perm_data['id']} - {perm_name}"
            
            # Check if role already exists
            if discord.utils.get(inter.guild.roles, name=role_name):
                existing_roles.append(role_name)
                continue
            
            # Create role
            try:
                role = await inter.guild.create_role(
                    name=role_name,
                    reason=f"Permission role for {perm_data['id']} created by {inter.user}"
                )
                created_roles.append(role.name)
            except discord.Forbidden:
                await inter.followup.send("I don't have permission to create roles.", ephemeral=True)
                break
            except discord.HTTPException:
                await inter.followup.send(f"Failed to create role for {perm_name}.", ephemeral=True)
        
        # Send summary
        message = ""
        if created_roles:
            message += f"✅ Created {len(created_roles)} permission roles.\n"
        if existing_roles:
            message += f"ℹ️ {len(existing_roles)} roles already existed and were skipped."
        
        if not message:
            message = "No roles were created."
        
        await inter.followup.send(message, ephemeral=True)
    
    @bot.tree.command(name="grant_permission", description="Grant a permission to a user")
    @app_commands.describe(
        user="The user to grant permission to",
        permission_id="The ID of the permission (use /list_permissions to see IDs)",
        mode="Whether to grant permanently or temporarily",
        duration="Duration in minutes (only for temporary permissions)"
    )
    @app_commands.choices(mode=[
        app_commands.Choice(name="Permanent", value="perm"),
        app_commands.Choice(name="Temporary", value="temp")
    ])
    async def grant_permission(
        inter: discord.Interaction, 
        user: discord.Member, 
        permission_id: str,
        mode: app_commands.Choice[str],
        duration: int = 60
    ):
        # Check if user has permission
        if not inter.user.guild_permissions.administrator:
            return await inter.response.send_message("You need Administrator permission to use this command.", ephemeral=True)
        
        # Check if permission ID is valid
        perm_name = get_perm_by_id(permission_id)
        if not perm_name:
            return await inter.response.send_message(f"Invalid permission ID: {permission_id}. Use /list_permissions to see valid IDs.", ephemeral=True)
        
        # Process temporary permission
        temp_permissions = load_temp_permissions()
        guild_id = str(inter.guild.id)
        user_id = str(user.id)
        
        # Initialize nested dictionaries if they don't exist
        if guild_id not in temp_permissions:
            temp_permissions[guild_id] = {}
        if user_id not in temp_permissions[guild_id]:
            temp_permissions[guild_id][user_id] = {}
        
        # Set permission expiry
        if mode.value == "perm":
            # Permanent permission (-1 means no expiry)
            temp_permissions[guild_id][user_id][permission_id] = -1
            await inter.response.send_message(f"✅ Permanently granted permission `{permission_id}` ({perm_name}) to {user.mention}.", ephemeral=True)
        else:
            # Temporary permission
            if duration < 1:
                return await inter.response.send_message("Duration must be at least 1 minute.", ephemeral=True)
            
            expiry_time = datetime.datetime.now() + datetime.timedelta(minutes=duration)
            temp_permissions[guild_id][user_id][permission_id] = expiry_time.timestamp()
            
            # Format duration string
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
            
            await inter.response.send_message(f"✅ Temporarily granted permission `{permission_id}` ({perm_name}) to {user.mention} for {duration_str}.", ephemeral=True)
        
        # Save updated permissions
        save_temp_permissions(temp_permissions)
    
    @bot.tree.command(name="revoke_permission", description="Revoke a permission from a user")
    @app_commands.describe(
        user="The user to revoke permission from",
        permission_id="The ID of the permission to revoke"
    )
    async def revoke_permission(inter: discord.Interaction, user: discord.Member, permission_id: str):
        # Check if user has permission
        if not inter.user.guild_permissions.administrator:
            return await inter.response.send_message("You need Administrator permission to use this command.", ephemeral=True)
        
        # Check if permission ID is valid
        perm_name = get_perm_by_id(permission_id)
        if not perm_name:
            return await inter.response.send_message(f"Invalid permission ID: {permission_id}. Use /list_permissions to see valid IDs.", ephemeral=True)
        
        temp_permissions = load_temp_permissions()
        guild_id = str(inter.guild.id)
        user_id = str(user.id)
        
        # Check if user has this permission
        if guild_id not in temp_permissions or user_id not in temp_permissions[guild_id] or permission_id not in temp_permissions[guild_id][user_id]:
            return await inter.response.send_message(f"{user.mention} doesn't have permission `{permission_id}` ({perm_name}).", ephemeral=True)
        
        # Remove permission
        del temp_permissions[guild_id][user_id][permission_id]
        
        # Clean up empty entries
        if not temp_permissions[guild_id][user_id]:
            del temp_permissions[guild_id][user_id]
        if not temp_permissions[guild_id]:
            del temp_permissions[guild_id]
        
        save_temp_permissions(temp_permissions)
        await inter.response.send_message(f"✅ Revoked permission `{permission_id}` ({perm_name}) from {user.mention}.", ephemeral=True)
    
    @bot.tree.command(name="list_user_permissions", description="List permissions for a specific user")
    @app_commands.describe(user="The user to check permissions for")
    async def list_user_permissions(inter: discord.Interaction, user: discord.Member):
        # Check if user has permission
        if not inter.user.guild_permissions.administrator:
            return await inter.response.send_message("You need Administrator permission to use this command.", ephemeral=True)
        
        temp_permissions = load_temp_permissions()
        guild_id = str(inter.guild.id)
        user_id = str(user.id)
        
        user_perms = temp_permissions.get(guild_id, {}).get(user_id, {})
        
        if not user_perms:
            return await inter.response.send_message(f"{user.mention} has no custom permissions.", ephemeral=True)
        
        embed = discord.Embed(
            title=f"Permissions for {user.display_name}",
            color=discord.Color.green()
        )
        
        current_time = datetime.datetime.now().timestamp()
        
        for perm_id, expiry in user_perms.items():
            perm_name = get_perm_by_id(perm_id)
            if perm_name:
                if expiry == -1:
                    status = "Permanent"
                elif expiry > current_time:
                    remaining = expiry - current_time
                    if remaining < 3600:  # Less than 1 hour
                        status = f"Expires in {int(remaining // 60)} minutes"
                    elif remaining < 86400:  # Less than 1 day
                        status = f"Expires in {int(remaining // 3600)} hours"
                    else:
                        status = f"Expires in {int(remaining // 86400)} days"
                else:
                    status = "Expired"
                
                embed.add_field(
                    name=f"{perm_id} - {perm_name}",
                    value=status,
                    inline=False
                )
        
        await inter.response.send_message(embed=embed, ephemeral=True)
