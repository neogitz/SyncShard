"""
Ultimate Discord Bot Web Dashboard
Complete control center for bot management, analytics, and configuration
"""
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
import os
import discord
from datetime import datetime, timedelta
import json
import asyncio
import threading
from models import *
import psutil
import time

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'ultimate-bot-secret-key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Bot stats storage
bot_stats = {
    'start_time': datetime.utcnow(),
    'commands_used': 0,
    'messages_processed': 0,
    'guilds': 0,
    'users': 0,
    'uptime': 0
}

@app.route('/')
def dashboard():
    """Main dashboard page"""
    return render_template('dashboard.html', stats=get_bot_stats())

@app.route('/api/stats')
def api_stats():
    """API endpoint for real-time stats"""
    return jsonify(get_bot_stats())

@app.route('/guilds')
def guilds():
    """Guild management page"""
    session = SessionLocal()
    try:
        guilds = session.query(Guild).all()
        return render_template('guilds.html', guilds=guilds)
    finally:
        session.close()

@app.route('/guild/<int:guild_id>')
def guild_detail(guild_id):
    """Detailed guild information"""
    session = SessionLocal()
    try:
        guild = session.query(Guild).filter(Guild.id == guild_id).first()
        if not guild:
            flash('Guild not found', 'error')
            return redirect(url_for('guilds'))
        
        # Get related data
        permissions = session.query(UserPermission).filter(UserPermission.guild_id == guild_id).all()
        moderation_logs = session.query(ModerationLog).filter(ModerationLog.guild_id == guild_id).order_by(ModerationLog.created_at.desc()).limit(50).all()
        warnings = session.query(Warning).filter(Warning.guild_id == guild_id, Warning.active == True).all()
        
        return render_template('guild_detail.html', 
                             guild=guild, 
                             permissions=permissions, 
                             moderation_logs=moderation_logs,
                             warnings=warnings)
    finally:
        session.close()

@app.route('/moderation')
def moderation():
    """Moderation tools and logs"""
    session = SessionLocal()
    try:
        recent_logs = session.query(ModerationLog).order_by(ModerationLog.created_at.desc()).limit(100).all()
        active_warnings = session.query(Warning).filter(Warning.active == True).all()
        
        return render_template('moderation.html', logs=recent_logs, warnings=active_warnings)
    finally:
        session.close()

@app.route('/economy')
def economy():
    """Economy system overview"""
    session = SessionLocal()
    try:
        top_users = session.query(Economy).order_by(Economy.balance.desc()).limit(50).all()
        total_currency = session.query(func.sum(Economy.balance)).scalar() or 0
        
        return render_template('economy.html', top_users=top_users, total_currency=total_currency)
    finally:
        session.close()

@app.route('/analytics')
def analytics():
    """Bot analytics and insights"""
    session = SessionLocal()
    try:
        # Get usage stats
        stats = session.query(BotStats).order_by(BotStats.date.desc()).limit(30).all()
        
        # User activity
        user_count = session.query(User).count()
        guild_count = session.query(Guild).count()
        
        # Command usage (would need tracking implementation)
        command_stats = {'ping': 150, 'help': 89, 'clone': 23, 'ban': 12, 'warn': 8}
        
        return render_template('analytics.html', 
                             stats=stats, 
                             user_count=user_count,
                             guild_count=guild_count,
                             command_stats=command_stats)
    finally:
        session.close()

@app.route('/music')
def music():
    """Music system management"""
    session = SessionLocal()
    try:
        current_queues = session.query(MusicQueue).filter(MusicQueue.played == False).all()
        recent_songs = session.query(MusicQueue).order_by(MusicQueue.added_at.desc()).limit(50).all()
        
        return render_template('music.html', queues=current_queues, recent_songs=recent_songs)
    finally:
        session.close()

@app.route('/tickets')
def tickets():
    """Support ticket system"""
    session = SessionLocal()
    try:
        open_tickets = session.query(Ticket).filter(Ticket.status == 'open').all()
        recent_tickets = session.query(Ticket).order_by(Ticket.created_at.desc()).limit(100).all()
        
        return render_template('tickets.html', open_tickets=open_tickets, recent_tickets=recent_tickets)
    finally:
        session.close()

