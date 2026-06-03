from fastapi import APIRouter, Depends, HTTPException

from database import get_db, row_to_dict, utc_now, write_log
from schemas import TokenResponse, UserCreate, UserLogin
from utils.security import create_token, current_user, hash_password, verify_password

router = APIRouter()


@router.post("/signup", response_model=TokenResponse)
def signup(payload: UserCreate):
    with get_db() as db:
        existing = db.execute("SELECT id FROM users WHERE email = ?", (payload.email.lower(),)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="Email is already registered")
        cursor = db.execute(
            "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (payload.name, payload.email.lower(), hash_password(payload.password), utc_now()),
        )
        user_id = cursor.lastrowid
        user = row_to_dict(db.execute("SELECT id, name, email, created_at FROM users WHERE id = ?", (user_id,)).fetchone())
    write_log(user_id, "User signed up")
    return {"access_token": create_token(user_id), "user": user}


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin):
    with get_db() as db:
        row = db.execute("SELECT * FROM users WHERE email = ?", (payload.email.lower(),)).fetchone()
    if not row or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    user = {"id": row["id"], "name": row["name"], "email": row["email"], "created_at": row["created_at"]}
    write_log(row["id"], "User logged in")
    return {"access_token": create_token(row["id"]), "user": user}


@router.get("/me")
def me(user: dict = Depends(current_user)):
    return user


@router.post("/logout")
def logout(user: dict = Depends(current_user)):
    write_log(user["id"], "User logged out")
    return {"message": "Logged out"}
