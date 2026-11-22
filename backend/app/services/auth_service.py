"""PlantDoc AI — Auth Service"""

from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password, create_access_token
from app.core.exceptions import AuthenticationError, DuplicateError, ValidationError
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, UserResponse


class AuthService:
    def __init__(self, db: Session):
        self.repo = UserRepository(db)

    def register(self, data: RegisterRequest) -> TokenResponse:
        # Check for existing email
        if self.repo.get_by_email(data.email):
            raise DuplicateError("User", "email")

        # Check for existing username
        if self.repo.get_by_username(data.username):
            raise DuplicateError("User", "username")

        user = User(
            email=data.email,
            username=data.username,
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
            role="user",
        )
        user = self.repo.create(user)

        token = create_access_token({"sub": user.id, "role": user.role})
        return TokenResponse(
            access_token=token,
            user=UserResponse.from_user(user),
        )

    def login(self, data: LoginRequest) -> TokenResponse:
        user = self.repo.get_by_email(data.email)
        if not user:
            raise AuthenticationError("Invalid email or password")

        if not verify_password(data.password, user.hashed_password):
            raise AuthenticationError("Invalid email or password")

        if not user.is_active:
            raise AuthenticationError("Account has been deactivated")

        token = create_access_token({"sub": user.id, "role": user.role})
        return TokenResponse(
            access_token=token,
            user=UserResponse.from_user(user),
        )
