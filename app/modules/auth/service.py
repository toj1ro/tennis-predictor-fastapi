from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.db.config import get_settings
from app.db.models.db_models import User
from app.db.models.schemas import TokenData
from app.modules.auth.repository import AuthRepository

settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    def __init__(self, db: Session):
        self.repository = AuthRepository(db)
        self.db = db

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return pwd_context.verify(plain_password, hashed_password)

    def get_password_hash(self, password: str) -> str:
        return pwd_context.hash(password)

    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None) -> str:
        to_encode = data.copy()
        expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
        to_encode.update({"exp": expire})
        return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)

    def authenticate_user(self, username: str, password: str) -> Optional[User]:
        user = self.repository.get_user_by_username(username)
        if not user or not self.verify_password(password, user.hashed_password):
            return None
        return user

    def register_user(self, username: str, password: str, is_admin: bool = False) -> User:
        hashed_password = self.get_password_hash(password)
        return self.repository.create_user(username, hashed_password, is_admin)

    def get_user_by_username(self, username: str) -> Optional[User]:
        return self.repository.get_user_by_username(username)

    def decode_token(self, token: str) -> Optional[TokenData]:
        try:
            payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
            username = payload.get("sub")
            if username is None:
                return None
            return TokenData(username=username, is_admin=payload.get("is_admin", False))
        except JWTError:
            return None

    @staticmethod
    def verify_admin_token(token: str) -> bool:
        return token == settings.admin_token
