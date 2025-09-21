"""
Data models and storage for Bot Management System
"""
from datetime import datetime
from typing import Dict, List, Any

# Global storage for bot configurations and status
bot_configs: Dict[str, Any] = {}
bot_status: Dict[str, Any] = {}
bot_logs: List[Dict[str, Any]] = []
paused_bots: Dict[str, Any] = {}

class BotStatus:
    """Bot status data model"""
    
    def __init__(self, bot_id: str, name: str, bot_type: str, config: Dict[str, Any]):
        self.id = bot_id
        self.name = name
        self.type = self._get_type_display(bot_type)
        self.assignee = 'System'
        self.status = 'idle'
        self.progress = 0
        self.priority = self._get_priority(bot_type)
        self.due_time = self._get_due_time(bot_type)
        self.last_activity = datetime.now().strftime('%Y-%m-%d %H:%M')
        self.description = self._get_description(bot_type)
        self.config = config
        self.run_count = 0
        self.success_rate = 100
        self.start_time = datetime.now().isoformat()
        self.user_id = None
        self.manually_paused = False
    
    def _get_type_display(self, bot_type: str) -> str:
        """Get display type for bot"""
        type_mapping = {
            'flipkart': 'E-commerce Bot',
            'youtube': 'Media Bot',
            'gmail': 'Communication Bot'
        }
        return type_mapping.get(bot_type, 'Unknown Bot')
    
    def _get_priority(self, bot_type: str) -> str:
        """Get priority level for bot type"""
        priority_mapping = {
            'flipkart': 'high',
            'youtube': 'medium',
            'gmail': 'low'
        }
        return priority_mapping.get(bot_type, 'medium')
    
    def _get_due_time(self, bot_type: str) -> str:
        """Get due time for bot type"""
        due_time_mapping = {
            'flipkart': 'Manual Trigger',
            'youtube': 'Manual Trigger',
            'gmail': 'Continuous'
        }
        return due_time_mapping.get(bot_type, 'Manual Trigger')
    
    def _get_description(self, bot_type: str) -> str:
        """Get description for bot type"""
        description_mapping = {
            'flipkart': 'Automated product ordering from Flipkart',
            'youtube': 'Sync YouTube playlist videos to Google Drive',
            'gmail': 'Automated email responses and monitoring'
        }
        return description_mapping.get(bot_type, f'Automated {bot_type} tasks')
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'type': self.type,
            'assignee': self.assignee,
            'status': self.status,
            'progress': self.progress,
            'priority': self.priority,
            'dueTime': self.due_time,
            'lastActivity': self.last_activity,
            'description': self.description,
            'config': self.config,
            'runCount': self.run_count,
            'successRate': self.success_rate,
            'start_time': self.start_time,
            'user_id': self.user_id,
            'manually_paused': self.manually_paused
        }

class LogEntry:
    """Log entry data model"""
    
    def __init__(self, event_type: str, bot_name: str, message: str, user: str = "System"):
        self.timestamp = datetime.now().isoformat()
        self.type = event_type
        self.bot_name = bot_name
        self.message = message
        self.user = user
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'timestamp': self.timestamp,
            'type': self.type,
            'bot_name': self.bot_name,
            'message': self.message,
            'user': self.user
        }

class PausedBot:
    """Paused bot data model"""
    
    def __init__(self, bot_id: str, config: Dict[str, Any], bot_type: str, 
                 name: str, description: str, start_time: datetime, original_bot_data: Dict[str, Any]):
        self.bot_id = bot_id
        self.config = config
        self.type = bot_type
        self.name = name
        self.description = description
        self.start_time = start_time
        self.pause_time = datetime.now()
        self.original_bot_data = original_bot_data
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'config': self.config,
            'type': self.type,
            'name': self.name,
            'description': self.description,
            'start_time': self.start_time,
            'pause_time': self.pause_time,
            'original_bot_data': self.original_bot_data
        }

# Bot type configurations
BOT_DISPLAY_NAMES = {
    'flipkart': 'Flipkart Order Automation',
    'youtube': 'YouTube Playlist Sync',
    'gmail': 'Gmail Auto Response'
}

BOT_DESCRIPTIONS = {
    'flipkart': 'Automated product ordering from Flipkart',
    'youtube': 'Sync YouTube playlist videos to Google Drive',
    'gmail': 'Automated email responses and monitoring'
}

BOT_SCRIPTS = {
    'flipkart': 'bot.py',
    'youtube': 'bot1.py',
    'gmail': 'gmail_one/run_bot.py'
}