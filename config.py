"""
Configuration management for the Discord bot.
Handles environment variables and default values.
"""
import os
import logging
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

# Get logger
logger = logging.getLogger("discord_bot")

def get_config(key, default=None):
    """
    Get a configuration value from environment variables.
    
    Args:
        key (str): The environment variable name
        default: The default value if the environment variable is not set
        
    Returns:
        The value of the environment variable or the default value
    """
    value = os.environ.get(key, default)
    
    # Log warning if using default for critical config
    if value == default and default is not None and key in ["DISCORD_TOKEN"]:
        logger.warning(f"Using default value for {key}. This may not work as expected.")
    elif value is None and key == "DISCORD_TOKEN":
        logger.critical(f"Missing required environment variable: {key}")
    
    return value
