# Discord Bot with Server Cloning & Permission Management

A comprehensive Discord bot with advanced features including server cloning, sophisticated permission management, moderation tools, and a web status dashboard. Designed for easy deployment on Replit.

## Features

### 🔄 Server Cloning
- Complete server duplication including channels, roles, permissions, emojis, and stickers
- Maintains channel hierarchy and permission overwrites
- Supports all channel types (text, voice, stage, forum)
- Preserves server settings and community features

### 🔐 Permission Management
- Temporary and permanent permission system
- 44 different permission types across 4 categories
- Role-based access control
- Automatic permission expiry checking
- Custom permission tracking independent of Discord roles

### 🛡️ Moderation Tools
- Kick, ban, timeout, and untimeout commands
- Proper permission and role hierarchy checks
- Detailed logging and audit trails
- Safety checks to prevent self-moderation

### 📊 Web Dashboard
- Real-time bot status monitoring
- Uptime tracking and health checks
- Command documentation
- Beautiful responsive UI

### 🎯 Utility Commands
- Server information display
- Bot latency checking
- Dice rolling system
- Message cleanup tools

## Quick Start

### 1. Setup on Replit

1. Import this repository to Replit
2. Add your Discord bot token to Secrets:
   - Key: `DISCORD_TOKEN`
   - Value: Your bot token from Discord Developer Portal

### 2. Discord Bot Setup

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application and bot
3. Copy the bot token to Replit Secrets
4. Enable necessary intents:
   - Server Members Intent
   - Message Content Intent
5. Generate invite link with these permissions:
   - Administrator (recommended for full functionality)
   - Or specific permissions as needed

### 3. Deploy

1. Click "Run" in Replit
2. Your bot will start automatically
3. The web dashboard will be available at your Replit URL
4. Invite the bot to your Discord server

## Commands

### Slash Commands

| Command | Description | Permissions Required |
|---------|-------------|---------------------|
| `/cloneall` | Clone the entire server | Manage Server |
| `/transfer_ownership` | Transfer server ownership | Administrator |
| `/kick` | Kick a member | Kick Members |
| `/ban` | Ban a member | Ban Members |
| `/timeout` | Timeout a member | Moderate Members |
| `/untimeout` | Remove timeout | Moderate Members |
| `/ping` | Check bot latency | None |
| `/serverinfo` | Get server information | None |

### Permission Commands

| Command | Description | Permissions Required |
|---------|-------------|---------------------|
| `/list_permissions` | Show all available permissions | Administrator |
| `/grant_permission` | Grant permissions to users | Administrator |
| `/revoke_permission` | Revoke permissions from users | Administrator |
| `/list_user_permissions` | Check user permissions | Administrator |
| `/create_permission_roles` | Create permission-based roles | Administrator |

### Text Commands (Legacy)

| Command | Description | Permissions Required |
|---------|-------------|---------------------|
| `!ping` | Check bot responsiveness | None |
| `!info` | Get bot information | None |
| `!roll [dice]` | Roll dice (e.g., 2d6) | None |
| `!clear [amount]` | Clear messages | Manage Messages |
| `!server` | Get server information | None |

## Permission System

The bot includes a sophisticated permission system with 44 different permissions across 4 categories:

### Administrative (ADMIN)
- Full server management capabilities
- Webhook management
- Advanced configuration

### Moderation (MOD)
- Member management (kick, ban, timeout)
- Message and role management
- Audit log access

### Utility (UTIL)
- Server cloning and ownership transfer
- Emoji and sticker management
- Event management

### Member (MEMBER)
- Basic communication permissions
- File and reaction management
- Nickname changes

## Configuration

### Environment Variables

Create a `.env` file or set these in Replit Secrets:

```env
DISCORD_TOKEN=your_discord_bot_token_here
COMMAND_PREFIX=!
SESSION_SECRET=your_session_secret_here
DEBUG=False
LOG_LEVEL=INFO