@app.route('/backups')
def backups():
    """Server backup management"""
    session = SessionLocal()
    try:
        backups = session.query(GuildBackup).order_by(GuildBackup.created_at.desc()).all()
        
        return render_template('backups.html', backups=backups)
    finally:
        session.close()

@app.route('/api/backup/<int:guild_id>', methods=['POST'])
def create_backup(guild_id):
    """Create server backup"""
    # This would integrate with the bot to create actual backups
    backup_data = {
        'channels': [],
        'roles': [],
        'settings': {},
        'timestamp': datetime.utcnow().isoformat()
    }
    
    session = SessionLocal()
    try:
        backup = GuildBackup(
            guild_id=guild_id,
            backup_name=f"Backup_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
            backup_data=backup_data,
            created_by=0,  # System backup
            file_size=len(json.dumps(backup_data))
        )
        session.add(backup)
        session.commit()
        
        return jsonify({'success': True, 'backup_id': backup.id})
    except Exception as e:
        session.rollback()
        return jsonify({'success': False, 'error': str(e)})
    finally:
        session.close()

@app.route('/settings')
def settings():
    """Bot configuration settings"""
    session = SessionLocal()
    try:
        api_keys = session.query(APIKey).all()
        return render_template('settings.html', api_keys=api_keys)
    finally:
        session.close()

@app.route('/api/settings/api-key', methods=['POST'])
def add_api_key():
    """Add or update API key"""
    data = request.json
    service_name = data.get('service_name')
    api_key = data.get('api_key')
    
    if not service_name or not api_key:
        return jsonify({'success': False, 'error': 'Missing service name or API key'})
    
    session = SessionLocal()
    try:
        # Check if key exists
        existing_key = session.query(APIKey).filter(APIKey.service_name == service_name).first()
        if existing_key:
            existing_key.api_key = api_key
            existing_key.active = True
        else:
            new_key = APIKey(service_name=service_name, api_key=api_key)
            session.add(new_key)
        
        session.commit()
        return jsonify({'success': True})
    except Exception as e:
        session.rollback()
        return jsonify({'success': False, 'error': str(e)})
    finally:
        session.close()

@app.route('/logs')
def logs():
    """Bot logs and debugging"""
    try:
        with open('logs/bot.log', 'r') as f:
            log_content = f.read().split('\n')[-500:]  # Last 500 lines
    except:
        log_content = ['No log file found']
    
    return render_template('logs.html', logs=log_content)

@app.route('/api/command/<guild_id>/<command>', methods=['POST'])
def execute_command(guild_id, command):
    """Execute bot command remotely"""
    # This would integrate with the bot to execute commands
    # For security, this should be heavily restricted and authenticated
    
    allowed_commands = ['ping', 'info', 'stats']
    if command not in allowed_commands:
        return jsonify({'success': False, 'error': 'Command not allowed'})
    
    # Mock response for now
    return jsonify({
        'success': True, 
        'result': f'Command {command} executed in guild {guild_id}',
        'timestamp': datetime.utcnow().isoformat()
    })

def get_bot_stats():
    """Get current bot statistics"""
    uptime = datetime.utcnow() - bot_stats['start_time']
    
    # Get system stats
    cpu_percent = psutil.cpu_percent()
    memory = psutil.virtual_memory()
    
    # Get database stats
    session = SessionLocal()
    try:
        guild_count = session.query(Guild).count()
        user_count = session.query(User).count()
        total_commands = session.query(func.sum(User.commands_used)).scalar() or 0
    finally:
        session.close()
    
    return {
        'uptime': str(uptime).split('.')[0],  # Remove microseconds
        'uptime_seconds': int(uptime.total_seconds()),
        'guilds': guild_count,
        'users': user_count,
        'commands_used': total_commands,
        'messages_processed': bot_stats['messages_processed'],
        'cpu_usage': cpu_percent,
        'memory_usage': memory.percent,
        'memory_available': f"{memory.available / (1024**3):.1f} GB",
        'status': 'Online',
        'version': '2.0.0 Ultimate'
    }

def update_bot_stats(**kwargs):
    """Update bot statistics"""
    for key, value in kwargs.items():
        if key in bot_stats:
            bot_stats[key] = value

if __name__ == '__main__':
    # Create tables
    with app.app_context():
        create_tables()
    
    # Run the dashboard
    app.run(host='0.0.0.0', port=5000, debug=True)