from flask import request, jsonify
from datetime import datetime
import os
import logging
import subprocess
# Import services
from services.firebase_service import db
from services.bot_manager import bot_manager
from models.bot_models import *
from services.auth_service import verify_firebase_token
from services.firebase_service import *
logger = logging.getLogger(__name__)

def register_bot_routes(app):
        @app.route('/api/bots/status', methods=['GET'])
        def get_bot_status():
            """Get status of all bots"""
            try:
                bots = bot_manager.get_all_bots_status()
                return jsonify({
                    'success': True,
                    'bots': bots,
                    'count': len(bots),
                    'running': len([b for b in bots if b['status'] == 'running']),
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                logger.error(f"Error in get_bot_status: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e),
                    'bots': []
                }), 500

        @app.route('/api/bots/flipkart/start', methods=['POST'])
        def start_flipkart_bot():
            """Start a Flipkart bot"""
            try:
                data = request.get_json()
                config = data.get('config', {})
                user_id = verify_firebase_token(request)
                if not user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401  
                
                # Use .env values if config is empty
                if not config:
                    config = {
                        'FLIPKART_EMAIL': os.getenv('FLIPKART_EMAIL'),
                        'GMAIL_EMAIL': os.getenv('GMAIL_EMAIL'),
                        'GMAIL_PASSWORD': os.getenv('GMAIL_PASSWORD'),
                        'UPI_ID': os.getenv('UPI_ID'),
                        'PRODUCT_URL': os.getenv('PRODUCT_URL')
                    }
                # Validate required fields
                required_fields = ['FLIPKART_EMAIL', 'PRODUCT_URL', 'UPI_ID']
                for field in required_fields:
                    if not config.get(field):
                        return jsonify({
                            'success': False,
                            'error': f'Missing required field: {field}'
                        }), 400
                
                result = bot_manager.run_flipkart_bot(config)
                
                if result['success']:
                    bot_id = result['bot_id']
                    if bot_id in bot_status:
                        bot_status[bot_id]['user_id'] = user_id
                        firebase_service.save_bot_to_firestore(bot_status[bot_id], user_id)
                    return jsonify(result)
                else:
                    return jsonify(result), 500
                    
            except Exception as e:
                logger.error(f"Error starting Flipkart bot: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
            
        @app.route('/api/bots/gmail/delete', methods=['POST'])
        def delete_gmail_bot():
            """Delete a Gmail bot"""
            try:
                data = request.get_json()
                bot_id = data.get('bot_id')
                user_id = verify_firebase_token(request)
                if not user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401
                
                if not bot_id:
                    return jsonify({
                        'success': False,
                        'error': 'Missing bot_id in request'
                    }), 400
                
                result = bot_manager.delete_bot(bot_id)

                firebase_service.delete_bot_from_firestore(bot_id, user_id)
                
                return jsonify(result)
                    
            except Exception as e:
                logger.error(f"Error deleting Gmail bot: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        @app.route('/api/bots/youtube/delete', methods=['POST'])
        def delete_youtube_bot():
            """Delete a Youtube bot"""
            try:
                data = request.get_json()
                bot_id = data.get('bot_id')
                user_id = verify_firebase_token(request)
                if not user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401
                
                if not bot_id:
                    return jsonify({
                        'success': False,
                        'error': 'Missing bot_id in request'
                    }), 400
                
                result = bot_manager.delete_bot(bot_id)

                firebase_service.delete_bot_from_firestore(bot_id, user_id)
                
                return jsonify(result)
                    
            except Exception as e:
                logger.error(f"Error deleting Youtube bot: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        @app.route('/api/bots/flipkart/delete', methods=['POST'])
        def delete_flipkart_bot():
            """Delete a Flipkart bot"""
            try:
                data = request.get_json()
                bot_id = data.get('bot_id')
                user_id = verify_firebase_token(request)
                if not user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401
                
                if not bot_id:
                    return jsonify({
                        'success': False,
                        'error': 'Missing bot_id in request'
                    }), 400
                
                result = bot_manager.delete_bot(bot_id)

                firebase_service.delete_bot_from_firestore(bot_id, user_id)
                
                return jsonify(result)
                    
            except Exception as e:
                logger.error(f"Error deleting Flipkart bot: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
            
        @app.route('/api/bots/youtube/start', methods=['POST'])
        def start_youtube_bot():
            """Start a YouTube bot"""
            try:
                data = request.get_json()
                config = data.get('config', {})
                user_id = verify_firebase_token(request)
                if not user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401
                
                # Use .env values if config is empty
                if not config:
                    config = {
                        'PLAYLIST_URL': os.getenv('PLAYLIST_URL'),
                        'DOWNLOAD_DIR': os.getenv('DOWNLOAD_DIR', 'downloads')
                    }
                
                # Validate required fields
                if not config.get('PLAYLIST_URL'):
                    return jsonify({
                        'success': False,
                        'error': 'Missing required field: PLAYLIST_URL'
                    }), 400
                
                result = bot_manager.run_youtube_bot(config)
                
                if result['success']:
                    bot_id = result['bot_id']
                    if bot_id in bot_status:
                        bot_status[bot_id]['user_id'] = user_id
                        firebase_service.save_bot_to_firestore(bot_status[bot_id], user_id)
                    return jsonify(result)
                else:
                    return jsonify(result), 500
                    
            except Exception as e:
                logger.error(f"Error starting YouTube bot: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500

        @app.route('/api/bots/gmail/start', methods=['POST'])
        def start_gmail_bot():
            """Start a Gmail bot"""
            try:
                data = request.get_json()
                config = data.get('config', {})
                user_id = verify_firebase_token(request)
                if not user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401
                
                # Use .env values if config is empty
                if not config:
                    config = {
                        'WATCH_EMAIL': os.getenv('WATCH_EMAIL'),
                        'CHECK_INTERVAL_MINUTES': int(os.getenv('CHECK_INTERVAL_MINUTES', '1')),
                        'REPLY_DELAY_SECONDS': int(os.getenv('REPLY_DELAY_SECONDS', '5'))
                    }

                # Validate required fields
                if not config.get('WATCH_EMAIL'):
                    return jsonify({
                        'success': False,
                        'error': 'Missing required field: WATCH_EMAIL'
                    }), 400
                
                result = bot_manager.run_gmail_bot(config)
                
                if result['success']:
                    bot_id = result['bot_id']
                    if bot_id in bot_status:
                        bot_status[bot_id]['user_id'] = user_id
                        firebase_service.save_bot_to_firestore(bot_status[bot_id], user_id)
                    return jsonify(result)
                else:
                    return jsonify(result), 500
                    
            except Exception as e:
                logger.error(f"Error starting Gmail bot: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500

        @app.route('/api/bots/<bot_id>/stop', methods=['POST'])
        def stop_bot_endpoint(bot_id):
            """Stop a specific bot"""
            try:
                data = request.get_json() or {}
                user_id = verify_firebase_token(request)
                if not user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401
                
                result = bot_manager.stop_bot(bot_id)
                
                if result['success']:
                    # Update in Firestore
                    if bot_id in bot_status:
                        bot_status[bot_id]['user_id'] = user_id
                        firebase_service.save_bot_to_firestore(bot_status[bot_id], user_id)
                    return jsonify(result)
                else:
                    return jsonify(result), 404 if 'not found' in result.get('error', '').lower() else 500
                    
            except Exception as e:
                logger.error(f"Error stopping bot {bot_id}: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500

        @app.route('/api/bots/<bot_id>/status', methods=['GET'])
        def get_single_bot_status(bot_id):
            """Get status of a specific bot"""
            try:
                if bot_id in bot_status:
                    return jsonify({
                        'success': True,
                        'bot': bot_status[bot_id]
                    })
                else:
                    return jsonify({
                        'success': False,
                        'error': 'Bot not found'
                    }), 404
                    
            except Exception as e:
                logger.error(f"Error getting bot status for {bot_id}: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500

        @app.route('/api/bots/<bot_id>/pause', methods=['POST'])
        def pause_bot_endpoint(bot_id):
            """Pause a specific bot"""
            try:
                data = request.get_json() or {}
                user_id = verify_firebase_token(request)
                if not user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401
                
                result = bot_manager.pause_bot(bot_id)
                
                if result['success']:
                    # Update in Firestore
                    if bot_id in bot_status:
                        bot_status[bot_id]['user_id'] = user_id
                        firebase_service.save_bot_to_firestore(bot_status[bot_id], user_id)
                    return jsonify(result)
                else:
                    return jsonify(result), 404 if 'not found' in result.get('error', '').lower() else 500
                    
            except Exception as e:
                logger.error(f"Error pausing bot {bot_id}: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500

        @app.route('/api/bots/<bot_id>/resume', methods=['POST'])
        def resume_bot_endpoint(bot_id):
            """Resume a paused bot"""
            try:
                data = request.get_json() or {}
                user_id = verify_firebase_token(request)
                if not user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401
                
                result = bot_manager.resume_bot(bot_id)
                
                if result['success']:
                    # Update new bot in Firestore with new bot_id
                    new_bot_id = result.get('new_bot_id')
                    if new_bot_id and new_bot_id in bot_status:
                        bot_status[new_bot_id]['user_id'] = user_id
                        firebase_service.save_bot_to_firestore(bot_status[new_bot_id], user_id)
                    return jsonify(result)
                else:
                    return jsonify(result), 404 if 'not found' in result.get('error', '').lower() else 500
                    
            except Exception as e:
                logger.error(f"Error resuming bot {bot_id}: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500

        @app.route('/api/bots/paused', methods=['GET'])
        def get_paused_bots():
            """Get list of paused bots"""
            try:
                paused_list = []
                for bot_id, bot_data in bot_manager.paused_bots.items():
                    paused_list.append({
                        'id': bot_id,
                        'name': bot_data['name'],
                        'type': bot_data['type'],
                        'pause_time': bot_data['pause_time'].isoformat(),
                        'description': bot_data['description']
                    })
                
                return jsonify({
                    'success': True,
                    'paused_bots': paused_list,
                    'count': len(paused_list)
                })
            except Exception as e:
                logger.error(f"Error getting paused bots: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500


        @app.route('/api/system/stats', methods=['GET'])
        def get_system_stats():
            """Get system statistics"""
            try:
                return jsonify({
                    'success': True,
                    'stats': {
                        'total_bots': len(bot_status),
                        'running_bots': len([b for b in bot_status.values() if b['status'] == 'running']),
                        'completed_bots': len([b for b in bot_status.values() if b['status'] == 'completed']),
                        'failed_bots': len([b for b in bot_status.values() if b['status'] == 'error']),
                        'system_uptime': '98%',  # You can calculate actual uptime
                        'last_updated': datetime.now().isoformat()
                    }
                })
            except Exception as e:
                logger.error(f"Error getting system stats: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500

        @app.route('/api/users/register', methods=['POST'])
        def register_user():
            """Register a new user"""
            try:
                data = request.get_json()
                user_data = {
                    'user_id': data.get('user_id'),
                    'email': data.get('email'),
                    'name': data.get('name'),
                    'created_at': datetime.now().isoformat(),
                    'last_login': datetime.now().isoformat()
                }
                
                if firebase_service.save_user_to_firestore(user_data):
                    return jsonify({
                        'success': True,
                        'message': 'User registered successfully',
                        'user': user_data
                    })
                else:
                    return jsonify({
                        'success': False,
                        'error': 'Failed to save user data'
                    }), 500
                    
            except Exception as e:
                logger.error(f"Error registering user: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        @app.route('/api/bots/<bot_id>/progress', methods=['GET'])
        def get_bot_progress(bot_id):
            """Get current progress of a specific bot"""
            try:
                user_id = verify_firebase_token(request)
                if not user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401
                
                if bot_id not in bot_status:
                    return jsonify({
                        'success': False,
                        'error': 'Bot not found'
                    }), 404
                
                bot = bot_status[bot_id]
                return jsonify({
                    'success': True,
                    'progress': bot.get('progress', 0),
                    'status': bot.get('status', 'idle'),
                    'last_activity': bot.get('lastActivity', ''),
                    'bot_id': bot_id
                })
                
            except Exception as e:
                logger.error(f"Error getting bot progress for {bot_id}: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500

        @app.route('/api/bots/remove-completed', methods=['POST'])
        def remove_completed_bot():
            """Remove a completed bot from the system"""
            try:
                data = request.get_json()
                bot_id = data.get('bot_id')
                user_id = verify_firebase_token(request)
                
                if not user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401
                
                if not bot_id:
                    return jsonify({
                        'success': False,
                        'error': 'Missing bot_id in request'
                    }), 400
                
                if bot_id not in bot_status:
                    return jsonify({
                        'success': False,
                        'error': 'Bot not found'
                    }), 404
                
                bot = bot_status[bot_id]
                
                # Only allow removal if bot is completed or in error state
                if bot.get('status') not in ['completed', 'error']:
                    return jsonify({
                        'success': False,
                        'error': 'Bot must be completed or in error state to be removed'
                    }), 400
                
                # Move bot to history in Firestore (if user_id exists)
                if user_id:
                    try:
                        firebase_service.move_bot_to_history(bot_id, user_id,bot_status)
                        bot_manager.log_event("archived", bot.get('name', bot_id), "Bot moved to history after completion", "System")
                    except Exception as e:
                        logger.warning(f"Failed to move bot to history: {str(e)}")
                
                # Remove from bot_status
                del bot_status[bot_id]
                
                # Remove from running_bots if it exists there
                if bot_id in bot_manager.running_bots:
                    del bot_manager.running_bots[bot_id]
                
                bot_manager.log_event("removed", bot.get('name', bot_id), "Completed bot removed from active list", "System")
                
                return jsonify({
                    'success': True,
                    'message': f'Bot {bot_id} removed successfully'
                })
                
            except Exception as e:
                logger.error(f"Error removing completed bot: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        @app.route('/api/users/<user_id>/bots', methods=['GET'])
        def get_user_bots(user_id):
            """Get all bots for a specific user"""
            try:
                bots = firebase_service.get_user_bots_from_firestore(user_id)
                return jsonify({
                    'success': True,
                    'bots': bots,
                    'count': len(bots)
                })
            except Exception as e:
                logger.error(f"Error getting user bots: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        @app.route('/api/bots/update-progress', methods=['POST'])
        def update_bot_progress():
            """Update progress for a specific bot"""
            try:
                data = request.get_json()
                bot_id = data.get('bot_id')
                progress = data.get('progress')
                message = data.get('message', '')
                
                # Verify Firebase token
                user_id = verify_firebase_token(request)
                if not user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401
                
                # Validate input
                if not bot_id:
                    return jsonify({
                        'success': False,
                        'error': 'Missing bot_id in request'
                    }), 400
                
                if progress is None:
                    return jsonify({
                        'success': False,
                        'error': 'Missing progress value in request'
                    }), 400
                
                # Validate progress range
                if not isinstance(progress, (int, float)) or progress < 0 or progress > 100:
                    return jsonify({
                        'success': False,
                        'error': 'Progress must be a number between 0 and 100'
                    }), 400
                
                # Check if bot exists
                if bot_id not in bot_status:
                    return jsonify({
                        'success': False,
                        'error': 'Bot not found'
                    }), 404
                
                # Update bot progress
                bot_status[bot_id].update({
                    'progress': int(progress),
                    'lastActivity': datetime.now().strftime('%Y-%m-%d %H:%M')
                })
                
                # Update status based on progress
                if progress >= 100:
                    bot_status[bot_id]['status'] = 'completed'
                elif progress > 0 and bot_status[bot_id]['status'] == 'idle':
                    bot_status[bot_id]['status'] = 'running'
                
                # Log the progress update
                bot_name = bot_status[bot_id].get('name', bot_id)
                log_message = f"Progress updated to {progress}%"
                if message:
                    log_message += f" - {message}"
                
                bot_manager.log_event("progress", bot_name, log_message, "System")
                
                # Save to Firestore
                bot_status[bot_id]['user_id'] = user_id
                firebase_service.save_bot_to_firestore(bot_status[bot_id], user_id)
                
                return jsonify({
                    'success': True,
                    'message': f'Progress updated for bot {bot_id}',
                    'bot': bot_status[bot_id]
                })
                
            except Exception as e:
                logger.error(f"Error updating bot progress: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        @app.route('/api/bots/sync', methods=['GET'])
        def sync_bots_from_firestore():
            """Sync bot status from Firestore (useful on app restart)"""
            try:
                user_id = verify_firebase_token(request)
                if not user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401
                firestore_bots = firebase_service.get_user_bots_from_firestore(user_id)
                
                # Update local bot_status with Firestore data
                for bot in firestore_bots:
                    bot_status[bot['id']] = bot
                    
                return jsonify({
                    'success': True,
                    'message': f'Synced {len(firestore_bots)} bots from Firestore',
                    'bots': firestore_bots
                })
            except Exception as e:
                logger.error(f"Error syncing bots: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500

        # Additional debugging endpoint
        @app.route('/api/users/<user_id>/bots/history', methods=['GET'])
        def get_user_bot_history(user_id):
            """Get bot history for a specific user"""
            try:
                # Verify token
                token_user_id = verify_firebase_token(request)
                if not token_user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401
                
                # Ensure user can only access their own history
                if token_user_id != user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Cannot access other user data'}), 403
                
                history = firebase_service.get_user_bot_history_from_firestore(user_id)
                return jsonify({
                    'success': True,
                    'history': history,
                    'count': len(history)
                })
            except Exception as e:
                logger.error(f"Error getting user bot history: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500

        # 4. Add endpoint to get current user's history (using token)
        @app.route('/api/bots/history', methods=['GET'])
        def get_current_user_bot_history():
            """Get bot history for the current authenticated user"""
            try:
                user_id = verify_firebase_token(request)
                if not user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401
                
                history = firebase_service.get_user_bot_history_from_firestore(user_id)
                return jsonify({
                    'success': True,
                    'history': history,
                    'count': len(history)
                })
            except Exception as e:
                logger.error(f"Error getting bot history: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500

        # 5. Optional: Add endpoint to clear history
        @app.route('/api/bots/history/clear', methods=['DELETE'])
        def clear_bot_history():
            """Clear bot history for the current user"""
            try:
                user_id = verify_firebase_token(request)
                if not user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401
                
                if db:
                    # Delete all documents in the bot_history collection
                    history_ref = db.collection('users').document(user_id).collection('bot_history')
                    docs = history_ref.stream()
                    
                    deleted_count = 0
                    for doc in docs:
                        doc.reference.delete()
                        deleted_count += 1
                    
                    return jsonify({
                        'success': True,
                        'message': f'Cleared {deleted_count} history entries'
                    })
                else:
                    return jsonify({
                        'success': False,
                        'error': 'Database not available'
                    }), 500
                    
            except Exception as e:
                logger.error(f"Error clearing bot history: {str(e)}")
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        @app.route('/api/debug/gmail', methods=['POST'])
        def debug_gmail_bot():
            """Debug endpoint to test Gmail bot execution"""
            try:
                data = request.get_json() or {}
                config = data.get('config', {})
                user_id = verify_firebase_token(request)
                if not user_id:
                    return jsonify({'success': False, 'error': 'Unauthorized - Invalid token'}), 401
                
                # Get paths
                base_dir = os.path.dirname(os.path.abspath(__file__))
                gmail_bot_path = os.path.join(base_dir, 'gmail_one', 'run_bot.py')
                gmail_bot_dir = os.path.join(base_dir, 'gmail_one')
                
                debug_info = {
                    'base_dir': base_dir,
                    'gmail_bot_path': gmail_bot_path,
                    'gmail_bot_dir': gmail_bot_dir,
                    'path_exists': os.path.exists(gmail_bot_path),
                    'dir_exists': os.path.exists(gmail_bot_dir),
                    'current_working_dir': os.getcwd(),
                    'environment_vars': {
                        'WATCH_EMAIL': config.get('WATCH_EMAIL', os.getenv('WATCH_EMAIL')),
                        'CHECK_INTERVAL_MINUTES': config.get('CHECK_INTERVAL_MINUTES', os.getenv('CHECK_INTERVAL_MINUTES')),
                        'REPLY_DELAY_SECONDS': config.get('REPLY_DELAY_SECONDS', os.getenv('REPLY_DELAY_SECONDS'))
                    }
                }
                
                # Try to get Python executable path
                try:
                    python_path = subprocess.check_output(['which', 'python'], text=True).strip()
                    debug_info['python_executable'] = python_path
                except:
                    try:
                        python_path = subprocess.check_output(['where', 'python'], text=True, shell=True).strip()
                        debug_info['python_executable'] = python_path
                    except:
                        debug_info['python_executable'] = 'Could not determine Python path'
                
                # Try to list files in gmail_one directory
                if os.path.exists(gmail_bot_dir):
                    debug_info['gmail_dir_contents'] = os.listdir(gmail_bot_dir)
                
                # Try a simple test execution
                try:
                    test_result = subprocess.run(
                        ['python', '-c', 'print("Python execution test successful")'],
                        cwd=gmail_bot_dir,
                        capture_output=True,
                        text=True,
                        timeout=5
                    )
                    debug_info['python_test'] = {
                        'returncode': test_result.returncode,
                        'stdout': test_result.stdout,
                        'stderr': test_result.stderr
                    }
                except Exception as e:
                    debug_info['python_test_error'] = str(e)
                
                # Try to check if run_bot.py can be imported
                try:
                    test_import = subprocess.run(
                        ['python', '-c', 'import run_bot; print("Import successful")'],
                        cwd=gmail_bot_dir,
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                    debug_info['import_test'] = {
                        'returncode': test_import.returncode,
                        'stdout': test_import.stdout,
                        'stderr': test_import.stderr
                    }
                except Exception as e:
                    debug_info['import_test_error'] = str(e)
                
                return jsonify({
                    'success': True,
                    'debug_info': debug_info
                })
                
            except Exception as e:
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        @app.errorhandler(404)
        def not_found(error):
            return jsonify({
                'success': False,
                'error': 'Endpoint not found'
            }), 404

        @app.errorhandler(500)
        def internal_error(error):
            return jsonify({
                'success': False,
                'error': 'Internal server error'
            }), 500
