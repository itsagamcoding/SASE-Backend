"""
Authentication service for Bot Management System
"""
import firebase_admin.auth
from flask import Request
from typing import Optional
import logging

logger = logging.getLogger(__name__)

def verify_firebase_token(request: Request) -> Optional[str]:
    """
    Verify Firebase ID token and return user_id
    
    Args:
        request: Flask request object
        
    Returns:
        User ID if token is valid, None otherwise
    """
    try:
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            logger.warning("Authorization header missing or invalid format")
            return None
        
        id_token = auth_header.replace('Bearer ', '')
        decoded_token = firebase_admin.auth.verify_id_token(id_token)
        user_id = decoded_token['uid']
        
        logger.info(f"Token verified successfully for user: {user_id}")
        return user_id
        
    except firebase_admin.auth.InvalidIdTokenError:
        logger.error("Invalid ID token")
        return None
    except firebase_admin.auth.ExpiredIdTokenError:
        logger.error("Expired ID token")
        return None
    except firebase_admin.auth.RevokedIdTokenError:
        logger.error("Revoked ID token")
        return None
    except Exception as e:
        logger.error(f"Token verification failed: {str(e)}")
        return None

def require_auth(func):
    """
    Decorator to require authentication for Flask routes
    
    Usage:
        @app.route('/protected')
        @require_auth
        def protected_route():
            # Access user_id via g.user_id
            pass
    """
    from functools import wraps
    from flask import g, jsonify, request
    
    @wraps(func)
    def decorated_function(*args, **kwargs):
        user_id = verify_firebase_token(request)
        if not user_id:
            return jsonify({
                'success': False, 
                'error': 'Unauthorized - Invalid or missing token'
            }), 401
        
        g.user_id = user_id
        return func(*args, **kwargs)
    
    return decorated_function

def get_user_from_token(request: Request) -> Optional[dict]:
    """
    Get full user information from Firebase token
    
    Args:
        request: Flask request object
        
    Returns:
        User information dict if token is valid, None otherwise
    """
    try:
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return None
        
        id_token = auth_header.replace('Bearer ', '')
        decoded_token = firebase_admin.auth.verify_id_token(id_token)
        
        # Get additional user info from Firebase Auth
        user_record = firebase_admin.auth.get_user(decoded_token['uid'])
        
        return {
            'uid': user_record.uid,
            'email': user_record.email,
            'display_name': user_record.display_name,
            'email_verified': user_record.email_verified,
            'disabled': user_record.disabled,
            'creation_time': user_record.user_metadata.creation_timestamp,
            'last_sign_in': user_record.user_metadata.last_sign_in_timestamp
        }
        
    except Exception as e:
        logger.error(f"Error getting user from token: {str(e)}")
        return None

class AuthService:
    """Service class for authentication operations"""
    
    @staticmethod
    def verify_token(request: Request) -> Optional[str]:
        """Verify Firebase token and return user ID"""
        return verify_firebase_token(request)
    
    @staticmethod
    def get_user_info(request: Request) -> Optional[dict]:
        """Get user information from token"""
        return get_user_from_token(request)
    
    @staticmethod
    def is_authenticated(request: Request) -> bool:
        """Check if request is authenticated"""
        return verify_firebase_token(request) is not None
    
    @staticmethod
    def create_custom_token(user_id: str, additional_claims: dict = None) -> str:
        """Create custom Firebase token"""
        try:
            return firebase_admin.auth.create_custom_token(user_id, additional_claims)
        except Exception as e:
            logger.error(f"Error creating custom token: {str(e)}")
            raise
    
    @staticmethod
    def revoke_refresh_tokens(user_id: str) -> None:
        """Revoke all refresh tokens for a user"""
        try:
            firebase_admin.auth.revoke_refresh_tokens(user_id)
            logger.info(f"Refresh tokens revoked for user: {user_id}")
        except Exception as e:
            logger.error(f"Error revoking refresh tokens: {str(e)}")
            raise

# Create global instance
auth_service = AuthService()