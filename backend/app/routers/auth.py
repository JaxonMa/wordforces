# AI 辅助生成，见根目录 README.md
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.orm import User
from ..models.schemas import AuthResponse, LoginRequest, RegisterRequest, UserProfile
from ..services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _auth_response(user: User) -> dict:
    return {
        "access_token": auth_service.create_token(user.id),
        "token_type": "bearer",
        "user": auth_service.user_profile(user),
    }


@router.post("/register", status_code=201, response_model=AuthResponse)
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    return _auth_response(auth_service.register(db, body.username, body.password))


@router.post("/login", response_model=AuthResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    return _auth_response(auth_service.authenticate(db, body.username, body.password))


@router.get("/me", response_model=UserProfile)
def me(user: User = Depends(auth_service.current_user)):
    return auth_service.user_profile(user)
