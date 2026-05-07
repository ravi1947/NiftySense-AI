"""User and authentication models."""

from dataclasses import dataclass, field, asdict
from typing import Optional
from datetime import datetime
import uuid


@dataclass
class User:
    """User model for authentication."""
    id: str
    username: str
    email: str
    password_hash: str
    role: str  # 'super_admin', 'admin', 'user'
    created_at: str
    last_login: Optional[str] = None
    is_active: bool = True
    alert_preferences: dict = field(default_factory=lambda: {
        'email_enabled': False,
        'min_confidence': 0.8,
        'min_quality': 'A'
    })
    api_keys: dict = field(default_factory=lambda: {
        'google_gemini': None,
        'openai': None,
        'groq': None
    })
    
    @classmethod
    def create(
        cls,
        username: str,
        email: str,
        password_hash: str,
        role: str = 'user'
    ) -> 'User':
        """Factory method to create a new user."""
        return cls(
            id=str(uuid.uuid4()),
            username=username,
            email=email,
            password_hash=password_hash,
            role=role,
            created_at=datetime.now().isoformat(),
            is_active=True
        )
    
    def to_dict(self) -> dict:
        """Convert to dictionary for storage."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'User':
        """Create User from dictionary."""
        # Ensure api_keys field exists for backward compatibility
        if 'api_keys' not in data:
            data['api_keys'] = {
                'google_gemini': None,
                'openai': None,
                'groq': None
            }
        return cls(**data)
    
    def is_super_admin(self) -> bool:
        """Check if user is super admin."""
        return self.role == 'super_admin'
    
    def is_admin(self) -> bool:
        """Check if user has admin privileges."""
        return self.role in ['super_admin', 'admin']
    
    def can_access_admin(self) -> bool:
        """Check if user can access admin dashboard."""
        return self.is_admin()
    
    def update_last_login(self) -> None:
        """Update last login timestamp."""
        self.last_login = datetime.now().isoformat()


# Role constants
class Roles:
    """User role constants."""
    SUPER_ADMIN = 'super_admin'
    ADMIN = 'admin'
    USER = 'user'
    GUEST = 'guest'
    
    @classmethod
    def all_roles(cls) -> list[str]:
        """Get all role names."""
        return [cls.SUPER_ADMIN, cls.ADMIN, cls.USER, cls.GUEST]
    
    @classmethod
    def admin_roles(cls) -> list[str]:
        """Get admin-level roles."""
        return [cls.SUPER_ADMIN, cls.ADMIN]
