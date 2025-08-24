"""
ULTIMATE Discord Bot - Main Entry Point
The most comprehensive Discord bot with EVERYTHING!
"""
import threading
import asyncio
import os
import logging
import sys
from datetime import datetime

# Import all our ultimate components
from keep_alive import app
from logger import setup_logger

# Setup logging first
setup_logger()
logger = logging.getLogger("ultimate_bot")

# Then import other components
try:
    from models import create_tables, SessionLocal
    from clone_bot import bot
    from ultimate_commands import setup_ultimate_commands
    from dashboard import app as dashboard_app
    logger.info("✅ All modules imported successfully")
except Exception as e:
    logger.error(f"❌ Import error: {e}")
    import traceback
    traceback.print_exc()



def setup_database():
    """Initialize the database with all tables"""
    try:
        create_tables()
        logger.info("✅ Database tables created successfully!")
    except Exception as e:
        logger.error(f"❌ Database setup failed: {e}")

def start_dashboard():
    """Start the web dashboard"""
    try:
        dashboard_app.run(host='0.0.0.0', port=5001, debug=False)
    except Exception as e:
        logger.error(f"❌ Dashboard failed to start: {e}")

def start_bot():
    """Start the ultimate Discord bot"""
    logger.info("🚀 Starting Ultimate Discord Bot...")
    
    # Setup database
    setup_database()
    
    # Start dashboard in a separate thread
    dashboard_thread = threading.Thread(target=start_dashboard, daemon=True)
    dashboard_thread.start()
    logger.info("🎛️ Web dashboard started on port 5001")
    
    # Setup all ultimate commands
    setup_ultimate_commands(bot)
    
    # Import and run the clone bot (which has the Discord connection)
    import clone_bot
    logger.info("🎯 Bot loaded with all ultimate features!")

# Start bot in background thread
bot_thread = threading.Thread(target=start_bot)
bot_thread.daemon = True
bot_thread.start()

# Export the Flask app for gunicorn
logger.info("Web server ready")
