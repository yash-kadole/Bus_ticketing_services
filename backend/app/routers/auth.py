import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.dependencies import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserLogin, UserOut, Token
from app.services import auth_service
from app.exceptions import AppError, AuthError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """
    Registers a new user with a hashed password.
    Always assigns the 'customer' role.
    """
    # Check if email is already taken
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        logger.warning(f"Registration failed: Email {user_data.email} is already in use")
        raise AppError("Email already registered", status_code=status.HTTP_400_BAD_REQUEST, error_code="REGISTRATION_FAILED")
        
    hashed_pwd = auth_service.hash_password(user_data.password)
    db_user = User(
        email=user_data.email,
        full_name=user_data.full_name,
        hashed_password=hashed_pwd,
        role="customer"  # always customer
    )
    
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    logger.info(f"Registered new user: {db_user.email} (id={db_user.id})")
    return db_user

@router.post("/login", response_model=Token)
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    """
    Authenticates a user and issues a JWT token.
    Takes email and password. Returns access token, token type, role, and email.
    """
    user = db.query(User).filter(User.email == login_data.email).first()
    if not user or not auth_service.verify_password(login_data.password, user.hashed_password):
        logger.warning(f"Authentication failed for user: {login_data.email}")
        raise AuthError("Invalid email or password", status_code=status.HTTP_401_UNAUTHORIZED)
        
    access_token = auth_service.create_access_token(data={"sub": user.email})
    
    logger.info(f"User logged in: {user.email}")
    return Token(
        access_token=access_token,
        token_type="bearer",
        role=user.role,
        email=user.email
    )
