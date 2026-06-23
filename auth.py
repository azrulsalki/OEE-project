import bcrypt
import hashlib

def hash_password(password: str) -> str:
    password = password.encode("utf-8")

    if len(password) > 72:
        password = hashlib.sha256(password).digest()

    return bcrypt.hashpw(password, bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    password = password.encode("utf-8")

    if len(password) > 72:
        password = hashlib.sha256(password).digest()

    return bcrypt.checkpw(password, hashed.encode())