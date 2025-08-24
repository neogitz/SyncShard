"""
Keep-alive web server to prevent Replit from putting the bot to sleep.
This runs a simple Flask server that can be pinged to keep the application active.
"""
import os
import threading
import logging
from flask import Flask, render_template, jsonify
import datetime

# Get logger
logger = logging.getLogger("discord_bot")

# Create Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", os.urandom(24).hex())

# Bot status
start_time = datetime.datetime.now()

@app.route('/')
def home():
    """Home page with bot status."""
    uptime = datetime.datetime.now() - start_time
    days, remainder = divmod(uptime.total_seconds(), 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes, seconds = divmod(remainder, 60)
    
    uptime_str = f"{int(days)} days, {int(hours)} hours, {int(minutes)} minutes, {int(seconds)} seconds"
    
    return render_template('index.html', 
                          start_time=start_time.strftime("%Y-%m-%d %H:%M:%S"),
                          uptime=uptime_str)

@app.route('/ping')
def ping():
    """Simple endpoint to check if server is alive."""
    return jsonify({
        "status": "alive",
        "uptime": (datetime.datetime.now() - start_time).total_seconds(),
        "timestamp": datetime.datetime.now().isoformat()
    })

@app.route('/health')
def health():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "uptime_seconds": (datetime.datetime.now() - start_time).total_seconds(),
        "start_time": start_time.isoformat()
    })

def run():
    """Run the Flask server in production mode."""
    app.run(host='0.0.0.0', port=5000, debug=False)

def keep_alive():
    """Start the Flask server in a separate thread."""
    logger.info("Starting keep-alive server...")
    server_thread = threading.Thread(target=run)
    server_thread.daemon = True
    server_thread.start()
    logger.info("Keep-alive server is running on port 5000")

if __name__ == '__main__':
    run()
