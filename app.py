from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import json
import time
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
import logging
import psutil
import signal
from dotenv import load_dotenv
import atexit

# Import configuration
from config import config

# Import services
from services.bot_manager import bot_manager

# Import logging configuration
from utils.logging_config import setup_logging_for_environment, log_bot_activity, get_recent_logs

# Import API routes
from api.routes import register_general_routes
from api.bot_routes import register_bot_routes

# Load environment variables
load_dotenv()

# Setup logging based on environment
environment = os.getenv('ENVIRONMENT', 'development')
setup_logging_for_environment(environment)
logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)
CORS(app)

# Initialize scheduler
scheduler = BackgroundScheduler()
scheduler.start()
logger.info("Background scheduler started")

def cleanup():
    """Cleanup function to run on application shutdown"""
    try:
        logger.info("Starting cleanup process...")
        
        # Stop all running bots
        stopped_bots = []
        failed_bots = []
        
        for bot_id in list(bot_manager.running_bots.keys()):
            try:
                result = bot_manager.stop_bot(bot_id)
                if result['success']:
                    stopped_bots.append(bot_id)
                    logger.info(f"Stopped bot {bot_id} during cleanup")
                    
                    # Log bot activity
                    log_bot_activity(
                        bot_id=bot_id,
                        action="stop",
                        status="success",
                        details={"reason": "application_shutdown"},
                        user_id="system"
                    )
                else:
                    failed_bots.append(bot_id)
                    logger.warning(f"Failed to stop bot {bot_id}: {result.get('error', 'Unknown error')}")
                    
                    # Log bot activity failure
                    log_bot_activity(
                        bot_id=bot_id,
                        action="stop",
                        status="failed",
                        details={"reason": "application_shutdown", "error": result.get('error', 'Unknown error')},
                        user_id="system"
                    )
            except Exception as e:
                failed_bots.append(bot_id)
                error_msg = f"Error stopping bot {bot_id} during cleanup: {str(e)}"
                logger.error(error_msg, exc_info=True)
                
                # Log bot activity error
                log_bot_activity(
                    bot_id=bot_id,
                    action="stop",
                    status="error",
                    details={"reason": "application_shutdown", "error": str(e)},
                    user_id="system"
                )
        
        # Log cleanup summary
        if stopped_bots:
            logger.info(f"Successfully stopped {len(stopped_bots)} bot(s): {', '.join(stopped_bots)}")
        if failed_bots:
            logger.warning(f"Failed to stop {len(failed_bots)} bot(s): {', '.join(failed_bots)}")
        
        # Stop scheduler
        try:
            if scheduler.running:
                scheduler.shutdown(wait=False)
                logger.info("Background scheduler stopped")
        except Exception as e:
            logger.error(f"Error stopping scheduler: {str(e)}", exc_info=True)
        
        logger.info("Cleanup completed successfully")
        
    except Exception as e:
        logger.error(f"Critical error during cleanup: {str(e)}", exc_info=True)

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    signal_names = {2: 'SIGINT', 15: 'SIGTERM'}
    signal_name = signal_names.get(signum, f'Signal {signum}')
    
    logger.info(f"Received {signal_name}, initiating graceful shutdown...")
    cleanup()
    logger.info("Graceful shutdown completed")
    exit(0)

# Register signal handlers
signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)
logger.info("Signal handlers registered")

# Register cleanup function
atexit.register(cleanup)
logger.info("Exit handler registered")

# Add request logging middleware
@app.before_request
def log_request_info():
    """Log incoming request information"""
    # Generate unique request ID
    request.request_id = f"{int(time.time() * 1000)}-{os.getpid()}"
    
    # Log request details (excluding sensitive data)
    logger.info(f"Request {request.method} {request.path} from {request.remote_addr}")
    
    if request.is_json and request.path not in ['/api/health']:
        # Log request data for non-health endpoints (be careful with sensitive data)
        try:
            data = request.get_json()
            # Remove sensitive fields if present
            safe_data = {k: v for k, v in data.items() if k not in ['password', 'token', 'secret']} if data else {}
            if safe_data:
                logger.debug(f"Request data: {safe_data}")
        except Exception:
            pass

@app.after_request
def log_response_info(response):
    """Log response information"""
    logger.info(f"Response {response.status_code} for {request.method} {request.path}")
    return response

# Register signal handlers
signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)
# Register cleanup function
atexit.register(cleanup)

# Register API routes
register_general_routes(app)
register_bot_routes(app)
logger.info("API routes registered")

if __name__ == '__main__':
    start_time = time.time()
    
    try:
        logger.info("=" * 60)
        logger.info("Starting Bot Management Server...")
        logger.info(f"Environment: {environment}")
        logger.info(f"Python version: {os.sys.version}")
        logger.info(f"Process ID: {os.getpid()}")
        logger.info("=" * 60)
        
        logger.info("Available endpoints:")
        endpoints = [
            "GET  /api/health - Enhanced health check with system stats",
            "GET  /api/bots/status - Get all bot statuses",
            "POST /api/bots/flipkart/start - Start Flipkart bot",
            "POST /api/bots/youtube/start - Start YouTube bot", 
            "POST /api/bots/gmail/start - Start Gmail bot",
            "POST /api/bots/<id>/stop - Stop specific bot",
            "POST /api/bots/<id>/pause - Pause specific bot",
            "POST /api/bots/<id>/resume - Resume paused bot",
            "GET  /api/bots/paused - Get paused bots list",
            "GET  /api/logs - Get recent logs (supports ?lines=N&type=app|error|bot_activity&level=DEBUG|INFO|WARNING|ERROR)",
            "GET  /api/system/stats - Get system statistics",
            "POST /api/bots/gmail/delete - Delete Gmail bot",
            "POST /api/bots/youtube/delete - Delete YouTube bot", 
            "POST /api/bots/flipkart/delete - Delete Flipkart bot",
            "POST /api/bots/update-progress - Update bot progress",
            "GET  /api/bots/history - Get current user's bot history",
            "GET  /api/users/<user_id>/bots/history - Get specific user's bot history",
            "DELETE /api/bots/history/clear - Clear current user's bot history"
        ]
        
        for endpoint in endpoints:
            logger.info(f"  {endpoint}")
        
        logger.info("=" * 60)
        
        # Log startup activity
        log_bot_activity(
            bot_id="system",
            action="startup",
            status="success",
            details={
                "environment": environment,
                "pid": os.getpid(),
                "endpoints_count": len(endpoints)
            },
            user_id="system"
        )
        
        # Start Flask application
        app.run(debug=(environment == 'development'), host='0.0.0.0', port=5000, threaded=True)
        
    except KeyboardInterrupt:
        logger.info("Server interrupted by user (Ctrl+C)")
        log_bot_activity(
            bot_id="system",
            action="shutdown",
            status="success",
            details={"reason": "keyboard_interrupt"},
            user_id="system"
        )
    except Exception as e:
        logger.error(f"Critical error starting server: {str(e)}", exc_info=True)
        log_bot_activity(
            bot_id="system",
            action="startup",
            status="error",
            details={"error": str(e)},
            user_id="system"
        )
    finally:
        try:
            logger.info("Executing final cleanup...")
            cleanup()
            logger.info("Server shutdown completed")
        except Exception as e:
            logger.error(f"Error during final cleanup: {str(e)}", exc_info=True)