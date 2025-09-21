

from datetime import datetime
from flask import request, jsonify
import logging
import time
import os
from apscheduler.schedulers.background import BackgroundScheduler
import psutil
# Import services
from services.bot_manager import bot_manager
from models.bot_models import *
from services.auth_service import verify_firebase_token
from utils.logging_config import setup_logging_for_environment, get_recent_logs
scheduler = BackgroundScheduler()
scheduler.start()
# Setup logging based on environment
environment = os.getenv('ENVIRONMENT', 'development')
setup_logging_for_environment(environment)
logger = logging.getLogger(__name__)
start_time = time.time()
def register_general_routes(app):
    @app.route('/api/health', methods=['GET'])
    def health_check():
        """Enhanced health check with system status"""
        try:
        # Basic health info
            health_data = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'environment': environment,
            'running_bots': len(bot_manager.running_bots),
            'scheduler_running': scheduler.running,
            'uptime_seconds': time.time() - start_time
            }
        
        # Add system stats
            try:
                health_data['system'] = {
                'cpu_percent': psutil.cpu_percent(),
                'memory_percent': psutil.virtual_memory().percent,
                'disk_percent': psutil.disk_usage('/').percent
                }
            except Exception as e:
                logger.warning(f"Could not get system stats: {str(e)}")
                health_data['system'] = {'error': 'unavailable'}
        
            return jsonify(health_data), 200
        
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}", exc_info=True)
            return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
            }), 500
    @app.route('/api/logs', methods=['GET'])
    def get_logs():
        """Get recent logs with filtering options"""
        try:
            # Get query parameters
            lines = request.args.get('lines', 100, type=int)
            log_type = request.args.get('type', 'app')  # app, error, bot_activity
            level = request.args.get('level', None)  # DEBUG, INFO, WARNING, ERROR, CRITICAL
        
        # Determine log file
            log_files = {
            'app': 'logs/app.log',
            'error': 'logs/error.log',
            'bot_activity': 'logs/bot_activity.log'
            }
        
            log_file = log_files.get(log_type, 'logs/app.log')
        
        # Get recent logs
            recent_logs = get_recent_logs(log_file, lines)
        
        # Filter by level if specified
            if level and log_type != 'bot_activity':
                filtered_logs = []
                for log_line in recent_logs:
                    if f'| {level.upper()} |' in log_line or f'| {level.upper()} ' in log_line:
                        filtered_logs.append(log_line)
                recent_logs = filtered_logs
        
            return jsonify({
            'logs': recent_logs,
            'total_lines': len(recent_logs),
            'log_type': log_type,
            'level_filter': level,
            'timestamp': datetime.now().isoformat()
            }), 200
        
        except Exception as e:
            logger.error(f"Error retrieving logs: {str(e)}", exc_info=True)
            return jsonify({
            'error': str(e),
            'logs': [],
            'timestamp': datetime.now().isoformat()
            }), 500