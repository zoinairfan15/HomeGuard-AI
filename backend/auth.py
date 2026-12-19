
import os
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel, Field

from database import get_connection


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

router = APIRouter(prefix="/auth", tags=["Authentication"])

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is missing from the project .env file.")

ALGORITHM = os.getenv("ALGORITHM", "HS256")
EXPIRE_HOURS = int(os.getenv("ACCESS_TOKEN_EXPIRE_HOURS", "8"))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return pwd_context.verify(plain, hashed)
    except Exception:
        return False


def create_token(username: str, role: str) -> str:
    payload = {
        "sub": username,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=EXPIRE_HOURS)
    }

    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token.",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        username = payload.get("sub")
        role = payload.get("role")

        if not username or not role:
            raise credentials_error

        return {
            "username": username,
            "role": role
        }

    except JWTError:
        raise credentials_error


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=8)
    role: str = "admin"


@router.post("/register")
def register_user(req: RegisterRequest):
    username = req.username.strip()

    if not username:
        raise HTTPException(
            status_code=400,
            detail="Username is required."
        )

    if req.role not in ("admin", "viewer"):
        raise HTTPException(
            status_code=400,
            detail="Invalid user role."
        )

    conn = get_connection()

    if conn is None:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed."
        )

    cursor = None

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO users (username, password_hash, role)
            VALUES (%s, %s, %s)
            """,
            (username, hash_password(req.password), req.role)
        )

        conn.commit()

        return {
            "message": f"User '{username}' registered successfully."
        }

    except Exception as error:
        conn.rollback()

        if "Duplicate entry" in str(error):
            raise HTTPException(
                status_code=400,
                detail="Username already exists."
            )

        raise HTTPException(
            status_code=500,
            detail="User registration failed."
        )

    finally:
        if cursor:
            cursor.close()
        conn.close()


@router.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends()):
    conn = get_connection()

    if conn is None:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed."
        )

    cursor = None

    try:
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM users WHERE username = %s",
            (form.username.strip(),)
        )

        user = cursor.fetchone()

    finally:
        if cursor:
            cursor.close()
        conn.close()

    if not user or not verify_password(
        form.password,
        user["password_hash"]
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = create_token(user["username"], user["role"])

    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user["role"]
    }


@router.get("/me")
def get_me(current_user=Depends(get_current_user)):
    return current_user
