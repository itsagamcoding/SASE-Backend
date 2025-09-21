import logging
import logging.handlers
import os
import sys
from datetime import datetime
from pathlib import Path
import json


class CustomFormatter(logging.Formatter):
    """Custom formatter with colors for console output and structured format"""
    
    # Color codes
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
        'RESET': '\033[0m'      # Reset
    }
    
    def __init__(self, use_colors=True, include_location=False):
        self.use_colors = use_colors
        self.include_location = include_location
        
        # Base format
        base_format = '%(asctime)s | %(levelname)-8s | %(name)s'
        if include_location:
            base_format += ' | %(filename)s:%(lineno)d'
        base_format += ' | %(message)s'
        
        super().__init__(base_format, datefmt='%Y-%m-%d %H:%M:%S')
    
    def format(self, record):
        # Create a copy of the record to avoid modifying the original
        record_copy = logging.makeLogRecord(record.__dict__)
        
        # Add color if enabled and outputting to console
        if self.use_colors and hasattr(record_copy, 'levelname'):
            color = self.COLORS.get(record_copy.levelname, self.COLORS['RESET'])
            record_copy.levelname = f"{color}{record_copy.levelname}{self.COLORS['RESET']}"
        
        return super().format(record_copy)


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging"""
    
    def format(self, record):
        log_entry = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
        
        # Add extra fields if present
        for key, value in record.__dict__.items():
            if key not in ['name', 'msg', 'args', 'levelname', 'levelno', 'pathname', 
                          'filename', 'module', 'lineno', 'funcName', 'created', 
                          'msecs', 'relativeCreated', 'thread', 'threadName', 
                          'processName', 'process', 'message', 'exc_info', 'exc_text', 
                          'stack_info']:
                log_entry[key] = value
        
        return json.dumps(log_entry)


def setup_logging(log_level='INFO', log_dir='logs', max_log_size=10*1024*1024, backup_count=5):
    """
    Setup comprehensive logging configuration
    
    Args:
        log_level (str): Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_dir (str): Directory to store log files
        max_log_size (int): Maximum size of each log file in bytes
        backup_count (int): Number of backup log files to keep
    """
    
    # Create logs directory if it doesn't exist
    log_path = Path(log_dir)
    log_path.mkdir(exist_ok=True)
    
    # Convert log level string to logging constant
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    
    # Remove all existing handlers
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Set root logger level
    root_logger.setLevel(numeric_level)
    
    # Console Handler with colors
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)
    console_formatter = CustomFormatter(use_colors=True, include_location=False)
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)
    
    # Main application log file handler (rotating)
    app_log_file = log_path / 'app.log'
    app_file_handler = logging.handlers.RotatingFileHandler(
        app_log_file, maxBytes=max_log_size, backupCount=backup_count
    )
    app_file_handler.setLevel(numeric_level)
    app_file_formatter = CustomFormatter(use_colors=False, include_location=True)
    app_file_handler.setFormatter(app_file_formatter)
    root_logger.addHandler(app_file_handler)
    
    # Error log file handler (only errors and above)
    error_log_file = log_path / 'error.log'
    error_file_handler = logging.handlers.RotatingFileHandler(
        error_log_file, maxBytes=max_log_size, backupCount=backup_count
    )
    error_file_handler.setLevel(logging.ERROR)
    error_file_formatter = CustomFormatter(use_colors=False, include_location=True)
    error_file_handler.setFormatter(error_file_formatter)
    root_logger.addHandler(error_file_handler)
    
    # Bot activity log file handler (structured JSON logging)
    bot_log_file = log_path / 'bot_activity.log'
    bot_file_handler = logging.handlers.RotatingFileHandler(
        bot_log_file, maxBytes=max_log_size, backupCount=backup_count
    )
    bot_file_handler.setLevel(logging.INFO)
    bot_json_formatter = JSONFormatter()
    bot_file_handler.setFormatter(bot_json_formatter)
    
    # Create a specific logger for bot activities
    bot_logger = logging.getLogger('bot_activity')
    bot_logger.addHandler(bot_file_handler)
    bot_logger.propagate = False  # Don't propagate to root logger
    
    # Configure third-party library loggers to reduce noise
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('requests').setLevel(logging.WARNING)
    logging.getLogger('werkzeug').setLevel(logging.WARNING)
    logging.getLogger('apscheduler').setLevel(logging.WARNING)
    logging.getLogger('firebase_admin').setLevel(logging.WARNING)
    
    # Set Flask logger level
    logging.getLogger('flask').setLevel(logging.INFO)
    
    # Log the logging setup completion
    logger = logging.getLogger(__name__)
    logger.info(f"Logging setup completed - Level: {log_level}, Log dir: {log_dir}")
    logger.info(f"Log files: {app_log_file}, {error_log_file}, {bot_log_file}")


def get_bot_logger():
    """Get the specialized bot activity logger"""
    return logging.getLogger('bot_activity')


def log_bot_activity(bot_id, action, status, details=None, user_id=None):
    """
    Log bot activity with structured format
    
    Args:
        bot_id (str): Bot identifier
        action (str): Action performed (start, stop, pause, resume, error, etc.)
        status (str): Status of the action (success, failed, in_progress)
        details (dict): Additional details about the action
        user_id (str): User who performed the action
    """
    bot_logger = get_bot_logger()
    
    log_data = {
        'bot_id': bot_id,
        'action': action,
        'status': status,
        'timestamp': datetime.now().isoformat()
    }
    
    if user_id:
        log_data['user_id'] = user_id
    
    if details:
        log_data['details'] = details
    
    # Use extra parameter to pass structured data
    bot_logger.info(f"Bot {bot_id} - {action}: {status}", extra=log_data)


def log_system_stats(stats):
    """
    Log system statistics
    
    Args:
        stats (dict): System statistics dictionary
    """
    logger = logging.getLogger('system_monitor')
    logger.info("System stats recorded", extra={'stats': stats})


class ContextFilter(logging.Filter):
    """Add request context to log records"""
    
    def filter(self, record):
        # Add request ID if available (you can set this in Flask context)
        from flask import has_request_context, request
        
        if has_request_context():
            record.request_id = getattr(request, 'request_id', 'unknown')
            record.remote_addr = request.remote_addr
        else:
            record.request_id = 'no-request'
            record.remote_addr = 'system'
        
        return True


def setup_request_logging():
    """Setup request-specific logging with context"""
    context_filter = ContextFilter()
    
    # Add filter to all handlers
    root_logger = logging.getLogger()
    for handler in root_logger.handlers:
        handler.addFilter(context_filter)


# Configuration for different environments
LOGGING_CONFIGS = {
    'development': {
        'log_level': 'DEBUG',
        'log_dir': 'logs',
        'max_log_size': 5 * 1024 * 1024,  # 5MB
        'backup_count': 3
    },
    'production': {
        'log_level': 'INFO',
        'log_dir': '/var/log/bot_manager',
        'max_log_size': 50 * 1024 * 1024,  # 50MB
        'backup_count': 10
    },
    'testing': {
        'log_level': 'WARNING',
        'log_dir': 'test_logs',
        'max_log_size': 1 * 1024 * 1024,  # 1MB
        'backup_count': 2
    }
}


def setup_logging_for_environment(env='development'):
    """Setup logging based on environment"""
    config = LOGGING_CONFIGS.get(env, LOGGING_CONFIGS['development'])
    setup_logging(**config)
    
    # Setup request logging for web applications
    setup_request_logging()
    
    logger = logging.getLogger(__name__)
    logger.info(f"Logging configured for {env} environment")


# Utility function to get recent logs for API endpoint
def get_recent_logs(log_file='logs/app.log', lines=100):
    """
    Get recent log entries for API response
    
    Args:
        log_file (str): Path to log file
        lines (int): Number of recent lines to return
    
    Returns:
        list: List of recent log entries
    """
    try:
        if not os.path.exists(log_file):
            return []
        
        with open(log_file, 'r', encoding='utf-8') as f:
            all_lines = f.readlines()
            return [line.strip() for line in all_lines[-lines:]]
    
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Error reading log file {log_file}: {str(e)}")
        return []