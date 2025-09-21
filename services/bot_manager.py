import subprocess
import os
import threading
import time
from datetime import datetime
import logging
import random
import string
from models.bot_models import *
from services.firebase_service import *
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BotManager:
    def __init__(self):
        self.running_bots = {}
        self.bot_counter = 1
        
    def generate_bot_id(self, bot_type):
        """Generate a more randomized and unique bot ID"""
        timestamp = int(time.time() * 1000)  # current time in milliseconds
        random_str = ''.join(random.choices(string.ascii_lowercase + string.digits, k=5))
        bot_id = f"{bot_type}_{timestamp}_{random_str}_{self.bot_counter}"
        self.bot_counter += 1
        return bot_id
    
    def log_event(self, event_type, bot_name, message, user="System"):
        """Log bot events"""
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'type': event_type,
            'bot_name': bot_name,
            'message': message,
            'user': user
        }
        bot_logs.append(log_entry)
        logger.info(f"[{bot_name}] {message}")
        
        # Keep only last 100 log entries
        if len(bot_logs) > 100:
            bot_logs.pop(0)

    # Firestore helper functions

    def get_bot_display_name(self, bot_type):
        """Get display name for bot type"""
        names = {
            'flipkart': 'Flipkart Order Automation',
            'youtube': 'YouTube Playlist Sync',
            'gmail': 'Gmail Auto Response'
        }
        return names.get(bot_type, f'{bot_type.title()} Bot')
    
    def get_bot_description(self, bot_type):
        """Get description for bot type"""
        descriptions = {
            'flipkart': 'Automated product ordering from Flipkart',
            'youtube': 'Sync YouTube playlist videos to Google Drive',
            'gmail': 'Automated email responses and monitoring'
        }
        return descriptions.get(bot_type, f'Automated {bot_type} tasks')
    
    def run_flipkart_bot(self, config):
        """Run the Flipkart bot with given configuration"""
        try:
            bot_id = self.generate_bot_id('flipkart')
            self.log_event("started", "Flipkart Order Bot", "Starting order placement process", "System")
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            bot_path = os.path.join(base_dir, 'bots', 'bot.py')
            # Set environment variables (use .env values as fallback)
            env = os.environ.copy()
            env.update({
                'FLIPKART_EMAIL': config.get('FLIPKART_EMAIL', os.getenv('FLIPKART_EMAIL', '')),
                'GMAIL_EMAIL': config.get('GMAIL_EMAIL', os.getenv('GMAIL_EMAIL', '')),
                'GMAIL_PASSWORD': config.get('GMAIL_PASSWORD', os.getenv('GMAIL_PASSWORD', '')),
                'UPI_ID': config.get('UPI_ID', os.getenv('UPI_ID', '')),
                'PRODUCT_URL': config.get('PRODUCT_URL', os.getenv('PRODUCT_URL', ''))
            })
            
            # Run the bot
            process = subprocess.Popen(
                ['python', bot_path],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            self.running_bots[bot_id] = {
                'process': process,
                'type': 'flipkart',
                'config': config,
                'start_time': datetime.now(),
                'name': self.get_bot_display_name('flipkart'),
                'description': self.get_bot_description('flipkart')
            }
            
            bot_status[bot_id] = {
                'id': bot_id,
                'name': self.get_bot_display_name('flipkart'),
                'type': 'E-commerce Bot',
                'assignee': 'System',
                'status': 'running',
                'progress': 10,
                'priority': 'high',
                'dueTime': 'Manual Trigger',
                'lastActivity': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'description': self.get_bot_description('flipkart'),
                'config': config,
                'runCount': 1,
                'successRate': 100,
                'start_time': datetime.now().isoformat()
            }
            
            # Monitor the process
            self._monitor_bot_enhanced(bot_id)
            
            return {'success': True, 'bot_id': bot_id, 'message': 'Flipkart bot started successfully'}
            
        except Exception as e:
            self.log_event("error", "Flipkart Order Bot", f"Failed to start: {str(e)}", "System")
            return {'success': False, 'error': str(e)}

    def pause_bot(self, bot_id):
        """Pause a running bot and store its state"""
        try:
            if bot_id not in self.running_bots:
                return {'success': False, 'error': 'Bot not found or not running'}
        
            bot = self.running_bots[bot_id]
            process = bot['process']
        
            # Store bot state in paused_bots
            paused_bots[bot_id] = {
                'config': bot['config'],
                'type': bot['type'],
                'name': bot['name'],
                'description': bot['description'],
                'start_time': bot['start_time'],
                'pause_time': datetime.now(),
                'original_bot_data': bot_status.get(bot_id, {})
            }
        
            # Terminate the process
            if process.poll() is None:  # Process is still running
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
        
            # Update status to paused
            if bot_id in bot_status:
                bot_status[bot_id].update({
                    'status': 'paused',
                    'manually_paused': True,
                    'lastActivity': datetime.now().strftime('%Y-%m-%d %H:%M')
                })
        
            # Remove from running bots but keep in bot_status
            if bot_id in self.running_bots:
                del self.running_bots[bot_id]
        
            self.log_event("paused", bot['name'], "Bot paused by user", "System")
        
            return {'success': True, 'message': f'Bot {bot_id} paused successfully'}
        
        except Exception as e:
            self.log_event("error", "Bot Manager", f"Failed to pause bot {bot_id}: {str(e)}", "System")
            return {'success': False, 'error': str(e)}

    def resume_bot(self, bot_id):
        """Resume a paused bot"""
        try:
            if bot_id not in paused_bots:
                return {'success': False, 'error': 'Bot not found in paused state'}
        
            paused_bot = paused_bots[bot_id]
            bot_type = paused_bot['type']
            config = paused_bot['config']
        
            # Resume based on bot type
            if bot_type == 'flipkart':
                result = self.run_flipkart_bot(config)
            elif bot_type == 'youtube':
                result = self.run_youtube_bot(config)
            elif bot_type == 'gmail':
                result = self.run_gmail_bot(config)
            else:
                return {'success': False, 'error': f'Unknown bot type: {bot_type}'}
        
            if result['success']:
                # Update the new bot_id with original information
                new_bot_id = result['bot_id']
                original_data = paused_bot['original_bot_data']
            
                # Restore some original data but keep new bot_id
                if new_bot_id in bot_status:
                    bot_status[new_bot_id].update({
                        'runCount': original_data.get('runCount', 1) + 1,
                        'successRate': original_data.get('successRate', 100),
                        'status': 'running',
                        'manually_paused': False
                    })
            
                # Remove from paused bots
                del paused_bots[bot_id]
            
                # Update old bot_id status to indicate it was resumed
                if bot_id in bot_status:
                    del bot_status[bot_id]
            
                self.log_event("resumed", paused_bot['name'], f"Bot resumed with new ID: {new_bot_id}", "System")
            
                return {
                    'success': True, 
                    'message': f'Bot resumed successfully',
                    'old_bot_id': bot_id,
                    'new_bot_id': new_bot_id
                }
            else:
                return result
            
        except Exception as e:
            self.log_event("error", "Bot Manager", f"Failed to resume bot {bot_id}: {str(e)}", "System")
            return {'success': False, 'error': str(e)}
        
    def run_youtube_bot(self, config):
        """Run the YouTube bot with given configuration"""
        try:
            bot_id = self.generate_bot_id('youtube')
            self.log_event("started", "YouTube to GDrive Bot", "Starting playlist download", "System")
            
            # Set environment variables (use .env values as fallback)
            env = os.environ.copy()
            env.update({
                'PLAYLIST_URL': config.get('PLAYLIST_URL', os.getenv('PLAYLIST_URL', '')),
                'DOWNLOAD_DIR': config.get('DOWNLOAD_DIR', os.getenv('DOWNLOAD_DIR', 'downloads'))
            })
            print(env)  # To confirm the variables are in env dict
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            bot_path = os.path.join(base_dir, 'bots', 'bot1.py')
            # Run the bot
            process = subprocess.Popen(
                ['python', bot_path],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            self.running_bots[bot_id] = {
                'process': process,
                'type': 'youtube',
                'config': config,
                'start_time': datetime.now(),
                'name': self.get_bot_display_name('youtube'),
                'description': self.get_bot_description('youtube')
            }
            
            bot_status[bot_id] = {
                'id': bot_id,
                'name': self.get_bot_display_name('youtube'),
                'type': 'Media Bot',
                'assignee': 'System',
                'status': 'running',
                'progress': 5,
                'priority': 'medium',
                'dueTime': 'Manual Trigger',
                'lastActivity': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'description': self.get_bot_description('youtube'),
                'config': config,
                'runCount': 1,
                'successRate': 100,
                'start_time': datetime.now().isoformat()
            }
            
            # Monitor the process
            self._monitor_bot_enhanced(bot_id)
            
            return {'success': True, 'bot_id': bot_id, 'message': 'YouTube bot started successfully'}
            
        except Exception as e:
            self.log_event("error", "YouTube to GDrive Bot", f"Failed to start: {str(e)}", "System")
            return {'success': False, 'error': str(e)}
    
    def run_gmail_bot(self, config):
        """Run the Gmail bot with given configuration"""
        try:
            bot_id = self.generate_bot_id('gmail')
            self.log_event("started", "Gmail Auto Reply Bot", "Starting email monitoring", "System")
            
            # Set environment variables (use .env values as fallback)
            env = os.environ.copy()
            env.update({
                'WATCH_EMAIL': config.get('WATCH_EMAIL', os.getenv('WATCH_EMAIL', '')),
                'CHECK_INTERVAL_MINUTES': str(config.get('CHECK_INTERVAL_MINUTES', os.getenv('CHECK_INTERVAL_MINUTES', 1))),
                'REPLY_DELAY_SECONDS': str(config.get('REPLY_DELAY_SECONDS', os.getenv('REPLY_DELAY_SECONDS', 5)))
            })
            
            # Get the absolute path to the Gmail bot script
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            gmail_bot_path = os.path.join(base_dir, 'bots', 'gmail_one', 'run_bot.py')
            gmail_bot_dir = os.path.join(base_dir, 'bots', 'gmail_one')
            
            # Check if the file exists
            if not os.path.exists(gmail_bot_path):
                raise FileNotFoundError(f"Gmail bot script not found at: {gmail_bot_path}")
            
            self.log_event("info", "Gmail Auto Reply Bot", f"Executing: {gmail_bot_path}", "System")
            self.log_event("info", "Gmail Auto Reply Bot", f"Working directory: {gmail_bot_dir}", "System")
            
            # Run the bot from the gmail_one folder with proper working directory
            process = subprocess.Popen(
                ['python', 'run_bot.py'],  # Use relative path since we're setting cwd
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=gmail_bot_dir,  # Set working directory to gmail_one folder
                bufsize=1,  # Line buffered
                universal_newlines=True
            )
            
            self.running_bots[bot_id] = {
                'process': process,
                'type': 'gmail',
                'config': config,
                'start_time': datetime.now(),
                'name': self.get_bot_display_name('gmail'),
                'description': self.get_bot_description('gmail')
            }
            
            bot_status[bot_id] = {
                'id': bot_id,
                'name': self.get_bot_display_name('gmail'),
                'type': 'Communication Bot',
                'assignee': 'System',
                'status': 'running',
                'progress': 15,
                'priority': 'low',
                'dueTime': 'Continuous',
                'lastActivity': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'description': self.get_bot_description('gmail'),
                'config': config,
                'runCount': 1,
                'successRate': 100,
                'start_time': datetime.now().isoformat()
            }
            
            # Monitor the process with enhanced logging
            self._monitor_bot_enhanced(bot_id)
            
            return {'success': True, 'bot_id': bot_id, 'message': 'Gmail bot started successfully'}
            
        except Exception as e:
            self.log_event("error", "Gmail Auto Reply Bot", f"Failed to start: {str(e)}", "System")
            return {'success': False, 'error': str(e)}

    def delete_bot(self, bot_id):
        try:
            if bot_id not in bot_status:
                return {'success': False, 'error': 'Bot not found'}
        
            bot = bot_status[bot_id]
            # Stop the bot if it's running

            if bot_id in self.running_bots:
                self.stop_bot(bot_id)
            # Remove from bot_status
            del bot_status[bot_id]
        
            self.log_event("deleted", bot['name'], "Bot deleted by user", "System")
        
            return {'success': True, 'message': f'Bot {bot_id} deleted successfully'}
        except Exception as e:
            self.log_event("error", "Bot Manager", f"Failed to delete bot {bot_id}: {str(e)}", "System")
            return {'success': False, 'error': str(e)}

    def stop_bot(self, bot_id):
        """Stop a running bot"""
        try:
            if bot_id not in self.running_bots:
                return {'success': False, 'error': 'Bot not found'}
            
            bot = self.running_bots[bot_id]
            process = bot['process']
            
            # Terminate the process
            if process.poll() is None:  # Process is still running
                process.terminate()
                # Wait a bit, then force kill if needed
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            
            # Update status
            if bot_id in bot_status:
                bot_status[bot_id].update({
                    'status': 'idle',
                    'progress': 0,
                    'lastActivity': datetime.now().strftime('%Y-%m-%d %H:%M')
                })
            
            # Remove from running bots
            del self.running_bots[bot_id]
            
            self.log_event("stopped", bot['name'], "Bot stopped by user", "System")
            
            return {'success': True, 'message': f'Bot {bot_id} stopped successfully'}
            
        except Exception as e:
            self.log_event("error", "Bot Manager", f"Failed to stop bot {bot_id}: {str(e)}", "System")
            return {'success': False, 'error': str(e)}

    
    def get_all_bots_status(self):
        """Get status of all bots"""
        try:
            # Update progress for running bots
            for bot_id, bot_data in self.running_bots.items():
                if bot_id in bot_status:
                    # Simulate progress update
                    current_progress = bot_status[bot_id].get('progress', 0)
                    if current_progress < 100 and bot_data['process'].poll() is None:
                        # Increment progress slowly
                        new_progress = min(current_progress + 5, 95)
                        bot_status[bot_id]['progress'] = new_progress
                        bot_status[bot_id]['lastActivity'] = datetime.now().strftime('%Y-%m-%d %H:%M')
            
            return list(bot_status.values())
        except Exception as e:
            logger.error(f"Error getting bot status: {str(e)}")
            return []
    def update_bot_progress_auto(self, bot_id, increment=5):
        """Automatically update bot progress (called by monitoring)"""
        try:
            if bot_id not in bot_status:
                return False
                
            current_progress = bot_status[bot_id].get('progress', 0)
            
            # Don't update if already completed or bot is manually paused
            if current_progress >= 100 or bot_status[bot_id].get('manually_paused', False):
                return False
            
            # Check if process is still running
            if bot_id in self.running_bots:
                process = self.running_bots[bot_id]['process']
                if process.poll() is not None:  # Process ended
                    return False
            
            # Increment progress
            new_progress = min(current_progress + increment, 95)  # Cap at 95% until completion
            
            bot_status[bot_id].update({
                'progress': new_progress,
                'lastActivity': datetime.now().strftime('%Y-%m-%d %H:%M')
            })
            
            # Update in Firestore if user_id exists
            user_id = bot_status[bot_id].get('user_id')
            if user_id:
                try:
                    firebase_service.save_bot_to_firestore(bot_status[bot_id], user_id)
                except Exception as e:
                    logger.warning(f"Failed to save progress to Firestore: {str(e)}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating bot progress: {str(e)}")
            return False

    def mark_bot_completed(self, bot_id):
        """Mark a bot as completed (100% progress)"""
        try:
            if bot_id not in bot_status:
                return False
                
            bot_status[bot_id].update({
                'status': 'completed',
                'progress': 100,
                'lastActivity': datetime.now().strftime('%Y-%m-%d %H:%M')
            })
            
            # Update in Firestore if user_id exists
            user_id = bot_status[bot_id].get('user_id')
            if user_id:
                try:
                    firebase_service.save_bot_to_firestore(bot_status[bot_id], user_id)
                except Exception as e:
                    logger.warning(f"Failed to save completion to Firestore: {str(e)}")
            
            self.log_event("completed", bot_status[bot_id].get('name', bot_id), "Bot marked as completed", "System")
            return True
            
        except Exception as e:
            logger.error(f"Error marking bot as completed: {str(e)}")
            return False
    def _monitor_bot_enhanced(self, bot_id):
        """Enhanced monitoring for bot processes with automatic progress updates"""
        def monitor():
            try:
                bot = self.running_bots.get(bot_id)
                if not bot:
                    self.log_event("error", "Bot Monitor", f"Bot {bot_id} not found in running_bots", "System")
                    return
                    
                process = bot['process']
                bot_type = bot['type']
                
                self.log_event("info", bot['name'], f"Process PID: {process.pid}", "System")
                
                # Start progress updates in background
                progress_stop_event = threading.Event()
                
                def progress_updater():
                    while not progress_stop_event.is_set() and bot_id in self.running_bots and process.poll() is None:
                        current_progress = bot_status[bot_id].get('progress', 0) if bot_id in bot_status else 0
                        if current_progress < 95:  # Don't exceed 95% during execution
                            self.update_bot_progress_auto(bot_id, increment=3)
                        time.sleep(10)  # Update every 10 seconds
                
                # Start progress updater thread
                progress_thread = threading.Thread(target=progress_updater)
                progress_thread.daemon = True
                progress_thread.start()
                
                # Wait for process to complete
                stdout, stderr = process.communicate()
                
                # Stop progress updater
                progress_stop_event.set()
                progress_thread.join(timeout=1)
                
                # Handle process completion
                if process.returncode == 0:
                    self.log_event("completed", bot['name'], "Bot completed successfully", "System")
                    if stdout:
                        self.log_event("info", bot['name'], f"Output: {stdout[:200]}...", "System")
                    
                    # Mark as completed (100% progress)
                    self.mark_bot_completed(bot_id)
                    
                    # Update bot status to completed
                    if bot_id in bot_status:
                        bot_status[bot_id].update({
                            'status': 'completed',
                            'progress': 100,
                            'lastActivity': datetime.now().strftime('%Y-%m-%d %H:%M')
                        })
                    
                    # Check if bot should be moved to history (Flipkart and youtube only)
                    if bot_type in ['flipkart', 'youtube'] and bot_id in bot_status:
                        user_id = bot_status[bot_id].get('user_id')
                        if user_id:
                            try:
                                # Move to history
                                firebase_service.move_bot_to_history(bot_id, user_id, bot_status[bot_id])
                                self.log_event("archived", bot['name'], "Bot moved to history after completion", "System")
                                
                                # Remove from active bot_status after successful move
                                if bot_id in bot_status:
                                    del bot_status[bot_id]
                                    
                            except Exception as e:
                                logger.warning(f"Failed to move bot to history: {str(e)}")
                                # Fallback: update final status in active bots
                                try:
                                    firebase_service.save_bot_to_firestore(bot_status[bot_id], user_id)
                                except Exception as fe:
                                    logger.error(f"Failed to save fallback status: {str(fe)}")
                        else:
                            # No user_id, save to active bots
                            try:
                                firebase_service.save_bot_to_firestore(bot_status[bot_id], user_id)
                            except Exception as e:
                                logger.warning(f"Failed to save completed status: {str(e)}")
                    else:
                        # For Gmail bots or other types, keep in active bots
                        user_id = bot_status[bot_id].get('user_id') if bot_id in bot_status else None
                        if user_id:
                            try:
                                firebase_service.save_bot_to_firestore(bot_status[bot_id], user_id)
                            except Exception as e:
                                logger.warning(f"Failed to save completed status: {str(e)}")
                else:
                    # Process failed
                    self.log_event("error", bot['name'], f"Bot failed with return code {process.returncode}", "System")
                    if stderr:
                        self.log_event("error", bot['name'], f"Error: {stderr[:200]}...", "System")
                    if stdout:
                        self.log_event("info", bot['name'], f"Output: {stdout[:200]}...", "System")
                    
                    # Update final status only if bot wasn't manually paused
                    if bot_id in bot_status and not bot_status[bot_id].get('manually_paused', False):
                        bot_status[bot_id].update({
                            'status': 'error',
                            'progress': bot_status[bot_id].get('progress', 0),
                            'lastActivity': datetime.now().strftime('%Y-%m-%d %H:%M')
                        })
                        
                        # Update in Firestore
                        user_id = bot_status[bot_id].get('user_id')
                        if user_id:
                            try:
                                firebase_service.save_bot_to_firestore(bot_status[bot_id], user_id)
                            except Exception as e:
                                logger.warning(f"Failed to save error status to Firestore: {str(e)}")

                # Remove from running bots
                if bot_id in self.running_bots:
                    del self.running_bots[bot_id]
                    
            except Exception as e:
                self.log_event("error", "Bot Monitor", f"Monitoring error for {bot_id}: {str(e)}", "System")
                if bot_id in bot_status:
                    bot_status[bot_id].update({
                        'status': 'error',
                        'lastActivity': datetime.now().strftime('%Y-%m-%d %H:%M')
                    })
                    
                    # Update in Firestore
                    user_id = bot_status[bot_id].get('user_id')
                    if user_id:
                        try:
                            firebase_service.save_bot_to_firestore(bot_status[bot_id], user_id)
                        except Exception as e:
                            logger.warning(f"Failed to save error status to Firestore: {str(e)}")
                
                # Clean up running bots
                if bot_id in self.running_bots:
                    del self.running_bots[bot_id]
        
        thread = threading.Thread(target=monitor)
        thread.daemon = True
        thread.start()

    def _monitor_bot(self, bot_id):
        """Original monitor method for backward compatibility"""
        return self._monitor_bot_enhanced(bot_id)

# Initialize bot manager
bot_manager = BotManager()