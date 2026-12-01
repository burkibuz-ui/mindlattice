# auth dependencies shared by the routers

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWTError
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..services.auth import decode_token
from ..services.llm import LLMProvider

bearer = HTTPBearer(auto_error=False)


def get_llm(request: Request) -> LLMProvider:
    return request.app.state.llm


def current_user(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
                 db: Session = Depends(get_db)) -> User:
    unauthorized = HTTPException(status.HTTP_401_UNAUTHORIZED, "Not signed in",
                                 headers={"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise unauthorized
    try:
        user_id = decode_token(credentials.credentials, request.app.state.settings.secret_key)
    except (PyJWTError, ValueError):
        raise unauthorized
    user = db.get(User, user_id)
    if user is None:
        raise unauthorized
    return user


def require_teacher(user: User = Depends(current_user)) -> User:
    if user.role != "teacher":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Teachers only")
    return user


def student_access(student_id: int, user: User = Depends(current_user)) -> User:
    # teachers can see every student, students only themselves
    if user.role == "teacher" or user.student_id == student_id:
        return user
    raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only access your own data")
