"""JWT token generation/verification for login sessions."""
import jwt
import time

SECRET_KEY = "sonu"
ALGORITHM = "HS256"
EXPIRY_SECONDS = 60 * 60 * 12  # 12 hour session


def create_token(user_id, username):
    payload = {"user_id": user_id, "username": username, "exp": time.time() + EXPIRY_SECONDS}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except Exception:
        return None
