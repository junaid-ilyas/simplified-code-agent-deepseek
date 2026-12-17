"""UserComponent — user authentication and authorization."""

from __future__ import annotations

import hashlib
import secrets
from typing import List, Optional

from domain.models import User
from storage.repository import InMemoryRepository, Repository

_ITERATIONS = 100_000


class AuthenticationError(Exception):
    """Raised when authentication fails."""


class UsernameTakenError(Exception):
    """Raised when registering a username that already exists."""


def new_salt() -> str:
    return secrets.token_hex(16)


def hash_password(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), _ITERATIONS
    ).hex()


def verify_password(password: str, salt: str, expected_hash: str) -> bool:
    actual = hash_password(password, salt)
    return secrets.compare_digest(actual, expected_hash)


class UserComponent:
    """Responsible for user authentication and authorization.

    Uses PBKDF2-SHA256 for secure password storage (ASR-2).
    """

    def __init__(self, repository: Optional[Repository] = None) -> None:
        self.repository: Repository = repository or InMemoryRepository()

    def register(self, username: str, password: str, role: str = "user") -> User:
        username = username.strip()
        if not username:
            raise ValueError("Username cannot be empty")
        if not password:
            raise ValueError("Password cannot be empty")
        if self.repository.get_user_by_username(username) is not None:
            raise UsernameTakenError(f"Username {username!r} is already taken")

        salt = new_salt()
        user = User(
            username=username,
            password_hash=hash_password(password, salt),
            salt=salt,
            role=role,
        )
        return self.repository.save_user(user)

    def get_or_create(self, username: str, password: Optional[str] = None) -> User:
        """Return an existing user or create a guest/registered user."""
        username = username.strip() or "Player"
        existing = self.repository.get_user_by_username(username)
        if existing is not None:
            return existing
        if password:
            return self.register(username, password)
        guest = User(username=username)
        return self.repository.save_user(guest)

    def authenticate(self, username: str, password: str) -> User:
        user = self.repository.get_user_by_username(username.strip())
        if user is None or not user.password_hash or not user.salt:
            raise AuthenticationError("Invalid username or password")
        if not verify_password(password, user.salt, user.password_hash):
            raise AuthenticationError("Invalid username or password")
        return user

    def get_user(self, user_id: str) -> Optional[User]:
        return self.repository.get_user(user_id)

    def get_by_username(self, username: str) -> Optional[User]:
        return self.repository.get_user_by_username(username.strip())

    def list_users(self) -> List[User]:
        return self.repository.list_users()
