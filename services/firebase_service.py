
import firebase_admin
from firebase_admin import credentials, firestore
from typing import Dict, List, Any, Optional
import logging
from config import config

logger = logging.getLogger(__name__)

# Global Firestore client
db = None


def initialize_firebase() -> firestore.Client:
    """
    Initialize Firebase and return Firestore client.
    Handles already-initialized instances gracefully.
    """
    global db
    try:
        try:
            # Check if Firebase is already initialized
            firebase_admin.get_app()
            db = firestore.client()
            logger.info("Firebase already initialized")
        except ValueError:
            # Initialize Firebase if not initialized
            cred = credentials.Certificate(config.FIREBASE_CREDENTIALS_PATH)
            firebase_admin.initialize_app(cred)
            db = firestore.client()
            logger.info("Firebase initialized successfully")
    except Exception as e:
        logger.error(f"Firebase initialization failed: {str(e)}")
        db = None
    return db


class FirebaseService:
    """Service class for Firebase operations"""

    def __init__(self):
        global db
        self.db = db or initialize_firebase()

    def save_user_to_firestore(self, user_data: Dict[str, Any]) -> bool:
        try:
            if self.db:
                users_ref = self.db.collection('users')
                doc_ref = users_ref.document(user_data.get('user_id', 'default_user'))
                doc_ref.set(user_data, merge=True)
                logger.info(f"User data saved: {user_data.get('user_id')}")
                return True
        except Exception as e:
            logger.error(f"Error saving user: {str(e)}")
        return False

    def save_bot_to_firestore(self, bot_data: Dict[str, Any], user_id: str) -> bool:
        try:
            if self.db:
                bot_ref = self.db.collection('users').document(user_id).collection('bots').document(bot_data['id'])
                bot_ref.set(bot_data, merge=True)
                logger.info(f"Bot saved: {bot_data['id']}")
                return True
        except Exception as e:
            logger.error(f"Error saving bot: {str(e)}")
        return False

    def get_user_bots_from_firestore(self, user_id: str) -> List[Dict[str, Any]]:
        try:
            if self.db:
                bots_ref = self.db.collection('users').document(user_id).collection('bots')
                docs = bots_ref.stream()
                return [doc.to_dict() for doc in docs]
        except Exception as e:
            logger.error(f"Error getting bots: {str(e)}")
        return []

    def delete_bot_from_firestore(self, bot_id: str, user_id: str) -> bool:
        try:
            if self.db:
                bot_ref = self.db.collection('users').document(user_id).collection('bots').document(bot_id)
                bot_ref.delete()
                logger.info(f"Bot deleted: {bot_id}")
                return True
        except Exception as e:
            logger.error(f"Error deleting bot: {str(e)}")
        return False

    def move_bot_to_history(self, bot_id: str, user_id: str, bot_data: Dict[str, Any]) -> bool:
        try:
            if self.db:
                bot_data.update({
                    'completed_at': firestore.SERVER_TIMESTAMP,
                    'moved_to_history_at': firestore.SERVER_TIMESTAMP,
                    'is_historical': True,
                    'name':bot_data['name'],
                    'description':bot_data['description'],
                })
                history_ref = self.db.collection('users').document(user_id).collection('bot_history').document(bot_id)
                history_ref.set(bot_data)
                self.delete_bot_from_firestore(bot_id, user_id)
                logger.info(f"Bot moved to history: {bot_id}")
                return True
        except Exception as e:
            logger.error(f"Error moving bot to history: {str(e)}")
        return False

    def get_user_bot_history_from_firestore(self, user_id: str) -> List[Dict[str, Any]]:
        try:
            if self.db:
                history_ref = self.db.collection('users').document(user_id).collection('bot_history')
                docs = history_ref.order_by('completed_at', direction='DESCENDING').stream()
                return [doc.to_dict() for doc in docs]
        except Exception as e:
            logger.error(f"Error getting bot history: {str(e)}")
        return []

    def clear_user_bot_history(self, user_id: str) -> bool:
        try:
            if self.db:
                history_ref = self.db.collection('users').document(user_id).collection('bot_history')
                docs = history_ref.stream()
                for doc in docs:
                    doc.reference.delete()
                logger.info(f"Bot history cleared for {user_id}")
                return True
        except Exception as e:
            logger.error(f"Error clearing bot history: {str(e)}")
        return False

    def get_user_data(self, user_id: str) -> Optional[Dict[str, Any]]:
        try:
            if self.db:
                user_ref = self.db.collection('users').document(user_id)
                doc = user_ref.get()
                if doc.exists:
                    return doc.to_dict()
        except Exception as e:
            logger.error(f"Error getting user data: {str(e)}")
        return None

    def update_bot_status(self, bot_id: str, user_id: str, status_update: Dict[str, Any]) -> bool:
        try:
            if self.db:
                bot_ref = self.db.collection('users').document(user_id).collection('bots').document(bot_id)
                bot_ref.update(status_update)
                logger.info(f"Bot status updated: {bot_id}")
                return True
        except Exception as e:
            logger.error(f"Error updating bot status: {str(e)}")
        return False



firebase_service = FirebaseService()
db = firebase_service.db
