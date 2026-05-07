"""Authentication manager for user management and login."""

import os
import json
import bcrypt
from pathlib import Path
from typing import Optional
from datetime import datetime

from .models import User, Roles
from ..config import DATA_DIR


class AuthManager:
    """Manages user authentication and registration."""
    
    def __init__(self, users_file: Optional[Path] = None):
        self.users_file = users_file or DATA_DIR / 'users.json'
        self._ensure_file_exists()
        self._ensure_super_admin()
    
    def _ensure_file_exists(self) -> None:
        """Ensure users file exists."""
        if not self.users_file.exists():
            self.users_file.parent.mkdir(parents=True, exist_ok=True)
            self._save_users([])
    
    def _ensure_super_admin(self) -> None:
        """Ensure super admin exists from environment variables."""
        super_admin_username = os.getenv('SUPER_ADMIN_USERNAME')
        super_admin_password = os.getenv('SUPER_ADMIN_PASSWORD')
        
        if not super_admin_username or not super_admin_password:
            return
        
        # Check if super admin already exists
        existing = self.get_user_by_username(super_admin_username)
        if existing:
            return
        
        # Create super admin
        password_hash = self.hash_password(super_admin_password)
        super_admin = User.create(
            username=super_admin_username,
            email=os.getenv('SUPER_ADMIN_EMAIL', f'{super_admin_username}@admin.local'),
            password_hash=password_hash,
            role=Roles.SUPER_ADMIN
        )
        
        users = self._load_users()
        users.append(super_admin)
        self._save_users(users)
        print(f"✅ Super Admin '{super_admin_username}' created")
    
    def _load_users(self) -> list[User]:
        """Load all users from file."""
        try:
            with open(self.users_file, 'r') as f:
                data = json.load(f)
            return [User.from_dict(u) for u in data]
        except Exception:
            return []
    
    def _save_users(self, users: list[User]) -> None:
        """Save users to file."""
        with open(self.users_file, 'w') as f:
            json.dump([u.to_dict() for u in users], f, indent=2)
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password using bcrypt."""
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    
    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        """Verify a password against its hash."""
        try:
            return bcrypt.checkpw(
                password.encode('utf-8'),
                password_hash.encode('utf-8')
            )
        except Exception:
            return False
    
    def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        users = self._load_users()
        for user in users:
            if user.username == username:
                return user
        return None
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        users = self._load_users()
        for user in users:
            if user.email == email:
                return user
        return None
    
    def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID."""
        users = self._load_users()
        for user in users:
            if user.id == user_id:
                return user
        return None
    
    def authenticate(self, username: str, password: str) -> Optional[User]:
        """Authenticate a user with username and password."""
        user = self.get_user_by_username(username)
        if not user:
            return None
        
        if not user.is_active:
            return None
        
        if not self.verify_password(password, user.password_hash):
            return None
        
        # Update last login
        user.update_last_login()
        self._update_user(user)
        
        return user
    
    def register_user(
        self,
        username: str,
        email: str,
        password: str,
        role: str = Roles.USER
    ) -> tuple[Optional[User], Optional[str]]:
        """
        Register a new user.
        
        Returns:
            Tuple of (User, None) on success or (None, error_message) on failure.
        """
        # Validate username
        if self.get_user_by_username(username):
            return None, "Username already exists"
        
        # Validate email
        if self.get_user_by_email(email):
            return None, "Email already registered"
        
        # Only super admin can create admin users
        if role == Roles.ADMIN:
            return None, "Admin users must be created by Super Admin"
        
        # Prevent creating super admin via registration
        if role == Roles.SUPER_ADMIN:
            return None, "Cannot register as Super Admin"
        
        # Create user
        password_hash = self.hash_password(password)
        user = User.create(
            username=username,
            email=email,
            password_hash=password_hash,
            role=role
        )
        
        users = self._load_users()
        users.append(user)
        self._save_users(users)
        
        return user, None
    
    def _update_user(self, updated_user: User) -> None:
        """Update a user in storage."""
        users = self._load_users()
        for i, user in enumerate(users):
            if user.id == updated_user.id:
                users[i] = updated_user
                break
        self._save_users(users)
    
    def promote_to_admin(self, user_id: str, promoted_by: User) -> tuple[bool, str]:
        """Promote a user to admin role."""
        if not promoted_by.is_super_admin():
            return False, "Only Super Admin can promote users"
        
        user = self.get_user_by_id(user_id)
        if not user:
            return False, "User not found"
        
        if user.role == Roles.SUPER_ADMIN:
            return False, "Cannot modify Super Admin"
        
        user.role = Roles.ADMIN
        self._update_user(user)
        return True, f"User {user.username} promoted to Admin"
    
    def deactivate_user(self, user_id: str, deactivated_by: User) -> tuple[bool, str]:
        """Deactivate a user account."""
        if not deactivated_by.is_admin():
            return False, "Requires admin privileges"
        
        user = self.get_user_by_id(user_id)
        if not user:
            return False, "User not found"
        
        if user.role == Roles.SUPER_ADMIN:
            return False, "Cannot deactivate Super Admin"
        
        user.is_active = False
        self._update_user(user)
        return True, f"User {user.username} deactivated"
    
    def get_all_users(self) -> list[User]:
        """Get all users (for admin dashboard)."""
        return self._load_users()
    
    def get_user_count(self) -> dict:
        """Get user count by role."""
        users = self._load_users()
        counts = {role: 0 for role in Roles.all_roles()}
        for user in users:
            if user.role in counts:
                counts[user.role] += 1
        return counts
    
    # --- API Key Management ---
    
    @staticmethod
    def _encode_key(key: str) -> str:
        """Simple base64 encoding for API key obfuscation."""
        import base64
        return base64.b64encode(key.encode('utf-8')).decode('utf-8')
    
    @staticmethod
    def _decode_key(encoded: str) -> str:
        """Decode base64 encoded API key."""
        import base64
        return base64.b64decode(encoded.encode('utf-8')).decode('utf-8')
    
    def save_api_key(self, user_id: str, provider: str, api_key: str) -> tuple[bool, str]:
        """
        Save an API key for a user.
        
        Args:
            user_id: User's ID
            provider: Provider name ('google_gemini', 'openai', 'groq')
            api_key: The API key to save
            
        Returns:
            Tuple of (success, message)
        """
        user = self.get_user_by_id(user_id)
        if not user:
            return False, "User not found"
        
        valid_providers = ['google_gemini', 'openai', 'groq']
        if provider not in valid_providers:
            return False, f"Invalid provider. Must be one of: {valid_providers}"
        
        # Encode and save
        encoded_key = self._encode_key(api_key)
        user.api_keys[provider] = encoded_key
        self._update_user(user)
        
        return True, f"API key saved for {provider}"
    
    def get_api_key(self, user_id: str, provider: str) -> Optional[str]:
        """
        Get a saved API key for a user.
        
        Args:
            user_id: User's ID
            provider: Provider name
            
        Returns:
            Decoded API key or None if not found
        """
        user = self.get_user_by_id(user_id)
        if not user:
            return None
        
        encoded_key = user.api_keys.get(provider)
        if not encoded_key:
            return None
        
        try:
            return self._decode_key(encoded_key)
        except Exception:
            return None
    
    def delete_api_key(self, user_id: str, provider: str) -> tuple[bool, str]:
        """
        Delete a saved API key.
        
        Args:
            user_id: User's ID
            provider: Provider name
            
        Returns:
            Tuple of (success, message)
        """
        user = self.get_user_by_id(user_id)
        if not user:
            return False, "User not found"
        
        user.api_keys[provider] = None
        self._update_user(user)
        
        return True, f"API key removed for {provider}"
    
    def get_all_api_keys(self, user_id: str) -> dict[str, Optional[str]]:
        """
        Get all saved API keys for a user (decoded).
        
        Returns:
            Dict of provider -> decoded key (or None if not saved)
        """
        user = self.get_user_by_id(user_id)
        if not user:
            return {'google_gemini': None, 'openai': None, 'groq': None}
        
        result = {}
        for provider in ['google_gemini', 'openai', 'groq']:
            encoded = user.api_keys.get(provider)
            if encoded:
                try:
                    result[provider] = self._decode_key(encoded)
                except Exception:
                    result[provider] = None
            else:
                result[provider] = None
        
        return result

