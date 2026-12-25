import hashlib
import secrets
from app.db import get_connection

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def create_user(email: str, password: str, full_name: str = "") -> dict:
    conn = get_connection()
    try:
        uid = "usr_" + secrets.token_hex(6)
        conn.execute(
            "INSERT INTO users(id, email, password_hash, full_name) VALUES (?,?,?,?)",
            (uid, email.lower().strip(), hash_password(password), full_name),
        )
        conn.commit()
        return {"id": uid, "email": email.lower().strip(), "full_name": full_name}
    finally:
        conn.close()

def authenticate(email: str, password: str):
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM users WHERE email=?", (email.lower().strip(),)
    ).fetchone()
    conn.close()
    if not row:
        return None
    if row["password_hash"] != hash_password(password):
        return None
    return dict(row)

def create_session(user_id: str) -> str:
    token = secrets.token_hex(24)
    conn = get_connection()
    conn.execute("INSERT INTO sessions(token, user_id) VALUES (?,?)", (token, user_id))
    conn.commit()
    conn.close()
    return token

def get_user_by_token(token: str):
    conn = get_connection()
    row = conn.execute(
        "SELECT u.* FROM sessions s JOIN users u ON s.user_id=u.id WHERE s.token=?",
        (token,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None

def seed_demo_user():
    conn = get_connection()
    row = conn.execute("SELECT id FROM users WHERE email=?", ("demo@drishti.ai",)).fetchone()
    conn.close()
    if not row:
        create_user("demo@drishti.ai", "demo@1234", "Demo User")