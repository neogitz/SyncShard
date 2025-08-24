"""
Simple uptime monitoring endpoint for UptimeRobot
This creates a lightweight endpoint that UptimeRobot can ping to keep your bot alive
"""
from flask import Flask, jsonify
import os
from datetime import datetime

app = Flask(__name__)

@app.route('/ping')
def ping():
    """Simple ping endpoint for UptimeRobot"""
    return jsonify({
        'status': 'alive',
        'timestamp': datetime.utcnow().isoformat(),
        'bot': 'Ultimate Discord Bot',
        'message': 'Bot is running!'
    })

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'uptime': 'running',
        'bot_status': 'online'
    })

@app.route('/')
def home():
    """Root endpoint"""
    return jsonify({
        'service': 'Ultimate Discord Bot Uptime Monitor',
        'status': 'running',
        'endpoints': ['/ping', '/health']
    })

if __name__ == '__main__':
    # Run on port 8080 (different from your dashboard)
    app.run(host='0.0.0.0', port=8080, debug=False)