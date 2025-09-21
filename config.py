"""
Configuration management for Bot Management System
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    """Application configuration"""
    
    # Flask Configuration
    DEBUG = True
    HOST = '0.0.0.0'
    PORT = 5000
    THREADED = True
    
    # Firebase Configuration
    FIREBASE_CREDENTIALS_PATH = 'antibang-96-firebase-adminsdk.json'
    
    # Bot Configuration Defaults
    DEFAULT_FLIPKART_EMAIL = os.getenv('FLIPKART_EMAIL', '')
    DEFAULT_GMAIL_EMAIL = os.getenv('GMAIL_EMAIL', '')
    DEFAULT_GMAIL_PASSWORD = os.getenv('GMAIL_PASSWORD', '')
    DEFAULT_UPI_ID = os.getenv('UPI_ID', '')
    DEFAULT_PRODUCT_URL = os.getenv('PRODUCT_URL', '')
    DEFAULT_PLAYLIST_URL = os.getenv('PLAYLIST_URL', '')
    DEFAULT_DOWNLOAD_DIR = os.getenv('DOWNLOAD_DIR', 'downloads')
    DEFAULT_WATCH_EMAIL = os.getenv('WATCH_EMAIL', '')
    DEFAULT_CHECK_INTERVAL_MINUTES = int(os.getenv('CHECK_INTERVAL_MINUTES', 1))
    DEFAULT_REPLY_DELAY_SECONDS = int(os.getenv('REPLY_DELAY_SECONDS', 5))
    
    # Logging Configuration
    LOG_LEVEL = 'INFO'
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Bot Management Settings
    MAX_LOG_ENTRIES = 100
    BOT_MONITOR_TIMEOUT = 5  # seconds
    BOT_MONITOR_POLLS = 10
    
    # System Settings
    MAX_RUNNING_BOTS = 10
    CLEANUP_INTERVAL_HOURS = 24

# Create config instance
config = Config()