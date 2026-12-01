from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Student, User
from ..schemas import LoginRequest, RegisterRequest, TokenOut, UserOut
from ..services import auth
from .deps import current_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


def user_out(user: User) -> UserOut:
    return UserOut(id=user.id, email=user.email, role=user.role, student_id=user.student_id,
                   name=user.student.name if user.student else "Teacher")


def token_for(request: Request, user: User) -> TokenOut:
    settings = request.app.state.settings
    return TokenOut(access_token=auth.create_token(user, settings.secret_key, settings.token_ttl_minutes),
                    user=user_out(user))


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    if not request.app.state.settings.allow_registration:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Registration is closed. Ask your teacher for an account.")
    student = Student(name=body.name.strip())
    db.add(student)
    try:
        user = auth.create_user(db, body.email, body.password, "student", student)
    except auth.EmailTaken:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists")
    db.commit()
    return token_for(request, user)


@router.post("/login", response_model=TokenOut)
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = auth.authenticate(db, body.email, body.password)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")
    return token_for(request, user)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user_out(user)
