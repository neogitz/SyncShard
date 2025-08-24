"""
Database models for the ultimate Discord bot.
Complete data persistence for all bot features.
"""
from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, Text, BigInteger, JSON, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.sql import func
from sqlalchemy import ForeignKey
import os

Base = declarative_base()

# Database connection
DATABASE_URL = os.environ.get('DATABASE_URL')
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Guild(Base):
    """Discord guild/server information"""
    __tablename__ = "guilds"
    
    id = Column(BigInteger, primary_key=True)  # Discord guild ID
    name = Column(String(100), nullable=False)
    owner_id = Column(BigInteger, nullable=False)
    member_count = Column(Integer, default=0)
    settings = Column(JSON, default={})  # Custom guild settings
    prefix = Column(String(10), default="!")
    premium = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # Relationships
    permissions = relationship("UserPermission", back_populates="guild")
    moderation_logs = relationship("ModerationLog", back_populates="guild")
    warnings = relationship("Warning", back_populates="guild")
    auto_roles = relationship("AutoRole", back_populates="guild")
    welcomes = relationship("WelcomeMessage", back_populates="guild")

class User(Base):
    """Discord user information"""
    __tablename__ = "users"
    
    id = Column(BigInteger, primary_key=True)  # Discord user ID
    username = Column(String(50), nullable=False)
    discriminator = Column(String(4))
    avatar_url = Column(String(255))
    bot = Column(Boolean, default=False)
    premium = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    # User stats
    messages_sent = Column(Integer, default=0)
    commands_used = Column(Integer, default=0)
    last_seen = Column(DateTime)
    
    # Relationships
    permissions = relationship("UserPermission", back_populates="user")
    warnings = relationship("Warning", back_populates="user")
    economy = relationship("Economy", back_populates="user")

class UserPermission(Base):
    """Custom permission system"""
    __tablename__ = "user_permissions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    guild_id = Column(BigInteger, ForeignKey("guilds.id"), nullable=False)
    permission_id = Column(String(50), nullable=False)
    granted_by = Column(BigInteger, nullable=False)
    granted_at = Column(DateTime, server_default=func.now())
    expires_at = Column(DateTime)  # NULL for permanent
    
    # Relationships
    user = relationship("User", back_populates="permissions")
    guild = relationship("Guild", back_populates="permissions")

class ModerationLog(Base):
    """Moderation action logs"""
    __tablename__ = "moderation_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, ForeignKey("guilds.id"), nullable=False)
    moderator_id = Column(BigInteger, nullable=False)
    target_id = Column(BigInteger, nullable=False)
    action = Column(String(50), nullable=False)  # kick, ban, timeout, warn, etc.
    reason = Column(Text)
    duration = Column(Integer)  # For timeouts, in minutes
    created_at = Column(DateTime, server_default=func.now())
    
    # Additional data
    evidence_url = Column(String(255))  # Image/video evidence
    notes = Column(Text)
    
    # Relationships
    guild = relationship("Guild", back_populates="moderation_logs")

class Warning(Base):
    """User warnings system"""
    __tablename__ = "warnings"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, ForeignKey("guilds.id"), nullable=False)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    moderator_id = Column(BigInteger, nullable=False)
    reason = Column(Text, nullable=False)
    severity = Column(Integer, default=1)  # 1-5 severity levels
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    expires_at = Column(DateTime)
    
    # Relationships
    user = relationship("User", back_populates="warnings")
    guild = relationship("Guild", back_populates="warnings")

class AutoRole(Base):
    """Automatic role assignment"""
    __tablename__ = "auto_roles"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, ForeignKey("guilds.id"), nullable=False)
    role_id = Column(BigInteger, nullable=False)
    trigger_type = Column(String(50), nullable=False)  # join, level, reaction, etc.
    trigger_value = Column(String(255))  # Level number, emoji, etc.
    conditions = Column(JSON, default={})
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    
    # Relationships
    guild = relationship("Guild", back_populates="auto_roles")

class WelcomeMessage(Base):
    """Welcome/goodbye messages"""
    __tablename__ = "welcome_messages"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, ForeignKey("guilds.id"), nullable=False)
    channel_id = Column(BigInteger, nullable=False)
    message_type = Column(String(20), nullable=False)  # welcome, goodbye
    title = Column(String(255))
    description = Column(Text)
    color = Column(String(7), default="#5865f2")  # Hex color
    image_url = Column(String(255))
    thumbnail_url = Column(String(255))
    dm_user = Column(Boolean, default=False)
    active = Column(Boolean, default=True)
    
    # Relationships
    guild = relationship("Guild", back_populates="welcomes")

