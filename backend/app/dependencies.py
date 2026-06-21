from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.config import settings
from app.exceptions import AuthError
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

def get_db():
    """Yields a database session to be used as a dependency in API routes."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    """
    Decodes the JWT token from the Authorization header, validates it,
    and returns the corresponding database User.
    Raises AuthError if the token is invalid or user does not exist.
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise AuthError("Invalid authentication token", status_code=401)
    except JWTError:
        raise AuthError("Could not validate credentials", status_code=401)
        
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise AuthError("User not found", status_code=401)
    return user

def get_current_admin(current_user: User = Depends(get_current_user)) -> User:
    """
    Verifies that the authenticated user is an administrator.
    Raises AuthError with 403 status code if the user is not an admin.
    """
    if current_user.role != "admin":
        raise AuthError("Administrative privileges required", status_code=403, error_code="FORBIDDEN")
    return current_user
