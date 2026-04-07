from passlib.context import CryptContext
from jose import jwt
import hashlib

SECRET = "SECRET_KEY"

# ? используем только sha256 + passlib WITHOUT bcrypt backend issues
pwd_context = CryptContext(
    schemes=["sha256_crypt"],
    deprecated="auto"
)


def preprocess(password: str) -> str:
    if not isinstance(password, str):
        print("? NOT STRING:", password, type(password))
        password = str(password)

    encoded = password.encode("utf-8")
    print("?? RAW BYTES:", len(encoded))

    return password


def hash_password(password: str):
    p = preprocess(password)
    print("HASH INPUT:", p, len(p))
    return pwd_context.hash(p)


def verify_password(plain: str, hashed: str):
    p = preprocess(plain)
    print("VERIFY INPUT:", p, len(p))
    return pwd_context.verify(p, hashed)


def create_token(data: dict):
    return jwt.encode(data, SECRET, algorithm="HS256")