class Economy(Base):
    """Economy system"""
    __tablename__ = "economy"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    guild_id = Column(BigInteger, nullable=False)
    balance = Column(BigInteger, default=0)
    bank_balance = Column(BigInteger, default=0)
    daily_claimed = Column(DateTime)
    weekly_claimed = Column(DateTime)
    monthly_claimed = Column(DateTime)
    work_cooldown = Column(DateTime)
    crime_cooldown = Column(DateTime)
    rob_cooldown = Column(DateTime)
    
    # Stats
    total_earned = Column(BigInteger, default=0)
    total_spent = Column(BigInteger, default=0)
    
    # Relationships
    user = relationship("User", back_populates="economy")

class LevelingSystem(Base):
    """XP and leveling system"""
    __tablename__ = "leveling"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False)
    guild_id = Column(BigInteger, nullable=False)
    xp = Column(BigInteger, default=0)
    level = Column(Integer, default=0)
    messages = Column(BigInteger, default=0)
    voice_time = Column(BigInteger, default=0)  # In seconds
    last_xp_gain = Column(DateTime)

class ReactionRole(Base):
    """Reaction role system"""
    __tablename__ = "reaction_roles"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    channel_id = Column(BigInteger, nullable=False)
    message_id = Column(BigInteger, nullable=False)
    emoji = Column(String(100), nullable=False)
    role_id = Column(BigInteger, nullable=False)
    mode = Column(String(20), default="toggle")  # toggle, add_only, remove_only
    active = Column(Boolean, default=True)

class Reminder(Base):
    """Reminder system"""
    __tablename__ = "reminders"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False)
    guild_id = Column(BigInteger)
    channel_id = Column(BigInteger, nullable=False)
    message = Column(Text, nullable=False)
    remind_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    completed = Column(Boolean, default=False)

class GuildBackup(Base):
    """Server backup system"""
    __tablename__ = "guild_backups"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    backup_name = Column(String(100), nullable=False)
    backup_data = Column(JSON, nullable=False)  # Complete server structure
    created_by = Column(BigInteger, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    file_size = Column(BigInteger)  # Backup size in bytes

class MusicQueue(Base):
    """Music system queue"""
    __tablename__ = "music_queue"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    channel_id = Column(BigInteger, nullable=False)
    user_id = Column(BigInteger, nullable=False)
    song_url = Column(String(500), nullable=False)
    song_title = Column(String(200), nullable=False)
    song_duration = Column(Integer)  # In seconds
    position = Column(Integer, nullable=False)
    added_at = Column(DateTime, server_default=func.now())
    played = Column(Boolean, default=False)

class Ticket(Base):
    """Support ticket system"""
    __tablename__ = "tickets"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    channel_id = Column(BigInteger, nullable=False)
    user_id = Column(BigInteger, nullable=False)
    subject = Column(String(200), nullable=False)
    status = Column(String(20), default="open")  # open, in_progress, closed
    priority = Column(String(20), default="medium")  # low, medium, high, urgent
    assigned_to = Column(BigInteger)
    created_at = Column(DateTime, server_default=func.now())
    closed_at = Column(DateTime)
    close_reason = Column(Text)

class Poll(Base):
    """Polling system"""
    __tablename__ = "polls"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    channel_id = Column(BigInteger, nullable=False)
    message_id = Column(BigInteger, nullable=False)
    creator_id = Column(BigInteger, nullable=False)
    question = Column(Text, nullable=False)
    options = Column(JSON, nullable=False)
    votes = Column(JSON, default={})
    multiple_choice = Column(Boolean, default=False)
    anonymous = Column(Boolean, default=False)
    ends_at = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())
    active = Column(Boolean, default=True)

class GiveawayEntry(Base):
    """Giveaway system"""
    __tablename__ = "giveaway_entries"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    channel_id = Column(BigInteger, nullable=False)
    message_id = Column(BigInteger, nullable=False)
    user_id = Column(BigInteger, nullable=False)
    giveaway_data = Column(JSON, nullable=False)
    entries = Column(Integer, default=1)
    entered_at = Column(DateTime, server_default=func.now())

class APIKey(Base):
    """External API keys for features"""
    __tablename__ = "api_keys"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    service_name = Column(String(50), nullable=False, unique=True)
    api_key = Column(String(500), nullable=False)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())

class BotStats(Base):
    """Bot usage statistics"""
    __tablename__ = "bot_stats"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(DateTime, nullable=False)
    commands_used = Column(Integer, default=0)
    messages_processed = Column(Integer, default=0)
    guilds_count = Column(Integer, default=0)
    users_count = Column(Integer, default=0)
    uptime_seconds = Column(Integer, default=0)
    cpu_usage = Column(Float, default=0.0)
    memory_usage = Column(Float, default=0.0)

# Create all tables
def create_tables():
    """Create all database tables"""
    Base.metadata.create_all(bind=engine)

def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

if __name__ == "__main__":
    create_tables()
    print("All database tables created successfully!")